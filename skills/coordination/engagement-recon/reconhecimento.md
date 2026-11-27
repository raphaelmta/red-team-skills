# Rota e reconhecimento inicial: comandos

Serve aos passos 4 e 5 do `SKILL.md`. `<limite>` é o valor de "Limite de taxa" do contrato.

## Rota

```bash
ip -br addr                              # interfaces e IPs da máquina de ataque
ip route get <alvo>                      # por qual interface e com qual IP de origem o tráfego sai
ping -c 2 <alvo>                         # ICMP pode estar filtrado: ausência de resposta não é ausência de host
```

IP de origem visto por um alvo público: consulte um serviço de eco de IP de sua confiança (por exemplo `curl -s https://ifconfig.me`). É uma requisição a terceiro que revela o seu IP a ele; o serviço não foi verificado nesta revisão.

## Passivo

```bash
dig +short <dominio> A <dominio> AAAA
dig +short <dominio> MX; dig +short <dominio> TXT; dig +short <dominio> NS
dig -x <ip> +short
```

Consultas a resolvedores públicos não tocam o alvo. Transferência de zona (`dig axfr`) toca o servidor de nomes do alvo: é ativa.

## Ativo, primeira passada

```bash
nmap -Pn -n --top-ports 1000 --max-rate <limite> -oA nmap-top <alvo>
nmap -sV -sC -p <portas_abertas> --max-rate <limite> -oA nmap-svc <alvo>
```

- A passada com `--top-ports` é rápida e incompleta: anote no inventário que as demais portas não foram olhadas. A varredura completa (`-p-`) fica registrada como pendente ou é feita aqui, se o limite de taxa permitir.
- `-sC` roda os scripts da categoria padrão, que são de descoberta; outras categorias (`vuln`, `brute`, `exploit`, `dos`) não são reconhecimento e não entram aqui.
- Em faixa de rede, liste primeiro os hosts ativos (`nmap -sn`) só se a faixa inteira está em escopo.

Web:

```bash
curl -s -D - -o /dev/null http://<alvo>/                 # cabeçalhos, redirecionamento, cookies
whatweb -a 1 http://<alvo>/                              # tecnologia, nível passivo (um pedido)
curl -s http://<alvo>/robots.txt; curl -s http://<alvo>/sitemap.xml
```

`whatweb -a 3` e acima fazem pedidos adicionais agressivos: fora do reconhecimento inicial.

Domínio Windows (só identificação; a enumeração é de `active-directory`):

```bash
nmap -Pn -n -p 53,88,135,389,445,636,3268 --max-rate <limite> <alvo>
dig +short _ldap._tcp.dc._msdcs.<dominio> SRV @<dns_interno>
```

## Registro

Para cada linha do inventário, o comando que a produziu e o horário. Versão tirada de banner entra como "banner"; só vira "confirmada" quando uma segunda fonte independente concorda (resposta do próprio serviço a uma consulta de versão, arquivo de pacote, página de administração).

## Estado de verificação (2026-11-27)

**Conferido** (opções batem com `--help`, sem execução contra alvo), Kali Rolling, em 2026-11-26: `nmap` 7.991, `curl` 8.22.0 (`-s`), `whatweb` 0.6.4, `dig` 9.20.30, `ip` de iproute2 7.3.0 (`ip route get`).

**Não verificado**, fila de laboratório: o serviço externo de eco de IP; `whatweb -a 1` como nível de um pedido só; `--max-rate` do nmap como forma de cumprir o limite do contrato; a consulta SRV de localização de DC; todo resultado contra alvo.

Em outro sistema ou versão, confira `--help` antes de usar.
