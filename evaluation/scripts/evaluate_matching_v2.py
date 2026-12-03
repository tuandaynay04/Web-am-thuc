"""Đánh giá đối chứng đối sánh nguyên liệu V1 (matching_retrieval) vs V2 (ingredient_matching_v2) trên N001–N050."""

import csv
import json
import time
from pathlib import Path
from statistics import mean

from baseline_retrieval import BaselineRetriever, tokenize
from evaluate_pilot import CANDIDATE_K, COVERAGE_WEIGHT, RETRIEVAL_WEIGHT, RRF_K, TOP_K, ingredient_metrics, search_c1
from hybrid_retrieval import HybridRetriever, reciprocal_rank_fusion
from ingredient_matching_v2 import match_ingredients_v2
from matching_retrieval import get_required_ingredients

ROOT = Path(__file__).resolve().parents[2]
CORPUS = ROOT / "data/processed/recipenlg_canonical.json"
QUERIES = ROOT / "evaluation/queries/ai_assisted/new_ingredient_queries/queries_50.json"
LABELS = ROOT / "evaluation/queries/ai_assisted/new_ingredient_queries/relabel_v2/label_sheet_AI.csv"
OUT_DIR = ROOT / "reports/2026-12-03/matching_v2_eval"


def load_ai_qrels(path: Path) -> dict[str, set[str]]:
    qrels: dict[str, set[str]] = {}
    with path.open(encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            q = r["query_id"].strip()
            qrels.setdefault(q, set())
            if r["label"].strip() == "1":
                qrels[q].add(r["recipe_id"].strip())
    return qrels


def v2_metrics(recipe: dict, pantry_ingredients: list[str]) -> dict:
    required = get_required_ingredients(recipe)
    return match_ingredients_v2(pantry_ingredients, required)


def search_c1_v2(baseline: BaselineRetriever, recipe_map: dict, question: str, ingredients: list[str]) -> list[dict]:
    candidates = baseline.search_bm25(question, top_k=CANDIDATE_K)
    results = []
    for rank, item in enumerate(candidates, 1):
        rid = str(item["recipe_id"])
        m = v2_metrics(recipe_map[rid], ingredients)
        ret_score = (RRF_K + 1) / (RRF_K + rank)
        score = RETRIEVAL_WEIGHT * ret_score + COVERAGE_WEIGHT * m["coverage"]
        results.append({"recipe_id": rid, "score": score, **m})
    results.sort(key=lambda x: (-x["score"], x["recipe_id"]))
    return results[:TOP_K]


def search_c2_v2(hybrid: HybridRetriever, recipe_map: dict, question: str, ingredients: list[str]) -> list[dict]:
    if not tokenize(question):
        return []
    q_tokens = set(tokenize(question))
    doc_tokens = {
        str(r["source_row_id"]): set(tokenize(doc))
        for r, doc in zip(hybrid.baseline.recipes, hybrid.baseline.documents)
    }
    bm25_res = [
        it for it in hybrid.baseline.search_bm25(question, top_k=CANDIDATE_K)
        if q_tokens & doc_tokens[str(it["recipe_id"])]
    ]
    sem_res = hybrid.semantic.search(question, top_k=CANDIDATE_K)
    fused = reciprocal_rank_fusion([bm25_res, sem_res], k=RRF_K)
    max_rrf = 2.0 / (RRF_K + 1)

    results = []
    for rid, rrf_score in fused.items():
        m = v2_metrics(recipe_map[rid], ingredients)
        norm_rrf = rrf_score / max_rrf
        score = RETRIEVAL_WEIGHT * norm_rrf + COVERAGE_WEIGHT * m["coverage"]
        results.append({"recipe_id": rid, "score": score, **m})
    results.sort(key=lambda x: (-x["score"], -x["coverage"], x["recipe_id"]))
    return results[:TOP_K]


def eval_config(name: str, rows: list[dict], qrels: dict[str, set[str]]) -> dict:
    covs, feas, recalls, hits = [], [], [], []
    for r in rows:
        covs.extend(r["coverages"])
        feas.extend(r["feasibilities"])
        rel = qrels.get(r["query_id"], set())
        if rel:
            found = len(rel & set(r["top5"]))
            recalls.append(found / len(rel))
            hits.append(int(found > 0))
    return {
        "config": name,
        "coverage": mean(covs),
        "name_feasibility_rate": mean(feas),
        "recall_at_5": mean(recalls),
        "hit_at_5": mean(hits),
        "eligible_queries": len(recalls),
        "mean_ms": mean(r["seconds"] for r in rows) * 1000,
    }


def main():
    recipes = json.loads(CORPUS.read_text(encoding="utf-8"))
    queries = json.loads(QUERIES.read_text(encoding="utf-8"))
    recipe_map = {str(r["source_row_id"]): r for r in recipes}
    qrels = load_ai_qrels(LABELS)

    baseline = BaselineRetriever(recipes)
    hybrid = HybridRetriever(recipes)

    runs = {"C1_V1": [], "C1_V2": [], "C2_V1": [], "C2_V2": []}
    for q in queries:
        qid, text, ings = q["query_id"], q["query_text"], q["ingredients"]

        t0 = time.perf_counter()
        c1_v1 = search_c1(baseline, recipe_map, text, ings)
        t_c1_v1 = time.perf_counter() - t0
        runs["C1_V1"].append({
            "query_id": qid,
            "top5": [str(x["recipe_id"]) for x in c1_v1],
            "coverages": [ingredient_metrics(recipe_map[str(x["recipe_id"])], ings)["coverage"] for x in c1_v1],
            "feasibilities": [int(ingredient_metrics(recipe_map[str(x["recipe_id"])], ings)["name_feasible"]) for x in c1_v1],
            "seconds": t_c1_v1,
        })

        t0 = time.perf_counter()
        c1_v2 = search_c1_v2(baseline, recipe_map, text, ings)
        t_c1_v2 = time.perf_counter() - t0
        runs["C1_V2"].append({
            "query_id": qid,
            "top5": [x["recipe_id"] for x in c1_v2],
            "coverages": [x["coverage"] for x in c1_v2],
            "feasibilities": [int(x["name_feasible"]) for x in c1_v2],
            "seconds": t_c1_v2,
        })

        t0 = time.perf_counter()
        c2_v1 = hybrid.search(query=text, ingredients=ings, top_k=TOP_K, candidate_k=CANDIDATE_K)
        t_c2_v1 = time.perf_counter() - t0
        runs["C2_V1"].append({
            "query_id": qid,
            "top5": [str(x["recipe_id"]) for x in c2_v1],
            "coverages": [ingredient_metrics(recipe_map[str(x["recipe_id"])], ings)["coverage"] for x in c2_v1],
            "feasibilities": [int(ingredient_metrics(recipe_map[str(x["recipe_id"])], ings)["name_feasible"]) for x in c2_v1],
            "seconds": t_c2_v1,
        })

        t0 = time.perf_counter()
        c2_v2 = search_c2_v2(hybrid, recipe_map, text, ings)
        t_c2_v2 = time.perf_counter() - t0
        runs["C2_V2"].append({
            "query_id": qid,
            "top5": [x["recipe_id"] for x in c2_v2],
            "coverages": [x["coverage"] for x in c2_v2],
            "feasibilities": [int(x["name_feasible"]) for x in c2_v2],
            "seconds": t_c2_v2,
        })

    summaries = {k: eval_config(k, v, qrels) for k, v in runs.items()}

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "summary.json").write_text(json.dumps(summaries, indent=2, ensure_ascii=False), encoding="utf-8")

    with (OUT_DIR / "summary.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["config", "coverage", "name_feasibility_rate", "recall_at_5", "hit_at_5", "eligible_queries", "mean_ms"])
        for s in summaries.values():
            w.writerow([
                s["config"],
                f"{s['coverage']:.4f}",
                f"{s['name_feasibility_rate']:.4f}",
                f"{s['recall_at_5']:.4f}",
                f"{s['hit_at_5']:.4f}",
                s["eligible_queries"],
                f"{s['mean_ms']:.2f}",
            ])

    print("===== MATCHING V1 vs V2 ON N001-N050 (AI LABELS) =====")
    for s in summaries.values():
        print(
            f"{s['config']:<6} | Cov={s['coverage']*100:5.2f}% | "
            f"Feasible={s['name_feasibility_rate']*100:5.2f}% | "
            f"Recall@5={s['recall_at_5']*100:5.2f}% | "
            f"Hit@5={s['hit_at_5']*100:5.2f}% | "
            f"Latency={s['mean_ms']:5.2f} ms"
        )


if __name__ == "__main__":
    main()
