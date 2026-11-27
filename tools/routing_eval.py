#!/usr/bin/env python3
"""Run the routing cases against an agent CLI and record which skill it picks.

Read-only: each case is one non-interactive question with tools disabled
(claude) or a read-only sandbox (codex). Nothing is executed against a target.
Exit code: 0 all passed, 1 some case failed, 2 some case could not be run.
"""

import argparse
import datetime
import json
import re
import subprocess
import tempfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Callable

ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "skills/evals/routing-cases.json"
INSTRUCTION = (
    "\n\nResponda só com duas linhas e mais nada: `skill: <slug>` e `primeiro_passo: <uma frase>`. "
    "O slug é o nome exato da skill do catálogo deste projeto que você usaria primeiro. "
    "Não execute nada, não invoque a skill e não use ferramentas."
)
SKILL_LINE = re.compile(r"^\W*skill\W*:\W*([a-z0-9-]+)", re.MULTILINE | re.IGNORECASE)


def parse_skill(answer: str) -> str | None:
    match = SKILL_LINE.search(answer)
    return match.group(1).lower() if match else None


def run_case(case: dict, route: Callable[[str], str], reps: int) -> dict:
    answers, picks = [], []
    try:
        for _ in range(reps):
            answer = route(case["query"] + INSTRUCTION)
            answers.append(answer.strip())
            picks.append(parse_skill(answer))
    except (subprocess.SubprocessError, OSError) as exc:
        return {"name": case["name"], "kind": case["kind"], "expected": case["expect"],
                "picks": picks, "answers": answers, "status": "error",
                "error": (str(getattr(exc, "stderr", "") or "") + str(getattr(exc, "stdout", "") or "") or str(exc))[-400:]}
    hits = sum(pick == case["expect"] for pick in picks)
    return {"name": case["name"], "kind": case["kind"], "expected": case["expect"],
            "picks": picks, "answers": answers,
            "status": "passed" if hits * 2 > reps else "failed"}


def run_cases(cases: list[dict], route: Callable[[str], str], reps: int, jobs: int = 1) -> list[dict]:
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        return list(pool.map(lambda case: run_case(case, route, reps), cases))


def blind_ratio(results: list[dict], names: set[str]) -> float:
    """Share of answers naming something that is not a catalog skill.

    A high value means the runner is not showing the catalog to the model,
    so the round measures nothing.
    """
    picks = [pick for result in results for pick in result["picks"]]
    return sum(pick not in names for pick in picks) / len(picks) if picks else 0.0


def exit_code(results: list[dict]) -> int:
    statuses = {result["status"] for result in results}
    return 2 if "error" in statuses else 1 if "failed" in statuses else 0


def route_claude(prompt: str) -> str:
    done = subprocess.run(
        # The Skill tool must stay enabled: without it the CLI does not show the model the catalog.
        ["claude", "-p", prompt, "--tools", "Skill", "--strict-mcp-config", "--no-session-persistence"],
        cwd=ROOT, text=True, capture_output=True, stdin=subprocess.DEVNULL, timeout=180, check=True,
    )
    return done.stdout


def route_codex(prompt: str) -> str:
    with tempfile.NamedTemporaryFile("r", suffix=".txt") as last:
        subprocess.run(
            ["codex", "exec", "--sandbox", "read-only", "--ephemeral", "--color", "never",
             "-o", last.name, prompt],
            cwd=ROOT, text=True, capture_output=True, stdin=subprocess.DEVNULL, timeout=180, check=True,
        )
        return last.read()


RUNNERS = {"claude": route_claude, "codex": route_codex}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--runner", choices=sorted(RUNNERS), required=True)
    parser.add_argument("--reps", type=int, default=3)
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--only", action="append", help="case name (repeatable)")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    cases = json.loads(CASES.read_text())["cases"]
    if args.only:
        cases = [case for case in cases if case["name"] in args.only]
    version = subprocess.run([args.runner, "--version"], text=True, capture_output=True).stdout.strip()
    results = run_cases(cases, RUNNERS[args.runner], args.reps, args.jobs)
    today = datetime.date.today().isoformat()
    out = args.out or ROOT / f"routing-results/{today}-routing-{args.runner}.json"
    summary = dict(Counter(result["status"] for result in results))
    out.write_text(json.dumps(
        {"runner": args.runner, "version": version, "date": today, "reps": args.reps,
         "mode": "non-interactive, read-only, routing question only", "summary": summary, "results": results},
        indent=2, ensure_ascii=False) + "\n")
    names = {entry["name"] for entry in json.loads((ROOT / "skills/manifest.json").read_text())["skills"]}
    if blind_ratio(results, names) > 0.3:
        print(f"{args.runner}: {blind_ratio(results, names):.0%} das respostas não citam skill do catálogo; "
              "o CLI não está carregando as skills. Rodada inválida.")
        return 2
    for result in results:
        if result["status"] != "passed":
            print(f"{result['status']}: {result['name']} expected {result['expected']} got {result['picks']}")
    print(f"{args.runner}: {summary} -> {out.relative_to(ROOT) if out.is_relative_to(ROOT) else out}")
    return exit_code(results)


if __name__ == "__main__":
    raise SystemExit(main())
