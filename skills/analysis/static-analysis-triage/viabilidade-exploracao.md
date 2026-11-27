# Viabilidade de exploração: mitigações, chain breaks e regras práticas

Serve ao passo 6.5 do [SKILL.md](SKILL.md): o que checar antes de qualquer tentativa de exploit de bug de memória. Os sinais de alerta e a regra de avaliação honesta ficam no `SKILL.md`. Seções numeradas citadas abaixo são as do [SKILL.md](SKILL.md).

## Comandos de checagem

```bash
LC_ALL=C readelf -h binario | grep Type:                 # DYN = PIE
LC_ALL=C readelf -lW binario | grep -E 'GNU_STACK|GNU_RELRO'
LC_ALL=C readelf -d binario | grep -E 'BIND_NOW|FLAGS'   # BIND_NOW + GNU_RELRO = Full RELRO
nm -D binario | grep __stack_chk_fail           # canary
ldd --version | head -1                         # glibc local
nm -D /lib/x86_64-linux-gnu/libc.so.6 | grep hook   # hooks existem?
```

> **Nota prática (de teste):** `LC_ALL=C` porque o `readelf` traduz os rótulos
> conforme o locale (ex.: "Tipo:" em pt-BR, e o `grep Type:` volta vazio, o que parece "sem PIE").

## Chain breaks

**Chain breaks** (qualquer elo quebrado derruba a cadeia inteira):

| Quebra | Impacto |
|---|---|
| Full RELRO | Sem GOT, sem `.fini_array`, sem `.init_array` |
| glibc >= 2.34 | Sem `__malloc_hook`/`__free_hook` (símbolos removidos) |
| glibc >= 2.38 | `%n` pode estar bloqueado (**teste empiricamente**, não confie só na versão) |
| `strcpy` em x86_64 | Só 6 bytes por endereço (corta no byte nulo) |
| Sem info leak + ASLR | Sem endereços para escrever |
| Canary + sem leak | Não dá para passar do canary |

## Regras práticas

- **6 bytes** (x86_64 + `strcpy`): `0x00007fff12345678` fica `78 56 34 12 ff 7f 00 00` e `strcpy`
  para no nulo: só 6 bytes. Sem ROP encadeado nem ret2libc com argumentos; dá para **um** endereço
  se for o último antes dos nulos, e para sobrescrita parcial (2-3 bytes dentro da página).
- **Full RELRO não bloqueia só a GOT**: `.got`, `.got.plt`, **`.fini_array`**, `.init_array` e
  `.dynamic` ficam no mesmo segmento RELRO e viram somente-leitura. Nota de teste:
  com RELRO **parcial** o `.fini_array` também caiu dentro do `GNU_RELRO` e a escrita deu SIGSEGV;
  confira a faixa do segmento (`binary-exploitation` 3.4) antes de mirar nele.
- **Hooks**: glibc < 2.34 tem `__malloc_hook`/`__free_hook`; >= 2.34 não tem.
- **`%n`**: glibc 2.38+ pode bloquear em certos contextos. Teste de verdade num programa mínimo
  com a format string em **memória gravável** e as flags do alvo, p.ex. `char f[]="%n"; printf(f,&x);`
  compilado com `gcc -O2 -D_FORTIFY_SOURCE=2` (bloqueado = aborta com `*** %n in writable segments
  detected ***`). Com format string literal o teste passa mesmo quando o bloqueio existe; o
  resultado depende de como o alvo foi compilado. Confira também se o alvo importa
  `__printf_chk` (`nm -D`); o teste completo de dois probes está em
  `binary-exploitation` 3.2.
- **Format string**: `%n` bloqueado = só leitura (`%p`, `%s`), ainda útil para vazar canary/libc.
  `%n` livre + Full RELRO = mire o endereço de retorno na pilha ou ponteiros em `.data`; sem Full
  RELRO = GOT (`.got.plt`); para `.fini_array`, confira a faixa do `GNU_RELRO`
  (`binary-exploitation` 3.4). Entrada vinda de `strcpy`: use `%hhn`, byte a byte.
- **Stack overflow**: com canary, só avança se vazar; sem canary, `strcpy`/`gets` limitam a 6 bytes
  (sobrescrita parcial, `one_gadget`) e `read`/`recv` dão controle total (ROP, ret2libc).
- **Heap**: glibc < 2.26 técnicas clássicas; 2.26-2.31 tcache; 2.32+ safe-linking (exige heap
  leak); 2.35+ hardening adicional.

**Se o óbvio está bloqueado**: outro alvo de escrita (GOT bloqueada: ponteiros de função em
`.data`, handlers de `atexit`; hooks bloqueados: `__exit_funcs`, exige bypass de `PTR_DEMANGLE`);
outra primitiva (ROP barrado por nulo: sobrescrita parcial, `one_gadget`); outro ambiente (Docker com
glibc mais antiga, ASLR desligado para testar, compilar sem mitigações para entender o bug).
