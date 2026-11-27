# Modelo de entrada do diário

Serve à Etapa 3, Passo 5 do `SKILL.md`: uma entrada por função, com hipótese, ferramenta, resultado e veredito.

**Passo 5. Registrar o veredito** no diário, **uma vez por função** (seção 5 para os status).
O corpo registra: (1) hipóteses formadas, (2) ferramentas rodadas (nome + regra/consulta), (3) o que cada
uma devolveu, (4) veredito e por quê. Prosa em markdown, sem JSON. Modelo de entrada:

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
Corpo: Semgrep casou, mas os chamadores protegem com header_count. Não explorável pelos call sites atuais.
```
Para `clean`, liste cada hipótese testada, a ferramenta e por que foi refutada (ex.: "regra sql-concat sem
match, username parametrizado na linha 34").
