import json
import time
import hashlib
import csv

from pathlib import Path
from statistics import mean
from collections import defaultdict

from baseline_retrieval import BaselineRetriever

from matching_retrieval import (
    normalize_pantry,
    get_required_ingredients,
    calculate_coverage,
)

from hybrid_retrieval import (
    HybridRetriever,
    RRF_K,
    CANDIDATE_K,
    RETRIEVAL_WEIGHT,
    COVERAGE_WEIGHT,
)

ROOT = Path(__file__).resolve().parents[2]

CORPUS = ROOT / "data/processed/recipenlg_canonical.json"

QUERIES = (
    ROOT
    / "evaluation/queries/pilot/pilot_queries_50.json"
)

OUTPUT = ROOT / "reports/2026-12-02/pilot"

TOP_K = 5

# Explicit pantry inputs for ingredient queries.
# Derived from query text, not target recipe labels.

PANTRIES = [
    ["cabbage", "onion", "salt"],
    ["flour", "baking powder", "sugar"],
    ["cheddar cheese", "mayonnaise", "taco sauce"],
    ["tomato juice", "oats", "pepper"],
    ["chicken breasts", "onion", "chicken bouillon"],
    ["peanut butter", "cream cheese", "powdered sugar"],
    ["butter", "confectioners sugar", "orange peel"],
    ["egg", "oil", "yellow cake mix"],
    ["buttermilk", "baking soda", "flour"],
    ["parsley", "mayonnaise", "rye bread"],
    ["margarine", "sugar", "butter"],
    ["pork tenderloin", "green chilies", "garlic"],
    ["egg whites", "brown sugar", "vanilla"],
    ["sugar", "cocoa", "flour"],
    ["powdered sugar", "vanilla", "cream cheese"],
    ["shortening", "sugar", "ice water"],
    ["sugar", "egg", "leftover biscuits"],
    ["onion", "cucumber", "italian dressing"],
    ["onion", "mustard", "pork and beans"],
    ["flour", "cheddar cheese", "oleo"],
    ["white potatoes", "milk", "salt", "pepper"],
    ["bourbon", "confectioners sugar",
     "semisweet chocolate"],
    ["lemon juice", "chicken broth", "soy sauce"],
    ["mineral water", "lemon juice", "apple juice"],
    ["tomato soup", "vegetable oil", "ground beef"],
]

PANTRY_MAP = {
    f"Q{i:03d}": pantry
    for i, pantry in enumerate(PANTRIES, 1)
}


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def ingredient_metrics(recipe, ingredients):

    if ingredients is None:
        return {
            "coverage": None,
            "name_feasible": None,
            "missing_ingredients": None,
        }

    pantry = normalize_pantry(ingredients)
    required = get_required_ingredients(recipe)

    return {
        "coverage": calculate_coverage(pantry, required),
        "name_feasible": bool(required) and not (
            required - pantry
        ),
        "missing_ingredients": sorted(required - pantry),
    }


def search_c1(baseline, recipes, question, ingredients):

    candidates = baseline.search_bm25(
        question,
        top_k=CANDIDATE_K,
    )

    results = []

    for rank, item in enumerate(candidates, 1):

        recipe_id = str(item["recipe_id"])

        metrics = ingredient_metrics(
            recipes[recipe_id],
            ingredients,
        )

        # Single-list normalized reciprocal rank.
        retrieval_score = (
            (RRF_K + 1) / (RRF_K + rank)
        )

        score = retrieval_score

        if ingredients is not None:
            score = (
                RETRIEVAL_WEIGHT * retrieval_score
                + COVERAGE_WEIGHT * metrics["coverage"]
            )

        results.append({
            "recipe_id": recipe_id,
            "title": item["title"],
            "score": score,
            "bm25_rank": rank,
            "bm25_score": item["score"],
            **metrics,
        })

    results.sort(
        key=lambda x: (
            -x["score"],
            x["bm25_rank"],
            x["recipe_id"],
        )
    )

    results = results[:TOP_K]

    for rank, item in enumerate(results, 1):
        item["rank"] = rank

    return results


def evaluate_query(query, results, elapsed):

    target = str(query["target_recipe_id"])

    ids = [
        str(item["recipe_id"])
        for item in results
    ]

    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate recipe IDs")

    if len(ids) > TOP_K:
        raise ValueError("Too many retrieved recipes")

    coverage = [
        item["coverage"]
        for item in results
        if item.get("coverage") is not None
    ]

    feasible = [
        item["name_feasible"]
        for item in results
        if item.get("name_feasible") is not None
    ]

    return {
        "query_id": query["query_id"],
        "query_type": query["query_type"],
        "query_text": query["query_text"],
        "target_recipe_id": target,
        "hit_at_5": int(target in ids),
        "target_rank": (
            ids.index(target) + 1
            if target in ids else None
        ),
        "mean_coverage": (
            mean(coverage) if coverage else None
        ),
        "name_feasibility_rate": (
            mean(feasible) if feasible else None
        ),
        "coverage_values": coverage,
        "feasibility_values": feasible,
        "retrieval_seconds": elapsed,
        "top_5": results,
    }


def summarize(records):

    coverage = [
        value
        for row in records
        for value in row["coverage_values"]
    ]

    feasible = [
        value
        for row in records
        for value in row["feasibility_values"]
    ]

    return {
        "queries": len(records),
        "hits": sum(r["hit_at_5"] for r in records),
        "hit_at_5": mean(
            r["hit_at_5"] for r in records
        ),
        "mean_coverage": (
            mean(coverage) if coverage else None
        ),
        "name_feasibility_rate": (
            mean(feasible) if feasible else None
        ),
        "ingredient_results": len(coverage),
        "mean_retrieval_seconds": mean(
            r["retrieval_seconds"] for r in records
        ),
    }


def summarize_groups(records):

    groups = defaultdict(list)

    for row in records:
        groups[row["query_type"]].append(row)

    return {
        key: summarize(value)
        for key, value in groups.items()
    }


def main():

    recipes = json.loads(
        CORPUS.read_text(encoding="utf-8")
    )

    queries = json.loads(
        QUERIES.read_text(encoding="utf-8")
    )

    if len(queries) != 50:
        raise ValueError("Expected 50 pilot queries")

    if len({q["query_id"] for q in queries}) != 50:
        raise ValueError("Duplicate query IDs")

    recipe_map = {
        str(r["source_row_id"]): r
        for r in recipes
    }

    for query in queries:
        if str(query["target_recipe_id"]) not in recipe_map:
            raise ValueError("Invalid target recipe")

    ingredient_ids = {
        q["query_id"]
        for q in queries
        if q["query_type"] == "ingredient_search"
    }

    if ingredient_ids != set(PANTRY_MAP):
        raise ValueError("Pantry mapping mismatch")

    print("=" * 60)
    print("PILOT RETRIEVAL EVALUATION")
    print("=" * 60)

    print("Corpus:", len(recipes))
    print("Queries:", len(queries))
    print("Corpus SHA256:", sha256(CORPUS))
    print("Queries SHA256:", sha256(QUERIES))
    print("Status: PILOT ONLY")

    start = time.perf_counter()

    baseline = BaselineRetriever(recipes)
    hybrid = HybridRetriever(recipes)

    initialization = time.perf_counter() - start

    print("Initialization seconds:", initialization)

    records = {
        "C1": [],
        "C2": [],
    }

    for index, query in enumerate(queries, 1):

        question = query["query_text"]

        ingredients = PANTRY_MAP.get(
            query["query_id"]
        )

        start = time.perf_counter()

        c1 = search_c1(
            baseline,
            recipe_map,
            question,
            ingredients,
        )

        c1_time = time.perf_counter() - start

        start = time.perf_counter()

        c2 = hybrid.search(
            query=question,
            ingredients=ingredients,
            top_k=TOP_K,
            candidate_k=CANDIDATE_K,
        )

        c2_time = time.perf_counter() - start

        row1 = evaluate_query(query, c1, c1_time)
        row2 = evaluate_query(query, c2, c2_time)

        records["C1"].append(row1)
        records["C2"].append(row2)

        print(
            f"[{index:02d}/50]",
            query["query_id"],
            "C1:", row1["hit_at_5"],
            "C2:", row2["hit_at_5"],
            flush=True,
        )

    wins = []
    losses = []
    ties = []

    for a, b in zip(records["C1"], records["C2"]):

        case = {
            "query_id": a["query_id"],
            "query_text": a["query_text"],
            "target_recipe_id": a["target_recipe_id"],
            "C1": a,
            "C2": b,
        }

        if b["hit_at_5"] > a["hit_at_5"]:
            wins.append(case)

        elif b["hit_at_5"] < a["hit_at_5"]:
            losses.append(case)

        else:
            ties.append(case)

    report = {
        "evaluation_status": "PILOT_ONLY",
        "metric": "Hit@5",
        "confirmed_relevance_labels": 0,
        "independent_annotations": 0,
        "corpus_size": len(recipes),
        "query_count": len(queries),
        "corpus_sha256": sha256(CORPUS),
        "queries_sha256": sha256(QUERIES),
        "pantry_map": PANTRY_MAP,
        "initialization_seconds": initialization,
        "configuration": {
            "top_k": TOP_K,
            "candidate_k": CANDIDATE_K,
            "rrf_k": RRF_K,
            "retrieval_weight": RETRIEVAL_WEIGHT,
            "coverage_weight": COVERAGE_WEIGHT,
        },
        "summary": {
            key: summarize(value)
            for key, value in records.items()
        },
        "by_query_type": {
            key: summarize_groups(value)
            for key, value in records.items()
        },
        "per_query_results": records,
        "comparison": {
            "C2_wins": wins,
            "C2_losses": losses,
            "ties": ties,
        },
        "C3_status": (
            "Generation evaluation pending. "
            "Same retrieval architecture as C2."
        ),
    }

    OUTPUT.mkdir(parents=True, exist_ok=True)

    result_path = OUTPUT / "pilot_results.json"

    result_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    csv_path = OUTPUT / "pilot_summary.csv"

    with csv_path.open(
        "w", encoding="utf-8-sig", newline=""
    ) as f:

        fields = [
            "configuration",
            "queries",
            "hits",
            "hit_at_5",
            "mean_coverage",
            "name_feasibility_rate",
            "ingredient_results",
            "mean_retrieval_seconds",
        ]

        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()

        for key, value in report["summary"].items():
            writer.writerow({
                "configuration": key,
                **value,
            })

    print("\n" + "=" * 60)
    print("PILOT RESULTS")
    print("=" * 60)

    for key, value in report["summary"].items():

        print(key)
        print(json.dumps(value, indent=2))

    print("C2 wins:", len(wins))
    print("C2 losses:", len(losses))
    print("Ties:", len(ties))

    print("JSON:", result_path)
    print("CSV:", csv_path)

    print("PILOT EVALUATION COMPLETED")


if __name__ == "__main__":
    main()
