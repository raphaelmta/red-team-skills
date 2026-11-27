# Hooks por objetivo: unpin, parser, JNI, memória, Stalker e heap

Serve aos passos 4.7, 4.9 e 4.10 do [SKILL.md](SKILL.md): variações de hook conforme o que se quer observar, com as ressalvas e limites de cada uma. O que cada observação prova está na seção 6 do `SKILL.md`. Seções numeradas citadas abaixo são as do [SKILL.md](SKILL.md).

Estado: procedimentos **não verificado** por execução nesta revisão (2026-11-26).

## Hooks específicos por objetivo (4.7)

| Objetivo | O que fazer | Ressalva |
|---|---|---|
| SSL unpin (mobile/macOS/OpenSSL) | hook em `SSL_get_verify_result` (OpenSSL) e na validação do Security.framework (iOS/macOS) | Android `X509TrustManager` precisa da bridge Java, não embutida na Frida 17: use agente compilado com `frida-compile` que inclua `frida-java-bridge`; sem isso o bypass fica inativo |
| Trace parser/entrada (`binary-flow-trace`) | hooks em `recv`, `recvfrom`, `read` e entradas de parser de alto valor (`XML_Parse`, `xmlReadMemory`, `d2i_X509`, `jpeg_read_header`, `inflate`), registrando callsite relativo à base (ASLR) | prova que a função chamou a API **naquela execução**; não prova que os mesmos bytes chegaram a um sink posterior |
| Mapa JNI (`jni-trace`) | hook em `RegisterNatives` (cada instanciação `art::JNI<...>`, exceto o gêmeo CheckJNI): um evento por método nativo com nome, assinatura JNI, módulo e offset nativo | liga o `jadx` (que mostra qual classe declara o método `native`) ao código nativo (o offset diz qual função nativa o implementa); em processo não-ART nada é hookado; na Frida 17 sem bridge só vem o handle `jclass` cru, mas método/assinatura/módulo continuam corretos |
| Varredura de memória (`memory-scan`) | varrer memória RW anônima atrás de assinaturas (ELF, WebAssembly, DEX, Mach-O), reenumerando os ranges durante a execução (mapeamentos criados depois da largada também aparecem); com módulo nomeado, varrer só os ranges somente-leitura desse módulo, para detectar patch em memória | limites recomendados: 32 ranges por flush, 16 MiB totais, 100 achados; erros e limites aplicados vão no resumo. A comparação com o arquivo em disco não é coberta aqui |

Como fazer à mão: `Process.enumerateRanges('rw-')` lista as faixas RW (a mesma API aceita outras proteções);
`Process.findModuleByName(nome).enumerateRanges('r--')` lista as de um módulo; leia cada faixa com
`range.base.readByteArray(Math.min(range.size, LIMITE))` e procure os magic bytes (`7f 45 4c 46` ELF,
`00 61 73 6d` WebAssembly, `dex\n` DEX) respeitando os limites acima.

## Grafo de chamadas dinâmico e cobertura (4.9)

- **Call edges**: arestas chamador→callee onde o callee é código do alvo (binário principal ou biblioteca
  no mesmo diretório). Serve como complemento dinâmico do grafo estático: uma chamada indireta ou despacho de
  vtable que a análise estática não resolve é verdade-de-terreno aqui, porque a chamada executou. Um alvo
  alcançado assim derruba o veredito de "código morto". Bibliotecas do sistema ficam fora do Stalker
  (chamadas feitas de dentro delas, como callbacks, não são capturadas); nomes resolvem por `DebugSymbol`,
  então builds com símbolos rendem melhor. Captura é "melhor esforço" e experimental: o seguimento de threads
  do Stalker é instável em alguns builds (uma execução pode não seguir nada: repita).
- **Cobertura de blocos básicos**: via `Stalker.follow` com `events: { compile: true }` ou `block: true`
  (docs do Stalker). Só estale o módulo-alvo (e bibliotecas do seu diretório) para manter o overhead
  suportável. O alvo precisa permanecer vivo (stdin ou argumentos) depois do resume: um alvo que termina em
  cerca de 0,3 s do resume rende pouca ou nenhuma cobertura. Formato drcov para ferramentas de cobertura
  fica fora desta skill (sem gerador público verificado).
- Timers dentro do agente não são confiáveis entre instalações do Frida; esvazie os buffers
  com `Stalker.flush()` (ou ajuste `Stalker.queueDrainInterval`) a partir de um gatilho externo, como o fim da
  janela, e envie o resumo antes do teardown.

## Evidência de heap sem ASAN (4.10)

Para binários que você não consegue recompilar com ASAN (para os que consegue, prefira ASAN; ver
`crash-analysis`).

Procedimento à mão: hooke `malloc`, `calloc`, `realloc`, `memalign` e `free`; mantenha em memória do
agente uma tabela de blocos vivos e uma quarentena limitada de faixas liberadas; **não** envie evento por
alocação (agregue no agente e envie periodicamente); transmita só anomalias (com orçamento). No resumo final,
totais e os principais sítios de alocação do próprio código do alvo ainda pendentes (candidatos a vazamento).

Limites honestos (todos viram "candidato para triagem, não veredito"):

- `uaf_candidate` só enxerga usos nos limites de libc hookados: compiladores inlinam `memcpy`/`strcpy`
  constantes pequenos, que nunca chegam ao hook; dereferências diretas de ponteiro são invisíveis sem
  Stalker no processo inteiro.
- A quarentena de faixas liberadas é limitada.
- `invalid_free` só é confiável em **spawn** (em attach, alocação pré-attach liberada depois é indistinguível);
  suprima-o se algum export de alocação falhou ao hookar.
- Alocador próprio que gerencia arenas `mmap` é invisível (os frees dele contam como "desconhecidos", nunca
  como anomalia).
- Em alvos multithread, um realloc que move o bloco corre com o rastreador por construção (o free interno
  do alocador acontece antes do hook observar): pode haver sequenciamento errado entre threads.
- Um double free detectado normalmente aborta o alvo logo depois: faça o `send` antes (e, se possível,
  segure o caminho de abort brevemente) para o evento ser drenado.
