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


def make_skill(tmp: Path, skill_text: str = SKILL_TEXT, resource_text: str = RESOURCE_TEXT) -> Path:
    skill_dir = tmp / "skills" / "operations" / "alvo"
    skill_dir.mkdir(parents=True)
    (skill_dir / "SKILL.md").write_text(skill_text)
    (skill_dir / "recurso.md").write_text(resource_text)
    return skill_dir


def seed(skill_text: str = SKILL_TEXT, resource_text: str = RESOURCE_TEXT) -> dict:
    skill_dir = make_skill(Path(tempfile.mkdtemp()), skill_text, resource_text)
    return gen_card.seed_card(skill_dir, ROUTING, MANIFEST_ENTRY)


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
        self.assertEqual(len(self.card["recipes"]), 1)
        self.assertIn("nmap-de-teste --delay=1 alvo-de-teste", self.card["recipes"][0]["cmd"])

    def test_seed_marks_unextractable_as_todo(self):
        todos = [g for g in self.card["gates"] if isinstance(g, str)]
        self.assertTrue(any(g.startswith("TODO") for g in todos),
                        f"nenhum gate não-extraível marcado como TODO: {self.card['gates']}")

    def test_seed_marks_ambiguous_next_row_as_todo(self):
        nexts = self.card["next"]
        self.assertEqual(len(nexts), 2)
        self.assertEqual(nexts[0], {"when": "Shell obtido", "skill": "post-exploitation"})
        self.assertIsInstance(nexts[1], str)
        self.assertTrue(nexts[1].startswith("TODO"))
        self.assertIn("privesc-linux", nexts[1])
        self.assertIn("privesc-windows", nexts[1])

    def test_seed_emits_one_gate_per_contract_field(self):
        text = SKILL_TEXT.replace(
            '| Conta de teste designada | Peça a conta; nunca sessão real |',
            '| Contrato com "Limite de taxa", "Técnicas permitidas" e "Dados e credenciais" | Pare |')
        fields = [g["contract_field"] for g in seed(text)["gates"] if isinstance(g, dict)]
        self.assertEqual(fields, ["Limite de taxa", "Limite de taxa", "Técnicas permitidas",
                                  "Dados e credenciais"])

    def test_seed_marks_tableless_sections_as_todo(self):
        text = ("---\nname: alvo\n---\n\n# Alvo\n\n## Entrada exigida\n\nSó prosa.\n\n"
                "## Próxima skill\n\n- `post-exploitation` depois do acesso.\n")
        card = seed(text)
        for key in ("gates", "next"):
            self.assertEqual(len(card[key]), 1, card[key])
            self.assertIsInstance(card[key][0], str)
            self.assertTrue(card[key][0].startswith("TODO"))

    def test_seed_marks_absent_sections_as_todo(self):
        card = seed("---\nname: alvo\n---\n\n# Alvo\n\n## Fluxo\n\nTexto.\n")
        self.assertTrue(card["gates"][0].startswith("TODO"))
        self.assertTrue(card["next"][0].startswith("TODO"))

    def test_seed_extracts_recipe_from_windows_fences(self):
        for lang in ("cmd", "powershell", "sh", "shell", "console"):
            with self.subTest(lang=lang):
                recipes = seed(resource_text=f"# R\n\n```{lang}\nwhoami /priv\n```\n")["recipes"]
                self.assertEqual(len(recipes), 1)
                self.assertEqual(recipes[0]["cmd"], "whoami /priv")

    def test_seed_ignores_non_command_fences(self):
        recipes = seed(resource_text="# R\n\n```json\n{}\n```\n\n```\ntexto\n```\n")["recipes"]
        self.assertEqual(recipes, [])


if __name__ == "__main__":
    unittest.main()
