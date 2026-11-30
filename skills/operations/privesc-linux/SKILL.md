---
name: privesc-linux
description: >
  Avalie elevação local user→root em Linux após foothold: sudo, SUID, capabilities,
  cron, serviços, credenciais e kernel. Priorize configuração antes de exploit de
  kernel; depois use post-exploitation.
---

# Elevação local em Linux

Com shell de usuário comum num host em escopo, descubra se há caminho até `uid=0` e prove-o com o menor
efeito possível. Enumere do mais barato para o mais arriscado: configuração primeiro, exploit de
corrupção de memória por último e só com permissão.

## Quando usar e quando não usar

**Use** quando já há shell como usuário não privilegiado em host Linux em escopo e a pergunta é a elevação local.

| Situação | Vai para |
|---|---|
| Host Windows | `privesc-windows` |
| Shell dentro de contêiner e a pergunta é cruzar até o host (capacidades, socket do runtime, montagens do host) | `container-escape` |
| Já é root e a pergunta é impacto, credenciais, lateral, persistência | `post-exploitation` |
| Serviço em loopback ou sub-rede interna que precisa ser alcançado de fora | `pivoting-tunneling` |
| Escolher CVE de kernel, sudo ou polkit por produto e versão, com fonte atual | `cve-watch` |
| Ainda não há shell no host | A skill que obtém o acesso (`web-exploitation`, `payload-delivery`) |
| Travou fora da elevação local, sem próximo passo | `progression` |

## Entrada exigida

| Entrada | Se faltar |
|---|---|
| `engagements/<id>/contract.md` com o host em escopo e elevação local em "Técnicas permitidas" (em CTF, o regulamento e a máquina) | Pare e volte a `engagement-recon` |
| `engagements/<id>/log.md` aberto, com o saldo de tentativas de autenticação | Abra antes do primeiro comando |
| Shell como usuário não privilegiado | Sem shell, a skill não se aplica. Shell sem TTY: estabilize antes de enumerar |
| Saída de `id`, `sudo -n -l` e `uname -a` (ou o que o operador já trouxe) | Colete no passo 2; saída já fornecida entra como está, sem repetir |
| Para enviar ferramenta ao host: "Persistência e modificações" permite arquivo temporário, e há via de transferência | Fique na enumeração manual |
| Para testar senha em `su` ou `sudo`: saldo disponível para a conta em "Tentativas de autenticação" | Registre a senha como candidata e não teste |
| Para vetor que altera o host (editar script de root, escrever em `/etc/passwd`, `/etc/sudoers`, unit, arquivo de serviço): item em "Persistência e modificações" e cópia do original guardada | Não altere; registre a pré-condição como "presente, não disparada" |
| Para exploit de CVE (kernel ou userland): permissão explícita e, no de kernel, tolerância a queda do host | Não execute; registre como candidato e passe a escolha a `cve-watch` |

## Fluxo de decisão

1. Confira contrato e saldo. Pedido parcial ("só este `sudo -l`", "só os SUID"): avalie o vetor pedido e use a saída reduzida.
2. Leia o que não custa nada: `id` (grupos), `sudo -n -l`, `uname -a`. Grupo `docker`, `lxd` ou `disk`, ou regra de sudo, já é vetor: vá ao passo 6. Recurso: [enumeracao.md](enumeracao.md).
3. Enumeração manual mínima: SUID/SGID, capabilities, cron e timers, serviços em escuta, arquivos sensíveis graváveis. Recurso: [enumeracao.md](enumeracao.md).
4. Se enviar ferramenta é permitido: linPEAS **sem** o modo que faz força bruta de `su`, e `pspy` para ver o que root executa. Recurso: [enumeracao.md](enumeracao.md).
5. Credencial em arquivo: a busca é a de `post-exploitation` (recurso de coleta em Linux). Senha achada vira candidata; testar em `su` ou `sudo` é autenticação e segue a regra de saldo.
6. Para cada candidato, confirme a pré-condição à mão (permissão real do arquivo, dono, quem executa) antes de qualquer abuso. Ordem: o que não altera o host, depois o que altera com cópia, depois exploit de CVE.
7. sudo, SUID, capabilities. Recurso: [vetores-sudo-suid-capabilities.md](vetores-sudo-suid-capabilities.md).
8. Cron, timers, PATH, wildcard, carga automática de interpretador, sockets e serviços locais. Recurso: [vetores-cron-path-servicos.md](vetores-cron-path-servicos.md).
9. Arquivos sensíveis graváveis, grupos privilegiados, NFS. Recurso: [vetores-arquivos-grupos-nfs.md](vetores-arquivos-grupos-nfs.md).
10. Nada de configuração cedeu: liste versão de kernel, sudo e polkit e passe a escolha da CVE a `cve-watch`; execute só com o gate. Recurso: [exploits-cve.md](exploits-cve.md).
11. Prove com `id` executado pelo vetor. Registre o caminho comando a comando.
12. Remova o que criou, restaure o que alterou, confira e feche a tabela de alterações.

## Regras e limites

**Tentativas de autenticação.** `su`, `sudo` com senha e `ssh` para `localhost` são logins e contam no saldo do `log.md`. Use `sudo -n -l`: sem `-n`, o sudo pede senha, e senha errada conta e gera alerta.

Senha achada se testa na conta a que pertence ou onde há indício concreto de reúso (mesmo dono, mesmo serviço), uma vez; não em todos os usuários do `/etc/passwd`. Em ambiente com `pam_faillock`, a conta local bloqueia como qualquer outra.

**Ferramenta automática.** O modo completo do linPEAS (`-a`) inclui força bruta de `su`: não use sem que o contrato cubra as tentativas. A saída das ferramentas é lista de candidatos; veredito só depois de conferência manual.

**Prova mínima.** A prova de root é a saída de `id` (e, se preciso, a leitura de um arquivo só de root) produzida pelo vetor. Shell SUID copiada, usuário novo com uid 0 e linha em `sudoers` são elevação para qualquer pessoa no host enquanto existirem: em ambiente de cliente não são prova aceitável; em CTF ou laboratório isolado são permitidas, registradas e removidas ao sair.

Se `post-exploitation` vai precisar de root, entregue o vetor reproduzível, não um atalho deixado no disco.

**Alteração com cópia.** Antes de editar um arquivo que root executa ou lê, guarde cópia com conteúdo, dono, modo e data, e restaure logo após a prova. Sobrescrever sem cópia é ação irreversível. Acrescentar a `/etc/passwd` ou `/etc/sudoers` com erro de sintaxe pode impedir login e sudo de todos: valide a linha antes e tenha uma segunda sessão aberta.

**Exploit de CVE.** O de kernel pode derrubar ou corromper o host; o de userland (sudo, polkit) não derruba o kernel, mas grava arquivos e pode deixar o serviço instável. Os dois exigem versão vulnerável confirmada, permissão explícita e PoC lido antes de rodar. Nunca como primeiro passo.

**Quem cria remove.** Ferramentas enviadas, saídas gravadas, bibliotecas e binários compilados, arquivos de wildcard, cópias SUID, contas, montagens, contêineres: tudo na tabela de alterações com o comando inverso, removido e conferido antes de sair.

**Item recebido aberto.** Túnel ou sessão que outra skill deixou em pé para este trabalho não se fecha enquanto a skill seguinte precisar dele: troque na linha da tabela o nome da dependente. Se o uso acaba aqui, limpe o host, execute o comando de remoção registrado e confira.

### Vereditos

| Condição observada | Veredito | Estado no contrato |
|---|---|---|
| Ferramenta destacou algo; ainda não conferido à mão | Candidato | `suspeita` |
| Pré-condição conferida, prova em andamento (por exemplo, esperando o cron) | Em teste | `em validação` |
| `id` devolveu `uid=0` ou `euid=0` pelo vetor, com o caminho reproduzível registrado | Privilégio obtido | `confirmada` |
| Pré-condição conferida e o vetor não foi disparado (gate fechado ou pedido só de avaliação) | Presente, não disparada | `inconclusiva`, com o gate que faltou |
| Conferência manual mostra que a condição não existe (não é gravável por você, não roda como root) | Falso positivo | `descartada` |
| Vetor detectado e testado, não cede, com o motivo | Caminho descartado | `descartada` |
| Todos os vetores de configuração descartados e nenhum exploit autorizado ou aplicável | Bloqueio legítimo | elevação `inconclusiva` se restou exploit não autorizado; `descartada` se nada restou |
| Vetor não avaliado por pedido parcial ou falta de ferramenta | Não avaliado | `inconclusiva`, com o vetor nomeado |
| Erro de ferramenta, shell caiu, saída truncada | Sem resposta | `inconclusiva`; repita a leitura, não conclua ausência |

## O que o revisor exige

Prova mínima é a saída de `id` com `uid=0` ou `euid=0` produzida pelo vetor nomeado, ou a leitura de um arquivo só de root, com comando, saída e horário guardados. Listagem de ferramenta (linPEAS, `find -perm`) mostra candidato, não elevação.

- O artefato mostra o vetor reproduzível (regra de sudo, binário e argumento, capability, arquivo gravável e quem o executa), não só o resultado final.
- Falsos positivos típicos: SUID padrão da distribuição, regra de `sudo` cujo binário e argumentos fixos não permitem escape, arquivo gravável que root nunca executa, cron que não roda mais, versão de kernel com correção retroportada, `id` lido de uma sessão que já era root.
- Shell SUID deixada no disco, conta com uid 0 ou linha em `sudoers` não são prova aceita em ambiente de cliente; sem a remoção registrada, o artefato é rejeitado.
- Pré-condição conferida sem disparo é `inconclusiva` com o gate que faltou; exploit de kernel sem permissão explícita invalida a prova.
- Pode reexecutar em leitura: `sudo -n -l`, listagem de SUID e capabilities, `stat` e `ls -l` do arquivo apontado, leitura de crontab e unit files. Não reexecuta o vetor, exploit, `su` nem login.

## Sinais e vetores

| Sinal lido | Vetor | Altera o host? | Recurso |
|---|---|---|---|
| Regra em `sudo -n -l` | Escape do binário permitido, `env_keep`, script gravável | Não, salvo script | [vetores-sudo-suid-capabilities.md](vetores-sudo-suid-capabilities.md) |
| Binário SUID root fora do padrão da distribuição | Escape, leitura ou escrita arbitrária | Depende do uso | [vetores-sudo-suid-capabilities.md](vetores-sudo-suid-capabilities.md) |
| Capability perigosa em binário executável por você | `cap_setuid`, `cap_dac_*` | Não | [vetores-sudo-suid-capabilities.md](vetores-sudo-suid-capabilities.md) |
| Tarefa de root com script, diretório ou wildcard gravável | Injeção na tarefa | Sim | [vetores-cron-path-servicos.md](vetores-cron-path-servicos.md) |
| Binário privilegiado chama comando sem caminho absoluto | PATH | Cria arquivo seu | [vetores-cron-path-servicos.md](vetores-cron-path-servicos.md) |
| Diretório de carga automática de interpretador gravável | Arquivo carregado por processo de root | Sim | [vetores-cron-path-servicos.md](vetores-cron-path-servicos.md) |
| Socket ou serviço de root acessível localmente | Docker socket, Redis, API interna | Depende | [vetores-cron-path-servicos.md](vetores-cron-path-servicos.md) |
| `/etc/passwd`, `/etc/shadow`, `/etc/sudoers` legível ou gravável | Leitura de hash; escrita | Escrita: sim | [vetores-arquivos-grupos-nfs.md](vetores-arquivos-grupos-nfs.md) |
| Grupo `docker`, `lxd`, `disk`, `shadow`, `adm` | Conforme o grupo | Contêiner criado | [vetores-arquivos-grupos-nfs.md](vetores-arquivos-grupos-nfs.md) |
| Export NFS com `no_root_squash` | SUID plantado pelo cliente | Sim | [vetores-arquivos-grupos-nfs.md](vetores-arquivos-grupos-nfs.md) |
| Versão vulnerável de kernel, sudo ou polkit | Exploit de CVE | Sim | [exploits-cve.md](exploits-cve.md) |

O que faz um teste válido parecer negativo:

- `sudo` com `secure_path` ou `env_reset` ignora o seu `PATH` e variáveis: o truque de PATH via sudo só existe se a regra os relaxa.
- Sistema de arquivos montado com `nosuid` anula SUID plantado ali (comum em `/tmp`, `/dev/shm`, NFS).
- `bash` e `dash` largam o euid ao iniciar sem `-p`: SUID em shell "não funciona" por isso.
- Cron de root pode não estar em nenhum crontab legível; só a observação de processos mostra.
- Wildcard só é explorável se o `*` expande num diretório gravável por você e o comando aceita a opção injetada.

**Estado de verificação (2026-11-27).** Opções de `sudo`, `find`, `getcap`, `ss`, `systemctl`, `openssl passwd`, `tar` e `linpeas.sh` conferidas com `--help` ou `man`; nenhum método de abuso foi executado, e `pspy` e `linux-exploit-suggester.sh` não estavam instalados. Detalhe em [ferramentas-e-verificacao.md](ferramentas-e-verificacao.md).

## Critério de saída

- **Pedido completo:** `uid=0` provado com vetor e caminho reproduzível no `log.md`; ou cada linha da tabela de sinais tem veredito com evidência.
- **Pedido parcial:** o vetor pedido tem veredito; os demais ficam "não avaliado", nomeados.
- **Em qualquer caso:** a tabela de alterações está fechada (removido ou restaurado e conferido, ou pendência com caminho e motivo; túnel ou sessão que a skill seguinte usa segue aberto, com ela nomeada na linha) e o saldo de tentativas está atualizado.
- Pare antes disso se o host ficar instável, numa condição de parada do contrato, ou quando só restar exploit sem permissão.

## Próxima skill

| Resultado | Vai para | Entrega |
|---|---|---|
| Shell que está dentro de contêiner e o limite a cruzar é o do host | `container-escape` | Sinal de contêiner e o que já foi enumerado |
| Root obtido | `post-exploitation` | O vetor reproduzível e o que já foi enumerado |
| Serviço interno ou sub-rede descobertos | `pivoting-tunneling` | Host, porta ou rede, evidência de escopo |
| Versão de kernel, sudo ou polkit pede escolha de CVE | `cve-watch` | Produto, versão exata, distribuição |
| Senha candidata que aponta para outro host ou serviço | `post-exploitation` | Credencial, origem, saldo |
| Bloqueio legítimo | `progression` | `log.md` com os vetores descartados |
| Caminho registrado e alterações fechadas | `report-retest` | `log.md` |

## Recursos

- [enumeracao.md](enumeracao.md) — leitura inicial, enumeração manual, linPEAS e pspy com transferência e remoção. Abra nos passos 2 a 4.
- [vetores-sudo-suid-capabilities.md](vetores-sudo-suid-capabilities.md) — conferência e prova por regra de sudo, binário SUID e capability. Abra no passo 7.
- [vetores-cron-path-servicos.md](vetores-cron-path-servicos.md) — tarefas agendadas, wildcard, PATH, carga automática de interpretador, sockets e serviços locais, com cópia e restauração. Abra no passo 8.
- [vetores-arquivos-grupos-nfs.md](vetores-arquivos-grupos-nfs.md) — arquivos sensíveis graváveis, grupos privilegiados e NFS. Abra no passo 9.
- [exploits-cve.md](exploits-cve.md) — como levantar versão, o que conferir antes de rodar um PoC e a lista de CVEs recorrentes, com data. Abra no passo 10, depois do gate.
- [ferramentas-e-verificacao.md](ferramentas-e-verificacao.md) — ferramentas e o que foi conferido em qual versão. Abra quando um comando faltar ou recusar uma flag.

## Referências

Consultadas em 2026-11-27.

- [GTFOBins](https://gtfobins.github.io/) — método por binário (sudo, SUID, capabilities).
- [PEASS-ng](https://github.com/peass-ng/PEASS-ng) — opções do linPEAS.
- [pspy](https://github.com/DominicBreuker/pspy)
- [sudo — manual do sudoers](https://www.sudo.ws/docs/man/sudoers.man/) e [avisos de segurança](https://www.sudo.ws/security/advisories/)
- [capabilities(7)](https://man7.org/linux/man-pages/man7/capabilities.7.html)
- `docs/engagement-contract.md` — campos do contrato, estados, saldo de tentativas e tabela de alterações.
