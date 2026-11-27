# Modelos de notas: context map, flow trace e lista de variantes

Campos de cada nota. Os valores de `vuln_type` e `source_class` e o formato de confiança estão no `SKILL.md`.

## Exemplos por source_class

| Classe | Exemplos |
|---|---|
| `attacker_controlled` | corpo, query, headers e cookies HTTP; `argv` e stdin; leituras de socket (`recv`); conteúdo de arquivo enviado; payload de webhook antes da verificação de assinatura |
| `persistent_store` | linhas de banco, cache, filas, arquivos escritos por outro ator |
| `internal_value` | UUIDs e IDs que o servidor cunha; claims de JWT depois da verificação de assinatura; valores checados contra allow-list fechada |
| `runtime_constant` | constantes de compilação, configuração hardcoded, variáveis de ambiente carregadas na partida |

## Mapa

Notas simples (Markdown, planilha ou JSON):

```
# Context map: <alvo> (commit/hash)   Tipo: web_app|cli|daemon|library | Linguagens | Frameworks | Auth
## Entry points
EP-001 | http_route | POST /api/v2/query | src/routes/query.py:34 | aceita: JSON {query, params} | auth: sim
       | source_class: attacker_controlled | notas: auth em :38 só valida formato do token
## Trust boundaries
TB-001 | auth_check | src/middleware/auth.py:12 | cobre EP-001, EP-002 | lacuna: EP-003 contorna (src/admin/bulk.py:67)
## Sinks
SINK-001 | sql_injection | cursor.execute(raw_sql) | src/db/query.py:89 | variável: raw_sql (interpolada) | de: EP-001
         | fronteiras: TB-001 | condições de caminho: n/a
SINK-002 | buffer_overflow | memcpy(dst, src, len) | src/net/pkt.c:120 | variável: len (campo do pacote) | de: EP-004
         | fronteiras: nenhuma | condições de caminho: len > 0; len <= hdr_len
## Fluxos sem checagem
EP-003 → SINK-002 | fronteira ausente: sem auth no endpoint admin de bulk
## Examinado (funções lidas ao mapear)
arquivo:função, ...
```

## Trace

```
# Trace: POST /api/v2/query → SINK-001 (sql_injection)   (achado de origem: FIND-001, se houver)
Passo 1 | entry | def src/routes/query.py:34 | `query` extraído na linha 41 | contaminada: request.json['query'] | alta
Passo 2 | call  | chamada query.py:48 → def src/services/query_service.py:12 | passa sem validação | alta
Passo 3 | sink  | chamada query_service.py:31 → cursor.execute() | f-string, parametrizado: não | injetável: sim | alta
Chegou ao sink: sim | Bloqueios: nenhum | Sanitizadores: nenhum
Ramos: query.py:44 `if request.json.get('admin')` → contorna o middleware
Condições de caminho: n/a (achado de string; em bug de memória, uma por linha com o passo e o perfil de tipo)
Controle do atacante: total (campo `query` do corpo POST), sem bypass necessário
Veredito: candidato, fluxo confirmado por leitura (sql_injection, attacker_controlled). Confiança: alta
```

## Lista de variantes

```
# Variantes: semente = FIND-001 | "cursor.execute com string não parametrizada"
Totais: 8 | 3 confirmed | 2 likely | 2 unlikely | 1 false_positive | Excluídos: tests/ (harness), migrations/ (gerado)
VAR-001 | src/services/query_service.py:31 run_query | sql_injection | alta | cursor.execute(f'... {user_id}')
        | fonte: request.json['user_id'] em src/routes/user.py:22 | confirmed_tainted | POST /api/v2/users, sem auth
        | grupo: interpolação direta por f-string | prioridade 1
RCG-001 | interpolação direta por f-string | 5 ocorrências | correção: queries parametrizadas
Traces recomendados: VAR-002, VAR-004 | Para validação: VAR-001, VAR-002, VAR-003
```
