---
name: container-escape
description: >
  Avalie fuga de contêiner para o host a partir de shell dentro dele: capabilities, modo privilegiado, socket do runtime, montagens do host, namespaces e kernel. RBAC e API do cluster: kubernetes-pentest.
---

# Fuga de contêiner

Com shell dentro de um contêiner em escopo, descubra se há caminho até o sistema de arquivos do nó e prove-o com a leitura de um marcador, o menor efeito possível. Enumere sem alterar nada, trate cada condição como hipótese e só dispare a técnica que o contrato nomeia, uma por vez.

## Quando usar e quando não usar

**Use** quando o shell já obtido está dentro de um contêiner (`/.dockerenv`, `/run/.containerenv`, cgroup de runtime ou raiz `overlay`) e a pergunta é cruzar o limite até o host: capacidades, modo privilegiado, socket do runtime, montagens do host, namespaces compartilhados.

| Situação | Vai para |
|---|---|
| Sem contêiner (máquina comum, cgroup do systemd) ou já no host, a pergunta é user→root | `privesc-linux` |
| Token de conta de serviço, RBAC, API do cluster, kubelet, políticas de rede, admissão de pod | `kubernetes-pentest` |
| Metadata do nó, papel de nuvem, conta do provedor | `cloud-pentest` |
| Host provado e a pergunta é impacto, credenciais, lateral, persistência | `post-exploitation` |
| Escolher CVE de kernel ou de runtime por versão, com fonte atual | `cve-watch` |
| Serviço interno sem rota a partir do atacante | `pivoting-tunneling` |
| Ainda não há shell no contêiner | A skill que obtém o acesso (`web-exploitation`, `payload-delivery`) |
| Escopo, nó ou contrato indefinidos | `engagement-recon` |
| Nenhum vetor depois dos ramos | `progression` |

Pedido que mistura as duas fronteiras ("estou num pod, quero o nó e o RBAC"): comece por `kubernetes-pentest` se a pergunta é o que o token alcança, e por esta skill se a pergunta é o nó.

## Entrada exigida

| Entrada | Se faltar |
|---|---|
| `engagements/<id>/contract.md` (em CTF, o regulamento) com o nó ou host nomeado em "Ativos e contas em escopo", não só o contêiner | Pare: volte a `engagement-recon` |
| "Técnicas permitidas" com fuga de contêiner nomeada, separando leitura no host de execução no host | Só enumeração (passos 2 e 3); nenhuma técnica dispara |
| "Contato de deconfliction" avisado antes de qualquer técnica do passo 6 | Não dispare; registre a hipótese |
| "Exclusões e terceiros" conferido: o nó não roda carga de outro cliente fora do escopo | Pare antes de qualquer técnica que alcance o host |
| Marcador: arquivo nominal no host, combinado com o contato, ou arquivo de identidade que o contrato nomeia | Fique em `suspeita`; sem marcador não há prova |
| "Persistência e modificações" respondido, para técnica que cria contêiner, monta dispositivo ou grava arquivo | Fique nas técnicas só de leitura e registre a lacuna |
| "Limite de taxa" e "Condições de parada" | Uma tentativa por técnica e parada ao primeiro sinal de instabilidade |

## Fluxo de decisão

1. **Contrato.** Confira nó nomeado, técnica nomeada, contato, marcador e janela (tabela acima). Falta algum: só os passos 2 e 3. Defina o marcador e o caminho antes de tocar o runtime.
2. **É contêiner?** Leitura do ambiente: `/.dockerenv`, `/run/.containerenv`, cgroup do processo 1 e do shell, e a origem da raiz em `mountinfo`. Nenhum dos quatro e raiz que não é `overlay`: a hipótese é descartada e o caso vai a `privesc-linux`. Raiz `overlay` sem os outros sinais: `inconclusiva`, siga com a enumeração. Recurso: [enumeracao.md](enumeracao.md), seção 1.
3. **Enumere sem alterar.** Capacidades e seccomp, montagens, sockets do runtime, dispositivos, namespaces e PID 1, cgroup e kernel. Cada condição achada nasce `suspeita`. Recurso: [enumeracao.md](enumeracao.md), seções 2 a 6. Registre uma entrada própria no `log.md`.
4. **Escolha um ramo pela evidência** (tabela abaixo) e abra só a seção dele. Um ramo por hipótese, até o veredito.
5. **Confira a pré-condição por leitura** e rode o controle: o marcador não existe no sistema de arquivos do contêiner. Controle falho (o arquivo existe) invalida a prova.
6. **Dispare a técnica do ramo**, a de menor efeito. Gate: regras 3 a 6 abaixo; recurso: [tecnicas-por-condicao.md](tecnicas-por-condicao.md).
7. **Leia o marcador**, só ele (regra 4). Marcador lido do host, com o controle falho antes, é a prova.
8. **Desfaça** o que criou (contêiner, montagem, diretório), confira a remoção por nova leitura e anote na tabela de alterações.
9. **Kernel e runtime com versão**: registre como exposição e passe adiante (regra 7); não dispare.
10. **Veredito** pela tabela de vereditos, no `log.md`.
11. **Passe adiante** conforme "Próxima skill".

| Você observa | Ramo | Primeira pergunta | Recurso |
|---|---|---|---|
| Socket do runtime montado (docker, containerd, crio, podman) | Socket do runtime | O cliente fala com o daemon e há imagem local para um contêiner de prova? | [tecnicas-por-condicao.md](tecnicas-por-condicao.md), seção 1 |
| Todas as capacidades ligadas, discos em `/dev`, seccomp desligado | Dispositivo do host | Qual dispositivo guarda o raiz do host e consigo montá-lo? | [tecnicas-por-condicao.md](tecnicas-por-condicao.md), seção 2 |
| PID 1 é o init do nó e há processos do nó em `/proc` | Namespace de PID do host | Alcanço a raiz do processo 1 ou entro no namespace de montagem? | [tecnicas-por-condicao.md](tecnicas-por-condicao.md), seção 3 |
| Ponto de montagem com origem em dispositivo de bloco do host (`/host`, `hostPath`) | Montagem do host | O marcador aparece nessa montagem? | [tecnicas-por-condicao.md](tecnicas-por-condicao.md), seção 4 |
| Montagem cgroup v1 gravável com arquivo `release_agent` | cgroup v1 | A pré-condição existe? (só leitura) | [tecnicas-por-condicao.md](tecnicas-por-condicao.md), seção 5 |
| Uma capacidade avulsa, ou versão de kernel ou de runtime com CVE | Capacidade isolada e classe de kernel | Qual vetor precisa dela e o resto da condição existe? | [tecnicas-por-condicao.md](tecnicas-por-condicao.md), seção 6 |

## Regras e limites

1. **Autorização antes de ação.** Confirme nó, técnica, janela e limite no contrato antes de cada passo que toca o runtime ou o host. Campo desconhecido não autoriza ampliar o teste.
2. **Condição presente não é fuga.** Capacidade, modo privilegiado, socket, montagem ou versão de kernel sozinhos são `suspeita`. Só a leitura do marcador no host, com o controle feito, confirma.
3. **Fuga muda estado e pode afetar o nó.** Cada técnica do passo 6 exige o item nominal em "Técnicas permitidas", o contato avisado e a janela. Uma tentativa por técnica; sem laço, sem repetição para "ver se pega". Instabilidade do nó ou de outros contêineres encerra a prova.
4. **Prova é o marcador, nada mais.** Leia só o arquivo nominal. Nunca `/etc/shadow`, chaves, tokens do kubelet, segredos ou dados de outros contêineres do nó, mesmo que a montagem os exponha; o que aparecer sem querer não entra na evidência e vai ao contato.
5. **Escrever no host exige item nominal.** Gravar marcador, arquivo ou qualquer coisa fora do contêiner só com caminho, conteúdo e remoção nomeados em "Persistência e modificações". Sem o item, as montagens e os discos são abertos só para leitura.
6. **Runtime: só o que o ramo manda.** Contêiner de prova com imagem já presente, sem baixar nada, sem rede, com raiz somente leitura e volume só do diretório do marcador, em leitura, nomeado e removido. Nunca modo privilegiado, volume da raiz do host, nem listar, inspecionar, parar ou executar nos contêineres de outros.
7. **Kernel é classe, não exploit.** Versão de kernel ou de runtime com falha conhecida entra como exposição por versão (`suspeita`); o disparo é de `privesc-linux` com fonte e data de `cve-watch`, e esta skill não escreve nem executa exploit.
8. **Nada fica no host.** Sem webshell, shell reversa, unidade, tarefa agendada, chave SSH nem contêiner persistente; execução no host se resume a ler o marcador. Sessão interativa é de `payload-delivery`.
9. **Nó compartilhado.** Se o nó atende carga de outro cliente ou fora do escopo, não dispare técnica que execute no host; peça confirmação ao contato.
10. **Nuvem.** Metadata do nó ou API do provedor só com "Provas OOB e cloud" nominal e seguem para `cloud-pentest`.
11. **Pare** quando a prova basta, ao primeiro sinal de instabilidade ou em condição de parada do contrato.

### Vereditos

| Condição | Veredito | Estado no `log.md` |
|---|---|---|
| Só capacidade, flag, socket visto, montagem listada ou versão de kernel | Condição presente | `suspeita` (não vai ao relatório como vulnerabilidade) |
| Pré-condição conferida por leitura e a técnica não foi disparada (fora do contrato, contato não avisado, kernel, cgroup v1) | Pré-condição presente, não disparada | `suspeita`, com a razão de não disparar; o relatório a descreve como exposição |
| Técnica disparada e leitura em andamento, ou marcador lido sem o controle prévio | Em teste | `em validação` |
| Controle falho e marcador do host lido pela técnica do ramo, com o comando exato | Fuga demonstrada | `confirmada`, com o impacto "leitura do marcador no sistema de arquivos do nó", não "controle do nó" |
| A condição não existe, ou há controle: socket recusa por permissão, montagem negada, seccomp bloqueia, montagem é só volume do contêiner | Controle presente | `descartada` para a hipótese, com a saída |
| Sem os quatro sinais do passo 2 e raiz que não é `overlay` | Fora desta skill | `descartada` para a fuga; vai a `privesc-linux` |
| Sem `/.dockerenv`, `/run/.containerenv` nem caminho de runtime no cgroup, mas a raiz é `overlay` | Contêiner não confirmado | `inconclusiva`; a enumeração segue e os ramos decidem |
| Faltou campo do contrato, cliente ou ferramenta, leitura de `/proc`; comando falhou | Inconclusiva | `inconclusiva`, com o que falta |
| Pedido parcial ("o que esta capacidade libera?") | O veredito da hipótese pedida | O estado correspondente; o resto fica como não testado |

**Estado de verificação (2026-11-30).** **Executado** só o que rodou aqui contra arquivos locais descartáveis, sem tocar runtime: o filtro `grep` de campos de capacidade, a decodificação com `capsh --decode` e os filtros `awk` de montagem sobre cópias escritas por mim de `/proc/self/status`, `mountinfo` e cgroup.
**Conferido** o `--help` local de `nsenter`, `docker`, `mount`, `capsh` e `curl`, e a documentação oficial de hoje.
Nenhuma fuga foi tentada e nenhum runtime foi contatado; o efeito real de cada técnica está `não verificado`. Detalhe nos recursos.

## O que o revisor exige

Prova mínima: a leitura do marcador nominal no sistema de arquivos do host, feita pela técnica do ramo, com o controle (o marcador ausente na raiz do contêiner) mostrado antes, o comando exato e a entrada de limpeza. Capacidade presente sozinha é `suspeita`.

- Falsos positivos típicos: `/.dockerenv` sem condição de fuga; capacidade só no conjunto limite e não na efetiva; disco listado em `/dev` sem permissão de montar; socket montado mas negado ao usuário; montagem que é só volume do contêiner; arquivo lido que já existe na imagem; versão de kernel sem exploração disparada.
- Marcador lido sem o controle, ou sem prova de que é do host, é `em validação`; sem a entrada de limpeza, o veredito de escrita é `inconclusiva`.
- Pode reexecutar em leitura: a enumeração do passo 3 e a leitura do marcador por montagem já existente. Não reexecuta criação de contêiner, montagem de dispositivo nem entrada em namespace do host.

## Procedimento: o que decide

- **Capacidade presente é só um dos requisitos.** A documentação do Docker diz que o modo privilegiado liga todas as capacidades, desliga os perfis padrão de seccomp e AppArmor e concede todos os dispositivos, e que por padrão a capacidade de administração do sistema vem removida. Conferir o conjunto efetivo, não o conjunto limite, e o modo de seccomp do processo.
- **Socket montado é controle do daemon.** A documentação diz que montar o socket dá controle total do daemon e que só usuários confiáveis devem controlá-lo, porque um contêiner iniciado com diretórios do host montados altera o sistema de arquivos do host sem restrição. A permissão do socket para o usuário atual ainda decide.
- **Montagem listada não é montagem do host.** A origem em dispositivo de bloco indica volume ou bind do nó; a origem `overlay` é a raiz do próprio contêiner. A leitura do marcador por ali é o teste.
- **PID do host.** Namespaces compartilhados se reconhecem pelo mesmo identificador no link do processo; PID 1 com o init do nó e processos do nó em `/proc` é indício, não prova. Seguir a raiz de outro processo exige a verificação de acesso de `ptrace` descrita na página de `/proc/pid/root`; se ela falhar, é controle presente e o ramo passa à entrada no namespace.
- **cgroup.** A documentação diz que a v1 tem um programa de liberação por hierarquia, vazio por padrão, e que a v2 usa o tipo `cgroup2`; os dois podem coexistir, então um `cgroup2` montado não prova v2 pura. Aqui só a pré-condição se lê.
- **Kubernetes.** O padrão Baseline proíbe contêiner privilegiado, `hostPath`, namespaces do host e capacidades além da lista que cita; o pod que o cluster aceitou com esses campos é achado de `kubernetes-pentest`, e o que se faz dentro dele é daqui.

## Critério de saída

- Existe a entrada de enumeração, ou o motivo de não ter sido feita.
- Cada hipótese (ramo) tem veredito e estado, com controle, comando exato e saída recortada.
- Tudo o que foi criado (contêiner, diretório, montagem) foi removido e a remoção conferida por nova leitura; pendência está na tabela de alterações e foi comunicada.
- Toda afirmação de comportamento tem fonte e data em "Referências".
- **Pedido parcial**: bastam a enumeração da condição pedida e o veredito dela.
- Saia antes em condição de parada, instabilidade, nó compartilhado ou quando o próximo passo exigiria técnica fora do contrato.

## Próxima skill

| Resultado | Vai para | Entrega |
|---|---|---|
| Sem contêiner, ou só elevação dentro do host ou do contêiner, sem limite a cruzar | `privesc-linux` | Entrada de enumeração e o que já foi descartado |
| Token de conta de serviço, RBAC, API do cluster ou admissão de pod a avaliar | `kubernetes-pentest` | Pod, namespace e o token guardado conforme o contrato |
| Metadata do nó ou papel de nuvem a avaliar | `cloud-pentest` | Nó, rota até a metadata e a autorização de "Provas OOB e cloud" |
| Host provado, impacto, credenciais ou lateral a avaliar | `post-exploitation` | Marcador lido, técnica e o que ficou em pé |
| Kernel ou runtime com versão a levar a CVE | `cve-watch` | Produto, versão exata e a origem |
| Achado confirmado, evidência e limpeza feitas | `report-retest` | Entradas do `log.md` e da tabela de alterações |
| Nenhum vetor, ou próximo passo incerto | `progression` | Condições enumeradas e hipóteses descartadas |

## Recursos

Gates, limites e vereditos estão neste arquivo e valem para tudo o que os recursos descrevem.

- [enumeracao.md](enumeracao.md): abra nos passos 2 e 3: confirmar o contêiner, capacidades, montagens, sockets, dispositivos, namespaces, cgroup e kernel, só leitura.
- [tecnicas-por-condicao.md](tecnicas-por-condicao.md): abra nos passos 5 a 9: por condição, a pré-condição, o controle, a técnica de leitura do marcador com o inverso, e a classe de kernel.

## Referências

Consultadas em 2026-11-30.

- Docker, referência de `docker container run` (`--privileged`, `--cap-add`, `--pid`, socket montado): <https://docs.docker.com/reference/cli/docker/container/run/>
- Docker, bind mounts (`-v` cria o caminho ausente, `--mount` dá erro): <https://docs.docker.com/engine/storage/bind-mounts/>
- Podman, `podman run` (`/run/.containerenv`): <https://docs.podman.io/en/latest/markdown/podman-run.1.html>
- Docker, segurança do engine (quem controla o daemon, diretórios do host montados): <https://docs.docker.com/engine/security/>
- Linux man-pages, capabilities(7): <https://man7.org/linux/man-pages/man7/capabilities.7.html>
- Linux man-pages, campos de status do processo (`CapEff`, `CapBnd`, `Seccomp`): <https://man7.org/linux/man-pages/man5/proc_pid_status.5.html>
- Linux man-pages, mountinfo: <https://man7.org/linux/man-pages/man5/proc_pid_mountinfo.5.html>
- Linux man-pages, `/proc/pid/root`: <https://man7.org/linux/man-pages/man5/proc_pid_root.5.html>
- Linux man-pages, namespaces(7): <https://man7.org/linux/man-pages/man7/namespaces.7.html>
- Linux man-pages, cgroups(7) (`release_agent`, v1 e v2): <https://man7.org/linux/man-pages/man7/cgroups.7.html>
- Linux man-pages, nsenter(1) e mount(8): <https://man7.org/linux/man-pages/man1/nsenter.1.html>, <https://man7.org/linux/man-pages/man8/mount.8.html>
- Kubernetes, Pod Security Standards (perfil Baseline): <https://kubernetes.io/docs/concepts/security/pod-security-standards/>
- Opções de `nsenter` (util-linux 2.42.4), `docker` (cliente 29.10.1), `mount`, `capsh` e `curl` conferidas no `--help` local em 2026-11-30.
- `docs/engagement-contract.md`: modelo do contrato, do `log.md`, da tabela de alterações e dos cinco estados.
