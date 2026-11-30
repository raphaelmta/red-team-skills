# Variantes e estado de verificação

Abra nos passos 6 a 9. Gates e limites estão no corpo, nos passos 6 a 9 e em "Regras e limites"; cada variante abaixo usa a sonda do passo 4 trocando só o corpo e o cabeçalho. Use o `sonda.py` de [deteccao-por-tempo.md](deteccao-por-tempo.md) (acrescente a entrada em `pedidos`).

| Variante | O que difere | Sonda de tempo | Cuidado |
|---|---|---|---|
| CL.TE | Front por `Content-Length`, origem por `Transfer-Encoding` | Corpo `1\r\nA\r\nX` com `Content-Length: 4`: a origem espera o resto | A primeira a testar (passo 4) |
| TE.CL | Front por `Transfer-Encoding`, origem por `Content-Length` | Corpo `0\r\n\r\n` com `Content-Length` maior que o corpo: a origem espera bytes | Só se CL.TE não atrasou (passo 6) |
| TE.TE | Os dois aceitam `Transfer-Encoding`, mas um deles ignora uma forma ofuscada | A mesma sonda de CL.TE ou TE.CL com o cabeçalho ofuscado, uma forma por vez | Registre qual forma; só no passo 7 |
| H2 downgrade | O front fala HTTP/2 e reescreve para HTTP/1.1; o tamanho do quadro e o `content-length` divergem | Pedido HTTP/2 em que o `content-length` declarado é maior que os dados | Passo 8; precisa de cliente HTTP/2 que aceite montar o pedido à mão |
| CL.0 | A origem ignora o corpo em certa rota e o toma como início do pedido seguinte | Não há sonda de tempo | Passo 9: só a prova do passo 10 |

## Variações do cabeçalho (TE.TE)

Uma por teste, sempre com a rota e o controle iguais; o valor da primeira coluna é o que sai no cabeçalho.

| Forma | Exemplo do cabeçalho |
|---|---|
| Espaço antes dos dois-pontos | `Transfer-Encoding : chunked` |
| Valor com prefixo | `Transfer-Encoding: xchunked` |
| Tabulação como espaço | `Transfer-Encoding:\tchunked` |
| Cabeçalho duplicado | `Transfer-Encoding: chunked` seguido de `Transfer-Encoding: x` |

## Estado de verificação (2026-11-30)

| Comando ou conteúdo | Estado |
|---|---|
| `python3 sonda.py 127.0.0.1 18080 controle 3` | Executado no fixture local; respondeu `200` sem atraso |
| `python3 sonda.py 127.0.0.1 18080 clte 3` | Executado no fixture local; o fixture não respondeu em 3 s (sem resposta). Isso é o que o fixture devolveu, não o comportamento de um serviço real |
| `python3 prova.py 127.0.0.1 18080` | Executado no fixture local; dois controles `200`, "teste 1" `200` e "teste 2" `400` por método desconhecido |
| `curl -sS -v -m 10 -o /dev/null` com `--http1.1` ou `--http2` | Conferido contra `curl --help all` (curl 8.21.0) em 2026-11-30; a chamada contra o fixture não foi executada |
| Ramo `tls` do `sonda.py` | `não verificado` |
| Sonda TE.CL, formas TE.TE, CL.0 | `não verificado`: o fixture local não tem front que leia por `Transfer-Encoding` |
| H2 downgrade | `não verificado`: nenhum cliente HTTP/2 de pedido montado à mão foi testado aqui |

O fixture são dois sockets Python em loopback, descartados ao fim; a regra de framing do protocolo está em RFC 9112, seções 6.1 e 6.3 (ver "Referências" do corpo).
