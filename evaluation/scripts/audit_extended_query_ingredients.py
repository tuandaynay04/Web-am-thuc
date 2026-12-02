import json

from pathlib import Path
from collections import Counter
from difflib import get_close_matches

ROOT = Path(__file__).resolve().parents[2]

CORPUS = (
    ROOT / "data/processed/recipenlg_canonical.json"
)

QUERIES = (
    ROOT / "evaluation/queries/ai_assisted"
    / "extended_ingredient_queries_50.json"
)

OUTPUT = (
    ROOT / "reports/2026-12-02"
    / "extended_ingredient_audit.json"
)


def normalize(value):
    return " ".join(value.casefold().split())


def main():

    recipes = json.loads(
        CORPUS.read_text(encoding="utf-8")
    )

    queries = json.loads(
        QUERIES.read_text(encoding="utf-8")
    )

    assert len(recipes) == 1000
    assert len(queries) == 50

    corpus_frequency = Counter()
    query_frequency = Counter()

    # 1. Build corpus ingredient vocabulary
    for recipe in recipes:

        names = set()

        for ingredient in recipe["normalized_ingredients"]:

            if not isinstance(ingredient, dict):
                raise TypeError(
                    "Unexpected ingredient structure"
                )

            name = ingredient.get("canonical_name")

            if isinstance(name, str) and name.strip():
                names.add(normalize(name))

        corpus_frequency.update(names)

    assert corpus_frequency, "Empty corpus vocabulary"

    vocabulary = sorted(corpus_frequency)

    # 2. Collect query ingredients
    for query in queries:

        names = {
            normalize(value)
            for value in query["ingredients"]
        }

        query_frequency.update(names)

    # 3. Audit each unique ingredient
    matched = []
    unmatched = []

    for name in sorted(query_frequency):

        record = {
            "ingredient": name,
            "query_frequency": query_frequency[name],
            "recipe_frequency": corpus_frequency[name]
        }

        if name in corpus_frequency:

            record["status"] = "EXACT_MATCH"
            matched.append(record)

        else:

            record["status"] = "NO_EXACT_MATCH"

            record["similar_names"] = [
                {
                    "name": candidate,
                    "recipe_frequency":
                        corpus_frequency[candidate]
                }
                for candidate in get_close_matches(
                    name,
                    vocabulary,
                    n=5,
                    cutoff=0.6
                )
            ]

            unmatched.append(record)

    # 4. Audit each query
    query_results = []

    for query in queries:

        names = [
            normalize(value)
            for value in query["ingredients"]
        ]

        exact = [
            name for name in names
            if name in corpus_frequency
        ]

        missing = [
            name for name in names
            if name not in corpus_frequency
        ]

        query_results.append({
            "query_id": query["query_id"],
            "query_origin": query["query_origin"],
            "ingredient_count": len(names),
            "exact_matches": exact,
            "unmatched_ingredients": missing,
            "exact_vocabulary_match_rate": round(
                len(exact) / len(names), 6
            )
        })

    total = len(query_frequency)

    summary = {
        "corpus_recipes": len(recipes),
        "corpus_vocabulary_size": len(vocabulary),
        "total_queries": len(queries),
        "unique_query_ingredients": total,
        "exact_match_count": len(matched),
        "unmatched_count": len(unmatched),
        "exact_vocabulary_match_rate": round(
            len(matched) / total, 6
        ),
        "queries_with_all_names_matched": sum(
            not q["unmatched_ingredients"]
            for q in query_results
        ),
        "official_evaluation": False
    }

    report = {
        "summary": summary,
        "matched_ingredients": matched,
        "unmatched_ingredients": unmatched,
        "query_results": query_results
    }

    OUTPUT.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    OUTPUT.write_text(
        json.dumps(
            report,
            ensure_ascii=False,
            indent=2
        ) + "\n",
        encoding="utf-8"
    )

    print("=" * 60)
    print("EXTENDED QUERY INGREDIENT AUDIT")
    print("=" * 60)

    for key, value in summary.items():
        print(f"{key}: {value}")

    print("\n===== UNMATCHED INGREDIENTS =====")

    for record in unmatched:

        print("\nIngredient:", record["ingredient"])
        print("Query frequency:", record["query_frequency"])

        for candidate in record["similar_names"]:
            print(
                "  Candidate:",
                candidate["name"],
                "| Recipes:",
                candidate["recipe_frequency"]
            )

    print("\n===== QUERIES NEEDING REVIEW =====")

    for query in query_results:

        if query["unmatched_ingredients"]:
            print(
                query["query_id"],
                query["unmatched_ingredients"]
            )

    print("\nReport:", OUTPUT)
    print("Automatic alias replacement: DISABLED")
    print("Original queries modified: NO")
    print("Audit: COMPLETED")


if __name__ == "__main__":
    main()
