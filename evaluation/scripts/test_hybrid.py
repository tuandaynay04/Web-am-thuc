import unittest

from hybrid_retrieval import (
    reciprocal_rank_fusion,
    RRF_K,
)


class TestHybrid(unittest.TestCase):

    def test_single_ranking(self):

        scores = reciprocal_rank_fusion([
            [
                {"recipe_id": "1"},
                {"recipe_id": "2"},
            ]
        ])

        self.assertAlmostEqual(
            scores["1"],
            1 / (RRF_K + 1),
        )

        self.assertGreater(
            scores["1"],
            scores["2"],
        )

    def test_shared_recipe(self):

        scores = reciprocal_rank_fusion([
            [
                {"recipe_id": "1"},
                {"recipe_id": "2"},
            ],
            [
                {"recipe_id": "3"},
                {"recipe_id": "1"},
            ],
        ])

        self.assertGreater(
            scores["1"],
            scores["2"],
        )

        self.assertGreater(
            scores["1"],
            scores["3"],
        )

    def test_empty_rankings(self):

        self.assertEqual(
            reciprocal_rank_fusion([[], []]),
            {},
        )

    def test_duplicate_recipe(self):

        scores = reciprocal_rank_fusion([
            [
                {"recipe_id": "1"},
                {"recipe_id": "1"},
            ]
        ])

        self.assertAlmostEqual(
            scores["1"],
            1 / (RRF_K + 1),
        )

    def test_id_normalization(self):

        scores = reciprocal_rank_fusion([
            [{"recipe_id": 1}],
            [{"recipe_id": "1"}],
        ])

        self.assertEqual(len(scores), 1)

        self.assertAlmostEqual(
            scores["1"],
            2 / (RRF_K + 1),
        )

    def test_normalized_maximum(self):

        scores = reciprocal_rank_fusion([
            [{"recipe_id": "1"}],
            [{"recipe_id": "1"}],
        ])

        normalized = (
            scores["1"]
            / (2 / (RRF_K + 1))
        )

        self.assertAlmostEqual(
            normalized, 1.0
        )

    def test_invalid_k(self):

        with self.assertRaises(ValueError):
            reciprocal_rank_fusion(
                [],
                k=0,
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
