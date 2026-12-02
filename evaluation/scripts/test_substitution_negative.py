import unittest

from substitution_parser import (
    extract_substitution_evidence_v3,
)


class TestSubstitutionNegative(unittest.TestCase):

    def check(self, text, a, b=None):
        return extract_substitution_evidence_v3(
            {"ingredients": [text]},
            a,
            b,
        )

    def test_unrelated_ingredients(self):
        self.assertEqual(
            self.check(
                "butter or margarine",
                "butter",
                "milk",
            ),
            [],
        )

    def test_quantity_alternative(self):
        self.assertEqual(
            self.check(
                "2 or 3 cups flour",
                "flour",
            ),
            [],
        )

    def test_cooking_time(self):
        self.assertEqual(
            self.check(
                "20 or 30 minutes",
                "minutes",
            ),
            [],
        )

    def test_no_connector(self):
        self.assertEqual(
            self.check(
                "butter and margarine",
                "butter",
                "margarine",
            ),
            [],
        )

    def test_empty_ingredient(self):
        self.assertEqual(
            self.check(
                "butter or margarine",
                "",
            ),
            [],
        )

    def test_partial_name(self):
        self.assertEqual(
            self.check(
                "olive oil or sunflower oil",
                "olive",
                "sunflower oil",
            ),
            [],
        )

    def test_false_suffix_expansion(self):
        self.assertEqual(
            self.check(
                "honey or brown sugar",
                "honey sugar",
                "brown sugar",
            ),
            [],
        )

    def test_negated_alternative(self):
        self.assertEqual(
            self.check(
                "butter or margarine (do not use margarine)",
                "butter",
                "margarine",
            ),
            [],
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
