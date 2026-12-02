import csv
import json
import hashlib

from copy import deepcopy
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parents[2]

SOURCE = (
    ROOT / "evaluation/queries/annotations"
    / "annotations_assisted_v2.json"
)

OUTPUT = ROOT / "evaluation/queries/ai_assisted"

NEW_PANTRIES = """
chicken
potatoes
egg; flour
rice; mushrooms
apples; cinnamon
chicken; onion; garlic; carrots; rice
ground beef; potatoes; carrots; onion; salt
flour; egg; milk; sugar; butter
pasta; tomatoes; garlic; onion; olive oil
tuna; celery; mayonnaise; onion; bread
chicken; mushrooms; cream; onion; butter; garlic
flour; cocoa powder; sugar; egg; butter; milk
fish; potatoes; lemon; butter; salt; pepper
cabbage; carrots; mayonnaise; vinegar; sugar; salt
banana; oats; milk; egg; honey; cinnamon
chicken; rice; onion; garlic; carrots; celery; salt
ground beef; potatoes; onion; carrots; garlic; tomatoes; pepper
flour; sugar; egg; butter; milk; baking powder; vanilla
pasta; tomatoes; garlic; onion; cheese; olive oil; basil
pork; rice; garlic; onion; ginger; soy sauce; carrots
potatoes; milk; butter; cheese; onion; salt; pepper
beans; tomatoes; onion; garlic; rice; cumin; vegetable oil
apples; flour; sugar; butter; cinnamon; egg; baking powder
chicken; mushrooms; onion; cream; butter; garlic; flour; pepper
oats; banana; egg; milk; honey; cinnamon; raisins; walnuts
""".strip().splitlines()


def normalize(value):
    return " ".join(value.casefold().split())


def pantry_key(ingredients):
    return tuple(sorted({
        normalize(value)
        for value in ingredients
    }))


def size_group(count):
    if count <= 2:
        return "1-2"
    if count <= 4:
        return "3-4"
    if count <= 6:
        return "5-6"
    return "7+"


def sha256(path):
    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest()


def main():

    source_data = json.loads(
        SOURCE.read_text(encoding="utf-8")
    )

    old_queries = [
        q for q in source_data
        if q.get("query_type") == "ingredient_search"
    ]

    assert len(old_queries) == 25
    assert len(NEW_PANTRIES) == 25

    queries = []

    # 1. Preserve 25 existing queries
    for index, original in enumerate(old_queries, 1):

        query = deepcopy(original)

        query["source_query_id"] = original["query_id"]
        query["query_id"] = f"I{index:03d}"

        query["query_origin"] = "REUSED_PILOT"
        query["query_authoring_method"] = "AI_ASSISTED"
        query["previously_evaluated"] = True

        query["ingredient_count"] = len(
            query["ingredients"]
        )

        query["ingredient_group"] = size_group(
            query["ingredient_count"]
        )

        query["review_status"] = "PENDING"
        query["independent_annotation"] = False

        queries.append(query)

    # 2. Add 25 new queries
    for index, line in enumerate(NEW_PANTRIES, 26):

        ingredients = [
            normalize(value)
            for value in line.split(";")
            if value.strip()
        ]

        query = {
            "query_id": f"I{index:03d}",
            "source_query_id": None,
            "query_type": "ingredient_search",
            "query_text": (
                "What recipes can I make with "
                + ", ".join(ingredients)
                + "?"
            ),
            "ingredients": ingredients,
            "ingredient_count": len(ingredients),
            "ingredient_group": size_group(
                len(ingredients)
            ),
            "query_origin": "NEW_AI_ASSISTED",
            "query_authoring_method": "AI_ASSISTED",
            "previously_evaluated": False,
            "candidate_recipe_ids": [],
            "proposed_relevant_recipe_ids": [],
            "relevant_recipe_ids": [],
            "expected_answer": None,
            "annotation_method": "NOT_ANNOTATED",
            "review_status": "PENDING",
            "independent_annotation": False,
            "unsupported": None,
            "notes": ""
        }

        queries.append(query)

    # 3. Structural validation
    assert len(queries) == 50

    seen_ids = set()
    seen_questions = set()
    seen_pantries = set()

    for query in queries:

        query_id = query["query_id"]

        assert query_id not in seen_ids
        seen_ids.add(query_id)

        assert query["query_type"] == "ingredient_search"

        question = normalize(query["query_text"])

        assert question
        assert question not in seen_questions
        seen_questions.add(question)

        ingredients = query["ingredients"]

        assert ingredients

        key = pantry_key(ingredients)

        assert len(key) == len(ingredients), (
            f"{query_id}: duplicate ingredients"
        )

        assert key not in seen_pantries, (
            f"{query_id}: duplicate pantry"
        )

        seen_pantries.add(key)

        assert query["independent_annotation"] is False
        assert query["review_status"] == "PENDING"

    distribution = Counter(
        q["ingredient_group"]
        for q in queries
    )

    origins = Counter(
        q["query_origin"]
        for q in queries
    )

    assert dict(origins) == {
        "REUSED_PILOT": 25,
        "NEW_AI_ASSISTED": 25
    }

    assert dict(distribution) == {
        "1-2": 5,
        "3-4": 25,
        "5-6": 10,
        "7+": 10
    }

    # 4. Output paths
    OUTPUT.mkdir(parents=True, exist_ok=True)

    json_path = OUTPUT / "extended_ingredient_queries_50.json"
    csv_path = OUTPUT / "extended_ingredient_queries_50.csv"
    metadata_path = OUTPUT / "extended_metadata.json"

    for path in (json_path, csv_path, metadata_path):
        if path.exists():
            raise FileExistsError(
                f"Refusing to overwrite: {path}"
            )

    # 5. Export JSON
    json_path.write_text(
        json.dumps(
            queries,
            ensure_ascii=False,
            indent=2
        ) + "\n",
        encoding="utf-8"
    )

    # 6. Export CSV
    fields = [
        "query_id",
        "source_query_id",
        "query_type",
        "query_text",
        "ingredients",
        "ingredient_count",
        "ingredient_group",
        "query_origin",
        "candidate_recipe_ids",
        "proposed_relevant_recipe_ids",
        "review_status"
    ]

    with csv_path.open(
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as f:

        writer = csv.DictWriter(
            f,
            fieldnames=fields
        )

        writer.writeheader()

        for query in queries:

            row = {
                field: query.get(field, "")
                for field in fields
            }

            for field in (
                "ingredients",
                "candidate_recipe_ids",
                "proposed_relevant_recipe_ids"
            ):
                row[field] = "; ".join(
                    str(value)
                    for value in (query.get(field) or [])
                )

            writer.writerow(row)

    # 7. Metadata
    metadata = {
        "dataset_name": "Extended AI-assisted ingredient queries",
        "version": "0.1",
        "created_date": "2026-12-02",
        "query_count": 50,
        "query_type": "ingredient_search",
        "language": "en",
        "reused_pilot_queries": 25,
        "new_ai_assisted_queries": 25,
        "source_file": str(SOURCE.relative_to(ROOT)),
        "source_sha256": sha256(SOURCE),
        "distribution": dict(distribution),
        "origins": dict(origins),
        "independent_annotations": 0,
        "confirmed_relevance_labels": 0,
        "corpus_validation": "PENDING",
        "official_evaluation": False,
        "independent_test_set": False,
        "supervisor_approval": "PENDING",
        "freeze_status": "DRAFT",
        "sha256": sha256(json_path)
    }

    metadata_path.write_text(
        json.dumps(
            metadata,
            ensure_ascii=False,
            indent=2
        ) + "\n",
        encoding="utf-8"
    )

    # 8. Summary
    print("=" * 60)
    print("EXTENDED INGREDIENT QUERY DATASET")
    print("=" * 60)

    print("Total queries:", len(queries))
    print("Reused pilot queries:", origins["REUSED_PILOT"])
    print("New queries:", origins["NEW_AI_ASSISTED"])
    print("Unique query IDs:", len(seen_ids))
    print("Unique questions:", len(seen_questions))
    print("Unique pantries:", len(seen_pantries))
    print("Distribution:", dict(distribution))

    print(
        "Queries with proposed labels:",
        sum(
            bool(q.get("proposed_relevant_recipe_ids"))
            for q in queries
        )
    )

    print("Independent annotations: 0")
    print("Confirmed relevance labels: 0")
    print("Official evaluation: NOT AUTHORIZED")
    print("Source SHA256:", sha256(SOURCE))
    print("Output SHA256:", sha256(json_path))
    print("Output directory:", OUTPUT)
    print("Structural validation: PASS")


if __name__ == "__main__":
    main()
