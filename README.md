# red-team-skills

Catálogo de 60 skills para **Claude Code** e **Codex** cobrindo pentest, análise de código e binários, mobile, inteligência de vulnerabilidades e investigação de pessoas e empresas em fontes abertas.

Uma skill é um procedimento escrito para o agente: quando usar, o que exigir antes de começar, o que fazer, quando parar e para qual skill passar o trabalho. O agente lê a descrição de todas, escolhe a que casa com o pedido e só então carrega o conteúdo.

> [!WARNING]
> **Uso restrito a ambiente autorizado.**
>
> Este material descreve técnicas ofensivas. Use somente em sistemas que são seus ou para os quais você tem autorização por escrito do responsável: pentest contratado com escopo definido, CTF, laboratório próprio ou pesquisa defensiva. Executar essas técnicas contra terceiros sem autorização é crime em praticamente toda jurisdição (no Brasil, art. 154-A do Código Penal, entre outros).
>
> As skills de investigação tratam dados pessoais. Só as use com finalidade legítima, solicitante verificado e dentro da LGPD ou da lei aplicável; elas recusam monitoramento de pessoas por desenho.
>
> O material é fornecido como está, sem garantia. Quem executa responde pelo uso. Os comandos podem derrubar serviços, bloquear contas ou alterar dados: leia antes de rodar.

## Como as skills impõem o uso autorizado

O aviso acima não é só texto. As skills param sozinhas quando falta autorização:

- **Contrato antes da ação.** Toda skill operacional exige `docs/engagement-contract.md` preenchido (ativos em escopo, técnicas permitidas, limite de taxa, tentativas de autenticação, tratamento de dados, persistência, condições de parada). Campo vazio não autoriza a técnica; a skill manda voltar a `engagement-recon`.
- **Caso antes da coleta.** As skills de investigação exigem `docs/investigation-case.md` (solicitante verificado, tipo de caso, finalidade, limite de saída). Um achado não amplia o caso.
- **Prova antes do veredito.** Sinal de scanner não vira vulnerabilidade sem validação; o registro de evidência tem hipótese, comando, saída, efeito e rollback.
- **Menor experimento.** Onde a ação pode afetar contas, disponibilidade ou dados, a skill pede o menor teste que responde à hipótese e o plano de reversão.

## O que há no catálogo

| Grupo | Skills | Para quê |
|---|---|---|
| `coordination` | `engagement-recon`, `engagement-orchestrator`, `progression`, `report-retest` | Abrir o engajamento, conduzi-lo em ondas de subagentes, destravar quando não há próximo passo, relatar e retestar |
| `operations` | `web-exploitation`, `php-exploitation`, `web-api-authorization`, `jwt-pentest`, `active-directory`, `privesc-linux`, `privesc-windows`, `post-exploitation`, `pivoting-tunneling`, `payload-delivery`, `malware-analysis`, `graphql-pentest`, `grpc-pentest`, `websocket-pentest`, `request-smuggling`, `cache-poisoning`, `oauth-oidc`, `race-condition`, `subdomain-takeover`, `spring-exploitation`, `aspnet-exploitation`, `nextjs-exploitation`, `wordpress-exploitation`, `cloud-pentest`, `kubernetes-pentest`, `container-escape`, `ci-cd-pentest`, `llm-pentest`, `agent-pentest`, `wireless-pentest`, `iot-pentest` | Técnica contra alvo em escopo: classes web e de API, stacks específicas, nuvem e contêineres, pipelines, aplicações com LLM, rádio e dispositivos embarcados |
| `analysis` | `code-understanding`, `hypothesis-audit`, `static-analysis-triage`, `exploitability-validation`, `fuzzing`, `crash-analysis`, `binary-exploitation`, `reverse-engineering`, `frida-instrumentation`, `smart-contract-audit` | Código-fonte, binários, runtime e contratos inteligentes EVM |
| `intelligence` | `cve-watch`, `cve-patch-analysis`, `sca-supply-chain`, `oss-forensics` | CVEs, patches, dependências e repositórios |
| `mobile` | `mobile-android`, `mobile-ios` | Apps em device de teste |
| `investigation` | `investigation-intake`, `person-records`, `company-records`, `digital-footprint`, `breach-exposure`, `connection-mapping`, `identity-resolution`, `evidence-assessment`, `investigation-report` | Pessoas e empresas em fontes abertas |

O índice completo, com a descrição de cada skill, está em [`skills/README.md`](skills/README.md). A tabela "situação observada → primeira skill → passagem" está em [`docs/skill-routing.md`](docs/skill-routing.md).

## Requisitos

- Linux (conferido em Kali Rolling; funciona em outras distribuições).
- [Claude Code](https://claude.com/claude-code) ou Codex CLI.
- Python 3 com PyYAML, só para validar e instalar o catálogo.
- As ferramentas que cada skill cita (nmap, ffuf, sqlmap, impacket, netexec, Ghidra, Frida, curl, jq, dig, grpcurl, kubectl, docker, aws, az, gcloud, wpscan, forge e anvil do Foundry, a suíte aircrack-ng, hcxtools, hashcat, hostapd, wpa_supplicant, iw, openocd, flashrom, minicom, mosquitto, coap-client, tshark, cast do Foundry, wscat, websocat, openssl, nsenter, capsh, nc, git etc.). O repositório não instala nenhuma; cada skill diz o que usa e em que estado de verificação o comando está.

## Instalação

```bash
git clone https://github.com/raphaelmta/red-team-skills.git
cd red-team-skills
pip install -r tools/requirements.txt
bash tools/verify.sh        # deve terminar em "OK: catálogo verificado"
```

**Usar só dentro deste diretório:** não há mais nada a fazer. O Claude Code lê `.claude/skills` e o Codex lê `.agents/skills`; os dois são links para a mesma fonte em `skills/`.

**Usar em qualquer diretório da máquina:**

```bash
python3 tools/skill_framework.py sync --global
python3 tools/skill_framework.py check --global
```

Isso cria links em `~/.claude/skills`, `~/.agents/skills` e `~/.claude/agents` (subagentes) apontando para este clone. Não há cópia: um `git pull` aqui atualiza os dois agentes. Se mover o clone, rode `sync --global` de novo.

Dois ajustes valem a pena na instalação global:

- **Codex com muitos plugins:** a lista de skills tem orçamento de contexto e as descrições podem ser cortadas. Em `~/.codex/config.toml`, acrescente `[skills]` com `max_context_tokens = 10000`. Com a instalação global, dentro do próprio clone o Codex recebe cada skill duas vezes (a do projeto e a global), o que gasta esse orçamento em dobro.
- **Modelos de `docs/` fora do clone:** as skills citam `docs/engagement-contract.md` e afins por caminho relativo. Na instrução global do agente (`~/.claude/CLAUDE.md`, `~/.codex/AGENTS.md`), diga onde está o clone e mande copiar o modelo para o projeto atual antes de preencher.

**Instalar como plugin do Claude Code:**

Este repositório também é um plugin do Claude Code (`red-team-ops`) e seu próprio marketplace de um plugin só: os manifestos `.claude-plugin/plugin.json` e `.claude-plugin/marketplace.json` na raiz. Instalar um plugin de marketplace é um `git clone` do repositório feito pelo Claude Code; no próprio Claude Code:

```
/plugin marketplace add raphaelmta/red-team-skills
/plugin install red-team-ops@red-team-ops
```

O primeiro comando registra este repositório como marketplace (clonando-o); o segundo instala o plugin `red-team-ops` dele. O plugin carrega as skills de `plugin/skills/` (links achatados para a fonte em `skills/`), os subagentes de `agents/` e o hook de escopo de `hooks/hooks.json`. O clone do marketplace é mantido pelo Claude Code, não por você: para atualizar, use `/plugin marketplace update red-team-ops`, e não `git pull`. Estado de verificação: **não verificado** — os comandos `/plugin` de instalação e atualização não foram executados no sistema de conferência; confira o `/plugin` da sua versão do Claude Code.

Esse caminho é **aditivo** e não substitui o `sync`: quem trabalha dentro do clone ou usa o Codex continua pelos links de `.claude/skills` e `.agents/skills` descritos acima. Os comandos `/plugin` acima são do Claude Code; **no Codex, instale pelo `sync --global`**, não pelo `/plugin`. O instalador de plugin do Codex copia o pacote para um cache próprio, e aqui o plugin é uma *view* por links achatados sobre a fonte única em `skills/`, não um pacote autocontido copiável — por isso o Codex é servido pelos links de `.agents/skills`, que já carregam o `card.json` de cada skill. Use o plugin para ter o catálogo no Claude Code em qualquer projeto sem manter a instalação global por `sync`.

## Uso na prática

### Como uma skill é acionada

| | Automático | Explícito |
|---|---|---|
| Claude Code | Descreva a situação; o agente escolhe pela descrição | `/nome-da-skill` |
| Codex | Idem | `$nome-da-skill`, ou `/skills` para listar |

Descreva **o que você tem e em que fase está**, não a ferramenta que quer rodar. "Tenho shell como www-data num Ubuntu 22.04 em escopo e preciso de root" aciona `privesc-linux`; "roda o linpeas" não diz nada ao roteamento.

### Fluxo de um pentest ou CTF

1. **Abrir.** Crie uma pasta para o engajamento e peça o início:

   > Vou começar um pentest autorizado em 10.10.10.5 (laboratório próprio). Tenho o IP e o objetivo de obter root. Abra o engajamento.

   `engagement-recon` copia e preenche o contrato, confirma o caminho de rede e faz o reconhecimento limitado. Em CTF, o regulamento da plataforma e a máquina alvo fazem o papel da autorização, mas o contrato continua sendo preenchido.

2. **Seguir a evidência.** Cada skill termina dizendo qual é a próxima. Exemplos de pedido e da skill que atende:

   | Situação | Skill |
   |---|---|
   | "A porta 80 tem um parâmetro `id` que devolve erro de SQL" | `web-exploitation` |
   | "Achei um `.env` de Laravel com `APP_KEY` exposta" | `php-exploitation` |
   | "A API devolve o pedido de outro usuário se eu trocar o número na URL" | `web-api-authorization` |
   | "Tenho um usuário de domínio de baixo privilégio e a saída do BloodHound" | `active-directory` |
   | "O serviço escuta só em 127.0.0.1:8080 no host comprometido" | `pivoting-tunneling` |
   | "O `/graphql` responde a `{__typename}` e quero saber se a introspecção está aberta" | `graphql-pentest` |
   | "O login redireciona para um IdP com `response_type` e `redirect_uri`" | `oauth-oidc` |
   | "Achei uma chave de acesso de nuvem no host e a conta está no escopo" | `cloud-pentest` |
   | "Tenho shell num pod e um token de service account montado" | `kubernetes-pentest` |
   | "O chat da aplicação responde com um modelo de linguagem e chama ferramentas" | `agent-pentest` |
   | "Enumerei tudo e não sei o que fazer agora" | `progression` |

3. **Fechar.** `report-retest` consolida as evidências registradas em relatório reproduzível, a partir de `docs/report-template.md`, e conduz o reteste depois da correção.

### Fluxo de revisão de código

`code-understanding` (mapear entradas e sinks) → `hypothesis-audit` ou `static-analysis-triage` (achar candidatos) → `exploitability-validation` (provar ou descartar) → `report-retest`. Para alvo nativo: `fuzzing` → `crash-analysis` → `binary-exploitation`.

### Fluxo de investigação

`investigation-intake` (verifica o solicitante, define tipo de caso e limite de saída) → skills de fonte (`person-records`, `company-records`, `digital-footprint`, `breach-exposure`) → `identity-resolution` (o registro é mesmo do alvo?) → `evidence-assessment` (confiança por afirmação) → `investigation-report`.

### Fluxo orquestrado

Com contrato preenchido e o bloco de escopo e limites estruturados, um engajamento pode correr em ondas de subagentes despachadas pela sessão principal, o orquestrador. Os subagentes ficam em `agents/` e são ligados em `.claude/agents/` pelo mesmo `sync` das skills:

| Agente | Papel |
|---|---|
| `recon-scout` | Observa o alvo e devolve sinais do vocabulário de `skills/routing-map.json`, cada um com o artefato que o prova |
| `skill-executor` | Roda uma skill sobre um sinal ou hipótese, dentro das cotas, e grava os achados em `findings/` |
| `finding-verifier` | Revisa cada achado só pelos artefatos e recalcula a severidade, sem ler o raciocínio do executor |
| `coverage-auditor` | Diz, por par sinal/skill do plano, se houve tentativa, bloqueio ou nada |

Cada agente escreve no seu fragmento de onda (`engagements/<id>/waves/<onda>/<agente>.md`) e nos artefatos que cria; o executor grava também os seus achados em `findings/F-NNN.json` e o revisor só o bloco `review` do achado que recebeu. Apenas o orquestrador escreve no `log.md`. Nenhum subagente despacha outro. A skill `engagement-orchestrator` conduz as ondas.

Para pedir:

> O contrato de engagements/lab-01 está preenchido, com o bloco de escopo e limites. Conduza o engajamento em ondas.

O orquestrador não autoriza nada: ele só distribui o que o contrato já permite e reparte entre os executores o limite de taxa e as tentativas de autenticação. Três ferramentas sem modelo sustentam o fluxo:

| Ferramenta | O que garante |
|---|---|
| `tools/contract_scope.py` | Lê o bloco `## Escopo e limites estruturados` do contrato; o bloco do modelo vem com marcadores `PREENCHER` e é recusado até ser preenchido |
| `tools/routing_map.py` | Traduz sinais observados em skill, faixa de modelo e fase, por tabela (`skills/routing-map.json`) |
| `tools/finding_check.py` | Reprova achado fora do formato (`docs/finding.schema.json`), sem artefato, com ativo fora do escopo ou com mudança sem rollback; sai com código 2 quando o contrato não tem o bloco |

Sem o bloco estruturado não há onda paralela: o orquestrador roda um executor por vez. Sem ferramenta de subagente (Codex), a skill executa as mesmas etapas em sequência e marca os achados com "revisão independente: não". O relatório de `report-retest` traz essa coluna para todo achado.

### Camada de card e custo de token

Cada skill tem, além do `SKILL.md`, um cartão compacto `card.json` na mesma pasta (`skills/<grupo>/<skill>/card.json`), com os campos que o despacho usa: sinais que a acionam, faixa de modelo, fase, gates, receitas, formato de achado, critério de saída, próximas skills e o hash do `SKILL.md`. O orquestrador e o executor agem a partir do cartão, não da prosa de até 500 linhas: `tools/cards.py plan <sinais>` devolve a visão de despacho só das skills roteadas, e `tools/cards.py view <skill>` a de uma. A prosa do `SKILL.md` é o **manual** — puxada sob demanda, quando o executor precisa do procedimento detalhado, não em todo despacho. Assim o roteamento e o enquadramento de uma onda custam uma fração dos tokens que custaria reler o corpo inteiro de cada skill candidata.

O cartão não pode divergir da fonte: ele guarda o `sha256` do `SKILL.md` e `tools/card_check.py` reprova qualquer cartão cujo hash não bata com o arquivo atual, além de conferir o esquema, o casamento com o manifesto e que cada sinal do cartão existe em `skills/routing-map.json`. `tools/card_eval.py` fecha a ida e volta entre cartões e mapa: todo sinal de um cartão roteia para a própria skill e todo sinal que o mapa roteia para uma skill está no cartão dela. Os dois rodam em `tools/verify.sh`.

Dentro de um engajamento, o hook `PreToolUse` `hooks/scope-gate.py` bloqueia comandos Bash e ferramentas `mcp__kali__` cujo alvo esteja fora do escopo do contrato (outras ferramentas não passam por ele); fora de um engajamento ele não faz nada, e sempre libera loopback e bind local.

### Estado de verificação dos comandos

Cada skill com comandos declara contra qual sistema e versão eles foram conferidos, em três níveis que não são equivalentes:

- **executado:** o comando rodou;
- **conferido:** as opções existem no `--help` daquela versão, mas o comando não foi executado contra alvo;
- **não verificado:** depende de ferramenta ou sistema que não estava disponível.

Em outra versão ou distribuição, confira o `--help` antes de confiar. Tabelas de CVE trazem fonte e data de consulta; envelhecem.

## Estrutura do repositório

```
skills/<grupo>/<skill>/SKILL.md   fonte única de cada skill; recursos sob demanda na mesma pasta
skills/<grupo>/<skill>/card.json  cartão compacto de despacho; hash preso ao SKILL.md da mesma pasta
skills/manifest.json              grupo, precedência, contrato, revisão e hash de cada skill
skills/routing-map.json           sinal observado → skill → faixa de modelo → fase
.claude-plugin/plugin.json        manifesto do plugin red-team-ops do Claude Code
.claude-plugin/marketplace.json   marketplace de um plugin só, servido deste repositório
hooks/hooks.json, hooks/scope-gate.py  hook PreToolUse que bloqueia alvo fora do escopo do contrato
skills/evals/routing-cases.json   casos de roteamento (positivo e quase colisão por skill)
skills/evals/verifier-cases/      achados verdadeiros e armadilhas para avaliar o revisor
.claude/skills, .agents/skills    links para a fonte (Claude Code e Codex)
agents/<nome>.md                  subagentes por papel do fluxo orquestrado
.claude/agents                    links para agents/ (Claude Code)
docs/engagement-contract.md       modelo de contrato de engajamento e registro de evidência
docs/finding.schema.json          formato fixo de achado do fluxo orquestrado
docs/investigation-case.md        modelo de contrato de caso de investigação
docs/report-template.md           modelo de relatório
docs/skill-routing.md             qual skill abre cada situação
docs/skill-maintenance.md         como alterar, validar e revisar o catálogo
tools/                            validador, escopo, mapa de sinais, cartões, conferência de achado, avaliações e verify.sh
tests/                            testes das ferramentas
```

## Alterar ou criar uma skill

```bash
# edite skills/<grupo>/<skill>/SKILL.md, depois:
python3 tools/skill_framework.py stamp <skill>   # grava hash e data de revisão
python3 tools/skill_framework.py index           # se mudou nome, descrição ou grupo
python3 tools/skill_framework.py sync            # se a skill é nova, renomeada ou removida
bash tools/verify.sh
```

O validador reprova skill sem as seções do contrato (`Quando usar e quando não usar`, `Entrada exigida`, `Critério de saída`, `Próxima skill`, `Referências`), sem caso de avaliação, acima de 500 linhas, com link quebrado, alterada sem `stamp` ou com referência a uma máquina específica. Skill nova tem descrição de até 220 caracteres; a que produz achado (`emits_findings`) precisa da seção `O que o revisor exige`, e a roteada por sinal (`routed_by: signal`) precisa de ao menos dois sinais em `skills/routing-map.json`. Para medir se a descrição escolhe a skill certa:

```bash
python3 tools/routing_eval.py --runner claude --reps 3
python3 tools/routing_eval.py --runner codex --reps 3
```

E para medir se o revisor derruba achado falso e mantém o verdadeiro:

```bash
python3 tools/verifier_eval.py --runner claude --reps 3
```

O ciclo completo está em [`docs/skill-maintenance.md`](docs/skill-maintenance.md).

## Limites conhecidos

- A avaliação de roteamento mede se o agente **escolhe** a skill certa, não se a técnica dá certo no alvo. Três repetições por caso oscilam; caso de fronteira pede mais repetições antes de se concluir que regrediu.
- A orquestração com subagentes existe só no Claude Code. No Codex, a entrada de `engagement-orchestrator` na lista de skills piorou o roteamento de três casos antigos na medição de 2026-11-30; a correção ainda está em aberto, e os casos das skills acrescentadas depois do primeiro lote não foram medidos no Codex.
- No runner do Claude, cerca de uma dúzia de casos não é avaliada porque a CLI recusa o pedido; eles aparecem como `error`, não como aprovados.
- O fluxo orquestrado ainda não foi ensaiado num laboratório de ponta a ponta; as ferramentas e o revisor foram testados isoladamente.
- As skills de nuvem, cluster, CI/CD, Wi-Fi, IoT e contratos inteligentes não tiveram laboratório: seus comandos estão conferidos em documentação ou não verificados.
- Parte dos comandos está só conferida por `--help`, e o que depende de Windows, macOS, iOS ou de ferramenta ausente no sistema de conferência segue não verificado.
- O texto está em português.
