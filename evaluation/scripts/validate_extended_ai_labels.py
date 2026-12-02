import csv
import json
import hashlib

from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parents[2]

BASE = ROOT / "evaluation/queries/ai_assisted"

ORIGINAL = BASE / "extended_label_review.csv"

DRAFT = BASE / "extended_label_review_ai_draft.csv"

QUERIES = BASE / "extended_ingredient_queries_50.json"

OUTPUT = (
    ROOT / "reports/2026-12-02"
    / "extended_ai_label_validation.json"
)

EXPECTED_SHA256 = (
    "21c32a1af45775e8bba474e4cc7272de43"
    "b15b2f2d72ac0d576aa8cc9b9f387c"
)

VALID_RELEVANCE = {
    "RELEVANT",
    "NOT_RELEVANT",
    "UNCERTAIN"
}

VALID_FEASIBILITY = {
    "NAME_FEASIBLE",
    "NAME_NOT_FEASIBLE",
    "UNVERIFIED"
}

IMMUTABLE_FIELDS = [
    "query_id",
    "query_origin",
    "query_text",
    "pantry",
    "recipe_id",
    "recipe_title",
    "candidate_source",
    "original_ingredients",
    "evidence"
]


def read_csv(path):
    with path.open(
        encoding="utf-8-sig",
        newline=""
    ) as f:
        return list(csv.DictReader(f))


def checksum(path):
    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest()


def pair_key(row):
    return (
        row["query_id"],
        row["recipe_id"]
    )


def main():

    original = read_csv(ORIGINAL)
    draft = read_csv(DRAFT)

    queries = json.loads(
        QUERIES.read_text(encoding="utf-8")
    )

    errors = []

    if checksum(DRAFT) != EXPECTED_SHA256:
        errors.append("Draft checksum mismatch")

    if len(original) != 424:
        errors.append("Original row count mismatch")

    if len(draft) != 424:
        errors.append("Draft row count mismatch")

    original_map = {
        pair_key(r): r for r in original
    }

    draft_map = {
        pair_key(r): r for r in draft
    }

    if len(original_map) != len(original):
        errors.append("Duplicate original pairs")

    if len(draft_map) != len(draft):
        errors.append("Duplicate draft pairs")

    if set(original_map) != set(draft_map):
        errors.append("Query-recipe pairs changed")

    query_ids = {
        q["query_id"] for q in queries
    }

    draft_query_ids = {
        r["query_id"] for r in draft
    }

    if len(queries) != 50 or len(query_ids) != 50:
        errors.append("Invalid query count")

    if draft_query_ids != query_ids:
        errors.append("Query coverage mismatch")

    for key, row in draft_map.items():

        source = original_map.get(key)

        if source is None:
            continue

        for field in IMMUTABLE_FIELDS:

            if row.get(field) != source.get(field):

                errors.append(
                    f"{key}: changed field {field}"
                )

        if row.get("relevance_label") not in VALID_RELEVANCE:
            errors.append(
                f"{key}: invalid relevance label"
            )

        if row.get("name_feasibility_label") not in VALID_FEASIBILITY:
            errors.append(
                f"{key}: invalid feasibility label"
            )

        if row.get("review_status") != "AI_DRAFT_PENDING_HUMAN":
            errors.append(
                f"{key}: invalid review status"
            )

        if not (row.get("review_notes") or "").strip():
            errors.append(
                f"{key}: missing review notes"
            )

    relevance = Counter(
        r["relevance_label"] for r in draft
    )

    feasibility = Counter(
        r["name_feasibility_label"] for r in draft
    )

    review_status = Counter(
        r["review_status"] for r in draft
    )

    positive_queries = {
        r["query_id"]
        for r in draft
        if r["relevance_label"] == "RELEVANT"
    }

    report = {
        "query_count": len(query_ids),
        "original_rows": len(original),
        "draft_rows": len(draft),
        "unique_pairs": len(draft_map),
        "queries_with_evidence": len(draft_query_ids),
        "relevance_distribution": dict(relevance),
        "feasibility_distribution": dict(feasibility),
        "review_status_distribution": dict(review_status),
        "queries_with_proposed_relevance": len(positive_queries),
        "queries_without_proposed_relevance": sorted(
            query_ids - positive_queries
        ),
        "original_sha256": checksum(ORIGINAL),
        "draft_sha256": checksum(DRAFT),
        "queries_sha256": checksum(QUERIES),
        "independent_annotations": 0,
        "confirmed_labels": 0,
        "official_evaluation": False,
        "candidate_pool_exhaustive": False,
        "validation_errors": errors,
        "validation_status": (
            "PASS" if not errors else "FAIL"
        )
    }

    OUTPUT.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    OUTPUT.write_text(
        json.dumps(
            report,
            ensure_ascii=False,
            indent=2
        ) + "\n",
        encoding="utf-8"
    )

    print("=" * 60)
    print("EXTENDED AI LABEL VALIDATION")
    print("=" * 60)

    for key, value in report.items():
        print(f"{key}: {value}")

    print("Output:", OUTPUT)
    print("Original data modified: NO")
    print("Official evaluation: NOT AUTHORIZED")

    if errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
