from evaluate_baseline import recall_at_k


test_cases = [
    ("Full recall", [1, 2, 3, 4, 5], [1, 2], 1.0),
    ("Partial recall", [1, 2, 3, 4, 5], [1, 6], 0.5),
    ("No match", [1, 2, 3, 4, 5], [6, 7], 0.0),
    ("Empty labels", [1, 2, 3, 4, 5], [], None),
    ("Duplicate IDs", [1, 1, 2, 3, 4], [1, 2], 1.0),
    ("Top K limit", [1, 2, 3, 4, 5, 6], [6], 0.0)
]

passed = 0

print("===== RECALL@5 UNIT TEST =====")

for name, retrieved, relevant, expected in test_cases:
    actual = recall_at_k(retrieved, relevant)

    success = actual == expected

    if success:
        passed += 1

    print(
        f"{name}: "
        f"expected={expected}, "
        f"actual={actual}, "
        f"{'PASS' if success else 'FAIL'}"
    )

print("\n===== SUMMARY =====")
print("Total:", len(test_cases))
print("Passed:", passed)
print("Failed:", len(test_cases) - passed)

assert passed == len(test_cases)

print("PASS: All metric tests")