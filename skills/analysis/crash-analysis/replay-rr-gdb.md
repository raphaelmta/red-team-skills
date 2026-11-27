# Replay com rr e comandos do gdb

Serve à seção 4.4 do `SKILL.md`: replay interativo, comandos reversos, como voltar de um crash comum e
de um crash ASAN, inspeção e captura verbatim da sessão. O gate da gravação continua no `SKILL.md`.

Replay interativo (é o `gdb` com comandos reversos extras):
```bash
rr replay <diretório-do-trace>        # sem argumento: gravação mais recente
```
Dentro do `gdb`, `continue` roda até o crash. Comandos reversos:

| Comando | Efeito |
|---|---|
| `reverse-next` / `rn` | Volta passando por cima de chamadas |
| `reverse-step` / `rs` | Volta entrando em funções |
| `reverse-continue` / `rc` | Volta até o breakpoint anterior |
| `reverse-stepi` / `rsi` | Volta uma instrução |
| `reverse-nexti` / `rni` | Volta uma instrução sem entrar em chamadas |

**Crash comum:**
```
reverse-next 100     # volte N passos (ajuste N)
next                 # avance e observe a execução até o crash
```

**Crash ASAN:** o crash cai dentro do runtime do ASAN; o que interessa é a última instrução do
aplicativo antes dele.
```
bt                   # pilha
up                   # repita até o último frame do aplicativo (antes do runtime ASAN)
break *$pc           # breakpoint nessa posição
reverse-continue     # volta até a última instrução do app antes do ASAN
next                 # avance e observe até a falha
```

**Inspeção em qualquer ponto:** `print <var>`, `print *<ptr>`, `x/10xb <addr>`, `x/s <addr>`,
`info locals`, `info args`, `list` (fonte), `disassemble` (assembly), `layout src` / `layout asm`,
`set disassemble-next-line on`.

**Capturar a saída verbatim** (a hipótese exige saída real colada): ligue o log do `gdb` no início da
sessão. Verificado no `gdb` local:
```
set logging file rr-session.txt
set logging overwrite on
set logging enabled on
```
(gdb < 12: `set logging on`.)
Para sessões reproduzíveis, coloque os comandos num arquivo e carregue com `source <arquivo>` dentro do
`gdb`. Exemplo de ponto de observação que imprime e continua:
```
break arquivo.c:123
commands
  printf "variavel=%p\n", variavel
  continue
end
```
