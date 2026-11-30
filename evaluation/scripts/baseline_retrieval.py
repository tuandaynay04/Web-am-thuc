import argparse
import json
import re
from pathlib import Path

from rank_bm25 import BM25Okapi
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


ROOT = Path(__file__).resolve().parents[2]

CORPUS_PATH = (
    ROOT / "data/processed/recipenlg_canonical.json"
)

TOP_K = 5


def tokenize(text):
    return re.findall(
        r"[a-z0-9]+",
        text.lower()
    )


def build_document(recipe):
    ingredients = [
        item["canonical_name"]
        for item in recipe["normalized_ingredients"]
    ]

    return " ".join([
        recipe["title"],
        " ".join(ingredients),
        " ".join(recipe["directions"])
    ])


class BaselineRetriever:

    def __init__(self, recipes):
        self.recipes = recipes

        self.documents = [
            build_document(recipe)
            for recipe in recipes
        ]

        # TF-IDF
        self.vectorizer = TfidfVectorizer(
            tokenizer=tokenize,
            token_pattern=None,
            lowercase=False
        )

        self.tfidf_matrix = (
            self.vectorizer.fit_transform(
                self.documents
            )
        )

        # BM25
        tokenized_documents = [
            tokenize(document)
            for document in self.documents
        ]

        self.bm25 = BM25Okapi(
            tokenized_documents,
            k1=1.5,
            b=0.75
        )

    def rank(self, scores, top_k):
        indices = sorted(
            range(len(scores)),
            key=lambda i: (
                -float(scores[i]),
                str(self.recipes[i]["source_row_id"])
            )
        )[:top_k]

        results = []

        for rank, index in enumerate(indices, 1):
            recipe = self.recipes[index]

            results.append({
                "rank": rank,
                "recipe_id": recipe["source_row_id"],
                "title": recipe["title"],
                "score": float(scores[index])
            })

        return results

    def search_tfidf(self, query, top_k=TOP_K):
        query_vector = self.vectorizer.transform(
            [query]
        )

        scores = cosine_similarity(
            query_vector,
            self.tfidf_matrix
        ).ravel()

        return self.rank(scores, top_k)

    def search_bm25(self, query, top_k=TOP_K):
        tokens = tokenize(query)

        scores = self.bm25.get_scores(tokens)

        return self.rank(scores, top_k)


def print_results(method, results):
    print(f"\n===== {method} =====")

    for result in results:
        print(
            f'{result["rank"]}. '
            f'ID={result["recipe_id"]} | '
            f'{result["title"]} | '
            f'Score={result["score"]:.6f}'
        )


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--query",
        required=True,
        help="Search query"
    )

    args = parser.parse_args()

    if not tokenize(args.query):
        parser.error("Query must contain searchable tokens")

    recipes = json.loads(
        CORPUS_PATH.read_text(encoding="utf-8")
    )

    retriever = BaselineRetriever(recipes)

    print("===== BASELINE RETRIEVAL =====")
    print("Corpus size:", len(recipes))
    print("Query:", args.query)
    print("Top K:", TOP_K)

    print_results(
        "TF-IDF",
        retriever.search_tfidf(args.query)
    )

    print_results(
        "BM25",
        retriever.search_bm25(args.query)
    )


if __name__ == "__main__":
    main()