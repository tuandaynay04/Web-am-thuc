import json
import hashlib
import time
import unicodedata
from pathlib import Path
from collections import Counter

import evaluate_pilot as pilot
from baseline_retrieval import BaselineRetriever
from hybrid_retrieval import HybridRetriever

ROOT = Path(__file__).resolve().parents[2]

BASE = (
    ROOT / "evaluation/queries/ai_assisted/"
    "new_ingredient_queries"
)

CORPUS = ROOT / "data/processed/recipenlg_canonical.json"
QUERIES = BASE / "queries_50.json"
POOL = BASE / "candidate_pool.json"
OUT = BASE / "candidate_pool_expanded.json"

EXPECTED = {
    CORPUS: "196ee9ba05bc07c728d5fc00af25bd8524432adee6c2d1a3d29822ce8cc572d8",
    QUERIES: "42758e8531c24bf070dcaea7db7d7410dd45f5ae8a072dd628f5d9be1caeb549",
    POOL: "f13935cebe2bb3eeaa25286090852c39ed252aeb9e031e807ca72f848f6dcbcd"
}

def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def normalize(value):
    return " ".join(
        unicodedata.normalize("NFKC", value)
        .casefold().split()
    )

def ids(results):
    return [
        str(row["recipe_id"])
        for row in results
    ]

for path, expected in EXPECTED.items():
    assert sha256(path) == expected, (
        f"Checksum mismatch: {path}"
    )

if OUT.exists():
    raise SystemExit("STOP: Expanded pool already exists")

recipes = json.loads(CORPUS.read_text(encoding="utf-8"))
queries = json.loads(QUERIES.read_text(encoding="utf-8"))
pool = json.loads(POOL.read_text(encoding="utf-8"))

assert len(recipes) == 1000
assert len(queries) == 50
assert len(pool["results"]) == 50

recipe_map = {
    str(recipe["source_row_id"]): recipe
    for recipe in recipes
}

assert len(recipe_map) == 1000

pool_map = {
    row["query_id"]: row
    for row in pool["results"]
}

assert set(pool_map) == {
    row["query_id"] for row in queries
}

print("===== INPUT VERIFICATION: PASS =====", flush=True)

start = time.perf_counter()

print("Initializing BM25...", flush=True)
baseline = BaselineRetriever(recipes)

print("Initializing Hybrid Retriever...", flush=True)
hybrid = HybridRetriever(recipes)

init_seconds = time.perf_counter() - start

print(
    "Initialization seconds:",
    round(init_seconds, 4),
    flush=True
)

original_top_k = pilot.TOP_K
assert original_top_k == 5

results = []
stats = Counter()

def build_candidate(rid, pantry):
    recipe = recipe_map[rid]

    required = {
        normalize(item["canonical_name"])
        for item in recipe["normalized_ingredients"]
        if item.get("canonical_name")
        and not item.get("optional", False)
    }

    matched = pantry & required
    missing = required - pantry

    return {
        "recipe_id": rid,
        "recipe_title": recipe["title"],
        "matched_ingredients": sorted(matched),
        "missing_ingredients": sorted(missing),
        "matched_count": len(matched),
        "required_count": len(required),
        "coverage": (
            len(matched) / len(required)
            if required else 0.0
        ),
        "pantry_match": (
            len(matched) / len(pantry)
            if pantry else 0.0
        ),
        "name_feasible": bool(required) and not missing,
        "lexical_evidence": [],
        "candidate_sources": [],
        "relevance_label": "UNJUDGED",
        "review_status": "PENDING_REVIEW"
    }

try:
    for index, query in enumerate(queries, 1):

        qid = query["query_id"]
        question = query["query_text"]
        ingredients = query["ingredients"]

        pantry = {
            normalize(x) for x in ingredients
        }

        pilot.TOP_K = 5

        c1_top5 = pilot.search_c1(
            baseline,
            recipe_map,
            question,
            ingredients
        )

        pilot.TOP_K = 10

        c1_top10 = pilot.search_c1(
            baseline,
            recipe_map,
            question,
            ingredients
        )

        pilot.TOP_K = original_top_k

        c2_top5 = hybrid.search(
            query=question,
            ingredients=ingredients,
            top_k=5,
            candidate_k=50
        )

        c2_top10 = hybrid.search(
            query=question,
            ingredients=ingredients,
            top_k=10,
            candidate_k=50
        )

        assert ids(c1_top5) == ids(c1_top10)[:5], (
            f"C1 Top-K consistency failed: {qid}"
        )

        assert ids(c2_top5) == ids(c2_top10)[:5], (
            f"C2 Top-K consistency failed: {qid}"
        )

        stats["top5_consistency_checks"] += 2

        old_candidates = pool_map[qid]["candidates"]

        selected = {
            str(row["recipe_id"]): row
            for row in old_candidates
        }

        assert len(selected) == len(old_candidates)

        old_count = len(selected)

        for source, retrieved in [
            ("C1_TOP10", c1_top10),
            ("C2_TOP10", c2_top10)
        ]:
            retrieved_ids = ids(retrieved)

            assert len(retrieved_ids) <= 10
            assert len(set(retrieved_ids)) == len(retrieved_ids)

            for rid in retrieved_ids:

                assert rid in recipe_map

                if rid not in selected:
                    selected[rid] = build_candidate(
                        rid, pantry
                    )

                    stats["new_unique_pairs"] += 1

                sources = selected[rid]["candidate_sources"]

                if source not in sources:
                    sources.append(source)

        assert set(ids(c1_top5)).issubset(selected)
        assert set(ids(c2_top5)).issubset(selected)

        candidates = sorted(
            selected.values(),
            key=lambda x: x["recipe_id"]
        )

        stats["original_pairs"] += old_count
        stats["expanded_pairs"] += len(candidates)
        stats["c1_returned"] += len(c1_top10)
        stats["c2_returned"] += len(c2_top10)

        results.append({
            "query_id": qid,
            "query_text": question,
            "ingredients": ingredients,
            "original_candidate_count": old_count,
            "expanded_candidate_count": len(candidates),
            "added_candidate_count": len(candidates) - old_count,
            "c1_top5_ids": ids(c1_top5),
            "c1_top10_ids": ids(c1_top10),
            "c2_top5_ids": ids(c2_top5),
            "c2_top10_ids": ids(c2_top10),
            "candidates": candidates
        })

        print(
            f"[{index}/50] {qid}",
            "| Original:", old_count,
            "| Expanded:", len(candidates),
            "| Added:", len(candidates) - old_count,
            "| Top5 consistency: PASS",
            flush=True
        )

finally:
    pilot.TOP_K = original_top_k

assert pilot.TOP_K == 5
assert stats["original_pairs"] == 1313
assert stats["top5_consistency_checks"] == 100

assert stats["expanded_pairs"] == (
    stats["original_pairs"]
    + stats["new_unique_pairs"]
)

for path, expected in EXPECTED.items():
    assert sha256(path) == expected

output = {
    "corpus_sha256": sha256(CORPUS),
    "queries_sha256": sha256(QUERIES),
    "original_pool_sha256": sha256(POOL),
    "pooling_depth": 10,
    "evaluation_depth": 5,
    "candidate_k": 50,
    "total_queries": 50,
    "initialization_seconds": init_seconds,
    "candidate_pool_exhaustive": False,
    "confirmed_relevance_labels": 0,
    "official_evaluation": False,
    "supervisor_approval": "PENDING",
    "statistics": dict(stats),
    "results": results
}

OUT.write_text(
    json.dumps(output, indent=2, ensure_ascii=False),
    encoding="utf-8"
)

print("\n===== POOLING SUMMARY =====")

for key, value in stats.items():
    print(key + ":", value)

print("Queries:", len(results))
print("Confirmed relevance labels: 0")
print("C1 TOP_K restored:", pilot.TOP_K)
print("Original inputs unchanged: PASS")
print("Output:", OUT.relative_to(ROOT))
print("SHA256:", sha256(OUT))
print("POOLING: PASS")
