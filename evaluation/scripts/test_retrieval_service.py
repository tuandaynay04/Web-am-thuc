import io
import json
import unittest
from pathlib import Path

from retrieval_service import (
    CORPUS_PATH,
    MAX_BODY_BYTES,
    MAX_INGREDIENTS,
    PayloadTooLargeError,
    RequestValidationError,
    RetrievalEngine,
    parse_request_body,
)


class TestRetrievalServiceSecurityAndV2(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if CORPUS_PATH.exists():
            cls.engine = RetrievalEngine(CORPUS_PATH)
        else:
            cls.engine = None

    def test_parse_request_body_rejects_oversized_and_malformed(self):
        with self.assertRaises(PayloadTooLargeError):
            parse_request_body({"Content-Length": str(MAX_BODY_BYTES + 1)}, io.BytesIO(b"{}"))

        with self.assertRaises(RequestValidationError):
            parse_request_body({"Content-Length": "abc"}, io.BytesIO(b"{}"))

        with self.assertRaises(RequestValidationError):
            parse_request_body({"Content-Length": "3"}, io.BytesIO(b"{bad"))

        parsed = parse_request_body({"Content-Length": "2"}, io.BytesIO(b"{}"))
        self.assertEqual(parsed, {})

    def test_recommend_input_limits_and_matching_v2(self):
        if self.engine is None:
            self.skipTest("Corpus file not present")

        with self.assertRaises(RequestValidationError):
            self.engine.recommend(["egg"] * (MAX_INGREDIENTS + 1))

        with self.assertRaises(RequestValidationError):
            self.engine.recommend(["x" * 101])

        with self.assertRaises(RequestValidationError):
            self.engine.recommend(["egg"], question="q" * 501)

        res = self.engine.recommend(["eggs", "flour", "milk"], top_k=3)
        self.assertEqual(res["matching_version"], "v2")
        self.assertEqual(len(res["results"]), 3)
        self.assertEqual(res["results"][0]["matching_version"], "v2")

    def test_n004_and_n050_regression(self):
        if self.engine is None:
            self.skipTest("Corpus file not present")

        n004 = self.engine.recommend(["chickpeas"], top_k=5)
        self.assertEqual(n004["answer_status"], "NO_SUPPORTED_EVIDENCE")

        n050 = self.engine.recommend(
            ["apple", "banana", "orange", "grapes", "yogurt", "honey", "walnuts"],
            top_k=5,
        )
        self.assertEqual(n050["answer_status"], "COMPUTED_FROM_INGREDIENTS")
        self.assertEqual(len(n050["results"]), 5)


if __name__ == "__main__":
    unittest.main()
