import csv
import json

from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parents[2]

CORPUS = (
    ROOT / "data/processed/recipenlg_canonical.json"
)

QUERIES = (
    ROOT / "evaluation/queries/ai_assisted"
    / "extended_ingredient_queries_50.json"
)

CANDIDATES = (
    ROOT / "evaluation/queries/ai_assisted"
    / "extended_label_candidates.json"
)

POTATO_EVIDENCE = (
    ROOT / "reports/2026-12-02"
    / "I027_potato_source_evidence.json"
)

OUTPUT = (
    ROOT / "evaluation/queries/ai_assisted"
    / "extended_label_review.csv"
)


def load(path):
    return json.loads(
        path.read_text(encoding="utf-8")
    )


def main():

    recipes = load(CORPUS)
    queries = load(QUERIES)
    candidates = load(CANDIDATES)

    assert len(recipes) == 1000
    assert len(queries) == 50

    if OUTPUT.exists():
        raise FileExistsError(OUTPUT)

    if not POTATO_EVIDENCE.exists():
        raise FileNotFoundError(
            "Missing I027 source evidence. "
            "Run step 43.19.11.4.1 first."
        )

    potato_records = load(POTATO_EVIDENCE)

    recipe_map = {
        str(r["source_row_id"]): r
        for r in recipes
    }

    query_map = {
        q["query_id"]: q
        for q in queries
    }

    rows = []
    seen = set()

    def add_row(query_id, recipe_id,
                source, evidence):

        recipe_id = str(recipe_id)

        key = (query_id, recipe_id)

        if key in seen:
            return

        seen.add(key)

        query = query_map[query_id]
        recipe = recipe_map[recipe_id]

        rows.append({
            "query_id": query_id,
            "query_origin": query["query_origin"],
            "query_text": query["query_text"],
            "pantry": "; ".join(
                query["ingredients"]
            ),
            "recipe_id": recipe_id,
            "recipe_title": recipe["title"],
            "candidate_source": source,
            "original_ingredients": " | ".join(
                recipe["ingredients"]
            ),
            "evidence": json.dumps(
                evidence,
                ensure_ascii=False
            ),
            "relevance_label": "",
            "name_feasibility_label": "",
            "review_status": "PENDING",
            "reviewer": "",
            "review_notes": ""
        })

    # Preserve old draft labels
    for query in queries:

        for recipe_id in (
            query.get(
                "proposed_relevant_recipe_ids"
            ) or []
        ):

            add_row(
                query["query_id"],
                recipe_id,
                "REUSED_DRAFT_LABEL",
                query.get("ingredient_review") or {}
            )

    # Add newly generated candidates
    for record in candidates["records"]:

        for candidate in record.get(
            "candidates", []
        ):

            add_row(
                record["query_id"],
                candidate["recipe_id"],
                "EXACT_MATCH_CANDIDATE",
                candidate
            )

    # Add potato source evidence
    for record in potato_records:

        add_row(
            "I027",
            record["recipe_id"],
            "SEMANTIC_SOURCE_EVIDENCE",
            record
        )

    rows.sort(
        key=lambda r: (
            r["query_id"],
            r["candidate_source"],
            r["recipe_id"]
        )
    )

    with OUTPUT.open(
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as f:

        writer = csv.DictWriter(
            f,
            fieldnames=list(rows[0].keys())
        )

        writer.writeheader()
        writer.writerows(rows)

    source_counts = Counter(
        r["candidate_source"]
        for r in rows
    )

    covered_queries = {
        r["query_id"]
        for r in rows
    }

    missing_queries = (
        set(query_map) - covered_queries
    )

    print("=" * 60)
    print("EXTENDED LABEL REVIEW")
    print("=" * 60)

    print("Total queries:", len(queries))
    print("Review rows:", len(rows))
    print("Unique query-recipe pairs:", len(seen))
    print("Queries with evidence:",
          len(covered_queries))

    print("Queries without evidence:",
          sorted(missing_queries))

    for source, count in source_counts.items():
        print(f"{source}: {count}")

    print("Confirmed labels: 0")
    print("Independent annotations: 0")
    print("Output:", OUTPUT)
    print("Corpus modified: NO")
    print("Original queries modified: NO")
    print("Official evaluation: NOT AUTHORIZED")
    print("Review export: COMPLETED")


if __name__ == "__main__":
    main()
