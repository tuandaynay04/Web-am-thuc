"""Demo Top-5 trực tiếp trên bộ truy vấn N001–N050 và dữ liệu hiện hành (relabel_v2 + rerun_results)."""

import argparse
import csv
import hashlib
import json
import time
from pathlib import Path

from baseline_retrieval import BaselineRetriever
from evaluate_pilot import CANDIDATE_K, search_c1
from hybrid_retrieval import HybridRetriever
from matching_retrieval import calculate_coverage, get_required_ingredients, normalize_pantry
from rag_pipeline_v4 import RAGPipelineV4

ROOT = Path(__file__).resolve().parents[2]
CORPUS = ROOT / "data/processed/recipenlg_canonical.json"
QUERIES = ROOT / "evaluation/queries/ai_assisted/new_ingredient_queries/queries_50.json"
LABELS = ROOT / "evaluation/queries/ai_assisted/new_ingredient_queries/relabel_v2/label_sheet_AI.csv"
RERUN = ROOT / "reports/2026-12-03/rerun_without_labels/rerun_results.json"

DEFAULT_IDS = ["N016", "N031", "N018", "N022", "N004"]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_ai_labels(path: Path) -> dict[str, set[str]]:
    relevant: dict[str, set[str]] = {}
    with path.open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            qid = row["query_id"].strip()
            relevant.setdefault(qid, set())
            if row["label"].strip() == "1":
                relevant[qid].add(row["recipe_id"].strip())
    return relevant


def show_top5(cfg: str, results: list[dict], recipe_map: dict, rel_ids: set[str], pantry_set: set[str]):
    print(f"  [{cfg}]")
    for rank, item in enumerate(results, 1):
        rid = str(item["recipe_id"])
        recipe = recipe_map[rid]
        req = get_required_ingredients(recipe)
        cov = calculate_coverage(pantry_set, req)
        mark = "REL" if rid in rel_ids else "NON"
        print(f"    #{rank} [{mark}] ID={rid:<4} cov={cov*100:5.1f}% | {recipe['title']}")


def main():
    parser = argparse.ArgumentParser(description="Demo Top-5 cho các truy vấn tiêu biểu trên dữ liệu hiện hành.")
    parser.add_argument("--query-ids", nargs="+", default=DEFAULT_IDS)
    args = parser.parse_args()

    print("===== DEMO TOP-5 TRÊN DỮ LIỆU HIỆN HÀNH =====")
    for label, p in (("corpus", CORPUS), ("queries", QUERIES), ("labels_ai", LABELS), ("rerun", RERUN)):
        print(f"  {label:<10}: {p.relative_to(ROOT)} (sha256={sha256(p)[:16]}...)")

    recipes = json.loads(CORPUS.read_text(encoding="utf-8"))
    queries = {q["query_id"]: q for q in json.loads(QUERIES.read_text(encoding="utf-8"))}
    recipe_map = {str(r["source_row_id"]): r for r in recipes}
    ai_relevant = load_ai_labels(LABELS)
    rerun = json.loads(RERUN.read_text(encoding="utf-8"))
    saved_c1 = {r["query_id"]: r["retrieved_recipe_ids"] for r in rerun["records"]["C1"]}
    saved_c2 = {r["query_id"]: r["retrieved_recipe_ids"] for r in rerun["records"]["C2"]}

    t0 = time.perf_counter()
    baseline = BaselineRetriever(recipes)
    hybrid = HybridRetriever(recipes)
    rag = RAGPipelineV4(recipes, retriever=hybrid)
    print(f"Initialization seconds: {time.perf_counter() - t0:.3f}")

    for qid in args.query_ids:
        q = queries[qid]
        ings = q["ingredients"]
        pantry = normalize_pantry(ings)
        rel_ids = ai_relevant.get(qid, set())

        t_tfidf = time.perf_counter()
        res_tfidf = baseline.search_tfidf(q["query_text"], top_k=5)
        ms_tfidf = (time.perf_counter() - t_tfidf) * 1000

        t_c1 = time.perf_counter()
        res_c1 = search_c1(baseline, recipe_map, q["query_text"], ings)
        ms_c1 = (time.perf_counter() - t_c1) * 1000

        t_c2 = time.perf_counter()
        res_c2 = hybrid.search(query=q["query_text"], ingredients=ings, top_k=5, candidate_k=CANDIDATE_K)
        ms_c2 = (time.perf_counter() - t_c2) * 1000

        t_c3 = time.perf_counter()
        ans_c3 = rag.ask(question=q["query_text"], query_type="ingredient_search", ingredients=ings, top_k=5)
        ms_c3 = (time.perf_counter() - t_c3) * 1000

        match_c1 = [str(x["recipe_id"]) for x in res_c1] == [str(x) for x in saved_c1[qid]]
        match_c2 = [str(x["recipe_id"]) for x in res_c2] == [str(x) for x in saved_c2[qid]]

        print("\n" + "=" * 75)
        print(f"{qid} | ingredients={ings} | AI_relevant={sorted(rel_ids, key=int)}")
        print(f"Latency (ms): TFIDF={ms_tfidf:.2f} | C1={ms_c1:.2f} | C2={ms_c2:.2f} | C3={ms_c3:.2f}")
        print(f"Matches saved rerun_results: C1={match_c1}, C2={match_c2}")
        show_top5("TF-IDF", res_tfidf, recipe_map, rel_ids, pantry)
        show_top5("C1 (BM25+Cov)", res_c1, recipe_map, rel_ids, pantry)
        show_top5("C2 (Hybrid+Cov)", res_c2, recipe_map, rel_ids, pantry)
        print(f"  [C3 Assistant] status={ans_c3['answer_status']}")
        for line in ans_c3["answer"].splitlines()[:3]:
            print(f"    {line}")


if __name__ == "__main__":
    main()
