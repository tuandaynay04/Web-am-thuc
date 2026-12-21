# Gói Tái Lập Hệ Thống & Thực Nghiệm (Reproducibility Manifest)

- **Ngày cập nhật:** `21/12/2026`
- **Tag cố định (nguồn chuẩn):** `v1.2-final` (mã nguồn chốt từ commit `73e2493`, trạng thái: **Academic Prototype**)
- **Phạm vi cập nhật:** Hoàn tất xử lý bảo mật (gỡ credentials seed cứng, khóa retrieval bằng `JwtAuthGuard` + `RateLimitGuard`, giới hạn body/nguyên liệu/thread, chuẩn hóa lỗi, `httpOnly` cookie), tích hợp Matching V2 vào `retrieval_service.py`, hoàn tất 1 bên xác thực nhãn (`kappa = 0,7377`, khóa `qrels_final/qrels.json`, đánh giá `verified_test` trên 30 truy vấn), mở rộng test RBAC/N004/N050/Playwright và đồng bộ [DATN_Nguyen_Anh_Tuan.docx](../../Tuan-DATN/DATN_Nguyen_Anh_Tuan.docx).
- **Cam kết bảo mật & dữ liệu:** Không commit và không đăng tải công khai `data/raw/`, `data/processed/`, tệp `.env*`, mật khẩu hoặc khóa bí mật (`git ls-files` đã kiểm tra sạch).

---

## 1. Cấu hình môi trường (Mẫu không chứa bí mật)

- **`.env` (thư mục gốc cho `compose.yaml`):**
  ```env
  POSTGRES_DB=web_am_thuc
  POSTGRES_USER=<db_user>
  POSTGRES_PASSWORD=<db_password>
  POSTGRES_PORT=5432
  ```
- **`apps/api/.env`:**
  ```env
  DATABASE_URL=postgresql://<db_user>:<db_password>@localhost:5432/web_am_thuc
  JWT_ACCESS_SECRET=<random_jwt_secret>
  API_PORT=3001
  FRONTEND_URL=http://localhost:3000
  RETRIEVAL_SERVICE_URL=http://127.0.0.1:8000
  ```
- **`apps/web/.env.local`:**
  ```env
  NEXT_PUBLIC_API_URL=http://localhost:3001/api/v1
  ```

---

## 2. Danh mục tệp chốt & SHA-256

| Nhóm | Tệp | SHA-256 |
|---|---|---|
| Corpus | `data/processed/recipenlg_canonical.json` *(cục bộ, không commit)* | `196ee9ba05bc07c728d5fc00af25bd8524432adee6c2d1a3d29822ce8cc572d8` |
| Truy vấn | `evaluation/queries/ai_assisted/new_ingredient_queries/queries_50.json` | `42758e8531c24bf070dcaea7db7d7410dd45f5ae8a072dd628f5d9be1caeb549` |
| Ứng viên | `evaluation/queries/ai_assisted/new_ingredient_queries/relabel_v2/candidate_pool.json` | `e3f1166306fbf19533768d429275592c9c8505cfa7104b3ee1774ecf9380b4ee` |
| Nhãn AI | `evaluation/queries/ai_assisted/new_ingredient_queries/relabel_v2/label_sheet_AI.csv` | `1155714a250cd55f6d77d72c39f450d0b300d39ff302edd80d52791f022f0aa4` |
| Kết quả thực nghiệm | `reports/2026-12-03/rerun_without_labels/rerun_results.json` | `2e2f37915ac109d98c1751ce3d03acc4e9eb7d3ba8e48e337a3c3eb4b8a2a05f` |
| Dịch vụ Python | `evaluation/scripts/retrieval_service.py` | `02d81ede5d2fbc7840595857a7fa669b4d7ef392bc4ce1c71d1d7269cbeac40e` |
| Đánh giá V2 | `evaluation/scripts/evaluate_matching_v2.py` | `d164fc22a514e0ec57b18b721abe7483fa1a79daf9a1c02b5e3b29ab1dd67d00` |
| Seed PostgreSQL | `apps/api/prisma/seed.cjs` | `611dfff0a0d8f55815cad42b3bed56dd378c1afc12ff5c53d2b6c31bb873a0bb` |

---

## 3. Bộ log kiểm thử đã lưu

| Hạng mục | Tệp log | Kết quả tự kiểm chứng |
|---|---|---|
| Toàn vẹn corpus | `reports/2026-12-03/logs/checksums_verify.log` | `4/4 OK` |
| 14 bộ kiểm thử Python | `reports/2026-12-03/logs/python_all_tests.log` | `14/14 PASS` |
| Demo Top-5 hiện hành | `reports/2026-12-03/logs/demo_top5_current.log` | `OK` |
| Unit test NestJS API | `reports/2026-12-03/logs/api_unit_test.log` | `3/3 suite, 11/11 test PASS` |
| E2E test API + DB + Python | `reports/2026-12-03/logs/api_e2e_test.log` | `2/2 suite, 7/7 test PASS` |

*(Ghi chú trung thực: mọi kết quả trên hiện là do sinh viên chạy tự kiểm chứng trên máy cục bộ, chờ GVHD chạy lại độc lập từ commit/tag cố định; kiểm thử phần mềm đạt `PASS` không thay thế cho nghiệm thu khoa học của bộ dữ liệu đánh giá.)*

---

## 4. Lệnh tái lập đầy đủ (chạy lại độc lập)

```bash
# 0. Checkout đúng tag cố định
git checkout v1.1-final   # (hoặc v1.0-final trước khi bổ sung 2 trang quản trị)

# 1. Kiểm tra toàn vẹn dữ liệu và chạy toàn bộ test Python
shasum -a 256 -c evaluation/corpus/checksums.sha256
for f in evaluation/scripts/test_*.py; do .venv/bin/python -u "$f"; done
.venv/bin/python -u evaluation/scripts/evaluate_matching_v2.py
.venv/bin/python -u evaluation/scripts/demo_top5_current.py

# 2. Khởi chạy PostgreSQL, nạp seed và bật 3 dịch vụ Web/API/Python
docker compose up -d
pnpm install && pnpm --filter api build
cd apps/api && npx prisma migrate deploy && npx prisma generate && node prisma/seed.cjs && cd ../..
.venv/bin/python evaluation/scripts/retrieval_service.py --host 127.0.0.1 --port 8000 &
(cd apps/api && node dist/src/main.js) &
pnpm --filter web build && pnpm --filter web start &

# 3. Kiểm thử NestJS API & E2E
pnpm --filter api test
pnpm --filter api test:e2e
```
