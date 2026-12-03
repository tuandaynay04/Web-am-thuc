"""Vẽ 3 sơ đồ cho Chương 2 từ dữ liệu trong mã nguồn (schema.prisma, guards, trang web, pipeline)."""
import math
import sys
from xml.sax.saxutils import escape

OUT = sys.argv[1]
FONT = "Arial, Helvetica, sans-serif"


def svg(w, h, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
            f'<defs><marker id="arr" viewBox="0 0 10 10" refX="10" refY="5" markerWidth="9" markerHeight="9" orient="auto-start-reverse">'
            f'<path d="M0,0 L10,5 L0,10 z" fill="#000"/></marker>'
            f'<marker id="tri" viewBox="0 0 12 12" refX="12" refY="6" markerWidth="14" markerHeight="14" orient="auto">'
            f'<path d="M0,0 L12,6 L0,12 z" fill="#fff" stroke="#000" stroke-width="1.2"/></marker></defs>'
            f'<rect width="{w}" height="{h}" fill="#fff"/>{body}</svg>')


def text(x, y, s, size=14, anchor="start", weight="normal", style="normal", fill="#000"):
    return (f'<text x="{x}" y="{y}" font-family="{FONT}" font-size="{size}" text-anchor="{anchor}" '
            f'font-weight="{weight}" font-style="{style}" fill="{fill}">{escape(s)}</text>')


def line(x1, y1, x2, y2, dash=False, marker=None, width=1.3):
    d = ' stroke-dasharray="6,4"' if dash else ""
    L = math.hypot(x2 - x1, y2 - y1)
    ux, uy = (x2 - x1) / L, (y2 - y1) / L
    size = 16 if marker == "tri" else 11
    ex, ey = (x2 - ux * size, y2 - uy * size) if marker else (x2, y2)
    out = f'<line x1="{x1}" y1="{y1}" x2="{ex}" y2="{ey}" stroke="#000" stroke-width="{width}"{d}/>'
    if marker:
        half = size * (0.55 if marker == "tri" else 0.45)
        pts = [(x2, y2), (ex - uy * half, ey + ux * half), (ex + uy * half, ey - ux * half)]
        fill = "#fff" if marker == "tri" else "#000"
        out += '<polygon points="' + " ".join(f"{px:.1f},{py:.1f}" for px, py in pts) + f'" fill="{fill}" stroke="#000" stroke-width="1.3"/>'
    return out


# ---------------------------------------------------------------- ERD
ROW, HEAD, BW = 20, 28, 270
tables = {
    "categories": ((30, 40), ["id PK", "name UQ", "slug UQ", "description", "created_at", "updated_at"]),
    "recipes": ((350, 40), ["id PK", "title", "slug UQ", "description", "image_url", "servings", "prep_minutes",
                            "cook_minutes", "difficulty", "status", "category_id FK", "author_id FK", "created_at", "updated_at"]),
    "users": ((990, 40), ["id PK", "email UQ", "password_hash", "full_name", "avatar_url", "role", "is_active",
                          "created_at", "updated_at"]),
    "favorites": ((670, 290), ["id PK", "user_id FK", "recipe_id FK", "created_at"]),
    "reviews": ((670, 450), ["id PK", "user_id FK", "recipe_id FK", "rating", "comment", "created_at", "updated_at"]),
    "recipe_steps": ((30, 420), ["id PK", "recipe_id FK", "step_number", "instruction", "image_url"]),
    "recipe_ingredients": ((350, 420), ["id PK", "recipe_id FK", "ingredient_id FK", "quantity", "unit", "note"]),
    "pantry_items": ((990, 420), ["id PK", "user_id FK", "ingredient_id FK", "quantity", "unit", "expires_at",
                                  "created_at", "updated_at"]),
    "ingredients": ((670, 700), ["id PK", "name UQ", "slug UQ", "description", "image_url", "created_at", "updated_at"]),
}


def box(name):
    (x, y), cols = tables[name]
    return x, y, BW, HEAD + ROW * len(cols) + 8


def erd():
    out = []
    for name, ((x, y), cols) in tables.items():
        h = box(name)[3]
        out.append(f'<rect x="{x}" y="{y}" width="{BW}" height="{h}" fill="#fff" stroke="#000" stroke-width="1.4"/>')
        out.append(f'<rect x="{x}" y="{y}" width="{BW}" height="{HEAD}" fill="#e6e6e6" stroke="#000" stroke-width="1.4"/>')
        out.append(text(x + BW / 2, y + 19, name, 15, "middle", "bold"))
        for i, c in enumerate(cols):
            parts = c.split(" ")
            yy = y + HEAD + 16 + ROW * i
            out.append(text(x + 10, yy, parts[0], 13, weight="bold" if "PK" in parts else "normal",
                            style="italic" if "FK" in parts else "normal"))
            if len(parts) > 1:
                out.append(text(x + BW - 10, yy, parts[1], 11, "end", fill="#444"))

    def rel(p, c, a, b, label_a="1", label_b="n"):
        out.append(line(*p, *c))
        dx, dy = c[0] - p[0], c[1] - p[1]
        L = math.hypot(dx, dy)
        ux, uy = dx / L, dy / L
        for (px, py), lab, sgn in ((p, label_a, 1), (c, label_b, -1)):
            out.append(text(px + sgn * ux * 16 - uy * 10, py + sgn * uy * 16 + ux * 10 + 5, lab, 13, "middle", "bold"))

    rel((300, 110), (350, 110), None, None)                          # categories - recipes
    rel((990, 100), (620, 100), None, None)                          # users - recipes (author)
    rel((390, 356), (200, 420), None, None)                          # recipes - recipe_steps
    rel((485, 356), (485, 420), None, None)                          # recipes - recipe_ingredients
    rel((760, 700), (600, 576), None, None)                          # ingredients - recipe_ingredients
    rel((1125, 256), (1125, 420), None, None)                        # users - pantry_items
    rel((940, 780), (1080, 616), None, None)                         # ingredients - pantry_items
    rel((990, 220), (940, 310), None, None)                          # users - favorites
    rel((620, 300), (670, 330), None, None)                          # recipes - favorites
    rel((1010, 256), (940, 500), None, None)                         # users - reviews
    rel((620, 330), (670, 500), None, None)                          # recipes - reviews
    out.append(text(805, 92, "author_id", 12, "middle", style="italic", fill="#444"))
    return svg(1290, 900, "".join(out))


# ---------------------------------------------------------------- use case
def actor(x, y, name):
    return "".join([
        f'<circle cx="{x}" cy="{y}" r="13" fill="#fff" stroke="#000" stroke-width="1.5"/>',
        line(x, y + 13, x, y + 48, width=1.5), line(x - 22, y + 26, x + 22, y + 26, width=1.5),
        line(x, y + 48, x - 18, y + 78, width=1.5), line(x, y + 48, x + 18, y + 78, width=1.5),
        text(x, y + 100, name, 15, "middle", "bold"),
    ])


def usecase():
    out = []
    W, H = 1100, 1190
    out.append('<rect x="330" y="20" width="750" height="1130" fill="none" stroke="#000" stroke-width="1.5"/>')
    out.append(text(705, 50, "Hệ thống gợi ý công thức món ăn", 16, "middle", "bold"))
    cases = [
        ("Khách", ["Xem danh sách công thức", "Xem chi tiết công thức", "Xem đánh giá và điểm tổng hợp",
                   "Đăng ký tài khoản", "Đăng nhập"]),
        ("Người dùng", ["Quản lý Bếp của tôi", "Quản lý món yêu thích", "Viết, sửa, xoá đánh giá",
                        "Gợi ý món theo nguyên liệu"]),
        ("Quản trị viên", ["Quản lý công thức", "Quản lý nguyên liệu", "Quản lý danh mục*", "Quản lý người dùng*"]),
    ]
    y, cx, rx = 100, 760, 230
    actor_pos = {}
    for who, lst in cases:
        ys = []
        for c in lst:
            dashed = c.endswith("*")
            d = ' stroke-dasharray="6,4"' if dashed else ""
            out.append(f'<ellipse cx="{cx}" cy="{y}" rx="{rx}" ry="29" fill="#fff" stroke="#000" stroke-width="1.4"{d}/>')
            out.append(text(cx, y + 5, c.rstrip("*"), 15, "middle"))
            ys.append(y)
            y += 72
        ay = sum(ys) / len(ys) - 40
        actor_pos[who] = ay
        out.append(actor(120, ay, who))
        for yy in ys:
            out.append(line(150, ay + 26, cx - rx, yy, width=1.1))
        y += 50
    out.append(line(120, actor_pos["Người dùng"] - 18, 120, actor_pos["Khách"] + 108, marker="tri", width=1.4))
    out.append(line(120, actor_pos["Quản trị viên"] - 18, 120, actor_pos["Người dùng"] + 108, marker="tri", width=1.4))
    out.append(text(330, 1178, "Nét đứt: chức năng mới có API, chưa có trang trên giao diện web", 13, style="italic"))
    out.append(text(20, 1150, "Mũi tên tam giác: kế thừa quyền", 13, style="italic"))
    return svg(W, H, "".join(out))


# ---------------------------------------------------------------- kiến trúc
def rbox(x, y, w, h, title, lines, dashed=False, fill="#fff"):
    d = ' stroke-dasharray="7,4"' if dashed else ""
    out = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{fill}" stroke="#000" stroke-width="1.5"{d}/>',
           text(x + w / 2, y + 26, title, 15, "middle", "bold")]
    for i, l in enumerate(lines):
        out.append(text(x + w / 2, y + 52 + i * 20, l, 13, "middle"))
    return "".join(out)


def arch():
    out = []
    out.append(rbox(20, 60, 260, 170, "Giao diện (trình duyệt)", ["Next.js 16, React 19", "apps/web (/recommend, /pantry)", "apiFetch / authApiFetch",
                                                                 "JWT lưu trong localStorage"]))
    out.append(rbox(380, 40, 300, 210, "API NestJS 11", ["apps/api, tiền tố /api/v1", "helmet, CORS, ValidationPipe",
                                                         "JwtAuthGuard, RolesGuard", "controller → service", "Swagger /api/docs"]))
    out.append(rbox(780, 60, 200, 170, "Prisma ORM 7", ["schema.prisma", "9 bảng", "migrations + seed.cjs"]))
    out.append(rbox(1060, 60, 200, 170, "PostgreSQL 17", ["users, recipes,", "ingredients, pantry_items,", "favorites, reviews, ..."]))
    out.append(line(280, 130, 380, 130, marker="arr", width=1.6))
    out.append(line(380, 165, 280, 165, marker="arr", width=1.6))
    out.append(text(330, 120, "yêu cầu + Bearer JWT", 12, "middle"))
    out.append(text(330, 186, "phản hồi JSON", 12, "middle"))
    out.append(line(680, 145, 780, 145, marker="arr", width=1.6))
    out.append(line(980, 145, 1060, 145, marker="arr", width=1.6))
    # pipeline
    out.append(f'<rect x="20" y="330" width="1240" height="330" rx="10" fill="#f4f4f4" stroke="#000" stroke-width="1.5"/>')
    out.append(text(40, 356, "Dịch vụ truy hồi Python (evaluation/scripts/retrieval_service.py, HTTP nội bộ :8000)", 15, weight="bold"))
    out.append(rbox(40, 445, 220, 110, "Corpus", ["recipenlg_canonical.json", "1.000 công thức"]))
    out.append(rbox(330, 375, 260, 110, "Truy hồi từ khoá", ["BM25 (C1, C2, C3), TF-IDF", "Top 50 ứng viên"]))
    out.append(rbox(330, 515, 260, 110, "Truy hồi ngữ nghĩa (C2, C3)", ["all-MiniLM-L6-v2", "ChromaDB EphemeralClient"]))
    out.append(rbox(660, 445, 260, 110, "Kết hợp và xếp hạng", ["RRF k = 60 (C2, C3)", "0,6 × truy hồi + 0,4 × coverage"]))
    out.append(rbox(990, 445, 250, 110, "Kết quả", ["Top 5 + nguyên liệu thiếu", "RAGPipelineV4 theo minh chứng"]))
    out.append(line(260, 485, 330, 430, marker="arr", width=1.4))
    out.append(line(260, 515, 330, 570, marker="arr", width=1.4))
    out.append(line(590, 430, 660, 485, marker="arr", width=1.4))
    out.append(line(590, 570, 660, 515, marker="arr", width=1.4))
    out.append(line(920, 500, 990, 500, marker="arr", width=1.4))
    out.append(line(505, 250, 505, 330, marker="arr", width=1.6))
    out.append(line(555, 330, 555, 250, marker="arr", width=1.6))
    out.append(text(490, 294, "POST /recommend", 12, "end"))
    out.append(text(570, 294, "JSON Top 5 + minh chứng (ánh xạ slug PostgreSQL)", 12, "start"))
    return svg(1280, 680, "".join(out))


for name, fn in (("hinh_2_1_usecase", usecase), ("hinh_2_2_kien_truc", arch), ("hinh_2_3_erd", erd)):
    open(f"{OUT}/{name}.svg", "w", encoding="utf-8").write(fn())
print("ok")
