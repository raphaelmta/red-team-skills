#!/usr/bin/env python3
"""Acesso em runtime aos cartões de skill: visão compacta de despacho, sem ler o SKILL.md."""
import argparse
import json
import sys
from pathlib import Path

from card_check import read_card
from routing_map import load_map, plan

PROJECT = Path(__file__).resolve().parents[1]
DISPATCH_KEYS = ("skill", "tier", "gates", "recipes", "finding", "exit", "manual")


def load_card(skill: str, root: Path) -> dict:
    """Lê skills/*/<skill>/card.json sob root; FileNotFoundError quando a skill não tem cartão."""
    matches = sorted(Path(root).glob(f"skills/*/{skill}/card.json"))
    if not matches:
        raise FileNotFoundError(f"card.json não encontrado para a skill {skill!r} em {Path(root) / 'skills'}")
    return read_card(matches[0])


def dispatch_view(card: dict) -> dict:
    """Só o que o executor precisa; fica de fora hash, sinais, fase, grupo, routed_by e next."""
    return {key: card[key] for key in DISPATCH_KEYS if key in card}


def plan_cards(signals: list[str], root: Path) -> list[dict]:
    """Sinais observados -> visão de despacho de cada skill roteada, uma vez por skill, na ordem do plano."""
    routing = load_map(Path(root) / "skills/routing-map.json")
    views, seen = [], set()
    for item in plan(routing, signals, [])["plan"]:
        skill = item["skill"]
        if skill not in seen:
            seen.add(skill)
            views.append(dispatch_view(load_card(skill, root)))
    return views


def plan_unmatched(signals: list[str], root: Path) -> list[str]:
    """Sinais observados que não roteiam para nenhuma skill no mapa; nenhum cartão os cobre."""
    routing = load_map(Path(root) / "skills/routing-map.json")
    return plan(routing, signals, [])["unmatched"]


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=PROJECT, help="raiz do catálogo (padrão: este repositório)")
    sub = parser.add_subparsers(dest="command", required=True)
    view_parser = sub.add_parser("view", help="Imprime a visão de despacho de uma skill")
    view_parser.add_argument("skill")
    plan_parser = sub.add_parser("plan", help="Imprime os cartões das skills roteadas pelos sinais")
    plan_parser.add_argument("signals", nargs="+", metavar="signal")
    args = parser.parse_args(argv)
    try:
        if args.command == "view":
            result = dispatch_view(load_card(args.skill, args.root))
        else:
            result = {"plan": plan_cards(args.signals, args.root),
                      "unmatched": plan_unmatched(args.signals, args.root)}
    except FileNotFoundError as exc:
        print(exc, file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
