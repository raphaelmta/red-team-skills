# Correção e verificação: comandos

Serve aos passos 7 e 8 do `SKILL.md`. Os gates (autorização de escrita, major só com revisão, não editar
fixtures, supressão não é correção) estão lá. Estado: `não verificado` em 2026-11-27.

## Comparar exposição entre versões

```bash
# coordenada por versão, sem lockfile do candidato
for v in <atual> <candidata-1> <candidata-2>; do
  echo "== $v"
  curl -s -X POST https://api.osv.dev/v1/query \
    -d "{\"package\":{\"name\":\"<pacote>\",\"ecosystem\":\"<ecossistema>\"},\"version\":\"$v\"}" \
    | jq -r '.vulns[]? | [.id, (.aliases // [] | join(","))] | @tsv'
done
```

Anote, para cada candidata: advisories resolvidos, remanescentes e introduzidos. Candidata não consultada
fica "não verificada".

## Ferramentas que propõem a mudança

Rode numa cópia ou num branch próprio e revise o diff. As duas formas abaixo não alteram arquivos:

```bash
pip-audit -r requirements.txt --fix --dry-run
npm audit fix --dry-run --json
```

Sem `--dry-run`, `npm audit fix` reescreve `package.json` e o lockfile; desfaz-se com `git checkout --
package.json package-lock.json`. `--force` aceita mudança fora da faixa declarada, inclusive major.

## Reconstruir para verificar

Em cópia temporária ou container sem credenciais, sem scripts de instalação:

```bash
npm ci --ignore-scripts
pip install --require-hashes --only-binary=:all: -r requirements.txt --target ./_verif
syft scan dir:. -o cyclonedx-json=sbom-depois.cdx.json
osv-scanner scan source -L package-lock.json --format json > osv-depois.json
```

Compare antes e depois por identidade de pacote:

```bash
jq -r '.results[].packages[] | .package as $p | .vulnerabilities[]? | [$p.name,$p.version,.id] | @tsv' osv-antes.json | sort > antes.tsv
jq -r '.results[].packages[] | .package as $p | .vulnerabilities[]? | [$p.name,$p.version,.id] | @tsv' osv-depois.json | sort > depois.tsv
comm -23 antes.tsv depois.tsv     # sumiram: só é "resolvido" se o pacote continua listado e a consulta respondeu
comm -13 antes.tsv depois.tsv     # novos
```

## Corte em CI

```bash
npm audit --audit-level=high
trivy fs --scanners vuln --severity HIGH,CRITICAL --exit-code 1 .
grype sbom:./sbom.cdx.json --fail-on high
```

O corte também falha com cobertura incompleta, senão "zero achados" esconde pacotes não checados. Em PR,
escaneie a base e o resultado do merge e reprove só os achados novos acima do corte.
