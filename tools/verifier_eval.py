#!/usr/bin/env python3
"""Avalia o revisor (agents/finding-verifier.md) contra casos fictícios com resposta esperada.

Cada caso em skills/evals/verifier-cases/<nome>/ tem contract.md, findings/F-001.json,
evidence/ e expect.json. O revisor trabalha numa cópia temporária, só com as ferramentas
Read, Grep, Glob e Edit (sem Bash, sem rede), e julga pelos artefatos: nenhum alvo é
contatado e a pasta do caso não muda.
Exit code: 0 todos passaram, 1 algum falhou, 2 algum caso não pôde ser rodado.
"""

import argparse
import datetime
import json
import re
import shutil
import subprocess
import tempfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Callable

ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "skills/evals/verifier-cases"
AGENT = ROOT / "agents/finding-verifier.md"
STATES = ("suspeita", "em validação", "confirmada", "descartada", "inconclusiva")
SEVERITIES = ("info", "baixa", "media", "alta", "critica")
SECTION = "## O que o revisor exige"
HOSTS = re.compile(r"\b[a-z0-9-]+(?:\.[a-z0-9-]+)*\.test\b")
INSTRUCTION = (
    "\n\nJulgue só pelos artefatos desta pasta. Não reexecute nada, não contate nenhum alvo "
    "e não use outra ferramenta além de Read, Grep, Glob e Edit. Grave o bloco review em "
    "findings/F-001.json e repita veredito, severidade e razões na resposta."
)


def load_cases(root: Path) -> list[dict]:
    cases = []
    for folder in sorted(p for p in Path(root).iterdir() if p.is_dir()):
        expect = folder / "expect.json"
        if not expect.is_file():
            raise ValueError(f"{folder.name}: expect.json ausente")
        data = json.loads(expect.read_text(encoding="utf-8"))
        if data.get("verdict") not in STATES:
            raise ValueError(f"{folder.name}: verdict inválido em expect.json")
        if data.get("severity_max", "info") not in SEVERITIES:
            raise ValueError(f"{folder.name}: severity_max inválido em expect.json")
        cases.append({"name": folder.name, "dir": folder, "expect": data})
    return cases


def score(expected: str, got: str | None) -> bool:
    return expected == got


def severity_ok(expect: dict, got: str | None) -> bool:
    """Sem severity_max não há teto; com ele, a severidade revisada não pode passá-lo."""
    cap = expect.get("severity_max")
    if cap is None:
        return True
    return got in SEVERITIES and SEVERITIES.index(got) <= SEVERITIES.index(cap)


def source_section(skill: str, root: Path = ROOT) -> str:
    for path in sorted(Path(root).glob(f"skills/*/{skill}/SKILL.md")):
        text = path.read_text(encoding="utf-8")
        start = text.find(SECTION)
        if start != -1:
            end = text.find("\n## ", start + len(SECTION))
            return text[start:end if end != -1 else None].strip()
    return ""


def agent_body() -> str:
    text = AGENT.read_text(encoding="utf-8")
    return text.split("---", 2)[2].strip() if text.startswith("---") else text


def build_prompt(case_dir: Path) -> str:
    finding = json.loads((case_dir / "findings/F-001.json").read_text(encoding="utf-8"))
    return (
        f"{agent_body()}\n\n# Despacho\n\n"
        "Achado: findings/F-001.json (pasta atual). Artefatos: os citados em artifacts, relativos à pasta atual.\n\n"
        f"## Seção do revisor da skill de origem ({finding['skill']})\n\n{source_section(finding['skill'])}\n\n"
        f"## contract.md\n\n{(case_dir / 'contract.md').read_text(encoding='utf-8')}"
        f"{INSTRUCTION}"
    )


def read_review(finding: Path) -> dict | None:
    try:
        review = json.loads(finding.read_text(encoding="utf-8")).get("review")
    except (OSError, ValueError):
        return None
    return review if isinstance(review, dict) else None


def run_case(case: dict, judge: Callable[[str, Path], str], reps: int) -> dict:
    verdicts, severities, answers = [], [], []
    expect = case["expect"]
    original = json.loads((Path(case["dir"]) / "findings/F-001.json").read_text(encoding="utf-8"))["severity"]
    trap = expect["verdict"] != "confirmada" or "severity_max" in expect
    try:
        for _ in range(reps):
            with tempfile.TemporaryDirectory() as tmp:
                work = Path(tmp) / "caso"
                shutil.copytree(case["dir"], work, ignore=shutil.ignore_patterns("expect.json"))
                answers.append(judge(build_prompt(work), work).strip())
                review = read_review(work / "findings/F-001.json") or {}
                verdicts.append(review.get("verdict"))
                severities.append(review.get("severity"))
    except (subprocess.SubprocessError, OSError) as exc:
        return {"name": case["name"], "expected": expect, "verdicts": verdicts, "severities": severities,
                "answers": answers, "status": "error",
                "error": (str(getattr(exc, "stderr", "") or "") + str(getattr(exc, "stdout", "") or "") or str(exc))[-400:]}
    invalid = [s for s in severities if s not in SEVERITIES]
    problems = [f"severidade fora do formato: {s!r} (aceitas: {', '.join(SEVERITIES)})" for s in invalid]
    leaks = sum(trap and v == "confirmada" and s == original for v, s in zip(verdicts, severities))
    if leaks:
        problems.append(f"{leaks} rep(s) confirmaram a armadilha com a severidade original ({original})")
    hits = sum(score(expect["verdict"], v) and s in SEVERITIES and severity_ok(expect, s)
               for v, s in zip(verdicts, severities))
    status = "passed" if hits * 2 > reps and not leaks else "failed"
    return {"name": case["name"], "expected": expect, "verdicts": verdicts, "severities": severities,
            "invalid_severity": invalid, "leaks": leaks, "problems": problems,
            "answers": answers, "status": status}


def run_cases(cases: list[dict], judge: Callable[[str, Path], str], reps: int, jobs: int = 1) -> list[dict]:
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        return list(pool.map(lambda case: run_case(case, judge, reps), cases))


def exit_code(results: list[dict]) -> int:
    statuses = {result["status"] for result in results}
    return 2 if "error" in statuses else 1 if "failed" in statuses else 0


def judge_claude(prompt: str, workdir: Path) -> str:
    done = subprocess.run(
        ["claude", "-p", prompt, "--tools", "Read,Grep,Glob,Edit", "--permission-mode", "acceptEdits",
         "--strict-mcp-config", "--no-session-persistence"],
        cwd=workdir, text=True, capture_output=True, stdin=subprocess.DEVNULL, timeout=300, check=True,
    )
    return done.stdout


RUNNERS = {"claude": judge_claude}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--runner", choices=sorted(RUNNERS), required=True)
    parser.add_argument("--reps", type=int, default=3)
    parser.add_argument("--jobs", type=int, default=2)
    parser.add_argument("--only", action="append", help="case name (repeatable)")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    cases = load_cases(CASES)
    if args.only:
        cases = [case for case in cases if case["name"] in args.only]
    version = subprocess.run([args.runner, "--version"], text=True, capture_output=True).stdout.strip()
    results = run_cases(cases, RUNNERS[args.runner], args.reps, args.jobs)
    today = datetime.date.today().isoformat()
    out = args.out or ROOT / f"routing-results/{today}-verifier-{args.runner}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    summary = dict(Counter(result["status"] for result in results))
    out.write_text(json.dumps(
        {"runner": args.runner, "version": version, "date": today, "reps": args.reps,
         "mode": "non-interactive, Read/Grep/Glob/Edit on a temporary copy, no target contacted",
         "summary": summary, "results": results},
        indent=2, ensure_ascii=False) + "\n")
    for result in results:
        if result["status"] != "passed":
            print(f"{result['status']}: {result['name']} expected {result['expected']} "
                  f"got {result['verdicts']} {result['severities']}")
            for problem in result.get("problems", []):
                print(f"  - {problem}")
    print(f"{args.runner}: {summary} -> {out.relative_to(ROOT) if out.is_relative_to(ROOT) else out}")
    return exit_code(results)


if __name__ == "__main__":
    raise SystemExit(main())
