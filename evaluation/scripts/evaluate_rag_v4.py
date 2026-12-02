import csv
import json
import time
import inspect
from pathlib import Path
from collections import Counter
from statistics import mean

from evaluate_pilot import (
    CORPUS,
    QUERIES,
    OUTPUT,
    PANTRY_MAP,
    TOP_K,
    sha256,
)

from hybrid_retrieval import HybridRetriever
from rag_pipeline_v4 import RAGPipelineV4



SUBSTITUTION_MAP = {
    "Q026": ("instant nonfat dry milk", "dry milk"),
    "Q027": ("butter", "margarine"),
    "Q028": ("all-purpose flour", "bread flour"),
    "Q029": ("navy beans", "beans"),
    "Q030": ("chocolate cake mix", "white cake mix"),
    "Q031": ("Canadian bacon", "ham"),
    "Q032": ("green onions", "onion"),
    "Q033": ("fresh dill", "dried dill"),
    "Q034": ("Swiss cheese", "cheddar cheese"),
    "Q035": ("dry yeast", "cake yeast"),
}


def main():

    recipes = json.loads(
        CORPUS.read_text(encoding="utf-8")
    )

    queries = json.loads(
        QUERIES.read_text(encoding="utf-8")
    )

    previous = json.loads(
        (OUTPUT / "pilot_results.json").read_text(
            encoding="utf-8"
        )
    )

    if len(queries) != 50:
        raise ValueError("Expected 50 queries")

    if sha256(CORPUS) != previous["corpus_sha256"]:
        raise ValueError("Corpus checksum mismatch")

    if sha256(QUERIES) != previous["queries_sha256"]:
        raise ValueError("Query checksum mismatch")

    c2_records = {
        row["query_id"]: row
        for row in previous["per_query_results"]["C2"]
    }

    print("=" * 60)
    print("RAG V4 PILOT EVALUATION")
    print("=" * 60)

    print("Corpus:", len(recipes))
    print("Queries:", len(queries))
    print("Corpus SHA256:", sha256(CORPUS))
    print("Queries SHA256:", sha256(QUERIES))
    print("Status: PILOT ONLY")

    start = time.perf_counter()

    retriever = HybridRetriever(recipes)

    rag = RAGPipelineV4(
        recipes,
        retriever=retriever,
    )

    initialization = time.perf_counter() - start

    print("Initialization seconds:", initialization)

    parameters = inspect.signature(rag.ask).parameters

    print("RAG signature:", inspect.signature(rag.ask))

    records = []

    for index, query in enumerate(queries, 1):

        query_id = query["query_id"]
        question = query["query_text"]
        query_type = query["query_type"]
        target = str(query["target_recipe_id"])

        ingredients = PANTRY_MAP.get(query_id)

        kwargs = {
            "question": question,
            "query_type": query_type,
            "ingredients": ingredients,
            "substitution_pair": SUBSTITUTION_MAP.get(query_id),
            "top_k": TOP_K,
        }

        kwargs = {
            key: value
            for key, value in kwargs.items()
            if key in parameters
        }

        start = time.perf_counter()

        result = rag.ask(**kwargs)

        total_seconds = time.perf_counter() - start

        retrieved = result["retrieved_recipes"]

        ids = [
            str(item["recipe_id"])
            for item in retrieved
        ]

        if len(ids) > TOP_K:
            raise ValueError("Too many retrieved recipes")

        if len(ids) != len(set(ids)):
            raise ValueError("Duplicate retrieved recipes")

        c2_ids = [
            str(item["recipe_id"])
            for item in c2_records[query_id]["top_5"]
        ]

        record = {
            "query_id": query_id,
            "query_type": query_type,
            "question": question,
            "target_recipe_id": target,
            "hit_at_5": int(target in ids),
            "target_rank": (
                ids.index(target) + 1
                if target in ids else None
            ),
            "same_top5_as_c2": ids == c2_ids,
            "c2_recipe_ids": c2_ids,
            "v4_recipe_ids": ids,
            "answer": result["answer"],
            "answer_status": result["answer_status"],
            "retrieval_method": result["retrieval_method"],
            "generated_answer": result["generated_answer"],
            "generation_verified": result["generation_verified"],
            "retrieval_seconds": result["retrieval_seconds"],
            "generation_seconds": result["generation_seconds"],
            "total_seconds": total_seconds,
            "evidence": result["evidence"],
            "retrieved_recipes": retrieved,
            "manual_review": "PENDING",
        }

        records.append(record)

        print(
            f"[{index:02d}/50]",
            query_id,
            "Hit:", record["hit_at_5"],
            "Same Top5:", record["same_top5_as_c2"],
            "Status:", record["answer_status"],
            "Seconds:", round(total_seconds, 4),
            flush=True,
        )

    generated = [
        row for row in records
        if row["generated_answer"] is not None
    ]

    summary = {
        "queries": len(records),
        "hits": sum(r["hit_at_5"] for r in records),
        "hit_at_5": mean(r["hit_at_5"] for r in records),
        "same_top5_count": sum(
            r["same_top5_as_c2"] for r in records
        ),
        "different_top5_count": sum(
            not r["same_top5_as_c2"] for r in records
        ),
        "answer_status_distribution": dict(
            Counter(r["answer_status"] for r in records)
        ),
        "generated_answers": len(generated),
        "verified_generated_answers": sum(
            bool(r["generation_verified"]) for r in generated
        ),
        "mean_retrieval_seconds": mean(
            r["retrieval_seconds"] for r in records
        ),
        "mean_generation_seconds": (
            mean(r["generation_seconds"] for r in generated)
            if generated else None
        ),
        "mean_total_seconds": mean(
            r["total_seconds"] for r in records
        ),
        "answer_quality": "PENDING MANUAL REVIEW",
    }

    report = {
        "evaluation_status": "PILOT_ONLY",
        "configuration": "RAG_V4",
        "metric": "Hit@5",
        "corpus_sha256": sha256(CORPUS),
        "queries_sha256": sha256(QUERIES),
        "initialization_seconds": initialization,
        "summary": summary,
        "per_query_results": records,
    }

    OUTPUT.mkdir(parents=True, exist_ok=True)

    result_path = OUTPUT / "rag_v4_results.json"

    result_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    csv_path = OUTPUT / "rag_v4_answer_review.csv"

    fields = [
        "query_id",
        "query_type",
        "question",
        "target_recipe_id",
        "hit_at_5",
        "answer",
        "answer_status",
        "generated_answer",
        "same_top5_as_c2",
        "manual_review",
    ]

    with csv_path.open(
        "w", encoding="utf-8-sig", newline=""
    ) as f:

        writer = csv.DictWriter(
            f,
            fieldnames=fields,
            extrasaction="ignore",
        )

        writer.writeheader()
        writer.writerows(records)

    print("\n" + "=" * 60)
    print("RAG V4 PILOT RESULTS")
    print("=" * 60)

    print(json.dumps(summary, indent=2))

    print("JSON:", result_path)
    print("CSV:", csv_path)

    print("RAG V4 PILOT EVALUATION COMPLETED")


if __name__ == "__main__":
    main()
