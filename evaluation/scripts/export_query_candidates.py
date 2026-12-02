import csv
import json
import random
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

CORPUS = ROOT / "data/processed/recipenlg_canonical.json"

OUTPUT = ROOT / "data/processed/query_candidates.csv"

SEED = 42

with CORPUS.open(encoding="utf-8") as f:
    recipes = json.load(f)

rng = random.Random(SEED)

groups = {
    "ingredient_search": [],
    "substitution": [],
    "nutrition": [],
    "cooking_instruction": [],
}


def add_candidate(query_type, recipe, evidence):
    groups[query_type].append({
        "query_type": query_type,
        "recipe_id": str(recipe["source_row_id"]),
        "recipe_title": recipe["title"],
        "evidence": evidence,
    })


for recipe in recipes:

    names = list(dict.fromkeys(
        item["canonical_name"]
        for item in recipe.get(
            "normalized_ingredients", []
        )
        if item.get("canonical_name")
    ))

    # Nhóm 1: Tra cứu theo nguyên liệu
    if len(names) >= 3:
        selected = rng.sample(names, 3)

        add_candidate(
            "ingredient_search",
            recipe,
            "; ".join(selected),
        )

    # Nhóm 2: Thay thế nguyên liệu
    for ingredient in recipe.get("ingredients", []):

        if re.search(
            r"\bor\b",
            ingredient,
            re.IGNORECASE,
        ):
            add_candidate(
                "substitution",
                recipe,
                ingredient,
            )

    # Nhóm 3 và 4: Dinh dưỡng, hướng dẫn
    for direction in recipe.get("directions", []):

        if re.search(
            r"\b\d+(?:\.\d+)?\s*"
            r"(?:calories|kcal)\b",
            direction,
            re.IGNORECASE,
        ):
            add_candidate(
                "nutrition",
                recipe,
                direction,
            )

        if re.search(
            r"\b(minutes?|hours?|degrees?)\b",
            direction,
            re.IGNORECASE,
        ):
            add_candidate(
                "cooking_instruction",
                recipe,
                direction,
            )


def select_unique_recipes(candidates, limit):

    candidates = candidates.copy()
    rng.shuffle(candidates)

    selected = []
    seen = set()

    for item in candidates:

        recipe_id = item["recipe_id"]

        if recipe_id in seen:
            continue

        selected.append(item)
        seen.add(recipe_id)

        if len(selected) >= limit:
            break

    return selected


limits = {
    "ingredient_search": 40,
    "substitution": 20,
    "nutrition": 10,
    "cooking_instruction": 20,
}

rows = []

print("=" * 60)
print("QUERY CANDIDATE EXPORT")
print("=" * 60)

print(f"Random seed: {SEED}")
print(f"Corpus size: {len(recipes)}")

for query_type, candidates in groups.items():

    selected = select_unique_recipes(
        candidates,
        limits[query_type],
    )

    rows.extend(selected)

    print(
        f"{query_type}: "
        f"{len(candidates)} candidates, "
        f"{len(selected)} selected"
    )

OUTPUT.parent.mkdir(
    parents=True,
    exist_ok=True,
)

with OUTPUT.open(
    "w",
    encoding="utf-8-sig",
    newline="",
) as f:

    writer = csv.DictWriter(
        f,
        fieldnames=[
            "query_type",
            "recipe_id",
            "recipe_title",
            "evidence",
        ],
    )

    writer.writeheader()
    writer.writerows(rows)

print(f"\nTotal exported: {len(rows)}")
print(f"Output: {OUTPUT}")
print("Export completed.")