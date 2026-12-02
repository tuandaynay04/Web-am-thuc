import unittest

from substitution_parser import (
    normalize_name,
    extract_substitution_evidence_v3,
)


class TestSubstitutionQuantity(unittest.TestCase):

    def test_integer_quantity(self):
        self.assertEqual(
            normalize_name("2 cups flour"),
            "flour",
        )

    def test_fraction_quantity(self):
        self.assertEqual(
            normalize_name("1/2 c. flour"),
            "flour",
        )

    def test_mixed_quantity(self):
        self.assertEqual(
            normalize_name("3 1/2 c. flour"),
            "flour",
        )

    def test_integer_range(self):
        self.assertEqual(
            normalize_name("2 to 3 cups flour"),
            "flour",
        )

    def test_mixed_range(self):
        self.assertEqual(
            normalize_name(
                "3 to 3 1/2 c. unsifted all-purpose"
            ),
            "all-purpose",
        )

    def test_shared_suffix_with_range(self):
        original = (
            "3 to 3 1/2 c. unsifted "
            "all-purpose or bread flour"
        )

        recipe = {
            "ingredients": [original]
        }

        cases = [
            ("all-purpose flour",),
            ("bread flour",),
            ("all-purpose flour", "bread flour"),
            ("bread flour", "all-purpose flour"),
        ]

        for case in cases:
            with self.subTest(case=case):
                self.assertEqual(
                    extract_substitution_evidence_v3(
                        recipe,
                        *case,
                    ),
                    [original],
                )


if __name__ == "__main__":
    unittest.main(verbosity=2)
