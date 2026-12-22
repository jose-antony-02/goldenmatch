"""Seeded synthetic customer data with known duplicates, so results are reproducible."""
from __future__ import annotations

import csv
import random
from pathlib import Path

FIRST = ["Robert", "William", "Elizabeth", "James", "John", "Michael", "Katherine", "Thomas",
         "David", "Steven", "Anthony", "Priya", "Arjun", "Maria", "Sofia", "Liam", "Noah",
         "Emma", "Olivia", "Aisha", "Omar", "Chen", "Yuki", "Lucas", "Hannah"]
LAST = ["Smith", "Johnson", "Brown", "Taylor", "Anderson", "Thomas", "Jackson", "White",
        "Harris", "Martin", "Thompson", "Garcia", "Martinez", "Robinson", "Clark", "Lewis",
        "Walker", "Hall", "Allen", "Young", "King", "Wright", "Scott", "Green", "Baker"]
STREETS = ["Oak Street", "Maple Avenue", "Cedar Road", "Pine Lane", "Elm Drive",
           "Lake Boulevard", "Hill Street", "River Road", "Park Avenue", "Sunset Drive"]
NICK = {"Robert": "Bob", "William": "Bill", "Elizabeth": "Liz", "James": "Jim",
        "Michael": "Mike", "Katherine": "Kate", "Thomas": "Tom", "David": "Dave",
        "Steven": "Steve", "Anthony": "Tony"}
ABBR = {"Street": "St", "Avenue": "Ave", "Road": "Rd", "Lane": "Ln", "Drive": "Dr", "Boulevard": "Blvd"}


def _typo(s: str, rng: random.Random) -> str:
    if len(s) < 4:
        return s
    i = rng.randrange(1, len(s) - 1)
    kind = rng.choice(["drop", "swap", "dup"])
    if kind == "drop":
        return s[:i] + s[i + 1:]
    if kind == "swap":
        return s[:i] + s[i + 1] + s[i] + s[i + 2:]
    return s[:i] + s[i] + s[i:]


def _variant(base: dict, rng: random.Random) -> dict:
    v = dict(base)
    first, last = v["name"].split(" ", 1)
    if rng.random() < 0.35 and first in NICK:
        first = NICK[first]
    if rng.random() < 0.30:
        last = _typo(last, rng)
    if rng.random() < 0.15:
        first = _typo(first, rng)
    v["name"] = f"{last}, {first}" if rng.random() < 0.15 else f"{first} {last}"
    if rng.random() < 0.20:
        v["email"] = ""
    elif rng.random() < 0.15:
        v["email"] = _typo(v["email"], rng)
    if rng.random() < 0.25:
        v["phone"] = ""
    elif rng.random() < 0.5:
        d = v["phone"]
        v["phone"] = f"({d[:3]}) {d[3:6]}-{d[6:]}"
    if rng.random() < 0.25:
        v["address"] = ""
    else:
        for long, short in ABBR.items():
            v["address"] = v["address"].replace(long, short if rng.random() < 0.6 else long)
    v["updated"] = f"2024-{rng.randint(1, 12):02d}-{rng.randint(1, 28):02d}"
    return v


def generate(n_entities: int = 400, seed: int = 7) -> list[dict]:
    rng = random.Random(seed)
    rows: list[dict] = []
    seen: set[tuple[str, str]] = set()
    rid = 0
    for e in range(n_entities):
        while True:
            f, l = rng.choice(FIRST), rng.choice(LAST)
            if (f, l) not in seen or rng.random() < 0.08:  # a few genuine same-name strangers
                seen.add((f, l))
                break
        base = {
            "name": f"{f} {l}",
            "email": f"{f.lower()}.{l.lower()}{rng.randint(1, 99)}@example.com",
            "phone": "".join(str(rng.randint(0, 9)) for _ in range(10)),
            "address": f"{rng.randint(1, 999)} {rng.choice(STREETS)}",
        }
        copies = rng.choices([1, 2, 3, 4], weights=[45, 35, 15, 5])[0]
        for c in range(copies):
            rec = base if c == 0 else _variant(base, rng)
            rec = dict(rec)
            rec.setdefault("updated", f"2023-{rng.randint(1, 12):02d}-{rng.randint(1, 28):02d}")
            rows.append({"id": f"R{rid:05d}", "entity_id": f"E{e:04d}", **rec})
            rid += 1
    rng.shuffle(rows)
    return rows


def write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    cols = ["id", "entity_id", "name", "email", "phone", "address", "updated"]
    with path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
