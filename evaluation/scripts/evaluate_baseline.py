import argparse
import json
from pathlib import Path
from statistics import mean

from baseline_retrieval import (
    BaselineRetriever,
    CORPUS_PATH,
    tokenize
)


ROOT = Path(__file__).resolve().parents[2]
TOP_K = 5


def recall_at_k(retrieved_ids, relevant_ids, k=5):
    relevant = set(map(str, relevant_ids))

    if not relevant:
        return None

    retrieved = set(map(str, retrieved_ids[:k]))

    return len(retrieved & relevant) / len(relevant)


def evaluate(retriever, queries, search_method):
    records = []

    for query in queries:
        results = search_method(
            query["query_text"],
            top_k=TOP_K
        )

        retrieved_ids = [
            item["recipe_id"]
            for item in results
        ]

        recall = recall_at_k(
            retrieved_ids,
            query["relevant_recipe_ids"],
            TOP_K
        )

        records.append({
            "query_id": query["query_id"],
            "query_type": query["query_type"],
            "query_text": query["query_text"],
            "relevant_recipe_ids": (
                query["relevant_recipe_ids"]
            ),
            "top_5": results,
            "recall_at_5": recall
        })

    valid_scores = [
        item["recall_at_5"]
        for item in records
        if item["recall_at_5"] is not None
    ]

    return {
        "total_queries": len(queries),
        "evaluated_queries": len(valid_scores),
        "unsupported_queries": (
            len(queries) - len(valid_scores)
        ),
        "mean_recall_at_5": (
            mean(valid_scores)
            if valid_scores else None
        ),
        "per_query_results": records
    }


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument("--queries", required=True)
    parser.add_argument("--output", required=True)

    args = parser.parse_args()

    recipes = json.loads(
        CORPUS_PATH.read_text(encoding="utf-8")
    )

    queries = json.loads(
        Path(args.queries).read_text(encoding="utf-8")
    )

    if len(queries) != 50:
        raise ValueError(
            "Official evaluation requires 50 queries"
        )

    recipe_ids = {
        str(recipe["source_row_id"])
        for recipe in recipes
    }

    query_ids = set()

    for query in queries:
        query_id = query["query_id"]

        if query_id in query_ids:
            raise ValueError(
                f"Duplicate query ID: {query_id}"
            )

        query_ids.add(query_id)

        if not tokenize(query["query_text"]):
            raise ValueError(
                f"Invalid query: {query_id}"
            )

        relevant = set(
            map(str, query["relevant_recipe_ids"])
        )

        if not relevant.issubset(recipe_ids):
            raise ValueError(
                f"Invalid recipe IDs: {query_id}"
            )

    retriever = BaselineRetriever(recipes)

    report = {
        "corpus_size": len(recipes),
        "top_k": TOP_K,
        "tfidf": evaluate(
            retriever,
            queries,
            retriever.search_tfidf
        ),
        "bm25": evaluate(
            retriever,
            queries,
            retriever.search_bm25
        )
    }

    output = Path(args.output)

    output.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    output.write_text(
        json.dumps(
            report,
            ensure_ascii=False,
            indent=2
        ),
        encoding="utf-8"
    )

    print("Corpus size:", len(recipes))
    print("Total queries:", len(queries))

    for method in ["tfidf", "bm25"]:
        print(
            method,
            "Recall@5:",
            report[method]["mean_recall_at_5"]
        )

    print("Results saved:", output)


if __name__ == "__main__":
    main()