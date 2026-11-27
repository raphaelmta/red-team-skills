# Extração de IOCs de relatório de fornecedor

Serve à Fase 2e do `SKILL.md`. Regra que continua lá: baixar somente o relatório; link para outro
domínio vira IOC do tipo URL e não é seguido; IOC é alvo de coleta, não prova. Estado: `não verificado` na revisão de 2026-11-26 (sem execução registrada nesta revisão; confira
`--help` e a documentação atual antes de usar).

```bash
curl -sL "https://vendor.example/report" -o vendor-report.html
grep -oE '\b[0-9a-fA-F]{40}\b' vendor-report.html | sort -u                       # COMMIT_SHA
grep -oE '[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}' vendor-report.html | sort -u   # EMAIL
grep -oE '\b([0-9]{1,3}\.){3}[0-9]{1,3}\b' vendor-report.html | sort -u           # IP_ADDRESS
grep -oE 'github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]*[A-Za-z0-9_-]' vendor-report.html \
  | sed 's/\.git$//' | sort -u                     # REPOSITORY (sem pontuação final nem .git)
```

Os demais tipos (USERNAME, FILE_PATH, FILE_HASH, CODE_SNIPPET, TAG_NAME, BRANCH_NAME,
WORKFLOW_NAME, DOMAIN, URL, API_KEY, SECRET) saem da leitura do texto.
