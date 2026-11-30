#!/usr/bin/env python3
"""Mapa de sinais: sinal observado -> skill -> faixa de modelo, consultado pelo orquestrador."""
import argparse
import json
import sys
from pathlib import Path

DEFAULT_MAP = Path(__file__).resolve().parents[1] / "skills/routing-map.json"


def load_map(path: Path) -> dict:
    return json.loads(Path(path).read_text())


def validate_map(routing: dict, names: set[str], signal_routed: set[str]) -> list[str]:
    """Regras do mapa contra o manifesto; devolve a lista de problemas."""
    issues = []
    tiers, phases = routing.get("tiers", {}), routing.get("phases", [])
    seen, covered = set(), set()
    for entry in routing.get("entries", []):
        skill, signal = entry.get("skill"), entry.get("signal")
        if skill not in names:
            issues.append(f"routing-map: unknown skill: {skill}")
        else:
            covered.add(skill)
        if entry.get("tier") not in tiers:
            issues.append(f"routing-map: unknown tier: {entry.get('tier')}")
        if entry.get("phase") not in phases:
            issues.append(f"routing-map: unknown phase: {entry.get('phase')}")
        if (signal, skill) in seen:
            issues.append(f"routing-map: duplicate entry: {signal}/{skill}")
        seen.add((signal, skill))
    for skill in sorted(signal_routed - covered):
        issues.append(f"{skill}: routed_by signal without routing-map entry")
    return issues


def plan(routing: dict, signals: list[str], phases: list[str]) -> dict:
    order = routing["phases"]
    wanted = set(phases) if phases else set(order)
    models = routing["tiers"]
    chosen, skipped, unmatched = [], [], []
    for signal in sorted(set(signals)):
        entries = [e for e in routing["entries"] if e["signal"] == signal]
        if not entries:
            unmatched.append(signal)
        for entry in entries:
            if entry["phase"] in wanted:
                chosen.append({"signal": signal, "skill": entry["skill"], "tier": entry["tier"],
                               "model": models[entry["tier"]], "phase": entry["phase"]})
            else:
                skipped.append({"signal": signal, "skill": entry["skill"], "phase": entry["phase"]})
    chosen.sort(key=lambda item: (order.index(item["phase"]), item["skill"], item["signal"]))
    return {"plan": chosen, "unmatched": unmatched, "skipped_phase": skipped}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--map", type=Path, default=DEFAULT_MAP)
    sub = parser.add_subparsers(dest="command", required=True)
    plan_parser = sub.add_parser("plan", help="Monta o plano a partir dos sinais observados")
    plan_parser.add_argument("--signals", required=True, help="sinais separados por vírgula")
    plan_parser.add_argument("--phases", default="", help="fases separadas por vírgula (padrão: todas)")
    sub.add_parser("signals", help="Lista sinal<TAB>observe")
    args = parser.parse_args()
    routing = load_map(args.map)
    if args.command == "signals":
        seen = {}
        for entry in routing["entries"]:
            seen.setdefault(entry["signal"], entry["observe"])
        for signal, observe in seen.items():
            print(f"{signal}\t{observe}")
        return 0
    split = lambda text: [item.strip() for item in text.split(",") if item.strip()]
    print(json.dumps(plan(routing, split(args.signals), split(args.phases)), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
