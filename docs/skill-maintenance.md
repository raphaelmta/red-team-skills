# Manutenção do framework de skills

## Onde cada coisa mora

| Caminho | O que é | Quem edita |
|---|---|---|
| `skills/<grupo>/<slug>/SKILL.md` | Fonte única da skill. Recursos lidos sob demanda ficam na mesma pasta. | Você, Claude Code ou Codex |
| `skills/manifest.json` | Grupo, precedência, limite de linhas, contrato, revisão e hash de cada skill; lista `install_dirs` | À mão para metadados; `stamp` grava hash e revisão |
| `skills/README.md` | Índice por grupo | Gerado por `index`; não edite |
| `skills/evals/routing-cases.json` | Casos de roteamento (positivo e quase colisão por skill) | À mão |
| `.claude/skills/<slug>`, `.agents/skills/<slug>` | Symlinks para a pasta fonte. Claude Code lê o primeiro, Codex o segundo | Gerado por `sync`; não edite |

Claude Code e Codex leem **os mesmos arquivos**. Não há cópia para sincronizar nem para um sobrescrever o do outro: uma edição feita por qualquer um dos dois, por qualquer caminho, cai na fonte e vale para ambos na hora. O que impede edição silenciosa é o hash do manifesto: skill alterada sem `stamp` reprova no `validate`.

Não use o `/import` do Codex para trazer skills do `.claude/` neste projeto: ele cria cópias em `.agents/skills` e troca `.claude` por `.Codex` no texto, que foi a origem da divergência de 2026-11-26. `sync` recusa substituir uma cópia sem `--replace-copies`, justamente para você ver quando isso acontecer.

## Instalação global (opcional)

Os links do projeto bastam para trabalhar dentro dele. Para ter as skills em qualquer diretório da máquina:

```bash
python3 tools/skill_framework.py sync --global    # cria os links
python3 tools/skill_framework.py check --global   # confere
```

Isso liga cada skill em `~/.claude/skills/<slug>` (Claude Code) e `~/.agents/skills/<slug>` (Codex, escopo de usuário na documentação consultada em 2026-11-27), com caminho absoluto para a fonte. Continua não havendo cópia: mover o repositório exige rodar `sync --global` de novo.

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

## Comandos

Tudo roda da raiz do projeto, com Python 3 e as dependências de `tools/requirements.txt`.

| Comando | Faz |
|---|---|
| `bash tools/verify.sh` | Validação, testes e conferência dos links. Rode antes de dar qualquer mudança por pronta |
| `python3 tools/skill_framework.py validate` | Regras do catálogo (lista abaixo) |
| `... stamp <slug>...` | Grava o hash atual e a data de hoje como `revision`. Sem nome, carimba todas as alteradas |
| `... index` | Regenera `skills/README.md` |
| `... sync` / `... check` | Cria ou confere os symlinks em todos os `install_dirs` (ou nas pastas de usuário, com `--global`); `sync` também remove link órfão que aponte para `skills/` |
| `... stale --days 90` | Lista skills sem revisão há mais de N dias |
| `... validate --target` | Mostra o que falta para todas cumprirem contrato v1 e 500 linhas |
| `python3 tools/routing_eval.py --runner claude\|codex [--reps 3] [--only caso]` | Pergunta a cada CLI qual skill usaria em cada caso e grava o resultado em `routing-results/` |

O que o `validate` reprova: skill fora de `skills/<grupo>/<slug>/SKILL.md`; frontmatter inválido ou `name` diferente do slug; descrição com slug partido por quebra de linha (`crash- analysis`); precedência genérica ou repetida; skill ausente de `docs/skill-routing.md`; skill sem caso positivo ou sem caso de quase colisão; referência a outra skill por nome de arquivo em vez de slug; link local quebrado (inclusive dentro de recursos); arquivo acima de `max_lines`; contrato v1 sem as seções obrigatórias ou sem estado de verificação quando há comandos; conteúdo alterado sem `stamp`; índice desatualizado.

## Ciclo de mudança

1. Edite a fonte. Skill nova: crie `skills/<grupo>/<slug>/SKILL.md`, a entrada no manifesto (slug, grupo, precedência própria, `max_lines: 500`, `contract: "v1"`), a linha em `docs/skill-routing.md` e ao menos um caso positivo e um de quase colisão.
2. Mudou regra do validador ou do sync: escreva antes o teste que falha em `tests/`, depois implemente.
3. `stamp <slug>`, `index` se mudou `name`, `description` ou grupo, e `sync` se a skill é nova, foi renomeada ou removida.
4. Mudou `description`, precedência ou fronteira entre skills: rode `routing_eval.py` nos dois runners e compare com a última rodada em `routing-results/`. Caso que passa a falhar é regressão; corrija a descrição ou o caso, uma coisa por vez, e rode de novo com `--only`. Os casos são dados de avaliação, não autorização para executar técnicas.
5. Skill com comandos dependentes de ferramenta: confira `--help` na versão instalada ou a documentação oficial e registre na skill o que foi **executado**, só **conferido** ou segue **não verificado**. As três categorias não são equivalentes.
6. `bash tools/verify.sh` e commit.
7. Falha observada em laboratório: registre hipótese, comando, saída, efeito e rollback no formato de `docs/engagement-contract.md`; ajuste a skill só quando a evidência mostrar uma regra generalizável.

## Contrato v1

Toda skill tem as seções `Quando usar e quando não usar`, `Entrada exigida` (tabela "Entrada | Se faltar"), `Critério de saída` (condições observáveis), `Próxima skill` (slugs entre crases) e `Referências`. Skill com comandos declara o estado de verificação.

`SKILL.md` tem no máximo 500 linhas. O que passar disso vai para arquivos de recurso na pasta da skill, ligados por uma seção `Recursos` que diz em que situação abrir cada um. Gates, proibições, limites de escopo e critérios de veredito nunca ficam só em recurso.

## Quando revisar

A cada trimestre (`stale --days 90`) e também após falha observada de roteamento, comando incompatível com a versão instalada, mudança de ferramenta ou novo tipo de engajamento. Registre data, motivo, skill afetada e evidência em nota local, fora do repositório.

## Critérios de revisão

- A descrição escolhe a skill certa pelo trabalho pedido, inclusive nas fronteiras com skills vizinhas.
- Um sinal de scanner não recebe veredito de exploração sem prova.
- A técnica respeita escopo, limite de taxa, tratamento de dados e rollback do engajamento.
- Afirmações que envelhecem (versões de ferramenta, CVE, advisories, APIs) têm fonte e data de consulta.
- A decisão aparece antes do detalhe.
