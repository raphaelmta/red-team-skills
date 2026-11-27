# Ferramentas e buscas de partida por modo

Serve à seção 3 e aos passos 4.1, 4.2, 4.3 (MAP) e 6.2 (HUNT) do [SKILL.md](SKILL.md). Todo resultado de busca é só candidato até você ler o código (gate U1). Seções numeradas citadas abaixo são as do [SKILL.md](SKILL.md).

Estado (2026-11-26): opções de `rg` 15.2.0 (e os tipos `-t` usados), `git` e `semgrep scan -l/-e/--json` 1.186.0 `conferido` contra `--help` em Kali Rolling; `ctags` `não verificado` (`não instalado` lá); o que cada regex casa não foi executado. Em outra versão, confira `--help`.

## Ferramentas e instalação (seção 3)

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

## MAP-1: entry points (4.1)

handlers de IPC. Buscas de partida (ajuste ao framework; o resultado é só candidato até você ler o código):

```bash
rg -n -t py '@(app|router|bp)\.(route|get|post|put|delete)|@.*Mapping\('  src/
rg -n -t js -t ts '\.(get|post|put|delete|use)\(\s*[\x27"`]/' src/
rg -n -t go 'http\.HandleFunc|\.(GET|POST|PUT|DELETE)\(' .
rg -n -t java '@(Get|Post|Put|Delete|Request)Mapping|@(WebServlet|Path)\b' .
rg -n 'argparse|getopt|argv|os\.Args|clap::|recv\(|accept\(|fread\(|fgets\(|Listen\(' src/
```

## MAP-2: trust boundaries (4.2)

```bash
rg -n -i 'authenticate|login_required|@(auth|permission|requires)|isAuthenticated|authorize|check_perm' src/
rg -n 'setuid|seteuid|setgid|drop_priv|capset|sudo ' src/
```

## MAP-3: sinks (4.3)

```bash
rg -n -t py 'cursor\.execute|\.raw\(|text\(|subprocess\.|os\.(system|popen)|pickle\.loads?|yaml\.load\(|eval\(|exec\(' src/
rg -n -t c -t cpp 'strcpy|strcat|sprintf|gets\(|memcpy|system\(|popen\(|execv' src/
rg -n -t java 'Runtime\.getRuntime\(\)\.exec|ProcessBuilder|\.lookup\(|DocumentBuilderFactory|SAXParserFactory|ObjectInputStream|createStatement\(' .
rg -n -t js -t ts 'child_process|\beval\(|new Function|innerHTML|dangerouslySetInnerHTML' src/
```

## TRACE-2: seguir a cadeia de chamadas (5.2)

Ferramentas para seguir sem adivinhar:

```bash
rg -n -w -uu 'run_query' src/                    # chamadores e definição (palavra inteira)
ctags -R -x src/ | rg -w run_query               # onde está definido
```

No editor/LSP use "go to definition" e "call hierarchy" (incoming/outgoing). Para dispatch dinâmico
(ponteiro de função, vtable, reflexão, callbacks registrados) o `rg` não enxerga a chamada: procure o ponto
de registro (`rg -n 'register|handlers\[|callbacks'`) ou use Joern (5.5).

## TRACE-WIDEN: chamadores irmãos (5.7)

Procedimento manual:

```bash
rg -n -w -uu 'run_query' src/    # todos os chamadores do sink
rg -n -w -uu 'enforce_acl' src/  # onde o enforcer é aplicado
```

## HUNT-2: busca estrutural (6.2)

Comece largo (o sink), depois filtre por taint.

```bash
rg -n -t py 'cursor\.execute\(\s*(f[\x27"]|[^,)]*(%|\+))' src/      # sink + formas de montar string
rg -n -t py -U 'execute\(\s*\n?\s*f[\x27"]' src/                  # f-string em várias linhas (-U = multilinha)
rg -n -l -uu -t py 'cursor\.execute' src/                          # só os arquivos
semgrep scan -l python -e '$C.execute(...)' --json src/ > hunt.json  # estrutural: `...` casa zero ou mais itens; $C é metavariável
```

Para padrões com contexto, escreva regra YAML (`--config regra.yml`) com `pattern`, `pattern-not` (exclui o
caso seguro) e `pattern-inside` (restringe onde vale). O Semgrep entende sintaxe, então ignora diferença de formatação.
