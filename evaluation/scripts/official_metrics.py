from statistics import mean

from evaluate_baseline import recall_at_k


TOP_K = 5


def evaluate_query(query, results, elapsed):

    retrieved_ids = [
        str(item["recipe_id"])
        for item in results
    ]

    relevant_ids = set(
        map(str, query["relevant_recipe_ids"])
    )

    if len(retrieved_ids) > TOP_K:
        raise ValueError("Too many retrieved recipes")

    if len(retrieved_ids) != len(set(retrieved_ids)):
        raise ValueError("Duplicate retrieved recipes")

    matched_ids = set(retrieved_ids) & relevant_ids

    recall = recall_at_k(
        retrieved_ids,
        relevant_ids,
        k=TOP_K,
    )

    coverage = []
    feasibility = []

    if query["query_type"] == "ingredient_search":

        coverage = [
            float(item["coverage"])
            for item in results
            if item.get("coverage") is not None
        ]

        feasibility = [
            int(item["name_feasible"])
            for item in results
            if item.get("name_feasible") is not None
        ]

    return {
        "query_id": query["query_id"],
        "query_type": query["query_type"],
        "query_text": query["query_text"],
        "relevant_recipe_ids": sorted(relevant_ids),
        "retrieved_recipe_ids": retrieved_ids,
        "matched_relevant_ids": sorted(matched_ids),
        "relevant_count": len(relevant_ids),
        "retrieved_count": len(retrieved_ids),
        "recall_at_5": recall,
        "hit_at_5": (
            int(bool(matched_ids))
            if relevant_ids else None
        ),
        "coverage_values": coverage,
        "feasibility_values": feasibility,
        "retrieval_seconds": elapsed,
        "top_5": results,
    }


def summarize(records):

    supported = [
        row for row in records
        if row["recall_at_5"] is not None
    ]

    coverage = [
        value
        for row in records
        for value in row["coverage_values"]
    ]

    feasibility = [
        value
        for row in records
        for value in row["feasibility_values"]
    ]

    ingredient_queries = [
        row for row in records
        if row["query_type"] == "ingredient_search"
    ]

    successful_queries = sum(
        any(row["feasibility_values"])
        for row in ingredient_queries
    )

    return {
        "total_queries": len(records),

        "supported_queries": len(supported),

        "unsupported_queries": (
            len(records) - len(supported)
        ),

        "mean_recall_at_5": (
            mean(row["recall_at_5"] for row in supported)
            if supported else None
        ),

        "mean_hit_at_5": (
            mean(row["hit_at_5"] for row in supported)
            if supported else None
        ),

        "mean_coverage": (
            mean(coverage) if coverage else None
        ),

        "name_feasibility_rate": (
            mean(feasibility) if feasibility else None
        ),

        "ingredient_queries": len(ingredient_queries),

        "queries_with_feasible_recipe": successful_queries,

        "query_success_rate": (
            successful_queries / len(ingredient_queries)
            if ingredient_queries else None
        ),

        "mean_retrieval_seconds": (
            mean(row["retrieval_seconds"] for row in records)
            if records else None
        ),
    }


def compare_configurations(before, after):

    before_map = {
        row["query_id"]: row for row in before
    }

    after_map = {
        row["query_id"]: row for row in after
    }

    if set(before_map) != set(after_map):
        raise ValueError("Query ID mismatch")

    comparison = {
        "wins": [],
        "losses": [],
        "ties": [],
        "unsupported": [],
    }

    for query_id, old in before_map.items():

        new = after_map[query_id]

        if (
            old["relevant_recipe_ids"]
            != new["relevant_recipe_ids"]
        ):
            raise ValueError("Relevance label mismatch")

        a = old["recall_at_5"]
        b = new["recall_at_5"]

        case = {
            "query_id": query_id,
            "before": a,
            "after": b,
            "before_top5": old["retrieved_recipe_ids"],
            "after_top5": new["retrieved_recipe_ids"],
            "delta": (
                b - a
                if a is not None and b is not None
                else None
            ),
        }

        if a is None or b is None:
            comparison["unsupported"].append(case)

        elif b > a:
            comparison["wins"].append(case)

        elif b < a:
            comparison["losses"].append(case)

        else:
            comparison["ties"].append(case)

    return comparison
