---
name: request-smuggling
description: >
  Teste dessincronização HTTP entre proxy e origem em escopo: CL.TE, TE.CL, H2 downgrade e CL.0, com detecção por tempo antes de qualquer prova que afete outros usuários. Envenenar cache é cache-poisoning.
---

# Request Smuggling

Testa se o proxy ou balanceador da frente e a origem discordam sobre onde um pedido termina. Começa por detecção por tempo, com conexão própria, e só avança para a prova com o segundo pedido do próprio testador. Tudo que alcança pedido de outro usuário exige item nominal no contrato.

## Quando usar e quando não usar

**Use** quando há um proxy reverso, CDN ou balanceador na frente de uma origem HTTP e a pergunta é se os dois interpretam o corpo do pedido do mesmo jeito: `Content-Length` contra `Transfer-Encoding`, rebaixamento de HTTP/2 para HTTP/1.1, origem que ignora o corpo.

| Situação | Vai para |
|---|---|
| O efeito pretendido é guardar resposta alterada no cache, ou a chave de cache é a pergunta | `cache-poisoning`; volte aqui só se a dessincronização for o meio |
| A falha é injeção de cabeçalho ou de CRLF em um parâmetro, sem diferença de interpretação entre front e origem | `web-exploitation` |
| Produto e versão do proxy conhecidos, e a pergunta é qual CVE se aplica | `cve-watch` |
| A pergunta é acesso a objeto, papel ou tenant | `web-api-authorization` |
| Canal WebSocket ou serviço gRPC como artefato central | `websocket-pentest` ou `grpc-pentest` |
| Escopo, alvo ou contrato indefinidos | `engagement-recon` |

## Entrada exigida

| Entrada | Se faltar |
|---|---|
| `engagements/<id>/contract.md` com o host em "Ativos e contas em escopo", "Técnicas permitidas" citando desincronização ou request smuggling pelo nome, "Limite de taxa" e "Janela e fuso" | Pare: volte a `engagement-recon`. "Exploração" genérica não cobre esta técnica |
| Conexão do front com a origem sabidamente não compartilhada, ou o risco de conexão compartilhada aceito pelo nome como item de "Técnicas permitidas" | Sem um dos dois nenhuma sonda sai: `suspeita` |
| Evidência de proxy na frente (cabeçalhos `Via`, `X-Cache`, `Server` de CDN ou balanceador, ou resposta que muda com a rota) | Sem front distinto da origem não há dessincronização a testar: registre `descartada` |
| Uma rota própria que responda de forma estável a `GET` e a `POST` (uma página inexistente que devolve 404 serve) | Escolha uma antes de qualquer sonda; sem ela o tempo não é comparável |
| Contato de deconfliction e "Condições de parada" preenchidos | Registre a lacuna e fique só na detecção por tempo |
| Para a prova que alcança pedido de terceiro: item nominal em "Exclusões e terceiros" e em "Persistência e modificações" | Não execute. Fica `suspeita` ou `em validação` com o que já foi provado |

## Fluxo de decisão

1. **Gate de contrato.** Confira os campos da entrada, inclusive a conexão compartilhada. Sem "Técnicas permitidas" nomeando a técnica, e sem conexão não compartilhada ou risco aceito pelo nome nesse mesmo campo, pare: nenhum byte de sonda sai. Cada sonda abaixo é um pedido que deixa a origem esperando mais corpo; isso já pode atingir quem compartilha a conexão do front com a origem.
2. **Identificar o front.** Dois `GET` simples à rota própria; registre `Via`, `X-Cache`, `Server`, a versão HTTP negociada e se a conexão fica aberta. Comandos em [deteccao-por-tempo.md](deteccao-por-tempo.md).
3. **Controle de tempo.** Três amostras de um `POST` normal em conexões novas, uma por vez. A mediana é a linha de base; sonda só vale contra ela. Controle lento ou instável: `inconclusiva`, pare.
4. **Sonda CL.TE.** Uma por conexão nova, com o prazo de leitura do recurso, e fechando a conexão ao fim. Atraso claramente acima da linha de base é sinal.
5. **Repetir uma vez** o que deu atraso, em outra conexão, seguido do controle. Atraso que não repete é ruído de rede: `descartada` para a variante.
6. **Sonda TE.CL só se a CL.TE não atrasou na mesma rota.** Se a CL.TE atrasou, não envie a TE.CL: ela pode deixar um prefixo que a origem tomaria por início do pedido seguinte da conexão compartilhada. Detalhe em [variantes.md](variantes.md).
7. **TE.TE:** só se as duas sondas acima não atrasaram e o front aceita `Transfer-Encoding`. Ofuscação do cabeçalho, uma forma por vez, no mesmo recurso.
8. **H2 downgrade:** só se o front aceita HTTP/2 e a origem fala HTTP/1.1 (sinal do passo 2). Mesmo recurso.
9. **CL.0:** a sonda de tempo não o detecta; ele só aparece na prova do passo 10, numa rota em que a origem ignora o corpo. Mesmo recurso.
10. **Prova com o segundo pedido do próprio testador.** Gate: "Técnicas permitidas" cita a prova, o passo 3 tem controle estável e a conexão do front com a origem é sabidamente não compartilhada (dado do contrato ou da equipe do alvo) ou existe o item nominal da entrada.
    Sem uma das duas, a prova não é enviada e o estado fica `em validação`. Duas requisições na mesma conexão do testador: a primeira deixa um prefixo mínimo, a segunda é um `GET` com marcador. Prova: resposta do segundo pedido alterada, contra um controle de dois pedidos normais. Recurso: [deteccao-por-tempo.md](deteccao-por-tempo.md).
11. **Parar se a resposta ao segundo pedido parece de outra pessoa** (conteúdo, cookie ou caminho que o testador não pediu, ou o marcador de outro pedido). Erro ou resposta alterada ao próprio pedido é o resultado esperado e não para. Feche a conexão, não leia o corpo além do necessário para registrar, e acione o contato de deconfliction.
12. **Alcance sobre pedido de terceiro** (captura de pedido alheio, fila de respostas, desvio de controle do front aplicado a outros usuários): só com o item nominal da entrada. Sem ele, descreva o impacto como hipótese e pare.
13. **Registrar** um veredito por variante, com o tempo de controle e o de sonda, no `log.md`.

Pedido parcial ("o front aceita `Transfer-Encoding` ofuscado?", "há H2 downgrade?") executa os passos 1 a 3 e o ramo pedido, sem a prova do passo 10 se o contrato não a nomear.

## Regras e limites

- **A sonda de tempo também deixa a origem esperando.** Se não se sabe que a conexão do front com a origem é não compartilhada, a sonda só sai quando um item de "Técnicas permitidas" aceita esse risco pelo nome; senão o estado fica `suspeita` sem sonda.
- **Detecção antes de prova.** Nenhuma prova sai sem sonda de tempo reproduzida e controle estável, exceto `CL.0`, que não tem sonda de tempo e entra direto no passo 10 com o mesmo gate.
- **Uma sonda por conexão nova, uma conexão por vez.** Sem paralelo, sem reaproveitar conexão depois de uma sonda, e sempre dentro do "Limite de taxa" e da "Janela e fuso". O teto é três amostras de controle, uma sonda por variante e uma repetição (passos 3 a 5).
- **O prefixo deixado na origem é do testador ou não se envia.** O menor prefixo que completa o segundo pedido do próprio testador, nunca um que dependa de outro cliente. Se não se sabe se a conexão do front com a origem é compartilhada, trate-a como compartilhada: a prova do passo 10 exige então o item nominal.
- **Nada que alcance terceiro sem item nominal.** Capturar pedido alheio, envenenar fila de respostas, usar a dessincronização para contornar controle do front contra outros usuários, ou qualquer efeito persistente em cache ficam fora; este último é `cache-poisoning`, com o gate dele.
- **Sinal de terceiro encerra o teste.** Resposta sem o marcador, erro estranho para outro host ou aviso do contato de deconfliction acionam "Condições de parada" do contrato.
- **Alteração no alvo: nenhuma persistente.** O prefixo deixado vive na conexão da origem; o inverso é fechar a conexão do testador e esperar o tempo de ociosidade da origem antes da sonda seguinte. Anote o fechamento no `log.md`.
- **Sem ferramenta de varredura automática** de desincronização contra o alvo: ela envia sondas em volume e em variantes que não passam pelos gates acima.
- **Alegação de impacto não substitui prova.** "Poderia capturar sessões" sem item nominal é hipótese de relatório, não resultado.

### Vereditos

| Condição | Veredito | Estado no `log.md` |
|---|---|---|
| Atraso da sonda acima da linha de base, sem repetição ou sem prova do segundo pedido | Sinal | `suspeita` |
| Atraso reproduzido em outra conexão com controle estável, e prova do passo 10 ainda sem autorização ou em curso | Sinal forte | `em validação` |
| Segundo pedido do próprio testador recebeu resposta alterada, com marcador e controle de dois pedidos normais guardados | Dessincronização provada | `confirmada` |
| Sonda sem atraso, e o controle continua normal | Rejeitado para a variante | `descartada` por variante |
| Controle lento ou instável, conexão cortada pelo front antes do prazo, ou rota sem resposta estável | Não comparável | `inconclusiva`, com o motivo |
| Prova exigiria alcançar pedido de terceiro, ou a conexão pode ser compartilhada, e o item nominal não existe | Parar | `suspeita` ou `em validação`, com a lacuna do contrato |
| Todas as variantes aplicáveis sem atraso | "Resistiu às sondas A, B, C nesta rota" | `descartada` por variante; nunca "seguro" |

**Estado de verificação (2026-11-30).** Executado contra um fixture local descartável, que não está no repositório e portanto não se reproduz a partir dele (front por `Content-Length`, origem por `Transfer-Encoding`, em 127.0.0.1): o controle, a sonda CL.TE e a prova do segundo pedido. O resto está conferido ou `não verificado`. Detalhe por comando em [variantes.md](variantes.md).

## O que o revisor exige

Prova mínima é um par de pedidos em que o segundo, do próprio testador e com marcador único, recebe a resposta alterada, contra um controle de dois pedidos normais na mesma conexão. Atraso isolado é `suspeita`, nunca `confirmada`.

- Falsos positivos típicos: atraso por lentidão da origem ou da rede (o controle também oscila), conexão encerrada pelo front por política de tamanho tomada como atraso, `400` do front tomado como resposta alterada da origem, resposta de cache confundida com resposta do segundo pedido, e prefixo que foi interpretado por um segundo servidor no caminho.
- Os três registros têm de estar no `log.md`: linha de base do controle, tempo da sonda reproduzida e os dois pedidos da prova com as respostas.
- Alegação de alcance sobre pedido de outro usuário sem o item nominal do contrato invalida a parte do achado que a sustenta.
- Pode reexecutar em leitura: a leitura dos registros, o controle de tempo e um único pedido de controle normal à rota própria. Não reexecuta sonda nem a prova do passo 10 sem confirmar o gate do contrato e o horário da "Janela e fuso".
- Prova sem o pedido bruto exato (bytes, incluindo `CRLF`) fica `inconclusiva`: não dá para reproduzir.

## Procedimento: o que decide

- **Os bytes importam.** Cliente HTTP comum normaliza ou recusa cabeçalhos duplicados e malformados; a sonda sai de um socket cru com os `CRLF` explícitos. O proxy de interceptação da máquina também pode reescrever o pedido: confira o que de fato saiu.
- **Atraso é do corpo faltante.** Em CL.TE o front corta pelo `Content-Length` e a origem espera o resto do corpo em `chunked`; em TE.CL é o inverso. Só o atraso diferencial contra o controle conta, nunca o valor absoluto.
- **O front pode fechar a conexão antes da origem.** Timeout curto do front produz o mesmo sinal de "sem resposta": o veredito é `inconclusiva` se o corte vier do front antes do prazo da sonda.
- **Protocolo da conexão.** Dessincronização por HTTP/1.1 exige conexão HTTP/1.1 com o front; em HTTP/2 ela passa a existir só se o front rebaixa o pedido para a origem, caso do passo 8.
- **Pontos de entrada diferentes, caminhos diferentes.** Rotas servidas por origens distintas atrás do mesmo front se testam uma a uma; uma rota sem desvio não descarta as outras.
- **Produto e versão** observados (cabeçalho, página de erro) viram `suspeita` e entrada de `cve-watch`, nunca resultado deste teste.

## Critério de saída

- O front e a versão HTTP estão no `log.md`, com a linha de base do controle.
- Cada variante aplicável tem veredito e estado com os tempos de controle e de sonda; variante não aplicável diz por quê.
- Toda conexão aberta pelo testador foi fechada e o tempo de ociosidade esperado, anotado no `log.md`.
- Para a variante confirmada há exatamente uma prova com o segundo pedido do testador, ou a lacuna do contrato registrada.
- Nenhum teste que alcança pedido de terceiro foi executado sem item nominal.
- **Pedido parcial**: bastam o gate, a linha de base e o veredito do ramo pedido.

## Próxima skill

| Resultado | Vai para | Entrega |
|---|---|---|
| A dessincronização leva a resposta alterada que pode ser guardada em cache | `cache-poisoning` | Pedido bruto da prova, front observado e o limite do contrato |
| A falha virou injeção de cabeçalho ou de parâmetro, sem diferença front e origem | `web-exploitation` | Pedido e resposta que mostram a injeção |
| Proxy e versão identificados | `cve-watch` | Produto, versão e de onde saíram |
| Achado confirmado, ou todas as variantes descartadas e registradas | `report-retest` | Entradas do `log.md` e os pedidos brutos |
| Nada atrasou e não há outro caminho | `progression` | Lista de variantes e resultados |

## Recursos

- [deteccao-por-tempo.md](deteccao-por-tempo.md) — abra nos passos 2 a 5 e 10: identificar o front, controle de tempo, sonda CL.TE por socket cru e a prova do segundo pedido.
- [variantes.md](variantes.md) — abra nos passos 6 a 9: TE.CL, TE.TE, H2 downgrade e CL.0, com o estado de verificação por comando.

## Referências

Consultadas em 2026-11-30.

- [RFC 9112 (HTTP/1.1), seções 6.1, 6.3 e 11.2](https://www.rfc-editor.org/rfc/rfc9112.html): com `Transfer-Encoding` e `Content-Length` juntos o primeiro prevalece e a mensagem pode ser tentativa de smuggling; o servidor deve fechar a conexão depois de responder.
- Ajuda do `curl` 8.21.0 desta máquina (`curl --help all`), para as opções citadas em [variantes.md](variantes.md).
- `docs/engagement-contract.md` — modelo do contrato, do `log.md` e dos cinco estados.
