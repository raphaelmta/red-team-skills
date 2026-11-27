---
name: pivoting-tunneling
description: >
  Alcance serviço ou rede interna em escopo a partir de host já comprometido com SSH,
  SOCKS, chisel, ligolo ou proxychains. Use para porta em loopback, sub-rede interna ou
  falta de rota; registre e reverta túneis.
---

# Pivoting e túneis

Com um host já comprometido que enxerga o que a máquina de ataque não alcança (porta em loopback, segunda
interface, sub-rede interna), monte o menor túnel que dá alcance ao destino em escopo, prove a rota e
registre tudo o que foi aberto para fechar depois.

## Quando usar e quando não usar

**Use** quando o obstáculo é alcance: serviço amarrado a `127.0.0.1` no pivô, sub-rede que a máquina de ataque não roteia, ou falta de rota até um alvo em escopo.

| Situação | Vai para |
|---|---|
| Avaliar impacto, credenciais ou reúso no host já acessado | `post-exploitation` |
| Ainda não há acesso a nenhum host | A skill do vetor (`web-exploitation`, `payload-delivery`) ou `engagement-recon` |
| Falta privilégio no pivô, não rota | `privesc-linux` / `privesc-windows` |
| Não se sabe se há rede interna nem o que tentar | `progression` |
| O serviço já está alcançável e a pergunta é como testá-lo | A skill do serviço (`web-exploitation`, `active-directory`, …) |

## Entrada exigida

| Entrada | Se faltar |
|---|---|
| Acesso confirmado ao pivô (shell, SSH ou sessão), registrado no `engagements/<id>/log.md` | Pare e volte à skill que abre o acesso |
| Rede ou serviço de destino em "Ativos e contas em escopo" de `engagements/<id>/contract.md` | Pare: rede vista pelo pivô não é rede autorizada. Registre o que foi visto e peça a decisão (`engagement-recon` atualiza o contrato) |
| "Persistência e modificações" permite processo, porta e binário temporários no pivô | Use só o que é nativo e não grava nada (`ssh -L`, `ssh -D`, `ssh -J`) ou pergunte |
| Para varrer pelo túnel ou a partir do pivô: "Limite de taxa" e, em ambiente monitorado, aviso ao contato de deconfliction | Limite-se a testar o `host:porta` que motivou o túnel |
| Para túnel reverso: IP e porta da máquina de ataque alcançáveis pelo pivô, e listener aprovado em "Provas OOB e cloud" quando a máquina de ataque está fora da rede do cliente | Use encaminhamento direto, ou outra técnica da tabela |
| Tabela de alterações do `log.md` aberta | Abra antes do primeiro túnel |

## Fluxo de decisão

1. Confira escopo do destino e o que o contrato permite criar no pivô. Pedido parcial ("só alcançar a porta X"): passos 2, 3, 5 e 6, e saída reduzida.
2. Leia o que o pivô enxerga: portas em escuta, interfaces, rotas, vizinhos, DNS. Recurso: [descoberta-e-scan.md](descoberta-e-scan.md).
3. Escolha a técnica pela restrição do ambiente, na tabela "Escolha da técnica": a que cria menos coisa no pivô e passa só o necessário.
4. O pivô aceita conexão de entrada da máquina de ataque? Se não, modo reverso, com credencial descartável e restrita (regra "Credencial da máquina de ataque no pivô").
5. Escreva a linha na tabela de alterações (o quê, onde, comando de remoção) e monte o túnel, com toda escuta amarrada a `127.0.0.1` ou a um IP e origem específicos. Recursos: [ssh.md](ssh.md), [chisel-socat.md](chisel-socat.md), [ligolo-sshuttle.md](ligolo-sshuttle.md), [metasploit.md](metasploit.md).
6. Prove a rota com um teste barato a um `host:porta` em escopo e atribua o veredito.
7. Precisa mapear além de um serviço? Varra pelo túnel conforme o tipo dele, dentro do limite de taxa. Recurso: [descoberta-e-scan.md](descoberta-e-scan.md).
8. Rede seguinte só visível de um host interno: repita do passo 1 para o segundo salto (o destino novo também precisa estar em escopo). Recurso: [encadeamento.md](encadeamento.md).
9. Atualize o inventário do `log.md`: destino, porta, método, e o túnel como dependência.
10. Terminou o uso: feche túneis, rotas, interfaces e listeners, apague binários, confira e feche a tabela de alterações. Se outra skill vai usar o túnel, siga a regra "Túnel entregue aberto".

## Regras e limites

**Escopo do destino.** O túnel dá alcance técnico a tudo o que o pivô vê; a autorização continua sendo a do contrato. SOCKS e interface roteada alcançam a rede inteira: quando só um serviço está em escopo, prefira o encaminhamento de uma porta.

**Menor túnel.** Uma porta antes de SOCKS; SOCKS antes de rede roteada; nativo antes de binário enviado.

**Escuta só onde precisa.** Toda porta aberta por você escuta em `127.0.0.1` da máquina de ataque. Porta aberta no pivô expõe o serviço interno a quem alcança o pivô: amarre ao IP certo e restrinja a origem. SOCKS ou relay em `0.0.0.0` é porta de entrada para terceiros.

**Credencial da máquina de ataque no pivô.** Túnel reverso por SSH faz o pivô autenticar na máquina de ataque. Nunca use a sua conta nem senha em linha de comando (fica no histórico e na lista de processos do pivô): crie um usuário só para o túnel, sem shell, com chave descartável restrita a encaminhamento, e remova usuário e chave ao fim. A chave privada gerada no pivô é arquivo criado por você.

**Varredura.** Varrer pelo túnel ou a partir do pivô é varredura como qualquer outra: escopo, "Limite de taxa" e lista curta de portas. O tráfego sai com o IP do pivô; para a defesa do cliente, é o host dele que está varrendo. Avise o contato de deconfliction quando o contrato pedir.

**Túnel entregue aberto.** Um túnel em uso por outra skill fica na tabela de alterações como item aberto, com o nome da skill que depende dele e o comando de remoção completo: cada processo, binário, chave, usuário, rota e interface do túnel, dos dois lados, na ordem de fechamento. Quem recebe não deveria precisar abrir os recursos desta skill para fechar.

Quando o uso termina, quem está com o trabalho limpa primeiro o que criou nos hosts que só alcança pelo túnel, depois executa o comando registrado e confere. Se o trabalho segue para outra skill que ainda precisa do túnel, quem passa troca na linha o nome da dependente; remove quem encerra o último uso. O engajamento não chega a `report-retest` com túnel aberto.

**Estabilidade.** Túnel que cai no meio de uma prova deixa o teste da skill seguinte "sem resposta", não negativo. Use keepalive e sessão persistente na máquina de ataque, e tenha o comando de subida no `log.md`.

### Vereditos

| Condição observada | Veredito | Estado no contrato |
|---|---|---|
| O pivô mostra interface, rota ou porta em loopback; nenhum túnel montado ainda | Superfície interna vista | `suspeita` |
| Túnel montado, teste de rota em andamento | Em teste | `em validação` |
| Conexão TCP da máquina de ataque a um `host:porta` interno que antes não respondia (`nc -zv`, `curl` ou `nmap -sT -Pn` marcando `open`), com comando e saída guardados | Rota estabelecida | `confirmada` |
| O túnel funciona e só parte dos destinos responde | Rota parcial | `confirmada` para o que respondeu; `inconclusiva` para o resto, com a lista |
| Túnel vivo, tipo de varredura correto, sub-rede conferida, e o destino recusa ou filtra | Sem rota por este pivô | `descartada`, com o que foi conferido |
| O túnel não sobe, cai, ou a ferramenta falha | Sem resposta | `inconclusiva`; não é "sem rota" |
| Destino visto e fora do escopo, ou contrato não permite o que a técnica cria | Não testado | `inconclusiva`, com o gate que faltou |

Antes de "sem rota": o túnel está vivo? a varredura foi de conexão completa e sem descoberta por ping? a sub-rede mirada é a que aparece nas rotas do pivô? o firewall do pivô ou da máquina de ataque bloqueia a porta do túnel?

## Escolha da técnica

| Restrição | Técnica | O que passa | O que cria |
|---|---|---|---|
| SSH no pivô; um serviço, inclusive em loopback do pivô | `ssh -L` | Uma porta TCP | Só o processo `ssh` na máquina de ataque |
| SSH no pivô; vários destinos | `ssh -D` + `proxychains4` | TCP por SOCKS | Idem |
| SSH no pivô; só quer sessão num host interno | `ssh -J` | Uma sessão SSH | Nada |
| Pivô só sai, tem cliente SSH | `ssh -R` | Uma porta TCP, ou SOCKS com `-R <porta>` | Usuário de túnel na máquina de ataque; chave no pivô |
| Pivô Windows sem OpenSSH | `plink.exe` | Como `ssh` | Binário e chave no pivô |
| Sem SSH; pivô sai por HTTP | `chisel` | Porta ou SOCKS | Binário e processo no pivô |
| Sem nada além de `socat` | `socat` | Uma porta TCP ou UDP | **Porta em escuta no pivô** |
| SSH e Python no pivô; ferramenta não aceita SOCKS | `sshuttle` | TCP de sub-redes (e DNS) | Regras de firewall na máquina de ataque |
| Precisa de UDP, ICMP ou muitas ferramentas na rede inteira | `ligolo-ng` | TCP, UDP, eco ICMP | Binário e processo no pivô; interface e rotas na máquina de ataque |
| Já há sessão Meterpreter | `autoroute`, `socks_proxy`, `portfwd` | TCP | Rotas e jobs no framework |

Diferenças que mudam o resultado de um teste:

- **SOCKS** (ssh `-D`, chisel, `socks_proxy`): só TCP de conexão completa. Sem SYN scan, sem ICMP, sem UDP na prática. Resolução de nomes depende de `proxy_dns`.
- **sshuttle** não é interface de rede: é proxy TCP transparente. Carrega TCP e, com `--dns`, DNS; não carrega ICMP nem UDP em geral, e SYN scan por ele devolve resultado falso.
- **ligolo-ng** cria interface `tun` na máquina de ataque, mas quem abre as conexões é o agente, em modo usuário: TCP, UDP e eco ICMP funcionam; pacotes forjados (SYN scan) são traduzidos e podem marcar porta fechada como aberta.
- **Serviço em loopback do pivô:** `ssh -L <porta_local>:127.0.0.1:<porta>` resolve. Por ligolo-ng, `127.0.0.1` do agente não é alcançável pela rota da sub-rede; há um endereço reservado para isso (ver o recurso).

**Estado de verificação (2026-11-27).** Opções de `ssh`, `proxychains4`, `socat`, `nmap` e dos módulos do Metasploit conferidas com `--help` ou `man`; `chisel`, `ligolo-ng`, `sshuttle` e `plink.exe` não estavam instalados, e nenhum túnel foi montado. Detalhe em [ferramentas-e-verificacao.md](ferramentas-e-verificacao.md).

## Critério de saída

- **Pedido completo:** cada destino em escopo que motivou o trabalho tem veredito da tabela, com comando e saída no `log.md`, e o inventário lista destino, porta e método.
- **Pedido parcial:** o `host:porta` pedido tem veredito; o resto da superfície vista fica listado como não testado.
- **Em qualquer caso:** cada túnel, porta, processo, rota, interface, usuário, chave e binário está na tabela de alterações, removido e conferido; ou aberto, com a skill que depende dele e o comando de remoção.
- Pare antes disso numa condição de parada do contrato, se o pivô ficar instável, ou quando o próximo salto exigir destino fora do escopo.

## Próxima skill

| Resultado | Vai para | Entrega |
|---|---|---|
| Rota estabelecida até um serviço | A skill do serviço (`web-exploitation`, `web-api-authorization`, `jwt-pentest`, `active-directory`) | Endereço e porta locais do túnel, tipo do túnel e o que ele não carrega, item aberto na tabela de alterações |
| Acesso obtido a um host interno pelo túnel | `post-exploitation`; para elevar nele, `privesc-linux` / `privesc-windows` | Host, conta, e o túnel como item aberto na tabela de alterações |
| Rota parcial, sem rota, ou rede nova sem próximo passo | `progression` | `log.md` com o que respondeu e o que não |
| Destino visto fora do escopo | `engagement-recon` | O que foi visto e por qual pivô |
| Prova concluída e túneis fechados | `report-retest` | `log.md` |

## Recursos

- [descoberta-e-scan.md](descoberta-e-scan.md) — o que ler no pivô (Linux e Windows), teste de rota e varredura por tipo de túnel. Abra nos passos 2, 6 e 7.
- [ssh.md](ssh.md) — `-L` (inclusive loopback do pivô), `-D` com proxychains, `-J`, `-R` com usuário de túnel restrito, `plink.exe`, e como fechar cada um. Abra no passo 5 quando há SSH.
- [chisel-socat.md](chisel-socat.md) — chisel reverso e direto com autenticação, relay com socat amarrado a IP e origem. Abra no passo 5 quando não há SSH.
- [ligolo-sshuttle.md](ligolo-sshuttle.md) — ligolo-ng (interface, rota, loopback do agente, listener) e sshuttle, com remoção. Abra no passo 5 quando precisa da rede inteira.
- [metasploit.md](metasploit.md) — `autoroute`, `socks_proxy`, `portfwd` e como desfazer. Abra no passo 5 quando já há sessão Meterpreter.
- [encadeamento.md](encadeamento.md) — segundo salto por técnica e ordem de fechamento. Abra no passo 8.
- [ferramentas-e-verificacao.md](ferramentas-e-verificacao.md) — ferramentas e o que foi conferido em qual versão. Abra quando um comando faltar ou recusar uma flag.

## Referências

Consultadas em 2026-11-27.

- [OpenSSH — `ssh(1)`](https://man.openbsd.org/ssh) e [`sshd(8)`, formato de `authorized_keys`](https://man.openbsd.org/sshd#AUTHORIZED_KEYS_FILE_FORMAT)
- [ligolo-ng — documentação](https://docs.ligolo.ng/)
- [chisel](https://github.com/jpillora/chisel)
- [proxychains-ng](https://github.com/rofl0r/proxychains-ng)
- [sshuttle — documentação](https://sshuttle.readthedocs.io/)
- [Metasploit — pivoting](https://docs.metasploit.com/docs/using-metasploit/intermediate/pivoting-in-metasploit.html)
- `docs/engagement-contract.md` — campos do contrato, estados e tabela de alterações.
