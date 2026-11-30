#!/usr/bin/env python3
"""Conferência mecânica de achados (sem modelo): formato, estados e artefatos."""
import argparse
import json
import re
import sys
from pathlib import Path

from contract_scope import load_scope

STATES = ("suspeita", "em validação", "confirmada", "descartada", "inconclusiva")
SEVERITIES = ("info", "baixa", "media", "alta", "critica")
REQUIRED = (
    "id", "skill", "asset", "hypothesis", "source", "state", "severity", "command",
    "artifacts", "observed", "inferred", "unknown", "impact", "changes", "next",
)
OPTIONAL = ("cvss_vector", "review")
TEXT = ("skill", "asset", "hypothesis", "source", "command", "observed", "inferred", "unknown", "impact", "next")
NON_EMPTY = ("skill", "asset", "hypothesis", "source", "command", "observed")
ID_RE = re.compile(r"F-\d{3,}")


def _check_artifacts(artifacts, engagement):
    errors = []
    if not isinstance(artifacts, list) or not artifacts:
        return ["artifacts: lista vazia ou inválida"]
    root = engagement.resolve()
    for item in artifacts:
        if not isinstance(item, str) or not item:
            errors.append(f"artifacts: entrada inválida {item!r}")
            continue
        if Path(item).is_absolute():
            errors.append(f"artifacts: caminho absoluto {item}")
            continue
        target = (root / item).resolve()
        if root != target and root not in target.parents:
            errors.append(f"artifacts: {item} fica fora do engajamento")
        elif not target.is_file():
            errors.append(f"artifacts: {item} não existe")
        elif target.stat().st_size == 0:
            errors.append(f"artifacts: {item} está vazio")
    return errors


def _check_changes(changes):
    if not isinstance(changes, list):
        return ["changes: deve ser lista"]
    errors = []
    for i, change in enumerate(changes):
        if not isinstance(change, dict):
            errors.append(f"changes[{i}]: deve ser objeto")
            continue
        keys = {"what", "where", "undo", "irreversible"}
        if set(change) != keys:
            errors.append(f"changes[{i}]: campos devem ser {sorted(keys)}")
            continue
        if not isinstance(change["irreversible"], bool):
            errors.append(f"changes[{i}].irreversible: deve ser booleano")
        elif not change["irreversible"] and not str(change["undo"]).strip():
            errors.append(f"changes[{i}]: sem undo e não marcada como irreversível")
        if not str(change["what"]).strip() or not str(change["where"]).strip():
            errors.append(f"changes[{i}]: what e where são obrigatórios")
    return errors


def _check_review(review):
    if not isinstance(review, dict):
        return ["review: deve ser objeto"]
    errors = []
    if set(review) != {"verdict", "severity", "reasons", "date"}:
        errors.append("review: campos devem ser verdict, severity, reasons, date")
        return errors
    if review["verdict"] not in STATES:
        errors.append(f"review.verdict: estado desconhecido {review['verdict']!r}")
    if review["severity"] not in SEVERITIES:
        errors.append(f"review.severity: severidade desconhecida {review['severity']!r}")
    if not isinstance(review["reasons"], list) or not all(isinstance(r, str) for r in review["reasons"]):
        errors.append("review.reasons: deve ser lista de textos")
    if not isinstance(review["date"], str):
        errors.append("review.date: deve ser texto")
    return errors


def check_finding(path: Path, engagement: Path, scope=None) -> list[str]:
    path = Path(path)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return [f"JSON inválido ou ilegível: {exc}"]
    if not isinstance(data, dict):
        return ["o achado deve ser um objeto JSON"]
    errors = []
    for field in REQUIRED:
        if field not in data:
            errors.append(f"campo obrigatório ausente: {field}")
    for field in data:
        if field not in REQUIRED and field not in OPTIONAL:
            errors.append(f"campo desconhecido: {field}")
    if "id" in data:
        if not isinstance(data["id"], str) or not ID_RE.fullmatch(data["id"]):
            errors.append("id: deve seguir F-NNN")
        elif data["id"] != path.stem:
            errors.append(f"id {data['id']} difere do nome do arquivo {path.name}")
    for field in TEXT:
        if field in data:
            if not isinstance(data[field], str):
                errors.append(f"{field}: deve ser texto")
            elif field in NON_EMPTY and not data[field].strip():
                errors.append(f"{field}: vazio")
    if scope is not None and isinstance(data.get("asset"), str) and data["asset"].strip():
        if not scope.contains(data["asset"]):
            errors.append(f"asset: {data['asset']} fora do escopo do contrato")
    if "state" in data and data["state"] not in STATES:
        errors.append(f"state: estado desconhecido {data['state']!r}")
    if "severity" in data and data["severity"] not in SEVERITIES:
        errors.append(f"severity: severidade desconhecida {data['severity']!r}")
    if "cvss_vector" in data and not isinstance(data["cvss_vector"], str):
        errors.append("cvss_vector: deve ser texto")
    if "artifacts" in data:
        errors += _check_artifacts(data["artifacts"], Path(engagement))
    if "changes" in data:
        errors += _check_changes(data["changes"])
    if "review" in data:
        errors += _check_review(data["review"])
    return errors


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Confere achados de um engajamento.")
    parser.add_argument("engagement", type=Path)
    parser.add_argument("--finding", help="confere só este ID (ex.: F-001)")
    args = parser.parse_args(argv)
    try:
        scope = load_scope(args.engagement / "contract.md")
    except ValueError as exc:
        print(exc)
        return 1
    folder = args.engagement / "findings"
    if args.finding:
        files = [folder / f"{args.finding}.json"]
    else:
        files = sorted(folder.glob("F-*.json")) if folder.is_dir() else []
    failed = 0
    for file in files:
        errors = check_finding(file, args.engagement, scope) if file.is_file() else [f"{file.name}: não existe"]
        if errors:
            failed += 1
            for error in errors:
                print(f"REJEITADO {file.name}: {error}")
        else:
            print(f"OK {file.name}")
    print(f"{len(files)} findings conferidos, {failed} rejeitados" if files else "0 findings")
    if failed:
        return 1
    if scope is None:
        print("escopo não conferido: contrato sem bloco estruturado")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
