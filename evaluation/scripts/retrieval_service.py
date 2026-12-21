"""Dịch vụ HTTP nội bộ cho pipeline truy hồi lai (HybridRetriever + RAGPipelineV4 + Matching V2).

Khởi chạy từ thư mục gốc:
    source .venv/bin/activate
    python evaluation/scripts/retrieval_service.py --port 8000
"""

import argparse
import json
import threading
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from hybrid_retrieval import HybridRetriever
from ingredient_matching_v2 import match_ingredients_v2
from matching_retrieval import get_required_ingredients
from rag_pipeline_v4 import RAGPipelineV4

ROOT = Path(__file__).resolve().parents[2]
CORPUS_PATH = ROOT / "data/processed/recipenlg_canonical.json"

MAX_BODY_BYTES = 16 * 1024
MAX_INGREDIENTS = 30
MAX_INGREDIENT_LEN = 100
MAX_QUESTION_LEN = 500
MAX_CONCURRENT_REQUESTS = 4
SEMAPHORE_ACQUIRE_TIMEOUT = 2.0


class RequestValidationError(ValueError):
    """Lỗi dữ liệu đầu vào hợp lệ để trả về HTTP 400."""


class PayloadTooLargeError(ValueError):
    """Lỗi kích thước body vượt quá giới hạn để trả về HTTP 413."""


class RetrievalEngine:
    """Nạp corpus và giữ sẵn bộ truy hồi + Matching V2 trong bộ nhớ."""

    def __init__(self, corpus_path: Path = CORPUS_PATH):
        self.recipes = json.loads(corpus_path.read_text(encoding="utf-8"))
        self.recipe_map = {str(r["source_row_id"]): r for r in self.recipes}
        self.hybrid = HybridRetriever(self.recipes)
        self.rag = RAGPipelineV4(self.recipes, retriever=self.hybrid)

    def recommend(self, ingredients: list[str], question: str | None = None, top_k: int = 5) -> dict:
        if not isinstance(ingredients, list):
            raise RequestValidationError("ingredients must be a list of strings")
        if len(ingredients) > MAX_INGREDIENTS:
            raise RequestValidationError(f"At most {MAX_INGREDIENTS} ingredients are allowed")

        cleaned: list[str] = []
        for item in ingredients:
            if not isinstance(item, str):
                raise RequestValidationError("Each ingredient must be a string")
            trimmed = item.strip()
            if not trimmed:
                continue
            if len(trimmed) > MAX_INGREDIENT_LEN:
                raise RequestValidationError(
                    f"Ingredient length must not exceed {MAX_INGREDIENT_LEN} characters"
                )
            cleaned.append(trimmed)

        if question is not None:
            if not isinstance(question, str):
                raise RequestValidationError("question must be a string")
            if len(question.strip()) > MAX_QUESTION_LEN:
                raise RequestValidationError(
                    f"question length must not exceed {MAX_QUESTION_LEN} characters"
                )

        if not cleaned and (not question or not question.strip()):
            raise RequestValidationError("At least one ingredient or a question is required")

        try:
            top_k_int = int(top_k)
        except (TypeError, ValueError) as exc:
            raise RequestValidationError("top_k must be an integer") from exc
        top_k = max(1, min(top_k_int, 20))

        q_text = (
            question.strip()
            if isinstance(question, str) and question.strip()
            else f"Find recipes using these available ingredients: {', '.join(cleaned)}."
        )

        rag_res = self.rag.ask(
            question=q_text,
            query_type="ingredient_search",
            ingredients=cleaned,
            top_k=top_k,
        )

        enriched = []
        for item in rag_res["retrieved_recipes"]:
            rid = str(item["recipe_id"])
            recipe = self.recipe_map[rid]
            required = get_required_ingredients(recipe)
            ev = match_ingredients_v2(cleaned, required)
            enriched.append({
                "rank": item["rank"],
                "recipe_id": rid,
                "title": recipe["title"],
                "score": item.get("score"),
                "rrf_score": item.get("rrf_score"),
                "coverage": ev["coverage"],
                "matched_ingredients": ev["matched_ingredients"],
                "missing_ingredients": ev["missing_ingredients"],
                "name_feasible": ev["name_feasible"],
                "matching_version": "v2",
                "directions": recipe.get("directions", []),
            })

        return {
            "query": q_text,
            "ingredients": cleaned,
            "retrieval_method": rag_res["retrieval_method"],
            "matching_version": "v2",
            "answer_status": rag_res["answer_status"],
            "answer": rag_res["answer"],
            "retrieval_seconds": rag_res["retrieval_seconds"],
            "results": enriched,
        }


class BoundedThreadingHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 16


def parse_request_body(raw_headers, rfile) -> dict:
    raw_len = raw_headers.get("Content-Length")
    if raw_len is None:
        raise RequestValidationError("Missing Content-Length header")
    try:
        length = int(raw_len)
    except ValueError as exc:
        raise RequestValidationError("Invalid Content-Length header") from exc
    if length <= 0:
        raise RequestValidationError("Request body must not be empty")
    if length > MAX_BODY_BYTES:
        raise PayloadTooLargeError(f"Request body exceeds {MAX_BODY_BYTES} bytes")

    raw_bytes = rfile.read(length)
    try:
        body = json.loads(raw_bytes.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise RequestValidationError("Malformed JSON payload") from exc
    if not isinstance(body, dict):
        raise RequestValidationError("JSON body must be an object")
    return body


def make_handler(engine: RetrievalEngine, max_concurrent: int = MAX_CONCURRENT_REQUESTS):
    concurrency_gate = threading.BoundedSemaphore(max_concurrent)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format, *args):
            pass

        def _send_json(self, status: int, payload: dict):
            data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            if self.path == "/health":
                self._send_json(
                    HTTPStatus.OK,
                    {"status": "ok", "recipes": len(engine.recipes), "matching_version": "v2"},
                )
                return
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "not_found", "message": "Endpoint not found"})

        def do_POST(self):
            if self.path != "/recommend":
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "not_found", "message": "Endpoint not found"})
                return

            if not concurrency_gate.acquire(timeout=SEMAPHORE_ACQUIRE_TIMEOUT):
                self._send_json(
                    HTTPStatus.TOO_MANY_REQUESTS,
                    {"error": "rate_limited", "message": "Retrieval service is busy, please retry"},
                )
                return

            try:
                body = parse_request_body(self.headers, self.rfile)
                ingredients = body.get("ingredients") or []
                question = body.get("question")
                top_k = body.get("top_k", 5)
                result = engine.recommend(ingredients=ingredients, question=question, top_k=top_k)
                self._send_json(HTTPStatus.OK, result)
            except PayloadTooLargeError as exc:
                self._send_json(
                    HTTPStatus.REQUEST_ENTITY_TOO_LARGE,
                    {"error": "payload_too_large", "message": str(exc)},
                )
            except RequestValidationError as exc:
                self._send_json(
                    HTTPStatus.BAD_REQUEST,
                    {"error": "invalid_request", "message": str(exc)},
                )
            except Exception:
                self._send_json(
                    HTTPStatus.INTERNAL_SERVER_ERROR,
                    {"error": "internal_error", "message": "Internal retrieval error"},
                )
            finally:
                concurrency_gate.release()

    return Handler


def main():
    parser = argparse.ArgumentParser(description="Internal Python retrieval HTTP service")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()

    print("Initializing HybridRetriever & RAGPipelineV4 (Matching V2)...")
    engine = RetrievalEngine()
    server = BoundedThreadingHTTPServer((args.host, args.port), make_handler(engine))
    print(f"Retrieval service listening at http://{args.host}:{args.port} ({len(engine.recipes)} recipes)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
        server.server_close()


if __name__ == "__main__":
    main()
