#!/usr/bin/env python3
"""Validate, index, link and stamp the pentest skill catalog.

Source of truth: skills/manifest.json and skills/<group>/<name>/SKILL.md.
Install directories (.claude/skills, .agents/skills) hold one symlink per
skill pointing at the source folder, so every agent reads the same files.
Subagent definitions live in agents/<name>.md and are linked the same way
into agent_install_dirs (.claude/agents).
When .claude-plugin/plugin.json exists, check and sync also keep plugin/skills,
the flat link folder the plugin manifest names.
"""

import argparse
import datetime
import hashlib
import json
import os
import re
import shutil
from pathlib import Path
from urllib.parse import unquote

import yaml

import card_check
import routing_map


INDEX = "skills/README.md"
GLOBAL_INSTALL_DIRS = (".claude/skills", ".agents/skills")
GLOBAL_AGENT_DIRS = (".claude/agents",)
PLUGIN_MANIFEST = ".claude-plugin/plugin.json"
PLUGIN_SKILLS = "plugin/skills"  # flat links the plugin manifest names; skills/ itself is nested by group
AGENTS = "agents"
ROUTING_DOC = "docs/skill-routing.md"
EVALS = "skills/evals/routing-cases.json"
ROUTING_MAP = "skills/routing-map.json"
CARD = "card.json"
NAME = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
LEGACY_REFERENCE = re.compile(r"`(?:[a-z0-9/-]*/)?([a-z0-9-]+-skill\.md)`")
MARKDOWN_LINK = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
# Skills must run on any Linux; the one place for machine details is docs/environment.md.
MACHINE_SPECIFIC = re.compile(
    r"instrucoes\.md|kali-vm|/home/[a-z]|mcp__|\bvpn\.sh|VM Kali|VM de apoio|\.mcp\.json",
    re.IGNORECASE,
)
BROKEN_SLUG = re.compile(r"[a-z0-9]+- [a-z0-9]+")
GENERIC_PRECEDENCE = "Usar quando a descricao desta disciplina"
CONTRACTS = ("v2", "v1", "legacy")
CONTRACT_SECTIONS = (
    "Quando usar e quando não usar",
    "Entrada exigida",
    "Critério de saída",
    "Próxima skill",
    "Referências",
)
VERIFICATION_WORDS = ("executado", "conferido", "não verificado")
# Contract v2: size is measured in bytes and line length, the decision comes first,
# a rule lives in one file only, and handoffs match the routing table.
V2_MAX_BYTES = 24000
V2_MAX_LINE = 400
V2_MAX_RESOURCE_BYTES = 16000
V2_FLOW_BY_LINE = 80
V2_DUPLICATE_MIN = 100
FLOW_HEADING = re.compile(r"^##\s+(?:\d+\.\s*)?Fluxo de decisão", re.IGNORECASE)
VERIFICATION_STATE = re.compile(r"Estado de verificação[^\n]{0,200}?\d{4}-\d{2}-\d{2}", re.IGNORECASE)
NEXT_SECTION = re.compile(r"^##\s+(?:\d+\.\s*)?Próxima skill.*?\n(.*?)(?=^##\s|\Z)", re.MULTILINE | re.DOTALL | re.IGNORECASE)
SLUG = re.compile(r"`([a-z0-9*-]+)`")
BUILD_PROVENANCE = re.compile(r"conforme o design|design do grupo|fora deste guia", re.IGNORECASE)
ORIGIN_TERMS = ".origin-terms"
# Descriptions are always in the agents' context: each one and their sum are capped.
DESCRIPTION_MAX = 220
DESCRIPTIONS_TOTAL_MAX = 12800
ROUTED_BY = ("signal", "artifact")
REVIEWER_HEADING = re.compile(r"^##\s+(?:\d+\.\s*)?O que o revisor exige", re.IGNORECASE | re.MULTILINE)


def prose_lines(text: str) -> list[tuple[int, str]]:
    """Numbered lines outside code fences and tables."""
    lines, fenced = [], False
    for number, line in enumerate(text.splitlines(), 1):
        if line.lstrip().startswith("```"):
            fenced = not fenced
            continue
        if not fenced and not line.lstrip().startswith("|"):
            lines.append((number, line))
    return lines


def routing_passages(routing: str | None, names: set[str]) -> dict[str, set[str]]:
    """Skills each routing row hands off to, keyed by the row's first skill."""
    passages: dict[str, set[str]] = {}
    for line in (routing or "").splitlines():
        cells = [cell.strip() for cell in line.split("|")]
        if len(cells) < 5 or not re.fullmatch(r"`[a-z0-9-]+`", cells[2]):
            continue
        targets = set()
        for slug in SLUG.findall(cells[3]):
            targets |= {name for name in names if name.startswith(slug[:-1])} if slug.endswith("*") else {slug} & names
        passages.setdefault(cells[2].strip("`"), set()).update(targets)
    return passages


def origin_terms(root: Path) -> re.Pattern | None:
    """Local, unversioned list of names that must not appear in the public catalog."""
    path = root / ORIGIN_TERMS
    if not path.exists():
        return None
    terms = [line.strip() for line in path.read_text().splitlines() if line.strip() and not line.startswith("#")]
    return re.compile("|".join(terms), re.IGNORECASE) if terms else None


def validate_v2(name: str, folder: Path, body: str, names: set[str], passages: set[str]) -> list[str]:
    issues = []
    size = len(body.encode())
    if size > V2_MAX_BYTES:
        issues.append(f"{name}: contract v2: SKILL.md has {size} bytes, limit {V2_MAX_BYTES}")
    prose = prose_lines(body)
    for number, line in prose:
        if len(line) > V2_MAX_LINE:
            issues.append(f"{name}: contract v2: line {number} has {len(line)} characters, limit {V2_MAX_LINE}")
    flow = next((number for number, line in prose if FLOW_HEADING.match(line)), None)
    if flow is None or flow > V2_FLOW_BY_LINE:
        issues.append(f"{name}: contract v2: section 'Fluxo de decisão' must start by line {V2_FLOW_BY_LINE}")
    if "```" in body and not VERIFICATION_STATE.search(body):
        issues.append(f"{name}: contract v2: 'Estado de verificação' needs a date")
    section = NEXT_SECTION.search(body)
    handed = set(SLUG.findall(section.group(1))) if section else set()
    for slug in sorted(passages - handed):
        issues.append(f"{name}: contract v2: Próxima skill lacks routing passage: {slug}")
    others = "|".join(re.escape(other) for other in sorted(names - {name}))
    long_lines = {line.strip() for _, line in prose if len(line.strip()) >= V2_DUPLICATE_MIN}
    for document in sorted(folder.rglob("*.md")):
        text = document.read_text()
        label = name if document.name == "SKILL.md" else f"{name}/{document.relative_to(folder).as_posix()}"
        if others:
            for match in re.finditer(rf"`({others})`[^.\n|]{{0,25}}(?:seç(?:ão|ões)|§)\s*\d", text):
                issues.append(f"{label}: contract v2: cite a section of {match.group(1)} by title, not by number")
        for match in sorted(set(BUILD_PROVENANCE.findall(text))):
            issues.append(f"{label}: contract v2: build provenance in text: {match}")
        if document.name == "SKILL.md":
            continue
        relative = document.relative_to(folder).as_posix()
        if relative not in body:
            issues.append(f"{name}: contract v2: resource not cited in SKILL.md: {relative}")
        if len(text.encode()) > V2_MAX_RESOURCE_BYTES:
            issues.append(f"{label}: contract v2: {len(text.encode())} bytes, limit {V2_MAX_RESOURCE_BYTES}")
        if any(line.strip() in long_lines for _, line in prose_lines(text)):
            issues.append(f"{label}: contract v2: repeats a paragraph of SKILL.md")
    return issues


def validate_agents(root: Path, forbidden: re.Pattern | None) -> list[str]:
    """Rules for agents/<name>.md: frontmatter, name, short description, portable text."""
    issues = []
    for path in sorted((root / AGENTS).glob("*.md")):
        label = f"{AGENTS}/{path.name}"
        text = path.read_text()
        parts = text.split("---", 2)
        try:
            frontmatter = yaml.safe_load(parts[1]) if len(parts) == 3 and not parts[0].strip() else None
        except yaml.YAMLError:
            frontmatter = None
        if not isinstance(frontmatter, dict):
            issues.append(f"{label}: missing frontmatter")
        else:
            if frontmatter.get("name") != path.stem:
                issues.append(f"{label}: name does not match file name")
            description = frontmatter.get("description")
            if not isinstance(description, str) or not description.strip():
                issues.append(f"{label}: empty description")
            elif len(description) > DESCRIPTION_MAX:
                issues.append(f"{label}: description has {len(description)} characters, limit {DESCRIPTION_MAX}")
        if forbidden:
            for match in sorted({found.group(0) for found in forbidden.finditer(text)}):
                issues.append(f"{label}: origin term: {match}")
        for match in sorted(set(MACHINE_SPECIFIC.findall(text))):
            issues.append(f"{label}: machine-specific reference: {match} (belongs in docs/environment.md)")
    return issues


def skill_dir(root: Path, entry: dict) -> Path:
    return root / "skills" / entry["group"] / entry["name"]


def content_hash(folder: Path) -> str:
    """Hash every file of a skill folder, in path order."""
    digest = hashlib.sha256()
    for path in sorted(p for p in folder.rglob("*") if p.is_file()):
        digest.update(path.relative_to(folder).as_posix().encode() + b"\0")
        digest.update(path.read_bytes() + b"\0")
    return digest.hexdigest()


def card_issues(name: str, folder: Path, entry: dict, names: set[str], routing: dict | None) -> list[str]:
    """Problems of a skill's card.json, judged by card_check; a skill without a card is one of them."""
    path = folder / CARD
    if not path.is_file():
        return [f"{name}: missing {CARD}"]
    try:
        card = card_check.read_card(path)
    except (OSError, ValueError) as exc:
        return [f"{name}: {CARD} ilegível: {exc}"]
    if routing is None:  # catalog without a routing map: the tier is bound by the card schema alone
        routing = {"tiers": dict.fromkeys(card_check.read_card(card_check.SCHEMA_PATH)["properties"]["tier"]["enum"])}
    issues = [f"{name}: {CARD}: {error}" for error in card_check.validate_card(card, folder / "SKILL.md", routing, entry)]
    for step in card.get("next", []) if isinstance(card, dict) and isinstance(card.get("next"), list) else []:
        if isinstance(step, dict) and isinstance(step.get("skill"), str) and step["skill"] not in names:
            issues.append(f"{name}: {CARD}: next: skill desconhecida {step['skill']!r}")
    return issues


def stamp_card(folder: Path) -> None:
    """Refresh card.json's sha256_skill from the current SKILL.md; a missing or broken card is left to validate."""
    path = folder / CARD
    try:
        card = card_check.read_card(path)
    except (OSError, ValueError):
        return
    digest = card_check.card_sha256_of_skill(folder / "SKILL.md")
    if isinstance(card, dict) and card.get("sha256_skill") != digest:
        card["sha256_skill"] = digest
        path.write_text(json.dumps(card, ensure_ascii=False, indent=2) + "\n")


def read_description(path: Path) -> str:
    frontmatter = yaml.safe_load(path.read_text().split("---", 2)[1])
    return " ".join(frontmatter["description"].split())


def validate_evals(root: Path, names: set[str]) -> list[str]:
    path = root / EVALS
    if not path.exists():
        return []
    issues = []
    try:
        evaluation = json.loads(path.read_text())
        cases = evaluation["cases"]
        if evaluation.get("schema_version") != 2 or not isinstance(cases, list):
            raise ValueError("invalid evaluation schema")
    except (OSError, ValueError, KeyError) as exc:
        return [f"invalid evaluation file: {exc}"]
    seen, positive, near_miss = set(), set(), set()
    for case in cases:
        valid = isinstance(case, dict) and all(
            isinstance(case.get(key), str) and case[key].strip()
            for key in ("name", "expect", "query", "success_signal")
        )
        if valid and case.get("kind") == "near-miss":
            valid = isinstance(case.get("not"), str) and case["not"] != case["expect"]
        elif valid:
            valid = case.get("kind") == "positive" and "not" not in case
        if not valid:
            label = case.get("name", "?") if isinstance(case, dict) else "?"
            issues.append(f"invalid evaluation case: {label}")
            continue
        if case["name"] in seen:
            issues.append(f"duplicate evaluation case: {case['name']}")
        seen.add(case["name"])
        for slug in (case["expect"], case.get("not")):
            if slug is not None and slug not in names:
                issues.append(f"unknown expected skill: {slug}")
        if case["kind"] == "positive":
            positive.add(case["expect"])
        else:
            near_miss.update((case["expect"], case["not"]))
    for name in sorted(names):
        if name not in positive:
            issues.append(f"{name}: needs a positive routing case")
        if name not in near_miss:
            issues.append(f"{name}: needs a near-miss routing case")
    return issues


def validate(
    root: Path, manifest: Path, check_index: bool = True, check_hash: bool = True,
    preview: bool = False,
) -> tuple[dict, list[dict], list[str]]:
    issues = []
    try:
        catalog = json.loads(manifest.read_text())
    except (OSError, ValueError) as exc:
        return {}, [], [f"invalid manifest: {exc}"]
    entries = catalog.get("skills", [])
    if catalog.get("schema_version") != 2 or not isinstance(entries, list):
        return {}, [], ["invalid manifest schema"]
    names: set[str] = set()
    precedences: dict[str, str] = {}
    valid_entries = []
    routing = (root / ROUTING_DOC).read_text() if (root / ROUTING_DOC).exists() else None
    all_names = {entry["name"] for entry in entries if isinstance(entry, dict) and isinstance(entry.get("name"), str)}
    passages = routing_passages(routing, all_names)
    forbidden = origin_terms(root)
    try:
        card_routing = json.loads((root / ROUTING_MAP).read_text()) if (root / ROUTING_MAP).exists() else None
    except ValueError:
        card_routing = {}  # reported below as routing-map: invalid JSON
    description_total = 0
    for entry in entries:
        if not isinstance(entry, dict):
            issues.append("invalid manifest entry")
            continue
        name, group = entry.get("name", ""), entry.get("group", "")
        if not isinstance(name, str) or not NAME.fullmatch(name):
            issues.append(f"invalid name: {name}")
            continue
        if name in names:
            issues.append(f"duplicate name: {name}")
            continue
        names.add(name)
        if not isinstance(group, str) or not NAME.fullmatch(group):
            issues.append(f"{name}: invalid group: {group}")
            continue
        precedence = entry.get("precedence")
        if not isinstance(precedence, str) or not precedence.strip():
            issues.append(f"{name}: missing precedence")
        elif precedence.startswith(GENERIC_PRECEDENCE) or precedence in precedences:
            issues.append(f"{name}: generic precedence")
        else:
            precedences[precedence] = name
        if "routed_by" in entry and entry["routed_by"] not in ROUTED_BY:
            issues.append(f"{name}: invalid routed_by: {entry['routed_by']}")
        if "emits_findings" in entry and not isinstance(entry["emits_findings"], bool):
            issues.append(f"{name}: invalid emits_findings: {entry['emits_findings']}")
        limit = entry.get("description_max", DESCRIPTION_MAX)
        if isinstance(limit, bool) or not isinstance(limit, int) or limit < 1:
            issues.append(f"{name}: invalid description_max: {limit}")
            limit = DESCRIPTION_MAX
        if not isinstance(entry.get("revision"), str) or not DATE.fullmatch(entry["revision"]):
            issues.append(f"{name}: invalid revision")
        cap = entry.get("max_lines")
        if not isinstance(cap, int) or cap < 1:
            issues.append(f"{name}: invalid max_lines")
        contract = entry.get("contract")
        if preview:  # preview the end state: every skill on contract v2 and within 500 lines
            contract, cap, check_hash, check_index = "v2", min(cap, 500), False, False
        if contract not in CONTRACTS:
            issues.append(f"{name}: invalid contract")
        folder = skill_dir(root, entry)
        path = folder / "SKILL.md"
        try:
            body = path.read_text()
        except OSError:
            issues.append(f"{name}: source must be skills/{group}/{name}/SKILL.md")
            continue
        valid_entries.append(entry)
        issues += card_issues(name, folder, entry, all_names, card_routing)
        parts = body.split("---", 2)
        if len(parts) != 3 or parts[0].strip():
            issues.append(f"{name}: invalid frontmatter delimiters")
            continue
        try:
            frontmatter = yaml.safe_load(parts[1])
        except yaml.YAMLError as exc:
            issues.append(f"{name}: invalid YAML: {exc}")
            continue
        if not isinstance(frontmatter, dict):
            issues.append(f"{name}: invalid frontmatter mapping")
            continue
        if frontmatter.get("name") != name:
            issues.append(f"{name}: name does not match frontmatter")
        description = frontmatter.get("description")
        if not isinstance(description, str) or not description.strip() or len(description) > 1024:
            issues.append(f"{name}: invalid description (must be 1..1024 characters)")
        else:
            description_total += len(description)
            if len(description) > limit:
                issues.append(f"{name}: description has {len(description)} characters, limit {limit}")
            for match in BROKEN_SLUG.findall(" ".join(description.split())):
                issues.append(f"{name}: broken slug in description: {match}")
        if not re.search(r"^## .*Refer[êe]ncias", body, re.MULTILINE | re.IGNORECASE):
            issues.append(f"{name}: missing Referências section")
        if isinstance(cap, int) and len(body.splitlines()) > cap:
            issues.append(f"{name}: {len(body.splitlines())} lines exceeds {cap}")
        if contract in ("v1", "v2"):
            for title in CONTRACT_SECTIONS:
                if not re.search(rf"^##\s+(?:\d+\.\s*)?{re.escape(title)}", body, re.MULTILINE | re.IGNORECASE):
                    issues.append(f"{name}: contract v1 missing section: {title}")
            if "```" in body and not any(word in body for word in VERIFICATION_WORDS):
                issues.append(f"{name}: contract v1 missing verification status (executado/conferido/não verificado)")
        if entry.get("emits_findings") is True and not REVIEWER_HEADING.search(body):
            issues.append(f"{name}: emits_findings requires section 'O que o revisor exige'")
        if preview and contract == "v2":
            for field in ("emits_findings", "routed_by"):
                if field not in entry:
                    issues.append(f"{name}: missing {field}")
        if contract == "v2":
            issues += validate_v2(name, folder, body, all_names, passages.get(name, set()))
        for document in sorted(folder.rglob("*.md")):
            text = document.read_text()
            label = name if document == path else f"{name}/{document.relative_to(folder).as_posix()}"
            if forbidden:
                for match in sorted({found.group(0) for found in forbidden.finditer(text)}):
                    issues.append(f"{label}: origin term: {match}")
            for match in sorted(set(MACHINE_SPECIFIC.findall(text))):
                issues.append(f"{label}: machine-specific reference: {match} (belongs in docs/environment.md)")
            for reference in LEGACY_REFERENCE.findall(text):
                issues.append(f"{label}: file reference {reference}: cite the skill slug instead")
            for target in MARKDOWN_LINK.findall(text):
                if target.startswith(("#", "mailto:", "data:")) or "://" in target:
                    continue
                target_path = unquote(target.split("#", 1)[0].split("?", 1)[0])
                if target_path and not (document.parent / target_path).exists():
                    issues.append(f"{label}: broken local link: {target}")
        if check_hash and entry.get("sha256") != content_hash(folder):
            issues.append(f"{name}: content changed since revision {entry.get('revision')} (run: stamp {name})")
        if routing is not None and f"`{name}`" not in routing:
            issues.append(f"{name}: missing from {ROUTING_DOC}")
    if description_total > DESCRIPTIONS_TOTAL_MAX:
        issues.append(f"descriptions total {description_total} characters, limit {DESCRIPTIONS_TOTAL_MAX}")
    known = {skill_dir(root, entry) for entry in valid_entries}
    for path in sorted((root / "skills").rglob("SKILL.md")):
        if path.parent not in known:
            issues.append(f"source not in manifest: {path.relative_to(root / 'skills').as_posix()}")
    for path in sorted((root / "skills").rglob("*-skill.md")):
        issues.append(f"legacy source file: {path.relative_to(root / 'skills').as_posix()}")
    issues += validate_evals(root, names)
    issues += validate_agents(root, forbidden)
    map_path = root / ROUTING_MAP
    if map_path.exists():
        try:
            routing_map_data = json.loads(map_path.read_text())
        except ValueError as exc:
            issues.append(f"routing-map: invalid JSON: {exc}")
        else:
            signal_routed = {e["name"] for e in valid_entries if e.get("routed_by") == "signal"}
            issues += routing_map.validate_map(routing_map_data, names, signal_routed)
    elif any(e.get("routed_by") == "signal" for e in valid_entries):
        for e in valid_entries:
            if e.get("routed_by") == "signal":
                issues.append(f"{e['name']}: routed_by signal without routing-map entry")
    index_path = root / INDEX
    if check_index and not issues and index_path.exists() and index_path.read_text() != build_index(root, entries):
        issues.append(f"stale index: {INDEX} (run: skill_framework.py index)")
    return catalog, valid_entries, issues


def build_index(root: Path, entries: list[dict]) -> str:
    """Render the catalog index: one table per group, one row per skill."""
    groups: dict[str, list[tuple[str, str]]] = {}
    for entry in entries:
        description = read_description(skill_dir(root, entry) / "SKILL.md").replace("|", "\\|")
        groups.setdefault(entry["group"], []).append((entry["name"], description))
    lines = [
        "# Catálogo de skills",
        "",
        "Arquivo gerado por `python3 tools/skill_framework.py index`; não edite à mão.",
        "Fonte de verdade: `manifest.json` e `<grupo>/<slug>/SKILL.md`. Roteamento em",
        "`docs/skill-routing.md`, manutenção em `docs/skill-maintenance.md`.",
    ]
    for group in sorted(groups):
        lines += ["", f"## {group} ({len(groups[group])})", "", "| Skill | Quando usar |", "|---|---|"]
        lines += [f"| [`{name}`]({group}/{name}/SKILL.md) | {description} |" for name, description in sorted(groups[group])]
    return "\n".join(lines) + "\n"


def link_skills(root: Path, entries: list[dict], install_dir: Path, fix: bool, replace_copies: bool) -> list[str]:
    """Make install_dir/<name> a symlink to the source folder of each skill.

    Only symlinks are ever removed, and only those pointing into root/skills;
    a real directory is replaced solely under replace_copies.
    """
    issues = []
    source_root = (root / "skills").resolve()
    names = set()
    if fix:
        install_dir.mkdir(parents=True, exist_ok=True)
    base = install_dir.resolve()
    for entry in entries:
        names.add(entry["name"])
        target = skill_dir(root, entry).resolve()
        link = install_dir / entry["name"]
        wanted = os.path.relpath(target, base) if base.is_relative_to(root.resolve()) else str(target)
        if link.is_symlink():
            if link.resolve() == target:
                continue
            if not fix:
                issues.append(f"wrong link: {link}")
                continue
            link.unlink()
        elif link.exists():
            if not (fix and replace_copies):
                issues.append(f"copy, not link: {link}" + (" (rerun with --replace-copies)" if fix else ""))
                continue
            shutil.rmtree(link)
        elif not fix:
            issues.append(f"missing: {link}")
            continue
        link.symlink_to(wanted, target_is_directory=True)
        print(f"linked: {link}")
    if install_dir.is_dir():
        for link in sorted(install_dir.iterdir()):
            if link.name in names or not link.is_symlink():
                continue
            if not link.resolve().is_relative_to(source_root):
                continue
            if fix:
                link.unlink()
                print(f"pruned: {link}")
            else:
                issues.append(f"orphan: {link}")
    return issues


def link_agents(root: Path, install_dir: Path, fix: bool) -> list[str]:
    """Make install_dir/<name>.md a symlink to agents/<name>.md for each agent file.

    Only symlinks pointing into root/agents are pruned; other files are left alone.
    """
    issues = []
    source_root = (root / AGENTS).resolve()
    sources = sorted(source_root.glob("*.md")) if source_root.is_dir() else []
    if fix and sources:
        install_dir.mkdir(parents=True, exist_ok=True)
    base = install_dir.resolve()
    for source in sources:
        link = install_dir / source.name
        wanted = os.path.relpath(source, base) if base.is_relative_to(root.resolve()) else str(source)
        if link.is_symlink():
            if link.resolve() == source:
                continue
            if not fix:
                issues.append(f"wrong link: {link}")
                continue
            link.unlink()
        elif link.exists():
            issues.append(f"file, not link: {link}")
            continue
        elif not fix:
            issues.append(f"missing: {link}")
            continue
        link.symlink_to(wanted)
        print(f"linked: {link}")
    if install_dir.is_dir():
        names = {source.name for source in sources}
        for link in sorted(install_dir.iterdir()):
            if link.name in names or not link.is_symlink():
                continue
            if not link.resolve().is_relative_to(source_root):
                continue
            if fix:
                link.unlink()
                print(f"pruned: {link}")
            else:
                issues.append(f"orphan: {link}")
    return issues


def write_manifest(manifest: Path, catalog: dict) -> None:
    manifest.write_text(json.dumps(catalog, indent=2, ensure_ascii=False) + "\n")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("action", choices=("validate", "index", "check", "sync", "stamp", "stale"))
    parser.add_argument("names", nargs="*", help="skills to stamp (default: all)")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--install-dir", type=Path, action="append",
                        help="override the manifest's install_dirs (repeatable)")
    parser.add_argument("--global", dest="user_scope", action="store_true",
                        help="check/sync: use the user folders ~/.claude/skills, ~/.agents/skills and ~/.claude/agents")
    parser.add_argument("--replace-copies", action="store_true",
                        help="sync: replace a copied skill folder with a link")
    parser.add_argument("--keep-revision", action="store_true", help="stamp: refresh the hash only")
    parser.add_argument("--target", action="store_true",
                        help="validate: judge every skill by contract v2 and 500 lines, ignoring stamps")
    parser.add_argument("--days", type=int, default=90, help="stale: age threshold")
    args = parser.parse_args()
    manifest = args.manifest or args.root / "skills/manifest.json"
    catalog, entries, issues = validate(
        args.root, manifest,
        check_index=args.action != "index",
        check_hash=args.action != "stamp",
        preview=args.target and args.action == "validate",
    )
    if args.action == "stamp" and catalog:
        unknown = set(args.names) - {entry["name"] for entry in entries}
        if unknown:
            print(f"unknown skill: {', '.join(sorted(unknown))}")
            return 1
        today = datetime.date.today().isoformat()
        for entry in entries:
            if args.names and entry["name"] not in args.names:
                continue
            stamp_card(skill_dir(args.root, entry))  # before the folder hash, which covers card.json
            digest = content_hash(skill_dir(args.root, entry))
            if entry.get("sha256") != digest:
                entry["sha256"] = digest
                if not args.keep_revision:
                    entry["revision"] = today
                print(f"stamped: {entry['name']}")
        write_manifest(manifest, catalog)
        _, entries, issues = validate(args.root, manifest)
    if issues:
        for issue in issues:
            print(issue)
        return 1
    if args.action == "index":
        (args.root / INDEX).write_text(build_index(args.root, entries))
    elif args.action == "stale":
        limit = (datetime.date.today() - datetime.timedelta(days=args.days)).isoformat()
        for entry in entries:
            if entry["revision"] < limit:
                print(f"stale: {entry['name']} (revision {entry['revision']})")
        return 0
    elif args.action in ("check", "sync"):
        user_dirs = [Path.home() / item for item in GLOBAL_INSTALL_DIRS] if args.user_scope else []
        install_dirs = args.install_dir or user_dirs or [
            Path(os.path.expanduser(item)) if item.startswith("~") else args.root / item
            for item in catalog.get("install_dirs", [])
        ]
        if not (args.install_dir or args.user_scope) and (args.root / PLUGIN_MANIFEST).is_file():
            install_dirs.append(args.root / PLUGIN_SKILLS)
        if not install_dirs:
            print("no install_dirs in manifest and no --install-dir")
            return 1
        for install_dir in install_dirs:
            issues += link_skills(args.root, entries, install_dir, args.action == "sync", args.replace_copies)
        agent_dirs = [Path.home() / item for item in GLOBAL_AGENT_DIRS] if args.user_scope else [
            Path(os.path.expanduser(item)) if item.startswith("~") else args.root / item
            for item in catalog.get("agent_install_dirs", [])
        ]
        for agent_dir in agent_dirs:
            issues += link_agents(args.root, agent_dir, args.action == "sync")
        for issue in issues:
            print(issue)
        if issues:
            return 1
    print(f"OK: {len(entries)} skills {args.action}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
