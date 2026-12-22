"""Field normalisation applied before any comparison."""
from __future__ import annotations

import re
import unicodedata

ABBREVIATIONS = {
    "st": "street", "rd": "road", "ave": "avenue", "blvd": "boulevard",
    "ln": "lane", "dr": "drive", "apt": "apartment", "ltd": "limited",
    "inc": "incorporated", "corp": "corporation", "co": "company",
}
NICKNAMES = {
    "bob": "robert", "rob": "robert", "bill": "william", "will": "william",
    "liz": "elizabeth", "beth": "elizabeth", "jim": "james", "jon": "john",
    "mike": "michael", "kate": "katherine", "kathy": "katherine",
    "tom": "thomas", "dave": "david", "steve": "steven", "tony": "anthony",
}


def strip_accents(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c))


def normalize_text(value: str | None) -> str:
    if not value:
        return ""
    text = strip_accents(value).lower()
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def normalize_name(value: str | None) -> str:
    tokens = [NICKNAMES.get(t, t) for t in normalize_text(value).split()]
    return " ".join(tokens)


def normalize_address(value: str | None) -> str:
    tokens = [ABBREVIATIONS.get(t, t) for t in normalize_text(value).split()]
    return " ".join(tokens)


def normalize_phone(value: str | None) -> str:
    digits = re.sub(r"\D", "", value or "")
    return digits[-10:] if len(digits) >= 10 else digits


def normalize_email(value: str | None) -> str:
    return (value or "").strip().lower()
