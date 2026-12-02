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

Bộ đánh giá chính thức gồm đúng 50 truy vấn
tìm kiếm công thức dựa trên nguyên liệu sẵn có.

| Nhóm | Số lượng |
|---|---:|
| Tra cứu công thức theo nguyên liệu | 50 |
| Tổng cộng | 50 |

Tất cả truy vấn chính thức có query_type
bằng ingredient_search.

Hai người lập truy vấn độc lập, mỗi người
đề xuất 25 truy vấn, không trao đổi nội dung
trước khi hoàn thành.

Sau khi hợp nhất, loại bỏ các truy vấn trùng
lặp và bổ sung nếu cần để bảo đảm đúng 50
truy vấn khác nhau.

Không chấp nhận các truy vấn có cùng tập
nguyên liệu sau khi chuẩn hóa chữ hoa,
chữ thường, khoảng trắng và thứ tự.

Bộ 50 truy vấn hỗn hợp trước đây gồm:
25 truy vấn nguyên liệu, 10 truy vấn thay thế,
5 truy vấn dinh dưỡng và 10 truy vấn hướng dẫn.

Bộ hỗn hợp được giữ lại làm tập thăm dò
(Pilot Evaluation), không thuộc bộ kiểm thử
chính thức.

Không sao chép truy vấn từ tập thăm dò
sang bộ kiểm thử chính thức.

Bộ kiểm thử chính thức dự kiến lưu tại:
evaluation/queries/official/ingredient_queries_50.json.

## 4. Tiêu chí xác định công thức liên quan

Công thức liên quan phải đáp ứng nhu cầu
tìm kiếm món ăn dựa trên nguyên liệu sẵn có.

Việc đánh giá phải xem xét:

- Mức độ phù hợp của nguyên liệu đầu vào.
- Vai trò của nguyên liệu trong công thức.
- Các nguyên liệu bắt buộc còn thiếu.
- Những điều kiện bổ sung trong truy vấn.
- Nội dung công thức gốc trong corpus.

Không mặc định một công thức là liên quan
chỉ vì có một nguyên liệu trùng khớp.

Không giới hạn mỗi truy vấn chỉ có một
công thức liên quan.

Cần phân biệt công thức liên quan với
công thức đủ nguyên liệu để chế biến.

Một công thức có thể liên quan nhưng
vẫn thiếu một số nguyên liệu bắt buộc.

Không tự suy diễn phương án thay thế,
định lượng hoặc thông tin không có căn cứ.

Hai người gán nhãn phải thống nhất tiêu chí
chi tiết trước khi thực hiện đánh giá độc lập.

## 5. Quy trình gán nhãn

1. Hai người lập truy vấn độc lập.
2. Hợp nhất và lựa chọn đúng 50 truy vấn.
3. Kiểm tra trùng lặp với tập thăm dò.
4. Thống nhất hướng dẫn gán nhãn.
5. Hai người đánh giá độc lập trên cùng corpus.
6. Lưu kết quả gán nhãn riêng của từng người.
7. Đối chiếu và giải quyết các bất đồng.
8. Lưu danh sách ID công thức liên quan.
9. Kiểm tra tính hợp lệ của bộ đánh giá.
10. Khóa truy vấn và nhãn chuẩn trước thực nghiệm.

Cần ghi nhận người thực hiện, ngày thực hiện,
phiên bản corpus và phương pháp gán nhãn.

Việc gán nhãn phải hướng tới xác định đầy đủ
các công thức liên quan trong corpus.

Nếu sử dụng tập ứng viên để giảm công sức
gán nhãn, phải mô tả cách tạo tập ứng viên
và hạn chế của nhãn chuẩn chưa đầy đủ.

Không sử dụng kết quả xếp hạng của hệ thống
đang đánh giá làm căn cứ duy nhất để tạo nhãn.

AI chỉ được sử dụng để hỗ trợ kỹ thuật,
không thay thế hai người đánh giá độc lập.

Các truy vấn không có công thức liên quan
phải được ghi nhận riêng.

Không loại bỏ truy vấn chỉ vì hệ thống
không truy hồi được công thức phù hợp.

## 6. Phương pháp so sánh

- Baseline TF-IDF.
- Baseline BM25.
- Matching-only.
- Matching kết hợp embedding.
- Matching kết hợp embedding và RAG.

Các phương pháp sử dụng cùng corpus và cùng bộ truy vấn đánh giá đã khóa.

## 7. Chỉ số đánh giá

Hai nhóm chỉ số chính:

- Recall@5.
- Name Feasibility Rate.

Recall@5 của một truy vấn bằng số công thức
liên quan xuất hiện trong 5 kết quả đầu tiên
chia cho tổng số công thức liên quan trong
nhãn chuẩn của truy vấn.

Recall@5 trung bình được tính trên các
truy vấn có ít nhất một công thức liên quan.

Báo cáo số truy vấn được sử dụng để tính
Recall@5 và số truy vấn không có nhãn liên quan.

Không âm thầm loại bỏ các truy vấn không
có công thức liên quan.

Name Feasibility Rate đo tỷ lệ lượt gợi ý
đủ tên nguyên liệu bắt buộc.

Báo cáo bổ sung Ingredient Coverage và
Query Success Rate theo định nghĩa tại mục 12.

Đối với RAG, Recall@5 được đo trên danh sách
công thức truy hồi, không phải văn bản sinh ra.

Chất lượng câu trả lời RAG được đánh giá riêng.

## 8. Nguyên tắc thực nghiệm

- Không thay đổi bộ truy vấn sau khi quan sát kết quả thực nghiệm.
- Không điều chỉnh tham số dựa trên bộ kiểm thử đã khóa.
- Sử dụng tập phát triển riêng nếu cần điều chỉnh thuật toán.
- Lưu kết quả top-5 và Recall@5 của từng truy vấn.
- Lưu phiên bản mã nguồn, tham số, môi trường và lệnh chạy.
- Báo cáo trung thực cả trường hợp embedding không vượt baseline.

## 9. Hạn chế hiện tại

Corpus chưa được Việt hóa toàn bộ.

Một số tên nguyên liệu vẫn chứa mô tả
định lượng hoặc cách sơ chế.

Dữ liệu chưa có trường dinh dưỡng chuyên biệt.

Còn 5 lượt nguyên liệu được đánh dấu NEEDS_REVIEW.

Điều khoản sử dụng RecipeNLG cho mục đích
nghiên cứu và giáo dục phi thương mại
đã được ghi nhận trong corpus metadata.

Tuy nhiên, quyền phân phối của bản sao
Mahimas và việc chấp nhận điều khoản
từ nguồn chính thức chưa được xác nhận.

Corpus chưa đủ điều kiện khóa chính thức.

Việc chuyển sang nguồn dữ liệu chính thức
đang tạm hoãn do chưa truy cập được trang tải.

## 10. Trạng thái thực hiện ngày 02/12/2026

- Đã xây dựng corpus 1.000 công thức RecipeNLG.
- Đã triển khai TF-IDF, BM25 và Matching Retrieval.
- Đã triển khai Semantic Retrieval và Hybrid Retrieval.
- Đã triển khai RAG V1 đến V4.
- Đã xây dựng chương trình tính Recall@5.
- Đã thực nghiệm sơ bộ trên 50 truy vấn hỗn hợp.
- Đã phân tích trường hợp truy hồi thành công và thất bại.
- Đã kiểm thử có kiểm soát trên 90 lượt truy vấn.
- Đã cập nhật validator yêu cầu đúng 50 truy vấn nguyên liệu.
- Đã kiểm thử validator thành công 14/14 trường hợp.
- Đã lưu log kiểm thử phần mềm.

Minh chứng kiểm thử validator:
reports/2026-12-02/logs/test_validate_official.log.

Corpus đã có checksum kiểm tra toàn vẹn,
nhưng chưa được khóa chính thức về
điều kiện sử dụng.

Bộ 50 truy vấn hỗn hợp có hỗ trợ AI
chỉ phục vụ phát triển và thực nghiệm sơ bộ.

Bộ 50 truy vấn nguyên liệu chính thức
đang trong giai đoạn chuẩn bị.

Chưa có nhãn độc lập được xác nhận.

Chưa công bố Recall@5 chính thức.

## 11. Phân biệt Hit@5 và Recall@5

Hit@5 xác định công thức mục tiêu có xuất hiện
trong năm kết quả đầu tiên hay không.

Recall@5 đo tỷ lệ công thức liên quan được truy hồi
trong năm kết quả đầu tiên so với toàn bộ công thức
liên quan đã được xác định trong nhãn chuẩn.

Không sử dụng Hit@5 của bộ thử nghiệm sơ bộ
để thay thế Recall@5 chính thức.

## 12. Đánh giá khả năng gợi ý món ăn

Ingredient Coverage được tính bằng số tên
nguyên liệu bắt buộc người dùng đang có
chia cho tổng số tên nguyên liệu bắt buộc
của công thức.

Một công thức đủ tên nguyên liệu khi không
còn tên nguyên liệu bắt buộc nào bị thiếu.

Name Feasibility Rate được tính bằng số
lượt gợi ý đủ tên nguyên liệu chia cho
tổng số lượt gợi ý thực tế.

Query Success Rate được tính bằng số
truy vấn tìm được ít nhất một công thức
đủ tên nguyên liệu chia cho tổng số truy vấn.

Sử dụng cùng quy tắc chuẩn hóa nguyên liệu
và cùng tiêu chí xác định nguyên liệu bắt buộc
cho tất cả cấu hình thực nghiệm.

Không tự động coi nguyên liệu còn thiếu
là có sẵn hoặc có thể thay thế.

Báo cáo số kết quả thực tế được trả về,
bao gồm truy vấn không có kết quả.

Các chỉ số trên chỉ đánh giá khả thi
ở cấp độ tên nguyên liệu.

Chưa đánh giá đầy đủ định lượng,
chất lượng nguyên liệu, dụng cụ,
thời gian hoặc điều kiện chế biến.

Không diễn giải Name Feasibility Rate
là tỷ lệ chắc chắn nấu được món ăn.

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

Các cấu hình chính thức phải sử dụng cùng:

- Corpus đã khóa.
- Bộ 50 truy vấn nguyên liệu.
- Nhãn chuẩn.
- Tiêu chí đánh giá khả thi.
- Cách tính chỉ số.
- Giá trị Top-K bằng 5.

Nếu cấu hình bổ sung RAG không thay đổi
danh sách công thức truy hồi thì Recall@5
có thể bằng cấu hình truy hồi trước đó.

Không coi RAG là cải tiến Recall@5 nếu
không có thay đổi trong kết quả truy hồi.

RAG V4 sử dụng truy hồi dựa trên bằng chứng
cho nhóm câu hỏi thay thế nguyên liệu.

Nhóm câu hỏi thay thế, dinh dưỡng và
hướng dẫn chế biến được đánh giá riêng
trong thực nghiệm bổ sung về trợ lý RAG.

Không gộp kết quả các nhóm này vào
Recall@5 chính thức của 50 truy vấn nguyên liệu.

Không lựa chọn cấu hình hoặc tối ưu tham số
dựa trên bộ kiểm thử chính thức.
