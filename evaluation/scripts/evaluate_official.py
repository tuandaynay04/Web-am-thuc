import argparse
import csv
import json
import time
import subprocess

from pathlib import Path
from datetime import datetime, timezone

from validate_official import (
    CORPUS,
    METADATA,
    ROOT,
    sha256,
    validate_queries,
)

from official_metrics import (
    evaluate_query,
    summarize,
    compare_configurations,
)


TOP_K = 5
CANDIDATE_K = 50


def load_json(path):
    return json.loads(
        path.read_text(encoding="utf-8")
    )


def save_json(path, data):
    path.write_text(
        json.dumps(
            data,
            ensure_ascii=False,
            indent=2,
        ) + "\n",
        encoding="utf-8",
    )


def validate_readiness(
    recipes,
    queries,
    metadata,
    query_path,
    manifest_path,
):

    errors = []

    recipe_ids = {
        str(recipe["source_row_id"])
        for recipe in recipes
    }

    if len(recipes) != 1000:
        errors.append("Unexpected corpus size")

    if len(recipe_ids) != len(recipes):
        errors.append("Duplicate recipe IDs")

    errors.extend(
        validate_queries(queries, recipe_ids)
    )

    source = metadata.get("source", {})
    evaluation = metadata.get("evaluation", {})

    if source.get("researcher_acceptance_confirmed") is not True:
        errors.append(
            "Researcher acceptance not confirmed"
        )

    if source.get("license_status") != "VERIFIED":
        errors.append(
            "Dataset permission not verified"
        )

    if evaluation.get("freeze_status") != "FROZEN":
        errors.append(
            "Corpus is not officially frozen"
        )

    if not manifest_path.is_file():

        errors.append(
            "Frozen evaluation manifest missing"
        )

    else:

        manifest = load_json(manifest_path)

        if manifest.get("corpus_sha256") != sha256(CORPUS):
            errors.append("Corpus checksum mismatch")

        if manifest.get("queries_sha256") != sha256(query_path):
            errors.append("Query checksum mismatch")

        if manifest.get("independent_review_confirmed") is not True:
            errors.append(
                "Independent review not confirmed"
            )

    for query in queries:

        if query.get("unsupported") is True \
                and query.get("relevant_recipe_ids"):

            errors.append(
                f"{query['query_id']}: "
                "conflicting unsupported label"
            )

    return errors


def git_commit():

    return subprocess.check_output(
        ["git", "rev-parse", "HEAD"],
        cwd=ROOT,
        text=True,
    ).strip()


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--queries",
        required=True,
        type=Path,
    )

    parser.add_argument(
        "--manifest",
        required=True,
        type=Path,
    )

    parser.add_argument(
        "--output",
        required=True,
        type=Path,
    )

    args = parser.parse_args()

    recipes = load_json(CORPUS)
    queries = load_json(args.queries)
    metadata = load_json(METADATA)

    print("=" * 60)
    print("OFFICIAL EVALUATION")
    print("=" * 60)

    print("Corpus:", len(recipes))
    print("Queries:", len(queries))
    print("Corpus SHA256:", sha256(CORPUS))
    print("Queries SHA256:", sha256(args.queries))

    errors = validate_readiness(
        recipes,
        queries,
        metadata,
        args.queries,
        args.manifest,
    )

    if errors:

        print("Validation errors:", len(errors))

        for error in errors[:15]:
            print("-", error)

        print("OFFICIAL EVALUATION: BLOCKED")
        print("Models were not initialized.")

        raise SystemExit(1)

    print("READINESS CHECK: PASS")

    # Initialize models only after validation.

    from baseline_retrieval import BaselineRetriever

    from hybrid_retrieval import HybridRetriever

    from rag_pipeline_v2 import RAGPipelineV2

    from evaluate_pilot import search_c1

    recipe_map = {
        str(recipe["source_row_id"]): recipe
        for recipe in recipes
    }

    start = time.perf_counter()

    baseline = BaselineRetriever(recipes)

    hybrid = HybridRetriever(recipes)

    rag = RAGPipelineV2(
        recipes,
        retriever=hybrid,
    )

    initialization_seconds = (
        time.perf_counter() - start
    )

    records = {
        "C1": [],
        "C2": [],
        "C3": [],
    }

    for index, query in enumerate(queries, 1):

        question = query["query_text"]

        ingredients = query.get("ingredients")

        substitution_pair = query.get(
            "substitution_pair"
        )

        # C1: BM25 + Coverage

        start = time.perf_counter()

        c1 = search_c1(
            baseline,
            recipe_map,
            question,
            ingredients,
        )

        c1_time = time.perf_counter() - start

        # C2: Hybrid Retrieval

        start = time.perf_counter()

        c2 = hybrid.search(
            query=question,
            ingredients=ingredients,
            top_k=TOP_K,
            candidate_k=CANDIDATE_K,
        )

        c2_time = time.perf_counter() - start

        # C3: Hybrid Retrieval + RAG

        start = time.perf_counter()

        rag_result = rag.ask(
            question=question,
            query_type=query["query_type"],
            ingredients=ingredients,
            substitution_pair=substitution_pair,
            top_k=TOP_K,
        )

        c3_total_time = (
            time.perf_counter() - start
        )

        c3 = rag_result["retrieved_recipes"]

        row1 = evaluate_query(
            query, c1, c1_time
        )

        row2 = evaluate_query(
            query, c2, c2_time
        )

        row3 = evaluate_query(
            query,
            c3,
            rag_result["retrieval_seconds"],
        )

        row3.update({
            "answer": rag_result["answer"],
            "answer_status": rag_result["answer_status"],
            "generated_answer": rag_result["generated_answer"],
            "generation_verified": rag_result["generation_verified"],
            "generation_seconds": rag_result["generation_seconds"],
            "total_seconds": c3_total_time,
            "evidence": rag_result["evidence"],
            "same_top5_as_c2": (
                row2["retrieved_recipe_ids"]
                == row3["retrieved_recipe_ids"]
            ),
            "manual_review": "PENDING",
        })

        records["C1"].append(row1)
        records["C2"].append(row2)
        records["C3"].append(row3)

        print(
            f"[{index:02d}/{len(queries)}]",
            query["query_id"],
            "C1:", row1["recall_at_5"],
            "C2:", row2["recall_at_5"],
            "C3:", row3["recall_at_5"],
            flush=True,
        )

    summaries = {
        name: summarize(rows)
        for name, rows in records.items()
    }

    report = {
        "evaluation_status": "OFFICIAL",
        "created_at": datetime.now(
            timezone.utc
        ).isoformat(),
        "git_commit": git_commit(),
        "corpus_size": len(recipes),
        "query_count": len(queries),
        "corpus_sha256": sha256(CORPUS),
        "queries_sha256": sha256(args.queries),
        "manifest_sha256": sha256(args.manifest),
        "top_k": TOP_K,
        "candidate_k": CANDIDATE_K,
        "initialization_seconds": initialization_seconds,
        "configurations": {
            "C1": "BM25 + Coverage",
            "C2": "BM25 + Embedding + RRF + Coverage",
            "C3": "Hybrid Retrieval + RAG V2",
        },
        "summary": summaries,
        "comparisons": {
            "C2_vs_C1": compare_configurations(
                records["C1"],
                records["C2"],
            ),
            "C3_vs_C2": compare_configurations(
                records["C2"],
                records["C3"],
            ),
        },
        "per_query_results": records,
    }

    args.output.mkdir(
        parents=True,
        exist_ok=True,
    )

    save_json(
        args.output / "official_results.json",
        report,
    )

    csv_path = (
        args.output / "official_summary.csv"
    )

    fields = [
        "configuration",
        *summaries["C1"].keys(),
    ]

    with csv_path.open(
        "w",
        encoding="utf-8-sig",
        newline="",
    ) as f:

        writer = csv.DictWriter(
            f,
            fieldnames=fields,
        )

        writer.writeheader()

        for name, summary in summaries.items():

            writer.writerow({
                "configuration": name,
                **summary,
            })

    print(json.dumps(
        summaries,
        ensure_ascii=False,
        indent=2,
    ))

    print("Results saved:", args.output)

    print("OFFICIAL EVALUATION COMPLETED")


if __name__ == "__main__":
    main()
