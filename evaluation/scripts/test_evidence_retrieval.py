import json
import time
import unittest

from pathlib import Path
from evidence_retrieval import EvidenceRetriever


ROOT = Path(__file__).resolve().parents[2]

CORPUS_PATH = (
    ROOT / "data/processed/recipenlg_canonical.json"
)


class TestEvidenceRetrieval(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        recipes = json.loads(
            CORPUS_PATH.read_text(encoding="utf-8")
        )

        cls.retriever = EvidenceRetriever(recipes)

        print("Corpus size:", len(recipes))

    def check_evidence(self, ingredient, expected_id=None):

        start = time.perf_counter()

        results = self.retriever.search(
            question=f"What can replace {ingredient}?",
            ingredient_a=ingredient,
            top_k=5,
        )

        elapsed = time.perf_counter() - start

        print("\nIngredient:", ingredient)
        print("Results:", len(results))
        print("Elapsed seconds:", round(elapsed, 4))

        self.assertTrue(results)
        self.assertLessEqual(len(results), 5)

        for item in results:
            self.assertTrue(item["evidence"])

            print(
                "Rank:", item["rank"],
                "| Recipe ID:", item["recipe_id"],
                "| Evidence count:", item["evidence_count"],
            )

        if expected_id is not None:
            self.assertIn(
                expected_id,
                [item["recipe_id"] for item in results],
            )

    def test_butter(self):
        self.check_evidence("butter")

    def test_swiss_cheese(self):
        self.check_evidence("Swiss cheese", "489")

    def test_fresh_dill(self):
        self.check_evidence("fresh dill", "319")

    def test_all_purpose_flour(self):
        self.check_evidence("all-purpose flour", "690")

    def test_unknown_ingredient(self):

        results = self.retriever.search(
            question="What can replace unknown ingredient xyz?",
            ingredient_a="unknown ingredient xyz",
        )

        self.assertEqual(results, [])

    def test_explicit_substitution_pair(self):

        results = self.retriever.search(
            question="Can dried dill replace fresh dill?",
            ingredient_a="fresh dill",
            ingredient_b="dried dill",
        )

        self.assertIn(
            "319",
            [item["recipe_id"] for item in results],
        )

    def test_invalid_top_k(self):

        with self.assertRaises(ValueError):

            self.retriever.search(
                question="What can replace butter?",
                ingredient_a="butter",
                top_k=0,
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
