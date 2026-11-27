# Comandos de consulta de advisories

Serve à seção 3.2 (Consulta de vulnerabilidades) do `SKILL.md`, à priorização da 3.4, à comparação de
versões da 3.6 e à reconsulta da 3.7. Os cuidados e o gate de saída continuam no `SKILL.md`. Estado: `não verificado` na
revisão de 2026-11-26 (sem execução registrada); confira o `--help` da versão instalada de cada
ferramenta antes de usar.

Fonte primária é o OSV.dev. Comandos por ferramenta:

```bash
# osv-scanner: varredura recursiva (scan de fonte é o padrão), lockfile único, imagem, JSON
osv-scanner scan -r ./projeto/
osv-scanner scan -L package-lock.json --format json --output-file osv.json
osv-scanner scan image minha-imagem:tag          # a tag é obrigatória

# pip-audit: requirements, JSON, fonte OSV em vez da padrão (pypi)
pip-audit -r requirements.txt
pip-audit -r requirements.txt -f json -s osv

# npm audit: árvore resolvida; só produção; falha a partir de um nível
npm audit --json
npm audit --omit=dev --audit-level=high

# trivy: diretório (vuln + secret por padrão) e imagem
trivy fs ./projeto
trivy fs --scanners vuln --severity HIGH,CRITICAL --ignore-unfixed ./projeto
trivy image --severity HIGH,CRITICAL minha-imagem:tag

# syft + grype: SBOM como entrada, ou diretório
grype db update
grype sbom:./sbom.cdx.json
grype dir:./projeto -o json --by-cve
```

Consulta manual à API do OSV (uma coordenada; ou `/v1/querybatch` com `{"queries":[...]}`):

```bash
curl -s -X POST https://api.osv.dev/v1/query \
  -d '{"package":{"name":"jinja2","ecosystem":"PyPI"},"version":"2.4.1"}' | jq '.vulns[]? | {id, aliases}'
curl -s https://api.osv.dev/v1/vulns/GHSA-xxxx-xxxx-xxxx | jq '{id, aliases, summary, affected}'
```

## Sinais de priorização (seção 3.4)

CISA KEV, se a CVE está no catálogo de vulnerabilidades exploradas:

```bash
curl -s https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json \
  | jq -r '.vulnerabilities[] | select(.cveID=="CVE-2021-44228") | [.cveID,.dateAdded,.knownRansomwareCampaignUse,.requiredAction] | @tsv'
```

EPSS (FIRST), aceita lista de CVEs separados por vírgula:

```bash
curl -s 'https://api.first.org/data/v1/epss?cve=CVE-2021-44228,CVE-2022-22965' | jq '.data[] | {cve,epss,percentile}'
```
