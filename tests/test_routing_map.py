import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import routing_map  # noqa: E402

PROJECT = Path(__file__).resolve().parents[1]
ROUTING = {
    "schema_version": 1,
    "tiers": {"rapido": "haiku", "padrao": "sonnet", "forte": "opus"},
    "phases": ["reconhecimento", "exploracao", "pos-acesso", "analise"],
    "entries": [
        {"signal": "jwt-na-resposta", "observe": "Token com três segmentos", "skill": "jwt-pentest",
         "tier": "padrao", "phase": "exploracao"},
        {"signal": "parametro-de-id", "observe": "Identificador numérico na URL", "skill": "web-api-authorization",
         "tier": "padrao", "phase": "exploracao"},
        {"signal": "parametro-de-id", "observe": "Identificador numérico na URL", "skill": "web-exploitation",
         "tier": "forte", "phase": "reconhecimento"},
    ],
}


class RoutingMapTests(unittest.TestCase):
    def test_plan_maps_signal_to_skill_and_model(self):
        result = routing_map.plan(ROUTING, ["jwt-na-resposta"], [])
        self.assertEqual(result["plan"], [
            {"signal": "jwt-na-resposta", "skill": "jwt-pentest", "tier": "padrao", "model": "sonnet",
             "phase": "exploracao"}])
        self.assertEqual(result["unmatched"], [])
        self.assertEqual(result["skipped_phase"], [])

    def test_plan_reports_unmatched_signal(self):
        result = routing_map.plan(ROUTING, ["jwt-na-resposta", "sinal-novo"], [])
        self.assertEqual(result["unmatched"], ["sinal-novo"])
        self.assertEqual(len(result["plan"]), 1)

    def test_plan_skips_phase_not_requested(self):
        result = routing_map.plan(ROUTING, ["jwt-na-resposta"], ["reconhecimento"])
        self.assertEqual(result["plan"], [])
        self.assertEqual(result["unmatched"], [])
        self.assertEqual(result["skipped_phase"], [
            {"signal": "jwt-na-resposta", "skill": "jwt-pentest", "phase": "exploracao"}])

    def test_plan_one_signal_many_skills(self):
        result = routing_map.plan(ROUTING, ["parametro-de-id"], [])
        self.assertEqual([item["skill"] for item in result["plan"]], ["web-exploitation", "web-api-authorization"])
        self.assertEqual(result["plan"][0]["model"], "opus")

    def test_plan_is_sorted_and_deduplicated(self):
        result = routing_map.plan(ROUTING, ["parametro-de-id", "jwt-na-resposta", "parametro-de-id"], [])
        keys = [(item["phase"], item["skill"]) for item in result["plan"]]
        self.assertEqual(keys, [("reconhecimento", "web-exploitation"), ("exploracao", "jwt-pentest"),
                                ("exploracao", "web-api-authorization")])

    def test_load_map_reads_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "map.json"
            path.write_text(json.dumps(ROUTING))
            self.assertEqual(routing_map.load_map(path)["tiers"]["forte"], "opus")

    def test_shipped_map_has_two_signals_per_skill(self):
        shipped = routing_map.load_map(PROJECT / "skills/routing-map.json")
        per_skill = {}
        for entry in shipped["entries"]:
            per_skill.setdefault(entry["skill"], set()).add(entry["signal"])
        for skill in ("web-exploitation", "php-exploitation", "web-api-authorization", "jwt-pentest",
                      "active-directory", "cve-watch"):
            self.assertGreaterEqual(len(per_skill.get(skill, ())), 2, skill)


if __name__ == "__main__":
    unittest.main()
