# BÁO CÁO TIẾN ĐỘ ĐỒ ÁN TỐT NGHIỆP — MỐC 05/12/2026

- **Sinh viên:** Nguyễn Anh Tuấn (`2251162199` — Lớp `64HTTT4`)
- **Đề tài:** Xây dựng hệ thống gợi ý công thức món ăn dựa trên nguyên liệu sẵn có sử dụng kỹ thuật truy hồi thông tin
- **Giảng viên hướng dẫn:** ThS. Tạ Chí Hiếu

---

## 1. Ngày báo cáo & Mã phiên bản (Commit / Tag)

- **Ngày thực hiện / tổng hợp số liệu:** `03/12/2026` (nộp cho mốc soát `05/12/2026`)
- **Commit gần nhất đã đẩy trước phiên cập nhật này:** `451759b` (`feat: add thesis documents, diagrams, and evaluation metrics reports`)
- **Ghi chú:** *[Chạy `git add` & `git commit` sau khi kiểm tra xong và điền mã commit/tag mới nhất vào dòng này trước khi gửi thầy]*

---

## 2. Lệnh và quy trình tái lập

Chạy từ thư mục gốc của kho mã nguồn sau khi đặt 1 MB đầu của `RecipeNLG.csv` (byte `0–1.048.575`) vào `data/raw/recipenlg_sample.csv`:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r evaluation/requirements-lock.txt

# 1. Tạo và chuẩn hóa corpus v1.0
python scripts/prepare_dataset.py
python scripts/normalize_dataset.py
python scripts/apply_ingredient_names.py
shasum -a 256 -c evaluation/corpus/checksums.sha256

# 2. Chạy đánh giá không nhãn, dựng pool, đánh giá theo nhãn AI và demo Top-5
python -u evaluation/scripts/rerun_new_query_unlabeled.py
python -u evaluation/scripts/prepare_relabel_pool.py
python evaluation/scripts/relabel_tools.py evaluate \
  --labels evaluation/queries/ai_assisted/new_ingredient_queries/relabel_v2/label_sheet_AI.csv \
  --tag ai_assisted
python -u evaluation/scripts/demo_top5_current.py

# 3. Chạy kiểm thử đơn vị và môi trường
python evaluation/scripts/test_embedding_environment.py
python evaluation/scripts/test_rag_v4.py
```

---

## 3. Môi trường thực nghiệm

- **Hệ điều hành:** macOS (Apple M1 Pro) — đối chiếu lại với môi trường chạy gốc Ubuntu 24.04 (WSL2)
- **Python & Thư viện:** Python `3.12.14`, PyTorch `2.15.0`, Sentence-Transformers `6.3.0`, Transformers `5.25.0`, ChromaDB `1.5.9`, `rank-bm25 0.2.2` (`evaluation/requirements-lock.txt`)
- **Mô hình embedding:** `sentence-transformers/all-MiniLM-L6-v2` (revision `1110a243fdf4706b3f48f1d95db1a4f5529b4d41`, 384 chiều, chạy CPU, `batch_size = 32`, `seed = 42`)
- **Web & CSDL (độc lập):** Next.js `16.3.0`, React `19.2.8`, NestJS `11`, PostgreSQL `17`, Prisma `7.9.1`

---

## 4. Số mẫu dữ liệu

- **Corpus (`v1.0`):** `1.000` công thức hợp lệ, duy nhất từ RecipeNLG; `7.467` lượt nguyên liệu; `2.652 → 2.512` tên nguyên liệu chuẩn hóa; tách thành `1.067` đoạn văn bản (`200` token, chồng lặp `30` token).
- **Bộ truy vấn:** `50` truy vấn tìm kiếm theo nguyên liệu `N001–N050` (`ingredient_search`: 5 câu 1–2 nguyên liệu, 25 câu 3–4, 10 câu 5–6, 10 câu ≥ 7).
- **Tập ứng viên & nhãn:** `1.224` cặp ứng viên (Top 10 từ 4 nguồn `MATCH`, `TFIDF`, `C1`, `C2`, 16–30 cặp/truy vấn). Nhãn AI (`label_sheet_AI.csv`): `323` liên quan (`26,39%`), `901` không liên quan (`73,61%`), `47/50` truy vấn có ít nhất 1 nhãn dương.

---

## 5. Kết quả thô

### 5.1 Chỉ số không phụ thuộc nhãn (`reports/2026-12-03/rerun_without_labels/rerun_summary.csv`)

| Chỉ số | TF-IDF | C1 (BM25 + Cov) | C2 (Hybrid RRF + Cov) | C3 (Hybrid + Trợ lý) |
|---|---:|---:|---:|---:|
| Số truy vấn / lượt gợi ý | 50 / 250 | 50 / 250 | 50 / 250 | 50 / 250 |
| Truy vấn trả về rỗng | 0 | 0 | 0 | 0 |
| Coverage trung bình | 13,52% | **20,52%** | 17,63% | 17,63% |
| Tỷ lệ khả thi theo tên | 0% | 0% | 0% | 0% |
| Thời gian truy hồi trung bình | 1,40 ms | 2,23 ms | 27,91 ms | 27,58 ms |

### 5.2 Chỉ số theo bộ nhãn AI `label_sheet_AI.csv` (`reports/2026-12-03/relabel_ai_assisted/metrics_summary.csv`)

| Chỉ số | TF-IDF | C1 | C2 | C3 |
|---|---:|---:|---:|---:|
| Số truy vấn tính Recall@5 | 47 | 47 | 47 | 47 |
| Recall@5 (macro) | 48,85% | 48,51% | **51,64%** | **51,64%** |
| Hit@5 | **93,62%** | 89,36% | 91,49% | 91,49% |

- **So sánh cặp thắng/thua (`C2` so với `C1` trên 47 truy vấn):** Thắng `17`, Thua `7`, Hòa `23`.
  - Ca thắng tiêu biểu: `N031` (`0% → 50%`, đưa `[741] Picnic Potato Salad` lên `#3`).
  - Ca thua tiêu biểu: `N018` (`100% → 0%`, `[40] Chicken Stew` rơi khỏi Top 5), `N022` (`100% → 0%`, `[623] Baked Pork Tenderloin` rơi khỏi Top 5).
- **Trợ lý `RAGPipelineV4` (`C3`):** `49/50` truy vấn ở trạng thái `COMPUTED_FROM_INGREDIENTS`, `1/50` truy vấn `NO_SUPPORTED_EVIDENCE` (`N004 – chickpeas`, trả về thông báo từ chối an toàn).
- **Demo Top-5 trực tiếp & Kiểm thử đơn vị:**
  - Log demo mới: `reports/2026-12-03/logs/demo_top5_current.log` (khớp 100% Top 5 đã lưu ở `rerun_results.json` trên `N016`, `N031`, `N018`, `N022`, `N004`).
  - Kiểm thử Python: **11/11** bộ kiểm thử đạt (gồm `test_embedding_environment.log`: `PASS` 4,381 s; `test_rag_v4.log`: `10/10` đạt 13,880 s).

---

## 6. Tiêu chí đạt / không đạt (tổng hợp đối chiếu đề cương)

Xem chi tiết tại `reports/2026-12-03/BANG_DOI_CHIEU_DE_CUONG.md`:
- **Đạt:** Pipeline tiền xử lý + checksum; cài đặt 4 cấu hình (`TF-IDF`, `C1`, `C2`, `C3`); chạy đo Recall@5, phân tích cả ca thua và log demo Top-5; 11/11 unit test Python; bỏ Redis khỏi `compose.yaml`; hoàn thành bản thảo Word 4 chương + giải trình cắt bỏ stack ở Chương 2.
- **Điều chỉnh / Đang hoàn tất:**
  - Bộ nhãn: đang dùng `label_sheet_AI.csv` làm 1 bên, chờ hoàn tất 1 lượt xác thực nhãn trên `label_sheet_A.csv` để tính Cohen's kappa theo trao đổi với GVHD ngày 03/12.
  - Bộ 50 câu: giữ tập `N001–N050` (`ingredient_search`), chờ xác nhận chốt từ GVHD.
  - Giấy phép dữ liệu: đã đối chiếu điều khoản RecipeNLG, chờ xác minh quyền phân phối lại của bản sao `Mahimas/recipenlg` (mốc 06/12).
- **Chưa đạt (thuộc mốc MVP 20/12):** Tích hợp Web–API–Pipeline Python end-to-end, gắn `JwtAuthGuard` cho endpoint gợi ý pantry, unit test/E2E NestJS, ảnh giao diện web thực tế và video demo.

---

## 7. Giới hạn hiện tại

1. Bộ nhãn hiện tại (`label_sheet_AI.csv`) mới do AI gán theo quy tắc định sẵn, chưa có lượt xác thực bổ sung từ người thực hiện để đo độ đồng thuận Cohen's kappa.
2. Bộ 50 truy vấn `N001–N050` được lập có hỗ trợ AI (`AI_ASSISTED`), chưa tách riêng tập phát triển và tập kiểm thử.
3. Chênh lệch Recall@5 giữa `C2` (`51,64%`), `TF-IDF` (`48,85%`) và `C1` (`48,51%`) dưới 3,2 điểm phần trăm, chưa đủ cơ sở khẳng định cấu hình nào ưu thế tuyệt đối.
4. Tỷ lệ khả thi theo tên bằng `0%` ở cả 4 cấu hình do thiếu chuẩn hóa triệt để các từ sơ chế và số lượng nguyên liệu công thức lớn hơn đầu vào; `ingredient_matching_v2.py` chưa nối vào đánh giá chính thức.
5. Corpus tiếng Anh chưa Việt hóa; quyền phân phối lại của bản sao `Mahimas/recipenlg` chưa xác minh.
6. Ứng dụng web (Next.js/NestJS) và pipeline truy hồi Python hiện vẫn chạy tách biệt.
