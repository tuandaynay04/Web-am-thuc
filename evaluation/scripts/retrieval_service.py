"""Dịch vụ HTTP nội bộ cho pipeline truy hồi lai (HybridRetriever + RAGPipelineV4).

Khởi chạy từ thư mục gốc:
    source .venv/bin/activate
    python evaluation/scripts/retrieval_service.py --port 8000
"""

import argparse
import json
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from evidence_extractor import extract_ingredient_evidence
from hybrid_retrieval import HybridRetriever
from rag_pipeline_v4 import RAGPipelineV4

ROOT = Path(__file__).resolve().parents[2]
CORPUS_PATH = ROOT / "data/processed/recipenlg_canonical.json"


class RetrievalEngine:
    """Nạp corpus và giữ sẵn bộ truy hồi + trợ lý trích xuất minh chứng trong bộ nhớ."""

    def __init__(self, corpus_path: Path = CORPUS_PATH):
        self.recipes = json.loads(corpus_path.read_text(encoding="utf-8"))
        self.recipe_map = {str(r["source_row_id"]): r for r in self.recipes}
        self.hybrid = HybridRetriever(self.recipes)
        self.rag = RAGPipelineV4(self.recipes, retriever=self.hybrid)

    def recommend(self, ingredients: list[str], question: str | None = None, top_k: int = 5) -> dict:
        cleaned = [x.strip() for x in ingredients if isinstance(x, str) and x.strip()]
        if not cleaned and (not question or not question.strip()):
            raise ValueError("Cần cung cấp ít nhất một nguyên liệu hoặc câu hỏi")
        top_k = max(1, min(int(top_k), 20))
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
            ev = extract_ingredient_evidence(recipe, cleaned)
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
                "directions": recipe.get("directions", []),
            })

        return {
            "query": q_text,
            "ingredients": cleaned,
            "retrieval_method": rag_res["retrieval_method"],
            "answer_status": rag_res["answer_status"],
            "answer": rag_res["answer"],
            "retrieval_seconds": rag_res["retrieval_seconds"],
            "results": enriched,
        }


def make_handler(engine: RetrievalEngine):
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
                self._send_json(HTTPStatus.OK, {"status": "ok", "recipes": len(engine.recipes)})
                return
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Not found"})

        def do_POST(self):
            if self.path != "/recommend":
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "Not found"})
                return
            length = int(self.headers.get("Content-Length") or "0")
            try:
                body = json.loads(self.rfile.read(length).decode("utf-8"))
                ingredients = body.get("ingredients") or []
                question = body.get("question")
                top_k = body.get("top_k", 5)
                result = engine.recommend(ingredients=ingredients, question=question, top_k=top_k)
            except Exception as exc:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
                return
            self._send_json(HTTPStatus.OK, result)

    return Handler


def main():
    parser = argparse.ArgumentParser(description="Internal Python retrieval HTTP service")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()

    print("Initializing HybridRetriever & RAGPipelineV4...")
    engine = RetrievalEngine()
    server = ThreadingHTTPServer((args.host, args.port), make_handler(engine))
    print(f"Retrieval service listening at http://{args.host}:{args.port} ({len(engine.recipes)} recipes)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
        server.server_close()


if __name__ == "__main__":
    main()
