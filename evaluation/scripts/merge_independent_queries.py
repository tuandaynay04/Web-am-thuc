"""Hợp nhất hai tệp 25 truy vấn do hai người lập độc lập thành bộ 50 truy vấn chuẩn hóa.

Cách dùng sau khi 2 người đã điền xong person_A_25.csv và person_B_25.csv:
    python evaluation/scripts/merge_independent_queries.py \
        --file-a evaluation/queries/official/templates/person_A_25.csv \
        --file-b evaluation/queries/official/templates/person_B_25.csv \
        --author-a "Ten_Nguoi_A" \
        --author-b "Ten_Nguoi_B"
"""

import argparse
import csv
import hashlib
import json
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OUT = ROOT / "evaluation/queries/official/ingredient_queries_50_unlabeled.json"


def normalize(value: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())


def parse_ingredients(raw: str, slot_id: str) -> list[str]:
    parts = [normalize(x) for x in raw.replace(",", ";").split(";") if x.strip()]
    if not parts:
        raise ValueError(f"{slot_id}: cột ingredients đang trống")
    if len(parts) != len(set(parts)):
        raise ValueError(f"{slot_id}: có nguyên liệu trùng lặp trong cùng câu ({parts})")
    return parts


def read_author_csv(path: Path, author_label: str) -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    if len(rows) != 25:
        raise ValueError(f"{path}: cần đúng 25 dòng, hiện có {len(rows)}")
    parsed = []
    for row in rows:
        slot = row["slot_id"].strip()
        ings = parse_ingredients(row.get("ingredients", ""), slot)
        parsed.append({
            "source_slot": slot,
            "author": author_label,
            "ingredients": ings,
            "note": row.get("note", "").strip(),
        })
    return parsed


def main():
    parser = argparse.ArgumentParser(description="Hợp nhất 2 tệp 25 truy vấn độc lập.")
    parser.add_argument("--file-a", required=True, type=Path)
    parser.add_argument("--file-b", required=True, type=Path)
    parser.add_argument("--author-a", required=True)
    parser.add_argument("--author-b", required=True)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()

    items = read_author_csv(args.file_a, args.author_a) + read_author_csv(args.file_b, args.author_b)

    seen_keys = {}
    duplicates = []
    for item in items:
        key = tuple(sorted(item["ingredients"]))
        if key in seen_keys:
            duplicates.append((seen_keys[key], item["source_slot"], key))
        else:
            seen_keys[key] = item["source_slot"]

    if duplicates:
        lines = [f"  - {a} trùng với {b}: {list(k)}" for a, b, k in duplicates]
        raise SystemExit("Phát hiện truy vấn trùng tập nguyên liệu, cần thay trước khi khóa:\n" + "\n".join(lines))

    queries = []
    for idx, item in enumerate(items, 1):
        qid = f"Q{idx:03d}"
        ings = item["ingredients"]
        queries.append({
            "query_id": qid,
            "query_type": "ingredient_search",
            "query_text": f"Find recipes using these available ingredients: {', '.join(ings)}.",
            "ingredients": ings,
            "author_slot": item["source_slot"],
            "author": item["author"],
            "independent_annotation": True,
            "review_status": "PENDING_LABELING",
            "relevant_recipe_ids": [],
        })

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(queries, indent=2, ensure_ascii=False), encoding="utf-8")
    digest = hashlib.sha256(args.out.read_bytes()).hexdigest()

    meta_path = args.out.with_name(args.out.stem + "_metadata.json")
    meta_path.write_text(json.dumps({
        "created_at": datetime.now(timezone.utc).isoformat(),
        "total_queries": len(queries),
        "authors": [args.author_a, args.author_b],
        "sha256": digest,
    }, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"Merged {len(queries)} unique queries -> {args.out}")
    print(f"SHA-256: {digest}")


if __name__ == "__main__":
    main()
