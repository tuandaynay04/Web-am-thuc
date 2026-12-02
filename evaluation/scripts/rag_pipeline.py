import json
import time

import torch

from transformers import (
    AutoTokenizer,
    AutoModelForSeq2SeqLM,
)

from hybrid_retrieval import HybridRetriever
from semantic_retrieval import CORPUS_PATH


MODEL_NAME = "google/flan-t5-base"

MODEL_REVISION = (
    "7bcac572ce56db69c1ea7c8af255c5d7c9672fc2"
)

TOP_K = 5
MAX_INPUT_TOKENS = 512
MAX_NEW_TOKENS = 128

FALLBACK = "Insufficient information in the retrieved recipes."


class RAGPipeline:

    def __init__(self, recipes, retriever=None):

        torch.manual_seed(42)
        torch.set_num_threads(4)

        self.recipes = {
            str(recipe["source_row_id"]): recipe
            for recipe in recipes
        }

        self.retriever = (
            retriever
            if retriever is not None
            else HybridRetriever(recipes)
        )

        print("Loading generation model...")

        self.tokenizer = AutoTokenizer.from_pretrained(
            MODEL_NAME,
            revision=MODEL_REVISION,
            local_files_only=True,
            trust_remote_code=False,
        )

        self.model = AutoModelForSeq2SeqLM.from_pretrained(
            MODEL_NAME,
            revision=MODEL_REVISION,
            local_files_only=True,
            trust_remote_code=False,
        )

        self.model.to("cpu")
        self.model.eval()

    def token_count(self, text):

        return len(
            self.tokenizer.encode(
                text,
                add_special_tokens=True,
                truncation=False,
                verbose=False,
            )
        )

    def build_prompt(self, question, context):

        return (
            "Answer the question using only the recipe "
            "information provided below. "
            "Do not invent ingredients, quantities, "
            "substitutions or nutritional values. "
            "If the information is missing, answer: "
            f"{FALLBACK}\n\n"
            f"Question: {question}\n\n"
            f"Recipe information:\n{context}\n\n"
            "Answer:"
        )

    def build_context(self, question, results):

        sections = []
        sources = []

        if self.token_count(
            self.build_prompt(question, "")
        ) > MAX_INPUT_TOKENS:
            raise ValueError("Question exceeds token budget")

        for result in results:

            recipe_id = str(result["recipe_id"])
            recipe = self.recipes[recipe_id]

            ingredients = "; ".join(
                recipe.get("ingredients", [])
            )

            directions = " ".join(
                recipe.get("directions", [])
            )

            section = (
                f"Recipe ID: {recipe_id}\n"
                f"Title: {recipe['title']}\n"
                f"Ingredients: {ingredients}\n"
                f"Directions: {directions}\n"
            )

            proposed = "\n".join(
                sections + [section]
            )

            if self.token_count(
                self.build_prompt(question, proposed)
            ) > MAX_INPUT_TOKENS:
                continue

            sections.append(section)

            sources.append({
                "recipe_id": recipe_id,
                "title": recipe["title"],
                "source_url": recipe.get("link"),
                "retrieval_rank": result["rank"],
            })

        return "\n".join(sections), sources

    def ask(self, question, ingredients=None, top_k=TOP_K):

        if not question.strip():
            raise ValueError("Question cannot be empty")

        start = time.perf_counter()

        results = self.retriever.search(
            query=question,
            ingredients=ingredients,
            top_k=top_k,
        )

        retrieval_seconds = (
            time.perf_counter() - start
        )

        context, sources = self.build_context(
            question,
            results,
        )

        if not context:

            return {
                "question": question,
                "answer": FALLBACK,
                "retrieved_recipes": results,
                "context_sources": [],
                "answer_status": "NO_CONTEXT",
                "retrieval_seconds": retrieval_seconds,
                "generation_seconds": 0.0,
            }

        prompt = self.build_prompt(
            question,
            context,
        )

        inputs = self.tokenizer(
            prompt,
            return_tensors="pt",
            truncation=False,
        )

        input_tokens = inputs["input_ids"].shape[1]

        if input_tokens > MAX_INPUT_TOKENS:
            raise ValueError("Input exceeds token budget")

        generation_start = time.perf_counter()

        with torch.inference_mode():

            output = self.model.generate(
                **inputs,
                max_new_tokens=MAX_NEW_TOKENS,
                do_sample=False,
                num_beams=1,
            )

        answer = self.tokenizer.decode(
            output[0],
            skip_special_tokens=True,
        )

        generation_seconds = (
            time.perf_counter() - generation_start
        )

        return {
            "question": question,
            "answer": answer,
            "retrieved_recipes": results,
            "context_sources": sources,
            "context": context,
            "answer_status": "GENERATED_UNVERIFIED",
            "input_tokens": input_tokens,
            "retrieval_seconds": retrieval_seconds,
            "generation_seconds": generation_seconds,
        }


def main():

    with CORPUS_PATH.open(encoding="utf-8") as f:
        recipes = json.load(f)

    print("=" * 60)
    print("RAG PIPELINE DEMO")
    print("=" * 60)

    print("Corpus size:", len(recipes))
    print("Generation model:", MODEL_NAME)
    print("Model revision:", MODEL_REVISION)
    print("Max input tokens:", MAX_INPUT_TOKENS)
    print("Max new tokens:", MAX_NEW_TOKENS)

    pipeline = RAGPipeline(recipes)

    demos = [
        {
            "question": (
                "What can I cook with eggs, flour and milk?"
            ),
            "ingredients": [
                "egg", "flour", "milk"
            ],
        },
        {
            "question": (
                "Can I use margarine instead of butter?"
            ),
            "ingredients": None,
        },
        {
            "question": (
                "Find a low calorie dessert."
            ),
            "ingredients": None,
        },
        {
            "question": (
                "How do I make pancakes?"
            ),
            "ingredients": None,
        },
    ]

    for demo in demos:

        result = pipeline.ask(
            question=demo["question"],
            ingredients=demo["ingredients"],
        )

        print("\n" + "=" * 60)

        print(json.dumps(
            result,
            ensure_ascii=False,
            indent=2,
        ))

    print("\nRAG DEMO COMPLETED")


if __name__ == "__main__":
    main()
