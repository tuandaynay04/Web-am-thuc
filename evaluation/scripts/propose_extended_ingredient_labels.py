import json
import hashlib

from pathlib import Path
from collections import Counter

from matching_retrieval import (
    normalize_pantry,
    get_required_ingredients,
    calculate_coverage,
)

ROOT = Path(__file__).resolve().parents[2]

CORPUS = (
    ROOT / "data/processed/recipenlg_canonical.json"
)

QUERIES = (
    ROOT / "evaluation/queries/ai_assisted"
    / "extended_ingredient_queries_50.json"
)

OUTPUT = (
    ROOT / "evaluation/queries/ai_assisted"
    / "extended_label_candidates.json"
)

TOP_PER_CRITERION = 10


def sha256(path):
    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest()


def main():

    recipes = json.loads(
        CORPUS.read_text(encoding="utf-8")
    )

    queries = json.loads(
        QUERIES.read_text(encoding="utf-8")
    )

    assert len(recipes) == 1000
    assert len(queries) == 50

    if OUTPUT.exists():
        raise FileExistsError(
            f"Refusing to overwrite: {OUTPUT}"
        )

    # Reuse existing ingredient processing
    index = []

    for recipe in recipes:

        required = set(
            get_required_ingredients(recipe)
        )

        index.append({
            "recipe_id": str(recipe["source_row_id"]),
            "title": recipe["title"],
            "required": required
        })

    recipe_ids = {
        item["recipe_id"]
        for item in index
    }

    assert len(recipe_ids) == 1000

    records = []
    comparisons = 0

    stats = Counter()

    for query in queries:

        query_id = query["query_id"]

        previous_labels = [
            str(value)
            for value in (
                query.get(
                    "proposed_relevant_recipe_ids"
                ) or []
            )
        ]

        assert set(previous_labels) <= recipe_ids

        # Preserve previous draft labels
        if previous_labels:

            records.append({
                "query_id": query_id,
                "source_query_id":
                    query.get("source_query_id"),
                "query_text": query["query_text"],
                "ingredients": query["ingredients"],
                "status": "REUSED_DRAFT_LABELS",
                "proposed_relevant_recipe_ids":
                    previous_labels,
                "review_status": "PENDING",
                "independent_annotation": False
            })

            stats["reused"] += 1

            print(
                query_id,
                "| Reused draft labels:",
                previous_labels
            )

            continue

        # Search candidates for missing labels
        pantry = set(
            normalize_pantry(
                query["ingredients"]
            )
        )

        assert pantry

        candidates = []

        for recipe in index:

            comparisons += 1

            required = recipe["required"]

            if not required:
                continue

            matched = pantry & required
            missing = required - pantry

            if not matched:
                continue

            coverage = calculate_coverage(
                pantry,
                required
            )

            pantry_match = (
                len(matched) / len(pantry)
            )

            candidates.append({
                "recipe_id": recipe["recipe_id"],
                "title": recipe["title"],
                "matched_ingredients":
                    sorted(matched),
                "missing_ingredients":
                    sorted(missing),
                "matched_count": len(matched),
                "missing_count": len(missing),
                "required_count": len(required),
                "coverage": round(coverage, 6),
                "pantry_match": round(
                    pantry_match, 6
                ),
                "name_feasible":
                    len(missing) == 0,
                "review_status": "PENDING"
            })

        # Candidate selection by multiple criteria
        by_coverage = sorted(
            candidates,
            key=lambda item: (
                -item["coverage"],
                item["missing_count"],
                -item["matched_count"],
                item["recipe_id"]
            )
        )[:TOP_PER_CRITERION]

        by_pantry_match = sorted(
            candidates,
            key=lambda item: (
                -item["pantry_match"],
                -item["coverage"],
                item["missing_count"],
                item["recipe_id"]
            )
        )[:TOP_PER_CRITERION]

        by_matched_count = sorted(
            candidates,
            key=lambda item: (
                -item["matched_count"],
                -item["coverage"],
                item["missing_count"],
                item["recipe_id"]
            )
        )[:TOP_PER_CRITERION]

        selected = {}

        groups = {
            "COVERAGE": by_coverage,
            "PANTRY_MATCH": by_pantry_match,
            "MATCHED_COUNT": by_matched_count
        }

        for criterion, items in groups.items():

            for item in items:

                recipe_id = item["recipe_id"]

                if recipe_id not in selected:

                    selected[recipe_id] = {
                        **item,
                        "selection_criteria": []
                    }

                selected[recipe_id][
                    "selection_criteria"
                ].append(criterion)

        # Preserve known target candidates
        known_ids = {
            str(value)
            for value in (
                query.get("candidate_recipe_ids")
                or []
            )
        }

        assert known_ids <= recipe_ids

        for recipe in index:

            recipe_id = recipe["recipe_id"]

            if recipe_id not in known_ids:
                continue

            if recipe_id in selected:

                selected[recipe_id][
                    "selection_criteria"
                ].append("PREVIOUS_TARGET")

                continue

            required = recipe["required"]

            matched = pantry & required
            missing = required - pantry

            selected[recipe_id] = {
                "recipe_id": recipe_id,
                "title": recipe["title"],
                "matched_ingredients":
                    sorted(matched),
                "missing_ingredients":
                    sorted(missing),
                "matched_count": len(matched),
                "missing_count": len(missing),
                "required_count": len(required),
                "coverage": round(
                    len(matched) / len(required)
                    if required else 0,
                    6
                ),
                "pantry_match": round(
                    len(matched) / len(pantry),
                    6
                ),
                "name_feasible":
                    bool(required) and not missing,
                "selection_criteria": [
                    "PREVIOUS_TARGET"
                ],
                "review_status": "PENDING"
            }

        selected_candidates = list(
            selected.values()
        )

        records.append({
            "query_id": query_id,
            "source_query_id":
                query.get("source_query_id"),
            "query_text": query["query_text"],
            "ingredients": query["ingredients"],
            "status": "CANDIDATES_GENERATED",
            "exact_overlap_recipe_count":
                len(candidates),
            "selected_candidate_count":
                len(selected_candidates),
            "candidates": selected_candidates,
            "proposed_relevant_recipe_ids": [],
            "review_status": "PENDING",
            "independent_annotation": False
        })

        stats["generated"] += 1

        if selected_candidates:
            stats["with_candidates"] += 1
        else:
            stats["without_candidates"] += 1

        stats["total_candidates"] += len(
            selected_candidates
        )

        print(
            query_id,
            "| Exact overlap:", len(candidates),
            "| Selected:", len(selected_candidates)
        )

    assert len(records) == 50
    assert stats["reused"] == 24
    assert stats["generated"] == 26
    assert comparisons == 26000

    report = {
        "metadata": {
            "corpus_sha256": sha256(CORPUS),
            "queries_sha256": sha256(QUERIES),
            "corpus_size": len(recipes),
            "query_count": len(queries),
            "recipe_query_comparisons": comparisons,
            "reused_draft_label_queries":
                stats["reused"],
            "new_candidate_search_queries":
                stats["generated"],
            "queries_with_candidates":
                stats["with_candidates"],
            "queries_without_candidates":
                stats["without_candidates"],
            "total_selected_candidates":
                stats["total_candidates"],
            "independent_annotations": 0,
            "confirmed_labels": 0,
            "official_evaluation": False,
            "candidate_pool_exhaustive": False
        },
        "records": records
    }

    OUTPUT.write_text(
        json.dumps(
            report,
            ensure_ascii=False,
            indent=2
        ) + "\n",
        encoding="utf-8"
    )

    print("=" * 60)
    print("EXTENDED LABEL CANDIDATE GENERATION")
    print("=" * 60)

    for key, value in report["metadata"].items():
        print(f"{key}: {value}")

    print("Output:", OUTPUT)
    print("Original queries modified: NO")
    print("Corpus modified: NO")
    print("Retrieval algorithm modified: NO")
    print("Candidate generation: COMPLETED")


if __name__ == "__main__":
    main()
