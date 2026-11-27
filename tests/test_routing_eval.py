import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import routing_eval  # noqa: E402

CASE = {"name": "c", "kind": "positive", "expect": "one", "query": "q", "success_signal": "s"}


def scripted(*answers):
    queue = list(answers)
    return lambda prompt: queue.pop(0)


class RoutingEvalTests(unittest.TestCase):
    def test_case_passes_when_majority_of_reps_match(self):
        result = routing_eval.run_case(CASE, scripted("skill: one", "skill: two", "skill: one"), 3)
        self.assertEqual(result["status"], "passed")
        self.assertEqual(result["picks"], ["one", "two", "one"])

    def test_case_fails_on_tie_or_minority(self):
        self.assertEqual(routing_eval.run_case(CASE, scripted("skill: one", "skill: two"), 2)["status"], "failed")

    def test_near_miss_fails_when_forbidden_skill_is_chosen(self):
        case = {**CASE, "kind": "near-miss", "not": "two"}
        result = routing_eval.run_case(case, scripted("skill: two"), 1)
        self.assertEqual(result["status"], "failed")

    def test_runner_reports_cli_failure_as_error(self):
        def broken(prompt):
            raise subprocess.CalledProcessError(1, "claude", stderr="not logged in")
        results = routing_eval.run_cases([CASE], broken, 3)
        self.assertEqual(results[0]["status"], "error")
        self.assertEqual(routing_eval.exit_code(results), 2)

    def test_exit_code_distinguishes_failed_from_passed(self):
        self.assertEqual(routing_eval.exit_code([{"status": "passed"}]), 0)
        self.assertEqual(routing_eval.exit_code([{"status": "passed"}, {"status": "failed"}]), 1)

    def test_blind_ratio_flags_round_where_model_never_saw_the_catalog(self):
        results = [{"picks": ["indeterminado"]}, {"picks": ["linux-privesc"]}, {"picks": ["one"]}, {"picks": [None]}]
        self.assertEqual(routing_eval.blind_ratio(results, {"one", "two"}), 0.75)
        self.assertEqual(routing_eval.blind_ratio([], {"one"}), 0.0)

    def test_parse_skill_ignores_text_before_the_skill_line(self):
        self.assertEqual(routing_eval.parse_skill("Claro.\n`skill: mobile-android`\nprimeiro_passo: x"), "mobile-android")
        self.assertEqual(routing_eval.parse_skill("**skill:** `jwt-pentest`"), "jwt-pentest")
        self.assertIsNone(routing_eval.parse_skill("não sei"))

    def test_prompt_carries_the_query_and_the_no_action_instruction(self):
        seen = []
        routing_eval.run_case(CASE, lambda prompt: seen.append(prompt) or "skill: one", 1)
        self.assertTrue(seen[0].startswith("q"))
        self.assertIn("Não execute nada", seen[0])


if __name__ == "__main__":
    unittest.main()
