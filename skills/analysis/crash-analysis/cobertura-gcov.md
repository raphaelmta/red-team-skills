# Cobertura de linhas com gcov

Serve à seção 4.6 do `SKILL.md`: build com `--coverage` por sistema de build, leitura do `.gcov`, como
conferir se uma linha executou e opções úteis. As regras de confiança e o gate continuam no `SKILL.md`.

Compile e linke com `--coverage` (atalho de `-fprofile-arcs -ftest-coverage -lgcov`) em CFLAGS **e**
LDFLAGS; sem `--coverage` no link os dados somem:
```bash
CFLAGS="--coverage -g" LDFLAGS="--coverage" make
./alvo <args>                    # gera .gcda ao lado dos .gcno
gcov alvo-arquivo.gcda           # lê o .gcda e escreve arquivo.c.gcov
```
Quando o binário é compilado com `-o nome`, os arquivos de dados ficam como `nome-arquivo.gcno/.gcda`;
passe o `.gcda` ao `gcov` (verificado localmente). Para Makefile/CMake:
```makefile
ifeq ($(ENABLE_COVERAGE),1)
  CFLAGS += --coverage
  LDFLAGS += --coverage
endif
```
```cmake
option(ENABLE_COVERAGE "Enable coverage" OFF)
if(ENABLE_COVERAGE)
  add_compile_options(--coverage)
  add_link_options(--coverage)
endif()
```
Rode `rm -f *.gcda *.gcno` (ou `make clean`) antes para não misturar dados de builds antigos. Os `.gcda`
vêm da execução do alvo não confiável: rode o `gcov` no mesmo ambiente isolado.

**Ler o `.gcov`** (linhas `contagem:nº:fonte`):
```
        -:    0:Source:main.c
        5:   42:    int x = 10;
    #####:   43:    unused_code();
```
- `5:` executou 5 vezes; `#####:` não executou; `-:` não é código executável;
- `1*:` (observado localmente) indica linha com algum bloco não executado; `gcov -a` mostra todos os
  blocos quando isso importa.

**Substituto do verificador de linhas ("a linha X executou?")** sem programa próprio:
```bash
gcov arquivo.gcda >/dev/null
grep -E '^ *[0-9#*]+\*?: *127:' arquivo.c.gcov    # exemplo: linha 127
# EXECUTED se a primeira coluna for um número > 0; NOT EXECUTED se for #####
```
Procure o `.gcov` e o fonte sempre no diretório que você gerou. Nunca use um verificador, binário ou `.gcov`
pré-existentes na árvore de build do alvo: a árvore é escrita pelo próprio programa analisado, que
poderia forjar o resultado. Rode o `gcov` você mesmo.

Também úteis (opções conferidas em `gcov --help`): `-f` resumo por função, `-b` probabilidades de
branch, `-t` saída em stdout, `-n` sem arquivo, `-j` JSON. Métricas: linha, branch e função. Como meta
geral, mire 80% de linhas e 70% de branches, mas na análise de crash o que importa é se *as linhas da
cadeia* executaram, não a porcentagem total.
