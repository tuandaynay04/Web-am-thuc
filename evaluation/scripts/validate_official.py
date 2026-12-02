import json
import hashlib

from pathlib import Path
from collections import Counter


ROOT = Path(__file__).resolve().parents[2]

CORPUS = (
    ROOT / "data/processed/recipenlg_canonical.json"
)

METADATA = (
    ROOT / "evaluation/corpus/metadata.json"
)

ANNOTATIONS = (
    ROOT
    / "evaluation/queries/official"
    / "ingredient_queries_50.json"
)

EXPECTED_TYPES = {
    "ingredient_search": 50,
}


def sha256(path):
    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest()


def validate_queries(queries, recipe_ids):

    errors = []

    if not isinstance(queries, list):
        return ["Queries must be a list"]

    if len(queries) != 50:
        errors.append("Expected exactly 50 queries")

    seen_ids = set()
    seen_questions = set()
    seen_pantries = set()
    types = Counter()

    for index, query in enumerate(queries, 1):

        if not isinstance(query, dict):
            errors.append(
                f"Record {index}: invalid object"
            )
            continue

        query_id = query.get("query_id")
        query_type = query.get("query_type")
        question = query.get("query_text")

        if not isinstance(query_id, str) \
                or not query_id.strip():
            errors.append(
                f"Record {index}: invalid query ID"
            )
            continue

        if query_id in seen_ids:
            errors.append(
                f"{query_id}: duplicate query ID"
            )

        seen_ids.add(query_id)

        if query_type not in EXPECTED_TYPES:
            errors.append(
                f"{query_id}: invalid query type"
            )
        else:
            types[query_type] += 1

        if not isinstance(question, str) \
                or not question.strip():

            errors.append(
                f"{query_id}: empty question"
            )

        else:
            normalized = " ".join(
                question.casefold().split()
            )

            if normalized in seen_questions:
                errors.append(
                    f"{query_id}: duplicate question"
                )

            seen_questions.add(normalized)

        if query.get("review_status") != "CONFIRMED":
            errors.append(
                f"{query_id}: annotation not confirmed"
            )

        if query.get("independent_annotation") is not True:
            errors.append(
                f"{query_id}: no independent annotation"
            )

        relevant = query.get("relevant_recipe_ids")

        if not isinstance(relevant, list):

            errors.append(
                f"{query_id}: invalid relevance labels"
            )

        else:

            ids = [str(value) for value in relevant]

            if len(ids) != len(set(ids)):
                errors.append(
                    f"{query_id}: duplicate relevant IDs"
                )

            if not set(ids).issubset(recipe_ids):
                errors.append(
                    f"{query_id}: unknown recipe IDs"
                )

            if not ids and \
                    query.get("unsupported") is not True:

                errors.append(
                    f"{query_id}: missing relevance labels"
                )

        if query_type == "ingredient_search":

            ingredients = query.get("ingredients")

            if not isinstance(ingredients, list) \
                    or not ingredients \
                    or not all(
                        isinstance(value, str)
                        and value.strip()
                        for value in ingredients
                    ):

                errors.append(
                    f"{query_id}: invalid pantry"
                )

            else:
                normalized_ingredients = [
                    " ".join(value.casefold().split())
                    for value in ingredients
                ]

                pantry_key = tuple(
                    sorted(set(normalized_ingredients))
                )

                if len(normalized_ingredients) != len(pantry_key):
                    errors.append(
                        f"{query_id}: duplicate ingredients"
                    )

                if pantry_key in seen_pantries:
                    errors.append(
                        f"{query_id}: duplicate pantry"
                    )

                seen_pantries.add(pantry_key)

    if dict(types) != EXPECTED_TYPES:
        errors.append(
            f"Unexpected query distribution: {dict(types)}"
        )

    return errors


def main():

    if not ANNOTATIONS.is_file():
        print("OFFICIAL QUERY FILE: NOT FOUND")
        print("Expected:", ANNOTATIONS)
        print("OFFICIAL EVALUATION: BLOCKED")
        raise SystemExit(1)

    recipes = json.loads(
        CORPUS.read_text(encoding="utf-8")
    )

    metadata = json.loads(
        METADATA.read_text(encoding="utf-8")
    )

    queries = json.loads(
        ANNOTATIONS.read_text(encoding="utf-8")
    )

    recipe_ids = {
        str(recipe["source_row_id"])
        for recipe in recipes
    }

    errors = validate_queries(
        queries,
        recipe_ids,
    )

    print("=" * 60)
    print("OFFICIAL EVALUATION READINESS CHECK")
    print("=" * 60)

    print("Corpus size:", len(recipes))
    print("Unique recipe IDs:", len(recipe_ids))
    print("Corpus SHA256:", sha256(CORPUS))
    print("Queries:", len(queries))

    print(
        "Review status:",
        dict(Counter(
            q.get("review_status")
            for q in queries
        ))
    )

    print(
        "Independent annotations:",
        sum(
            q.get("independent_annotation") is True
            for q in queries
        )
    )

    print(
        "Queries with relevance labels:",
        sum(
            bool(q.get("relevant_recipe_ids"))
            for q in queries
        )
    )

    print("\nCorpus metadata keys:")
    print(list(metadata.keys()))

    print("\nValidation errors:", len(errors))

    for error in errors[:15]:
        print("-", error)

    if len(errors) > 15:
        print(
            "...",
            len(errors) - 15,
            "additional errors"
        )

    if errors:
        print("\nQUERY VALIDATION: BLOCKED")
    else:
        print("\nQUERY VALIDATION: PASS")

    print(
        "OFFICIAL EVALUATION: NOT AUTHORIZED"
    )

    print(
        "Corpus permission and frozen manifest "
        "must be verified separately."
    )

    raise SystemExit(1)


if __name__ == "__main__":
    main()
