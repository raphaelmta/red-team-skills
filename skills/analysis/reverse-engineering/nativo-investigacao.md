# Binário nativo: investigação caixa-preta, decompilação em lote, diff e harness

Serve aos passos 4.5 a 4.7 do ramo nativo do `SKILL.md`. Os gates, os limites de cada técnica e a
proibição de executar o alvo ficam no `SKILL.md`. Estado: opções de `r2` e `radiff2` e os comandos
internos usados (`afl`, `ii`, `iE`, `ie`, `izz`, `agCd`, `agfd`, `axt`, `pdf`, `pdc`, `afCc`, `~`)
conferidos contra a ajuda do radare2 6.0.5, sem rodar sobre artefato; `analyzeHeadless` `não verificado`.

## 4.5 Investigação caixa-preta

Cinco passos: mapear, ranquear, achar a fronteira de parser, caça dirigida, relatar.

### Passo 1: mapear

Uma sessão só, para analisar uma vez (em binário grande a análise `-A` é lenta):

```bash
r2 -A -q -c 'afl > funcs.txt; ii > imports.txt; iE > exports.txt; ie > entradas.txt; izz > strings.txt; agCd > callgraph.dot' alvo
r2 -A -q -c 'axt @ sym.imp.memcpy' alvo         # quem chama um import sensível
r2 -A -q -c 'pdf @ entry0' alvo                  # desmontagem a partir do ponto de entrada
r2 -A -q -c 'pdf @ fcn.00401a30' alvo            # função sem símbolo: o nome vem de funcs.txt
r2 -A -q -c 'pdc @ fcn.00401a30' alvo            # pseudo-C (rascunho, camada decompiler_inferred)
```

Em binário stripped não existem `main` nem `sym.<nome>`: as funções aparecem como `fcn.<endereço>` e o
`main` se acha pelo argumento que `entry0` passa a `__libc_start_main`. Só imports (`sym.imp.*`) e exports
mantêm nome.

Modo rápido, só metadados: `rabin2 -I -i -E -l -z alvo`.

### Passo 2: ranquear

Por formato, a entrada externa que interessa:

| Artefato | Entrada que interessa | Seguimento |
|---|---|---|
| ELF executável | Ponto de entrada do processo, canais de leitura importados (`read`, `recv`, `fread`, `getenv`, argv), APIs exportadas | Campanha só quando existe contrato de entrada |
| Biblioteca ELF | Exports e o que eles alcançam | Harness tipado do export |
| Módulo de kernel ELF | Despachantes `unlocked_ioctl` e `compat_ioctl` | Harness de IOCTL |
| App Mach-O | Tratadores de URL e de arquivo, listeners XPC, `externalMethod` de IOKit, callbacks de WebView | Rastrear o tratador, depois harness estreito |
| PE EXE | Ponto de entrada, `ServiceMain`, canais importados (Winsock, leitura de registro) | Execução primeiro, salvo harness pronto |
| PE DLL | Exports ligados às funções recuperadas | Harness tipado do export |
| Driver PE | Despachantes `EvtIoDeviceControl` e `DispatchDeviceControl` | Harness de IOCTL |

Vocabulário de sink, como ponto de partida:

| Família | POSIX / ELF | Windows / PE |
|---|---|---|
| Cópia de string e memória | `strcpy`, `strcat`, `sprintf`, `memcpy`, `memmove`, `gets` | Cópias de `shlwapi`, variantes MBCS, `Rtl*Memory` |
| Formato | `printf`/`syslog` com formato não constante | Idem, variantes `w` |
| Execução de comando | `system`, `popen`, `exec*`, `posix_spawn` | `CreateProcess*`, `ShellExecute*`, `WinExec` |
| Carga dinâmica | `dlopen` | `LoadLibrary*` (fica como superfície: o problema típico é o caminho de busca) |
| Cruzamento de fronteira | `ioctl`, `IOConnectCall*` | `DeviceIoControl` |
| Alocação com tamanho calculado | `malloc`, `calloc`, `realloc`, `alloca` | `HeapAlloc`, `VirtualAlloc` |

Anote junto de cada função candidata a complexidade ciclomática, como critério de ordenação entre
candidatas de mesma classe:

```bash
r2 -A -q -c 'afCc @ fcn.00401a30' alvo                 # complexidade ciclomática
r2 -A -q -c 'agfd @ fcn.00401a30' alvo > cfg.dot       # grafo de blocos básicos
```

### Passo 3: fronteira de parser

Em apps com interface, XPC, tratadores de URL e callbacks de protocolo, o alvo útil raramente é o
callback do framework: é o parser ou a função de protocolo por trás. Procure caminhos curtos no grafo
direto, da entrada recuperada até funções internas que chamam diretamente uma superfície de parser.
Anote: entrada de partida, função de fronteira, superfície de parser chamada, caminho e profundidade,
camada (`xref_backed`). Quando o despacho dinâmico de Swift ou Objective-C esconde a aresta, uma pilha
capturada em execução, com a entrada e o chamador do parser juntos, recupera a fronteira: isso é passagem
para `frida-instrumentation`.

### Passo 4: caça dirigida

- **Âncora de string**: ache a string, pegue as referências e agrupe as funções que a usam em famílias
  (tratadores irmãos que compartilham vocabulário).
  ```bash
  r2 -A -q -c 'izz~blob' alvo                       # endereço da string (~ é o filtro interno)
  r2 -A -q -c 'axt @ 0x<endereço_da_string>' alvo   # funções que a usam
  ```
  Para cada família: membros (nome, tamanho), funções chamadas em comum, chamadas entre membros.
- **Resíduo de ponto de passagem**: "quais chamadores de X nunca alcançam o validador Y". Liste os
  chamadores de X (`axt`, recursivo até profundidade limitada), os de Y, e subtraia. Ponteiros de função,
  wrappers e lacunas do desmontador escondem arestas; chamada morta esvazia o resíduo sem validar nada.
- **Consistência entre irmãs**: grupos de funções que deveriam se comportar igual (mesma família de
  âncora, mesma função chamada distintiva; funções auxiliares usadas em todo lugar não formam grupo).
  Para cada membro, o vetor de checagens: funções auxiliares chamadas e constantes de comparação. Marque
  o membro que pula uma checagem que a maioria faz. Presença de checagem é sintática; membro sem
  evidência numa coluna fica fora dela, não vira discrepante. Explicações alternativas a escrever para
  cada discrepante: papel diferente, wrapper, código morto, falha do decompilador, grupo mal formado. A
  formação dos grupos é influenciável por quem escreveu o binário.

Em lista truncada, mantenha a ordem por número de referências.

### Passo 5: relatar

Três blocos separados: (1) fatos sustentados por cabeçalho, referência cruzada, execução ou crash;
(2) inferências estruturais úteis para revisão; (3) hipóteses que precisam de execução, replay, solver
ou causa raiz, cada uma com o teste que a decidiria.

## 4.6 Ghidra em lote e diff de versões

O diretório de projeto fica dentro do diretório de trabalho da análise.

```bash
# importar com auto-análise, sem salvar o projeto
analyzeHeadless ./ghproj alvo -import ./alvo -readOnly
# importar e rodar um script seu de exportação (decompilação, referências) depois da análise
analyzeHeadless ./ghproj alvo -import ./alvo -scriptPath ./scripts -postScript MeuExport.java -deleteProject
# reprocessar programa já importado
analyzeHeadless ./ghproj alvo -process alvo -postScript MeuExport.java -readOnly
```

`MeuExport.java` é um script que você escreve; sem ele, use a interface gráfica ou o `pdc` do `r2`. A
auto-análise de binário grande leva de minutos a mais de uma hora. Sem Ghidra: `r2` e depois
`objdump -d`, sem decompilação nem tipos.

**Diff de versões:**

1. Importe o binário de antes e o de depois com a mesma auto-análise.
2. Pareie funções. Por nome só funciona se nenhum lado for stripped. Para stripped ou renomeado, em
   cascata: nome exato → hash da decompilação normalizada → âncoras de string e import → propagação pelo
   grafo de chamadas → similaridade de decompilação. Ferramentas: Version Tracking do Ghidra (interface
   gráfica) ou
   ```bash
   radiff2 -A -C antigo novo                       # pares de funções com taxa de similaridade
   radiff2 -A -g <função> antigo novo > diff.dot   # diff do grafo de uma função
   ```
3. Classifique cada par: mesma estrutura com constantes diferentes (típico de checagem de limite);
   alvos de chamada diferentes; blocos acrescentados ou removidos.
4. Comece pelas funções acrescentadas e alteradas, e confira primeiro os pares de menor confiança (os
   pareados só por similaridade).

A qualidade do pareamento depende da cobertura de decompilação dos dois lados; registre o critério que
pareou cada função.

## 4.7 Passagem para harness

Fronteira mecanicamente definida é uma destas: `LLVMFuzzerTestOneInput` já existente; export com a forma
`(const uint8_t *, size_t)` ou string terminada em nulo; IOCTL com dispositivo e código conhecidos.
Callback de app, XPC ou WebView só entra depois de achada a fronteira de parser.

Perfil de amostras de entrada colhidas do alvo: agrupe por família, veja bytes constantes por offset
(magic, reservado), procure campos de tamanho comparando inteiros do cabeçalho com o tamanho real do
arquivo, meça entropia. Corpo de entropia alta é comprimido ou cifrado: só o envelope é fuzzável. Isso é
estatística de bytes, não fato de formato, e as amostras podem ter sido escritas por quem ataca.
