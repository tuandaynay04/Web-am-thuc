import csv
import json
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parents[2]

SOURCE = (
    ROOT / "reports/2026-12-02/extended_draft"
    / "extended_draft_results.json"
)

OUT = ROOT / "reports/2026-12-03/topk_demo"
OUT.mkdir(parents=True, exist_ok=True)

data = json.loads(SOURCE.read_text(encoding="utf-8"))

configs = ["C1", "C2", "C3"]

results = {
    config: {
        row["query_id"]: row
        for row in data["per_query_results"][config]
    }
    for config in configs
}

query_ids = sorted(results["C1"])

assert len(query_ids) == 50

for config in configs:
    assert len(data["per_query_results"][config]) == 50
    assert set(results[config]) == set(query_ids)

cases = data["comparison"]["C1_vs_C2"]["cases"]

case_map = {
    case["query_id"]: case
    for case in cases
}

assert len(case_map) == 50
assert set(case_map) == set(query_ids)

comparison_rows = []
topk_rows = []
demo_cases = []

for query_id in query_ids:
    c1 = results["C1"][query_id]
    c2 = results["C2"][query_id]
    c3 = results["C3"][query_id]

    case = case_map[query_id]

    before = c1["draft_recall_at_5"]
    after = c2["draft_recall_at_5"]

    if before is None or after is None:
        status = "EXCLUDED"
    elif after > before:
        status = "WIN"
    elif after < before:
        status = "LOSS"
    else:
        status = "TIE"

    comparison_rows.append({
        "query_id": query_id,
        "query_origin": c1["query_origin"],
        "query_text": c1["query_text"],
        "ingredients": json.dumps(
            c1["ingredients"], ensure_ascii=False
        ),
        "positive_count": c1["positive_count"],
        "c1_recall_at_5": before,
        "c2_recall_at_5": after,
        "c3_recall_at_5": c3["draft_recall_at_5"],
        "delta_c2_minus_c1": (
            after - before
            if before is not None and after is not None
            else None
        ),
        "comparison_status": status,
        "original_comparison_status": case["status"],
        "c1_top5": json.dumps(c1["retrieved_recipe_ids"]),
        "c2_top5": json.dumps(c2["retrieved_recipe_ids"]),
        "c3_top5": json.dumps(c3["retrieved_recipe_ids"]),
        "c2_c3_same_top5": (
            c2["retrieved_recipe_ids"]
            == c3["retrieved_recipe_ids"]
        ),
        "evaluation_status": "EXPLORATORY_DRAFT"
    })

    for config in configs:
        row = results[config][query_id]

        ids = row["retrieved_recipe_ids"]
        top5 = row["top_5"]
        coverage = row["coverage_values"]
        feasibility = row["feasibility_values"]

        assert len(ids) == len(top5)
        assert len(ids) == len(coverage)
        assert len(ids) == len(feasibility)

        for i, recipe_id in enumerate(ids):
            item = top5[i]

            if isinstance(item, dict) and "recipe_id" in item:
                assert str(item["recipe_id"]) == str(recipe_id)

            topk_rows.append({
                "query_id": query_id,
                "configuration": config,
                "rank": i + 1,
                "recipe_id": recipe_id,
                "recipe_title": (
                    item.get("title", item.get("recipe_title", ""))
                    if isinstance(item, dict)
                    else ""
                ),
                "coverage": coverage[i],
                "name_feasible": feasibility[i],
                "is_draft_positive": (
                    str(recipe_id) in {
                        str(x) for x in
                        row["proposed_relevant_recipe_ids"]
                    }
                ),
                "retrieval_detail": json.dumps(
                    item, ensure_ascii=False
                ),
                "evaluation_status": "EXPLORATORY_DRAFT"
            })

    if status in {"WIN", "LOSS"}:
        demo_cases.append({
            "query_id": query_id,
            "comparison_status": status,
            "query_text": c1["query_text"],
            "ingredients": c1["ingredients"],
            "C1": c1,
            "C2": c2,
            "C3": c3
        })

def write_csv(path, rows):
    if not rows:
        raise ValueError(f"No rows: {path}")

    with path.open(
        "w", encoding="utf-8-sig", newline=""
    ) as f:
        writer = csv.DictWriter(
            f, fieldnames=list(rows[0])
        )
        writer.writeheader()
        writer.writerows(rows)

wins = [
    r for r in comparison_rows
    if r["comparison_status"] == "WIN"
]

losses = [
    r for r in comparison_rows
    if r["comparison_status"] == "LOSS"
]

counts = Counter(
    r["comparison_status"] for r in comparison_rows
)

same_top5 = sum(
    r["c2_c3_same_top5"] for r in comparison_rows
)

assert len(comparison_rows) == 50
assert len(topk_rows) == 750
assert counts["WIN"] == 3
assert counts["LOSS"] == 7
assert counts["TIE"] == 26
assert counts["EXCLUDED"] == 14
assert same_top5 == 50

write_csv(
    OUT / "all_query_comparison.csv",
    comparison_rows
)

write_csv(
    OUT / "all_top5_results.csv",
    topk_rows
)

write_csv(
    OUT / "winning_cases.csv",
    wins
)

write_csv(
    OUT / "losing_cases.csv",
    losses
)

(OUT / "demo_cases.json").write_text(
    json.dumps(
        demo_cases,
        ensure_ascii=False,
        indent=2
    ),
    encoding="utf-8"
)

print("===== TOP-K DEMO EXPORT =====")
print("Queries:", len(query_ids))
print("Configurations:", len(configs))
print("Top-K rows:", len(topk_rows))
print("C2 wins:", counts["WIN"])
print("C2 losses:", counts["LOSS"])
print("Ties:", counts["TIE"])
print("Excluded:", counts["EXCLUDED"])
print("C2/C3 same ordered Top 5:", same_top5)

print("\n===== LOSING CASES =====")

for row in losses:
    print(
        row["query_id"],
        f'C1={row["c1_recall_at_5"]:.4f}',
        f'C2={row["c2_recall_at_5"]:.4f}'
    )

print("\nEvaluation: EXPLORATORY_DRAFT")
print("Official evaluation: NO")
print("Retrieval rerun: NO")
print("Original results modified: NO")
print("VALIDATION: PASS")
