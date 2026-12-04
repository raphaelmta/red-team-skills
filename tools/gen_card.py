#!/usr/bin/env python3
"""Semeia card.json de cada skill: hash, sinais do routing, campos do manifesto e
receitas dos recursos; os campos tirados da prosa saem como melhor-esforço com TODO
onde o parser não resolve. A revisão à mão (Task 5) fecha os TODO; o seed não precisa
passar ainda em card_check.validate_card."""
import argparse
import json
import re
import sys
from pathlib import Path

from card_check import card_sha256_of_skill
from routing_map import load_map

PROJECT = Path(__file__).resolve().parents[1]
TODO = "TODO"
RATE_FLAGS = ("--delay", "--rate-limit", "--rate", "--threads", "--wait", "--max-rate")
_FENCE = re.compile(r"^```(bash|sh|shell|console|cmd|powershell)\s*$")
_QUOTED = re.compile(r'"([^"]+)"')
_BACKTICK = re.compile(r"`([^`]+)`")


def _sections(skill_text: str) -> list[str]:
    """Títulos de nível 2 ('## ') do SKILL.md, sem o prefixo."""
    out = []
    for line in skill_text.splitlines():
        if line.startswith("## "):
            out.append(line[3:].strip())
    return out


def _section_lines(skill_text: str, title_fragment: str) -> list[str]:
    """Linhas de uma seção '## ...<title_fragment>...' até o próximo '## '."""
    lines = skill_text.splitlines()
    start = None
    for index, line in enumerate(lines):
        if line.startswith("## ") and title_fragment.lower() in line.lower():
            start = index + 1
            break
    if start is None:
        return []
    out = []
    for line in lines[start:]:
        if line.startswith("## "):
            break
        out.append(line)
    return out


def _parse_table(lines: list[str]) -> tuple[list[str], list[list[str]]]:
    """Primeira tabela pipe do bloco: (cabeçalhos, linhas de dados em células)."""
    rows = []
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("|") and stripped.endswith("|"):
            cells = [cell.strip() for cell in stripped.strip("|").split("|")]
            rows.append(cells)
        elif rows:
            break  # tabela terminou
    if not rows:
        return [], []
    headers = rows[0]
    body = [row for row in rows[1:] if not all(set(cell) <= {"-", ":"} for cell in row)]
    return headers, body


def _contract_fields(text: str) -> list[str]:
    """Campos do contrato citados numa célula: todos os entre aspas duplas; sem aspas,
    a única crase. Lista vazia quando não há campo ou a crase é ambígua."""
    quoted = _QUOTED.findall(text)
    if quoted:
        return list(dict.fromkeys(quoted))
    ticks = _BACKTICK.findall(text)
    return ticks if len(ticks) == 1 else []


def _seed_gates(skill_text: str) -> list:
    """Da tabela 'Entrada exigida': um gate por linha, TODO quando não dá para extrair."""
    _, body = _parse_table(_section_lines(skill_text, "Entrada exigida"))
    if not body:
        return [f"{TODO}: seção 'Entrada exigida' ausente ou sem tabela; extrair gates à mão"]
    gates: list = []
    for row in body:
        entrada = row[0] if row else ""
        on_missing = row[1] if len(row) > 1 else ""
        fields = _contract_fields(entrada)
        if not fields:
            gates.append(f"{TODO}: gate não extraído | entrada={entrada!r} se_faltar={on_missing!r}")
            continue
        # Um gate por campo citado: nenhum campo da linha se perde.
        for field in fields:
            gates.append({
                "contract_field": field,
                "applies_when": f"{TODO}: revisar quando o gate se aplica | entrada={entrada!r}",
                "on_missing": on_missing or TODO,
            })
    return gates


def _seed_next(skill_text: str) -> list:
    """Da tabela 'Próxima skill': destino por linha, TODO quando a skill não é única."""
    headers, body = _parse_table(_section_lines(skill_text, "Próxima skill"))
    if not body:
        return [f"{TODO}: seção 'Próxima skill' ausente ou sem tabela; extrair próximas skills à mão"]
    skill_col = next((i for i, h in enumerate(headers) if "vai para" in h.lower()), None)
    steps: list = []
    for row in body:
        when = row[0] if row else ""
        cell = row[skill_col] if skill_col is not None and skill_col < len(row) else ""
        tokens = _BACKTICK.findall(cell)
        if len(tokens) == 1:
            steps.append({"when": when or TODO, "skill": tokens[0]})
        else:
            steps.append(f"{TODO}: próxima skill não extraída | quando={when!r} destino={cell!r}")
    return steps


def _rate_param(cmd: str) -> str:
    for flag in RATE_FLAGS:
        if flag in cmd:
            return flag
    return TODO


def _seed_recipes(skill_dir: Path) -> list:
    """Uma receita por bloco de comando (bash, sh, shell, console, cmd, powershell)
    dos recursos .md (fora o SKILL.md)."""
    recipes = []
    for md in sorted(skill_dir.glob("*.md")):
        if md.name == "SKILL.md":
            continue
        lines = md.read_text().splitlines()
        index = 0
        while index < len(lines):
            if _FENCE.match(lines[index].strip()):
                block = []
                index += 1
                while index < len(lines) and lines[index].strip() != "```":
                    block.append(lines[index])
                    index += 1
                cmd = "\n".join(block).strip()
                recipes.append({
                    "name": TODO,
                    "when": TODO,
                    "cmd": cmd,
                    "rate_param": _rate_param(cmd),
                    "produces": TODO,
                })
            index += 1
    return recipes


def _seed_routing(routing: dict, skill: str) -> tuple[list[str], str, str]:
    """Sinais (dedup), tier e phase das entradas do routing para a skill."""
    entries = [e for e in routing.get("entries", []) if e.get("skill") == skill]
    signals, seen = [], set()
    for entry in entries:
        signal = entry.get("signal")
        if signal is not None and signal not in seen:
            seen.add(signal)
            signals.append(signal)

    def _pick(field: str) -> str:
        values = {entry.get(field) for entry in entries if entry.get(field) is not None}
        if len(values) == 1:
            return next(iter(values))
        if not values:
            return f"{TODO}: sem entrada no routing para {skill}"
        return f"{TODO}: entradas do routing divergem em {field}: {sorted(values)}"

    return signals, _pick("tier"), _pick("phase")


def seed_card(skill_dir: Path, routing: dict, manifest_entry: dict) -> dict:
    """Monta o dict semente do card.json de uma skill (pode conter marcadores TODO)."""
    skill_dir = Path(skill_dir)
    skill_text = (skill_dir / "SKILL.md").read_text()
    skill = manifest_entry.get("name", skill_dir.name)
    signals, tier, phase = _seed_routing(routing, skill)
    return {
        "skill": skill,
        "group": manifest_entry.get("group", TODO),
        "routed_by": manifest_entry.get("routed_by", TODO),
        "signals": signals,
        "tier": tier,
        "phase": phase,
        "gates": _seed_gates(skill_text),
        "recipes": _seed_recipes(skill_dir),
        "finding": {
            "emits": manifest_entry.get("emits_findings", False),
            "reviewer_requires": f"{TODO}: o que o revisor exige",
        },
        "exit": f"{TODO}: critério de saída",
        "next": _seed_next(skill_text),
        "manual": {"path": "SKILL.md", "sections": _sections(skill_text)},
        "sha256_skill": card_sha256_of_skill(skill_dir / "SKILL.md"),
    }


def _entries(root: Path) -> dict:
    manifest = json.loads((root / "skills/manifest.json").read_text())
    return {entry["name"]: entry for entry in manifest.get("skills", [])}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=PROJECT, help="raiz do catálogo")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--skill", help="nome de uma skill")
    group.add_argument("--all", action="store_true", help="todas as skills do manifesto")
    parser.add_argument("--stdout", action="store_true", help="imprime em vez de gravar card.json")
    args = parser.parse_args(argv)

    routing = load_map(args.root / "skills/routing-map.json")
    entries = _entries(args.root)
    names = sorted(entries) if args.all else [args.skill]

    for name in names:
        entry = entries.get(name)
        if entry is None:
            print(f"{name}: fora do manifesto", file=sys.stderr)
            return 1
        skill_dir = args.root / "skills" / entry["group"] / name
        card = seed_card(skill_dir, routing, entry)
        text = json.dumps(card, ensure_ascii=False, indent=2)
        if args.stdout:
            print(text)
        else:
            (skill_dir / "card.json").write_text(text + "\n")
            print(f"semeado: {skill_dir / 'card.json'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
