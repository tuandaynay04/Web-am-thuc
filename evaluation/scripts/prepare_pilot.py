import json
import hashlib
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parents[2]

SOURCE = (
    ROOT / "evaluation/queries/annotations/annotations_draft.json"
)

OUTPUT = (
    ROOT / "evaluation/queries/pilot/pilot_queries_50.json"
)

CORPUS = (
    ROOT / "data/processed/recipenlg_canonical.json"
)

queries = json.loads(
    SOURCE.read_text(encoding="utf-8")
)

recipes = json.loads(
    CORPUS.read_text(encoding="utf-8")
)

recipe_ids = {
    str(r["source_row_id"])
    for r in recipes
}

assert len(queries) == 50

assert len({
    q["query_id"] for q in queries
}) == 50

pilot = []

for query in queries:

    candidates = list(map(
        str,
        query["candidate_recipe_ids"]
    ))

    if len(candidates) != 1:
        raise ValueError(
            f"Invalid candidate count: {query['query_id']}"
        )

    if not set(candidates).issubset(recipe_ids):
        raise ValueError(
            f"Invalid recipe ID: {query['query_id']}"
        )

    pilot.append({
        "query_id": query["query_id"],
        "query_type": query["query_type"],
        "query_text": query["query_text"],
        "target_recipe_id": candidates[0],
        "label_status": "UNVERIFIED_CANDIDATE",
        "independent_annotation": False,
    })

OUTPUT.parent.mkdir(
    parents=True,
    exist_ok=True
)

content = json.dumps(
    pilot,
    ensure_ascii=False,
    indent=2
)

if OUTPUT.exists():
    if OUTPUT.read_text(encoding="utf-8") != content:
        raise ValueError("Pilot dataset already exists and differs")

OUTPUT.write_text(
    content,
    encoding="utf-8"
)

checksum = hashlib.sha256(
    OUTPUT.read_bytes()
).hexdigest()

print("=" * 60)
print("PILOT EVALUATION DATASET")
print("=" * 60)

print("Corpus size:", len(recipes))
print("Total queries:", len(pilot))

for key, value in Counter(
    q["query_type"] for q in pilot
).items():
    print(key, ":", value)

print("Target recipe IDs:", len(pilot))
print("Confirmed relevance labels: 0")
print("Independent annotations: 0")
print("Evaluation metric: Hit@5")
print("Evaluation status: PILOT ONLY")
print("SHA256:", checksum)
print("Output:", OUTPUT)
print("STRUCTURAL VALIDATION: PASS")
