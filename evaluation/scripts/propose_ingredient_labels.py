import json
from pathlib import Path
from statistics import mean

from matching_retrieval import (
    normalize_pantry,
    get_required_ingredients,
)

CORPUS = Path(
    "data/processed/recipenlg_canonical.json"
)

QUERIES = Path(
    "evaluation/queries/annotations/annotations_draft.json"
)

OUTPUT = Path(
    "data/processed/ingredient_label_candidates.json"
)

MIN_COVERAGE = 0.5


def load_json(path):
    return json.loads(
        path.read_text(encoding="utf-8")
    )


def main():

    recipes = load_json(CORPUS)
    queries = load_json(QUERIES)

    ingredient_queries = [
        q for q in queries
        if q["query_type"] == "ingredient_search"
    ]

    recipe_sets = [
        (
            recipe,
            set(get_required_ingredients(recipe)),
        )
        for recipe in recipes
    ]

    records = []

    print("=" * 60)
    print("INGREDIENT LABEL CANDIDATE GENERATION")
    print("=" * 60)

    for query in ingredient_queries:

        pantry = set(
            normalize_pantry(query["ingredients"])
        )

        candidates = []

        for recipe, required in recipe_sets:

            if not required:
                continue

            matched = pantry & required
            missing = required - pantry

            coverage = len(matched) / len(required)

            if coverage < MIN_COVERAGE:
                continue

            candidates.append({
                "recipe_id": str(recipe["source_row_id"]),
                "title": recipe["title"],
                "coverage": coverage,
                "matched_ingredients": sorted(matched),
                "missing_ingredients": sorted(missing),
                "name_feasible": not missing,
                "review_status": "PENDING",
            })

        candidates.sort(
            key=lambda item: (
                -item["coverage"],
                len(item["missing_ingredients"]),
                item["recipe_id"],
            )
        )

        record = {
            "query_id": query["query_id"],
            "query_text": query["query_text"],
            "ingredients": sorted(pantry),
            "candidate_count": len(candidates),
            "fully_matched_count": sum(
                item["name_feasible"]
                for item in candidates
            ),
            "candidates": candidates,
            "review_status": "PENDING",
            "independent_annotation": False,
        }

        records.append(record)

        print(
            query["query_id"],
            "| Candidates:", len(candidates),
            "| Full match:", record["fully_matched_count"],
            "| Pantry:", ", ".join(sorted(pantry)),
        )

    OUTPUT.write_text(
        json.dumps(
            records,
            ensure_ascii=False,
            indent=2,
        ) + "\n",
        encoding="utf-8",
    )

    print("=" * 60)
    print("Corpus:", len(recipes))
    print("Ingredient queries:", len(records))

    print("Recipe-query comparisons:",
          len(recipes) * len(records))

    print("Total candidates:", sum(
        row["candidate_count"]
        for row in records
    ))

    print("Mean candidates:", mean(
        row["candidate_count"]
        for row in records
    ))

    print("Queries without candidates:", sum(
        row["candidate_count"] == 0
        for row in records
    ))

    print("Queries with full match:", sum(
        row["fully_matched_count"] > 0
        for row in records
    ))

    print("Confirmed labels: 0")
    print("Output:", OUTPUT)
    print("CANDIDATE GENERATION COMPLETED")


if __name__ == "__main__":
    main()
