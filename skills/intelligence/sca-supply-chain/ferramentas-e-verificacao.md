# Ferramentas e estado de verificação

Serve à preparação, antes do passo 2 do `SKILL.md`.

| Ferramenta | Uso |
|---|---|
| `osv-scanner` | lockfiles, diretórios e imagens contra o OSV |
| `pip-audit` | requirements ou ambiente Python |
| `npm audit` | árvore npm; `npm audit signatures` para assinaturas e provenance |
| `trivy` | diretório, imagem, SBOM |
| `syft` | gera SBOM (CycloneDX, SPDX) de diretório ou imagem |
| `grype` | casa SBOM, diretório ou imagem com a base de vulnerabilidades |
| `rg`, `git`, `jq` | busca de imports, histórico, filtro de JSON |
| `curl` | API do OSV e registries |
| `gh` | verificação de attestations |

Instalação: `pipx install pip-audit`; as demais pelos releases oficiais de cada projeto ou pelo
gerenciador do sistema. Atualize a base do `grype` antes de usar (`grype db update`).

## Estado por ferramenta (2026-11-27)

- Conferido contra `--help`, sem execução contra alvo, em Kali Rolling: `npm` 12.2.0, `pip` 26.2.2, `rg`
  15.2.0, `git` 2.53.0, `curl` 8.22.0, `jq` 1.8.2, `tar` 1.35, `unzip` 6.00.
- Não instalado no sistema de conferência: `osv-scanner`, `pip-audit`, `trivy`, `syft`, `grype`, `gh`,
  `cargo`.
- `não verificado`: os comandos dessas ferramentas (em particular a sintaxe do `osv-scanner`, que mudou
  entre a v1 e a v2, e o formato do JSON de saída usado nos filtros `jq`), e as respostas das APIs do OSV
  e do PyPI.

Em outro sistema ou versão, confira `--help` antes de usar.
