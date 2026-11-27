# Gravação e replay com rr; roteiro com gdb sem rr

Serve ao passo 5 do `SKILL.md`. O gate da gravação e a regra do que fazer sem `rr` ficam no `SKILL.md`.
Nenhum comando de `rr` foi executado nesta revisão (`não verificado`); os de `gdb` foram conferidos contra
a ajuda.

## Gravar

Grave o build de referência (o do passo 4):

```bash
rr record ./programa <args>                           # entrada por argumento
rr record ./programa <args> < attachments/crash.bin   # entrada por stdin
rr pack                                               # copia para dentro do trace os arquivos usados
```

`rr pack` sem argumento atua sobre a gravação mais recente (traces em `$_RR_TRACE_DIR/<aplicação>-<n>`,
padrão `~/.local/share/rr`). Sob `rr` o LeakSanitizer falha: use a exceção descrita em
[reproducao-asan.md](reproducao-asan.md).

Confira a gravação antes de confiar nela: `rr replay -e` entra no depurador onde o processo termina, e
esse fim precisa ser o mesmo crash da execução original.

## Replay

```bash
rr replay <diretório-do-trace>        # sem argumento: gravação mais recente
```

É o `gdb` com comandos reversos. `continue` roda até o crash.

| Comando | Efeito |
|---|---|
| `reverse-next` / `rn` | Volta passando por cima de chamadas |
| `reverse-step` / `rs` | Volta entrando em funções |
| `reverse-continue` / `rc` | Volta até o breakpoint ou watchpoint anterior |
| `reverse-stepi` / `rsi` | Volta uma instrução |
| `reverse-nexti` / `rni` | Volta uma instrução sem entrar em chamadas |

**Crash comum:**
```
reverse-next 100     # volte N passos (ajuste N)
next                 # avance e observe a execução até o crash
```

**Crash sob ASAN:** a parada acontece dentro do runtime do sanitizer; o que interessa é a última
instrução do programa antes dele.
```
bt                   # pilha
up                   # repita até o último frame do programa (antes do runtime do ASAN)
break *$pc           # breakpoint nessa posição
reverse-continue     # volta até a última instrução do programa antes do ASAN
next                 # avance e observe até a falha
```

**Quem escreveu este valor:** `watch -l <expressão>` no ponto da falha e `reverse-continue` param na
última escrita; repita para percorrer a cadeia de trás para a frente.

**Inspeção em qualquer ponto:** `print <var>`, `print *<ptr>`, `x/10xb <addr>`, `x/s <addr>`,
`info locals`, `info args`, `list`, `disassemble`, `x/i $pc`, `set disassemble-next-line on`.

## Capturar a saída

Ligue o log no início da sessão:
```
set logging file rr-session.txt
set logging overwrite on
set logging enabled on
```
(`gdb` anterior ao 12: `set logging on`.) Para sessão reproduzível, ponha os comandos num arquivo e
carregue com `source <arquivo>`. Ponto de observação que imprime e continua:
```
break arquivo.c:123
commands
  printf "variavel=%p\n", variavel
  continue
end
```

## Sem rr: gdb em reexecução

```bash
gdb -q --args ./programa <args>       # dentro do gdb: run   (ou: run < attachments/crash.bin)
```

O `gdb` desliga a randomização de endereços por padrão, e o alocador do ASAN costuma repetir os endereços
com a mesma entrada; confira isso comparando duas execuções antes de cruzar valores entre elas. Monte a
cadeia de frente para trás em várias execuções: breakpoint na alocação ou na origem do valor, um
`commands` com `printf` em cada modificação, watchpoint de escrita quando a origem for desconhecida. Cole
os trechos na hipótese sob `Saída real (gdb):`.
