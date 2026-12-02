import unittest

from evidence_extractor import (
    extract_ingredient_evidence,
    extract_nutrition_evidence,
    extract_substitution_evidence,
    extract_cooking_evidence,
)


class TestEvidence(unittest.TestCase):

    def setUp(self):
        self.recipe = {
            "source_row_id": "test_1",
            "title": "Test Pancakes",
            "ingredients": [
                "1 egg",
                "1 cup flour",
                "1 cup milk",
            ],
            "normalized_ingredients": [
                {
                    "canonical_name": name,
                    "optional": False,
                }
                for name in ["egg", "flour", "milk"]
            ],
            "directions": [
                "Mix the ingredients.",
                "Cook for two minutes.",
                "Contains 120 calories per serving.",
            ],
        }

    def test_full_coverage(self):
        result = extract_ingredient_evidence(
            self.recipe, ["egg", "flour", "milk"]
        )
        self.assertEqual(result["coverage"], 1.0)
        self.assertTrue(result["name_feasible"])

    def test_missing_ingredient(self):
        result = extract_ingredient_evidence(
            self.recipe, ["egg", "flour"]
        )
        self.assertEqual(
            result["missing_ingredients"], ["milk"]
        )

    def test_nutrition(self):
        self.assertEqual(
            extract_nutrition_evidence(self.recipe),
            ["Contains 120 calories per serving."],
        )

    def test_no_nutrition(self):
        self.assertEqual(
            extract_nutrition_evidence({
                "directions": ["Cook until done."]
            }),
            [],
        )

    def test_substitution(self):
        recipe = {
            "ingredients": ["butter or margarine"]
        }
        self.assertEqual(
            extract_substitution_evidence(
                recipe, "butter", "margarine"
            ),
            ["butter or margarine"],
        )

    def test_unsupported_substitution(self):
        self.assertEqual(
            extract_substitution_evidence(
                self.recipe, "milk", "water"
            ),
            [],
        )

    def test_cooccurrence_not_substitution(self):
        recipe = {
            "ingredients": [
                "1 cup butter",
                "1 cup margarine",
            ]
        }
        self.assertEqual(
            extract_substitution_evidence(
                recipe, "butter", "margarine"
            ),
            [],
        )

    def test_cooking_steps(self):
        self.assertEqual(
            extract_cooking_evidence(self.recipe)[1],
            "Cook for two minutes.",
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
