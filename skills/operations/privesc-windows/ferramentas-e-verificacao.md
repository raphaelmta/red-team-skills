# Ferramentas e estado de verificação

Abra quando um comando dos outros recursos não existir no sistema ou recusar uma flag.

## Ferramentas

| Ferramenta | Uso | Observação |
|---|---|---|
| `whoami`, `sc`, `reg`, `schtasks`, `icacls`, `cmdkey`, `systeminfo` | Enumeração e conferência com nativos | Presentes em toda instalação |
| `Get-CimInstance`, `Get-HotFix` | Serviços e patches | Substituem `wmic`, ausente por padrão em builds recentes |
| `accesschk.exe` (Sysinternals) | Permissão efetiva em serviço, arquivo, diretório, registro | Enviado ao alvo |
| `winPEASx64.exe` / `winPEASany.exe` | Enumeração automatizada ampla | Projeto PEASS-ng; detectado por antivírus |
| `PowerUp.ps1`, `SharpUp.exe`, `PrivescCheck.ps1`, `Seatbelt.exe` | Checagens de elevação e contexto | Uma basta por passada |
| GodPotato, PrintSpoofer, JuicyPotato e variantes | `SeImpersonate` para SYSTEM | Dependem da build |
| `msfvenom` | Executável de serviço e MSI com carga de prova | Na máquina de ataque |
| WES-NG, `local_exploit_suggester` | Cruzar build com CVEs | Candidatos, não veredito |
| Process Monitor | Ver DLL procurada e não encontrada | Exige administrador |

Use builds oficiais dos projetos, com hash conferido; binário de terceiro de origem desconhecida não entra no alvo.

## Estado de verificação (2026-11-27)

**Conferido** (opções batem com `--help`, sem execução contra alvo), Kali Rolling, em 2026-11-26: `msfvenom` do Metasploit 6.5.7 (payload `windows/x64/exec`; formatos `exe`, `msi`, `dll`), módulos `post/multi/recon/local_exploit_suggester` e `exploit/windows/local/bypassuac_*` (existência), `impacket-smbserver` 0.13.1 (`shareName sharePath`), `python3 -m http.server`; por leitura do arquivo, `PowerUp.ps1` do PowerSploit 3.0.0 (`Invoke-AllChecks` é alias de `Invoke-PrivescAudit`).

**Não instalado** no sistema de conferência: SharpUp, Seatbelt, PrivescCheck, AccessChk, ferramentas da família Potato, WES-NG.

**Não verificado**, fila de laboratório (não havia host Windows na conferência):

- todo comando que roda no Windows: `whoami`, `sc` (incluindo a restauração de `binPath` com aspas), `reg`, `schtasks`, `icacls /save` e `/restore`, `takeown`, `robocopy /b`, `certutil`, `msiexec`, `fc`;
- as consultas `Get-CimInstance Win32_Service` com o filtro de caminho sem aspas, e `Get-HotFix`;
- formato `exe-service` do `msfvenom` e as opções `-smb2support`, `-username`, `-password` do `impacket-smbserver`;
- argumentos do winPEAS e de `Invoke-PrivescCheck` nas versões atuais;
- faixas de build das ferramentas de `SeImpersonate` e a técnica de UAC com `fodhelper.exe`;
- o comportamento do MSI de prova (terminar sem registrar produto).

Em outro sistema ou versão, confira a ajuda (`/?`, `--help`, `Get-Help`) antes de usar: a conferência não acompanha a skill.
