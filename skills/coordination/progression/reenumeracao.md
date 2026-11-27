# Reenumeração por contexto novo: comandos

Serve ao passo 3 do `SKILL.md`. Cada bloco responde a "o que este contexto abriu?". `<limite>` é o valor de "Limite de taxa" do contrato.

## A primeira passada foi parcial

```bash
nmap -p- -Pn -n --max-rate <limite> -oA nmap-all <alvo>          # todas as portas TCP
nmap -sV -sC -p <portas_novas> --max-rate <limite> -oA nmap-svc <alvo>   # versão e scripts padrão só nas novas
nmap -sU --top-ports 20 --max-rate <limite> <alvo>               # UDP mais comuns, se nunca foi olhado
```

Compare com a passada anterior e trabalhe só a diferença.

## Agora se conhece a tecnologia, um nome de host ou um diretório

```bash
ffuf -u http://<alvo>/FUZZ -w <lista_de_contexto> -e .php,.txt,.bak,.old -rate <limite> -mc all -fc 404
feroxbuster -u http://<alvo>/<diretorio_novo>/ -w <lista_de_contexto> -x php,txt,bak --rate-limit <limite> -n
gobuster dir -u http://<alvo>/ -w <lista_de_contexto> -x php,txt,bak --delay <intervalo>
```

- A extensão vem da tecnologia observada, não de uma lista fixa.
- `-n` no feroxbuster desliga a recursão; ligue por diretório, de propósito.
- No `ffuf`, a lista de extensões de `-e` leva o ponto; o formato não foi verificado em execução.

Vhosts e subdomínios, quando apareceu um nome de domínio:

```bash
ffuf -u http://<ip>/ -H 'Host: FUZZ.<dominio>' -w <lista_de_subdominios> -rate <limite> -fs <tamanho_da_resposta_padrao>
```

Meça antes o tamanho da resposta para um nome inexistente e filtre por ele.

Arquivos que valem um pedido direto: `/.git/HEAD`, `/.env`, `/robots.txt`, `/sitemap.xml`, cópias de editor (`index.php~`, `.index.php.swp`), `backup.zip`, `<nome_do_site>.zip`.

## Respostas tratadas como parede

```bash
curl -s -o /dev/null -D - http://<alvo>/<caminho>                       # cabeçalhos e redirecionamento
curl -s -o /dev/null -w '%{http_code} %{size_download}\n' http://<alvo>/<caminho>
curl -s -X OPTIONS -D - -o /dev/null http://<alvo>/<caminho>
```

`403` num diretório e `200` num arquivo dentro dele; `302` para login com corpo completo na resposta; tamanho diferente para usuário existente e inexistente: cada um vira hipótese na fila, com a skill web dona.

## Há credencial já comprovada num serviço

Reenumerar esse mesmo serviço autenticado é permitido aqui e soma ao saldo. Exemplos: listar shares e arquivos com a conta que já autenticou no SMB; navegar a área autenticada da aplicação; listar bancos e tabelas com a conta do banco.

O que **não** se faz aqui: levar a credencial a outro serviço ou host. Isso vira linha de "pares plausíveis" para `post-exploitation`.

## Há shell num host

Leitura local, sem enviar ferramenta:

```bash
ss -tlnp; ip -br addr; ip route                  # superfície interna -> pivoting-tunneling
id; sudo -n -l 2>&1 | head                       # sinal de elevação -> privesc-linux
ls -la /home /var/www /opt /srv 2>/dev/null
```

```cmd
netstat -ano & ipconfig /all & route print
whoami /priv & whoami /groups
```

Cada sinal vai para a skill dona; a enumeração completa de elevação, de credenciais e de rede interna é delas, não se repete aqui.

## Listas

Prefira listas de contexto (SecLists por tecnologia, palavras tiradas do próprio site) a listas grandes genéricas. No Kali, `seclists` fica em `/usr/share/seclists/`.

## Estado de verificação (2026-11-27)

**Conferido** (opções batem com `--help`, sem execução contra alvo), Kali Rolling, em 2026-11-26: `nmap` 7.991 (`-p`, `-sV`, `-sC`, `--script`, `--top-ports`), `ffuf` 2.3.0, `feroxbuster` 2.13.1, `gobuster` 3.8.2, `ss` de iproute2 7.3.0 (`-tlnp`), `curl` 8.22.0, `seclists` 2025.3.

**Não verificado**, fila de laboratório: `--max-rate` do nmap, `-rate` do ffuf, `--rate-limit` e `-n` do feroxbuster e `--delay` do gobuster como forma de cumprir o limite do contrato; o formato de `-e` do ffuf; `-mc all -fc 404`; todo resultado contra alvo.

Em outro sistema ou versão, confira `--help` antes de usar.
