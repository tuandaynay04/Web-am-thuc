import csv
import json
import time
import hashlib

from pathlib import Path
from statistics import mean
from collections import Counter

from evaluate_pilot import (
    BaselineRetriever,
    HybridRetriever,
    search_c1,
    ingredient_metrics,
    TOP_K,
    CANDIDATE_K,
    RRF_K,
    RETRIEVAL_WEIGHT,
    COVERAGE_WEIGHT,
)

from rag_pipeline_v4 import RAGPipelineV4

from semantic_retrieval import (
    MODEL_NAME,
    MODEL_REVISION,
)

ROOT = Path(__file__).resolve().parents[2]

CORPUS = ROOT / "data/processed/recipenlg_canonical.json"

BASE = ROOT / "evaluation/queries/ai_assisted/new_ingredient_queries"

QUERIES = BASE / "queries_50.json"

LABELS = BASE / "label_review_final_draft.csv"

FROZEN = BASE / "draft_qrels"

OUTPUT = ROOT / "reports/2026-12-03/new_query_draft"

EXPECTED_CORPUS_SHA = (
    "196ee9ba05bc07c728d5fc00af25bd8524432adee6c2d1a3d29822ce8cc572d8"
)

EXPECTED_QUERY_SHA = (
    "42758e8531c24bf070dcaea7db7d7410dd45f5ae8a072dd628f5d9be1caeb549"
)

EXPECTED_LABEL_SHA = (
    "f52e7d166b93261864b9313d5f3e11a9d2bbe64b51535c275490f5b9dac07749"
)


def sha256(path):
    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest()


def load_json(path):
    return json.loads(
        path.read_text(encoding="utf-8")
    )


def average(values):
    values = list(values)
    return mean(values) if values else None


def verify_inputs():

    expected = {
        CORPUS: EXPECTED_CORPUS_SHA,
        QUERIES: EXPECTED_QUERY_SHA,
        LABELS: EXPECTED_LABEL_SHA,
    }

    for path, digest in expected.items():

        if sha256(path) != digest:
            raise ValueError(
                f"Checksum mismatch: {path}"
            )

    checked = set()

    for line in (
        FROZEN / "checksums.sha256"
    ).read_text().splitlines():

        digest, filename = line.split(maxsplit=1)
        filename = filename.strip()

        if filename not in {
            "qrels.json",
            "query_judgments.json",
            "metadata.json"
        }:
            raise ValueError(
                f"Unexpected checksum entry: {filename}"
            )

        if sha256(FROZEN / filename) != digest:
            raise ValueError(
                f"Frozen checksum mismatch: {filename}"
            )

        checked.add(filename)

    assert checked == {
        "qrels.json",
        "query_judgments.json",
        "metadata.json"
    }

    print("Input checksum validation: PASS")


def evaluate_query(
    query,
    results,
    recipe_map,
    retrieval_seconds,
    total_seconds,
):

    ids = [
        str(item["recipe_id"])
        for item in results
    ]

    assert len(ids) <= TOP_K
    assert len(ids) == len(set(ids))
    assert set(ids) <= set(recipe_map)

    positives = set(
        query["proposed_relevant_recipe_ids"]
    )

    negatives = set(
        query["proposed_non_relevant_recipe_ids"]
    )

    uncertain = set(
        query["uncertain_recipe_ids"]
    )

    assert not positives & negatives
    assert not positives & uncertain
    assert not negatives & uncertain

    retrieved = set(ids)

    matched = retrieved & positives

    recall = (
        len(matched) / len(positives)
        if positives else None
    )

    hit = (
        int(bool(matched))
        if positives else None
    )

    coverage = []
    feasibility = []

    for recipe_id in ids:

        metrics = ingredient_metrics(
            recipe_map[recipe_id],
            query["ingredients"],
        )

        coverage.append(
            float(metrics["coverage"])
        )

        feasibility.append(
            int(metrics["name_feasible"])
        )

    return {
        "query_id": query["query_id"],
        "query_origin": query["query_origin"],
        "query_text": query["query_text"],
        "ingredients": query["ingredients"],
        "proposed_relevant_recipe_ids": sorted(
            positives
        ),
        "retrieved_recipe_ids": ids,
        "matched_positive_ids": sorted(matched),
        "positive_count": len(positives),
        "retrieved_count": len(ids),
        "draft_recall_at_5": recall,
        "draft_hit_at_5": hit,
        "returned_positive_count": len(matched),
        "returned_negative_count": len(
            retrieved & negatives
        ),
        "returned_uncertain_count": len(
            retrieved & uncertain
        ),
        "returned_outside_pool_count": len(
            retrieved - positives
            - negatives - uncertain
        ),
        "unjudged_count": len(
            retrieved - positives - negatives
        ),
        "coverage_values": coverage,
        "feasibility_values": feasibility,
        "retrieval_seconds": retrieval_seconds,
        "total_seconds": total_seconds,
        "top_5": results,
    }


def summarize(records):

    eligible = [
        r for r in records
        if r["draft_recall_at_5"] is not None
    ]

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

    returned = sum(
        r["retrieved_count"]
        for r in records
    )

    unjudged = sum(
        r["unjudged_count"]
        for r in records
    )

    successful = sum(
        any(r["feasibility_values"])
        for r in records
    )

    return {
        "total_queries": len(records),
        "draft_recall_queries": len(eligible),
        "excluded_from_draft_recall": (
            len(records) - len(eligible)
        ),
        "mean_draft_recall_at_5": average(
            r["draft_recall_at_5"]
            for r in eligible
        ),
        "mean_draft_hit_at_5": average(
            r["draft_hit_at_5"]
            for r in eligible
        ),
        "mean_coverage": average(coverage),
        "name_feasibility_rate": average(feasible),
        "queries_with_feasible_recipe": successful,
        "query_success_rate": (
            successful / len(records)
            if records else None
        ),
        "returned_results": returned,
        "zero_result_queries": sum(
            r["retrieved_count"] == 0
            for r in records
        ),
        "returned_positive_count": sum(
            r["returned_positive_count"]
            for r in records
        ),
        "returned_negative_count": sum(
            r["returned_negative_count"]
            for r in records
        ),
        "returned_uncertain_count": sum(
            r["returned_uncertain_count"]
            for r in records
        ),
        "returned_outside_pool_count": sum(
            r["returned_outside_pool_count"]
            for r in records
        ),
        "unjudged_results": unjudged,
        "unjudged_at_5_rate": (
            unjudged / returned
            if returned else None
        ),
        "mean_retrieval_seconds": average(
            r["retrieval_seconds"]
            for r in records
        ),
        "mean_total_seconds": average(
            r["total_seconds"]
            for r in records
        ),
    }


def compare(before, after):

    counts = Counter({
        "wins": 0,
        "losses": 0,
        "ties": 0,
        "excluded": 0,
    })

    cases = []

    for a, b in zip(before, after):

        assert a["query_id"] == b["query_id"]

        x = a["draft_recall_at_5"]
        y = b["draft_recall_at_5"]

        if x is None or y is None:
            status = "excluded"
        elif y > x:
            status = "wins"
        elif y < x:
            status = "losses"
        else:
            status = "ties"

        counts[status] += 1

        cases.append({
            "query_id": a["query_id"],
            "before": x,
            "after": y,
            "status": status,
        })

    return {
        "counts": dict(counts),
        "cases": cases,
    }


def main():

    if OUTPUT.exists():
        raise FileExistsError(OUTPUT)

    verify_inputs()

    recipes = load_json(CORPUS)

    judgments = load_json(FROZEN / "query_judgments.json")

    qrels = load_json(
        FROZEN / "qrels.json"
    )

    metadata = load_json(
        FROZEN / "metadata.json"
    )

    source_queries = {
        q["query_id"]: q
        for q in load_json(QUERIES)
    }

    assert set(judgments) == set(source_queries) == set(qrels)
    assert metadata["metric_policy"]["recall_hit_denominator"] == 19
    assert metadata["metric_policy"]["top_k"] == TOP_K == 5
    for relative, digest in metadata["input_checksums"].items():
        assert sha256(ROOT / relative) == digest, relative
    queries = []
    for qid, source in sorted(source_queries.items()):
        j = judgments[qid]
        assert source["query_origin"] == "NEW_AI_ASSISTED"
        assert j["recall_eligible"] == bool(j["relevant_recipe_ids"])
        queries.append({**source,
            "proposed_relevant_recipe_ids": j["relevant_recipe_ids"],
            "proposed_non_relevant_recipe_ids": j["not_relevant_recipe_ids"],
            "uncertain_recipe_ids": j["uncertain_recipe_ids"],
        })
    assert sum(len(q["proposed_relevant_recipe_ids"]) for q in queries) == 86
    assert sum(len(q["uncertain_recipe_ids"]) for q in queries) == 1720
    assert not any(q["proposed_non_relevant_recipe_ids"] for q in queries)

    recipe_map = {
        str(r["source_row_id"]): r
        for r in recipes
    }

    assert len(recipes) == 1000
    assert len(recipe_map) == 1000
    assert len(queries) == 50
    assert len(source_queries) == 50

    assert len({
        q["query_id"] for q in queries
    }) == 50

    assert set(qrels) == set(source_queries)

    assert metadata["status"] == (
        "FROZEN_EXPLORATORY_DRAFT"
    )

    assert metadata["official_evaluation"] is False

    assert sum(
        bool(q["proposed_relevant_recipe_ids"])
        for q in queries
    ) == 19

    for query in queries:

        qid = query["query_id"]
        source = source_queries[qid]

        assert query["query_type"] == (
            "ingredient_search"
        )

        assert query["query_text"] == (
            source["query_text"]
        )

        assert query["ingredients"] == (
            source["ingredients"]
        )

        assert query["query_origin"] == (
            source["query_origin"]
        )

        assert set(qrels[qid]) == set(
            query["proposed_relevant_recipe_ids"]
        )

        assert all(
            value == 1
            for value in qrels[qid].values()
        )

    print("=" * 60)
    print("NEW QUERY DRAFT RETRIEVAL EVALUATION")
    print("=" * 60)

    print("Corpus:", len(recipes))
    print("Queries:", len(queries))
    print("Draft Recall queries: 19")
    print("Status: EXPLORATORY ONLY")
    print("Official evaluation: NOT AUTHORIZED")

    start = time.perf_counter()

    baseline = BaselineRetriever(recipes)

    hybrid = HybridRetriever(recipes)

    rag = RAGPipelineV4(
        recipes,
        retriever=hybrid,
    )

    initialization = time.perf_counter() - start

    print(
        "Initialization seconds:",
        round(initialization, 4)
    )

    records = {
        "C1": [],
        "C2": [],
        "C3": [],
    }

    for index, query in enumerate(queries, 1):

        question = query["query_text"]
        ingredients = query["ingredients"]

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

        start = time.perf_counter()

        rag_result = rag.ask(
            question=question,
            query_type="ingredient_search",
            ingredients=ingredients,
            top_k=TOP_K,
        )

        c3_total = time.perf_counter() - start

        row1 = evaluate_query(
            query, c1, recipe_map,
            c1_time, c1_time
        )

        row2 = evaluate_query(
            query, c2, recipe_map,
            c2_time, c2_time
        )

        row3 = evaluate_query(
            query,
            rag_result["retrieved_recipes"],
            recipe_map,
            rag_result["retrieval_seconds"],
            c3_total,
        )

        row3.update({
            "answer": rag_result["answer"],
            "answer_status": rag_result["answer_status"],
            "retrieval_method": rag_result["retrieval_method"],
            "generated_answer": rag_result["generated_answer"],
            "generation_seconds": rag_result["generation_seconds"],
            "generation_verified": rag_result["generation_verified"],
            "evidence": rag_result["evidence"],
            "answer_review": "PENDING",
            "same_top5_as_c2": (
                row2["retrieved_recipe_ids"]
                == row3["retrieved_recipe_ids"]
            ),
        })

        records["C1"].append(row1)
        records["C2"].append(row2)
        records["C3"].append(row3)

        print(
            f"[{index:02d}/50]",
            query["query_id"],
            "C1:", row1["draft_recall_at_5"],
            "C2:", row2["draft_recall_at_5"],
            "C3:", row3["draft_recall_at_5"],
            "Same C2/C3:", row3["same_top5_as_c2"],
            flush=True,
        )

    summaries = {
        key: summarize(value)
        for key, value in records.items()
    }

    by_origin = {}

    for config, rows in records.items():

        by_origin[config] = {}

        for origin in [
             "NEW_AI_ASSISTED"
        ]:

            subset = [
                r for r in rows
                if r["query_origin"] == origin
            ]

            by_origin[config][origin] = summarize(
                subset
            )

    rag_summary = {
        "same_top5_as_c2": sum(
            r["same_top5_as_c2"]
            for r in records["C3"]
        ),
        "different_top5_from_c2": sum(
            not r["same_top5_as_c2"]
            for r in records["C3"]
        ),
        "answer_status_distribution": dict(
            Counter(
                r["answer_status"]
                for r in records["C3"]
            )
        ),
        "generated_answers": sum(
            r["generated_answer"] is not None
            for r in records["C3"]
        ),
        "verified_answers": 0,
        "answer_quality": "PENDING MANUAL REVIEW",
    }

    report = {
        "evaluation_status": "EXPLORATORY_DRAFT_ONLY",
        "official_evaluation": False,
        "independent_annotations": 0,
        "confirmed_labels": 0,
        "corpus_size": len(recipes),
        "query_count": len(queries),
        "corpus_sha256": sha256(CORPUS),
        "queries_sha256": sha256(QUERIES),
        "qrels_sha256": sha256(
            FROZEN / "qrels.json"
        ),
        "judgments_sha256": sha256(
            FROZEN / "query_judgments.json"
        ),
        "initialization_seconds": initialization,
        "configuration": {
            "top_k": TOP_K,
            "candidate_k": CANDIDATE_K,
            "rrf_k": RRF_K,
            "retrieval_weight": RETRIEVAL_WEIGHT,
            "coverage_weight": COVERAGE_WEIGHT,
            "embedding_model": MODEL_NAME,
            "embedding_revision": MODEL_REVISION,
        },
        "summary": summaries,
        "by_query_origin": by_origin,
        "comparison": {
            "C1_vs_C2": compare(
                records["C1"], records["C2"]
            ),
            "C2_vs_C3": compare(
                records["C2"], records["C3"]
            ),
        },
        "rag_summary": rag_summary,
        "per_query_results": records,
        "limitations": [
            "AI-assisted draft relevance judgments",
            "Non-exhaustive candidate pool",
            "1720 uncertain candidate pairs",
            "Queries previously used for candidate pooling; not an independent test set",
            "31 queries without positive draft labels",
            "Corpus license verification pending",
            "Name feasibility does not verify quantities",
        ],
    }

    verify_inputs()
    for relative, digest in metadata["input_checksums"].items():
        assert sha256(ROOT / relative) == digest, relative

    OUTPUT.mkdir(
        parents=True,
        exist_ok=False
    )

    json_path = OUTPUT / "new_query_draft_results.json"

    json_path.write_text(
        json.dumps(
            report,
            ensure_ascii=False,
            indent=2
        ) + "\n",
        encoding="utf-8"
    )

    csv_path = OUTPUT / "new_query_draft_summary.csv"

    fields = [
        "configuration",
        "query_group",
        *summaries["C1"].keys()
    ]

    with csv_path.open(
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as f:

        writer = csv.DictWriter(
            f,
            fieldnames=fields
        )

        writer.writeheader()

        for config, summary in summaries.items():

            writer.writerow({
                "configuration": config,
                "query_group": "ALL",
                **summary,
            })

            for origin, group in (
                by_origin[config].items()
            ):

                writer.writerow({
                    "configuration": config,
                    "query_group": origin,
                    **group,
                })

    review_path = OUTPUT / "new_query_rag_answer_review.csv"

    review_fields = [
        "query_id",
        "query_origin",
        "query_text",
        "answer",
        "answer_status",
        "same_top5_as_c2",
        "answer_review",
    ]

    with review_path.open(
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as f:

        writer = csv.DictWriter(
            f,
            fieldnames=review_fields,
            extrasaction="ignore",
        )

        writer.writeheader()
        writer.writerows(records["C3"])

    print("\n" + "=" * 60)
    print("NEW QUERY DRAFT RESULTS")
    print("=" * 60)

    for config, summary in summaries.items():

        print("\n", config)

        print(json.dumps(
            summary,
            indent=2
        ))

    print("\nRESULTS BY QUERY ORIGIN")

    print(json.dumps(
        by_origin,
        indent=2
    ))

    print("\nRAG SUMMARY")

    print(json.dumps(
        rag_summary,
        indent=2
    ))

    print(
        "C1 vs C2:",
        report["comparison"]["C1_vs_C2"]["counts"]
    )

    print(
        "C2 vs C3:",
        report["comparison"]["C2_vs_C3"]["counts"]
    )

    print("JSON:", json_path)
    print("CSV:", csv_path)
    print("Answer review:", review_path)

    print("Corpus modified: NO")
    print("Queries modified: NO")
    print("Frozen qrels modified: NO")
    print("Retrieval algorithm modified: NO")
    print("Official evaluation: NOT AUTHORIZED")
    print("NEW QUERY DRAFT EVALUATION COMPLETED")


if __name__ == "__main__":
    main()
