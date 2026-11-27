# AFL++: instrumentação, build e campanha

Serve aos passos 3 e 7 do `SKILL.md` quando o engine é AFL++ (e ao build de harness libFuzzer). Gates e
contenção ficam no `SKILL.md`. Opções conferidas contra o `--help` do AFL++ 5.02c; nada foi executado.

## O binário já está instrumentado?

```bash
nm -D ./alvo 2>/dev/null | grep -E '__afl_area_ptr|__asan_init|LLVMFuzzerTestOneInput'
nm ./alvo 2>/dev/null | grep -E '__afl_area_ptr|__asan_init|LLVMFuzzerTestOneInput'   # não stripped
strings ./alvo | grep -E '__afl_|__asan_|LLVMFuzzerTestOneInput'
```

`__afl_area_ptr` sugere instrumentação AFL; `__asan_init`, ASAN; `LLVMFuzzerTestOneInput`, binário
libFuzzer. Em binário stripped a ausência do símbolo não prova ausência de instrumentação. Confirmação
empírica: `afl-showmap -o /dev/null -- ./alvo < semente` (ou com `@@`); erro de instrumentação não
detectada ou mapa sem arestas indicam binário sem instrumentação (`não verificado`).

## Build com instrumentação e ASAN

```bash
# AFL++ (árvore com build próprio): exporte antes, para valer em configure e make
export AFL_USE_ASAN=1 CC=afl-clang-fast CXX=afl-clang-fast++
./configure && make        # ou cmake/make equivalente
sha256sum ./alvo
# libFuzzer (harness com LLVMFuzzerTestOneInput)
clang -g -O1 -fsanitize=fuzzer,address harness.c alvo.c -o fuzz_alvo
```

CmpLog resolve comparações com constantes, checagem de versão e checksum que a mutação aleatória quase
nunca acerta: compile uma segunda cópia com `AFL_LLVM_CMPLOG=1` e passe-a com `-c`. ASAN mais CmpLog é o
arranjo mais forte para árvore desconhecida.

No AFL++ atual não há limite de memória por padrão. Se a campanha usa `-m` com um valor, retire-o ou
passe `-m none` no build com ASAN: a memória de sombra do sanitizer não cabe em limite (`não verificado`
na 5.02c).

## Linhas de comando

```bash
# uma instância, entrada por stdin, 1 h
timeout 3600 afl-fuzz -i corpus -o out -t 1000 -x tokens.dict -- ./alvo
# entrada por arquivo
timeout 3600 afl-fuzz -i corpus -o out -t 1000 -- ./alvo @@
# paralelo: uma principal e N-1 secundárias
afl-fuzz -i corpus -o out -M main -- ./alvo @@
afl-fuzz -i corpus -o out -S sec1 -- ./alvo @@
# CmpLog (binário gêmeo compilado com AFL_LLVM_CMPLOG=1)
afl-fuzz -c ./alvo_cmplog -i corpus -o out -- ./alvo @@
# binário sem instrumentação
afl-fuzz -Q -i corpus -o out -- ./alvo @@        # QEMU
afl-fuzz -O -i corpus -o out -- ./alvo @@        # FRIDA
# libFuzzer
./fuzz_alvo corpus/ -max_total_time=3600 -dict=tokens.dict
```

## Onde ficam os resultados

AFL++ grava por instância em `out/<instância>/`: `crashes/` (entradas que derrubam o alvo), `hangs/`
(entradas que estouram o timeout), `queue/` (entradas que trouxeram cobertura nova) e `fuzzer_stats`.
Nomes em `crashes/` têm a forma `id:NNNNNN,sig:NN,src:NNNNNN,...`; `sig` é o número do sinal.

Engines de semântica libFuzzer gravam `crash-*`, `timeout-*` e `oom-*` no diretório corrente (ou no
indicado por `-artifact_prefix=`).

Cobertura alcançada: `afl-showmap` sobre a fila, ou `lcov`/`llvm-cov` reexecutando a fila num build com
cobertura.
