import csv
import json
import hashlib
from pathlib import Path
from collections import Counter
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[2]

BASE = (
    ROOT / "evaluation/queries/ai_assisted/"
    "new_ingredient_queries"
)

LABELS = BASE / "label_review_final_draft.csv"
QUERIES = BASE / "queries_50.json"
GUIDELINES = BASE / "ANNOTATION_GUIDELINES_V2.md"
POOL = BASE / "candidate_pool_expanded.json"

CORPUS = (
    ROOT / "data/processed/recipenlg_canonical.json"
)

OUT = BASE / "draft_qrels"

def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

expected = {
    LABELS: "f52e7d166b93261864b9313d5f3e11a9d2bbe64b51535c275490f5b9dac07749",
    QUERIES: "42758e8531c24bf070dcaea7db7d7410dd45f5ae8a072dd628f5d9be1caeb549",
    GUIDELINES: "66beeaf922d1d6c887058c2481380239884a1ee2b58d1718dc74520903ff578f",
    POOL: "2eddec0bccc5bffc82ae1e9f5ed0dd5a8d829cdf61307bf0a26824f8ca9266f4",
    CORPUS: "196ee9ba05bc07c728d5fc00af25bd8524432adee6c2d1a3d29822ce8cc572d8"
}

for path, digest in expected.items():
    assert sha256(path) == digest, path.name
    print("INPUT CHECKSUM:", path.name, "PASS")

queries = json.loads(
    QUERIES.read_text(encoding="utf-8")
)

recipes = json.loads(
    CORPUS.read_text(encoding="utf-8")
)

pool = json.loads(
    POOL.read_text(encoding="utf-8")
)

with LABELS.open(
    encoding="utf-8-sig",
    newline=""
) as f:
    rows = list(csv.DictReader(f))

assert len(queries) == 50
assert len(recipes) == 1000
assert len(rows) == 1806

query_map = {
    q["query_id"]: q for q in queries
}

recipe_ids = {
    str(r["source_row_id"]) for r in recipes
}

assert len(query_map) == 50
assert len(recipe_ids) == 1000

assert all(
    q["query_type"] == "ingredient_search"
    for q in queries
)

pool_pairs = {
    (q["query_id"], str(r["recipe_id"]))
    for q in pool["results"]
    for r in q["candidates"]
}

label_pairs = {
    (r["query_id"], r["recipe_id"])
    for r in rows
}

assert len(label_pairs) == 1806
assert label_pairs == pool_pairs

qrels = {
    qid: {} for qid in sorted(query_map)
}

judgments = {
    qid: {
        "relevant_recipe_ids": [],
        "not_relevant_recipe_ids": [],
        "uncertain_recipe_ids": []
    }
    for qid in sorted(query_map)
}

counts = Counter()

for row in rows:
    qid = row["query_id"]
    rid = row["recipe_id"]
    label = row["relevance_label"]

    assert qid in query_map
    assert rid in recipe_ids

    assert row["query_text"] == query_map[qid]["query_text"]

    assert row["independent_annotation"].lower() == "false"

    assert row["review_status"] == "AI_DRAFT_PENDING_HUMAN"

    assert label in {
        "RELEVANT",
        "NOT_RELEVANT",
        "UNCERTAIN"
    }

    counts[label] += 1

    if label == "RELEVANT":
        qrels[qid][rid] = 1
        judgments[qid]["relevant_recipe_ids"].append(rid)

    elif label == "NOT_RELEVANT":
        qrels[qid][rid] = 0
        judgments[qid]["not_relevant_recipe_ids"].append(rid)

    else:
        judgments[qid]["uncertain_recipe_ids"].append(rid)

assert counts["RELEVANT"] == 86
assert counts["UNCERTAIN"] == 1720
assert counts["NOT_RELEVANT"] == 0

eligible = sorted(
    qid for qid, values in qrels.items()
    if any(v == 1 for v in values.values())
)

excluded = sorted(
    set(query_map) - set(eligible)
)

assert len(eligible) > 0

for qid in judgments:
    for field in judgments[qid]:
        judgments[qid][field].sort()

    judgments[qid]["recall_eligible"] = qid in eligible

metadata = {
    "created_at": datetime.now(timezone.utc).isoformat(),
    "status": "FROZEN_EXPLORATORY_DRAFT",
    "annotation_method": "AI_ASSISTED",
    "official_evaluation": False,
    "independent_test_set": False,
    "candidate_pool_exhaustive": False,
    "supervisor_approval": "PENDING",
    "dataset_license_verification": "PENDING",
    "corpus_size": len(recipes),
    "query_count": len(queries),
    "candidate_pairs": len(rows),
    "relevant_pairs": counts["RELEVANT"],
    "not_relevant_pairs": counts["NOT_RELEVANT"],
    "uncertain_pairs": counts["UNCERTAIN"],
    "human_confirmed_labels": 0,
    "independent_annotations": 0,
    "recall_eligible_count": len(eligible),
    "recall_excluded_count": len(excluded),
    "recall_eligible_queries": eligible,
    "recall_excluded_queries": excluded,
    "input_checksums": {
        str(p.relative_to(ROOT)): sha256(p)
        for p in expected
    },
    "metric_policy": {
        "top_k": 5,
        "retrieval_queries": 50,
        "recall_hit_denominator": len(eligible),
        "coverage_feasibility_queries": 50,
        "uncertain_is_negative": False,
        "no_positive_query_recall": None,
        "report_unjudged_rate": True,
        "report_excluded_queries": True,
        "no_tuning_after_freeze": True
    }
}

if OUT.exists():
    raise SystemExit("STOP: Draft qrels directory already exists")

OUT.mkdir(parents=True)

def write_json(path, value):
    path.write_text(
        json.dumps(
            value,
            ensure_ascii=False,
            indent=2
        ) + "\n",
        encoding="utf-8"
    )

write_json(OUT / "qrels.json", qrels)
write_json(OUT / "query_judgments.json", judgments)
write_json(OUT / "metadata.json", metadata)

files = [
    OUT / "qrels.json",
    OUT / "query_judgments.json",
    OUT / "metadata.json"
]

with (OUT / "checksums.sha256").open(
    "w", encoding="utf-8"
) as f:
    for path in files:
        f.write(f"{sha256(path)}  {path.name}\n")

print("\n===== FROZEN DRAFT QRELS =====")
print("Corpus:", len(recipes))
print("Queries:", len(queries))
print("Candidate pairs:", len(rows))
print("Relevant pairs:", counts["RELEVANT"])
print("Uncertain pairs:", counts["UNCERTAIN"])
print("Not relevant pairs:", counts["NOT_RELEVANT"])
print("Recall eligible queries:", len(eligible))
print("Recall excluded queries:", len(excluded))
print("Excluded query IDs:", ", ".join(excluded))
print("Human-confirmed labels: 0")
print("Independent annotations: 0")
print("Official evaluation: FALSE")
print("Status: FROZEN_EXPLORATORY_DRAFT")
print("Output:", OUT.relative_to(ROOT))
print("QRELS FREEZE: PASS")
