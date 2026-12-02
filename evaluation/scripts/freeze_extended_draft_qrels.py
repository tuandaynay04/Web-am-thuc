import csv
import json
import hashlib

from pathlib import Path
from collections import Counter, defaultdict

ROOT = Path(__file__).resolve().parents[2]

BASE = ROOT / "evaluation/queries/ai_assisted"

QUERIES = BASE / "extended_ingredient_queries_50.json"

LABELS = BASE / "extended_label_review_merged.csv"

CORPUS = ROOT / "data/processed/recipenlg_canonical.json"

OUTPUT = BASE / "draft_qrels"

EXPECTED_HASHES = {
    QUERIES: "5a437947b534c159c7cee83ad70e389e93a3dabc1a70cc16e30925a765991def",
    LABELS: "1c1eeda4d53f4f78bf3af0d1579140c810ed240e9787262cebd8d641b12a31fa",
    CORPUS: "196ee9ba05bc07c728d5fc00af25bd8524432adee6c2d1a3d29822ce8cc572d8"
}


def checksum(path):
    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest()


def write_json(path, data):
    path.write_text(
        json.dumps(
            data,
            ensure_ascii=False,
            indent=2
        ) + "\n",
        encoding="utf-8"
    )


def main():

    if OUTPUT.exists():
        raise FileExistsError(OUTPUT)

    for path, expected in EXPECTED_HASHES.items():

        if checksum(path) != expected:
            raise ValueError(
                f"Checksum mismatch: {path}"
            )

    queries = json.loads(
        QUERIES.read_text(encoding="utf-8")
    )

    recipes = json.loads(
        CORPUS.read_text(encoding="utf-8")
    )

    with LABELS.open(
        encoding="utf-8-sig",
        newline=""
    ) as f:
        rows = list(csv.DictReader(f))

    assert len(queries) == 50
    assert len(recipes) == 1000
    assert len(rows) == 424

    query_ids = {
        q["query_id"] for q in queries
    }

    recipe_ids = {
        str(r["source_row_id"])
        for r in recipes
    }

    assert len(query_ids) == 50
    assert len(recipe_ids) == 1000

    judgments = defaultdict(
        lambda: {
            "proposed_relevant_recipe_ids": [],
            "proposed_non_relevant_recipe_ids": [],
            "uncertain_recipe_ids": []
        }
    )

    seen = set()

    label_mapping = {
        "RELEVANT":
            "proposed_relevant_recipe_ids",
        "NOT_RELEVANT":
            "proposed_non_relevant_recipe_ids",
        "UNCERTAIN":
            "uncertain_recipe_ids"
    }

    for row in rows:

        query_id = row["query_id"]
        recipe_id = str(row["recipe_id"])

        assert query_id in query_ids
        assert recipe_id in recipe_ids

        key = (query_id, recipe_id)

        assert key not in seen

        seen.add(key)

        assert (
            row["review_status"]
            == "AI_DRAFT_PENDING_HUMAN"
        )

        label = row["relevance_label"]

        assert label in label_mapping

        judgments[query_id][
            label_mapping[label]
        ].append(recipe_id)

    assert len(seen) == 424

    qrels = {}
    query_records = []

    for query in queries:

        query_id = query["query_id"]

        judgment = judgments[query_id]

        for key in judgment:
            judgment[key] = sorted(
                judgment[key]
            )

        positives = judgment[
            "proposed_relevant_recipe_ids"
        ]

        qrels[query_id] = {
            recipe_id: 1
            for recipe_id in positives
        }

        query_records.append({
            "query_id": query_id,
            "query_type": "ingredient_search",
            "query_text": query["query_text"],
            "ingredients": query["ingredients"],
            "query_origin": query["query_origin"],
            **judgment,
            "eligible_for_draft_recall": bool(
                positives
            ),
            "review_status":
                "AI_DRAFT_PENDING_HUMAN",
            "independent_annotation": False,
            "unsupported": None
        })

    distribution = Counter(
        r["relevance_label"]
        for r in rows
    )

    assert distribution == {
        "RELEVANT": 116,
        "NOT_RELEVANT": 16,
        "UNCERTAIN": 292
    }

    eligible = [
        r for r in query_records
        if r["eligible_for_draft_recall"]
    ]

    excluded = [
        r["query_id"]
        for r in query_records
        if not r["eligible_for_draft_recall"]
    ]

    assert len(eligible) == 36
    assert len(excluded) == 14

    origin_counts = Counter(
        r["query_origin"]
        for r in query_records
    )

    eligible_origin_counts = Counter(
        r["query_origin"]
        for r in eligible
    )

    metadata = {
        "version": "0.1",
        "freeze_date": "2026-12-02",
        "freeze_status":
            "FROZEN_EXPLORATORY_DRAFT",
        "corpus_size": 1000,
        "query_count": 50,
        "query_type": "ingredient_search",
        "candidate_pairs": 424,
        "label_distribution": dict(distribution),
        "query_origin_distribution":
            dict(origin_counts),
        "eligible_origin_distribution":
            dict(eligible_origin_counts),
        "queries_eligible_for_draft_recall": 36,
        "queries_without_positive_labels": 14,
        "excluded_from_draft_recall": excluded,
        "annotation_method":
            "AI-assisted draft, two review rounds",
        "independent_annotations": 0,
        "confirmed_labels": 0,
        "candidate_pool_exhaustive": False,
        "independent_test_set": False,
        "official_evaluation": False,
        "license_verification": "PENDING",
        "supervisor_approval": "PENDING",
        "corpus_sha256": checksum(CORPUS),
        "queries_sha256": checksum(QUERIES),
        "source_labels_sha256": checksum(LABELS),
        "metric_policy": {
            "retrieval_query_count": 50,
            "draft_recall_query_count": 36,
            "draft_hit_query_count": 36,
            "uncertain_as_negative": False,
            "missing_positive_as_zero": False,
            "report_origin_groups_separately": True,
            "allow_test_set_tuning": False
        }
    }

    OUTPUT.mkdir(
        parents=True,
        exist_ok=False
    )

    write_json(
        OUTPUT / "qrels.json",
        qrels
    )

    write_json(
        OUTPUT / "query_judgments.json",
        query_records
    )

    write_json(
        OUTPUT / "metadata.json",
        metadata
    )

    files = [
        OUTPUT / "qrels.json",
        OUTPUT / "query_judgments.json",
        OUTPUT / "metadata.json"
    ]

    checksum_text = "".join(
        f"{checksum(path)}  {path.name}\n"
        for path in files
    )

    (OUTPUT / "checksums.sha256").write_text(
        checksum_text,
        encoding="utf-8"
    )

    print("=" * 60)
    print("EXTENDED DRAFT QRELS FREEZE")
    print("=" * 60)

    print("Corpus size:", len(recipes))
    print("Total queries:", len(queries))
    print("Candidate pairs:", len(rows))
    print("Proposed positive labels:", 116)
    print("Proposed negative labels:", 16)
    print("Uncertain labels:", 292)
    print("Eligible draft Recall queries:", 36)
    print("Excluded from draft Recall:", 14)
    print("Query origins:", dict(origin_counts))
    print(
        "Eligible query origins:",
        dict(eligible_origin_counts)
    )

    print("Independent annotations: 0")
    print("Confirmed labels: 0")
    print("Corpus modified: NO")
    print("Queries modified: NO")
    print("Retrieval modified: NO")
    print("Official evaluation: NOT AUTHORIZED")
    print("Output:", OUTPUT)
    print("Freeze status: FROZEN_EXPLORATORY_DRAFT")


if __name__ == "__main__":
    main()
