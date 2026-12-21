# Kịch bản Demo & Trình bày Hệ thống Web-am-thuc (ĐATN K64HTTT4)

Tài liệu này phục vụ phần demo trực tiếp tại buổi bảo vệ (tổng thời gian trình bày ~10 phút, phần thao tác phần mềm trực tiếp **3–5 phút**) và là kịch bản đối chiếu cho video dự phòng trong thư mục `evidence/`.

---

## Phần A — Chuẩn bị trước khi demo (chạy sẵn ở terminal)

1. Kiểm tra PostgreSQL container đang bật:
   ```bash
   docker compose ps
   ```
2. Khởi chạy đủ 3 dịch vụ cục bộ (hoặc chạy sẵn trước giờ bảo vệ):
   - **Dịch vụ truy hồi Python (cổng `8000`):**
     ```bash
     .venv/bin/python evaluation/scripts/retrieval_service.py --host 127.0.0.1 --port 8000
     ```
   - **API NestJS (cổng `3001`):**
     ```bash
     export PATH="$HOME/.nvm/versions/node/v24.22.3/bin:/usr/local/bin:$PATH"
     cd apps/api && node dist/src/main.js
     ```
   - **Web Next.js (cổng `3000`):**
     ```bash
     export PATH="$HOME/.nvm/versions/node/v24.22.3/bin:/usr/local/bin:$PATH"
     npx pnpm@11.15.1 --filter web start
     ```
3. Tài khoản demo đã seed sẵn trong PostgreSQL:
   - Người dùng thường: `tuan@bepviet.local` / `User123456` (có sẵn 6 nguyên liệu trong bếp: `egg`, `flour`, `milk`, `sugar`, `butter`, `onion`)
   - Quản trị viên: `admin@bepviet.local` / `Admin123456`

---

## Phần B — Kịch bản Demo trực tiếp (3–5 phút)

| Thời lượng | Màn hình / Thao tác | Nội dung thuyết minh ngắn gọn | Kết quả cần chỉ rõ |
|---|---|---|---|
| **0:00 – 0:40** | Mở `http://localhost:3000/` (`Hình 3.1`) | Giới thiệu bài toán gợi ý món ăn từ nguyên liệu hiện có trên nền tảng Web (`Next.js 16 + NestJS 11 + PostgreSQL 17 + Python Hybrid RAG`). | Danh sách công thức từ PostgreSQL (`1.000` công thức RecipeNLG), nút `Gợi ý món` trên thanh điều hướng. |
| **0:40 – 1:20** | Nhấp vào `Fluffy White Icing` (`/recipes/recipenlg-320`, `Hình 3.2`) | Trình bày chi tiết một công thức được chuẩn hóa từ corpus vào 9 bảng Prisma/PostgreSQL. | Danh sách nguyên liệu định lượng, các bước thực hiện, phần đánh giá. |
| **1:20 – 2:10** | Đăng nhập `tuan@bepviet.local` tại `/login` → mở `Bếp của tôi` (`/pantry`, `Hình 3.3`) | Nhấn mạnh phân hệ cá nhân hóa và bảo mật JWT (`JwtAuthGuard` + `@CurrentUser()`, loại bỏ lỗ hổng truyền `userId` trên URL). | 6 nguyên liệu hiện có trong bếp của tài khoản đang đăng nhập, thao tác thêm/sửa/xoá. |
| **2:10 – 3:30** | Mở `Gợi ý món` (`/recommend`) → nhấn **"Gợi ý từ Bếp của tôi"** (và thử nhập nhanh nguyên liệu tùy chọn) (`Hình 3.5`) | Giải thích luồng end-to-end: `Next.js → NestJS → Python retrieval_service (:8000)` chạy song song BM25 + ngữ nghĩa `all-MiniLM-L6-v2` trên ChromaDB, trộn RRF (`k=60`), tái xếp hạng `0,6×Hybrid + 0,4×Coverage`, sau đó ánh xạ ngược `slug` về PostgreSQL. | Badges `HYBRID_RRF` + `COMPUTED_FROM_INGREDIENTS`, thời gian truy hồi (~0.07–0.32s), Top 5 món kèm `%` độ phủ, chip nguyên liệu **Đã có** / **Cần bổ sung** và câu tổng hợp chỉ dựa trên bằng chứng (không bịa thông tin, không khẳng định an toàn thực phẩm). |
| **3:30 – 4:30** | Đăng xuất → đăng nhập `admin@bepviet.local` → mở `/admin/recipes` (`Hình 3.4`) + mở Swagger `http://localhost:3001/api/docs` | Minh họa phân quyền `RolesGuard (ADMIN)` và tài liệu API chuẩn hóa. | Bảng quản trị công thức và tài liệu Swagger `/api/docs`. |

---

## Phần C — Kịch bản trình bày 10 phút khi bảo vệ (kết hợp slide + demo)

- **Phút 0–2:** Đặt vấn đề, mục tiêu đồ án và phạm vi dữ liệu (`1.000` công thức RecipeNLG, tuân thủ điều khoản phi thương mại/học thuật).
- **Phút 2–4:** Kiến trúc hệ thống tối giản (`Hình 2.2`), lược đồ CSDL 9 bảng (`Hình 2.3`), cơ chế Hybrid RAG (`BM25 + all-MiniLM-L6-v2 + RRF`) và trích xuất bằng chứng xác định (`RAGPipelineV4`).
- **Phút 4–7.5:** **Chạy Demo trực tiếp theo Phần B** (nếu mạng/máy trục trặc, chuyển ngay sang video dự phòng `evidence/demo_he_thong.mp4`).
- **Phút 7.5–9:** Kết quả thực nghiệm trên bộ 50 truy vấn `N001–N050` (C1 vs C2 vs C3, đối chứng `Matching V2` tăng Coverage, bộ test `14/14` Python + `11` unit / `7` E2E NestJS).
- **Phút 9–10:** Hạn chế hiện tại (kho dữ liệu tiếng Anh, bộ nhãn do AI hỗ trợ, tỷ lệ khả thi theo tên còn thấp) và hướng phát triển.
