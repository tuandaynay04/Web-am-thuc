import csv
import json
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parents[2]

CORPUS_PATH = ROOT / "data/processed/recipenlg_canonical.json"

QUERY_PATH = ROOT / "evaluation/queries/draft/queries_50.csv"

OUTPUT_PATH = (
    ROOT / "evaluation/queries/annotations/annotations_draft.json"
)

REVIEW_PATH = ROOT / "data/processed/annotation_review.csv"


def main():

    with CORPUS_PATH.open(encoding="utf-8") as f:
        recipes = json.load(f)

    corpus = {
        str(recipe["source_row_id"]): recipe
        for recipe in recipes
    }

    with QUERY_PATH.open(
        encoding="utf-8-sig",
        newline=""
    ) as f:
        queries = list(csv.DictReader(f))

    expected_distribution = {
        "ingredient_search": 25,
        "substitution": 10,
        "nutrition": 5,
        "cooking_instruction": 10,
    }

    distribution = Counter(
        q["query_type"] for q in queries
    )

    assert len(queries) == 50
    assert len({q["query_id"] for q in queries}) == 50
    assert dict(distribution) == expected_distribution

    texts = [
        q["query_text"].strip().casefold()
        for q in queries
    ]

    assert all(texts)
    assert len(set(texts)) == 50

    annotations = []
    review_rows = []

    for query in queries:

        recipe_id = query["expected_recipe_id"]

        if recipe_id not in corpus:
            raise ValueError(
                f"Invalid recipe ID: {recipe_id}"
            )

        recipe = corpus[recipe_id]

        annotations.append({
            "query_id": query["query_id"],
            "query_type": query["query_type"],
            "query_text": query["query_text"],
            "candidate_recipe_ids": [recipe_id],
            "relevant_recipe_ids": [],
            "expected_answer": None,
            "annotation_method": "AI-assisted draft",
            "review_status": "PENDING",
            "independent_annotation": False,
            "notes": "",
        })

        review_rows.append({
            "query_id": query["query_id"],
            "query_type": query["query_type"],
            "query_text": query["query_text"],
            "candidate_recipe_id": recipe_id,
            "candidate_recipe_title": recipe["title"],
            "ingredients": " | ".join(
                recipe.get("ingredients", [])
            ),
            "directions": " | ".join(
                recipe.get("directions", [])
            ),
            "relevant_recipe_ids": "",
            "expected_answer": "",
            "review_status": "PENDING",
            "notes": "",
        })

    OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    REVIEW_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    if OUTPUT_PATH.exists() or REVIEW_PATH.exists():
        raise FileExistsError(
            "Annotation files already exist. "
            "Refusing to overwrite existing reviews."
        )

    with OUTPUT_PATH.open("w", encoding="utf-8") as f:
        json.dump(
            annotations,
            f,
            ensure_ascii=False,
            indent=2
        )

    with REVIEW_PATH.open(
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as f:

        writer = csv.DictWriter(
            f,
            fieldnames=list(review_rows[0].keys())
        )

        writer.writeheader()
        writer.writerows(review_rows)

    print("=" * 60)
    print("ANNOTATION PREPARATION")
    print("=" * 60)

    print("Corpus size:", len(corpus))
    print("Total queries:", len(queries))

    print("\nQuery distribution:")

    for group, count in distribution.items():
        print(f"{group}: {count}")

    print("\nCandidate annotations:", len(annotations))
    print("Confirmed relevance labels: 0")
    print("Pending reviews:", len(annotations))
    print("Structural validation: PASS")

    print("\nAnnotation file:", OUTPUT_PATH)
    print("Review file:", REVIEW_PATH)

    print("\nIndependent annotation: NOT VERIFIED")
    print("Freeze status: NOT FROZEN")
    print("Preparation completed.")


if __name__ == "__main__":
    main()
