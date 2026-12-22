"""Blocking, pairwise scoring and clustering of customer records."""
from __future__ import annotations

from dataclasses import dataclass
from difflib import SequenceMatcher
from itertools import combinations
from typing import Iterable, Protocol

from .normalize import (normalize_address, normalize_email, normalize_name,
                        normalize_phone)

MATCH_THRESHOLD = 0.85
REVIEW_THRESHOLD = 0.70


@dataclass(frozen=True)
class Record:
    id: str
    name: str = ""
    email: str = ""
    phone: str = ""
    address: str = ""
    updated: str = ""  # ISO date, used by survivorship


class Judge(Protocol):
    """Optional second opinion for pairs in the review band (hook, not required)."""

    def decide(self, a: Record, b: Record, score: float) -> bool: ...


def _ratio(a: str, b: str) -> float:
    if not a or not b:
        return 0.0
    return SequenceMatcher(None, a, b).ratio()


def _token_overlap(a: str, b: str) -> float:
    ta, tb = set(a.split()), set(b.split())
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / len(ta | tb)


def name_similarity(a: str, b: str) -> float:
    a, b = normalize_name(a), normalize_name(b)
    # sorted tokens make "Smith John" and "John Smith" agree
    sa, sb = " ".join(sorted(a.split())), " ".join(sorted(b.split()))
    return max(_ratio(a, b), _ratio(sa, sb), _token_overlap(a, b))


def score_pair(a: Record, b: Record) -> float:
    """Weighted evidence in [0, 1]. Missing fields contribute nothing, not a penalty."""
    ea, eb = normalize_email(a.email), normalize_email(b.email)
    pa, pb = normalize_phone(a.phone), normalize_phone(b.phone)
    parts: list[tuple[float, float]] = []  # (weight, similarity)
    parts.append((0.40, name_similarity(a.name, b.name)))
    if ea and eb:
        parts.append((0.25, 1.0 if ea == eb else _ratio(ea, eb) * 0.8))
    if pa and pb:
        parts.append((0.20, 1.0 if pa == pb else 0.0))
    aa, ab = normalize_address(a.address), normalize_address(b.address)
    if aa and ab:
        parts.append((0.15, _ratio(aa, ab)))
    total = sum(w for w, _ in parts)
    score = sum(w * s for w, s in parts) / total
    # a shared strong identifier with a plausible name is near-conclusive
    if ((ea and ea == eb) or (pa and pa == pb)) and name_similarity(a.name, b.name) >= 0.5:
        score = max(score, 0.9)
    # strong identifiers all disagreeing caps the score
    if ea and eb and pa and pb and ea != eb and pa != pb:
        score = min(score, 0.8)
    return round(score, 4)


def block_keys(r: Record) -> set[str]:
    keys: set[str] = set()
    tokens = normalize_name(r.name).split()
    if tokens:
        keys.add("n:" + sorted(tokens)[-1][:4] + tokens[0][:1])
        keys.add("n2:" + "".join(sorted(t[:3] for t in tokens)))
    if normalize_email(r.email):
        keys.add("e:" + normalize_email(r.email))
    if normalize_phone(r.phone):
        keys.add("p:" + normalize_phone(r.phone))
    return keys


def candidate_pairs(records: Iterable[Record]) -> set[tuple[str, str]]:
    blocks: dict[str, list[str]] = {}
    for r in records:
        for k in block_keys(r):
            blocks.setdefault(k, []).append(r.id)
    pairs: set[tuple[str, str]] = set()
    for ids in blocks.values():
        for a, b in combinations(sorted(set(ids)), 2):
            pairs.add((a, b))
    return pairs


@dataclass
class Decision:
    a: str
    b: str
    score: float
    verdict: str  # "match" | "review" | "non-match"


def decide(records: list[Record], judge: Judge | None = None,
           match_at: float = MATCH_THRESHOLD, review_at: float = REVIEW_THRESHOLD) -> list[Decision]:
    by_id = {r.id: r for r in records}
    out: list[Decision] = []
    for a, b in sorted(candidate_pairs(records)):
        s = score_pair(by_id[a], by_id[b])
        if s >= match_at:
            verdict = "match"
        elif s >= review_at:
            verdict = "review"
            if judge is not None:
                verdict = "match" if judge.decide(by_id[a], by_id[b], s) else "non-match"
        else:
            verdict = "non-match"
        out.append(Decision(a, b, s, verdict))
    return out


def cluster(records: list[Record], decisions: list[Decision]) -> list[list[str]]:
    parent = {r.id: r.id for r in records}

    def find(x: str) -> str:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for d in decisions:
        if d.verdict == "match":
            parent[find(d.a)] = find(d.b)
    groups: dict[str, list[str]] = {}
    for r in records:
        groups.setdefault(find(r.id), []).append(r.id)
    return list(groups.values())
