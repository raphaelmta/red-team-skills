import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import finding_check  # noqa: E402

PROJECT = Path(__file__).resolve().parents[1]
SCRIPT = PROJECT / "tools/finding_check.py"
SCHEMA = PROJECT / "docs/finding.schema.json"


def valid():
    return {
        "id": "F-001",
        "skill": "web-exploitation",
        "asset": "app.exemplo.test",
        "hypothesis": "Parâmetro q reflete entrada sem escape.",
        "source": "observação manual",
        "state": "confirmada",
        "severity": "media",
        "command": "curl -s 'https://app.exemplo.test/?q=x'",
        "artifacts": ["evidence/req.txt"],
        "observed": "O valor de q aparece no HTML.",
        "inferred": "Falta escape de saída.",
        "unknown": "Não testado em outros navegadores.",
        "impact": "Execução de script no navegador da própria sessão.",
        "changes": [],
        "next": "report-retest",
    }


class FindingCheckTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.eng = Path(self.tmp.name) / "eng"
        (self.eng / "findings").mkdir(parents=True)
        (self.eng / "evidence").mkdir()
        (self.eng / "evidence/req.txt").write_text("GET / HTTP/1.1\n")
        self.path = self.eng / "findings/F-001.json"
        self.write(valid())

    def write(self, data, name="F-001.json"):
        path = self.eng / "findings" / name
        path.write_text(json.dumps(data))
        return path

    def check(self, **changes):
        data = valid()
        for key, value in changes.items():
            if value is None:
                data.pop(key, None)
            else:
                data[key] = value
        return finding_check.check_finding(self.write(data), self.eng)

    def test_accepts_valid_finding(self):
        self.assertEqual(finding_check.check_finding(self.path, self.eng), [])

    def test_rejects_missing_required_field(self):
        errors = self.check(hypothesis=None)
        self.assertTrue(any("hypothesis" in e for e in errors))

    def test_rejects_unknown_state(self):
        self.assertTrue(self.check(state="confirmado"))

    def test_rejects_id_different_from_filename(self):
        self.assertTrue(self.check(id="F-002"))

    def test_rejects_empty_artifact_list(self):
        self.assertTrue(self.check(artifacts=[]))

    def test_rejects_missing_artifact(self):
        self.assertTrue(self.check(artifacts=["evidence/nao-existe.txt"]))

    def test_rejects_zero_byte_artifact(self):
        (self.eng / "evidence/vazio.txt").write_text("")
        self.assertTrue(self.check(artifacts=["evidence/vazio.txt"]))

    def test_rejects_artifact_outside_engagement(self):
        outside = Path(self.tmp.name) / "x"
        outside.write_text("fora")
        (self.eng / "evidence/link.txt").symlink_to(outside)
        for bad in ("../x", str(outside), "evidence/link.txt"):
            with self.subTest(artifact=bad):
                self.assertTrue(self.check(artifacts=[bad]))

    def test_rejects_change_without_undo(self):
        change = {"what": "arquivo criado", "where": "/tmp/a", "undo": "", "irreversible": False}
        self.assertTrue(self.check(changes=[change]))
        change["irreversible"] = True
        self.assertEqual(self.check(changes=[change]), [])

    def test_rejects_invalid_json(self):
        self.path.write_text('{"id": "F-001", "skill"')
        errors = finding_check.check_finding(self.path, self.eng)
        self.assertEqual(len(errors), 1)

    def test_required_matches_schema(self):
        schema = json.loads(SCHEMA.read_text())
        self.assertEqual(set(finding_check.REQUIRED), set(schema["required"]))

    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, str(SCRIPT), str(self.eng), *args],
            capture_output=True, text=True,
        )

    def test_cli_exit_codes(self):
        self.assertEqual(self.run_cli().returncode, 0)
        self.write(dict(valid(), state="confirmado"))
        self.assertEqual(self.run_cli().returncode, 1)
        self.assertEqual(self.run_cli("--finding", "F-001").returncode, 1)
        self.path.unlink()
        result = self.run_cli()
        self.assertEqual(result.returncode, 0)
        self.assertIn("0 findings", result.stdout)


if __name__ == "__main__":
    unittest.main()
