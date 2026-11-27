# Binário nativo: investigação caixa-preta, Ghidra, diff e harness

Serve à seção 4 do `SKILL.md`, passos 4.5 a 4.7. Os gates e as proibições também estão no `SKILL.md`. Estado (2026-11-26): opções de `r2`/`radiff2` e os comandos internos (`afl`, `ii`, `iE`, `ie`, `izz`, `agCd`, `agfd`, `axt`, `pdf`, `pdc`, `afCc`, `~`) `conferido` contra a ajuda do radare2 6.0.5 em Kali Rolling, sem rodar sobre artefato; `analyzeHeadless` `não verificado` (Ghidra `não instalado` lá). Em outra versão, confira `--help`.

### 4.5 Investigação caixa-preta

São cinco passos: **mapear → ranquear → perguntar ao grafo → caçar →
relatar**. O mapa e a investigação padrão são **só estáticos**: nunca execute, anexe ou faça
fuzzing do alvo sem decisão explícita (fases dinâmicas executam código desconhecido).

**Passo 1 — Mapear** (funções, imports, xrefs, strings, grafo):

```bash
r2 -A -q -c 'afl' alvo > funcs.txt              # endereço, tamanho, blocos, nome
r2 -A -q -c 'ii; iE; ie' alvo > superficie.txt  # imports, exports, entry points
r2 -A -q -c 'izz' alvo > strings_all.txt        # strings no binário inteiro
r2 -A -q -c 'agCd' alvo > callgraph.dot         # grafo de chamadas global (graphviz)
r2 -A -q -c 'axt @ sym.imp.memcpy' alvo         # quem chama um import sensível
r2 -A -q -c 'pdf @ main' alvo                    # disassembly de uma função
r2 -A -q -c 'pdc @ main' alvo                    # pseudo-C (rascunho, decompiler_inferred)
```

Em binários grandes, `-A` (aaa) é lento; o modo rápido é só metadados (`rabin2 -I
-i -E -l -z`) e **não pode afirmar que houve análise profunda**.

**Passo 2 — Ranquear.** Ordem: **ingress externo antes de superfícies genéricas de
sink**. Por formato, procure:

| Artefato | Ingress que interessa | Seguimento para fuzzing |
|---|---|---|
| App Mach-O | Handlers de URL/arquivo, listeners XPC (callback ObjC e `xpc_*`), `externalMethod` IOKit, callbacks de WebView, metadados do bundle | Rastrear o handler, depois extrair harness estreito |
| ELF executável | Entry do processo, canais de entrada importados, APIs exportadas | Campanha só quando existe contrato de entrada |
| Módulo de kernel ELF | Dispatchers `unlocked_ioctl`/`compat_ioctl` | Harness de IOCTL ou snapshot fuzzing |
| PE EXE | Entry, `ServiceMain`, canais importados (Winsock, leitura de registro) | Execução primeiro, salvo harness pronto |
| PE DLL | Exports ligados às funções recuperadas | Harness tipado do export |
| Driver PE | Dispatchers `EvtIoDeviceControl`/`DispatchDeviceControl` | Harness de IOCTL ou snapshot fuzzing |

Vocabulário de sink (semente, não lista fechada): cópias de string shlwapi/MBCS,
cópias de memória `Rtl*`, ingest Winsock, leitura de registro, carga dinâmica, marcadores SEH;
`DeviceIoControl` e `IOConnectCall*` contam como **sinks que cruzam fronteira**; `LoadLibrary`
fica como superfície (o CVE típico dele é plantio no search path e ranqueá-lo afoga o resto).
Seletores Objective-C/Swift são **candidatos de callback de framework**, não entrada controlada.

Métrica registrada por função: complexidade ciclomática do CFG, nas análises profundas
(venceu path homology numa avaliação em binários reais). Anote-a junto de cada função candidata:

```bash
r2 -A -q -c 'afCc @ sym.parse_header' alvo      # complexidade ciclomática de uma função
r2 -A -q -c 'agfd @ sym.parse_header' alvo > cfg.dot   # CFG em blocos básicos
```

**Passo 3 — Fronteira de parser.** Em apps GUI, XPC, handlers de URL e callbacks de protocolo, o
alvo útil raramente é o callback do framework: é o parser ou helper de protocolo por trás.
Procure caminhos **limitados** no grafo direto do ingress recuperado até funções internas que
chamam diretamente superfícies de parser conhecidas. Anote: ingress de partida, função interna de
fronteira, superfície de parser chamada, caminho e profundidade, camada (`xref_backed` ou
`observed_runtime`). Quando dispatch dinâmico Swift/ObjC esconde a aresta, um backtrace de Frida
com o ingress e o chamador do parser no mesmo stack recupera a fronteira (`frida-instrumentation`). Fronteira de
parser é estrutura, **não prova de taint** de bytes do atacante.

**Passo 4 — Caça dirigida (hunt).** Perguntas que o passe automático não faz:

- **Âncora de string:** ache strings, pegue as xrefs, agrupe as funções que referenciam em
  **famílias** (handlers irmãos que compartilham vocabulário).
  ```bash
  r2 -A -q -c 'izz~blob' alvo                   # endereço da string (~ = grep interno)
  r2 -A -q -c 'axt @ 0x<endereço_da_string>' alvo   # funções que a usam
  ```
  Para cada família anote membros (nome, tamanho), callees compartilhados, chamadas entre membros.
- **Resíduo de chokepoint:** "quais chamadores de X nunca alcançam o validador Y". Liste
  chamadores de X (`axt @ sym.X`, recursivo até profundidade limitada), chamadores de Y, subtraia.

Limites: família de âncora é pista de revisão; **ausência de aresta não prova fluxo** (ponteiros de
função, wrappers e lacunas do disassembler escondem arestas), e **presença de aresta não é proteção**
(chamada morta ou dominada esvazia o resíduo sem sanitizar nada). Resíduo vazio nunca é cobertura.
Se truncar a lista, diga "N de M" e mantenha a ordem por peso de xref.

**Consistência entre irmãos (siblings).** Forme grupos de funções que deveriam se comportar igual
em segurança (famílias de âncora, mesmo callee distintivo — helpers ubíquos não colam o grupo —,
pseudocódigo parecido com confiança menor). Para cada membro, monte o vetor de checagens: helpers
chamados e constantes de comparação. Marque o membro que pula uma checagem que a maioria faz
(mínimo de 3 membros por grupo). Regras: só acha fraqueza **assimétrica**; grupo totalmente
consistente está *não examinado*, não seguro; presença de checagem é sintática; membro sem
evidência numa coluna é retido dessa coluna, nunca vira outlier falso; cada outlier leva receita
de refutação e explicações alternativas (papel diferente, wrapper, código morto, falha do
decompilador, grupo mal formado). A formação dos grupos é influenciável pelo atacante: uma função
moldada para não agrupar com as irmãs fica fora do alcance desta técnica.

**Passo 5 — Relatório.** Separe sempre:
1. fatos sustentados por cabeçalho, xref, execução ou crash;
2. inferências estruturais úteis para revisão, mas que não são findings;
3. hipóteses que ainda precisam de execução, replay, SMT ou causa raiz.

Entregue os **três melhores leads** e a **fila de prioridade** das próximas ações de evidência, e
pare aí salvo pedido de continuar.

**Gate da investigação:** cada lead tem camada de evidência, e nenhum é chamado de vulnerabilidade
sem passar pela `exploitability-validation`.

### 4.6 Ghidra headless e diff de versões

```bash
# importar com auto-análise, sem salvar o projeto (análise descartável)
analyzeHeadless /tmp/ghproj alvo -import ./alvo -readOnly
# importar e rodar um script seu de exportação (decompilação, xrefs) após a análise
# MeuExport.java é um script que você escreve; sem ele, use a GUI ou `r2 -A -q -c 'pdc @ <função>'` (rascunho)
analyzeHeadless /tmp/ghproj alvo -import ./alvo -scriptPath ./scripts -postScript MeuExport.java -deleteProject
# reprocessar programa já importado
analyzeHeadless /tmp/ghproj alvo -process alvo -postScript MeuExport.java -readOnly
```

A criação do projeto em binário grande leva minutos (reserve até 3600 s para esse
passo). Sem Ghidra, caia para r2 e depois `objdump -d` — fidelidade reduzida, sem
decompilação nem tipos: registre isso no relatório.

**Patch diff (o que a correção mudou):**

1. Importe o binário pré-patch e o pós-patch (dois programas, mesma auto-análise).
2. Pareie funções. Por nome só funciona se nenhum lado for stripped. Para stripped/renomeado, a
   cascata é: nome exato → hash de decompilação normalizada → âncoras de string/import →
   propagação pelo grafo de chamadas → similaridade de decompilação. Função ambígua fica **não
   pareada**, nunca forçada. Publicamente: Ghidra Version Tracking (GUI) ou
   ```bash
   radiff2 -A -C antigo novo        # pares de funções com taxa de similaridade (limiar padrão 70%)
   radiff2 -A -g sym.parse antigo novo > diff.dot
   ```
3. Classifique cada par: renomeação ou rebase pura não é mudança de código; estrutura igual com
   constantes hex diferentes = "constants changed" (típico de checagem de limite); alvos de
   chamada diferentes (mapeados pelo pareamento) = "call targets changed".
4. Comece a auditoria pelas funções **adicionadas/alteradas**, ignorando as auto-nomeadas, e
   verifique primeiro os pares de camada baixa (pareados por similaridade).

O diff registra mudanças de binário/import/marcadores sem afirmar alcançabilidade. Qualidade do
pareamento depende da cobertura de decompilação dos dois lados.
**Gate:** lista de pares alterados com tier de pareamento, não pareados listados à parte, e a
fidelidade da ferramenta usada registrada.

### 4.7 Passagem para harness e fuzzing

Só escreva harness quando a fronteira for mecanicamente definida: `LLVMFuzzerTestOneInput` já
existente; export com ABI `(const uint8_t *, size_t)` ou C-string NUL-terminada; IOCTL com device e
código conhecidos. Callback de app/XPC/WebView fica em "precisa de rastreio em execução" até haver
a fronteira de parser e um contrato chamável. Jogar AFL no artefato inteiro (GUI, DLL, driver) não
gera evidência útil. Detalhes: `fuzzing`.

Perfil de corpus (amostras de entrada colhidas do alvo): agrupe por família, veja bytes constantes
por offset (magic/reservado), procure campos de tamanho comparando u16/u32 do cabeçalho com o
tamanho real do arquivo, meça entropia. Corpo de alta entropia = comprimido/cifrado, só o envelope
é fuzzável. Tudo isso é estatística de byte, não fato de formato, e amostras do alvo podem ter
sido escritas pelo atacante.
**Gate:** harness só com contrato chamável explícito; senão, o lead segue como "precisa de
rastreio".
