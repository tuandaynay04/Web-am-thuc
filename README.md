# Web-am-thuc

Hệ thống gợi ý công thức món ăn dựa trên nguyên liệu sẵn có, sử dụng kỹ thuật truy hồi thông tin.

Đồ án tốt nghiệp — Khoa Công nghệ Thông tin, Trường Đại học Thủy Lợi.
Sinh viên: Nguyễn Anh Tuấn (64HTTT4). GVHD: ThS. Tạ Chí Hiếu.

Người dùng nhập các nguyên liệu đang có; hệ thống truy hồi công thức phù hợp, trả về Top 5 món kèm nguyên liệu đã có và nguyên liệu còn thiếu, đồng thời trả lời dựa trên minh chứng truy hồi.

## Mục lục

1. [Kiến trúc và hiện trạng](#1-kiến-trúc-và-hiện-trạng)
2. [Cấu trúc thư mục](#2-cấu-trúc-thư-mục)
3. [Chạy ứng dụng web](#3-chạy-ứng-dụng-web)
4. [Dữ liệu](#4-dữ-liệu)
5. [Pipeline truy hồi và đánh giá](#5-pipeline-truy-hồi-và-đánh-giá)
6. [Kết quả thực nghiệm](#6-kết-quả-thực-nghiệm)
7. [Tái lập kết quả](#7-tái-lập-kết-quả)
8. [Giới hạn hiện tại và kế hoạch](#8-giới-hạn-hiện-tại-và-kế-hoạch)

## 1. Kiến trúc và hiện trạng

Kiến trúc monolith module hóa:

| Thành phần | Công nghệ | Vị trí |
|---|---|---|
| Giao diện | Next.js 16, React 19 | `apps/web` |
| API | NestJS 11, Swagger, JWT | `apps/api` |
| Cơ sở dữ liệu | PostgreSQL 17, Prisma ORM 7 | `apps/api/prisma`, `compose.yaml` |
| Truy hồi và đánh giá | Python 3.12, rank-bm25, Sentence-Transformers, ChromaDB | `evaluation/`, `scripts/` |

Các phân hệ web đã có: xác thực người dùng, quản lý công thức, quản lý nguyên liệu, danh mục, Bếp của tôi (pantry), yêu thích, đánh giá, quản trị.

Hiện trạng: ứng dụng web và pipeline truy hồi Python đang chạy tách biệt. Việc tích hợp pipeline vào API, đồng bộ cơ sở dữ liệu và kiểm thử đầu cuối thuộc mốc MVP 20/12/2026 (xem [mục 8](#8-giới-hạn-hiện-tại-và-kế-hoạch)).

## 2. Cấu trúc thư mục

```
apps/
  api/                 NestJS API (auth, recipes, ingredients, categories, pantry, favorites, reviews, users)
    prisma/            schema.prisma và migrations
  web/                 Next.js (trang chủ, recipes, pantry, favorites, admin, login, register)
scripts/               Chuẩn bị và chuẩn hóa dữ liệu RecipeNLG
evaluation/
  EVALUATION_PROTOCOL.md   Giao thức đánh giá
  corpus/                  Metadata, ghi chú giấy phép, checksum corpus
  scripts/                 Truy hồi (BM25, semantic, hybrid), trợ lý, đánh giá, demo, unit test
  requirements*.txt        Thư viện Python
reports/<ngày>/        Log và kết quả thực nghiệm theo ngày
data/                  Dữ liệu thô và đã xử lý (không commit, xem mục 4)
compose.yaml           PostgreSQL và Redis cho môi trường phát triển
```

## 3. Chạy ứng dụng web

Yêu cầu: Node.js 20+, pnpm 11, Docker.

### 3.1 Biến môi trường

Tạo tệp `.env` ở thư mục gốc (dùng cho `compose.yaml`):

```
POSTGRES_DB=web_am_thuc
POSTGRES_USER=<user>
POSTGRES_PASSWORD=<mật khẩu>
POSTGRES_PORT=5432
REDIS_PASSWORD=<mật khẩu>
REDIS_PORT=6379
```

Tạo tệp `apps/api/.env`:

```
DATABASE_URL=postgresql://<user>:<mật khẩu>@localhost:5432/web_am_thuc
JWT_ACCESS_SECRET=<chuỗi bí mật ngẫu nhiên>
API_PORT=3001
FRONTEND_URL=http://localhost:3000
```

Tùy chọn cho web (`apps/web/.env.local`), mặc định là `http://localhost:3001/api/v1`:

```
NEXT_PUBLIC_API_URL=http://localhost:3001/api/v1
```

Các tệp `.env` không được commit.

### 3.2 Khởi động

```bash
docker compose up -d
```

```bash
pnpm install
```

```bash
cd apps/api && pnpm exec prisma migrate deploy && cd ../..
```

```bash
pnpm dev:api
```

```bash
pnpm dev:web
```

- Web: http://localhost:3000
- API: http://localhost:3001/api/v1
- Swagger: http://localhost:3001/api/docs

### 3.3 Kiểm thử API

```bash
pnpm --filter api test
```

## 4. Dữ liệu

| Mục | Giá trị |
|---|---|
| Bộ dữ liệu | RecipeNLG (Poznań University of Technology) |
| Nguồn tải | Hugging Face `Mahimas/recipenlg`, revision `38412addeaba309879c96f3129c47cb2f3d53791`, tệp `RecipeNLG.csv` |
| Cách lấy mẫu | 1.000 công thức hợp lệ, duy nhất đầu tiên (tuần tự, không ngẫu nhiên) |
| Quy mô | 1.000 công thức / 7.467 lượt nguyên liệu; 2.652 → 2.512 tên nguyên liệu sau chuẩn hóa |
| Ngôn ngữ | Tiếng Anh |
| Điều khoản | Nghiên cứu và giáo dục phi thương mại — https://recipenlg.cs.put.poznan.pl/dataset |

Trạng thái giấy phép: điều khoản đã ghi nhận, quyền phân phối lại của bản mirror chưa được xác minh (`TERMS_DOCUMENTED_PERMISSION_PENDING`). Vì vậy thư mục `data/raw/` và `data/processed/` không được commit; chỉ commit metadata và checksum tại `evaluation/corpus/`. Chi tiết: [`evaluation/corpus/LICENSE_NOTES.md`](evaluation/corpus/LICENSE_NOTES.md), [`evaluation/corpus/metadata.json`](evaluation/corpus/metadata.json).

Quy trình tạo corpus (chạy từ thư mục gốc, sau khi đặt tệp mẫu vào `data/raw/recipenlg_sample.csv`):

```
data/raw/recipenlg_sample.csv
  └─ scripts/prepare_dataset.py         → data/processed/recipenlg_dataset.json
     └─ scripts/normalize_dataset.py    → data/processed/recipenlg_normalized.json
        └─ scripts/apply_ingredient_names.py → data/processed/recipenlg_canonical.json  (corpus v1.0)
```

Kiểm tra toàn vẹn:

```bash
sha256sum -c evaluation/corpus/checksums.sha256
```

## 5. Pipeline truy hồi và đánh giá

### 5.1 Ba cấu hình so sánh

| Cấu hình | Mô tả |
|---|---|
| C1 — BM25 + Coverage | BM25 (k1 = 1,5; b = 0,75) lấy Top 50, điểm thứ hạng chuẩn hóa 61/(60 + r) |
| C2 — Hybrid RRF + Coverage | Top 50 BM25 + Top 50 truy hồi ngữ nghĩa, gộp bằng Reciprocal Rank Fusion (k = 60), chuẩn hóa theo 2/61 |
| C3 — Hybrid + trợ lý trích xuất minh chứng | Dùng chung tầng truy hồi với C2, trích minh chứng và phản hồi bằng mẫu câu xác định; không gọi LLM |

C1 và C2 tái xếp hạng theo `0,6 × điểm truy hồi + 0,4 × coverage`.

- Coverage = |P ∩ R| / |R|, với P là tập nguyên liệu người dùng có, R là tập nguyên liệu bắt buộc của công thức (không tính nguyên liệu tùy chọn; R rỗng thì coverage = 0).
- Khả thi theo tên: R không rỗng và không thiếu nguyên liệu nào.
- Truy hồi ngữ nghĩa: `sentence-transformers/all-MiniLM-L6-v2` + ChromaDB (cosine), chia đoạn 200 từ, chồng lặp 30 từ, seed = 42.

Mã nguồn chính trong `evaluation/scripts/`: `baseline_retrieval.py`, `semantic_retrieval.py`, `hybrid_retrieval.py`, `matching_retrieval.py`, `ingredient_matching_v2.py`, `evidence_retrieval.py`, `rag_pipeline_v4.py`, `evaluate_new_query_draft.py`, `demo_new_query_live.py`.

### 5.2 Bộ truy vấn và nhãn

- 50 truy vấn tìm kiếm theo nguyên liệu N001–N050 (`ingredient_search`), lập với sự hỗ trợ của AI; không có tập nguyên liệu trùng sau chuẩn hóa.
- Pooling: 1.313 cặp ứng viên ban đầu + Top 10 của C1 và C2 → 1.806 cặp truy vấn – công thức.
- Nhãn dự thảo (ẩn thứ hạng, điểm và nguồn khi rà soát): 86 cặp liên quan, 1.720 cặp chưa chắc chắn. Trạng thái `FROZEN_EXPLORATORY_DRAFT`.

Giao thức đầy đủ: [`evaluation/EVALUATION_PROTOCOL.md`](evaluation/EVALUATION_PROTOCOL.md).

### 5.3 Cài môi trường Python

Thực nghiệm chạy trên Ubuntu 24.04 (WSL2), Python 3.12, PyTorch CPU.

```bash
python3.12 -m venv .venv
```

```bash
source .venv/bin/activate
```

```bash
pip install -r evaluation/requirements-lock.txt
```

`requirements-lock.txt` chứa phiên bản cố định của toàn bộ gói (gồm `torch==2.15.0+cpu`, `sentence-transformers==6.3.0`, `chromadb==1.5.9`, `rank-bm25==0.2.2`). Nếu pip không tìm thấy bản `+cpu` của torch, thêm `--extra-index-url https://download.pytorch.org/whl/cpu`.

### 5.4 Unit test

Chạy từ thư mục gốc, ví dụ:

```bash
python evaluation/scripts/test_metrics.py
```

```bash
python evaluation/scripts/test_hybrid.py
```

Các test khác: `test_baseline.py`, `test_matching.py`, `test_matching_retrieval.py`, `test_evidence.py`, `test_evidence_retrieval.py`, `test_rag_v4.py`, `test_substitution_parser.py`, `test_embedding_environment.py`. Log đã chạy nằm trong `reports/2026-12-01/logs/` và `reports/2026-12-02/logs/`.

## 6. Kết quả thực nghiệm

Kết quả thăm dò trên N001–N050, commit thực nghiệm `de49f18ad5e2069a66efa66887ed54474a144f80`. Recall@5 lấy trung bình macro trên 19 truy vấn có nhãn dương; Coverage, tỷ lệ khả thi và tỷ lệ chưa phán xét tính trên 250 lượt gợi ý mỗi cấu hình.

| Chỉ số | C1 | C2 | C3 |
|---|---:|---:|---:|
| Số truy vấn | 50 | 50 | 50 |
| Số truy vấn tính Recall@5 | 19 | 19 | 19 |
| Recall@5 | 51,03% | 43,45% | 43,45% |
| Hit@5 | 84,21% | 73,68% | 73,68% |
| Coverage | 20,52% | 17,63% | 17,63% |
| Tỷ lệ khả thi theo tên | 0% | 0% | 0% |
| Tỷ lệ Top 5 chưa có nhãn | 88,40% | 88,80% | 88,80% |
| Thời gian truy hồi trung bình | 5,70 ms | 54,79 ms | 50,54 ms |

Nhận xét:

- C1 cao hơn C2 khoảng 7,58 điểm phần trăm Recall@5. Trên 19 truy vấn: C2 tốt hơn ở 4, kém hơn ở 6, bằng nhau ở 9.
- C2 và C3 trả về cùng danh sách và thứ tự Top 5 trên cả 50 truy vấn vì dùng chung tầng truy hồi.
- Trợ lý: 49 truy vấn ở trạng thái `COMPUTED_FROM_INGREDIENTS`, 1 truy vấn `NO_SUPPORTED_EVIDENCE` (N004 – chickpeas).
- Ca thắng/thua tiêu biểu: N016 (C2 thắng, 25% → 75%), N029 và N045 (C2 làm rơi công thức mục tiêu khỏi Top 5).
- Bộ nhãn còn sơ bộ và khoảng 88% kết quả Top 5 chưa được phán xét, nên chưa đủ cơ sở khẳng định C1 ưu thế trong mọi trường hợp.

Tệp kết quả (thư mục `reports/2026-12-03/`):

| Tệp | Nội dung |
|---|---|
| `new_query_draft/new_query_draft_results.json` | 750 lượt gợi ý Top 5 và kết quả từng truy vấn |
| `new_query_draft/new_query_draft_summary.csv` | Bảng chỉ số ba cấu hình |
| `new_query_draft/new_query_rag_answer_review.csv` | Phản hồi và trạng thái của trợ lý |
| `final_evidence/` | Môi trường, phiên bản mã nguồn, checksum, log kiểm tra |
| `new_query_live_demo/` | Log demo Top-K trực tiếp |

## 7. Tái lập kết quả

Chạy từ thư mục gốc, sau khi đã tạo corpus (mục 4) và cài môi trường Python (mục 5.3):

```bash
source .venv/bin/activate
```

```bash
sha256sum -c reports/2026-12-03/final_evidence/source_checksums.sha256
```

```bash
sha256sum -c reports/2026-12-03/final_evidence/result_checksums.sha256
```

```bash
(cd evaluation/queries/ai_assisted/new_ingredient_queries/draft_qrels && sha256sum -c checksums.sha256)
```

```bash
python -u evaluation/scripts/evaluate_new_query_draft.py
```

Demo Top-K trực tiếp (commit `2a92913`):

```bash
python -u evaluation/scripts/demo_new_query_live.py
```

Khi chạy lại cần khớp: 50 truy vấn, 19 truy vấn có nhãn dương, 250 lượt mỗi cấu hình, các chỉ số và thứ tự ID trong Top 5. Thời gian đo có thể khác. Checksum kết quả cũ chỉ dùng kiểm tra toàn vẹn; tệp chạy lại không cần cùng hash vì có chứa thời gian đo.

SHA-256 các tệp cốt lõi:

| Tệp | SHA-256 |
|---|---|
| Corpus `recipenlg_canonical.json` | `196ee9ba05bc07c728d5fc00af25bd8524432adee6c2d1a3d29822ce8cc572d8` |
| Bộ truy vấn | `42758e8531c24bf070dcaea7db7d7410dd45f5ae8a072dd628f5d9be1caeb549` |
| Bộ nhãn `qrels.json` | `cbaea232ab5ea675ef6892fc2efb03e0ae3e7756c2240e6d1c2c24b01d6f4a0c` |

## 8. Giới hạn hiện tại và kế hoạch

Giới hạn:

- Bộ nhãn là dự thảo: 95,24% cặp ở trạng thái chưa chắc chắn, chưa có nhãn "không liên quan".
- Tỷ lệ khả thi theo tên bằng 0% ở cả ba cấu hình.
- Chương trình đánh giá vẫn dùng `ingredient_metrics` của `evaluate_pilot.py`; `ingredient_matching_v2.py` chưa được đưa vào đánh giá.
- Chưa tách tập truy vấn phát triển khỏi tập kiểm thử.
- Quyền phân phối lại của bản mirror RecipeNLG chưa được xác minh.
- Ứng dụng web chưa gọi pipeline truy hồi.

| Mốc | Công việc |
|---|---|
| 05/12/2026 | Nộp báo cáo tiến độ, kết quả so sánh và hồ sơ minh chứng |
| 06/12/2026 | Hoàn tất xác minh điều khoản dữ liệu hoặc chọn nguồn thay thế |
| 13/12/2026 | Hoàn thiện nhãn hai chiều, tách tập phát triển; kiểm thử đối sánh nguyên liệu V2; demo trên N001–N050 |
| 20/12/2026 (MVP) | Tích hợp pipeline truy hồi và trợ lý vào web, kiểm thử đầu cuối, chốt kết quả đánh giá |
