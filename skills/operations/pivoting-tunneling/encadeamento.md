# Segundo salto

Serve ao passo 8 do `SKILL.md`. A rede C só é vista pelo host 2, que está na rede B, vista só pelo host 1. O destino em C precisa estar no contrato tanto quanto o primeiro, e o host 2 precisa ser um acesso já confirmado e registrado.

Cada salto soma latência e um ponto de falha. Se um único serviço em C basta, encadeie encaminhamentos de porta em vez de montar duas redes roteadas.

## SSH

Uma porta em C, saltando pelos dois:

```bash
ssh -N -J <user1>@<host1> -L 127.0.0.1:18443:<ip_em_C>:443 <user2>@<host2>
```

SOCKS que sai pelo host 2:

```bash
ssh -N -J <user1>@<host1> -D 127.0.0.1:1081 <user2>@<host2>
```

Com `-J` só existe um processo na máquina de ataque e nada em escuta no host 1. É a forma preferida quando há SSH nos dois.

## proxychains com dois SOCKS

Quando os dois saltos são SOCKS separados (por exemplo, chisel no primeiro e SSH no segundo), liste-os em ordem num arquivo próprio:

```
strict_chain
[ProxyList]
socks5 127.0.0.1 1080     # sai pelo host 1
socks5 127.0.0.1 1081     # alcançado através do primeiro; sai pelo host 2
```

`strict_chain` exige todos, na ordem. `dynamic_chain` pula proxy que não responde, o que pode fazer o tráfego sair pelo salto errado sem aviso.

## ligolo-ng

Segundo agente no host 2, conectando ao mesmo proxy. Como o host 2 não alcança a máquina de ataque, abra no primeiro agente um `listener_add` que entregue ao proxy:

```
# sessão do host 1:
listener_add --addr <ip_do_host1_na_rede_B>:11601 --to 127.0.0.1:11601 --tcp
```

```bash
# host 2:
./pt-<id>-agent -connect <ip_do_host1_na_rede_B>:11601 -accept-fingerprint <fingerprint>
```

Cada sessão usa a sua interface e a sua rota:

```bash
sudo ip tuntap add user "$(whoami)" mode tun pt-ligolo2 && sudo ip link set pt-ligolo2 up
sudo ip route add <sub-rede_C> dev pt-ligolo2
```

No console, selecione a sessão do host 2 e inicie o túnel na `pt-ligolo2`.

## chisel

O host 1 roda um servidor chisel na interface da rede B; o host 2 conecta nele como cliente reverso, e a porta resultante no host 1 é levada à máquina de ataque pelo túnel do primeiro salto. Abre porta em escuta no host 1: amarre ao IP da rede B e use `--auth`.

## Ordem de fechamento

De dentro para fora: primeiro o que está no host 2 (agente, processo, binário), depois o listener ou servidor no host 1, depois o túnel do primeiro salto, por fim rotas e interfaces na máquina de ataque. Fechar o primeiro salto antes corta o acesso de que você precisa para limpar o segundo; se acontecer, o que ficou no host 2 vira pendência com caminho e nome do processo.
