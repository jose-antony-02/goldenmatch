# goldenmatch

[![CI](https://github.com/jose-antony-02/goldenmatch/actions/workflows/ci.yml/badge.svg)](https://github.com/jose-antony-02/goldenmatch/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![License](https://img.shields.io/badge/license-MIT-green)

Customer record matching and golden-record survivorship for master data management, built around one idea: **every change to the matcher is measured against labelled data, and CI fails if quality drops.**

Duplicate customer records are the core problem in MDM. This project takes a messy list of customers, decides which records are the same person, merges each group into one golden record, and reports exactly how well it did.

No dependencies beyond the Python standard library.

## How it works

```mermaid
flowchart LR
    R[("Customer records")] --> N["Normalise<br/>accents, nicknames,<br/>St to street, phone digits"]
    N --> B["Block<br/>shared name, email<br/>or phone key"]
    B --> S["Score pairs<br/>name, email, phone, address"]
    S --> D{"Score"}
    D -- ">= match" --> M["Match"]
    D -- "between" --> V["Review<br/>human or Judge hook"]
    D -- "< review" --> X["Non-match"]
    M --> C["Cluster<br/>union-find"]
    V -. "if approved" .-> C
    C --> G["Survivorship<br/>one golden record per cluster"]
    G --> E[("Evaluation<br/>precision, recall, CI gate")]
```

| Stage | What it does |
|---|---|
| **Normalise** | Strips accents and punctuation, expands `St`→`street` and `Ltd`→`limited`, maps nicknames (`Bob`→`robert`), reduces phones to 10 digits |
| **Block** | Generates candidate pairs from shared name, email or phone keys so the matcher never compares every record to every other record |
| **Score** | Weighted evidence across name, email, phone and address. A missing field adds nothing and costs nothing. A shared email or phone with a plausible name is near-conclusive, and conflicting strong identifiers cap the score |
| **Decide** | Three outcomes: `match`, `review` (a human or a `Judge` hook decides) and `non-match` |
| **Survive** | Per field, the most frequent value wins, then the most recent, then the most complete. The rules are explicit, so every golden value can be explained |

## Results

Measured on a seeded synthetic set of **702 records across 400 real customers** (typos, nicknames, swapped name order, abbreviated addresses, missing fields), with 410 true duplicate pairs.

| Metric | Value |
|---|---|
| Precision | 0.978 |
| Recall | 0.968 |
| F1 | 0.973 |
| Comparisons avoided by blocking | 98.9% |
| True pairs surviving blocking | 97.8% |
| Entities found / true entities | 399 / 400 |
| Pairs sent to review | 36 |

Choosing the match threshold is a trade-off, and the harness shows it instead of hiding it:

```
match_at precision  recall     f1
    0.75     0.957   0.968  0.962
    0.80     0.968   0.968  0.968
    0.85     0.978   0.968  0.973
    0.90     0.995   0.966  0.980
    0.95     1.000   0.822  0.902
```

Raising the threshold to 0.90 buys precision at almost no cost to recall. Past 0.95, recall collapses. In MDM a false merge is usually worse than a missed duplicate, so 0.90 is the better operating point for a cautious pipeline, and the default of 0.85 is the balanced one.

### Where it still fails

`python -m goldenmatch errors` lists concrete mistakes. The patterns are honest ones:

- **Nickname plus typo defeats blocking.** `Tom Whte` vs `Thomas White` never becomes a candidate pair, so it is lost before scoring. That is the main source of missed duplicates.
- **Same-name strangers.** `Noah Clark` and `Noah Clark` with different emails and phones still score high on name alone.
- **Similar names that share a nickname.** `Tony Martin` vs `Anthony Martinez` crosses the threshold.

These are the next things to improve, and the eval set will say whether each fix helped.

## Usage

```powershell
python -m goldenmatch generate          # seeded synthetic dataset -> data/customers.csv
python -m goldenmatch evaluate          # precision, recall, F1, blocking quality
python -m goldenmatch sweep             # metrics across match thresholds
python -m goldenmatch errors            # concrete false positives and negatives
python -m goldenmatch golden            # write one golden record per cluster
python -m goldenmatch gate              # exit 1 if quality falls below the floor (used in CI)
```

Run from a clone with `PYTHONPATH=src`, or `pip install -e .`. Tests: `pip install pytest && pytest`.

## Review band and the `Judge` hook

Pairs scoring between the review and match thresholds are the genuinely ambiguous ones. `matcher.decide` accepts an optional `Judge` (a one-method protocol) so a second opinion, such as a rules engine, a human queue or a model, can resolve them. Only the hook exists today; nothing in the repo calls an external service.

## Limitations

- The evaluation data is synthetic. It is useful for regression testing and for comparing changes, but real customer data has noise that this generator does not model. Treat the absolute numbers as indicative, not as a production forecast.
- Scoring uses character-level similarity from the standard library. A phonetic or learned similarity would likely help with the failure cases above.
- Pairwise comparison within blocks is quadratic in block size, so very large blocks would need extra keys or caps.

## Why this exists

I work on data integration and master data management day to day, where golden-record logic and match rules decide whether a customer is one row or three. This is a small, fully reproducible version of that problem, with the part that is usually missing in practice: a way to prove a change made matching better rather than just different.

## License

MIT
