# Técnica de leitura: teach e study

Serve à seção 7 (entender mecanismo desconhecido no meio de um trace) e ao passo 7.1 (estudo semântico de subsistema) do [SKILL.md](SKILL.md). Os gatilhos, os graus de confiança e o teto para alvo binário também estão no `SKILL.md`. Seções numeradas citadas abaixo são as do [SKILL.md](SKILL.md).

## Procedimento de teach (seção 7)

**Procedimento:**

1. **Mecanismo.** Leia o código real (fonte da biblioteca **na versão em uso**, documentação oficial ou a
   implementação do projeto; não descreva só a API): o que faz, o que protege quando usado corretamente, que
   premissas faz sobre as entradas.
2. **Propriedades de segurança.** Previne que classe de ataque, e como? (queries parametrizadas previnem SQL
   injection enviando estrutura e dados separados.) Sob que condições a proteção falha? (o `text()` do SQLAlchemy
   contorna a parametrização se o argumento já contém interpolação.) Como é o uso correto versus o incorreto?
   Mostre os dois com exemplos do código real quando possível.
3. **Volta à análise com veredito.** A explicação termina em conclusão de segurança e você retoma de onde parou:
   "[TEACH completo] `text()` em src/db/query.py:89 NÃO é parametrizado: a string é montada antes. A entrada do
   passo 4 chega como string bruta. Retomando o trace no passo 4."

## Estudo semântico de um subsistema (7.1)

Estrutura (grafo de chamadas, taxonomia de sinks) não acha bugs cuja violação é **semântica**: uma função que
põe páginas de cache em uma lista gravável é estruturalmente correta; o bug é que páginas somente leitura ficam
graváveis. Achar isso exige entender o que "posse" significa. Estudo é entender, não detectar: produz conceitos,
invariantes e contratos, que depois servem para achar violações (`hypothesis-audit`).

Priorize por sinal: (1) campos de refcount e operações pareadas get/put, alloc/free; (2) tipos com muitos
chamadores; (3) funções com comentário de doc (contrato explícito); (4) funções com checagem de flags (semântica
por modo); (5) funções com alloc/free. Para cada item, leia `arquivo:linha` e responda: **o que é** (tipo,
campos, doc); **como é usado** (leia 2 ou 3 chamadores/chamados); **posse** (quem cria, quem destrói, exclusivo
ou compartilhado); **tempo de vida** (pares get/put, o que invalida); **aliasing** (algo cria segunda referência
ao recurso?); **contratos** (o que o chamador deve garantir: docs, locks); **modos** (flags criam caminhos distintos?).

```bash
ctags -R --output-format=json --fields=+neKSs -f - src/ | rg '"kind": "(struct|function|member)"'
rg -n 'refcount|kref|atomic_(inc|dec)|_get\(|_put\(|alloc|free|lock|unlock|READ_ONCE|copy_from_user|goto (err|out|fail)' src/
```

Itere: identificador, tipo ou operação não resolvido (struct citada em contrato mas ausente, wrapper de lock
adivinhado, operação pareada sem o par) vira pendência; estude-os e repita até uma rodada não gerar pendências.
Registre conceitos (com `arquivo:linha`), **invariantes** (o que deve ser sempre verdade + o que acontece quando
violado: a classe de bug) e **contratos** por função (precondição, semântica de entradas e saídas, posse após a chamada).

Graus de confiança: `inferred` (só nome/estrutura; não serve de base para regra mecânica), `traced` (um caminho
lido; candidato), `corroborated` (vários caminhos independentes), `documented` (bate com a documentação oficial),
`tested` (bate com teste; o mais forte). Evidência: conhecimento prévio gera hipótese, o código em disco é a
evidência; todo conceito cita `arquivo:linha`; divergência entre o que você "sabia" e o código é sinal: registre;
documentação é evidência, não conclusão; sem evidência em disco, marque `inferred` e sinalize.

**Alvo binário.** Com pseudo-código decompilado (`reverse-engineering`) a evidência é derivada: **todo
conceito tem teto `traced`**, com o qualificador "evidência decompilada", e nunca vira regra mecânica. Conceitos
úteis: pares alocador/desalocador e posse, contratos de tamanho (qual argumento limita qual buffer), códigos de
erro, disciplina de lock, wrappers de ingresso, discriminantes de switch, nomes propostos para funções sem nome.
