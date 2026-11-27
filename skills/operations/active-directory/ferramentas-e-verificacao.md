# Ferramentas e estado de verificação

Abra quando um comando dos outros recursos não existir no sistema ou recusar uma flag.

## Ferramentas

| Ferramenta | Uso no domínio | Nome do binário |
|---|---|---|
| Impacket | Roasting, DCSync, tickets, S4U, RBCD, DACL, dono de objeto, conta de máquina | `GetUserSPNs.py`, `GetNPUsers.py`, `secretsdump.py`, `ticketer.py`, `getST.py`, `getTGT.py`, `rbcd.py`, `dacledit.py`, `owneredit.py`, `addcomputer.py`, `raiseChild.py`; no pacote do Kali, `impacket-<nome>` sem `.py` |
| NetExec | Enumeração SMB e LDAP, política, spraying, coleta para BloodHound | `nxc` |
| BloodHound | Grafo de caminhos | Coletores: `bloodhound-python`, `SharpHound.exe` |
| Certipy | ADCS | `certipy` (pipx), `certipy-ad` (Kali) |
| OpenLDAP | Consultas LDAP dirigidas | `ldapsearch` |
| Samba | Grupos, senha e consultas por RPC | `net`, `rpcclient` |
| kerbrute | Enumeração de usuários e spraying por Kerberos | `kerbrute` |
| bloodyAD | Escrita de atributos | `bloodyAD` |
| hashcat, john | Quebra offline | `hashcat`, `john` |
| Rubeus, mimikatz, PowerView | Equivalentes no Windows | — |

Instalação por `pipx` (não verificada nesta revisão): `pipx install impacket`, `pipx install netexec`, `pipx install certipy-ad`, `pipx install bloodhound` (fornece `bloodhound-python`, compatível com o BloodHound legado; o coletor para a edição Community é outro pacote).

## Estado de verificação (2026-11-27)

As três categorias não são equivalentes.

**Conferido** (opções batem com `--help`, sem execução contra alvo), Kali Rolling, em 2026-11-26: `netexec` 1.5.1 (`--pass-pol`, `--users`, `--groups`, `--shares`, `--rid-brute`, `--kerberoasting`, `--asreproast`, `--bloodhound --collection`, `--continue-on-success`, `--no-bruteforce`), `impacket` 0.13.1, `certipy-ad` 5.1.0 (`find`, `req`, `auth`), `bloodhound-python` 1.9.0, `hashcat` 7.1.2, `ldapsearch` 2.6.14, `net` e `rpcclient` (samba 4.25.1), `gpp-decrypt` 0.1.

**Não instalado** no sistema de conferência, portanto não conferido: `kerbrute`, `enum4linux-ng`, `printerbug.py`, `bloodyAD`.

**Não verificado**, fila de laboratório:

- todo efeito contra alvo, inclusive os comandos inversos;
- ferramentas Windows (Rubeus, mimikatz, SharpHound, PowerView);
- módulo `-M gpp_password` do `nxc` e se `nxc ldap --dc-list` lista trusts;
- `bloodhound-python -c DCOnly` (o método existe na documentação; não foi conferido na versão instalada);
- `certipy req -sid`, `certipy template -save-configuration` / `-write-configuration` e `certipy relay` na série 5;
- `dacledit.py -action backup` / `restore`, `owneredit.py`, `rbcd.py -action remove`, `addcomputer.py -delete`;
- `bloodyAD set object … servicePrincipalName` para acrescentar e restaurar SPN;
- `ticketer.py` contra DC atualizado, com `-aesKey` e com `-extra-sid`;
- modos 19600 e 19700 do hashcat para tickets AES.

Em outro sistema ou versão, confira `--help` antes de usar: a conferência não acompanha a skill.
