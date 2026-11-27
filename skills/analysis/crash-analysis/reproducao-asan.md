# Reprodução com ASAN

Serve ao passo 4 do `SKILL.md`. O gate, o que descartar antes de seguir e a noção de build de referência
ficam no `SKILL.md`. Comandos `não verificado` por execução nesta revisão.

## Isolamento

```bash
docker run --rm -it --network none -v "$PWD/work:/work" -w /work <imagem-com-toolchain> bash
```

Só o diretório da investigação é montado. Para `rr`, prefira VM descartável com contadores de
desempenho; em contêiner ele pede `--cap-add=SYS_PTRACE --security-opt seccomp=unconfined` (flags da
wiki do rr, `não verificado`), o que é afrouxar o contêiner e segue a regra de alteração de host.

## Build de referência

`-O1` dá desempenho razoável ao ASAN; se o build falhar, tente outro nível de otimização.

```bash
# autotools
./configure CC=clang CXX=clang++ CFLAGS="-fsanitize=address -g -O1" CXXFLAGS="-fsanitize=address -g -O1" LDFLAGS="-fsanitize=address"
# CMake
cmake -DCMAKE_BUILD_TYPE=Debug -DCMAKE_C_FLAGS="-fsanitize=address -g -O1" -DCMAKE_CXX_FLAGS="-fsanitize=address -g -O1" ..
# Makefile
make CC=clang CFLAGS="-fsanitize=address -g -O1" LDFLAGS="-fsanitize=address"
sha256sum ./programa
```

Para falha que não é de memória, troque ou some o sanitizer adequado: `-fsanitize=undefined` com
`-fno-sanitize-recover=undefined` para UBSAN. Assert e abort explícito não precisam de sanitizer, mas o
build com `-g` continua sendo o de referência.

## Execução

```bash
./programa <args> < attachments/crash.bin 2>&1 | tee asan-run.txt     # entrada por stdin
./programa <args> attachments/crash.bin 2>&1 | tee asan-run.txt       # entrada por arquivo
```

Crash vindo de harness de fuzzing: rode o mesmo harness com o arquivo (`./fuzz_alvo crash-xxxx`) e, em
seguida, reproduza pela interface real do programa, se ela existir. Só a segunda é reprodução no alvo; a
primeira fica registrada como reprodução no harness.

Registre: tipo de erro, endereço acessado, tamanho do acesso, as pilhas de acesso, alocação e liberação
(quando houver), versão do compilador e flags.

## LeakSanitizer sob ptrace

O LeakSanitizer não funciona quando o processo está sob ptrace (`gdb`, `rr`, `strace`) nem em contêiner
que bloqueia ptrace: o processo termina com "LeakSanitizer has encountered a fatal error". Isso não é o
crash do alvo. Só nesse caso rode com `ASAN_OPTIONS=detect_leaks=0` e registre.
