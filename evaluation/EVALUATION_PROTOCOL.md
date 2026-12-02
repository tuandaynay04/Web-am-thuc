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

## 10. Trạng thái thực hiện ngày 02/12/2026

- Đã xây dựng corpus 1.000 công thức RecipeNLG.
- Đã triển khai TF-IDF, BM25 và Matching Retrieval.
- Đã triển khai Semantic Retrieval và Hybrid Retrieval.
- Đã triển khai RAG V1 đến V4.
- Đã xây dựng chương trình tính Recall@5.
- Đã thực nghiệm sơ bộ trên 50 truy vấn dự thảo.
- Đã phân tích các trường hợp truy hồi thành công và thất bại.
- Đã kiểm thử khả năng gợi ý món đủ nguyên liệu trên 90 lượt truy vấn.
- Đã lưu mã nguồn, commit và log thực nghiệm.

Corpus đã có checksum phục vụ kiểm tra toàn vẹn,
nhưng chưa được khóa chính thức về điều kiện sử dụng.

Bộ 50 truy vấn hiện tại được xây dựng với sự hỗ trợ
của AI, phục vụ phát triển và thực nghiệm sơ bộ.
Bộ này không thay thế bộ truy vấn do hai người
lập độc lập.

Chưa có nhãn liên quan độc lập được xác nhận.
Do đó, chưa công bố Recall@5 chính thức.

## 11. Phân biệt Hit@5 và Recall@5

Hit@5 xác định công thức mục tiêu có xuất hiện
trong năm kết quả đầu tiên hay không.

Recall@5 đo tỷ lệ công thức liên quan được truy hồi
trong năm kết quả đầu tiên so với toàn bộ công thức
liên quan đã được xác định trong nhãn chuẩn.

Không sử dụng Hit@5 của bộ thử nghiệm sơ bộ
để thay thế Recall@5 chính thức.

## 12. Đánh giá khả năng gợi ý món ăn

Ingredient Coverage được tính bằng số tên nguyên liệu
bắt buộc mà người dùng đang có chia cho tổng số tên
nguyên liệu bắt buộc của công thức.

Một công thức được xem là đủ tên nguyên liệu khi
không còn tên nguyên liệu bắt buộc nào bị thiếu.

Name Feasibility Rate được tính bằng số lượt gợi ý
đủ tên nguyên liệu chia cho tổng số lượt gợi ý.

Query Success Rate được tính bằng số truy vấn tìm
được ít nhất một công thức đủ tên nguyên liệu
chia cho tổng số truy vấn.

Các chỉ số này chưa đánh giá đầy đủ định lượng,
chất lượng nguyên liệu hoặc điều kiện chế biến.

## 13. Kiểm thử có kiểm soát trên corpus

Chọn 30 công thức từ nhóm công thức có ít nhất
4 tên nguyên liệu bắt buộc, sử dụng random seed 42.

Mỗi công thức được kiểm thử trong ba trường hợp:

- FULL_100: cung cấp toàn bộ tên nguyên liệu.
- PARTIAL_75: cung cấp khoảng 75% tên nguyên liệu.
- PARTIAL_50: cung cấp khoảng 50% tên nguyên liệu.

Tổng cộng 90 lượt truy vấn, Top-K bằng 5.

Số nguyên liệu đầu vào được làm tròn xuống.
Báo cáo tỷ lệ nguyên liệu đầu vào thực tế.

Tiêu chí đạt: cả 30 truy vấn FULL_100 phải tìm
được ít nhất một công thức có Coverage bằng 1.

Kết quả ngày 02/12/2026: 30/30 truy vấn đạt.

Do đầu vào được tạo từ chính corpus, đây là
kiểm thử có kiểm soát, không phải đánh giá độc lập.

## 14. Đánh giá chất lượng câu trả lời RAG

Đánh giá riêng các tiêu chí:

- Correctness: tính đúng đắn.
- Groundedness: mức độ bám sát nguồn.
- Completeness: tính đầy đủ.
- Relevance: mức độ phù hợp câu hỏi.
- Abstention: khả năng từ chối khi thiếu bằng chứng.

Phân biệt câu trả lời trích xuất từ nguồn và
câu trả lời do mô hình ngôn ngữ sinh ra.

Không mặc định câu trả lời sinh ra là chính xác
chỉ vì hệ thống đã truy hồi được ngữ cảnh phù hợp.

## 15. Nguyên tắc so sánh cấu hình

Các cấu hình chính thức phải sử dụng cùng corpus,
bộ truy vấn, nhãn chuẩn và cách tính chỉ số.

Nếu cấu hình bổ sung RAG không thay đổi danh sách
công thức truy hồi thì Recall@5 có thể bằng
cấu hình truy hồi trước đó.

RAG V4 sử dụng truy hồi dựa trên bằng chứng
cho nhóm câu hỏi thay thế nguyên liệu.
Kết quả của V4 được báo cáo riêng như một
biến thể thực nghiệm bổ sung.

Không lựa chọn cấu hình dựa trên việc tối ưu
kết quả của bộ kiểm thử chính thức.
