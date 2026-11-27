# Comandos do Wayback Machine

Serve ao passo 6 do `SKILL.md`. Os domínios permitidos e o critério de verificação (200 e `digest`)
estão lá. Estado: `não verificado` em 2026-11-27 (respostas das APIs não exercitadas).

Recupera bem: README e descrição, issues e PRs, wiki, notas de release, SHAs em páginas de lista de
commits, página de forks. Não recupera: repositório privado, conteúdo autenticado, histórico git.

URLs úteis: `github.com/{o}/{r}`, `/commits/{branch}`, `/commit/{sha}`, `/network/members`,
`/blob/{branch}/{path}`, `/pull/{n}`, `/issues/{n}`, `/issues?state=all`, `/wiki/{page}`,
`/releases/tag/{tag}`.

```bash
# Snapshot mais próximo de uma data (timestamp AAAAMMDDhhmmss, 1 a 14 dígitos)
curl -s "https://archive.org/wayback/available?url=github.com/OWNER/REPO&timestamp=20250713" | jq .archived_snapshots.closest

# Todas as URLs arquivadas do repositório
curl -s "https://web.archive.org/cdx/search/cdx?url=github.com/OWNER/REPO/*&output=json&collapse=urlkey" > cdx-repo.json

# Capturas 200 de uma issue, uma por dia, num intervalo
curl -s "https://web.archive.org/cdx/search/cdx?url=github.com/OWNER/REPO/issues/123*&output=json&filter=statuscode:200&collapse=timestamp:8&from=2025&to=2025"

# Página de forks de um repositório apagado
curl -s "https://web.archive.org/cdx/search/cdx?url=github.com/OWNER/REPO/network/members&output=json"

# Baixar um snapshot (id_ devolve o conteúdo original, sem a barra do arquivo)
curl -s "https://web.archive.org/web/TIMESTAMPid_/https://github.com/OWNER/REPO/issues/123" -o snap-issue-123.html
```

Campos do CDX: `urlkey, timestamp, original, mimetype, statuscode, digest, length`. Registre `original`,
`timestamp` e `digest` de cada snapshot usado: a verificação reconsulta o CDX da mesma URL e compara o
`digest` daquele `timestamp`.

Sem resultado: tente o prefixo com `*`, tire o filtro de status, confira a grafia. Página moderna do
GitHub depende de JavaScript: extraia o texto do HTML. Espace as chamadas em 1 a 2 segundos e recue em
HTTP 429.
