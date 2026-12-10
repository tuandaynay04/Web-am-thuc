# Flow hoàn chỉnh đến bước chốt quyển báo cáo cuối (`DATN_Nguyen_Anh_Tuan.docx`)

Tài liệu này tổng hợp lộ trình thực hiện liền mạch từ hiện trạng ngày **03/12/2026** đến khi hoàn thiện bản `.docx` cuối cùng, bám sát toàn bộ checklist và 3 quy tắc cứng từ trang lộ trình của **ThS. Tạ Chí Hiếu** (`https://datn-k64-2-roadmap-3cthlaqe70c.qoder.website/`) cùng quy chuẩn trình bày ĐATN Trường Đại học Thủy Lợi.

---

## Sơ đồ luồng thực hiện tổng thể

```mermaid
flowchart TD
    S0["Hiện trạng 03/12/2026<br/>Corpus v1.0 + Pipeline Python + Khung Word 4 chương"] --> S1
    S1["GĐ 1: Chốt dữ liệu, giấy phép & Bộ nhãn đánh giá"] --> S2
    S2["GĐ 2: Tích hợp Web (Next.js) - API (NestJS) - Pipeline Python"] --> S3
    S3["GĐ 3: Chạy kiểm thử (Python + API + E2E), đóng băng số liệu & Chụp ảnh"] --> S4
    S4["GĐ 4: Hoàn thiện toàn bộ Tuan-DATN/DATN_Nguyen_Anh_Tuan.docx"] --> S5
    S5["GĐ 5: Đóng gói hồ sơ 8 mục, Commit/Tag, Video demo & Bảo vệ"]
```

---

## 0. Hiện trạng đã xong tính đến 03/12/2026

- **Dữ liệu & Tiền xử lý:** Corpus `v1.0` (`1.000` công thức RecipeNLG, `7.467` lượt nguyên liệu, `2.652 → 2.512` tên chuẩn hóa) + checksum SHA-256 (`evaluation/corpus/checksums.sha256`).
- **Pipeline truy hồi & Thực nghiệm Python:** Đã cài `TF-IDF`, `C1` (BM25 + Coverage), `C2` (Hybrid RRF + ChromaDB + Coverage), `C3` (`RAGPipelineV4` không gọi LLM cho nhánh nguyên liệu); đã chạy `rerun_new_query_unlabeled.py`, `demo_top5_current.py` và đạt **11/11** bộ kiểm thử Python.
- **Hạ tầng gọn nhẹ:** Đã gỡ `redis` khỏi `compose.yaml` (chỉ giữ PostgreSQL 17), không dùng Celery/hàng đợi hay chạy song song nhiều LLM.
- **Bản thảo Word (`Tuan-DATN/DATN_Nguyen_Anh_Tuan.docx`):** Đã viết đủ Lời cảm ơn, Chương 1–4, 9 phương trình OMML `(2-1)`–`(2-9)`, giải trình cắt bỏ stack ở `2.5`, lý do chọn `all-MiniLM-L6-v2` + `batch_size = 32`, Phụ lục A–C.
- **Hồ sơ đối chiếu:** Đã tạo `reports/2026-12-03/BANG_DOI_CHIEU_DE_CUONG.md` và `reports/2026-12-03/BAO_CAO_TIEN_DO_05_12.md`.

---

## Giai đoạn 1 — Chốt dữ liệu, giấy phép & bộ nhãn đánh giá *(Đã khóa phần thực nghiệm)*

> **Cửa thoát cần đạt:** Nguồn dữ liệu hợp lệ + Bộ truy vấn & bộ nhãn đã khóa (không chỉnh sửa truy vấn sau khi thấy kết quả).

- [x] **1.1. Chốt điều khoản dữ liệu (`RecipeNLG`):**
  - Đã đối chiếu điều khoản phi thương mại/giáo dục từ trang chính thức PUT (`recipenlg.cs.put.poznan.pl/dataset`) và trạng thái `license: unknown` trên Hugging Face (`mbien/recipe_nlg`, `Mahimas/recipenlg`), khóa trạng thái lưu trữ cục bộ không phân phối lại (`NON_COMMERCIAL_ACADEMIC_LOCAL_ONLY`) trong `evaluation/corpus/LICENSE_NOTES.md` và `metadata.json`, đồng thời xác nhận toàn vẹn 4 tệp qua `shasum -a 256 -c evaluation/corpus/checksums.sha256`.
- [x] **1.2. Chốt bộ 50 truy vấn & bộ nhãn cuối:**
  - Chốt dùng bộ 50 truy vấn `N001–N050` (`ingredient_search`) cùng bộ nhãn quy tắc AI hỗ trợ (`label_sheet_AI.csv`: `323` liên quan / `901` không liên quan) làm bộ đánh giá cố định của đồ án, giữ ghi nhận minh bạch trong Mục 3.4 và Mục 4.2 *(nếu GVHD yêu cầu bổ sung 1 bên xác thực khi nghiệm thu thì dùng `label_ui.py` trên `label_sheet_A.csv`)*.
- [x] **1.3. Chạy đối chứng `ingredient_matching_v2.py`:**
  - Đã viết `evaluation/scripts/evaluate_matching_v2.py` và chạy trên `N001–N050` (`reports/2026-12-03/matching_v2_eval/summary.csv`, `evaluate_matching_v2.log`): Matching V2 tăng `Coverage` trung bình từ `20,52% → 21,33%` (C1) và `17,63% → 18,45%` (C2), giữ nguyên `Recall@5` (`48,51%` / `51,64%`) và `Hit@5` (`89,36%` / `91,49%`), tỷ lệ khả thi theo tên vẫn `0%`.

---

## Giai đoạn 2 — Tích hợp hệ thống End-to-End (`Web + API + Pipeline Python`)

> **Quy tắc cứng bắt buộc:** Giữ đúng stack đã rút gọn: `Next.js + NestJS + PostgreSQL + 1 Vector Store (ChromaDB) + 1 Pipeline Python`, **không** thêm Redis/Celery/nhiều LLM, **không** tuyên bố đánh giá an toàn thực phẩm.

- [x] **2.1. Khởi tạo môi trường cục bộ & Cơ sở dữ liệu:**
  - Đã tạo `.env` (gốc), `apps/api/.env`, `apps/web/.env.local`.
  - Đã bật PostgreSQL 17 container (`web-am-thuc-postgres`) qua `colima start && docker compose up -d`.
  - Đã cài dependencies Node (`npx pnpm@11.15.1 install`).
  - Đã chạy `prisma migrate deploy` & `prisma generate` + nạp dữ liệu bằng `apps/api/prisma/seed.cjs` (`1.000` công thức `recipenlg-0..999`, `2.512` nguyên liệu, 2 tài khoản `admin@bepviet.local` và `tuan@bepviet.local` kèm 6 nguyên liệu mẫu trong bếp).
- [x] **2.2. Đóng gói dịch vụ truy hồi Python nội bộ:**
  - Đã tạo `evaluation/scripts/retrieval_service.py` (`ThreadingHTTPServer` nội bộ tại `http://127.0.0.1:8000` với `GET /health` và `POST /recommend`) khởi tạo sẵn `HybridRetriever` (`1.000` recipes / `1.067` chunks) + `RAGPipelineV4` + `extract_ingredient_evidence`.
- [x] **2.3. Hoàn thiện & Vá bảo mật Backend (`apps/api`):**
  - Đã thay `GET /recipes/recommendations/by-pantry/:userId` bằng `GET /recipes/recommendations/by-pantry/me` gắn `JwtAuthGuard` và lấy `user.id` từ `@CurrentUser()`.
  - Đã thêm `POST /recipes/recommendations/retrieve` (public) và `GET /recipes/recommendations/by-pantry/me/hybrid` (`JwtAuthGuard`) gọi từ NestJS sang dịch vụ Python, ánh xạ `recipenlg-<id>` về PostgreSQL `Recipe` và trả về Top 5 kèm `matchedIngredients`, `missingIngredients`, `coverage`, `nameFeasible` và `answer`/`answerStatus`.
  - Đã pass `nest build` và `jest` (1/1 suite).
- [x] **2.4. Hoàn thiện Frontend (`apps/web`):**
  - Đã tạo trang `/recommend` (`apps/web/app/recommend/page.tsx`, `apps/web/components/recipes/recommend-client.tsx`) + liên kết `"Gợi ý món"` trên `Header` và trang chủ (`/`), hỗ trợ nhập nguyên liệu hoặc lấy trực tiếp từ `Bếp của tôi`, hiển thị Top 5 công thức, độ phủ `%`, nguyên liệu đã có/cần bổ sung và tóm tắt bằng chứng.
  - Đã pass `next build` và kiểm tra thông suốt các trang `/`, `/recommend`, `/recipes/[slug]`, `/pantry`, `/favorites`, `/login`, `/register`, `/admin/recipes`, `/admin/ingredients` qua trình duyệt với 0 lỗi runtime/network.

---

## Giai đoạn 3 — Kiểm thử toàn diện, Đóng băng số liệu & Thu thập minh chứng (`evidence/`)

- [x] **3.1. Chạy khóa toàn bộ bộ kiểm thử & lưu log:**
  - Đã kiểm thử toàn vẹn dữ liệu (`shasum -a 256 -c evaluation/corpus/checksums.sha256`: **4/4 OK** → `reports/2026-12-03/logs/checksums_verify.log`).
  - Đã chạy lại toàn bộ **14/14** bộ test Python (`evaluation/scripts/test_*.py`) + `demo_top5_current.py` và lưu log vào `reports/2026-12-03/logs/python_all_tests.log` và `demo_top5_current.log`.
  - Đã viết và chạy bộ kiểm thử unit test (`apps/api`: **3/3 suite, 11/11 test PASS** → `reports/2026-12-03/logs/api_unit_test.log`) và E2E test (`apps/api/test/app.e2e-spec.ts`, `api-flow.e2e-spec.ts`: **2/2 suite, 7/7 test PASS** trên PostgreSQL 17 + dịch vụ Python → `reports/2026-12-03/logs/api_e2e_test.log`).
- [x] **3.2. Chụp ảnh màn hình giao diện thật & Cập nhật sơ đồ:**
  - Đã chụp đủ **7** ảnh giao diện thật từ hệ thống chạy local trong `evidence/`:
    1. Trang danh sách công thức (`/`) → `evidence/hinh_3_1_home.png` (`Hình 3.1`).
    2. Trang chi tiết công thức (`/recipes/recipenlg-320`) → `evidence/hinh_3_2_recipe_detail.png` (`Hình 3.2`).
    3. Trang Bếp của tôi (`/pantry`) → `evidence/hinh_3_3_pantry.png` (`Hình 3.3`).
    4. Trang quản trị công thức (`/admin/recipes`) → `evidence/hinh_3_4_admin_recipes.png` (`Hình 3.4`).
    5. Trang gợi ý Top 5 kèm nguyên liệu đã có/còn thiếu & minh chứng (`/recommend`) → `evidence/hinh_3_5_recommend.png` (`Hình 3.5`).
    6. Trang quản lý danh mục (`/admin/categories`) → `evidence/hinh_3_6_admin_categories.png` (`Hình 3.6`).
    7. Trang quản lý người dùng (`/admin/users`) → `evidence/hinh_3_7_admin_users.png` (`Hình 3.7`).
  - Đã cập nhật sơ đồ `Hình 2.1` (toàn bộ use case nét liền sau khi đủ 14 route web) và `Hình 2.2` (`Tuan-DATN/hinh/diagrams.py`) phản ánh kết nối `Next.js ↔ NestJS ↔ Dịch vụ Python (:8000) & PostgreSQL`.
- [x] **3.3. Hoàn thiện tài liệu chạy lại & Video demo:**
  - Đã cập nhật `README.md` ở thư mục gốc với hướng dẫn cài đặt, seed dữ liệu, khởi chạy 3 dịch vụ, kiểm thử và số liệu chốt cuối.
  - Đã viết kịch bản demo (`evidence/KICH_BAN_DEMO.md`) và xuất video màn hình hệ thống chạy thực tế dài **4 phút 31 giây** (`evidence/demo_he_thong.mp4`).

---

## Giai đoạn 4 — Hoàn thiện toàn bộ quyển báo cáo cuối (`Tuan-DATN/DATN_Nguyen_Anh_Tuan.docx`)

- [ ] **4.1. Hoàn thiện Bìa & Phần mở đầu:**
  - *(Sinh viên tự điền)* Điền **Mã số ngành** tại bìa phụ (đã xóa tô vàng, để `Mã số: ........................`), MSV và email `@e.tlu.edu.vn` nếu Khoa yêu cầu.
  - [x] Đã rà `DANH MỤC CÁC TỪ VIẾT TẮT` (giữ đúng thứ tự A → Z, bổ sung `DTO` và `E2E`).
- [x] **4.2. Cập nhật nội dung các chương từ trạng thái “chờ” sang “đã hoàn thành”:**
  - **Chương 1:** Đã cập nhật `Bảng 1.1` và `Mục 1.3` sang trạng thái đã tích hợp hoàn chỉnh đầu cuối.
  - **Chương 2:** Đã cập nhật `Bảng 2.3`, thay `Hình 2.1` & `Hình 2.2` mới, viết lại `Mục 2.4.4`/`2.5` theo luồng thực tế (`Next.js ↔ NestJS ↔ Python :8000 ↔ PostgreSQL`); cập nhật `Bảng 2.9` và `Mục 2.7` với `JwtAuthGuard` + `@CurrentUser()` cho `/by-pantry/me` và 2 endpoint Hybrid RAG.
  - **Chương 3:**
    - `Mục 3.2.1` & `3.4–3.6`: Đã đồng bộ `NON_COMMERCIAL_ACADEMIC_LOCAL_ONLY`, ghi nhận trung thực nhãn `AI-assisted` (`independent_human_queries = 0`, chưa tách `dev/test`), phân tích `name feasibility = 0%` và bổ sung **6 ca lỗi tiêu biểu** (`N018, N022, N041, N042, N005, N004/N050`).
    - `Mục 3.8.1 & 3.8.2`: Đã chèn đủ 7 ảnh màn hình `Hình 3.1–3.7` (gồm `/admin/categories` và `/admin/users`) cùng mô tả tích hợp đầy đủ.
    - `Mục 3.9 & Bảng 3.12–3.13`: Đã bổ sung đủ `14/14` bộ test Python, `Bảng 3.13` kết quả NestJS unit (`11/11`) + E2E (`7/7`), và ghi rõ test `PASS` không thay thế nghiệm thu khoa học.
    - `Phụ lục B & C`: Đã bổ sung lệnh chạy end-to-end toàn hệ thống và mã SHA-256 của `retrieval_service.py`, `evaluate_matching_v2.py` và `seed.cjs` trong `Bảng C.1`.
  - **Chương 4:** Đã cập nhật `4.1 Kết quả đạt được`, bổ sung `Bảng 4.1` tổng hợp các hạn chế và trạng thái chưa đạt ở `4.2`, và cập nhật `4.3 Hướng phát triển`.
- [ ] **4.3. Rà soát quy chuẩn định dạng ĐH Thủy Lợi (`Huong dan trinh bay DATN (26-2-2020).pdf`):**
  - [x] Đã kiểm tra XML thực tế: lề trên `2,5 cm` (`1418`), dưới `2,5 cm` (`1418`), trái `3,0 cm` (`1701`), phải `2,0 cm` (`1134`); Footer `0,5 cm` (`284`), không dùng Header; đánh số trang 4 section chuẩn (`none / none / i, ii… / 1, 2…`); Font `Times New Roman`, Heading 1–4, OMML `(2-1)–(2-9)`, trích dẫn IEEE `[1]–[11]`; **0 còn chữ tô vàng** trong toàn bộ `.docx`; đã bật `<w:updateFields/>`.
  - *(Sinh viên thao tác trong Word trước khi nộp/in)*: Mở file trong Microsoft Word, bấm chuột phải vào **Mục lục**, **Danh mục hình**, **Danh mục bảng** → **Update Field** → **Update entire table** (nhận thêm `Hình 3.5` và `Bảng 3.13`), rồi xuất PDF và soát từng trang bằng mắt.

---

## Giai đoạn 5 — Đóng gói nộp hồ sơ & Chuẩn bị bảo vệ

- [x] **5.1. Chốt bảng đối chiếu đề cương & Gói tái lập:** Đã cập nhật `reports/2026-12-03/BANG_DOI_CHIEU_DE_CUONG.md` và lập gói tái lập `reports/2026-12-09/REPRODUCIBILITY_MANIFEST.md` & `manifest.json` *(còn in/ký xác nhận khi nộp)*.
- [ ] **5.2. Chốt commit/tag cuối trên Git:** Commit toàn bộ mã nguồn, script, log, `evidence/` và gắn tag phiên bản nộp (ví dụ `v1.0-final`) để điền vào báo cáo nộp thầy đủ 8 mục.
- [ ] **5.3. Chuẩn bị bảo vệ (Tuần 15):** Làm slide bảo vệ từ số liệu đã khóa, tập chạy demo (kèm video dự phòng), sửa góp ý cuối của GVHD và nộp bản quyển hoàn chỉnh.
