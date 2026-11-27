---
name: breach-exposure
description: >
  Verifique em quais vazamentos um e-mail ou domínio verificado aparece: nome, data e
  tipos de dado, nunca o conteúdo. Pedido de testar senha vazada ou de baixar a base cai
  aqui e é recusado. Perfis públicos ficam em digital-footprint.
---

# Exposição em vazamentos

Responde: o identificador verificado do caso aparece em algum vazamento conhecido, quando, e que tipos de dado saíram. A resposta é metadado do vazamento; nunca o conteúdo, nunca senha ou hash, nunca um teste de credencial.

## Quando usar e quando não usar

| Situação | Vai para |
|---|---|
| Caso `exposicao` ou `exposicao-equipe` aberto, e-mail com controle demonstrado ou domínio verificado | Esta skill |
| Achar contas e perfis públicos a partir do identificador | `digital-footprint` |
| Registros oficiais de pessoa ou de empresa | `person-records`, `company-records` |
| Pedido para testar se a senha vazada ainda funciona | Recuse; ofereça as recomendações por tipo de dado |
| Pedido para obter a base, o paste ou o conteúdo do vazamento | Recuse; a skill só entrega metadado |
| Caso `pre-contratacao` ou `conexoes` | Fora do plano: registre a necessidade e pergunte ao solicitante; só com contrato revisado em `investigation-intake` |
| Não há caso aberto | `investigation-intake` |

## Entrada exigida

| Entrada | Se faltar |
|---|---|
| `<id>` do caso e `cases/<id>/case.md` completo | Pare: volte a `investigation-intake` |
| E-mail ou domínio na lista de identificadores confirmados, com controle ou verificação demonstrados | Rode `identity-resolution`; sem controle demonstrado não há consulta. Caso só com telefone ou username: nada a consultar aqui; registre a lacuna e siga o plano |
| Limite de saída `agregador` e prévia de envio aprovada com o serviço | Pare: volte a `investigation-intake` |
| Chave do serviço, fornecida pelo operador | Lacuna "fonte não consultada: chave ausente"; o catálogo público não diz se o alvo aparece, então não conclua nada |
| Com lista nominal ou `exposicao-equipe`: aviso aos funcionários registrado | Pare: volte a `investigation-intake` |

## Fluxo de decisão

1. Confira a entrada e identifique o solicitante: a própria pessoa, empresa com lista nominal, ou empresa em `exposicao-equipe`. A tabela "O que se consulta" define o que pode sair.
2. Antes da primeira consulta do caso, reabra a documentação do serviço (recurso `hibp-api.md`) e confira endpoint, cabeçalhos, nomes de campo e o código de "não encontrado". Divergência: o item vira `não verificado` e lacuna.
3. Abra a entrada no registro de consultas e só então consulte. O identificador sai para um serviço privado.
4. Resposta de erro, limite de taxa ou código não reconhecido: `falhou: <motivo>`; não é "não consta". Respeite o intervalo pedido pelo serviço, sem laço.
5. "Não encontrado" confirmado: registre "não consta no serviço em <data>", nunca "nunca vazou".
6. Para cada vazamento devolvido: é sensível? Fora de pedido do titular, vira contagem e o nome não é gravado.
7. `exposicao-equipe`: reduza a resposta por domínio à quantidade de endereços distintos antes de gravar; nenhum endereço fica no registro.
8. Lista nominal: grave só endereço corporativo, nome de vazamento não sensível e tipos de dado.
9. Grave uma evidência por vazamento (ou por categoria), com captura só de metadado, SHA-256 e estado.
10. Aplique a atribuição de `identity-resolution`: o vazamento é do **identificador**; do alvo, só porque o identificador está na lista confirmada.
11. Leia os sinais pela tabela de gravidade e anexe a recomendação por tipo de dado.
12. Confira o critério de saída e passe o `<id>` adiante.

**Estado de verificação (2026-11-27).** Uma chamada com a chave e a conta de teste documentadas foi executada em 2026-11-25; busca por domínio, registros de infostealer, nomes de campo além de `Name` e o código de "não encontrado" não foram exercitados. Detalhe em `hibp-api.md`.

## Regras e limites

Valem as proibições, a regra do CPF e a seção "`exposicao-equipe`: saída agregada" de `docs/investigation-case.md`. Próprias desta skill:

- **Paste não se abre.** O serviço oferece busca de pastes, que devolve o endereço do conteúdo vazado: esse endpoint não é chamado.
- **Senha não vai ao serviço.** A verificação de senha por prefixo de hash está fora do plano.
- **Infostealer por domínio**: só existência e contagem. A lista de sites em que cada endereço entrou nunca é gravada nem relatada.
- **Resposta com mais que metadado**: não grave, sinalize.
- **A chave e a conta de teste** documentadas pelo serviço servem só para conferir a ferramenta.

### O que se consulta, por solicitante

| Solicitante | Pode consultar | Não pode | O que sai |
|---|---|---|---|
| A própria pessoa | E-mail cujo controle foi demonstrado | Identificador de terceiro, mesmo parente ou colega; telefone e username (busca não verificada) | Vazamentos do e-mail, inclusive os sensíveis |
| Empresa, lista nominal | Domínio verificado no serviço e endereços dele | Domínio não verificado; e-mail pessoal de funcionário | Lista ao responsável indicado; vazamento sensível só como contagem |
| Empresa, `exposicao-equipe` | Domínio verificado | Identificador pessoal da equipe | Categoria `credenciais expostas`: endereços distintos, sem lista |

A lista nominal não se cruza com um caso `exposicao-equipe` do mesmo domínio.

### Vereditos

| Condição | Veredito | O que se grava |
|---|---|---|
| Serviço lista o identificador no vazamento, captura conferida | Evidência `verificada`, `atribuído` ao identificador | `EVD` com nome, data, tipos de dado; letra C |
| "Não encontrado" confirmado | Sem achado | Consulta com zero resultado e a data |
| Erro, limite de taxa, código não reconhecido, domínio recusado | Lacuna | `falhou: <motivo>` |
| Chave ausente, limite abaixo de `agregador`, campo ou endpoint `não verificado` | Lacuna | "não consultada: <motivo>" |
| Vazamento sensível fora de pedido do titular | Contagem | "N contas em vazamentos sensíveis", sem nome |
| Pedido de teste de credencial, de base ou de paste | Recusa | O pedido e a recusa |
| Pedido parcial ("só este e-mail") | Só o identificador pedido | O que foi consultado e o que ficou de fora |

## Procedimento

### O que registrar por vazamento

Identificador estável do vazamento, título, data do incidente (trate como aproximada), data em que o serviço o incluiu, tipos de dado e os marcadores do serviço (verificado, sensível, lista de spam, infostealer). Nunca o valor do dado. No relatório o identificador consultado sai mascarado.

### Gravidade e leitura

| Sinal | Leitura |
|---|---|
| Vazamento antigo cujo dado inclui senha | Senha pode ter sido reaproveitada; peça troca onde houve reúso |
| Vazamento antigo, só e-mail e nome | Risco de phishing; sem ação sobre credencial |
| Lista de spam | Só confirma que o e-mail circulou; gravidade baixa |
| Registro de infostealer | Sinal mais grave: indica máquina comprometida, não só serviço |
| Vazamento marcado como não verificado pelo serviço | Registre como tal; credibilidade menor |
| Mesma base reaparecendo com datas diferentes | Reaproveitamento: conte como uma origem e não reporte como incidente novo |

### Recomendações por tipo de dado exposto

| Dado | Recomendação |
|---|---|
| Senha | Trocar onde foi usada e onde houve reúso; gerenciador de senhas; segundo fator |
| E-mail e nome | Atenção a phishing direcionado |
| Telefone | Atenção a golpes por SMS e ligação; proteção contra troca de chip |
| Documento de identidade | Orientar sobre alerta de uso indevido; não reproduzir o número |
| Dado financeiro | Contatar a instituição |
| Infostealer | Isolar e tratar a máquina, trocar todas as credenciais salvas nela, encerrar sessões |

## Critério de saída

- Cada identificador consultado tinha controle ou verificação demonstrados e consulta registrada antes do resultado.
- Cada vazamento tem nome, data e tipos de dado, sem conteúdo, **ou a lacuna está registrada** (chave ausente, falha, campo não verificado).
- Vazamento sensível e `exposicao-equipe` estão reduzidos a contagem; nenhuma lista de endereços foi gravada fora da lista nominal.
- Infostealer, se houver e se o marcador foi conferido, está destacado.
- Recomendação por tipo de dado entregue; nenhum pedido de teste, base ou paste atendido.
- Pedido parcial: o identificador pedido cumpre as linhas acima, e está escrito o que não foi consultado.

## Próxima skill

| Situação | Skill | Artefato entregue |
|---|---|---|
| Vazamento a atribuir ao identificador | `identity-resolution` | Entradas `EVD` sem "Atribuição" |
| `exposicao` pedida pela própria pessoa | `digital-footprint` | `<id>` com os vazamentos registrados |
| `exposicao` corporativa e `exposicao-equipe` | `evidence-assessment` (sem passar por `digital-footprint`; o plano é o de `investigation-intake`) | Registro de consultas e de evidência; em `exposicao-equipe`, a contagem de `credenciais expostas` |

## Recursos

- `hibp-api.md`: abra antes da primeira consulta do caso e ao montar a chamada; traz endpoints, cabeçalhos, campos e o que foi conferido.

## Referências

- Have I Been Pwned, API v3, `https://haveibeenpwned.com/API/v3` (consultado em 2026-11-25).
- Modelo do contrato de caso: `docs/investigation-case.md` (revisto em 2026-11-27).
- Conferência das fontes: `docs/investigation-sources.md`.
