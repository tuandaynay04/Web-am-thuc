# Thông tin nguồn và điều khoản sử dụng dữ liệu RecipeNLG

## 1. Thông tin chung

- Tên bộ dữ liệu: RecipeNLG.
- Đơn vị phát triển: Poznań University of Technology (PUT), Ba Lan.
- Năm công bố: 2020.
- Ngày đối chiếu điều khoản: 01/12/2026.
- Mục đích sử dụng: Nghiên cứu đồ án tốt nghiệp, phi thương mại.

## 2. Nguồn dữ liệu

Website chính thức:

https://recipenlg.cs.put.poznan.pl/dataset

Nguồn tải thực tế:

https://huggingface.co/datasets/Mahimas/recipenlg

Revision:

38412addeaba309879c96f3129c47cb2f3d53791

Tệp nguồn: RecipeNLG.csv.

## 3. Điều khoản sử dụng

Theo điều khoản công bố trên website chính thức:

- Dữ liệu chỉ được sử dụng cho nghiên cứu phi thương mại và giáo dục.
- Đơn vị phát triển không cung cấp bảo đảm đối với dữ liệu.
- Người nghiên cứu chịu trách nhiệm về việc sử dụng dữ liệu.
- Người tham gia nghiên cứu phải đồng ý với điều khoản trước khi được chia sẻ dữ liệu.

## 4. Phạm vi sử dụng trong đồ án

Đồ án sử dụng 1.000 công thức để nghiên cứu, triển khai và đánh giá các phương pháp truy hồi thông tin.

Dữ liệu gốc và dữ liệu đã xử lý được lưu cục bộ. Repository GitHub lưu mã nguồn, metadata, checksum và các kết quả thống kê phù hợp.

Không sử dụng dataset cho mục đích thương mại.

## 5. Giới hạn xác minh

Đã đối chiếu điều khoản sử dụng của nguồn RecipeNLG chính thức.

Bản sao trên Hugging Face do Mahimas đăng tải không có thông tin giấy phép trong metadata. Chưa xác minh được quyền phân phối lại của người đăng tải.

Việc chấp nhận điều khoản của người nghiên cứu và người tham gia gán nhãn cần được xác nhận trước khi khóa corpus chính thức.

## 6. Tài liệu tham khảo

Bień, M. và cộng sự (2020). RecipeNLG: A Cooking Recipes Dataset for Semi-Structured Text Generation. Proceedings of the 13th International Conference on Natural Language Generation, pp. 22–28.

https://aclanthology.org/2020.inlg-1.4/
## 7. Xác nhận mục đích và phạm vi sử dụng

Ngày cập nhật: 03/12/2026.

Dữ liệu RecipeNLG được sử dụng chỉ cho mục đích
nghiên cứu và thực hiện đồ án tốt nghiệp, không nhằm mục
đích thương mại.

Điều khoản sử dụng được đối chiếu từ trang chính thức của
RecipeNLG (Poznań University of Technology — `recipenlg.cs.put.poznan.pl/dataset`)
và kho dữ liệu `mbien/recipe_nlg` trên Hugging Face:

- Trang chính thức PUT quy định rõ: chỉ cho phép sử dụng cho mục đích
  nghiên cứu phi thương mại và giáo dục; cung cấp theo nguyên trạng
  (*as is*), không kèm bảo đảm; người nghiên cứu chịu hoàn toàn
  trách nhiệm pháp lý khi sử dụng dữ liệu.
- Trên Hugging Face (`mbien/recipe_nlg` và bản sao `Mahimas/recipenlg`),
  trường metadata `license` ghi nhận trạng thái `unknown` do dữ liệu
  được tổng hợp từ nhiều trang công thức web bên ngoài.
- Kết luận áp dụng trong đồ án: toàn bộ dữ liệu thô (`data/raw/`) và
  dữ liệu đã xử lý (`data/processed/`) được giữ **lưu trữ cục bộ,
  không công khai hay phân phối lại trên GitHub**, chỉ phục vụ nghiên
  cứu học thuật nội bộ của đồ án tốt nghiệp.

Nguồn đối chiếu:
- https://recipenlg.cs.put.poznan.pl/dataset
- https://huggingface.co/datasets/mbien/recipe_nlg

Giới hạn xác minh: chưa có văn bản cấp phép riêng từ PUT và bản sao
`Mahimas/recipenlg` không gắn giấy phép phân phối lại (`mirror_redistribution_verified = false`),
nên corpus chỉ khóa dùng nội bộ cục bộ.
