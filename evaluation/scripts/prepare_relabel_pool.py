"""Dựng lại tập ứng viên (pooling) và xuất phiếu gán nhãn ẩn thứ hạng cho N001–N050.

candidate_pool.json và các file gán nhãn của lần 03/12 không còn. Script này dựng
pool mới từ 4 nguồn, mỗi nguồn lấy Top 10:
  MATCH  - đối sánh nguyên liệu (MatchingRetriever, độc lập với các hệ thống được đánh giá)
  TFIDF  - baseline TF-IDF
  C1     - BM25 + coverage (search_c1)
  C2     - Hybrid RRF + coverage (C3 dùng chung tầng truy hồi nên không lấy riêng)

Sau đó xuất hai phiếu gán nhãn giống nhau về nội dung nhưng khác thứ tự (seed khác),
ẩn nguồn, thứ hạng và điểm, để hai người gán nhãn độc lập.
"""

import csv
import json
import random
import hashlib
from pathlib import Path
from collections import Counter

import evaluate_pilot as pilot
from evaluate_pilot import BaselineRetriever, HybridRetriever, CANDIDATE_K
from matching_retrieval import MatchingRetriever

ROOT = Path(__file__).resolve().parents[2]
CORPUS = ROOT / "data/processed/recipenlg_canonical.json"
QUERIES = ROOT / "evaluation/queries/ai_assisted/new_ingredient_queries/queries_50.json"
OUT = ROOT / "evaluation/queries/ai_assisted/new_ingredient_queries/relabel_v2"

EXPECTED = {
    CORPUS: "196ee9ba05bc07c728d5fc00af25bd8524432adee6c2d1a3d29822ce8cc572d8",
    QUERIES: "42758e8531c24bf070dcaea7db7d7410dd45f5ae8a072dd628f5d9be1caeb549",
}
DEPTH = 10
SHEET_SEEDS = {"A": 101, "B": 202}
FIELDS = [
    "pair_id", "query_id", "pantry", "recipe_id", "recipe_title",
    "ingredients", "directions", "label", "note",
]


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def ids(results):
    return [str(r["recipe_id"]) for r in results]


def main():
    if OUT.exists():
        raise SystemExit(f"STOP: {OUT} already exists")
    for path, digest in EXPECTED.items():
        assert sha256(path) == digest, f"Checksum mismatch: {path}"

    recipes = json.loads(CORPUS.read_text(encoding="utf-8"))
    queries = json.loads(QUERIES.read_text(encoding="utf-8"))
    recipe_map = {str(r["source_row_id"]): r for r in recipes}
    assert len(recipe_map) == 1000 and len(queries) == 50

    baseline = BaselineRetriever(recipes)
    hybrid = HybridRetriever(recipes)
    matching = MatchingRetriever(recipes)

    pool, stats = [], Counter()
    original_top_k = pilot.TOP_K
    try:
        for query in queries:
            qid, question, ingredients = query["query_id"], query["query_text"], query["ingredients"]

            pilot.TOP_K = 5
            c1_top5 = pilot.search_c1(baseline, recipe_map, question, ingredients)
            pilot.TOP_K = DEPTH
            c1 = pilot.search_c1(baseline, recipe_map, question, ingredients)
            pilot.TOP_K = original_top_k
            c2_top5 = hybrid.search(query=question, ingredients=ingredients, top_k=5, candidate_k=CANDIDATE_K)
            c2 = hybrid.search(query=question, ingredients=ingredients, top_k=DEPTH, candidate_k=CANDIDATE_K)
            assert ids(c1_top5) == ids(c1)[:5], qid
            assert ids(c2_top5) == ids(c2)[:5], qid

            sources = {
                "MATCH": ids(matching.search(ingredients, top_k=DEPTH)),
                "TFIDF": ids(baseline.search_tfidf(question, top_k=DEPTH)),
                "C1": ids(c1),
                "C2": ids(c2),
            }
            candidates = {}
            for source, retrieved in sources.items():
                assert len(retrieved) == len(set(retrieved)) <= DEPTH
                for rid in retrieved:
                    assert rid in recipe_map
                    candidates.setdefault(rid, []).append(source)
            for srcs in candidates.values():
                stats["pairs"] += 1
                stats["from_" + "+".join(srcs)] += 1
            pool.append({
                "query_id": qid,
                "query_text": question,
                "ingredients": ingredients,
                "source_top10": sources,
                "candidates": [{"recipe_id": rid, "sources": srcs} for rid, srcs in sorted(candidates.items(), key=lambda x: int(x[0]))],
            })
    finally:
        pilot.TOP_K = original_top_k

    OUT.mkdir(parents=True)
    (OUT / "candidate_pool.json").write_text(json.dumps({
        "status": "POOL_FOR_TWO_ANNOTATOR_RELABELING",
        "pooling_depth": DEPTH,
        "sources": ["MATCH", "TFIDF", "C1", "C2"],
        "input_checksums": {str(p.relative_to(ROOT)): d for p, d in EXPECTED.items()},
        "results": pool,
    }, indent=2, ensure_ascii=False), encoding="utf-8")

    rows = []
    for q in pool:
        for c in q["candidates"]:
            r = recipe_map[c["recipe_id"]]
            rows.append({
                "query_id": q["query_id"],
                "pantry": "; ".join(q["ingredients"]),
                "recipe_id": c["recipe_id"],
                "recipe_title": r["title"],
                "ingredients": "\n".join(i["original_text"] for i in r["normalized_ingredients"] if i.get("original_text")),
                "directions": "\n".join(r.get("directions", [])),
                "label": "",
                "note": "",
            })
    rows.sort(key=lambda x: (x["query_id"], int(x["recipe_id"])))
    for i, row in enumerate(rows, 1):
        row["pair_id"] = f"P{i:04d}"

    checksums = {"candidate_pool.json": sha256(OUT / "candidate_pool.json")}
    for name, seed in SHEET_SEEDS.items():
        # Trộn trong từng truy vấn để ẩn thứ tự truy hồi; giữ các truy vấn liền nhau cho dễ gán.
        sheet = []
        for qid in sorted({r["query_id"] for r in rows}):
            group = [dict(r) for r in rows if r["query_id"] == qid]
            random.Random(f"{seed}-{qid}").shuffle(group)
            sheet.extend(group)
        path = OUT / f"label_sheet_{name}.csv"
        with path.open("w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=FIELDS)
            writer.writeheader()
            writer.writerows(sheet)
        with path.open(encoding="utf-8-sig", newline="") as f:
            back = list(csv.DictReader(f))
        assert {(b["query_id"], b["recipe_id"]) for b in back} == {(r["query_id"], r["recipe_id"]) for r in rows}
        checksums[path.name] = sha256(path)

    per_query = Counter(r["query_id"] for r in rows)
    (OUT / "metadata.json").write_text(json.dumps({
        "status": "PENDING_TWO_ANNOTATOR_LABELING",
        "pooling_depth": DEPTH,
        "sources": ["MATCH", "TFIDF", "C1", "C2"],
        "total_pairs": len(rows),
        "pairs_per_query": {"min": min(per_query.values()), "max": max(per_query.values())},
        "source_overlap": {k: v for k, v in stats.items() if k.startswith("from_")},
        "blind": {"sources_hidden": True, "ranks_hidden": True, "scores_hidden": True, "shuffle_seeds": SHEET_SEEDS},
        "label_values": {"1": "RELEVANT", "0": "NOT_RELEVANT"},
        "input_checksums": {str(p.relative_to(ROOT)): d for p, d in EXPECTED.items()},
        "output_checksums": checksums,
    }, indent=2, ensure_ascii=False), encoding="utf-8")

    print("===== RELABEL POOL =====")
    print("Queries:", len(pool))
    print("Pairs:", len(rows), "| per query min/max:", min(per_query.values()), max(per_query.values()))
    for k, v in sorted(stats.items()):
        if k.startswith("from_"):
            print(f"  {k}: {v}")
    print("Top-5 consistency (C1, C2): PASS")
    print("Sheets:", ", ".join(f"label_sheet_{n}.csv" for n in SHEET_SEEDS))
    print("Output:", OUT.relative_to(ROOT))


if __name__ == "__main__":
    main()
