# OAuth e OIDC: fluxos, descoberta e parâmetros

Abra nos passos 1 e 2 do fluxo. Todos os comandos têm o alvo e a conta de teste do contrato; `<...>` é preenchido com o valor do engajamento.

## Descoberta

```bash
# Um pedido por caminho, dentro do "Limite de taxa".
curl -s -D - "https://<idp>/.well-known/openid-configuration" -o oidc.json
curl -s -D - "https://<idp>/.well-known/oauth-authorization-server" -o as.json
```

Leia no JSON (o caminho `oauth-authorization-server` e `code_challenge_methods_supported` são da RFC 8414; `authorization_response_iss_parameter_supported`, da RFC 9207; o `openid-configuration` é do OpenID Connect): `issuer`, `authorization_endpoint`, `token_endpoint`, `jwks_uri`, `registration_endpoint` (registro dinâmico aberto), `code_challenge_methods_supported` (se `plain` aparece), `response_types_supported`, `scopes_supported`, `authorization_response_iss_parameter_supported`. Metadado anuncia, não prova: cada item é `suspeita` até o teste.

## Capturar o fluxo legítimo

Faça o login da conta atacante no navegador de teste com o proxy de interceptação do engajamento e guarde, na ordem: o pedido a `authorization_endpoint`, o redirecionamento ao cliente com `code` e `state`, o pedido a `token_endpoint` e a resposta. Esses pedidos são o controle positivo de todos os testes.

## Parâmetros do pedido de autorização

| Parâmetro | O que observar |
|---|---|
| `response_type` | `code` (troca no servidor), `token` ou `id_token` (entrega no fragmento, sem troca) |
| `client_id` | Identifica o cliente registrado; o IdP valida o `redirect_uri` contra o registro desse cliente |
| `redirect_uri` | Deve coincidir com o registrado; a forma de comparação é o que se testa |
| `scope` | `openid` liga o OIDC; demais escopos definem o que o token concede |
| `state` | Valor opaco devolvido no callback; o cliente o liga à sessão do navegador |
| `nonce` | OIDC: ligado ao `id_token`; o cliente confere na validação |
| `code_challenge`, `code_challenge_method` | PKCE: `S256` ou `plain` |
| `prompt`, `login_hint` | Mudam se o IdP mostra consentimento e login; úteis para repetir o fluxo sem estado novo |

## Pedido de troca de código

```bash
# Gasta o código: use o do fluxo da própria conta atacante, uma vez por teste.
curl -s -D - -X POST "https://<idp>/token" \
  --data-urlencode "grant_type=authorization_code" \
  --data-urlencode "code=<CODE>" \
  --data-urlencode "redirect_uri=<redirect_uri do pedido original>" \
  --data-urlencode "client_id=<client_id>" \
  --data-urlencode "code_verifier=<VERIFIER>"
```

Cliente confidencial acrescenta o segredo do cliente; sem ele o teste é só do que o servidor aceita de cliente público.

## Calcular o `code_challenge` S256

Local, sem rede.

```bash
v=$(openssl rand -base64 48 | tr '+/' '-_' | tr -d '=\n' | cut -c1-64)
printf %s "$v" | openssl dgst -sha256 -binary | openssl base64 -A | tr '+/' '-_' | tr -d '='
```

O verifier `v` fica guardado para a troca; o valor impresso vai em `code_challenge`.

## Estado de verificação (conferência de 2026-11-30)

| Item | Estado |
|---|---|
| Cálculo S256 (`openssl dgst -sha256 -binary`, depois `openssl base64 -A` e `tr`, como no bloco acima), com o verifier do apêndice B da RFC 7636 | `executado` localmente; saída igual ao `code_challenge` do apêndice |
| `openssl` 4.0.3 (`dgst -binary`, `base64 -A`, `rand -base64`) | `conferido` por `-help` |
| `curl` 8.21.0 (`--data-urlencode`, `-D`, `-w`, `--max-redirs`, `-G`) | `conferido` por `--help all` |
| `/.well-known/oauth-authorization-server` e `code_challenge_methods_supported` | `conferido` na RFC 8414, 2026-11-30 |
| `authorization_response_iss_parameter_supported` | `conferido` na RFC 9207, 2026-11-30 |
| `/.well-known/openid-configuration`, `issuer`, `authorization_endpoint`, `token_endpoint`, `jwks_uri` | `conferido` no OpenID Connect Core e no OpenID Connect Discovery; Discovery não foi relido nesta conferência, então `não verificado` |
| Qualquer pedido contra IdP ou cliente, e o efeito dele | `não verificado` (sem laboratório de IdP nesta conferência) |

Em outra versão ou sistema, confira `--help` antes de usar.
