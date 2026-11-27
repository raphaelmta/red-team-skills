# Modelos de artefatos da análise

Serve aos passos 7 e 8 do `SKILL.md` e à criação do diretório de trabalho. As regras da hipótese, a
checagem mecânica e o limite de iterações ficam no `SKILL.md`.

## Diretório de trabalho

```
crash-AAAAMMDD_HHMMSS/
├── bug-report.md          # registro do crash e origem
├── repo/                  # clone, quando há
├── attachments/           # entradas do crash
├── rr-trace/              # gravação
├── traces/                # trace_<tid>.log
├── gcov/                  # *.gcov
├── root-cause-hypothesis-001.md
├── root-cause-hypothesis-001-rebuttal.md
└── root-cause-hypothesis-002-confirmed.md
```

## Hipótese

Arquivo `root-cause-hypothesis-NNN.md`; o contador cresce a cada hipótese nova.

````
# Hipótese NNN
Caminho: com fonte | sem fonte        Gravação: rr | sem gravação (gdb em reexecução)
## Resumo
O que está errado e por quê.
## Cadeia causal
### Passo N: <descrição>
**Local:** `arquivo.c:linha`   (sem fonte: módulo+offset)
**Código:**
```
<trecho de fonte ou de assembly>
```
**Comandos:** <replay ou execução + comandos do gdb>
**Saída real (rr):**
```
<saída colada, com os valores 0x...>
```
## Intenção do código
O que ele tentava fazer.
## Premissa violada
Que suposição quebra com esta entrada.
## Verificação cruzada
Função no trace / linha na cobertura / endereço calculado × endereço do sanitizer, por passo.
````

Código e saída vão sempre em bloco cercado: a checagem mecânica olha só a prosa.

## Macro com várias desreferências na mesma linha

Reconstrua com as macros expandidas para que cada desreferência tenha a própria linha no depurador
(ajuste às flags do build real):

```bash
gcc -E -P <flags do build> arquivo.c -o arquivo.i.c
clang-format -i arquivo.i.c
gcc -g -O1 -fsanitize=address -c arquivo.i.c
```

## Rebuttal

Arquivo `root-cause-hypothesis-NNN-rebuttal.md`:

```
# Rejeição da Hipótese NNN
## Resultado da checagem mecânica
- Blocos "Saída real": achou X, exige >= 3 [FALHA/OK]
- Endereços distintos: achou X, exige >= 5 em bug de memória [FALHA/OK/não se aplica]
- Frases de alerta na prosa: achou X [FALHA se > 0]
- Passos completos: N verificados [FALHA se algum incompleto]
## Deficiências específicas
### Problema 1: <categoria>
**Problema:** o que falta   **Local:** onde deveria estar   **Exemplo:** o que deveria haver
## Correções exigidas
1. ...
## Veredito
Hipótese REJEITADA; revisar para incluir os dados de verificação que faltam.
```
