# Modelos de saída do caderno da investigação

Serve aos passos 2, 9, 10 e 12 do `SKILL.md`: arquivos do caderno, linha de evidência, pedido de
evidência, hipótese, `verificacao.md` e relatório. As regras (citação por ID, limites de rodadas, o que
pode ser citado) estão no `SKILL.md`.

## Arquivos do caderno

Crie uma pasta por investigação (ex.: `oss-forensics-AAAAMMDD-HHMM/`) com:

| Arquivo | Conteúdo |
|---|---|
| `pergunta.md` | Pergunta de pesquisa, alvos, premissas assumidas |
| `evidencias.md` | Tabela de evidências (formato abaixo) |
| `q-*.sql`, `rows-*.json`, `*.patch`, `cdx-*.json` | Consultas e respostas brutas, sem edição |
| `pedido-evidencia-NNN.md` | Pedidos de evidência adicional (passo 9) |
| `hipotese-NNN.md` | Hipóteses; a rejeitada ganha `hipotese-NNN-refutada.md` (resultado de cada checagem e correção exigida) e a revisão é `hipotese-(NNN+1).md`; a aceita, `hipotese-NNN-confirmada.md` |
| `verificacao.md` | Relatório de verificação (passo 10) |
| `relatorio-forense.md` | Relatório final |

## Linha de `evidencias.md`

Cada linha de `evidencias.md` registra:

```
| ID | Fonte | Tipo | Quando (UTC) | Quem | O quê | Como reconferir | Valor discriminante | Status |
| EVD-001 | GH Archive | CreateEvent | 2025-07-13 19:41:44 | <login> | tag 'stability' criada | tabela githubarchive.day.20250713, type=CreateEvent, repo=<o/r> | ref=stability | Verificada |
| EVD-002 | GitHub API | commit | 2025-07-13 20:30:24 | autor <nome> | commit <sha> | GET /repos/<o>/<r>/commits/<sha> | sha, mensagem, autor | Verificada |
| EVD-003 | git local | commit em refs/pull | 2025-07-12 10:02:11 | autor <nome> | commit <sha> | repos/REPO.git, git log --all | sha | Não conferida |
| EVD-004 | Wayback | snapshot | 2025-07-14 08:00:02 | — | página da issue 123 | CDX de github.com/<o>/<r>/issues/123, timestamp 20250714080002 | digest <valor> | Verificada |
```

## Pedido de evidência (passo 9)

`pedido-evidencia-NNN.md`, contador a partir de 001:

```markdown
# Pedido de evidência 001
- Falta: PushEvents de 'login' em owner/repo em 2025-07-13
- Fonte/frente: GH Archive (passo 4)
- Consulta: PushEvent onde actor.login='login' e repo.name='owner/repo' em githubarchive.day.20250713
- Motivo: sem os pushes não há sequência temporal
- Perguntas que responde: a que horas? quantos commits por push? pushes separados?
```

## Hipótese (passo 9)

`hipotese-NNN.md`:

```markdown
# Hipótese 001
## Pergunta de pesquisa
## Resumo (1–2 frases)
## Linha do tempo
| Hora (UTC) | Ator | Ação | Evidência |
| 2025-07-13 19:41:44 | login | criou tag 'stability' | [EVD-001] |
## Atribuição
- Ator: login — Evidência: [EVD-001], [EVD-003] — Confiança: ALTA
- Mecanismo: uso direto da API — Evidência: [EVD-002], [EVD-004] — Confiança: MÉDIA
## Intenção (raciocínio a partir da evidência)
## Impacto
## Evidências citadas
| ID | Tipo | Fonte | Resumo |
```

## Relatório de verificação (passo 10)

`verificacao.md`:

```markdown
# Relatório de verificação
Total: N | Verificadas: N | Não conferidas: N | Falharam: N
| ID | Tipo | Fonte | Status | Observação |
| EVD-004 | snapshot | Wayback | Falhou | digest do CDX diferente do registrado |
## Detalhe das que falharam (erro, impacto: não pode ser citada)
## Avisos (não conferidas, corroboração ausente, texto com cara de instrução)
```

## Relatório forense (passo 12)

`relatorio-forense.md`:

```markdown
# Relatório de investigação forense OSS
Gerado em / pasta da investigação
## Pergunta de pesquisa (e premissas assumidas)
## Resumo executivo (2–3 parágrafos para leitor não técnico)
## Linha do tempo | Hora (UTC) | Ator | Ação | Evidência |
## Atribuição (por ator: papel — atacante/vítima/automação/desconhecido —, ações, evidências, confiança, justificativa)
## Intenção
## Impacto (escopo, severidade, dados expostos, duração da exposição)
## Níveis de confiança | Afirmação | Confiança | Justificativa |
## IOCs | Tipo | Valor | Contexto | Evidência |
## Metodologia (fontes usadas; quais itens Verificados e quais Não conferidos, copiado de verificacao.md)
## Limitações (fontes indisponíveis, limite de taxa, limites de pedido/revisão atingidos, injeções vistas)
## Apêndice: tabela de evidências
```
