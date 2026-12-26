"""`flood-copilot`: the ranking for Storm Boris in the console, all numbers as JSON, and a page to look at."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from flood_decision.film_data import SHORT
from flood_decision.report import write_report
from flood_decision.storm import load_nysa, load_storm
from flood_decision.study import peaks_against_gauges, ranked, run_study

NOTICE = "Prototype of a hackathon. Not a warning system: in a flood follow IMGW, RCB and the emergency services."


def show_ranking(size: float) -> None:
    network, storm = load_nysa(), load_storm()
    print(f"{size:g} million m3 of new storage, Storm Boris, September 2024")
    print(f"{'place':<22}{'risk':>8}{'points':>8}{'cost M EUR':>12}{'points/M EUR':>14}{'peak m3/s':>14}")
    for place in ranked(network, storm, size):
        change = f"{place.peak_before[0]:.0f} > {place.peak_after[0]:.0f}"
        print(
            f"{SHORT[place.node_id]:<22}{-place.reduction_percent[0]:>7.1f}%{place.points_removed[0]:>8.1f}{place.cost_m_eur[0]:>12.1f}"
            f"{place.score[0]:>14.2f}{change:>14}"
        )
    print("risk: share of the modelled risk of the whole river that the storage removes, points: the same in points")


def show_gauges() -> None:
    print("highest daily flow, m3/s")
    print(f"{'gauge':<14}{'measured':>10}{'model':>8}{'difference':>12}")
    for row in peaks_against_gauges(load_nysa(), load_storm()):
        print(
            f"{row['station']:<14}{row['observed_day_m3s']:>10.0f}{row['model_day_m3s']:>8.0f}"
            f"{row['difference_percent']:>11.1f}%"
        )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="flood-copilot", description=__doc__, epilog=NOTICE)
    commands = parser.add_subparsers(dest="command", required=True)
    rank = commands.add_parser("rank", help="places in order for one storage size")
    rank.add_argument("--size", type=float, default=10.0, help="million m3 (default 10)")
    commands.add_parser("gauges", help="highest daily flow in the model and at four gauges of IMGW")
    results = commands.add_parser("results", help="calculate every number of the README again")
    results.add_argument("-o", "--output", type=Path, default=Path("results.json"))
    results.add_argument("--variants", type=int, default=1000)
    report = commands.add_parser("report", help="write a page with map, flood wave and ranking, works offline")
    report.add_argument("-o", "--output", type=Path, default=Path("outputs/report.html"))
    args = parser.parse_args(argv)
    if args.command == "rank":
        if args.size <= 0:
            parser.error("--size must be positive")
        show_ranking(args.size)
    elif args.command == "gauges":
        show_gauges()
    elif args.command == "results":
        args.output.write_text(json.dumps(run_study(args.variants), indent=1, ensure_ascii=False) + "\n", "utf-8")
        print(f"wrote {args.output}")
    else:
        print(f"wrote {write_report(args.output)}")
    print(NOTICE)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
