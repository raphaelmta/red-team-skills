#!/usr/bin/env python3
"""Consistência de ida e volta entre os cartões (card.json) e o mapa de sinais.

Substituto estático e determinístico da avaliação de roteamento por CLI (que depende
de ambiente e é opcional). Para todos os cartões do catálogo, confere que:

1. cada sinal em `signals` de um cartão existe em `routing-map.json` e roteia para a
   própria skill do cartão;
2. todo sinal que o mapa roteia para uma skill está no `signals` do cartão dessa skill
   (nenhum sinal roteado fica sem cartão que o carregue).

Isso garante que o despacho por cartão (tools/cards.py) e o plano por sinal
(tools/routing_map.py) enxergam o mesmo conjunto de pares sinal/skill.
"""
import argparse
import sys
from collections import defaultdict
from pathlib import Path

from card_check import read_card
from routing_map import load_map

PROJECT = Path(__file__).resolve().parents[1]


def check_consistency(root: Path) -> list[str]:
    """Devolve a lista de inconsistências sinal/cartão; vazia quando tudo bate."""
    root = Path(root)
    routing = load_map(root / "skills/routing-map.json")

    map_signals = defaultdict(set)   # skill -> sinais que o mapa roteia para ela
    for entry in routing.get("entries", []):
        skill, signal = entry.get("skill"), entry.get("signal")
        if skill and signal:
            map_signals[skill].add(signal)

    card_signals = {}                # skill -> sinais declarados no cartão
    for path in sorted(root.glob("skills/*/*/card.json")):
        try:
            card = read_card(path)
        except (OSError, ValueError) as exc:
            return [f"{path.parent.name}: card.json ilegível: {exc}"]
        skill = card.get("skill", path.parent.name)
        card_signals[skill] = set(card.get("signals") or [])

    problems = []
    # 1. sinal do cartão precisa existir no mapa e apontar para a própria skill.
    for skill in sorted(card_signals):
        for signal in sorted(card_signals[skill]):
            if signal not in map_signals.get(skill, set()):
                problems.append(
                    f"{skill}: sinal {signal!r} do cartão não roteia para esta skill no routing-map")
    # 2. sinal roteado pelo mapa precisa estar no cartão da skill (ida e volta).
    for skill in sorted(map_signals):
        for signal in sorted(map_signals[skill] - card_signals.get(skill, set())):
            problems.append(
                f"{skill}: sinal {signal!r} roteado no routing-map está ausente do cartão")
    return problems


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", type=Path, default=PROJECT,
                        help="raiz do catálogo (padrão: este repositório)")
    args = parser.parse_args(argv)
    problems = check_consistency(args.root)
    for problem in problems:
        print(problem, file=sys.stderr)
    if problems:
        return 1
    skills = sorted({read_card(p).get("skill", p.parent.name)
                     for p in args.root.glob("skills/*/*/card.json")})
    print(f"OK: cartões e mapa de sinais consistentes ({len(skills)} skills)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
