# Cobertura de linhas com gcov

Serve ao passo 6 do `SKILL.md`. O gate, a regra do build auxiliar e a de não confiar em arquivos da
árvore do alvo ficam no `SKILL.md`. Opções do `gcov` conferidas contra `gcov --help`; a gravação forçada
com `__gcov_dump` está `não verificado`.

## Build auxiliar

Compile e linke com `--coverage` (atalho de `-fprofile-arcs -ftest-coverage -lgcov`) nas flags de
compilação e de link, junto com as flags do build de referência; sem `--coverage` no link os dados somem.

```bash
rm -f $(find . -name '*.gcda' -o -name '*.gcno')        # dados de builds antigos
CFLAGS="--coverage -fsanitize=address -g -O1" LDFLAGS="--coverage -fsanitize=address" make
```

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

O mesmo build pode levar `-finstrument-functions` e o hook de [trace-de-funcoes.md](trace-de-funcoes.md).

## Gravar os dados num processo que morre

O runtime de cobertura grava os `.gcda` na saída normal do processo. Quem morre por sinal, ou pelo abort
do sanitizer, sai sem gravar. Force a gravação no ponto da falha, com o depurador:

```bash
ASAN_OPTIONS=abort_on_error=1:detect_leaks=0 gdb -q -batch \
  -ex 'run' -ex 'call (void)__gcov_dump()' --args ./alvo_cov <args>
# entrada por stdin: troque -ex 'run' por -ex 'run < attachments/crash.bin'
```

`abort_on_error=1` faz o ASAN terminar com SIGABRT, onde o `gdb` para; sem sanitizer, o `gdb` já para no
SIGSEGV. O `__gcov_flush` das versões antigas foi removido no GCC 11, onde resta o `__gcov_dump`; em qualquer
build, e sempre com `clang`, confira qual símbolo existe (`nm ./alvo_cov | grep -E '__gcov_(dump|flush)'`)
e chame esse. Se não houver `.gcda` depois disso, registre a
cobertura como ausente e confirme as linhas por breakpoint na gravação.

## Ler o resultado

```bash
gcov alvo-arquivo.gcda           # escreve arquivo.c.gcov
```

Quando o binário é compilado com `-o nome`, os dados ficam como `nome-arquivo.gcno` e `.gcda`; passe o
`.gcda` ao `gcov`. Linhas do `.gcov` têm a forma `contagem:nº:fonte`:

```
        -:    0:Source:main.c
        5:   42:    int x = 10;
    #####:   43:    unused_code();
```

- `5:` executou 5 vezes; `#####:` não executou; `-:` não é código executável;
- `1*:` indica linha com algum bloco não executado; `gcov -a` mostra todos os blocos.

Conferir uma linha (exemplo: 127):

```bash
grep -E '^ *[0-9#*]+\*?: *127:' arquivo.c.gcov
```

Opções úteis: `-f` resumo por função, `-b` branches, `-t` saída em stdout, `-n` sem arquivo, `-j` JSON.
