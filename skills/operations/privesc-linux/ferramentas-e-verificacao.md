# Ferramentas e estado de verificação

Abra quando um comando dos outros recursos não existir no sistema ou recusar uma flag.

## Ferramentas

| Ferramenta | Uso | Observação |
|---|---|---|
| `sudo -n -l` | Regras de sudo do usuário, sem pedir senha | Nativo |
| `find`, `getcap`, `ss`, `systemctl`, `namei`, `stat` | Enumeração manual | Nativos; `getcap` vem do pacote de libcap |
| `linpeas.sh` | Enumeração automatizada ampla | Projeto PEASS-ng; no Kali, pacote `peass` |
| `pspy` | Observar processos de outros usuários sem root | Binário estático enviado ao alvo |
| `linux-exploit-suggester.sh` | Cruzar kernel com exploits públicos | Sujeito a falso positivo por backport |
| `ltrace`, `strace`, `strings` | Ver o que um binário próprio executa | Nem sempre presentes no alvo |
| GTFOBins | Método por binário | Consulta, não ferramenta |

## Estado de verificação (2026-11-27)

**Conferido** (opções batem com `--help` ou `man`, sem execução contra alvo), Kali Rolling, em 2026-11-26: `linpeas.sh` do pacote `peass` 20261019 (`-a`), `sudo` 1.9.17p2 (`-l`), `find` 4.11.0 (`-perm`, `-exec`, `-quit`), `getcap` de libcap 2.78 (`-r`), `ss` de iproute2 7.3.0, `systemctl list-timers --all` e `busctl list` de systemd 262, `openssl passwd` 3.6.5, `showmount -e` de nfs-common 3.1.1, `tar` 1.35 (`--checkpoint`, `--checkpoint-action`), `docker run` 28.5.2 (`-v`, `--rm`), `gcc` 16.2.0.

**Não instalado** no sistema de conferência: `pspy`, `linux-exploit-suggester.sh`, `ltrace`, `strace`.

**Não verificado**, fila de laboratório:

- todos os métodos de prova e restauração (escapes de sudo, SUID e capabilities, `LD_PRELOAD`, wildcard, PATH, `.pth`, `/etc/passwd`, NFS, docker, lxd);
- `sudo -n -l` como forma de nunca gerar tentativa de senha em todas as configurações de PAM;
- opções `-s` e `-o` do linPEAS e a execução por `curl | sh` sem gravar em disco;
- `openssl passwd -6` na versão do alvo (versões antigas só têm `-1`);
- as faixas de versão das CVEs em [exploits-cve.md](exploits-cve.md).

Em outro sistema ou versão, confira `--help` antes de usar: a conferência não acompanha a skill.
