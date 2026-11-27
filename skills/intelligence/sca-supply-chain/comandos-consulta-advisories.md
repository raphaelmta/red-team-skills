# Consulta de advisories e alcançabilidade: comandos

Serve aos passos 3 e 4 do `SKILL.md`. Os gates (contagem de cobertura, deduplicação, conferência de
`sem uso`) estão lá. Estado: `não verificado` em 2026-11-27; os scanners não estavam instalados no
sistema de conferência e as formas abaixo vêm da documentação. Confira o `--help` da versão instalada.

## Scanners

```bash
# osv-scanner (v2: subcomando "scan source"; na v1 as mesmas opções vão direto em "osv-scanner")
osv-scanner scan source -r ./projeto/
osv-scanner scan source -L package-lock.json --format json > osv.json
osv-scanner scan image <imagem>:<tag>

# pip-audit
pip-audit -r requirements.txt -f json -s osv
pip-audit -r requirements.txt --require-hashes --disable-pip     # audita sem resolver nada novo

# npm audit (envia a árvore ao registry)
npm audit --json
npm audit --omit=dev --audit-level=high

# trivy
trivy fs --scanners vuln ./projeto
trivy image <imagem>:<tag>

# grype, a partir do SBOM
grype db update
grype sbom:./sbom.cdx.json -o json --by-cve
```

Arquivos de ignore do próprio projeto (`.osv-scanner.toml`, `.trivyignore`, configuração do grype) são
lidos por padrão por alguns scanners: liste-os antes e, em alvo não confiável, rode sem eles.

## API do OSV

```bash
curl -s -X POST https://api.osv.dev/v1/query \
  -d '{"package":{"name":"jinja2","ecosystem":"PyPI"},"version":"2.4.1"}' | jq '.vulns[]? | {id, aliases}'
curl -s https://api.osv.dev/v1/vulns/<ID> | jq '{id, aliases, summary, affected}'
# vários de uma vez: POST /v1/querybatch com {"queries":[...]}
```

`affected[].ranges` dá as versões afetadas e a corrigida; `affected[].ecosystem_specific`, quando existe,
lista funções ou símbolos afetados.

Resposta vazia (`{}`) de um ecossistema que o OSV cobre conta como checado sem achado; erro HTTP, timeout
ou ecossistema não coberto conta como indisponível.

## Triar um alerta existente

```bash
jq -r '.vulnerabilities | to_entries[] | [.key, .value.severity, .value.range, (.value.via|map(if type=="object" then .url else . end)|join(","))] | @tsv' npm-audit.json
npm ls <pacote>                              # versão resolvida e quem a puxa
jq -r '.packages | to_entries[] | select(.key|endswith("node_modules/<pacote>")) | [.key,.value.version] | @tsv' package-lock.json
```

Para alerta de outra origem, o mesmo roteiro: extrair ID e aliases, pacote, faixa; confirmar no lockfile a
versão resolvida; consultar o ID no OSV para deduplicar.

## Nome de importação (Python)

```bash
pip show -f <pacote> | sed -n '/^Files:/,$p' | head          # com o pacote instalado
unzip -p <arquivo>.whl '*.dist-info/RECORD' | cut -d, -f1 | cut -d/ -f1 | sort -u   # sem instalar
```

## Imports e quem puxa a transitiva

```bash
rg -n -e '^\s*(import|from)\s+yaml\b' --glob '!**/tests/**' --glob '!**/test_*' -t py
rg -n -e "require\(['\"]lodash['\"]\)" -e "from ['\"]lodash" --glob '!**/test/**' --glob '!node_modules'
rg -n '\bnome_da_funcao\s*\('

npm ls <pacote>
pip show <pacote>            # campo Required-by
cargo tree -i <crate>
go mod why -m <módulo>
```
