# Ferramentas essenciais

Serve à seção 2 do `SKILL.md`: qual ferramenta atende a qual frente da Fase 2.

| Ferramenta | Uso |
|---|---|
| `bq` + `gcloud` (Google Cloud SDK) | SQL no GH Archive com `--dry_run` e teto de bytes; `gcloud` autentica |
| `gh api` / `curl` + `jq` | GitHub REST API (commits, PRs, issues, tags, forks, compare) e `.patch` de commit |
| `git` | Clone espelho, `fetch` de SHA específico, `fsck` de inalcançáveis, `reflog`, autor × committer |
| Wayback CDX API / Availability API | Listar e acessar snapshots de páginas do GitHub |
| `waybackpack` (pip) | Baixar todas as versões arquivadas de uma URL |
| TruffleHog | Procurar segredos em commits recuperados |
| `force-push-scanner` (Truffle Security) | Varredura de force-pushes de zero commit de uma organização inteira |
