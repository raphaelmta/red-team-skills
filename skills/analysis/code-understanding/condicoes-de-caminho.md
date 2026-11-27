# Condições de caminho como predicados para SMT

Serve ao passo 5.4 (TRACE-3b) do [SKILL.md](SKILL.md) e à anotação de sinks de memória em 4.3. Seções numeradas citadas abaixo são as do [SKILL.md](SKILL.md).

À parte dos ramos alternativos, registre a **conjunção de guardas no caminho perigoso**: toda condição que precisa
valer para chegar ao sink pelo caminho traçado, como predicados simples sobre variáveis nomeadas (para passar a um
solver SMT/Z3 depois): `size > 0`, `offset + length <= buffer_size`, `count * 16 < max_alloc`, `ptr != NULL`,
`(flags & 0x80000000) == 0`. Guarda **contornada** no caminho perigoso: escreva o predicado invertido
(`ptr == NULL`, melhor que `!ptr != NULL`). Anote o passo do trace em que cada condição vale.

Regras:
- **Preserve o agrupamento do código-fonte**: `flags & MASK == VAL` tem semântica C diferente de
  `(flags & MASK) == VAL`; mantenha o texto original que não souber codificar, sem inventar parênteses.
- **Evite** chamadas (`strlen(input)`), casts, acesso a struct/array (`obj.field`, `arr[0]`) e deref (`*p`): não
  codificam em bitvector. Simplifique ou omita; "faltando" é muito melhor que "errado".
- Escolha o **perfil de tipo** dominante (sinal importa): `int32` para `int` (inclui overflow com sinal), `uint32`
  para `unsigned int`, `uint64` para `size_t`/`uint64_t`/ponteiros (padrão), `int64` para `long`/`ssize_t`; também
  `uint8`, `int8`, `uint16`, `int16`. Tipo incerto ou sinais misturados: **omita**; perfil ausente é seguro, errado desperdiça o palpite.
- Achados de string/formato: omita condições de caminho.
