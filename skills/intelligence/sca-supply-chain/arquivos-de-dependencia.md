# Arquivos de dependência por ecossistema

Serve aos passos 1 e 2 da seção 3.1 (Inventário de dependências) do `SKILL.md`: quais manifests e
lockfiles procurar e os comandos de busca. Estado: `não verificado` na revisão de 2026-11-26 (comando sem
execução registrada).

| Ecossistema | Arquivos |
|---|---|
| Python | `requirements*.txt`, `pyproject.toml`, `Pipfile`, `Pipfile.lock`, `poetry.lock`, `uv.lock`, `setup.cfg` |
| Node.js | `package.json`, `package-lock.json`, `yarn.lock`, `pnpm-lock.yaml` |
| Java | `pom.xml`, `build.gradle(.kts)`, `gradle.lockfile`, `gradle/libs.versions.toml` |
| Rust | `Cargo.toml`, `Cargo.lock` |
| Go | `go.mod`, `go.sum` |
| Ruby | `Gemfile`, `Gemfile.lock` |
| .NET | `*.csproj`, `Directory.Packages.props`, lockfile do NuGet |
| PHP | `composer.json`, `composer.lock` |
| C/C++ | `vcpkg.json`, `conanfile.txt/.py`, `conan.lock`, `CMakeLists.txt` (FetchContent) |

```bash
git ls-files | rg -i '(requirements.*\.txt|pyproject\.toml|Pipfile|poetry\.lock|uv\.lock|package(-lock)?\.json|yarn\.lock|pnpm-lock\.yaml|shrinkwrap\.json|pom\.xml|(build|settings)\.gradle|gradle\.lockfile|libs\.versions\.toml|Cargo\.(toml|lock)|go\.(mod|sum)|Gemfile|composer\.(json|lock)|\.(cs|fs|vb)proj$|Directory\.(Packages|Build)\.props|packages\.config|packages\.lock\.json|vcpkg\.json|conan|CMakeLists\.txt|Chart\.(yaml|lock)|\.gitmodules|pre-commit-config|compose.*\.ya?ml|\.gitlab-ci\.yml)'
```

Passo 2, instalações inline fora dos manifests (`--hidden` é obrigatório: ver o motivo no `SKILL.md`):

```bash
rg --hidden -n -e '(pip3?|pipx|uv pip) install' -e '(apt|apt-get|yum|dnf|apk) (install|add)' \
   -e '(npm|yarn|pnpm) (install|add|i) ' -e 'npx |cargo install|gem install|go install' \
   --glob 'Dockerfile*' --glob 'Containerfile*' --glob '*.sh' --glob '.github/workflows/*.y*ml' \
   --glob '*devcontainer.json' --glob '!.git' .
```
