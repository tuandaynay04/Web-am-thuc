import json
import re
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parents[2]

CORPUS_PATH = (
    ROOT / "data/processed/recipenlg_canonical.json"
)

with CORPUS_PATH.open(encoding="utf-8") as f:
    recipes = json.load(f)

ingredient_counter = Counter()

substitution_candidates = []
cooking_candidates = []
nutrition_candidates = []

nutrition_pattern = re.compile(
    r"\b(calories|kcal|protein|carbohydrates|"
    r"sodium|cholesterol|dietary fiber|"
    r"saturated fat|total fat)\b",
    re.IGNORECASE,
)

for recipe in recipes:
    recipe_id = str(recipe["source_row_id"])
    title = recipe["title"]

    ingredients = recipe.get("ingredients", [])
    directions = recipe.get("directions", [])

    for item in recipe.get("normalized_ingredients", []):
        name = item.get("canonical_name")

        if name:
            ingredient_counter[name] += 1

    # Tìm nguyên liệu có lựa chọn thay thế rõ ràng
    for ingredient in ingredients:
        if re.search(r"\bor\b", ingredient, re.IGNORECASE):
            substitution_candidates.append({
                "recipe_id": recipe_id,
                "title": title,
                "evidence": ingredient,
            })

    # Tìm hướng dẫn có thời gian hoặc nhiệt độ
    for direction in directions:
        if re.search(
            r"\b(minutes?|hours?|degrees?)\b",
            direction,
            re.IGNORECASE,
        ):
            cooking_candidates.append({
                "recipe_id": recipe_id,
                "title": title,
                "evidence": direction,
            })

    # Tìm thông tin liên quan đến dinh dưỡng
    for text in ingredients + directions:
        if nutrition_pattern.search(text):
            nutrition_candidates.append({
                "recipe_id": recipe_id,
                "title": title,
                "evidence": text,
            })


def print_candidates(label, candidates, limit=10):
    print(f"\n{'=' * 60}")
    print(label)
    print(f"Total candidates: {len(candidates)}")
    print("=" * 60)

    for item in candidates[:limit]:
        print(f"\nID: {item['recipe_id']}")
        print(f"Title: {item['title']}")
        print(f"Evidence: {item['evidence']}")


print("=" * 60)
print("QUERY CANDIDATE ANALYSIS")
print("=" * 60)

print(f"Total recipes: {len(recipes)}")
print(f"Unique ingredients: {len(ingredient_counter)}")

print("\nTOP 20 INGREDIENTS")

for name, count in ingredient_counter.most_common(20):
    print(f"{name}: {count}")

print_candidates(
    "SUBSTITUTION CANDIDATES",
    substitution_candidates,
)

print_candidates(
    "COOKING INSTRUCTION CANDIDATES",
    cooking_candidates,
)

print_candidates(
    "NUTRITION CANDIDATES",
    nutrition_candidates,
)

print("\nAnalysis completed.")