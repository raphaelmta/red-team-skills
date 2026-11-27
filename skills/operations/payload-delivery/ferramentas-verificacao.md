# Payload: ferramentas e estado de verificação

Abra para escolher ferramenta ou saber o que foi conferido.

| Ferramenta | Uso |
|---|---|
| `msfvenom` | Gerar payload em formato e arquitetura escolhidos |
| `msfconsole`, `exploit/multi/handler` | Receber sessão de payload do framework |
| Sliver (servidor e cliente) | Implante e listener quando o trabalho pede C2 de exercício |
| `nc`, `socat` | Listener para shell stageless |
| `rlwrap` | Histórico e edição no shell recebido |
| `python3 -m http.server`, `impacket-smbserver` | Servir o artefato durante a entrega |
| `wget`, `curl`, `Invoke-WebRequest`, `certutil` | Baixar no alvo |
| `pwncat-cs` | Listener com ajuste automático de TTY |

## Estado (conferência de 2026-11-26, Kali Rolling)

`conferido` quer dizer que a opção ou o nome existe no `--help` ou na listagem da versão indicada; nenhum artefato foi gerado e nada foi executado contra alvo.

| Item | Estado |
|---|---|
| Metasploit 6.5.7: `msfvenom -p`, `-f`, `-o`, `-l payloads`, `-l formats`; formatos `exe`, `dll`, `elf`, `raw`, `psh`; `exploit/multi/handler`; `ExitOnSession` | `conferido` |
| Payloads `windows/x64/meterpreter/reverse_tcp`, `linux/x64/meterpreter/reverse_tcp`, `windows/x64/shell_reverse_tcp` | `conferido` na listagem |
| Payloads stageless `linux/x64/shell_reverse_tcp`, `linux/x64/meterpreter_reverse_tcp`, `windows/x64/meterpreter_reverse_https` | `não verificado` nesta revisão (acrescentados em 2026-11-27): confira em `msfvenom -l payloads` |
| `impacket-smbserver` 0.13.1: `-smb2support` | `conferido`; `-ip` `não verificado` |
| `python3 -m http.server` (3.14); opção `--bind` | `conferido`; `--bind` `não verificado` nesta revisão |
| `wget` 1.25.0, `socat` 1.8.1.3 | `conferido` |
| `nc` tradicional: `-lvnp` | `conferido`; `-s` `não verificado` |
| `ncat`, `rlwrap`, `pwncat-cs`, Sliver | Não instalados no sistema de conferência; comandos `não verificado` |
| `certutil`, `Invoke-WebRequest`, `Test-NetConnection` (Windows) | `não verificado` |
| Entrega e callback contra alvo | `não verificado` |

Em outro sistema ou versão, confira `--help` antes de usar.
