import json
import time
from pathlib import Path

import torch
import chromadb

from sentence_transformers import SentenceTransformer


ROOT = Path(__file__).resolve().parents[2]

CORPUS_PATH = (
    ROOT / "data/processed/recipenlg_canonical.json"
)

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

MODEL_REVISION = (
    "1110a243fdf4706b3f48f1d95db1a4f5529b4d41"
)

CHUNK_SIZE = 200
CHUNK_OVERLAP = 30
BATCH_SIZE = 32


class SemanticRetriever:

    def __init__(self, recipes):

        torch.manual_seed(42)
        torch.set_num_threads(4)

        self.model = SentenceTransformer(
            MODEL_NAME,
            revision=MODEL_REVISION,
            device="cpu",
            trust_remote_code=False,
            local_files_only=True,
        )

        self.tokenizer = self.model.tokenizer

        self.recipes = {
            str(recipe["source_row_id"]): recipe
            for recipe in recipes
        }

        self.client = chromadb.EphemeralClient()

        self.collection = self.client.create_collection(
            name="recipe_semantic_v1",
            embedding_function=None,
            configuration={
                "hnsw": {
                    "space": "cosine"
                }
            },
        )

        self.build_index()

    def build_text(self, recipe):

        title = recipe["title"]

        ingredients = "; ".join(
            recipe.get("ingredients", [])
        )

        directions = " ".join(
            recipe.get("directions", [])
        )

        return (
            f"Recipe: {title}\n"
            f"Ingredients: {ingredients}\n"
            f"Directions: {directions}"
        )

    def split_text(self, text):

        tokens = self.tokenizer.encode(
            text,
            add_special_tokens=False,
            truncation=False,
            verbose=False,
        )

        if not tokens:
            return []

        chunks = []

        step = CHUNK_SIZE - CHUNK_OVERLAP

        for start in range(0, len(tokens), step):

            end = start + CHUNK_SIZE

            chunk_tokens = tokens[start:end]

            chunk = self.tokenizer.decode(
                chunk_tokens,
                skip_special_tokens=True,
            )

            encoded_chunk = self.tokenizer.encode(
                chunk,
                add_special_tokens=True,
                truncation=False,
                verbose=False,
            )

            if len(encoded_chunk) > self.model.max_seq_length:
                raise ValueError(
                    f"Chunk exceeds model limit: "
                    f"{len(encoded_chunk)} tokens"
                )

            chunks.append(chunk)

            if end >= len(tokens):
                break

        return chunks

    def build_index(self):

        documents = []
        ids = []
        metadatas = []

        for recipe_id, recipe in self.recipes.items():

            text = self.build_text(recipe)

            chunks = self.split_text(text)

            for index, chunk in enumerate(chunks):

                documents.append(chunk)

                ids.append(
                    f"{recipe_id}_{index}"
                )

                metadatas.append({
                    "recipe_id": recipe_id,
                    "chunk_index": index,
                })

        print("Recipes:", len(self.recipes))
        print("Total chunks:", len(documents))
        print("Building semantic index...")

        for start in range(
            0, len(documents), BATCH_SIZE
        ):

            end = start + BATCH_SIZE

            batch = documents[start:end]

            embeddings = self.model.encode(
                batch,
                batch_size=BATCH_SIZE,
                normalize_embeddings=True,
                convert_to_numpy=True,
                show_progress_bar=False,
            )

            self.collection.add(
                ids=ids[start:end],
                documents=batch,
                embeddings=embeddings.tolist(),
                metadatas=metadatas[start:end],
            )

        print(
            "Indexed chunks:",
            self.collection.count(),
        )

    def search(self, query, top_k=5):

        if top_k < 1:
            raise ValueError("Invalid top_k")

        if not query.strip():
            return []

        count = self.collection.count()

        if count == 0:
            return []

        query_vector = self.model.encode(
            [query],
            normalize_embeddings=True,
            convert_to_numpy=True,
            show_progress_bar=False,
        )

        candidate_k = min(
            max(top_k * 10, 50),
            count,
        )

        while True:

            raw = self.collection.query(
                query_embeddings=query_vector.tolist(),
                n_results=candidate_k,
                include=[
                    "metadatas",
                    "distances",
                ],
            )

            best = {}

            for metadata, distance in zip(
                raw["metadatas"][0],
                raw["distances"][0],
            ):

                recipe_id = metadata["recipe_id"]

                score = 1.0 - float(distance)

                if (
                    recipe_id not in best
                    or score > best[recipe_id]["score"]
                ):

                    best[recipe_id] = {
                        "recipe_id": recipe_id,
                        "title": self.recipes[
                            recipe_id
                        ]["title"],
                        "score": score,
                        "chunk_index": metadata[
                            "chunk_index"
                        ],
                    }

            if len(best) >= top_k or candidate_k == count:
                break

            candidate_k = min(
                candidate_k * 2,
                count,
            )

        results = sorted(
            best.values(),
            key=lambda item: (
                -item["score"],
                item["recipe_id"],
            ),
        )[:top_k]

        for rank, item in enumerate(results, 1):
            item["rank"] = rank

        return results


def main():

    start = time.perf_counter()

    with CORPUS_PATH.open(encoding="utf-8") as f:
        recipes = json.load(f)

    print("=" * 60)
    print("SEMANTIC RETRIEVAL")
    print("=" * 60)

    print("Model:", MODEL_NAME)
    print("Revision:", MODEL_REVISION)
    print("Device: CPU")
    print("Chunk size:", CHUNK_SIZE)
    print("Chunk overlap:", CHUNK_OVERLAP)
    print("Batch size:", BATCH_SIZE)

    retriever = SemanticRetriever(recipes)

    build_seconds = time.perf_counter() - start

    print(
        "Index build seconds:",
        round(build_seconds, 3),
    )

    queries = [
        "What can I cook with eggs, flour and milk?",
        "Can I use margarine instead of butter?",
        "Find a low calorie dessert.",
        "How do I make pancakes?",
    ]

    for query in queries:

        query_start = time.perf_counter()

        results = retriever.search(
            query,
            top_k=5,
        )

        elapsed = time.perf_counter() - query_start

        print("\n" + "=" * 60)
        print("Query:", query)
        print("Returned recipes:", len(results))

        print(json.dumps(
            results,
            ensure_ascii=False,
            indent=2,
        ))

        print(
            "Query seconds:",
            round(elapsed, 4),
        )

    print("\nSEMANTIC DEMO COMPLETED")


if __name__ == "__main__":
    main()
