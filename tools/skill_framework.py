#!/usr/bin/env python3
"""Validate, index, link and stamp the pentest skill catalog.

Source of truth: skills/manifest.json and skills/<group>/<name>/SKILL.md.
Install directories (.claude/skills, .agents/skills) hold one symlink per
skill pointing at the source folder, so every agent reads the same files.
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


INDEX = "skills/README.md"
GLOBAL_INSTALL_DIRS = (".claude/skills", ".agents/skills")
ROUTING_DOC = "docs/skill-routing.md"
EVALS = "skills/evals/routing-cases.json"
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
CONTRACTS = ("v1", "legacy")
CONTRACT_SECTIONS = (
    "Quando usar e quando não usar",
    "Entrada exigida",
    "Critério de saída",
    "Próxima skill",
    "Referências",
)
VERIFICATION_WORDS = ("executado", "conferido", "não verificado")


def skill_dir(root: Path, entry: dict) -> Path:
    return root / "skills" / entry["group"] / entry["name"]


def content_hash(folder: Path) -> str:
    """Hash every file of a skill folder, in path order."""
    digest = hashlib.sha256()
    for path in sorted(p for p in folder.rglob("*") if p.is_file()):
        digest.update(path.relative_to(folder).as_posix().encode() + b"\0")
        digest.update(path.read_bytes() + b"\0")
    return digest.hexdigest()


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
        if not isinstance(entry.get("revision"), str) or not DATE.fullmatch(entry["revision"]):
            issues.append(f"{name}: invalid revision")
        cap = entry.get("max_lines")
        if not isinstance(cap, int) or cap < 1:
            issues.append(f"{name}: invalid max_lines")
        contract = entry.get("contract")
        if preview:  # preview the end state: every skill on contract v1 and within 500 lines
            contract, cap, check_hash, check_index = "v1", min(cap, 500), False, False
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
            for match in BROKEN_SLUG.findall(" ".join(description.split())):
                issues.append(f"{name}: broken slug in description: {match}")
        if not re.search(r"^## .*Refer[êe]ncias", body, re.MULTILINE | re.IGNORECASE):
            issues.append(f"{name}: missing Referências section")
        if isinstance(cap, int) and len(body.splitlines()) > cap:
            issues.append(f"{name}: {len(body.splitlines())} lines exceeds {cap}")
        if contract == "v1":
            for title in CONTRACT_SECTIONS:
                if not re.search(rf"^##\s+(?:\d+\.\s*)?{re.escape(title)}", body, re.MULTILINE | re.IGNORECASE):
                    issues.append(f"{name}: contract v1 missing section: {title}")
            if "```" in body and not any(word in body for word in VERIFICATION_WORDS):
                issues.append(f"{name}: contract v1 missing verification status (executado/conferido/não verificado)")
        for document in sorted(folder.rglob("*.md")):
            text = document.read_text()
            label = name if document == path else f"{name}/{document.relative_to(folder).as_posix()}"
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
    known = {skill_dir(root, entry) for entry in valid_entries}
    for path in sorted((root / "skills").rglob("SKILL.md")):
        if path.parent not in known:
            issues.append(f"source not in manifest: {path.relative_to(root / 'skills').as_posix()}")
    for path in sorted((root / "skills").rglob("*-skill.md")):
        issues.append(f"legacy source file: {path.relative_to(root / 'skills').as_posix()}")
    issues += validate_evals(root, names)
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
                        help="check/sync: use the user folders ~/.claude/skills and ~/.agents/skills")
    parser.add_argument("--replace-copies", action="store_true",
                        help="sync: replace a copied skill folder with a link")
    parser.add_argument("--keep-revision", action="store_true", help="stamp: refresh the hash only")
    parser.add_argument("--target", action="store_true",
                        help="validate: judge every skill by contract v1 and 500 lines, ignoring stamps")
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
        if not install_dirs:
            print("no install_dirs in manifest and no --install-dir")
            return 1
        for install_dir in install_dirs:
            issues += link_skills(args.root, entries, install_dir, args.action == "sync", args.replace_copies)
        for issue in issues:
            print(issue)
        if issues:
            return 1
    print(f"OK: {len(entries)} skills {args.action}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
