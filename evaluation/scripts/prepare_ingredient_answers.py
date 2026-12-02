import json
from pathlib import Path
from collections import Counter


INPUT = Path(
    "evaluation/queries/annotations/annotations_assisted.json"
)

EVIDENCE = Path(
    "data/processed/ingredient_evidence_review.json"
)

OUTPUT = Path(
    "evaluation/queries/annotations/annotations_assisted_v2.json"
)


# AI-assisted mappings reviewed against ingredient evidence.
# These mappings are not independent relevance judgments.

ALIASES = {
    "Q001": {
        "head cabbage": ["cabbage"],
    },
    "Q002": {
        "sifted all-purpose flour": ["flour"],
    },
    "Q003": {
        "mayonnaise or salad dressing": ["mayonnaise"],
        "mild taco sauce": ["taco sauce"],
    },
    "Q004": {
        "oats (uncooked)": ["oats"],
    },
    "Q005": {
        "chicken breasts, skin removed": ["chicken breasts"],
        "onion, chopped fine": ["onion"],
    },
    "Q006": {},
    "Q007": {
        "(1 stick) softened butter or margarine": ["butter"],
        "grated orange peel": ["orange peel"],
    },
    "Q008": {},
    "Q009": {},
    "Q010": {},
    "Q011": {
        "stick of butter": ["butter"],
        "stick of margarine": ["margarine"],
    },
    "Q012": {
        "pork tenderloin, cubed": ["pork tenderloin"],
    },
    "Q013": {
        "egg white": ["egg whites"],
    },
    "Q014": {},
    "Q015": {},
    "Q016": {
        "ice cold water": ["ice water"],
    },
    "Q017": {},
    "Q018": {
        "italian dressing (16 oz.)": ["italian dressing"],
    },
    "Q019": {},
    "Q020": {
        "cheddar cheese, shredded": ["cheddar cheese"],
        "stick oleo": ["oleo"],
    },
    "Q021": {
        "salt and pepper to taste": ["salt", "pepper"],
        "to 10 white potatoes": ["white potatoes"],
    },
    "Q022": {
        "(1 box) 10x confectioners sugar": [
            "confectioners sugar"
        ],
        "sq. (1 oz. each) semi-sweet chocolate, broken into pieces": [
            "semisweet chocolate"
        ],
    },
    "Q023": {},
    "Q024": {
        "freshly squeezed lemon juice": ["lemon juice"],
    },
    "Q025": {},
}


# Possible matches that require additional verification.
# They are not counted as confirmed ingredient matches.

CONDITIONAL = {
    "Q006": {
        "fat-free cream cheese": ["cream cheese"],
        "reduced-fat peanut butter": ["peanut butter"],
    },
    "Q009": {
        "soda": ["baking soda"],
    },
    "Q010": {
        "hellmann's mayonnaise (no miracle whip)": [
            "mayonnaise"
        ],
        "parsley flakes": ["parsley"],
        "round rye bread": ["rye bread"],
    },
    "Q012": {
        "to 10 roasted and peeled pueblo green chilies": [
            "green chilies"
        ],
    },
    "Q013": {
        "light brown sugar": ["brown sugar"],
    },
    "Q017": {
        "cold biscuits (crumbled)": ["leftover biscuits"],
    },
    "Q022": {
        "100 proof bourbon": ["bourbon"],
    },
    "Q024": {
        "unsweetened apple juice": ["apple juice"],
        "sparkling mineral water": ["mineral water"],
    },
}


def load_json(path):
    return json.loads(
        path.read_text(encoding="utf-8")
    )


def normalize(value):
    return value.lower().strip()


def main():

    rows = load_json(INPUT)
    evidence = load_json(EVIDENCE)

    assert len(rows) == 50
    assert len(evidence) == 25

    evidence_map = {
        row["query_id"]: row
        for row in evidence
    }

    assert len(evidence_map) == 25

    completed = 0
    conditional_count = 0

    for row in rows:

        qid = row["query_id"]

        if row["query_type"] != "ingredient_search":
            continue

        assert qid in evidence_map
        assert qid in ALIASES

        # Preserve existing answers.
        assert not row.get("expected_answer")

        source = evidence_map[qid]

        pantry = {
            normalize(x)
            for x in source["ingredients"]
        }

        candidates = source["candidate_evidence"]

        target_ids = {
            str(x)
            for x in row["candidate_recipe_ids"]
        }

        selected = [
            recipe
            for recipe in candidates
            if str(recipe["recipe_id"]) in target_ids
        ]

        assert len(selected) == 1, qid

        recipe = selected[0]

        recipe_id = str(recipe["recipe_id"])

        required = {
            normalize(x["canonical_name"])
            for x in recipe["normalized_ingredients"]
            if x.get("canonical_name")
            and not x.get("optional", False)
        }

        assert required, qid

        exact = set()
        semantic = set()
        conditional = set()
        missing = set()
        matched_pantry = set()

        for ingredient in required:

            if ingredient in pantry:
                exact.add(ingredient)
                matched_pantry.add(ingredient)
                continue

            aliases = set(
                ALIASES[qid].get(ingredient, [])
            )

            if aliases and aliases.issubset(pantry):
                semantic.add(ingredient)
                matched_pantry.update(aliases)
                continue

            alternatives = set(
                CONDITIONAL.get(qid, {}).get(
                    ingredient, []
                )
            )

            if alternatives and alternatives.issubset(pantry):
                conditional.add(ingredient)
                continue

            missing.add(ingredient)

        matched = exact | semantic

        assert len(required) == (
            len(matched)
            + len(conditional)
            + len(missing)
        )

        coverage = len(matched) / len(required)

        pantry_match = (
            len(matched_pantry) / len(pantry)
            if pantry else 0
        )

        unresolved = conditional | missing

        answer = (
            f"Candidate recipe: {recipe['title']}. "
            f"Matched ingredients: "
            f"{', '.join(sorted(matched)) or 'none'}. "
            f"Missing or unverified ingredients: "
            f"{', '.join(sorted(unresolved)) or 'none'}. "
        )

        if conditional:
            answer += (
                "Conditional ingredient matches "
                "require verification: "
                f"{', '.join(sorted(conditional))}. "
            )

        answer += (
            f"Estimated ingredient coverage: "
            f"{coverage * 100:.2f}%. "
            "Ingredient quantities and cooking feasibility "
            "have not been independently verified."
        )

        row["proposed_relevant_recipe_ids"] = [
            recipe_id
        ] if matched else []

        row["expected_answer"] = answer

        row["annotation_method"] = (
            "AI-assisted source-based annotation"
        )

        row["review_status"] = "PENDING"

        row["independent_annotation"] = False

        row["reference_answer_status"] = (
            "SOURCE_CHECKED_DRAFT"
        )

        row["notes"] = (
            "Candidate recipe reviewed against corpus "
            "ingredient evidence. Semantic mappings are "
            "AI-assisted. Conditional matches are excluded "
            "from confirmed ingredient coverage. "
            "Relevance and feasibility require human review."
        )

        row["ingredient_review"] = {
            "recipe_id": recipe_id,
            "exact_matches": sorted(exact),
            "semantic_matches": sorted(semantic),
            "conditional_matches": sorted(conditional),
            "matched_pantry": sorted(matched_pantry),
            "missing_ingredients": sorted(missing),
            "missing_or_unverified": sorted(unresolved),
            "required_count": len(required),
            "coverage": round(coverage, 6),
            "pantry_match": round(pantry_match, 6),
            "quantity_verified": False,
            "feasibility_verified": False,
        }

        completed += 1
        conditional_count += bool(conditional)

        print(
            qid,
            "| ID:", recipe_id,
            "| Exact:", len(exact),
            "| Semantic:", len(semantic),
            "| Conditional:", len(conditional),
            "| Missing:", len(missing),
            "| Coverage:", f"{coverage * 100:.2f}%"
        )

    assert completed == 25

    assert sum(
        bool(row.get("expected_answer"))
        for row in rows
    ) == 50

    # Verify that Q026-Q050 remain unchanged.
    original = {
        row["query_id"]: row
        for row in load_json(INPUT)
    }

    for row in rows:
        if row["query_type"] != "ingredient_search":
            assert row == original[row["query_id"]]

    # Do not overwrite an existing output.
    with OUTPUT.open("x", encoding="utf-8") as f:
        json.dump(
            rows,
            f,
            ensure_ascii=False,
            indent=2
        )
        f.write("\n")

    print("\n" + "=" * 65)
    print("INGREDIENT REFERENCE ANSWER PREPARATION")
    print("=" * 65)

    print("Total queries:", len(rows))
    print("New ingredient answers:", completed)

    print(
        "Total reference answers:",
        sum(bool(r.get("expected_answer")) for r in rows)
    )

    print(
        "Queries with conditional matches:",
        conditional_count
    )

    print(
        "Answer distribution:",
        dict(Counter(
            r["query_type"]
            for r in rows
            if r.get("expected_answer")
        ))
    )

    print(
        "Confirmed relevance labels:",
        sum(bool(r.get("relevant_recipe_ids")) for r in rows)
    )

    print(
        "Independent annotations:",
        sum(
            r.get("independent_annotation") is True
            for r in rows
        )
    )

    print("Original annotations preserved: YES")
    print("Output:", OUTPUT)
    print("INGREDIENT REFERENCE ANSWERS PREPARED")


if __name__ == "__main__":
    main()
