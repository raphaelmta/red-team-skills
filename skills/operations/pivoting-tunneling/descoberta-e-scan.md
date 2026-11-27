# Superfície interna do pivô, teste de rota e varredura pelo túnel

Serve aos passos 2, 6 e 7 do `SKILL.md`.

## O que o pivô enxerga

Linux:

```bash
ss -tlnp; ss -ulnp          # escuta TCP e UDP, inclusive 127.0.0.1 (netstat -antup onde não há ss)
ip -br addr                 # interfaces: procure sub-rede diferente da sua
ip route                    # para onde o pivô sabe ir
ip neigh                    # vizinhos já conhecidos, sem enviar pacote
cat /etc/hosts /etc/resolv.conf
```

Windows:

```cmd
netstat -ano
ipconfig /all
route print
arp -a
```

Leitura: interface ou rota para sub-rede que a máquina de ataque não alcança é rede do outro lado; serviço escutando só em `127.0.0.1` é superfície que o scan externo não viu; a tabela de vizinhos dá hosts vivos de graça. Tudo isso é leitura local e não toca a rede interna.

Antes de montar túnel para uma sub-rede, confira que ela é a do contrato: redes internas diferentes usam as mesmas faixas privadas.

## Teste de rota

Um `host:porta` em escopo, uma conexão:

```bash
nc -zv 127.0.0.1 <porta_local>                         # encaminhamento de porta
proxychains4 -q nc -zv <ip_interno> <porta>            # SOCKS
curl -s -o /dev/null -w '%{http_code}\n' --socks5-hostname 127.0.0.1:1080 http://<ip_interno>/
nc -zv <ip_interno> <porta>                            # rede roteada (ligolo-ng, sshuttle)
```

Guarde comando e saída: é a evidência do veredito.

## Varredura por tipo de túnel

Vale o "Limite de taxa" do contrato; as opções abaixo são o teto técnico, não a autorização.

SOCKS (proxychains):

```bash
proxychains4 -q nmap -sT -Pn -n --max-rate <limite> -p 22,80,443,445,3389 <ip_interno>
```

- `-sT`: só conexão completa atravessa SOCKS.
- `-Pn`: descoberta por ping não atravessa; sem isso o nmap dá o host como inativo.
- `-n`: não resolva nomes pela máquina de ataque.
- Sem `-sU`, sem `-O`, sem scripts que usam pacote bruto. Lista curta de portas: cada porta é uma conexão pelo proxy.

Em `/etc/proxychains4.conf`: `proxy_dns` ligado faz a resolução passar pelo proxy; desligado, o nome é resolvido pela máquina de ataque, o que falha para nomes internos e revela a consulta ao seu DNS.

sshuttle (proxy transparente): mesmas restrições do SOCKS, sem o prefixo `proxychains4`.

```bash
nmap -sT -Pn -n --max-rate <limite> -p 22,80,443,445 <ip_interno>
```

ligolo-ng (interface roteada, conexões abertas pelo agente):

```bash
nmap -sT -Pn -n --max-rate <limite> -p 22,80,443,445,3389 <ip_interno>
nmap -sU -Pn -n --max-rate <limite> -p 53,161 <ip_interno>
nmap -sn -PE -n <ip_interno>                             # descoberta por eco ICMP
```

SYN scan (`-sS`) pela interface do ligolo-ng pode marcar portas fechadas como abertas; a documentação do projeto recomenda varredura de conexão ou `--unprivileged`. Não verificado em laboratório nesta revisão.

## Varredura a partir do próprio pivô

Evita a lentidão do proxy, e roda no host do cliente: o tráfego é dele, e ferramenta enviada entra na tabela de alterações.

```bash
# uma porta, hosts da tabela de vizinhos, sem enviar binário (bash com /dev/tcp):
for h in $(ip neigh | awk '{print $1}'); do
  (timeout 1 bash -c "echo >/dev/tcp/$h/445") 2>/dev/null && echo "$h:445 aberto"
done
```

Partir da tabela de vizinhos limita a varredura a hosts que o pivô já conhece, mas vizinho conhecido não é host em escopo: retire da lista o que não está no contrato antes de rodar. Percorrer a sub-rede inteira (`seq 1 254`) é varredura de faixa: só com a faixa em escopo e dentro do limite de taxa; acrescente `sleep` entre conexões para respeitá-lo.

## Depois de mapear

Ferramenta com suporte nativo a SOCKS (`curl --socks5-hostname`, navegador, a maioria das de HTTP) dispensa `proxychains4`. As ligadas estaticamente ignoram `proxychains4`, que funciona por pré-carga de biblioteca: para elas, encaminhamento de porta ou interface roteada. O teste do serviço em si é da skill do serviço.
