import unittest
from copy import deepcopy

from validate_official import validate_queries


class TestOfficialValidator(unittest.TestCase):

    def setUp(self):
        self.recipe_ids = {"1", "2", "3"}

        self.queries = [
            {
                "query_id": f"Q{i:03d}",
                "query_type": "ingredient_search",
                "query_text": f"Synthetic query {i}",
                "ingredients": [
                    f"synthetic_ingredient_{i}"
                ],
                "relevant_recipe_ids": ["1"],
                "review_status": "CONFIRMED",
                "independent_annotation": True,
                "unsupported": False,
            }
            for i in range(1, 51)
        ]

    def validate(self, queries):
        return validate_queries(
            queries,
            self.recipe_ids
        )

    def assert_error(self, queries, message):
        errors = self.validate(queries)

        self.assertTrue(
            any(message in error for error in errors),
            errors
        )

    def test_01_valid_50_queries(self):
        self.assertEqual(
            self.validate(self.queries),
            []
        )

    def test_02_only_25_queries(self):
        self.assert_error(
            self.queries[:25],
            "Expected exactly 50 queries"
        )

    def test_03_more_than_50_queries(self):
        queries = deepcopy(self.queries)
        queries.append(deepcopy(queries[0]))

        self.assert_error(
            queries,
            "Expected exactly 50 queries"
        )

    def test_04_invalid_query_type(self):
        queries = deepcopy(self.queries)
        queries[0]["query_type"] = "nutrition"

        self.assert_error(
            queries,
            "invalid query type"
        )

    def test_05_duplicate_query_id(self):
        queries = deepcopy(self.queries)
        queries[1]["query_id"] = queries[0]["query_id"]

        self.assert_error(
            queries,
            "duplicate query ID"
        )

    def test_06_duplicate_question(self):
        queries = deepcopy(self.queries)
        queries[1]["query_text"] = queries[0]["query_text"]

        self.assert_error(
            queries,
            "duplicate question"
        )

    def test_07_empty_pantry(self):
        queries = deepcopy(self.queries)
        queries[0]["ingredients"] = []

        self.assert_error(
            queries,
            "invalid pantry"
        )

    def test_08_duplicate_ingredients(self):
        queries = deepcopy(self.queries)
        queries[0]["ingredients"] = [
            "salt", " Salt "
        ]

        self.assert_error(
            queries,
            "duplicate ingredients"
        )

    def test_09_duplicate_pantry(self):
        queries = deepcopy(self.queries)
        queries[0]["ingredients"] = [
            "salt", "onion"
        ]
        queries[1]["ingredients"] = [
            " Onion ", "SALT"
        ]

        self.assert_error(
            queries,
            "duplicate pantry"
        )

    def test_10_unconfirmed_annotation(self):
        queries = deepcopy(self.queries)
        queries[0]["review_status"] = "PENDING"

        self.assert_error(
            queries,
            "annotation not confirmed"
        )

    def test_11_missing_independent_annotation(self):
        queries = deepcopy(self.queries)
        queries[0]["independent_annotation"] = False

        self.assert_error(
            queries,
            "no independent annotation"
        )

    def test_12_unknown_recipe_id(self):
        queries = deepcopy(self.queries)
        queries[0]["relevant_recipe_ids"] = [
            "999999"
        ]

        self.assert_error(
            queries,
            "unknown recipe IDs"
        )

    def test_13_missing_relevance_labels(self):
        queries = deepcopy(self.queries)
        queries[0]["relevant_recipe_ids"] = []

        self.assert_error(
            queries,
            "missing relevance labels"
        )

    def test_14_duplicate_relevance_labels(self):
        queries = deepcopy(self.queries)
        queries[0]["relevant_recipe_ids"] = [
            "1", "1"
        ]

        self.assert_error(
            queries,
            "duplicate relevant IDs"
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
