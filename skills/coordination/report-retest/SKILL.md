---
name: report-retest
description: >
  Consolide evidências de pentest em relatório reproduzível, justifique severidade e
  verifique correções no reteste. Use após validação técnica; hipótese ainda aberta
  volta à skill técnica.
---

# Relatório e reteste

Transforma o `log.md` de um engajamento em relatório que o cliente consegue reproduzir e corrigir, e, no
reteste, verifica cada correção repetindo a mesma condição de prova. Lê o que as skills técnicas registraram;
não produz evidência nova nem desfaz alteração de outra skill.

## Quando usar e quando não usar

**Use** depois da validação técnica: há achados com estado definido no `log.md` a consolidar, ou uma correção a verificar.

| Situação | Vai para |
|---|---|
| Hipótese em `suspeita` ou `em validação`, ou só há sinal de scanner | A skill técnica de origem; achado candidato de código: `exploitability-validation` |
| Falta o próximo passo do ataque, não o relatório | `progression` |
| Há alteração no alvo ainda não removida | A skill que a criou |
| O contrato não tem regra de severidade, destino do relatório ou janela de reteste | `engagement-recon` |
| O relatório é de investigação de pessoa ou empresa | `investigation-report` |

## Entrada exigida

| Entrada | Se faltar |
|---|---|
| `engagements/<id>/contract.md` com escopo, janela, limites e o campo "Relatório e reteste" (destino, prazo, regra de severidade) | Pare e peça; se o operador confirmar que o dado não existe, o relatório o declara como limitação |
| `engagements/<id>/log.md` com registro por hipótese (estado, comandos ou pedidos, saídas, artefatos), inventário, tentativas e tabela de alterações; no fluxo orquestrado, também `engagements/<id>/findings/*.json` (formato de `docs/finding.schema.json`) | Volte à skill técnica: afirmação sem evidência não entra |
| Tabela de alterações fechada: cada linha removida e conferida, ou pendência com motivo | Devolva à skill que criou o item; esta skill não executa remoção |
| `docs/report-template.md` | Pare e peça ao operador |
| No reteste: janela de reteste do contrato em vigor, caminho de rede até o alvo, o achado original com a condição de prova, e conta, ativo e versão comparáveis | Fora da janela ou sem rota: não toque o alvo. Sem ambiente comparável: classifique `inconclusivo` e explique a diferença |

## Fluxo de decisão

1. Identifique o pedido: relatório completo, reteste, ou parte (só o sumário, só um achado, só a severidade). Em pedido parcial, faça a parte e use a saída reduzida.
2. Confira a entrada. Hipótese em `suspeita` ou `em validação` não entra: volta à origem ou fica fora, declarada.
3. Confira a tabela de alterações do `log.md`, linha a linha. Item aberto sem pendência justificada devolve o trabalho à skill criadora antes de continuar.
4. Separe as hipóteses por estado e destine cada uma à seção do modelo (tabela "Do log.md ao modelo").
5. Para cada achado `confirmada`: redija a subseção, calcule a severidade pela regra do contrato e escreva o critério de reteste (seção "Cada achado"). Em achado de `findings/*.json`, aplique antes a seção "Achado revisado".
6. Escreva a narrativa e o sumário a partir **deste** log, na ordem dos horários registrados (seção "Narrativa e sumário").
7. Redija segredos, dados pessoais e tokens em todo o texto e nos artefatos anexados.
8. Preencha escopo, metodologia, limitações e conclusão; liste as pendências de alteração na conclusão.
9. Passe a lista de conferência do critério de saída e salve no destino do contrato.
10. Reteste: para cada achado, confira janela e rota, repita a condição de prova registrada e classifique (seção "Reteste"). Prova que exige técnica além de repetir o pedido registrado volta à skill técnica de origem.

## Regras e limites

**Só o que o log sustenta.** Cada afirmação técnica aponta para uma entrada do `log.md` e um artefato. O que não tem entrada não entra, mesmo que o operador lembre de ter visto.

**Não executa rollback.** Esta skill confere a lista de alterações; quem remove é quem criou. Pendência legítima (não pôde ser removida, com motivo) vai para a conclusão do relatório, com o que o cliente deve fazer (caminho, nome, comando), e o contato de deconfliction do contrato é avisado.

Segredo que ficou em mãos da equipe (hash de `krbtgt`, certificado emitido, credencial de conta real) é pendência do mesmo tipo.

**Observado × potencial.** Impacto observado é o efeito que o registro mostra. Consequência provável é impacto potencial, marcada como tal. Prova de laboratório não se extrapola para produção.

**Severidade.** Pela regra do campo "Relatório e reteste". Se for CVSS 4.0: vetor completo e justificativa de cada métrica a partir do que foi observado. Não copie pontuação de exemplo do modelo, de outro relatório nem de uma CVE parecida; não atribua pela fama da classe de falha. Faltando dado para uma métrica, escreva o limite e a faixa possível.

**Texto deste engajamento.** Narrativa, sumário e descrição de achado são escritos a partir do log deste caso. Não reaproveite parágrafos de outro relatório: detalhes de outro cliente vazam e afirmações que não valem aqui entram sem evidência.

**Não declare o que não ocorreu.** Fase não executada, ativo não alcançado e técnica não autorizada aparecem como limitação, não como "testado, sem achados".

**Segredos.** Preserve o mínimo que prova a condição (os quatro últimos caracteres de um hash, o nome da conta, o caminho do arquivo). Artefatos originais ficam onde "Dados e credenciais" manda, com o prazo de descarte no relatório.

**Reteste toca o alvo.** Só dentro da janela de reteste do contrato, com os mesmos limites de taxa e de tentativas; tentativas de autenticação do reteste somam ao saldo no `log.md`. O que a repetição da prova criar no alvo é removido por quem a executa, na hora.

### Estados e destino

| Estado no `log.md` | Tratamento |
|---|---|
| `confirmada` | Achado: tabela do sumário e subseção própria |
| `descartada` | Cobertura: anexo de cobertura, com o teste que deu negativo |
| `inconclusiva` | Anexo de cobertura, com a lacuna e o próximo teste necessário; nunca na tabela de vulnerabilidades |
| `suspeita`, `em validação` | Não entra. Volta à skill de origem, ou é rebaixada a `inconclusiva` pela skill de origem com a lacuna escrita |
| Entrada sem artefato, ou com erro de ferramenta como única evidência | Trate como `inconclusiva` e avise a skill de origem |

### Achado revisado

Achado de `findings/*.json` pode trazer o bloco `review` (`verdict`, `severity`, `reasons`, `date`), escrito por revisor independente. Achado só do `log.md`, de skill usada isolada, não tem esse bloco.

- A coluna `Revisão independente` da tabela de achados vale `sim` quando há bloco `review` e `não` quando não há.
- `review.verdict` diferente de `confirmada`: o item não entra como achado; vai por estado, com os `reasons` do revisor: `descartada` e `inconclusiva` ao Anexo A; `suspeita` e `em validação` não entram no relatório e voltam à skill técnica.
- Com `review.severity`, ela é a severidade do relatório; sem o bloco, vale a do achado, pela regra do contrato.
- O arquivo e o `log.md` do mesmo ID devem concordar no estado; se divergirem, declare a divergência e não promova o achado.

### Vereditos do reteste

O reteste é uma entrada nova no `log.md`, que cita o ID do achado original; o estado da tabela é o dessa entrada. O achado original continua `confirmada`.

| Condição observada | Veredito (como vai no Anexo B) | Estado da entrada de reteste |
|---|---|---|
| A mesma condição antes vulnerável foi exercitada, o efeito não ocorre, e o controle novo é a causa da mudança; uma rota alternativa plausível para a mesma causa raiz também falha | Corrigido | `descartada` |
| O pedido original falha e uma variante para a mesma causa raiz ainda funciona, ou só parte dos ativos foi corrigida | Parcialmente corrigido (`parcial`) | `confirmada` |
| O efeito se repete | Persistente | `confirmada` |
| Conta, ativo ou versão não comparáveis; alvo indisponível; fora da janela; erro de ferramenta | Inconclusivo, com a diferença de ambiente | `inconclusiva` |

Uma requisição que falhou não é "corrigido": pode ser conta expirada, rota caída ou bloqueio de IP. Confira com um controle positivo (um pedido legítimo equivalente que deve funcionar) antes de concluir.

## Do log.md ao modelo

| Seção de `docs/report-template.md` | De onde vem |
|---|---|
| Cabeçalho; 1. Declaração de confidencialidade | Contrato: cliente, período, "Dados e credenciais" (distribuição, guarda, descarte) |
| 2. Partes interessadas | Contrato: contato de deconfliction e responsáveis; o que faltar, peça ao operador |
| 3. Escopo e regras de abordagem | Contrato, campo a campo; "Limitações do teste" reúne lacunas do contrato, ativos não alcançados e gates que ficaram fechados |
| 4. Metodologia | Só as fases que têm entrada no log; como as hipóteses foram classificadas (os cinco estados) e a regra de severidade |
| 5. Sumário executivo, com 5.1 e 5.2 | Achados `confirmada`; controles que seguraram (hipóteses `descartada` por controle efetivo); ordem de correção por causa raiz |
| 6. Narrativa da avaliação | Entradas do log em ordem de horário, com ID de achado e de evidência em cada passo |
| 7. Descrição das vulnerabilidades | Uma subseção por hipótese `confirmada` |
| 8. Conclusão | Objetivos atingidos, limites, tabela de alterações (removido ou pendência com responsável) |
| Anexo A. Cobertura e hipóteses inconclusivas | Hipóteses `descartada` e `inconclusiva` |
| Anexo B. Reteste | Uma linha por achado retestado, com o veredito |

Em CTF ou laboratório sem cliente, as seções 1 e 2 se reduzem ao que existe (plataforma, máquina, regulamento) e o restante vale igual.

## Cada achado

ID, título, ativos afetados (os confirmados, sem generalizar para "todos os servidores"), pré-condições, descrição e causa raiz, impacto observado, impacto potencial, referências verificadas, passos de reprodução com horário, artefatos, remediação na causa raiz, critério de reteste.

- **Passos de reprodução:** quem lê consegue repetir com a conta e o ativo indicados. Inclua o controle que separa a falha do comportamento normal (a mesma requisição com outra conta, sem o parâmetro, na versão corrigida).
- **Critério de reteste:** a mesma condição de prova e o comportamento esperado depois da correção, escritos agora, para que o reteste não dependa de memória.
- **Achados encadeados:** cada elo é um achado com severidade própria; a narrativa mostra a cadeia. Não some severidades.

## Narrativa e sumário

A narrativa conta, em ordem, entrada, descobertas, validações, pivôs e objetivo atingido, e o que foi interrompido por escopo. O sumário executivo diz, em linguagem não técnica, o que foi demonstrado, o que não foi testado e as três correções que mais reduzem risco. Quem lê só o sumário deve sair sabendo o que fazer primeiro.

## Reteste

Para cada achado: versão ou correção aplicada, horário, pedido ou comando, resposta, diferença observada, veredito. Repita a condição de prova do relatório original com conta, ativo e versão comparáveis. Depois teste uma rota alternativa plausível para a mesma causa raiz, sem ampliar o escopo.

Quando repetir a prova é só reenviar um pedido registrado ou rodar um comando registrado, faça aqui. Quando exige remontar uma cadeia (túnel, elevação, caminho de domínio, hook em runtime), a execução é da skill técnica de origem, que devolve o resultado no `log.md`; esta skill classifica e escreve o Anexo B.

## Critério de saída

- **Relatório completo:**
  - cada afirmação técnica aponta evidência do `log.md`, e cada passo é reproduzível dentro do escopo;
  - cada severidade tem vetor ou regra e justificativa;
  - segredos estão redigidos;
  - a tabela de alterações está fechada e as pendências estão na conclusão;
  - nenhuma seção declara fase não executada;
  - o arquivo está salvo no destino do contrato (na falta dele, `engagements/<id>/report.md`).
- **Reteste:** cada achado tem um dos quatro vereditos, com o controle positivo registrado; o Anexo B está preenchido; o que o reteste criou no alvo foi removido.
- **Pedido parcial:** a parte pedida cumpre os itens que se aplicam a ela, e o texto diz o que não foi feito.
- Pare se a tabela de alterações tiver item aberto sem justificativa, ou se o reteste cair fora da janela.

## Próxima skill

| Resultado | Vai para | Entrega |
|---|---|---|
| Hipótese inconclusiva que o cliente quer fechar | A skill técnica de origem (candidato de código: `exploitability-validation`) | A entrada do log e a lacuna |
| Item aberto na tabela de alterações | A skill que o criou ou, em item entregue em uso, a dependente nomeada na linha | A linha da tabela |
| Reteste que exige remontar a cadeia | A skill técnica de origem | O achado e o critério de reteste |
| Achado persistente ou parcialmente corrigido | Permanece no relatório; novo reteste repete esta skill | Anexo B atualizado |
| Tudo entregue | Nenhuma. Encerre só com a tabela de alterações fechada e os limites documentados | Relatório no destino do contrato; descarte dos artefatos conforme "Dados e credenciais" |

## Recursos

Não há recurso próprio. O modelo é `docs/report-template.md`.

## Referências

- `docs/report-template.md` — estrutura do relatório.
- `docs/engagement-contract.md` — estados, formato de evidência, tabela de alterações.
- [FIRST — CVSS v4.0, especificação](https://www.first.org/cvss/v4-0/specification-document), consultada em 2026-11-27.
