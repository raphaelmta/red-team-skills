# Harness por engine

Serve ao passo 4 do `SKILL.md`. O gate (uma execução limpa com entrada válida) fica no `SKILL.md`.
Nenhum destes harnesses foi executado nesta revisão (`não verificado`).

Para AFL++ com executável que lê stdin ou arquivo não há harness: defina só o modo de entrada (stdin, ou
`@@` no lugar do caminho).

## libFuzzer (C/C++)

```c
#include <stdint.h>
#include <stddef.h>
int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size) {
    // decompor data nos parâmetros da função alvo; liberar tudo que alocar
    alvo_parse((const char *)data, size);
    return 0;
}
```

Escreva a partir da declaração da função (header) e dos tipos dos parâmetros. Quando a função recebe mais
de um argumento, os primeiros bytes viram tamanho e flags e o resto vira o payload. Libere o que o harness
alocar: vazamento do próprio harness polui a saída. Não guarde estado global entre chamadas.

Reexecutar uma entrada sem fuzzing: `./fuzz_alvo crash-xxxx`.

## Atheris (Python)

```python
import sys, atheris
with atheris.instrument_imports():
    import mypkg.parser
def TestOneInput(data):
    try:
        mypkg.parser.parse(data)
    except ValueError:        # exceção legítima de entrada malformada
        pass
atheris.Setup(sys.argv, TestOneInput)
atheris.Fuzz()
```

Capture os tipos de exceção que o parser documenta para entrada inválida; o achado é a exceção que não
deveria existir. O sinal de triagem é o tipo da exceção mais o traceback.

## cargo-fuzz (Rust)

Os alvos são do próprio crate, em `fuzz/fuzz_targets/*.rs`.

```bash
cargo install cargo-fuzz
cargo fuzz init            # cria fuzz/ com um alvo de exemplo
cargo fuzz add parse_input # novo alvo
cargo fuzz list
cargo +nightly fuzz run parse_input
```

O cargo-fuzz pede toolchain nightly. O padrão é `--sanitizer address`; `--sanitizer none` perde os achados
de ASAN e ainda pega panics. Sementes em `fuzz/corpus/<alvo>/`. Em crate com vários alvos, nomeie o alvo.

## Jazzer (JVM)

Classe com `public static void fuzzerTestOneInput(byte[] data)`, ou método `@FuzzTest` do JUnit.

```bash
jazzer --cp=<classpath> --target_class=com.example.ParserFuzz -max_total_time=600
```

O classpath pode conter só `.jar` ou `.class` do alvo: o Jazzer instrumenta o bytecode. Os argumentos do
libFuzzer entram com um traço só. Com JUnit, as sementes seguem a convenção
`src/test/resources/<pkg>/<Classe>Inputs`. Crashes são exceções não capturadas; os detectores do Jazzer
lançam tipos `FuzzerSecurityIssue*`.
