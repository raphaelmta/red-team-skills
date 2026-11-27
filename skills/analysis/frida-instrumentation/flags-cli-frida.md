# Instalação e flags da CLI do Frida

Serve à seção 2 do [SKILL.md](SKILL.md) e a qualquer passo que monte uma linha de comando de `frida`, `frida-trace` ou `frida-ps`. Seções numeradas citadas abaixo são as do [SKILL.md](SKILL.md).

Estado (2026-11-26): flags conferidas contra o código-fonte do `frida-tools`; `frida-tools` `não instalado` no sistema de conferência (Kali Rolling), então `--help` e execução ficam **não verificado**: confira `--help` na versão instalada.

## Instalação

```bash
pipx install frida-tools        # alternativa: uv tool install frida-tools
frida --version                 # versão do cliente
```

Alvos remotos/mobile: baixe o `frida-server` da mesma versão e arquitetura do alvo.

## Flags da CLI usadas aqui

Conferidas contra o código-fonte do `frida-tools` (`application.py`, `repl.py`, `tracer.py`, `ps.py`):

| Flag | Efeito |
|---|---|
| `-U` / `-H host[:porta]` / `-D id` / `-R` | dispositivo: USB / remoto / por id / frida-server remoto |
| `-f ARQ` | spawn de ARQ |
| `-n NOME` / `-p PID` / `-N IDENT` / `-F` | attach por nome / PID / identificador / app em primeiro plano |
| `-W PADRÃO` | aguarda um spawn que case com o padrão |
| `-l script.js` | carrega o script (recarrega ao salvar; `%reload` manual) |
| `-e CÓDIGO` | avalia código |
| `-q` | modo quieto: sem prompt, sai após `-l`/`-e` |
| `-t SEG` | segundos de espera antes de terminar em modo `-q` (`inf` para sempre) |
| `-o ARQ` | grava a saída em arquivo |
| `--pause` | deixa a thread principal parada após o spawn |
| `--kill-on-exit` | mata o programa spawnado ao sair do Frida |
| `--stdio inherit\|pipe` | stdio do spawn (padrão `inherit`) |
| `--env K=V` | variável de ambiente no spawn |
| `--runtime qjs\|v8` | runtime de script |
| `--` | separa argumentos do programa spawnado (`frida -f ./prog -- --flag valor`) |

`frida-trace`: `-i [MOD!]FUNC` inclui (glob), `-x` exclui, `-I MOD` / `-X MOD` incluem/excluem módulo
inteiro, `-a MOD!OFFSET` função não exportada, `-T` imports do programa, `-t MOD` imports de um módulo,
`-s SÍMBOLO` símbolo de debug, `-m`/`-M` método Objective-C, `-S arq.js` script de inicialização de sessão,
`-P JSON` expõe `parameters`, `-d` decora com nome do módulo, `-o` salva mensagens em arquivo.
A ordem de `-i/-x/-I/-X` importa (cada um age sobre o conjunto atual).
`frida-ps`: `-U`, `-H`, `-D`, `-a` (só aplicações), `-ai` (todas as instaladas: `-i` exige `-a`), `-j` (JSON).
