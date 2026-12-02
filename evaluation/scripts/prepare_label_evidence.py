import json
from pathlib import Path
from collections import Counter

CORPUS = Path(
    "data/processed/recipenlg_canonical.json"
)

QUERIES = Path(
    "evaluation/queries/annotations/annotations_draft.json"
)

OUTPUT = Path(
    "data/processed/label_evidence.json"
)


def load_json(path):
    return json.loads(
        path.read_text(encoding="utf-8")
    )


def main():

    recipes = load_json(CORPUS)
    queries = load_json(QUERIES)

    recipe_map = {
        str(recipe["source_row_id"]): recipe
        for recipe in recipes
    }

    evidence = []

    for query in queries:

        candidates = []

        for recipe_id in query["candidate_recipe_ids"]:

            recipe = recipe_map[str(recipe_id)]

            candidates.append({
                "recipe_id": str(recipe_id),
                "title": recipe["title"],
                "ingredients": recipe.get(
                    "ingredients", []
                ),
                "normalized_ingredients": recipe.get(
                    "normalized_ingredients", []
                ),
                "directions": recipe.get(
                    "directions", []
                ),
                "source_url": recipe.get("link"),
            })

        evidence.append({
            "query_id": query["query_id"],
            "query_type": query["query_type"],
            "query_text": query["query_text"],
            "ingredients": query.get("ingredients"),
            "substitution_pair": query.get(
                "substitution_pair"
            ),
            "candidate_evidence": candidates,
            "review_status": "PENDING",
        })

    OUTPUT.write_text(
        json.dumps(
            evidence,
            ensure_ascii=False,
            indent=2,
        ) + "\n",
        encoding="utf-8",
    )

    print("=" * 60)
    print("LABEL EVIDENCE PREPARATION")
    print("=" * 60)

    print("Corpus:", len(recipes))
    print("Queries:", len(queries))
    print("Evidence records:", len(evidence))

    print("Query distribution:", dict(
        Counter(
            row["query_type"]
            for row in evidence
        )
    ))

    print("Output:", OUTPUT)
    print("LABEL EVIDENCE PREPARED")


if __name__ == "__main__":
    main()
