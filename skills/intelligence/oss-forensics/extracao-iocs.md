# Extração de IOCs de relatório de terceiro

Serve ao passo 8 do `SKILL.md`. As regras estão lá: baixar só o relatório, link para outro domínio vira
IOC e não é seguido, IOC é alvo de coleta e não prova. Estado: opções de `grep`, `sed` e `curl`
conferidas contra `--help` em 2026-11-27.

```bash
curl -sL "https://vendor.example/report" -o vendor-report.html
grep -oE '\b[0-9a-fA-F]{40}\b' vendor-report.html | sort -u                       # COMMIT_SHA (completo)
grep -oE '\b[0-9a-f]{7,12}\b' vendor-report.html | sort -u                        # candidatos a SHA curto: confira no contexto
grep -oE '[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}' vendor-report.html | sort -u   # EMAIL
grep -oE '\b([0-9]{1,3}\.){3}[0-9]{1,3}\b' vendor-report.html | sort -u           # IP_ADDRESS
grep -oE 'github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]*[A-Za-z0-9_-]' vendor-report.html \
  | sed 's/\.git$//' | sort -u                     # REPOSITORY (sem pontuação final nem .git)
```

Os demais tipos (USERNAME, FILE_PATH, FILE_HASH, CODE_SNIPPET, TAG_NAME, BRANCH_NAME,
WORKFLOW_NAME, DOMAIN, URL, API_KEY, SECRET) saem da leitura do texto.
