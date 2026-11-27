# Hooks por objetivo: parser, JNI, memória, Stalker e heap

Serve ao passo 5 do [SKILL.md](SKILL.md): variações de hook nativo conforme o que se quer observar. O que
cada observação prova fica no `SKILL.md`. Estado: procedimentos `não verificado` por execução.

## Trace de parser e de entrada

Hooks em `recv`, `recvfrom`, `read` e nas entradas de parser que o alvo importa (por exemplo `XML_Parse`,
`xmlReadMemory`, `d2i_X509`, `jpeg_read_header`, `inflate`), registrando o chamador como módulo mais
offset, para não depender do endereço de carga. O molde é o de `sinks.js`, em
[scripts-hooks.md](scripts-hooks.md), com a lista trocada.

## Mapa JNI

Hook em `RegisterNatives` da máquina virtual do Android: cada chamada entrega a classe e uma tabela de
(nome, assinatura, ponteiro da função). Emita, para cada entrada, nome, assinatura, módulo e offset do
ponteiro. Isso liga a declaração `native` vista na leitura estática à função nativa que a implementa.

```javascript
// o símbolo de RegisterNatives é decorado; ache por padrão em libart.so
const art = Process.getModuleByName('libart.so');
art.enumerateSymbols().filter(s => s.name.indexOf('RegisterNatives') !== -1 && s.name.indexOf('CheckJNI') === -1)
  .forEach(s => Interceptor.attach(s.address, {
    onEnter(args) {                         // (JNIEnv*, jclass, const JNINativeMethod*, jint)
      const n = args[3].toInt32(), P = Process.pointerSize;
      for (let i = 0; i < n; i++) {
        const e = args[2].add(i * 3 * P), fn = e.add(2 * P).readPointer(), m = Process.findModuleByAddress(fn);
        console.log(JSON.stringify({ category: 'jni', name: e.readPointer().readUtf8String(),
          sig: e.add(P).readPointer().readUtf8String(),
          module: m ? m.name : null, offset: m ? fn.sub(m.base).toString() : null }));
      }
    }
  }));
```

O nome da classe exige a bridge Java (`Java.vm.getEnv().getClassName(args[1])`); sem ela, método,
assinatura e módulo continuam certos. Em spawn o hook pega os registros desde o início; em attach, os já
feitos se perderam. Registro estático (`Java_pacote_Classe_metodo` exportado) não passa por aqui: veja os
exports da biblioteca.

## Varredura de memória

Para achar código ou dados desempacotados em execução: `Process.enumerateRanges('rw-')` lista as faixas
graváveis; leia cada uma com `range.base.readByteArray(Math.min(range.size, LIMITE))` dentro de
`try/catch` e procure os magic bytes (`7f 45 4c 46` ELF, `00 61 73 6d` WebAssembly, `dex\n` DEX,
`cf fa ed fe` Mach-O de 64 bits). Refaça a enumeração durante a execução, porque mapeamentos novos
aparecem depois da largada. Para detectar patch em memória de um módulo,
`Process.findModuleByName(nome).enumerateRanges('r-x')` e compare com os bytes do arquivo. Ponha teto de
faixas, de bytes totais e de achados, e emita no resumo os tetos atingidos e os erros de leitura.

## Grafo de chamadas e cobertura com Stalker

- **Arestas de chamada**: `Stalker.follow(threadId, { events: { call: true }, onReceive(ev) { ... } })`,
  filtrando para destinos dentro do módulo alvo e das bibliotecas do diretório dele. Chamada indireta ou
  por tabela virtual que a análise estática não resolve aparece aqui porque executou. Bibliotecas do
  sistema ficam fora (`Stalker.exclude`), então chamadas feitas de dentro delas, como callbacks, não são
  capturadas. Nomes resolvem por `DebugSymbol`: build com símbolos rende mais.
- **Cobertura de blocos**: o mesmo `Stalker.follow` com `events: { compile: true }` (cada bloco uma vez)
  ou `block: true`. O alvo precisa continuar vivo depois de retomado; processo que termina em frações de
  segundo rende pouca ou nenhuma cobertura.
- Esvazie os buffers com `Stalker.flush()` a partir de um gatilho externo (fim da janela) e emita o
  resumo antes de encerrar; temporizadores dentro do agente não são confiáveis para isso.
- O seguimento de threads pode falhar em silêncio: uma execução sem nenhum evento não diz nada. Repita.

## Evidência de heap sem sanitizer

Para binário que não dá para recompilar. Havendo fonte, o caminho é ASAN, em `crash-analysis`.

Hooke `malloc`, `calloc`, `realloc`, `memalign` e `free`. Mantenha no agente uma tabela de blocos vivos
e uma quarentena de tamanho limitado com as faixas liberadas. Não emita um evento por alocação: agregue
e emita só as anomalias, com teto, e um resumo final com totais e os sítios de alocação do alvo ainda
pendentes.

| Anomalia emitida | Condição | Limite |
|---|---|---|
| Liberação dupla | `free` de ponteiro que está na quarentena | O alocador costuma abortar logo depois: emita antes de devolver o controle |
| Liberação inválida | `free` de ponteiro que nunca foi visto alocado | Só em spawn; suprima se algum hook de alocação não resolveu |
| Candidato a uso após liberação | Ponteiro dentro de faixa em quarentena chega a uma função de libc hookada (`memcpy`, `strlen`...) | Só enxerga usos que passam por essas funções: cópia pequena embutida pelo compilador e desreferência direta são invisíveis |

Outros limites: alocador próprio sobre `mmap` não passa pelos hooks, e as liberações dele contam como
desconhecidas; em programa com várias threads, um `realloc` que move o bloco pode ser visto fora de
ordem; a quarentena esquece faixas antigas.
