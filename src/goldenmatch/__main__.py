"""CLI: python -m goldenmatch {generate,evaluate,sweep,errors,golden}"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

from .datagen import generate, write_csv
from .evaluate import errors, evaluate, load, sweep
from .matcher import cluster, decide
from .survivorship import golden_record


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="goldenmatch")
    sub = ap.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("generate", help="write a seeded synthetic dataset")
    g.add_argument("--out", default="data/customers.csv")
    g.add_argument("--entities", type=int, default=400)
    g.add_argument("--seed", type=int, default=7)
    for name in ("evaluate", "sweep", "errors", "golden", "gate"):
        p = sub.add_parser(name)
        p.add_argument("--data", default="data/customers.csv")
        if name == "golden":
            p.add_argument("--out", default="data/golden.csv")
    args = ap.parse_args(argv)

    if args.cmd == "generate":
        rows = generate(args.entities, args.seed)
        write_csv(Path(args.out), rows)
        print(f"wrote {len(rows)} records for {args.entities} entities to {args.out}")
        return 0

    records, truth = load(Path(args.data))
    if args.cmd == "evaluate":
        print(json.dumps(evaluate(records, truth), indent=2))
    elif args.cmd == "gate":
        m = evaluate(records, truth)
        floor = {"precision": 0.95, "recall": 0.95, "pair_completeness": 0.95}
        bad = {k: m[k] for k, v in floor.items() if m[k] < v}
        print("gate:", "FAIL " + str(bad) if bad else "pass", floor)
        return 1 if bad else 0
    elif args.cmd == "sweep":
        print(f"{'match_at':>8} {'precision':>9} {'recall':>7} {'f1':>6} {'review':>7}")
        for r in sweep(records, truth):
            print(f"{r['match_at']:>8.2f} {r['precision']:>9.3f} {r['recall']:>7.3f} "
                  f"{r['f1']:>6.3f} {r['review_queue']:>7}")
    elif args.cmd == "errors":
        print(json.dumps(errors(records, truth), indent=2))
    elif args.cmd == "golden":
        by_id = {r.id: r for r in records}
        out = [golden_record([by_id[i] for i in grp]) for grp in cluster(records, decide(records))]
        path = Path(args.out)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(out[0]))
            w.writeheader()
            w.writerows(out)
        print(f"wrote {len(out)} golden records to {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
