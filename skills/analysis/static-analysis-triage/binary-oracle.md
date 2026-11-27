# Binary oracle: comandos e vereditos

Serve ao passo 4.5 do [SKILL.md](SKILL.md): como ler símbolo e DWARF para saber se a função sobreviveu à compilação. Os gates que autorizam (ou não) o descarte ficam no `SKILL.md`. Seções numeradas citadas abaixo são as do [SKILL.md](SKILL.md).

```bash
LC_ALL=C nm -C binario_debug | grep -w 'process_input'                       # símbolo próprio
LC_ALL=C readelf --debug-dump=info binario_debug | grep -B2 -A8 'DW_AT_name.*: process_input$'
```

| Veredito | Significado |
|---|---|
| `symbol_present` | Sobreviveu com símbolo correspondente |
| `inlined` | Está no DWARF (`DW_AT_inline`) mas sem símbolo próprio |
| `folded` | Fundida com outra por identical code folding |
| `absent` | Compilador ou linker removeu |

`nm` sozinho não separa `inlined` de `absent`: função inlinada pode sumir do `nm` (testado: `static`
inlinada em `-O2`); só o DWARF desempata. Nota: `folded` não tem comando público conferido aqui; sem
evidência, trate como `symbol_present`.
