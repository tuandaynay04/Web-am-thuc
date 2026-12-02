import csv
import json
import hashlib

from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parents[2]

BASE = ROOT / "evaluation/queries/ai_assisted"

ROUND1 = BASE / "extended_label_review_ai_draft.csv"

ROUND2 = BASE / "extended_uncertain_review_round2.csv"

OUTPUT = BASE / "extended_label_review_merged.csv"

REPORT = (
    ROOT / "reports/2026-12-02"
    / "extended_label_merge_report.json"
)

EXPECTED_HASHES = {
    ROUND1: "21c32a1af45775e8bba474e4cc7272de43b15b2f2d72ac0d576aa8cc9b9f387c",
    ROUND2: "729829c6e9a979175cd53cf94ea716c8d8b6e7c2ed6fc15743e6fff62e08c0f9"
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


def checksum(path):
    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest()


def read_csv(path):
    with path.open(
        encoding="utf-8-sig",
        newline=""
    ) as f:
        reader = csv.DictReader(f)
        return list(reader), list(reader.fieldnames)


def pair_key(row):
    return (
        row["query_id"],
        row["recipe_id"]
    )


def main():

    if OUTPUT.exists():
        raise FileExistsError(OUTPUT)

    for path, expected in EXPECTED_HASHES.items():

        if checksum(path) != expected:
            raise ValueError(
                f"Checksum mismatch: {path.name}"
            )

    first, fields1 = read_csv(ROUND1)
    second, fields2 = read_csv(ROUND2)

    assert len(first) == 424
    assert len(second) == 341

    first_map = {
        pair_key(r): r for r in first
    }

    second_map = {
        pair_key(r): r for r in second
    }

    assert len(first_map) == 424
    assert len(second_map) == 341

    uncertain_keys = {
        pair_key(r)
        for r in first
        if r["relevance_label"] == "UNCERTAIN"
    }

    assert set(second_map) == uncertain_keys

    for key, row in second_map.items():

        original = first_map[key]

        for field in IMMUTABLE_FIELDS:

            if row.get(field) != original.get(field):
                raise ValueError(
                    f"{key}: changed field {field}"
                )

    merged = []
    transitions = Counter()

    for row in first:

        key = pair_key(row)
        result = row.copy()

        if key in second_map:

            result.update(second_map[key])

            result["label_round"] = "ROUND_2"

        else:

            result["label_round"] = "ROUND_1"

        assert (
            result["relevance_label"]
            in VALID_RELEVANCE
        )

        assert (
            result["name_feasibility_label"]
            in VALID_FEASIBILITY
        )

        transitions[
            row["relevance_label"]
            + " -> "
            + result["relevance_label"]
        ] += 1

        result["review_status"] = (
            "AI_DRAFT_PENDING_HUMAN"
        )

        result["independent_annotation"] = "False"

        merged.append(result)

    assert len(merged) == 424

    assert len({
        pair_key(r) for r in merged
    }) == 424

    query_ids = {
        r["query_id"] for r in merged
    }

    assert len(query_ids) == 50

    fields = list(dict.fromkeys(
        fields1 + fields2 + [
            "label_round",
            "independent_annotation"
        ]
    ))

    relevance = Counter(
        r["relevance_label"] for r in merged
    )

    feasibility = Counter(
        r["name_feasibility_label"]
        for r in merged
    )

    positive_queries = {
        r["query_id"]
        for r in merged
        if r["relevance_label"] == "RELEVANT"
    }

    with OUTPUT.open(
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as f:

        writer = csv.DictWriter(
            f,
            fieldnames=fields
        )

        writer.writeheader()
        writer.writerows(merged)

    report = {
        "query_count": len(query_ids),
        "total_pairs": len(merged),
        "preserved_round1_pairs": 83,
        "updated_round2_pairs": 341,
        "relevance_distribution": dict(relevance),
        "feasibility_distribution": dict(feasibility),
        "label_transitions": dict(transitions),
        "queries_with_proposed_relevance": len(
            positive_queries
        ),
        "queries_without_proposed_relevance": sorted(
            query_ids - positive_queries
        ),
        "round1_sha256": checksum(ROUND1),
        "round2_sha256": checksum(ROUND2),
        "merged_sha256": checksum(OUTPUT),
        "confirmed_labels": 0,
        "independent_annotations": 0,
        "candidate_pool_exhaustive": False,
        "official_evaluation": False,
        "merge_status": "PASS"
    }

    REPORT.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    REPORT.write_text(
        json.dumps(
            report,
            ensure_ascii=False,
            indent=2
        ) + "\n",
        encoding="utf-8"
    )

    print("=" * 60)
    print("EXTENDED AI LABEL MERGE")
    print("=" * 60)

    for key, value in report.items():
        print(f"{key}: {value}")

    print("Output:", OUTPUT)
    print("Report:", REPORT)
    print("Original labels modified: NO")
    print("Corpus modified: NO")
    print("Queries modified: NO")
    print("Retrieval modified: NO")
    print("Official evaluation: NOT AUTHORIZED")
    print("Merge: COMPLETED")


if __name__ == "__main__":
    main()
