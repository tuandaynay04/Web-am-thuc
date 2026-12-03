"""Giao diện web cục bộ hỗ trợ hai người gán nhãn độc lập cho relabel_v2 (N001–N050).

Chạy từ thư mục gốc của dự án:
    python evaluation/scripts/label_ui.py
Mở trình duyệt tại http://127.0.0.1:8765 (hoặc dùng --port để đổi cổng).

Nguyên tắc tuân thủ LABELING_GUIDE.md:
- Chỉ đọc label_sheet_A.csv / label_sheet_B.csv (không đọc candidate_pool.json hay nhãn AI).
- Không sửa phiếu gốc; tự động lưu vào label_sheet_<A|B>_<ten>.csv theo đúng định dạng UTF-8 BOM.
- Không sửa các cột ngoài `label` và `note`.
"""

import argparse
import csv
import html
import json
import os
import re
import tempfile
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parents[2]
REL_DIR = ROOT / "evaluation/queries/ai_assisted/new_ingredient_queries/relabel_v2"
FIELDS = [
    "pair_id",
    "query_id",
    "pantry",
    "recipe_id",
    "recipe_title",
    "ingredients",
    "directions",
    "label",
    "note",
]


def sanitize_annotator_name(name: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_-]+", "_", name.strip())
    return cleaned.strip("_")


def sheet_paths(sheet: str, annotator: str) -> tuple[Path, Path]:
    if sheet not in ("A", "B"):
        raise ValueError("Phiếu phải là A hoặc B")
    safe_name = sanitize_annotator_name(annotator)
    if not safe_name:
        raise ValueError("Tên người gán nhãn không hợp lệ")
    src = REL_DIR / f"label_sheet_{sheet}.csv"
    dst = REL_DIR / f"label_sheet_{sheet}_{safe_name}.csv"
    return src, dst


def load_rows(sheet: str, annotator: str) -> tuple[Path, list[dict]]:
    src, dst = sheet_paths(sheet, annotator)
    active = dst if dst.exists() else src
    if not active.exists():
        raise FileNotFoundError(f"Không tìm thấy tệp {active}")
    with active.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    return dst, rows


def atomic_write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(
        prefix=".tmp_label_", suffix=".csv", dir=str(path.parent)
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=FIELDS)
            writer.writeheader()
            for r in rows:
                writer.writerow({k: r.get(k, "") for k in FIELDS})
        os.replace(tmp_name, path)
    except Exception:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise


HTML_PAGE = r"""<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Gán nhãn công thức (relabel_v2)</title>
<style>
  :root {
    --bg: #f7f5f0;
    --card: #ffffff;
    --ink: #1f2937;
    --muted: #6b7280;
    --border: #e5e0d5;
    --accent: #ea580c;
    --accent-soft: #fff7ed;
    --green: #15803d;
    --green-bg: #dcfce7;
    --red: #b91c1c;
    --red-bg: #fee2e2;
    --hit: #fef08a;
  }
  * { box-sizing: border-box; }
  body {
    margin: 0;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    background: var(--bg);
    color: var(--ink);
    line-height: 1.5;
  }
  .topbar {
    position: sticky; top: 0; z-index: 20;
    background: #fff; border-bottom: 1px solid var(--border);
    padding: 12px 20px;
    display: flex; flex-wrap: wrap; align-items: center; gap: 12px; justify-content: space-between;
  }
  .brand { font-weight: 700; font-size: 16px; color: var(--accent); }
  .controls { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; }
  input, select, button, textarea {
    font: inherit;
    border-radius: 8px;
    border: 1px solid var(--border);
    padding: 7px 11px;
    background: #fff;
  }
  button { cursor: pointer; font-weight: 600; transition: 0.15s; }
  button:hover { filter: brightness(0.97); }
  .btn-primary { background: var(--accent); color: #fff; border-color: var(--accent); }
  .btn-yes { background: var(--green-bg); color: var(--green); border-color: #86efac; padding: 10px 18px; }
  .btn-yes.active { background: var(--green); color: #fff; border-color: var(--green); }
  .btn-no { background: var(--red-bg); color: var(--red); border-color: #fca5a5; padding: 10px 18px; }
  .btn-no.active { background: var(--red); color: #fff; border-color: var(--red); }
  .btn-clear { background: #f3f4f6; color: var(--muted); padding: 10px 14px; }
  .wrap { max-width: 1120px; margin: 18px auto; padding: 0 16px 40px; }
  .status-bar {
    background: var(--card); border: 1px solid var(--border); border-radius: 12px;
    padding: 12px 16px; margin-bottom: 14px;
    display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 12px;
  }
  .progress-wrap { flex: 1; min-width: 240px; }
  .progress-track {
    height: 8px; background: #ede9df; border-radius: 999px; overflow: hidden; margin-top: 6px;
  }
  .progress-fill { height: 100%; background: var(--accent); width: 0%; transition: width 0.2s; }
  .grid { display: grid; grid-template-columns: 340px 1fr; gap: 16px; align-items: start; }
  @media (max-width: 860px) { .grid { grid-template-columns: 1fr; } }
  .card {
    background: var(--card); border: 1px solid var(--border); border-radius: 14px; padding: 18px;
  }
  .label-tag { font-size: 12px; font-weight: 700; text-transform: uppercase; color: var(--muted); letter-spacing: 0.04em; }
  .pantry-list { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 10px; }
  .chip {
    background: var(--accent-soft); color: #9a3412; border: 1px solid #fed7aa;
    border-radius: 999px; padding: 4px 11px; font-size: 14px; font-weight: 600;
  }
  .rules { margin-top: 16px; padding-top: 14px; border-top: 1px dashed var(--border); font-size: 13px; color: #374151; }
  .rules ul { padding-left: 18px; margin: 6px 0 0; }
  .rules li { margin-bottom: 4px; }
  .recipe-head { display: flex; flex-wrap: wrap; justify-content: space-between; gap: 8px; align-items: baseline; }
  .recipe-title { font-size: 22px; font-weight: 700; margin: 4px 0 12px; }
  .badge { font-size: 12px; padding: 3px 9px; border-radius: 999px; background: #f3f4f6; color: #374151; font-weight: 600; }
  .section-box { margin-top: 14px; }
  .ing-list, .dir-list { margin: 8px 0 0; padding-left: 20px; }
  .ing-list li, .dir-list li { margin-bottom: 5px; }
  mark { background: var(--hit); padding: 0 2px; border-radius: 3px; }
  .action-bar {
    margin-top: 18px; padding-top: 14px; border-top: 1px solid var(--border);
    display: flex; flex-wrap: wrap; gap: 10px; align-items: center; justify-content: space-between;
  }
  .note-row { margin-top: 12px; display: flex; gap: 8px; align-items: center; }
  .note-row input { flex: 1; }
  .kbd {
    font-family: ui-monospace, monospace; font-size: 12px; background: #f3f4f6;
    border: 1px solid #d1d5db; border-radius: 4px; padding: 1px 5px;
  }
  .save-msg { font-size: 13px; color: var(--green); font-weight: 600; }
  .empty-state { text-align: center; padding: 48px 20px; color: var(--muted); }
</style>
</head>
<body>
<header class="topbar">
  <div class="brand">Gán nhãn công thức (relabel_v2)</div>
  <div class="controls">
    <label>Phiếu:
      <select id="sheetSel">
        <option value="A">Phiếu A (label_sheet_A)</option>
        <option value="B">Phiếu B (label_sheet_B)</option>
      </select>
    </label>
    <input id="annotatorInput" type="text" placeholder="Tên người gán (vd: Tuan)" size="18">
    <button class="btn-primary" id="loadBtn">Mở phiếu</button>
    <button id="downloadBtn" disabled>Tải CSV</button>
  </div>
</header>

<main class="wrap">
  <div id="setupMsg" class="card empty-state">
    Chọn <strong>Phiếu A</strong> hoặc <strong>Phiếu B</strong> và nhập tên người gán nhãn rồi bấm <strong>Mở phiếu</strong>.<br>
    Dữ liệu tự động lưu vào tệp <code>label_sheet_&lt;A|B&gt;_&lt;tên&gt;.csv</code> sau mỗi lần bấm chọn.
  </div>

  <div id="workspace" style="display:none;">
    <div class="status-bar">
      <div class="progress-wrap">
        <div style="display:flex; justify-content:space-between; font-size:14px;">
          <span id="progressText">0 / 1224 cặp đã gán</span>
          <span id="saveFileText" style="color:var(--muted);"></span>
        </div>
        <div class="progress-track"><div class="progress-fill" id="progressFill"></div></div>
      </div>
      <div class="controls">
        <select id="queryFilter"></select>
        <select id="statusFilter">
          <option value="all">Tất cả</option>
          <option value="unlabeled">Chưa gán</option>
          <option value="1">Liên quan (1)</option>
          <option value="0">Không liên quan (0)</option>
        </select>
        <label style="font-size:13px; display:flex; align-items:center; gap:4px;">
          <input type="checkbox" id="autoNext" checked> Tự sang câu tiếp
        </label>
        <span class="save-msg" id="saveStatus"></span>
      </div>
    </div>

    <div id="cardArea" class="grid">
      <section class="card">
        <div class="label-tag">Nguyên liệu đang có (<span id="qidBadge"></span>)</div>
        <div class="pantry-list" id="pantryChips"></div>

        <div class="rules">
          <strong>Quy tắc gán nhanh (theo LABELING_GUIDE.md):</strong>
          <ul>
            <li><strong>1 – Liên quan:</strong> Món gợi ý hợp lý cho người đang có các nguyên liệu trên; nguyên liệu trong pantry đóng vai trò chính.</li>
            <li><strong>0 – Không liên quan:</strong> Chỉ trùng 1 gia vị/nguyên liệu phụ hoặc không phù hợp với tập nguyên liệu.</li>
            <li>Công thức <em>vẫn có thể liên quan</em> dù còn thiếu nguyên liệu bắt buộc khác.</li>
            <li>Không tự suy diễn nguyên liệu thay thế ngoài danh sách bên phải.</li>
          </ul>
          <div style="margin-top:8px; color:var(--muted);">
            Phím tắt: <span class="kbd">1</span> Liên quan · <span class="kbd">0</span> Không liên quan ·
            <span class="kbd">←</span>/<span class="kbd">→</span> Di chuyển · <span class="kbd">N</span> Ghi chú
          </div>
        </div>
      </section>

      <section class="card">
        <div class="recipe-head">
          <span class="badge" id="pairMeta"></span>
          <span class="badge" id="currentLabelBadge">Chưa gán</span>
        </div>
        <h2 class="recipe-title" id="recipeTitle"></h2>

        <div class="section-box">
          <div class="label-tag">Nguyên liệu của công thức</div>
          <ul class="ing-list" id="ingList"></ul>
        </div>

        <div class="section-box">
          <div class="label-tag">Các bước chế biến</div>
          <ol class="dir-list" id="dirList"></ol>
        </div>

        <div class="note-row">
          <span class="label-tag">Ghi chú:</span>
          <input id="noteInput" type="text" placeholder="Lý do nếu phân vân (tùy chọn)">
        </div>

        <div class="action-bar">
          <div style="display:flex; gap:10px; flex-wrap:wrap;">
            <button class="btn-yes" id="btnYes">1 — Liên quan</button>
            <button class="btn-no" id="btnNo">0 — Không liên quan</button>
            <button class="btn-clear" id="btnClear">Xóa nhãn</button>
          </div>
          <div style="display:flex; gap:8px;">
            <button id="prevBtn">← Trước</button>
            <button id="nextBtn">Tiếp →</button>
          </div>
        </div>
      </section>
    </div>

    <div id="emptyFilterMsg" class="card empty-state" style="display:none;">
      Không có cặp nào khớp bộ lọc hiện tại.
    </div>
  </div>
</main>

<script>
let allRows = [];
let filteredIdx = [];
let cursor = 0;
let activeSheet = "A";
let activeAnnotator = "";

const $ = (id) => document.getElementById(id);

function escapeHtml(str) {
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function highlightTerms(text, pantryTerms) {
  let out = escapeHtml(text);
  const terms = pantryTerms
    .map(t => t.trim())
    .filter(t => t.length >= 2)
    .sort((a, b) => b.length - a.length);
  if (!terms.length) return out;
  const escaped = terms.map(t => t.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"));
  const rx = new RegExp(`\\b(${escaped.join("|")})s?\\b`, "gi");
  return out.replace(rx, "<mark>$&</mark>");
}

function populateQueryFilter() {
  const qids = [...new Set(allRows.map(r => r.query_id))].sort();
  const sel = $("queryFilter");
  sel.innerHTML = `<option value="all">Tất cả truy vấn (${qids.length})</option>`;
  for (const qid of qids) {
    const sub = allRows.filter(r => r.query_id === qid);
    const done = sub.filter(r => r.label === "0" || r.label === "1").length;
    const opt = document.createElement("option");
    opt.value = qid;
    opt.textContent = `${qid} (${done}/${sub.length})`;
    sel.appendChild(opt);
  }
}

function refreshProgress() {
  const done = allRows.filter(r => r.label === "0" || r.label === "1").length;
  const rel = allRows.filter(r => r.label === "1").length;
  const pct = allRows.length ? Math.round((done / allRows.length) * 100) : 0;
  $("progressText").textContent = `${done} / ${allRows.length} cặp đã gán (${pct}% · Liên quan: ${rel})`;
  $("progressFill").style.width = `${pct}%`;

  const curQ = $("queryFilter").value;
  populateQueryFilter();
  $("queryFilter").value = curQ;
}

function applyFilter(keepPairId = null) {
  const qf = $("queryFilter").value;
  const sf = $("statusFilter").value;
  filteredIdx = [];
  allRows.forEach((r, i) => {
    if (qf !== "all" && r.query_id !== qf) return;
    if (sf === "unlabeled" && (r.label === "0" || r.label === "1")) return;
    if (sf === "1" && r.label !== "1") return;
    if (sf === "0" && r.label !== "0") return;
    filteredIdx.push(i);
  });
  if (keepPairId) {
    const pos = filteredIdx.findIndex(i => allRows[i].pair_id === keepPairId);
    cursor = pos >= 0 ? pos : 0;
  } else {
    const firstUnlabeled = filteredIdx.findIndex(i => allRows[i].label !== "0" && allRows[i].label !== "1");
    cursor = firstUnlabeled >= 0 ? firstUnlabeled : 0;
  }
  renderCard();
}

function renderCard() {
  if (!filteredIdx.length) {
    $("cardArea").style.display = "none";
    $("emptyFilterMsg").style.display = "block";
    return;
  }
  $("cardArea").style.display = "grid";
  $("emptyFilterMsg").style.display = "none";
  if (cursor < 0) cursor = 0;
  if (cursor >= filteredIdx.length) cursor = filteredIdx.length - 1;

  const row = allRows[filteredIdx[cursor]];
  const pantryTerms = row.pantry.split(";").map(s => s.trim()).filter(Boolean);

  $("qidBadge").textContent = row.query_id;
  $("pantryChips").innerHTML = pantryTerms.map(t => `<span class="chip">${escapeHtml(t)}</span>`).join("");
  $("pairMeta").textContent = `${row.pair_id} · Recipe #${row.recipe_id} · Mục ${cursor + 1}/${filteredIdx.length}`;
  $("recipeTitle").textContent = row.recipe_title;

  const badge = $("currentLabelBadge");
  $("btnYes").classList.toggle("active", row.label === "1");
  $("btnNo").classList.toggle("active", row.label === "0");
  if (row.label === "1") {
    badge.textContent = "Đã gán: 1 (Liên quan)";
    badge.style.background = "var(--green-bg)";
    badge.style.color = "var(--green)";
  } else if (row.label === "0") {
    badge.textContent = "Đã gán: 0 (Không liên quan)";
    badge.style.background = "var(--red-bg)";
    badge.style.color = "var(--red)";
  } else {
    badge.textContent = "Chưa gán";
    badge.style.background = "#f3f4f6";
    badge.style.color = "#374151";
  }

  const ings = row.ingredients.split("\n").filter(Boolean);
  $("ingList").innerHTML = ings.map(line => `<li>${highlightTerms(line, pantryTerms)}</li>`).join("");

  const dirs = row.directions.split("\n").filter(Boolean);
  $("dirList").innerHTML = dirs.map(line => `<li>${highlightTerms(line, pantryTerms)}</li>`).join("");

  $("noteInput").value = row.note || "";
}

async function saveRow(row, advance = false) {
  $("saveStatus").textContent = "Đang lưu...";
  const res = await fetch("/api/save", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      sheet: activeSheet,
      annotator: activeAnnotator,
      pair_id: row.pair_id,
      label: row.label,
      note: row.note,
    }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    $("saveStatus").textContent = "Lỗi lưu: " + (err.error || res.status);
    $("saveStatus").style.color = "var(--red)";
    return;
  }
  $("saveStatus").style.color = "var(--green)";
  $("saveStatus").textContent = "Đã lưu";
  refreshProgress();

  const keepId = advance ? null : row.pair_id;
  if ($("statusFilter").value === "unlabeled" && (row.label === "0" || row.label === "1")) {
    applyFilter(null);
    return;
  }
  if (advance && cursor < filteredIdx.length - 1) {
    cursor += 1;
  }
  renderCard();
}

function setLabel(val) {
  if (!filteredIdx.length) return;
  const row = allRows[filteredIdx[cursor]];
  row.label = val;
  row.note = $("noteInput").value.trim();
  const shouldAdvance = val !== "" && $("autoNext").checked;
  void saveRow(row, shouldAdvance);
}

$("loadBtn").addEventListener("click", async () => {
  const sheet = $("sheetSel").value;
  const annotator = $("annotatorInput").value.trim();
  if (!annotator) {
    alert("Vui lòng nhập tên người gán nhãn.");
    return;
  }
  const res = await fetch(`/api/load?sheet=${encodeURIComponent(sheet)}&annotator=${encodeURIComponent(annotator)}`);
  const data = await res.json();
  if (!res.ok) {
    alert(data.error || "Không thể mở phiếu");
    return;
  }
  activeSheet = sheet;
  activeAnnotator = annotator;
  allRows = data.rows;
  $("setupMsg").style.display = "none";
  $("workspace").style.display = "block";
  $("downloadBtn").disabled = false;
  $("saveFileText").textContent = data.filename;
  populateQueryFilter();
  refreshProgress();
  applyFilter();
});

$("downloadBtn").addEventListener("click", () => {
  window.location.href = `/api/download?sheet=${encodeURIComponent(activeSheet)}&annotator=${encodeURIComponent(activeAnnotator)}`;
});

$("queryFilter").addEventListener("change", () => applyFilter());
$("statusFilter").addEventListener("change", () => applyFilter());
$("btnYes").addEventListener("click", () => setLabel("1"));
$("btnNo").addEventListener("click", () => setLabel("0"));
$("btnClear").addEventListener("click", () => setLabel(""));
$("prevBtn").addEventListener("click", () => { if (cursor > 0) { cursor--; renderCard(); } });
$("nextBtn").addEventListener("click", () => { if (cursor < filteredIdx.length - 1) { cursor++; renderCard(); } });
$("noteInput").addEventListener("change", () => {
  if (!filteredIdx.length) return;
  const row = allRows[filteredIdx[cursor]];
  row.note = $("noteInput").value.trim();
  void saveRow(row, false);
});

document.addEventListener("keydown", (e) => {
  if ($("workspace").style.display === "none") return;
  if (document.activeElement === $("noteInput") || document.activeElement === $("annotatorInput")) {
    if (e.key === "Escape") document.activeElement.blur();
    return;
  }
  if (e.key === "1") { e.preventDefault(); setLabel("1"); }
  else if (e.key === "0") { e.preventDefault(); setLabel("0"); }
  else if (e.key === "ArrowLeft" || e.key === "k") { if (cursor > 0) { cursor--; renderCard(); } }
  else if (e.key === "ArrowRight" || e.key === "j") { if (cursor < filteredIdx.length - 1) { cursor++; renderCard(); } }
  else if (e.key === "n" || e.key === "N") { e.preventDefault(); $("noteInput").focus(); }
});
</script>
</body>
</html>
"""


class LabelHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def send_json(self, code: int, payload: dict):
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/":
            body = HTML_PAGE.encode("utf-8")
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        if parsed.path == "/api/load":
            qs = parse_qs(parsed.query)
            sheet = (qs.get("sheet") or [""])[0]
            annotator = (qs.get("annotator") or [""])[0]
            try:
                dst, rows = load_rows(sheet, annotator)
            except Exception as exc:
                self.send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
                return
            self.send_json(
                HTTPStatus.OK,
                {"filename": dst.name, "rows": rows},
            )
            return

        if parsed.path == "/api/download":
            qs = parse_qs(parsed.query)
            sheet = (qs.get("sheet") or [""])[0]
            annotator = (qs.get("annotator") or [""])[0]
            try:
                dst, rows = load_rows(sheet, annotator)
                if not dst.exists():
                    atomic_write_csv(dst, rows)
                data = dst.read_bytes()
            except Exception as exc:
                self.send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
                return
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "text/csv; charset=utf-8")
            self.send_header(
                "Content-Disposition",
                f'attachment; filename="{html.escape(dst.name)}"',
            )
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return

        self.send_error(HTTPStatus.NOT_FOUND)

    def do_POST(self):
        parsed = urlparse(self.path)
        if parsed.path != "/api/save":
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        length = int(self.headers.get("Content-Length") or "0")
        raw = self.rfile.read(length)
        try:
            payload = json.loads(raw.decode("utf-8"))
            sheet = payload.get("sheet", "")
            annotator = payload.get("annotator", "")
            pair_id = str(payload.get("pair_id", "")).strip()
            label = str(payload.get("label", "")).strip()
            note = str(payload.get("note", ""))
            if label not in ("", "0", "1"):
                raise ValueError("Nhãn chỉ được là 0, 1 hoặc rỗng")
            dst, rows = load_rows(sheet, annotator)
            updated = False
            for r in rows:
                if r["pair_id"] == pair_id:
                    r["label"] = label
                    r["note"] = note
                    updated = True
                    break
            if not updated:
                raise KeyError(f"Không tìm thấy {pair_id}")
            atomic_write_csv(dst, rows)
        except Exception as exc:
            self.send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
            return
        self.send_json(HTTPStatus.OK, {"ok": True, "file": dst.name})


def main():
    parser = argparse.ArgumentParser(
        description="Khởi chạy giao diện web cục bộ để gán nhãn relabel_v2."
    )
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument(
        "--no-browser",
        action="store_true",
        help="Không tự động mở trình duyệt.",
    )
    args = parser.parse_args()

    server = ThreadingHTTPServer((args.host, args.port), LabelHandler)
    url = f"http://{args.host}:{args.port}"
    print(f"Annotation UI running at {url}")
    print(f"Data directory: {REL_DIR}")
    print("Press Ctrl+C to stop.")
    if not args.no_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
        server.server_close()


if __name__ == "__main__":
    main()
