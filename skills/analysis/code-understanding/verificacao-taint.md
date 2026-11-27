# Verificação mecânica de taint com Semgrep e Joern

Regra e comandos para conferir um fluxo do TRACE. Como tratar o resultado (confirma, refuta, ausência de fluxo) está no `SKILL.md`.

Estado (2026-11-26): chaves da regra conferidas na documentação do Semgrep; `--config`, `--json` e `--dataflow-traces` `conferido` contra o `--help` do `semgrep` 1.186.0 em Kali Rolling, sem execução; Joern `não verificado` (`não instalado` lá).

Com Semgrep em modo taint:

```yaml
rules:
- id: fonte-ao-sink
  mode: taint
  pattern-sources: [{pattern: "request.json[...]"}]
  pattern-sanitizers: [{pattern: "sanitize(...)"}]
  pattern-sinks: [{pattern: "cursor.execute(...)"}]
  message: dado do request chega a cursor.execute sem sanitização
  languages: [python]
  severity: ERROR
```

```bash
semgrep scan --config taint.yml --json src/ > taint.json
semgrep scan --config taint.yml --dataflow-traces src/    # como o valor chega (saída em texto)
```

Com Joern (C/C++/Java): `importCode(inputPath="./alvo", projectName="alvo")` no shell `joern`; a
consulta `sink.reachableByFlows(source)` é o idioma típico, confira a sintaxe na versão instalada.
