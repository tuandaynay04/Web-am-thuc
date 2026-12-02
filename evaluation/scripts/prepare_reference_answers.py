import json
from pathlib import Path
from collections import Counter

INPUT = Path(
    "evaluation/queries/annotations/annotations_draft.json"
)

EVIDENCE = Path(
    "data/processed/label_evidence.json"
)

OUTPUT = Path(
    "evaluation/queries/annotations/annotations_assisted.json"
)

ANSWERS = {
    "Q026": ("548", "3 Tbsp. milk instead of 1/2 cup instant nonfat dry milk."),
    "Q027": ("495", "Yes. Use 2 sticks of butter or margarine."),
    "Q028": ("690", "Yes. Use 3 to 3 1/2 cups of unsifted all-purpose or bread flour."),
    "Q029": ("343", "Pinto beans, kidney beans, or pork and beans."),
    "Q030": ("821", "Yes. Use chocolate or white cake mix."),
    "Q031": ("254", "Yes. Use 4 oz. of fully cooked Canadian bacon or ham."),
    "Q032": ("410", "Use 1/2 medium whole onion instead of 2 stems of green onion."),
    "Q033": ("319", "Use 1 tsp. dried dill instead of 1 Tbsp. fresh dill."),
    "Q034": ("489", "Yes. Use 1 cup (4 oz.) shredded Swiss or Cheddar cheese."),
    "Q035": ("825", "The source lists 1 package dry yeast or 1 cake yeast."),
    "Q036": ("300", "255 calories per serving."),
    "Q037": ("750", "55 calories and 0 g fat per muffin."),
    "Q038": ("828", "90 calories and 1.3 g fat (13%)."),
    "Q039": ("254", "249 calories per serving."),
    "Q040": ("816", "73 calories per serving."),
    "Q041": ("61", "Bake 15 minutes at 325 degrees, then 20 minutes at 350 degrees."),
    "Q042": ("95", "Cook for 6 to 10 hours on low."),
    "Q043": ("657", "Stir-fry garlic and onion for 1 minute."),
    "Q044": ("653", "Bake for 1 hour and 15 minutes at 325 degrees."),
    "Q045": ("521", "Cook for about 1 hour until the beans swell and change color."),
    "Q046": ("111", "Bake for 30 minutes at 350 degrees, then bake 5 minutes more."),
    "Q047": ("92", "Bake for 30 minutes at 350 degrees."),
    "Q048": ("237", "An inserted toothpick comes out clean."),
    "Q049": ("2", "Cook on low for 4 hours or until heated through and cheese is melted."),
    "Q050": ("17", "Refrigerate for 2 to 3 hours."),
}

PAIR_CORRECTIONS = {
    "Q026": ["instant nonfat dry milk"],
    "Q029": ["navy beans"],
    "Q032": ["green onion"],
}

QUALITY_NOTES = {
    "Q035": (
        "Possible merged recipe record. "
        "Source integrity requires review."
    ),
    "Q038": (
        "Nutrition reporting basis is ambiguous. "
        "Do not infer per-serving values."
    ),
    "Q044": (
        "Generic recipe title. Other relevant "
        "versions may exist in the corpus."
    ),
    "Q050": (
        "Generic recipe title. Alternative relevant "
        "recipes require review."
    ),
}


def load_json(path):
    return json.loads(
        path.read_text(encoding="utf-8")
    )


def main():

    rows = load_json(INPUT)

    evidence_map = {
        row["query_id"]: row
        for row in load_json(EVIDENCE)
    }

    assert len(rows) == 50
    assert len(ANSWERS) == 25

    completed = 0

    for row in rows:

        qid = row["query_id"]

        if qid not in ANSWERS:
            continue

        recipe_id, answer = ANSWERS[qid]

        candidates = evidence_map[qid][
            "candidate_evidence"
        ]

        assert recipe_id in {
            item["recipe_id"]
            for item in candidates
        }

        row["proposed_relevant_recipe_ids"] = [
            recipe_id
        ]

        row["expected_answer"] = answer

        row["annotation_method"] = (
            "AI-assisted source-based annotation"
        )

        row["review_status"] = "PENDING"

        row["independent_annotation"] = False

        row["reference_answer_status"] = (
            "SOURCE_CHECKED_DRAFT"
        )

        row["notes"] = QUALITY_NOTES.get(
            qid,
            "Reference answer based on corpus evidence."
        )

        if qid in PAIR_CORRECTIONS:

            row["substitution_pair"] = (
                PAIR_CORRECTIONS[qid]
            )

        completed += 1

    OUTPUT.write_text(
        json.dumps(
            rows,
            ensure_ascii=False,
            indent=2,
        ) + "\n",
        encoding="utf-8",
    )

    print("=" * 60)
    print("REFERENCE ANSWER PREPARATION")
    print("=" * 60)

    print("Total queries:", len(rows))

    print("Reference answers prepared:", completed)

    print("Remaining queries:", len(rows) - completed)

    print("Answer distribution:", dict(
        Counter(
            row["query_type"]
            for row in rows
            if row.get("expected_answer")
        )
    ))

    print("Confirmed relevance labels:", sum(
        bool(row["relevant_recipe_ids"])
        for row in rows
    ))

    print("Independent annotations:", sum(
        row["independent_annotation"] is True
        for row in rows
    ))

    print("Output:", OUTPUT)
    print("REFERENCE ANSWERS PREPARED")


if __name__ == "__main__":
    main()
