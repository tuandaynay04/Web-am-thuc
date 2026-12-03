"""Chạy lại C1/C2/C3 và baseline TF-IDF trên N001–N050 khi không có bộ nhãn.

Bộ nhãn dự thảo (draft_qrels) và candidate_pool.json của lần chạy 03/12 không còn,
nên evaluate_new_query_draft.py không chạy được. Script này dùng lại đúng các hàm
truy hồi của evaluate_new_query_draft.py / evaluate_pilot.py để tái tạo những chỉ số
không cần nhãn: Top 5, coverage, tỷ lệ khả thi theo tên, thời gian truy hồi và trạng
thái trợ lý. Recall@5 / Hit@5 không được tính ở đây.
"""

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
)
from rag_pipeline_v4 import RAGPipelineV4

ROOT = Path(__file__).resolve().parents[2]
CORPUS = ROOT / "data/processed/recipenlg_canonical.json"
QUERIES = ROOT / "evaluation/queries/ai_assisted/new_ingredient_queries/queries_50.json"
OUTPUT = ROOT / "reports/2026-12-03/rerun_without_labels"

EXPECTED = {
    CORPUS: "196ee9ba05bc07c728d5fc00af25bd8524432adee6c2d1a3d29822ce8cc572d8",
    QUERIES: "42758e8531c24bf070dcaea7db7d7410dd45f5ae8a072dd628f5d9be1caeb549",
}

# Top 5 C1 và C2/C3 được nêu trong báo cáo tiến độ T12 (mục 7), dùng để đối chiếu.
REPORTED_TOP5 = {
    "N016": {"C1": ["188", "100", "203", "485", "6"], "C2": ["100", "865", "326", "884", "904"]},
    "N029": {"C1": ["173", "394", "563", "453", "983"], "C2": ["563", "258", "557", "363", "516"]},
    "N045": {"C1": ["267", "476", "554", "549", "96"], "C2": ["267", "302", "657", "554", "476"]},
}


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def row(query, results, recipe_map, seconds):
    ids = [str(item["recipe_id"]) for item in results]
    assert len(ids) <= TOP_K and len(ids) == len(set(ids))
    metrics = [ingredient_metrics(recipe_map[i], query["ingredients"]) for i in ids]
    return {
        "query_id": query["query_id"],
        "ingredients": query["ingredients"],
        "retrieved_recipe_ids": ids,
        "coverage_values": [float(m["coverage"]) for m in metrics],
        "feasibility_values": [int(m["name_feasible"]) for m in metrics],
        "retrieval_seconds": seconds,
    }


def summarize(rows):
    coverage = [v for r in rows for v in r["coverage_values"]]
    feasible = [v for r in rows for v in r["feasibility_values"]]
    return {
        "queries": len(rows),
        "suggestions": len(coverage),
        "empty_results": sum(not r["retrieved_recipe_ids"] for r in rows),
        "coverage": mean(coverage),
        "name_feasible_rate": mean(feasible),
        "mean_retrieval_ms": mean(r["retrieval_seconds"] for r in rows) * 1000,
    }


def main():
    if OUTPUT.exists():
        raise FileExistsError(OUTPUT)
    for path, digest in EXPECTED.items():
        assert sha256(path) == digest, f"Checksum mismatch: {path}"

    recipes = json.loads(CORPUS.read_text(encoding="utf-8"))
    queries = json.loads(QUERIES.read_text(encoding="utf-8"))
    recipe_map = {str(r["source_row_id"]): r for r in recipes}
    assert len(recipes) == len(recipe_map) == 1000 and len(queries) == 50

    start = time.perf_counter()
    baseline = BaselineRetriever(recipes)
    hybrid = HybridRetriever(recipes)
    rag = RAGPipelineV4(recipes, retriever=hybrid)
    print("Initialization seconds:", round(time.perf_counter() - start, 4), flush=True)

    records = {"TFIDF": [], "C1": [], "C2": [], "C3": []}
    for index, query in enumerate(queries, 1):
        question, ingredients = query["query_text"], query["ingredients"]

        start = time.perf_counter()
        tfidf = baseline.search_tfidf(question, top_k=TOP_K)
        records["TFIDF"].append(row(query, tfidf, recipe_map, time.perf_counter() - start))

        start = time.perf_counter()
        c1 = search_c1(baseline, recipe_map, question, ingredients)
        records["C1"].append(row(query, c1, recipe_map, time.perf_counter() - start))

        start = time.perf_counter()
        c2 = hybrid.search(query=question, ingredients=ingredients, top_k=TOP_K, candidate_k=CANDIDATE_K)
        records["C2"].append(row(query, c2, recipe_map, time.perf_counter() - start))

        rag_result = rag.ask(question=question, query_type="ingredient_search", ingredients=ingredients, top_k=TOP_K)
        r3 = row(query, rag_result["retrieved_recipes"], recipe_map, rag_result["retrieval_seconds"])
        r3.update({
            "answer": rag_result["answer"],
            "answer_status": rag_result["answer_status"],
            "same_top5_as_c2": r3["retrieved_recipe_ids"] == records["C2"][-1]["retrieved_recipe_ids"],
        })
        records["C3"].append(r3)
        print(f"[{index:02d}/50] {query['query_id']} status={r3['answer_status']} same_c2_c3={r3['same_top5_as_c2']}", flush=True)

    summaries = {k: summarize(v) for k, v in records.items()}
    c3 = records["C3"]
    rag_summary = {
        "answer_status": dict(Counter(r["answer_status"] for r in c3)),
        "no_evidence_queries": [r["query_id"] for r in c3 if r["answer_status"] != "COMPUTED_FROM_INGREDIENTS"],
        "same_top5_c2_c3": sum(r["same_top5_as_c2"] for r in c3),
    }

    by_id = {k: {r["query_id"]: r["retrieved_recipe_ids"] for r in v} for k, v in records.items()}
    top5_check = {
        qid: {cfg: {"reported": ids, "rerun": by_id[cfg][qid], "match": ids == by_id[cfg][qid]} for cfg, ids in cfgs.items()}
        for qid, cfgs in REPORTED_TOP5.items()
    }

    OUTPUT.mkdir(parents=True)
    (OUTPUT / "rerun_results.json").write_text(json.dumps({
        "status": "RERUN_WITHOUT_LABELS",
        "note": "Recall@5/Hit@5 not computed: draft qrels from 2026-12-03 are missing",
        "input_checksums": {str(p.relative_to(ROOT)): d for p, d in EXPECTED.items()},
        "summaries": summaries,
        "rag_summary": rag_summary,
        "reported_top5_check": top5_check,
        "records": records,
    }, indent=2, ensure_ascii=False), encoding="utf-8")
    with (OUTPUT / "rerun_summary.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["metric", "TFIDF", "C1", "C2", "C3"])
        for key in ["queries", "suggestions", "empty_results", "coverage", "name_feasible_rate", "mean_retrieval_ms"]:
            w.writerow([key] + [round(summaries[c][key], 4) for c in ["TFIDF", "C1", "C2", "C3"]])

    print("\n===== SUMMARY (không có nhãn: chưa tính Recall@5/Hit@5) =====")
    print(f"{'metric':<20}{'TFIDF':>10}{'C1':>10}{'C2':>10}{'C3':>10}")
    for key in ["queries", "suggestions", "empty_results", "coverage", "name_feasible_rate", "mean_retrieval_ms"]:
        print(f"{key:<20}" + "".join(f"{summaries[c][key]:>10.4f}" for c in ["TFIDF", "C1", "C2", "C3"]))
    print("RAG:", rag_summary)
    print("Top 5 so với báo cáo T12:")
    for qid, cfgs in top5_check.items():
        print(" ", qid, {cfg: v["match"] for cfg, v in cfgs.items()})


if __name__ == "__main__":
    main()
