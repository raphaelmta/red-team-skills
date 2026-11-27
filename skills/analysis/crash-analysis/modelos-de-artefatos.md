# Modelos de artefatos da análise

Serve às seções 3 (diretório de trabalho), 4.7 (formato da hipótese) e 4.8 (rebuttal) do `SKILL.md`.
A autochecagem, a checagem mecânica e o limite de iterações continuam no `SKILL.md`.

## Diretório de trabalho (seção 3)

Estrutura sugerida do diretório de trabalho:
```
crash-AAAAMMDD_HHMMSS/
├── bug-report.md          # fatos do relatório (4.1)
├── repo/                  # clone
├── attachments/           # entradas do crash
├── rr-trace/              # gravação
├── traces/                # trace_<tid>.log
├── gcov/                  # *.gcov
├── root-cause-hypothesis-001.md
├── root-cause-hypothesis-001-rebuttal.md
└── root-cause-hypothesis-002-confirmed.md
```

## Formato da hipótese (seção 4.7)

**Formato da hipótese** (`root-cause-hypothesis-001.md`; contador cresce a cada hipótese nova):
1. Resumo: o que está errado e por quê.
2. Cadeia causal, um bloco por passo:
```
### Passo N: <descrição>
**Local:** `arquivo.c:linha`
**Código:** <trecho>
**Verificação RR:** <comando de replay + comandos do gdb: break, commands, printf, end>
**Saída RR real:** <saída colada, com valores de ponteiro 0x...>
```
3. Intenção do código: o que ele tentava fazer.
4. Premissa violada: que suposição quebra no exemplo do crash.

## Rebuttal (seção 4.8)

**Rebuttal** (`root-cause-hypothesis-001-rebuttal.md`) quando achar erro, inconsistência ou afirmação sem
suporte:
```
# Rejeição da Hipótese 001
## Resultado da checagem mecânica
- Seções de saída RR: achou X, exige >= 3 [FALHA/OK]
- Endereços de memória: achou X, exige >= 5 [FALHA/OK]
- Frases de alerta: achou X [FALHA se > 0]
- Passos completos: N verificados [FALHA se algum incompleto]
## Deficiências específicas
### Problema 1: <categoria>
**Problema:** o que falta   **Local:** onde deveria estar   **Exemplo:** o que deveria haver
## Correções exigidas
1. ...
## Veredito
Hipótese REJEITADA; revisar para incluir os dados de verificação que faltam.
```
