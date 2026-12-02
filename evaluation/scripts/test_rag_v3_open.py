import json
import time

from rag_pipeline_v3 import RAGPipelineV3
from semantic_retrieval import CORPUS_PATH


def main():
    recipes = json.loads(
        CORPUS_PATH.read_text(encoding="utf-8")
    )

    print("=" * 60)
    print("RAG V3 OPEN SUBSTITUTION TEST")
    print("=" * 60)

    start = time.perf_counter()

    rag = RAGPipelineV3(recipes)

    print("Corpus size:", len(recipes))
    print(
        "Initialization seconds:",
        round(time.perf_counter() - start, 3),
    )

    cases = [
        {
            "id": "OPEN01",
            "question": "What can replace butter?",
            "ingredient": "butter",
        },
        {
            "id": "OPEN02",
            "question": "What can replace Swiss cheese?",
            "ingredient": "Swiss cheese",
        },
        {
            "id": "OPEN03",
            "question": "What can replace fresh dill?",
            "ingredient": "fresh dill",
        },
        {
            "id": "OPEN04",
            "question": "What can replace all-purpose flour?",
            "ingredient": "all-purpose flour",
        },
        {
            "id": "OPEN05",
            "question": "What can replace an unknown ingredient xyz?",
            "ingredient": "unknown ingredient xyz",
        },
    ]

    supported = 0
    unsupported = 0

    for case in cases:

        print("\n" + "=" * 60)
        print("Case:", case["id"])
        print("Question:", case["question"])
        print("Input ingredient:", case["ingredient"])

        result = rag.ask(
            question=case["question"],
            query_type="substitution",
            substitution_pair=(case["ingredient"],),
            top_k=5,
        )

        print("Answer:", result["answer"])
        print("Status:", result["answer_status"])

        print(
            "Evidence count:",
            len(result["evidence"]),
        )

        print(
            "Generated answer:",
            result["generated_answer"],
        )

        print(
            "Retrieval seconds:",
            round(result["retrieval_seconds"], 4),
        )

        print(
            "Generation seconds:",
            round(result["generation_seconds"], 4),
        )

        if result["evidence"]:
            supported += 1
        else:
            unsupported += 1

        if case["id"] == "OPEN05":
            assert not result["evidence"]
            print("Unknown ingredient rejection: PASS")

    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)

    print("Total cases:", len(cases))
    print("Supported cases:", supported)
    print("Unsupported cases:", unsupported)
    print("RAG V3 OPEN TEST COMPLETED")


if __name__ == "__main__":
    main()
