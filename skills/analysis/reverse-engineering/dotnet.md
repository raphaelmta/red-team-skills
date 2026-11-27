# .NET: assembly gerenciado, single-file bundle e NativeAOT

Serve à seção 6 do `SKILL.md`. Os gates e as proibições também estão no `SKILL.md`. Estado (2026-11-26): `objdump -p` `conferido` contra `--help` em Kali Rolling; `ilspycmd` `não verificado` (`não instalado` lá). Em outra versão, confira `--help`.

## 6. .NET

### 6.1 Assembly gerenciado (PE/CLI)

```bash
objdump -p App.dll | grep 'CLR Runtime Header'   # Entry e <RVA> <tamanho> CLR Runtime Header
objdump -p App.dll | awk '/CLR Runtime Header/ { print (($3 ~ /^0+$/ && $4 ~ /^0+$/) ? "sem CLR: PE nativo" : "CLR presente: candidato a assembly") }'
ilspycmd -l c App.dll                       # lista classes
ilspycmd -t Namespace.Tipo App.dll          # decompila um tipo
ilspycmd -il -t Namespace.Tipo App.dll      # IL do tipo
ilspycmd -p -o ./App_src App.dll            # projeto compilável inteiro
```

- C# decompilado é **reconstrução inferida**, não o fonte; metadados e IL são as observações.
- `.dll` ou declaração de tipo de arquivo não prova assembly válido: confirme metadados CLI.
- Assembly .NET Standard declara compatibilidade, não o runtime de fato; ReadyToRun indica .NET
  moderno.
- P/Invoke: o casamento nome/módulo declarado com exports nativos é ligação de declaração, não
  chamada executada nem a biblioteca que o runtime carregou. Inventário de imports declarados
  sustenta só afirmação positiva limitada: não exclui resolução dinâmica, código gerado ou
  protegido.
- Tokens de metadados são locais ao build e **não são endereços nativos**.
- Inspeção estática não executa o assembly nem observa o CLR.
- O `objdump -p` lista a linha `CLR Runtime Header` para **todo** PE; só RVA e tamanho não zero
  indicam o diretório.

**Gate:** diretório CLR não zero confirmado, hash do assembly, tipos/métodos de interesse
decompilados e rotulados como reconstrução.

### 6.2 Single-file bundle

Host nativo (PE/ELF/Mach-O) com marcador de bundle; o nome do arquivo não importa. Layouts:
1.0 (.NET Core 3.x), 2.0 (.NET 5), 6.0 (.NET 6+, membros sem compressão ou DEFLATE). Wrapper
cifrado/protegido está fora de escopo.

```bash
ilspycmd App                                # lista os assemblies do bundle quando é pacote
ilspycmd --bundle-entry App.dll -p -o ./App_src App
```

Inspecione cada assembly extraído como na 6.1, guardando o hash do host e de cada membro.
**Gate:** lista de membros do bundle e hash de cada assembly analisado.

### 6.3 NativeAOT

Código de máquina nativo: decompiladores de CIL **não** recuperam os corpos de método. Sem
metadados CLI, classifique como rota nativa (seção 4) e descreva a saída como pseudocódigo
inferido. Identifique pelos bytes e metadados do loader, não por sufixo. PDB/debug/dSYM só valem
se casarem com a imagem. Tipos recuperados não são o C# original. Unity IL2CPP (`global-metadata.dat`)
é formato próprio: fora do escopo desta skill.
**Gate:** rota nativa escolhida e saída rotulada
como pseudocódigo inferido.
