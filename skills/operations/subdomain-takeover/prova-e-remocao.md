# Subdomain takeover: leitura, prova e remoção

Abra nos passos 2, 6, 7 e 8 do fluxo. Os comandos de leitura obedecem aos limites das regras e limites do `SKILL.md` (20 subdomínios, um pedido HTTP por subdomínio, o menor entre isso e o "Limite de taxa"), e o próprio laço abaixo corta a lista em 20 e espera 1 segundo entre subdomínios; ajuste o intervalo se o contrato exigir menos. Reivindicar e remover são os passos 7 e 8 e só rodam com o campo "Persistência e modificações" nominal.

## Leitura do registro (passos 2, 3 e 6)

Só consultas DNS e um pedido HTTP por subdomínio. `hosts.txt` tem os subdomínios nomeados no contrato, um por linha. Os comandos foram **conferidos** em `dig -h` e `curl --help all` (dig 9.18, curl 8.21, 2026-11-30); não rodaram contra nenhum nome real.

```bash
# controle: um nome do próprio cliente sabidamente vivo, antes da lista
CONTROLE=www.exemplo.test
dig +noall +comments +answer "$CONTROLE" A | grep -E 'status|CNAME|A\s'
# teste: cada subdomínio nomeado; head corta em 20 e sleep respeita 1 pedido por segundo
head -n 20 hosts.txt | while read -r H; do
  echo "== $H"
  dig +short CNAME "$H"                                   # cadeia: primeiro salto
  dig +noall +comments +answer "$H" A | grep -E 'status'  # NXDOMAIN, SERVFAIL ou NOERROR
  dig +short NS "$H"                                      # delegação própria, se houver
  curl -sS -m 5 --connect-timeout 3 --max-redirs 0 -o /dev/null -w '%{http_code}\n' "http://$H/" || true
  sleep 1
done
```

Delegação NS: consulte cada servidor devolvido por `dig +short NS <sub>` pela zona, com `dig +noall +comments @<servidor> <sub> SOA`. O campo `status` mostra REFUSED ou SERVFAIL; NOERROR com resposta autoritativa indica zona existente. Troque `<servidor>` por cada nome da lista, nunca por um endereço fora dela.

## Controle e teste do arquivo de prova (passo 7)

O bloco é um laboratório local: o servidor escuta em 127.0.0.1 e faz o papel do recurso reivindicado; `--resolve` aponta o nome do alvo para ele sem tocar em DNS. No alvo real o servidor é o recurso que o provedor criou na conta do operador (campo "Persistência e modificações"), e o arquivo é o único conteúdo dele. A função `SONDA` está definida no próprio bloco.

```bash
ALVO=alvo.exemplo.test; PORTA=8098; T=prova-9f3a1c      # T: token do log.md
mkdir -p site
SONDA() { curl -sS -m 5 --connect-timeout 3 --max-redirs 0 -o /dev/null -w '%{http_code}\n' \
          --resolve $ALVO:$PORTA:127.0.0.1 "http://$ALVO:$PORTA/$1" 2>/dev/null || true; }
echo "controle antes:"; SONDA $T.txt                    # 000: nada serve o nome ainda
echo $T > site/$T.txt                                    # cria o arquivo de prova (inverso: rm -f site/$T.txt)
python3 -m http.server $PORTA --bind 127.0.0.1 --directory site >/dev/null 2>&1 & SRV=$!   # inverso: kill $SRV
sleep 1
echo "controle caminho inexistente:"; SONDA nao-existe-$T.txt   # 404
echo "teste:"; SONDA $T.txt                                      # 200
curl -sS -m 5 --resolve $ALVO:$PORTA:127.0.0.1 "http://$ALVO:$PORTA/$T.txt"   # devolve o token
```

O controle com caminho inexistente vem antes do teste: 200 em caminho que não existe indica serviço que responde tudo (curinga) e invalida o arquivo como prova.

## Remoção e reconferência (passo 8)

O inverso do bloco anterior, e a leitura que confirma a remoção. No alvo real, o inverso é o do provedor (tabela de [impressoes-por-provedor.md](impressoes-por-provedor.md)) e a leitura é a mesma `SONDA` contra o subdomínio. Rode no mesmo terminal do bloco anterior, onde `SRV`, `T` e `SONDA` estão definidos.

```bash
kill $SRV; wait $SRV 2>/dev/null; rm -f site/$T.txt     # remove o recurso e o arquivo
echo "depois da remoção:"; SONDA $T.txt                 # 000: o arquivo não é mais servido
ls site | wc -l                                         # 0
```

## O que o laboratório devolveu

Em 2026-11-30, neste sistema, a sequência acima devolveu `000` antes, `404` para o caminho inexistente, `200` para o arquivo de prova com o token no corpo, e `000` depois da remoção, com a pasta vazia. Isso descreve o servidor local; não diz nada sobre como um provedor real responde.

## Reivindicação no provedor

Não há comando aqui por provedor: cada um tem painel, CLI e regra de posse próprios, e a tabela de [impressoes-por-provedor.md](impressoes-por-provedor.md) traz só o que a documentação oficial consultada afirma. Registre no `log.md`, no instante da criação, o recurso criado e o comando inverso.
