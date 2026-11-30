# GIAO THỨC ĐÁNH GIÁ HỆ THỐNG TRUY HỒI CÔNG THỨC

## 1. Mục tiêu

Đánh giá khả năng truy hồi công thức nấu ăn phù hợp với nhu cầu của người dùng và so sánh hiệu quả giữa các phương pháp truy hồi thông tin.

## 2. Dữ liệu thực nghiệm

- Dataset: RecipeNLG.
- Phiên bản corpus dự kiến: v1.0.
- Số công thức: 1.000.
- Tổng lượt nguyên liệu: 7.467.
- Số tên nguyên liệu khác nhau: 2.512.
- Ngôn ngữ corpus hiện tại: tiếng Anh.
- Trường định danh: source_row_id.
- Trường tên nguyên liệu chuẩn hóa: canonical_name.
- Tệp corpus: data/processed/recipenlg_canonical.json.
- Tệp kiểm tra toàn vẹn: evaluation/corpus/checksums.sha256.

Corpus chỉ được khóa chính thức sau khi hoàn thành các điều kiện sử dụng dữ liệu.

## 3. Bộ truy vấn đánh giá

Dự kiến xây dựng 50 truy vấn thuộc bốn nhóm:

| Nhóm | Số lượng dự kiến |
|---|---:|
| Tra cứu công thức theo nguyên liệu | 25 |
| Thay thế nguyên liệu | 10 |
| Giá trị dinh dưỡng | 5 |
| Hướng dẫn nấu ăn | 10 |
| Tổng cộng | 50 |

Tỷ lệ trên là phương án đề xuất trước thực nghiệm.

Hai người lập truy vấn độc lập, không trao đổi nội dung câu hỏi trước khi hoàn thành. Sau đó hợp nhất, loại bỏ câu trùng lặp và thống nhất bộ 50 truy vấn cuối cùng.

## 4. Tiêu chí xác định công thức liên quan

Một công thức được đánh giá là liên quan nếu nội dung công thức đáp ứng yêu cầu được nêu trong truy vấn.

- Tra cứu theo nguyên liệu: công thức phù hợp với nguyên liệu và các điều kiện được yêu cầu. Ghi nhận riêng những nguyên liệu còn thiếu.
- Thay thế nguyên liệu: nội dung nguồn phải có căn cứ hỗ trợ phương án thay thế.
- Dinh dưỡng: chỉ xác nhận đáp án khi có dữ liệu dinh dưỡng hoặc nguồn thông tin phù hợp.
- Hướng dẫn nấu: công thức có nội dung hướng dẫn đáp ứng yêu cầu của truy vấn.

Không suy diễn hoặc tự tạo thông tin không có căn cứ từ dữ liệu.

## 5. Quy trình gán nhãn

1. Hai người lập danh sách truy vấn độc lập.
2. Hợp nhất và lựa chọn 50 truy vấn.
3. Hai người đánh giá mức độ liên quan của công thức độc lập.
4. Lưu kết quả gán nhãn riêng của từng người.
5. Đối chiếu và giải quyết các trường hợp bất đồng.
6. Lưu danh sách ID công thức liên quan cho từng truy vấn.
7. Kiểm tra và khóa bộ truy vấn cùng nhãn chuẩn trước thực nghiệm.

Không sử dụng kết quả xếp hạng của hệ thống đang đánh giá làm căn cứ duy nhất để tạo nhãn chuẩn.

Các truy vấn không có công thức liên quan hoặc thiếu dữ liệu hỗ trợ phải được ghi nhận riêng. Quy tắc xử lý phải được thống nhất trước khi khóa bộ đánh giá.

## 6. Phương pháp so sánh

- Baseline TF-IDF.
- Baseline BM25.
- Matching-only.
- Matching kết hợp embedding.
- Matching kết hợp embedding và RAG.

Các phương pháp sử dụng cùng corpus và cùng bộ truy vấn đánh giá đã khóa.

## 7. Chỉ số đánh giá

Recall@5 của một truy vấn bằng số công thức liên quan xuất hiện trong 5 kết quả đầu tiên chia cho tổng số công thức liên quan đã được xác định trong nhãn chuẩn.

Recall@5 trung bình được tính trên các truy vấn có ít nhất một công thức liên quan.

Báo cáo riêng số truy vấn không có đáp án được hỗ trợ bởi corpus, không âm thầm loại bỏ chúng.

Đối với RAG, Recall@5 được đo trên danh sách công thức truy hồi. Chất lượng câu trả lời sinh ra cần được đánh giá riêng.

## 8. Nguyên tắc thực nghiệm

- Không thay đổi bộ truy vấn sau khi quan sát kết quả thực nghiệm.
- Không điều chỉnh tham số dựa trên bộ kiểm thử đã khóa.
- Sử dụng tập phát triển riêng nếu cần điều chỉnh thuật toán.
- Lưu kết quả top-5 và Recall@5 của từng truy vấn.
- Lưu phiên bản mã nguồn, tham số, môi trường và lệnh chạy.
- Báo cáo trung thực cả trường hợp embedding không vượt baseline.

## 9. Hạn chế hiện tại

Corpus chưa được Việt hóa toàn bộ.

Một số tên nguyên liệu vẫn chứa mô tả định lượng hoặc cách sơ chế.

Dữ liệu chưa có trường dinh dưỡng chuyên biệt.

Còn 5 lượt nguyên liệu được đánh dấu NEEDS_REVIEW.

Quyền phân phối của bản sao Hugging Face và việc chấp nhận điều khoản sử dụng cần được xác nhận.

## 10. Trạng thái

Giao thức đánh giá đang ở phiên bản dự thảo, chưa khóa corpus, chưa hoàn thành bộ 50 truy vấn và chưa chạy thực nghiệm truy hồi.