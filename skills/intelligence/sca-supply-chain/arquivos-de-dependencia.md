# Inventário: arquivos de dependência, instalações inline e SBOM

Serve ao passo 2 do `SKILL.md`. O gate de saída do inventário e a regra de não executar código do alvo
estão lá. Estado: `não verificado` em 2026-11-27 (comandos sem execução registrada; `syft` não
instalado no sistema de conferência).

## Arquivos por ecossistema

| Ecossistema | Arquivos |
|---|---|
| Python | `requirements*.txt`, `pyproject.toml`, `Pipfile`, `Pipfile.lock`, `poetry.lock`, `uv.lock`, `setup.cfg` |
| Node.js | `package.json`, `package-lock.json`, `yarn.lock`, `pnpm-lock.yaml` |
| Java | `pom.xml`, `build.gradle(.kts)`, `gradle.lockfile`, `gradle/libs.versions.toml` |
| Rust | `Cargo.toml`, `Cargo.lock` |
| Go | `go.mod`, `go.sum` |
| Ruby | `Gemfile`, `Gemfile.lock` |
| .NET | `*.csproj`, `Directory.Packages.props`, `packages.lock.json` |
| PHP | `composer.json`, `composer.lock` |
| C/C++ | `vcpkg.json`, `conanfile.txt/.py`, `conan.lock`, `CMakeLists.txt` (FetchContent) |

```bash
git ls-files | rg -i '(requirements.*\.txt|pyproject\.toml|Pipfile|poetry\.lock|uv\.lock|package(-lock)?\.json|yarn\.lock|pnpm-lock\.yaml|shrinkwrap\.json|pom\.xml|(build|settings)\.gradle|gradle\.lockfile|libs\.versions\.toml|Cargo\.(toml|lock)|go\.(mod|sum)|Gemfile|composer\.(json|lock)|\.(cs|fs|vb)proj$|Directory\.(Packages|Build)\.props|packages\.config|packages\.lock\.json|vcpkg\.json|conan|CMakeLists\.txt|Chart\.(yaml|lock)|\.gitmodules|pre-commit-config|compose.*\.ya?ml|\.gitlab-ci\.yml)'
```

## Instalações fora dos manifests

`--hidden` é obrigatório: sem ele o `rg` pula `.github/` e `.devcontainer/`.

```bash
rg --hidden -n -e '(pip3?|pipx|uv pip) install' -e '(apt|apt-get|yum|dnf|apk) (install|add)' \
   -e '(npm|yarn|pnpm) (install|add|i) ' -e 'npx |cargo install|gem install|go install|brew install' \
   --glob 'Dockerfile*' --glob 'Containerfile*' --glob '*.sh' --glob '.github/workflows/*.y*ml' \
   --glob '*devcontainer.json' --glob '!.git' .

rg --hidden -n -e '^\s*FROM\s' -e '^\s*image:\s' --glob 'Dockerfile*' --glob '*.y*ml' --glob '!.git' .   # imagens base
```

Linha comentada (`# pkg==1.0`) não é dependência.

## SBOM

```bash
syft scan dir:. -o cyclonedx-json=sbom.cdx.json -o spdx-json=sbom.spdx.json
syft scan <imagem>:<tag> -o cyclonedx-json=sbom-imagem.cdx.json
```

## Sem lockfile: resolver sem executar

Numa cópia temporária do projeto:

```bash
pip install --dry-run --only-binary=:all: --report resolved.json -r requirements.txt
npm install --package-lock-only --ignore-scripts
```

`--only-binary=:all:` impede o pip de rodar o backend de build de um sdist; dependência que só existe
como sdist faz a resolução falhar, e então as transitivas ficam como confiança baixa. Dependências
declaradas dentro de `setup.py` exigiriam executar o script: peça ou derive metadado declarativo.
