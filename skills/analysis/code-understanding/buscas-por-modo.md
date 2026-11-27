# Ferramentas e buscas de partida por modo

Buscas de partida para os modos MAP, TRACE e HUNT do `SKILL.md`. Ajuste cada regex ao framework do alvo; todo resultado é candidato até a leitura do código.

## Estado de verificação por ferramenta (2026-11-26)

- `conferido` (opções batem com `--help`, sem execução contra alvo), em Kali Rolling: `rg` 15.2.0 (opções e tipos `-t`), `git` 2.53.0, `semgrep` 1.186.0 (`scan -l/-e/--config/--json/--dataflow-traces`).
- `não instalado` no sistema de conferência: `ctags`, `spatch`, `joern`, `strace`.
- `não verificado`: os anteriores e o que cada regex e regra casa (nada foi executado sobre código); só o que o texto marca "nota de teste" tem execução registrada.

Em outro sistema ou versão, confira `--help` antes de usar.

## Ferramentas e instalação

| Ferramenta | Uso principal |
|---|---|
| `rg` (ripgrep) | Busca textual e estrutural rápida: entry points, sinks, chamadores, variantes. |
| `ctags` (Universal Ctags) | Inventário de símbolos: funções, tipos, linhas inicial e final, assinatura. |
| LSP / IDE (clangd, pyright, gopls, rust-analyzer, tsserver) | "Go to definition", "find references", call hierarchy: seguir chamadas sem adivinhar. |
| Semgrep CLI | Caça estrutural de variantes (`pattern`, `pattern-inside`, metavariáveis) e modo taint para fluxo fonte → sink. |
| Coccinelle (`spatch`) | Caça estrutural em C/C++ (opcional). |
| Joern | CPG para confirmar ou refutar taint em C/C++/Java/Scala (opcional). |
| `git` | `git ls-files`, `git log -S`, `git blame`: o que existe, o que mudou, quem tocou. |

Instalação típica: `rg` e `ctags` vêm nos repositórios das distribuições (`ripgrep`, `universal-ctags`); Semgrep
via `pipx install semgrep`.

Comandos de base:

```bash
git ls-files | head                                            # o que existe (respeita .gitignore)
rg --files -t py -t js | wc -l                                 # arquivos por tipo (rg --type-list lista os tipos)
ctags -R --output-format=json --fields=+neKSs -f - src/ > symbols.jsonl   # símbolos com linha, fim e assinatura
```

No JSON do `ctags` cada linha traz `name`, `path`, `line`, `end`, `kind` e `signature`. Em linguagens com
decoradores/anotações, leia a linha acima da função: costuma ter a rota ou o gate de autenticação.

## MAP: entry points

```bash
rg -n -t py '@(app|router|bp)\.(route|get|post|put|delete)|@.*Mapping\('  src/
rg -n -t js -t ts '\.(get|post|put|delete|use)\(\s*[\x27"`]/' src/
rg -n -t go 'http\.HandleFunc|\.(GET|POST|PUT|DELETE)\(' .
rg -n -t java '@(Get|Post|Put|Delete|Request)Mapping|@(WebServlet|Path)\b' .
rg -n 'argparse|getopt|argv|os\.Args|clap::|recv\(|accept\(|fread\(|fgets\(|Listen\(' src/
```

## MAP: trust boundaries

```bash
rg -n -i 'authenticate|login_required|@(auth|permission|requires)|isAuthenticated|authorize|check_perm' src/
rg -n 'setuid|seteuid|setgid|drop_priv|capset|sudo ' src/
```

## MAP: sinks

```bash
rg -n -t py 'cursor\.execute|\.raw\(|text\(|subprocess\.|os\.(system|popen)|pickle\.loads?|yaml\.load\(|eval\(|exec\(' src/
rg -n -t c -t cpp 'strcpy|strcat|sprintf|gets\(|memcpy|system\(|popen\(|execv' src/
rg -n -t java 'Runtime\.getRuntime\(\)\.exec|ProcessBuilder|\.lookup\(|DocumentBuilderFactory|SAXParserFactory|ObjectInputStream|createStatement\(' .
rg -n -t js -t ts 'child_process|\beval\(|new Function|innerHTML|dangerouslySetInnerHTML' src/
```

## TRACE: seguir a cadeia de chamadas

```bash
rg -n -w -uu 'run_query' src/                    # chamadores e definição (palavra inteira)
ctags -R -x src/ | rg -w run_query               # onde está definido
```

No editor/LSP use "go to definition" e "call hierarchy" (incoming/outgoing). Para dispatch dinâmico
(ponteiro de função, vtable, reflexão, callbacks registrados) o `rg` não enxerga a chamada: procure o ponto
de registro (`rg -n 'register|handlers\[|callbacks'`) ou use o Joern.

## TRACE: chamadores irmãos

```bash
rg -n -w -uu 'run_query' src/    # todos os chamadores do sink
rg -n -w -uu 'enforce_acl' src/  # onde o enforcer é aplicado
```

## HUNT: busca estrutural

```bash
rg -n -t py 'cursor\.execute\(\s*(f[\x27"]|[^,)]*(%|\+))' src/      # sink + formas de montar string
rg -n -t py -U 'execute\(\s*\n?\s*f[\x27"]' src/                  # f-string em várias linhas (-U = multilinha)
rg -n -l -uu -t py 'cursor\.execute' src/                          # só os arquivos
semgrep scan -l python -e '$C.execute(...)' --json src/ > hunt.json  # estrutural: `...` casa zero ou mais itens; $C é metavariável
```

Para padrões com contexto, escreva regra YAML (`--config regra.yml`) com `pattern`, `pattern-not` (exclui o
caso seguro) e `pattern-inside` (restringe onde vale). O Semgrep entende sintaxe, então ignora diferença de formatação.

Para C e C++, o Coccinelle casa a árvore sintática (`spatch --sp-file regra.cocci --dir src/`; `não verificado`, confira `spatch --help`).

## MAP: sonda de execução

Só nas condições do `SKILL.md` (execução permitida no contrato, sandbox sem rede ou VM descartável). Observa arquivos abertos e tentativas de conexão do processo:

```bash
strace -f -o probe.txt -e trace=file,network ./binario [args]     # não verificado
```

Uma entrada cujo arquivo o binário de fato lê fica com "evidência: execução" no mapa.
