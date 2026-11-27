# Exemplo de grafo de conexões

Abra ao montar a tabela e o diagrama. Entidades fictícias. A tabela aparece como sai de `connection-mapping`; a coluna Confiança só recebe número depois de `evidence-assessment`.

| Origem | Destino | Tipo | Período | Situação | EVD | Confiança |
|---|---|---|---|---|---|---|
| Fulano de Tal Fictício (alvo, CPF `***.456.789-**`) | Exemplo Alfa Ltda. (CNPJ fictício) | Societário | 2019-03 a sem data de fim | vigente em 2026-11-25 | EVD-003 | a avaliar |
| Fulano de Tal Fictício (alvo) | Exemplo Beta S.A. (CNPJ fictício) | Administrador | 2017-06 a 2022-09 | encerrado em 2022-09 | EVD-004 | a avaliar |

```mermaid
graph LR
  P["Fulano de Tal Fictício (alvo)"] -->|"sócio 2019-03, EVD-003"| A["Exemplo Alfa Ltda."]
  P -.->|"administrador 2017-06 a 2022-09, EVD-004, encerrado"| B["Exemplo Beta S.A."]
```

Legenda: consulta de 2026-11-25; linha cheia, vigente na data da consulta; tracejada, encerrado.

Anotações que acompanham o grafo:

- Segundo salto encontrado, não investigado: a Exemplo Alfa Ltda. tem outro sócio pessoa jurídica; pedido ao solicitante registrado.
- Vínculo candidato recusado: sobrenome igual ao de um administrador da Exemplo Beta S.A. (coincidência não é vínculo).

**Estado de verificação (2026-11-27).** A sintaxe do diagrama (`graph LR`, seta cheia `-->` e tracejada `-.->`) não foi renderizada nesta revisão: `não verificado`.
