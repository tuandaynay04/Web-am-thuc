import csv
import json
import hashlib
import unicodedata
from pathlib import Path
from collections import Counter
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "evaluation/queries/ai_assisted"
OLD = BASE / "extended_ingredient_queries_50.json"
OUT = BASE / "new_ingredient_queries"

def normalize(value):
    return " ".join(
        unicodedata.normalize("NFKC", value)
        .casefold().split()
    )

def pantry_key(ingredients):
    return tuple(sorted({
        normalize(x) for x in ingredients
    }))

def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

old_rows = json.loads(OLD.read_text(encoding="utf-8"))

assert len(old_rows) == 50

old_keys = {
    pantry_key(row["ingredients"])
    for row in old_rows
}

pantries = [
    # 1-2 ingredients
    "egg;spinach",
    "banana;yogurt",
    "carrot;ginger",
    "chickpeas",
    "mushrooms;garlic",

    # 3-4 ingredients
    "chicken;lemon;garlic",
    "rice;egg;green onion",
    "potato;cheddar cheese;milk",
    "tomato;cucumber;olive oil",
    "apple;cinnamon;brown sugar",
    "oats;milk;blueberries",
    "ground beef;onion;tomato sauce",
    "salmon;lemon;butter",
    "pasta;mushrooms;cream",
    "cabbage;carrot;mayonnaise",
    "flour;egg;buttermilk",
    "pumpkin;milk;nutmeg",
    "black beans;corn;tomato",
    "bread;egg;vanilla",
    "shrimp;garlic;butter",
    "broccoli;cheddar cheese;cream",
    "pork chops;apple;onion",
    "peanut butter;banana;oats",
    "cauliflower;milk;butter",
    "lentils;carrot;celery;onion",
    "cucumber;yogurt;dill;garlic",
    "chocolate;flour;egg;sugar",
    "chicken;rice;celery;carrot",
    "pineapple;coconut;milk;sugar",
    "tuna;celery;mayonnaise;lemon",

    # 5-6 ingredients
    "potato;egg;onion;mustard;mayonnaise",
    "flour;butter;sugar;egg;vanilla",
    "chicken;tomato;onion;garlic;paprika",
    "rice;shrimp;peas;carrot;egg",
    "apple;oats;butter;cinnamon;brown sugar",
    "ground beef;rice;bell pepper;onion;tomato",
    "pasta;spinach;garlic;parmesan cheese;olive oil",
    "banana;flour;egg;milk;walnuts;baking powder",
    "carrot;potato;celery;onion;chicken broth;thyme",
    "corn;black beans;avocado;lime;cilantro;tomato",

    # 7+ ingredients
    "chicken;potato;carrot;onion;celery;garlic;chicken broth",

    # N042: replaced duplicate I043
    "flour;egg;milk;butter;lemon;blueberries;baking powder",

    "ground beef;tomato;onion;garlic;pasta;oregano;parmesan cheese",
    "oats;raisins;walnuts;flour;butter;egg;cinnamon;brown sugar",
    "rice;chicken;peas;carrot;egg;soy sauce;green onion",
    "lettuce;tomato;cucumber;carrot;onion;olive oil;lemon",
    "potato;broccoli;milk;cheddar cheese;butter;onion;flour",
    "pumpkin;flour;egg;sugar;cinnamon;nutmeg;milk;butter",
    "shrimp;rice;garlic;onion;bell pepper;tomato;paprika",
    "apple;banana;orange;grapes;yogurt;honey;walnuts",
]

rows = []
seen = set()
duplicates = []

for i, pantry in enumerate(pantries, 1):
    ingredients = [
        normalize(x) for x in pantry.split(";")
    ]

    query_id = f"N{i:03d}"
    key = pantry_key(ingredients)

    if key in old_keys or key in seen:
        duplicates.append(query_id)

    seen.add(key)

    rows.append({
        "query_id": query_id,
        "query_type": "ingredient_search",
        "query_text": (
            "Find recipes using these available ingredients: "
            + ", ".join(ingredients) + "."
        ),
        "ingredients": ingredients,
        "query_origin": "NEW_AI_ASSISTED",
        "annotation_method": "AI_ASSISTED",
        "independent_annotation": False,
        "previously_evaluated": False,
        "review_status": "PENDING_HUMAN_REVIEW",
        "supervisor_approval": "PENDING",
        "relevant_recipe_ids": []
    })

assert len(rows) == 50

if duplicates:
    raise SystemExit(
        f"STOP: Duplicate queries: {duplicates}"
    )

assert len(seen) == 50

def difficulty(n):
    if n <= 2:
        return "1-2"
    if n <= 4:
        return "3-4"
    if n <= 6:
        return "5-6"
    return "7+"

distribution = dict(Counter(
    difficulty(len(row["ingredients"]))
    for row in rows
))

assert distribution == {
    "1-2": 5,
    "3-4": 25,
    "5-6": 10,
    "7+": 10
}

if OUT.exists():
    raise SystemExit("STOP: Output directory already exists")

OUT.mkdir(parents=True)

json_path = OUT / "queries_50.json"
csv_path = OUT / "queries_50.csv"

json_path.write_text(
    json.dumps(rows, indent=2, ensure_ascii=False),
    encoding="utf-8"
)

fields = [
    "query_id",
    "query_type",
    "query_text",
    "ingredients",
    "query_origin",
    "annotation_method",
    "independent_annotation",
    "review_status",
    "supervisor_approval"
]

with csv_path.open(
    "w", encoding="utf-8-sig", newline=""
) as f:
    writer = csv.DictWriter(f, fieldnames=fields)
    writer.writeheader()

    for row in rows:
        item = {k: row[k] for k in fields}
        item["ingredients"] = ";".join(
            row["ingredients"]
        )
        writer.writerow(item)

metadata = {
    "created_at": datetime.now(timezone.utc).isoformat(),
    "total_queries": 50,
    "query_type": "ingredient_search",
    "construction_method": "AI_ASSISTED",
    "independent_human_queries": 0,
    "confirmed_relevance_labels": 0,
    "supervisor_approval": "PENDING",
    "official_evaluation": False,
    "duplicate_check": "NORMALIZED_EXACT_PANTRY",
    "duplicate_queries": 0,
    "difficulty_distribution": distribution,
    "previous_query_file": str(OLD.relative_to(ROOT)),
    "previous_query_sha256": sha256(OLD),
    "queries_sha256": sha256(json_path),
    "csv_sha256": sha256(csv_path),
    "duplicate_resolution": {
        "new_query_id": "N042",
        "old_query_id": "I043",
        "action": "REPLACED_BEFORE_EVALUATION"
    }
}

(OUT / "metadata.json").write_text(
    json.dumps(metadata, indent=2),
    encoding="utf-8"
)

print("===== NEW QUERY CONSTRUCTION =====")
print("Total queries:", len(rows))
print("Unique ingredient sets:", len(seen))
print("Duplicates with old queries: 0")
print("Distribution:", distribution)
print("Confirmed relevance labels: 0")
print("Supervisor approval: PENDING")
print("JSON:", json_path.relative_to(ROOT))
print("CSV:", csv_path.relative_to(ROOT))
print("SHA256:", sha256(json_path))
print("CONSTRUCTION: PASS")
