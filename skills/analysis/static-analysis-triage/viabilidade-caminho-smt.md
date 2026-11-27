# Viabilidade de caminho com Z3: exemplo e larguras

Serve ao passo 6.4 do [SKILL.md](SKILL.md): exemplo de consulta ao solver e escolha de largura de bits. O que concluir de `unsat`, `sat` e sem decisão fica no `SKILL.md`. Seções numeradas citadas abaixo são as do [SKILL.md](SKILL.md).

Estado (2026-11-26): nomes importados existem no z3py 5.4.1 (Kali Rolling); o exemplo fica `não verificado` por execução.

```python
from z3 import BitVec, Solver, UGT, ULE
size, off, buf = BitVec('size', 32), BitVec('off', 32), BitVec('buf', 32)
s = Solver(); s.add(UGT(size, 0), ULE(off + size, buf))   # aritmética modular de 32 bits
print(s.check(), s.model())
```

Largura: 32 bits sem sinal para CWE-190 (modela wraparound em C), 64 bits nos demais; ajuste ao tipo
real. Melhor cobertura: CWE-190, CWE-120/122 (tamanho de buffer), CWE-193 (off-by-one), CWE-476
(null deref). Achados baseados em string (ex.: CWE-89) não cabem em SMT: analise à mão.
