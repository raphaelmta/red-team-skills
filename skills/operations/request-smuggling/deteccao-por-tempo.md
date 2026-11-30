# Detecção por tempo e prova do segundo pedido

Abra nos passos 2 a 5 e 10. Os limites (uma sonda por conexão nova, o teto de amostras, o gate) estão no corpo, em "Regras e limites" e nos passos 3 a 5 e 10; aqui só os comandos. Substitua o host só por um ativo de "Ativos e contas em escopo". Os exemplos usam o fixture local `127.0.0.1:18080`.

## Identificar o front (passo 2)

```bash
# Dois GET à rota própria. -m 10 limita cada um; -v mostra versão e cabeçalhos (em stderr).
curl -sS -v -m 10 -o /dev/null --http1.1 http://127.0.0.1:18080/rota-propria
curl -sS -v -m 10 -o /dev/null --http2 https://<host>/rota-propria
```

Registre `Via`, `X-Cache`, `Server` e a versão HTTP da primeira linha. Se o `--http2` negocia e a origem revela HTTP/1.1 (cabeçalho `Via` com `1.1`, erro da origem), há candidato a H2 downgrade.

## Sonda por socket cru (passos 3 a 5)

O script abaixo é autônomo: salve como `sonda.py`. Cada execução envia **um** pedido em conexão nova, espera até o prazo e fecha. Quantas execuções fazer é o teto do passo 3 a 5 do corpo; o script não conta por você, a contagem é manual e vai ao `log.md`.

```python
import socket, ssl, sys, time

host, port, modo = sys.argv[1], int(sys.argv[2]), sys.argv[3]
prazo = float(sys.argv[4]) if len(sys.argv) > 4 else 5.0  # segundos de espera pela resposta
tls = len(sys.argv) > 5 and sys.argv[5] == "tls"
CRLF = b"\r\n"
cab = b"POST /rota-propria HTTP/1.1" + CRLF + b"Host: " + host.encode() + CRLF
pedidos = {
    # controle: pedido normal, deve responder de imediato
    "controle": cab + b"Content-Length: 4" + CRLF + CRLF + b"abcd",
    # CL.TE: o front corta em 4 bytes; a origem, se ler chunked, espera o resto
    "clte": cab + b"Transfer-Encoding: chunked" + CRLF + b"Content-Length: 4" + CRLF + CRLF + b"1" + CRLF + b"A" + CRLF + b"X",
}
s = socket.create_connection((host, port), timeout=prazo)
if tls:
    s = ssl.create_default_context().wrap_socket(s, server_hostname=host)
t = time.time()
s.sendall(pedidos[modo])
try:
    resposta = s.recv(4096).split(CRLF)[0]
except socket.timeout:
    resposta = b"<sem resposta em %.1fs>" % prazo
print(modo, round(time.time() - t, 2), resposta)
s.close()  # inverso: fecha a conexão do testador; espere o tempo de ociosidade da origem antes da próxima
```

```bash
python3 sonda.py 127.0.0.1 18080 controle 3   # controle: 3 amostras, uma por vez
python3 sonda.py 127.0.0.1 18080 clte 3       # sonda CL.TE, uma por conexão nova
```

Atraso só conta contra a linha de base do controle. O ramo `tls` (quinto argumento) é `não verificado`.

## Prova com o segundo pedido do testador (passo 10)

Gate: o passo 10 do corpo (inclui conexão não compartilhada ou item nominal). Autônomo: salve como `prova.py`. O prefixo é o menor possível e o segundo pedido é do testador, com o marcador na rota própria; o controle são dois pedidos normais na mesma conexão, mostrado antes.

```python
import socket, sys

host, port = sys.argv[1], int(sys.argv[2])
CRLF = b"\r\n"
cab = b"POST /rota-propria HTTP/1.1" + CRLF + b"Host: " + host.encode() + CRLF
marcador = b"GET /marcador-testador-0001 HTTP/1.1" + CRLF + b"Host: " + host.encode() + CRLF + CRLF

def primeira_linha(s):
    s.settimeout(3)
    try:
        return s.recv(4096).split(CRLF)[0]
    except socket.timeout:
        return b"<sem resposta>"

# controle: dois pedidos normais na mesma conexão
s = socket.create_connection((host, port))
for n in (1, 2):
    s.sendall(cab + b"Content-Length: 0" + CRLF + CRLF)
    print("controle", n, primeira_linha(s))
s.close()
# teste: prefixo de 1 byte ("G") deixado pela dessincronização CL.TE; o segundo pedido é o marcador
s = socket.create_connection((host, port))
s.sendall(cab + b"Content-Length: 6" + CRLF + b"Transfer-Encoding: chunked" + CRLF + CRLF + b"0" + CRLF + CRLF + b"G")
print("teste 1", primeira_linha(s))
s.sendall(marcador)
print("teste 2", primeira_linha(s))
s.close()  # inverso: fecha a conexão; o "G" deixado morre com ela se a origem não a reaproveita
```

```bash
python3 prova.py 127.0.0.1 18080
```

Resposta do "teste 2" diferente das dos controles (aqui, `400` por método desconhecido) prova a divergência. Resposta que parece de outro usuário: passo 11 do corpo. Antes de rodar o `prova.py` confira o gate do passo 10 (conexão não compartilhada ou item nominal).
