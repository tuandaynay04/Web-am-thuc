# Checklist toàn bộ công việc theo lộ trình của GVHD (ThS. Tạ Chí Hiếu)

Tổng hợp từ trang lộ trình `https://datn-k64-2-roadmap-3cthlaqe70c.qoder.website/` và tin nhắn xác nhận ngày `03/12/2026` (*“Được / thêm 1 bên xác thực nhãn nữa là đc”* — cho phép dùng `label_sheet_AI.csv` làm 1 bên, không yêu cầu 2 người gán tay độc lập từ đầu nữa).

- `[x]` = Đã hoàn thành trong mã nguồn / báo cáo hiện tại.
- `[ ]` = Còn lại bạn cần làm (hoặc thuộc mốc MVP `20/12/2026`).

---

## 1. Mốc khẩn cấp: Cập nhật trước **05/12/2026** *(gỡ trạng thái ĐỎ)*

- [ ] **Nộp hồ sơ báo cáo cập nhật cho thầy trước 05/12/2026** (`Tuan-DATN/DATN_Nguyen_Anh_Tuan.docx`, `reports/2026-12-03/BAO_CAO_TIEN_DO_05_12.md`, `reports/2026-12-03/BANG_DOI_CHIEU_DE_CUONG.md`).
- [ ] **Hoàn thiện 8 thành phần bắt buộc trong hồ sơ gửi thầy (`BAO_CAO_TIEN_DO_05_12.md`):**
  - [x] Ngày báo cáo (`03/12/2026`).
  - [ ] **Commit / Tag mới trên Git** *(bạn chạy `git add` & `git commit` rồi điền mã commit vào `BAO_CAO_TIEN_DO_05_12.md`)*.
  - [x] Lệnh & quy trình tái lập (`Phụ lục B`, `README.md`, `BAO_CAO_TIEN_DO_05_12.md`).
  - [x] Thông tin môi trường (`Bảng 3.1`, `evaluation/requirements-lock.txt`).
  - [x] Số mẫu (`1.000` công thức, `50` truy vấn, `1.224` cặp ứng viên).
  - [x] Kết quả thô (`rerun_summary.csv`, `metrics_summary.csv`).
  - [x] **Bảng đối chiếu đề cương (đạt / điều chỉnh / chưa)** (`reports/2026-12-03/BANG_DOI_CHIEU_DE_CUONG.md`).
  - [x] Giới hạn hiện tại (`Mục 4.2`).
- [ ] **4 hạng mục trọng tâm trên `goiy-06.html`:**
  - [ ] **Nguồn dữ liệu & giấy phép:** Đã ghi RecipeNLG + 2 mẫu bản ghi (Phụ lục A), còn **chốt xác minh quyền phân phối/điều khoản** (mốc 06/12).
  - [ ] **Bộ 50 câu & xác thực nhãn 1 bên:**
    - [x] Có bộ 50 câu `N001–N050` và bộ nhãn AI `label_sheet_AI.csv` làm 1 bên.
    - [ ] **Bạn tự gán 1 lượt xác thực nhãn** trên Phiếu A (`label_sheet_A.csv`) bằng `python3 evaluation/scripts/label_ui.py` → gửi tôi chạy `relabel_tools.py agree / freeze / evaluate` để tính Cohen's kappa và chốt nhãn.
    - [ ] Nhắn xác nhận với thầy việc giữ luôn bộ 50 câu `N001–N050` hiện tại (hoặc hoàn thiện `person_A_25.csv` & `person_B_25.csv` nếu thầy yêu cầu thêm).
  - [x] **Recall@5 cho 3 cấu hình + baseline TF-IDF + cả ca thua:** `Bảng 3.8–3.10`, phân tích ca thắng `N031` và 2 ca thua `N018`, `N022` *(cập nhật lại số liệu nếu có thay đổi sau khi bạn xác thực nhãn)*.
  - [x] **Demo Top-5 kèm log tái lập mới:** Đã tạo `evaluation/scripts/demo_top5_current.py` và chạy lưu log tại `reports/2026-12-03/logs/demo_top5_current.log` (cùng 11/11 log unit test Python đạt).

---

## 2. Việc đề cương & Giai đoạn 1 — Thu thập dữ liệu (Tuần 1–2)

- [ ] **Trang bìa báo cáo (`DATN_Nguyen_Anh_Tuan.docx`):**
  - [x] Dấu cách sau dấu hai chấm (`NGƯỜI HƯỚNG DẪN: ThS. Tạ Chí Hiếu`).
  - [ ] Hỏi Khoa/Cố vấn để điền **Mã số ngành** (danh mục cấp IV) và bổ sung email `@e.tlu.edu.vn` nếu cần.
- [x] **Timeline có Tuần 15** (11–17/01/2027).
- [x] **TLTK IR chuẩn IEEE (`[2]–[7]`), Knorr `[1]` chỉ khảo sát giao diện.**
- [x] **Pipeline làm sạch & chuẩn hóa dữ liệu + SHA-256.**
- [ ] **Chốt cửa thoát dữ liệu:** Hoàn tất xác minh điều khoản dữ liệu (mốc 06/12).

---

## 3. Giai đoạn 2 & 3 — Phân tích, Kiến trúc & Thiết kế (Tuần 3–6)

- [x] **Phân tích phân bố dữ liệu (`Bảng 3.3`, `Bảng 3.5`).**
- [x] **Giữ stack rút gọn & 1 vector store duy nhất (ChromaDB).**
- [x] **Cắt bỏ & giải trình rõ lý do bỏ vào Chương 2 (`Mục 2.5`):**
  - [x] Đã viết giải trình cắt bỏ Redis, hàng đợi tác vụ (Celery/queue), Docker Compose nhiều dịch vụ phức tạp, chạy song song nhiều LLM vào `Mục 2.5` của `DATN_Nguyen_Anh_Tuan.docx`.
  - [x] Đã gỡ `redis` khỏi `compose.yaml` (chỉ giữ `postgres`).
- [x] **Bỏ tuyên bố dùng LLM đánh giá an toàn thực phẩm / nguy cơ ngộ độc.**
- [x] **Giải trình lựa chọn embedding model & chunking (`Mục 2.2.2`, `Mục 3.3`):** Đã bổ sung lý do chọn `all-MiniLM-L6-v2` (384 chiều, nhẹ trên CPU, hợp tiếng Anh) và `batch_size = 32` cùng chunking `200/30`.
- [x] **Baseline TF-IDF & BM25 đã chạy có số Recall@5.**
- [ ] **Hoàn thiện API spec khi tích hợp:** Bổ sung mô tả endpoint gợi ý/hỏi đáp mới vào `Mục 2.7` & `Bảng 2.9` sau khi nối Python ở mốc 20/12.

---

## 4. Giai đoạn 4 — Triển khai & Mốc đóng băng **MVP 20/12/2026**

- [ ] **Cửa chặn 06/12:** Chốt điều khoản dữ liệu + gửi gói mốc 05/12.
- [ ] **Cửa chặn 13/12:** Khóa code, chạy bộ test cuối (Python + API + E2E), đóng băng toàn bộ số liệu.
- [ ] **6 hạng mục bắt buộc của gói MVP 20/12/2026:**
  - [ ] **1. Hệ thống chạy end-to-end:** Vá `JwtAuthGuard` cho `recommendByPantry`, nối NestJS gọi pipeline Python, làm UI gợi ý Top 5 trên Next.js, cập nhật `README.md`, quay **video 3–5 phút**.
  - [x] **2. Bảng số đo chính + script sinh bảng** (`metrics_summary.csv`, `relabel_tools.py`, `rerun_new_query_unlabeled.py`).
  - [ ] **3. Bộ kiểm thử + log:** Python `11/11` đã đạt (`[x]`); còn cài `node_modules`, viết & chạy test NestJS API + E2E (`[ ]`).
  - [x] **4. Bảng đối chiếu đề cương (đạt / điều chỉnh / chưa):** Đã lập bản ngày 03/12 tại `reports/2026-12-03/BANG_DOI_CHIEU_DE_CUONG.md` *(cập nhật lại trạng thái đạt hoàn chỉnh + ký xác nhận ở mốc 20/12)*.
  - [ ] **5. Kịch bản demo 10 phút + video dự phòng** (quay trước `18/12/2026`).
  - [ ] **6. Thư mục `evidence/` trong repo + 4 ảnh web (`Hình 3.1–3.4`) + ảnh gợi ý Top 5**.

---

## 5. Giai đoạn 5 & Tuần 15 — Hoàn thiện quyển & Bảo vệ (`21/12 – 17/01/2027`)

- [x] **Báo cáo trung thực khi embedding chưa thắng tuyệt đối TF-IDF/BM25.**
- [ ] **Cập nhật bản Word cuối (`DATN_Nguyen_Anh_Tuan.docx`):** Cập nhật cột Hiện trạng, chèn 4 ảnh màn hình + ảnh gợi ý Top 5, **Update Field** Mục lục/Danh mục hình/Danh mục bảng.
- [ ] **Làm slide bảo vệ, sửa góp ý GVHD và nộp bản cuối.**

---

## 6. Ba quy tắc cứng & Nề nếp (`kh06.html`)

- [x] **Quy tắc 1:** Giữ stack đã cắt — đã gỡ `redis` khỏi `compose.yaml`, không dùng Celery hay nhiều LLM song song.
- [x] **Quy tắc 2:** Không tuyên bố đánh giá an toàn thực phẩm.
- [x] **Quy tắc 3:** Báo cáo trung thực kết quả thực nghiệm.
- [ ] **Nề nếp:** Commit hằng ngày; giữ nguyên bộ truy vấn không chỉnh sửa theo kết quả; báo cáo GVHD mỗi 2 tuần.
