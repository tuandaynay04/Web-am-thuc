# Web-am-thuc

Hệ thống gợi ý công thức món ăn dựa trên nguyên liệu sẵn có, tích hợp kỹ thuật truy hồi thông tin lai (BM25 + Semantic RRF) và tổng hợp bằng chứng.

Đồ án tốt nghiệp — Khoa Công nghệ Thông tin, Trường Đại học Thủy Lợi.  
Sinh viên: **Nguyễn Anh Tuấn (64HTTT4)**. GVHD: **ThS. Tạ Chí Hiếu**.

Người dùng nhập các nguyên liệu đang có hoặc lấy trực tiếp từ **Bếp của tôi** (`/pantry`); hệ thống truy hồi công thức phù hợp, trả về **Top 5** món kèm tỷ lệ độ phủ (`coverage`), nguyên liệu đã có, nguyên liệu còn thiếu và phần tổng hợp chỉ dựa trên bằng chứng từ công thức (không gọi LLM bịa thông tin, không đưa ra khẳng định về an toàn thực phẩm).

## Mục lục

1. [Kiến trúc và hiện trạng](#1-kiến-trúc-và-hiện-trạng)
2. [Cấu trúc thư mục](#2-cấu-trúc-thư-mục)
3. [Hướng dẫn cài đặt và chạy toàn hệ thống (End-to-End)](#3-hướng-dẫn-cài-đặt-và-chạy-toàn-hệ-thống-end-to-end)
4. [Dữ liệu & Giấy phép](#4-dữ-liệu--giấy-phép)
5. [Pipeline truy hồi và đánh giá](#5-pipeline-truy-hồi-và-đánh-giá)
6. [Kết quả kiểm thử & Thực nghiệm](#6-kết-quả-kiểm-thử--thực-nghiệm)
7. [Tái lập kết quả](#7-tái-lập-kết-quả)
8. [Hạn chế hiện tại](#8-hạn-chế-hiện-tại)

## 1. Kiến trúc và hiện trạng

Hệ thống sử dụng kiến trúc gọn nhẹ gồm 4 thành phần chính:

| Thành phần | Công nghệ | Vị trí |
|---|---|---|
| Giao diện web | Next.js 16, React 19, Tailwind CSS | `apps/web` |
| Backend API | NestJS 11, Swagger, JWT (`JwtAuthGuard`, `RolesGuard`) | `apps/api` |
| Cơ sở dữ liệu | PostgreSQL 17, Prisma ORM 7 (9 bảng) | `apps/api/prisma`, `compose.yaml` |
| Dịch vụ truy hồi Python | Python 3.12, `rank-bm25`, `sentence-transformers` (`all-MiniLM-L6-v2`), ChromaDB | `evaluation/scripts/retrieval_service.py` |

Hệ thống đã tích hợp hoàn chỉnh **End-to-End**:
- Web (`apps/web`): `/`, `/recommend`, `/recipes/[slug]`, `/pantry`, `/favorites`, `/login`, `/register`, `/admin`, `/admin/recipes`, `/admin/categories`, `/admin/ingredients`, `/admin/users`.
- API (`apps/api`): bảo vệ nhánh cá nhân `/recipes/recommendations/by-pantry/me`, `/recipes/recommendations/by-pantry/me/hybrid` và `POST /recipes/recommendations/retrieve` bằng `JwtAuthGuard` + `RateLimitGuard`; gọi dịch vụ HTTP Python tại `RETRIEVAL_SERVICE_URL` (`http://127.0.0.1:8000`, tích hợp Matching V2) và ánh xạ `recipenlg-<id>` về bảng `recipes` trong PostgreSQL.

## 2. Cấu trúc thư mục

```text
apps/
  api/                 NestJS API (auth, recipes, ingredients, categories, pantry, favorites, reviews, users)
    prisma/            schema.prisma, migrations và seed.cjs
    test/              Kiểm thử tích hợp E2E (app.e2e-spec.ts, api-flow.e2e-spec.ts)
  web/                 Next.js App Router (/, /recommend, /recipes/[slug], /pantry, /favorites, /admin/*)
scripts/               Chuẩn bị và chuẩn hóa dữ liệu RecipeNLG
evaluation/
  EVALUATION_PROTOCOL.md   Giao thức đánh giá
  corpus/                  Metadata, ghi chú giấy phép (LICENSE_NOTES.md), checksum SHA-256
  queries/                 Bộ 50 truy vấn N001–N050 và bộ nhãn đánh giá
  scripts/                 Truy hồi, retrieval_service.py, matching V2, RAGPipelineV4, unit test Python
  requirements*.txt        Thư viện Python
reports/<ngày>/        Log kiểm thử và kết quả thực nghiệm theo ngày
evidence/              Ảnh chụp màn hình (Hình 3.1–3.7), kịch bản demo và video dự phòng
data/                  Dữ liệu thô và đã xử lý (không commit, xem mục 4)
compose.yaml           PostgreSQL 17 phục vụ phát triển cục bộ
```

## 3. Hướng dẫn cài đặt và chạy toàn hệ thống (End-to-End)

Yêu cầu: **Node.js 20+**, **pnpm 11**, **Docker** (Linux / Ubuntu WSL), **Python 3.12**.

### 3.1 Biến môi trường

1. Tạo tệp `.env` ở thư mục gốc (cho PostgreSQL trong `compose.yaml`):

```env
POSTGRES_DB=web_am_thuc
POSTGRES_USER=web_am_thuc
POSTGRES_PASSWORD=<mật khẩu>
POSTGRES_PORT=5432
```

2. Tạo tệp `apps/api/.env`:

```env
DATABASE_URL=postgresql://web_am_thuc:<mật khẩu>@localhost:5432/web_am_thuc
JWT_ACCESS_SECRET=<chuỗi bí mật ngẫu nhiên>
API_PORT=3001
FRONTEND_URL=http://localhost:3000
RETRIEVAL_SERVICE_URL=http://127.0.0.1:8000
```

3. Tạo tệp `apps/web/.env.local`:

```env
NEXT_PUBLIC_API_URL=http://localhost:3001/api/v1
```

*(Các tệp `.env*` đã được loại trừ trong `.gitignore` và không commit lên Git.)*

### 3.2 Cài đặt Python, Node & Nạp dữ liệu PostgreSQL

```bash
# 1. Cài môi trường Python (.venv)
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r evaluation/requirements-lock.txt

# 2. Khởi động PostgreSQL 17
docker compose up -d

# 3. Cài dependencies Node & build API để sinh mã Prisma Client
pnpm install
pnpm --filter api build

# 4. Chạy migration & seed 1.000 công thức RecipeNLG vào PostgreSQL
cd apps/api
npx prisma migrate deploy
npx prisma generate
node prisma/seed.cjs
cd ../..
```

Script `seed.cjs` không lưu cứng mật khẩu và không công bố thông tin đăng nhập mặc định. Khi chạy cục bộ lần đầu, khai báo `SEED_ADMIN_EMAIL`, `SEED_ADMIN_PASSWORD` (và tùy chọn `SEED_USER_EMAIL`, `SEED_USER_PASSWORD` để tạo kèm 6 nguyên liệu mẫu trong bếp) trong `apps/api/.env`.

### 3.3 Khởi chạy 3 dịch vụ (3 terminal riêng biệt)

1. **Dịch vụ truy hồi Python (cổng `8000`):**

```bash
.venv/bin/python evaluation/scripts/retrieval_service.py --host 127.0.0.1 --port 8000
```

2. **Backend API NestJS (cổng `3001`):**

```bash
pnpm --filter api build
cd apps/api && node dist/src/main.js
```

3. **Frontend Next.js (cổng `3000`):**

```bash
pnpm --filter web build
pnpm --filter web start
```

Địa chỉ truy cập:
- Giao diện Web: `http://localhost:3000` (Trang gợi ý: `http://localhost:3000/recommend`)
- API Backend: `http://localhost:3001/api/v1`
- Swagger UI: `http://localhost:3001/api/docs`
- Health Check Python Service: `http://127.0.0.1:8000/health`

### 3.4 Kiểm thử tự động

```bash
# Kiểm thử unit test + E2E cho NestJS API (cần PostgreSQL và dịch vụ Python đang chạy)
pnpm --filter api test
pnpm --filter api test:e2e

# Kiểm thử toàn vẹn corpus và 14 bộ unit test Python
shasum -a 256 -c evaluation/corpus/checksums.sha256
for f in evaluation/scripts/test_*.py; do .venv/bin/python -u "$f"; done
```

## 4. Dữ liệu & Giấy phép

| Mục | Giá trị |
|---|---|
| Bộ dữ liệu | RecipeNLG (Poznań University of Technology) |
| Nguồn tải | Hugging Face `Mahimas/recipenlg`, revision `38412addeaba309879c96f3129c47cb2f3d53791`, tệp `RecipeNLG.csv` |
| Cách lấy mẫu | 1.000 công thức hợp lệ, duy nhất đầu tiên (tuần tự) |
| Quy mô | 1.000 công thức / 7.467 lượt nguyên liệu; 2.652 → 2.512 tên nguyên liệu sau chuẩn hóa |
| Điều khoản | Nghiên cứu và giáo dục phi thương mại — https://recipenlg.cs.put.poznan.pl/dataset |

Trạng thái giấy phép: `NON_COMMERCIAL_ACADEMIC_LOCAL_ONLY` (lưu trữ và thực nghiệm cục bộ phục vụ học thuật, không phân phối lại `data/raw/` và `data/processed/` lên kho Git). Chi tiết xem tại [`evaluation/corpus/LICENSE_NOTES.md`](evaluation/corpus/LICENSE_NOTES.md) và [`evaluation/corpus/metadata.json`](evaluation/corpus/metadata.json).

## 5. Pipeline truy hồi và đánh giá

### 5.1 Ba cấu hình so sánh

| Cấu hình | Mô tả |
|---|---|
| C1 — BM25 + Coverage | BM25 (`k1 = 1,5`; `b = 0,75`) lấy Top 50, chuẩn hóa thứ hạng `61/(60 + r)` |
| C2 — Hybrid RRF + Coverage | Top 50 BM25 + Top 50 truy hồi ngữ nghĩa (`all-MiniLM-L6-v2` + ChromaDB), trộn Reciprocal Rank Fusion (`k = 60`), chuẩn hóa `2/61` |
| C3 — Hybrid + Trợ lý minh chứng | Dùng chung tầng truy hồi với C2 (`RAGPipelineV4`), trích xuất nguyên liệu khớp/thiếu và sinh câu trả lời theo mẫu xác định; không gọi LLM |

Công thức tái xếp hạng: `0,6 × điểm truy hồi + 0,4 × coverage`.

### 5.2 Bộ truy vấn và bộ nhãn cố định

- **50 truy vấn chuẩn hóa (`N001–N050`, `ingredient_search`)**: lưu tại `evaluation/queries/ai_assisted/new_ingredient_queries/queries_50.json`.
- **Bộ nhãn đánh giá khóa cuối (`label_sheet_AI.csv`)**: theo chỉ đạo của GVHD cho phép sử dụng bộ nhãn quy tắc AI hỗ trợ (`323` cặp liên quan / `901` cặp không liên quan trên `1.224` cặp đánh giá thuộc `47/50` truy vấn có mẫu dương).

## 6. Kết quả kiểm thử & Thực nghiệm

### 6.1 Kết quả thực nghiệm truy hồi trên `N001–N050`

So sánh giữa bộ đối sánh cơ bản (`Matching V1`) và chuẩn hóa nguyên liệu cải tiến (`Matching V2` — `evaluate_matching_v2.py`, xem log trong `reports/2026-12-03/matching_v2_eval/`):

| Chỉ số | C1 (V1 → V2) | C2 (V1 → V2) | C3 (Hybrid + RAG V4) |
|---|---|---|---|
| Recall@5 (macro, 47 truy vấn) | 48,51% → 48,51% | 51,64% → 51,64% | 51,64% |
| Hit@5 | 89,36% → 89,36% | 91,49% → 91,49% | 91,49% |
| Coverage trung bình (250 lượt) | 20,52% → **21,33%** | 17,63% → **18,45%** | **18,45%** |
| Tỷ lệ khả thi theo tên | 0,00% | 0,00% | 0,00% |

### 6.2 Kết quả kiểm thử phần mềm chốt cuối (`reports/2026-12-03/logs/`)

- Kiểm tra toàn vẹn 4 tệp corpus (`checksums_verify.log`): **4/4 OK**.
- Bộ kiểm thử Python (`python_all_tests.log`): **14/14** tệp `evaluation/scripts/test_*.py` đạt (`PASS`).
- Unit test NestJS API (`api_unit_test.log`): **3/3 suite, 11/11 test** đạt (`PASS`).
- E2E test NestJS API + PostgreSQL + Python Service (`api_e2e_test.log`): **2/2 suite, 7/7 test** đạt (`PASS`).

## 7. Tái lập kết quả

```bash
source .venv/bin/activate
shasum -a 256 -c evaluation/corpus/checksums.sha256
.venv/bin/python -u evaluation/scripts/evaluate_matching_v2.py
.venv/bin/python -u evaluation/scripts/demo_top5_current.py
```

SHA-256 các tệp cốt lõi:

| Tệp | SHA-256 |
|---|---|
| Corpus `recipenlg_canonical.json` | `196ee9ba05bc07c728d5fc00af25bd8524432adee6c2d1a3d29822ce8cc572d8` |
| Bộ truy vấn `queries_50.json` | `42758e8531c24bf070dcaea7db7d7410dd45f5ae8a072dd628f5d9be1caeb549` |
| Bộ nhãn `label_sheet_AI.csv` | `1155714a250cd55f6d77d72c39f450d0b300d39ff302edd80d52791f022f0aa4` |

## 8. Hạn chế hiện tại

- Hệ thống hiện ở mức **prototype (nguyên mẫu nghiên cứu học thuật)**: dù đã bổ sung `JwtAuthGuard`, `RateLimitGuard` (bộ nhớ tiến trình đơn), `httpOnly` cookie, giới hạn body/nguyên liệu/luồng và gỡ credentials seed cứng, khi triển khai công khai thực tế vẫn cần reverse proxy TLS, rate-limit phân tán (Redis) và bộ kiểm thử Playwright đầy đủ.

- Corpus thử nghiệm gồm 1.000 công thức tiếng Anh (RecipeNLG), chưa mở rộng sang dữ liệu công thức tiếng Việt bản địa có chuẩn định lượng thống nhất.
- Bộ nhãn đánh giá hiện sử dụng quy tắc AI hỗ trợ (`label_sheet_AI.csv`, `independent_human_queries = 0`), chưa đạt kiểm định độc lập 2 người chấm (`Cohen's kappa`) và chưa tách tập phát triển/kiểm thử (`dev/test`).
- Độ phủ trung bình (~18,45%–21,33%) và tỷ lệ khả thi theo tên (`0%`) vẫn bị giới hạn bởi sự khác biệt cách viết định lượng/tên chi tiết nguyên liệu trong công thức gốc (ví dụ `butter or margarine, melted` so với `butter`, hay `'couple of oranges'` so với `'orange'`).
