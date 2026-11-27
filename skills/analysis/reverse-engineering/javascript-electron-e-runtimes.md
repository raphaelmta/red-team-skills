# JavaScript, Electron e runtimes JS empacotados

Serve à seção 5 do `SKILL.md` (roteado pela seção 3: `app.asar`, Node SEA, Bun, Deno, `.jsc`). Os gates e as proibições também estão no `SKILL.md`. Estado (2026-11-26): `readelf`, `objcopy --dump-section`, `rabin2 -S`, `xxd`, `strings` e `grep` `conferido` contra `--help` em Kali Rolling; `npx @electron/asar` e `@electron/fuses` (exigem download), o script `notes.py` e os casos Mach-O/PE ficam `não verificado`. Em outra versão, confira `--help`.

## 5. JavaScript / Electron e runtimes JS empacotados

### 5.1 Electron: extrair a camada de aplicação

```bash
find App -name 'app.asar*'                     # resources/app.asar e app.asar.unpacked/
npx @electron/asar list app.asar | head
npx @electron/asar extract app.asar ./app_src  # arquivos unpacked vêm de app.asar.unpacked/
sha256sum app.asar
```

Ordem de leitura: `package.json` (`main`) → processo principal → construtores `BrowserWindow`/
`BrowserView`/`WebContentsView` e seus `webPreferences` (preload, `contextIsolation`,
`nodeIntegration`, `sandbox`) → preloads → canais IPC → renderers.

- Só valores **explicitamente presentes** em `webPreferences` são observações. Não substitua
  padrões do Electron que dependem de versão; opções montadas dinamicamente, spreads não
  resolvidos e nomes de canal IPC calculados ficam desconhecidos.
- Propriedade chamada `preload` fora de configuração de `BrowserWindow` comprovada não é entry
  point. Associação estática de preload não prova que o Electron carregou o arquivo.
- Nome de método familiar não estabelece a API Electron/Node: confirme o receptor (import real).
- Integridade ASAR: se arquivos unpacked divergem do hash declarado (app re-assinado), registre a
  contradição (caminho, hash declarado e calculado) e trate os bytes como não confiáveis.
- Arquivo que não parseia ou source map ilegível é escopo desconhecido, não ausência.

**Gate:** `app.asar` e companions unpacked com hash; entry, preloads e `webPreferences` explícitos
anotados; contradições de integridade registradas.

### 5.2 Fuses do Electron

```bash
npx @electron/fuses read --app /Applications/Foo.app   # ou o executável principal (Win/Linux)
```

No macOS o fio de fuses fica no `Electron Framework`; no Windows/Linux, no executável principal
(não no `app.asar`). Bytes: `0x30` desligado, `0x31` ligado, `0x72` removido (removido ≠ ligado).
Fuses relevantes: `RunAsNode` (`ELECTRON_RUN_AS_NODE`), `EnableNodeOptionsEnvironmentVariable`,
`EnableNodeCliInspectArguments` (`--inspect`), `EnableEmbeddedAsarIntegrityValidation`,
`OnlyLoadAppFromAsar`. Integridade ASAR embutida só é compilada no macOS e Windows: num ELF Linux o
byte é observado mas o efeito é desconhecido. Nenhum sentinel = estado desconhecido, não
desligado; mais de um sentinel = reporte todos. **Confira os fuses antes de tentar `--inspect`** no
processo principal: com o fuse desligado o app ignora a flag. Fuses não provam que o app não abre
um inspector por outro meio (`app.commandLine`, switch de remote debugging no código).
**Gate:** estado de cada fuse (ou `unknown`) anotado por fatia/plataforma antes de qualquer
tentativa em execução.

### 5.3 JavaScript minificado e source maps

Source map presente (`//# sourceMappingURL=`, `.map`) recupera nomes e caminhos originais; o mapa
não tem precisão verificada. Desempacotar bundles webpack/esbuild em módulos é derivação:
faixas de byte do original são a âncora; nomes originais de variáveis e equivalência em execução
continuam desconhecidos. Bundle scope-hoisted pode não se dividir em módulos. Rotas e endpoints
achados por padrão estático são candidatos, não alcançabilidade nem a lista completa.

### 5.4 Node.js SEA

O blob fica numa nota ELF `NODE_SEA_BLOB`, num recurso PE `NODE_SEA_BLOB` ou na seção
`NODE_SEA,__NODE_SEA_BLOB` (Mach-O); o fuse é a string `NODE_SEA_FUSE_fce680ab2cc467b6e072b8b5df1996b2`
com `:1` quando ativo.

```bash
grep -c 'NODE_SEA_FUSE_fce680ab2cc467b6e072b8b5df1996b2:1' app   # fuse virado (>0)
readelf -lW app | grep NOTE                    # Offset, FileSiz e Align de cada PT_NOTE
readelf -nW app | grep -B1 -A3 NODE_SEA_BLOB   # confirma o dono (não mostra o offset)
python3 -I notes.py app <Offset_do_PT_NOTE> <FileSiz> <Align>   # imprime desc_offset/desc_size
dd if=app of=sea.blob bs=1 skip=$((<desc_offset>)) count=<desc_size>
strings -a -n 8 sea.blob | head
```

`notes.py` (percorre as notas de um PT_NOTE: cabeçalho de 12 bytes `namesz, descsz, type`, nome e
descritor arredondados ao alinhamento do segmento):

```python
import struct, sys
# uso: python3 -I notes.py <arquivo> <offset> <tamanho> [alinhamento=4]
f, off, size = sys.argv[1], int(sys.argv[2], 0), int(sys.argv[3], 0)
a = int(sys.argv[4]) if len(sys.argv) > 4 else 4
r = lambda n: (n + a - 1) & ~(a - 1)
d = open(f, "rb").read()[off:off + size]; p = 0
while p + 12 <= len(d):
    nsz, dsz, typ = struct.unpack_from("<III", d, p)
    name = d[p + 12:p + 12 + nsz].rstrip(b"\0").decode(errors="replace")
    print(name, hex(typ), "desc_offset=%#x desc_size=%d" % (off + p + 12 + r(nsz), dsz))
    p += 12 + r(nsz) + r(dsz)
```

Em ELF, os `PT_NOTE` (program headers) são autoritativos; entradas `SHT_NOTE` podem ter ficado
velhas após a injeção (por isso o offset vem do `readelf -lW`, não do `-SW`). O blob contém o script principal (CommonJS ou módulo), assets, e
opcionalmente snapshot e code cache V8. App só com snapshot não tem script principal recuperável.
Sentinel é observação estática: texto parecido dentro de script/asset também casa.
**Gate:** blob copiado com hash, offset de origem registrado, script principal identificado ou
marcado ausente (só snapshot).

### 5.5 Bun `--compile` e `deno compile`

```bash
objcopy --dump-section .bun=bun_graph.bin app_bun      # ELF/PE
rabin2 -S app_bun_macho | grep __bun                   # Mach-O: paddr e size da seção __BUN,__bun
dd if=app_bun_macho of=bun_graph.bin bs=1 skip=$((<paddr>)) count=$((<size>))
strings -a -n 8 bun_graph.bin | grep -E '/\$bunfs/|\.js'
readelf -nW app_deno | grep -B1 -A3 SUI                # Deno ELF (nota SUI, nome d3n0l4nd)
```

Bun: o grafo de módulos (nomes como `/$bunfs/root/main.js`, source maps, bytecode) é a camada de
aplicação; bytecode fica como evidência, não é decodificado; o layout não carrega versão do Bun.
Deno: o sistema de arquivos virtual embutido é a camada de aplicação; metadados incluem argv,
flags V8, permissões e **valores de `--env-file` e bytes de CA** da compilação (trate como
segredos ao compartilhar evidência); o snapshot npm não é decodificado. Decodificar o layout
completo desses grafos não tem ferramenta pública conferida aqui: extraia os bytes, procure
JavaScript legível, e registre o resto como desconhecido.
**Gate:** seção extraída com hash; arquivos JS legíveis listados; o que não foi decodificado
(bytecode, VFS, snapshot npm) declarado desconhecido.

### 5.6 V8 code cache (`.jsc`, bytenode)

```bash
xxd -l 32 -g 4 -e modulo.jsc     # palavras de 32 bits little-endian do cabeçalho
```

Payload é heap V8 serializado, **não é fonte**: nenhuma lógica é recuperada sem um decompilador
fixado à versão exata do V8. Layout atual (Node 24): sete palavras (cabeçalho de 28 ou 32 bytes);
só magic (metade alta `0xc0de`), tamanho do fonte (`0x08`) e tamanho do payload (`0x14`) são
confirmados. Layout de seis palavras (V8 8.8–11.7 / Node 16–20, cabeçalho de 24 bytes): payload
em `0x10`, e só magic e a relação de tamanho do payload são confirmados (tamanho do fonte é
inferido). O resto depende de versão.
**Gate:** registre hash e palavras do cabeçalho com o
status de cada uma; nunca afirme lógica recuperada.
