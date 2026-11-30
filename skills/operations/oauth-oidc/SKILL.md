---
name: oauth-oidc
description: >
  Teste fluxos OAuth 2.0 e OIDC em escopo: redirect_uri, state, PKCE, troca de código, escopos, mistura de IdP e SSO. Assinatura e claims de token ficam em jwt-pentest; papéis e IDOR, em web-api-authorization.
---

# OAuth 2.0 e OIDC

Testa se o fluxo de autorização delegada e de login único valida de fato o destino do código, a ligação entre pedido e resposta e o que o token concede. Usa duas contas de teste, atacante e vítima, e termina com uma prova mínima por falha.

## Quando usar e quando não usar

**Use** quando o artefato central é o fluxo: pedido com `response_type` e `redirect_uri`, descoberta em `/.well-known/openid-configuration`, callback com `code` e `state`, ou um login por provedor externo (SSO).

| Situação | Vai para |
|---|---|
| O token já está em mãos e a pergunta é assinatura, `alg`, `kid`, `jku` ou claims | `jwt-pentest` |
| O token é válido e a pergunta é se a conta acessa objeto, papel ou tenant alheio | `web-api-authorization` |
| Pedido cita fluxo e IDOR juntos | Aqui primeiro, se o código ou token obtido ainda não é de conta de teste alheia; `web-api-authorization` depois, com o token na mão |
| O `redirect_uri` ou outro parâmetro vira injeção, XSS ou SSRF no próprio alvo | `web-exploitation` |
| App mobile com esquema de URL ou App Link ainda sem pedido capturado | `mobile-android` ou `mobile-ios`; volte com os pedidos |
| Escopo, contas ou provedor indefinidos | `engagement-recon` |

## Entrada exigida

| Entrada | Se faltar |
|---|---|
| `engagements/<id>/contract.md` com a aplicação, o provedor de identidade (IdP) como ativo ou terceiro nomeado, "Técnicas permitidas" cobrindo teste de autenticação e "Limite de taxa" | Pare: volte a `engagement-recon` |
| Duas contas de teste designadas, atacante e vítima, no IdP e no cliente | Peça as contas. Conta de usuário real não entra, nem como vítima |
| Endpoint de autorização e de token (descoberta ou captura do fluxo legítimo) | Capture o fluxo legítimo da conta atacante antes de variar qualquer parâmetro |
| Para `redirect_uri` apontando para fora do cliente: listener aprovado em "Provas OOB e cloud" | Teste só a aceitação ou rejeição do valor pelo IdP, sem completar o consentimento; `inconclusiva` para a entrega |
| Para registro dinâmico de cliente, consentimento, conta criada no IdP ou vínculo de conta no cliente: "Persistência e modificações" respondido | Não registre, não conceda, não crie conta; registre a lacuna |
| IdP que pertence a terceiro (SaaS de identidade) | Teste só o lado do cliente e o uso do IdP como o contrato permite; o IdP em si é terceiro e fica fora |

## Fluxo de decisão

1. **Capturar o fluxo legítimo** com a conta atacante: pedido de autorização, redirecionamento de volta, troca do código, uso do token. Guarde cada pedido e resposta; é o controle positivo. Recurso: [fluxos-e-parametros.md](fluxos-e-parametros.md).
2. **Classificar o fluxo e o provedor**: `response_type` (code, token, id_token), cliente público ou confidencial, PKCE presente, `state` e `nonce` presentes, um IdP ou vários. Descoberta e metadados no mesmo recurso.
3. **`redirect_uri`**: teste cada variação contra o IdP, uma por pedido. Gate para destino fora do cliente: listener aprovado. Rejeição pelo IdP é veredito do teste. Recurso: [casos-de-teste.md](casos-de-teste.md).
4. **`state` e `nonce`**: o callback aceita resposta sem `state`, com `state` de outra sessão ou repetido? Mesmo recurso.
5. **PKCE**: o servidor exige o `code_verifier`, aceita o método `plain`, aceita troca sem verifier quando o pedido não levou `code_challenge`? Mesmo recurso.
6. **Troca do código**: o código serve duas vezes, serve com outro `redirect_uri` ou com outro cliente? Um pedido a mais por teste, no limite. Mesmo recurso.
7. **Escopos e consentimento**: o pedido aceita escopo além do registrado ou do mostrado ao usuário? A resposta traz o escopo efetivo? Mesmo recurso.
8. **Mais de um IdP ou `iss` ausente**: a resposta de um IdP é aceita como se fosse de outro (mistura de IdP)? Só com os dois IdPs em escopo. Mesmo recurso.
9. **SSO e vinculação de conta**: login por IdP externo entra em conta existente por e-mail igual, sem verificação? Só com as duas contas de teste e com "Persistência e modificações" respondido; sem ele, `inconclusiva`. Mesmo recurso.
10. **Prova mínima de impacto**: o código ou token da sessão da conta vítima chega ao atacante (por `redirect_uri`, `state` ou vinculação) e é trocado por um token que lê **um** recurso da conta vítima. Gate: listener aprovado. Um pedido de leitura; não navegue.
11. **Desfazer e registrar**: revogue tokens e consentimentos criados, remova clientes registrados, contas criadas no IdP e vínculos criados no cliente, encerre o listener, e registre um veredito por teste no `log.md`.

Pedido parcial ("o `redirect_uri` é validado?", "o PKCE é exigido?") executa os passos 1 e 2, o passo pedido e, se aceito, o 10 dentro do gate.

## Regras e limites

- **Duas contas de teste, sempre.** A vítima é conta designada; conta real nunca recebe pedido de consentimento nem tem código desviado, mesmo que o teste funcione.
- **Código e token são credenciais.** Não saem da máquina de teste; na evidência aparecem redigidos. Não colar em depurador online.
- **Destino fora do cliente só no listener aprovado.** Apontar `redirect_uri` para host interno ou de terceiro é fora do contrato; para host interno seria SSRF e segue `web-exploitation`.
- **Redirecionamento aberto sozinho não é achado desta skill.** Só conta quando encadeia com a entrega de código ou token; sem a cadeia, registre como observação e passe adiante.
- **Pedido de autorização completado gera consentimento e código.** Cada pedido que chega ao fim cria estado na conta de teste; some ao "Limite de taxa" e reverta ao final (passo 11).
- **Login por IdP é tentativa de autenticação.** Cada login completado soma ao campo "Tentativas de autenticação"; não há força bruta de código, `state` ou segredo de cliente.
- **Segredo de cliente achado é dado sensível.** Guarde conforme "Dados e credenciais"; não o use além de provar a troca de código da conta de teste.
- **Conta criada no IdP e vínculo no cliente (passo 9) são estado novo.** Só com item nominal em "Persistência e modificações"; a remoção das duas fica no recurso, na seção do teste.
- **Registro dinâmico cria cliente no IdP.** Só com item nominal em "Persistência e modificações"; o comando de remoção fica no recurso, ao lado do registro.
- **Nenhum teste de disponibilidade** do IdP: nada de rajada de pedidos de autorização ou de troca de código.

### Vereditos

| Condição | Veredito | Estado no `log.md` |
|---|---|---|
| Metadado, resposta ou configuração sugere a falha (por exemplo `plain` anunciado, `redirect_uri` com curinga em documentação), nenhum pedido variado enviado | Sinal | `suspeita` |
| Variação aceita pelo IdP e código ou token entregue ao listener, ainda sem troca | Entrega confirmada | `em validação` |
| Código ou token da conta vítima trocado e usado para ler um recurso da vítima, pela conta atacante | Aceito | `confirmada` |
| Variação rejeitada e o controle positivo continua aceito | Rejeitado | `descartada` para aquele teste |
| Redirecionamento aberto sem cadeia com entrega de código ou token | Observação | `descartada` como achado desta skill |
| Faltou listener, conta, permissão, ou a resposta não distingue aceito de rejeitado | Não testado | `inconclusiva`, com o motivo |
| Todos os testes aplicáveis rejeitados | "O fluxo resistiu aos testes A, B, C" | `descartada` por teste; nunca "seguro" |

**Estado de verificação (2026-11-30).** `openssl` e `curl` foram conferidos contra `--help`; o cálculo do `code_challenge` S256 foi executado localmente e coincide com o vetor do apêndice B da RFC 7636. Nenhum fluxo foi executado contra IdP ou cliente: tudo o mais está `não verificado`. Detalhe por comando em [fluxos-e-parametros.md](fluxos-e-parametros.md).

## O que o revisor exige

Prova mínima é o código ou o token obtido pela conta de teste atacante dando acesso à conta de teste vítima: pedido de autorização, entrega ao listener, troca e um pedido de leitura que devolve dado da vítima, todos guardados e redigidos. Redirecionamento aberto sozinho não basta.

- Falsos positivos típicos: o IdP aceita o valor mas o consentimento nunca completa; o código chega ao listener mas é de uma sessão da própria conta atacante; `state` ausente em fluxo que usa PKCE ou `nonce` como defesa de CSRF; `plain` anunciado em metadado mas rejeitado na troca; troca repetida que falha só por expiração normal.
- A vítima tem de ser conta de teste designada; dado de usuário real invalida a prova.
- "Rejeitado" só descarta com o controle positivo aceito no mesmo momento, para excluir expiração de sessão.
- Pode reexecutar em leitura: a descoberta, o cálculo local de `code_challenge`, a decodificação local do que se obteve e um único pedido de leitura com o token trocado, se o contrato permitir. Não reexecuta o consentimento da vítima, a troca de código (já gasto) nem registro de cliente.
- Sem o pedido de autorização e a entrega ao listener guardados (redigidos), a reexecução é impossível e o veredito é `inconclusiva`.

## Procedimento: o que decide

- **Fluxo implícito** (`response_type=token`) entrega o token no fragmento da URL: o teste de `redirect_uri` vale mais, porque a interceptação já entrega o acesso, sem troca de código.
- **Cliente público sem PKCE** (app nativa, SPA) com código interceptável é o caminho curto da prova; cliente confidencial exige o segredo do cliente, que o atacante normalmente não tem.
- **Validação por prefixo ou por domínio** costuma ceder em subdomínio, caminho extra, parâmetro extra e esquema; teste uma forma por pedido.
- **`state` ausente é falha só se nada o substitui.** PKCE ou `nonce` cobrem a mesma defesa de CSRF no callback; diga qual cobre antes de dar `confirmada`.
- **Escopo pedido não é escopo concedido.** Decida pelo `scope` da resposta de token ou pelo que o recurso aceita, nunca só pelo pedido.
- **Mistura de IdP** só existe quando o cliente fala com mais de um servidor de autorização; com um só, descarte o ramo.
- **Biblioteca e produto de IdP** observados (cabeçalho, página de erro, caminho padrão) viram `suspeita` e entrada para `cve-watch`.

## Critério de saída

- Fluxo legítimo capturado como controle positivo, com tipo de fluxo, PKCE, `state` e `nonce` anotados.
- Cada teste aplicável tem veredito e estado: aceito (pedido, resposta e prova redigidos), rejeitado (com a resposta) ou não testado (com o motivo).
- Para cada falha aceita há exatamente uma prova mínima entre as duas contas de teste.
- Tokens revogados, consentimentos, clientes, contas de teste do IdP e vínculos criados removidos, listener encerrado, segredo achado guardado conforme o contrato.
- **Pedido parcial**: bastam o fluxo capturado, o controle e o veredito do teste pedido; os demais ficam como não testados.

## Próxima skill

| Resultado | Vai para | Entrega |
|---|---|---|
| Token obtido é JWT e a pergunta passa a ser assinatura, `alg`, `kid` ou claims | `jwt-pentest` | Token da conta de teste e endpoint de controle |
| Token trocado aceito; falta medir o alcance do papel, objeto ou tenant | `web-api-authorization` | Método de obtenção, contas de teste, endpoint de controle |
| `redirect_uri` ou outro parâmetro vira injeção, XSS ou SSRF | `web-exploitation` | Pedido com o parâmetro |
| Produto de IdP e versão identificados | `cve-watch` | Nome, versão e de onde saíram |
| Achado confirmado, ou todos os testes rejeitados e registrados | `report-retest` | Entradas do `log.md` |
| Nada cedeu e não há outro caminho | `progression` | Lista de testes e resultados |

## Recursos

- [fluxos-e-parametros.md](fluxos-e-parametros.md) — abra nos passos 1 e 2: descoberta, captura do fluxo, parâmetros de cada tipo, cálculo de PKCE e estado de verificação por comando.
- [casos-de-teste.md](casos-de-teste.md) — abra nos passos 3 a 11: variações de `redirect_uri`, `state`, PKCE, troca de código, escopo, mistura de IdP, SSO, e como desfazer cada estado criado.

## Referências

Consultadas em 2026-11-30.

- [RFC 6749 (OAuth 2.0)](https://www.rfc-editor.org/rfc/rfc6749) · [RFC 7636 (PKCE)](https://www.rfc-editor.org/rfc/rfc7636) · [RFC 9700 (boas práticas de segurança de OAuth 2.0)](https://www.rfc-editor.org/rfc/rfc9700) · [RFC 9207 (identificação do emissor)](https://www.rfc-editor.org/rfc/rfc9207) · [RFC 8414 (metadados do servidor de autorização)](https://www.rfc-editor.org/rfc/rfc8414)
- [OpenID Connect Core 1.0](https://openid.net/specs/openid-connect-core-1_0.html) · [RFC 7009 (revogação de token)](https://www.rfc-editor.org/rfc/rfc7009) · [RFC 7592 (gerência de registro dinâmico)](https://www.rfc-editor.org/rfc/rfc7592)
- `docs/engagement-contract.md` — modelo do contrato, do `log.md` e dos cinco estados.
