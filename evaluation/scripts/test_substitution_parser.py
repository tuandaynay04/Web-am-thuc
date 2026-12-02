import unittest

from substitution_parser import (
    extract_substitution_evidence_v3,
)


class TestSubstitutionParser(unittest.TestCase):

    def check(self, text, a, b=None):
        return extract_substitution_evidence_v3(
            {"ingredients": [text]},
            a,
            b,
        )

    def test_simple_alternative(self):
        text = "honey or maple syrup"

        self.assertEqual(
            self.check(text, "honey", "maple syrup"),
            [text],
        )

    def test_different_quantities(self):
        text = "2 Tbsp. lemon juice or 1 tsp. vinegar"

        self.assertEqual(
            self.check(text, "lemon juice", "vinegar"),
            [text],
        )

    def test_shared_suffix_flour(self):
        text = "2 cups rye or wheat flour"

        self.assertEqual(
            self.check(text, "rye flour", "wheat flour"),
            [text],
        )

    def test_shared_suffix_cheese(self):
        text = "1 cup shredded Gouda or Edam cheese"

        self.assertEqual(
            self.check(text, "Gouda cheese", "Edam cheese"),
            [text],
        )

    def test_open_question(self):
        text = "olive oil or sunflower oil"

        self.assertEqual(
            self.check(text, "olive oil"),
            [text],
        )

    def test_reverse_order(self):
        text = "honey or maple syrup"

        self.assertEqual(
            self.check(text, "maple syrup", "honey"),
            [text],
        )

    def test_no_evidence(self):
        self.assertEqual(
            self.check(
                "1 cup rice",
                "rice",
                "potatoes",
            ),
            [],
        )

    def test_cooccurrence(self):
        recipe = {
            "ingredients": [
                "1 cup honey",
                "1 cup maple syrup",
            ]
        }

        self.assertEqual(
            extract_substitution_evidence_v3(
                recipe,
                "honey",
                "maple syrup",
            ),
            [],
        )

    def test_same_ingredient(self):
        self.assertEqual(
            self.check(
                "honey or maple syrup",
                "honey",
                "honey",
            ),
            [],
        )

    def test_preserve_original_evidence(self):
        text = "2 Tbsp. Honey OR 1 Tbsp. Maple Syrup"

        self.assertEqual(
            self.check(text, "honey", "maple syrup"),
            [text],
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
