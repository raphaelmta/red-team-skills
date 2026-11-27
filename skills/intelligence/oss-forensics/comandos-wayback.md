# Comandos do Wayback Machine

Serve à Fase 2c do `SKILL.md`. A raia (só `web.archive.org`/`archive.org`) e o que registrar continuam
no `SKILL.md`. Estado: `não verificado` na revisão de 2026-11-26 (sem execução registrada nesta revisão; confira
`--help` e a documentação atual antes de usar).

Arquiva **páginas**, não repositórios: não dá para clonar nem reconstruir o histórico completo; só
volta o que foi rastreado. Recupera bem: README e descrição, issues e PRs (Archive Team prioriza
desde 2020; a aba "Files changed" costuma falhar), wiki, notas de release, metadados da home, SHAs em
páginas de lista de commits, página de forks. Não recupera: repositório privado, conteúdo autenticado,
histórico git completo; `raw.githubusercontent.com` e binários raramente estão arquivados.

URLs úteis: `github.com/{o}/{r}`, `/commits/{branch}`, `/commit/{sha}`, `/network/members`,
`/blob/{branch}/{path}`, `/tree/{branch}/{dir}`, `/pull/{n}`, `/pull/{n}/files`, `/issues/{n}`,
`/issues?state=all`, `/pulls?state=all`, `/wiki/{page}`, `/releases/tag/{tag}`.

```bash
# Snapshot mais próximo de uma data (timestamp 1–14 dígitos AAAAMMDDhhmmss)
curl -s "https://archive.org/wayback/available?url=github.com/OWNER/REPO&timestamp=20250713" | jq .archived_snapshots.closest

# Todas as URLs arquivadas do repo (url terminando em /* = matchType=prefix)
curl -s "https://web.archive.org/cdx/search/cdx?url=github.com/OWNER/REPO/*&output=json&collapse=urlkey" > cdx-repo.json

# Issues/PRs com captura 200, uma por dia, num intervalo
curl -s "https://web.archive.org/cdx/search/cdx?url=github.com/OWNER/REPO/issues/123*&output=json&filter=statuscode:200&collapse=timestamp:8&from=2025&to=2025"

# Página de forks de um repo apagado
curl -s "https://web.archive.org/cdx/search/cdx?url=github.com/OWNER/REPO/network/members&output=json"

# Abrir um snapshot
curl -s "https://web.archive.org/web/TIMESTAMP/https://github.com/OWNER/REPO/issues/123" -o snap-issue-123.html

# Todas as versões de um arquivo
pip install waybackpack
waybackpack "https://github.com/OWNER/REPO/blob/main/README.md" -d wayback-readme
```

Campos do CDX: `urlkey, timestamp, original, mimetype, statuscode, digest, length`. Sem resultado:
tentar wildcard, tirar `filter=statuscode:200`, conferir grafia (sem barra final). Página quebrada
(GitHub moderno é muito JS): extrair o texto do HTML; snapshots pré-2020 são mais simples. Limite
não documentado (~100 req/min): espaçar 1–2 s e recuar em HTTP 429.
