# ligolo-ng e sshuttle

Serve ao passo 5 do `SKILL.md` quando o trabalho pede a rede inteira. Nenhuma das duas estava instalada na conferência; os comandos do console do ligolo-ng mudaram entre versões. Confira `help` no console e `sshuttle --help`.

## ligolo-ng

Dois componentes: `proxy` na máquina de ataque e `agent` no pivô. O agente não precisa de privilégio. A interface `tun` fica na máquina de ataque; as conexões para a rede interna são abertas pelo agente.

Máquina de ataque:

```bash
sudo ip tuntap add user "$(whoami)" mode tun pt-ligolo
sudo ip link set pt-ligolo up
./proxy -selfcert -laddr <ip_da_interface_do_pivo>:11601
```

Pivô:

```bash
./pt-<id>-agent -connect <ip_da_maquina_de_ataque>:11601 -accept-fingerprint <fingerprint mostrado pelo proxy>
```

`-ignore-cert` também conecta, sem verificar com quem: aceitável em laboratório isolado, não em rede de cliente.

Console do proxy:

```
session                 # escolher a sessão do agente
ifconfig                # redes que o agente enxerga
start --tun pt-ligolo   # versões antigas: `start`; recentes: `tunnel_start --tun pt-ligolo`
```

Máquina de ataque, rota só para a sub-rede em escopo:

```bash
sudo ip route add <sub-rede_em_escopo> dev pt-ligolo
```

Versões recentes criam interface e rota pelo console (`interface_create`, `interface_add_route`); o método com `ip` funciona em qualquer uma.

### Loopback do agente

A rota da sub-rede não alcança serviços amarrados a `127.0.0.1` no pivô. O ligolo-ng reserva um endereço para isso: conexões a `240.0.0.1` saem no loopback do agente.

```bash
sudo ip route add 240.0.0.1/32 dev pt-ligolo
curl http://240.0.0.1:8080/
```

Não verificado em laboratório nesta revisão; se a versão em uso não tiver o recurso, use `ssh -L` ou chisel para a porta.

### Conexão de volta (`listener_add`)

`listener_add` faz o contrário: abre uma porta **no agente** e entrega as conexões recebidas a um endereço do lado do proxy. Serve para um host interno alcançar a máquina de ataque (retorno de uma prova, segundo agente). É porta em escuta no pivô: registre.

```
listener_add --addr 0.0.0.0:<porta_no_pivo> --to 127.0.0.1:<porta_local> --tcp
listener_list
listener_stop <id>
```

`0.0.0.0` aqui expõe a porta em todas as interfaces do pivô; use o IP da interface interna quando só a rede interna precisa alcançar.

### Fechar e remover

```
# console: stop (ou tunnel_stop), e encerrar o proxy
```

```bash
# máquina de ataque:
sudo ip route del <sub-rede_em_escopo> dev pt-ligolo
sudo ip route del 240.0.0.1/32 dev pt-ligolo 2>/dev/null
sudo ip link del pt-ligolo
# pivô:
pkill -f pt-<id>-agent; rm ./pt-<id>-agent
```

Conexões que "travam" depois do handshake pela interface: suspeite de MTU e reduza (`sudo ip link set pt-ligolo mtu 1250`).

## sshuttle

Proxy TCP transparente sobre SSH. Requer SSH e Python no pivô; não envia binário e não cria interface. Na máquina de ataque, precisa de root para instalar regras de firewall que desviam o tráfego.

```bash
sshuttle -r <user>@<pivo> <sub-rede_em_escopo>
sshuttle --dns -r <user>@<pivo> <sub-rede_em_escopo>          # resolve nomes pelo pivô
sshuttle -r <user>@<pivo> <sub-rede_A> <sub-rede_B> -x <ip_a_excluir>
```

- Carrega TCP; com `--dns`, as consultas DNS. Não carrega ICMP (`ping` não funciona) nem UDP em geral.
- `--dns` desvia **todas** as consultas DNS da máquina de ataque para o resolvedor do pivô enquanto durar, inclusive as de outras atividades: o cliente passa a ver esses nomes.
- Não use `0/0`: todo o tráfego da máquina de ataque sairia pelo host do cliente.

Fechar: `Ctrl-C` no processo; ele remove as próprias regras. Se for morto com `kill -9`, as regras ficam: confira com `sudo nft list ruleset | grep -i sshuttle` (ou `iptables -t nat -S | grep -i sshuttle`) e remova.
