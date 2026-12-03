# BẢNG ĐỐI CHIẾU ĐỀ CƯƠNG ĐỒ ÁN TỐT NGHIỆP

- **Sinh viên thực hiện:** Nguyễn Anh Tuấn — Lớp: 64HTTT4 — MSV: 2251162199
- **Đề tài:** Xây dựng hệ thống gợi ý công thức món ăn dựa trên nguyên liệu sẵn có sử dụng kỹ thuật truy hồi thông tin
- **GVHD:** ThS. Tạ Chí Hiếu
- **Ngày đối chiếu:** 03/12/2026 (phục vụ mốc kiểm tra 05/12/2026)

| STT | Hạng mục trong đề cương / kế hoạch thực hiện | Trạng thái | Kết quả / Minh chứng hiện có | Ghi chú / Lý do điều chỉnh |
|---:|---|---|---|---|
| 1 | **Nguồn dữ liệu tối thiểu 1.000 công thức** (tên nguồn, điều khoản, mẫu bản ghi; không dùng Knorr làm nguồn) | **Điều chỉnh (đang chốt)** | Đã thu thập và chuẩn hóa 1.000 công thức từ RecipeNLG (`recipenlg_canonical.json`, SHA-256 `196ee9ba...`, 2 mẫu ở Phụ lục A); ghi rõ Knorr `[1]` chỉ tham khảo giao diện. | Đã đối chiếu 5 điều khoản phi thương mại ngày 02/12 (`LICENSE_NOTES.md`), còn trạng thái chờ xác minh quyền phân phối lại của bản sao `Mahimas/recipenlg` (mốc chốt 06/12). |
| 2 | **Tiền xử lý và chuẩn hóa nguyên liệu** | **Đạt** | `prepare_dataset.py`, `normalize_dataset.py`, `apply_ingredient_names.py` → 7.467 lượt nguyên liệu; giảm 2.652 → 2.512 tên nguyên liệu duy nhất. | Tuân thủ nguyên tắc không tự ý quy đổi gam đối với đơn vị nấu ăn/đóng gói. |
| 3 | **Bộ 50 truy vấn & nhãn đánh giá** | **Điều chỉnh** | Có 50 truy vấn `N001–N050` (`ingredient_search`), pooling 1.224 cặp, bộ nhãn AI (`label_sheet_AI.csv`: 323 liên quan, 901 không liên quan). | Thu hẹp tập chính thức từ 4 nhóm câu hỏi (đã tách thành Pilot) về `ingredient_search`; theo trao đổi với GVHD ngày 03/12, dùng `label_sheet_AI.csv` làm 1 bên + bổ sung 1 lượt người xác thực (`label_sheet_A.csv`). |
| 4 | **Pipeline truy hồi đa cấu hình & trợ lý trích xuất minh chứng** | **Đạt** | Cài đặt `TF-IDF`, `C1` (BM25 + Coverage), `C2` (Hybrid RRF + ChromaDB + Coverage), `C3` (`RAGPipelineV4` trích xuất minh chứng). | Nhánh nguyên liệu bỏ gọi LLM và bỏ hoàn toàn tuyên bố đánh giá an toàn thực phẩm để tránh bịa đặt thông tin. |
| 5 | **Đo Recall@5, so sánh trung thực & phân tích ca thắng/thua** | **Đạt (theo nhãn AI)** | `Bảng 3.8–3.10`: `TF-IDF` (48,85%), `C1` (48,51%), `C2/C3` (51,64%); phân tích thắng `N031` và thua `N018`, `N022`; demo Top-5 (`demo_top5_current.log`). | Sẽ chạy lại `relabel_tools.py evaluate` để cập nhật bảng sau khi hoàn tất lượt xác thực nhãn của người thực hiện. |
| 6 | **Kiến trúc gọn nhẹ (cắt bỏ thành phần dư)** | **Đạt** | `compose.yaml` chỉ giữ PostgreSQL (đã gỡ `redis`); 1 vector store ChromaDB; 1 embedding model `all-MiniLM-L6-v2`. | Đã bổ sung giải trình cắt bỏ Redis/queue/đa LLM vào Mục 2.5 của báo cáo Word. |
| 7 | **CSDL quan hệ & Ứng dụng Web (Next.js + NestJS)** | **Đạt phần khung** | Schema 9 bảng (`schema.prisma`), 8 module API NestJS (`/auth`, `/recipes`, `/pantry`, `/favorites`, `/reviews`, ...), các trang giao diện Next.js. | Đã xây dựng xong phần CRUD/Auth/Pantry/Admin; phần trang gợi ý và nối endpoint API vào pipeline Python thuộc mốc MVP 20/12. |
| 8 | **Tích hợp đầu cuối Web–API–Python & Kiểm thử E2E** | **Chưa (Mốc 20/12)** | Đã đạt 11/11 bộ test Python (`reports/2026-12-01..03/logs/`). | Việc tích hợp API gọi pipeline Python, gắn `JwtAuthGuard` cho `recommendByPantry`, kiểm thử API NestJS/E2E, ảnh web và video demo thực hiện trước 20/12. |
| 9 | **Báo cáo ĐATN 4 chương + Phụ lục** | **Đạt bản thảo đầy đủ** | `Tuan-DATN/DATN_Nguyen_Anh_Tuan.docx` đã hoàn chỉnh lời cảm ơn, Chương 1–4, 9 phương trình OMML, Phụ lục A–C. | Còn điền `Mã số` ngành (hỏi Khoa) và chèn 4 ảnh màn hình web sau khi tích hợp xong. |

**Xác nhận của sinh viên thực hiện:** ___________________________ *(Nguyễn Anh Tuấn)*
