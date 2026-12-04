# Despacho e ondas: comandos e modelos de mensagem

Serve aos passos 2 a 12 do `SKILL.md`. Os gates e os vereditos ficam lá; aqui estão os comandos e o texto de cada despacho.

## Caminhos

- `<catalogo>`: raiz do catálogo de skills, a pasta que contém `skills/`, `tools/` e `agents/`. A partir desta skill, é três níveis acima da pasta dela, depois de resolver o link: `realpath <pasta desta skill>/../../..`.
- Os comandos rodam da raiz do projeto em uso, onde fica `engagements/<id>/`.
- Onda: `w01`, `w02`, … Fragmentos em `engagements/<id>/waves/<onda>/<agente>.md`; com vários executores, `skill-executor-1.md`, `skill-executor-2.md`, …

## Passo 2: ler o bloco estruturado

`contract_scope.py` é biblioteca, sem linha de comando própria:

```bash
python3 -c 'import sys; sys.path.insert(0, sys.argv[1] + "/tools"); from contract_scope import load_scope; print(load_scope(sys.argv[2]))' <catalogo> engagements/<id>/contract.md
```

- Imprime `Scope(assets=..., exclusions=..., requests_per_second=..., max_parallel_agents=..., auth_per_account=...)`: modo paralelo.
- Imprime `None`: o contrato não tem o bloco.
- Termina com `ValueError: bloco estruturado: ...`: bloco inválido; a mensagem diz o campo.

## Passo 3: vocabulário de sinais

```bash
python3 <catalogo>/tools/routing_map.py signals > engagements/<id>/waves/<onda>/vocabulario.tsv
```

Uma linha por sinal: `sinal<TAB>o que observar`.

## Passo 4: plano

A visão de despacho de cada skill roteada, para a mensagem do executor do passo 7:

```bash
python3 <catalogo>/tools/cards.py plan <sinal1> <sinal2> ... > engagements/<id>/waves/<onda>/cartoes.json
python3 <catalogo>/tools/cards.py view <skill>    # a visão de despacho de uma skill só
```

`cards.py plan` roteia os sinais pelo mapa (por baixo é `routing_map.py plan`) e imprime um JSON com a `dispatch_view` de cada skill roteada, uma vez por skill: `skill`, `tier`, `gates`, `recipes`, `finding`, `exit` e `manual` (o ponteiro para o `SKILL.md`, sem a prosa).

A fase de cada par, os `unmatched` e o pedido parcial por fase seguem em `routing_map.py plan`, que corre por baixo:

```bash
python3 <catalogo>/tools/routing_map.py plan --signals <sinal1>,<sinal2> > engagements/<id>/waves/<onda>/plano.json
python3 <catalogo>/tools/routing_map.py plan --signals <sinais> --phases reconhecimento,exploracao   # pedido parcial por fase
```

Saída JSON com três listas: `plan` (cada item com `signal`, `skill`, `tier`, `model`, `phase`, já ordenado por fase), `unmatched` (sinal sem entrada no mapa) e `skipped_phase` (par fora das fases pedidas). Fases do mapa: `reconhecimento`, `exploracao`, `pos-acesso`, `analise`.

## Passo 5: tamanho da onda e cotas

```bash
python3 -c 'import sys; sys.path.insert(0, sys.argv[1] + "/tools"); from contract_scope import split_budget; print(split_budget(int(sys.argv[2]), int(sys.argv[3])))' <catalogo> <saldo_de_tentativas> <executores>
```

Exemplo com `max_parallel_agents: 3`, `requests_per_second: 20`, 5 itens no plano e saldo de 2 tentativas:

| Grandeza | Conta | Resultado |
|---|---|---|
| Executores na onda | `min(3, 5)` | 3 |
| Taxa por executor | `20 // 3` | 6 pedidos por segundo |
| Tentativas | `split_budget(2, 3)` | `[1, 1]`: o terceiro executor recebe 0 |

Com `requests_per_second: 2` e 3 executores, `2 // 3` dá 0: a onda cai para 2 executores, com 1 pedido por segundo cada.

`split_budget` devolve no máximo `total` cotas; executor além do tamanho da lista fica com 0. Saldo 0 devolve lista vazia.

Para o gate de conflito do passo 6, agrupe os itens por host e marque os que mudam estado no alvo (fase `exploracao` ou `pos-acesso` com escrita, upload, conta criada, serviço alterado).

Faixa de IDs: liste `engagements/<id>/findings/` e dê a cada executor uma centena livre (`F-101` a `F-199`, `F-201` a `F-299`, …).

## Modelos de mensagem de despacho

Cada agente trabalha só com o que a mensagem traz. Preencha todos os campos; campo vazio faz o agente parar.

### `recon-scout`

```text
Agente: recon-scout
Pasta do engajamento: engagements/<id>/
Vocabulário de sinais (sinal<TAB>o que observar):
<conteúdo de waves/<onda>/vocabulario.tsv>
Cota de taxa: <n> pedidos por segundo
Fragmento: engagements/<id>/waves/<onda>/recon-scout.md
Ativos a observar: <lista tirada de scope.assets, sem as exclusões>
```

### `skill-executor`

Um por item da onda, todos na mesma mensagem. O modelo de cada um sai do `tier` da `dispatch_view` da sua skill (o mesmo `tier`→modelo do mapa). A mensagem leva a `dispatch_view` do cartão, nunca a prosa do `SKILL.md`.

```text
Agente: skill-executor (modelo: <modelo do tier do cartão>)
Skill: <skill do cartão>
Visão de despacho (dispatch_view do cartão — tier, gates, recipes, finding, exit, manual):
<JSON de cards.py view <skill>, ou o item correspondente de cards.py plan>
Hipótese ou sinal: <signal do item> em <ativo>, artefato de origem <caminho relativo à pasta do engajamento>
Pasta do engajamento: engagements/<id>/
Cota de taxa: <n> pedidos por segundo
Cota de tentativas de autenticação: <n, pode ser 0>
Faixa de IDs de achado: F-<k>01 a F-<k>99 (use o próximo livre dentro da faixa)
Fragmento: engagements/<id>/waves/<onda>/skill-executor-<k>.md
Conferência mecânica de achados (rode depois de gravar cada achado e corrija até passar):
  python3 <catalogo>/tools/finding_check.py engagements/<id> --finding <F-NNN>
```

O executor age pelas `recipes` e `gates` da `dispatch_view` e só abre o `SKILL.md` completo (acionando a Skill pelo slug) quando o cartão não cobre o caso. No modo sequencial a conferência termina com "escopo não conferido" e saída 2; diga isso na mensagem para o executor não tratar como falha.

### `finding-verifier`

Um por achado aprovado. O que fica fora da mensagem está na regra "Revisor isolado" do `SKILL.md`.

```text
Agente: finding-verifier
Achado: engagements/<id>/findings/<F-NNN>.json
Artefatos: <lista "artifacts" do achado, caminhos relativos à pasta do engajamento>
Contrato: engagements/<id>/contract.md
Seção "O que o revisor exige" da skill <skill do achado>:
<texto da seção copiado do SKILL.md da skill de origem>
```

A seção se extrai do `SKILL.md` da skill de origem, do título `## O que o revisor exige` até o próximo título `##`.

### `coverage-auditor`

```text
Agente: coverage-auditor
Plano: <conteúdo de waves/<onda>/plano.json, ou a união dos planos de todas as voltas>
Fragmentos: engagements/<id>/waves/*/*.md
Achados: engagements/<id>/findings/
```

## Passo 8: conferência mecânica

```bash
python3 <catalogo>/tools/finding_check.py engagements/<id>                    # todos os achados
python3 <catalogo>/tools/finding_check.py engagements/<id> --finding F-101    # um achado
```

| Saída | Significado |
|---|---|
| 0 | Todos os achados conferidos passaram, escopo conferido pelo bloco |
| 1 | Ao menos um `REJEITADO <arquivo>: <erro>`, ou bloco estruturado inválido |
| 2 | Achados passaram, mas o contrato não tem bloco: "escopo não conferido" |

Na volta ao executor, mande as linhas `REJEITADO` daquele achado, sem os outros.

## Passo 10: registro da onda no `log.md`

```text
Onda <onda> | <data e hora, fuso> | executores <n> | taxa por executor <n> | tentativas por executor [<cotas>]
Item | Skill | Agente | Achados (ID: estado do executor → veredito do revisor) | Tentativas usadas | Alterações pendentes
```

E, por achado sem revisor independente: `<F-NNN> | revisão independente: não | motivo`.

## Estado de verificação (2026-11-30)

- **Executado** num engajamento fictício local (pasta temporária, sem alvo de rede): `routing_map.py signals` (lista o vocabulário), `routing_map.py plan --signals` com sinais do mapa e um sinal inexistente (aparece em `unmatched`), `load_scope` e `split_budget` pelos comandos acima, e `finding_check.py` com achado válido (saída 0), achado com artefato ausente (saída 1) e contrato sem bloco (saída 2).
- **Conferido**: os campos de despacho batem com a tabela "Recebe no despacho" de cada arquivo em `agents/`.
- **Não verificado**: despacho real dos quatro agentes numa sessão e o modelo por item aceito pela ferramenta de subagente; isso depende do ambiente da sessão.
