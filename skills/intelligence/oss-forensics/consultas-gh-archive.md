# Consultas ao GH Archive (BigQuery)

Serve ao passo 4 do `SKILL.md`. A disciplina de custo, as colunas obrigatórias e os vereditos estão lá:
leia-os antes de rodar qualquer consulta daqui. Estado: `não verificado` em 2026-11-27 (nenhum SQL
executado; `bq` e `gcloud` não instalados no sistema de conferência).

## O que sobrevive à deleção

| Deletado | Onde ainda está |
|---|---|
| Issue / PR | `IssuesEvent`, `IssueCommentEvent` (título e corpo no payload); `PullRequestEvent` (título e corpo só em dados até 07/10/2025, ver nota abaixo); páginas no Wayback |
| Tag / branch | `CreateEvent` e `DeleteEvent` (horário e ator da criação e da deleção) |
| Repositório inteiro | Todos os `PushEvent` (SHAs e mensagens até 07/10/2025; depois só `before`/`head`), `CreateEvent`, `ForkEvent`; forks podem ter o histórico completo |
| Conta de usuário | Eventos continuam atribuídos ao login apagado; perde-se o acesso direto ao código |
| Commit "apagado" por force-push | Continua servido pelo GitHub por SHA (com aviso "This commit does not belong to any branch"); o SHA antigo fica no `before` do `PushEvent` |

## Credenciais BigQuery

1. Criar projeto no Google Cloud Console e ativar a BigQuery API.
2. Criar conta de serviço só com o papel `BigQuery Job User` (`roles/bigquery.jobUser`) no projeto. Ele
   permite criar jobs de consulta e nada mais; o dataset do GH Archive é público. O papel `BigQuery
   User` é mais largo (permite criar datasets) e não é necessário.
3. Baixar a chave JSON, guardá-la fora de qualquer repositório, e ativar:

```bash
gcloud auth activate-service-account --key-file=/caminho/chave.json --project=MEU_PROJETO
export GOOGLE_APPLICATION_CREDENTIALS=/caminho/chave.json   # para clientes Python
```

## Tabelas, colunas e campos de payload

**Tabelas** (sempre UTC):

| Padrão | Exemplo | Quando usar |
|---|---|---|
| `githubarchive.day.AAAAMMDD` | `githubarchive.day.20250713` | Padrão: um dia (~3 GB com todas as colunas) |
| `githubarchive.day.AAAAMM*` | `githubarchive.day.202506*` | Um mês em tabelas diárias |
| `githubarchive.month.AAAAMM` | `githubarchive.month.202506` | Buscas de vários meses |
| `githubarchive.year.AAAA` | `githubarchive.year.2014` | Ano inteiro (enorme; só com dry-run) |

**Colunas** (esquema público do GH Archive): `type`, `public`, `payload` (STRING com JSON — extrair
com `JSON_EXTRACT_SCALAR(payload, '$.campo')`), `repo.id/name/url`, `actor.id/login/...`,
`org.id/login/...`, `created_at` (TIMESTAMP), `id`, `other`.

**Campos de payload por tipo de evento:**

| Evento | Campos úteis |
|---|---|
| `PushEvent` | `$.ref`, `$.before`, `$.head`, `$.size`, `$.commits[]` (sha, message, author.name/email) |
| `PullRequestEvent` | `$.action`, `$.pull_request.number`; `title/body/merged` só até 07/10/2025 |
| `IssuesEvent` | `$.action`, `$.issue.number/title/body` |
| `IssueCommentEvent` | `$.comment.id`, `$.comment.body` |
| `CreateEvent` / `DeleteEvent` | `$.ref_type` (branch, tag, repository), `$.ref` |
| `ForkEvent` | `$.forkee.full_name` |
| `ReleaseEvent` | `$.release.tag_name` |
| `MemberEvent` | `$.member.login` |
| `WatchEvent`, `PublicEvent` | sem payload discriminante |

> **Nota da documentação do GitHub — mudança de payload em out/2025:** o
> changelog do GitHub de 08/08/2025 anunciou, a partir de 07/10/2025, a remoção de "commit summaries
> and counts" do `PushEvent` e de campos "slow to generate" do `PullRequestEvent` na Events API. Em
> dados posteriores a essa data, esses campos **vêm `NULL`**:
> - `PushEvent`: sem `commits`, `size`, `distinct_size` (a documentação atual lista só
>   `repository_id`, `push_id`, `ref`, `head`, `before`);
> - `PullRequestEvent`: `pull_request` mantém só `id`, `number`, `url`, `head`, `base` — sem `title`,
>   `body`, `merged`; o payload mantém `action` e `number`;
> - `IssuesEvent` continua com `issue.title`/`issue.body`.
> (As listas de campos restantes de PR e Issues foram observadas em arquivos do GH Archive.)
>
> As consultas de force-push, `UNNEST($.commits)` e título/corpo de PR abaixo valem
> para dados anteriores à mudança. Na dúvida, inspecione `SELECT payload ... LIMIT 1` do dia.

## Execução: dry-run e teto de bytes

```bash
cat > q-pushes.sql <<'EOF'
SELECT type, created_at, payload, actor.login AS actor_login, repo.name AS repo_name
FROM `githubarchive.day.20250713`
WHERE repo.name = 'owner/repo' AND type = 'PushEvent'
ORDER BY created_at
EOF

# 1) estimativa (gratuita): imprime "running this query will process N bytes of data"
bq --project_id=MEU_PROJETO query --use_legacy_sql=false --dry_run < q-pushes.sql

# 2) custo ≈ N / 2^40 × preço por TiB vigente; teto = estimativa + ~20% (a consulta falha em vez de cobrar mais)
bq --project_id=MEU_PROJETO --quiet --format=json query --use_legacy_sql=false \
   --maximum_bytes_billed=5000000000 --max_rows=100000 < q-pushes.sql > rows-pushes.json

jq length rows-pushes.json
```

## Consultas por padrão de investigação

Verificar se um ator abriu PR (afirmação de terceiros):

```sql
SELECT created_at, repo.name AS repo_name, actor.login AS actor_login,
  JSON_EXTRACT_SCALAR(payload, '$.action') AS action,
  JSON_EXTRACT_SCALAR(payload, '$.pull_request.number') AS pr_number,
  JSON_EXTRACT_SCALAR(payload, '$.pull_request.title') AS pr_title,
  JSON_EXTRACT_SCALAR(payload, '$.pull_request.body') AS pr_body,
  JSON_EXTRACT_SCALAR(payload, '$.pull_request.merged') AS merged
FROM `githubarchive.day.202506*`
WHERE actor.login = 'suspected-actor' AND repo.name = 'target/repository'
  AND type = 'PullRequestEvent'
ORDER BY created_at
```

Linhas com `action='opened'` → afirmação confirmada, cada linha documenta o ciclo de vida do PR (em
dados posteriores a 07/10/2025 só `action`/número vêm preenchidos: o veredito por `action='opened'`
continua válido, título/corpo/merged não). Zero linhas → afirmação **refutada** para aquele período,
**desde que** a checagem de completude abaixo passe.

**Checagem de completude antes de usar zero linhas como prova.** Arquivos horários do GH Archive podem
ter horas sem nenhum evento de um tipo enquanto outros tipos aparecem (observado em dados recentes, sem
saída guardada: confirme no seu período). Rode, na mesma tabela, a contagem por hora daquele `type`
(dry-run antes; lê só `type` e `created_at`):

```sql
SELECT EXTRACT(HOUR FROM created_at) AS hora, COUNT(*) AS n
FROM `githubarchive.day.20250713`
WHERE type = 'PullRequestEvent'
GROUP BY hora ORDER BY hora
```

A saída só lista horas com eventos: hora que não aparece na saída = zero eventos daquele tipo. Compare
com as 24 horas (ou com as horas da janela). Rode a checagem em cada tabela-dia coberta pela consulta
original; com wildcard, acrescente `_TABLE_SUFFIX AS dia` ao SELECT e ao GROUP BY.

Recuperar issue apagada (título e corpo; comentários em `IssueCommentEvent`, `$.comment.body`):

```sql
SELECT created_at, actor.login AS actor_login, JSON_EXTRACT_SCALAR(payload, '$.action') AS action,
  JSON_EXTRACT_SCALAR(payload, '$.issue.number') AS issue_number,
  JSON_EXTRACT_SCALAR(payload, '$.issue.title') AS title, JSON_EXTRACT_SCALAR(payload, '$.issue.body') AS body
FROM `githubarchive.day.20250713`
WHERE repo.name = 'owner/repo' AND type = 'IssuesEvent'
ORDER BY created_at
```

Ciclo de vida de tag ou branch apagada (trocar `'tag'` por `'branch'`):

```sql
SELECT type, created_at, actor.login AS actor_login,
  JSON_EXTRACT_SCALAR(payload, '$.ref') AS ref_name, JSON_EXTRACT_SCALAR(payload, '$.ref_type') AS ref_type
FROM `githubarchive.day.20250713`
WHERE repo.name = 'owner/repo' AND type IN ('CreateEvent', 'DeleteEvent')
  AND JSON_EXTRACT_SCALAR(payload, '$.ref_type') = 'tag'
ORDER BY created_at
```

Tag apagada e recriada, ou criada num dia e apagada em outro: troque a tabela-dia por um intervalo
(`githubarchive.day.202507*`, ou a tabela mensal) e acrescente `AND JSON_EXTRACT_SCALAR(payload, '$.ref')
= '<tag>'`. Cada par criação/deleção é um ciclo; registre uma evidência por evento, com a tabela de
origem (`_TABLE_SUFFIX`). O GH Archive não guarda o SHA para o qual a tag apontava: busque-o em
`ReleaseEvent`, em página arquivada da tag ou em fork.

A janela entre `CreateEvent` e `DeleteEvent` delimita quando a ref existiu.

Commits de branch ou repositório apagado (SHAs, mensagens e autor declarado ficam no `PushEvent`):

```sql
SELECT created_at, actor.login AS pusher, JSON_EXTRACT_SCALAR(payload, '$.ref') AS branch_ref,
  JSON_EXTRACT_SCALAR(c, '$.sha') AS commit_sha, JSON_EXTRACT_SCALAR(c, '$.message') AS commit_message,
  JSON_EXTRACT_SCALAR(c, '$.author.name') AS author_name, JSON_EXTRACT_SCALAR(c, '$.author.email') AS author_email
FROM `githubarchive.day.202506*`,
     UNNEST(JSON_EXTRACT_ARRAY(payload, '$.commits')) AS c
WHERE repo.name = 'threat-actor/staging-repo' AND type = 'PushEvent'
ORDER BY created_at
```

Para repositório apagado, procure também o `CreateEvent` (data de criação) do ator. Os SHAs
recuperados servem para buscar o conteúdo em forks (GitHub API), em outros branches ou em arquivos externos
(Software Heritage etc.).

Force-push ("commit apagado"): `PushEvent` com zero commits; o `before` é o SHA sobrescrito:

```sql
SELECT created_at, actor.login AS actor_login, repo.name AS repo_name,
  JSON_EXTRACT_SCALAR(payload, '$.before') AS deleted_sha,
  JSON_EXTRACT_SCALAR(payload, '$.head') AS current_head, JSON_EXTRACT_SCALAR(payload, '$.ref') AS branch
FROM `githubarchive.day.202506*`
WHERE repo.name = 'org/repository'      -- ou repo.name LIKE 'org/%' (bem mais caro)
  AND type = 'PushEvent' AND JSON_EXTRACT_SCALAR(payload, '$.size') = '0'
ORDER BY created_at
```

Em dados posteriores a 07/10/2025, sem
`$.size`, selecione `before`/`head` de todos os `PushEvent` do repositório e teste se `before` é
ancestral de `head` (GitHub API: `compare`, status `diverged`/`behind`; ou git local: `git merge-base
--is-ancestor`); não ancestral = histórico reescrito.

O force-push de zero commit dá cobertura de 100% dos commits "apagados" desse jeito (contra força
bruta de prefixos de 4 hex) e é a impressão digital de reescrita de histórico. Usos: varrer os SHAs
recuperados atrás de segredos, datar quando o segredo entrou e quando foi "escondido", atribuir quem
fez o force-push, provar a janela de exposição para notificação de vazamento. Varredura de uma organização inteira sem
`repo.name` é cara: só com a confirmação de custo do `SKILL.md`.

## Automação × uso direto da API

Para commit suspeito sob conta de automação. É argumento por ausência, então só vale se o feed traz o
tipo de evento: a lista oficial de tipos da Events API não inclui eventos de workflow, e o arquivo pode
nunca tê-los para o repositório. Por isso o passo 0 vem antes.

```sql
-- Passo 0: o feed carrega eventos de workflow para este repo? (dry-run antes; custa centavos)
SELECT DISTINCT type FROM `githubarchive.day.20250713` WHERE repo.name = 'org/repository';

-- Passo 1: eventos de workflow na janela suspeita (±5–10 min do push)
SELECT type, created_at, actor.login AS actor_login,
  JSON_EXTRACT_SCALAR(payload, '$.workflow_run.name') AS workflow_name,
  JSON_EXTRACT_SCALAR(payload, '$.workflow_run.head_sha') AS commit_sha,
  JSON_EXTRACT_SCALAR(payload, '$.workflow_run.conclusion') AS conclusion
FROM `githubarchive.day.20250713`
WHERE repo.name = 'org/repository' AND type IN ('WorkflowRunEvent', 'WorkflowJobEvent')
  AND created_at BETWEEN '2025-07-13T20:25:00Z' AND '2025-07-13T20:35:00Z'
ORDER BY created_at;

-- Passo 2: linha de base — horários normais de workflow da conta de automação no dia
SELECT type, created_at, actor.login AS actor_login,
  JSON_EXTRACT_SCALAR(payload, '$.workflow_run.name') AS workflow_name
FROM `githubarchive.day.20250713`
WHERE repo.name = 'org/repository' AND actor.login = 'automation-account'
  AND type = 'WorkflowRunEvent'
ORDER BY created_at;
```

Forma esperada do resultado:

```
Workflow legítimo:
2025-07-13 20:30:15 UTC | WorkflowRunEvent | deploy-automation      | requested
2025-07-13 20:30:24 UTC | PushEvent        | <conta-de-automacao>   | refs/heads/main
2025-07-13 20:31:08 UTC | WorkflowRunEvent | deploy-automation      | completed

Uso direto da API:
2025-07-13 20:30:24 UTC | PushEvent | <conta-de-automacao> | refs/heads/main
[NENHUM EVENTO DE WORKFLOW NA JANELA DE ±10 MIN]
```

Compare também a contagem e o agrupamento de horários da linha de base. Veredito na tabela do `SKILL.md`. (Cada
consulta acima vai num arquivo `.sql` próprio: dry-run, execução, registro.)

## Problemas comuns

Zero linhas para evento conhecido → conferir intervalo (arquivo começa em
12/02/2011), fuso (tudo em UTC), grafia exata do `actor.login` (comparação sensível a maiúsculas) e
atraso de até 1 h na ingestão. `JSON_EXTRACT_SCALAR` devolvendo `NULL` → o campo não existe naquele
tipo de evento ou o caminho é um objeto (use `JSON_EXTRACT` para inspecionar; veja o `payload` bruto de
uma linha). Erro de permissão → papel `BigQuery Job User` no projeto, caminho da chave, API ativada. Consulta passa
da franquia gratuita → tabelas diárias em vez de wildcard, filtro de data
(`created_at >= '2025-06-01' AND created_at < '2025-07-01'`), só as colunas necessárias, tabelas
`month` para buscas amplas. Lenta ou estourando tempo → filtro `repo.name`, datas específicas,
tabelas mensais para longo prazo, ou dividir por data e rodar em paralelo. Teto
`--maximum_bytes_billed` disparou → refazer o dry-run e ajustar o teto.
