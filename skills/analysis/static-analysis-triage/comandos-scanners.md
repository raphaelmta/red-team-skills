# Comandos e ressalvas por scanner

Serve à seção 2 e às etapas 3.2 a 3.5 do [SKILL.md](SKILL.md): instalação, comandos, flags e ressalvas de Semgrep, CodeQL, Joern, Coccinelle e analisador do compilador. Seções numeradas citadas abaixo são as do [SKILL.md](SKILL.md).

Estado (2026-11-26): opções de `semgrep` 1.186.0 (inclusive os padrões de `--timeout` e `--max-target-bytes`) e de `codeql` 2.27.5, `gcc -fanalyzer` e `clang --analyze` `conferido` contra `--help` em Kali Rolling, sem execução; `joern-scan`, `joern` e `spatch` `não verificado` (`não instalado` lá), assim como pacotes `p/...` e suites `.qls`. No `codeql` 2.27.5 o `--help` lista `--build-mode=none` só para C#, Java, JavaScript/TypeScript, Python e Ruby. Em outra versão, confira `--help`.

## Ferramentas e instalação

| Ferramenta | Uso | Instalação |
|---|---|---|
| `semgrep` | Pattern/taint multi-linguagem, rápido, sem build | `pip install semgrep` (ou `pipx install semgrep`) |
| `codeql` (CLI) | Banco de dados + queries de dataflow interprocedural | Baixar o *CodeQL bundle* do GitHub (CLI + packs padrão) e pôr `codeql` no `PATH` |
| `joern` / `joern-scan` | CPG, taint e alcançabilidade por consulta; importa código sem build | `joern-install.sh` do repositório joernio/joern; requer JDK (docs citam JDK 19) |
| `jq` | Merge, dedup e ranking de SARIF (procedimento manual da seção 4) | gerenciador de pacotes |
| `spatch` (Coccinelle) | Padrões estruturais C/C++ sensíveis a fluxo de controle | versão >= 1.3 (a 1.1.1 do apt do Ubuntu 22.04/24.04 não processa certas regras com atributos) |
| `gcc -fanalyzer` / `clang --analyze` | Análise do compilador em C (corroboração, ver 3.5) | compilador do sistema |
| Z3 (`pip install z3-solver`) | Viabilidade de caminho (opcional, seção 6.4) | `pip` |

Anote as versões (`semgrep --version`, `codeql version`, `spatch --version`): regras que exigem
versão mais nova são puladas individualmente em ferramenta velha, e isso reduz cobertura.

### 3.2 Etapa 1 — Semgrep

```bash
# SARIF por pacote de regras, para poder inspecionar cada um depois
semgrep scan --config p/security-audit --sarif --sarif-output=out/semgrep-security-audit.sarif --metrics=off <alvo>
semgrep scan --config p/owasp-top-ten  --sarif --sarif-output=out/semgrep-owasp.sarif          --metrics=off <alvo>
semgrep scan --config p/secrets        --sarif --sarif-output=out/semgrep-secrets.sarif        --metrics=off <alvo>
```

- Baseline (sempre): `p/security-audit`, `p/owasp-top-ten`, `p/secrets`; por tema,
  acrescente `p/command-injection`, `p/jwt`, `p/xss`, `p/default`. Regras próprias:
  `--config regras.yaml` (arquivo ou diretório; repetível).
- Exclusões: `--exclude 'tests' --exclude 'vendor'` (glob estilo gitignore); registre na Etapa 0.
  `--dataflow-traces` explica como valores não locais chegam ao achado (texto e SARIF).
- `--timeout <s>` é por regra por arquivo (padrão 5 s; `0` = sem limite) e arquivos acima de
  `--max-target-bytes` (padrão 1 MB) são pulados. **Ambos reduzem cobertura**: anote se ajustou.
- Falha de um pacote não é "scan limpo": rode cada pacote separado e confirme que cada SARIF existe
  e tem `runs`.

- Supressão inline (`# nosemgrep: <rule-id>`, `// nosemgrep`, `/* nosemgrep */`, na linha do achado
  ou na anterior) **anota** o achado, não o remove do SARIF. Ao ler SARIF, olhe
  `results[].suppressions`: quem suprimiu e por quê é informação de triage (pode ser um supressor
  legítimo ou alguém escondendo um bug).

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

### 3.3 Etapa 2 — CodeQL

```bash
codeql resolve languages                      # extratores disponíveis

# Linguagens interpretadas: sem build
codeql database create db-py --language=python --source-root=<alvo>

# Compiladas, alvo NÃO confiável: sem executar o build (ver nota abaixo)
codeql database create db-java --language=java --source-root=<alvo> --build-mode=none

# Compiladas, alvo confiável: build real, instrumentado
codeql database create db-cpp --language=cpp --source-root=<alvo> --command='make -j4'

# Análise: suite de segurança, saída SARIF
codeql database analyze db-java \
  codeql/java-queries:codeql-suites/java-security-and-quality.qls \
  --format=sarif-latest --output=out/codeql-java.sarif --sarif-add-snippets --threads=0
```

- **Suites**: `security-and-quality` (padrão desta skill) e `security-extended` (mais profunda: regras
  experimentais/preview). Troque o `.qls` (`cpp-security-extended.qls`,
  `python-security-and-quality.qls`...). TypeScript reusa a suite de JavaScript; Kotlin, a de Java.
  Pack ausente: `--download`. Um banco por linguagem (ou `--db-cluster` com `--language` repetido);
  `--overwrite` recria um banco existente.

- **Build sem executar (`--build-mode=none`)**: postura recomendada para repositório não confiável
  (pisos de CLI, não verificado: C/C++ >= 2.16, Java >= 2.16.4, C# >= 2.17.1).
  Custo: fidelidade (headers gerados como `config.h` não existem, dependências sem resolução,
  macros inferidas). Confira se sua CLI suporta o modo para a linguagem (`codeql database create
  --help`); Go, Swift e Kotlin exigem `autobuild`/`--command`.

- **Build rastreado (`--command` / `autobuild`)**: captura as invocações reais do compilador, mas
  **executa o build do repositório**: só para código em que você confia, em sandbox sem credenciais
  e sem rede (dependências já no tree). Extensões de compilador ainda podem exceder o suporte do
  extrator (ex.: `__seg_gs`/`__seg_fs` do GCC em kernel x86).

- **Confira a configuração do pack**: `codeql-pack.yml` do alvo com extractors/hooks próprios é
  anomalia (projetos legítimos quase nunca têm). Se aparecer, pare e audite antes de seguir; é o
  vetor para envenenar a análise em repos que você considerava confiáveis.
- **Fontes locais (CLI, env, stdin, arquivo, banco)**: `--threat-model=local` (CLI >= 2.15.3)
  habilita essas fontes nas queries padrão (opções são processadas em ordem; `!nome` desliga).
  Sem isso as queries padrão só modelam fontes remotas. Para aplicações que leem env/argv/stdin,
  rode com e sem e compare.
- **Cobertura da extração (C/C++)**: build e `database create` com sucesso **não** garantem que
  todas as unidades de tradução foram extraídas. Procure erros de frontend em `log/extractor` do
  banco e, quando existir, `diagnostic/extractors/cpp/summary.jsonl` (`extractor-failures` e
  `extractor-successes` em `attributes`: contam invocações, não funções). Summary ausente não
  prova extração completa; summary sem falhas também não. **Achado ausente numa função extraída
  parcialmente não prova que ela está limpa.**

### 3.4 Etapa 3 — Joern (CPG, taint e alcançabilidade)

Objetivo: segunda opinião de dataflow e verificação de alcançabilidade; importa código mesmo sem
build ou com partes faltando.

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

- Mantenha o código **inalterado** durante a análise (mudar linguagem, flags, escopo ou versão do
  Joern pode exigir reconstruir o grafo). Queries personalizadas devem deixar o grafo intacto e não
  podem depender de variáveis de outra query.
- **Falha, indisponibilidade ou timeout do Joern não estabelecem que o alvo é seguro**; consulta
  interrompida é evidência incompleta: rode de novo. O Joern pode exceder o `-Xmx`.

### 3.5 Etapa 4 (C/C++) — Coccinelle e análise do compilador

Opcional, para padrões estruturais sensíveis a fluxo de controle que o Semgrep não alcança (double
free, use-after-free, `strncpy` sem NUL, TOCTOU). Coccinelle não tem supressão inline: exclua o diretório.

```bash
spatch --sp-file regra.cocci --dir <alvo>/src     # Coccinelle: patch semântico por regra
gcc -fanalyzer -c arquivo.c -o /dev/null          # compilador como analisador, por unidade
clang --analyze arquivo.c
```

- **"Nenhum achado" nesses checks parciais é inconclusivo, não "limpo".** Eles seguem nomes locais,
  campos diretos e índices constantes; alias, ponteiros indiretos, wrappers, índices variáveis e
  helpers próprios exigem leitura manual.
- Todo achado é *candidato de revisão*: confirme dono do recurso, caminho de erro e contrato da API
  (ex.: `close()` repetido num descritor inválido pode só falhar com `EBADF`; `free` em ponteiro de
  `mmap` é bug, e `munmap` sozinho não o torna heap).
- Diagnóstico de compilador **sozinho não basta**: precisa de corroboração (caminho viável sob o
  mesmo pré-processamento). Os caminhos que ele imprime servem para revisar as suposições dele, não
  provam viabilidade; tags CWE descrevem o mecanismo, não alcançabilidade; strict-aliasing costuma
  ser cast seguro ou código inalcançável.
- Arquivos que o analisador não processou por inteiro (include não resolvido, construção que
  suprime saída) **não** estão limpos: anote como lacuna de cobertura.
