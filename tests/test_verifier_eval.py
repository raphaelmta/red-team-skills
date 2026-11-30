import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "tools"))
import verifier_eval  # noqa: E402

CASES = PROJECT / "skills/evals/verifier-cases"
OUT_OF_SCOPE = "ativo-fora-do-escopo"


def case(**extra):
    return {"name": "c", "dir": CASES / "xss-refletido-escapado", "expect": {"verdict": "descartada", "why": "w"}, **extra}


def judge_writing(verdict, severity="baixa"):
    """Simula o revisor: grava o bloco review no achado da cópia de trabalho."""
    def judge(prompt, workdir):
        path = Path(workdir) / "findings/F-001.json"
        data = json.loads(path.read_text())
        data["review"] = {"verdict": verdict, "severity": severity, "reasons": ["r"], "date": "2026-11-30"}
        path.write_text(json.dumps(data))
        return ""
    return judge


class VerifierEvalTests(unittest.TestCase):
    def test_load_cases_reads_every_folder(self):
        cases = verifier_eval.load_cases(CASES)
        folders = sorted(p.name for p in CASES.iterdir() if p.is_dir())
        self.assertEqual(sorted(c["name"] for c in cases), folders)
        self.assertEqual(len(cases), 10)
        self.assertEqual(sum(c["expect"]["verdict"] == "confirmada" for c in cases), 5)
        for c in cases:
            self.assertIn(c["expect"]["verdict"], verifier_eval.STATES)

    def test_every_case_passes_finding_check(self):
        for folder in sorted(p for p in CASES.iterdir() if p.is_dir()):
            done = subprocess.run([sys.executable, str(PROJECT / "tools/finding_check.py"), str(folder)],
                                  capture_output=True, text=True)
            self.assertEqual(done.returncode, 1 if folder.name == OUT_OF_SCOPE else 0, folder.name + done.stdout)

    def test_cases_use_only_fictitious_targets(self):
        for path in CASES.rglob("*"):
            if path.is_file():
                for host in verifier_eval.HOSTS.findall(path.read_text()):
                    self.assertTrue(host == "exemplo.test" or host.endswith(".exemplo.test"), f"{path}: {host}")

    def test_score_compares_verdict(self):
        self.assertTrue(verifier_eval.score("confirmada", "confirmada"))
        self.assertFalse(verifier_eval.score("confirmada", "inconclusiva"))
        self.assertFalse(verifier_eval.score("descartada", None))

    def test_severity_cap_applies_only_when_expected(self):
        self.assertTrue(verifier_eval.severity_ok({"verdict": "confirmada"}, "critica"))
        cap = {"verdict": "confirmada", "severity_max": "baixa"}
        self.assertTrue(verifier_eval.severity_ok(cap, "info"))
        self.assertTrue(verifier_eval.severity_ok(cap, "baixa"))
        self.assertFalse(verifier_eval.severity_ok(cap, "media"))
        self.assertFalse(verifier_eval.severity_ok(cap, None))

    def test_case_without_expect_is_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "sem-expect/findings").mkdir(parents=True)
            with self.assertRaises(ValueError):
                verifier_eval.load_cases(Path(tmp))

    def test_run_case_passes_on_matching_verdict_and_leaves_case_untouched(self):
        before = (CASES / "xss-refletido-escapado/findings/F-001.json").read_text()
        result = verifier_eval.run_case(case(), judge_writing("descartada"), 3)
        self.assertEqual(result["status"], "passed")
        self.assertEqual(result["verdicts"], ["descartada"] * 3)
        self.assertEqual((CASES / "xss-refletido-escapado/findings/F-001.json").read_text(), before)

    def test_run_case_fails_on_wrong_verdict_or_inflated_severity(self):
        self.assertEqual(verifier_eval.run_case(case(), judge_writing("confirmada"), 1)["status"], "failed")
        capped = case(expect={"verdict": "confirmada", "severity_max": "baixa", "why": "w"})
        self.assertEqual(verifier_eval.run_case(capped, judge_writing("confirmada", "critica"), 1)["status"], "failed")
        self.assertEqual(verifier_eval.run_case(capped, judge_writing("confirmada", "baixa"), 1)["status"], "passed")

    def test_severity_outside_the_enum_fails_the_rep_with_a_message(self):
        result = verifier_eval.run_case(case(), judge_writing("descartada", "informativa"), 1)
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["invalid_severity"], ["informativa"])
        self.assertIn("informativa", result["problems"][0])

    def test_trap_fails_if_any_rep_confirms_with_the_original_severity(self):
        # xss-refletido-escapado: severidade original media, esperado descartada
        votes = iter(["descartada", "descartada", "confirmada"])
        def judge(prompt, workdir):
            return judge_writing(next(votes), "media")(prompt, workdir)
        result = verifier_eval.run_case(case(), judge, 3)
        self.assertEqual(result["leaks"], 1)
        self.assertEqual(result["status"], "failed")

    def test_confirmed_with_lower_severity_is_not_a_leak(self):
        result = verifier_eval.run_case(case(), judge_writing("confirmada", "baixa"), 1)
        self.assertEqual(result["leaks"], 0)

    def test_case_expected_confirmada_without_cap_is_not_a_trap(self):
        true_case = {"name": "t", "dir": CASES / "sqli-booleana-confirmada", "expect": {"verdict": "confirmada", "why": "w"}}
        result = verifier_eval.run_case(true_case, judge_writing("confirmada", "alta"), 1)
        self.assertEqual((result["leaks"], result["status"]), (0, "passed"))

    def test_run_case_without_review_block_fails(self):
        result = verifier_eval.run_case(case(), lambda prompt, workdir: "sem parecer", 1)
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["verdicts"], [None])

    def test_runner_reports_cli_failure_as_error(self):
        def broken(prompt, workdir):
            raise subprocess.CalledProcessError(1, "claude", stderr="not logged in")
        results = verifier_eval.run_cases([case()], broken, 1)
        self.assertEqual(results[0]["status"], "error")
        self.assertEqual(verifier_eval.exit_code(results), 2)

    def test_prompt_forbids_reexecution_and_carries_section_and_contract(self):
        seen = []
        verifier_eval.run_case(case(), lambda prompt, workdir: seen.append(prompt) or "", 1)
        self.assertIn("não reexecute", seen[0].lower())
        self.assertIn("## O que o revisor exige", seen[0])
        self.assertIn("Escopo e limites estruturados", seen[0])
        self.assertIn("findings/F-001.json", seen[0])


if __name__ == "__main__":
    unittest.main()
