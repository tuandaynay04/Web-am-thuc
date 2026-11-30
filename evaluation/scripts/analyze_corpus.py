import json
from pathlib import Path
from collections import Counter
from statistics import mean, median

ROOT = Path(__file__).resolve().parents[2]

CORPUS_PATH = (
    ROOT / "data/processed/recipenlg_canonical.json"
)

OUTPUT_DIR = ROOT / "reports/2026-12-01/evidence"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

recipes = json.loads(
    CORPUS_PATH.read_text(encoding="utf-8")
)

ingredient_frequency = Counter()
ingredient_occurrences = Counter()
ingredient_counts = []
direction_counts = []
status_counts = Counter()

recipe_ids = set()

for recipe in recipes:
    recipe_ids.add(recipe["source_row_id"])

    ingredients = recipe["normalized_ingredients"]

    ingredient_counts.append(len(ingredients))
    direction_counts.append(len(recipe["directions"]))

    names = set()

    for item in ingredients:
        name = item["canonical_name"].strip().lower()

        if name:
            names.add(name)
            ingredient_occurrences[name] += 1

        status_counts[item["normalization_status"]] += 1

    ingredient_frequency.update(names)

distribution = Counter(ingredient_counts)

report = {
    "total_recipes": len(recipes),
    "unique_recipe_ids": len(recipe_ids),
    "total_ingredient_occurrences": sum(ingredient_counts),
    "unique_ingredient_names": len(ingredient_frequency),

    "ingredients_per_recipe": {
        "min": min(ingredient_counts),
        "max": max(ingredient_counts),
        "mean": round(mean(ingredient_counts), 2),
        "median": median(ingredient_counts)
    },

    "directions_per_recipe": {
        "min": min(direction_counts),
        "max": max(direction_counts),
        "mean": round(mean(direction_counts), 2),
        "median": median(direction_counts)
    },

    "ingredient_count_distribution": dict(
        sorted(distribution.items())
    ),

    "normalization_statuses": dict(status_counts),

    "top_60_ingredients": [
        {
            "name": name,
            "recipe_count": count,
            "occurrences": ingredient_occurrences[name]
        }
        for name, count in ingredient_frequency.most_common(60)
    ]
}

report_path = OUTPUT_DIR / "corpus_analysis.json"

report_path.write_text(
    json.dumps(report, ensure_ascii=False, indent=2),
    encoding="utf-8"
)

# Lay 3 mau o dau, giua va cuoi corpus
sample_indices = [
    0,
    len(recipes) // 2,
    len(recipes) - 1
]

samples = [
    recipes[index]
    for index in sample_indices
]

sample_path = OUTPUT_DIR / "sample_records.json"

sample_path.write_text(
    json.dumps(samples, ensure_ascii=False, indent=2),
    encoding="utf-8"
)

print("===== THONG KE CORPUS =====")
print("Tong so cong thuc:", len(recipes))
print("So ID duy nhat:", len(recipe_ids))
print("Tong luot nguyen lieu:", sum(ingredient_counts))
print("So ten nguyen lieu:", len(ingredient_frequency))

print("\n===== NGUYEN LIEU / CONG THUC =====")
print("It nhat:", min(ingredient_counts))
print("Nhieu nhat:", max(ingredient_counts))
print("Trung binh:", round(mean(ingredient_counts), 2))
print("Trung vi:", median(ingredient_counts))

print("\n===== PHAN BO SO NGUYEN LIEU =====")

for count, total in sorted(distribution.items()):
    print(f"{count:2} nguyen lieu: {total:4} cong thuc")

print("\n===== TOP 60 NGUYEN LIEU =====")

for index, (name, count) in enumerate(
    ingredient_frequency.most_common(60), 1
):
    print(f"{index:2}. {name:35} {count:4} recipes")

print("\n===== 3 MAU BAN GHI =====")

for sample in samples:
    print("ID:", sample["source_row_id"])
    print("Ten:", sample["title"])
    print("So nguyen lieu:", len(sample["normalized_ingredients"]))
    print("So buoc nau:", len(sample["directions"]))
    print("-" * 50)

print("\n===== FILE KET QUA =====")
print(report_path.relative_to(ROOT))
print(sample_path.relative_to(ROOT))