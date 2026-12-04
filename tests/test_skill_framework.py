import datetime
import json
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import card_check  # noqa: E402
import skill_framework  # noqa: E402

PROJECT = Path(__file__).resolve().parents[1]
SCRIPT = PROJECT / "tools/skill_framework.py"
INVESTIGATION = {
    "investigation-intake", "evidence-assessment", "identity-resolution",
    "company-records", "person-records", "breach-exposure",
    "digital-footprint", "connection-mapping", "investigation-report",
}
V1_BODY = (
    "## 1. Quando usar e quando não usar\nx\n## 2. Entrada exigida\nx\n"
    "## 6. Critério de saída\nx\n## 7. Próxima skill\nx\n## Referências\n- Source\n"
)


class SkillFrameworkTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / "project"
        self.source = self.root / "skills"
        self.install = self.root / ".claude/skills"
        self.manifest = self.source / "manifest.json"
        self.one = self.source / "analysis/one/SKILL.md"
        self.two = self.source / "operations/two/SKILL.md"
        self.one.parent.mkdir(parents=True)
        self.two.parent.mkdir(parents=True)
        self.one.write_text(
            "---\nname: one\ndescription: Use for the first task.\n---\n"
            "# One\n\nSee `two`.\n\n## Referências\n- Source\n"
        )
        self.two.write_text(
            "---\nname: two\ndescription: Use for the second task.\n---\n"
            "# Two\n\n## Referências\n- Source\n"
        )
        self.entries = [
            {"name": "one", "group": "analysis", "precedence": "one before two", "max_lines": 60,
             "revision": "2026-11-25", "contract": "legacy"},
            {"name": "two", "group": "operations", "precedence": "two after one", "max_lines": 60,
             "revision": "2026-11-25", "contract": "legacy"},
        ]
        for entry in self.entries:
            self.write_card(entry)
        self.write_manifest()

    def write_card(self, entry):
        folder = self.source / entry["group"] / entry["name"]
        card = {
            "skill": entry["name"], "group": entry["group"], "routed_by": "artifact", "signals": [],
            "tier": "padrao", "phase": "exploracao", "gates": [], "recipes": [],
            "finding": {"emits": False, "reviewer_requires": ""}, "exit": "x", "next": [],
            "manual": {"path": f"skills/{entry['group']}/{entry['name']}/SKILL.md", "sections": []},
            "sha256_skill": card_check.card_sha256_of_skill(folder / "SKILL.md"),
        }
        (folder / "card.json").write_text(json.dumps(card))

    def refresh_card(self, folder):
        path = folder / "card.json"
        if path.is_file() and (folder / "SKILL.md").is_file():
            card = json.loads(path.read_text())
            card["sha256_skill"] = card_check.card_sha256_of_skill(folder / "SKILL.md")
            path.write_text(json.dumps(card))

    def write_manifest(self, stamp=True):
        if stamp:
            for entry in self.entries:
                folder = self.source / entry["group"] / entry["name"]
                if folder.is_dir():
                    self.refresh_card(folder)
                    entry["sha256"] = skill_framework.content_hash(folder)
        self.manifest.write_text(json.dumps({"schema_version": 2, "skills": self.entries}))

    def run_cli(self, *args, install=True):
        command = [sys.executable, str(SCRIPT), "--root", str(self.root)]
        if install:
            command += ["--install-dir", str(self.install)]
        return subprocess.run([*command, *args], text=True, capture_output=True)

    def issues(self):
        return self.run_cli("validate").stdout

    # --- layout -----------------------------------------------------------

    def test_validate_accepts_fixture(self):
        result = self.run_cli("validate")
        self.assertEqual(result.returncode, 0, result.stdout)

    def test_validate_rejects_source_outside_its_group_folder(self):
        self.entries[0]["group"] = "operations"
        self.write_manifest()
        self.assertIn("one: source must be skills/operations/one/SKILL.md", self.issues())

    def test_validate_rejects_skill_folder_not_in_manifest_and_legacy_file(self):
        extra = self.source / "analysis/three/SKILL.md"
        extra.parent.mkdir()
        extra.write_text("---\nname: three\ndescription: Good\n---\n## Referências\n")
        (self.source / "analysis/old-skill.md").write_text("x")
        out = self.issues()
        self.assertIn("source not in manifest: analysis/three/SKILL.md", out)
        self.assertIn("legacy source file: analysis/old-skill.md", out)

    def test_validate_rejects_duplicate_name_and_invalid_yaml(self):
        self.entries[1]["name"] = "one"
        self.write_manifest()
        self.assertIn("duplicate name: one", self.issues())
        self.entries[1]["name"] = "two"
        self.one.write_text("---\nname: [\n---\n# Bad\n")
        self.write_manifest()
        self.assertIn("invalid YAML", self.issues())

    def test_validate_rejects_file_reference_and_broken_local_link(self):
        self.one.write_text(self.one.read_text() + "\nSee `two-skill.md`.\n[guide](missing.md)\n")
        self.write_manifest()
        out = self.issues()
        self.assertIn("one: file reference two-skill.md: cite the skill slug instead", out)
        self.assertIn("one: broken local link: missing.md", out)

    def test_validate_checks_links_inside_resource_files(self):
        resource = self.one.parent / "commands.md"
        resource.write_text("[other](nowhere.md)\n")
        self.one.write_text(self.one.read_text() + "\n[commands](commands.md)\n")
        self.write_manifest()
        self.assertIn("one/commands.md: broken local link: nowhere.md", self.issues())

    def test_validate_rejects_machine_specific_references_in_skill_and_resources(self):
        self.one.write_text(self.one.read_text() + "\nRode com `ssh kali-vm nmap` conforme `instrucoes.md`.\n")
        (self.one.parent / "cmds.md").write_text("Veja /home/alguem/tools e ./vpn.sh status\n")
        self.write_manifest()
        out = self.issues()
        self.assertIn("one: machine-specific reference: kali-vm (belongs in docs/environment.md)", out)
        self.assertIn("one: machine-specific reference: instrucoes.md", out)
        self.assertIn("one/cmds.md: machine-specific reference: /home/a", out)
        self.assertIn("one/cmds.md: machine-specific reference: vpn.sh", out)

    def test_validate_accepts_generic_environment_wording(self):
        self.one.write_text(self.one.read_text() + "\nRode em VM descartável; veja `docs/environment.md`. Sistema: Kali Rolling.\n")
        self.write_manifest()
        self.assertEqual(self.run_cli("validate").returncode, 0)

    # --- routing metadata -------------------------------------------------

    def test_validate_rejects_slug_split_by_folded_yaml(self):
        self.one.write_text(self.one.read_text().replace("first task.", "first task; next is crash- analysis."))
        self.write_manifest()
        self.assertIn("one: broken slug in description: crash- analysis", self.issues())

    def test_validate_rejects_generic_and_repeated_precedence(self):
        self.entries[0]["precedence"] = "Usar quando a descricao desta disciplina corresponder ao artefato e fase."
        self.write_manifest()
        self.assertIn("one: generic precedence", self.issues())
        self.entries[0]["precedence"] = self.entries[1]["precedence"]
        self.write_manifest()
        self.assertIn("two: generic precedence", self.issues())

    def test_validate_requires_every_skill_in_routing_doc(self):
        (self.root / "docs").mkdir()
        (self.root / "docs/skill-routing.md").write_text("| x | `one` | y |\n")
        out = self.issues()
        self.assertIn("two: missing from docs/skill-routing.md", out)
        self.assertNotIn("one: missing from", out)

    # --- evaluation cases -------------------------------------------------

    def write_cases(self, cases):
        evals = self.source / "evals"
        evals.mkdir(exist_ok=True)
        (evals / "routing-cases.json").write_text(json.dumps({"schema_version": 2, "cases": cases}))

    def case(self, name, expect, kind="positive", **extra):
        return {"name": name, "expect": expect, "kind": kind, "query": "A realistic task",
                "success_signal": "A useful result", **extra}

    def test_validate_rejects_eval_case_with_unknown_skill(self):
        self.write_cases([self.case("candidate", "unknown")])
        self.assertIn("unknown expected skill: unknown", self.issues())

    def test_validate_requires_positive_and_near_miss_case_per_skill(self):
        self.write_cases([self.case("a", "one")])
        out = self.issues()
        self.assertNotIn("one: needs a positive routing case", out)
        self.assertIn("one: needs a near-miss routing case", out)
        self.assertIn("two: needs a positive routing case", out)
        self.assertIn("two: needs a near-miss routing case", out)
        self.write_cases([self.case("a", "one"), self.case("b", "two"),
                          self.case("c", "one", kind="near-miss", **{"not": "two"})])
        self.assertEqual(self.run_cli("validate").returncode, 0)

    def test_validate_rejects_near_miss_without_not(self):
        self.write_cases([self.case("c", "one", kind="near-miss")])
        self.assertIn("invalid evaluation case: c", self.issues())

    # --- revision stamp ---------------------------------------------------

    def test_validate_rejects_content_changed_without_stamp(self):
        self.one.write_text(self.one.read_text() + "\nmore\n")
        self.assertIn("one: content changed since revision 2026-11-25 (run: stamp one)", self.issues())

    def test_resource_file_change_also_requires_stamp(self):
        (self.one.parent / "extra.md").write_text("new resource\n")
        self.assertIn("one: content changed since revision", self.issues())

    def test_stamp_updates_hash_and_revision(self):
        self.one.write_text(self.one.read_text() + "\nmore\n")
        result = self.run_cli("stamp", "one")
        self.assertEqual(result.returncode, 0, result.stdout)
        entries = {e["name"]: e for e in json.loads(self.manifest.read_text())["skills"]}
        self.assertEqual(entries["one"]["revision"], datetime.date.today().isoformat())
        self.assertEqual(entries["two"]["revision"], "2026-11-25")
        self.assertEqual(self.run_cli("validate").returncode, 0)

    def test_stamp_keep_revision_only_refreshes_hash(self):
        self.one.write_text(self.one.read_text() + "\nmore\n")
        self.assertEqual(self.run_cli("stamp", "--keep-revision").returncode, 0)
        entries = {e["name"]: e for e in json.loads(self.manifest.read_text())["skills"]}
        self.assertEqual(entries["one"]["revision"], "2026-11-25")

    def test_stale_lists_skills_older_than_threshold(self):
        self.entries[0]["revision"] = datetime.date.today().isoformat()
        self.write_manifest()
        result = self.run_cli("stale", "--days", "0")
        self.assertEqual(result.returncode, 0)
        self.assertIn("stale: two (revision 2026-11-25)", result.stdout)
        self.assertNotIn("stale: one", result.stdout)

    # --- skill card -------------------------------------------------------

    def card_of(self, skill):
        return json.loads((skill.parent / "card.json").read_text())

    def test_validate_flags_missing_card(self):
        (self.one.parent / "card.json").unlink()
        self.write_manifest()
        for args in (("validate",), ("validate", "--target")):
            result = self.run_cli(*args)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("one: missing card.json", result.stdout)
            self.assertNotIn("two: missing card.json", result.stdout)

    def test_stamp_refreshes_card_hash(self):
        before = self.card_of(self.one)["sha256_skill"]
        self.one.write_text(self.one.read_text() + "\nmore\n")
        result = self.run_cli("stamp", "one")
        self.assertEqual(result.returncode, 0, result.stdout)
        after = self.card_of(self.one)["sha256_skill"]
        self.assertNotEqual(after, before)
        self.assertEqual(after, card_check.card_sha256_of_skill(self.one))
        entries = {e["name"]: e for e in json.loads(self.manifest.read_text())["skills"]}
        self.assertEqual(entries["one"]["sha256"], skill_framework.content_hash(self.one.parent))
        self.assertEqual(self.run_cli("validate").returncode, 0)

    def test_stamp_leaves_card_of_unnamed_skill_alone(self):
        self.two.write_text(self.two.read_text() + "\nmore\n")
        before = self.card_of(self.two)
        self.run_cli("stamp", "one")
        self.assertEqual(self.card_of(self.two), before)

    def test_validate_flags_card_hash_mismatch(self):
        self.one.write_text(self.one.read_text() + "\nmore\n")
        self.assertEqual(self.run_cli("stamp", "one").returncode, 0)
        self.one.write_text(self.one.read_text() + "\nedited after stamp\n")
        result = self.run_cli("validate")
        self.assertNotEqual(result.returncode, 0)
        self.assertRegex(result.stdout, r"one: card\.json: .*hash")
        self.assertNotIn("two: card.json", result.stdout)

    def test_validate_reports_card_errors_from_card_check(self):
        card = self.card_of(self.one)
        del card["gates"]
        card["next"] = [{"when": "x", "skill": "ghost"}]
        (self.one.parent / "card.json").write_text(json.dumps(card))
        self.write_manifest()
        out = self.issues()
        self.assertIn("one: card.json: gates", out)
        self.assertIn("one: card.json: next: skill desconhecida 'ghost'", out)
        (self.one.parent / "card.json").write_text("{")
        self.assertIn("one: card.json ilegível", self.issues())

    def run_verify(self, failing=""):
        """Run a copy of verify.sh against a python3 stand-in that records each call."""
        tools, fake = self.root / "tools", Path(self.tmp.name) / "bin"
        tools.mkdir()
        fake.mkdir()
        (tools / "verify.sh").write_text((PROJECT / "tools/verify.sh").read_text())
        log = fake / "calls.log"
        stub = fake / "python3"
        stub.write_text(f'#!/bin/sh\necho "$*" >> "{log}"\ncase "$*" in *"{failing or "@none@"}"*) exit 3;; esac\n')
        stub.chmod(0o755)
        env = {**os.environ, "PATH": f"{fake}{os.pathsep}{os.environ['PATH']}"}
        result = subprocess.run(["bash", str(tools / "verify.sh")], text=True, capture_output=True, env=env)
        return result, log.read_text().splitlines()

    def test_verify_script_runs_card_check_and_ends_with_ok_line(self):
        result, calls = self.run_verify()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("tools/card_check.py", calls)
        self.assertEqual(result.stdout.splitlines()[-1], "OK: catálogo verificado")

    def test_verify_script_fails_when_card_check_fails(self):
        result, calls = self.run_verify(failing="card_check.py")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(calls[-1], "tools/card_check.py")
        self.assertNotIn("OK: catálogo verificado", result.stdout)

    # --- section contract -------------------------------------------------

    def test_contract_v1_requires_sections(self):
        self.entries[0]["contract"] = "v1"
        self.write_manifest()
        out = self.issues()
        for title in ("Quando usar e quando não usar", "Entrada exigida", "Critério de saída", "Próxima skill"):
            self.assertIn(f"one: contract v1 missing section: {title}", out)
        self.one.write_text("---\nname: one\ndescription: Use for the first task.\n---\n# One\n" + V1_BODY)
        self.write_manifest()
        self.assertEqual(self.run_cli("validate").returncode, 0)

    def test_contract_v1_requires_verification_status_when_skill_has_commands(self):
        self.entries[0]["contract"] = "v1"
        head = "---\nname: one\ndescription: Use for the first task.\n---\n# One\n```\nnmap -sV\n```\n"
        self.one.write_text(head + V1_BODY)
        self.write_manifest()
        self.assertIn("one: contract v1 missing verification status", self.issues())
        self.one.write_text(head + "Comandos conferido em 2026-11-26.\n" + V1_BODY)
        self.write_manifest()
        self.assertEqual(self.run_cli("validate").returncode, 0)

    # --- contract v2 ---------------------------------------------------------

    V2_HEAD = "---\nname: one\ndescription: Use for the first task.\n---\n# One\n"
    V2_BODY = (
        "## Quando usar e quando não usar\nx\n## Entrada exigida\nx\n## Fluxo de decisão\n1. x\n"
        "## Critério de saída\nx\n## Próxima skill\n- `two`\n## Referências\n- Source\n"
    )

    def v2(self, body=None, head=None):
        self.entries[0]["contract"] = "v2"
        self.one.write_text((head or self.V2_HEAD) + (body or self.V2_BODY))
        self.write_manifest()
        return self.issues()

    def test_contract_v2_accepts_minimal_skill(self):
        self.assertNotIn("contract v2", self.v2())

    def test_contract_v2_limits_bytes_and_prose_line_length(self):
        out = self.v2(self.V2_BODY + "y" * 401 + "\n| " + "t" * 500 + " |\n```\n" + "c" * 500 + "\n```\nEstado de verificação (2026-11-27): conferido.\n")
        self.assertEqual(out.count("characters, limit 400"), 1, out)
        out = self.v2(self.V2_BODY + ("palavra " * 40 + "\n") * 80)
        self.assertIn("one: contract v2: SKILL.md has", out)

    def test_contract_v2_requires_early_decision_flow(self):
        late = self.V2_BODY.replace("## Fluxo de decisão\n1. x\n", "") + "x\n" * 90 + "## Fluxo de decisão\n1. x\n"
        self.assertIn("section 'Fluxo de decisão' must start by line 80", self.v2(late))

    def test_contract_v2_requires_dated_verification_state(self):
        body = self.V2_BODY + "```\nls\n```\nComandos conferido.\n"
        self.assertIn("'Estado de verificação' needs a date", self.v2(body))
        self.assertNotIn("needs a date", self.v2(body + "**Estado de verificação (2026-11-27).** conferido.\n"))

    def test_contract_v2_next_skill_must_cover_routing_passages(self):
        (self.root / "docs").mkdir()
        (self.root / "docs/skill-routing.md").write_text(
            "| Entrada | Primeira skill | Passagem |\n|---|---|---|\n| a | `one` | `two` se x |\n| b | `two` | fim |\n"
        )
        self.assertNotIn("lacks routing passage", self.v2())
        self.assertIn("one: contract v2: Próxima skill lacks routing passage: two",
                      self.v2(self.V2_BODY.replace("- `two`", "- fim")))

    def test_contract_v2_rejects_numbered_section_of_another_skill_and_build_provenance(self):
        out = self.v2(self.V2_BODY + "Veja `two`, seção 8.\nCitado conforme o design.\n")
        self.assertIn("cite a section of two by title", out)
        self.assertIn("build provenance in text: conforme o design", out)

    def test_contract_v2_checks_resources(self):
        paragraph = "Esta regra aparece igual no corpo e no recurso e por isso tem de morar em um lugar só, não em dois arquivos.\n"
        resource = self.one.parent / "extra.md"
        resource.write_text("# Extra\n" + paragraph)
        out = self.v2(self.V2_BODY + paragraph)
        self.assertIn("one: contract v2: resource not cited in SKILL.md: extra.md", out)
        self.assertIn("one/extra.md: contract v2: repeats a paragraph of SKILL.md", out)
        resource.write_text("# Extra\n" + "linha de recurso\n" * 1200)
        self.assertIn("one/extra.md: contract v2: 20", self.v2(self.V2_BODY + "Abra [extra.md](extra.md).\n"))

    def test_origin_terms_file_blocks_listed_names_in_any_contract(self):
        self.one.write_text(self.one.read_text() + "Baseado no ProjetoAlheio.\n")
        self.write_manifest()
        self.assertNotIn("origin term", self.issues())
        (self.root / ".origin-terms").write_text("# local\nprojetoalheio\n")
        self.assertIn("one: origin term: ProjetoAlheio", self.issues())

    # --- manifest fields: findings, routing, description limits ---------------

    def set_description(self, text):
        body = self.one.read_text().split("---", 2)
        frontmatter = yaml.safe_load(body[1])
        self.one.write_text("---" + body[1].replace(frontmatter["description"], text) + "---" + body[2])

    def test_description_over_default_limit_fails(self):
        self.set_description("x" * 221)
        self.write_manifest()
        self.assertIn("one: description has 221 characters, limit 220", self.issues())

    def test_description_max_override_accepts(self):
        self.set_description("x" * 221)
        self.entries[0]["description_max"] = 260
        self.write_manifest()
        self.assertNotIn("characters, limit", self.issues())
        self.set_description("x" * 261)
        self.write_manifest()
        self.assertIn("description has 261 characters, limit 260", self.issues())

    def test_total_descriptions_ceiling(self):
        _, _, ok = skill_framework.validate(self.root, self.manifest)
        self.assertEqual(ok, [])
        with mock.patch.object(skill_framework, "DESCRIPTIONS_TOTAL_MAX", 40):
            _, _, issues = skill_framework.validate(self.root, self.manifest)
        self.assertIn("descriptions total 47 characters, limit 40", "\n".join(issues))

    def test_emits_findings_requires_reviewer_section(self):
        self.entries[0]["emits_findings"] = True
        self.write_manifest()
        self.assertIn("one: emits_findings requires section 'O que o revisor exige'", self.issues())
        self.one.write_text(self.one.read_text().replace("## Referências", "## O que o revisor exige\nx\n## Referências"))
        self.write_manifest()
        self.assertNotIn("emits_findings", self.issues())

    def test_emits_findings_false_needs_no_section(self):
        self.entries[0]["emits_findings"] = False
        self.write_manifest()
        self.assertNotIn("emits_findings", self.issues())

    def test_invalid_routed_by_fails(self):
        self.entries[0]["routed_by"] = "magic"
        self.write_manifest()
        self.assertIn("one: invalid routed_by: magic", self.issues())
        for value in ("signal", "artifact"):
            self.entries[0]["routed_by"] = value
            self.write_manifest()
            self.assertNotIn("invalid routed_by", self.issues())

    def test_non_bool_emits_findings_fails(self):
        self.entries[0]["emits_findings"] = "yes"
        self.write_manifest()
        self.assertIn("one: invalid emits_findings: yes", self.issues())

    def test_invalid_description_max_fails(self):
        for value in (0, -5, "260", True):
            self.entries[0]["description_max"] = value
            self.write_manifest()
            self.assertIn(f"one: invalid description_max: {value}", self.issues())

    # --- routing map ----------------------------------------------------------

    def write_map(self, entries, **extra):
        data = {"schema_version": 1, "tiers": {"padrao": "sonnet"}, "phases": ["exploracao"], "entries": entries}
        data.update(extra)
        (self.source / "routing-map.json").write_text(json.dumps(data))

    def map_entry(self, **fields):
        entry = {"signal": "sinal-a", "observe": "Fato observado", "skill": "one", "tier": "padrao",
                 "phase": "exploracao"}
        entry.update(fields)
        return entry

    def test_map_with_unknown_skill_fails(self):
        self.write_map([self.map_entry(skill="ghost")])
        self.assertIn("routing-map: unknown skill: ghost", self.issues())

    def test_map_with_unknown_tier_fails(self):
        self.write_map([self.map_entry(tier="gigante")])
        self.assertIn("routing-map: unknown tier: gigante", self.issues())

    def test_map_with_unknown_phase_fails(self):
        self.write_map([self.map_entry(phase="limbo")])
        self.assertIn("routing-map: unknown phase: limbo", self.issues())

    def test_map_with_repeated_pair_fails(self):
        self.write_map([self.map_entry(), self.map_entry()])
        self.assertIn("routing-map: duplicate entry: sinal-a/one", self.issues())

    def test_signal_routed_skill_without_entry_fails(self):
        self.entries[0]["routed_by"] = "signal"
        self.write_manifest()
        self.write_map([self.map_entry(skill="two")])
        self.assertIn("one: routed_by signal without routing-map entry", self.issues())
        self.write_map([self.map_entry(skill="one")])
        self.assertNotIn("routing-map", self.issues())

    def test_validate_passes_without_map_file(self):
        self.assertNotIn("routing-map", self.issues())
        self.entries[0]["routed_by"] = "signal"
        self.write_manifest()
        self.assertIn("one: routed_by signal without routing-map entry", self.issues())

    def test_valid_map_passes(self):
        self.write_map([self.map_entry()])
        self.assertEqual(self.run_cli("validate").returncode, 0, self.issues())

    def test_target_lists_skill_without_new_fields(self):
        out = self.run_cli("validate", "--target").stdout
        self.assertIn("one: missing emits_findings", out)
        self.assertIn("one: missing routed_by", out)
        self.entries[0].update(emits_findings=False, routed_by="signal")
        self.write_manifest()
        out = self.run_cli("validate", "--target").stdout
        self.assertNotIn("one: missing emits_findings", out)
        self.assertNotIn("one: missing routed_by", out)

    def test_validate_passes_without_new_fields(self):
        out = self.issues()
        self.assertNotIn("emits_findings", out)
        self.assertNotIn("routed_by", out)

    def test_legacy_contract_skips_section_check(self):
        self.one.write_text(self.one.read_text() + "\n[self](SKILL.md)\n")
        self.write_manifest()
        self.assertNotIn("contract v1", self.issues())

    def test_target_flag_previews_contract_v1_for_every_skill(self):
        out = self.run_cli("validate", "--target").stdout
        self.assertIn("one: contract v1 missing section: Entrada exigida", out)
        self.assertIn("two: contract v1 missing section: Entrada exigida", out)

    # --- index ------------------------------------------------------------

    def test_index_lists_every_skill_by_group_and_validate_flags_stale_index(self):
        self.assertEqual(self.run_cli("index").returncode, 0)
        index = (self.source / "README.md").read_text()
        self.assertIn("## analysis", index)
        self.assertIn("| [`one`](analysis/one/SKILL.md) | Use for the first task. |", index)
        self.assertIn("| [`two`](operations/two/SKILL.md) | Use for the second task. |", index)
        self.assertEqual(self.run_cli("validate").returncode, 0)
        self.one.write_text(self.one.read_text().replace("first task", "changed task"))
        self.write_manifest()
        self.assertIn("stale index", self.issues())

    # --- links ------------------------------------------------------------

    def test_check_reports_missing_then_sync_links_and_is_idempotent(self):
        missing = self.run_cli("check")
        self.assertNotEqual(missing.returncode, 0)
        self.assertIn("missing", missing.stdout)
        self.assertEqual(self.run_cli("sync").returncode, 0)
        link = self.install / "one"
        self.assertTrue(link.is_symlink())
        self.assertEqual(os.readlink(link), "../../skills/analysis/one")
        self.assertEqual((link / "SKILL.md").read_text(), self.one.read_text())
        self.assertEqual(self.run_cli("check").returncode, 0)
        second = self.run_cli("sync")
        self.assertEqual(second.returncode, 0)
        self.assertNotIn("linked", second.stdout)

    def test_edit_through_one_agent_folder_is_seen_by_the_other(self):
        agents = self.root / ".agents/skills"
        self.manifest.write_text(json.dumps({
            "schema_version": 2, "install_dirs": [".claude/skills", ".agents/skills"], "skills": self.entries}))
        self.assertEqual(self.run_cli("sync", install=False).returncode, 0)
        (agents / "one/SKILL.md").write_text(self.one.read_text() + "\nedited by the other agent\n")
        self.assertIn("edited by the other agent", (self.install / "one/SKILL.md").read_text())
        self.assertIn("edited by the other agent", self.one.read_text())

    def test_sync_leaves_claude_and_agents_dirs_intact(self):
        agents = self.root / ".agents/skills"
        self.manifest.write_text(json.dumps({
            "schema_version": 2, "install_dirs": [".claude/skills", ".agents/skills"], "skills": self.entries}))
        self.assertEqual(self.run_cli("sync", install=False).returncode, 0)
        self.assertFalse((self.root / skill_framework.PLUGIN_SKILLS).exists())

        def links():
            return {str(path.relative_to(self.root)): os.readlink(path)
                    for folder in (self.install, agents) for path in folder.iterdir()}

        before = links()
        self.assertEqual(len(before), 4)
        (self.root / ".claude-plugin").mkdir()
        (self.root / ".claude-plugin/plugin.json").write_text(json.dumps({"name": "fixture"}))
        missing = self.run_cli("check", install=False)
        self.assertNotEqual(missing.returncode, 0)
        self.assertIn(f"missing: {self.root / skill_framework.PLUGIN_SKILLS / 'one'}", missing.stdout)
        self.assertEqual(self.run_cli("sync", install=False).returncode, 0)
        self.assertEqual(links(), before)
        plugin = self.root / skill_framework.PLUGIN_SKILLS
        self.assertEqual(sorted(path.name for path in plugin.iterdir()), ["one", "two"])
        self.assertEqual(os.readlink(plugin / "one"), "../../skills/analysis/one")
        self.assertEqual(self.run_cli("check", install=False).returncode, 0)
        self.assertNotIn("linked", self.run_cli("sync", install=False).stdout)

    def test_install_dir_override_and_global_skip_the_plugin_dir(self):
        (self.root / ".claude-plugin").mkdir()
        (self.root / ".claude-plugin/plugin.json").write_text(json.dumps({"name": "fixture"}))
        self.assertEqual(self.run_cli("sync").returncode, 0)
        home = Path(self.tmp.name) / "home"
        home.mkdir()
        command = [sys.executable, str(SCRIPT), "--root", str(self.root), "--global", "sync"]
        result = subprocess.run(command, text=True, capture_output=True, env={**os.environ, "HOME": str(home)})
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertFalse((self.root / skill_framework.PLUGIN_SKILLS).exists())

    def test_sync_refuses_to_replace_copy_without_flag(self):
        copy = self.install / "one"
        copy.mkdir(parents=True)
        (copy / "SKILL.md").write_text("old copy")
        self.assertIn("copy, not link", self.run_cli("check").stdout)
        refused = self.run_cli("sync")
        self.assertNotEqual(refused.returncode, 0)
        self.assertEqual((copy / "SKILL.md").read_text(), "old copy")
        self.assertEqual(self.run_cli("sync", "--replace-copies").returncode, 0)
        self.assertTrue(copy.is_symlink())

    def test_sync_fixes_wrong_link_and_prunes_orphan_link(self):
        self.install.mkdir(parents=True)
        (self.install / "one").symlink_to("../../skills/operations/two")
        gone = self.source / "analysis/gone"
        (self.install / "gone").symlink_to("../../skills/analysis/gone")
        check = self.run_cli("check")
        self.assertIn("wrong link", check.stdout)
        self.assertIn("orphan", check.stdout)
        self.assertEqual(self.run_cli("sync").returncode, 0)
        self.assertEqual((self.install / "one").resolve(), self.one.parent.resolve())
        self.assertFalse((self.install / "gone").is_symlink())
        self.assertFalse(gone.exists())

    def test_prune_ignores_unmanaged_directories_and_foreign_links(self):
        outside = Path(self.tmp.name) / "elsewhere"
        outside.mkdir()
        (outside / "SKILL.md").write_text("keep me")
        self.install.mkdir(parents=True)
        (self.install / "alheia").mkdir()
        (self.install / "externa").symlink_to(outside)
        self.assertEqual(self.run_cli("sync").returncode, 0)
        self.assertTrue((self.install / "alheia").is_dir())
        self.assertTrue((self.install / "externa").is_symlink())
        self.assertEqual((outside / "SKILL.md").read_text(), "keep me")
        self.assertEqual(self.run_cli("check").returncode, 0)

    def test_global_links_user_folders_of_both_agents_with_absolute_targets(self):
        home = Path(self.tmp.name) / "home"
        (home / ".claude/skills/synced").mkdir(parents=True)
        command = [sys.executable, str(SCRIPT), "--root", str(self.root), "--global"]
        env = {**os.environ, "HOME": str(home)}
        missing = subprocess.run([*command, "check"], text=True, capture_output=True, env=env)
        self.assertNotEqual(missing.returncode, 0)
        result = subprocess.run([*command, "sync"], text=True, capture_output=True, env=env)
        self.assertEqual(result.returncode, 0, result.stdout)
        for folder in (".claude/skills", ".agents/skills"):
            link = home / folder / "one"
            self.assertTrue(os.path.isabs(os.readlink(link)), folder)
            self.assertEqual(link.resolve(), self.one.parent.resolve())
        self.assertTrue((home / ".claude/skills/synced").is_dir())
        self.assertFalse((self.root / ".claude").exists())
        again = subprocess.run([*command, "check"], text=True, capture_output=True, env=env)
        self.assertEqual(again.returncode, 0, again.stdout)

    def test_check_without_install_dirs_fails_instead_of_touching_home(self):
        result = self.run_cli("check", install=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("no install_dirs", result.stdout)


    # --- agents -----------------------------------------------------------

    def write_agent(self, name, description="Use para um papel de teste.", body="Corpo do agente.\n", front=True):
        folder = self.root / "agents"
        folder.mkdir(exist_ok=True)
        path = folder / f"{name}.md"
        header = f"---\nname: {name}\ndescription: {description}\nmodel: sonnet\n---\n" if front else ""
        path.write_text(header + body)
        return path

    def with_agent_dirs(self):
        self.manifest.write_text(json.dumps({
            "schema_version": 2, "agent_install_dirs": [".claude/agents"], "skills": self.entries}))

    def test_sync_links_agents(self):
        self.with_agent_dirs()
        source = self.write_agent("papel")
        self.assertEqual(self.run_cli("sync").returncode, 0)
        link = self.root / ".claude/agents/papel.md"
        self.assertTrue(link.is_symlink())
        self.assertEqual(os.readlink(link), "../../agents/papel.md")
        self.assertEqual(link.read_text(), source.read_text())
        self.assertEqual(self.run_cli("check").returncode, 0)
        self.assertNotIn("linked", self.run_cli("sync").stdout)

    def test_check_reports_missing_agent_link(self):
        self.with_agent_dirs()
        self.assertEqual(self.run_cli("sync").returncode, 0)
        self.write_agent("papel")
        check = self.run_cli("check")
        self.assertNotEqual(check.returncode, 0)
        self.assertIn("missing", check.stdout)
        self.assertIn("papel.md", check.stdout)

    def test_sync_removes_orphan_agent_link(self):
        self.with_agent_dirs()
        self.write_agent("papel")
        install = self.root / ".claude/agents"
        install.mkdir(parents=True)
        (install / "antigo.md").symlink_to("../../agents/antigo.md")
        (install / "proprio.md").write_text("agente do usuário")
        self.assertIn("orphan", self.run_cli("check").stdout)
        self.assertEqual(self.run_cli("sync").returncode, 0)
        self.assertFalse((install / "antigo.md").is_symlink())
        self.assertTrue((install / "papel.md").is_symlink())
        self.assertEqual((install / "proprio.md").read_text(), "agente do usuário")

    def test_global_links_agents_in_user_folder(self):
        self.write_agent("papel")
        home = Path(self.tmp.name) / "home"
        home.mkdir()
        command = [sys.executable, str(SCRIPT), "--root", str(self.root), "--global"]
        env = {**os.environ, "HOME": str(home)}
        result = subprocess.run([*command, "sync"], text=True, capture_output=True, env=env)
        self.assertEqual(result.returncode, 0, result.stdout)
        link = home / ".claude/agents/papel.md"
        self.assertTrue(os.path.isabs(os.readlink(link)))
        self.assertEqual(link.resolve(), (self.root / "agents/papel.md").resolve())
        self.assertFalse((self.root / ".claude").exists())

    def test_agent_name_must_match_filename(self):
        path = self.write_agent("papel")
        path.write_text(path.read_text().replace("name: papel", "name: outro"))
        self.assertIn("agents/papel.md: name does not match file name", self.issues())
        self.write_agent("sem-frontmatter", front=False)
        self.assertIn("agents/sem-frontmatter.md: missing frontmatter", self.issues())

    def test_agent_machine_specific_text_fails(self):
        self.write_agent("papel", body="Rode pelo mcp__kali__run.\n")
        self.assertIn("agents/papel.md: machine-specific reference: mcp__", self.issues())
        (self.root / ".origin-terms").write_text("# local\nproibido\n")
        self.write_agent("papel", body="Como o Proibido faz.\n")
        self.assertIn("agents/papel.md: origin term: Proibido", self.issues())

    def test_agent_description_limit(self):
        self.write_agent("papel", description="x" * 220)
        self.assertEqual(self.run_cli("validate").returncode, 0, self.issues())
        self.write_agent("papel", description="x" * 221)
        self.assertIn("agents/papel.md: description has 221 characters, limit 220", self.issues())
        self.write_agent("papel", description="''")
        self.assertIn("agents/papel.md: empty description", self.issues())

    def test_validate_passes_without_agents_dir(self):
        self.with_agent_dirs()
        self.assertFalse((self.root / "agents").exists())
        self.assertEqual(self.run_cli("validate").returncode, 0, self.issues())
        self.assertEqual(self.run_cli("sync").returncode, 0)
        self.assertEqual(self.run_cli("check").returncode, 0)

    # --- real catalog ---------------------------------------------------

    def test_catalog_descriptions_fit_discovery_budget(self):
        catalog = json.loads((PROJECT / "skills/manifest.json").read_text())
        descriptions = []
        for entry in catalog["skills"]:
            body = (PROJECT / "skills" / entry["group"] / entry["name"] / "SKILL.md").read_text()
            descriptions.append(yaml.safe_load(body.split("---", 2)[1])["description"])
        self.assertLessEqual(max(map(len, descriptions)), 350)
        # Budget set at 8000 characters for 37 skills; it scales with the catalog (216 per skill).
        self.assertLessEqual(sum(map(len, descriptions)) / len(descriptions), 216)

    def test_investigation_group_is_complete(self):
        catalog = json.loads((PROJECT / "skills/manifest.json").read_text())
        names = {e["name"] for e in catalog["skills"] if e["group"] == "investigation"}
        self.assertEqual(names, INVESTIGATION)

    def test_investigation_skills_carry_case_gates(self):
        catalog = json.loads((PROJECT / "skills/manifest.json").read_text())
        entries = [e for e in catalog["skills"] if e["group"] == "investigation"]
        self.assertTrue(entries)
        for entry in entries:
            body = (PROJECT / "skills" / entry["group"] / entry["name"] / "SKILL.md").read_text()
            for needle in ("docs/investigation-case.md", "cases/<id>/case.md", "## Entrada exigida",
                           "## Fluxo de decisão", "## Critério de saída", "## Próxima skill"):
                self.assertIn(needle, body, entry["name"])

    def test_catalog_has_no_legacy_contract_and_no_size_exception(self):
        for entry in json.loads((PROJECT / "skills/manifest.json").read_text())["skills"]:
            self.assertEqual(entry["contract"], "v2", entry["name"])
            self.assertLessEqual(entry["max_lines"], 500, entry["name"])

    def test_catalog_routing_cases_cover_each_skill_from_both_sides(self):
        cases = json.loads((PROJECT / "skills/evals/routing-cases.json").read_text())["cases"]
        for entry in json.loads((PROJECT / "skills/manifest.json").read_text())["skills"]:
            name = entry["name"]
            positives = [case for case in cases if case["kind"] == "positive" and case["expect"] == name]
            self.assertGreaterEqual(len(positives), 2, f"{name}: needs two positive cases")
            self.assertTrue(any(case.get("not") == name for case in cases), f"{name}: never the wrong answer of a near-miss")

    def test_real_catalog_validates_and_links_are_in_place(self):
        result = subprocess.run([sys.executable, str(SCRIPT), "check"], text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stdout)


if __name__ == "__main__":
    unittest.main()
