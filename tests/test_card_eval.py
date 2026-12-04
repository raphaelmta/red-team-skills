import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import card_eval  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def write_catalog(root: Path, routing: dict, cards: dict) -> None:
    """cards: {skill: (group, [signals])}. Grava routing-map.json e os card.json."""
    (root / "skills").mkdir(parents=True, exist_ok=True)
    (root / "skills/routing-map.json").write_text(json.dumps(routing))
    for skill, (group, signals) in cards.items():
        folder = root / "skills" / group / skill
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "card.json").write_text(json.dumps(
            {"skill": skill, "group": group, "routed_by": "signal", "signals": signals}))


ROUTING = {
    "schema_version": 1,
    "tiers": {"padrao": "sonnet"},
    "phases": ["exploracao"],
    "entries": [
        {"signal": "jwt-na-resposta", "observe": "x", "skill": "jwt-pentest",
         "tier": "padrao", "phase": "exploracao"},
        {"signal": "segundo-sinal-jwt", "observe": "x", "skill": "jwt-pentest",
         "tier": "padrao", "phase": "exploracao"},
    ],
}


class TestCardEval(unittest.TestCase):
    def test_cards_and_routing_map_are_consistent(self):
        # O catálogo real tem de ser consistente (ida e volta entre cartões e mapa).
        self.assertEqual(card_eval.check_consistency(ROOT), [])

    def test_consistent_fixture_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_catalog(root, ROUTING,
                          {"jwt-pentest": ("operations", ["jwt-na-resposta", "segundo-sinal-jwt"])})
            self.assertEqual(card_eval.check_consistency(root), [])

    def test_card_signal_absent_from_map_is_flagged(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_catalog(root, ROUTING,
                          {"jwt-pentest": ("operations",
                                           ["jwt-na-resposta", "segundo-sinal-jwt", "sinal-inventado"])})
            problems = card_eval.check_consistency(root)
            self.assertTrue(any("sinal-inventado" in p for p in problems), problems)

    def test_map_signal_without_card_is_flagged(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # O cartão só carrega um dos dois sinais que o mapa roteia para a skill.
            write_catalog(root, ROUTING,
                          {"jwt-pentest": ("operations", ["jwt-na-resposta"])})
            problems = card_eval.check_consistency(root)
            self.assertTrue(any("segundo-sinal-jwt" in p for p in problems), problems)

    def test_card_signal_routes_to_other_skill_is_flagged(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # jwt-na-resposta roteia para jwt-pentest no mapa, mas um cartão de outra skill o reivindica.
            write_catalog(root, ROUTING, {
                "jwt-pentest": ("operations", ["jwt-na-resposta", "segundo-sinal-jwt"]),
                "web-exploitation": ("operations", ["jwt-na-resposta"]),
            })
            problems = card_eval.check_consistency(root)
            self.assertTrue(any("web-exploitation" in p and "jwt-na-resposta" in p for p in problems),
                            problems)


if __name__ == "__main__":
    unittest.main()
