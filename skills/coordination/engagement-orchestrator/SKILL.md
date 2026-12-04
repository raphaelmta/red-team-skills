---
name: engagement-orchestrator
description: >
  Conduza pentest ou CTF com contrato pronto em ondas de subagentes: sinais, plano por
  tabela, executores em paralelo, revisor independente e auditoria de cobertura. Abrir
  contrato é engagement-recon.
---

# Orquestração do engajamento em ondas

Roda na sessão principal e conduz um engajamento já contratado: o batedor levanta sinais, a tabela de roteamento
monta o plano, executores rodam uma skill cada dentro das cotas, um revisor independente julga cada achado e o
auditor diz o que ficou sem teste. Esta skill coordena; quem age no alvo são os agentes, cada um nos limites do contrato.

## Quando usar e quando não usar

**Use** quando `contract.md` está preenchido e o pedido é conduzir o engajamento ponta a ponta ou repartir o trabalho entre subagentes em paralelo.

| Situação | Vai para |
|---|---|
| Não há `contract.md`, ou falta campo que a ação exige, ou apareceu ativo fora do escopo | `engagement-recon` |
| O operador conduz sozinho, está travado e quer o próximo passo, sem delegar | `progression` |
| Uma técnica definida num ativo mapeado, sem pedido de conduzir o resto | A skill da técnica |
| Os achados estão revisados e falta relatar | `report-retest` |

## Entrada exigida

| Entrada | Se faltar |
|---|---|
| `engagements/<id>/contract.md` sem campo vazio aplicável | Pare e vá a `engagement-recon` |
| Bloco "Escopo e limites estruturados" no contrato | Siga em modo sequencial (passo 2) e avise o operador |
| `engagements/<id>/log.md` com o saldo de tentativas de autenticação | Sem `log.md`, vá a `engagement-recon`; log sem linha de tentativa vale saldo cheio |
| Os quatro agentes (`recon-scout`, `skill-executor`, `finding-verifier`, `coverage-auditor`) e a ferramenta de subagente da sessão | Sem ferramenta de subagente, siga a regra "Sem subagentes" |
| As ferramentas do catálogo (`tools/contract_scope.py`, `tools/routing_map.py`, `tools/cards.py`, `tools/finding_check.py`) com Python 3 e PyYAML | Pare: sem elas não há cota, plano, cartão nem conferência mecânica |

## Fluxo de decisão

Comandos e modelos de mensagem de cada passo: [despacho-e-ondas.md](despacho-e-ondas.md).

1. Confira que `contract.md` existe e que nenhum campo aplicável está vazio. Gate: faltou algo, pare e vá a `engagement-recon` com a lacuna.
2. Leia o bloco estruturado com `load_scope`. Gate: devolveu bloco, modo paralelo; devolveu nada, modo sequencial (um executor por vez, sem repartir cota) e aviso ao operador; erro de leitura, pare e vá a `engagement-recon`.
3. Despache o `recon-scout` com o vocabulário de `routing_map.py signals`, a cota de taxa e o caminho do fragmento. Grave os sinais devolvidos no `log.md`. Gate: sinal sem artefato não entra.
4. Monte o plano com `cards.py plan <sinais>` a partir dos sinais gravados: ele roteia os sinais pelo mapa
   (por baixo é `routing_map.py plan`) e devolve `{"plan": [...], "unmatched": [...]}` — em `plan`, uma vez por skill
   roteada, a visão de despacho (`dispatch_view`) de cada skill — `tier`, `gates`, `recipes`, `finding`, `exit` e o
   ponteiro do manual, sem a prosa do `SKILL.md`; em `unmatched`, os sinais sem entrada no mapa (a fase de cada par segue em `routing_map.py plan`, por baixo).
   Mostre ao operador o plano e os `unmatched`. Gate: plano vazio, nada a despachar; leve os `unmatched` ao operador e siga ao passo 12.
5. Monte a onda: tamanho `min(max_parallel_agents, itens)`; cotas de tentativa por `split_budget(saldo, executores)`; taxa por executor `requests_per_second // executores`, no mínimo 1. Gate: se a divisão der 0, reduza a onda até cada executor ter ao menos 1.
6. Gate de conflito: duas ações que mudam estado no mesmo host nunca na mesma onda. Item em conflito passa para a onda seguinte.
7. Despache os `skill-executor` da onda numa única mensagem, cada um com a visão de despacho (`dispatch_view`) da sua skill
   — `tier`, `gates`, `recipes`, `finding`, `exit` e o ponteiro do manual, como `cards.py plan`/`cards.py view` devolve —,
   sua cota, sua faixa de IDs de achado e o comando da conferência mecânica. O modelo do executor sai do `tier` do cartão.
   O orquestrador não cola a prosa do `SKILL.md` no despacho: o executor age pelas `recipes` e `gates` do cartão
   e só abre o `SKILL.md` completo quando o cartão não cobre o caso.
8. Rode `finding_check.py` na pasta do engajamento. Gate: achado rejeitado volta ao executor uma vez com os erros; rejeitado de novo, vira `inconclusiva` e não vai ao revisor.
9. Despache um `finding-verifier` por achado aprovado, em paralelo, com o achado, seus artefatos, a seção "O que o revisor exige" da skill de origem e o contrato.
10. Junte fragmentos e vereditos no `log.md` e atualize o saldo de tentativas com o que cada executor usou. Gate: soma acima da cota de algum executor, pare a onda seguinte e suba ao operador.
11. Achado aceito pelo revisor que trouxe sinal novo: volte ao passo 4. Gate: no máximo 3 voltas sem confirmação do operador.
12. Despache o `coverage-auditor` com o plano, os fragmentos e `findings/`. Cada par `sem tentativa` vira onda nova (volte ao passo 5) ou linha "não testado, motivo" no `log.md`.
13. Entregue a `report-retest` os achados com `review.verdict == "confirmada"`, com o `log.md` e a lista de "não testado".

## Regras e limites

**O orquestrador não autoriza nada.** O contrato autoriza; o plano por tabela só ordena trabalho que o contrato já cobre. Pedido do operador que amplie escopo, taxa ou técnica vai a `engagement-recon` antes de qualquer onda.

**Gate de contrato encerra o item.** Executor que parar por gate de contrato ou de skill encerra aquele item: a pergunta sobe ao operador como veio, e o item não é redespachado a outro executor nem a outra skill para contornar o gate.

**Cotas.** Nenhum executor recebe cota maior que a sua parte; a soma das partes nunca passa do limite do contrato nem do saldo do `log.md`. Em divergência entre o bloco e a tabela do contrato, vale o mais restrito. Executor sem parte de tentativas recebe cota 0. O batedor conta na taxa da onda em que roda.

**Faixas de ID.** Cada executor da onda recebe uma faixa própria de IDs de achado, sem sobreposição com as outras nem com achados já gravados, para que dois executores nunca gravem o mesmo `F-NNN`.

**Escrita.** Só o orquestrador escreve no `log.md`, e só ao fechar a onda. Executores escrevem no próprio fragmento, nos seus achados e artefatos; o revisor escreve só o bloco `review` do achado recebido.

**Revisor isolado.** A mensagem ao `finding-verifier` não leva fragmento, narrativa, log nem raciocínio do executor. Vale o veredito do revisor, não o estado proposto pelo executor. Skill de origem sem a seção "O que o revisor exige": o achado é revisado pela regra "Sem subagentes" e marcado "revisão independente: não".

**Modo sequencial.** Sem bloco estruturado: um executor por vez, cota de tentativas inteira do saldo, taxa do campo "Limite de taxa" do contrato. A conferência mecânica que termina em "escopo não conferido" (saída 2) é aceita só neste modo, e o escopo de cada achado é conferido à mão contra a tabela do contrato.

**Sem subagentes.** Se a sessão não tem ferramenta de subagente, execute os passos em sequência na própria sessão, cada papel com as regras do seu agente, e a própria sessão escreve o bloco `review` de cada achado, e todos levam a marca "revisão independente: não" no `log.md` e na entrega a `report-retest`.

**Parada.** Condição de parada do contrato (lockout, instabilidade, acesso a terceiro, horário) encerra as ondas em curso: nenhuma onda nova, itens abertos ficam `inconclusiva` com o motivo, alterações pendentes ficam listadas com o comando de remoção.

**Voltas.** O limite de 3 voltas do passo 11 conta por engajamento desde a última confirmação do operador; a confirmação é registrada no `log.md` com data.

### Vereditos

| Condição observada | Veredito | Estado no contrato |
|---|---|---|
| Revisor julgou o achado | O veredito do revisor | `review.verdict` (um dos cinco estados) |
| Achado rejeitado duas vezes pela conferência mecânica | Achado malformado | `inconclusiva`, com os erros da conferência |
| Executor parou por gate de contrato ou de skill | Item bloqueado | `inconclusiva`, com o gate; pergunta ao operador |
| Executor esgotou a cota sem responder à hipótese | Cota esgotada | `inconclusiva`, com a cota usada |
| Par do plano sem tentativa e sem onda nova | Não testado | Linha "não testado, motivo"; nenhum achado |
| `contract.md` ausente, campo vazio aplicável ou bloco inválido | Bloqueado por contrato | Nenhum item começa; vai a `engagement-recon` |
| Ferramenta do catálogo falhou ou subagente não devolveu resposta | Sem resposta | `inconclusiva` para os itens afetados; repita uma vez antes de registrar |
| Pedido parcial (uma fase, só o reconhecimento, só a revisão) | Execução parcial | Os passos pedidos rodam; o resto fica "fora do pedido" no `log.md` |
| Condição de parada do contrato | Engajamento interrompido | Itens abertos `inconclusiva`, com a condição |

Um sinal do batedor é `suspeita` até um executor testá-lo; o plano não muda esse estado.

**Estado de verificação (2026-11-30).** As três ferramentas do catálogo foram executadas contra um engajamento fictício local; nenhum agente foi despachado contra alvo. Detalhe em [despacho-e-ondas.md](despacho-e-ondas.md).

## Critério de saída

- **Engajamento completo:** todo par do plano está `tentado`, `bloqueado (motivo)` ou "não testado, motivo"; todo achado aprovado tem bloco `review`; o `log.md` tem fragmentos, vereditos e saldo em dia; nenhuma alteração no alvo sem comando de remoção ou pendência com motivo.
- **Pedido parcial:** os passos pedidos estão feitos e o resto está listado como "fora do pedido".
- **Em qualquer caso:** nenhum executor passou da própria cota e todo achado entregue a `report-retest` como confirmado tem `review.verdict` `confirmada`; no modo "Sem subagentes" o bloco é da própria sessão e a marca "revisão independente: não" acompanha o achado.
- Pare antes disso numa condição de parada do contrato.

## Próxima skill

| Resultado | Vai para | Entrega |
|---|---|---|
| Achados revisados e cobertura fechada | `report-retest` | Achados com `review.verdict == "confirmada"`, `log.md`, lista de "não testado" |
| Contrato ausente, campo vazio ou ativo fora do escopo | `engagement-recon` | A lacuna, campo a campo |
| Plano esgotado sem achado aceito e sem sinal novo | `progression` | `log.md` e o relatório do auditor |
| Gate de contrato num item, ou mais de 3 voltas | Operador | A pergunta fechada e o estado das ondas |

## Recursos

- [despacho-e-ondas.md](despacho-e-ondas.md) — modelos de mensagem de despacho dos quatro agentes, comandos de `contract_scope.py`, `routing_map.py` e `finding_check.py`, cálculo da onda e estado de verificação. Abra nos passos 2 a 12.

## Referências

- `docs/engagement-contract.md` — campos do contrato, bloco estruturado, estados, saldo de tentativas e passagem em onda paralela.
- `docs/finding.schema.json` — formato do achado e do bloco `review`.
- `agents/` — o que cada agente recebe no despacho, devolve e não pode fazer.
- `docs/skill-routing.md` — passagens entre skills.
