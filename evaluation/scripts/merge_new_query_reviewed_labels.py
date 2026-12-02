import csv
import hashlib
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parents[2]

BASE = (
    ROOT / "evaluation/queries/ai_assisted/"
    "new_ingredient_queries"
)

V1 = BASE / "label_review_merged.csv"
V2 = BASE / "label_review_v2_draft.csv"
REVIEW = BASE / "label_disagreements_v1_v2_reviewed.csv"

OUT = BASE / "label_review_final_draft.csv"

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

expected_hashes = {
    V1: "c82efe86cccdc57942d665fe0737213b14eea7d6ab61f55f1e26e492449442e8",
    V2: "b5d2029748df743f433d063351a6e8db5e80fa2c6f1c5d6192d8d4b54cbc8e54",
    REVIEW: "eb5a7d1e8fb99a9eeb652c121bb899c1228da4980daf0799ad949835cb98ec76"
}

for path, expected in expected_hashes.items():
    assert sha256(path) == expected, path.name
    print("INPUT CHECKSUM:", path.name, "PASS")

fields, rows1 = read_csv(V1)
_, rows2 = read_csv(V2)
_, reviewed = read_csv(REVIEW)

a = {key(r): r for r in rows1}
b = {key(r): r for r in rows2}
c = {key(r): r for r in reviewed}

assert len(rows1) == len(a) == 1806
assert len(rows2) == len(b) == 1806
assert len(reviewed) == len(c) == 106
assert set(a) == set(b)

disagreements = {
    k for k in a
    if a[k]["relevance_label"]
    != b[k]["relevance_label"]
}

assert len(disagreements) == 106
assert set(c) == disagreements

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

allowed = {
    "RELEVANT",
    "NOT_RELEVANT",
    "UNCERTAIN"
}

result = []
changes = Counter()

for k, original in a.items():

    v2 = b[k]

    for field in immutable:
        assert original[field] == v2[field], (k, field)

    row = original.copy()

    if k in c:
        decision = c[k]

        for field in immutable:
            assert original[field] == decision[field], (
                k, field
            )

        assert decision["v1_label"] == original["relevance_label"]
        assert decision["v2_label"] == v2["relevance_label"]

        label = decision["proposed_final_label"].strip()
        evidence = decision["decision_evidence"].strip()

        assert label in allowed, (k, label)
        assert evidence, (k, "Missing evidence")

        row["relevance_label"] = label

        row["review_notes"] = (
            "V1: " + original["review_notes"]
            + " | V2: " + v2["review_notes"]
            + " | AI-assisted disagreement review: "
            + evidence
        )

        row["reviewer"] = "AI_ASSISTED"

    else:
        assert original["relevance_label"] == v2["relevance_label"]

    row["review_status"] = "AI_DRAFT_PENDING_HUMAN"
    row["independent_annotation"] = "False"

    assert row["relevance_label"] in allowed

    before = original["relevance_label"]
    after = row["relevance_label"]

    if before != after:
        changes[f"{before} -> {after}"] += 1

    result.append(row)

labels = Counter(
    r["relevance_label"] for r in result
)

all_queries = {
    r["query_id"] for r in result
}

positive_queries = {
    r["query_id"] for r in result
    if r["relevance_label"] == "RELEVANT"
}

assert len(result) == 1806
assert len({key(r) for r in result}) == 1806
assert len(all_queries) == 50

assert labels["RELEVANT"] == 86
assert labels["UNCERTAIN"] == 1720
assert labels["NOT_RELEVANT"] == 0

for row in result:
    for field in immutable:
        assert row[field] == a[key(row)][field]

    assert row["independent_annotation"] == "False"

with OUT.open(
    "x",
    encoding="utf-8-sig",
    newline=""
) as f:
    writer = csv.DictWriter(
        f,
        fieldnames=fields
    )

    writer.writeheader()
    writer.writerows(result)

print("\n===== FINAL DRAFT LABEL SUMMARY =====")
print("Total pairs:", len(result))
print("Unique pairs:", len({key(r) for r in result}))
print("Total queries:", len(all_queries))
print("Disagreements processed:", len(c))

print("\nRelevance labels:")
for label in sorted(allowed):
    print(label + ":", labels[label])

print("\nChanges compared with V1:")
print(dict(changes))

print("\nQueries with positive labels:",
      len(positive_queries))

print("Queries without positive labels:",
      len(all_queries - positive_queries))

print("\nQueries without positive labels:")
for qid in sorted(all_queries - positive_queries):
    print(qid)

print("\nIndependent annotations: 0")
print("Human-confirmed labels: 0")
print("Official evaluation: FALSE")
print("Source fields unchanged: PASS")
print("Output:", OUT.relative_to(ROOT))
print("SHA256:", sha256(OUT))
print("FINAL DRAFT MERGE: PASS")
