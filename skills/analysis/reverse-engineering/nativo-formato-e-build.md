# Binário nativo: identidade, formato, dependências e build

Serve ao ramo nativo do `SKILL.md`, passos 4.1 a 4.4 (ELF, PE, Mach-O). Os gates e as proibições ficam no `SKILL.md`. Estado (2026-11-26): opções de `rabin2` (radare2 6.0.5), `readelf`, `objdump`, `nm` (binutils 2.47.50) e atributos do `pefile` `conferido` contra `--help` em Kali Rolling, sem rodar sobre artefato; `go version -m` e `cargo audit bin` `não verificado` (`não instalado` lá). Em outra versão, confira `--help`.

## Registro de identidade e comandos de identificação

```text
alvo: <caminho>   sha256: <hash>   tamanho: <bytes>   tipo: <saída de file / magic>
camada de aplicação: <ex.: CArchive PyInstaller, app.asar, bundle .NET>  hash: <...>
derivados: <arquivo extraído> sha256 <...> (de onde, com qual ferramenta e versão)
perguntas: Q1 ... Q2 ...
registro: <conclusão> | camada | evidência (comando + saída) | limite da busca | desconhecidos
```

```bash
export LC_ALL=C
file alvo; sha256sum alvo
xxd -l 64 alvo                                   # magic
strings -a -n 8 alvo | head -200                 # pistas de runtime e empacotador
grep -c -aPz 'MEI\x0c\x0b\x0a\x0b\x0e' alvo      # cookie do CArchive PyInstaller (>0 = presente)
readelf -n alvo 2>/dev/null | grep -E 'NODE_SEA_BLOB|SUI'       # notas ELF de empacotadores JS
objdump -h alvo 2>/dev/null | grep -E '\.bun|NODE_SEA'          # seções de empacotadores JS
```

## 4. Binário nativo (ELF / PE / Mach-O)

### 4.1 Intake e identidade

**Objetivo:** saber exatamente o que é o artefato antes de qualquer análise profunda.

```bash
rabin2 -I alvo            # arquitetura, bits, formato, stripped, linguagem detectada
readelf -h alvo           # ELF: classe, máquina, e_type (EXEC/DYN/REL), entry
objdump -f alvo           # qualquer formato BFD (PE incluso)
rabin2 -A app_universal   # Mach-O FAT: lista as fatias (arch/bits)
rabin2 -x app_universal   # extrai cada fatia para analisar separadamente
```

Registre: arquitetura **lida do cabeçalho** (COFF/ELF/Mach-O), para não misturar DLL 32 bits,
EXE 64 bits e driver ARM64; qual fatia do Mach-O universal você analisou; se é stripped.
Artefatos gerenciados embutidos (JAR/APK, .NET, Go, Rust) são sinais de runtime: volte ao roteamento.

### 4.2 Fatos de formato e mitigações (alegações de cabeçalho)

**ELF** — cada linha é `enabled`/`disabled`/`partial`/`unknown`/`not_applicable`:

```bash
readelf -hlW alvo | grep -E 'Type:|INTERP|GNU_STACK|GNU_RELRO'
readelf -dW alvo  | grep -E 'FLAGS|BIND_NOW|RPATH|RUNPATH|NEEDED|SONAME'
readelf --dyn-syms -W alvo | grep -E ' UND .*(__stack_chk_fail|_chk@)'
readelf -nW alvo           # build-id, notas de propriedade GNU (CET, BTI/PAC)
readelf -SW alvo | grep -E '\.symtab|\.debug_'
```

| Propriedade | Como ler | Ressalva |
|---|---|---|
| PIE | `ET_DYN` com `PT_INTERP`, ou `DF_1_PIE` | Derivado de dois campos |
| NX | flags de `PT_GNU_STACK` | Sem o cabeçalho: `unknown` (o padrão da arquitetura é só nota) |
| RELRO | `PT_GNU_RELRO` = parcial; + `BIND_NOW` = full | Full RELRO também protege `.fini_array`, não só a GOT (em teste de revisão anterior, o parcial também: quem decide é a faixa do segmento; a checagem está em `binary-exploitation`, verificação de alcance do RELRO) |
| Canary / FORTIFY | import **indefinido** dinâmico `__stack_chk_fail` / `*_chk` | Ausente = `unknown`; presente = algum código usa, não todo |
| RPATH/RUNPATH | `readelf -d` | Tokens `$ORIGIN`, `$LIB`, `$PLATFORM` ficam como escritos (não expanda contra o host) |

`NX`, `RELRO`, `RPATH` não se aplicam a `ET_REL` (objetos, módulos de kernel).

**PE:**

```bash
objdump -p app.exe        # DllCharacteristics, Data Directories, tabela de imports
python3 -c 'import pefile,sys; print(pefile.PE(sys.argv[1]).dump_info())' app.exe > app.pefile.txt
```

`DllCharacteristics` dá dynamic base (ASLR), high-entropy VA, NX, force integrity, no SEH, guard
CF. A Load Config dá security cookie (/GS), tabela SafeSEH (só PE32; em PE32+ é desconhecido por
definição), tabelas CFG/XFG/EH continuation. Leia `no_seh` e `safeseh` juntos: `no_seh` torna a
tabela de handlers irrelevante. Campos de load config só valem se o `Size` declarado cobre o campo
inteiro. Flags de guarda são declaração do linker, não prova de aplicação em execução. Diretório
de certificado presente = Authenticode **declarado**, não verificado.

**Mach-O:** flags `MH_PIE`, `MH_ALLOW_STACK_EXECUTION`, `MH_NO_HEAP_EXECUTION` no cabeçalho
(`rabin2 -H fatia`); `LC_CODE_SIGNATURE` presente ≠ assinatura válida; hardened runtime exige ler
a CodeDirectory (fica `unknown` só com o cabeçalho). Canary em Mach-O lido por nome
`___stack_chk_*` na tabela de símbolos é evidência de presença de nome, plantável.



### 4.3 Dependências, imports, exports e código antes do `main`

```bash
readelf -dW alvo | grep NEEDED          # ordem de DT_NEEDED (duplicatas importam)
readelf -VW alvo                        # versões GNU exigidas (ex.: maior GLIBC_x.y)
nm -D --undefined-only alvo | c++filt   # imports
nm -D --defined-only alvo               # exports ELF
rabin2 -i alvo; rabin2 -E alvo; rabin2 -l alvo   # imports/exports/libs em qualquer formato
readelf -dW alvo | grep -E 'INIT|FINI'  # DT_INIT/INIT_ARRAY/FINI_ARRAY
readelf -x .init_array alvo             # ponteiros dos construtores
python3 - app.exe <<'EOF'
import pefile, sys
pe = pefile.PE(sys.argv[1])
for e in getattr(pe, "DIRECTORY_ENTRY_IMPORT", []):
    print(e.dll, [i.name or i.ordinal for i in e.imports])
for e in getattr(pe, "DIRECTORY_ENTRY_DELAY_IMPORT", []):
    print("delay:", e.dll, [i.name or i.ordinal for i in e.imports])
print("imphash:", pe.get_imphash())
EOF
```

Ressalvas: `ldd` pode executar o loader do alvo; prefira `readelf -d`. A versão máxima de GLIBC
exigida não prova compatibilidade de ABI. imphash cobre só a tabela de import padrão (delay-load
fora). Import não resolvido, IAT carregada e forwards de export em outra DLL não são observados
estaticamente. Slot de construtor não resolvido não é ponteiro nulo; tabela ausente não prova
que não há construtor. Callbacks TLS de PE (no `dump_info`) rodam antes do entry point.

### 4.4 Identidade de build e debug

```bash
readelf -nW alvo | grep -A2 'Build ID'           # GNU build-id
readelf -p .gnu_debuglink alvo                    # nome do arquivo de debug separado + CRC
readelf -p .comment alvo                          # compilador declarado
readelf --debug-dump=info alvo | grep -E 'DW_AT_(producer|name|comp_dir)' | head
go version -m alvo_go                             # Go: versão, módulos, replaces, build settings
cargo audit bin alvo_rust                         # Rust com cargo-auditable (.dep-v0, JSON zlib)
strings -a alvo_rust | grep -oE '/rustc/[0-9a-f]{40}/' | sort -u   # commit do rustc (inferido)
```

- Go: build settings (`GOOS`, `vcs.revision`) ausentes não estabelecem a escolha de build; build
  em modo GOPATH pode ter lista de dependências vazia sem significar "sem dependências". Strings
  Go são `(ptr, len)` sem NUL: `strings` concatena literais vizinhos; strings montadas na pilha ou
  inline não aparecem em nenhuma varredura estática.
- Rust: o commit do rustc vem de um caminho em dados somente leitura, é inferência.
- DWARF ausente vale só para este arquivo (pode haver `.dwo`/debug separado).
- Usar DWARF e símbolos para descartar finding de análise de fonte ("a função sobreviveu à
  compilação?") é filtro de triagem, descrito em `static-analysis-triage`, "Binary oracle: a função sobreviveu à
  compilação?" (gates de proveniência, DWARF completo e alvo com vários binários).

## Locale dos comandos

`readelf` e `objdump` traduzem rótulos com locale traduzido e os `grep` deixam de casar; a regra de `LC_ALL=C` vale para todos os ramos e está no `SKILL.md`, em "Registro de identidade".

## Outros formatos reconhecidos

```bash
wasm2wat mod.wasm -o mod.wat                          # WebAssembly; o texto gerado não é o fonte
tshark -r arq -Y '<filtro>' -T fields -e <campo>      # captura gravada (.pcap, .pcapng)
```

Os marcadores de Bun e Deno mudam entre versões do empacotador (`não verificado` contra versões atuais); a regra de classificação está no `SKILL.md`, em "Roteamento".
