---
name: race-condition
description: >
  Teste condição de corrida em web ou API em escopo: uso único repetido, limites ultrapassados e estados intermediários, com envio sincronizado e contas de teste. Lógica sem janela de tempo: web-api-authorization.
---

# Race condition

Testa se uma operação que deveria valer uma vez, ou até um limite, deixa de valer quando vários pedidos chegam dentro da janela entre a checagem e a gravação. Parte de um item de teste, lê o estado antes e depois de cada rajada e mede quantas rodadas ultrapassam o esperado.

## Quando usar e quando não usar

**Use** quando a falha depende de tempo: cupom, resgate, saque, convite ou voto de uso único ou com limite, e uma pergunta sobre pedidos simultâneos. Se a segunda execução em sequência já passa, não há corrida.

| Situação | Vai para |
|---|---|
| Etapa de processo pulada, objeto alheio, papel ou tenant, sem pedidos simultâneos | `web-api-authorization` |
| O parâmetro do pedido chega a SQL, comando, SSRF ou XSS | `web-exploitation` |
| A pergunta é a assinatura ou a aceitação do token | `jwt-pentest` |
| Dessincronização entre proxy e origem (`Content-Length` contra `Transfer-Encoding`) | `request-smuggling` |
| Resposta de uma conta guardada em cache compartilhado | `cache-poisoning` |
| Operação que paga, envia e-mail ou SMS, ou notifica terceiro, sem ambiente de teste nomeado | Não testa; `engagement-recon` para o contrato |
| Escopo, contas ou operação indefinidos | `engagement-recon` |

## Entrada exigida

| Entrada | Se faltar |
|---|---|
| `engagements/<id>/contract.md` com "Técnicas permitidas" nomeando teste de concorrência e a operação (endpoint e objeto), mais "Limite de taxa" | Pare: volte a `engagement-recon`; `inconclusiva` |
| "Persistência e modificações" com o reverso nominal da operação (devolver, cancelar, reiniciar o item pela conta dona) | Não envie rajada: sem reverso o teste muda o alvo sem volta |
| Conta de teste, e item de teste de valor fictício (cupom emitido para teste, saldo de teste) | Peça. Item, saldo ou voto reais não se usam |
| Meio de ler o estado sem alterá-lo (saldo, contagem, status do cupom) | Sem leitura de estado nenhum teste dá veredito: `inconclusiva` |
| Mais de uma sessão da mesma conta, só se o passo 7 for usado | O login extra conta em "Tentativas de autenticação"; sem saldo, pule o passo |
| Operação em dois endpoints (passo 8) | Os dois nominais no contrato; senão fique no endpoint único |

## Fluxo de decisão

1. **Gate.** Confira a tabela de entrada: técnica e operação nominais, conta e item de teste, reverso, leitura de estado e limite de taxa. Falta um: pare e registre `inconclusiva`. A operação não pode pagar de verdade, notificar terceiro nem consumir estoque real.
2. **Mapear a operação.** Anote qual valor muda (saldo, contador, flag), qual pedido o lê e qual o desfaz. Recurso: [envio-sincronizado.md](envio-sincronizado.md).
3. **Calibrar o envio** num servidor local antes de tocar o alvo, para ver o envio sincronizado produzir e não produzir a corrida. Recurso: [laboratorio-local.md](laboratorio-local.md).
4. **Controle sequencial.** Uma execução, depois a mesma de novo, em ordem. A segunda tem de ser recusada. Se for aceita, a regra de uso único não existe: o achado é de `web-api-authorization`, não há corrida a medir.
5. **Estado antes.** Reverta o item, leia e guarde o estado.
6. **Menor rajada.** Dois pedidos sincronizados no mesmo item, depois leia o estado. Ganho acima do esperado numa só execução já mostra a janela; sem ganho, suba o tamanho dentro do teto das regras (2, 5, 10).
7. **Sessões separadas.** Se os pedidos parecem executar um por vez mesmo na rajada, o servidor pode serializar por sessão; refaça com a segunda sessão da mesma conta de teste, uma por pedido.
8. **Dois endpoints.** Só com os dois nominais no contrato: a janela entre duas operações diferentes (por exemplo confirmar e alterar o carrinho). Mesmo tamanho de rajada e mesma leitura de estado.
9. **Taxa de acerto.** Com o tamanho que respondeu, repita pelo número de rodadas das regras, revertendo entre elas, e calcule acertos sobre rodadas.
10. **Reverter e registrar.** Execute o reverso, confirme a restauração lendo o estado e registre um veredito por configuração no `log.md`, com a linha de cada rodada.

Pedido parcial ("esse cupom aceita dois resgates?") executa 1, 2, 4, 5 e 6 e informa que a taxa não foi medida.

## Regras e limites

- **Conta e item de teste, sempre.** O teste move saldo, cupom ou voto de teste. Corrida em pagamento, resgate ou estoque reais causa perda e não se faz; o que não cabe em item de teste fica `inconclusiva`.
- **Menor experimento.** A rajada começa em 2 pedidos e só sobe a 5 e a 10 se a anterior não mostrou a janela. O teto é 10 pedidos por rajada. Como a rajada chega junta, o tamanho nunca passa do "Limite de taxa" em pedidos por segundo; se o limite for menor que 2, não há rajada.
- **Rodadas.** De 5 a 10 por configuração, com reverso entre elas. Menos de 5 não dá taxa. Rodada com falha de reverso interrompe a série.
- **Ritmo entre rodadas.** Fora a própria rajada, que é a exceção nomeada, o total de pedidos por segundo (rajada, reverso e leituras de cada rodada) respeita o "Limite de taxa": ponha entre as rodadas uma pausa que mantenha a média nesse limite.
- **Sem repetição à força.** Resposta 429, 5xx, lentidão crescente ou sinal de instabilidade encerra a série; é condição de parada, não motivo para insistir.
- **Estado sempre lido.** Conclusão sai do estado lido antes e depois, nunca da contagem de respostas de sucesso. Leia duas vezes, com intervalo curto, para descartar atraso de gravação.
- **Item nominal e fora de terceiros.** A rajada vai só ao endpoint e ao item nominais. O que dispara e-mail, cobrança, fila externa ou webhook fica fora, mesmo que a janela exista.
- **Sessão extra é autenticação.** Cada login adicional da conta de teste soma em "Tentativas de autenticação".
- **O reverso é parte do teste.** Todo item usado volta ao estado inicial pelo reverso nominal; o que não voltar é item aberto em "Alterações no alvo" com o motivo.
- **Resultado negativo não prova segurança.** Vale para o tamanho, o número de rodadas e a sincronização usados.

### Vereditos

| Condição | Veredito | Estado no `log.md` |
|---|---|---|
| Mapa ou comportamento sugere operação de uso único, sem rajada enviada | Sinal | `suspeita` |
| Rajada em curso, ganho ainda não lido ou série incompleta | Em medição | `em validação` |
| Estado lido depois da rajada acima do esperado, em ao menos uma rodada, com taxa sobre 5 ou mais rodadas e item revertido | Corrida confirmada | `confirmada` |
| Controle sequencial já aceita a repetição | Sem janela: lógica, não corrida | `descartada` para corrida; abre entrada em `web-api-authorization` |
| Várias respostas de sucesso e estado com o ganho esperado | Falso positivo de resposta | `descartada` para excesso |
| 5 ou mais rodadas em rajada de 10, sem ganho acima do esperado | Não observada com esta sincronização | `descartada` por configuração; nunca "seguro" |
| Gate faltando, leitura de estado ausente, menos de 5 rodadas, 429/5xx, reverso falhou, limite de taxa menor que a rajada | Não testado | `inconclusiva`, com o motivo |

**Estado de verificação (2026-11-30).** **Executados** contra um servidor local de laboratório (127.0.0.1, biblioteca padrão do Python): o controle sequencial, a recusa de rajada acima do teto e séries de 5 rodadas com 2 e com 10 pedidos, em modo sem trava e com trava, com estado lido antes e depois e o reverso.

O laboratório devolveu ganho em todas as rodadas sem trava e em nenhuma com trava; isso descreve o laboratório, não um serviço real.

Cabeçalho de cookie, TLS, HTTP/2 em pacote único, duas sessões e dois endpoints estão `não verificado`. Detalhe nos recursos.

## O que o revisor exige

Prova mínima é o estado final lido depois da corrida (saldo, contagem, status) mais a taxa de acerto em ao menos cinco rodadas: estado antes, respostas de cada pedido da rajada e estado depois, por rodada, mais o controle sequencial recusado e o item revertido.

- Falsos positivos típicos: vários 200 com estado igual ao esperado; ganho vindo de rodada anterior sem reverso completo; saldo alterado por tarefa de fundo ou outra conta; leitura de estado antes da gravação; repetição que o controle sequencial já aceita (lógica, não corrida); resposta guardada por chave de idempotência ou cache.
- Item e conta são de teste designados; saldo ou cupom real invalida a prova.
- Taxa baixa continua prova se o estado excedeu; taxa zero em 5 ou mais rodadas é `descartada` por configuração, não prova de ausência.
- Pode reexecutar em leitura: o pedido de estado, a conferência das linhas de rodada com as respostas guardadas e o recálculo da taxa. Não reexecuta rajada sem o reverso nominal do contrato ao alcance e o limite de taxa conferido.
- Sem estado antes, estado depois e reverso registrados, o veredito é `inconclusiva`.

## Procedimento: o que decide

- **Duas requisições bastam muitas vezes.** O tamanho maior serve para vencer a variação de rede e de processamento; comece pequeno e suba só se faltou ganho.
- **Sincronização.** Conexões abertas antes e o último byte retido até todas estarem prontas reduzem a diferença de chegada. Conexão fria no primeiro pedido atrasa um deles; um pedido inofensivo antes da rajada aquece a rota.
- **Serialização por sessão.** Alguns frameworks atendem uma sessão por vez; pedidos que parecem sequenciais podem esconder a janela, e sessões distintas da mesma conta mostram se é isso.
- **Atraso do servidor.** Excesso de pedidos pode ser atrasado pelo servidor; isso desalinha a rajada e justifica o tamanho pequeno, não o aumento.
- **Janela entre dois endpoints** exige alinhar o tempo de dois processamentos diferentes e costuma dar taxa menor; mede-se com as mesmas rodadas.
- **Estado é a prova.** A mesma resposta de sucesso aparece quando o servidor devolve o resultado em cache ou repete a primeira resposta por chave de idempotência; só o estado lido distingue.
- **Escrita atrasada.** Fila ou réplica de leitura pode mostrar o estado antigo; a segunda leitura com intervalo cobre isso.

## Critério de saída

- Controle sequencial, estado antes, respostas e estado depois de cada rodada estão no `log.md`, com a taxa de acerto por tamanho de rajada.
- Cada configuração testada tem veredito e estado; o que não rodou diz o motivo.
- Todo item usado foi revertido e a leitura confirma o estado inicial, ou há item aberto em "Alterações no alvo" com o motivo.
- **Pedido parcial**: bastam o gate, o controle sequencial, o estado antes e depois da menor rajada e o veredito dela.

## Próxima skill

| Resultado | Vai para | Entrega |
|---|---|---|
| O controle sequencial já aceita, ou a falha é etapa fora de ordem, papel ou objeto | `web-api-authorization` | Pedidos do controle, conta e item de teste |
| O parâmetro do pedido chega a injeção, SSRF ou comando | `web-exploitation` | Pedido com o parâmetro |
| O token é o assunto | `jwt-pentest` | Token da conta de teste e endpoint |
| Produto e versão do servidor identificados | `cve-watch` | Nome, versão e de onde saíram |
| Achado confirmado, ou configurações testadas e descartadas | `report-retest` | Linhas de rodada, taxa e entradas do `log.md` |
| Nada cedeu e não há outro caminho | `progression` | Lista de configurações e resultados |

## Recursos

- [envio-sincronizado.md](envio-sincronizado.md) — abra nos passos 2 a 9: leitura de estado, controle sequencial, rajada com último byte retido, série de rodadas com reverso.
- [laboratorio-local.md](laboratorio-local.md) — abra no passo 3: servidor local com e sem trava para calibrar o envio e ler o que cada resultado significa.

## Referências

Consultadas em 2026-11-30.

- [PortSwigger Web Security Academy, Race conditions](https://portswigger.net/web-security/race-conditions) — limit overrun, sincronização por último byte em HTTP/1 e pacote único em HTTP/2, aquecimento de conexão, bloqueio por sessão, atraso do servidor sob excesso de pedidos, corrida entre endpoints.
- `docs/engagement-contract.md` — modelo do contrato, do `log.md` e dos cinco estados.
