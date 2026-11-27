# chisel e socat

Serve ao passo 5 do `SKILL.md` quando não há SSH. Nenhuma das duas ferramentas estava instalada na conferência: confira `chisel server --help`, `chisel client --help` e `man socat` antes de usar.

## chisel

Túnel sobre HTTP/WebSocket; o mesmo binário faz servidor e cliente. Use a mesma versão nos dois lados: versões diferentes falham na negociação sem mensagem clara.

Reverso (o pivô sai para a máquina de ataque), com autenticação:

```bash
# máquina de ataque:
chisel server --host <ip_da_interface_do_pivo> -p 8000 --reverse --auth 'pt:<senha_longa>'
# pivô:
./pt-<id>-chisel client --auth 'pt:<senha_longa>' <ip_da_maquina_de_ataque>:8000 R:127.0.0.1:1080:socks
```

- `R:127.0.0.1:1080:socks` abre o SOCKS em loopback da máquina de ataque. Para uma porta só: `R:127.0.0.1:13306:<ip_interno>:3306`. Para o loopback do pivô: `R:127.0.0.1:18080:127.0.0.1:8080`.
- Sem `--auth`, qualquer host que alcance a porta 8000 pode registrar túneis reversos na sua máquina.
- A senha do `--auth` aparece na linha de comando do pivô: use uma gerada para o engajamento, sem valor fora dele.

Direto (a máquina de ataque alcança o pivô):

```bash
# pivô:
./pt-<id>-chisel server --host <ip_do_pivo_na_rede_de_acesso> -p 8000 --auth 'pt:<senha_longa>'
# máquina de ataque:
chisel client --auth 'pt:<senha_longa>' <pivo>:8000 127.0.0.1:1234:<ip_interno>:80
```

Abre uma porta em escuta no pivô (8000): registre.

Fechar e remover:

```bash
# pivô:
pkill -f pt-<id>-chisel; rm ./pt-<id>-chisel
# máquina de ataque: encerrar o `chisel server`
```

Anote o hash do binário enviado na tabela de alterações; ajuda o cliente a reconhecer o artefato num alerta.

## socat

Relay de uma porta. Cria uma porta em escuta **no pivô**, que expõe o serviço interno a quem alcança o pivô naquela interface: amarre ao IP e restrinja a origem.

```bash
# pivô: só a máquina de ataque pode conectar
socat TCP-LISTEN:18080,bind=<ip_do_pivo_na_rede_de_acesso>,range=<ip_da_maquina_de_ataque>/32,fork,reuseaddr TCP:<ip_interno>:80
# máquina de ataque:
curl http://<pivo>:18080/
```

Para o loopback do pivô, troque o destino por `TCP:127.0.0.1:<porta>`. UDP: `UDP-LISTEN:<porta>,bind=…,range=…,fork UDP:<ip_interno>:<porta>`.

Fechar: `pkill -f 'TCP-LISTEN:18080'` e conferir com `ss -tlnp | grep 18080`.

Sem `bind=` o socat escuta em todas as interfaces; sem `range=` aceita qualquer origem. Se o firewall do pivô bloqueia a porta de entrada, não abra regra nele: escolha técnica reversa.
