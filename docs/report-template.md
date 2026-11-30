# Relatório de avaliação de segurança — <nome do engajamento>

**Cliente:** <organização>  
**Responsável:** <equipe ou consultor>  
**Período:** <início e fim, com fuso>  
**Data da entrega:** <data>  
**Classificação:** Confidencial  
**Versão:** <versão>

## 1. Declaração de confidencialidade

Este relatório contém detalhes de segurança e deve ser compartilhado apenas com as partes autorizadas no contrato do engajamento. <Condições de distribuição, guarda e descarte definidas pelo cliente.>

## 2. Partes interessadas

| Papel | Nome | Contato |
|---|---|---|
| Patrocinador do cliente | <nome> | <contato> |
| Responsável técnico do cliente | <nome> | <contato> |
| Responsável pelo teste | <nome> | <contato> |
| Contato de deconfliction | <nome> | <canal> |

## 3. Escopo e regras de abordagem

**Objetivo:** <resultado autorizado que o teste buscou demonstrar>  
**Modalidade:** <black box, gray box, white box, red team, laboratório>  
**Ativos e contas:** <IPs, domínios, aplicações, identidades de teste>  
**Exclusões e terceiros:** <itens fora do escopo>  
**Janela:** <datas, horários e fuso>  
**Limites:** <taxa, tentativas de autenticação, técnicas e dados permitidos>  
**Condições de parada:** <instabilidade, lockout, objetivo atingido etc.>

**Limitações do teste:** <ativos não alcançados, credenciais ausentes, tempo, controles que impediram validação>.

## 4. Metodologia

Descreva as fases efetivamente executadas: planejamento, reconhecimento, modelagem de ameaças, análise, validação, pós exploração autorizada, limpeza e relatório. Identifique onde PTES e o guia OWASP aplicaram-se ao escopo. Explique como as evidências foram coletadas, como hipóteses foram classificadas e como a severidade foi calculada pela regra do contrato (CVSS 4.0 por padrão). Não declare uma fase executada se ela não ocorreu.

## 5. Sumário executivo

<Em linguagem não técnica: objetivo, caminho de ataque demonstrado, impacto observado, limites e ações mais urgentes. Não extrapole uma prova de laboratório para o ambiente de produção.>

| ID | Achado confirmado | Ativo | Impacto demonstrado | CVSS 4.0 / severidade | Revisão independente |
|---|---|---|---|---|---|
| <V01> | <título> | <ativo> | <efeito observado> | <score, vetor e faixa> | <sim se houve revisão independente; não caso contrário> |

### 5.1. Principais forças e fragilidades

<Controles que efetivamente funcionaram e fragilidades demonstradas.>

### 5.2. Prioridade de remediação

<Ordem sugerida com causa raiz, esforço relativo e dependências, sem substituir o processo de risco do cliente.>

## 6. Narrativa da avaliação

<Relate cronologicamente ponto de entrada, descobertas, validações, pivôs e objetivo atingido. Cite IDs de achados e evidências a cada passo. Separe fato observado de inferência e descreva o que foi interrompido pelo escopo.>

## 7. Descrição das vulnerabilidades

Repita esta subseção para cada achado **confirmado**. Hipóteses inconclusivas e cobertura limitada entram em 7.n ou no anexo, identificadas como tal.

### 7.1. <V01 — título do achado>

| Campo | Descrição |
|---|---|
| Severidade | <CVSS 4.0: score, vetor completo e justificativa das métricas> |
| Ativos afetados | <ativos confirmados, sem generalizar> |
| Pré condições | <identidade, acesso e estado necessários> |
| Descrição e causa raiz | <o que falhou e por quê> |
| Impacto observado | <efeito comprovado e limite da prova> |
| Impacto potencial | <inferência sustentada, marcada como potencial> |
| Referências | <CWE, CVE, OWASP ou advisory aplicáveis e verificados> |

**Passos de reprodução e evidências**

1. <pré condição e conta de teste>
2. <pedido/comando redigido; horário; resultado observado>
3. <controle positivo ou negativo que separa a falha de comportamento normal>

**Artefatos:** <ID, caminho seguro, hash, captura redigida ou log>.  
**Remediação:** <mudança específica na causa raiz>.  
**Critério de reteste:** <mesma condição de prova e comportamento esperado após a correção>.

## 8. Conclusão

<Sintetize objetivos atingidos, risco demonstrado, limites e próximos passos. Confirme a remoção de artefatos e a restauração das configurações alteradas, ou liste pendências com responsável.>

## Anexo A. Cobertura e hipóteses inconclusivas

| ID | Ativo / hipótese | O que foi testado | Limite da conclusão | Próximo teste necessário |
|---|---|---|---|---|
| <H01> | <alvo> | <ação> | <por que inconclusivo> | <ação> |

## Anexo B. Reteste (quando aplicável)

| ID | Versão/correção | Condição repetida | Resultado observado | Veredito |
|---|---|---|---|---|
| <V01> | <versão> | <pedido de prova> | <resposta e estado> | <corrigido / parcial / persistente / inconclusivo> |
