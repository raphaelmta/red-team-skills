---
name: identity-resolution
description: >
  Decida se perfil, processo ou registro achado é do alvo: normalize CPF, CNPJ, e-mail,
  telefone e username, aplique a regra dos dois identificadores e marque possível
  homônimo. Não recoleta; coleta fica nas skills de fonte.
---

# Resolução de identidade

Decide **de quem** é cada achado: normaliza, compara e rotula como `atribuído` ou `possível homônimo`. Mantém, em `cases/<id>/case.md`, a lista de identificadores confirmados, a única que as skills de coleta podem enviar a uma fonte. Não coleta: o que não fecha fica `possível homônimo`.

## Quando usar e quando não usar

| Situação | Vai para |
|---|---|
| Logo depois de `investigation-intake`: normalizar e conferir os identificadores recebidos | Esta skill (primeira passagem) |
| Skill de coleta registrou achados (perfis, processos, registros, vazamentos) e precisa do campo "Atribuição" | Esta skill (passo de atribuição, antes de a coleta sair) |
| Identificador novo apareceu e se quer usá-lo em consulta | Esta skill |
| Abrir caso, definir tipo ou limite de saída | `investigation-intake` |
| Buscar mais registros, perfis ou vazamentos | A skill de coleta do plano do caso |
| Dar nota de confiança a afirmações | `evidence-assessment` |
| Autoria de commit ou conta em incidente de repositório | `oss-forensics` |

## Entrada exigida

| Entrada | Se faltar |
|---|---|
| `<id>` do caso e `cases/<id>/case.md` completo, com a verificação do solicitante registrada | Pare: volte a `investigation-intake` |
| Identificadores recebidos (dois ou mais) | Pare e peça ao solicitante |
| A partir da segunda passagem: achados já no registro de evidência (`EVD-…`), com fonte, captura e o que o registro mostra | Peça à skill de coleta que registre antes |
| A partir da segunda passagem: atributos já confirmados (cidade, empregador, data de nascimento), com a evidência de cada um | Sem eles, só vale a regra com identificador forte |

Na primeira passagem não há achado nem atributo, e não se espera que haja: só as duas primeiras linhas valem.

## Fluxo de decisão

1. Primeira passagem? Normalize cada identificador recebido e marque forte ou fraco (tabelas em "Procedimento").
2. CPF ou CNPJ: confira os dígitos localmente (recurso `conferencia-digitos.md`). CPF ou CNPJ numérico que falha: pare e peça o número correto. CNPJ com letras: não pare (ver "Vereditos").
3. Grave a lista de identificadores confirmados em `case.md`, cada um como "recebido do solicitante". Em `exposicao` pedida pela própria pessoa, só entram como consultáveis os de controle demonstrado; o nome entra com a ressalva "só comparação" e não é enviado a fonte alguma.
4. Primeira passagem termina aqui: entregue o `<id>` à primeira skill de coleta do plano.
5. Passo de atribuição, por achado: normalize o que o achado mostra do mesmo jeito que o caso.
6. Algum identificador forte do caso aparece no achado com valor diferente? `possível homônimo`, com a contradição registrada. Pare neste achado.
7. O achado é a resposta de um serviço de vazamentos consultado por e-mail ou domínio da lista? `atribuído` ao identificador, regra "identificador consultado". Ele diz que o identificador consta no vazamento, nada sobre outra conta ou pessoa.
8. Bate com dois identificadores do caso, ao menos um forte? `atribuído`.
9. Bate com um fraco mais dois atributos independentes já confirmados? `atribuído`.
10. Caso `exposicao` pedido pelo titular e o achado é perfil ou conta? Ofereça a confirmação pelo titular (em "Regras e limites").
11. Senão: `possível homônimo`, com o que faltou registrado.
12. Preencha "Identificadores que bateram" e "Atribuição" na evidência, com a regra aplicada. CPF sempre com máscara.
13. O achado atribuído mostra identificador novo? Aplique "Identificador novo confirmado" antes de qualquer consulta com ele.
14. Rótulo mudou em achado já avaliado? Registre data e motivo e avise `evidence-assessment` para recalcular.

**Estado de verificação (2026-11-27).** O código de conferência de dígitos foi executado localmente em 2026-11-25 (CPF e CNPJ numérico) e em 2026-11-27 (CNPJ com letras, contra um exemplo público); a vigência e a regra oficial do CNPJ com letras seguem `não verificado`. Detalhe em `conferencia-digitos.md`.

## Regras e limites

Valem as seções "Proibições que valem em qualquer tipo de caso e classe de saída" e "Regra do CPF" de `docs/investigation-case.md`. Próprias desta skill:

- **"Bate" é igualdade depois da normalização**, nunca semelhança. Variação de nome ou username serve para achar candidato, nunca para atribuir.
- **"Do caso"** é da lista de identificadores confirmados (inclusive os marcados "só comparação"), não do que o próprio achado declara.
- **Atributo independente já confirmado**: confirmado antes, por evidência atribuída, e os dois não vêm da mesma origem. Atributo que o próprio achado declara não conta.
- **CPF com dígitos mascarados** que batem nos dígitos visíveis conta como atributo, não como identificador forte.
- **Contradição vem antes da atribuição**: valor diferente em identificador forte impede `atribuído`, por mais que outros dois batam. A exceção é a ressalva registrada para aquele identificador (telefone reatribuído com datas que explicam a diferença).
- **Foto não é identificador nem atributo.**
- **Não se recoleta para tirar dúvida.** Resolva com o já coletado.
- **A lista completa fica só em `case.md`.** No registro de evidência e no de consultas o CPF leva máscara.

### Confirmação pelo titular (`exposicao` pedida pela própria pessoa)

O titular é o solicitante verificado e é quem sabe se a conta é dele ou de um impostor. Para perfil ou conta que ficaria `possível homônimo`:

1. Mostre ao titular só a plataforma, o endereço público do perfil e qual identificador dele bateu. Nada mais é coletado sobre o perfil.
2. "É meu": `atribuído`, regra "confirmação do titular", com data e forma da confirmação.
3. "Não é meu" ou "não reconheço": continua `possível homônimo` e segue para o relatório como "conta com identificador igual, não reconhecida pelo titular", para ele decidir o que fazer.
4. Identificador novo exibido por perfil confirmado só é consultado depois de o titular demonstrar controle dele.

Esse caminho não existe nos outros tipos nem quando o solicitante é empresa.

### Nó ligado em `conexoes`

Quem aparece num registro oficial de vínculo (sócio no quadro societário, parte no processo) é o que o registro mostra: nome, papel e documento como exibido. Esta skill atribui o **registro** ao alvo (pelo CNPJ ou CPF do alvo) e não tenta dizer que outra pessoa é o sócio. Ligar o sócio a outros registros por nome e CPF parcial é `possível homônimo`. O resto está em `connection-mapping`.

### Vereditos

| Condição | Veredito | O que se grava |
|---|---|---|
| Dois identificadores, um forte; ou um fraco mais dois atributos confirmados; ou confirmação do titular | `atribuído` | Atribuição e regra na evidência |
| Resposta de serviço de vazamentos sobre e-mail ou domínio da lista | `atribuído` ao identificador | Regra "identificador consultado" |
| Contradição em identificador forte, ou faltou identificador | `possível homônimo` | O que contradisse ou faltou; não sustenta afirmação |
| Achado passa de `atribuído` a `possível homônimo` | Evidência `rejeitada` | Mudança de rótulo com data; `evidence-assessment` recalcula |
| CPF ou CNPJ numérico falha nos dígitos | Parada | Pedido do número correto ao solicitante; nenhuma consulta |
| CNPJ com letras que passa no cálculo, ou cujo formato não dá para conferir | Segue, com lacuna | "CNPJ alfanumérico: conferência não verificada"; o CNPJ entra na lista como recebido |
| Código de conferência indisponível ou com erro | Segue, com lacuna | "dígitos não conferidos: <motivo>"; não use site de validação |
| Pedido parcial ("só normalize", "só este perfil") | Faça só o pedido | O que foi normalizado ou rotulado; o resto fica como está |

## Procedimento

### Identificadores fortes e fracos

| Tipo | Identificadores | Ressalvas que rebaixam, caso a caso |
|---|---|---|
| **Forte** | CPF, CNPJ, e-mail, telefone, domínio | E-mail genérico ou compartilhado (`contato@`) e telefone fixo de empresa não identificam pessoa. Telefone pode ter sido reatribuído: registro antigo só é forte com data coerente. Domínio só é forte com controle demonstrado e quando o alvo é a própria organização; para alvo pessoa é no máximo o atributo "empregador" |
| **Fraco** | Nome, razão social, username | São compartilháveis |

Registre a ressalva quando aplicar.

### Normalização

Guarde a forma original e a normalizada.

| Identificador | Forma normalizada | Conferência |
|---|---|---|
| CPF | 11 dígitos | Dígitos verificadores; sequência de dígitos repetidos é inválida |
| CNPJ | 14 caracteres, maiúsculos, sem ponto, barra e hífen | Dígitos verificadores; com letras, ver "Vereditos" |
| E-mail | Sem espaços, minúsculas | Não aplique regra de provedor (pontos, sufixo com `+`) sem conferir na documentação dele; registre as duas formas |
| Telefone | E.164: `+55`, DDD, número; celular com 9 dígitos | Número sem DDD não é comparável |
| Domínio | Minúsculas, sem esquema e sem caminho | Registre se o controle foi demonstrado; sem isso não se consulta |
| Nome | Minúsculas, sem acento, espaços simples | Variações abaixo |
| Razão social | Como nome, sem o sufixo societário (ltda, s.a., me, eireli) | Só compara junto com o CNPJ |
| Username | Minúsculas, sem `@` inicial | Variações abaixo |

Variações que servem para achar candidatos nos achados já coletados; registre quais usou:

| Nome | Username |
|---|---|
| Com e sem acento, com e sem partículas (da, de, do, e) | Com e sem `.`, `_` e `-` entre partes |
| Nome do meio abreviado; sobrenome de casamento acrescentado ou retirado | Com e sem números ao final |
| Ordem invertida em registros que listam sobrenome primeiro | Iniciais mais sobrenome, nome mais iniciais |

### Que pares cada tipo de fonte permite conferir

| Tipo de fonte | O que costuma mostrar | Pares que permite conferir |
|---|---|---|
| Registro cadastral oficial (CNPJ, quadro societário) | CNPJ, razão social, nome de sócio, CPF mascarado, endereço | CNPJ + razão social; nome + CPF mascarado é fraco + um atributo |
| Consulta processual e diário oficial | Nome das partes; CPF ou CNPJ conforme a fonte | Nome + documento quando exibido; só nome exige dois atributos confirmados |
| Lista oficial de sanções | Nome, CPF ou CNPJ conforme o cadastro, órgão | Documento + nome quando exibido |
| Serviço de verificação de vazamentos | O e-mail ou domínio consultado | Atribui o vazamento ao **identificador**; ao alvo, só se o identificador está na lista confirmada |
| Perfil público | Username, nome exibido, cidade, empregador declarado | Fraco + atributos; e-mail ou telefone só se o perfil os exibe |
| Busca web | Nome, username, contexto | Raramente atinge a regra sozinha |
| Arquivo `local` | O que o arquivo contiver | Conforme o conteúdo; a origem declarada está no caso |

### Identificador novo confirmado

Entra na lista do caso quando o achado que o mostra está `atribuído`, foi normalizado (CPF ou CNPJ com dígitos conferidos) e não está em "o que não coletar". Registre os campos da "Lista de identificadores confirmados" do contrato.

Confirmado ainda não é consultável: só é enviado a uma fonte depois de acrescentado à prévia de envio aprovada. Em `exposicao` pedida pela própria pessoa, só depois de o titular demonstrar controle.

### `possível homônimo`

- Fica no registro de evidência com o rótulo e o que bateu e faltou, para a dúvida não ser reaberta do zero.
- Se a coleta do plano trouxer depois o identificador que faltava, reaplique a regra e registre a mudança.
- No relatório aparece só como lacuna, sem detalhe que identifique o terceiro. A exceção é a conta não reconhecida pelo titular, acima.

Em `exposicao-equipe` não há atribuição a indivíduo: vale a regra de contagem de "`exposicao-equipe`: saída agregada" do contrato, e a evidência leva só a categoria e a contagem.

## Critério de saída

- Primeira passagem: todo identificador normalizado, classificado e, se CPF ou CNPJ, conferido ou com a lacuna registrada; lista gravada em `case.md`.
- Passo de atribuição: todo achado recebido tem "Atribuição" preenchida, com a regra e o que bateu.
- Nenhum `possível homônimo` foi passado adiante como fato; mudanças de rótulo têm data e motivo.
- Pedido parcial: só os itens pedidos estão rotulados, e está escrito o que ficou sem rótulo.

## Próxima skill

| Situação | Skill | Artefato entregue |
|---|---|---|
| Primeira passagem concluída | A primeira skill de coleta do plano (`breach-exposure`, `digital-footprint`, `person-records`, `company-records`) | `<id>` com a lista de identificadores confirmados |
| Achados de uma skill de coleta rotulados | A próxima skill do plano; ao fim da coleta, `evidence-assessment` | Registro de evidência com "Atribuição" |
| Achados de `conexoes` rotulados | `connection-mapping` | O mesmo registro |
| Identificador novo que a finalidade pede consultar | `investigation-intake` para a prévia, depois a skill de coleta | Linha nova na lista |
| Pedido de ampliação surgido dos achados | `investigation-intake` | Existência do achado, sem coleta |

## Recursos

- `conferencia-digitos.md`: abra ao conferir CPF ou CNPJ; traz o código local e o que foi executado.

## Referências

- Modelo do contrato de caso: `docs/investigation-case.md` (revisto em 2026-11-27).
- Recomendação ITU-T E.164 (formato internacional de número de telefone): citada pelo formato, texto não lido nesta revisão.
- Lei nº 13.709/2018 (LGPD): biometria como dado sensível; artigo específico não verificado nesta revisão.
