import json
import time
import unittest

from rag_pipeline_v4 import RAGPipelineV4
from semantic_retrieval import CORPUS_PATH


class TestRAGV4(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        recipes = json.loads(
            CORPUS_PATH.read_text(encoding="utf-8")
        )

        print("Corpus size:", len(recipes))

        start = time.perf_counter()

        cls.rag = RAGPipelineV4(recipes)

        print(
            "Initialization seconds:",
            round(time.perf_counter() - start, 3),
        )

    def check_substitution(
        self,
        ingredient,
        expected_id=None,
        alternative=None,
    ):

        pair = (
            [ingredient, alternative]
            if alternative
            else [ingredient]
        )

        question = (
            f"Can {alternative} replace {ingredient}?"
            if alternative
            else f"What can replace {ingredient}?"
        )

        result = self.rag.ask(
            question=question,
            query_type="substitution",
            substitution_pair=pair,
            top_k=5,
        )

        print("\nQuestion:", question)
        print("Status:", result["answer_status"])
        print("Method:", result["retrieval_method"])
        print(
            "Recipe IDs:",
            [
                item["recipe_id"]
                for item in result["evidence"]
            ],
        )

        self.assertEqual(
            result["retrieval_method"],
            "EVIDENCE_AWARE_BM25",
        )

        self.assertEqual(
            result["answer_status"],
            "EXTRACTED_FROM_SOURCE",
        )

        self.assertTrue(result["evidence"])

        self.assertLessEqual(
            len(result["retrieved_recipes"]), 5
        )

        if expected_id is not None:

            self.assertIn(
                expected_id,
                [
                    item["recipe_id"]
                    for item in result["evidence"]
                ],
            )

    def test_butter(self):
        self.check_substitution("butter")

    def test_swiss_cheese(self):
        self.check_substitution(
            "Swiss cheese", "489"
        )

    def test_fresh_dill(self):
        self.check_substitution(
            "fresh dill", "319"
        )

    def test_all_purpose_flour(self):
        self.check_substitution(
            "all-purpose flour", "690"
        )

    def test_explicit_pair(self):
        self.check_substitution(
            "fresh dill",
            "319",
            "dried dill",
        )

    def test_unknown_ingredient(self):

        result = self.rag.ask(
            question="What can replace unknown ingredient xyz?",
            query_type="substitution",
            substitution_pair=["unknown ingredient xyz"],
        )

        self.assertEqual(
            result["answer_status"],
            "NO_SUPPORTED_EVIDENCE",
        )

        self.assertEqual(result["evidence"], [])
        self.assertEqual(result["retrieved_recipes"], [])
        self.assertIsNone(result["generated_answer"])

    def test_invalid_substitution_pair(self):

        with self.assertRaises(ValueError):

            self.rag.ask(
                question="What can replace butter?",
                query_type="substitution",
                substitution_pair=[],
            )

    def test_ingredient_search(self):

        result = self.rag.ask(
            question="What can I cook with eggs flour and milk?",
            query_type="ingredient_search",
            ingredients=["egg", "flour", "milk"],
        )

        self.assertEqual(
            result["retrieval_method"],
            "HYBRID_RRF",
        )

        self.assertEqual(
            result["answer_status"],
            "COMPUTED_FROM_INGREDIENTS",
        )

    def test_nutrition(self):

        result = self.rag.ask(
            question="Find a low calorie dessert.",
            query_type="nutrition",
        )

        self.assertEqual(
            result["retrieval_method"],
            "HYBRID_RRF",
        )

        self.assertTrue(result["evidence"])

    def test_cooking_instruction(self):

        result = self.rag.ask(
            question="How do I make pancakes?",
            query_type="cooking_instruction",
        )

        self.assertEqual(
            result["retrieval_method"],
            "HYBRID_RRF",
        )

        self.assertTrue(result["evidence"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
