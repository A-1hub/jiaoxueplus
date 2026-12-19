# -*- coding: utf-8 -*-
"""评估报告可视化：按学校数据生成矢量评估图，并导出 SVG / PNG / PDF / Word(可编辑)。

版式（与老师给的示意图一致）：
  左：计算过程漏斗（指标赋权 → 数据采集 → 综合核算）+ 综合得分 D 与等级
  中：三层立体堆叠（A1 支撑条件输入层 / A2 教学实践过程层 / A3 发展成效输出层），
      底部 B1—B5 小牌、A2 内 B6—B10 齿轮、顶部 B11—B13 三根柱
  右：五级成熟度阶梯，本校所在台阶高亮
  下：B1—B13 十三项指标得分条形（分三栏排列）
图上所有数字、条形长度、台阶高亮均来自该校数据。
"""
import io
import os
import zipfile
import datetime

import model_spec as ms


W, H = 1680, 1200
FONT = "Noto Sans CJK SC, Source Han Sans SC, Microsoft YaHei, PingFang SC, sans-serif"


# ---------------- 通用绘图辅助 ----------------
def esc(t):
    return (str(t).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def _txt(x, y, s, size=18, color="#20303f", weight="normal", anchor="start", opacity=1.0, ls=0):
    extra = f' letter-spacing="{ls}"' if ls else ""
    return (f'<text x="{x}" y="{y}" font-family="{FONT}" font-size="{size}" fill="{color}" '
            f'font-weight="{weight}" text-anchor="{anchor}" opacity="{opacity}"{extra}>{esc(s)}</text>')


def _rect(x, y, w, h, fill, rx=0, stroke=None, sw=1, opacity=1.0):
    s = f' stroke="{stroke}" stroke-width="{sw}"' if stroke else ""
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" '
            f'opacity="{opacity}"{s}/>')


def _poly(pts, fill, stroke=None, sw=1, opacity=1.0):
    s = f' stroke="{stroke}" stroke-width="{sw}"' if stroke else ""
    p = " ".join(f"{x},{y}" for x, y in pts)
    return f'<polygon points="{p}" fill="{fill}" opacity="{opacity}"{s}/>'


def _shade(hex_color, k):
    """k>0 变亮，k<0 变暗。"""
    h = hex_color.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    if k >= 0:
        r, g, b = [int(v + (255 - v) * k) for v in (r, g, b)]
    else:
        r, g, b = [int(v * (1 + k)) for v in (r, g, b)]
    return "#%02X%02X%02X" % (r, g, b)


def _fmt(v, nd=2):
    if v is None:
        return "—"
    return f"{v:.{nd}f}"


def _shorten(name, n):
    return name if len(name) <= n else name[:n]


# ---------------- 左：计算过程 + 综合得分 ----------------
def _left_svg(d_score, d_code, d_name, d_color, roles):
    out = []
    cx = 280
    out.append(_txt(cx, 176, "计算过程", 19, "#3E4C5B", "bold", "middle", 1.0, 2))
    out.append(_txt(cx, 196, "CALCULATION PROCESS", 9, "#9AA6B2", "normal", "middle", 1.0, 1.2))

    top_y, bot_y = 214, 516
    half_top, half_bot = 205, 62
    bands = [
        ("指标赋权", "AHP 层次分析法 · 专家赋权", "#2E6FB7"),
        ("数据采集", "学生 · 教师 · 学校 三方问卷", "#3F86CE"),
        ("综合核算", "指标得分加权汇总", "#5FA2DE"),
    ]
    ys = [top_y, 314, 414, bot_y]

    def half_at(y):
        return half_top + (half_bot - half_top) * (y - top_y) / (bot_y - top_y)

    out.append(f'<ellipse cx="{cx}" cy="{bot_y + 14}" rx="{half_bot * 1.5}" ry="10" fill="#0C3564" opacity="0.10"/>')
    for i, (name, sub, color) in enumerate(bands):
        y0, y1 = ys[i], ys[i + 1]
        w0, w1 = half_at(y0), half_at(y1)
        out.append(_poly([(cx - w0, y0), (cx + w0, y0), (cx + w1, y1), (cx - w1, y1)], color,
                         "#FFFFFF", 2.5))
        # 右侧暗面
        out.append(_poly([(cx + w0, y0), (cx + w1, y1), (cx + w1 * 0.86 + 22, y1 - 8),
                          (cx + w0 * 0.9 + 22, y0 + 4)], "#0B1F33", None, 1, 0.16))
        mid = (y0 + y1) / 2
        out.append(_txt(cx, mid - 2, name, 21, "#FFFFFF", "bold", "middle"))
        out.append(_txt(cx, mid + 20, sub, 11, "#FFFFFF", "normal", "middle", 0.88))

    # 综合得分卡
    out.append(_rect(62, 548, 436, 128, "#F6FAFF", 14, "#C9D8E8", 1.4))
    out.append(_txt(280, 578, "D = Σ（指标得分 × 指标权重）", 16, "#1F3A56", "bold", "middle"))
    out.append(_rect(86, 594, 388, 1.2, "#DCE6F1"))
    out.append(_txt(96, 640, "D", 15, "#7A8794", "bold"))
    out.append(_txt(126, 650, _fmt(d_score), 44, d_color, "bold"))
    out.append(_txt(96, 668, "综合成熟度得分（1.0—5.0）", 10, "#9AA6B2"))
    out.append(_rect(318, 606, 152, 58, "#FFFFFF", 10, d_color, 1.6))
    out.append(_txt(394, 632, d_code, 22, d_color, "bold", "middle"))
    out.append(_txt(394, 654, d_name, 16, d_color, "bold", "middle"))

    # 三类主体得分
    out.append(_txt(62, 706, "三类主体得分", 13, "#3E4C5B", "bold"))
    rows = [("教师", roles.get("teacher"), "#1F5FA8"),
            ("教学管理者", roles.get("education_manager"), "#E0812B"),
            ("学生", roles.get("student"), "#2E9E5B")]
    y = 728
    for name, sc, color in rows:
        out.append(_txt(74, y + 12, name, 12, "#5B6B7B"))
        out.append(_rect(150, y + 2, 270, 11, "#EDF2F7", 6))
        if sc is not None:
            out.append(_rect(150, y + 2, max(6, (min(sc, 5.0) - 1) / 4 * 270), 11, color, 6))
        out.append(_txt(492, y + 13, _fmt(sc), 14, "#20303f", "bold", "end"))
        y += 30
    return "\n".join(out)


# ---------------- 中：三层立体堆叠 ----------------
def _block(cx, front_y, front_h, front_w, color, label, sub, score, dx=46, dy=30):
    """一个立体块：正面 + 顶面 + 右侧面。"""
    x0, x1 = cx - front_w / 2, cx + front_w / 2
    out = [
        _poly([(x0, front_y), (x1, front_y), (x1 + dx, front_y - dy), (x0 + dx, front_y - dy)],
              _shade(color, 0.30), "#FFFFFF", 1.6),
        _poly([(x1, front_y), (x1 + dx, front_y - dy), (x1 + dx, front_y + front_h - dy),
               (x1, front_y + front_h)], _shade(color, -0.22), "#FFFFFF", 1.6),
        _rect(x0, front_y, front_w, front_h, color, 0, "#FFFFFF", 1.6),
    ]
    out.append(_txt(x0 + 22, front_y + 34, label, 20, "#FFFFFF", "bold"))
    out.append(_txt(x0 + 22, front_y + 56, sub, 11, "#FFFFFF", "normal", "start", 0.9))
    if score is not None:
        out.append(_txt(x1 - 22, front_y + 42, _fmt(score), 26, "#FFFFFF", "bold", "end"))
    return "\n".join(out), (x0, x1, front_y)


def _gear(cx, cy, r, color):
    import math
    pts = []
    for i in range(24):
        a = 2 * math.pi * i / 24
        rr = r if i % 2 == 0 else r * 0.78
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    return (_poly(pts, color, "#FFFFFF", 1.2)
            + f'<circle cx="{cx}" cy="{cy}" r="{r * 0.34:.1f}" fill="#FFFFFF" opacity="0.95"/>')


def _stack_svg(layer_sc, ind_sc):
    out = []
    cx = 838
    a1c = ms.LAYER_BY_CODE["A1"]["color"]
    a2c = ms.LAYER_BY_CODE["A2"]["color"]
    a3c = ms.LAYER_BY_CODE["A3"]["color"]

    # 顶部三根柱（B11—B13，立在 A3 顶面上）
    cols = [("B11", "学生", 706), ("B12", "教师", 838), ("B13", "学校", 970)]
    base = 428
    for code, who, x in cols:
        ind = ms.IND_BY_CODE[code]
        sc = ind_sc.get(code, {}).get("score")
        h = 92 if sc is None else 88 + (min(sc, 5.0) - 1) / 4 * 56
        top = base - h
        fill = _shade(a3c, 0.30)
        out.append(_rect(x - 41, top, 82, h, fill, 7, _shade(a3c, -0.05), 1.2))
        out.append(_rect(x - 41, top, 82, 7, _shade(a3c, 0.52), 4))
        out.append(_txt(x, top + 30, code, 13, "#1D5B37", "bold", "middle"))
        out.append(_txt(x, top + 49, who, 14, "#134D2C", "bold", "middle"))
        out.append(_txt(x, top + 68, "发展成效", 9, "#2E6B45", "normal", "middle"))
        if sc is not None:
            out.append(_txt(x, base - 10, _fmt(sc), 15, "#134D2C", "bold", "middle"))

    # A1 支撑条件（输入层）→ A2 → A3 依次叠放
    a1, (a1x0, a1x1, _) = _block(cx, 700, 88, 560, a1c, "A1 支撑条件（输入层）",
                                  "规划 · 保障 · 设施 · 资源 · 治理　　输入层 INPUT",
                                  layer_sc.get("A1"))
    out.append(a1)

    # A1 下 B1—B5 小牌
    b1 = [("B1", "发展规划"), ("B2", "统筹保障"), ("B3", "数字化基础设施"),
          ("B4", "数字化教学资源"), ("B5", "教学数据治理")]
    bw, gap = 104, 10
    total = len(b1) * bw + (len(b1) - 1) * gap
    xb = cx - total / 2
    for i, (code, name) in enumerate(b1):
        x = xb + i * (bw + gap)
        sc = ind_sc.get(code, {}).get("score")
        out.append(_rect(x, 800, bw, 62, "#FFFFFF", 9, "#C9D6E4", 1.2))
        out.append(_txt(x + bw / 2, 820, code, 12, "#1F5FA8", "bold", "middle"))
        out.append(_txt(x + bw / 2, 836, _shorten(name, 7), 8, "#5B6B7B", "normal", "middle"))
        out.append(_txt(x + bw / 2, 855, _fmt(sc), 14, "#20303f", "bold", "middle"))

    # A2 教学实践（过程层）
    a2y = 570
    a2, (a2x0, a2x1, _) = _block(cx, a2y, 130, 520, a2c, "A2 教学实践（过程层）",
                                 "内容 · 组织 · 模式 · 流程 · 评价　　过程层 PROCESS",
                                 layer_sc.get("A2"))
    out.append(a2)
    b2 = [("B6", "内容创新"), ("B7", "组织转型"), ("B8", "模式转型"),
          ("B9", "流程转型"), ("B10", "评价转型")]
    slot = (470 - 50) / 5
    gx0 = a2x0 + 30 + slot / 2
    for i, (code, name) in enumerate(b2):
        x = gx0 + i * slot
        sc = ind_sc.get(code, {}).get("score")
        cy = a2y + 74
        out.append(_gear(x, cy, 14, _shade(a2c, 0.5)))
        out.append(_txt(x, cy + 4, code, 9, "#7A3F0C", "bold", "middle"))
        out.append(_txt(x, cy + 34, name, 9, "#FFFFFF", "normal", "middle", 0.95))
        out.append(_txt(x, cy + 46, _fmt(sc), 12, "#FFFFFF", "bold", "middle"))

    # A3 发展成效（输出层）
    a3, (a3x0, a3x1, _) = _block(cx, 454, 86, 380, a3c, "A3 发展成效（输出层）",
                                 "学生成长 · 教师发展 · 学校发展　　输出层 OUTPUT",
                                 layer_sc.get("A3"))
    out.append(a3)

    # 左右虚线箭头
    out.append('<defs><marker id="arA" markerWidth="9" markerHeight="9" refX="5" refY="3" orient="auto">'
               '<path d="M0,0 L6,3 L0,6 z" fill="#1F5FA8"/></marker>'
               '<marker id="arB" markerWidth="9" markerHeight="9" refX="5" refY="3" orient="auto">'
               '<path d="M0,0 L6,3 L0,6 z" fill="#2E9E5B"/></marker></defs>')
    out.append('<path d="M 512 790 L 512 412" stroke="#1F5FA8" stroke-width="2.2" '
               'stroke-dasharray="7 6" fill="none" marker-end="url(#arA)" opacity="0.8"/>')
    out.append('<path d="M 1176 412 L 1176 790" stroke="#2E9E5B" stroke-width="2.2" '
               'stroke-dasharray="7 6" fill="none" marker-end="url(#arB)" opacity="0.8"/>')
    out.append('<g transform="rotate(-90 498 600)">'
               + _txt(498, 600, "支撑与赋能", 12, "#1F5FA8", "bold", "middle") + '</g>')
    out.append('<g transform="rotate(90 1190 600)">'
               + _txt(1190, 600, "反馈与调整", 12, "#2E9E5B", "bold", "middle") + '</g>')
    return "\n".join(out)


# ---------------- 右：五级成熟度阶梯 ----------------
def _stairs_svg(d_score, d_code):
    out = []
    cx = 1414
    out.append(_txt(cx, 176, "成熟度等级", 19, "#3E4C5B", "bold", "middle", 1.0, 2))
    out.append(_txt(cx, 196, "COMMITMENT LEVEL", 9, "#9AA6B2", "normal", "middle", 1.0, 1.2))

    x0, step_w, gap = 1216, 68, 10
    base_y = 790
    heights = [96, 140, 184, 228, 272]
    for i, lv in enumerate(ms.LEVELS):
        x = x0 + i * (step_w + gap)
        h = heights[i]
        active = (lv["code"] == d_code)
        out.append(_rect(x, base_y - h, step_w, h, lv["color"], 4,
                         "#0C3564" if active else None, 3 if active else 0))
        # 顶面
        out.append(_poly([(x, base_y - h), (x + 12, base_y - h - 12),
                          (x + step_w + 12, base_y - h - 12), (x + step_w, base_y - h)],
                         _shade(lv["color"], 0.28)))
        out.append(_txt(x + step_w / 2, base_y - h + 26, lv["name"], 15, "#FFFFFF", "bold", "middle"))
        out.append(_txt(x + step_w / 2, base_y - h + 44, f"{lv['min']:.1f}—{min(lv['max'], 5.0):.1f}",
                        9, "#FFFFFF", "normal", "middle", 0.9))
        if active and d_score is not None:
            top = base_y - h - 12
            out.append(_rect(x + step_w / 2 - 40, top - 30, 80, 22, "#FFFFFF", 11, lv["color"], 1.8))
            out.append(_txt(x + step_w / 2, top - 14, f"{d_score:.2f}", 13, lv["color"], "bold", "middle"))
        out.append(_txt(x + step_w / 2, base_y + 20, lv["code"], 11, "#7A8794", "normal", "middle"))
    out.append(_rect(1200, base_y, 404, 1.4, "#C9D6E4"))
    out.append(_txt(1414, base_y + 46, "依据综合得分 D 判定所在层级", 10, "#9AA6B2", "normal", "middle"))
    out.append(f'<g transform="rotate(90 1636 560)">'
               + _txt(1636, 560, "等级跃升路径 · 数据驱动", 12, "#8A97A5", "bold", "middle") + '</g>')
    return "\n".join(out)


# ---------------- 下：十三项指标得分 ----------------
def _indicator_panel(ind_sc, has_detail):
    out = []
    out.append(_txt(60, 898, "十三项指标得分（B1—B13）", 19, "#20303f", "bold"))
    if not has_detail:
        out.append(_txt(60, 918, "该校答卷为汇总数据导入，暂无逐题作答记录；“—”处待收到在线逐题答卷后自动显示。",
                        11, "#9AA6B2"))
    out.append(_txt(1620, 898, "得分区间 1.0—5.0", 11, "#9AA6B2", "normal", "end"))
    out.append(_rect(60, 908, 1560, 1.2, "#E3EAF1"))

    cols = 3
    per = 5
    codes = [i["code"] for i in ms.INDICATORS]
    cw = 512
    for idx, code in enumerate(codes):
        c, r = idx // per, idx % per
        x = 62 + c * 524
        y = 930 + r * 40
        ind = ms.IND_BY_CODE[code]
        layer = ms.LAYER_BY_CODE[ind["layer"]]
        item = ind_sc.get(code, {"score": None, "n": 0})
        sc = item["score"]
        out.append(_rect(x, y, 38, 20, layer["light"], 5))
        out.append(_txt(x + 19, y + 14, code, 10, layer["color"], "bold", "middle"))
        out.append(_txt(x + 46, y + 14, ind["name"], 12, "#33475b"))
        bx0, bx1 = x + 190, x + 432
        out.append(_rect(bx0, y + 4, bx1 - bx0, 12, "#EDF1F5", 6))
        if sc is not None:
            out.append(_rect(bx0, y + 4, max(6, (min(sc, 5.0) - 1) / 4 * (bx1 - bx0)), 12, layer["color"], 6))
        out.append(_txt(x + 498, y + 15, _fmt(sc), 13, "#20303f", "bold", "end"))
    return "\n".join(out)


def build_svg(payload):
    """payload: 见 report_payload()。"""
    school = payload["school"]
    d_score = payload["d_score"]
    layer_sc = payload["layers"]
    ind_sc = payload["indicators"]
    has_detail = payload.get("has_detail")
    d_code, d_name, d_color = ms.level_of(d_score)
    role = payload["roles"]
    gen = payload.get("generated_at") or datetime.datetime.now().strftime("%Y-%m-%d %H:%M")

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
        _rect(0, 0, W, H, "#FFFFFF"),
        '<defs><linearGradient id="hdr" x1="0" y1="0" x2="1" y2="0">'
        '<stop offset="0" stop-color="#0C3564"/><stop offset="0.5" stop-color="#1F5FA8"/>'
        '<stop offset="1" stop-color="#3F8FD6"/></linearGradient></defs>',
        _rect(0, 0, W, 7, "url(#hdr)"),
        _txt(W / 2, 62, "中小学教学数字化转型成熟度评估模型", 34, "#0C3564", "bold", "middle"),
        _txt(W / 2, 92, "三层递进 · 十三项二级指标 · AHP 加权聚合 · 五级成熟度判定",
             13, "#7A8794", "normal", "middle"),
        _txt(W / 2, 120,
             f"评估对象：{school}　｜　样本：教师 {role.get('teacher_n', 0)} 份 · "
             f"教学管理者 {role.get('education_manager_n', 0)} 份 · 学生 {role.get('student_n', 0)} 份"
             f"　｜　生成时间 {gen}",
             12, "#9AA6B2", "normal", "middle"),
    ]

    parts.append(_left_svg(d_score, d_code, d_name, d_color, role))
    parts.append(_stack_svg(layer_sc, ind_sc))
    parts.append(_stairs_svg(d_score, d_code))
    parts.append(_indicator_panel(ind_sc, has_detail))

    # 页脚口径
    parts.append(_rect(60, 1132, 1560, 1.2, "#DCE3EA"))
    parts.append(_txt(60, 1160,
                      "口径：指标得分 B = 该指标下全部计分量表题均值；层得分 A = 层内指标等权平均；"
                      "综合得分 D = 三层加权（AHP 权重经专家赋权后替换，当前为三层等权）。", 11, "#7A8794"))
    parts.append(_txt(60, 1180,
                      "等级判定（左闭右开）：初始级 [1.0,1.8) ｜ 发展级 [1.8,2.6) ｜ 成熟级 [2.6,3.4) ｜ "
                      "优化级 [3.4,4.2) ｜ 引领级 [4.2,5.0]。", 11, "#7A8794"))
    parts.append("</svg>")
    return "\n".join(parts)


# ---------------- 数据装配 ----------------
def report_payload(conn, school):
    ind_sc, unmapped = ms.indicator_scores(conn, school)
    layer_sc = ms.layer_scores(ind_sc)
    d_score = ms.overall_score(layer_sc)

    has_detail = any(v["n"] for v in ind_sc.values())
    roles = ms.role_scores(conn, school)
    counts = {}
    for role in ("teacher", "education_manager", "student"):
        counts[role + "_n"] = conn.execute(
            "SELECT COUNT(*) FROM responses WHERE school=? AND role=?", (school, role)).fetchone()[0]

    if not has_detail and d_score is None:
        import scoring
        d_score = scoring.school_weighted(roles)

    return {
        "school": school,
        "indicators": ind_sc,
        "layers": layer_sc,
        "d_score": d_score,
        "roles": {**roles, **counts},
        "has_detail": has_detail,
        "unmapped": unmapped,
        "generated_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
    }


# ---------------- 导出 ----------------
def to_png(svg_text, scale=2):
    import cairosvg
    return cairosvg.svg2png(bytestring=svg_text.encode("utf-8"), output_width=W * scale, output_height=H * scale)


def to_pdf(svg_text):
    import cairosvg
    return cairosvg.svg2pdf(bytestring=svg_text.encode("utf-8"))


def to_docx(payload, svg_text, png_bytes):
    """生成含 SVG 的 Word 文档：Word 2016+ 打开后右键“转换为形状”即可逐块编辑。"""
    from docx import Document
    from docx.shared import Cm, Pt
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.enum.section import WD_ORIENT

    doc = Document()
    sec = doc.sections[0]
    sec.orientation = WD_ORIENT.LANDSCAPE
    sec.page_width, sec.page_height = Cm(42.0), Cm(29.7)
    for m in ("left_margin", "right_margin"):
        setattr(sec, m, Cm(1.2))
    sec.top_margin = Cm(1.2)
    sec.bottom_margin = Cm(1.0)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run(f"{payload['school']} · 中小学教学数字化转型成熟度评估图")
    run.bold = True
    run.font.size = Pt(15)
    run.font.name = "黑体"

    pic_p = doc.add_paragraph()
    pic_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.add_picture(io.BytesIO(png_bytes), width=Cm(29.0))

    note = doc.add_paragraph()
    note.alignment = WD_ALIGN_PARAGRAPH.LEFT
    r = note.add_run("说明：本图为矢量图形对象。在 Word 2016 及以上版本中，右键单击图片并选择"
                     "“转换为形状”，即可像编辑形状一样修改图中文字、颜色与位置；"
                     "若为 WPS 或较早版本 Word，可直接使用同目录下的 SVG 文件。")
    r.font.size = Pt(9)
    r.font.name = "宋体"

    raw = io.BytesIO()
    doc.save(raw)
    return _inject_svg(raw.getvalue(), svg_text)


def _inject_svg(docx_bytes, svg_text):
    """在 docx 的图片节点上挂 SVG 扩展（asvg:svgBlip），使 Word 优先显示矢量图。"""
    src = zipfile.ZipFile(io.BytesIO(docx_bytes))
    doc_xml = src.read("word/document.xml").decode("utf-8")
    rels_xml = src.read("word/_rels/document.xml.rels").decode("utf-8")
    ctypes = src.read("[Content_Types].xml").decode("utf-8")

    import re
    m = re.search(r'<Relationship Id="(rId\d+)"[^>]*Target="media/([^"]+\.png)"', rels_xml)
    if not m:
        return docx_bytes
    png_rid, media_name = m.group(1), m.group(2)
    svg_name = os.path.splitext(media_name)[0] + ".svg"
    svg_rid = "rIdSvg" + png_rid.replace("rId", "")

    doc_xml = doc_xml.replace("<w:document ",
                              '<w:document xmlns:asvg="http://schemas.microsoft.com/office/drawing/2016/SVG/main" ', 1)
    svg_blip = (f'<a:extLst><a:ext uri="{{96DAC541-7B7A-43D3-8B79-37D633B846F1}}">'
                f'<asvg:svgBlip r:embed="{svg_rid}"/></a:ext></a:extLst>')
    doc_xml = doc_xml.replace(f'<a:blip r:embed="{png_rid}"/>',
                              f'<a:blip r:embed="{png_rid}">{svg_blip}</a:blip>')
    if svg_blip not in doc_xml:
        return docx_bytes

    rels_xml = rels_xml.replace(
        "</Relationships>",
        f'<Relationship Id="{svg_rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" '
        f'Target="media/{svg_name}"/></Relationships>')
    if 'Extension="svg"' not in ctypes:
        idx = ctypes.rfind("</Types>")
        ctypes = ctypes[:idx] + '<Default Extension="svg" ContentType="image/svg+xml"/>' + ctypes[idx:]

    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as dst:
        for item in src.infolist():
            if item.filename == "word/document.xml":
                dst.writestr(item, doc_xml)
            elif item.filename == "word/_rels/document.xml.rels":
                dst.writestr(item, rels_xml)
            elif item.filename == "[Content_Types].xml":
                dst.writestr(item, ctypes)
            else:
                dst.writestr(item, src.read(item.filename))
        dst.writestr(f"word/media/{svg_name}", svg_text)
    return out.getvalue()


def export_zip(conn, schools):
    """批量导出多所学校（SVG+PNG+PDF+Word），返回 zip 字节。"""
    import zipfile
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for school in schools:
            payload = report_payload(conn, school)
            svg_text = build_svg(payload)
            png_bytes = to_png(svg_text)
            safe = school.replace("/", "_")
            z.writestr(f"{safe}/{safe}_评估图.svg", svg_text)
            z.writestr(f"{safe}/{safe}_评估图.png", png_bytes)
            z.writestr(f"{safe}/{safe}_评估图.pdf", to_pdf(svg_text))
            z.writestr(f"{safe}/{safe}_评估图（Word可编辑）.docx", to_docx(payload, svg_text, png_bytes))
    return buf.getvalue()


def export_all(conn, school, out_dir):
    """一次性导出四种格式，返回 {格式: 文件路径}。"""
    payload = report_payload(conn, school)
    svg_text = build_svg(payload)
    png_bytes = to_png(svg_text)
    os.makedirs(out_dir, exist_ok=True)
    safe = school.replace("/", "_")
    paths = {
        "svg": os.path.join(out_dir, f"{safe}_评估图.svg"),
        "png": os.path.join(out_dir, f"{safe}_评估图.png"),
        "pdf": os.path.join(out_dir, f"{safe}_评估图.pdf"),
        "docx": os.path.join(out_dir, f"{safe}_评估图（Word可编辑）.docx"),
    }
    open(paths["svg"], "w", encoding="utf-8").write(svg_text)
    open(paths["png"], "wb").write(png_bytes)
    open(paths["pdf"], "wb").write(to_pdf(svg_text))
    open(paths["docx"], "wb").write(to_docx(payload, svg_text, png_bytes))
    return paths, payload
