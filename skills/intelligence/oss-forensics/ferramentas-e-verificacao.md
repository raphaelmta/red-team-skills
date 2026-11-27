# Ferramentas e estado de verificação

Serve ao passo 1 do `SKILL.md`.

| Ferramenta | Uso |
|---|---|
| `bq` e `gcloud` (Google Cloud SDK) | SQL no GH Archive, com `--dry_run` e teto de bytes; `gcloud` ativa a credencial |
| `gh api` ou `curl` com `jq` | GitHub REST: commits, PRs, issues, tags, forks, `compare`, `.patch` |
| `git` | clone espelho, `fetch` de SHA, ancestralidade, autor × committer |
| APIs CDX e Availability do Wayback | listar e abrir snapshots de páginas do GitHub |
| `trufflehog` | procurar segredos em commits recuperados, sempre com `--no-verification` |

Pré-requisito do passo 1:

```bash
bq --project_id=MEU_PROJETO query --use_legacy_sql=false --dry_run 'SELECT 1'
gh auth status
```

## Estado por ferramenta (2026-11-27)

- Conferido contra `--help`, sem execução contra alvo, em Kali Rolling: `git` 2.53.0, `curl` 8.22.0, `jq`
  1.8.2, `grep` 3.12, `sed` 4.9.
- Não instalado no sistema de conferência: `bq`, `gcloud`, `gh`, `trufflehog`.
- `não verificado`: os comandos dessas ferramentas, todo o SQL dos recursos, as respostas das APIs do
  GitHub e do Wayback, o papel mínimo do BigQuery (lido da documentação de papéis, não exercitado) e as
  observações sobre horas sem eventos de um tipo no GH Archive (sem saída guardada).

Em outro sistema ou versão, confira `--help` antes de usar.
