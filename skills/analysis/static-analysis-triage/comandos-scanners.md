# Comandos e ressalvas por scanner

Instalação, comandos, flags e ressalvas de cada scanner. Quando rodar cada um, o que conta como cobertura e as regras de build e de rede estão no `SKILL.md`.

## Estado de verificação por ferramenta (2026-11-26)

- `conferido` (opções batem com `--help`, sem execução contra alvo), em Kali Rolling: `semgrep` 1.186.0 (inclusive os padrões de `--timeout` e `--max-target-bytes`), `codeql` 2.27.5, `jq` 1.8.2 (só `-s`), `gcc` 16.2.0 (`-fanalyzer`), `clang` 21.1.8 (`--analyze`), `rg` 15.2.0, `nm`/`readelf` (binutils 2.47.50).
- `não instalado` no sistema de conferência: `spatch` (Coccinelle), `joern`/`joern-scan`.
- `não verificado`: os anteriores, os filtros `jq`, os pacotes `p/...` do registry, o download de regras para uso offline e as suites `.qls` (nada foi executado).
- No `codeql` 2.27.5 o `--help` lista `--build-mode=none` para C#, Java, JavaScript/TypeScript, Python e Ruby, e não para C e C++.

Em outro sistema ou versão, confira `--help` antes de usar.

## Ferramentas e instalação

| Ferramenta | Uso | Instalação |
|---|---|---|
| `semgrep` | Pattern/taint multi-linguagem, rápido, sem build | `pip install semgrep` (ou `pipx install semgrep`) |
| `codeql` (CLI) | Banco de dados + queries de dataflow interprocedural | Baixar o *CodeQL bundle* do GitHub (CLI + packs padrão) e pôr `codeql` no `PATH` |
| `joern` / `joern-scan` | CPG, taint e alcançabilidade por consulta; importa código sem build | `joern-install.sh` do repositório joernio/joern; requer JDK (versão mínima: confira a documentação atual) |
| `jq` | Merge, dedup e ranking de SARIF | gerenciador de pacotes |
| `spatch` (Coccinelle) | Padrões estruturais C/C++ sensíveis a fluxo de controle | pacote `coccinelle`; versões antigas de distribuição não processam certas regras com atributos (piso exato `não verificado`) |
| `gcc -fanalyzer` / `clang --analyze` | Análise do compilador em C (corroboração) | compilador do sistema |

Versões: `semgrep --version`, `codeql version`, `spatch --version`.

## Semgrep

```bash
# SARIF por pacote de regras, para poder inspecionar cada um depois
semgrep scan --config p/security-audit --sarif --sarif-output=out/semgrep-security-audit.sarif --metrics=off <alvo>
semgrep scan --config p/owasp-top-ten  --sarif --sarif-output=out/semgrep-owasp.sarif          --metrics=off <alvo>
semgrep scan --config p/secrets        --sarif --sarif-output=out/semgrep-secrets.sarif        --metrics=off <alvo>
```

- Baseline (sempre): `p/security-audit`, `p/owasp-top-ten`, `p/secrets`; por tema,
  acrescente `p/command-injection`, `p/jwt`, `p/xss`, `p/default`. Regras próprias:
  `--config regras.yaml` (arquivo ou diretório; repetível).
- Exclusões: `--exclude 'tests' --exclude 'vendor'` (glob estilo gitignore).
  `--dataflow-traces` explica como valores não locais chegam ao achado (texto e SARIF).
- `--timeout <s>` é por regra por arquivo (padrão 5 s; `0` = sem limite) e arquivos acima de
  `--max-target-bytes` (padrão 1 MB) são pulados.
- Conferir cada SARIF: `jq '.runs|length' out/semgrep-owasp.sarif`.
- `p/...` baixa as regras do registry a cada execução. Para rodar sem rede, baixe antes e aponte para o
  arquivo local (`não verificado`):

```bash
curl -sS https://semgrep.dev/c/p/security-audit -o regras/security-audit.yaml     # com rede, antes de isolar
semgrep scan --config regras/security-audit.yaml --sarif --sarif-output=out/semgrep-security-audit.sarif --metrics=off <alvo>
```

- Formas de supressão inline: `# nosemgrep: <rule-id>`, `// nosemgrep`, `/* nosemgrep */`, na linha do achado
  ou na anterior. No SARIF aparecem em `results[].suppressions`.

**Ressalvas de regras Semgrep** (cada uma muda o veredito do achado):

- **JWT**: depende da versão da PyJWT do alvo: `verify=False` desliga a verificação na 1.x mas é
  ignorado na 2.x; allowlist `algorithms=["none"]` sozinha não prova que token sem assinatura é
  aceito. Revise como os claims decodificados são confiados (ataques em `jwt-pentest`).
- **Allowlist/mapas**: guard reconhecido não prova que o domínio dos dados ou chaves é confiável.
- **Desserialização**: limite de profundidade não restringe tipos; revise a política de classes e
  prefira JSON para dado não confiável.
- **Atributos HTML**: olhe aspas e flags do encoder; `ENT_QUOTES` não torna seguro um atributo sem
  aspas (cite *e* codifique). Defaults variam por versão do PHP.
- **PHP**: aspas em comando não provam que o argumento é tratado como dado e não como opção; CRLF
  precisa de contexto de saída de rede; wrappers, dispatch dinâmico e templates pedem revisão à parte.
- **Cripto fraca** usa heurística de nome: confirme se o valor protege senha ou token de segurança.

## CodeQL

```bash
codeql resolve languages                      # extratores disponíveis

# Linguagens interpretadas: sem build
codeql database create db-py --language=python --source-root=<alvo>

# Compiladas, alvo NÃO confiável: sem executar o build (se a CLI oferece o modo para a linguagem)
codeql database create db-java --language=java --source-root=<alvo> --build-mode=none

# Compiladas, alvo confiável, dentro da sandbox: build real, instrumentado
codeql database create db-cpp --language=cpp --source-root=<alvo> --command='make -j4'

# Análise: suite de segurança, saída SARIF
codeql database analyze db-java \
  codeql/java-queries:codeql-suites/java-security-and-quality.qls \
  --format=sarif-latest --output=out/codeql-java.sarif --sarif-add-snippets --threads=0
```

- **Suites**: `security-and-quality` (padrão desta skill) e `security-extended` (mais profunda: regras
  experimentais/preview). Troque o `.qls` (`cpp-security-extended.qls`,
  `python-security-and-quality.qls`...). TypeScript reusa a suite de JavaScript; Kotlin, a de Java.
  Pack ausente: `--download` (usa rede; em ambiente isolado, `codeql pack download` antes). Um banco por linguagem (ou `--db-cluster` com `--language` repetido);
  `--overwrite` recria um banco existente.

- **Build sem executar (`--build-mode=none`)**: as linguagens suportadas dependem da versão da CLI
  (pisos por linguagem `não verificado`).
  Custo: fidelidade (headers gerados como `config.h` não existem, dependências sem resolução,
  macros inferidas). Confira se sua CLI suporta o modo para a linguagem (`codeql database create
  --help`); Go, Swift e Kotlin exigem `autobuild`/`--command`.

- **Build rastreado (`--command` / `autobuild`)**: captura as invocações reais do compilador; as
  dependências precisam já estar na árvore. Extensões de compilador podem exceder o suporte do
  extrator (ex.: `__seg_gs`/`__seg_fs` do GCC em kernel x86).

- **Configuração do pack**: procure `codeql-pack.yml` e `qlpack.yml` na árvore do alvo antes de criar o banco
  (`rg --files -uu -g 'codeql-pack.yml' -g 'qlpack.yml' <alvo>`).
- **Fontes locais (CLI, env, stdin, arquivo, banco)**: `--threat-model=local` habilita essas fontes nas
  queries padrão (opções são processadas em ordem; `!nome` desliga; versão mínima `não verificado`).
- **Cobertura da extração**: procure erros de frontend em `log/` do banco (todas as linguagens). Em C e C++,
  quando existir, `diagnostic/extractors/cpp/summary.jsonl` (`extractor-failures` e
  `extractor-successes` em `attributes`: contam invocações, não funções). Summary ausente não
  prova extração completa; summary sem falhas também não.

## Joern

```bash
joern-scan <alvo>                            # queries do Joern Query Database
joern-scan <alvo> --overwrite                # regera o CPG
joern-scan <alvo> --tags all                 # todas as queries (default: tag "default")
joern-scan <alvo> --names call-to-gets,multiple-returns
joern-scan --updatedb                        # atualiza o banco de queries
```

Consulta interativa no shell `joern`:

```scala
importCode(inputPath="<alvo>", projectName="alvo")
cpg.method.name("main").l
cpg.call.name("strcmp").argument.l

def source = cpg.method.name("main").parameter
def sink   = cpg.call.name("strcmp").argument
sink.reachableBy(source).l          // quais fontes alcançam o sink
sink.reachableByFlows(source).p     // caminhos, em tabela (nó, expressão, linha, método, arquivo)
```

- Mudar linguagem, flags, escopo ou versão do Joern pode exigir reconstruir o grafo. Queries personalizadas
  devem deixar o grafo intacto e não podem depender de variáveis de outra query.
- O Joern pode exceder o `-Xmx`; consulta interrompida por memória se repete com mais heap.

## Coccinelle e analisador do compilador (C e C++)

Coccinelle não tem supressão inline: exclua o diretório.

```bash
spatch --sp-file regra.cocci --dir <alvo>/src     # Coccinelle: patch semântico por regra
gcc -fanalyzer -c arquivo.c -o /dev/null          # compilador como analisador, por unidade
clang --analyze arquivo.c
```

- O que esses checks não veem: eles seguem nomes locais,
  campos diretos e índices constantes; alias, ponteiros indiretos, wrappers, índices variáveis e
  helpers próprios exigem leitura manual.
- Ao revisar um achado, confirme dono do recurso, caminho de erro e contrato da API
  (ex.: `close()` repetido num descritor inválido pode só falhar com `EBADF`; `free` em ponteiro de
  `mmap` é bug, e `munmap` sozinho não o torna heap).
- Diagnóstico de compilador: os caminhos que ele imprime servem para revisar as suposições dele, não
  provam viabilidade; tags CWE descrevem o mecanismo, não alcançabilidade; strict-aliasing costuma
  ser cast seguro ou código inalcançável.
- Sinais de arquivo não processado por inteiro: include não resolvido, construção que suprime saída.
