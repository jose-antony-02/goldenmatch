from goldenmatch.datagen import generate
from goldenmatch.evaluate import evaluate
from goldenmatch.matcher import Record, cluster, decide, score_pair
from goldenmatch.normalize import normalize_address, normalize_name, normalize_phone
from goldenmatch.survivorship import golden_record


def test_normalisation():
    assert normalize_name("Bob  O'Neil") == "robert o neil"
    assert normalize_address("12 Oak St.") == "12 oak street"
    assert normalize_phone("(555) 123-4567") == "5551234567"
    assert normalize_phone("+1 555 123 4567") == "5551234567"


def test_same_person_scores_high_and_strangers_low():
    a = Record("1", "Robert Smith", "rob@x.com", "5551234567", "1 Oak Street")
    b = Record("2", "Bob Smith", "rob@x.com", "(555) 123-4567", "1 Oak St")
    c = Record("3", "Maria Garcia", "maria@y.com", "5559998888", "9 Elm Drive")
    assert score_pair(a, b) >= 0.85
    assert score_pair(a, c) < 0.5


def test_missing_fields_are_not_penalised():
    a = Record("1", "John Taylor", "jt@x.com", "", "")
    b = Record("2", "John Taylor", "jt@x.com", "5551112222", "3 Hill Road")
    assert score_pair(a, b) >= 0.9


def test_clustering_and_survivorship():
    recs = [Record("1", "Robert Smith", "r@x.com", "", "1 Oak Street", "2023-01-01"),
            Record("2", "Bob Smith", "r@x.com", "5551234567", "", "2024-06-01"),
            Record("3", "Zed Quill", "z@q.com", "", "", "2024-01-01")]
    groups = cluster(recs, decide(recs))
    assert sorted(map(sorted, groups)) == [["1", "2"], ["3"]]
    g = golden_record(recs[:2])
    assert g["phone"] == "5551234567" and g["address"] == "1 Oak Street"


def test_generation_is_reproducible():
    assert generate(50, seed=3) == generate(50, seed=3)


def test_quality_floor_on_synthetic_set():
    rows = generate(400, seed=7)
    recs = [Record(r["id"], r["name"], r["email"], r["phone"], r["address"], r["updated"]) for r in rows]
    m = evaluate(recs, {r["id"]: r["entity_id"] for r in rows})
    assert m["precision"] >= 0.95 and m["recall"] >= 0.95 and m["pair_completeness"] >= 0.95
