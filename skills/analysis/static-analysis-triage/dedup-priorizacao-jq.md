# Deduplicar e priorizar SARIF com jq

Filtros `jq` de normalização, filtro de escopo, dedup e ordenação. As regras de dedup, os critérios de prioridade e o teto estão no `SKILL.md`; os filtros só aproximam as regras, e os casos limítrofes se resolvem à mão.

Estado (2026-11-26): `jq` 1.8.2 presente em Kali Rolling e `-s` `conferido` contra `--help`; os filtros em si ficam `não verificado` (não executados).

## Normalizar e filtrar escopo

```bash
jq -s '[.[].runs[] | .tool.driver as $d | $d.name as $t | (.results // [])[] | {
    tool: $t,
    rule: .ruleId,
    level: (.level
            // (if .ruleIndex != null then $d.rules[.ruleIndex].defaultConfiguration.level else null end)
            // "warning"),
    file: .locations[0].physicalLocation.artifactLocation.uri,
    line: .locations[0].physicalLocation.region.startLine,
    msg: .message.text,
    flows: (.codeFlows | length),
    suppressed: ((.suppressions // []) | length)
  }]' out/*.sarif > out/findings.json
```

O `(.results // [])` evita abortar em run sem resultados; o nível vem do resultado e, se faltar, da
regra via `ruleIndex` em `runs[].tool.driver.rules[]` (o CodeQL usa `defaultConfiguration.level`).

Para tirar testes, vendor e fixtures da lista derivada (conte quantos saíram com `jq length` antes e depois):

```bash
jq '[.[] | select(.file | test("(^|/)(test|tests|vendor|node_modules|fixtures)/") | not)]' \
  out/findings.json > out/findings-scope.json
```

## Deduplicar

Duplicatas exatas (mesmo local, regra e mensagem), mantendo a de mais `codeFlows`:

```bash
jq 'group_by([.file, .line, .rule, .msg])
    | map({n: length, tools: (map(.tool) | unique), keep: (sort_by(.flows) | reverse | .[0])})' \
  out/findings-scope.json > out/findings-dedup.json
```

## Priorizar

Agrupa por local para contar ferramentas e ordena por nível, corroboração e `codeFlows`. Achados com `suppressed > 0` continuam na lista:

```bash
jq 'group_by([.keep.file, .keep.line])
    | map({file: .[0].keep.file, line: .[0].keep.line,
           ntools: (map(.tools[]) | unique | length), tools: (map(.tools[]) | unique),
           level: (map(.keep.level) | min_by({"error":0,"warning":1,"note":2}[.] // 3)),
           flows: (map(.keep.flows) | max), rules: map(.keep.rule)})
    | sort_by(({"error":0,"warning":1,"note":2}[.level] // 3), -.ntools, -.flows)' \
  out/findings-dedup.json > out/findings-ranked.json
```
