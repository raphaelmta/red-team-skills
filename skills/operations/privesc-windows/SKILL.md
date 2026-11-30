---
name: privesc-windows
description: >
  Avalie elevação local user→SYSTEM em Windows após foothold: tokens, serviços, ACLs,
  UAC, tarefas e AlwaysInstallElevated. Para domínio use active-directory; depois use
  post-exploitation.
---

# Elevação local em Windows

Com execução como usuário comum ou conta de serviço num host em escopo, descubra se há caminho até
administrador local ou `NT AUTHORITY\SYSTEM` e prove-o com um comando inofensivo. Leia o token antes de
qualquer outra coisa e confirme a pré-condição de cada vetor antes de disparar.

## Quando usar e quando não usar

**Use** quando já há execução de comando em host Windows em escopo e a pergunta é a elevação local.

| Situação | Vai para |
|---|---|
| Host Linux | `privesc-linux` |
| O caminho é de domínio: Kerberos, ACL de AD, ADCS, trusts, DCSync | `active-directory` |
| Já é SYSTEM ou administrador e a pergunta é coleta e uso de credenciais, lateral, persistência | `post-exploitation` |
| Rede ou serviço interno inalcançável a partir da máquina de ataque | `pivoting-tunneling` |
| Gerar e entregar executável, MSI ou DLL com listener | `payload-delivery` |
| Escolher CVE por build e patch, com fonte atual | `cve-watch` |
| Ainda não há shell e o alvo é uma aplicação ASP.NET ou IIS a explorar | `aspnet-exploitation` |
| Travou fora da elevação local, sem próximo passo | `progression` |

## Entrada exigida

| Entrada | Se faltar |
|---|---|
| `engagements/<id>/contract.md` com o host em escopo e elevação local em "Técnicas permitidas" (em CTF, o regulamento e a máquina) | Pare e volte a `engagement-recon` |
| `engagements/<id>/log.md` aberto | Abra antes do primeiro comando |
| Execução de comando no host como usuário comum ou conta de serviço | Sem acesso, a skill não se aplica |
| Saída de `whoami /priv` e `whoami /groups` (ou o que o operador já trouxe) | É o passo 2; saída fornecida entra como está |
| Para enviar ferramenta ao host: "Persistência e modificações" permite arquivo temporário, e há via de transferência | Fique nos comandos nativos |
| Para vetor que altera serviço, binário, tarefa, registro ou arquivo: item em "Persistência e modificações", valor original anotado e comando inverso escrito | Não altere; registre "pré-condição presente, não disparada" |
| Para parar ou reiniciar um serviço: o contrato aceita a interrupção daquele serviço, ou o operador combinou a janela | Não reinicie; a prova fica para o próximo reinício natural ou fica não disparada |
| Para exploit de CVE: permissão explícita e tolerância a queda do host | Não execute; registre como candidato e passe a escolha a `cve-watch` |

## Fluxo de decisão

1. Confira o contrato. Pedido parcial ("só este serviço", "só o token"): avalie o vetor pedido e use a saída reduzida.
2. Leia o token: `whoami /priv`, `whoami /groups`. Recurso: [enumeracao.md](enumeracao.md).
3. Privilégio da tabela "Privilégio no token" habilitado: é o vetor; vá direto a ele. Recurso: [vetores-token.md](vetores-token.md).
4. Membro de `Administrators` com integridade `Medium`: o caso é UAC (admin para admin), não usuário para admin. Recurso: [vetores-instalador-uac-credenciais.md](vetores-instalador-uac-credenciais.md).
5. Enumeração manual com comandos nativos: serviços, tarefas, chaves de instalador, autoruns, credenciais guardadas, patches. Recurso: [enumeracao.md](enumeracao.md).
6. Se enviar ferramenta é permitido e o ambiente não é monitorado de forma que o ruído importe: passada automatizada, lida como lista de candidatos. Recurso: [enumeracao.md](enumeracao.md).
7. Para cada candidato, confirme a pré-condição com `icacls`, `sc`, `reg query` ou `accesschk` antes de disparar. Ordem: o que não altera o host, depois o que altera com valor original anotado, depois o que exige reiniciar serviço, depois exploit de CVE.
8. Serviços (caminho sem aspas, configuração gravável, binário gravável), DLL e PATH, tarefas e autoruns. Recurso: [vetores-servicos-tarefas.md](vetores-servicos-tarefas.md).
9. AlwaysInstallElevated e credenciais no host. Recurso: [vetores-instalador-uac-credenciais.md](vetores-instalador-uac-credenciais.md).
10. Nada de configuração cedeu e o host está desatualizado: liste build e patches e passe a escolha a `cve-watch`; execute só com o gate. Recurso: [exploits-cve.md](exploits-cve.md).
11. Prove com `whoami /all` executado pelo vetor, gravado em arquivo de prova. Registre o caminho comando a comando.
12. Restaure o que alterou, remova o que criou, confira e feche a tabela de alterações.

## Regras e limites

**Prova mínima.** A carga de todo vetor é um comando que grava `whoami /all` num arquivo identificado do engajamento. Não crie usuário, não acrescente conta ao grupo de administradores, não troque senha, não desabilite proteção: nada disso prova mais do que o `whoami`, e tudo isso deixa o host mais fraco enquanto existir.

Se `post-exploitation` vai precisar do privilégio, entregue o vetor reproduzível.

**Valor original antes de alterar.** `binPath`, binário de serviço, script de tarefa, valor de registro: anote ou copie o original no `log.md` antes de escrever, e restaure logo após a prova, não no fim do engajamento. Substituir sem cópia é ação irreversível.

**Reinício de serviço é interrupção.** Vários vetores só disparam quando o serviço reinicia. Parar um serviço de produção afeta quem depende dele, e um serviço com `binPath` trocado não volta sozinho. Sem o gate, a pré-condição conferida é o resultado.

**Ferramenta automática.** winPEAS, PowerUp e semelhantes tocam muitos arquivos e chaves e são detectados. A saída é lista de candidatos; veredito só depois da conferência manual.

**Fora desta skill.** Extrair hives, despejar LSASS e usar o que sair deles é de `post-exploitation`: aqui, `SeBackupPrivilege` ou `SeDebugPrivilege` se provam pelo acesso (ler um arquivo protegido, abrir um processo de SYSTEM), não pela extração. Credencial achada no host é candidata; testá-la é reúso, de `post-exploitation`.

**Exploit de CVE.** Pode derrubar o host. Exige build vulnerável confirmada pelo patch instalado, permissão explícita e PoC lido antes. Nunca como primeiro passo.

**Quem cria remove.** Ferramentas enviadas, executáveis e DLLs plantados, MSI, arquivos de prova, chaves de registro: tudo na tabela de alterações com o comando inverso, removido e conferido antes de sair.

**Item recebido aberto.** Túnel ou sessão que outra skill deixou em pé para este trabalho não se fecha enquanto a skill seguinte precisar dele: troque na linha da tabela o nome da dependente. Se o uso acaba aqui, limpe o host, execute o comando de remoção registrado e confira.

### Vereditos

| Condição observada | Veredito | Estado no contrato |
|---|---|---|
| Ferramenta apontou o vetor; ainda não conferido à mão | Candidato | `suspeita` |
| Pré-condição conferida, prova em andamento (por exemplo, aguardando o gatilho da tarefa) | Em teste | `em validação` |
| O arquivo de prova mostra `NT AUTHORITY\SYSTEM`, ou membro de `Administrators` com integridade `High` | Elevação obtida | `confirmada` |
| Pré-condição conferida (privilégio `Enabled`, ACL gravável, as duas chaves em `1`) e vetor não disparado por gate fechado ou pedido só de avaliação | Presente, não disparada | `inconclusiva`, com o gate que faltou |
| A conferência manual não confirma (sem escrita real, chave só num hive, serviço que você não pode reiniciar e não reinicia sozinho) | Falso positivo | `descartada`; no caso do reinício, `inconclusiva` |
| Vetor disparado e não cedeu, com o motivo | Caminho descartado | `descartada` |
| Token sem privilégio útil, nada gravável, sem credencial, host atualizado | Esgotado | `descartada` |
| Vetor não avaliado por pedido parcial ou falta de ferramenta | Não avaliado | `inconclusiva`, com o vetor nomeado |
| Erro de ferramenta, sessão caiu, saída truncada | Sem resposta | `inconclusiva`; repita a leitura |

Administrador com integridade `Medium` não é elevação obtida: diga "admin filtrado por UAC".

## O que o revisor exige

Prova mínima é o arquivo de prova do engajamento com a saída de `whoami /all` mostrando `NT AUTHORITY\SYSTEM`, ou membro de `Administrators` com integridade `High`, produzida pelo vetor nomeado.

- Falsos positivos típicos: administrador com integridade `Medium` (admin filtrado por UAC), privilégio `Disabled` que o processo não consegue habilitar, ACL gravável em pasta que o serviço não usa, serviço que não reinicia sem gate, `AlwaysInstallElevated` com só uma das duas chaves em `1`, caminho com espaço sem aspas mas sem diretório gravável no trecho.
- Valor original (`binPath`, binário, tarefa, registro) tem de constar no `log.md` antes da escrita e a restauração tem de estar registrada; sem isso o artefato é rejeitado.
- Usuário criado, conta no grupo de administradores, hive extraído ou LSASS despejado não são prova aceita: excedem o necessário.
- Pré-condição conferida e vetor não disparado é `inconclusiva`, com o gate que faltou.
- Pode reexecutar em leitura: `whoami /priv`, `whoami /groups`, `sc qc`, `icacls` e `reg query` do alvo apontado, e a leitura do arquivo de prova. Não reexecuta o vetor, nem reinício de serviço, nem gravação.

## Privilégio no token

Só conta o privilégio que aparece no token; `Disabled` em geral pode ser habilitado pelo próprio processo, ausente não.

| Privilégio | O que entrega | Prova sem extrair nada |
|---|---|---|
| `SeImpersonatePrivilege`, `SeAssignPrimaryTokenPrivilege` | Token de SYSTEM por coerção local de um serviço | `whoami` como SYSTEM |
| `SeBackupPrivilege` | Leitura de qualquer arquivo | Ler um arquivo que a ACL nega |
| `SeRestorePrivilege` | Escrita em qualquer arquivo ou chave | Escrita é alteração: gate |
| `SeDebugPrivilege` | Abrir qualquer processo | Abrir handle de um processo de SYSTEM |
| `SeTakeOwnershipPrivilege` | Assumir posse de objeto | Altera o dono: gate, anote o original |
| `SeLoadDriverPrivilege` | Carregar driver | Carregar driver altera o kernel: trate como exploit de CVE |
| `SeManageVolumePrivilege` | Acesso bruto ao volume | Registre como presente |

Conta de serviço (IIS, MSSQL, `LOCAL SERVICE`, `NETWORK SERVICE`) quase sempre tem `SeImpersonate`; por isso shell de aplicação web costuma chegar a SYSTEM.

O que faz um teste válido parecer negativo:

- `sc config` exige espaço depois de `binPath=`; sem ele o comando falha sem mensagem útil.
- AlwaysInstallElevated só vale com a chave em `1` nos dois hives, HKLM e HKCU.
- Caminho de serviço sem aspas só é explorável se você grava num diretório **anterior** ao espaço e o serviço vai reiniciar.
- A técnica de token depende da build e de serviços ativos (Spooler, DCOM): falha de uma ferramenta não descarta o privilégio.
- Shell de 32 bits em sistema de 64 lê outra visão do registro e de `System32`: confira a arquitetura do processo antes de concluir que uma chave não existe.

**Estado de verificação (2026-11-27).** Opções do `msfvenom`, de módulos do Metasploit e do `impacket-smbserver` conferidas na máquina de ataque; nenhum comando que roda no Windows foi verificado, por falta de host na conferência. Detalhe em [ferramentas-e-verificacao.md](ferramentas-e-verificacao.md).

## Critério de saída

- **Pedido completo:** elevação provada com `whoami /all` e pré-condição no `log.md`; ou cada classe de vetor (token, serviços, DLL/PATH, tarefas e autoruns, instalador, UAC, credenciais, CVE) tem veredito com evidência.
- **Pedido parcial:** o vetor pedido tem veredito; os demais ficam "não avaliado", nomeados.
- **Em qualquer caso:** a tabela de alterações está fechada (restaurado ou removido e conferido, ou pendência com caminho e motivo; túnel ou sessão que a skill seguinte usa segue aberto, com ela nomeada na linha), e todo serviço tocado está no estado em que foi encontrado.
- Pare antes disso se o host ou um serviço ficar instável, numa condição de parada do contrato, ou quando só restar exploit sem permissão.

## Próxima skill

| Resultado | Vai para | Entrega |
|---|---|---|
| SYSTEM ou administrador local obtido | `post-exploitation` | O vetor reproduzível e o que já foi enumerado |
| Host é de domínio e o próximo passo é de domínio | `active-directory` | Host, conta, sessão |
| Rede ou serviço interno descobertos | `pivoting-tunneling` | Host, porta ou rede, evidência de escopo |
| Build e patches pedem escolha de CVE | `cve-watch` | Build, lista de hotfixes |
| O host é servidor IIS e falta o caminho de entrada pela aplicação ASP.NET | `aspnet-exploitation` | Host, versão do IIS, o que já foi lido |
| Credencial candidata achada no host | `post-exploitation` | Credencial, origem |
| Esgotado | `progression` | `log.md` com os vetores descartados |
| Caminho registrado e alterações fechadas | `report-retest` | `log.md` |

## Recursos

- [enumeracao.md](enumeracao.md) — token, enumeração manual com nativos (com equivalente CIM para o que usava `wmic`), ferramentas automáticas, transferência e remoção. Abra nos passos 2, 5 e 6.
- [vetores-token.md](vetores-token.md) — prova por privilégio do token e escolha da ferramenta de `SeImpersonate` por build. Abra no passo 3.
- [vetores-servicos-tarefas.md](vetores-servicos-tarefas.md) — serviços, DLL e PATH, tarefas agendadas e autoruns, cada um com conferência, valor original e restauração. Abra no passo 8.
- [vetores-instalador-uac-credenciais.md](vetores-instalador-uac-credenciais.md) — AlwaysInstallElevated, UAC e onde ficam credenciais no host. Abra nos passos 4 e 9.
- [exploits-cve.md](exploits-cve.md) — levantar build e patches, o que conferir antes de um PoC. Abra no passo 10, depois do gate.
- [ferramentas-e-verificacao.md](ferramentas-e-verificacao.md) — ferramentas e o que foi conferido em qual versão. Abra quando um comando faltar ou recusar uma flag.

## Referências

Consultadas em 2026-11-27.

- [Microsoft — constantes de privilégio](https://learn.microsoft.com/windows/win32/secauthz/privilege-constants)
- [Microsoft — `sc config`](https://learn.microsoft.com/windows-server/administration/windows-commands/sc-config) e [AlwaysInstallElevated](https://learn.microsoft.com/windows/win32/msi/alwaysinstallelevated)
- [Microsoft — recursos descontinuados do Windows (WMIC)](https://learn.microsoft.com/windows/whats-new/deprecated-features)
- [PEASS-ng](https://github.com/peass-ng/PEASS-ng) — winPEAS.
- [Sysinternals — AccessChk](https://learn.microsoft.com/sysinternals/downloads/accesschk)
- `docs/engagement-contract.md` — campos do contrato, estados e tabela de alterações.
