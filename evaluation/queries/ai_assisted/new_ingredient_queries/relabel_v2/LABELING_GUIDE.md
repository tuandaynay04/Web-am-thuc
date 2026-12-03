# Hướng dẫn gán nhãn hai chiều — N001–N050 (relabel_v2)

Bộ nhãn dự thảo ngày 03/12/2026 (86 liên quan / 1.720 chưa chắc chắn) không còn. Thư mục này chứa tập ứng viên dựng lại và hai phiếu gán nhãn để hai người gán nhãn độc lập, theo mục 4–5 của [EVALUATION_PROTOCOL.md](../../../../EVALUATION_PROTOCOL.md).

## Tệp trong thư mục

| Tệp | Nội dung |
|---|---|
| `candidate_pool.json` | 1.224 cặp truy vấn – công thức, có ghi nguồn ứng viên. **Người gán nhãn không mở tệp này.** |
| `label_sheet_A.csv` | Phiếu cho người gán nhãn A |
| `label_sheet_B.csv` | Phiếu cho người gán nhãn B (cùng 1.224 cặp, khác thứ tự) |
| `metadata.json` | Cách dựng pool, số cặp, checksum |

Sinh lại bằng: `python -u evaluation/scripts/prepare_relabel_pool.py`.

## Cách dựng tập ứng viên

Với mỗi truy vấn, lấy Top 10 của 4 nguồn rồi gộp, bỏ trùng:

- MATCH: đối sánh tên nguyên liệu (`MatchingRetriever`), không phụ thuộc vào các hệ thống được đánh giá
- TFIDF: baseline TF-IDF
- C1: BM25 + coverage
- C2: Hybrid RRF + coverage (C3 dùng chung tầng truy hồi với C2)

Kết quả: 1.224 cặp, mỗi truy vấn 16–30 ứng viên. Top 5 của TF-IDF, C1, C2, C3 đều nằm trong pool. Giới hạn: công thức liên quan nằm ngoài Top 10 của cả 4 nguồn sẽ không được gán nhãn, nên Recall@5 tính trên pool này là cận trên so với Recall trên toàn corpus.

## Quy tắc gán nhãn

Mỗi dòng là một cặp (tập nguyên liệu người dùng có, một công thức). Điền cột `label`:

- `1` — Liên quan: công thức là một gợi ý hợp lý cho người đang có các nguyên liệu trong cột `pantry`; các nguyên liệu đó đóng vai trò chính trong món.
- `0` — Không liên quan.

Không để trống, không dùng nhãn "chưa chắc chắn". Trường hợp phân vân thì vẫn chọn 0 hoặc 1 và ghi lý do vào cột `note`.

Tiêu chí (theo mục 4 của giao thức):

1. Xét mức độ phù hợp của nguyên liệu đầu vào và vai trò của chúng trong công thức (nguyên liệu chính hay chỉ là gia vị phụ).
2. Không coi là liên quan chỉ vì trùng một nguyên liệu (ví dụ trùng "egg" trong một công thức bánh không dùng nguyên liệu nào khác trong pantry).
3. Một công thức có thể liên quan dù còn thiếu nguyên liệu bắt buộc. "Liên quan" khác với "đủ nguyên liệu để nấu".
4. Không tự suy diễn nguyên liệu thay thế, định lượng hay thông tin không có trong cột `ingredients` / `directions`.
5. Một truy vấn có thể có nhiều hoặc không có công thức liên quan nào.

## Quy trình

1. Hai người đọc hướng dẫn này và thống nhất tiêu chí **trước** khi gán. Có thể cùng thử trên N001 rồi xoá nhãn thử.
2. Mỗi người làm trên phiếu của mình, **không trao đổi, không xem phiếu của người kia**, không chạy hệ thống để xem thứ hạng.
3. Không sửa các cột khác ngoài `label` và `note`. Lưu lại đúng định dạng CSV (UTF-8).
4. Đổi tên tệp khi nộp: `label_sheet_A_<tên người>.csv`, `label_sheet_B_<tên người>.csv`, ghi ngày hoàn thành.
5. Sau khi có cả hai phiếu: tính độ đồng thuận (Cohen's kappa), lập danh sách cặp bất đồng, hai người thảo luận để chốt nhãn cuối, rồi khoá bộ nhãn (qrels) trước khi tính Recall@5.

AI chỉ hỗ trợ kỹ thuật (dựng pool, tính kappa, tổng hợp); không dùng AI để gán nhãn thay người.

## Nhãn AI (bộ thứ ba, không thay hai người gán)

`label_sheet_AI.csv` là nhãn do AI (Claude) gán ngày 03/12/2026, cột `note` ghi `AI_ASSISTED`; danh sách ID liên quan và quy tắc AI dùng nằm trong `ai_labels_relevant_ids.txt`. Quy tắc: công thức liên quan khi dùng khoảng một nửa số nguyên liệu trong pantry trở lên (n=1→1, n=2→2, n=3–4→2, n=5–6→3, n=7–8→4) như nguyên liệu thật sự và có nguyên liệu chính của pantry; gia vị dạng bột/muối và hỗn hợp đóng gói không tính là trùng nguyên liệu chính.

- Người gán A và B **không mở** tệp này và `ai_labels_relevant_ids.txt` cho tới khi nộp phiếu.
- Số liệu tính từ nhãn AI chỉ là số tạm, phải ghi rõ "nhãn AI, chưa qua người kiểm" khi trình bày.

## Lệnh

```
python evaluation/scripts/relabel_tools.py agree    <phiếu A> <phiếu B>
python evaluation/scripts/relabel_tools.py freeze   <phiếu A> <phiếu B> --resolved <disagreements đã điền final_label>
python evaluation/scripts/relabel_tools.py evaluate --qrels <qrels_final/qrels.json> --tag two_annotator
python evaluation/scripts/relabel_tools.py evaluate --labels label_sheet_AI.csv --tag ai_assisted
```
