import json
import time

from baseline_retrieval import (
    BaselineRetriever,
    tokenize,
)

from matching_retrieval import (
    normalize_pantry,
    get_required_ingredients,
    calculate_coverage,
)

from semantic_retrieval import (
    SemanticRetriever,
    CORPUS_PATH,
)

RRF_K = 60
CANDIDATE_K = 50

RETRIEVAL_WEIGHT = 0.6
COVERAGE_WEIGHT = 0.4


def reciprocal_rank_fusion(
    rankings,
    k=RRF_K,
):
    if k <= 0:
        raise ValueError("k must be positive")

    scores = {}

    for ranking in rankings:

        seen = set()

        for rank, item in enumerate(ranking, 1):

            recipe_id = str(item["recipe_id"])

            if recipe_id in seen:
                continue

            seen.add(recipe_id)

            scores[recipe_id] = (
                scores.get(recipe_id, 0.0)
                + 1.0 / (k + rank)
            )

    return scores


class HybridRetriever:

    def __init__(self, recipes):

        self.recipes = {
            str(recipe["source_row_id"]): recipe
            for recipe in recipes
        }

        self.required = {
            recipe_id: get_required_ingredients(recipe)
            for recipe_id, recipe
            in self.recipes.items()
        }

        self.baseline = BaselineRetriever(recipes)
        self.semantic = SemanticRetriever(recipes)

    def search(
        self,
        query,
        ingredients=None,
        top_k=5,
        candidate_k=CANDIDATE_K,
    ):

        if top_k < 1:
            raise ValueError("Invalid top_k")

        if candidate_k < top_k:
            raise ValueError(
                "candidate_k must be >= top_k"
            )

        if not tokenize(query):
            return []

        pantry = normalize_pantry(
            ingredients or []
        )

        # 1. Lexical retrieval
        bm25_results = self.baseline.search_bm25(
            query,
            top_k=candidate_k,
        )

        # Exclude documents with no lexical overlap.
        query_tokens = set(tokenize(query))

        document_tokens = {
            str(recipe["source_row_id"]): set(
                tokenize(document)
            )
            for recipe, document in zip(
                self.baseline.recipes,
                self.baseline.documents,
            )
        }

        bm25_results = [
            item for item in bm25_results
            if query_tokens.intersection(
                document_tokens[
                    str(item["recipe_id"])
                ]
            )
        ]

        # 2. Semantic retrieval
        semantic_results = self.semantic.search(
            query,
            top_k=candidate_k,
        )

        # 3. Rank fusion
        fused = reciprocal_rank_fusion([
            bm25_results,
            semantic_results,
        ])

        bm25_map = {
            str(item["recipe_id"]): item
            for item in bm25_results
        }

        semantic_map = {
            str(item["recipe_id"]): item
            for item in semantic_results
        }

        theoretical_max = 2.0 / (RRF_K + 1)

        results = []

        # 4. Ingredient coverage reranking
        for recipe_id, rrf_score in fused.items():

            recipe = self.recipes[recipe_id]

            required = self.required[recipe_id]

            normalized_rrf = (
                rrf_score / theoretical_max
            )

            coverage = None
            matched = None
            missing = None
            feasible = None

            if pantry:

                matched = sorted(
                    pantry & required
                )

                missing = sorted(
                    required - pantry
                )

                coverage = calculate_coverage(
                    pantry,
                    required,
                )

                feasible = (
                    bool(required)
                    and len(missing) == 0
                )

                final_score = (
                    RETRIEVAL_WEIGHT
                    * normalized_rrf
                    + COVERAGE_WEIGHT
                    * coverage
                )

            else:

                final_score = normalized_rrf

            bm25_item = bm25_map.get(
                recipe_id, {}
            )

            semantic_item = semantic_map.get(
                recipe_id, {}
            )

            results.append({
                "recipe_id": recipe_id,
                "title": recipe["title"],
                "score": final_score,
                "rrf_score": rrf_score,
                "normalized_rrf": normalized_rrf,
                "bm25_rank": bm25_item.get("rank"),
                "bm25_score": bm25_item.get("score"),
                "semantic_rank": semantic_item.get("rank"),
                "semantic_score": semantic_item.get("score"),
                "coverage": coverage,
                "matched_ingredients": matched,
                "missing_ingredients": missing,
                "required_count": len(required),
                "name_feasible": feasible,
            })

        # 5. Final ranking
        results.sort(
            key=lambda item: (
                -item["score"],
                item["recipe_id"],
            )
        )

        results = results[:top_k]

        for rank, item in enumerate(results, 1):
            item["rank"] = rank

        return results


def main():

    with CORPUS_PATH.open(
        encoding="utf-8"
    ) as f:
        recipes = json.load(f)

    print("=" * 60)
    print("HYBRID RETRIEVAL")
    print("=" * 60)

    print("Corpus size:", len(recipes))
    print("RRF k:", RRF_K)
    print("Candidate K:", CANDIDATE_K)
    print("Retrieval weight:", RETRIEVAL_WEIGHT)
    print("Coverage weight:", COVERAGE_WEIGHT)

    start = time.perf_counter()

    retriever = HybridRetriever(recipes)

    print(
        "Initialization seconds:",
        round(time.perf_counter() - start, 3),
    )

    demos = [
        {
            "type": "ingredient_search",
            "query": (
                "What can I cook with eggs, "
                "flour and milk?"
            ),
            "ingredients": [
                "egg", "flour", "milk"
            ],
        },
        {
            "type": "substitution",
            "query": (
                "Can I use margarine "
                "instead of butter?"
            ),
            "ingredients": None,
        },
        {
            "type": "nutrition",
            "query": "Find a low calorie dessert.",
            "ingredients": None,
        },
        {
            "type": "cooking_instruction",
            "query": "How do I make pancakes?",
            "ingredients": None,
        },
    ]

    for demo in demos:

        start = time.perf_counter()

        results = retriever.search(
            query=demo["query"],
            ingredients=demo["ingredients"],
            top_k=5,
        )

        elapsed = time.perf_counter() - start

        print("\n" + "=" * 60)
        print("Query type:", demo["type"])
        print("Query:", demo["query"])
        print("Pantry:", demo["ingredients"])
        print("Returned recipes:", len(results))

        print(json.dumps(
            results,
            ensure_ascii=False,
            indent=2,
        ))

        if demo["ingredients"] and results:

            mean_coverage = sum(
                item["coverage"]
                for item in results
            ) / len(results)

            feasible_rate = sum(
                item["name_feasible"]
                for item in results
            ) / len(results)

            print(
                "Mean coverage:",
                round(mean_coverage, 6),
            )

            print(
                "Name feasibility rate:",
                round(feasible_rate, 6),
            )

        print(
            "Query seconds:",
            round(elapsed, 4),
        )

    print("\nHYBRID DEMO COMPLETED")


if __name__ == "__main__":
    main()
