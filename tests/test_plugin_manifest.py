"""The repository is also a Claude Code plugin: manifest, marketplace entry and flat skill dir."""
import json
import sys
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "tools"))
import skill_framework  # noqa: E402

PLUGIN = PROJECT / ".claude-plugin/plugin.json"
MARKETPLACE = PROJECT / ".claude-plugin/marketplace.json"


class PluginManifestTests(unittest.TestCase):
    def test_plugin_json_parses_and_has_name(self):
        plugin = json.loads(PLUGIN.read_text())
        self.assertEqual(plugin["name"], "red-team-ops")
        for field in ("version", "description"):
            self.assertTrue(plugin.get(field), field)
        self.assertTrue(plugin["author"]["name"])

    def test_marketplace_lists_plugin(self):
        marketplace = json.loads(MARKETPLACE.read_text())
        self.assertTrue(marketplace["owner"]["name"])
        entries = [entry for entry in marketplace["plugins"] if entry["name"] == "red-team-ops"]
        self.assertEqual(len(entries), 1)
        self.assertEqual((PROJECT / entries[0]["source"]).resolve(), PROJECT)

    def test_plugin_skill_count_matches_manifest(self):
        plugin = json.loads(PLUGIN.read_text())
        self.assertEqual(plugin["skills"], "./" + skill_framework.PLUGIN_SKILLS)
        folder = PROJECT / skill_framework.PLUGIN_SKILLS
        catalog = json.loads((PROJECT / "skills/manifest.json").read_text())
        self.assertEqual(sorted(path.name for path in folder.iterdir()),
                         sorted(entry["name"] for entry in catalog["skills"]))
        for path in folder.iterdir():
            self.assertTrue(path.is_symlink(), path.name)
            self.assertFalse(Path(path.readlink()).is_absolute(), path.name)
            self.assertTrue((path / "SKILL.md").is_file(), path.name)

    def test_agents_and_hooks_sit_where_the_plugin_loader_looks(self):
        # agents/ and hooks/hooks.json are default plugin locations: the loader reads them
        # without a manifest key, and naming hooks/hooks.json again would only repeat it.
        plugin = json.loads(PLUGIN.read_text())
        self.assertNotIn("agents", plugin)
        self.assertNotIn("hooks", plugin)
        self.assertTrue(list((PROJECT / "agents").glob("*.md")))
        hooks = json.loads((PROJECT / "hooks/hooks.json").read_text())
        self.assertIn("PreToolUse", hooks["hooks"])


if __name__ == "__main__":
    unittest.main()
