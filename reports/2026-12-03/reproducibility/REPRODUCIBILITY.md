# HUONG DAN TAI LAP THUC NGHIEM

## 1. Thong tin chung

- Du an: Web-am-thuc
- Sinh vien: Nguyen Anh Tuan
- Han cap nhat: 05/12/2026
- Ngay thu thap minh chung: 03/12/2026 (UTC+7)
- Trang thai: EXPLORATORY_DRAFT
- Danh gia chinh thuc: CHUA DAT

## 2. Moi truong

- Ubuntu 24.04.5 LTS tren WSL2
- Kernel: 6.18.58.1-microsoft-standard-WSL2
- CPU: Intel Core i7-8850H @ 2.60GHz
- Logical CPUs available: 6
- RAM: 7.8 GiB
- Python: 3.12.3
- PyTorch: 2.15.0+cpu
- Transformers: 5.25.0
- Tokenizers: 0.23.3
- Semantic model: sentence-transformers/all-MiniLM-L6-v2
- Generation model: google/flan-t5-base
- Semantic seed: 42

Chi tiet thu vien: environment.txt

## 3. Du lieu va so mau

- Corpus: 1000 cong thuc RecipeNLG
- Semantic index: 1067 chunks
- So truy van nguyen lieu: 50
- Truy van tai su dung tu pilot: 25
- Truy van moi AI-assisted: 25
- Truy van du dieu kien tinh Recall: 36
- Truy van chua co nhan duong: 14
- Tong cap truy van-cong thuc duoc xem xet: 424
- Nhan RELEVANT du thao: 116
- Nhan NOT_RELEVANT du thao: 16
- Nhan UNCERTAIN: 292
- Nhan doc lap boi con nguoi: 0

Bo nhan duoc dong bang de danh gia tham do.
Khong phai bo nhan chinh thuc.

## 4. Cau hinh thuc nghiem

C1: BM25 + ingredient coverage reranking.

C2: BM25 + semantic retrieval + RRF
    + ingredient coverage reranking.

C3: C2 + RAG V4 evidence extraction
    va tra loi dua tren nguyen lieu.

C2 va C3 dung chung phuong phap truy hoi
doi voi ingredient_search.

## 5. Dieu kien tien quyet

- Co ma nguon dung phien ban commit.
- Co corpus va bo nhan dung checksum.
- Co Python virtual environment va thu vien tuong ung.
- Co cac model checkpoints can thiet trong cache.
- Co quyen su dung du lieu phu hop.

Tai lieu nay khong cap quyen phan phoi lai dataset.

## 6. Kiem tra tinh toan ven

Chay tu thu muc goc cua repository:

source .venv/bin/activate

sha256sum -c \
reports/2026-12-03/reproducibility/source_checksums.sha256

sha256sum -c \
reports/2026-12-03/reproducibility/result_checksums.sha256

sha256sum -c \
reports/2026-12-03/reproducibility/demo_checksums.sha256

(
    cd evaluation/queries/ai_assisted/draft_qrels
    sha256sum -c checksums.sha256
)

Tieu chi: Tat ca file phai bao OK.

## 7. Tai lap danh gia tham do

Can sao luu ket qua va log cu truoc khi chay,
vi script co the ghi de file ket qua.

set -o pipefail

python -u evaluation/scripts/evaluate_extended_draft.py \
    2>&1 | tee /tmp/extended_draft_rerun.log

Ket qua tham chieu:

C1 Recall@5: 72.3049%
C2 Recall@5: 60.8664%
C3 Recall@5: 60.8664%

Recall duoc tinh tren 36 truy van co nhan duong.

Khong tinh 14 truy van chua co nhan duong
thanh Recall bang 0.

Thoi gian truy hoi co the thay doi giua cac lan chay.

## 8. Xuat minh chung Top-K

python evaluation/scripts/export_extended_topk_demo.py

Ket qua mong doi:

- Queries: 50
- Configurations: 3
- Top-K rows: 750
- C2 wins: 3
- C2 losses: 7
- Ties: 26
- Excluded: 14
- C2/C3 same ordered Top 5: 50

## 9. Demo truy hoi truc tiep

python -u evaluation/scripts/demo_extended_topk_live.py

Ba truy van:

- I002: Hybrid win
- I025: Hybrid loss
- I026: No supported evidence

Minh chung da ghi nhan:

- Top 5 ordered matches: 9/9
- RAG answer status matches: 3/3
- Exit code: 0

Ket qua 9/9 chi ap dung cho ba truy van demo,
khong dai dien cho toan bo 50 truy van.

## 10. Cac ca thua

I007, I008, I021, I025, I030, I035, I043.

Chi tiet:
reports/2026-12-03/topk_demo/losing_cases.csv

## 11. Ket qua tho

reports/2026-12-02/extended_draft/
reports/2026-12-02/logs/extended_draft_evaluation.log
reports/2026-12-03/topk_demo/
reports/2026-12-03/reproducibility/

## 12. Tieu chi dat va chua dat

DAT TRONG PHAM VI THAM DO:

- Corpus co 1000 cong thuc.
- Co 50 truy van nguyen lieu tham do.
- Co bang ket qua ba cau hinh.
- Co day du 7 ca thua.
- Demo truc tiep thanh cong.
- Top 5 demo khop 9/9.
- Ma nguon Python khop commit 54/54.
- Co log, checksum va ket qua tho.

CHUA DAT YEU CAU CHINH THUC:

- Chua xac minh hoan tat giay phep nguon du lieu.
- Chua co bo 50 truy van do hai nguoi lap doc lap.
- Chua co bo nhan chinh thuc duoc khoa.
- Chua co Recall@5 chinh thuc.

## 13. Gioi han

- Bo nhan AI-assisted, chua duoc xac nhan doc lap.
- 292/424 cap co nhan UNCERTAIN.
- Candidate pool khong day du.
- Unjudged@5 cao: 84.0% den 86.4%.
- Name feasibility rate: 0% o ca ba cau hinh.
- Chua xac minh du luong nguyen lieu.
- 25 truy van duoc tai su dung tu pilot.
- C2 va C3 khong phai hai phuong phap truy hoi doc lap.
- Demo ba truy van khong chung minh tai lap toan bo 50.
- Khong suy dien ket qua tham do thanh ket qua chinh thuc.
- Chua hoan tat tich hop truy hoi va tro ly vao website.


## 14. Phien ban ma nguon

Commit: ff0bb4caa55ba4ddb53698bf884532b8fadb6120
Branch: main

Chi tiet: source_version.txt
