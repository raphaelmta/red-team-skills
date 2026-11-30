# Race condition: laboratório local

Abra no passo 3 do fluxo, antes de qualquer teste no alvo, para ver o envio sincronizado de [envio-sincronizado.md](envio-sincronizado.md) produzir a corrida num servidor que tem a janela de propósito, e não produzi-la num que tem trava. Só a máquina de teste: o servidor escuta em 127.0.0.1 e nada aqui toca um alvo.

## Servidor de laboratório

Um cupom de uso único: `POST /resgatar` soma 10 ao saldo se o cupom não foi usado; `GET /saldo` lê; `POST /reset` reverte. O modo `vulneravel` checa, espera 50 ms (a janela artificial) e grava; o modo `travado` faz o mesmo sob uma trava.

```python
import json,sys,threading,time
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
# uso: python3 lab_corrida.py [vulneravel|travado]   (escuta só em 127.0.0.1:8099)
MODO=sys.argv[1] if len(sys.argv)>1 else "vulneravel"
E={"saldo":0,"usado":False}; L=threading.Lock()
class H(BaseHTTPRequestHandler):
    def _r(s,c,o):
        b=json.dumps(o).encode(); s.send_response(c); s.send_header("Content-Length",str(len(b))); s.end_headers(); s.wfile.write(b)
    def log_message(s,*a): pass
    def do_GET(s):
        if s.path=="/saldo": s._r(200,{"saldo":E["saldo"]})
        else: s._r(404,{})
    def do_POST(s):
        n=int(s.headers.get("Content-Length") or 0); s.rfile.read(n)
        if s.path=="/reset":
            E["saldo"]=0; E["usado"]=False; return s._r(200,{"ok":True})
        if s.path!="/resgatar": return s._r(404,{})
        if MODO=="travado": L.acquire()
        try:
            if E["usado"]: return s._r(409,{"erro":"cupom ja usado"})
            time.sleep(0.05)   # janela entre checar e gravar (só no laboratório)
            E["usado"]=True; E["saldo"]+=10
            return s._r(200,{"ok":True})
        finally:
            if MODO=="travado": L.release()
ThreadingHTTPServer(("127.0.0.1",8099),H).serve_forever()
```

Suba, rode o controle e a série do outro recurso, e encerre:

```bash
python3 lab_corrida.py vulneravel & LAB=$!    # troque por travado para o controle sem corrida
sleep 1
# ... controle sequencial e "rodadas 2 10 5" de envio-sincronizado.md ...
kill $LAB
```

## O que o laboratório devolveu

Em 2026-11-30, neste sistema: no modo `vulneravel`, 5 rodadas com 2 pedidos deram saldo 20 em todas (taxa 5/5) e 5 rodadas com 10 pedidos deram saldo 100 em todas; no modo `travado`, as mesmas séries deram saldo 10 em todas, com exatamente um 200 por rodada. Isso é o que o laboratório devolveu, com a janela de 50 ms posta de propósito; não diz nada sobre a taxa de um serviço real, que costuma ter janela bem menor e taxa menor.

## Como ler o resultado

- **Corrida:** o saldo depois é maior que o esperado, e o número de respostas 200 acompanha o ganho.
- **Sem corrida:** o saldo sobe uma vez; as demais respostas são 409. Resposta 200 sem ganho de saldo é falso positivo de resposta.
- Conferido o envio, repita no alvo só o que o gate liberou.
