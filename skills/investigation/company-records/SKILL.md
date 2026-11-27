---
name: company-records
description: >
  Levante cadastro, quadro societário, histórico, sanções e sinais de empresa fantasma
  de empresa com CNPJ confirmado em caso aberto, com fonte e data. Ligações entre várias
  entidades vão para connection-mapping.
---

# Registros de empresa

Responde: **o que os registros públicos afirmam sobre esta empresa, e que indícios há de que ela não opera de fato**. Registro mostra o que foi declarado a um órgão, não o que a empresa faz: a skill devolve fatos com fonte e data e indícios com ressalva, nunca o veredito "empresa fantasma".

## Quando usar e quando não usar

| Situação | Vai para |
|---|---|
| Caso `conexoes` aberto, empresa com CNPJ confirmado: cadastro, sócios, sanções, processos, sinais de que não opera | Esta skill |
| Participações societárias de um nó de primeiro salto (sócio, administrador, sócio pessoa jurídica) | Esta skill; é a única que faz essa consulta |
| Pessoa física como alvo, ou sócio além da participação societária | `person-records`, só com linha em "Vínculos e nós autorizados" |
| Montar o grafo de vínculos | `connection-mapping` |
| Contas, sites e perfis da empresa na internet | `digital-footprint` |
| Dúvida se o CNPJ achado é o da empresa do caso | `identity-resolution` |
| "Fornecedor" no sentido de biblioteca ou dependência de software | `sca-supply-chain` |
| Não há caso aberto | `investigation-intake` |

## Entrada exigida

| Entrada | Se faltar |
|---|---|
| `<id>` do caso e `cases/<id>/case.md` completo, tipo `conexoes` | Pare: volte a `investigation-intake` |
| CNPJ na lista de identificadores confirmados, com razão social | Pare: razão social sozinha gera homônimo e não abre consulta |
| Limite de saída e "o que não coletar" | Pare: campo vazio não autoriza coleta |
| Prévia de envio aprovada que cubra as classes que serão usadas | Pare: volte a `investigation-intake`; não monte a prévia do zero aqui |

## Fluxo de decisão

1. Confira a entrada. Pedido parcial ("só o quadro societário", "só sanções")? Faça só as fontes que o respondem e use a saída reduzida.
2. Antes da primeira consulta do caso a cada fonte, reabra a página ou documentação dela e confira endereço, chave, captcha e termo de uso. Divergência de `docs/investigation-sources.md`: a fonte vira `não verificado` e lacuna.
3. Percorra a tabela "Fontes" da classe mais baixa para a mais alta, parando no limite do caso. Cada fonte responde a uma pergunta diferente; não pule uma porque a anterior "bastou".
4. Por consulta: regra de execução do contrato (identificador na lista, fonte na prévia, entrada aberta antes do resultado).
5. Arquivo `local` do solicitante: confira a origem declarada. Sem origem ou origem ilícita: recuse e não leia.
6. Captcha: o operador resolve; sem ele, lacuna. Fonte fora do ar ou com erro: `falhou: <motivo>`, lacuna, siga.
7. Por item coletado: captura, SHA-256, conferência dos campos transcritos contra a captura e estado (`verificada` ou `não conferida`). Em base completa, a captura é só a linha do alvo; registre também o SHA-256 e a data do arquivo baixado e o filtro usado.
8. CNPJ achado em diário, processo ou lista: aplique a regra de atribuição de `identity-resolution` e preencha "Atribuição" antes de usar.
9. Registre cada sinal de "Sinais de empresa fantasma" que tiver fonte; sinal sem fonte conferida vira lacuna, não se preenche por estimativa.
10. Participações de cada nó de primeiro salto: só se a base completa de sócios estiver conferida; senão, lacuna "participações: sem fonte conferida".
11. Confira o critério de saída e passe o `<id>` adiante.

**Estado de verificação (2026-11-27).** Só o download do CEIS foi executado (2026-11-25); as demais fontes foram conferidas por leitura ou seguem `não verificado`. Estado, endereço e classe de cada uma em `docs/investigation-sources.md`.

## Regras e limites

Valem as proibições, a regra do CPF e a regra de execução de `docs/investigation-case.md`. Próprias desta skill:

- **Só as fontes da tabela.** Site "gratuito de consulta de CNPJ" de terceiros não é fonte; fora da tabela a letra é F.
- **"Não consta" tem data.** Sem sanção no arquivo significa "não consta na lista baixada em <data>", nunca "não tem sanção".
- **Sinal é indício.** Nenhum sinal sozinho sustenta "empresa de fachada", e a ausência de todos não prova que a empresa opera.
- **Um salto.** Sobre sócio ou administrador registra-se só o que o registro do vínculo mostra e, havendo fonte, as participações. Nada de `person-records` nem `digital-footprint` sobre ele.
- **CPF de sócio.** Trate como mascarado. Ligar um sócio a outras empresas por nome e dígitos parciais é `possível homônimo`: a contagem fica "não atribuída" e não sustenta o sinal.
- **A chave da API do Portal da Transparência** é pedida pelo operador; sem chave, use o download em massa.

### Vereditos

| Condição | Veredito | O que se grava |
|---|---|---|
| Item coletado, captura conferida, CNPJ e razão social do alvo no registro (regra de atribuição de `identity-resolution`) | Evidência `verificada`, `atribuído` | Entrada `EVD` completa |
| Item transcrito sem captura | Evidência `não conferida` | Entrada `EVD` com o motivo |
| Registro com razão social igual e CNPJ diferente, ou sem CNPJ | `possível homônimo` | Entrada `EVD` com o que faltou |
| Fonte com captcha não resolvido, fora do ar, com erro, acima do limite ou `não verificado` | Lacuna | Registro de consultas com `falhou: <motivo>` ou "não consultada: <motivo>" |
| Sinal que depende de fonte sem conferência | Lacuna | "sinal <nome>: sem fonte conferida" |
| Pedido parcial | Só as fontes pedidas | O que foi pedido, o que foi feito e o que ficou de fora |
| Dado sensível ou achado fora do tipo | Parada desse item | Só a existência; pergunta ao solicitante |

## Procedimento

### Fontes

| Fonte | Classe | O que dá | Prova | Não prova |
|---|---|---|---|---|
| Arquivos do solicitante (contrato social, alterações, contratos) | `local` | O que a empresa apresentou | Que o documento foi apresentado | É declaração dela, não registro |
| Download em massa do CEIS e do CNEP, filtrado localmente pelo CNPJ | `base-completa` | Sanções administrativas registradas | Que a sanção foi registrada, com órgão e datas | Que a lista está completa; que a sanção segue em vigor; sanção de outro CNPJ do grupo |
| Dados abertos do CNPJ (empresas, estabelecimentos, sócios), filtrados localmente | `base-completa` | Cadastro, sócios, outras empresas de cada sócio | O mesmo que o cadastro | **Não verificado**: o operador confirma onde baixar e o layout antes de usar; até lá é lacuna |
| Consulta de CNPJ da Receita | `consulta-oficial` | Cadastro, situação, atividade, capital, quadro de sócios e administradores | Que o CNPJ existe; situação, atividade e capital **declarados**; quem consta no quadro na data | Que a empresa opera, tem funcionários ou fatura; quem manda de fato |
| Consulta pública de processos do tribunal, por CNPJ da parte | `consulta-oficial` | Existência e andamento de processo | Que o processo existe e a fase | Culpa ou mérito; segredo de justiça não aparece |
| Indexador de diários municipais, por CNPJ ou razão social | `busca-web` | Atos de município que citam a empresa | Que o ato foi publicado na data | Que o contrato foi executado |
| Site e presença pública da empresa | `busca-web` | Contexto | Nada sobre existência | — |

O arquivo do CEIS só existe para a data publicada na página de download; outra data na URL devolve 403. A API de metadados processuais do CNJ não é usada aqui.

### Histórico e datas

A base e a consulta mostram a foto do dia:

- registre a data de consulta de cada dado e trate-a como a data até a qual ele vale;
- quem era sócio numa data passada só se afirma com fotos de datas diferentes ou com a data de entrada que a fonte trouxer; sem isso a afirmação é "consta em <data>";
- mudança de endereço, atividade ou sócios perto de uma data relevante é fato a registrar com as duas datas, sem interpretar;
- junta comercial e alterações contratuais não têm fonte conferida: peça os documentos ao solicitante como `local`.

### Sinais de empresa fantasma

Cada sinal é uma evidência própria, com fonte e ressalva.

| Sinal | Fonte que o sustenta | Ressalva |
|---|---|---|
| Endereço compartilhado por muitas empresas, ou residencial incompatível com a atividade | Endereço no cadastro; contagem na base completa de estabelecimentos (não verificada) | Contabilidade, coworking e endereço virtual são legítimos |
| Capital social incoerente com os contratos | Capital no cadastro; valor em documento do solicitante ou diário | Capital é declarado; empresa pequena subcontrata |
| Sócios com dezenas de empresas | Base completa de sócios (não verificada; sem ela o sinal é lacuna) | Investidor, holding e contador têm muitas empresas legítimas |
| Abertura recente antes de contrato grande | Data de abertura no cadastro; data do contrato | Empresa nova de grupo antigo |
| Ausência de site, telefone ou presença pública coerente com o porte | Cadastro; `busca-web` se o limite permitir. Número de funcionários não tem fonte conferida | Ausência de resultado não prova ausência |
| Atividade cadastrada distinta da exercida | Atividades no cadastro contra a descrição nos contratos | Atividade cadastrada costuma ser ampla |

### Participações dos nós de primeiro salto

Com a base de sócios conferida: para cada sócio, administrador e sócio pessoa jurídica, filtre localmente as participações (exceção da regra de execução do contrato). Registre só empresa, CNPJ, situação e data de entrada. As empresas devolvidas são segundo salto: contam para o sinal agregado e ficam anotadas "segundo salto encontrado, não investigado".

Sem a base conferida, não há o que consultar. Quando o alvo é pessoa, `investigation-intake` já pediu ao solicitante os CNPJs das empresas dela; quando o alvo é empresa, registre só a lacuna.

## Critério de saída

- Cada fonte da tabela foi consultada, dispensada pelo limite ou pelo pedido, ou registrada como lacuna com o motivo.
- Cadastro, quadro societário, sanções e processos têm evidência com data, hash e estado, **ou lacuna registrada**.
- Cada sinal tem fonte e ressalva, ou "sem fonte conferida".
- Participações: consultadas em um salto, ou lacuna registrada. Nenhuma consulta sobre a pessoa do sócio.
- Todo achado tem "Atribuição" preenchida.
- Pedido parcial: as fontes pedidas cumprem as linhas acima, e está escrito o que não foi levantado.

## Próxima skill

| Situação | Skill | Artefato entregue |
|---|---|---|
| CNPJ achado a atribuir, ou identificador novo | `identity-resolution` | Entradas `EVD` sem "Atribuição" |
| Coleta de `conexoes` concluída | `connection-mapping` | `<id>` com evidências atribuídas e a lista de segundo salto |
| Pedido parcial, sem grafo | `evidence-assessment` | Registro de evidência e de consultas |
| Sócio que precisa de registros próprios | `investigation-intake` para a linha por nó; depois `person-records` | O nó, o vínculo e o motivo |
| Achado fora do tipo ou dado sensível | `investigation-intake` | Só a existência |

## Referências

- Modelo do contrato de caso: `docs/investigation-case.md` (revisto em 2026-11-27).
- Conferência das fontes, com endereço, classe, estado e letra: `docs/investigation-sources.md` (2026-11-25, classes revistas em 2026-11-27).
- Consulta de CNPJ, serviço da Receita Federal, `https://www.gov.br/pt-br/servicos/consultar-cadastro-nacional-de-pessoas-juridicas` (2026-11-25; página lida, consulta não feita).
- Portal da Transparência, download do CEIS e do CNEP, `https://portaldatransparencia.gov.br/download-de-dados/ceis` (2026-11-25; CEIS baixado e filtrado por CNPJ de companhia aberta); API em `https://api.portaldatransparencia.gov.br/v3/api-docs` (2026-11-25).
- Querido Diário, documentação da API pública, `https://docs.queridodiario.ok.org.br/en/latest/using/public-api.html` (2026-11-25; lida, API não chamada).
