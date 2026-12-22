"""Evaluation harness: scores the matcher against labelled ground truth."""
from __future__ import annotations

import csv
from itertools import combinations
from pathlib import Path

from .matcher import (MATCH_THRESHOLD, REVIEW_THRESHOLD, Record, candidate_pairs,
                      cluster, decide)


def load(path: Path) -> tuple[list[Record], dict[str, str]]:
    records, truth = [], {}
    with path.open(newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            truth[row["id"]] = row["entity_id"]
            records.append(Record(row["id"], row["name"], row["email"], row["phone"],
                                  row["address"], row["updated"]))
    return records, truth


def _prf(tp: int, fp: int, fn: int) -> tuple[float, float, float]:
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    f = 2 * p * r / (p + r) if p + r else 0.0
    return p, r, f


def evaluate(records: list[Record], truth: dict[str, str],
             match_at: float = MATCH_THRESHOLD, review_at: float = REVIEW_THRESHOLD) -> dict:
    ids = [r.id for r in records]
    true_pairs = {(a, b) for a, b in combinations(sorted(ids), 2) if truth[a] == truth[b]}
    total_pairs = len(ids) * (len(ids) - 1) // 2

    cands = candidate_pairs(records)
    decisions = decide(records, match_at=match_at, review_at=review_at)
    predicted = {(d.a, d.b) for d in decisions if d.verdict == "match"}
    review = [d for d in decisions if d.verdict == "review"]
    review_true = sum(1 for d in review if truth[d.a] == truth[d.b])

    tp = len(predicted & true_pairs)
    p, r, f = _prf(tp, len(predicted - true_pairs), len(true_pairs - predicted))

    # pair completeness: how many true pairs survive blocking at all
    completeness = len(cands & true_pairs) / len(true_pairs) if true_pairs else 1.0
    clusters = cluster(records, decisions)
    return {
        "records": len(ids),
        "true_entities": len(set(truth.values())),
        "predicted_entities": len(clusters),
        "true_duplicate_pairs": len(true_pairs),
        "candidate_pairs": len(cands),
        "reduction_ratio": round(1 - len(cands) / total_pairs, 4) if total_pairs else 0.0,
        "pair_completeness": round(completeness, 4),
        "precision": round(p, 4),
        "recall": round(r, 4),
        "f1": round(f, 4),
        "review_queue": len(review),
        "review_queue_true_matches": review_true,
    }


def sweep(records: list[Record], truth: dict[str, str],
          thresholds: tuple[float, ...] = (0.70, 0.75, 0.80, 0.85, 0.90, 0.95)) -> list[dict]:
    return [{"match_at": t, **evaluate(records, truth, match_at=t)} for t in thresholds]


def errors(records: list[Record], truth: dict[str, str], limit: int = 10) -> dict[str, list[str]]:
    """Concrete false positives / false negatives, for error analysis."""
    by_id = {r.id: r for r in records}
    cands = candidate_pairs(records)
    decisions = {(d.a, d.b): d for d in decide(records)}
    fp, fn = [], []
    for (a, b), d in decisions.items():
        same = truth[a] == truth[b]
        if d.verdict == "match" and not same:
            fp.append(f"{d.score:.2f} | {by_id[a].name} <> {by_id[b].name}")
    ids = sorted(by_id)
    for a, b in combinations(ids, 2):
        if truth[a] == truth[b] and decisions.get((a, b)) is None or \
                truth[a] == truth[b] and decisions[(a, b)].verdict != "match":
            why = "blocked out" if (a, b) not in cands else f"score {decisions[(a, b)].score:.2f}"
            fn.append(f"{why} | {by_id[a].name} <> {by_id[b].name}")
    return {"false_positives": fp[:limit], "false_negatives": fn[:limit]}
