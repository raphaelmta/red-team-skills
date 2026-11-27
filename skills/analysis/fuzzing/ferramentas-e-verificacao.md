# Ferramentas, pré-requisitos e estado de verificação

Serve ao passo 2 do `SKILL.md`. A regra de alteração de host e a contenção ficam no `SKILL.md`.

| Ferramenta | Uso |
|---|---|
| AFL++ (`afl-fuzz`, `afl-clang-fast`/`afl-clang-lto`, `afl-cmin`, `afl-tmin`, `afl-showmap`) | Engine principal em Linux, para executáveis e bibliotecas com `main` |
| `clang` com runtime libFuzzer | Harness in-process em C/C++ |
| Atheris (`pip install atheris`) | Pacotes Python |
| cargo-fuzz (`cargo install cargo-fuzz`) | Crates Rust |
| Jazzer (release do repositório, ou `@FuzzTest` no JUnit) | JVM |
| `gdb` | Reexecutar e inspecionar um crash na triagem |
| `lcov`, `gcov`, `llvm-cov`, `afl-cov` | Medir a cobertura alcançada |
| `strings`, `radare2` | Descobrir formatos e comandos aceitos por um binário, para sementes |

AFL++: pacote da distribuição (`apt install afl++`) ou build do repositório. Nem todo pacote traz os
tracers de binário; na árvore do AFLplusplus, `cd qemu_mode && ./build_qemu_support.sh` e
`make -C frida_mode` (`não verificado`).

## Conferência de pré-requisitos

```bash
afl-fuzz --help | head -1                         # versão do AFL++
which afl-clang-fast afl-clang-lto afl-cmin afl-tmin afl-showmap
# clang tem runtime libFuzzer? (-fsanitize=fuzzer linka o main do libFuzzer: não defina main)
echo 'int LLVMFuzzerTestOneInput(const unsigned char*d,unsigned long n){return 0;}' \
  | clang -x c - -fsanitize=fuzzer -o /dev/null
# sanitizers presentes? (um de cada vez; tem de compilar e linkar)
echo 'int main(){return 0;}' | clang -x c - -fsanitize=address -o /dev/null
echo 'int main(){return 0;}' | clang -x c - -fsanitize=undefined -o /dev/null
which gdb lcov gcov llvm-cov
```

- macOS: o `clang` da Apple não traz o runtime libFuzzer; use o LLVM do Homebrew
  (`/opt/homebrew/opt/llvm/bin/clang` ou `/usr/local/opt/llvm/bin/clang`). `não verificado`.
- Alvo sem instrumentação e instalação sem QEMU nem FRIDA mode: a campanha não roda. Diga isso antes de
  montar corpus.
- QEMU (`-Q`) ou FRIDA (`-O`): a documentação do AFL++ dá o QEMU como o mais simples e o que serve a
  binários de outras arquiteturas; o FRIDA mode funciona também em macOS. Use o que a instalação tem.

## Preparo de host do AFL++

Na primeira execução o `afl-fuzz` costuma abortar por dois motivos: `core_pattern` do kernel apontando
para um programa externo (o crash demoraria a ser percebido) e governador de CPU em modo de economia.
Há duas saídas; a primeira não altera a máquina e é a única possível em contêiner, onde `/proc/sys` é
somente leitura. `não verificado` por execução.

```bash
# sem alterar o host
export AFL_I_DONT_CARE_ABOUT_MISSING_CRASHES=1 AFL_SKIP_CPUFREQ=1

# alterando o host: guarde, altere, restaure (anote os dois valores no log.md)
antes=$(cat /proc/sys/kernel/core_pattern)
echo core | sudo tee /proc/sys/kernel/core_pattern
# ... campanha ...
echo "$antes" | sudo tee /proc/sys/kernel/core_pattern        # restauração
```

`sudo afl-system-config` ajusta vários parâmetros de uma vez e desliga proteções do sistema; não há
comando inverso além de reiniciar. Só em VM descartável. Em macOS é ele que resolve o erro
`shmget() failed` (`não verificado`).

## Estado de verificação (2026-11-26, mantido em 2026-11-27)

- `conferido` (opções batem com `--help`, sem execução contra alvo), em Kali Rolling: AFL++ 5.02c
  (`afl-fuzz`, `afl-cc`, `afl-cmin`, `afl-tmin`, `afl-showmap`, `afl-system-config`), `clang` 21.1.8 com
  runtimes fuzzer, ASAN, UBSAN e MSAN, `gdb` 18.1, `gcov` 16.2.0, `radare2` 6.0.5, `addr2line`, `nm` e
  `strings` (binutils 2.47.50).
- `não instalado` no sistema de conferência: `lcov`, `llvm-cov` (só `llvm-cov-21`), `afl-cov`, QEMU e
  FRIDA mode do AFL++, `cargo` e cargo-fuzz, Atheris, Jazzer.
- `não verificado`: essas ferramentas; macOS; o preparo de host acima; os laços de deduplicação e
  minimização de [triagem-de-crashes.md](triagem-de-crashes.md); a leitura do `afl-showmap` em binário sem
  instrumentação; se `cargo fuzz run --sanitizer none` dispensa o toolchain nightly; o argumento de
  diretório de corpus do Jazzer; a compatibilidade do Atheris com a versão corrente do Python. Nenhuma
  campanha foi executada.

Em outro sistema ou versão, confira `--help` antes de usar.
