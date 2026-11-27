# Menu de ferramentas, com consulta mínima para cada uma

Serve à seção 4 do `SKILL.md` (Etapa 3, Passo 3: gerar teste mecânico; Passo 6 e 4.6: controle duplo). Os limites de cada ferramenta também estão no `SKILL.md`. Estado (2026-11-26): exemplos marcados "não testada"/"não executadas" são isso mesmo; opções de `semgrep` 1.186.0, `codeql` 2.27.5, `gcc`, `clang` e `git` `conferido` contra `--help` em Kali Rolling, sem execução; `spatch` e `joern` `não verificado` (`não instalado` lá); script Z3 não executado. Em outra versão, confira `--help`.

### 4.1 Semgrep: padrão e checagem ausente

Regra mínima, "retorno usado como índice sem checagem", `rules/unchecked-index.yaml`:
```yaml
rules:
  - id: unchecked-return-as-index
    pattern: |
      $IDX = $FUNC(...);
      ...
      $ARR[$IDX]
    message: "Return value used as array index without check"
    languages: [c]
    severity: WARNING
```
Execução:
```bash
semgrep scan --config rules/unchecked-index.yaml src/ --json > evidencias/unchecked-index.json
semgrep scan --config rules/unchecked-index.yaml src/ --sarif > evidencias/unchecked-index.sarif
```
Guarde a saída: é a evidência do diário. A regra casa **qualquer** uso do retorno como índice: o match é
um candidato; leia os guards do caminho (checagens anteriores, invariantes do chamador) antes de registrar
como `finding`.

### 4.2 Coccinelle: estrutura com contexto e variantes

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
`--dir` processa os arquivos C do diretório; a marcação/diff de saída é a evidência. `--c++` faz esforço
mínimo de parse de C++.

### 4.3 CodeQL: dataflow

```bash
# C/C++: --command executa o build do alvo (só código confiável, em sandbox sem rede); para repo não
# confiável use --build-mode=none. Detalhes em static-analysis-triage 3.3. Python e JS/TS não usam --command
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
O caminho devolvido (source → sink) é a evidência. Sem banco compilável a ferramenta não entra: registre
que ficou sem cobertura.

### 4.4 SMT / Z3: aritmética e bounds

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

**Limites de verificação**:
- Um witness do solver prova resultado **só para o modelo checado**. Ligue o modelo às declarações reais, ao
  acesso, às guardas e ao layout de inteiros; modelo aritmético suposto, sozinho, não prova bug da aplicação
  nem refuta a hipótese.
- O layout de inteiros (ILP32/LP64...) é premissa sobre a plataforma do alvo; sobrescreva quando for
  conhecido, derive da plataforma do binário quando o alvo for binário, e deixe a checagem **inconclusiva**
  se não souber.
- Tipos não suportados, conversões, mutação e controle de fluxo fora do modelo: inconclusivo.
- Witness na entrada da função não estabelece alcançabilidade nem satisfaz o contrato do chamador.

### 4.5 Joern: CPG para dataflow e chamadas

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
`importCode` gera o CPG (a CLI `joern-parse <diretório>` faz o mesmo fora do shell). `reachableBy` vazio significa "sem fluxo encontrado pela análise", não prova de ausência.

### 4.6 Controle duplo para regras geradas (Mode 2)

1. Abstraia o padrão do achado específico e escreva a regra Semgrep ou Coccinelle.
2. Valide com **controle duplo**: fixture positiva que ela *deve* casar e controle negativo que *não deve*
   casar. Regra larga demais é refutada e refinada.
3. Rode no codebase inteiro; cada match é novo candidato a revisar (não achado automático).

O teste de regras do Semgrep emparelha o arquivo da regra com um alvo de mesmo nome e linguagem
(`rules/r.yaml` com `rules/r.c`), e as linhas de teste são anotadas com um comentário logo acima:
`// ruleid: <id>` (deve casar, a fixture positiva) e `// ok: <id>` (não deve casar, o controle negativo).
```bash
semgrep --test rules/
```
Se regras e alvos ficam em pastas separadas: `semgrep --test --config tests/rules/ tests/targets/`.

### 4.7 Analisadores do compilador, teste de compilação e histórico

```bash
gcc -fanalyzer -c src/arquivo.c 2> evidencias/analyzer.txt     # avisos -Wanalyzer-*: caminhos de código
clang --analyze src/arquivo.c
gcc -E src/arquivo.c > evidencias/expandido.c                  # sinks escondidos em macros: rode as regras sobre isto também
gcc -o build/test build/test.c && ./build/test                 # reprodutor mínimo da hipótese
git log -S'nome_da_funcao' --oneline -- src/arquivo.c          # correções anteriores na função
```
Rode reprodutores só se autorizado e em ambiente isolado; código do alvo não é confiável, e o resultado
vale só para aquele teste. O histórico git indica recorrência de classe de bug: **corroboração, nunca
veredito**, e não estabelece achado novo sozinho.

### 4.8 Alvos binários: ressalvas de evidência

Quando o alvo é binário (sem fonte), as mesmas regras valem com estas ressalvas:
- Afirmações do decompilador (Ghidra, radare2) são descrição de uma representação recuperada: compare-as com
  a evidência em código de máquina (`objdump -d binario`, `gdb`) antes de usá-las como base de hipótese.
- Tipos e pseudocódigo recuperados são **inferidos**: layouts de campos, sinalização (signed/unsigned) e
  relações de chamada podem estar incompletos. Não invente declarações nem localizações de fonte para
  preencher lacunas; registre o que é inferido.
- Arquitetura não suportada pela ferramenta ou evidência binária incompleta é **limitação**, não evidência de
  segurança: registre como limitação e deixe a hipótese em aberto.
