# Binary oracle: comandos e vereditos

Como ler símbolo e DWARF para saber se a função sobreviveu à compilação. Os gates que autorizam o descarte estão no `SKILL.md`. Estado (2026-11-26): opções de `nm` e `readelf` conferidas contra `--help`.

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

Nota de teste: função `static` inlinada em `-O2` some do `nm` e continua no DWARF. `folded` não tem comando
conferido aqui; sem evidência, trate como `symbol_present`.

Piso de cobertura, contando nomes do inventário presentes no binário:

```bash
LC_ALL=C nm -C binario_debug | awk '{print $NF}' | sort -u > simbolos.txt
grep -c -w -F -f nomes-do-projeto.txt simbolos.txt      # quantos dos nomes amostrados aparecem (não verificado)
```
