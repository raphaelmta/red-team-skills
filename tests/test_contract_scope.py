import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import contract_scope  # noqa: E402

BLOCK = """# Contrato

## Escopo e limites estruturados

```yaml
scope:
  assets: ["172.16.12.67", "10.0.0.0/24", "app.exemplo.test", "*.exemplo.test", "::1"]
  exclusions: ["10.0.0.5"]
limits:
  requests_per_second: 20
  max_parallel_agents: 3
  auth_attempts: {per_account: 3, window_minutes: 30}
```
"""


class ContractScopeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "contract.md"

    def load(self, text):
        self.path.write_text(text)
        return contract_scope.load_scope(self.path)

    def test_missing_block_returns_none(self):
        self.assertIsNone(self.load("# Contrato\n\nsem bloco\n"))
        self.assertIsNone(self.load("## Escopo e limites estruturados\n\nsó texto\n"))
        self.assertIsNone(contract_scope.load_scope(Path(self.tmp.name) / "nao-existe.md"))

    def test_invalid_yaml_raises_value_error(self):
        text = "## Escopo e limites estruturados\n\n```yaml\nscope: [\n```\n"
        with self.assertRaises(ValueError):
            self.load(text)
        with self.assertRaises(ValueError):
            self.load("## Escopo e limites estruturados\n\n```yaml\nscope: {assets: []}\n```\n")

    def test_attributes(self):
        scope = self.load(BLOCK)
        self.assertEqual(scope.requests_per_second, 20)
        self.assertEqual(scope.max_parallel_agents, 3)
        self.assertEqual(scope.auth_per_account, 3)

    def test_contains(self):
        scope = self.load(BLOCK)
        for asset in ("172.16.12.67", "10.0.0.77", "app.exemplo.test", "api.exemplo.test"):
            with self.subTest(asset=asset):
                self.assertTrue(scope.contains(asset))
        for asset in ("10.0.0.5", "exemplo.org", "exemplo.test.evil.org", "10.0.1.1"):
            with self.subTest(asset=asset):
                self.assertFalse(scope.contains(asset))

    def test_contains_normalizes(self):
        scope = self.load(BLOCK)
        for asset in ("https://app.exemplo.test:8443/a?b", "APP.Exemplo.Test", "172.16.12.67:22", "[::1]:80"):
            with self.subTest(asset=asset):
                self.assertTrue(scope.contains(asset))

    def test_wildcard_does_not_match_apex(self):
        self.assertFalse(self.load(BLOCK).contains("exemplo.test"))

    def test_untouched_template_is_not_a_usable_scope(self):
        template = Path(__file__).resolve().parents[1] / "docs" / "engagement-contract.md"
        with self.assertRaises(ValueError) as ctx:
            contract_scope.load_scope(template)
        self.assertIn("preencha o bloco", str(ctx.exception))

    def test_placeholder_block_raises_clear_error(self):
        text = BLOCK.replace('"172.16.12.67"', '"PREENCHER"')
        self.path.write_text(text)
        with self.assertRaisesRegex(ValueError, "preencha o bloco"):
            contract_scope.load_scope(self.path)

    def test_split_budget(self):
        self.assertEqual(contract_scope.split_budget(10, 3), [4, 3, 3])
        self.assertEqual(contract_scope.split_budget(3, 5), [1, 1, 1])
        self.assertEqual(contract_scope.split_budget(0, 2), [])


if __name__ == "__main__":
    unittest.main()
