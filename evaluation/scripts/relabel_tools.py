"""Công cụ cho bộ nhãn relabel_v2 (N001–N050).

  agree    A.csv B.csv              -> Cohen's kappa + disagreements.csv (cột final_label để trống)
  freeze   A.csv B.csv --resolved R -> qrels.json khoá (nhãn chung + nhãn đã chốt cho cặp bất đồng)
  evaluate --labels X.csv | --qrels Y.json --tag T
                                    -> Recall@5 / Hit@5 cho TFIDF, C1, C2, C3 trên Top 5 đã chạy lại

Nhãn: 1 = liên quan, 0 = không liên quan. Mọi cặp trong pool phải có nhãn.
"""

import argparse
import csv
import json
import hashlib
import random
from pathlib import Path
from statistics import mean
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "evaluation/queries/ai_assisted/new_ingredient_queries/relabel_v2"
POOL = BASE / "candidate_pool.json"
RERUN = ROOT / "reports/2026-12-03/rerun_without_labels/rerun_results.json"
CONFIGS = ["TFIDF", "C1", "C2", "C3"]
TOP_K = 5


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def pool_pairs():
    pool = json.loads(POOL.read_text(encoding="utf-8"))
    return {(q["query_id"], c["recipe_id"]) for q in pool["results"] for c in q["candidates"]}


def read_sheet(path):
    """Đọc phiếu gán nhãn, trả về {(query_id, recipe_id): row}; dừng nếu thiếu/thừa cặp hoặc nhãn sai."""
    with Path(path).open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    sheet = {}
    for r in rows:
        key = (r["query_id"].strip(), r["recipe_id"].strip())
        if key in sheet:
            raise SystemExit(f"STOP: {path}: cặp trùng {key}")
        label = r["label"].strip()
        if label not in ("0", "1"):
            raise SystemExit(f"STOP: {path}: {r['pair_id']} nhãn '{label}' không hợp lệ (chỉ 0 hoặc 1)")
        sheet[key] = {**r, "label": int(label)}
    expected = pool_pairs()
    if set(sheet) != expected:
        raise SystemExit(f"STOP: {path}: thiếu {len(expected - set(sheet))} cặp, thừa {len(set(sheet) - expected)} cặp so với pool")
    return sheet


def cohen_kappa(a, b):
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    pa1, pb1 = sum(a) / n, sum(b) / n
    pe = pa1 * pb1 + (1 - pa1) * (1 - pb1)
    return po, (po - pe) / (1 - pe) if pe < 1 else 1.0


def cmd_agree(args):
    A, B = read_sheet(args.a), read_sheet(args.b)
    keys = sorted(A)
    po, kappa = cohen_kappa([A[k]["label"] for k in keys], [B[k]["label"] for k in keys])
    diff = [k for k in keys if A[k]["label"] != B[k]["label"]]
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    with (out / "disagreements.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["pair_id", "query_id", "pantry", "recipe_id", "recipe_title", "label_A", "label_B", "note_A", "note_B", "final_label", "resolution_note"])
        for k in diff:
            a, b = A[k], B[k]
            w.writerow([a["pair_id"], k[0], a["pantry"], k[1], a["recipe_title"], a["label"], b["label"], a["note"], b["note"], "", ""])
    report = {
        "created_at": datetime.now(timezone.utc).isoformat(),
        "sheets": {"A": {"path": str(args.a), "sha256": sha256(args.a)}, "B": {"path": str(args.b), "sha256": sha256(args.b)}},
        "pairs": len(keys),
        "relevant_A": sum(A[k]["label"] for k in keys),
        "relevant_B": sum(B[k]["label"] for k in keys),
        "observed_agreement": po,
        "cohen_kappa": kappa,
        "disagreements": len(diff),
    }
    (out / "agreement.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))


def cmd_freeze(args):
    A, B = read_sheet(args.a), read_sheet(args.b)
    with Path(args.resolved).open(encoding="utf-8-sig", newline="") as f:
        resolved = {(r["query_id"], r["recipe_id"]): r for r in csv.DictReader(f)}
    final = {}
    for k in sorted(A):
        if A[k]["label"] == B[k]["label"]:
            final[k] = A[k]["label"]
            continue
        r = resolved.get(k)
        if not r or r["final_label"].strip() not in ("0", "1"):
            raise SystemExit(f"STOP: cặp bất đồng {k} chưa có final_label")
        final[k] = int(r["final_label"])
    out = Path(args.out)
    if (out / "qrels.json").exists():
        raise SystemExit(f"STOP: {out / 'qrels.json'} đã khoá")
    out.mkdir(parents=True, exist_ok=True)
    write_qrels(final, out, "FROZEN_TWO_ANNOTATOR", {
        "sheet_A_sha256": sha256(args.a), "sheet_B_sha256": sha256(args.b), "resolved_sha256": sha256(args.resolved),
    })


def write_qrels(final, out, status, sources):
    qids = sorted({k[0] for k in pool_pairs()})
    qrels = {q: sorted((rid for (qq, rid), v in final.items() if qq == q and v == 1), key=int) for q in qids}
    (out / "qrels.json").write_text(json.dumps(qrels, indent=2), encoding="utf-8")
    meta = {
        "created_at": datetime.now(timezone.utc).isoformat(),
        "status": status,
        "pool_sha256": sha256(POOL),
        **sources,
        "judged_pairs": len(final),
        "relevant_pairs": sum(final.values()),
        "queries_with_relevant": sum(bool(v) for v in qrels.values()),
        "qrels_sha256": sha256(out / "qrels.json"),
    }
    (out / "qrels_metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(json.dumps(meta, indent=2))
    return qrels


def cmd_split(args):
    qids = sorted({k[0] for k in pool_pairs()})
    rng = random.Random(args.seed)
    shuffled = list(qids)
    rng.shuffle(shuffled)
    n_test = max(1, min(len(shuffled) - 1, round(len(shuffled) * args.test_ratio)))
    test_ids = sorted(shuffled[:n_test])
    dev_ids = sorted(shuffled[n_test:])
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "created_at": datetime.now(timezone.utc).isoformat(),
        "seed": args.seed,
        "test_ratio": args.test_ratio,
        "total_queries": len(qids),
        "dev_count": len(dev_ids),
        "test_count": len(test_ids),
        "dev_query_ids": dev_ids,
        "test_query_ids": test_ids,
    }
    out_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote fixed dev/test split ({len(dev_ids)} dev / {len(test_ids)} test) to {out_path}")


def cmd_evaluate(args):
    if args.labels:
        sheet = read_sheet(args.labels)
        qrels = {}
        for (q, rid), r in sheet.items():
            qrels.setdefault(q, [])
            if r["label"] == 1:
                qrels[q].append(rid)
        source = {"labels": str(args.labels), "labels_sha256": sha256(args.labels)}
    else:
        qrels = json.loads(Path(args.qrels).read_text(encoding="utf-8"))
        source = {"qrels": str(args.qrels), "qrels_sha256": sha256(args.qrels)}

    allowed_qids = None
    if args.split_file:
        split_data = json.loads(Path(args.split_file).read_text(encoding="utf-8"))
        key = f"{args.subset}_query_ids"
        allowed_qids = set(split_data[key])
        source["split_file"] = str(args.split_file)
        source["subset"] = args.subset

    rerun = json.loads(RERUN.read_text(encoding="utf-8"))
    judged = pool_pairs()
    eligible = sorted(
        q for q, rel in qrels.items()
        if rel and (allowed_qids is None or q in allowed_qids)
    )
    summary, per_query = {}, {}
    for cfg in CONFIGS:
        recalls, hits = [], []
        for row in rerun["records"][cfg]:
            q, top = row["query_id"], row["retrieved_recipe_ids"][:TOP_K]
            if allowed_qids is not None and q not in allowed_qids:
                continue
            assert all((q, rid) in judged for rid in top), f"{cfg} {q}: Top 5 có cặp chưa được gán nhãn"
            rel = set(qrels.get(q, []))
            if not rel:
                continue
            found = len(rel & set(top))
            recalls.append(found / len(rel))
            hits.append(int(found > 0))
            per_query.setdefault(q, {})[cfg] = round(found / len(rel), 4)
        summary[cfg] = {"recall_at_5": mean(recalls), "hit_at_5": mean(hits), "eligible_queries": len(recalls)}
    out = Path(args.out) / f"relabel_{args.tag}"
    out.mkdir(parents=True, exist_ok=True)
    result = {
        "created_at": datetime.now(timezone.utc).isoformat(),
        "tag": args.tag,
        **source,
        "rerun_results_sha256": sha256(RERUN),
        "relevant_pairs": sum(len(v) for v in qrels.values()),
        "eligible_queries": eligible,
        "queries_without_relevant": sorted(q for q, rel in qrels.items() if not rel),
        "summary": summary,
        "per_query_recall_at_5": per_query,
    }
    (out / "metrics.json").write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    with (out / "metrics_summary.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["metric"] + CONFIGS)
        for m in ["recall_at_5", "hit_at_5", "eligible_queries"]:
            w.writerow([m] + [round(summary[c][m], 4) for c in CONFIGS])
    print(f"Tag: {args.tag} | relevant pairs: {result['relevant_pairs']} | eligible queries: {len(eligible)}/50")
    print(f"{'metric':<18}" + "".join(f"{c:>9}" for c in CONFIGS))
    for m in ["recall_at_5", "hit_at_5"]:
        print(f"{m:<18}" + "".join(f"{summary[c][m]:>9.2%}" for c in CONFIGS))
    print("Output:", out)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("agree"); a.add_argument("a"); a.add_argument("b"); a.add_argument("--out", default=str(BASE / "agreement"))
    f = sub.add_parser("freeze"); f.add_argument("a"); f.add_argument("b"); f.add_argument("--resolved", required=True); f.add_argument("--out", default=str(BASE / "qrels_final"))
    s = sub.add_parser("split"); s.add_argument("--seed", type=int, default=20261203); s.add_argument("--test-ratio", type=float, default=0.6); s.add_argument("--out", default=str(BASE / "dev_test_split.json"))
    e = sub.add_parser("evaluate"); g = e.add_mutually_exclusive_group(required=True)
    g.add_argument("--labels"); g.add_argument("--qrels")
    e.add_argument("--split-file"); e.add_argument("--subset", choices=["dev", "test"], default="test")
    e.add_argument("--tag", required=True); e.add_argument("--out", default=str(ROOT / "reports/2026-12-03"))
    args = p.parse_args()
    {"agree": cmd_agree, "freeze": cmd_freeze, "split": cmd_split, "evaluate": cmd_evaluate}[args.cmd](args)


if __name__ == "__main__":
    main()
