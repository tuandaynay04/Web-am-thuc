from baseline_retrieval import BaselineRetriever

recipes = [
    {
        "source_row_id": "test_1",
        "title": "Fried Egg",
        "normalized_ingredients": [
            {"canonical_name": "egg"},
            {"canonical_name": "oil"}
        ],
        "directions": ["Fry the egg"]
    },
    {
        "source_row_id": "test_2",
        "title": "Tomato Salad",
        "normalized_ingredients": [
            {"canonical_name": "tomato"}
        ],
        "directions": ["Slice the tomato"]
    },
    {
        "source_row_id": "test_3",
        "title": "Apple Pie",
        "normalized_ingredients": [
            {"canonical_name": "apple"}
        ],
        "directions": ["Bake the pie"]
    }
]

test_cases = [
    ("egg oil", "test_1"),
    ("tomato salad", "test_2"),
    ("apple pie", "test_3")
]

retriever = BaselineRetriever(recipes)

passed = 0
total = 0

print("===== BASELINE SMOKE TEST =====")
print("Dataset: Synthetic")
print("Corpus size:", len(recipes))

for method in [
    retriever.search_tfidf,
    retriever.search_bm25
]:
    print("\nMethod:", method.__name__)

    for query, expected_id in test_cases:
        total += 1

        results = method(query, top_k=3)
        actual_id = results[0]["recipe_id"]

        success = actual_id == expected_id

        if success:
            passed += 1

        print("\nQuery:", query)
        print("Expected:", expected_id)
        print("Actual:", actual_id)
        print("Status:", "PASS" if success else "FAIL")

        for result in results:
            print(result)

print("\n===== SUMMARY =====")
print("Total tests:", total)
print("Passed:", passed)
print("Failed:", total - passed)

assert passed == total, "Baseline tests failed"

print("PASS: All baseline smoke tests")