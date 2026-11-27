# CLI do Frida: instalação, linhas de comando, API e estado de verificação

Serve aos passos 3, 4, 5 e 9 do [SKILL.md](SKILL.md), sempre que for preciso montar uma linha de comando.

## Instalação

```bash
pipx install frida-tools        # alternativa: uv tool install frida-tools
frida --version                 # versão do cliente
```

Alvo remoto ou mobile: `frida-server` da mesma versão do cliente e da arquitetura do alvo.

## Reconhecimento

```bash
frida-ps                        # processos locais
frida-ps -Uai                   # apps instalados no device USB, com identificador
frida-ps -H 127.0.0.1           # frida-server alcançado por túnel
sha256sum /proc/<PID>/exe       # identidade do binário antes de um attach por PID (Linux)
```

## Trace de API

```bash
# spawn, 30 s
timeout 30 frida-trace -f ./app -i 'open*' -i 'read' -i 'write' -i 'recv*' -i 'send*' -i 'connect' -i 'execve' -o trace.log
frida-trace -p <PID> -i 'open*' -i 'recv*'             # attach por PID
frida-trace -U -f com.exemplo.app -i 'open*'           # USB, spawn pelo identificador
frida-trace -U -f com.exemplo.app -j 'com.exemplo.crypto.*!*'    # métodos Java por padrão classe!método
frida-trace -U -f com.exemplo.app -m '-[SignerService *]'        # métodos Objective-C
```

O `frida-trace` gera um handler por função casada na pasta `__handlers__` do diretório corrente; por
padrão só registra o nome. Edite dentro do `defineHandler({ ... })` do arquivo gerado:

```javascript
defineHandler({
  onEnter(log, args, state) { log('open(' + args[0].readUtf8String() + ', ' + args[1].toInt32() + ')'); },
  onLeave(log, retval, state) { }
});
```

Guarde a saída e a pasta `__handlers__`: é o que torna o trace reproduzível.

## Script próprio

```bash
frida -f ./app -l sinks.js -q -t 30 --kill-on-exit -o run.log -- <args>   # spawn, 30 s
frida -p <PID> -l sinks.js -q -t 30 -o run.log                            # attach por PID
```

Sem `--kill-on-exit` o processo criado continua vivo depois que o Frida sai. Num spawn o alvo é retomado
automaticamente; `--pause` o deixa parado até `%resume` no REPL.

Verificação de patch, mesmo PoC nos dois binários:

```bash
sha256sum ./build-orig/app ./build-patched/app
frida -f ./build-orig/app    -l sinks.js -q -t 30 --kill-on-exit -o before.log -- poc.txt
frida -f ./build-patched/app -l sinks.js -q -t 30 --kill-on-exit -o after.log  -- poc.txt
```

## Flags

`frida`:

| Flag | Efeito |
|---|---|
| `-U` / `-H host[:porta]` / `-D id` | Device USB / frida-server remoto (porta padrão 27042) / device por id |
| `-f ARQ` | Spawn de ARQ (ou do identificador do app) |
| `-p PID` / `-n NOME` / `-N IDENT` / `-F` | Attach por PID / nome / identificador / app em primeiro plano |
| `-W PADRÃO` | Aguarda um spawn que case com o padrão |
| `-l script.js` | Carrega o script (recarrega ao salvar; `%reload` manual) |
| `-e CÓDIGO` | Avalia código |
| `-q` | Modo quieto: sem prompt, sai depois de `-l`/`-e` |
| `-t SEG` | Em modo `-q`, segundos de espera antes de terminar (`inf` para sempre) |
| `-o ARQ` | Grava a saída em arquivo |
| `--pause` | Deixa a thread principal parada depois do spawn |
| `--kill-on-exit` | Mata o processo criado ao sair |
| `--stdio inherit\|pipe` | E/S do processo criado (padrão `inherit`) |
| `--env K=V` | Variável de ambiente no spawn |
| `--runtime qjs\|v8` | Runtime de script |
| `--` | Separa os argumentos do programa criado |

`frida-trace`: `-i [MOD!]FUNC` inclui (glob), `-x` exclui, `-I MOD` / `-X MOD` incluem ou excluem módulo
inteiro, `-a MOD!OFFSET` função não exportada, `-T` imports do programa, `-t MOD` imports de um módulo,
`-s SÍMBOLO` símbolo de debug, `-m`/`-M` método Objective-C, `-j`/`-J` método Java, `-S arq.js` script de
inicialização, `-P JSON` parâmetros, `-d` decora com o nome do módulo, `-o` saída em arquivo. A ordem de
`-i/-x/-I/-X` importa.

**Atenção ao `-t`:** em `frida` é tempo em segundos; em `frida-trace` é "imports de um módulo". Para
limitar a duração do `frida-trace`, use `timeout` por fora.

`frida-ps`: `-U`, `-H`, `-D`, `-a` (só aplicações), `-ai` (todas as instaladas), `-j` (JSON).

## API: Frida 16 → 17

| Frida 16 | Frida 17 |
|---|---|
| `Module.findExportByName(null, 'open')` | `Module.findGlobalExportByName('open')` (devolve `null` se não achar) ou `Module.getGlobalExportByName('open')` (lança erro) |
| `Module.findExportByName('libc.so', 'open')` | `Process.getModuleByName('libc.so').findExportByName('open')` |
| `Memory.readUtf8String(p)` | `p.readUtf8String()` |
| `Java`, `ObjC` sempre presentes | Fornecidos pelo REPL e pelo `frida-trace` do `frida-tools` 14 ou posterior; agente carregado por bindings ou gadget precisa ser empacotado com `frida-compile` incluindo a bridge |

Em `Interceptor.attach`: `args` é um vetor de `NativePointer`; em `onLeave`, `retval.replace(...)` troca o
retorno e o objeto `retval` é reciclado (copie com `ptr(retval.toString())` para guardar);
`this.returnAddress` e `this.context` existem por invocação. Omita o callback que não usa: cada um custa.

## Estado de verificação (2026-11-26, mantido em 2026-11-27)

- `conferido` em Kali Rolling: só `addr2line` (binutils 2.47.50).
- `não instalado` no sistema de conferência: `frida-tools` (`frida`, `frida-trace`, `frida-ps`),
  `frida-server`, `jadx`, `adb`.
- Flags acima conferidas contra o código-fonte do `frida-tools` (`application.py`, `repl.py`, `tracer.py`,
  `ps.py`), não contra `--help`; `-j`/`-J` do `frida-trace` não foram conferidas.
- `não verificado`: todos os comandos e scripts desta pasta, em Linux, macOS, Android e iOS; a
  disponibilidade das bridges por via de carga; a profundidade máxima de `Thread.backtrace`; as opções
  de autenticação do `frida-server`.

Em outro sistema ou versão, confira `--help` antes de usar.
