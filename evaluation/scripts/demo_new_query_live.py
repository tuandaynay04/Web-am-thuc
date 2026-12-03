import argparse
import json
import time

from datetime import datetime

from evaluate_pilot import (
    normalize_pantry,
    get_required_ingredients,
)

from evaluate_new_query_draft import (
    ROOT,
    CORPUS,
    QUERIES,
    FROZEN,
    OUTPUT,
    TOP_K,
    CANDIDATE_K,
    BaselineRetriever,
    HybridRetriever,
    RAGPipelineV4,
    search_c1,
    ingredient_metrics,
    evaluate_query,
    verify_inputs,
    load_json,
    sha256,
)

SAVED = OUTPUT / "new_query_draft_results.json"

DEFAULT_IDS = ["N016", "N029", "N045", "N004"]

CONFIG_NAMES = {
    "C1": "BM25 + Coverage",
    "C2": "Hybrid RRF + Coverage",
    "C3": "Hybrid + Assistant",
}


def percent(value):
    if value is None:
        return "N/A"
    return f"{value * 100:.2f}%"


def show_summary(saved):
    print("\n===== SAVED EVALUATION SUMMARY =====")
    print(f"{'Metric':<28}{'C1':>12}{'C2':>12}{'C3':>12}")

    metrics = [
        ("Recall@5", "mean_draft_recall_at_5"),
        ("Hit@5", "mean_draft_hit_at_5"),
        ("Coverage", "mean_coverage"),
        ("Name feasibility", "name_feasibility_rate"),
        ("Unjudged@5", "unjudged_at_5_rate"),
    ]

    for name, key in metrics:
        values = [
            percent(saved["summary"][c][key])
            for c in CONFIG_NAMES
        ]

        print(
            f"{name:<28}"
            + "".join(f"{v:>12}" for v in values)
        )

    print("Queries: 50")
    print("Recall-eligible queries: 19")
    print("Evaluation: EXPLORATORY DRAFT")


def show_result(config, row, recipe_map, query, expected):
    print("\n" + "-" * 75)
    print(f"{config} - {CONFIG_NAMES[config]}")
    print("-" * 75)

    print("Recall@5:", percent(row["draft_recall_at_5"]))
    print("Hit@5:", percent(row["draft_hit_at_5"]))

    print(
        "Retrieval time:",
        f'{row["retrieval_seconds"] * 1000:.2f} ms'
    )

    print(
        "Total time:",
        f'{row["total_seconds"] * 1000:.2f} ms'
    )

    positives = set(query["proposed_relevant_recipe_ids"])
    negatives = set(query["proposed_non_relevant_recipe_ids"])

    for rank, item in enumerate(row["top_5"], 1):
        recipe_id = str(item["recipe_id"])
        recipe = recipe_map[recipe_id]

        metrics = ingredient_metrics(
            recipe,
            query["ingredients"]
        )

        if recipe_id in positives:
            label = "RELEVANT (DRAFT)"
        elif recipe_id in negatives:
            label = "NOT_RELEVANT (DRAFT)"
        else:
            label = "UNJUDGED"

        print(
            f"\n{rank}. "
            f"{item.get('title', recipe.get('title', ''))}"
            f" [ID: {recipe_id}]"
        )

        print("   Coverage:", percent(metrics["coverage"]))

        print(
            "   Matched:",
            ", ".join(sorted(
                normalize_pantry(query["ingredients"])
                & get_required_ingredients(recipe)
            )) or "-"
        )

        print(
            "   Missing:",
            ", ".join(metrics.get(
                "missing_ingredients",
                item.get("missing_ingredients", [])
            )) or "-"
        )

        print("   Draft label:", label)

        print(
            "   Name feasible:",
            metrics["name_feasible"]
        )

    same = (
        row["retrieved_recipe_ids"]
        == expected["retrieved_recipe_ids"]
    )

    print("\nActual Top 5:", row["retrieved_recipe_ids"])
    print("Saved Top 5: ", expected["retrieved_recipe_ids"])
    print("Ordered match:", "PASS" if same else "FAIL")

    return same


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--ids",
        nargs="+",
        default=DEFAULT_IDS
    )

    parser.add_argument(
        "--all",
        action="store_true"
    )

    args = parser.parse_args()

    verify_inputs()

    protected_files = [
        CORPUS,
        QUERIES,
        FROZEN / "qrels.json",
        FROZEN / "query_judgments.json",
        FROZEN / "metadata.json",
        *OUTPUT.glob("*")
    ]

    before = {
        p: sha256(p)
        for p in protected_files
        if p.is_file()
    }

    recipes = load_json(CORPUS)
    saved = load_json(SAVED)

    judgments = load_json(
        FROZEN / "query_judgments.json"
    )

    queries = {
        q["query_id"]: q
        for q in load_json(QUERIES)
    }

    recipe_map = {
        str(r["source_row_id"]): r
        for r in recipes
    }

    saved_rows = {
        config: {
            row["query_id"]: row
            for row in saved["per_query_results"][config]
        }
        for config in CONFIG_NAMES
    }

    demo_ids = sorted(queries) if args.all else args.ids

    for qid in demo_ids:
        if qid not in queries:
            raise ValueError(f"Unknown query: {qid}")

    print("=" * 75)
    print("RECIPE RETRIEVAL - LIVE MODEL DEMO")
    print("=" * 75)

    print("Corpus:", len(recipes))
    print("Queries selected:", len(demo_ids))
    print("Evaluation: EXPLORATORY DRAFT")

    show_summary(saved)

    print("\nInitializing retrieval models...")

    start = time.perf_counter()

    baseline = BaselineRetriever(recipes)
    hybrid = HybridRetriever(recipes)

    rag = RAGPipelineV4(
        recipes,
        retriever=hybrid
    )

    initialization = time.perf_counter() - start

    print(f"Initialization: {initialization:.2f} seconds")

    records = []
    matches = 0
    status_matches = 0

    for qid in demo_ids:
        j = judgments[qid]

        query = {
            **queries[qid],
            "proposed_relevant_recipe_ids":
                j["relevant_recipe_ids"],
            "proposed_non_relevant_recipe_ids":
                j["not_relevant_recipe_ids"],
            "uncertain_recipe_ids":
                j["uncertain_recipe_ids"],
        }

        question = query["query_text"]
        ingredients = query["ingredients"]

        print("\n" + "=" * 75)
        print("QUERY:", qid)
        print("Question:", question)
        print("Ingredients:", ", ".join(ingredients))
        print(
            "Draft positive labels:",
            len(query["proposed_relevant_recipe_ids"])
        )

        start = time.perf_counter()

        c1 = search_c1(
            baseline,
            recipe_map,
            question,
            ingredients
        )

        t1 = time.perf_counter() - start

        start = time.perf_counter()

        c2 = hybrid.search(
            query=question,
            ingredients=ingredients,
            top_k=TOP_K,
            candidate_k=CANDIDATE_K
        )

        t2 = time.perf_counter() - start

        start = time.perf_counter()

        c3 = rag.ask(
            question=question,
            query_type="ingredient_search",
            ingredients=ingredients,
            top_k=TOP_K
        )

        t3 = time.perf_counter() - start

        rows = {
            "C1": evaluate_query(
                query, c1, recipe_map, t1, t1
            ),
            "C2": evaluate_query(
                query, c2, recipe_map, t2, t2
            ),
            "C3": evaluate_query(
                query,
                c3["retrieved_recipes"],
                recipe_map,
                c3["retrieval_seconds"],
                t3
            ),
        }

        checks = {}

        for config, row in rows.items():
            same = show_result(
                config,
                row,
                recipe_map,
                query,
                saved_rows[config][qid]
            )

            checks[config] = same
            matches += int(same)

        print("\n===== ASSISTANT RESPONSE =====")
        print(c3["answer"])
        print("\nStatus:", c3["answer_status"])

        status_ok = (
            c3["answer_status"]
            == saved_rows["C3"][qid]["answer_status"]
        )

        status_matches += int(status_ok)

        print(
            "Saved status match:",
            "PASS" if status_ok else "FAIL"
        )

        r1 = rows["C1"]["draft_recall_at_5"]
        r2 = rows["C2"]["draft_recall_at_5"]

        if r1 is not None and r2 is not None:
            print(
                "Hybrid vs BM25:",
                f"{(r2 - r1) * 100:+.2f} percentage points"
            )
        else:
            print("Recall comparison: N/A")

        records.append({
            "query_id": qid,
            "query": query,
            "results": rows,
            "assistant": c3,
            "ordered_matches": checks,
            "status_match": status_ok
        })

    unchanged = all(
        sha256(p) == digest
        for p, digest in before.items()
    )

    total = len(demo_ids) * 3

    passed = (
        matches == total
        and status_matches == len(demo_ids)
        and unchanged
    )

    verification = {
        "queries_executed": len(demo_ids),
        "configurations": 3,
        "ordered_matches": matches,
        "ordered_comparisons": total,
        "status_matches": status_matches,
        "protected_files_unchanged": unchanged,
        "initialization_seconds": initialization,
        "official_evaluation": False,
        "verification": "PASS" if passed else "FAIL"
    }

    out = (
        ROOT / "reports/2026-12-03/new_query_live_demo"
        / datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    )

    out.mkdir(parents=True, exist_ok=False)

    (out / "live_demo_results.json").write_text(
        json.dumps(
            records,
            ensure_ascii=False,
            indent=2,
            default=str
        ),
        encoding="utf-8"
    )

    (out / "live_demo_verification.json").write_text(
        json.dumps(verification, indent=2),
        encoding="utf-8"
    )

    print("\n" + "=" * 75)
    print("LIVE DEMO VERIFICATION")
    print("=" * 75)

    print("Queries executed:", len(demo_ids))
    print("Ordered Top 5 matches:", f"{matches}/{total}")

    print(
        "Assistant status matches:",
        f"{status_matches}/{len(demo_ids)}"
    )

    print("Protected files unchanged:", unchanged)
    print("Output directory:", out)
    print("VERIFICATION:", verification["verification"])

    if not passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
