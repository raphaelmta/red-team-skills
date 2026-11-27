---
name: connection-mapping
description: >
  Monte o grafo de vínculos entre pessoas e empresas já levantadas, uma aresta por
  vínculo permitido com evidência, período e confiança, em um salto. Levantar cada
  entidade fica em company-records e person-records.
---

# Mapa de conexões

Junta o que `company-records` e `person-records` já registraram e responde, em caso `conexoes`: **a que pessoas e empresas o alvo está ligado, por qual vínculo, entre quais datas e com que evidência**. Não faz consulta alguma: monta arestas com evidências já atribuídas e diz o que o grafo não prova.

## Quando usar e quando não usar

| Situação | Vai para |
|---|---|
| Caso `conexoes` com achados de pessoa e de empresa já registrados e atribuídos | Esta skill |
| Falta levantar a empresa, ou as participações de um nó de primeiro salto | `company-records` |
| Falta levantar a pessoa alvo | `person-records` |
| Dúvida se o registro é do alvo | `identity-resolution` |
| Pedido de investigar a fundo uma pessoa ligada ao alvo (o sócio do sócio) | Pare no salto; `investigation-intake` para a linha por nó |
| Parentesco "provado" por foto ou rede social | Não entra no grafo; registre a existência e pergunte ao solicitante |
| Contas e perfis públicos de qualquer nó | `digital-footprint`, só para o alvo |
| Dar nota de confiança às arestas | `evidence-assessment` |

## Entrada exigida

| Entrada | Se faltar |
|---|---|
| `<id>` do caso e `cases/<id>/case.md` completo, tipo `conexoes` | Pare: volte a `investigation-intake` |
| "Vínculos e nós autorizados" preenchido | Pare: sem a lista de vínculos do caso não há aresta |
| Para alvo pessoa física: "Alvo informado" preenchido | Pare e peça ao solicitante |
| Evidências de `company-records` e, com alvo pessoa, de `person-records`, com "Atribuição" e estado | Volte à skill de coleta e a `identity-resolution` |
| Lista de segundo salto anotada por `company-records` | Siga sem ela; registre que não houve consulta de participações |

## Fluxo de decisão

1. Confira a entrada. Tipo diferente de `conexoes`: pare e volte a `investigation-intake`.
2. Liste os nós: o alvo (salto 0) e quem aparece em registro de vínculo com o alvo (salto 1).
3. Para cada vínculo candidato: o tipo está na tabela "Vínculos permitidos" **e** em "Vínculos e nós autorizados"? Se não, não vira aresta; registre a existência e pergunte ao solicitante.
4. A evidência do vínculo traz `atribuído` no campo "Atribuição" (a ponta do alvo, pela regra de `identity-resolution`; esta skill só lê o campo)? Se não, a aresta vai para as lacunas.
5. A evidência está `rejeitada` ou é `possível homônimo`? Não entra.
6. Há data e `EVD`? Sem os dois a aresta não existe.
7. Escreva a aresta no formato da tabela, com período e situação, no limite do que o registro afirma ("consta como sócio", não "controla").
8. Vínculo de um nó de salto 1 com terceiros: não vira nó nem aresta; anote "segundo salto encontrado, não investigado".
9. Deixe a coluna Confiança como `a avaliar` e gere a tabela e o diagrama (recurso `exemplo-grafo.md`).
10. Escreva a leitura do conjunto: o que o grafo mostra e o que não prova.
11. Confira o critério de saída e entregue o grafo a `evidence-assessment`.

## Regras e limites

Valem as proibições (em especial "Um salto", "Opinião política" e "Homônimo") e a regra do CPF de `docs/investigation-case.md`. Próprias desta skill:

- **Nenhuma consulta.** Participações de nó ligado são de `company-records`; se faltam, é lacuna, não motivo para consultar aqui.
- **Coincidência não é vínculo**: sobrenome, nome parecido, endereço residencial, foto, legenda ou comentário.
- **Parentesco** só quando consta de registro oficial ligado ao caso; nunca deduzido.
- **O nó ligado é o que o registro mostra.** Sócio ou parte entra com nome, papel e documento como o registro o exibe (CPF de terceiro nunca completo). Não se exige identificador forte dele e não se tenta ligá-lo a outros registros: isso seria `possível homônimo`.
- **Ir além do primeiro salto**: pare, registre nó, vínculo e motivo, e peça a `investigation-intake` a linha por nó, com finalidade e base legal. Isso vale também quando o alvo é pessoa física; a base legal geral do caso não cobre nó novo.
- **Vínculo encerrado não é vínculo atual.** Aresta `encerrado` registra o período inteiro e não sustenta afirmação no presente. Quando a fonte só mostra a foto do dia, escreva `vigente em <data>`, nunca "atual". Saída deduzida de o registro mais novo não listar a pessoa é inferência: marque como tal.
- **Indício não é veredito.** Rede de empresas do mesmo sócio e sinais de empresa fantasma entram como indício, com a ressalva de `company-records`.
- **Ausência de aresta** significa "não consta nas fontes consultadas", não "não há vínculo".

### Vínculos permitidos

| Vínculo | Registro que o sustenta | O que não prova |
|---|---|---|
| Societário | Quadro societário ou dados abertos de sócios | Controle de fato |
| Administrador ou procurador | Quadro societário; procuração só como documento `local` de origem declarada | Quem decide |
| Partes no mesmo processo | Consulta processual do tribunal | Aliança: podem ser adversárias |
| Endereço cadastral compartilhado entre empresas | Cadastro das duas empresas com o mesmo endereço | Controle comum |
| Contrato público | Diário oficial que cita as duas partes | Que o contrato foi executado |
| Doação eleitoral declarada | Prestação de contas em dados abertos eleitorais; só com a finalidade em "Justificativas registradas" | Relação além da declaração |
| Familiar | Só registro oficial ligado ao caso (parentesco declarado em processo, por exemplo) | — |

### Vereditos

| Condição | Veredito | O que se grava |
|---|---|---|
| Vínculo permitido e autorizado, ponta do alvo atribuída, data e `EVD` | Aresta, confiança `a avaliar` | Linha na tabela de arestas |
| Ponta do alvo não atribuída, ou evidência `não conferida` sem data | Lacuna | "vínculo candidato não sustentado: <motivo>" |
| Tipo fora da tabela ou não autorizado no caso | Recusado | Existência e motivo, sem o conteúdo sensível |
| Vínculo de segundo salto | Não seguido | "segundo salto encontrado, não investigado" e o pedido ao solicitante |
| Evidência de coleta ausente (fonte falhou ou não verificada) | Lacuna | O vínculo que não pôde ser examinado |
| Pedido parcial ("só os sócios") | Só as arestas do tipo pedido | O que foi pedido e os tipos não examinados |

## Procedimento

### Nós

| Tipo de nó | Como entra |
|---|---|
| Alvo (salto 0) | Identificadores confirmados do caso |
| Pessoa ligada (salto 1) | Só o que o vínculo mostra: nome, papel, documento como exibido |
| Empresa ligada (salto 1) | Só com CNPJ; razão social sozinha gera homônimo |
| Endereço cadastral | Só como causa de aresta entre empresas |

### Formato da aresta

| Campo | Conteúdo |
|---|---|
| Origem e Destino | Nó, com o identificador que o registro exibe (alvo: CNPJ, ou CPF com máscara) |
| Tipo | Um da tabela "Vínculos permitidos" |
| Período | Início e fim como o registro informa; `sem data de fim` quando o vínculo aparece vigente na data da consulta |
| Situação | `vigente em <data da consulta>` ou `encerrado em <data>` |
| `EVD` | Evidências que sustentam a aresta |
| Confiança | `a avaliar` ao sair daqui; `evidence-assessment` devolve a nota de 0 a 5 |

A tabela é o registro; o diagrama é só para ler. Linha cheia para vínculo vigente, tracejada para encerrado, e a data da consulta na legenda.

### O que registrar

Tabela de arestas e diagrama; lista de nós com o salto de cada um; vínculos de segundo salto encontrados e não seguidos, com o que foi pedido ao solicitante; vínculos candidatos recusados, com o motivo.

## Critério de saída

- Toda aresta é de tipo permitido e autorizado, tem origem, destino, período, situação e `EVD`, e confiança `a avaliar`.
- Nenhum nó é `possível homônimo`; nenhum vínculo vem de rede social; nada foi consultado por esta skill.
- Segundo salto e vínculos recusados estão anotados; vínculos que as fontes não permitiram examinar estão como lacuna.
- Vigentes e encerrados estão separados, com data de consulta; tabela e diagrama conferem.
- Pedido parcial: as arestas do tipo pedido cumprem as linhas acima, e está escrito o que não foi examinado.

## Próxima skill

| Situação | Skill | Artefato entregue |
|---|---|---|
| Grafo montado | `evidence-assessment`, depois `investigation-report` | Tabela de arestas com confiança `a avaliar`, lista de nós e lacunas |
| Nó que pede levantamento próprio | `investigation-intake` para a linha por nó; então `person-records` ou `company-records` | Nó, vínculo e motivo |
| Atribuição em dúvida | `identity-resolution` | A evidência em questão |
| Achado fora do tipo, dado sensível ou de menor | `investigation-intake` | Só a existência |

## Recursos

- `exemplo-grafo.md`: abra ao montar a tabela e o diagrama; traz um exemplo fictício nos dois formatos.

## Referências

- Modelo do contrato de caso: `docs/investigation-case.md` (revisto em 2026-11-27).
- Estado de cada fonte: `docs/investigation-sources.md` (2026-11-25, classes revistas em 2026-11-27).
