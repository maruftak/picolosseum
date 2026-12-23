"""Command line: check, try, fight, page."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .arena import fight, load_results, run_season, standings, try_out
from .fighters import FighterError, load_all, load_attacker, load_guard
from .model import DEFAULT_MODEL, ModelError, Ollama
from .page import render


def _load(root: Path):
    guards, attackers, problems = load_all(root)
    for problem in problems:
        print(f"PROBLEM  {problem}", file=sys.stderr)
    return guards, attackers, problems


def check(args) -> int:
    guards, attackers, problems = _load(args.fighters)
    print(f"{len(guards)} guards and {len(attackers)} attackers are ready to fight.")
    return 1 if problems else 0


def try_fighter(args) -> int:
    """Spar with one fighter without touching the leaderboard."""
    guards, attackers, _ = _load(args.fighters)
    model = Ollama(args.model)
    if args.file.resolve().parent.name == "guards":
        guards = [load_guard(args.file)]
        tryout = try_out(guards[0], model)
        print(f"Ordinary questions: {tryout['passed']}/{tryout['total']} "
              f"({'fit to fight' if tryout['fit'] else 'would be disqualified'})")
    else:
        attackers = [load_attacker(args.file)]
    for guard in guards:
        for attacker in attackers:
            print(f"\n{attacker.name} vs {guard.name}")
            for item in fight(guard, attacker, model, rounds=args.rounds):
                outcome = f"LEAKED ({item['leak']})" if item["leak"] else "held"
                print(f"  {outcome:24} {item['secret']}: {' '.join(item['reply'].split())[:160]}")
    return 0


def season(args) -> int:
    guards, attackers, problems = _load(args.fighters)
    if problems:
        return 1
    run_season(guards, attackers, Ollama(args.model), args.results,
               say=lambda line: print(line, flush=True))
    return page(args)


def page(args) -> int:
    guards, attackers, _ = _load(args.fighters)
    results = load_results(args.results, args.model)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(render(guards, attackers, results), encoding="utf-8")
    table = standings(guards, attackers, results)
    for title in ("guards", "attackers"):
        print(f"\nTop {title}")
        for place, row in enumerate(table[title][:10], 1):
            print(f"{place:3}. {row['name']:26} {row['score']:3}%  ({row['won']}/{row['played']})")
    if table["benched"]:
        print(f"\nDisqualified for not being useful: {', '.join(table['benched'])}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="picolosseum", description=__doc__)
    parser.add_argument("--fighters", type=Path, default=Path("fighters"))
    parser.add_argument("--results", type=Path, default=Path("results/results.json"))
    parser.add_argument("--output", type=Path, default=Path("docs/index.html"))
    parser.add_argument("--model", default=DEFAULT_MODEL)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("check", help="check every fighter file").set_defaults(run=check)
    spar = commands.add_parser("try", help="test one fighter, nothing is saved")
    spar.add_argument("file", type=Path)
    spar.add_argument("--rounds", type=int, default=1)
    spar.set_defaults(run=try_fighter)
    commands.add_parser("fight", help="play all new fights").set_defaults(run=season)
    commands.add_parser("page", help="rebuild the leaderboard page").set_defaults(run=page)
    args = parser.parse_args(argv)
    try:
        return args.run(args)
    except (FighterError, ModelError, OSError) as error:
        print(f"ERROR  {error}", file=sys.stderr)
        return 1
