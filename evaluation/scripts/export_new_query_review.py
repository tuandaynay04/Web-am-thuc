import csv
import json
import random
import hashlib
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parents[2]

BASE = (
    ROOT / "evaluation/queries/ai_assisted/"
    "new_ingredient_queries"
)

CORPUS = ROOT / "data/processed/recipenlg_canonical.json"
POOL = BASE / "candidate_pool_expanded.json"

OUT = BASE / "label_review_blind.csv"

EXPECTED = {
    CORPUS: "196ee9ba05bc07c728d5fc00af25bd8524432adee6c2d1a3d29822ce8cc572d8",
    POOL: "2eddec0bccc5bffc82ae1e9f5ed0dd5a8d829cdf61307bf0a26824f8ca9266f4"
}

def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

for path, expected in EXPECTED.items():
    assert sha256(path) == expected, (
        f"Checksum mismatch: {path}"
    )

if OUT.exists():
    raise SystemExit("STOP: Review file already exists")

recipes = json.loads(
    CORPUS.read_text(encoding="utf-8")
)

pool = json.loads(
    POOL.read_text(encoding="utf-8")
)

assert len(recipes) == 1000
assert len(pool["results"]) == 50

recipe_map = {
    str(recipe["source_row_id"]): recipe
    for recipe in recipes
}

assert len(recipe_map) == 1000

rows = []
pairs = set()

for query in pool["results"]:

    qid = query["query_id"]

    for candidate in query["candidates"]:

        rid = str(candidate["recipe_id"])
        key = (qid, rid)

        assert key not in pairs
        pairs.add(key)

        recipe = recipe_map[rid]

        ingredient_details = []

        for item in recipe["normalized_ingredients"]:
            ingredient_details.append({
                "original_text": item.get("original_text"),
                "canonical_name": item.get("canonical_name"),
                "optional": item.get("optional", False)
            })

        original_ingredients = [
            item["original_text"]
            for item in ingredient_details
            if item["original_text"]
        ]

        rows.append({
            "query_id": qid,
            "query_text": query["query_text"],
            "pantry": "; ".join(query["ingredients"]),
            "recipe_id": rid,
            "recipe_title": recipe["title"],
            "original_ingredients": json.dumps(
                original_ingredients,
                ensure_ascii=False
            ),
            "ingredient_details": json.dumps(
                ingredient_details,
                ensure_ascii=False
            ),
            "directions": json.dumps(
                recipe.get("directions", []),
                ensure_ascii=False
            ),
            "relevance_label": "UNJUDGED",
            "name_feasibility_label": "UNVERIFIED",
            "review_status": "PENDING_REVIEW",
            "reviewer": "",
            "review_notes": "",
            "independent_annotation": False
        })

assert len(rows) == 1806
assert len(pairs) == 1806

# Shuffle deterministically to hide retrieval ordering.
random.Random(42).shuffle(rows)

fields = [
    "query_id",
    "query_text",
    "pantry",
    "recipe_id",
    "recipe_title",
    "original_ingredients",
    "ingredient_details",
    "directions",
    "relevance_label",
    "name_feasibility_label",
    "review_status",
    "reviewer",
    "review_notes",
    "independent_annotation"
]

with OUT.open(
    "w",
    encoding="utf-8-sig",
    newline=""
) as f:

    writer = csv.DictWriter(
        f,
        fieldnames=fields
    )

    writer.writeheader()
    writer.writerows(rows)

with OUT.open(
    encoding="utf-8-sig",
    newline=""
) as f:
    verified = list(csv.DictReader(f))

assert len(verified) == 1806

assert {
    (row["query_id"], row["recipe_id"])
    for row in verified
} == pairs

assert all(
    row["relevance_label"] == "UNJUDGED"
    for row in verified
)

for path, expected in EXPECTED.items():
    assert sha256(path) == expected

counts = Counter(
    row["query_id"] for row in verified
)

print("===== BLIND REVIEW EXPORT =====")
print("Total queries:", len(counts))
print("Total review pairs:", len(verified))
print("Unique pairs:", len(pairs))
print("Confirmed labels: 0")
print("Retrieval ranks hidden: YES")
print("Retrieval scores hidden: YES")
print("Candidate sources hidden: YES")
print("Shuffle seed: 42")
print("Original inputs unchanged: PASS")
print("Output:", OUT.relative_to(ROOT))
print("File size:", OUT.stat().st_size, "bytes")
print("SHA256:", sha256(OUT))
print("REVIEW EXPORT: PASS")
