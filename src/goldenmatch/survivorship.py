"""Build one golden record per cluster using explicit, auditable rules."""
from __future__ import annotations

from collections import Counter

from .matcher import Record

FIELDS = ("name", "email", "phone", "address")


def golden_record(members: list[Record]) -> dict[str, str]:
    """Per field: most frequent non-empty value, ties broken by most recent source record,
    then by longest value (more complete)."""
    golden: dict[str, str] = {"source_ids": ",".join(sorted(m.id for m in members))}
    for field in FIELDS:
        values = [(getattr(m, field), m.updated) for m in members if getattr(m, field)]
        if not values:
            golden[field] = ""
            continue
        counts = Counter(v for v, _ in values)
        newest = {}
        for v, upd in values:
            newest[v] = max(newest.get(v, ""), upd)
        golden[field] = max(counts, key=lambda v: (counts[v], newest[v], len(v)))
    return golden
