// Khung quyển ĐATN theo "Hướng dẫn trình bày ĐATN" (ĐH Thủy Lợi, 2020).
// Số liệu lấy từ báo cáo tiến độ T12, evaluation/corpus/metadata.json, apps/api (schema + controllers).
// Đoạn tô vàng = hướng dẫn để sinh viên tự viết, xoá đi sau khi viết.
const fs = require('fs');
const d = require('docx');
const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell, WidthType, AlignmentType,
  BorderStyle, ShadingType, Footer, PageNumber, NumberFormat, TableOfContents, ImageRun,
  PageBreak, LevelFormat, HeadingLevel, TabStopType,
} = d;

const OUT = process.argv[2];
const LOGO = process.argv[3];
const TNR = 'Times New Roman';
const W = 9071; // A4 21 cm - trái 3 cm - phải 2 cm

// ---------- helpers ----------
const t = (text, o = {}) => new TextRun({ text, font: TNR, ...o });
const P = (children, o = {}) => new Paragraph({ style: 'Content', children: [].concat(children).map(c => typeof c === 'string' ? t(c) : c), ...o });
const C = (text, o = {}) => P([t(text, o)]);
const G = (text) => new Paragraph({ style: 'Content', children: [t('[Tuấn viết] ' + text, { italics: true, highlight: 'yellow' })] });
const H1 = (text, brk = true) => new Paragraph({ heading: HeadingLevel.HEADING_1, pageBreakBefore: brk, children: [t(text)] });
const H2 = (text) => new Paragraph({ heading: HeadingLevel.HEADING_2, children: [t(text)] });
const H3 = (text) => new Paragraph({ heading: HeadingLevel.HEADING_3, children: [t(text)] });
const B = (text, lvl = 0) => new Paragraph({ style: 'BulletText', numbering: { reference: 'bul', level: lvl }, children: [t(text)] });
const BG = (text) => new Paragraph({ style: 'BulletText', numbering: { reference: 'bul', level: 0 }, children: [t(text, { italics: true, highlight: 'yellow' })] });
const capT = (text) => new Paragraph({ style: 'BangCaption', children: [t(text)] });
const capH = (text) => new Paragraph({ style: 'HinhCaption', children: [t(text)] });
const figBox = (text) => new Paragraph({
  alignment: AlignmentType.CENTER, spacing: { before: 240, after: 0, line: 240 },
  border: ['top', 'bottom', 'left', 'right'].reduce((a, k) => (a[k] = { style: BorderStyle.DASHED, size: 6, color: '7F7F7F', space: 40 }, a), {}),
  children: [t('[Chèn hình: ' + text + ']', { italics: true, highlight: 'yellow', size: 24 })],
});
const FIG = process.argv[4];
const figImg = (file, w, h) => new Paragraph({
  alignment: AlignmentType.CENTER, spacing: { before: 240, after: 0 }, keepNext: true,
  children: [new ImageRun({ type: 'png', data: fs.readFileSync(FIG + '/' + file), transformation: { width: w, height: h }, altText: { title: file, description: file, name: file } })],
});
const blank = () => new Paragraph({ children: [t('')] });

const bd = { style: BorderStyle.SINGLE, size: 4, color: '000000' };
const borders = { top: bd, bottom: bd, left: bd, right: bd };
function table(widths, rows, o = {}) {
  const sum = widths.reduce((a, b) => a + b, 0);
  widths = widths.map(w => Math.round(w * W / sum));
  widths[widths.length - 1] += W - widths.reduce((a, b) => a + b, 0);
  return new Table({
    width: { size: W, type: WidthType.DXA }, columnWidths: widths,
    rows: rows.map((r, ri) => new TableRow({
      tableHeader: ri === 0, cantSplit: true,
      children: r.map((cell, ci) => new TableCell({
        width: { size: widths[ci], type: WidthType.DXA }, borders,
        margins: { top: 40, bottom: 40, left: 90, right: 90 },
        shading: ri === 0 ? { type: ShadingType.CLEAR, color: 'auto', fill: 'D9D9D9' } : undefined,
        children: String(cell).split('\n').map(line => new Paragraph({
          spacing: { before: 0, after: 0, line: 260 },
          alignment: ri === 0 ? AlignmentType.CENTER : (o.right && o.right.includes(ci) ? AlignmentType.RIGHT : AlignmentType.LEFT),
          children: [t(line, { size: 24, bold: ri === 0 })],
        })),
      })),
    })),
  });
}
const after = () => new Paragraph({ spacing: { before: 0, after: 120 }, children: [t('')] });

// ---------- cover pages ----------
const center = (text, size, o = {}) => new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 0, after: 0, line: 276 }, children: [t(text, { size, ...o })] });
const logo = () => new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 240, after: 240 }, children: [new ImageRun({ type: 'png', data: fs.readFileSync(LOGO), transformation: { width: 120, height: 99 }, altText: { title: 'Logo', description: 'Logo Trường Đại học Thủy Lợi', name: 'logo' } })] });
const sp = (n) => Array.from({ length: n }, blank);
const TITLE = 'XÂY DỰNG HỆ THỐNG GỢI Ý CÔNG THỨC MÓN ĂN DỰA TRÊN NGUYÊN LIỆU SẴN CÓ SỬ DỤNG KỸ THUẬT TRUY HỒI THÔNG TIN';
const ministry = () => new Paragraph({
  spacing: { before: 0, after: 0 }, tabStops: [{ type: TabStopType.RIGHT, position: W }],
  children: [t('BỘ GIÁO DỤC VÀ ĐÀO TẠO', { size: 28 }), t('\tBỘ NÔNG NGHIỆP VÀ PTNT', { size: 28 })],
});
const cover = [
  ministry(), center('TRƯỜNG ĐẠI HỌC THỦY LỢI', 28, { bold: true }), logo(), ...sp(2),
  center('NGUYỄN ANH TUẤN', 28), ...sp(4), center(TITLE, 32, { bold: true }), ...sp(4),
  center('ĐỒ ÁN TỐT NGHIỆP', 28, { bold: true }), ...sp(9), center('HÀ NỘI, NĂM 2026', 28, { bold: true }),
];
const subcover = [
  ministry(), center('TRƯỜNG ĐẠI HỌC THỦY LỢI', 28, { bold: true }), ...sp(3),
  center('NGUYỄN ANH TUẤN', 28), ...sp(3), center(TITLE, 32, { bold: true }), ...sp(3),
  new Paragraph({ indent: { left: 2268 }, spacing: { before: 0, after: 0, line: 360 }, children: [t('Ngành: Hệ thống thông tin', { size: 26 })] }),
  new Paragraph({ indent: { left: 2268 }, spacing: { before: 0, after: 0, line: 360 }, children: [t('Mã số: ', { size: 26 }), t('[ghi theo danh mục cấp IV, kiểm tra với Khoa]', { size: 26, italics: true, highlight: 'yellow' })] }),
  ...sp(3),
  new Paragraph({ indent: { left: 2268 }, spacing: { before: 0, after: 0, line: 360 }, children: [t('NGƯỜI HƯỚNG DẪN: ThS. Tạ Chí Hiếu', { size: 28 })] }),
  ...sp(8), center('HÀ NỘI, NĂM 2026', 28, { bold: true }),
];

// ---------- front matter ----------
const FH = (text) => new Paragraph({ heading: HeadingLevel.HEADING_1, alignment: AlignmentType.CENTER, pageBreakBefore: true, children: [t(text)] });
const front = [
  new Paragraph({ heading: HeadingLevel.HEADING_1, alignment: AlignmentType.CENTER, children: [t('LỜI CAM ĐOAN')] }),
  C('Tác giả xin cam đoan đây là Đồ án tốt nghiệp của bản thân tác giả. Các kết quả trong Đồ án tốt nghiệp này là trung thực, và không sao chép từ bất kỳ một nguồn nào và dưới bất kỳ hình thức nào. Việc tham khảo các nguồn tài liệu (nếu có) đã được thực hiện trích dẫn và ghi nguồn tài liệu tham khảo đúng quy định.'),
  new Paragraph({ alignment: AlignmentType.RIGHT, spacing: { before: 360 }, indent: { right: 567 }, children: [t('Tác giả ĐATN')] }),
  new Paragraph({ alignment: AlignmentType.RIGHT, indent: { right: 850 }, children: [t('Chữ ký', { italics: true })] }),
  ...sp(3),
  FH('LỜI CẢM ƠN'),
  FH('MỤC LỤC'),
  new TableOfContents('MỤC LỤC', { hyperlink: true, headingStyleRange: '1-3' }),
  FH('DANH MỤC CÁC HÌNH ẢNH'),
  new TableOfContents('Danh mục hình', { hyperlink: true, stylesWithLevels: [{ styleName: 'HinhCaption', level: 1 }] }),
  FH('DANH MỤC BẢNG BIỂU'),
  new TableOfContents('Danh mục bảng', { hyperlink: true, stylesWithLevels: [{ styleName: 'BangCaption', level: 1 }] }),
  FH('DANH MỤC CÁC TỪ VIẾT TẮT VÀ GIẢI THÍCH CÁC THUẬT NGỮ'),
  table([22, 78], [
    ['Viết tắt', 'Giải thích'],
    ['API', 'Application Programming Interface – giao diện lập trình ứng dụng'],
    ['BM25', 'Best Matching 25 – mô hình xếp hạng xác suất dựa trên từ khóa'],
    ['CSDL', 'Cơ sở dữ liệu'],
    ['ĐATN', 'Đồ án tốt nghiệp'],
    ['ERD', 'Entity Relationship Diagram – sơ đồ thực thể liên kết'],
    ['GVHD', 'Giảng viên hướng dẫn'],
    ['IEEE', 'Institute of Electrical and Electronics Engineers'],
    ['JWT', 'JSON Web Token'],
    ['LLM', 'Large Language Model – mô hình ngôn ngữ lớn'],
    ['ORM', 'Object Relational Mapping'],
    ['RAG', 'Retrieval-Augmented Generation – sinh văn bản tăng cường truy hồi'],
    ['REST', 'Representational State Transfer'],
    ['RRF', 'Reciprocal Rank Fusion – kết hợp thứ hạng nghịch đảo'],
    ['SBERT', 'Sentence-BERT'],
    ['UML', 'Unified Modeling Language'],
  ]),
];

// ---------- chapter 1 ----------
const ch1 = [
  H1('CHƯƠNG 1 TỔNG QUAN ĐỀ TÀI', false),
  H2('1.1 Bối cảnh và lý do chọn đề tài'),
  H2('1.2 Mục tiêu của đề tài'),
  H3('1.2.1 Mục tiêu lý thuyết'),
  H3('1.2.2 Mục tiêu thực nghiệm'),
  H2('1.3 Đối tượng và phạm vi'),
  C('Dữ liệu công thức của đề tài được lấy từ bộ RecipeNLG [2]. Hệ thống gồm 7 module cốt lõi, hiện trạng của từng module trong mã nguồn được tóm tắt trong Bảng 1.1.'),
  capT('Bảng 1.1 Các module cốt lõi và hiện trạng triển khai'),
  table([24, 46, 30], [
    ['Module', 'Chức năng', 'Hiện trạng trong mã nguồn'],
    ['Người dùng và xác thực', 'Đăng ký, đăng nhập, xác thực JWT, phân quyền USER/ADMIN', 'Có API /auth/register, /auth/login, /auth/me'],
    ['Quản lý công thức', 'Tra cứu, tìm kiếm, xem chi tiết công thức, nguyên liệu định lượng, các bước', 'Có API /recipes và trang chi tiết /recipes/[slug]'],
    ['Bếp của tôi (Pantry)', 'Quản lý danh sách và số lượng nguyên liệu hiện có', 'Có API /pantry và trang /pantry'],
    ['Gợi ý theo nguyên liệu', 'Truy hồi Top 5 công thức kèm nguyên liệu đã có và còn thiếu', 'Pipeline Python đã có; web chưa gọi pipeline'],
    ['Trợ lý hội thoại', 'Trả lời dựa trên minh chứng truy hồi', 'Pipeline trả lời theo mẫu; chưa tích hợp web'],
    ['Tương tác cá nhân', 'Yêu thích, đánh giá, nhận xét công thức', 'Có API /favorites, /reviews'],
    ['Quản trị hệ thống', 'Quản lý công thức, nguyên liệu, danh mục, người dùng', 'Có API quyền ADMIN và trang /admin'],
  ]),
  after(),
  G('Cập nhật cột "Hiện trạng" khi tích hợp xong (mốc 20/12). Viết thêm giới hạn phạm vi: corpus 1.000 công thức tiếng Anh, chưa Việt hóa; nhánh tra cứu theo nguyên liệu không gọi LLM; chỉ đánh giá truy vấn dạng tìm theo nguyên liệu.'),
  H2('1.4 Phương pháp thực hiện'),
  G('Mô tả cách làm: thu thập và chuẩn hóa dữ liệu, xây dựng baseline rồi các cấu hình truy hồi, lập bộ truy vấn và nhãn, đánh giá định lượng, xây dựng web và tích hợp.'),
  H2('1.5 Bố cục của đồ án'),
  G('Tóm tắt nội dung từng chương (Chương 2, 3, 4).'),
];

// ---------- chapter 2 ----------
const ch2 = [
  H1('CHƯƠNG 2 CƠ SỞ LÝ THUYẾT VÀ PHÂN TÍCH THIẾT KẾ HỆ THỐNG'),
  H2('2.1 Bài toán truy hồi công thức theo nguyên liệu'),
  G('Phát biểu bài toán: đầu vào là tập nguyên liệu người dùng có, đầu ra là danh sách Top 5 công thức xếp hạng kèm nguyên liệu đã có và còn thiếu. Nêu điểm khác so với tìm kiếm văn bản thông thường.'),
  H2('2.2 Các kỹ thuật truy hồi thông tin'),
  H3('2.2.1 Mô hình BM25'),
  G('Trình bày công thức BM25 [3] bằng Equation, đánh số (2-1); giải thích tf, idf, độ dài văn bản và vai trò của k1, b. Tự viết lại bằng lời của mình, không chép nguyên văn tài liệu.'),
  H3('2.2.2 Biểu diễn ngữ nghĩa bằng Sentence-BERT'),
  G('Trình bày ý tưởng Sentence-BERT [4], mô hình all-MiniLM-L6-v2, độ đo cosine; vì sao biểu diễn ngữ nghĩa có thể bắt được các cách diễn đạt khác nhau.'),
  H3('2.2.3 Cơ sở dữ liệu vector ChromaDB'),
  G('Trình bày vai trò của vector store, cách lưu và truy vấn vector trong ChromaDB [5]; lý do chọn một vector store duy nhất.'),
  H3('2.2.4 Kết hợp thứ hạng bằng Reciprocal Rank Fusion'),
  G('Trình bày công thức RRF [6] (2-2), ý nghĩa hằng số k = 60, ưu điểm không cần chuẩn hóa thang điểm giữa BM25 và truy hồi ngữ nghĩa.'),
  H3('2.2.5 Truy hồi kết hợp sinh câu trả lời'),
  G('Trình bày khái niệm RAG [7]; nói rõ nhánh tra cứu theo nguyên liệu của đề tài chỉ trích xuất minh chứng và trả lời theo mẫu, không gọi LLM, và lý do lựa chọn này.'),
  H2('2.3 Các độ đo đánh giá'),
  C('Các độ đo dùng trong đề tài được tóm tắt trong Bảng 2.1.'),
  capT('Bảng 2.1 Các độ đo đánh giá'),
  table([22, 78], [
    ['Độ đo', 'Định nghĩa'],
    ['Recall@5', 'Số công thức liên quan nằm trong Top 5 chia cho tổng số công thức liên quan của truy vấn; lấy trung bình macro trên các truy vấn có ít nhất một nhãn dương'],
    ['Hit@5', 'Tỷ lệ truy vấn có ít nhất một công thức liên quan trong Top 5'],
    ['Coverage', '|P ∩ R| / |R|, với P là tập tên nguyên liệu sẵn có, R là tập tên nguyên liệu bắt buộc của công thức (không tính nguyên liệu tùy chọn); R rỗng thì coverage = 0'],
    ['Khả thi theo tên', 'Gợi ý có R khác rỗng và không thiếu tên nguyên liệu bắt buộc nào'],
  ]),
  after(),
  G('Viết các công thức trên bằng Equation, đánh số (2-3), (2-4)… và giải thích ký hiệu ngay sau công thức.'),
  H2('2.4 Phân tích yêu cầu'),
  H3('2.4.1 Tác nhân của hệ thống'),
  C('Hệ thống có ba tác nhân, xác định theo vai trò trong enum Role và các guard của API (Bảng 2.2).'),
  capT('Bảng 2.2 Tác nhân của hệ thống'),
  table([22, 78], [
    ['Tác nhân', 'Quyền trong hệ thống hiện tại'],
    ['Khách', 'Xem danh sách và chi tiết công thức, xem đánh giá và điểm tổng hợp; đăng ký, đăng nhập'],
    ['Người dùng (USER)', 'Quyền của khách; quản lý Bếp của tôi; thêm, xoá món yêu thích; viết, sửa, xoá đánh giá của mình'],
    ['Quản trị viên (ADMIN)', 'Quyền của người dùng; quản lý công thức, nguyên liệu, danh mục, tài khoản người dùng'],
  ]),
  after(),
  H3('2.4.2 Yêu cầu chức năng'),
  C('Các chức năng đã cài đặt, đối chiếu giữa trang giao diện (apps/web/app) và API được gọi, được liệt kê trong Bảng 2.3.'),
  capT('Bảng 2.3 Chức năng đã cài đặt theo module'),
  table([20, 32, 22, 26], [
    ['Module', 'Chức năng', 'Trang giao diện', 'API'],
    ['Xác thực', 'Đăng ký, đăng nhập, lấy thông tin tài khoản', '/register, /login, thanh đầu trang', '/auth/register, /auth/login, /auth/me'],
    ['Công thức', 'Xem danh sách; xem chi tiết theo slug', '/, /recipes/[slug]', 'GET /recipes, GET /recipes/slug/:slug'],
    ['Bếp của tôi', 'Thêm nguyên liệu (chọn từ danh mục nguyên liệu), xem, sửa, xoá', '/pantry', '/pantry, /pantry/me, /pantry/:id, GET /ingredients'],
    ['Gợi ý theo nguyên liệu', 'Gợi ý món theo bếp bằng đối sánh trong CSDL', 'Chưa có trang', 'GET /recipes/recommendations/by-pantry/:userId'],
    ['Trợ lý hội thoại', 'Chưa có trong ứng dụng web (mới có ở pipeline Python)', '—', '—'],
    ['Yêu thích', 'Thêm, xoá, xem danh sách món yêu thích', '/favorites, nút trên trang chi tiết', '/favorites, /favorites/me, /favorites/recipe/:recipeId'],
    ['Đánh giá', 'Xem, xem điểm tổng hợp, viết, sửa, xoá đánh giá', 'Trang chi tiết công thức', '/reviews, /reviews/recipe/:recipeId(/summary), /reviews/:id'],
    ['Quản trị', 'Tạo, sửa công thức; quản lý nguyên liệu', '/admin, /admin/recipes, /admin/recipes/new, /admin/recipes/[id]/edit, /admin/ingredients', '/recipes, /ingredients, GET /categories'],
    ['Quản trị', 'Quản lý danh mục, tài khoản người dùng', 'Chưa có trang', '/categories, /users'],
  ]),
  after(),
  G('Bổ sung các yêu cầu chức năng theo đề cương còn chưa có trên web (trang gợi ý món theo nguyên liệu, trợ lý hội thoại, quản lý danh mục và người dùng) và cập nhật bảng khi hoàn thành.'),
  H3('2.4.3 Yêu cầu phi chức năng'),
  C('Các biện pháp đáp ứng yêu cầu phi chức năng đã có trong mã nguồn được tóm tắt trong Bảng 2.4.'),
  capT('Bảng 2.4 Các biện pháp phi chức năng đã cài đặt'),
  table([20, 80], [
    ['Yêu cầu', 'Biện pháp trong mã nguồn'],
    ['Bảo mật', 'JWT hết hạn sau 15 phút; mật khẩu băm bằng bcrypt cost 12; phân quyền USER/ADMIN bằng RolesGuard; kiểm tra dữ liệu vào bằng ValidationPipe; helmet; CORS giới hạn theo FRONTEND_URL (chi tiết ở mục 2.7)'],
    ['Hiệu năng', 'Thời gian truy hồi trung bình được đo cho từng cấu hình (Bảng 3.8)'],
    ['Khả năng tái lập', 'Mã SHA-256 cho corpus, bộ truy vấn, tập ứng viên và kết quả; seed 42; phiên bản thư viện cố định trong evaluation/requirements-lock.txt; revision mô hình embedding được ghim'],
  ]),
  after(),
  G('Nêu các chỉ tiêu phi chức năng mong muốn (ví dụ thời gian phản hồi tối đa) nếu đề cương yêu cầu, và đối chiếu với số đo thực tế.'),
  H3('2.4.4 Biểu đồ use case'),
  figImg('hinh_2_1_usecase.png', 500, Math.round(500 * 2380 / 2200)),
  capH('Hình 2.1 Biểu đồ use case tổng quát'),
  C('Hình 2.1 được dựng từ các vai trò trong enum Role, các guard của API và các trang giao diện hiện có; các use case nét đứt mới có API, chưa có trang.'),
  G('Thêm các use case chi tiết (gợi ý món theo nguyên liệu, quản lý Bếp của tôi, quản trị công thức) và đặc tả từng use case.'),
  H2('2.5 Thiết kế kiến trúc hệ thống'),
  C('Hệ thống được xây dựng theo kiến trúc monolith module hóa. Các thành phần chính được trình bày trong Bảng 2.5.'),
  capT('Bảng 2.5 Các thành phần của hệ thống'),
  table([22, 34, 44], [
    ['Thành phần', 'Công nghệ', 'Vai trò'],
    ['Giao diện', 'Next.js 16, React 19 [8]', 'Trang công thức, Bếp của tôi, yêu thích, quản trị'],
    ['API', 'NestJS 11, Swagger, JWT [9]', 'REST API tiền tố /api/v1, xác thực và phân quyền'],
    ['Cơ sở dữ liệu', 'PostgreSQL 17 [10], Prisma ORM 7 [11]', 'Lưu người dùng, công thức, nguyên liệu, pantry, yêu thích, đánh giá'],
    ['Truy hồi và đánh giá', 'Python 3.12, rank-bm25, Sentence-Transformers, ChromaDB', 'BM25, truy hồi ngữ nghĩa, RRF, tái xếp hạng, trích minh chứng'],
  ]),
  after(),
  figImg('hinh_2_2_kien_truc.png', 600, Math.round(600 * 1360 / 2560)),
  capH('Hình 2.2 Kiến trúc tổng thể của hệ thống'),
  C('Ở hiện trạng, giao diện Next.js gọi API qua hàm apiFetch (apps/web/lib/api.ts) tới địa chỉ NEXT_PUBLIC_API_URL, mặc định http://localhost:3001/api/v1; token đăng nhập được lưu trong localStorage của trình duyệt và gửi kèm trong header Authorization dạng Bearer. Phía NestJS, mỗi yêu cầu đi qua guard, controller, service và Prisma tới PostgreSQL. Pipeline truy hồi Python chạy độc lập: đọc corpus JSON, dựng chỉ mục BM25, TF-IDF và ChromaDB trong bộ nhớ (EphemeralClient) mỗi lần chạy, và chưa được API gọi.'),
  G('Mô tả luồng xử lý một yêu cầu gợi ý món từ giao diện tới pipeline truy hồi sau khi tích hợp xong (mốc 20/12), và cập nhật Hình 2.2 cho đúng.'),
  H2('2.6 Thiết kế cơ sở dữ liệu'),
  C('Cơ sở dữ liệu gồm 9 bảng, được định nghĩa trong apps/api/prisma/schema.prisma (Bảng 2.6).'),
  capT('Bảng 2.6 Các bảng trong cơ sở dữ liệu'),
  table([24, 50, 26], [
    ['Bảng', 'Thuộc tính chính', 'Ràng buộc'],
    ['users', 'email, password_hash, full_name, role (USER/ADMIN), is_active', 'email duy nhất'],
    ['categories', 'name, slug, description', 'name, slug duy nhất'],
    ['ingredients', 'name, slug, description, image_url', 'name, slug duy nhất'],
    ['recipes', 'title, slug, servings, prep_minutes, cook_minutes, difficulty, status, category_id, author_id', 'slug duy nhất'],
    ['recipe_ingredients', 'recipe_id, ingredient_id, quantity, unit, note', '(recipe_id, ingredient_id) duy nhất'],
    ['recipe_steps', 'recipe_id, step_number, instruction, image_url', '(recipe_id, step_number) duy nhất'],
    ['pantry_items', 'user_id, ingredient_id, quantity, unit, expires_at', '(user_id, ingredient_id) duy nhất'],
    ['favorites', 'user_id, recipe_id', '(user_id, recipe_id) duy nhất'],
    ['reviews', 'user_id, recipe_id, rating, comment', '(user_id, recipe_id) duy nhất'],
  ]),
  after(),
  figImg('hinh_2_3_erd.png', 600, Math.round(600 * 1800 / 2580)),
  capH('Hình 2.3 Sơ đồ thực thể liên kết'),
  C('Các quan hệ giữa các bảng và quy tắc khi xoá bản ghi cha được trình bày trong Bảng 2.7.'),
  capT('Bảng 2.7 Quan hệ giữa các bảng'),
  table([36, 26, 38], [
    ['Quan hệ', 'Kiểu', 'Khi xoá bản ghi cha'],
    ['categories – recipes', '1 – n', 'Không cho xoá danh mục đang có công thức'],
    ['users – recipes (tác giả)', '1 – n, tuỳ chọn', 'author_id của công thức được đặt NULL'],
    ['recipes – ingredients qua recipe_ingredients', 'n – n', 'Xoá công thức thì xoá dòng nguyên liệu; không cho xoá nguyên liệu đang được dùng'],
    ['recipes – recipe_steps', '1 – n', 'Xoá theo công thức'],
    ['users – ingredients qua pantry_items', 'n – n', 'Xoá theo người dùng hoặc nguyên liệu'],
    ['users – recipes qua favorites', 'n – n', 'Xoá theo người dùng hoặc công thức'],
    ['users – recipes qua reviews', 'n – n', 'Xoá theo người dùng hoặc công thức'],
  ]),
  after(),
  H2('2.7 Thiết kế API'),
  C('API được xây dựng bằng NestJS theo kiểu REST, tiền tố chung /api/v1, tài liệu Swagger sinh tự động tại /api/docs. Các cơ chế dùng chung cho mọi endpoint được tóm tắt trong Bảng 2.8.'),
  capT('Bảng 2.8 Các cơ chế dùng chung của API'),
  table([26, 74], [
    ['Cơ chế', 'Cách cài đặt trong mã nguồn (apps/api/src)'],
    ['Xác thực', 'JWT Bearer, ký bằng biến môi trường JWT_ACCESS_SECRET, hết hạn sau 15 phút (auth.service.ts); JwtAuthGuard kiểm tra token, CurrentUser lấy người dùng từ token'],
    ['Phân quyền', 'Hai vai trò USER và ADMIN (enum Role); RolesGuard cùng decorator @Roles(Role.ADMIN) chặn các endpoint quản trị'],
    ['Mật khẩu', 'Băm bằng bcrypt với cost 12; độ dài 8–72 ký tự'],
    ['Kiểm tra dữ liệu vào', 'ValidationPipe toàn cục với whitelist, forbidNonWhitelisted và transform; ràng buộc khai báo bằng class-validator trong các DTO; tham số :id kiểm tra bằng ParseIntPipe'],
    ['Bảo mật HTTP', 'helmet; CORS chỉ cho phép FRONTEND_URL với các phương thức GET, POST, PUT, PATCH, DELETE'],
    ['Truy cập dữ liệu', 'Prisma ORM trên PostgreSQL; dữ liệu pantry, yêu thích, đánh giá được lọc theo người dùng lấy từ token'],
  ]),
  after(),
  C('Các nhóm endpoint và quyền truy cập được liệt kê trong Bảng 2.9.'),
  capT('Bảng 2.9 Các nhóm API chính'),
  table([20, 50, 30], [
    ['Nhóm', 'Endpoint', 'Quyền truy cập'],
    ['auth', 'POST /auth/register, POST /auth/login', 'Công khai'],
    ['auth', 'GET /auth/me', 'Đăng nhập (JWT)'],
    ['categories, ingredients', 'GET danh sách, GET /:id', 'Công khai'],
    ['categories, ingredients', 'POST, PATCH /:id, DELETE /:id', 'ADMIN'],
    ['recipes', 'GET /recipes, GET /recipes/slug/:slug, GET /recipes/:id', 'Công khai'],
    ['recipes', 'GET /recipes/admin/all, POST, PATCH /:id, DELETE /:id', 'ADMIN'],
    ['recipes', 'GET /recipes/recommendations/by-pantry/:userId', 'Không yêu cầu đăng nhập'],
    ['pantry', 'POST, GET /pantry/me, GET/PATCH/DELETE /pantry/:id', 'Đăng nhập (JWT)'],
    ['favorites', 'POST, GET /favorites/me, DELETE /favorites/recipe/:recipeId', 'Đăng nhập (JWT)'],
    ['reviews', 'GET /reviews/recipe/:recipeId, GET /reviews/recipe/:recipeId/summary', 'Công khai'],
    ['reviews', 'POST, PATCH /:id, DELETE /:id', 'Đăng nhập (JWT)'],
    ['users', 'POST /users, GET /users', 'ADMIN'],
  ]),
  after(),
  C('Dữ liệu gửi lên của các endpoint tạo và sửa được kiểm tra theo các DTO trong Bảng 2.10. Các DTO cập nhật (UpdateCategoryDto, UpdateIngredientDto, UpdateRecipeDto, UpdatePantryItemDto) kế thừa DTO tạo mới bằng PartialType, nên mọi trường đều không bắt buộc nhưng vẫn áp dụng cùng ràng buộc.'),
  capT('Bảng 2.10 Dữ liệu đầu vào và ràng buộc kiểm tra'),
  table([24, 76], [
    ['Endpoint (DTO)', 'Trường và ràng buộc'],
    ['POST /auth/register (RegisterDto)', 'email: email, ≤ 255 ký tự; fullName: chuỗi không rỗng, ≤ 150; password: 8–72 ký tự'],
    ['POST /auth/login (LoginDto)', 'email: email; password: chuỗi ≥ 8 ký tự'],
    ['POST /users (CreateUserDto)', 'email, fullName, password: ràng buộc như RegisterDto'],
    ['POST /categories (CreateCategoryDto)', 'name: ≤ 100; slug: ≤ 120; description: tùy chọn'],
    ['POST /ingredients (CreateIngredientDto)', 'name: ≤ 150; slug: ≤ 170; description: tùy chọn; imageUrl: URL, ≤ 500, tùy chọn'],
    ['POST /recipes (CreateRecipeDto)', 'title: ≤ 200; slug: ≤ 220; description, imageUrl (URL ≤ 500): tùy chọn; servings: số nguyên dương; prepMinutes, cookMinutes: số nguyên dương, tùy chọn; difficulty: EASY/MEDIUM/HARD; status: DRAFT/PUBLISHED/ARCHIVED; categoryId: số nguyên dương; authorId: tùy chọn; ingredients: mảng ≥ 1 phần tử; steps: mảng ≥ 1 phần tử'],
    ['ingredients[] (RecipeIngredientDto)', 'ingredientId: số nguyên dương; quantity: số dương; unit: ≤ 50; note: ≤ 255, tùy chọn'],
    ['steps[] (RecipeStepDto)', 'stepNumber: số nguyên dương; instruction: chuỗi không rỗng; imageUrl: tùy chọn'],
    ['POST /pantry (CreatePantryItemDto)', 'ingredientId: số nguyên dương; quantity: số dương; unit: ≤ 50; expiresAt: ngày, tùy chọn'],
    ['POST /favorites (CreateFavoriteDto)', 'recipeId: số nguyên dương'],
    ['POST /reviews (CreateReviewDto)', 'recipeId: số nguyên dương; rating: số nguyên 1–5; comment: ≤ 2000, tùy chọn'],
    ['PATCH /reviews/:id (UpdateReviewDto)', 'rating: 1–5, tùy chọn; comment: ≤ 2000, tùy chọn'],
  ]),
  after(),
  C('Khi đăng nhập thành công, API trả về accessToken cùng thông tin người dùng (id, email, fullName, avatarUrl, role). Các lỗi được trả về theo mã HTTP chuẩn của NestJS như trong Bảng 2.11.'),
  capT('Bảng 2.11 Mã lỗi của API'),
  table([18, 82], [
    ['Mã HTTP', 'Trường hợp'],
    ['400', 'Dữ liệu không qua kiểm tra DTO hoặc có trường thừa; vi phạm quy tắc nghiệp vụ (BadRequestException), ví dụ tài khoản người dùng đã bị khóa'],
    ['401', 'Thiếu hoặc sai token, token hết hạn, sai thông tin đăng nhập (UnauthorizedException)'],
    ['403', 'Người dùng không có vai trò ADMIN khi gọi endpoint quản trị (RolesGuard)'],
    ['404', 'Không tìm thấy bản ghi, hoặc bản ghi không thuộc người dùng hiện tại (NotFoundException)'],
    ['409', 'Trùng dữ liệu duy nhất (email, tên/slug danh mục, nguyên liệu, công thức; món đã có trong yêu thích; nguyên liệu đã có trong bếp; đã đánh giá món), hoặc xoá danh mục/nguyên liệu đang được sử dụng (ConflictException)'],
  ]),
  after(),
  C('Endpoint GET /recipes/recommendations/by-pantry/:userId hiện gợi ý món bằng đối sánh trực tiếp trong CSDL: chỉ xét công thức có trạng thái PUBLISHED và các nguyên liệu trong bếp chưa hết hạn, so khớp theo ingredientId và kiểm tra đơn vị, số lượng. Kết quả được sắp xếp giảm dần theo matchPercentage (Bảng 2.12).'),
  capT('Bảng 2.12 Cấu trúc phản hồi của endpoint gợi ý theo Bếp của tôi'),
  table([28, 72], [
    ['Trường', 'Ý nghĩa'],
    ['recipe', 'id, title, slug, description, imageUrl, servings, prepMinutes, cookMinutes, difficulty, category'],
    ['matchPercentage', 'Số nguyên liệu đủ / tổng số nguyên liệu của công thức × 100, làm tròn 2 chữ số'],
    ['canCook', 'true khi công thức có nguyên liệu và không thiếu nguyên liệu nào'],
    ['matchedIngredients, totalIngredients', 'Số nguyên liệu đủ và tổng số nguyên liệu'],
    ['availableIngredients', 'Danh sách nguyên liệu đủ: tên, số lượng cần, số lượng đang có, đơn vị'],
    ['missingIngredients', 'Danh sách nguyên liệu thiếu kèm lý do: NOT_AVAILABLE (không có trong bếp), UNIT_MISMATCH (khác đơn vị), INSUFFICIENT_QUANTITY (không đủ số lượng)'],
  ]),
  after(),
  G('Endpoint gợi ý theo pantry nhận userId từ URL và không gắn JwtAuthGuard, nên ai cũng xem được gợi ý theo bếp của người khác. Cần sửa (lấy người dùng từ JWT như /pantry/me) và cập nhật Bảng 2.9. Khi tích hợp pipeline truy hồi (mốc 20/12), bổ sung endpoint/cấu trúc phản hồi mới và giải thích khác biệt so với cách đối sánh trong Bảng 2.12.'),
];

// ---------- chapter 3 ----------
const ch3 = [
  H1('CHƯƠNG 3 XÂY DỰNG VÀ THỬ NGHIỆM HỆ THỐNG'),
  H2('3.1 Môi trường phát triển và thực nghiệm'),
  capT('Bảng 3.1 Môi trường và phiên bản thư viện'),
  table([34, 33, 33], [
    ['Thành phần', 'Lần chạy theo báo cáo T12', 'Lần chạy lại 03/12/2026'],
    ['Hệ điều hành', 'Ubuntu 24.04 (WSL2)', 'Ubuntu 24.04 LTS (WSL2)'],
    ['Python', '3.12', '3.12.14'],
    ['PyTorch', '2.15.0+cpu', '2.15.0'],
    ['Sentence-Transformers / Transformers', '6.3.0 / 5.25.0', '6.3.0 / 5.25.0'],
    ['ChromaDB', '1.5.9', '1.5.9'],
    ['rank-bm25', '0.2.2', '0.2.2'],
    ['Mô hình embedding', 'all-MiniLM-L6-v2', 'all-MiniLM-L6-v2, revision 1110a243'],
    ['pnpm', '11.15.1', '—'],
    ['Next.js / React', '16.3.0 / 19.2.8', '—'],
    ['NestJS', '11', '—'],
    ['PostgreSQL / Prisma', '17 / 7.9.1', '—'],
  ]),
  after(),
  H2('3.2 Dữ liệu'),
  H3('3.2.1 Nguồn dữ liệu và điều khoản sử dụng'),
  capT('Bảng 3.2 Thông tin nguồn dữ liệu'),
  table([30, 70], [
    ['Mục', 'Giá trị'],
    ['Bộ dữ liệu', 'RecipeNLG [2], Poznań University of Technology'],
    ['Nguồn tải', 'Hugging Face Mahimas/recipenlg, revision 38412addeaba309879c96f3129c47cb2f3d53791, tệp RecipeNLG.csv'],
    ['Điều khoản', 'Nghiên cứu và giáo dục phi thương mại (recipenlg.cs.put.poznan.pl/dataset)'],
    ['Cách lấy mẫu', '1.000 công thức hợp lệ, duy nhất đầu tiên; tuần tự, không ngẫu nhiên'],
    ['Ngôn ngữ', 'Tiếng Anh'],
    ['SHA-256 corpus', '196ee9ba05bc07c728d5fc00af25bd8524432adee6c2d1a3d29822ce8cc572d8'],
  ]),
  after(),
  C('Corpus được tái tạo ngày 03/12/2026 từ 1 MB đầu của tệp RecipeNLG.csv (byte 0–1.048.575) bằng ba script ở mục 3.2.2; cả bốn tệp (dữ liệu thô, dataset, normalized, canonical) khớp mã SHA-256 lưu trong evaluation/corpus/checksums.sha256.'),
  G('Ghi trạng thái xác minh quyền phân phối lại của bản sao Mahimas/recipenlg (hiện chưa xác minh) và phạm vi sử dụng nội bộ. Cập nhật khi hoàn tất mốc 06/12.'),
  H3('3.2.2 Tiền xử lý và chuẩn hóa nguyên liệu'),
  C('Quy trình tạo corpus gồm ba bước: scripts/prepare_dataset.py, scripts/normalize_dataset.py và scripts/apply_ingredient_names.py. Kết quả được tóm tắt trong Bảng 3.3.'),
  capT('Bảng 3.3 Thống kê corpus sau chuẩn hóa'),
  table([60, 40], [
    ['Chỉ tiêu', 'Giá trị'],
    ['Công thức / lượt nguyên liệu', '1.000 / 7.467'],
    ['ID thiếu / bản ghi trùng / không hợp lệ', '0 / 0 / 0'],
    ['Tên nguyên liệu khác nhau trước / sau chuẩn hóa', '2.652 / 2.512'],
    ['Lượt tên thay đổi / cần rà soát', '877 / 5'],
  ], { right: [1] }),
  after(),
  G('Giải thích các bước tách tên, số lượng, đơn vị, trạng thái sơ chế, thành phần tùy chọn; nguyên tắc không tự quy đổi gam khi không có căn cứ; ví dụ chuẩn hóa (eggs → egg); các hạn chế còn lại.'),
  H2('3.3 Cài đặt pipeline truy hồi'),
  C('Ngoài ba cấu hình C1, C2, C3, đề tài dùng baseline TF-IDF (BaselineRetriever.search_tfidf, độ đo cosine, lấy trực tiếp Top 5, không tái xếp hạng theo coverage) để so sánh.'),
  capT('Bảng 3.4 Các cấu hình thực nghiệm'),
  table([14, 86], [
    ['Cấu hình', 'Mô tả'],
    ['TF-IDF', 'Baseline TF-IDF trên văn bản công thức, Top 5 theo độ tương đồng cosine'],
    ['C1', 'BM25 (k1 = 1,5; b = 0,75) lấy Top 50; điểm thứ hạng chuẩn hóa 61/(60 + r); tái xếp hạng 0,6 × điểm truy hồi + 0,4 × coverage'],
    ['C2', 'Top 50 BM25 + Top 50 truy hồi ngữ nghĩa, gộp bằng RRF (k = 60), chuẩn hóa theo hệ số 2/61; tái xếp hạng như C1'],
    ['C3', 'Dùng chung tầng truy hồi với C2; trích xuất minh chứng, sắp xếp theo độ bao phủ, số nguyên liệu thiếu và thứ hạng; phản hồi bằng mẫu câu xác định, không gọi LLM'],
  ]),
  after(),
  C('Nhánh truy hồi ngữ nghĩa dùng mô hình all-MiniLM-L6-v2 và ChromaDB (độ đo cosine); văn bản công thức được chia đoạn 200 từ, chồng lặp 30 từ, chọn đoạn có điểm cao nhất đại diện cho mỗi công thức; seed cố định bằng 42.'),
  G('Mô tả cài đặt từng mô-đun (baseline_retrieval.py, semantic_retrieval.py, hybrid_retrieval.py, evidence_retrieval.py, rag_pipeline_v4.py), có thể kèm mã giả. Nêu rõ ingredient_matching_v2.py đã có nhưng chương trình đánh giá chưa dùng (hoặc cập nhật nếu đã tích hợp).'),
  H2('3.4 Bộ truy vấn và bộ nhãn đánh giá'),
  capT('Bảng 3.5 Phân bố số nguyên liệu đầu vào của 50 truy vấn'),
  table([60, 40], [
    ['Số nguyên liệu đầu vào', 'Số truy vấn'],
    ['1–2', '5'], ['3–4', '25'], ['5–6', '10'], ['≥ 7', '10'], ['Tổng', '50'],
  ], { right: [1] }),
  after(),
  C('Tập ứng viên để gán nhãn được dựng bằng evaluation/scripts/prepare_relabel_pool.py: với mỗi truy vấn lấy Top 10 của bốn nguồn rồi gộp và bỏ trùng (Bảng 3.6). Top 5 của TF-IDF, C1, C2 và C3 đều nằm trong tập ứng viên.'),
  capT('Bảng 3.6 Tập ứng viên gán nhãn'),
  table([18, 58, 24], [
    ['Nguồn', 'Mô tả', 'Số cặp chỉ có ở nguồn này'],
    ['MATCH', 'Đối sánh tên nguyên liệu (MatchingRetriever), độc lập với các cấu hình được đánh giá', '357'],
    ['TFIDF', 'Baseline TF-IDF', '125'],
    ['C1', 'BM25 + coverage', '83'],
    ['C2', 'Hybrid RRF + coverage (C3 dùng chung tầng truy hồi)', '172'],
    ['Tổng', '1.224 cặp truy vấn – công thức; 16–30 ứng viên mỗi truy vấn', '—'],
  ], { right: [2] }),
  after(),
  capT('Bảng 3.7 Nhãn AI trên tập ứng viên (chưa qua người kiểm)'),
  table([50, 25, 25], [
    ['Nhãn', 'Số cặp', 'Tỷ lệ'],
    ['Liên quan', '323', '26,39%'],
    ['Không liên quan', '901', '73,61%'],
    ['Tổng', '1.224', '100%'],
    ['Truy vấn có ít nhất một nhãn liên quan', '47 / 50', '—'],
  ], { right: [1, 2] }),
  after(),
  C('Nhãn trong Bảng 3.7 do AI gán theo quy tắc ghi trong relabel_v2/ai_labels_relevant_ids.txt; ba truy vấn N025, N034, N046 không có công thức liên quan theo quy tắc này. Hai phiếu gán nhãn độc lập (label_sheet_A.csv, label_sheet_B.csv) đã được xuất, ẩn nguồn, thứ hạng và điểm.'),
  G('Mô tả trung thực cách lập 50 truy vấn N001–N050 (script ghi annotation_method = AI_ASSISTED) và cách dựng tập ứng viên. Nêu rằng bộ nhãn dự thảo trong báo cáo T12 (86 liên quan / 1.720 chưa chắc chắn trên 1.806 cặp) không còn lưu giữ nên không dùng trong quyển. Sau khi hai người gán nhãn xong: thay Bảng 3.7 bằng nhãn đã khoá, bổ sung Cohen\'s kappa và số cặp bất đồng (relabel_tools.py agree / freeze).'),
  H2('3.5 Kết quả thực nghiệm'),
  C('Bảng 3.8 trình bày các chỉ số không phụ thuộc nhãn, sinh bởi evaluation/scripts/rerun_new_query_unlabeled.py. Coverage, tỷ lệ khả thi, trạng thái trợ lý và Top 5 của ba truy vấn N016, N029, N045 trùng với báo cáo tiến độ T12; thời gian truy hồi khác do chạy trên máy khác (Bảng 3.1).'),
  capT('Bảng 3.8 Các chỉ số không phụ thuộc nhãn trên 50 truy vấn'),
  table([40, 15, 15, 15, 15], [
    ['Chỉ số', 'TF-IDF', 'C1', 'C2', 'C3'],
    ['Số truy vấn / lượt gợi ý', '50 / 250', '50 / 250', '50 / 250', '50 / 250'],
    ['Truy vấn trả về rỗng', '0', '0', '0', '0'],
    ['Coverage', '13,52%', '20,52%', '17,63%', '17,63%'],
    ['Tỷ lệ khả thi theo tên', '0%', '0%', '0%', '0%'],
    ['Thời gian truy hồi trung bình', '1,40 ms', '2,23 ms', '27,91 ms', '27,58 ms'],
  ], { right: [1, 2, 3, 4] }),
  after(),
  capT('Bảng 3.9 Recall@5 và Hit@5 theo nhãn AI (chưa qua người kiểm)'),
  table([40, 15, 15, 15, 15], [
    ['Chỉ số', 'TF-IDF', 'C1', 'C2', 'C3'],
    ['Số truy vấn tính Recall@5', '47', '47', '47', '47'],
    ['Recall@5', '48,85%', '48,51%', '51,64%', '51,64%'],
    ['Hit@5', '93,62%', '89,36%', '91,49%', '91,49%'],
  ], { right: [1, 2, 3, 4] }),
  after(),
  C('Bảng 3.9 được tính bằng relabel_tools.py evaluate trên label_sheet_AI.csv; Recall@5 lấy trung bình macro trên 47 truy vấn có ít nhất một nhãn liên quan. Số liệu sẽ được thay bằng kết quả trên bộ nhãn hai người sau khi khoá.'),
  G('Tự nhận xét kết quả: so sánh TF-IDF, C1, C2; vì sao C2 và C3 trùng Top 5; vì sao tỷ lệ khả thi bằng 0%. Lưu ý thứ tự C1/C2 theo nhãn AI ngược với báo cáo T12 và chênh lệch giữa các cấu hình dưới 3 điểm phần trăm, nên chưa đủ cơ sở kết luận cấu hình nào tốt hơn trước khi có nhãn hai người.'),
  H2('3.6 Phân tích ca thắng và ca thua'),
  C('Theo nhãn AI, trên 47 truy vấn có nhãn liên quan, C2 có Recall@5 cao hơn C1 ở 17 truy vấn, thấp hơn ở 7 truy vấn và bằng nhau ở 23 truy vấn (Bảng 3.10).'),
  capT('Bảng 3.10 Các truy vấn có Recall@5 khác nhau giữa C1 và C2 (nhãn AI)'),
  table([18, 30, 26, 26], [
    ['Truy vấn', 'C2 so với C1', 'Recall@5 C1', 'Recall@5 C2'],
    ...[
      ['N002', 0, 100], ['N005', 50, 37.5], ['N006', 16.67, 33.33], ['N007', 50, 100], ['N008', 37.5, 50],
      ['N009', 16.67, 50], ['N012', 31.25, 25], ['N014', 50, 33.33], ['N016', 33.33, 41.67], ['N018', 100, 0],
      ['N019', 0, 50], ['N022', 100, 0], ['N023', 60, 80], ['N027', 23.08, 30.77], ['N029', 22.22, 27.78],
      ['N031', 0, 50], ['N032', 17.39, 21.74], ['N033', 12.5, 25], ['N037', 42.86, 57.14], ['N038', 57.14, 71.43],
      ['N041', 50, 0], ['N042', 40, 20], ['N043', 30, 50], ['N049', 0, 33.33],
    ].map(([q, a, b]) => [q, b > a ? 'Thắng' : 'Thua', String(a).replace('.', ',') + '%', String(b).replace('.', ',') + '%']),
  ], { right: [2, 3] }),
  after(),
  G('Chọn ít nhất 1 ca thắng và 2 ca thua trong Bảng 3.10 (ví dụ N031, N018, N022), liệt kê Top 5 của C1 và C2 (rerun_results.json), chỉ ra công thức liên quan bị đẩy lên hoặc rơi khỏi Top 5 và giải thích nguyên nhân. Cập nhật bảng sau khi có nhãn hai người.'),
  H2('3.7 Kết quả của trợ lý gợi ý'),
  capT('Bảng 3.11 Trạng thái xử lý của trợ lý trên 50 truy vấn'),
  table([60, 40], [
    ['Trạng thái', 'Số truy vấn'],
    ['COMPUTED_FROM_INGREDIENTS', '49'],
    ['NO_SUPPORTED_EVIDENCE (N004 – chickpeas)', '1'],
  ], { right: [1] }),
  after(),
  C('Kết quả trong Bảng 3.11 trùng giữa báo cáo T12 và lần chạy lại; C3 trả về cùng danh sách và thứ tự Top 5 với C2 trên cả 50 truy vấn.'),
  G('Giải thích cơ chế trả lời "chưa đủ thông tin" khi không có minh chứng; nêu rằng chất lượng câu trả lời chưa được đánh giá chuyên sâu (hoặc bổ sung nếu đã đánh giá).'),
  H2('3.8 Xây dựng ứng dụng web'),
  H3('3.8.1 Giao diện người dùng'),
  figBox('ảnh chụp trang danh sách công thức'), capH('Hình 3.1 Trang danh sách công thức'),
  figBox('ảnh chụp trang chi tiết công thức'), capH('Hình 3.2 Trang chi tiết công thức'),
  figBox('ảnh chụp trang Bếp của tôi'), capH('Hình 3.3 Trang Bếp của tôi'),
  figBox('ảnh chụp trang quản trị công thức'), capH('Hình 3.4 Trang quản trị công thức'),
  G('Mô tả ngắn từng màn hình và luồng thao tác.'),
  H3('3.8.2 Tích hợp pipeline truy hồi vào ứng dụng web'),
  G('Chưa thực hiện (mốc MVP 20/12). Sau khi tích hợp: mô tả cách NestJS gọi pipeline, đồng bộ ID công thức giữa corpus và bảng recipes, ảnh màn hình gợi ý Top 5 kèm nguyên liệu còn thiếu.'),
  H2('3.9 Kiểm thử'),
  capT('Bảng 3.12 Các bộ kiểm thử đơn vị của pipeline'),
  table([34, 40, 26], [
    ['Tệp kiểm thử', 'Log gốc', 'Chạy lại 03/12/2026'],
    ['test_metrics.py', 'reports/2026-12-01/logs/test_metrics.log', '6/6 đạt'],
    ['test_baseline.py', 'reports/2026-12-01/logs/test_baseline.log', '6/6 đạt'],
    ['test_hybrid.py', 'reports/2026-12-02/logs/test_hybrid.log', '7/7 đạt'],
    ['test_matching.py', 'reports/2026-12-02/logs/test_matching.log', '10/10 đạt'],
    ['test_matching_retrieval.py', 'reports/2026-12-02/logs/test_matching_retrieval.log', '16/16 đạt'],
    ['test_evidence.py', 'reports/2026-12-02/logs/test_evidence.log', '8/8 đạt'],
    ['test_evidence_retrieval.py', 'reports/2026-12-02/logs/test_evidence_retrieval.log', '7/7 đạt'],
    ['test_substitution_parser.py', '—', '10/10 đạt'],
    ['test_substitution_negative.py', '—', '8/8 đạt'],
    ['test_rag_v4.py', 'reports/2026-12-02/logs/test_rag_v4.log', 'Chưa chạy lại'],
    ['test_embedding_environment.py', 'reports/2026-12-02/logs/test_embedding_environment.log', 'Chưa chạy lại'],
  ]),
  after(),
  G('Chạy lại hai bộ còn lại, lưu log vào reports/<ngày>/logs/, thêm kiểm thử API NestJS và kịch bản kiểm thử đầu cuối.'),
  H2('3.10 Tái lập kết quả'),
  C('Lệnh tái lập và mã kiểm tra toàn vẹn của corpus, bộ truy vấn, tập ứng viên và nhãn được trình bày trong Phụ lục B và Phụ lục C.'),
];

// ---------- chapter 4 ----------
const ch4 = [
  H1('CHƯƠNG 4 KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN'),
  H2('4.1 Kết quả đạt được'),
  G('Tổng hợp kết quả đã đạt, đối chiếu với mục tiêu ở mục 1.2.'),
  H2('4.2 Hạn chế'),
  G('Tự phân tích các hạn chế. Các điểm cần cân nhắc:'),
  BG('Bộ nhãn hiện là nhãn AI; chưa có nhãn hai người và độ đồng thuận.'),
  BG('Bộ nhãn dự thảo và tập ứng viên gốc của báo cáo T12 không còn lưu giữ.'),
  BG('Tỷ lệ khả thi theo tên bằng 0% ở cả ba cấu hình.'),
  BG('Chưa tách tập truy vấn phát triển khỏi tập kiểm thử.'),
  BG('Mô-đun đối sánh nguyên liệu V2 chưa đưa vào đánh giá.'),
  BG('Corpus tiếng Anh, chưa Việt hóa; quyền phân phối lại của bản sao dữ liệu chưa xác minh.'),
  BG('Ứng dụng web và pipeline truy hồi tích hợp ở mức nào.'),
  H2('4.3 Hướng phát triển'),
  G('Đề xuất hướng cải tiến về dữ liệu, phương pháp truy hồi, mô hình embedding đa ngôn ngữ và khả năng triển khai thực tế.'),
];

// ---------- references (IEEE, theo thứ tự xuất hiện) ----------
const REF = [
  [['Knorr Việt Nam, "Công thức nấu ăn." [Online]. Available: https://www.knorr.com/vn/cong-thuc-nau-an.html']],
  [['M. Bień et al., "RecipeNLG: A cooking recipes dataset for semi-structured text generation," in '], ['Proc. 13th Int. Conf. Natural Language Generation (INLG)', 1], [', 2020, pp. 22–28.']],
  [['S. Robertson and H. Zaragoza, "The probabilistic relevance framework: BM25 and beyond," '], ['Foundations and Trends in Information Retrieval', 1], [', vol. 3, no. 4, pp. 333–389, 2009.']],
  [['N. Reimers and I. Gurevych, "Sentence-BERT: Sentence embeddings using Siamese BERT-networks," in '], ['Proc. 2019 Conf. Empirical Methods in Natural Language Processing (EMNLP-IJCNLP)', 1], [', 2019, pp. 3982–3992.']],
  [['Chroma, "Chroma documentation." [Online]. Available: https://docs.trychroma.com/']],
  [['G. V. Cormack et al., "Reciprocal rank fusion outperforms Condorcet and individual rank learning methods," in '], ['Proc. 32nd Int. ACM SIGIR Conf. Research and Development in Information Retrieval', 1], [', 2009, pp. 758–759.']],
  [['P. Lewis et al., "Retrieval-augmented generation for knowledge-intensive NLP tasks," in '], ['Advances in Neural Information Processing Systems 33 (NeurIPS 2020)', 1], [', 2020, pp. 9459–9474.']],
  [['Vercel, "Next.js documentation." [Online]. Available: https://nextjs.org/docs']],
  [['NestJS, "NestJS documentation." [Online]. Available: https://docs.nestjs.com/']],
  [['The PostgreSQL Global Development Group, "PostgreSQL 17 documentation." [Online]. Available: https://www.postgresql.org/docs/17/']],
  [['Prisma, "Prisma ORM documentation." [Online]. Available: https://www.prisma.io/docs/orm']],
];
const refs = [
  H1('TÀI LIỆU THAM KHẢO'),
  ...REF.map((parts, i) => new Paragraph({
    style: 'RefText', tabStops: [{ type: TabStopType.LEFT, position: 567 }],
    children: [t(`[${i + 1}]\t`), ...parts.map(([s, it]) => t(s, { italics: !!it }))],
  })),
  G('Nếu thêm tài liệu, đánh số lại theo thứ tự xuất hiện trong bài (nên dùng References > Insert Citation, style IEEE của Word).'),
];

// ---------- appendix ----------
const code = (s) => new Paragraph({ spacing: { before: 0, after: 0, line: 240 }, indent: { left: 284 }, children: [t(s, { font: 'Courier New', size: 20 })] });
const app = [
  H1('PHỤ LỤC'),
  H2('Phụ lục A Mẫu bản ghi dữ liệu'),
  G('Trình bày 2–3 bản ghi mẫu từ corpus (tên món, nguyên liệu, định lượng, các bước chế biến) sau khi xác minh điều khoản dữ liệu.'),
  H2('Phụ lục B Lệnh tái lập thực nghiệm'),
  C('Các lệnh chạy từ thư mục gốc của mã nguồn, sau khi cài môi trường Python theo evaluation/requirements-lock.txt và đặt 1 MB đầu của RecipeNLG.csv vào data/raw/recipenlg_sample.csv:'),
  code('source .venv/bin/activate'),
  code('python scripts/prepare_dataset.py'),
  code('python scripts/normalize_dataset.py'),
  code('python scripts/apply_ingredient_names.py'),
  code('shasum -a 256 -c evaluation/corpus/checksums.sha256'),
  code('python -u evaluation/scripts/rerun_new_query_unlabeled.py'),
  code('python -u evaluation/scripts/prepare_relabel_pool.py'),
  code('python evaluation/scripts/relabel_tools.py evaluate \\'),
  code('  --labels evaluation/queries/ai_assisted/new_ingredient_queries/relabel_v2/label_sheet_AI.csv \\'),
  code('  --tag ai_assisted'),
  H2('Phụ lục C Mã kiểm tra toàn vẹn'),
  capT('Bảng C.1 Mã SHA-256 của các tệp cốt lõi'),
  table([26, 74], [
    ['Tệp', 'SHA-256'],
    ['Corpus', '196ee9ba05bc07c728d5fc00af25bd8524432adee6c2d1a3d29822ce8cc572d8'],
    ['Bộ truy vấn (queries_50.json)', '42758e8531c24bf070dcaea7db7d7410dd45f5ae8a072dd628f5d9be1caeb549'],
    ['Tập ứng viên (candidate_pool.json)', 'e3f1166306fbf19533768d429275592c9c8505cfa7104b3ee1774ecf9380b4ee'],
    ['Nhãn AI (label_sheet_AI.csv)', '1155714a250cd55f6d77d72c39f450d0b300d39ff302edd80d52791f022f0aa4'],
    ['Kết quả chạy lại (rerun_results.json)', '2e2f37915ac109d98c1751ce3d03acc4e9eb7d3ba8e48e337a3c3eb4b8a2a05f'],
  ]),
];

// ---------- document ----------
const pageProps = (extra = {}) => ({
  page: { size: { width: 11906, height: 16838 }, margin: { top: 1418, bottom: 1418, left: 1701, right: 1134, header: 708, footer: 284 }, ...extra },
});
const pageFooter = () => new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ font: TNR, size: 26, children: [PageNumber.CURRENT] })] })] });
const emptyFooter = () => new Footer({ children: [new Paragraph({ children: [] })] });

const doc = new Document({
  creator: '', title: TITLE,
  features: { updateFields: true },
  styles: {
    default: { document: { run: { font: TNR, size: 26 } } },
    paragraphStyles: [
      { id: 'Normal', name: 'Normal', run: { font: TNR, size: 26 }, paragraph: { spacing: { before: 0, after: 0, line: 276 } } },
      { id: 'Heading1', name: 'Heading 1', basedOn: 'Normal', next: 'Content', quickFormat: true, run: { font: TNR, size: 28, bold: true, allCaps: true }, paragraph: { spacing: { before: 480, after: 480, line: 240 }, keepNext: true, keepLines: true, outlineLevel: 0 } },
      { id: 'Heading2', name: 'Heading 2', basedOn: 'Normal', next: 'Content', quickFormat: true, run: { font: TNR, size: 26, bold: true }, paragraph: { spacing: { before: 120, after: 240, line: 240 }, keepNext: true, keepLines: true, outlineLevel: 1 } },
      { id: 'Heading3', name: 'Heading 3', basedOn: 'Normal', next: 'Content', quickFormat: true, run: { font: TNR, size: 26, bold: true, italics: true }, paragraph: { spacing: { before: 120, after: 240, line: 240 }, keepNext: true, keepLines: true, outlineLevel: 2 } },
      { id: 'Heading4', name: 'Heading 4', basedOn: 'Normal', next: 'Content', quickFormat: true, run: { font: TNR, size: 26, italics: true }, paragraph: { spacing: { before: 120, after: 240, line: 240 }, keepNext: true, outlineLevel: 3 } },
      { id: 'Content', name: 'Content', basedOn: 'Normal', quickFormat: true, run: { font: TNR, size: 26 }, paragraph: { alignment: AlignmentType.JUSTIFIED, spacing: { before: 200, after: 0, line: 360 } } },
      { id: 'BulletText', name: 'Bullet', basedOn: 'Normal', quickFormat: true, run: { font: TNR, size: 26 }, paragraph: { alignment: AlignmentType.LEFT, spacing: { before: 0, after: 0, line: 360 } } },
      { id: 'BangCaption', name: 'Caption Bang', basedOn: 'Normal', quickFormat: true, run: { font: TNR, size: 24, italics: true }, paragraph: { alignment: AlignmentType.CENTER, spacing: { before: 120, after: 120, line: 240 }, keepNext: true } },
      { id: 'HinhCaption', name: 'Caption Hinh', basedOn: 'Normal', quickFormat: true, run: { font: TNR, size: 24, italics: true }, paragraph: { alignment: AlignmentType.CENTER, spacing: { before: 120, after: 120, line: 240 } } },
      { id: 'RefText', name: 'Tai lieu tham khao', basedOn: 'Normal', run: { font: TNR, size: 26 }, paragraph: { alignment: AlignmentType.LEFT, spacing: { before: 0, after: 120, line: 276 }, indent: { left: 567, hanging: 567 } } },
    ],
  },
  numbering: { config: [{ reference: 'bul', levels: [
    { level: 0, format: LevelFormat.BULLET, text: '•', alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 567, hanging: 283 } } } },
    { level: 1, format: LevelFormat.BULLET, text: '–', alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 1134, hanging: 283 } } } },
  ] }] },
  sections: [
    { properties: pageProps(), footers: { default: emptyFooter() }, children: cover },
    { properties: pageProps(), footers: { default: emptyFooter() }, children: subcover },
    { properties: pageProps({ pageNumbers: { start: 1, formatType: NumberFormat.LOWER_ROMAN } }), footers: { default: pageFooter() }, children: front },
    { properties: pageProps({ pageNumbers: { start: 1, formatType: NumberFormat.DECIMAL } }), footers: { default: pageFooter() }, children: [...ch1, ...ch2, ...ch3, ...ch4, ...refs, ...app] },
  ],
});
Packer.toBuffer(doc).then(b => { fs.writeFileSync(OUT, b); console.log('written', OUT); });
