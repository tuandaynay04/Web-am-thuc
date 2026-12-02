import json
import time

import torch

from rag_pipeline import RAGPipeline, FALLBACK
from semantic_retrieval import CORPUS_PATH

from evidence_extractor import (
    extract_ingredient_evidence,
    extract_nutrition_evidence,
    extract_cooking_evidence,
)


from substitution_parser import extract_substitution_evidence_v3


from evidence_retrieval import EvidenceRetriever


class RAGPipelineV4(RAGPipeline):

    def __init__(self, recipes, retriever=None):

        super().__init__(
            recipes,
            retriever=retriever,
        )

        self.evidence_retriever = EvidenceRetriever(
            recipes
        )


    def ask(
        self,
        question,
        query_type,
        ingredients=None,
        substitution_pair=None,
        top_k=5,
    ):

        if not question.strip():
            raise ValueError("Question cannot be empty")

        start = time.perf_counter()

        if query_type == "substitution":

            if (
                not isinstance(
                    substitution_pair, (list, tuple)
                )
                or len(substitution_pair) not in (1, 2)
                or not all(
                    isinstance(name, str) and name.strip()
                    for name in substitution_pair
                )
            ):
                raise ValueError(
                    "Provide one or two ingredient names"
                )

            results = self.evidence_retriever.search(
                question,
                *substitution_pair,
                top_k=top_k,
            )

            retrieval_method = "EVIDENCE_AWARE_BM25"

        else:

            results = self.retriever.search(
                query=question,
                ingredients=ingredients,
                top_k=top_k,
            )

            retrieval_method = "HYBRID_RRF"

        retrieval_seconds = time.perf_counter() - start

        evidence = []

        for item in results:

            recipe_id = str(item["recipe_id"])
            recipe = self.recipes[recipe_id]

            source = {
                "recipe_id": recipe_id,
                "title": recipe["title"],
                "source_url": recipe.get("link"),
                "retrieval_rank": item["rank"],
            }

            if query_type == "ingredient_search":

                data = extract_ingredient_evidence(
                    recipe, ingredients or []
                )

                if data["matched_ingredients"]:
                    evidence.append({
                        **source,
                        **data,
                    })

            elif query_type == "nutrition":

                data = extract_nutrition_evidence(recipe)

                if data:
                    evidence.append({
                        **source,
                        "statements": data,
                    })

            elif query_type == "substitution":

                if (
                    not substitution_pair
                    or len(substitution_pair) not in (1, 2)
                    or not all(
                        isinstance(name, str) and name.strip()
                        for name in substitution_pair
                    )
                ):
                    raise ValueError(
                        "Provide one or two ingredient names"
                    )

                data = extract_substitution_evidence_v3(
                    recipe,
                    *substitution_pair,
                )

                if data:
                    evidence.append({
                        **source,
                        "statements": data,
                    })

            elif query_type == "cooking_instruction":

                data = extract_cooking_evidence(recipe)

                if data:
                    evidence.append({
                        **source,
                        "statements": data,
                    })

            else:
                raise ValueError("Unsupported query type")

        answer = FALLBACK
        generated_answer = None
        generation_seconds = 0.0
        status = "NO_SUPPORTED_EVIDENCE"

        if evidence:

            if query_type == "ingredient_search":

                evidence.sort(
                    key=lambda x: (
                        -x["coverage"],
                        len(x["missing_ingredients"]),
                        x["retrieval_rank"],
                    )
                )

                lines = []

                for item in evidence:

                    missing = ", ".join(
                        item["missing_ingredients"]
                    ) or "None"

                    lines.append(
                        f"{item['title']} "
                        f"[Recipe {item['recipe_id']}]: "
                        f"coverage={item['coverage']:.1%}; "
                        f"missing ingredients: {missing}."
                    )

                answer = "\n".join(lines)
                status = "COMPUTED_FROM_INGREDIENTS"

            else:

                selected = evidence[0]

                context = "\n".join(
                    selected["statements"]
                )

                answer = (
                    f"{selected['title']} "
                    f"[Recipe {selected['recipe_id']}]:\n"
                    f"{context}"
                )

                status = "EXTRACTED_FROM_SOURCE"

                prompt = (
                    f"Context: {context}\n"
                    f"Question: {question}\n"
                    "Answer using only the context:"
                )

                if self.token_count(prompt) <= 512:

                    inputs = self.tokenizer(
                        prompt,
                        return_tensors="pt",
                        truncation=False,
                    )

                    generation_start = time.perf_counter()

                    with torch.inference_mode():

                        output = self.model.generate(
                            **inputs,
                            max_new_tokens=128,
                            do_sample=False,
                            num_beams=1,
                        )

                    generated_answer = self.tokenizer.decode(
                        output[0],
                        skip_special_tokens=True,
                    )

                    generation_seconds = (
                        time.perf_counter()
                        - generation_start
                    )

        return {
            "question": question,
            "query_type": query_type,
            "answer": answer,
            "answer_status": status,
            "generated_answer": generated_answer,
            "generation_verified": False,
            "retrieval_method": retrieval_method,
            "retrieved_recipes": results,
            "evidence": evidence,
            "retrieval_seconds": retrieval_seconds,
            "generation_seconds": generation_seconds,
        }


def main():

    with CORPUS_PATH.open(encoding="utf-8") as f:
        recipes = json.load(f)

    print("=" * 60)
    print("RAG V4 DEMO")
    print("=" * 60)

    pipeline = RAGPipelineV4(recipes)

    demos = [
        {
            "question": (
                "What can I cook with eggs, flour and milk?"
            ),
            "query_type": "ingredient_search",
            "ingredients": ["egg", "flour", "milk"],
        },
        {
            "question": (
                "Can I use margarine instead of butter?"
            ),
            "query_type": "substitution",
            "substitution_pair": ["margarine", "butter"],
        },
        {
            "question": "Find a low calorie dessert.",
            "query_type": "nutrition",
        },
        {
            "question": "How do I make pancakes?",
            "query_type": "cooking_instruction",
        },
    ]

    for demo in demos:

        result = pipeline.ask(**demo)

        print(json.dumps(
            result,
            ensure_ascii=False,
            indent=2,
        ))

    print("RAG V4 DEMO COMPLETED")


if __name__ == "__main__":
    main()
