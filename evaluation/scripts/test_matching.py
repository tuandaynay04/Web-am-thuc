import unittest

from matching_retrieval import (
    MatchingRetriever,
    calculate_coverage,
    normalize_pantry,
)


def make_recipe(recipe_id, title, ingredients):
    return {
        "source_row_id": recipe_id,
        "title": title,
        "normalized_ingredients": [
            {
                "canonical_name": name,
                "optional": False,
            }
            for name in ingredients
        ],
    }


class TestMatching(unittest.TestCase):

    def setUp(self):

        recipes = [
            make_recipe(
                "1",
                "Fried Egg",
                ["egg", "oil"],
            ),
            make_recipe(
                "2",
                "Pancake",
                ["egg", "milk", "flour", "sugar"],
            ),
            make_recipe(
                "3",
                "Tomato Salad",
                ["tomato", "salt"],
            ),
        ]

        self.retriever = MatchingRetriever(recipes)

    def test_full_coverage(self):
        self.assertEqual(
            calculate_coverage(
                {"egg", "oil"},
                {"egg", "oil"},
            ),
            1.0,
        )

    def test_partial_coverage(self):
        self.assertEqual(
            calculate_coverage(
                {"egg"},
                {"egg", "oil"},
            ),
            0.5,
        )

    def test_no_overlap(self):
        self.assertEqual(
            calculate_coverage(
                {"milk"},
                {"egg", "oil"},
            ),
            0.0,
        )

    def test_empty_required(self):
        self.assertEqual(
            calculate_coverage({"egg"}, set()),
            0.0,
        )

    def test_normalization(self):
        self.assertEqual(
            normalize_pantry(
                [" Egg ", "EGG", "milk"]
            ),
            {"egg", "milk"},
        )

    def test_ranking(self):

        results = self.retriever.search(
            ["egg", "oil"]
        )

        self.assertEqual(
            results[0]["recipe_id"],
            "1",
        )

        self.assertEqual(
            results[0]["score"],
            1.0,
        )

    def test_missing_ingredients(self):

        results = self.retriever.search(["egg"])

        self.assertEqual(
            results[0]["missing_ingredients"],
            ["oil"],
        )

    def test_feasible(self):

        results = self.retriever.search(
            ["egg", "oil"]
        )

        self.assertTrue(
            results[0]["name_feasible"]
        )

    def test_empty_pantry(self):
        self.assertEqual(
            self.retriever.search([]),
            [],
        )

    def test_top_k(self):
        self.assertEqual(
            len(
                self.retriever.search(
                    ["egg", "oil"],
                    top_k=1,
                )
            ),
            1,
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
