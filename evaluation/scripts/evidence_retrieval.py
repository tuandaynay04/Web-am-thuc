from baseline_retrieval import BaselineRetriever

from substitution_parser import (
    extract_substitution_evidence_v3,
)


class EvidenceRetriever:

    def __init__(self, recipes, baseline=None):

        self.recipes = recipes

        self.baseline = (
            baseline
            if baseline is not None
            else BaselineRetriever(recipes)
        )

    def search(
        self,
        question,
        ingredient_a,
        ingredient_b=None,
        top_k=5,
    ):

        if top_k <= 0:
            raise ValueError("top_k must be positive")

        if not ingredient_a or not ingredient_a.strip():
            return []

        evidence_candidates = {}

        for recipe in self.recipes:

            evidence = extract_substitution_evidence_v3(
                recipe,
                ingredient_a,
                ingredient_b,
            )

            if not evidence:
                continue

            recipe_id = str(recipe["source_row_id"])

            evidence_candidates[recipe_id] = {
                "recipe_id": recipe_id,
                "title": recipe["title"],
                "source_url": recipe.get("link"),
                "evidence": evidence,
                "evidence_count": len(evidence),
            }

        if not evidence_candidates:
            return []

        ranked = self.baseline.search_bm25(
            question,
            top_k=len(self.recipes),
        )

        scores = {
            str(item["recipe_id"]): float(item["score"])
            for item in ranked
        }

        results = list(evidence_candidates.values())

        for item in results:
            item["bm25_score"] = scores.get(
                item["recipe_id"], 0.0
            )

        results.sort(
            key=lambda item: (
                -item["bm25_score"],
                -item["evidence_count"],
                item["recipe_id"],
            )
        )

        results = results[:top_k]

        for rank, item in enumerate(results, start=1):
            item["rank"] = rank

        return results
