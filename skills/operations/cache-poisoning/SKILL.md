---
name: cache-poisoning
description: >
  Teste envenenamento e engano de cache web em escopo: chaves de cache, cabeçalhos não chaveados, cache deception e parâmetros ocultos, sempre com cache buster próprio. Dessincronização HTTP é request-smuggling.
---

# Cache Poisoning

Testa se um cache compartilhado guarda uma resposta que depende de algo fora da chave (cabeçalho, parâmetro, cookie), ou guarda resposta privada de uma conta. Todo teste vive numa chave de cache exclusiva do testador; a resposta alterada só vale como prova se um segundo pedido limpo a recebe. Com a chave de uma página real a técnica atinge terceiros: o gate vem antes de qualquer pedido.

## Quando usar e quando não usar

**Use** quando há um cache na frente da aplicação (CDN, proxy reverso ou cache do próprio servidor) e a pergunta é o que entra na chave, o que a origem reflete sem estar na chave, ou se o cache guarda conteúdo de conta.

| Situação | Vai para |
|---|---|
| A dessincronização entre front e origem (`Content-Length` contra `Transfer-Encoding`, H2 downgrade) é a pergunta, mesmo que o efeito final seja cache | `request-smuggling`; volte aqui só com a resposta alterada já provada |
| A falha é injeção em parâmetro (XSS refletido, CRLF, redirecionamento) e o cache é só um detalhe do ambiente | `web-exploitation` |
| A pergunta é se uma conta alcança objeto, papel ou tenant alheio, sem cache no caminho | `web-api-authorization` |
| Produto e versão do cache conhecidos, e a pergunta é qual CVE se aplica | `cve-watch` |
| Escopo, alvo ou contrato indefinidos | `engagement-recon` |

## Entrada exigida

| Entrada | Se faltar |
|---|---|
| `engagements/<id>/contract.md` com o host em "Ativos e contas em escopo", "Técnicas permitidas" citando envenenamento ou teste de cache pelo nome, "Limite de taxa" e "Janela e fuso" | Pare: volte a `engagement-recon`. "Exploração" genérica não cobre esta técnica |
| "Contato de deconfliction" e "Condições de parada" preenchidos | Registre a lacuna e fique nos passos 2 a 4, sem nenhum pedido com cabeçalho, parâmetro ou cookie fora do normal |
| Evidência de cache (`Age`, `X-Cache`, `CF-Cache-Status`, `Via`, ou acerto que aparece ao repetir um pedido) | Sem cache a testar: `descartada` |
| Uma rota própria cacheável, que o testador pode pedir à vontade (página inexistente que devolve resposta cacheável serve) | Escolha uma antes de qualquer teste; sem ela não há buster comparável |
| Para cache deception: conta de teste designada em "Ativos e contas em escopo" e item em "Dados e credenciais" cobrindo o dado dela no cache | Não teste deception; registre a lacuna |
| Para chave de página real (ou buster que não entra na chave): item nominal em "Persistência e modificações" e em "Exclusões e terceiros", com o método de limpeza | Não execute. Fica `suspeita` ou `em validação` com o que já foi provado |
| Para limpeza por provedor: credencial do cliente e item em "Persistência e modificações" | Sem ela, o inverso é esperar o TTL (passo 4); sem TTL observável, nenhum pedido que armazene |

## Fluxo de decisão

1. **Gate de contrato.** Confira os campos da entrada. Sem "Técnicas permitidas" nomeando a técnica, pare: nenhum pedido com cabeçalho, parâmetro ou cookie fora do normal sai. Lista de candidatos (passos 5 e 6) exige também "fuzzing" ou equivalente nas técnicas.
2. **Identificar o cache.** Dois `GET` simples à rota própria, cada um com buster novo; registre `Cache-Control`, `Vary`, `Age`, o indicador de acerto e `Via`. Comandos em [chaves-e-busters.md](chaves-e-busters.md).
3. **Provar que o buster entra na chave.** Três pedidos: buster A, A de novo (tem de dar acerto) e buster B (tem de dar erro de cache). A repetição sem acerto é `descartada` para a rota.
Falha de rede ou ausência do indicador de acerto é `inconclusiva`, nunca `descartada`. B com acerto significa query fora da chave: pare, pois o teste armazenaria na página real. Só segue com o item nominal da entrada ou com outro buster provado na chave (um segmento de caminho próprio).
4. **Ler a política e o prazo.** Do passo 2 tire o TTL observado (`max-age`, `Age`) e se o cache honra `Vary`. O TTL é o prazo do inverso; sem TTL observável e sem limpeza nominal, não envie pedido que armazene: `inconclusiva`.
5. **Cabeçalho não chaveado.** Um candidato por vez (`X-Forwarded-Host` e similares), com marcador inerte, no ciclo controle (outro buster, sem cabeçalho), teste (buster novo, com cabeçalho) e pedido limpo (mesmo buster do teste). Teto: dez candidatos por rota.
6. **Parâmetro oculto ou não chaveado.** Mesmo ciclo e mesmo teto, com o parâmetro no lugar do cabeçalho. Descoberta de parâmetro por lista é "fuzzing" nas técnicas e sai dentro do "Limite de taxa".
7. **Cache deception.** Só com a conta de teste do contrato: um `GET` com o cookie dela a um caminho de conta com sufixo estático e buster próprio, depois o mesmo pedido sem cookie. Se o segundo trouxer o dado da conta, é deception. Não use conta de usuário real.
8. **Prova.** A resposta alterada (ou o dado da conta de teste) tem de voltar no pedido limpo, com o mesmo buster, e o controle do outro buster tem de ficar limpo. Guarde os três pedidos e respostas com os cabeçalhos de cache.
9. **Inverso, no mesmo dia.** Remova cada buster usado: limpeza por URL com credencial do cliente (item nominal) ou espera do TTL do passo 4, e confira com um pedido limpo ao mesmo buster. Comandos no recurso. Entrada no `log.md` por buster, com o comando.
10. **Sinal de terceiro encerra o teste.** Acerto sem pedido anterior do testador no mesmo buster, marcador em resposta a pedido sem cabeçalho, ou resposta limpa à rota real com o marcador: pare, não repita, acione o contato e as "Condições de parada".
11. **Chave real.** Só com o item nominal da entrada: menor experimento, uma chave, dentro da janela, com o contato de deconfliction ciente e a limpeza provida antes de começar. Sem o item, descreva o impacto como hipótese.
12. **Dessincronização como meio:** se a resposta alterada só se obtém por desvio de interpretação entre front e origem, passe a `request-smuggling`.
13. **Registrar** um veredito por técnica e rota, com o buster, o TTL e o inverso feito.

Pedido parcial ("o cabeçalho X é chaveado?", "há deception nesta rota?") executa os passos 1 a 4 e o ramo pedido, mais o inverso.

## Regras e limites

- **Chave exclusiva do testador, sempre.** O buster é gerado por execução, entra na chave (passo 3) e não repete entre testes. Nenhum pedido de teste vai a uma chave que outra pessoa possa pedir. Chave real só com item nominal.
- **Marcador inerte.** Texto único do testador; nunca script, HTML ativo ou URL que um visitante real executaria. A prova é o marcador servido, nunca um efeito no navegador de alguém.
- **Menor experimento.** Três pedidos por candidato e por buster (controle, teste, limpo); três para provar a chave (passo 3); no máximo dez candidatos por rota, um por vez, em série, dentro do "Limite de taxa" e da "Janela e fuso". Sem laço aberto e sem ferramenta de varredura de cache contra o alvo.
- **O que fica no cache é alteração no alvo.** Cada buster que armazenou algo entra no `log.md` no momento do pedido, com o comando que o remove. Não se passa adiante com entrada envenenada de pé; o inverso entra no critério de saída.
- **Dado de conta no cache é dado.** O que o teste de deception guardou é o da conta de teste, conforme "Dados e credenciais"; o pedido sem cookie é o único que o lê, e o corpo não se copia além do necessário para registrar.
- **Disponibilidade.** Se o cache guardar uma resposta de erro (`4xx` ou `5xx`), ela torna a rota própria indisponível até o TTL; use só a rota própria e nunca uma que o produto sirva.
- **Alegação de impacto não substitui prova.** "Poderia servir script a todos" sem chave real autorizada é hipótese de relatório.

### Vereditos

| Condição | Veredito | Estado no `log.md` |
|---|---|---|
| Entrada de cabeçalho ou parâmetro que a origem reflete, sem pedido limpo que a receba | Sinal | `suspeita` |
| Resposta alterada no pedido do teste e acerto no limpo ainda não conferido, ou prova em chave real sem autorização | Sinal forte | `em validação` |
| Pedido limpo com o mesmo buster recebeu o marcador (ou o dado da conta de teste), com controle de outro buster limpo e inverso feito | Envenenamento ou deception provado | `confirmada` |
| Pedido limpo voltou limpo, ou o cabeçalho está na chave (`Vary` ou chave própria) | Rejeitado para a técnica na rota | `descartada` por técnica |
| Sem cache, TTL não observável, controle instável ou cache que não devolve indicador de acerto | Não comparável | `inconclusiva`, com o motivo |
| Buster fora da chave e sem item nominal | Parar | `suspeita` ou `em validação`, com a lacuna do contrato |
| Todas as técnicas aplicáveis sem efeito nos candidatos testados | "Resistiu aos candidatos A, B, C nesta rota" | `descartada` por técnica; nunca "seguro" |

**Estado de verificação (2026-11-30).** Executado contra um fixture local descartável (origem que reflete `X-Forwarded-Host`, cache que guarda pela URL completa): prova da chave, ciclo controle/teste/limpo, laço de candidatos, deception com conta de teste e inverso por `PURGE`.
Saídas 2 e 3 do script da chave, parâmetro não chaveado, caches e limpeza de provedor: `não verificado`. Detalhe por comando em [chaves-e-busters.md](chaves-e-busters.md).

## O que o revisor exige

Prova mínima é a resposta envenenada servida a um segundo pedido limpo com o mesmo buster: marcador do testador no corpo do pedido limpo, acerto indicado nos cabeçalhos de cache, e o controle de outro buster sem o marcador. Os três pedidos e respostas ficam no `log.md`.

- Falsos positivos típicos: marcador refletido na resposta do próprio pedido de teste sem que o pedido limpo o receba (não há armazenamento), acerto vindo de outra rodada com o mesmo buster, buster fora da chave (o limpo recebe a página de outra pessoa), `Vary` que separa variantes e põe o limpo em outra, e página pública de fato tomada por deception.
- Chave real exige o item nominal; prova em chave real sem ele invalida o achado e é incidente a registrar.
- O inverso (limpeza do buster, conferida com pedido limpo) faz parte da prova. Sem ele o achado fica `em validação`.
- Pode reexecutar em leitura: a leitura dos registros, a identificação do cache (passo 2) e um único pedido limpo ao buster do achado, depois do TTL ou da limpeza, para ver o estado. Não reexecuta teste, deception nem pedido que armazene sem confirmar o gate e o horário da "Janela e fuso".
- Prova sem o buster exato, o TTL e os cabeçalhos de cache fica `inconclusiva`: não dá para reproduzir.

## Procedimento: o que decide

- **Buster é chave, não enfeite.** Parâmetro de query só serve se a query está na chave; o passo 3 existe para provar isso, porque uma política de cache pode ignorá-la. O buster precisa ser novo por execução; reaproveitar o do teste anterior mistura rodadas.
- **Chave é a informação que o cache usa para escolher a resposta.** Por padrão, método e URL de destino; `Vary` acrescenta cabeçalhos do pedido (RFC 9111, seções 2 e 4.1). Tudo que a origem usa e não está na chave é candidato.
- **`Age` e o indicador de acerto não são a mesma coisa.** `Age` é o tempo em segundos que a resposta tem no cache (RFC 9111, seção 5.1); o indicador de acerto é do provedor. Cada provedor define o seu indicador; leia a documentação dele antes de interpretar.
- **`private` e `no-store`** impedem cache compartilhado de guardar (RFC 9111, seção 5.2.2); resposta com eles que mesmo assim dá acerto indica configuração do provedor que ignora a origem: registre como observação.
- **Dado de conta em caminho com sufixo estático** só é deception se o pedido sem cookie recebe o dado e a resposta tem indicador de acerto; resposta pública igual para todos é falso positivo.
- **Produto e versão** do cache (cabeçalho, página de erro) viram `suspeita` e entrada de `cve-watch`, nunca resultado deste teste.

## Critério de saída

- Cache, TTL observado e a prova do buster na chave estão no `log.md`.
- Cada técnica aplicável tem veredito e estado, com o buster, o marcador e os três pedidos; técnica não aplicável diz por quê.
- Todo buster que armazenou algo foi removido (ou o TTL passou) e conferido com um pedido limpo, com o comando no `log.md`.
- Nenhum teste foi enviado a chave que terceiro pudesse pedir sem item nominal; em chave real, o item e o contato de deconfliction estão registrados.
- **Pedido parcial**: bastam o gate, os passos 2 a 4, o veredito do ramo pedido e o inverso.

## Próxima skill

| Resultado | Vai para | Entrega |
|---|---|---|
| A resposta alterada só se obtém por desvio de interpretação entre front e origem | `request-smuggling` | Front observado, cabeçalhos de cache e o limite do contrato |
| O reflexo não chaveado leva a injeção em parâmetro ou cabeçalho (XSS, redirecionamento) | `web-exploitation` | Pedido que reflete, com o buster e o marcador |
| Deception mostrou dado de conta alcançável por outra conta e a pergunta é o controle de acesso | `web-api-authorization` | Caminho, contas de teste e os pedidos com e sem cookie |
| Produto e versão do cache identificados | `cve-watch` | Produto, versão e de onde saíram |
| Achado confirmado e inverso conferido, ou técnicas descartadas e registradas | `report-retest` | Entradas do `log.md` e os pedidos do buster |
| Nada cedeu e não há outro caminho | `progression` | Lista de técnicas, candidatos e resultados |

## Recursos

- [chaves-e-busters.md](chaves-e-busters.md) — abra nos passos 2 a 9: identificar o cache, provar o buster na chave, ciclo controle/teste/limpo para cabeçalho e parâmetro, deception com conta de teste, inverso e estado de verificação por comando.

## Referências

Consultadas em 2026-11-30.

- [RFC 9111 (HTTP Caching)](https://www.rfc-editor.org/rfc/rfc9111.html): chave de cache (seção 2), reuso e `Vary` (seções 4 e 4.1), `Age` (5.1), `no-store` e `private` (5.2.2).
- [Cloudflare, respostas em cache (`CF-Cache-Status`)](https://developers.cloudflare.com/cache/concepts/cache-responses/) · [Cloudflare, limpeza de cache](https://developers.cloudflare.com/cache/how-to/purge-cache/).
- Ajuda do `curl` na versão usada na conferência (`curl --help all`), para as opções citadas no recurso.
- `docs/engagement-contract.md` — modelo do contrato, do `log.md` e dos cinco estados.
