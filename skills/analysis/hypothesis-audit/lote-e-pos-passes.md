# Delegação, descoberta aberta e pós-passes

Procedimentos que só aparecem em parte das rodadas. Os status, a regra de segunda opinião e o destino de cada resultado estão no `SKILL.md`.

## Delegar a um segundo revisor

Funções independentes podem ir para outro revisor (pessoa ou agente) para manter o contexto principal enxuto. Agrupe por arquivo, não uma delegação por função. Entregue: raiz do alvo, arquivo e lista de funções, o modelo de domínio relevante (invariantes, contratos) e as fatias de contexto.

O revisor segue os mesmos gates e devolve só: quantas funções revisou; quantas por status (`finding`, `suspicious`, `dark`, `dormant`, `clean`, `error`); achados com `arquivo:linha`, CWE e uma frase; regras generalizadas geradas. Sem narrar passos.

## Descoberta aberta (opcional)

Três perspectivas geram hipóteses que o inventário não gera:

1. Contratos entre escopos: incompatibilidade em fronteiras, violação de contrato entre chamador e callee, premissas entre módulos.
2. Espaço negativo: controles, checagens ou invariantes que deveriam existir e não existem.
3. Varredura livre: uma passada sem CWE nem estratégia, atrás do que as estratégias estruturadas perdem.

Hipóteses de descoberta podem ser combinadas andando pelas arestas do grafo de chamadas, pareando fraquezas individuais em vulnerabilidades compostas. Composição verificável passa pela mesma verificação por ferramenta; a não verificável entra na lista de leads (`composition-leads`).

## Realimentação da validação

Quando o resultado de `exploitability-validation` volta, acrescente entradas de correção ao diário, sem reescrever as antigas:

- achado refutado: correção rebaixando o status, com o motivo;
- vulnerabilidade que a auditoria perdeu: correção promovendo a `finding`;
- achado corroborado: entrada de confirmação, sem mudar status.

## Fila de `dark`

Para cada hipótese `dark`, tente gerar um checker estático (regra Semgrep ou Coccinelle, sem executar o alvo). A linha só sai da fila se o checker passar no controle duplo e produzir um resultado registrado; esse resultado entra como evidência da hipótese e não completa a cobertura da função. Tentativa que falhou continua visível; falhas repetidas deixam a hipótese estacionada.

## Sementes vindas de outra análise

Semente que aponta para função já coberta pede revisão nova e explícita; semente para função que não está no inventário é registrada como falha do inventário.

## Obsolescência e retomada

```bash
git diff --stat <commit-da-revisao>..HEAD -- src/      # o que mudou desde a cobertura registrada
git log -p <commit-da-revisao>..HEAD -- src/arquivo.c  # como mudou
```

Cobertura registrada vale para o código como estava: funções alteradas voltam a ser gap. Ao retomar entre sessões, confira no diário o que já existe antes de estudar e mapear de novo.
