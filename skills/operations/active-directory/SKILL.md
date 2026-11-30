---
name: active-directory
description: >
  Use para pentest autorizado de domínio Windows: Kerberos, BloodHound, ACL, ADCS,
  trusts, DCSync e password spraying com contas/limites definidos. Para privilégio local
  use privesc-windows; para movimento lateral genérico use post-exploitation.
---

# Active Directory

Trabalho específico de domínio: partir de um acesso (anônimo, usuário comum, hash ou ticket) e mapear ou
demonstrar o caminho até o objetivo do contrato por Kerberos, ACL, delegation, ADCS e trusts. Mapeie antes
de atacar: o caminho curto costuma ser um objeto mal configurado que a leitura do diretório já mostra.

## Quando usar e quando não usar

**Use** para enumerar o domínio, ler o grafo do BloodHound, avaliar ACL e caminhos até grupos privilegiados,
Kerberoast e AS-REP, delegation, ADCS, trusts, DCSync, GPP em SYSVOL, coerção e relay, e spraying (uma senha
contra várias contas) com lista e limites do contrato.

| Situação | Vai para |
|---|---|
| Elevar user→SYSTEM num host (serviço, token, UAC), de domínio ou não | `privesc-windows` |
| Uma credencial já obtida, local ou de domínio, a validar em hosts nomeados; pass-the-hash, pass-the-ticket, exec remoto, coleta de credencial no host | `post-exploitation` |
| O DC ou a sub-rede do domínio não é roteável a partir da máquina de ataque | `pivoting-tunneling` |
| Escopo, domínios, contas ou limites indefinidos | `engagement-recon` |
| Credencial Enterprise de domínio ainda não obtida, e falta capturar handshake ou subir AP de teste na camada de rádio Wi-Fi | `wireless-pentest` |
| Nenhuma aresta cede e não há próximo passo | `progression` |

## Entrada exigida

| Entrada | Se faltar |
|---|---|
| `engagements/<id>/contract.md` com domínios e contas em escopo e "Técnicas permitidas" | Pare e volte a `engagement-recon`; campo vazio não autoriza a técnica |
| `engagements/<id>/log.md` aberto, com o saldo de tentativas de autenticação por conta | Abra antes do primeiro comando; sem saldo conhecido, não autentique |
| Rota até o DC (LDAP, Kerberos, SMB) e relógio sincronizado com ele | Sem rota: `pivoting-tunneling`. Erro `KRB_AP_ERR_SKEW`: sincronize o relógio antes de concluir qualquer coisa |
| Ponto de partida registrado: anônimo, usuário comum, hash ou ticket | Sem credencial, só o passo 2; não invente acesso |
| Para coleta em escala (definição em Regras): item em "Técnicas permitidas" e "Limite de taxa" | Fique na coleta restrita ao DC |
| Para roasting e quebra offline: "Dados e credenciais" permite guardar e quebrar hashes | Liste as contas expostas e não peça os tickets |
| Para spraying: lista de contas permitidas, máximo por conta e janela, política de lockout lida, condição de parada | Não execute |
| Para alterar objeto (ACL, SPN, grupo, conta de máquina, template, GPO), coerção, relay ou persistência: item nominal em "Persistência e modificações" e comando inverso conhecido | Não altere; registre o caminho como identificado e não explorado |
| Para DCSync: item nominal em "Dados e credenciais" dizendo quais contas podem ser replicadas | Não replique; a posse do direito, lida no objeto, é a evidência |

## Fluxo de decisão

1. Confira contrato, saldo de tentativas e rota. Decida o tamanho do pedido: **só mapear** (passos 2 a 5 e saída reduzida) ou **demonstrar o caminho** (todos).
2. Sem credencial: identifique DC, domínio e o que o acesso anônimo entrega. Enumeração de usuários por lista é coleta em escala. Recurso: [enumeracao.md](enumeracao.md).
3. Com credencial: leia política de senha, usuários, grupos, SPNs e contas sem pré-autenticação por LDAP, **sem pedir tickets**; leia GPP em SYSVOL. Recurso: [enumeracao.md](enumeracao.md).
4. Colete o grafo. Padrão: coleta restrita ao DC. Métodos que tocam cada host só com o gate de coleta em escala. Recurso: [enumeracao.md](enumeracao.md).
5. Leia o grafo a partir do que você controla até o objetivo do contrato e confira cada aresta candidata no próprio objeto (seção "Escolha do vetor"). Em pedido só de mapeamento, pare aqui.
6. Roasting, se o gate de "Dados e credenciais" permite: AS-REP das contas sem pré-autenticação, Kerberoast das contas de usuário com SPN. Recurso: [credenciais-kerberos.md](credenciais-kerberos.md).
7. Spraying, só com o gate completo: uma senha, a lista permitida, linha no saldo antes de cada rodada. Recurso: [credenciais-kerberos.md](credenciais-kerberos.md).
8. Credencial nova obtida: registre, valide uma vez e volte ao passo 5 com ela. Validar a mesma credencial em outros hosts é de `post-exploitation`.
9. Aresta de ACL ou delegation: use a de menor alteração, registre o estado anterior e o comando inverso no `log.md` antes de escrever. Recurso: [acl-delegation.md](acl-delegation.md).
10. ADCS: deixe a ferramenta classificar e prove só o template ou a CA que leva ao objetivo. Recurso: [adcs.md](adcs.md).
11. Direito de replicação obtido: DCSync da menor conta que prova o ponto. Recurso: [dcsync-tickets-trusts.md](dcsync-tickets-trusts.md).
12. Domínio comprometido e o contrato inclui outros domínios ou a floresta: avalie trusts. Recurso: [dcsync-tickets-trusts.md](dcsync-tickets-trusts.md).
13. Persistência de domínio só com item nominal; em geral a prova dispensa. Recurso: [dcsync-tickets-trusts.md](dcsync-tickets-trusts.md).
14. Desfaça o que criou, confira a remoção, registre pendências (regra "Reversão") e passe adiante.

## Regras e limites

**Coleta em escala.** É a coleta que toca cada host do domínio (sessões, grupos locais, `-c All` do BloodHound, varredura de shares) ou que envia uma lista de nomes ao KDC. A coleta restrita ao DC por LDAP (`-c DCOnly`) não é, mas respeita "Limite de taxa". Na dúvida, trate como escala.

**Tentativas de autenticação.** Toda tentativa conta no saldo do `log.md`, inclusive a validação de uma credencial recém-quebrada e as rodadas do `kerbrute`: falha de pré-autenticação Kerberos incrementa `badPwdCount` e bloqueia como qualquer outra; só muda o evento registrado no DC. Leia a política antes, fique abaixo do `lockoutThreshold` com a margem do contrato e pare ao primeiro bloqueio.

**Reúso × spraying.** Uma senha contra várias contas é spraying e fica aqui, mesmo quando a senha foi achada num arquivo. Uma credencial contra hosts nomeados é reúso e é de `post-exploitation`.

**Ação irreversível.** Só com item nominal no contrato, e a entrada do `log.md` diz `irreversível`:

- Troca de senha de conta real (`ForceChangePassword`, `GenericAll` sobre usuário): a senha antiga não volta e o dono fica sem acesso. Prefira prova que não troca senha; se o contrato exigir, use conta de teste indicada por ele.
- Dump completo da base de credenciais (`-just-dc` sem filtro, cópia do `NTDS.dit`): extrai o segredo de todos os usuários. A prova padrão é uma conta.
- Posse do hash do `krbtgt` ou emissão de certificado: não se desfaz do seu lado. Entregue ao cliente como pendência (rotação dupla do `krbtgt`, revogação do certificado por número de série).

**Coerção e relay** (PrinterBug, PetitPotam, `ntlmrelayx`) forçam uma máquina de produção a autenticar e podem atingir terceiros na rede: exigem item nominal e alvo nomeado.

**GPO.** Alterar GPO executa código em todo host a que ela se aplica. Não é prova mínima de nada; registre a ACL como caminho identificado, salvo item nominal com a lista de hosts atingidos.

**Reversão.** Quem cria remove antes de sair: SPN acrescentado, ACE escrita, membro de grupo, atributo de delegation, conta de máquina, template alterado, ticket forjado em disco. Cada um entra no `log.md` no momento em que é feito, com o comando inverso. Se a remoção exige privilégio que você não tem (apagar conta de máquina, por exemplo), fica como pendência com o motivo.

**Item recebido aberto.** Túnel ou sessão que outra skill deixou em pé para alcançar o DC está na tabela de alterações com o comando de remoção. Ao encerrar o uso, desfaça antes as suas alterações no domínio (a reversão precisa da rota), execute o comando registrado e confira. Se a skill seguinte ainda precisa dele, troque na linha o nome da skill dependente em vez de remover.

### Vereditos

| Condição observada | Veredito | Estado no contrato |
|---|---|---|
| A ferramenta ou o grafo apontam o caminho; o objeto ainda não foi lido | Candidato | `suspeita` |
| A pré-condição foi lida no objeto (ACE, flag, SPN, template) e a exploração está em curso | Pré-condição presente | `em validação` |
| A pré-condição foi lida e a exploração não foi feita (pedido só de mapeamento ou gate fechado) | Identificado, não explorado | `inconclusiva`, com a lacuna "impacto não demonstrado" e o gate que faltou |
| A credencial autenticou (resposta de sucesso ou TGT emitido), com comando e resposta guardados | Credencial de domínio comprovada | `confirmada` |
| Execução ou acesso como membro de grupo privilegiado, com `whoami /groups` no destino | Escalada no domínio | `confirmada` |
| DCSync devolveu o hash da conta autorizada, ou o certificado autenticou como a conta alvo | Domínio comprometido | `confirmada` |
| Acesso ao domínio raiz ou a `Enterprise Admins` por trust ou ADCS | Floresta comprometida | `confirmada` |
| O vetor foi testado e não cede, com o motivo ("o enrollee não fornece SAN"), não "não deu" | Caminho descartado | `descartada` |
| Hash obtido e não quebrado no orçamento combinado | Hash não quebrado | `inconclusiva` |
| Erro de ferramenta, skew, timeout ou resposta ambígua | Sem resposta | `inconclusiva`; repita uma vez após corrigir a causa, nunca conte como negativo |

## O que o revisor exige

Prova mínima é o resultado que o domínio devolveu, não a ferramenta ter rodado: TGT ou resposta de autenticação para a credencial, `whoami /groups` no destino para escalada, hash da conta autorizada para DCSync, certificado que autenticou como a conta alvo. Comando e resposta guardados, com o horário.

- Aresta de grafo (BloodHound) sem a pré-condição lida no objeto (ACE, flag, SPN, template, delegation) é `suspeita`; com a leitura e sem exploração é `inconclusiva` com a lacuna "impacto não demonstrado".
- Falsos positivos típicos: direito herdado mas bloqueado, aresta de grafo desatualizada, hash obtido e não quebrado tomado por credencial, erro de skew ou timeout tomado por negativa, senha válida em conta desabilitada, conta fora do escopo.
- O saldo de tentativas de autenticação do `log.md` tem de cobrir cada tentativa; faltando o registro, o achado não é aceito.
- Pode reexecutar em leitura: consulta LDAP à aresta ou ao objeto (ACL, atributo, template) e a leitura do `lockoutThreshold` da política. Não reexecuta autenticação, spraying, coerção, relay, DCSync, emissão de ticket ou certificado, nem escrita em objeto.
- Ação irreversível sem item nominal no contrato invalida o artefato.

## Escolha do vetor

Confira a aresta no objeto antes de gastar ação nela: o grafo envelhece, e direito herdado pode estar bloqueado.

| Evidência lida | Vetor | Muda o alvo? | Recurso |
|---|---|---|---|
| Conta de usuário com `DONT_REQ_PREAUTH` | AS-REP roast | Não | [credenciais-kerberos.md](credenciais-kerberos.md) |
| Conta de usuário com SPN | Kerberoast | Não | [credenciais-kerberos.md](credenciais-kerberos.md) |
| `cpassword` em SYSVOL | Decifrar e validar uma vez | Não | [enumeracao.md](enumeracao.md) |
| `GenericWrite` ou `GenericAll` sobre usuário | Kerberoast dirigido (SPN temporário) | Sim, reversível | [acl-delegation.md](acl-delegation.md) |
| `AddMember` ou `GenericAll` sobre grupo | Entrar no grupo | Sim, reversível | [acl-delegation.md](acl-delegation.md) |
| `WriteDacl` ou `WriteOwner` | Escrever uma ACE | Sim, reversível com cópia prévia | [acl-delegation.md](acl-delegation.md) |
| `ForceChangePassword` | Trocar a senha | Sim, **irreversível** | [acl-delegation.md](acl-delegation.md) |
| Escrita em computador e cota de conta de máquina | RBCD | Sim, reversível em parte | [acl-delegation.md](acl-delegation.md) |
| Constrained delegation numa conta que você controla | S4U | Não | [acl-delegation.md](acl-delegation.md) |
| Unconstrained delegation num host que você controla | Captura de TGT, com ou sem coerção | Coerção: sim | [acl-delegation.md](acl-delegation.md) |
| Template ou CA apontados como ESC | Conforme a classe | Emite certificado; ESC4 e ESC7 alteram | [adcs.md](adcs.md) |
| Direito de replicação | DCSync de uma conta | Não altera; extrai segredo | [dcsync-tickets-trusts.md](dcsync-tickets-trusts.md) |

Ordem quando há mais de uma aresta: a que não muda o alvo, depois a reversível, depois a que extrai menos.

O que derruba um teste válido e se confunde com "não é vulnerável":

- Conta de máquina (`NOME$`) e gMSA têm senha aleatória longa: Kerberoast nelas não é teste, é custo.
- Ticket em AES (`$krb5tgs$17$`, `$18$`) quebra ordens de grandeza mais devagar que RC4 (`$23$`); diga no registro qual tipo veio antes de chamar a senha de forte.
- Trust entre florestas costuma ter filtragem de SID; dentro da mesma floresta a fronteira de segurança é a floresta, não o domínio. Leia tipo e direção do trust antes de afirmar que o caminho existe.
- Em ADCS, a classificação da ferramenta depende de quem pergunta (direito de enrollment do usuário usado). Reexecute a leitura com a conta nova antes de descartar.

**Estado de verificação (2026-11-27).** Opções de `netexec`, `impacket`, `certipy`, `bloodhound-python`, `hashcat` e `ldapsearch` conferidas com `--help`; nada foi executado contra alvo, e ferramentas Windows, `kerbrute` e `bloodyAD` não foram conferidos. Detalhe por ferramenta em [ferramentas-e-verificacao.md](ferramentas-e-verificacao.md).

## Critério de saída

- **Pedido completo:** o objetivo do contrato foi atingido, ou cada caminho do grafo entre o que você controla e o objetivo (os que a consulta de caminho mais curto devolve, não o domínio inteiro) tem um veredito da tabela, com comando e resposta no `log.md`.
- **Pedido só de mapeamento:** lista de caminhos, cada aresta conferida por leitura do objeto e marcada "identificado, não explorado"; nenhum ticket pedido, nenhuma senha testada, nenhum objeto alterado.
- **Em qualquer caso:** a tabela de alterações do `log.md` está fechada (removido e conferido, ou pendência com motivo; túnel ou sessão que a skill seguinte usa segue aberto, com ela nomeada na linha) e o saldo de tentativas está atualizado.
- Pare antes disso em lockout, instabilidade, fim da janela ou outra condição de parada do contrato.

## Próxima skill

| Resultado | Vai para | Entrega |
|---|---|---|
| Credencial comprovada a validar em hosts nomeados, coleta no host, pass-the-hash, pass-the-ticket, exec remoto | `post-exploitation` | Credencial, hosts candidatos, saldo de tentativas |
| SYSTEM local necessário num host do caminho | `privesc-windows` | Host, conta e sessão |
| Sub-rede do domínio sem rota | `pivoting-tunneling` | Host de salto e rede de destino |
| Nenhuma aresta cede | `progression` | `log.md` com os caminhos descartados |
| Contrato não cobre a técnica ou o domínio vizinho | `engagement-recon` | A lacuna, campo a campo |
| Credencial Enterprise de domínio ainda por obter na camada de rádio Wi-Fi | `wireless-pentest` | SSID, BSSID e o item do contrato que cobre o teste |
| Vereditos e reversões fechados | `report-retest` | `log.md` com evidências, alterações e pendências |

## Recursos

- [enumeracao.md](enumeracao.md) — comandos de enumeração anônima e autenticada, coleta do BloodHound por método, GPP em SYSVOL, senha de LAPS de um host nomeado, leitura de trusts. Abra nos passos 2 a 4.
- [credenciais-kerberos.md](credenciais-kerberos.md) — AS-REP roast, Kerberoast, quebra offline e spraying. Abra nos passos 6 e 7, depois de conferir o gate.
- [acl-delegation.md](acl-delegation.md) — abuso por direito de ACL e por tipo de delegation, cada escrita com o comando inverso. Abra no passo 9, pelo direito que a aresta mostra.
- [adcs.md](adcs.md) — classes ESC, pedido e autenticação por certificado, relay para a CA. Abra no passo 10.
- [dcsync-tickets-trusts.md](dcsync-tickets-trusts.md) — DCSync mínimo e completo, silver e golden ticket, trusts, persistência de domínio e sua remoção. Abra nos passos 11 a 13.
- [ferramentas-e-verificacao.md](ferramentas-e-verificacao.md) — ferramentas, instalação, nomes de binário por pacote e o que foi conferido em qual versão. Abra quando um comando não existir ou uma flag for recusada.

## Referências

Consultadas em 2026-11-27.

- [Impacket](https://github.com/fortra/impacket) — exemplos e opções.
- [NetExec — wiki](https://www.netexec.wiki/)
- [BloodHound — documentação](https://bloodhound.specterops.io/)
- [Certipy — wiki](https://github.com/ly4k/Certipy/wiki)
- [Microsoft — KB5014754, mapeamento forte de certificados](https://support.microsoft.com/help/5014754)
- [Microsoft — política de bloqueio de conta](https://learn.microsoft.com/windows/security/threat-protection/security-policy-settings/account-lockout-policy)
- `docs/engagement-contract.md` — campos do contrato, estados, saldo de tentativas e tabela de alterações.
