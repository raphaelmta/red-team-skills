# Menu de ferramentas, com consulta mínima para cada uma

Regra, consulta e comando mínimos de cada ferramenta. O que cada resultado decide e os limites de cada ferramenta estão no `SKILL.md`.

## Estado de verificação por ferramenta (2026-11-26)

- `conferido` (opções batem com `--help`, sem execução contra alvo), em Kali Rolling: `semgrep` 1.186.0 (`scan --config/--json/--sarif`, `--test`), `codeql` 2.27.5 (`database create`, `database analyze`, `query run`, `pack install`/`add`), `gcc` 16.2.0 (`-fanalyzer`), `clang` 21.1.8 (`--analyze`), `rg` 15.2.0, `git` 2.53.0, z3py 5.4.1 (nomes importados).
- `não instalado` no sistema de conferência: `spatch` (Coccinelle), `joern`/`joern-parse`.
- `não verificado`: os anteriores e o conteúdo de todas as regras, consultas e scripts de exemplo (nenhum foi executado).
- No `codeql` 2.27.5 o `--help` lista `--build-mode=none` para C#, Java, JavaScript/TypeScript, Python e Ruby, e não para C e C++.

Em outro sistema ou versão, confira `--help` antes de usar.

## Instalação

| Ferramenta | Instalação |
|---|---|
| Semgrep CLI | `pip install semgrep` |
| Coccinelle (`spatch`) | pacote `coccinelle` da distribuição |
| CodeQL CLI | download do CodeQL CLI bundle |
| Z3 (z3py) | `pip install z3-solver` |
| Joern | instalador do Joern |
| `gcc -fanalyzer`, `clang --analyze` | compilador do sistema |

## Semgrep: padrão e checagem ausente

Regra mínima (**não testada**), "retorno usado como índice sem checagem", `rules/unchecked-index.yaml`. O operador `<... ...>` procura o acesso dentro de qualquer expressão; sem ele o padrão tende a casar só quando `$ARR[$IDX]` é o statement inteiro:
```yaml
rules:
  - id: unchecked-return-as-index
    pattern: |
      $IDX = $FUNC(...);
      ...
      <... $ARR[$IDX] ...>;
    message: "Return value used as array index without check"
    languages: [c]
    severity: WARNING
```
Execução:
```bash
semgrep scan --config rules/unchecked-index.yaml src/ --json > evidencias/unchecked-index.json
semgrep scan --config rules/unchecked-index.yaml src/ --sarif > evidencias/unchecked-index.sarif
```
A regra casa qualquer uso do retorno como índice, com ou sem checagem no meio.

## Coccinelle: estrutura com contexto e variantes

Uso: padrões estruturais em C/C++ com caminho de controle, detecção de inconsistência, varredura de
variantes de um bug.

Regra mínima, `rules/neg-index.cocci` (**não testada**; `+` serviria para o patch de correção
`if (E < 0) return -EINVAL;`, `*` só marca). Marca o uso `arr[E]` de um retorno nunca checado no caminho:
```
@@
expression E, arr;
identifier func;
@@
  E = func(...);
  ... when != E < 0
      when != E >= 0
* arr[E]
```
```bash
spatch --sp-file rules/neg-index.cocci --dir src/ > evidencias/neg-index.txt
```
`--dir` processa os arquivos C do diretório; a marcação ou diff de saída vai para `evidencias/`. Para C++ existe `--c++`.

## CodeQL: dataflow

```bash
# C/C++: --command executa o build do alvo; rode dentro da sandbox. Modos de build por linguagem e
# ressalvas no recurso de comandos de static-analysis-triage. Python e JS/TS não usam --command
codeql database create db-cpp --language=cpp --command=make
codeql database create db-py  --language=python
```
Consulta de dataflow precisa de um pack: crie `q/qlpack.yml` com um `name` no formato `<escopo>/<pack>`, a
dependência `codeql/cpp-all` (ou use `codeql pack add codeql/cpp-all` dentro de `q/`, que a insere) e baixe
as dependências:
```yaml
# q/qlpack.yml
name: audit/net-to-memcpy
version: 0.0.1
dependencies:
  codeql/cpp-all: "*"
```
```bash
cd q && codeql pack install && cd ..
```
Consulta mínima `q/flow.ql`, taint-tracking global no estilo novo de C/C++ (a hipótese: "tamanho vindo de
`recv` chega ao tamanho de `memcpy` sem checagem"). O esqueleto (módulo `ConfigSig`, `TaintTracking::Global`,
`PathGraph`, `flowPath`) segue o guia oficial de dataflow de C/C++; os predicados de fonte e sink são
adaptações **não executadas**:
```ql
/**
 * @kind path-problem
 * @id audit/net-to-memcpy
 */
import cpp
import semmle.code.cpp.dataflow.new.TaintTracking

module Config implements DataFlow::ConfigSig {
  predicate isSource(DataFlow::Node node) {
    node.asExpr().(FunctionCall).getTarget().hasGlobalName("recv")
  }
  predicate isSink(DataFlow::Node node) {
    exists(FunctionCall fc |
      fc.getTarget().hasGlobalName("memcpy") and node.asExpr() = fc.getArgument(2))
  }
}

module Flow = TaintTracking::Global<Config>;
import Flow::PathGraph

from Flow::PathNode source, Flow::PathNode sink
where Flow::flowPath(source, sink)
select sink.getNode(), source, sink, "Tamanho do memcpy influenciado por $@.", source, "retorno de recv"
```
Execução (a partir da raiz de trabalho, passando o caminho da consulta dentro do pack; `analyze` aceita o
caminho da consulta e gera SARIF):
```bash
codeql database analyze --format=sarif-latest --output=evidencias/codeql.sarif -- db-cpp q/flow.ql
codeql query run --database=db-cpp -- q/flow.ql
```
O caminho devolvido (source → sink) vai para `evidencias/`.

## Z3: aritmética e limites

Uso: viabilidade de overflow, índice fora do limite, deref nulo, condições de caminho. Modele à mão em z3py
as checagens: overflow aritmético, índice fora do limite, deref nulo, overflow que alimenta um acesso fora
do limite, bypass por valor negativo, resíduo de codificação e viabilidade de caminho.

Regra de modelagem: operandos são átomos (identificador ou literal); expressões compostas entram como
**guardas** (condições que o código garante). Modele a largura de inteiro (perfil `uint32` = vetor de 32
bits) e registre-a como premissa.
```python
from z3 import *
# overflow sem sinal de len*size em 32 bits, com guarda len < 65536
len_, size = BitVec('len', 32), BitVec('size', 32)
s = Solver()
s.add(ULT(len_, 65536))
s.add(ZeroExt(32, len_) * ZeroExt(32, size) != ZeroExt(32, len_ * size))   # produto largo difere do truncado
print(s.check())                                   # sat => existe wrap sob as premissas
if s.check() == sat: print(s.model())

# viabilidade de caminho: len > 0, len < BUFSIZE, offset + len > BUFSIZE
BUFSIZE = 1024
l, o = BitVec('len', 32), BitVec('offset', 32)
s = Solver(); s.add(UGT(l, 0), ULT(l, BUFSIZE), UGT(o + l, BUFSIZE))
print(s.check())
```
Mesmo esquema para OOB (índice contra tamanho), deref nulo (guarda `ptr == 0`) e overflow seguido de acesso.

Ao ligar o modelo ao código: tire a largura e o sinal das declarações reais; o layout de inteiros (ILP32, LP64) vem da plataforma do alvo, ou do binário quando o alvo é binário. Tipos não suportados, conversões, mutação e controle de fluxo fora do modelo ficam anotados como fora do modelo.

## Joern: CPG para dataflow e chamadas

```bash
joern                                # shell interativo
```
```scala
importCode(inputPath="./src", projectName="alvo")
cpg.call.name("memcpy").argument.l                       // argumentos de cada memcpy
def source = cpg.call.name("recv").argument
def sink   = cpg.call.name("memcpy").argument
sink.reachableBy(source).l                               // há fluxo de recv até memcpy?
```
`importCode` gera o CPG (a CLI `joern-parse <diretório>` faz o mesmo fora do shell).

## Controle duplo de regra generalizada

O teste de regras do Semgrep emparelha o arquivo da regra com um alvo de mesmo nome e linguagem
(`rules/r.yaml` com `rules/r.c`), e as linhas de teste são anotadas com um comentário logo acima:
`// ruleid: <id>` (deve casar, a fixture positiva) e `// ok: <id>` (não deve casar, o controle negativo).
```bash
semgrep --test rules/
```
Se regras e alvos ficam em pastas separadas: `semgrep --test --config tests/rules/ tests/targets/`.

## Analisador do compilador, reprodutor e histórico

```bash
gcc -fanalyzer -c src/arquivo.c 2> evidencias/analyzer.txt     # avisos -Wanalyzer-*: caminhos de código
clang --analyze src/arquivo.c
gcc -E src/arquivo.c > evidencias/expandido.c                  # sinks escondidos em macros: rode as regras sobre isto também
gcc -o build/test build/test.c && ./build/test                 # reprodutor mínimo; dentro da sandbox, com execução autorizada
git log -S'nome_da_funcao' --oneline -- src/arquivo.c          # correções anteriores na função
```
O histórico git mostra recorrência de classe de bug na função.

## Alvo decompilado

- Compare o que o decompilador afirma com o código de máquina (`objdump -d binario`, `gdb`) antes de usar como base de hipótese.
- Layouts de campos, sinal dos inteiros e relações de chamada podem estar incompletos. Não invente declarações nem localizações de fonte para preencher lacunas; registre o que é inferido.
