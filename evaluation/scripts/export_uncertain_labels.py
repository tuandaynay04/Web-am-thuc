import csv
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parents[2]

BASE = ROOT / "evaluation/queries/ai_assisted"

SOURCE = BASE / "extended_label_review_ai_draft.csv"

OUTPUT = BASE / "extended_uncertain_review.csv"

with SOURCE.open(
    encoding="utf-8-sig",
    newline=""
) as f:
    reader = csv.DictReader(f)
    rows = list(reader)
    fields = list(reader.fieldnames)

assert len(rows) == 424

positive_queries = {
    r["query_id"]
    for r in rows
    if r["relevance_label"] == "RELEVANT"
}

all_queries = {
    r["query_id"]
    for r in rows
}

priority_queries = all_queries - positive_queries

uncertain = [
    r.copy()
    for r in rows
    if r["relevance_label"] == "UNCERTAIN"
]

assert len(uncertain) == 341

for row in uncertain:

    row["review_priority"] = (
        "HIGH"
        if row["query_id"] in priority_queries
        else "NORMAL"
    )

uncertain.sort(
    key=lambda r: (
        r["review_priority"] != "HIGH",
        r["query_id"],
        r["recipe_id"]
    )
)

if OUTPUT.exists():
    raise FileExistsError(OUTPUT)

with OUTPUT.open(
    "w",
    encoding="utf-8-sig",
    newline=""
) as f:

    writer = csv.DictWriter(
        f,
        fieldnames=fields + ["review_priority"]
    )

    writer.writeheader()
    writer.writerows(uncertain)

priority_counts = Counter(
    r["review_priority"]
    for r in uncertain
)

print("=" * 60)
print("UNCERTAIN LABEL REVIEW")
print("=" * 60)

print("Total queries:", len(all_queries))
print("Total candidate pairs:", len(rows))
print("Uncertain pairs:", len(uncertain))
print("Priority queries:", len(priority_queries))

print("\nPriority distribution:")

for key, value in priority_counts.items():
    print(f"{key}: {value}")

print("\nPriority queries:")

for query_id in sorted(priority_queries):

    count = sum(
        r["query_id"] == query_id
        for r in uncertain
    )

    print(f"{query_id}: {count} uncertain pairs")

print("\nOutput:", OUTPUT)
print("Original labels modified: NO")
print("Corpus modified: NO")
print("Queries modified: NO")
print("Retrieval modified: NO")
print("Export: COMPLETED")
