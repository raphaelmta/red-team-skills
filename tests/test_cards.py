import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import cards  # noqa: E402

ROUTING = {
    "schema_version": 1,
    "tiers": {"rapido": "haiku", "padrao": "sonnet", "forte": "opus"},
    "phases": ["reconhecimento", "exploracao"],
    "entries": [
        {"signal": "jwt-na-resposta", "observe": "Token com três segmentos", "skill": "jwt-pentest",
         "tier": "padrao", "phase": "exploracao"},
        {"signal": "cabecalho-bearer", "observe": "Authorization: Bearer", "skill": "jwt-pentest",
         "tier": "padrao", "phase": "exploracao"},
        {"signal": "parametro-de-id", "observe": "Identificador numérico na URL", "skill": "web-api-authorization",
         "tier": "forte", "phase": "reconhecimento"},
    ],
}


def make_card(skill: str, group: str, signals: list[str]) -> dict:
    return {
        "skill": skill,
        "group": group,
        "tier": "padrao",
        "phase": "exploracao",
        "routed_by": "signal",
        "signals": signals,
        "sha256_skill": "a" * 64,
        "gates": ["contrato com alvo em escopo"],
        "recipes": [{"name": "decodificar", "cmd": "jwt_tool <token>"}],
        "finding": {"emits": True},
        "exit": ["veredito registrado"],
        "manual": "SKILL.md",
        "next": [{"skill": "report-retest", "when": "achado validado"}],
    }


class CardsTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / "skills").mkdir()
        (self.root / "skills/routing-map.json").write_text(json.dumps(ROUTING))
        self.jwt = make_card("jwt-pentest", "web", ["jwt-na-resposta", "cabecalho-bearer"])
        self.authz = make_card("web-api-authorization", "web", ["parametro-de-id"])
        for card in (self.jwt, self.authz):
            folder = self.root / "skills" / card["group"] / card["skill"]
            folder.mkdir(parents=True)
            (folder / "card.json").write_text(json.dumps(card))

    def test_load_card_returns_dict(self):
        self.assertEqual(cards.load_card("jwt-pentest", self.root), self.jwt)

    def test_load_card_missing_raises(self):
        with self.assertRaises(FileNotFoundError):
            cards.load_card("nao-existe", self.root)

    def test_dispatch_view_omits_hash_and_signals(self):
        view = cards.dispatch_view(self.jwt)
        self.assertNotIn("sha256_skill", view)
        self.assertNotIn("signals", view)
        self.assertEqual(set(view), {"skill", "tier", "gates", "recipes", "finding", "exit", "manual"})
        self.assertEqual(view["recipes"], self.jwt["recipes"])

    def test_plan_cards_dedupes_by_skill(self):
        result = cards.plan_cards(["jwt-na-resposta", "cabecalho-bearer"], self.root)
        self.assertEqual(result, [cards.dispatch_view(self.jwt)])

    def test_plan_cards_skips_unmatched_signal(self):
        result = cards.plan_cards(["sinal-novo", "parametro-de-id"], self.root)
        self.assertEqual([card["skill"] for card in result], ["web-api-authorization"])
        self.assertEqual(cards.plan_cards(["sinal-novo"], self.root), [])

    def test_plan_cards_follows_phase_order(self):
        result = cards.plan_cards(["jwt-na-resposta", "parametro-de-id"], self.root)
        self.assertEqual([card["skill"] for card in result], ["web-api-authorization", "jwt-pentest"])

    def run_main(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = cards.main(["--root", str(self.root), *argv])
        return code, out.getvalue(), err.getvalue()

    def test_main_view_prints_dispatch_view(self):
        code, out, _ = self.run_main("view", "jwt-pentest")
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out), cards.dispatch_view(self.jwt))

    def test_main_view_unknown_skill_fails(self):
        code, out, err = self.run_main("view", "nao-existe")
        self.assertEqual(code, 1)
        self.assertEqual(out, "")
        self.assertIn("nao-existe", err)

    def test_main_plan_prints_cards_and_unmatched(self):
        code, out, _ = self.run_main("plan", "jwt-na-resposta", "sinal-novo")
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out), {"plan": [cards.dispatch_view(self.jwt)], "unmatched": ["sinal-novo"]})

    def test_plan_unmatched_surfaces_unrouted_signal(self):
        self.assertEqual(cards.plan_unmatched(["sinal-novo", "jwt-na-resposta"], self.root), ["sinal-novo"])
        self.assertEqual(cards.plan_unmatched(["jwt-na-resposta"], self.root), [])


if __name__ == "__main__":
    unittest.main()
