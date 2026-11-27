# Caminho sem fonte: gdb no binário e no core dump

Serve ao passo 10 do `SKILL.md`. A lista do que compõe a causa raiz mínima, o veredito e a contenção
ficam no `SKILL.md`. Opções do `gdb` conferidas contra a ajuda; nenhuma sessão foi executada nesta
revisão (`não verificado`).

## Identidade

```bash
sha256sum ./alvo; file ./alvo
LC_ALL=C readelf -n ./alvo | grep -A1 'Build ID'
```

`LC_ALL=C` porque o `readelf` traduz rótulos conforme o locale e o `grep` deixa de casar.

## Core dump

```bash
file core                                   # programa e linha de comando que o geraram
LC_ALL=C readelf -n core | grep -A3 'NT_FILE'   # arquivos mapeados no momento do crash
gdb -q ./alvo core
```

O core só vale com o binário e as bibliotecas exatos: se o `gdb` avisar que o core não foi gerado por
aquele executável, ou a pilha vier sem sentido, registre e não interprete. Dentro do `gdb`:

```
p $_siginfo.si_signo   # sinal que matou o processo (o gdb também o imprime ao abrir o core)
bt                     # pilha; em binário stripped, só endereços
x/i $pc                # instrução que falhou
info registers
info sharedlibrary     # módulos e bases
info proc mappings     # ou: info files
```

Core dump é um instante: mostra a instrução e os valores no momento da falha, não de onde vieram. Sem a
entrada para reexecutar, pare aí com veredito "Não reproduzido" e a hipótese rotulada como inferida.

## Reexecução sob gdb

Dentro do isolamento. O `gdb` desliga a randomização de endereços por padrão, então os endereços se
repetem entre execuções.

```bash
gdb -q --args ./alvo <args>            # entrada por arquivo
(gdb) run                              # ou: run < entrada.bin   (entrada por stdin)
```

No crash, colete o mesmo conjunto do core dump e mais:

```
x/8i $pc-16            # contexto da instrução (em x86 o desmonte para trás pode desalinhar)
p/x $_siginfo._sifields._sigfault.si_addr     # endereço que causou a falha (SIGSEGV)
info symbol $pc        # módulo e offset
```

Calcule o offset no módulo: endereço da instrução menos a base do módulo em `info proc mappings`. É esse
par (módulo, offset) que identifica a falha em outro ambiente.

## De onde veio o valor inválido

1. Identifique o operando: qual registrador ou posição de memória a instrução usou como endereço, índice
   ou divisor.
2. Recue na função (`disassemble`) até a instrução que carregou esse valor; ponha breakpoint nela
   (`break *0x<endereço>`) e reexecute. Se o valor veio da memória, use watchpoint de escrita na posição
   (`watch *(long *)0x<endereço>`) e reexecute para ver quem a escreveu.
3. Repita até chegar a uma leitura de entrada (`read`, `recv`, `fread`, `fgets`) ou a uma cópia
   (`memcpy`, `strcpy`). Essa função é o handler de entrada.
4. Ligue os bytes da entrada ao operando: altere um trecho da entrada por um padrão reconhecível,
   reexecute e veja se o operando muda junto. Guarde cada variante com hash.

Com `rr`, grave uma vez (`rr record ./alvo <args>`) e troque as reexecuções por `reverse-continue` com os
mesmos breakpoints e watchpoints.

Capture a sessão (`set logging file gdb-session.txt`, `set logging enabled on`) e cole os trechos na
hipótese sob `Saída real (gdb):`.

## Limites deste caminho

- Sem símbolos, "função" é um intervalo de endereços recuperado pelo desmontador; diga isso.
- Sem sanitizer, corrupção de heap costuma falhar longe da causa: o ponto do crash pode ser o `free` ou o
  `malloc` seguinte, não a escrita que corrompeu. Nesse caso a causa raiz mínima registra a falha
  observada e marca a escrita original como desconhecida.
- Influência de bytes da entrada sobre um registrador é observação; "controle" de ponteiro de instrução
  ou de escrita é conclusão que cabe a `binary-exploitation`.
