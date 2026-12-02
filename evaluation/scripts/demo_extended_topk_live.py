import json
import hashlib
import time
from pathlib import Path

from baseline_retrieval import BaselineRetriever
from hybrid_retrieval import HybridRetriever
from rag_pipeline_v4 import RAGPipelineV4
from evaluate_extended_draft import search_c1

ROOT = Path(__file__).resolve().parents[2]

CORPUS = ROOT / "data/processed/recipenlg_canonical.json"

SAVED = (
    ROOT / "reports/2026-12-02/extended_draft"
    / "extended_draft_results.json"
)

OUT = ROOT / "reports/2026-12-03/topk_demo"

DEMO_IDS = ["I002", "I025", "I026"]

EXPECTED_CORPUS_HASH = (
    "196ee9ba05bc07c728d5fc00af25bd8524432adee6c2d1a3d29822ce8cc572d8"
)

def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def extract_ids(results):
    return [str(item["recipe_id"]) for item in results]

def main():
    OUT.mkdir(parents=True, exist_ok=True)

    corpus_hash = sha256(CORPUS)
    saved_hash = sha256(SAVED)

    assert corpus_hash == EXPECTED_CORPUS_HASH

    recipes = json.loads(
        CORPUS.read_text(encoding="utf-8")
    )

    saved = json.loads(
        SAVED.read_text(encoding="utf-8")
    )

    assert len(recipes) == 1000

    recipe_map = {
        str(recipe["source_row_id"]): recipe
        for recipe in recipes
    }

    assert len(recipe_map) == 1000

    saved_results = {
        config: {
            row["query_id"]: row
            for row in saved["per_query_results"][config]
        }
        for config in ["C1", "C2", "C3"]
    }

    print("===== LIVE TOP-K DEMO =====")
    print("Corpus:", len(recipes))
    print("Corpus SHA256:", corpus_hash)
    print("Evaluation: EXPLORATORY_DRAFT")
    print("Official evaluation: NO")

    print("\n===== INITIALIZING MODELS =====")

    start = time.perf_counter()

    baseline = BaselineRetriever(recipes)
    hybrid = HybridRetriever(recipes)
    rag = RAGPipelineV4(recipes, retriever=hybrid)

    print(
        "Initialization seconds:",
        round(time.perf_counter() - start, 4)
    )

    records = []
    matches = 0
    total = 0

    for query_id in DEMO_IDS:
        query = saved_results["C1"][query_id]

        question = query["query_text"]
        ingredients = query["ingredients"]

        print("\n" + "=" * 70)
        print("Query:", query_id)
        print("Question:", question)
        print("Pantry:", ingredients)

        start = time.perf_counter()

        c1 = search_c1(
            baseline,
            recipe_map,
            question,
            ingredients
        )

        c1_time = time.perf_counter() - start

        start = time.perf_counter()

        c2 = hybrid.search(
            question,
            ingredients=ingredients,
            top_k=5
        )

        c2_time = time.perf_counter() - start

        start = time.perf_counter()

        c3 = rag.ask(
            question=question,
            query_type="ingredient_search",
            ingredients=ingredients,
            top_k=5
        )

        c3_time = time.perf_counter() - start

        record = {
            "query_id": query_id,
            "question": question,
            "ingredients": ingredients,
            "C1": c1,
            "C2": c2,
            "C3": c3,
            "elapsed_seconds": {
                "C1": c1_time,
                "C2": c2_time,
                "C3": c3_time
            }
        }

        # Save raw outputs before inspecting result fields.
        records.append(record)

        (OUT / "live_demo_results.json").write_text(
            json.dumps(
                records,
                ensure_ascii=False,
                indent=2,
                default=str
            ),
            encoding="utf-8"
        )

        for config, output in [
            ("C1", c1),
            ("C2", c2),
            ("C3", c3)
        ]:
            print(f"\n--- {config} ---")

            if isinstance(output, list):
                actual_ids = extract_ids(output)

                expected_ids = [
                    str(x) for x in
                    saved_results[config][query_id]
                    ["retrieved_recipe_ids"]
                ]

                same = actual_ids == expected_ids
                matches += int(same)
                total += 1

                print("Actual Top 5:", actual_ids)
                print("Saved Top 5:", expected_ids)
                print("Ordered match:", same)

                for rank, item in enumerate(output, 1):
                    print(
                        rank,
                        item.get("recipe_id"),
                        item.get("title", "")
                    )

            elif isinstance(output, dict):
                print("Output keys:", list(output))
                print("Answer:", output.get("answer"))
                print(
                    "Answer status:",
                    output.get("answer_status")
                )

            else:
                print("Output type:", type(output).__name__)

    assert sha256(CORPUS) == corpus_hash
    assert sha256(SAVED) == saved_hash

    print("\n===== LIVE DEMO SUMMARY =====")
    print("Queries executed:", len(records))
    print("Configurations executed: 3")
    print("List-output comparisons:", total)
    print("Exact ordered matches:", matches)
    print("Corpus modified: NO")
    print("Original results modified: NO")
    print("Raw outputs saved: YES")
    print("Official evaluation: NO")
    print("EXECUTION: COMPLETED")

if __name__ == "__main__":
    main()
