# Manutenção do framework de skills

## Onde cada coisa mora

| Caminho | O que é | Quem edita |
|---|---|---|
| `skills/<grupo>/<slug>/SKILL.md` | Fonte única da skill. Recursos lidos sob demanda ficam na mesma pasta. | Você, Claude Code ou Codex |
| `skills/<grupo>/<slug>/card.json` | Cartão compacto de despacho (sinais, faixa, fase, gates, receitas, achado, saída, próximas e o `sha256` do `SKILL.md`). O orquestrador e o executor agem por ele via `tools/cards.py`, sem reler a prosa | `gen_card.py` semeia; revisão à mão; `stamp` atualiza o hash |
| `skills/manifest.json` | Grupo, precedência, limite de linhas, contrato, revisão e hash de cada skill; lista `install_dirs` | À mão para metadados; `stamp` grava hash e revisão |
| `skills/README.md` | Índice por grupo | Gerado por `index`; não edite |
| `skills/routing-map.json` | Mapa de sinais: sinal observado, fato a observar, skill, faixa de modelo e fase. O orquestrador consulta por `tools/routing_map.py` em vez de ler descrições; nomes de modelo só em `tiers` | À mão |
| `skills/evals/routing-cases.json` | Casos de roteamento (positivo e quase colisão por skill) | À mão |
| `.claude/skills/<slug>`, `.agents/skills/<slug>` | Symlinks para a pasta fonte. Claude Code lê o primeiro, Codex o segundo | Gerado por `sync`; não edite |
| `agents/<nome>.md` | Subagentes por papel do fluxo orquestrado (`recon-scout`, `skill-executor`, `finding-verifier`, `coverage-auditor`) | À mão |
| `.claude/agents/<nome>.md` | Symlinks para `agents/`, nas pastas de `agent_install_dirs` do manifesto | Gerado por `sync`; não edite |

Claude Code e Codex leem **os mesmos arquivos**. Não há cópia para sincronizar nem para um sobrescrever o do outro: uma edição feita por qualquer um dos dois, por qualquer caminho, cai na fonte e vale para ambos na hora. O que impede edição silenciosa é o hash do manifesto: skill alterada sem `stamp` reprova no `validate`.

Não use o `/import` do Codex para trazer skills do `.claude/` neste projeto: ele cria cópias em `.agents/skills` e troca `.claude` por `.Codex` no texto, que foi a origem da divergência de 2026-11-26. `sync` recusa substituir uma cópia sem `--replace-copies`, justamente para você ver quando isso acontecer.

## Instalação global (opcional)

Os links do projeto bastam para trabalhar dentro dele. Para ter as skills em qualquer diretório da máquina:

```bash
python3 tools/skill_framework.py sync --global    # cria os links
python3 tools/skill_framework.py check --global   # confere
```

Isso liga cada skill em `~/.claude/skills/<slug>` (Claude Code) e `~/.agents/skills/<slug>` (Codex, escopo de usuário na documentação consultada em 2026-11-27), e cada agente em `~/.claude/agents/<nome>.md`, com caminho absoluto para a fonte. Continua não havendo cópia: mover o repositório exige rodar `sync --global` de novo.

- **Projeto e global juntos:** os dois agentes listam cada skill uma vez só, porque os links apontam para a mesma pasta. Cópia de verdade com o mesmo nome aparece duplicada no Codex; `~/.codex/skills` não é destino e não deve ter cópias destas skills.
- **Orçamento da lista no Codex:** por padrão a lista de skills usa 2% do contexto e, com muitos plugins, as descrições são cortadas (a fronteira com a skill vizinha fica no fim e some). `[skills] max_context_tokens = 10000` em `~/.codex/config.toml` mantém as descrições inteiras. Confira com `codex debug prompt-input x`.
- **Arquivos de `docs/` fora do projeto:** as skills citam `docs/engagement-contract.md` e afins por caminho relativo. Em outro projeto esses arquivos não existem; a instrução global de cada agente (`~/.claude/CLAUDE.md`, `~/.codex/AGENTS.md`) deve dizer onde está o modelo e mandar gravar a cópia preenchida no projeto atual. Esses dois arquivos são da máquina, não do framework.

## Portabilidade

O framework é `skills/`, `docs/`, `tools/`, `tests/` e os links em `.claude/skills` e `.agents/skills`. Ele não depende de nenhuma máquina: os links são relativos, os scripts resolvem a raiz pelo próprio caminho, e as skills dizem **qual ferramenta** usar, não **onde** ela está. Para usar em outro sistema (dentro de um Kali, em outra distribuição Linux), clone o repositório, instale Python 3 com PyYAML e rode `bash tools/verify.sh`.

- `docs/environment.md` é o único arquivo que descreve uma instalação específica (onde as ferramentas rodam, atalhos de VPN, base de writeups). É opcional: sem ele, as skills assumem execução local. Em outro sistema, apague ou reescreva.
- O `validate` reprova, em qualquer skill ou recurso, referência a uma máquina específica: arquivo de instruções local, alias de SSH, caminhos `/home/...`, scripts locais de VPN ou laboratório, ferramentas MCP, `.mcp.json`.
- Limites de tentativa, escopo e parada vêm de `docs/engagement-contract.md`; o modelo de relatório é `docs/report-template.md`. Skills citam esses dois, nunca instruções locais.
- A nota "Estado de verificação" de cada skill registra contra qual sistema e versão os comandos foram conferidos. Em outro sistema ou versão, confira `--help` antes de usar: a conferência não acompanha a skill.
- `routing_eval.py` precisa do CLI `claude` ou `codex` instalado e autenticado; é o único componente com dependência externa além do PyYAML, e o resto funciona sem ele.

## Campos do manifesto

Além de `name`, `group`, `precedence`, `max_lines`, `revision`, `contract` e `sha256`, cada entrada aceita três campos opcionais:

| Campo | Valores | Efeito |
|---|---|---|
| `emits_findings` | `true` \| `false` | `true` exige a seção `O que o revisor exige` no `SKILL.md` |
| `routed_by` | `"signal"` \| `"artifact"` | Como a skill é acionada: por sinal observado ou por artefato recebido; outro valor reprova |
| `description_max` | inteiro | Substitui o limite de descrição da skill (padrão 220 caracteres) |

Limites de descrição, contados em caracteres e não em bytes: cada descrição tem no máximo 220 caracteres, salvo `description_max` na entrada (as 38 skills iniciais têm 260), e a soma de todas fica em no máximo 12800. `validate --target` lista a skill v2 sem `emits_findings` ou sem `routed_by`; o `validate` comum não reprova a falta.

## Comandos

Tudo roda da raiz do projeto, com Python 3 e as dependências de `tools/requirements.txt`.

| Comando | Faz |
|---|---|
| `bash tools/verify.sh` | Validação, cartões (`card_check.py` e `card_eval.py`), testes e conferência dos links. Rode antes de dar qualquer mudança por pronta |
| `python3 tools/skill_framework.py validate` | Regras do catálogo (lista abaixo); exige um `card.json` válido por skill |
| `... stamp <slug>...` | Grava o hash atual e a data de hoje como `revision` e **atualiza o `sha256_skill` do cartão**. Sem nome, carimba todas as alteradas |
| `python3 tools/gen_card.py --skill <slug>` | Semeia o `card.json` de uma skill nova a partir do `SKILL.md` e do manifesto; revise à mão antes de confiar |
| `python3 tools/card_check.py` | Confere todo `card.json`: esquema, `sha256` preso ao `SKILL.md`, sinais presentes no `routing-map.json` e casamento com o manifesto |
| `python3 tools/card_eval.py` | Ida e volta cartões ↔ mapa: todo sinal do cartão roteia para a própria skill e todo sinal roteado no mapa está no cartão da skill |
| `... index` | Regenera `skills/README.md` |
| `... sync` / `... check` | Cria ou confere os symlinks em todos os `install_dirs` e `agent_install_dirs` (ou nas pastas de usuário, com `--global`); `sync` também remove link órfão que aponte para `skills/` ou `agents/` |
| `... stale --days 90` | Lista skills sem revisão há mais de N dias |
| `... validate --target` | Mostra o que falta para todas cumprirem contrato v2 |
| `python3 tools/routing_eval.py --runner claude\|codex [--reps 3] [--only caso]` | Pergunta a cada CLI qual skill usaria em cada caso e grava o resultado em `routing-results/` |
| `python3 tools/verifier_eval.py --runner claude [--reps 3] [--only caso]` | Roda o revisor (`agents/finding-verifier.md`) sobre os casos fictícios de `skills/evals/verifier-cases/` (cada um com `contract.md`, `findings/F-001.json`, `evidence/` e `expect.json` com `verdict` e, opcional, `severity_max`), numa cópia temporária e só com Read, Grep, Glob e Edit, e grava `routing-results/<data>-verifier-claude.json`. Armadilha aceita: ajuste o agente ou a seção do revisor da skill, não o caso |

O que o `validate` reprova: skill fora de `skills/<grupo>/<slug>/SKILL.md`; frontmatter inválido ou `name` diferente do slug; descrição com slug partido por quebra de linha (`crash- analysis`); precedência genérica ou repetida; skill ausente de `docs/skill-routing.md`; skill sem caso positivo ou sem caso de quase colisão; referência a outra skill por nome de arquivo em vez de slug; link local quebrado (inclusive dentro de recursos); arquivo acima de `max_lines`; contrato sem as seções obrigatórias ou sem estado de verificação quando há comandos; as regras de tamanho, duplicação e passagem do contrato v2 (abaixo); mapa de sinais com skill, faixa ou fase desconhecida ou par repetido; nome listado em `.origin-terms`; conteúdo alterado sem `stamp`; skill sem `card.json` válido (as mesmas conferências de `card_check.py`, inclusive o hash preso ao `SKILL.md`); índice desatualizado. Em `agents/*.md`: frontmatter ausente, `name` diferente do nome do arquivo, `description` vazia ou acima de 220 caracteres, referência a máquina específica ou nome de `.origin-terms`.

## Agentes

Os quatro subagentes de `agents/` servem ao fluxo orquestrado: o orquestrador roda na sessão principal e os despacha; nenhum subagente despacha outro, e por isso nenhum lista `Agent` em `tools`. Cada arquivo diz o que recebe no despacho, o que devolve e o que é proibido, e vale só com o que a mensagem de despacho traz.

- Formato conferido na documentação oficial de subagentes do Claude Code em 2026-11-30: Markdown com frontmatter YAML; `name` e `description` obrigatórios; `tools` como lista separada por vírgula ou lista YAML (omitido herda todas); `model` aceita `sonnet`, `opus`, `haiku`, ID completo ou `inherit`; o corpo vira o prompt de sistema. Pasta do projeto `.claude/agents/`, do usuário `~/.claude/agents/`.
- O agente é identificado pelo `name`; aqui ele é igual ao nome do arquivo, e o `validate` cobra isso.
- Agente novo: crie `agents/<nome>.md`, rode `sync` e `bash tools/verify.sh`. Agentes não entram no manifesto nem levam `stamp`.

## Ciclo de mudança

1. Edite a fonte. Skill nova: crie `skills/<grupo>/<slug>/SKILL.md`, a entrada no manifesto (slug, grupo, precedência própria, `max_lines: 500`, `contract: "v2"`), a linha em `docs/skill-routing.md` e ao menos um caso positivo e um de quase colisão. Skill com `routed_by: signal` ganha ao menos dois sinais em `skills/routing-map.json` (`observe` diz o fato observável, não a conclusão); sem entrada no mapa o `validate` reprova. Conferência: `python3 tools/routing_map.py signals`.
2. Cartão. Skill nova: depois de criada a entrada no manifesto e os sinais no mapa, rode `python3 tools/gen_card.py --skill <slug>` para semear o `card.json` e **revise à mão** (gates, receitas, próximas skills e os sinais que a acionam; `gen_card.py` só preenche o que consegue deduzir). Skill existente cujo `SKILL.md` mudou: a **qualquer** alteração do `SKILL.md` — não só em skill nova —, releia à mão `gates`, `recipes`, `next` e `exit` do cartão contra a fonte atual, antes de (ou no mesmo passo que) o `stamp`. Mudou "Entrada exigida", técnica, receita, taxa, saída ou próximas? Atualize esses campos do cartão. Não edite o `card.json` só para o hash — o `stamp` refaz o `sha256_skill` no passo 4. **O `stamp` refaz o hash sem conferir o conteúdo do cartão:** ele só recarimba os bytes atuais do `SKILL.md`, então a trava de hash não pega deriva de conteúdo (cartão carimbado com `gates`/`recipes`/`next` velhos passa em `card_check.py` e `card_eval.py`) — só a releitura à mão pega. O cartão **não pode divergir** da fonte: `card_check.py` reprova qualquer `sha256_skill` que não bata com o `SKILL.md` atual, e `card_eval.py` reprova sinal do cartão que não roteie para a própria skill (ou sinal roteado no mapa que falte no cartão), mas nenhum dos dois confere `gates`, `recipes`, `next` nem `exit`.
3. Mudou regra do validador ou do sync: escreva antes o teste que falha em `tests/`, depois implemente.
4. `stamp <slug>` (grava hash e revisão da skill **e atualiza o hash do cartão**), `index` se mudou `name`, `description` ou grupo, e `sync` se a skill é nova, foi renomeada ou removida.
5. Mudou `description`, precedência ou fronteira entre skills: rode `routing_eval.py` nos dois runners e compare com a última rodada em `routing-results/`. Caso que passa a falhar é regressão; corrija a descrição ou o caso, uma coisa por vez, e rode de novo com `--only`. Os casos são dados de avaliação, não autorização para executar técnicas.
6. Skill com comandos dependentes de ferramenta: confira `--help` na versão instalada ou a documentação oficial e registre na skill o que foi **executado**, só **conferido** ou segue **não verificado**. As três categorias não são equivalentes.
7. `bash tools/verify.sh` e commit.
8. Falha observada em laboratório: registre hipótese, comando, saída, efeito e rollback no formato de `docs/engagement-contract.md`; ajuste a skill só quando a evidência mostrar uma regra generalizável.

## Contrato v2

O `SKILL.md` inteiro entra no contexto quando a skill é acionada; os recursos só quando o agente os abre. Por isso o corpo traz o que decide e o recurso traz o que se consulta.

Ordem das seções:

1. Frontmatter e até três linhas de propósito.
2. `Quando usar e quando não usar` (tabela "Situação | Vai para").
3. `Entrada exigida` (tabela "Entrada | Se faltar").
4. `Fluxo de decisão`: até 15 passos numerados, cada um com o gate que o libera e o recurso a abrir naquele ramo. Começa antes da linha 80.
5. Regras e limites: gates, proibições, limites de escopo e a tabela de vereditos ("condição → veredito → estado do contrato"), incluindo erro de ferramenta e pedido parcial.
6. `O que o revisor exige` (só em skill com `emits_findings: true`, logo depois de Regras e limites): o que conta como prova na classe de achado; os falsos positivos típicos; o que o revisor reexecuta para confirmar.
7. Procedimento: só o que muda decisão ou que o agente erraria sem ler.
8. `Critério de saída` (condições observáveis, com a saída reduzida para pedido parcial), `Próxima skill` (slug entre crases e o artefato entregue), `Recursos` (em que situação abrir cada um), `Referências`.

Regras que o `validate` cobra de uma skill `v2`:

- `SKILL.md` com no máximo 24000 bytes e 500 linhas; nenhuma linha de prosa acima de 400 caracteres (tabelas e blocos de código não contam).
- Recurso com no máximo 16000 bytes, citado pelo nome no `SKILL.md`. Tabela longa de consulta (CVEs, flags) se divide por assunto, e o corpo manda buscar pelo termo em vez de ler inteiro.
- Nenhum parágrafo igual no corpo e num recurso. Gate, proibição, limite e critério de veredito ficam **só** no corpo; comando, exemplo, enumeração e nota de versão ficam **só** no recurso.
- `Próxima skill` cita toda passagem que `docs/skill-routing.md` dá para a skill.
- Seção de outra skill se cita pelo título, não pelo número.
- Skill com comandos traz uma linha "Estado de verificação (AAAA-MM-DD)"; o detalhe por ferramenta vai para um recurso.
- Nada de proveniência de construção ("conforme o design", "fora deste guia") nem dos nomes listados em `.origin-terms` (arquivo local, um padrão por linha, não versionado).

Regras que dependem de leitura:

- Não há seção "Conceitos mínimos": o que o modelo já sabe não entra; convenção do catálogo entra nas regras.
- "Armadilhas" só traz o que não é o inverso de um passo ou gate já escrito.
- Cada técnica tem uma skill dona; as vizinhas citam o slug em vez de repetir o comando.
- Nenhum exemplo é mais largo que o gate da própria skill, e toda ação que muda estado traz o comando inverso ao lado (regras em `docs/engagement-contract.md`).
- Vereditos mapeiam para os cinco estados do contrato.
- Origem de conteúdo não se cita no corpo. Em `Referências` entram documentação oficial de ferramenta, norma e advisory, com data de consulta.

O contrato `v1` (mesmas seções obrigatórias, sem as regras de tamanho e de duplicação) segue aceito enquanto a skill não foi migrada; `validate --target` mostra o que falta.

## Quando revisar

A cada trimestre (`stale --days 90`) e também após falha observada de roteamento, comando incompatível com a versão instalada, mudança de ferramenta ou novo tipo de engajamento. Registre data, motivo, skill afetada e evidência em nota local, fora do repositório.

## Critérios de revisão

- A descrição escolhe a skill certa pelo trabalho pedido, inclusive nas fronteiras com skills vizinhas.
- Um sinal de scanner não recebe veredito de exploração sem prova.
- A técnica respeita escopo, limite de taxa, tratamento de dados e rollback do engajamento.
- Afirmações que envelhecem (versões de ferramenta, CVE, advisories, APIs) têm fonte e data de consulta.
- A decisão aparece antes do detalhe.
