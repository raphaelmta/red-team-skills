# Ferramentas e estado de verificação

Abra quando um comando dos outros recursos não existir no sistema ou recusar uma flag.

## Ferramentas

| Ferramenta | Papel | Observação |
|---|---|---|
| `ssh` | Encaminhamento local, reverso, dinâmico e salto | Nativo; `permitlisten` e `restrict` em `authorized_keys` pedem OpenSSH 7.8 ou superior no servidor |
| `proxychains4` (proxychains-ng) | Leva ferramenta sem suporte a proxy por um SOCKS | Não funciona com binário ligado estaticamente |
| `chisel` | Túnel sobre HTTP/WebSocket | Binário único em Go, mesma versão nos dois lados |
| `ligolo-ng` | Interface roteada, com conexões abertas pelo agente | `proxy` e `agent`; console muda entre versões |
| `sshuttle` | Proxy TCP transparente sobre SSH | Python no pivô; root na máquina de ataque |
| `socat` | Relay de uma porta | Abre escuta no pivô |
| `plink.exe` | SSH em pivô Windows antigo | Prefira `ssh.exe` quando existir |
| Metasploit | Rota, SOCKS e encaminhamento por sessão | `post/multi/manage/autoroute`, `auxiliary/server/socks_proxy`, `portfwd` |

## Estado de verificação (2026-11-27)

**Conferido** (opções batem com `--help` ou `man`, sem montar túnel), Kali Rolling, em 2026-11-26: `ssh` de OpenSSH 10.6p1 (`-L`, `-R`, `-D`, `-J`, `-N`, `-f`), `proxychains4` 4.17, `socat` 1.8.1.3, `nmap` 7.991, `ip` e `ss` de iproute2 7.3.0, `nc` tradicional 1.10, Metasploit 6.5.7 (`post/multi/manage/autoroute`, `auxiliary/server/socks_proxy`, `portfwd`; o script `run autoroute` existe e avisa que foi substituído pelo módulo).

**Não instalado** no sistema de conferência: `chisel`, `ligolo-ng`, `sshuttle`.

**Não verificado**, fila de laboratório:

- o funcionamento de qualquer túnel e de cada comando de fechamento;
- `authorized_keys` com `restrict,port-forwarding,permitlisten=…` e usuário com shell `nologin` aceitando `ssh -N -R`;
- `ssh -R 127.0.0.1:<porta>` sem destino como SOCKS reverso;
- `plink.exe` com `-batch`, `-hostkey` e `-i`, e se grava chave de host no registro;
- chisel: `--auth`, `--host`, a forma `R:127.0.0.1:1080:socks`;
- ligolo-ng: `-laddr`, `-accept-fingerprint`, `start --tun` / `tunnel_start`, o endereço `240.0.0.1` para o loopback do agente, `listener_add`, e o comportamento de `nmap -sS` e de `-PE` pela interface;
- socat com `bind=` e `range=` juntos;
- sshuttle: remoção das regras após encerramento forçado;
- Metasploit: opções `CMD`, `SUBNET`, `NETMASK` do `autoroute`, padrão de `SRVHOST` do `socks_proxy`, `portfwd add -L`;
- `nc -zv` na variante instalada no alvo (OpenBSD, tradicional e ncat diferem).

Em outro sistema ou versão, confira `--help` antes de usar: a conferência não acompanha a skill.
