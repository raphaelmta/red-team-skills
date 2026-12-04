import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
SCRIPT = PROJECT / "hooks/scope-gate.py"
HOOKS_JSON = PROJECT / "hooks/hooks.json"

CONTRACT = """# Contrato

## Escopo e limites estruturados

```yaml
scope:
  assets: ["10.0.0.5", "10.0.1.0/24", "*.exemplo.test"]
  exclusions: ["10.0.1.9", "prod.exemplo.test"]
limits:
  requests_per_second: 20
  max_parallel_agents: 3
  auth_attempts: {per_account: 3, window_minutes: 30}
```
"""


def load_module():
    spec = importlib.util.spec_from_file_location("scope_gate", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class ScopeGateHookTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.eng = self.root / "engagements" / "acme-2026"
        (self.eng / "evidence").mkdir(parents=True)
        self.contract = self.eng / "contract.md"
        self.contract.write_text(CONTRACT)

    def run_hook(self, tool_input, tool_name="Bash", cwd=None, raw=None):
        event = {
            "hook_event_name": "PreToolUse",
            "tool_name": tool_name,
            "tool_input": tool_input,
            "cwd": str(cwd or self.eng),
        }
        return subprocess.run(
            [sys.executable, str(SCRIPT)],
            input=raw if raw is not None else json.dumps(event),
            capture_output=True,
            text=True,
        )

    def bash(self, command, cwd=None):
        return self.run_hook({"command": command}, cwd=cwd)

    # --- comportamento exigido pelo brief ---

    def test_no_engagement_dir_allows(self):
        outside = self.root / "outro-projeto"
        outside.mkdir()
        result = self.bash("curl http://evil.test", cwd=outside)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")

    def test_target_in_scope_allows(self):
        result = self.bash("nmap 10.0.0.5")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_target_out_of_scope_blocks(self):
        result = self.bash("curl http://evil.test")
        self.assertEqual(result.returncode, 2)
        self.assertIn("evil.test", result.stderr)

    def test_excluded_target_blocks(self):
        result = self.bash("nmap -sV 10.0.1.9")
        self.assertEqual(result.returncode, 2)
        self.assertIn("10.0.1.9", result.stderr)

    def test_no_target_in_command_allows(self):
        result = self.bash("ls -la")
        self.assertEqual(result.returncode, 0, result.stderr)

    # --- bordas do gate ---

    def test_contract_resolves_from_subdirectory(self):
        result = self.bash("curl http://evil.test", cwd=self.eng / "evidence")
        self.assertEqual(result.returncode, 2)

    def test_contract_without_structured_block_allows(self):
        self.contract.write_text("# Contrato\n\nsem bloco\n")
        result = self.bash("curl http://evil.test")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_engagements_dir_without_contract_allows(self):
        self.contract.unlink()
        result = self.bash("curl http://evil.test")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_invalid_block_blocks_action_with_target(self):
        self.contract.write_text(CONTRACT.replace('"10.0.0.5"', '"PREENCHER"'))
        result = self.bash("nmap 10.0.0.5")
        self.assertEqual(result.returncode, 2)
        self.assertIn("bloco estruturado", result.stderr)

    def test_invalid_block_allows_action_without_target(self):
        self.contract.write_text(CONTRACT.replace('"10.0.0.5"', '"PREENCHER"'))
        result = self.bash("ls -la")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_any_out_of_scope_target_blocks(self):
        result = self.bash("nmap 10.0.0.5 10.9.9.9")
        self.assertEqual(result.returncode, 2)
        self.assertIn("10.9.9.9 não está", result.stderr)
        self.assertNotIn("10.0.0.5 não está", result.stderr)

    def test_range_inside_asset_but_covering_exclusion_blocks(self):
        result = self.bash("nmap 10.0.1.0/24")
        self.assertEqual(result.returncode, 2)
        self.assertIn("10.0.1.0/24", result.stderr)

    def test_last_octet_range_checks_both_ends(self):
        self.assertEqual(self.bash("nmap 10.0.1.10-20").returncode, 0)
        result = self.bash("nmap 10.0.0.5-6")
        self.assertEqual(result.returncode, 2)
        self.assertIn("10.0.0.6", result.stderr)

    def test_range_inside_asset_without_exclusion_allows(self):
        result = self.bash("nmap 10.0.1.128/25")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_range_wider_than_asset_blocks(self):
        result = self.bash("nmap 10.0.0.0/16")
        self.assertEqual(result.returncode, 2)

    def test_hostname_of_network_tool_is_checked(self):
        self.assertEqual(self.bash("nmap -sV app.exemplo.test").returncode, 0)
        self.assertEqual(self.bash("nmap -sV prod.exemplo.test").returncode, 2)
        self.assertEqual(self.bash("ssh root@outra.empresa.test").returncode, 2)

    def test_mcp_kali_target_argument(self):
        allowed = self.run_hook({"target": "10.0.0.5"}, tool_name="mcp__kali__nmap_scan")
        self.assertEqual(allowed.returncode, 0, allowed.stderr)
        blocked = self.run_hook({"url": "https://evil.test/wp"}, tool_name="mcp__kali__wpscan_analyze")
        self.assertEqual(blocked.returncode, 2)
        self.assertIn("evil.test", blocked.stderr)

    def test_mcp_kali_execute_command_is_parsed_as_command(self):
        result = self.run_hook({"command": "curl -s http://evil.test"}, tool_name="mcp__kali__execute_command")
        self.assertEqual(result.returncode, 2)

    def test_malformed_event_allows(self):
        self.assertEqual(self.run_hook({}, raw="isto não é json").returncode, 0)
        self.assertEqual(self.run_hook({}, raw="[]").returncode, 0)
        self.assertEqual(self.run_hook({}, raw="").returncode, 0)


class ExtractTargetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.gate = load_module()

    def bash(self, command):
        return self.gate.extract_target("Bash", {"command": command})

    def test_bash_targets(self):
        cases = {
            "nmap 10.0.0.5": "10.0.0.5",
            "nmap -p- 10.0.0.0/24": "10.0.0.0/24",
            "curl -s http://evil.test/a?b=1": "evil.test",
            "curl -sk 'https://app.exemplo.test:8443/login'": "app.exemplo.test",
            "ssh root@10.0.0.5": "10.0.0.5",
            "scp loot.txt user@10.0.0.5:/tmp/": "10.0.0.5",
            "sqlmap --url=http://10.0.0.5/?id=1 --batch": "10.0.0.5",
            "sudo nmap -sS app.exemplo.test": "app.exemplo.test",
            "cat hosts.txt | nc app.exemplo.test 80": "app.exemplo.test",
            "curl app.exemplo.test/index.php": "app.exemplo.test",
            "mysql -h10.0.0.5 -uroot": "10.0.0.5",
            "smbclient //10.0.0.5/share -N": "10.0.0.5",
            "nmap -oA scans/10.0.0.9 10.0.0.5": "10.0.0.5",
            "impacket-psexec corp.local/user:pw@10.0.0.5": "10.0.0.5",
            "nmap 10.0.0.5-50": "10.0.0.5",
        }
        for command, expected in cases.items():
            with self.subTest(command=command):
                self.assertEqual(self.bash(command), expected)

    def test_bash_without_target(self):
        for command in (
            "ls -la",
            "cat notes.md",
            "python3 tools/finding_check.py findings/F-001.json",
            "git commit -m 'ajuste'",
            "nmap -iL hosts.txt -oN scan.txt",
            "grep -rn foo.bar src/",
            "pip install requests==2.31.0",
            "echo versao 1.2.3",
            "",
        ):
            with self.subTest(command=command):
                self.assertIsNone(self.bash(command))

    def test_mcp_arguments(self):
        extract = self.gate.extract_target
        self.assertEqual(extract("mcp__kali__nmap_scan", {"target": "10.0.0.5", "ports": "80,443"}), "10.0.0.5")
        self.assertEqual(extract("mcp__kali__gobuster_scan", {"url": "http://app.exemplo.test/"}), "app.exemplo.test")
        self.assertEqual(extract("mcp__kali__hydra_attack", {"target": "dc01", "service": "ssh"}), "dc01")
        self.assertEqual(
            extract("mcp__kali__metasploit_run", {"module": "x", "options": {"RHOSTS": "10.0.0.5"}}), "10.0.0.5"
        )
        self.assertEqual(extract("mcp__kali__execute_command", {"command": "nmap 10.0.0.5"}), "10.0.0.5")
        self.assertIsNone(extract("mcp__kali__server_health", {}))
        self.assertIsNone(extract("mcp__kali__john_crack", {"hash_file": "/tmp/h.txt"}))

    def test_other_tools_and_bad_input(self):
        extract = self.gate.extract_target
        self.assertIsNone(extract("Read", {"file_path": "/tmp/10.0.0.5.txt"}))
        self.assertIsNone(extract("Bash", {}))
        self.assertIsNone(extract("Bash", None))
        self.assertIsNone(extract("Bash", {"command": 42}))


class HooksJsonTests(unittest.TestCase):
    def test_pretooluse_points_at_script(self):
        data = json.loads(HOOKS_JSON.read_text())
        entries = data["hooks"]["PreToolUse"]
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["matcher"], "Bash|mcp__kali__.*")
        hook = entries[0]["hooks"][0]
        self.assertEqual(hook["type"], "command")
        self.assertIn("${CLAUDE_PLUGIN_ROOT}/hooks/scope-gate.py", hook["command"])


if __name__ == "__main__":
    unittest.main()
