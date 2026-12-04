#!/usr/bin/env python3
"""Conferência dos cartões de skill (card.json): formato, hash do SKILL.md e sinais do mapa."""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

from routing_map import load_map

PROJECT = Path(__file__).resolve().parents[1]
SCHEMA_PATH = PROJECT / "docs/card.schema.json"
TYPES = {"string": str, "boolean": bool, "array": list, "object": dict}


def read_card(path: Path) -> dict:
    return json.loads(Path(path).read_text())


def card_sha256_of_skill(skill_path: Path) -> str:
    return hashlib.sha256(Path(skill_path).read_bytes()).hexdigest()


def _check_shape(value, schema: dict, where: str) -> list[str]:
    """Aplica o subconjunto de JSON Schema usado em docs/card.schema.json."""
    expected = schema.get("type")
    if expected and not isinstance(value, TYPES[expected]):
        return [f"{where}: esperado {expected}, veio {type(value).__name__}"]
    errors = []
    if "enum" in schema and value not in schema["enum"]:
        errors.append(f"{where}: valor {value!r} fora de {schema['enum']}")
    if "pattern" in schema and not re.fullmatch(schema["pattern"], value):
        errors.append(f"{where}: valor {value!r} não casa com {schema['pattern']}")
    if expected == "array" and "items" in schema:
        for index, item in enumerate(value):
            errors.extend(_check_shape(item, schema["items"], f"{where}[{index}]"))
    if expected == "object":
        properties = schema.get("properties", {})
        prefix = f"{where}." if where != "card" else ""
        for key in schema.get("required", []):
            if key not in value:
                errors.append(f"{prefix}{key}: chave obrigatória ausente")
        for key, item in value.items():
            if key in properties:
                errors.extend(_check_shape(item, properties[key], f"{prefix}{key}"))
            elif schema.get("additionalProperties") is False:
                errors.append(f"{prefix}{key}: chave desconhecida")
    return errors


def validate_card(card: dict, skill_path: Path, routing: dict, manifest_entry: dict) -> list[str]:
    """Devolve a lista de problemas do cartão; vazia quando ele é válido."""
    errors = _check_shape(card, read_card(SCHEMA_PATH), "card")
    if not isinstance(card, dict):
        return errors
    tier = card.get("tier")
    if isinstance(tier, str) and tier not in routing.get("tiers", {}):
        errors.append(f"tier: {tier!r} não existe em tiers do routing-map")
    for key, source in (("skill", "name"), ("group", "group"), ("routed_by", "routed_by")):
        if key in card and source in manifest_entry and card[key] != manifest_entry[source]:
            errors.append(f"{key}: {card[key]!r} difere do manifest ({manifest_entry[source]!r})")
    finding = card.get("finding")
    if (isinstance(finding, dict) and "emits" in finding and "emits_findings" in manifest_entry
            and finding["emits"] != manifest_entry["emits_findings"]):
        errors.append(f"finding.emits: {finding['emits']!r} difere do manifest "
                      f"({manifest_entry['emits_findings']!r})")
    signals = card.get("signals")
    if isinstance(signals, list):
        known = {entry.get("signal") for entry in routing.get("entries", [])
                 if entry.get("skill") == card.get("skill")}
        for signal in signals:
            if isinstance(signal, str) and signal not in known:
                errors.append(f"signals: {signal!r} não está no routing-map para a skill {card.get('skill')}")
        if not signals and card.get("routed_by") == "signal":
            errors.append("signals: lista vazia com routed_by signal")
    declared = card.get("sha256_skill")
    if isinstance(declared, str):
        if not Path(skill_path).is_file():
            errors.append(f"sha256_skill: SKILL.md ausente em {skill_path}, hash não conferido")
        elif declared != card_sha256_of_skill(skill_path):
            errors.append("sha256_skill: hash difere do SKILL.md atual; refaça o cartão")
    return errors


def check_cards(root: Path) -> list[str]:
    """Confere todo skills/*/*/card.json sob root; cada problema vem prefixado pelo nome da skill."""
    root = Path(root)
    routing = load_map(root / "skills/routing-map.json")
    manifest = read_card(root / "skills/manifest.json")
    entries = {entry["name"]: entry for entry in manifest.get("skills", [])}
    errors = []
    for path in sorted(root.glob("skills/*/*/card.json")):
        name = path.parent.name
        try:
            card = read_card(path)
        except (OSError, ValueError) as exc:
            errors.append(f"{name}: card.json ilegível: {exc}")
            continue
        entry = entries.get(name)
        if entry is None:
            errors.append(f"{name}: skill fora do manifest")
            continue
        if entry.get("group") != path.parent.parent.name:
            errors.append(f"{name}: pasta {path.parent.parent.name} difere do grupo no manifest")
        errors.extend(f"{name}: {error}" for error in validate_card(card, path.parent / "SKILL.md", routing, entry))
        if isinstance(card, dict) and isinstance(card.get("next"), list):
            for step in card["next"]:
                if isinstance(step, dict) and isinstance(step.get("skill"), str) and step["skill"] not in entries:
                    errors.append(f"{name}: next: skill desconhecida {step['skill']!r}")
    return errors


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=PROJECT, help="raiz do catálogo (padrão: este repositório)")
    args = parser.parse_args(argv)
    errors = check_cards(args.root)
    for error in errors:
        print(error, file=sys.stderr)
    if errors:
        return 1
    print(f"OK: {len(list(args.root.glob('skills/*/*/card.json')))} cartões conferidos")
    return 0


if __name__ == "__main__":
    sys.exit(main())
