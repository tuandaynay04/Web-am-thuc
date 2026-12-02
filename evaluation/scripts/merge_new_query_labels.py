import csv
import hashlib
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parents[2]

BASE = (
    ROOT / "evaluation/queries/ai_assisted/"
    "new_ingredient_queries"
)

ORIGINAL = BASE / "label_review_blind.csv"
ROUND2 = BASE / "label_review_blind_ai_round2.csv"
ROUND3 = BASE / "label_review_priority_round3_labeled.csv"

OUT = BASE / "label_review_merged.csv"

def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def read_csv(path):
    with path.open(
        encoding="utf-8-sig",
        newline=""
    ) as f:
        reader = csv.DictReader(f)
        return reader.fieldnames, list(reader)

def key(row):
    return row["query_id"], row["recipe_id"]

assert sha256(ROUND2) == (
    "9d8d3be98a995b3bc8636a81d2637e490"
    "719b84352b6bf3a1ab1295273eeb07d"
)

assert sha256(ROUND3) == (
    "9a6f3540ac23589318ff99b0ddc0d927f"
    "3677a74d36a94e7b74e451bc258a716"
)

fields, original = read_csv(ORIGINAL)
fields2, round2 = read_csv(ROUND2)
fields3, round3 = read_csv(ROUND3)

assert len(original) == 1806
assert len(round2) == 1806
assert len(round3) == 1305

original_map = {
    key(row): row for row in original
}

merged = {
    key(row): row.copy() for row in round2
}

round3_map = {
    key(row): row for row in round3
}

assert len(original_map) == 1806
assert len(merged) == 1806
assert len(round3_map) == 1305

assert set(original_map) == set(merged)
assert set(round3_map).issubset(merged)

immutable = [
    "query_id",
    "query_text",
    "pantry",
    "recipe_id",
    "recipe_title",
    "original_ingredients",
    "ingredient_details",
    "directions"
]

for k, row in merged.items():
    for field in immutable:
        assert row[field] == original_map[k][field], (
            f"Source changed: {k} / {field}"
        )

editable = [
    "relevance_label",
    "name_feasibility_label",
    "review_status",
    "reviewer",
    "review_notes"
]

changes = Counter()

for k, row in round3_map.items():

    old = merged[k]

    for field in immutable:
        assert row[field] == old[field], (
            f"Source changed: {k} / {field}"
        )

    assert old["relevance_label"] in {
        "UNCERTAIN", "UNJUDGED"
    }

    before = old["relevance_label"]
    after = row["relevance_label"]

    if before != after:
        changes[f"{before} -> {after}"] += 1

    for field in editable:
        old[field] = row[field]

    old["independent_annotation"] = "False"

rows = list(merged.values())

labels = Counter(
    row["relevance_label"] for row in rows
)

feasibility = Counter(
    row["name_feasibility_label"] for row in rows
)

statuses = Counter(
    row["review_status"] for row in rows
)

assert len(rows) == 1806

assert labels["RELEVANT"] == 86
assert labels["UNCERTAIN"] == 1720
assert labels["NOT_RELEVANT"] == 0

assert all(
    row["independent_annotation"].strip().lower()
    == "false"
    for row in rows
)

all_queries = {
    row["query_id"] for row in rows
}

positive_queries = {
    row["query_id"] for row in rows
    if row["relevance_label"] == "RELEVANT"
}

assert len(all_queries) == 50
assert len(positive_queries) == 17

if OUT.exists():
    raise SystemExit("STOP: Merged file already exists")

with OUT.open(
    "w",
    encoding="utf-8-sig",
    newline=""
) as f:
    writer = csv.DictWriter(
        f,
        fieldnames=fields2
    )

    writer.writeheader()
    writer.writerows(rows)

print("===== MERGED LABEL SUMMARY =====")
print("Total pairs:", len(rows))
print("Unique pairs:", len(merged))
print("Queries:", len(all_queries))

print("\nRelevance labels:")
for label, count in labels.items():
    print(label + ":", count)

print("\nFeasibility labels:")
for label, count in feasibility.items():
    print(label + ":", count)

print("\nReview statuses:")
for status, count in statuses.items():
    print(status + ":", count)

print("\nRound 3 changes:", dict(changes))

print("\nQueries with positive labels:",
      len(positive_queries))

print("Queries without positive labels:",
      len(all_queries - positive_queries))

print("\nPending queries:")
for qid in sorted(all_queries - positive_queries):
    print(qid)

print("\nIndependent annotations: 0")
print("Source fields unchanged: PASS")
print("Output:", OUT.relative_to(ROOT))
print("SHA256:", sha256(OUT))
print("MERGE VALIDATION: PASS")
