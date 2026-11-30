# OAuth e OIDC: casos de teste e como desfazer

Abra nos passos 3 a 11. Um pedido por variação; compare sempre com o controle positivo do passo 1. Destino fora do cliente é só o listener aprovado em "Provas OOB e cloud". Todos os comandos estão `não verificado` contra um IdP real.

## `redirect_uri`

Troque só o `redirect_uri` do pedido de autorização, uma forma por pedido, na sessão da conta atacante. Sem listener aprovado, pare no que o IdP responde (página de erro ou de consentimento) e não complete.

| Variação | Pergunta |
|---|---|
| Caminho extra: `<registrado>/x` e `<registrado>/../x` | Comparação é por prefixo? |
| Parâmetro extra: `<registrado>?a=b` | Consulta é ignorada na comparação? |
| Subdomínio ou domínio parecido do listener | Comparação é por sufixo ou por domínio? |
| Esquema diferente (`http` no lugar de `https`) | Esquema não entra na comparação? |
| `@` ou `#` antes do host: `https://<cliente>@<listener>/` | O analisador do IdP lê o host diferente do navegador? |
| Dois `redirect_uri` no mesmo pedido | Qual vale, o primeiro ou o último? |
| Ausência do parâmetro | O IdP usa um padrão, ou um registro com curinga? |

Aceite com entrega ao listener: o pedido, o redirecionamento e o `code` chegado ao listener, redigidos. Estado `em validação` até a prova do passo 10.

## `state` e `nonce`

- Complete o login e, no callback, repita o pedido **sem** `state` e depois com o `state` de outra sessão. Aceito = o cliente não liga a resposta à sessão do navegador.
- Cole o callback da conta atacante no navegador da conta vítima de teste. Se a vítima passa a operar na conta atacante, o login é forjável por CSRF.
- `nonce` do `id_token`: reaproveite um `id_token` antigo no callback. Aceito = o cliente não confere `nonce`.

## PKCE

```bash
# 1. Pedido de autorização sem code_challenge; depois, a troca sem code_verifier (código da conta atacante).
# 2. Pedido com code_challenge_method=plain e verifier igual ao challenge.
# 3. Pedido com S256, e troca com verifier errado (deve ser rejeitada).
```

Aceito no 1 = PKCE opcional (o atacante que intercepta o código troca sem o verifier). Aceito no 2 = o servidor admite o método `plain`. Aceito no 3 = o verifier não é conferido.

## Troca do código

- Reuso: repita a troca do mesmo código (um pedido). Aceito = código não é de uso único; a segunda resposta deve ser rejeitada.
- Outro `redirect_uri` na troca, diferente do pedido de autorização: aceito = o servidor não amarra o código ao destino.
- Outro `client_id` na troca com o código de um cliente: aceito = o código não é amarrado ao cliente.

## Escopo e consentimento

Peça um escopo acima do mostrado ou registrado (`scope=openid profile admin`). Decida pelo `scope` da resposta de token e pelo que o recurso aceita. Escopo que o consentimento não mostrou, mas o token concede, é o achado.

## Mistura de IdP

Só com dois IdPs em escopo, ambos de teste. Inicie o fluxo pelo IdP A e, no callback, entregue um `code` emitido pelo IdP B. Aceito = o cliente não amarra a resposta ao emissor. Confira também se o callback traz `iss` e se o cliente o compara (RFC 9207).

## SSO e vinculação de conta

Com o IdP externo de teste, crie ali uma conta com o e-mail da conta vítima de teste, **sem verificar o e-mail**, e entre no cliente por esse IdP. Aceito = o cliente vincula por e-mail sem exigir e-mail verificado e entra na conta vítima. Aja só com as duas contas de teste. Gate: "Persistência e modificações" respondido; a conta criada no IdP e o vínculo criado no cliente são estado novo. Desfaz, ao fim: apague a conta de teste criada no IdP (página de conta ou administração do IdP de teste), e no cliente desvincule o IdP externo da conta vítima de teste ou apague a conta criada pelo login; se algum dos dois não puder ser removido, registre pendência com o motivo.

## Registro dinâmico (gate: "Persistência e modificações")

```bash
curl -s -X POST "https://<idp>/register" -H 'Content-Type: application/json' \
  -d '{"redirect_uris":["https://<listener>/cb"],"client_name":"teste-<id>"}'
# Desfaz (guarde registration_client_uri e registration_access_token da resposta):
curl -s -X DELETE "<registration_client_uri>" -H "Authorization: Bearer <registration_access_token>"
```

Cliente registrado por qualquer um e aceito sem aprovação é achado. Remova ao fim; se o IdP não oferece remoção, registre como pendência.

## Prova mínima de impacto (passo 10)

Gate: listener aprovado. Com a variação aceita, a vítima de teste (navegador separado, sessão própria) completa o pedido; o listener recebe o `code` dela; o atacante o troca (pedido de troca acima, sem o segredo, se o cliente é público) e faz **um** pedido de leitura ao recurso que devolve dado da vítima:

```bash
curl -s -D - "https://<api>/<recurso-de-leitura>" -H "Authorization: Bearer <ACCESS_TOKEN>"
```

## Desfazer o que o teste criou

```bash
# Revogar token obtido (RFC 7009); repita para o refresh token.
curl -s -X POST "https://<idp>/revoke" --data-urlencode "token=<TOKEN>" --data-urlencode "client_id=<client_id>"
```

Consentimentos concedidos pelas contas de teste: remova na página de aplicações autorizadas da própria conta. Encerre o listener e apague os arquivos de captura que tenham `code` ou token sem redação.
