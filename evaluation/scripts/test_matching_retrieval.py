import unittest

from matching_retrieval import (
    MatchingRetriever,
    normalize_name,
    normalize_pantry,
    get_required_ingredients,
    calculate_coverage,
)


def make_recipe(
    recipe_id,
    title,
    required,
    optional=None,
):
    return {
        "source_row_id": str(recipe_id),
        "title": title,
        "normalized_ingredients": [
            {
                "canonical_name": name,
                "optional": False,
            }
            for name in required
        ] + [
            {
                "canonical_name": name,
                "optional": True,
            }
            for name in (optional or [])
        ],
    }


class TestMatchingRetrieval(unittest.TestCase):

    def setUp(self):

        self.recipe = make_recipe(
            "1",
            "Pancakes",
            ["egg", "milk", "flour", "sugar"],
            ["vanilla"],
        )

        self.retriever = MatchingRetriever(
            [self.recipe]
        )

    def test_full_coverage(self):

        results = self.retriever.search(
            ["egg", "milk", "flour", "sugar"]
        )

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["score"], 1.0)
        self.assertTrue(results[0]["name_feasible"])
        self.assertEqual(results[0]["missing_count"], 0)

    def test_partial_coverage(self):

        result = self.retriever.search(
            ["egg", "milk"]
        )[0]

        self.assertEqual(result["score"], 0.5)
        self.assertFalse(result["name_feasible"])

        self.assertEqual(
            result["missing_ingredients"],
            ["flour", "sugar"],
        )

    def test_zero_coverage(self):

        self.assertEqual(
            calculate_coverage(
                {"beef"},
                {"egg", "milk"},
            ),
            0.0,
        )

        self.assertEqual(
            self.retriever.search(["beef"]),
            [],
        )

    def test_extra_ingredients(self):

        result = self.retriever.search(
            [
                "egg", "milk", "flour",
                "sugar", "beef", "carrot",
            ]
        )[0]

        self.assertEqual(result["score"], 1.0)

    def test_duplicate_ingredients(self):

        result = self.retriever.search(
            ["egg", "egg", "milk", "milk"]
        )[0]

        self.assertEqual(result["score"], 0.5)
        self.assertEqual(result["matched_count"], 2)

    def test_case_insensitive(self):

        result = self.retriever.search(
            ["EGG", "Milk", "FLOUR", "Sugar"]
        )[0]

        self.assertEqual(result["score"], 1.0)

    def test_whitespace_normalization(self):

        self.assertEqual(
            normalize_name("  Brown   Sugar  "),
            "brown sugar",
        )

    def test_unicode_normalization(self):

        self.assertEqual(
            normalize_name("ＥＧＧ"),
            "egg",
        )

    def test_optional_ingredients(self):

        required = get_required_ingredients(
            self.recipe
        )

        self.assertNotIn("vanilla", required)

        result = self.retriever.search(
            ["egg", "milk", "flour", "sugar"]
        )[0]

        self.assertTrue(result["name_feasible"])

    def test_empty_pantry(self):

        self.assertEqual(
            self.retriever.search([]),
            [],
        )

    def test_empty_required(self):

        self.assertEqual(
            calculate_coverage({"egg"}, set()),
            0.0,
        )

        retriever = MatchingRetriever([
            make_recipe("2", "Empty recipe", [])
        ])

        self.assertEqual(len(retriever.index), 0)

    def test_invalid_top_k(self):

        with self.assertRaises(ValueError):

            self.retriever.search(
                ["egg"],
                top_k=0,
            )

    def test_invalid_pantry_items(self):

        self.assertEqual(
            normalize_pantry(
                ["egg", "", None, 123, " EGG "]
            ),
            {"egg"},
        )

    def test_ranking(self):

        recipes = [
            make_recipe(
                "1", "Recipe A",
                ["egg", "milk", "flour", "sugar"],
            ),
            make_recipe(
                "2", "Recipe B",
                ["egg", "milk"],
            ),
            make_recipe(
                "3", "Recipe C",
                ["egg", "beef", "carrot"],
            ),
        ]

        retriever = MatchingRetriever(recipes)

        results = retriever.search(
            ["egg", "milk"],
            top_k=3,
        )

        self.assertEqual(
            [r["recipe_id"] for r in results],
            ["2", "1", "3"],
        )

        self.assertEqual(
            [r["rank"] for r in results],
            [1, 2, 3],
        )

    def test_top_k_limit(self):

        recipes = [
            make_recipe(
                str(i),
                f"Recipe {i}",
                ["egg"],
            )
            for i in range(10)
        ]

        retriever = MatchingRetriever(recipes)

        results = retriever.search(
            ["egg"],
            top_k=5,
        )

        self.assertEqual(len(results), 5)

    def test_deterministic_tie_break(self):

        recipes = [
            make_recipe("2", "Recipe B", ["egg"]),
            make_recipe("1", "Recipe A", ["egg"]),
        ]

        retriever = MatchingRetriever(recipes)

        results = retriever.search(["egg"])

        self.assertEqual(
            [r["recipe_id"] for r in results],
            ["1", "2"],
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
