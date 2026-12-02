import json
import random
import hashlib
import time

from pathlib import Path
from statistics import mean

from matching_retrieval import (
    MatchingRetriever,
    get_required_ingredients,
    CORPUS_PATH,
)


ROOT = Path(__file__).resolve().parents[2]

OUTPUT = ROOT / "reports/2026-12-02/feasibility"

SEED = 42
SAMPLE_SIZE = 30
TOP_K = 5

SCENARIOS = {
    "FULL_100": 1.0,
    "PARTIAL_75": 0.75,
    "PARTIAL_50": 0.5,
}


def main():

    recipes = json.loads(
        CORPUS_PATH.read_text(encoding="utf-8")
    )

    rng = random.Random(SEED)

    candidates = sorted(
        [
            recipe for recipe in recipes
            if len(get_required_ingredients(recipe)) >= 4
        ],
        key=lambda recipe: str(recipe["source_row_id"]),
    )

    selected = rng.sample(
        candidates,
        SAMPLE_SIZE,
    )

    retriever = MatchingRetriever(recipes)

    records = []

    print("=" * 60)
    print("INGREDIENT FEASIBILITY EVALUATION")
    print("=" * 60)

    print("Corpus size:", len(recipes))
    print("Eligible recipes:", len(candidates))
    print("Sample size:", SAMPLE_SIZE)
    print("Random seed:", SEED)
    print("Top K:", TOP_K)

    for index, recipe in enumerate(selected, 1):

        target = str(recipe["source_row_id"])

        required = sorted(
            get_required_ingredients(recipe)
        )

        shuffled = required.copy()
        rng.shuffle(shuffled)

        for scenario, ratio in SCENARIOS.items():

            count = max(
                1,
                int(len(required) * ratio),
            )

            pantry = sorted(shuffled[:count])

            start = time.perf_counter()

            results = retriever.search(
                pantry,
                top_k=TOP_K,
            )

            elapsed = time.perf_counter() - start

            ids = [
                item["recipe_id"]
                for item in results
            ]

            feasible_count = sum(
                item["name_feasible"]
                for item in results
            )

            coverage = [
                item["score"]
                for item in results
            ]

            record = {
                "sample_id": index,
                "scenario": scenario,
                "target_recipe_id": target,
                "required_count": len(required),
                "pantry_count": len(pantry),
                "actual_input_ratio": (
                    len(pantry) / len(required)
                ),
                "pantry": pantry,
                "target_hit_at_5": int(target in ids),
                "returned_count": len(results),
                "feasible_count": feasible_count,
                "has_feasible_recipe": (
                    feasible_count > 0
                ),
                "mean_coverage": (
                    mean(coverage) if coverage else 0.0
                ),
                "best_coverage": (
                    max(coverage) if coverage else 0.0
                ),
                "retrieval_seconds": elapsed,
                "results": results,
            }

            records.append(record)

            print(
                f"[{index:02d}/{SAMPLE_SIZE}]",
                scenario,
                "| Target:", target,
                "| Hit:", record["target_hit_at_5"],
                "| Feasible:", feasible_count,
                "| Best coverage:",
                round(record["best_coverage"], 4),
            )

    summary = {}

    for scenario in SCENARIOS:

        rows = [
            row for row in records
            if row["scenario"] == scenario
        ]

        returned = sum(
            row["returned_count"]
            for row in rows
        )

        feasible = sum(
            row["feasible_count"]
            for row in rows
        )

        summary[scenario] = {
            "queries": len(rows),
            "mean_input_ratio": mean(
                row["actual_input_ratio"]
                for row in rows
            ),
            "target_hit_at_5": mean(
                row["target_hit_at_5"]
                for row in rows
            ),
            "returned_recipes": returned,
            "feasible_recipes": feasible,
            "name_feasibility_rate": (
                feasible / returned
                if returned else None
            ),
            "queries_with_feasible_recipe": sum(
                row["has_feasible_recipe"]
                for row in rows
            ),
            "query_success_rate": mean(
                row["has_feasible_recipe"]
                for row in rows
            ),
            "mean_coverage": mean(
                row["mean_coverage"]
                for row in rows
            ),
            "mean_best_coverage": mean(
                row["best_coverage"]
                for row in rows
            ),
            "mean_retrieval_seconds": mean(
                row["retrieval_seconds"]
                for row in rows
            ),
        }

    full_rows = [
        row for row in records
        if row["scenario"] == "FULL_100"
    ]

    full_test_pass = all(
        row["has_feasible_recipe"]
        and row["best_coverage"] == 1.0
        for row in full_rows
    )

    report = {
        "evaluation_type": (
            "CONTROLLED_CORPUS_DERIVED_TEST"
        ),
        "corpus_size": len(recipes),
        "corpus_sha256": hashlib.sha256(
            CORPUS_PATH.read_bytes()
        ).hexdigest(),
        "random_seed": SEED,
        "sample_size": SAMPLE_SIZE,
        "total_queries": len(records),
        "top_k": TOP_K,
        "full_coverage_test_pass": full_test_pass,
        "summary": summary,
        "per_query_results": records,
    }

    OUTPUT.mkdir(
        parents=True,
        exist_ok=True,
    )

    path = OUTPUT / "feasibility_results.json"

    path.write_text(
        json.dumps(
            report,
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    print("\n" + "=" * 60)
    print("FEASIBILITY SUMMARY")
    print("=" * 60)

    print(json.dumps(summary, indent=2))

    print("Total queries:", len(records))

    print(
        "Full coverage test:",
        "PASS" if full_test_pass else "FAIL",
    )

    print("Results saved:", path)

    print("FEASIBILITY EVALUATION COMPLETED")

    if not full_test_pass:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
