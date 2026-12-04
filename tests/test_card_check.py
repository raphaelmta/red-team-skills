import copy
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import card_check  # noqa: E402

ROUTING = {
    "schema_version": 1,
    "tiers": {"rapido": "haiku", "padrao": "sonnet", "forte": "opus"},
    "phases": ["reconhecimento", "exploracao", "pos-acesso", "analise"],
    "entries": [
        {"signal": "jwt-na-resposta", "observe": "Token com três segmentos", "skill": "jwt-pentest",
         "tier": "padrao", "phase": "exploracao"},
        {"signal": "parametro-de-id", "observe": "Identificador numérico na URL", "skill": "web-api-authorization",
         "tier": "padrao", "phase": "exploracao"},
    ],
}
ENTRY = {"name": "jwt-pentest", "group": "operations", "routed_by": "signal", "emits_findings": True}
SKILL_TEXT = "---\nname: jwt-pentest\n---\n\n# JWT\n\n## Fluxo\n\nTexto.\n"
CARD = {
    "skill": "jwt-pentest",
    "group": "operations",
    "routed_by": "signal",
    "signals": ["jwt-na-resposta"],
    "tier": "padrao",
    "phase": "exploracao",
    "gates": [{"contract_field": "Escopo", "applies_when": "sempre", "on_missing": "parar"}],
    "recipes": [{"name": "decodificar", "when": "token capturado", "cmd": "jwt_tool <token>",
                 "rate_param": "", "produces": "claims.json"}],
    "finding": {"emits": True, "reviewer_requires": "token forjado aceito pelo servidor"},
    "exit": "Token forjado aceito ou classes descartadas com evidência.",
    "next": [{"when": "papel elevado no token", "skill": "web-api-authorization"}],
    "manual": {"path": "skills/operations/jwt-pentest/SKILL.md", "sections": ["Fluxo"]},
    "sha256_skill": hashlib.sha256(SKILL_TEXT.encode()).hexdigest(),
}


class CardCheckTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.skill_path = Path(self.tmp.name) / "SKILL.md"
        self.skill_path.write_text(SKILL_TEXT)
        self.card = copy.deepcopy(CARD)

    def validate(self, entry=ENTRY):
        return card_check.validate_card(self.card, self.skill_path, ROUTING, entry)

    def test_valid_card_passes(self):
        self.assertEqual(card_check.card_sha256_of_skill(self.skill_path), CARD["sha256_skill"])
        self.assertEqual(self.validate(), [])

    def test_hash_mismatch_flagged(self):
        self.card["sha256_skill"] = "0" * 64
        errors = self.validate()
        self.assertEqual(len(errors), 1)
        self.assertIn("hash", errors[0])

    def test_signal_absent_from_routing_flagged(self):
        self.card["signals"].append("sinal-inexistente")
        errors = self.validate()
        self.assertEqual(len(errors), 1)
        self.assertIn("sinal-inexistente", errors[0])

    def test_signal_of_another_skill_flagged(self):
        self.card["signals"] = ["parametro-de-id"]
        self.assertTrue(any("parametro-de-id" in error for error in self.validate()))

    def test_missing_required_key_flagged(self):
        del self.card["gates"]
        errors = self.validate()
        self.assertEqual(len(errors), 1)
        self.assertIn("gates", errors[0])

    def test_tier_must_be_known(self):
        self.card["tier"] = "turbo"
        errors = self.validate()
        self.assertTrue(errors)
        self.assertTrue(all("tier" in error for error in errors))

    def test_empty_signals_only_valid_for_artifact(self):
        self.card["signals"] = []
        self.assertTrue(any("signals" in error for error in self.validate()))
        self.card["routed_by"] = "artifact"
        self.assertEqual(self.validate({**ENTRY, "routed_by": "artifact"}), [])

    def test_nested_shape_and_manifest_mismatch_flagged(self):
        del self.card["recipes"][0]["rate_param"]
        self.card["finding"]["emits"] = "sim"
        self.card["group"] = "analysis"
        errors = self.validate()
        self.assertTrue(any("recipes[0]" in error and "rate_param" in error for error in errors))
        self.assertTrue(any("finding.emits" in error for error in errors))
        self.assertTrue(any("group" in error and "manifest" in error for error in errors))

    def test_check_cards_walks_tree_and_prefixes_skill(self):
        root = Path(self.tmp.name) / "repo"
        skill_dir = root / "skills/operations/jwt-pentest"
        skill_dir.mkdir(parents=True)
        (skill_dir / "SKILL.md").write_text(SKILL_TEXT)
        (root / "skills/routing-map.json").write_text(json.dumps(ROUTING))
        manifest = {"skills": [ENTRY, {**ENTRY, "name": "web-api-authorization"}]}
        (root / "skills/manifest.json").write_text(json.dumps(manifest))
        (skill_dir / "card.json").write_text(json.dumps(self.card))
        self.assertEqual(card_check.check_cards(root), [])
        self.assertEqual(card_check.main(["--root", str(root)]), 0)
        self.card["tier"] = "turbo"
        (skill_dir / "card.json").write_text(json.dumps(self.card))
        errors = card_check.check_cards(root)
        self.assertTrue(errors)
        self.assertTrue(all(error.startswith("jwt-pentest: ") for error in errors))
        self.assertEqual(card_check.main(["--root", str(root)]), 1)
        self.card["tier"] = "padrao"
        self.card["next"][0]["skill"] = "skill-fantasma"
        (skill_dir / "card.json").write_text(json.dumps(self.card))
        errors = card_check.check_cards(root)
        self.assertEqual(len(errors), 1)
        self.assertIn("skill-fantasma", errors[0])


if __name__ == "__main__":
    unittest.main()
