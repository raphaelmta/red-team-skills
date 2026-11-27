# Exemplos resolvidos de confiança por afirmação

Abra quando a nota de uma afirmação não for óbvia. Pessoas, empresas e casos fictícios. Salvo indicação, todo item é `verificada`: fica com credibilidade 2 enquanto está sozinho e passa a 1 quando outra origem independente `verificada` afirma o mesmo fato.

## 1. Registro oficial único vale 4

Caso `conexoes` sobre a Exemplo Logística Fictícia Ltda. EVD-003 é o quadro societário no cadastro da Receita, `verificada`, código A2.

| Afirmação | Origens | Confiança | Regra |
|---|---|---|---|
| Fulano de Tal Fictício consta como sócio-administrador da Exemplo Logística Fictícia Ltda. | 1 (EVD-003, A2) | 4 | Origem primária `verificada`, só para o que o registro afirma |
| Fulano de Tal Fictício controla a Exemplo Logística Fictícia Ltda. | Nenhuma: o quadro societário não afirma controle | 0 | A frase sai ou é reescrita como a anterior |

Se EVD-003 estivesse `não conferida` (transcrita sem captura), seria A3 e a primeira afirmação ficaria em 2.

## 2. Três sites, uma origem

EVD-007, EVD-008 e EVD-009 são matérias em três sites (imprensa, C) dizendo que Fulano foi afastado da diretoria, com o mesmo texto e citando o mesmo comunicado da empresa, que não foi capturado. As três formam `ORG-01`; as cópias são C2.

| Afirmação | Origens | Confiança | Regra |
|---|---|---|---|
| Fulano de Tal Fictício foi afastado da diretoria (segundo comunicado divulgado pela imprensa) | 1 (`ORG-01`, C2) | 2 | Uma origem não fraca, que não é primária |

- Entra EVD-010, matéria de outro veículo com apuração própria: as duas origens se confirmam (C1 e C1), nenhuma é forte porque são C, confiança 3.
- Entra EVD-011, a alteração contratual no órgão de registro (A2): "Fulano deixou de constar como administrador" vale 4 pela origem primária; "foi afastado" continua sendo o que a imprensa diz.

## 3. Uma origem forte e uma não forte: 3

Afirmação "a Exemplo Logística Fictícia Ltda. tem contrato com o município", citando EVD-013, extrato num portal oficial que republica o contrato (B, forte), e EVD-014, matéria com apuração própria (C), independentes. Uma confirma a outra: B1 e C1.

- Duas origens, menos de duas fortes: confiança 3.
- EVD-013 é portal que republica, não o órgão que origina: é B e não é origem primária. Só valeria 4 com o ato do próprio órgão contratante.

## 4. Vazamento: o que o serviço lista

Caso `exposicao` pedido pela própria pessoa. EVD-020 é a resposta do serviço de verificação de vazamentos para o e-mail do titular, `verificada`, C2.

| Afirmação | Origens | Confiança | Regra |
|---|---|---|---|
| O serviço lista o e-mail do titular no vazamento "Exemplo Loja 2021", com os tipos de dado e-mail e senha | 1 (EVD-020, C2) | 4 | Origem primária: o serviço é quem produz o fato "lista" |
| A senha do titular na Exemplo Loja está em uso por terceiros | Nenhuma | 0 | Não se testa credencial; a frase sai |
| A Exemplo Loja sofreu invasão em 2021 | 1 (EVD-020, C2) | 2 | O serviço não é origem primária do incidente; uma origem não fraca |

## 5. Recálculo ao rejeitar

Caso `pre-contratacao` de Beltrana Exemplo da Silva. Afirmação: "Beltrana trabalhou na Empresa Modelo Fictícia S.A. em 2024".

| Momento | Evidências válidas | Origens | Confiança |
|---|---|---|---|
| Inicial | EVD-005 matéria que a entrevista como funcionária (C1); EVD-006 perfil profissional público atribuído (D1); EVD-012 página de equipe no site da empresa (D1) | 3 independentes, nenhuma forte, uma não fraca | 3 |
| O perfil de EVD-006 é de homônimo: `rejeitada` | EVD-005, EVD-012 (seguem C1 e D1: ainda se confirmam) | 2 independentes, uma não fraca | 3 |
| EVD-005 cita a página da empresa como fonte: mesma origem que EVD-012 | `ORG-02` = EVD-005 + EVD-012; a página é a origem capturada e, sem confirmação independente, cai para D2 | 1 | 1 (uma origem fraca) |

Cada linha fica registrada; o relatório leva a confiança da última. Sem EVD-005, as outras duas seriam origens independentes, todas fracas, e ficariam em 2.
