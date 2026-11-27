# Sinais de supply chain: comandos e o que olhar

Serve ao passo 5 do `SKILL.md`. As regras (nada do pacote é executado, typosquat só com decisão humana,
tabela de vereditos) estão lá. Estado: `não verificado` em 2026-11-27, exceto `tar`, `unzip`, `curl`,
`jq` e `rg` (conferidos contra `--help`).

## Metadados de registry

```bash
curl -s https://pypi.org/pypi/<pacote>/json \
  | jq '{info: (.info | {summary, home_page, project_urls, yanked}), versoes: (.releases | keys | length)}'
npm view <pacote> time maintainers repository.url scripts deprecated
```

Compare com o pacote popular de nome próximo: repositório, mantenedores, data da primeira versão, número
de versões. Para dependência interna, veja se o nome existe no registry público e qual índice o
gerenciador consulta primeiro.

## Inspecionar sem executar

```bash
# PyPI: pegue a URL do arquivo e baixe direto
curl -s https://pypi.org/pypi/<pacote>/<versão>/json | jq -r '.urls[] | [.packagetype,.url,.digests.sha256] | @tsv'
curl -sO <url-do-arquivo>
sha256sum <arquivo>
tar tzf <arquivo>.tar.gz          # sdist
unzip -l <arquivo>.whl            # wheel

# npm: baixa o tarball sem instalar nem rodar scripts do pacote
npm pack <pacote>@<versão>
tar tzf <pacote>-<versão>.tgz
```

Extraia em diretório novo e vazio e só leia. Em npm, olhe `scripts.preinstall`, `install` e
`postinstall` do `package.json` e os arquivos que eles citam; em sdist Python, o `setup.py` e o backend de
build. Procure rede, `curl | sh`, leitura de variáveis de ambiente e de arquivos de credencial,
ofuscação.

## Pin e integridade

```bash
pip install --require-hashes --dry-run -r requirements.txt    # falha se faltar pin exato ou hash
npm audit signatures                                           # assinaturas e provenance do registry
sha256sum --check <arquivo-de-hashes>                          # binário baixado em CI
```

Binário baixado em script ou CI precisa de versão e SHA-256 fixados juntos.

## GitHub Actions e CI

```bash
# ações de terceiros que não estão fixadas por SHA completo
rg -n 'uses:\s*[^./][^@\s]+@' .github/workflows | rg -v '@[0-9a-f]{40}\b'
rg -n 'pull_request_target|\$\{\{\s*github\.event\.' .github/workflows
rg -n '^\s*permissions:' .github/workflows
```

Confira que o SHA pertence ao repositório da ação e não a um fork. Revise permissões do token, gatilho
`pull_request_target` e blocos `run:` que interpolam campos do evento.

```bash
gh attestation verify <arquivo> --repo <dono/repo>
```

Compare o digest do artefato verificado com o que será usado: attestation de uma versão antiga não
descreve a atual.

## Deprecação e remoção

Aviso de deprecação em npm só é aceito como inofensivo com o texto e a data registrados e revisão
humana; texto novo, remoção do registry ou advisory de malware voltam para revisão.
