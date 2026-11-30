# Chaves de cache e busters: comandos

Abra nos passos 2 a 9. Os limites (buster próprio, teto de candidatos, taxa, o que cada gate libera) estão no corpo, em "Fluxo de decisão" e "Regras e limites"; aqui só os comandos. O host de exemplo é o fixture local `127.0.0.1:18080`; em engajamento, troque só por um ativo de "Ativos e contas em escopo". Os cabeçalhos que indicam acerto variam (`X-Cache`, `Age`, `CF-Cache-Status`); o fixture só devolve `X-Cache` e `Age`.

## Identificar o cache (passo 2)

```bash
# Dois GET à rota própria, com buster novo cada um. -D - mostra cabeçalhos; -m 10 limita cada pedido.
curl -sS -m 10 -D - -o /dev/null "http://127.0.0.1:18080/rota-propria?cb=id-$RANDOM"
curl -sS -m 10 -D - -o /dev/null "http://127.0.0.1:18080/rota-propria?cb=id-$RANDOM"
```

Registre `Cache-Control`, `Vary`, `Age`, `X-Cache` ou `CF-Cache-Status` e `Via`. Os valores de `CF-Cache-Status` estão na documentação da Cloudflare citada em Referências (`HIT`, `MISS`, `EXPIRED`, `DYNAMIC`, `BYPASS` e outros); a de outro provedor se lê na documentação dele.

## Prova de que o buster entra na chave (passo 3)

Autônomo: salve como `chave.sh`. Um buster novo por execução, três pedidos, sem laço. A contagem de execuções por rota é manual e vai ao `log.md`.

```bash
#!/usr/bin/env bash
# Prova que o buster entra na chave de cache. Uma execução = 3 pedidos, sem laço.
# Saídas: 0 buster na chave; 2 sem cache (descartada); 3 buster fora da chave (PARE); 4 curl falhou ou sem indicador (inconclusiva).
set -u
BASE=${1:?base, ex.: http://127.0.0.1:18080}
IND=${2:?cabeçalho que indica acerto, ex.: X-Cache ou CF-Cache-Status}
M="chave-$(date +%s)-$RANDOM"
estado() {
  local cab
  cab=$(curl -sS -m 10 -D - -o /dev/null "$1") || { echo "VEREDITO: curl falhou em $1; inconclusiva" >&2; exit 4; }
  printf '%s\n' "$cab" | tr -d '\r' | grep -i "^$IND:" | head -n 1
}
a1=$(estado "$BASE/rota-propria?cb=$M-a") || exit 4; echo "A primeira : $a1"
a2=$(estado "$BASE/rota-propria?cb=$M-a") || exit 4; echo "A repetida : $a2"
b1=$(estado "$BASE/rota-propria?cb=$M-b") || exit 4; echo "B primeira : $b1"
if [ -z "$a1" ] || [ -z "$a2" ] || [ -z "$b1" ]; then echo "VEREDITO: sem indicador de acerto em $IND; inconclusiva"; exit 4; fi
case "$a2" in *[Hh][Ii][Tt]*) ;; *) echo "VEREDITO: sem cache nesta rota; descartada"; exit 2;; esac
case "$b1" in *[Hh][Ii][Tt]*) echo "VEREDITO: buster fora da chave; PARE, não envie teste"; exit 3;; esac
echo "VEREDITO: buster na chave; prossiga para o teste"
```

```bash
bash chave.sh http://127.0.0.1:18080 X-Cache
```

Saídas: 0 (buster na chave), 2 (sem cache, `descartada`), 3 (buster fora da chave, pare) e 4 (falha de rede ou sem indicador de acerto, `inconclusiva`). No fixture foram exercitadas a 0 e a 4 (porta fechada e indicador inexistente); as saídas 2 e 3 não, porque o fixture só devolveu o ramo de sucesso.

## Teste de cabeçalho não chaveado (passos 5 e 8)

Gate: o do corpo (passos 1, 4 e 5). Autônomo: salve como `teste.sh`. Três pedidos por execução: o controle (buster próprio, sem cabeçalho, primeiro), o teste (buster novo, com o marcador) e o pedido limpo com o buster do teste. O marcador é texto inerte e único.

```bash
#!/usr/bin/env bash
# Uma execução = dois busters novos = 3 pedidos. Não faz laço.
set -eu
BASE=${1:?base, ex.: http://127.0.0.1:18080}
CAB=${2:?cabeçalho candidato, ex.: X-Forwarded-Host}
MARCA="testador-$(date +%s)-$RANDOM"
CTRL="$BASE/rota-propria?cb=ctrl-$MARCA"
TESTE="$BASE/rota-propria?cb=$MARCA"
echo "1 controle (sem cabeçalho, buster próprio)"
curl -sS -m 10 -D - "$CTRL"; echo
echo "2 teste (cabeçalho com o marcador, buster novo)"
curl -sS -m 10 -D - -H "$CAB: $MARCA.invalid" "$TESTE"; echo
echo "3 pedido limpo, mesmo buster do teste"
curl -sS -m 10 -D - "$TESTE"; echo
echo "buster para o inverso: $TESTE"
```

```bash
bash teste.sh http://127.0.0.1:18080 X-Forwarded-Host
```

Resultado no fixture: o corpo do controle trouxe `origem.local`; o pedido de teste trouxe o marcador no lugar; o pedido limpo com o mesmo buster voltou `X-Cache: hit` com o marcador no corpo. Isso descreve o fixture, não o comportamento de um cache real.

Lista de candidatos (passo 5), com o teto de dez imposto pelo `head` e um segundo de pausa entre execuções; o limite de taxa do contrato se confere antes:

```bash
head -n 10 candidatos.txt | while read -r c; do echo "### $c"; bash teste.sh http://127.0.0.1:18080 "$c"; sleep 1; done
```

`candidatos.txt` tem um nome de cabeçalho por linha (`X-Forwarded-Host`, `X-Host`, `X-Forwarded-Scheme` no fixture; só o primeiro foi refletido). Parâmetro de query não chaveado (passo 6) usa o mesmo ciclo trocando `-H "$CAB: $MARCA.invalid"` por `&nome=$MARCA` no pedido de teste e comparando com o pedido limpo; o fixture inclui a query inteira na chave, então esse ramo está `não verificado`.

## Cache deception com conta de teste (passo 7)

Gate: o do corpo (passo 7). O cookie é o da conta de teste designada, nunca o de usuário real. O buster fica no caminho e na query, e o primeiro pedido é o da conta de teste.

```bash
D="http://127.0.0.1:18080/conta/perfil.css?cb=dec-$RANDOM"
curl -sS -m 10 -D - -H 'Cookie: sess=teste' "$D"
curl -sS -m 10 -D - "$D"
```

No fixture o primeiro pedido devolveu o dado da conta de teste com `X-Cache: miss` e o segundo, sem cookie, devolveu o mesmo dado com `X-Cache: hit`. A regra do fixture (guardar por extensão `.css`) é dele; a de um cache real se lê na documentação do provedor.

## Inverso: remover a entrada do buster (passo 9)

```bash
# Gate: passo 9 do corpo (item nominal em "Persistência e modificações" para limpeza por provedor).
# Rodou só contra o fixture local, que aceita PURGE do caminho exato (buster impresso pelo teste).
curl -sS -m 10 -o /dev/null -w '%{http_code}\n' -X PURGE "http://127.0.0.1:18080/rota-propria?cb=<buster-do-teste>"
curl -sS -m 10 -D - -o /dev/null "http://127.0.0.1:18080/rota-propria?cb=<buster-do-teste>"
```

O segundo comando é a conferência: no fixture voltou `X-Cache: miss` e corpo limpo (esse pedido guarda uma entrada limpa no mesmo buster, que o TTL vence). Em cache real, o método de limpeza é do provedor: a Cloudflare documenta limpeza por URL única (conferido em 2026-11-30, em Referências), que exige credencial do cliente e portanto o item do contrato nomeado no passo 9 do corpo. Sem isso, o inverso é esperar o TTL observado no passo 4 e fazer um pedido limpo ao mesmo buster para conferir. Registre cada buster e o comando no `log.md`.

## Estado de verificação por comando (2026-11-30)

| Comando | Estado |
|---|---|
| `chave.sh` (ramo de sucesso), `teste.sh`, laço de candidatos, os dois `curl` da deception, `PURGE` e a conferência, contra o fixture local em `127.0.0.1:18080` | executado |
| Saídas 0 e 4 de `chave.sh` (porta fechada e indicador inexistente) | executado |
| Saídas 2 e 3 de `chave.sh`; parâmetro não chaveado; qualquer pedido a cache de provedor; purge de provedor | não verificado |
| Opções `-D`, `-m`, `-o`, `-X`, `-H`, `-w`, `-s`, `-S` do `curl` desta máquina (`curl --help all`) | conferido |
| Valores de `CF-Cache-Status` e limpeza por URL da Cloudflare | conferido na documentação |
