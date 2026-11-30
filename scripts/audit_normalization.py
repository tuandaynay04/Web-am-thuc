
import json
from pathlib import Path
from collections import Counter

INPUT = Path("data/processed/recipenlg_normalized.json")
OUTPUT = Path("data/processed/normalization_audit.json")

VALID_STATUSES = {
    "STANDARDIZED",
    "VALID_COOKING_UNIT",
    "VALID_COUNT",
    "VALID_PACKAGE_UNIT",
    "NO_QUANTITY",
    "QUALITATIVE_QUANTITY",
    "NEEDS_REVIEW",
}

with INPUT.open(encoding="utf-8") as f:
    recipes = json.load(f)

groups = Counter()
examples = {}
unrecognized = []
needs_review = []
schema_errors = []
total_ingredients = 0

for recipe in recipes:
    for item in recipe["normalized_ingredients"]:
        total_ingredients += 1

        status = item.get("normalization_status")
        name = item.get("ingredient_name")
        original = item.get("original_text", "")

        record = {
            "source_row_id": recipe.get("source_row_id"),
            "recipe_title": recipe["title"],
            **item,
        }

        if status not in VALID_STATUSES:
            schema_errors.append(record)
            status = "UNKNOWN_STATUS"

        groups[status] += 1

        if len(examples.get(status, [])) < 10:
            examples.setdefault(status, []).append(original)

        if not isinstance(name, str) or not name.strip():
            unrecognized.append(record)

        if status == "NEEDS_REVIEW":
            needs_review.append(record)

report = {
    "total_recipes": len(recipes),
    "total_ingredients": total_ingredients,
    "groups": dict(groups),
    "examples": examples,
    "empty_ingredient_names_count": len(unrecognized),
    "empty_ingredient_names": unrecognized,
    "needs_review_count": len(needs_review),
    "needs_review": needs_review,
    "schema_errors_count": len(schema_errors),
    "schema_errors": schema_errors,
}

OUTPUT.write_text(
    json.dumps(report, ensure_ascii=False, indent=2),
    encoding="utf-8",
)

print("===== NORMALIZATION V3 AUDIT =====")
print("Total recipes:", len(recipes))
print("Total ingredients:", total_ingredients)

for status, count in groups.most_common():
    percentage = count / total_ingredients * 100
    print(f"\n{status}: {count} ({percentage:.2f}%)")

    for example in examples.get(status, [])[:5]:
        print("  -", example)

print("\n===== NEEDS REVIEW =====")

for index, item in enumerate(needs_review, 1):
    print(f"{index}. {item['original_text']}")
    print("   Recipe:", item["recipe_title"])
    print("   Source ID:", item["source_row_id"])

print("\nEmpty ingredient names:", len(unrecognized))
print("Schema errors:", len(schema_errors))
print("Needs review:", len(needs_review))
print("Report:", OUTPUT)

if schema_errors:
    raise SystemExit(1)
