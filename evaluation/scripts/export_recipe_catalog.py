import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

CORPUS_PATH = (
    ROOT / "data/processed/recipenlg_canonical.json"
)

OUTPUT_PATH = (
    ROOT / "data/processed/recipe_catalog.csv"
)

recipes = json.loads(
    CORPUS_PATH.read_text(encoding="utf-8")
)

fields = [
    "recipe_id",
    "title",
    "ingredient_count",
    "ingredients",
    "directions",
    "source_url"
]

with OUTPUT_PATH.open(
    "w", encoding="utf-8-sig", newline=""
) as file:

    writer = csv.DictWriter(file, fieldnames=fields)
    writer.writeheader()

    for recipe in recipes:

        ingredients = [
            item["canonical_name"]
            for item in recipe["normalized_ingredients"]
        ]

        writer.writerow({
            "recipe_id": recipe["source_row_id"],
            "title": recipe["title"],
            "ingredient_count": len(ingredients),
            "ingredients": " | ".join(ingredients),
            "directions": " | ".join(recipe["directions"]),
            "source_url": recipe["link"]
        })

print("Tong so cong thuc:", len(recipes))
print("Da xuat danh muc:", OUTPUT_PATH)