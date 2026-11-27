# Modelos de notas: context map, flow trace e lista de variantes

Serve aos passos 4.5 (MAP), 5.6 (TRACE) e 6.6 (HUNT) do [SKILL.md](SKILL.md): o que gravar e com que campos. As regras de confiança e formato estão na seção 8 do `SKILL.md`. Seções numeradas citadas abaixo são as do [SKILL.md](SKILL.md).

## Valores de trust_level (4.1)

**`trust_level` de cada fonte**: a proveniência do dado no ponto em que entra, isto é, o quão controlável pelo
atacante ele é.

| Nível | Significado | Exemplos |
|---|---|---|
| `attacker_controlled` | O atacante fornece diretamente | corpo/query/headers/cookies HTTP, `argv`/stdin, leituras de socket (`recv`), conteúdo de arquivo enviado, payload de webhook antes da verificação de assinatura |
| `persistent_store` | Lido de armazenamento que pode conter dado do atacante escrito antes | linhas de banco, cache, filas, arquivos escritos por outro ator. Fluxo daqui para outra classe é a família "stored" (XSS armazenado, cmd-injection armazenado): anote para a etapa de validação |
| `internal_value` | Gerado pelo servidor, não influenciado pelo atacante | UUIDs/IDs que o servidor cunha, claims de JWT **depois** da verificação de assinatura, valores checados contra allow-list fechada |
| `runtime_constant` | Fixo antes de qualquer requisição | constantes de compilação, config hardcoded, variáveis de ambiente carregadas na partida |

Quando um valor combina entradas, vale o mais controlável pelo atacante
(`attacker_controlled` > `persistent_store` > `internal_value` > `runtime_constant`).

## Context map (4.5)

Notas simples (Markdown, planilha ou JSON). O que registrar:

```
# Context map: <alvo> (commit/hash)   Tipo: web_app|cli|daemon|library | Linguagens | Frameworks | Auth
## Entry points
EP-001 | http_route | POST /api/v2/query | src/routes/query.py:34 | aceita: JSON {query, params} | auth: sim
       | trust_level: attacker_controlled | notas: auth em :38 só valida formato do token
## Trust boundaries
TB-001 | auth_check | src/middleware/auth.py:12 | cobre EP-001, EP-002 | lacuna: EP-003 contorna (src/admin/bulk.py:67)
## Sinks
SINK-001 | db_query | cursor.execute(raw_sql) | src/db/query.py:89 | de: EP-001 | fronteiras: TB-001 | parametrizado: não
## Fluxos sem checagem
EP-003 → SINK-002 | fronteira ausente: sem auth no endpoint admin de bulk
## Examinado (funções lidas ao mapear)
arquivo:função, ...
```

## Flow trace (5.6)

Modelo de notas do trace:

```
# Trace: POST /api/v2/query → db_query   (achado de origem: FIND-001, se houver)
Passo 1 | entry | def src/routes/query.py:34 | `query` extraído na linha 41 | contaminada: request.json['query'] | alta
Passo 2 | call  | chamada query.py:48 → def src/services/query_service.py:12 | passa sem validação | alta
Passo 3 | sink  | chamada query_service.py:31 → cursor.execute() | f-string, parametrizado: não | injetável: sim | alta
Proximidade ao sink 9/10 (escala do trace: 10 = no sink, 0 = sem caminho; não é o PROXIMITY da validação) | Bloqueios: nenhum | Sanitizadores: nenhum
Ramos: query.py:44 `if request.json.get('admin')` → contorna o middleware
Condições de caminho: len(query) > 0 (passo 1); table != NULL (passo 3) | Perfil: uint64
Controle do atacante: total (campo `query` do corpo POST), sem bypass necessário
Veredito: corpo POST não confiável chega a SQL bruto sem parametrização; SQLi direto. Confiança: alta
```

## Lista de variantes (6.6)

```
# Variantes: semente = FIND-001 | "cursor.execute com string não parametrizada"
Totais: 8 | 3 confirmed | 2 likely | 2 unlikely | 1 false_positive | Excluídos: tests/ (harness), migrations/ (gerado)
VAR-001 | src/services/query_service.py:31 run_query | sqli | alta | cursor.execute(f'... {user_id}')
        | fonte: request.json['user_id'] em src/routes/user.py:22 | confirmed_tainted | POST /api/v2/users, sem auth
        | grupo: interpolação direta por f-string | prioridade 1
RCG-001 | interpolação direta por f-string | 5 ocorrências | correção: queries parametrizadas
Traces recomendados: VAR-002, VAR-004 | Para validação: VAR-001, VAR-002, VAR-003
```
