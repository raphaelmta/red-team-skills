import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import card_check  # noqa: E402
import gen_card  # noqa: E402

ROUTING = {
    "schema_version": 1,
    "tiers": {"rapido": "haiku", "padrao": "sonnet", "forte": "opus"},
    "phases": ["reconhecimento", "exploracao", "pos-acesso", "analise"],
    "entries": [
        {"signal": "sinal-um", "observe": "Observa um", "skill": "alvo",
         "tier": "padrao", "phase": "exploracao"},
        {"signal": "sinal-dois", "observe": "Observa dois", "skill": "alvo",
         "tier": "padrao", "phase": "exploracao"},
        {"signal": "sinal-um", "observe": "Observa um de novo", "skill": "alvo",
         "tier": "padrao", "phase": "exploracao"},
        {"signal": "outro", "observe": "De outra skill", "skill": "outra",
         "tier": "rapido", "phase": "reconhecimento"},
    ],
}

MANIFEST_ENTRY = {"name": "alvo", "group": "operations", "routed_by": "signal",
                  "emits_findings": True}

SKILL_TEXT = """---
name: alvo
description: >
  Uma skill de teste.
---

# Alvo

Resumo.

## Quando usar

Texto.

## Entrada exigida

| Entrada | Se faltar |
|---|---|
| `engagements/<id>/contract.md` com "Limite de taxa" | Pare: volte a `engagement-recon` |
| Conta de teste designada | Peça a conta; nunca sessão real |

## Fluxo

Passos.

## Próxima skill

| Resultado | Vai para | Entrega |
|---|---|---|
| Shell obtido | `post-exploitation` | O vetor |
| Precisa elevar | `privesc-linux` / `privesc-windows` | Enumeração |
"""

RESOURCE_TEXT = """# Recurso

Texto introdutório.

```bash
# "Limite de taxa": uma thread
nmap-de-teste --delay=1 alvo-de-teste
```

Mais texto.
"""


def make_skill(tmp: Path) -> Path:
    skill_dir = tmp / "skills" / "operations" / "alvo"
    skill_dir.mkdir(parents=True)
    (skill_dir / "SKILL.md").write_text(SKILL_TEXT)
    (skill_dir / "recurso.md").write_text(RESOURCE_TEXT)
    return skill_dir


class SeedCardTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.skill_dir = make_skill(self.tmp)
        self.card = gen_card.seed_card(self.skill_dir, ROUTING, MANIFEST_ENTRY)

    def test_seed_fills_hash(self):
        expected = card_check.card_sha256_of_skill(self.skill_dir / "SKILL.md")
        self.assertEqual(self.card["sha256_skill"], expected)

    def test_seed_pulls_signals_from_routing(self):
        self.assertEqual(sorted(self.card["signals"]), ["sinal-dois", "sinal-um"])
        self.assertEqual(self.card["tier"], "padrao")
        self.assertEqual(self.card["phase"], "exploracao")

    def test_seed_extracts_recipe_from_resource_fence(self):
        cmds = [r["cmd"] for r in self.card["recipes"]]
        self.assertTrue(any("nmap-de-teste --delay=1 alvo-de-teste" in c for c in cmds),
                        f"comando não encontrado nas receitas: {cmds}")

    def test_seed_marks_unextractable_as_todo(self):
        todos = [g for g in self.card["gates"] if isinstance(g, str)]
        self.assertTrue(any(g.startswith("TODO") for g in todos),
                        f"nenhum gate não-extraível marcado como TODO: {self.card['gates']}")


if __name__ == "__main__":
    unittest.main()
