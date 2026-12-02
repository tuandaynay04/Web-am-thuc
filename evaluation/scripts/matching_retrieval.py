import json
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

CORPUS_PATH = (
    ROOT / "data/processed/recipenlg_canonical.json"
)


def normalize_name(value: str) -> str:
    value = unicodedata.normalize("NFKC", value)
    value = value.casefold().strip()
    value = re.sub(r"\s+", " ", value)
    return value


def normalize_pantry(ingredients):
    return {
        normalize_name(name)
        for name in ingredients
        if isinstance(name, str) and name.strip()
    }


def get_required_ingredients(recipe):
    required = set()

    for item in recipe.get(
        "normalized_ingredients", []
    ):
        if item.get("optional", False):
            continue

        name = item.get("canonical_name")

        if isinstance(name, str) and name.strip():
            required.add(normalize_name(name))

    return required


def calculate_coverage(pantry, required):
    if not required:
        return 0.0

    return len(pantry & required) / len(required)


class MatchingRetriever:

    def __init__(self, recipes):

        self.index = []

        for recipe in recipes:

            required = get_required_ingredients(recipe)

            if not required:
                continue

            self.index.append({
                "recipe_id": str(recipe["source_row_id"]),
                "title": recipe["title"],
                "required": required,
            })

    def search(self, ingredients, top_k=5):

        if top_k < 1:
            raise ValueError("top_k must be positive")

        pantry = normalize_pantry(ingredients)

        if not pantry:
            return []

        results = []

        for recipe in self.index:

            required = recipe["required"]

            matched = pantry & required
            missing = required - pantry

            if not matched:
                continue

            coverage = calculate_coverage(
                pantry,
                required,
            )

            results.append({
                "recipe_id": recipe["recipe_id"],
                "title": recipe["title"],
                "score": coverage,
                "matched_ingredients": sorted(matched),
                "missing_ingredients": sorted(missing),
                "matched_count": len(matched),
                "missing_count": len(missing),
                "required_count": len(required),
                "name_feasible": len(missing) == 0,
            })

        results.sort(
            key=lambda item: (
                -item["score"],
                item["missing_count"],
                -item["matched_count"],
                item["recipe_id"],
            )
        )

        results = results[:top_k]

        for rank, item in enumerate(results, 1):
            item["rank"] = rank

        return results


def main():

    with CORPUS_PATH.open(encoding="utf-8") as f:
        recipes = json.load(f)

    retriever = MatchingRetriever(recipes)

    pantry = [
        "egg",
        "milk",
        "flour",
        "sugar",
        "butter",
    ]

    results = retriever.search(
        pantry,
        top_k=5,
    )

    print("=" * 60)
    print("MATCHING-ONLY RETRIEVAL")
    print("=" * 60)

    print("Corpus size:", len(recipes))
    print("Indexed recipes:", len(retriever.index))
    print("Input pantry:", pantry)
    print("Top K: 5")
    print("Returned results:", len(results))

    print(json.dumps(
        results,
        ensure_ascii=False,
        indent=2,
    ))


if __name__ == "__main__":
    main()
