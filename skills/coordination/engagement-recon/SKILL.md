---
name: engagement-recon
description: >
  Abra um pentest ou CTF autorizado de alvo técnico: pasta do engajamento, contrato,
  rota e mapa inicial. Use também quando outra skill parar por campo do contrato vazio
  ou ativo fora do escopo. Trabalho travado vai para progression.
---

# Preparação, reconhecimento e modelagem de ameaças

Abre o engajamento técnico: cria a pasta `engagements/<id>/`, preenche o contrato, confirma o caminho de
rede, faz o reconhecimento inicial dentro dos limites e entrega hipóteses priorizadas à skill técnica. Volta
a ser usada no meio do trabalho sempre que outra skill parar por lacuna de contrato.

## Quando usar e quando não usar

**Use** em dois momentos:

- **Início:** falta ao menos um destes: contrato preenchido, caminho de rede da máquina de ataque até o alvo, mapa inicial de ativos, hipóteses priorizadas.
- **Lacuna de contrato no meio do engajamento:** outra skill parou porque um campo está vazio, ou apareceu ativo, rede, conta ou técnica que o contrato não cobre. Aqui só os passos 1 a 3 e a saída reduzida.

| Situação | Vai para |
|---|---|
| A técnica já está definida em ativo autorizado e mapeado, com os campos que ela exige preenchidos | A skill da técnica (`web-exploitation`, `web-api-authorization`, `active-directory`, …) |
| Há credencial obtida e a pergunta é onde reusá-la | `post-exploitation` |
| O pedido é uma senha contra várias contas do domínio | `active-directory` |
| A enumeração já foi feita e o trabalho travou | `progression` |
| Produto e versão já são conhecidos e falta escolher a CVE | `cve-watch` |
| O alvo é pessoa ou empresa, não infraestrutura | `investigation-intake` |
| Subdomínio já nomeado com CNAME ou NS para provedor e resposta de recurso inexistente | `subdomain-takeover` |
| SSID e BSSID de uma rede Wi-Fi já nomeados no contrato, com adaptador em modo monitor disponível | `wireless-pentest` |

## Entrada exigida

| Entrada | Se faltar |
|---|---|
| Autorização e objetivo (em CTF, o regulamento da plataforma e a máquina alvo) | Pare e peça: sem autorização não há primeira requisição |
| Identificador do alvo (IP, domínio, aplicação, ou a VM de laboratório) | Peça; não descubra alvo varrendo fora do escopo |
| Respostas do operador para os campos do contrato que você não pode deduzir | Registre a lacuna no campo e siga só com o que os campos preenchidos cobrem |
| Máquina de ataque com as ferramentas e rota até o alvo | Peça ao operador; sem ela, faça só o preparo documental (passos 1 a 3 e 7) |
| Em lacuna no meio do engajamento: a skill que parou, o campo ou ativo em questão e o `log.md` atual | Peça à skill de origem; não reabra o contrato inteiro |

## Fluxo de decisão

1. Crie `engagements/<id>/` na raiz do projeto em uso (em CTF, `<id>` é o nome da máquina). Copie `docs/engagement-contract.md` para `contract.md` e abra `log.md` com as quatro partes da seção "O que o log.md contém". O modelo em `docs/` não se preenche. Se a pasta já existe, continue nela.
2. Preencha **todos** os campos de "Regras de abordagem" do `contract.md`, um por um (seção "Campos do contrato"). O que o operador não souber fica escrito como lacuna, com a consequência. Preencha também o bloco "Escopo e limites estruturados" (ativos, exclusões, taxa, agentes, tentativas), trocando cada `PREENCHER`; com `PREENCHER` sobrando a leitura recusa o bloco.
3. Confirme com o operador os campos que liberam ação de risco. Em lacuna no meio do engajamento, atualize só o campo em questão, date a mudança no `contract.md` e devolva à skill de origem.
4. Confirme o caminho de rede até o alvo (seção "Caminho de rede") e registre interface, IP de origem e rota.
5. Reconhecimento em camadas, do passivo ao ativo, dentro de "Limite de taxa" (seção "Reconhecimento"). Recurso: [reconhecimento.md](reconhecimento.md).
6. Registre cada ativo, serviço e versão no inventário do `log.md`, com horário, fonte e grau de confiança.
7. Modele: para cada ativo, uma hipótese no formato da seção "Modelagem", com teste mínimo e critério de parada. Priorize.
8. Atribua o veredito e entregue a hipótese de maior prioridade à skill dona, com `contract.md` e `log.md`.

## Regras e limites

**Lacuna não autoriza.** Campo vazio ou desconhecido não amplia o teste: a ação que depende dele não acontece. Escreva no campo "não definido — <o que fica bloqueado>" em vez de deixá-lo em branco, para que a skill seguinte não precise adivinhar.

**CTF não é cliente.** O regulamento da plataforma autoriza a máquina alvo. Não se estende a terceiros, à infraestrutura da plataforma nem a serviços alcançados por pivô ou SSRF. Diga em "Modalidade" qual dos dois é.

**Ativo novo.** Host, rede, domínio ou conta descobertos durante o trabalho não entram em escopo por terem sido vistos. Entram em "Ativos e contas em escopo" só com confirmação do operador (ou, em CTF, se forem parte declarada da máquina); até lá ficam no log como "visto, fora do escopo".

**Reconhecimento não explora.** Esta skill observa e enumera. Não envia credencial, payload nem pedido que mude estado; fuzzing de conteúdo e força bruta ficam para a skill técnica, com os limites dela.

**Uma VPN por vez.** Duas rotas ativas para redes de clientes ou plataformas diferentes fazem tráfego de um engajamento sair pela rede do outro.

**Nada criado no alvo.** Esta skill não deve deixar alteração; se deixou (arquivo de saída num host de salto, por exemplo), a linha entra na tabela de alterações e é removida antes de sair.

### Vereditos

| Condição observada | Veredito | Estado no contrato |
|---|---|---|
| Ativo em escopo, hipótese concreta, evidência inicial, teste mínimo e limite definidos | Pronto para validação | Hipótese registrada como `suspeita` |
| Inventário feito, nenhuma hipótese sustentada por evidência | Superfície mapeada, sem hipótese | Nenhuma entrada de hipótese; inventário entregue |
| O ativo ou a técnica não estão cobertos e o operador não respondeu | Bloqueado por escopo | `inconclusiva`, com o campo que falta; nada foi testado |
| Lacuna no meio do engajamento resolvida | Contrato atualizado | Sem mudança de estado; a skill de origem retoma |
| Pedido parcial ("só preencha o contrato", "só confira a rota") | Preparo parcial | Sem hipótese; o que não foi feito fica listado |
| Sem rota até o alvo, ou ferramenta falhou | Sem resposta | `inconclusiva`; "não respondeu" não é "não existe" |

## Campos do contrato

Os catorze, com o que cada um destrava adiante. Nenhum é opcional.

| Campo | Quem depende dele |
|---|---|
| Identificador e objetivo | Todas; critério de saída e relatório |
| Ativos e contas em escopo | Todas; `pivoting-tunneling` para cada rede de destino; `post-exploitation` para a lista de hosts nomeados; `active-directory` para a lista de contas |
| Exclusões e terceiros | Todas |
| Janela e fuso | Todas; `report-retest` |
| Modalidade | Regras de prova em `privesc-linux` e `privesc-windows` (o que é aceitável em laboratório e não em cliente) |
| Técnicas permitidas | `privesc-*` (elevação local, exploit de CVE), `active-directory` (coleta em escala, roasting, coerção, relay), skills web (fuzzing, exploração) |
| Limite de taxa | Toda varredura: esta skill, `progression`, `pivoting-tunneling`, skills web |
| Tentativas de autenticação | `post-exploitation`, `active-directory`, `privesc-linux`; contas permitidas, máximo por conta e janela, margem de lockout |
| Dados e credenciais | `post-exploitation` (coleta, amostra), `active-directory` (roasting, DCSync, dump completo) |
| Persistência e modificações | Tudo que cria ou altera: ferramentas enviadas, túneis, vetores de `privesc-*`, escrita em AD. Itens irreversíveis são nominais |
| Provas OOB e cloud | Túnel reverso, listener, SSRF, metadata |
| Contato de deconfliction | Condições de parada de todas |
| Condições de parada | Todas |
| Relatório e reteste | `report-retest`: destino, prazo, regra de severidade, janela de reteste |

Pergunte de forma fechada o que costuma ficar vago: quais contas podem receber tentativa de login e quantas por janela; se é permitido deixar arquivo temporário em host; se troca de senha, dump completo de credenciais ou reinício de serviço estão autorizados; qual a regra de severidade; quando é a janela de reteste.

## O que o log.md contém

Um arquivo, quatro partes. O formato das três últimas está em `docs/engagement-contract.md`; o do inventário é o da linha abaixo.

1. **Inventário:** `host | nome/vhost | interface ou rede | como alcançado | serviço e versão | confiança (banner, inferida, confirmada) | horário e fonte`.
2. **Registro de evidência por hipótese**, com os cinco estados.
3. **Tentativas de autenticação**, uma linha por conta e serviço, com o saldo.
4. **Alterações no alvo**, com comando de remoção.

As skills seguintes acrescentam a este arquivo; nenhuma cria registro paralelo.

## Caminho de rede

| Cenário | Conferência | Depois |
|---|---|---|
| Alvo atrás de VPN (plataforma de CTF, cliente) | Interface `tun` ou `wg` com IP, e `ip route get <alvo>` saindo por ela | Só o perfil autorizado ativo |
| Alvo público | Sem VPN por padrão; confira o IP de origem que o alvo verá | Confirme que essa origem é a combinada no contrato |
| Laboratório local ou rede isolada | A máquina de ataque tem interface no mesmo segmento do alvo | Descubra o alvo só dentro desse segmento |

Se o projeto tem `docs/environment.md`, ele diz onde as ferramentas rodam e que atalhos existem para VPN e para importar VM de laboratório; sem ele, as ferramentas rodam na própria máquina e a importação da VM é feita pelo operador no hipervisor, em rede isolada, antes do passo 4.

Para conexão reversa mais adiante, o endereço de retorno é o da interface que fala com o alvo, não o de administração da máquina de ataque. Anote-o no log.

## Reconhecimento

1. **Dado já fornecido** e observação passiva primeiro.
2. **Identidade do ativo:** IP, nome, domínio, ambiente, responsável.
3. **Superfície:** portas, serviços e versões; em web, tecnologia, caminhos expostos, autenticação; em domínio, controladores.
4. **Confiança:** separe banner observado, versão inferida e versão confirmada. Versão inferida não sustenta escolha de CVE.
5. **Negativos e limites:** porta filtrada, serviço que não respondeu, rede que não foi alcançada entram no inventário como tais.

Contexto novo (credencial, host, interface) pede enumeração restrita ao que ele abriu; isso é de `progression` ou da skill técnica, não um recomeço daqui.

## Modelagem

Para cada ativo: valor para o objetivo, entrada controlável, fronteira de confiança, identidade exigida, controle observado, impacto possível, incerteza. Priorize pelo caminho plausível e pela prova segura disponível, não pela severidade nominal de uma CVE nem por quantas ferramentas a citam.

```text
Ativo: <host/app>
Superfície observada: <serviço, porta, endpoint>
Identidade atual: <anônimo, usuário de teste, foothold>
Hipótese: <entrada -> controle -> efeito possível>
Evidência inicial: <comando/saída, horário>
Teste mínimo permitido: <uma ação e o campo do contrato que a libera>
Critério de parada: <sucesso, falha, lockout, instabilidade>
Skill dona: <slug e por quê>
```

**Estado de verificação (2026-11-27).** Opções de `nmap`, `curl`, `whatweb`, `dig` e `ip` conferidas com `--help`; nada foi executado contra alvo. Detalhe em [reconhecimento.md](reconhecimento.md).

## Critério de saída

- **Início de engajamento:** `engagements/<id>/contract.md` com os catorze campos preenchidos ou com lacuna escrita; `log.md` aberto com as quatro partes; caminho de rede registrado; inventário com horário, fonte e confiança; um bloco de modelagem por hipótese priorizada; um veredito.
- **Lacuna no meio do engajamento:** o campo foi atualizado e datado, ou a recusa do operador está registrada; a skill de origem recebeu a resposta.
- **Pedido parcial:** o que foi pedido está feito e o restante está listado como não feito.
- Pare se o operador não confirmar a autorização, ou se o alvo indicado não for o que responde no endereço dado.

## Próxima skill

| Resultado | Vai para | Entrega |
|---|---|---|
| Produto e versão confirmados | `cve-watch` | Produto, versão, como foi confirmada |
| Aplicação web | `web-exploitation`, `php-exploitation`, `web-api-authorization` ou `jwt-pentest`, conforme a hipótese | URL, tecnologia, conta de teste |
| Domínio Windows | `active-directory` | DC, domínio, ponto de partida, contas permitidas |
| App móvel, binário ou código no escopo | `mobile-android`, `mobile-ios`, `reverse-engineering`, `code-understanding` | O artefato e o que o contrato permite |
| Lacuna resolvida | A skill de origem | Campo atualizado |
| Subdomínio nomeado do escopo com registro pendente para provedor | `subdomain-takeover` | Subdomínio, registro lido |
| Contrato pronto, com o bloco estruturado, e pedido de conduzir o engajamento em ondas de subagentes | `engagement-orchestrator` | `contract.md` e `log.md` |
| Rede Wi-Fi em escopo com SSID e BSSID nomeados, e adaptador em modo monitor disponível | `wireless-pentest` | SSID, BSSID, canal e o que o contrato permite |
| Superfície mapeada, sem hipótese | Volte ao passo 7; se a enumeração já foi suficiente, `progression` | Inventário |
| Bloqueado por escopo | Nenhuma; aguarde o operador | A pergunta fechada que falta responder |

Em todos os casos a entrega inclui `contract.md` e `log.md`.

## Recursos

- [reconhecimento.md](reconhecimento.md) — comandos de conferência de rota e de reconhecimento por camada, com limite de taxa, e o estado de verificação das ferramentas. Abra nos passos 4 e 5.

## Referências

- `docs/engagement-contract.md` — modelo do contrato e formatos do `log.md`.
- `docs/skill-routing.md` — escolha e passagem entre disciplinas.
- `docs/environment.md` (opcional) — onde as ferramentas rodam e atalhos de rede nesta instalação.
- [Nmap — guia de referência](https://nmap.org/book/man.html), consultado em 2026-11-27.
