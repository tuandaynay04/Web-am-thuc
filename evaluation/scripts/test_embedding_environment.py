import json
import time

import torch
import numpy as np
import chromadb

from huggingface_hub import model_info
from sentence_transformers import SentenceTransformer

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"


def main():

    start = time.perf_counter()

    torch.manual_seed(42)
    torch.set_num_threads(4)

    print("=" * 60)
    print("EMBEDDING ENVIRONMENT TEST")
    print("=" * 60)

    print("Model:", MODEL_NAME)
    print("Device: CPU")

    revision = model_info(MODEL_NAME).sha

    if not revision:
        raise RuntimeError("Cannot resolve model revision")

    print("Model revision:", revision)

    model = SentenceTransformer(
        MODEL_NAME,
        revision=revision,
        device="cpu",
        trust_remote_code=False,
    )

    texts = [
        "Pancakes made with eggs, flour and milk.",
        "A recipe for making pancakes.",
        "A computer network uses routers and switches.",
    ]

    embeddings = model.encode(
        texts,
        normalize_embeddings=True,
        convert_to_numpy=True,
        show_progress_bar=False,
    )

    print("Number of documents:", len(texts))
    print("Embedding shape:", embeddings.shape)
    print("Max sequence length:", model.max_seq_length)

    assert embeddings.shape == (3, 384)
    assert np.isfinite(embeddings).all()

    norms = np.linalg.norm(
        embeddings,
        axis=1,
    )

    assert np.allclose(norms, 1.0, atol=1e-5)

    print("Vector dimension: PASS")
    print("Finite values: PASS")
    print("L2 normalization: PASS")

    similar_score = float(
        embeddings[0] @ embeddings[1]
    )

    unrelated_score = float(
        embeddings[0] @ embeddings[2]
    )

    print("Related similarity:", similar_score)
    print("Unrelated similarity:", unrelated_score)

    assert similar_score > unrelated_score

    print("Semantic comparison: PASS")

    client = chromadb.EphemeralClient()

    collection = client.create_collection(
        name="embedding_environment_test",
        embedding_function=None,
        configuration={
            "hnsw": {
                "space": "cosine"
            }
        },
    )

    collection.add(
        ids=["doc_1", "doc_2", "doc_3"],
        documents=texts,
        embeddings=embeddings.tolist(),
    )

    query = "How can I make pancakes?"

    query_vector = model.encode(
        [query],
        normalize_embeddings=True,
        convert_to_numpy=True,
    )

    results = collection.query(
        query_embeddings=query_vector.tolist(),
        n_results=3,
        include=["documents", "distances"],
    )

    print("ChromaDB document count:", collection.count())
    print("Query:", query)

    assert collection.count() == 3

    assert results["ids"][0][0] in {
        "doc_1", "doc_2"
    }

    for rank, (doc_id, document, distance) in enumerate(
        zip(
            results["ids"][0],
            results["documents"][0],
            results["distances"][0],
        ),
        start=1,
    ):

        print(json.dumps({
            "rank": rank,
            "document_id": doc_id,
            "document": document,
            "cosine_distance": distance,
            "cosine_similarity": 1.0 - distance,
        }, ensure_ascii=False))

    print("ChromaDB retrieval: PASS")

    elapsed = time.perf_counter() - start

    print("Elapsed seconds:", round(elapsed, 3))
    print("OVERALL RESULT: PASS")


if __name__ == "__main__":
    main()
