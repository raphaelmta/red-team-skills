# Modelo de entrada do diário

Exemplos de entrada, uma por função. O que cada entrada precisa trazer está no `SKILL.md`.

```
## src/db.c : run_query
Status: finding
Hipótese: se username contém aspa simples, o snprintf da linha 43 produz SQL injection.
Ferramenta: semgrep, regra sql-format-string (arquivo rules/sql-format-string.yaml).
Resultado: match em src/db.c:43 (saída anexa em evidencias/run_query-semgrep.txt). CWE-89.
Alcançável: sim, chamada por handler_query (src/http.c:210), entry point HTTP.
```

```
## src/net.c : get_header
Status: suspicious
Hipótese: se o índice excede header_count, leitura OOB na linha 83.
Ferramenta: semgrep, regra unchecked-index (arquivo rules/unchecked-index.yaml).
Resultado: match em src/net.c:83 (evidencias/get_header-semgrep.json). Dois dos três chamadores limitam o índice por header_count; o de src/net.c:140 ainda não foi conferido.
Próxima verificação: Z3 sobre o guard do terceiro chamador.
```

```
## src/api/users.py : update_user
Status: clean
Hipótese 1: se `role` vem do corpo do pedido, usuário comum grava role=admin.
Ferramenta: semgrep, regra mass-assignment-role (fixtures em rules/mass-assignment-role.py: positiva casa, negativa não).
Resultado: sem match; arquivo parseado; o serializer da linha 34 lista os campos aceitos e não inclui role. Refutada.
```
