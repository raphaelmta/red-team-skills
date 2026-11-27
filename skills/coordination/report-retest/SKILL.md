---
name: report-retest
description: >
  Consolide evidências de pentest em relatório reproduzível, justifique severidade e
  verifique correções no reteste. Use após validação técnica; hipótese ainda aberta
  volta à skill técnica.
---

# Relatório e reteste

O relatório conta o caminho de ataque com evidências suficientes para o cliente
entender impacto e corrigir. Use `docs/report-template.md` como estrutura e salve a entrega na pasta de
relatórios do projeto (`reports/`, salvo outra indicação do operador). O registro canônico de cada
hipótese está em `docs/engagement-contract.md`.

## Quando usar e quando não usar

**Use** depois da validação técnica: há achados confirmados e evidências a consolidar em relatório, ou uma correção a verificar em reteste.

| Não use quando | Vai para |
|---|---|
| A hipótese ainda está aberta ou só há sinal de scanner | A skill técnica de origem; achado candidato: `exploitability-validation` |
| Falta o próximo passo do ataque, não o relatório | `progression` |
| O relatório é de investigação de pessoa ou empresa | `investigation-report` |

## Entrada exigida

| Entrada | Se faltar |
|---|---|
| Contrato de `docs/engagement-contract.md` com escopo, janela, limites e regra de severidade | Pare e peça; se o operador confirmar que o campo não existe, o relatório o declara como limitação |
| Registro de evidência por hipótese, com estado (confirmada, descartada, inconclusiva), comandos ou pedidos HTTP, saídas e artefatos | Volte à skill técnica; sem evidência a afirmação não entra |
| Rollback de cada alteração no alvo, com confirmação da restauração | Execute e confirme o rollback antes de fechar; se não for possível, registre e avise o contato do contrato |
| `docs/report-template.md` | Pare e peça ao operador |
| No reteste: o achado original com a condição de prova, e conta, ativo e versão comparáveis | Classifique como inconclusivo e explique a diferença de ambiente |

## 1. Preparar a entrega

1. Reúna escopo, janela, limites, ativos testados, inventário, registros de
   hipótese, comandos/pedidos HTTP, saídas relevantes, artefatos e rollback.
2. Separe achados **confirmados**, hipóteses **inconclusivas** e resultados
   **descartados**. Apenas achados confirmados entram na tabela de vulnerabilidades.
3. Redija segredos, dados pessoais e tokens. Preserve o mínimo que prova a
   condição; restrinja acesso aos artefatos originais conforme o contrato.
4. Confira se toda alteração feita no alvo tem remoção e confirmação de estado.

## 2. Cada achado confirmado

Registre ID, título, ativos afetados, pré condições, descrição, causa raiz,
impacto **observado**, evidência e passos de reprodução. Diferencie impacto
observado de consequência potencial. Inclua recomendação específica para a
causa raiz e o teste que demonstrará a correção.

CVSS 4.0 é calculado a partir das métricas aplicáveis, com vetor e justificativa
registrados. Não copie score de um exemplo do template nem atribua severidade
pela aparência da classe de falha. Se faltarem dados para um vetor honesto,
registre o limite e revise antes de publicar.

## 3. Narrativa e sumário

A narrativa conecta cronologicamente entrada, descobertas, pivôs e impacto com
IDs de evidência. O sumário executivo explica o que foi demonstrado, quais
objetivos do engajamento foram atingidos e quais correções reduzem o risco mais
diretamente. Registre também escopo não testado e limitações relevantes.

## 4. Reteste

Para cada achado, repita **a mesma condição de prova** com conta, ativo e versão
comparáveis. Registre versão/correção, horário, pedido ou comando, resposta e
diferença observada. Confira uma rota alternativa plausível para a mesma causa
raiz sem ampliar o escopo. Classifique como corrigido, parcialmente corrigido,
persistente ou inconclusivo; explique qualquer diferença de ambiente que impeça
comparação.

## 5. Critério de saída

O relatório está pronto quando:

- cada afirmação técnica aponta a evidência;
- cada passo é reproduzível dentro do escopo;
- a severidade tem vetor justificável;
- segredos estão tratados;
- o rollback está confirmado;
- o arquivo está salvo na pasta de relatórios do projeto.

No reteste, cada achado tem uma das quatro classificações da seção 4. Não use
“corrigido” apenas porque uma requisição falhou: confirme que a mesma condição
antes vulnerável foi exercitada e que o controle novo é a causa da mudança.

## 6. Próxima skill

- Hipótese inconclusiva que o cliente quer fechar: volta à skill técnica de origem
  (achado candidato: `exploitability-validation`).
- Achado persistente ou parcialmente corrigido no reteste: permanece no relatório;
  novo reteste repete esta skill.
- Tudo entregue: encerre somente após rollback e limites documentados. Não há skill
  seguinte.

## Referências

- `docs/report-template.md` — estrutura do relatório.
- `docs/engagement-contract.md` — formato de evidência e rollback.
