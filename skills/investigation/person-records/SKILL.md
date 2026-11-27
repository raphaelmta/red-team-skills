---
name: person-records
description: >
  Colete registros públicos de pessoa já confirmada: processos, diários oficiais,
  sanções, sociedades, candidaturas. Só fontes dentro do limite de saída do caso. Contas
  e perfis online ficam em digital-footprint.
---

# Registros públicos de pessoa

Coleta o que órgãos públicos registram sobre uma pessoa física **já confirmada** pelo caso. A pergunta de cada consulta vem da finalidade do contrato: o que o tipo de caso não permite não se coleta. Registro público só vale como fato sobre o alvo depois da atribuição.

## Quando usar e quando não usar

| Situação | Vai para |
|---|---|
| Caso `pre-contratacao` ou `conexoes` (alvo pessoa) aberto, CPF confirmado: processos, sanções, diários, sociedades | Esta skill |
| Caso `exposicao` ou `exposicao-equipe` | Não roda: o assunto é vazamento e pegada digital (`breach-exposure`, `digital-footprint`) |
| Identificadores ainda não conferidos, ou dúvida se o registro é do alvo | `identity-resolution` |
| Contas, perfis, e-mail e telefone na internet | `digital-footprint` |
| Dados cadastrais de empresa do alvo | `company-records` |
| Terceiro ligado ao alvo (sócio, parte no processo) | Não recebe esta skill sem linha em "Vínculos e nós autorizados" |
| Empregado, ex-empregado ou candidato sem consentimento | Recusa de `investigation-intake` |

## Entrada exigida

| Entrada | Se faltar |
|---|---|
| `<id>` do caso e `cases/<id>/case.md` completo | Pare: volte a `investigation-intake` |
| CPF do alvo na lista de identificadores confirmados | Pare: nome sozinho gera homônimo |
| Tipo, finalidade e, em `pre-contratacao`, consentimento do candidato e função da vaga | Pare: sem eles a tabela de permissões não se aplica |
| Limite de saída, "o que não coletar" e "Justificativas registradas" | Pare: campo vazio não autoriza coleta |
| Prévia de envio aprovada | Pare: volte a `investigation-intake` |

## Fluxo de decisão

1. Confira a entrada e o tipo. `exposicao` e `exposicao-equipe`: pare, esta skill não está no plano.
2. Marque, na tabela "O que cada tipo permite", os tipos de registro que este caso pode coletar. O resto não se consulta, mesmo com fonte disponível.
3. Pedido parcial ("só processos")? Reduza a lista ao pedido, dentro do permitido.
4. Antes da primeira consulta do caso a cada fonte, reabra a página ou documentação dela e confira endereço, chave, captcha e termo de uso. Divergência de `docs/investigation-sources.md`: a fonte vira lacuna.
5. Consulte da classe mais baixa para a mais alta, sem passar do limite. Por consulta, regra de execução do contrato.
6. Processo: busque pelo documento da parte. Busca por nome só quando o tribunal não oferece busca por documento, e o resultado nasce `possível homônimo`.
7. Captcha: o operador resolve e você registra "captcha resolvido pelo operador"; sem ele, lacuna. Fonte com login, fora do ar ou com erro: lacuna.
8. Segredo de justiça, dado sensível ou de menor: não colete; registre a existência e pergunte ao solicitante.
9. Por item: captura com terceiros cobertos, SHA-256 da versão coberta, conferência dos campos e estado (`verificada` ou `não conferida`). Em base completa, a captura é só a linha do alvo; registre também o SHA-256 e a data do arquivo baixado e o filtro usado.
10. Por achado: aplique a regra de atribuição de `identity-resolution` e preencha "Atribuição". Não repita a consulta para tirar dúvida.
11. Confira o critério de saída e passe o `<id>` adiante.

**Estado de verificação (2026-11-27).** Só o download do CEIS foi executado (2026-11-25); as demais fontes foram conferidas por leitura ou seguem `não verificado`. Estado, endereço e classe de cada uma em `docs/investigation-sources.md`.

## Regras e limites

Valem as proibições, a regra do CPF e a regra de execução de `docs/investigation-case.md`. Próprias desta skill:

### O que cada tipo permite

| Tipo de caso | Permitido | Não permitido |
|---|---|---|
| `pre-contratacao` | Só o que tem relação com a função, com consentimento registrado: sanções e sociedades se o cargo envolve contratos ou verba pública; processos ligados à função | Candidatura, doação e lista de pessoa exposta politicamente; antecedentes criminais e restrição de crédito sem a justificativa do cargo escrita no caso |
| `conexoes`, alvo pessoa | Processos como parte, sanções, participação societária. Candidatura, doação declarada e pessoa exposta politicamente **só** com a finalidade registrada em "Justificativas registradas" | Vínculo familiar deduzido; outras partes do processo, salvo se "Vínculos e nós autorizados" incluir "partes no mesmo processo" |
| `exposicao`, `exposicao-equipe` | Nada | Qualquer registro público |

- **Antecedentes e crédito.** Sem a justificativa do cargo no caso, não se coletam. Antecedentes só como certidão entregue pelo candidato (`local`). Restrição de crédito não tem fonte permitida. A skill não dá parecer jurídico.
- **Só as fontes da tabela.** Painel de consulta de CPF e "site de consulta" de terceiros são proibidos pelo contrato.
- **A API de metadados processuais do CNJ fica fora** para pessoa física: o termo de uso veda coletar dados pessoais de terceiros por ela. Use a consulta pública do tribunal.
- **Do processo registra-se** tribunal, número, classe, data, polo do alvo e fase. Em `conexoes` com "partes no mesmo processo" autorizado, a outra parte entra só como nome e número do processo.
- **Candidatura e doação**, quando autorizadas: o fato declarado (campanha, data, valor, quem declarou). Fotos, redes sociais e bens declarados do conjunto eleitoral não se usam.
- **"Não consta" tem escopo**: registre fonte, data e o que foi consultado; não é "limpo".

### Vereditos

| Condição | Veredito | O que se grava |
|---|---|---|
| Registro mostra o CPF completo do alvo e o nome, ou cumpre outra linha da regra de atribuição de `identity-resolution`; captura conferida | Evidência `verificada`, `atribuído` | Entrada `EVD` completa |
| Registro só com nome, ou CPF mascarado sem segundo atributo | `possível homônimo` | Entrada `EVD` com o que faltou; não sustenta afirmação |
| Item transcrito sem captura | Evidência `não conferida` | Entrada `EVD` com o motivo |
| Tipo de registro não permitido para o caso | Não consultado por decisão | Linha em "deliberadamente não coletado" |
| Fonte com captcha não resolvido, login, erro, acima do limite ou `não verificado` | Lacuna | Registro de consultas com `falhou: <motivo>` ou "não consultada: <motivo>" |
| Segredo de justiça, dado sensível ou de menor | Parada desse item | Só a existência |
| Pedido parcial | Só os registros pedidos e permitidos | O que foi pedido e o que ficou de fora |

## Procedimento

### Fontes por tipo de registro

| Tipo de registro | Fonte | Classe | Observação |
|---|---|---|---|
| Processos | Consulta pública do tribunal | `consulta-oficial` | Conferido só o formulário; captcha varia por tribunal |
| Sanções | Download em massa do CEIS e do CNEP, filtrado localmente | `base-completa` | CEIS executado. Se o CPF da coluna vier mascarado, o resultado é `possível homônimo`. O arquivo só existe para a data publicada na página de download |
| Diários oficiais municipais | Indexador de diários, busca por nome | `busca-web` | Exige limite `busca-web`. Nome gera homônimo; busca por CPF não verificada |
| Participação societária | Dados abertos do CNPJ, filtrados localmente | `base-completa` | **Não verificado**: lacuna "participações: sem fonte conferida"; os CNPJs vêm do solicitante, como `investigation-intake` registrou |
| Candidaturas e doações declaradas | Dados abertos do TSE | `base-completa` | Só com finalidade registrada. Páginas conferidas, nenhum arquivo baixado |
| Pessoa exposta politicamente | Download em massa do cadastro | `base-completa` | Só com finalidade registrada. Colunas e máscara de CPF não verificadas |
| Antecedentes criminais | Certidão entregue pelo candidato | `local` | Só com justificativa do cargo |

Sem fonte conferida e fora da skill até conferência: situação cadastral do CPF na Receita (o solicitante pode entregar o comprovante como `local`), inabilitados do TCU e Diário Oficial da União.

## Critério de saída

- Cada tipo de registro permitido foi consultado, dispensado pelo pedido, ou registrado como lacuna com o motivo.
- Todo achado tem "Atribuição" e estado preenchidos.
- Nenhum dado de segredo de justiça, sensível, de menor ou de terceiro nos autos foi gravado; capturas têm os terceiros cobertos.
- Antecedentes, crédito, candidatura e doação só aparecem com a justificativa no caso.
- O registro de consultas inclui as sem resultado e as que falharam.
- Pedido parcial: os registros pedidos cumprem as linhas acima, e está escrito o que não foi levantado.

## Próxima skill

| Situação | Skill | Artefato entregue |
|---|---|---|
| Achado a atribuir, ou identificador novo | `identity-resolution` | Entradas `EVD` sem "Atribuição" |
| `conexoes`: empresas atribuídas ao alvo | `company-records`, depois `connection-mapping` | `<id>` com os CNPJs confirmados |
| `conexoes`: coleta concluída | `connection-mapping` | `<id>` com evidências atribuídas |
| `pre-contratacao` com limite `busca-web` | `digital-footprint` | O mesmo `<id>` |
| Coleta concluída, sem grafo | `evidence-assessment` | Registro de evidência e de consultas |
| Pedido de ampliação ou achado fora do tipo | `investigation-intake` | Só a existência |

## Referências

- Modelo do contrato de caso: `docs/investigation-case.md` (revisto em 2026-11-27).
- Conferência das fontes, com endereço, classe, estado e letra: `docs/investigation-sources.md` (2026-11-25, classes revistas em 2026-11-27).
- DataJud, API pública do CNJ, `https://datajud-wiki.cnj.jus.br/api-publica/` (2026-11-25; termo de uso V1.2 lido, cláusula 3.11).
- Consulta pública de processos, exemplos `https://esaj.tjsp.jus.br/cpopg/open.do` e `https://pje-consulta-publica.tjmg.jus.br/` (2026-11-25; páginas iniciais).
- Portal da Transparência, download do CEIS, `https://portaldatransparencia.gov.br/download-de-dados/ceis` (2026-11-25; executado).
- TSE, dados abertos, `https://dadosabertos.tse.jus.br/dataset/candidatos-2022` (2026-11-25; páginas lidas).
- Entendimento da Justiça do Trabalho sobre antecedentes e crédito na contratação: texto da decisão não lido; o solicitante valida com o jurídico dele.
