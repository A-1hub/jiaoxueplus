# -*- coding: utf-8 -*-
"""评估报告可视化：按学校数据生成矢量评估图，并导出 SVG / PNG / PDF / Word(可编辑)。

图表元素全部由参数决定，学校数据一变，图上分数、条形长度、阶梯高亮与
达标标记全部随之变化，不存在“一张固定示意图”。
"""
import io
import os
import zipfile
import datetime

import model_spec as ms


# ---------------- 通用绘图辅助 ----------------
def esc(t):
    return (str(t).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


FONT = "Noto Sans CJK SC, Microsoft YaHei, PingFang SC, sans-serif"


def _txt(x, y, s, size=18, color="#20303f", weight="normal", anchor="start", opacity=1.0):
    return (f'<text x="{x}" y="{y}" font-family="{FONT}" font-size="{size}" fill="{color}" '
            f'font-weight="{weight}" text-anchor="{anchor}" opacity="{opacity}">{esc(s)}</text>')


def _rect(x, y, w, h, fill, rx=0, stroke=None, sw=1, opacity=1.0):
    s = f' stroke="{stroke}" stroke-width="{sw}"' if stroke else ""
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" '
            f'opacity="{opacity}"{s}/>')


def _fmt(v, nd=2):
    if v is None:
        return "—"
    return f"{v:.{nd}f}"


def _lerp(a, b, t):
    return a + (b - a) * t


# ---------------- 主图 ----------------
W, H = 1680, 1360


def _layers_svg(layer_sc):
    """中间立体梯形金字塔（A1 输入层 / A2 过程层 / A3 输出层）。"""
    out = []
    cx = 430
    top_y, base_y = 215, 655
    half_top, half_base = 105, 285
    cuts = [(215, 355), (355, 510), (510, 655)]  # A3 / A2 / A1
    order = ["A3", "A2", "A1"]

    def half_at(y):
        return _lerp(half_top, half_base, (y - top_y) / (base_y - top_y))

    # 底座阴影
    out.append(f'<ellipse cx="{cx}" cy="{base_y + 16}" rx="{half_base * 0.95}" ry="16" fill="#0C3564" opacity="0.10"/>')

    for code, (y0, y1) in zip(order, cuts):
        layer = ms.LAYER_BY_CODE[code]
        w0, w1 = half_at(y0), half_at(y1)
        pts = f"{cx - w0},{y0} {cx + w0},{y0} {cx + w1},{y1} {cx - w1},{y1}"
        out.append(f'<polygon points="{pts}" fill="{layer["color"]}" stroke="#ffffff" stroke-width="3"/>')
        # 右侧暗面，制造立体感
        dx = 26
        pts2 = f"{cx + w0},{y0} {cx + w1},{y1} {cx + w1 + dx * 0.5},{y1 - 10} {cx + w0 + dx * 0.5},{y0 - 8}"
        out.append(f'<polygon points="{pts2}" fill="#0B1F33" opacity="0.18"/>')
        mid = (y0 + y1) / 2
        score = layer_sc.get(code)
        out.append(_txt(cx, mid - 14, f"{code} {layer['name']}", 22, "#ffffff", "bold", "middle"))
        out.append(_txt(cx, mid + 12, layer["stage"], 13, "#ffffff", "normal", "middle", 0.85))
        if score is not None:
            out.append(_txt(cx, mid + 50, _fmt(score), 34, "#ffffff", "bold", "middle"))

    # 底部 B1—B5 小牌
    labels = [("B1", "发展规划"), ("B2", "统筹保障"), ("B3", "数字化基础设施"),
              ("B4", "数字化教学资源"), ("B5", "教学数据治理")]
    bw, gap = 106, 11
    total = len(labels) * bw + (len(labels) - 1) * gap
    x0 = cx - total / 2
    for i, (code, name) in enumerate(labels):
        x = x0 + i * (bw + gap)
        out.append(_rect(x, base_y + 25, bw, 47, "#FFFFFF", 10, "#C9D6E4", 1.2))
        out.append(_txt(x + bw / 2, base_y + 45, code, 15, "#1F5FA8", "bold", "middle"))
        out.append(_txt(x + bw / 2, base_y + 63, name, 10, "#5B6B7B", "normal", "middle"))

    # 左右箭头：支撑与赋能 / 反馈与调整
    out.append('<defs><marker id="ar" markerWidth="10" markerHeight="10" refX="6" refY="3" orient="auto">'
               '<path d="M0,0 L6,3 L0,6 z" fill="#1F5FA8"/></marker>'
               '<marker id="ar2" markerWidth="10" markerHeight="10" refX="6" refY="3" orient="auto">'
               '<path d="M0,0 L6,3 L0,6 z" fill="#2E9E5B"/></marker></defs>')
    out.append(f'<path d="M {cx - half_base - 30} {base_y - 10} L {cx - half_top - 34} {top_y + 40}" '
               f'stroke="#1F5FA8" stroke-width="2.6" stroke-dasharray="8 6" fill="none" marker-end="url(#ar)" opacity="0.85"/>')
    out.append(f'<path d="M {cx + half_top + 34} {top_y + 40} L {cx + half_base + 30} {base_y - 10}" '
               f'stroke="#2E9E5B" stroke-width="2.6" stroke-dasharray="8 6" fill="none" marker-end="url(#ar2)" opacity="0.85"/>')
    out.append(f'<g transform="rotate(-72 {cx - half_base - 44} {(top_y + base_y) / 2})">'
               + _txt(cx - half_base - 44, (top_y + base_y) / 2, "支撑与赋能", 14, "#1F5FA8", "bold", "middle") + '</g>')
    out.append(f'<g transform="rotate(72 {cx + half_base + 44} {(top_y + base_y) / 2})">'
               + _txt(cx + half_base + 44, (top_y + base_y) / 2, "反馈与调整", 14, "#2E9E5B", "bold", "middle") + '</g>')
    return "\n".join(out)


def _stairs_svg(d_score, d_level):
    """右侧五级成熟度阶梯，本校得分标在高亮台阶上。"""
    out = []
    x0, step_w, gap = 890, 136, 8
    base_y = 640
    heights = [88, 120, 152, 184, 216]
    for i, lv in enumerate(ms.LEVELS):
        x = x0 + i * (step_w + gap)
        h = heights[i]
        active = (lv["code"] == d_level)
        out.append(_rect(x, base_y - h, step_w, h, lv["color"], 6,
                         "#0C3564" if active else None, 3))
        # 顶面
        out.append(f'<polygon points="{x},{base_y - h} {x + 16},{base_y - h - 14} {x + step_w + 16},{base_y - h - 14} '
                   f'{x + step_w},{base_y - h}" fill="{lv["color"]}" opacity="0.75"/>')
        out.append(_txt(x + step_w / 2, base_y - h + 30, lv["name"], 19, "#ffffff", "bold", "middle"))
        out.append(_txt(x + step_w / 2, base_y - h + 54, f"{lv['min']:.1f}—{min(lv['max'], 5.0):.1f}", 12,
                        "#ffffff", "normal", "middle", 0.9))
        out.append(_txt(x + step_w / 2, base_y + 26, lv["code"], 13, "#5B6B7B", "normal", "middle"))
        if active and d_score is not None:
            # 达标标记
            top = base_y - h - 14
            out.append(_rect(x + step_w / 2 - 62, top - 46, 124, 34, "#FFFFFF", 17, lv["color"], 2))
            out.append(_txt(x + step_w / 2, top - 23, f"本校 {d_score:.2f}", 17, lv["color"], "bold", "middle"))
            out.append(f'<polygon points="{x + step_w / 2 - 8},{top - 12} {x + step_w / 2 + 8},{top - 12} '
                       f'{x + step_w / 2},{top - 1}" fill="{lv["color"]}"/>')
    out.append(_txt(x0, base_y + 70, "成熟度等级（得分区间 1.0—5.0，左闭右开）", 13, "#7A8794"))
    return "\n".join(out)


def _bars_svg(ind_sc):
    """十三项指标得分条形图，按 A1/A2/A3 分组着色。"""
    out = []
    lx, bx0, bx1 = 214, 352, 1152
    y = 818
    row_h, bar_h = 33, 15
    out.append(_txt(70, y - 22, "十三项指标得分（B1—B13）", 20, "#20303f", "bold"))
    out.append(_txt(bx1, y - 22, "得分（1—5）", 12, "#7A8794", "normal", "end"))

    for ind in ms.INDICATORS:
        layer = ms.LAYER_BY_CODE[ind["layer"]]
        item = ind_sc.get(ind["code"], {"score": None, "n": 0})
        sc = item["score"]
        out.append(_rect(126, y + 1, 76, 19, layer["light"], 5))
        out.append(_txt(164, y + 15, ind["code"], 12, layer["color"], "bold", "middle"))
        out.append(_txt(lx, y + 15, ind["name"], 15, "#33475b"))
        out.append(_rect(bx0, y + 2, bx1 - bx0, bar_h, "#EDF1F5", 8))
        if sc is not None:
            w = min(bx1 - bx0, max(6, (min(sc, 5.0) - 1) / 4 * (bx1 - bx0)))
            out.append(_rect(bx0, y + 2, w, bar_h, layer["color"], 8))
        out.append(_txt(bx1 + 18, y + 15, _fmt(sc), 16, "#20303f", "bold"))
        if not item["n"]:
            out.append(_txt(bx1 + 74, y + 15, "无样本", 11, "#9AA6B2"))
        y += row_h
    return "\n".join(out)


def _role_bars_svg(roles):
    """明细缺失时的替代视图：三类主体得分。"""
    out = []
    lx, bx0, bx1 = 214, 352, 1152
    y = 818
    rows = [("teacher", "教师", "#1F5FA8"),
            ("education_manager", "教学管理者", "#E0812B"),
            ("student", "学生", "#2E9E5B")]
    out.append(_txt(70, y - 22, "三类主体得分（该校答卷暂无逐题明细）", 20, "#20303f", "bold"))
    out.append(_txt(bx1, y - 22, "得分（1—5）", 12, "#7A8794", "normal", "end"))
    for key, name, color in rows:
        sc = roles.get(key)
        out.append(_txt(lx, y + 15, name, 15, "#33475b"))
        out.append(_rect(bx0, y + 2, bx1 - bx0, 15, "#EDF1F5", 8))
        if sc is not None:
            out.append(_rect(bx0, y + 2, min(bx1 - bx0, max(6, (min(sc, 5.0) - 1) / 4 * (bx1 - bx0))), 15, color, 8))
        out.append(_txt(bx1 + 18, y + 15, _fmt(sc), 16, "#20303f", "bold"))
        y += 42
    out.append(_txt(70, y + 34,
                    "说明：该校答卷为汇总数据导入，未包含逐题作答记录；受访者在线填写问卷后，"
                    "本图将自动展开为 B1—B13 十三项指标得分。", 13, "#9AA6B2"))
    return "\n".join(out)


def build_svg(payload):
    """payload: 见 report_payload()。"""
    school = payload["school"]
    d_score = payload["d_score"]
    layer_sc = payload["layers"]
    ind_sc = payload["indicators"]
    d_code, d_name, d_color = ms.level_of(d_score)
    role = payload["roles"]
    gen = payload.get("generated_at") or datetime.datetime.now().strftime("%Y-%m-%d %H:%M")

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
        _rect(0, 0, W, H, "#FFFFFF"),
        # 顶部色带
        '<defs><linearGradient id="hdr" x1="0" y1="0" x2="1" y2="0">'
        '<stop offset="0" stop-color="#0C3564"/><stop offset="0.55" stop-color="#1F5FA8"/>'
        '<stop offset="1" stop-color="#3F8FD6"/></linearGradient></defs>',
        _rect(0, 0, W, 8, "url(#hdr)"),
        _txt(70, 78, "中小学教学数字化转型成熟度评估模型", 36, "#0C3564", "bold"),
    ]
    parts.append(_txt(70, 118, f"评估对象：{school}", 19, "#33475b", "bold"))
    parts.append(_txt(70, 146,
                      f"样本构成：教师 {role.get('teacher_n', 0)} 份 ｜ 教学管理者 {role.get('education_manager_n', 0)} 份 ｜ "
                      f"学生 {role.get('student_n', 0)} 份 ｜ 生成时间 {gen}",
                      14, "#7A8794"))

    # 右上综合得分卡
    parts.append(_rect(1300, 34, 310, 118, "#F5F9FE", 14, "#C9D6E4", 1.2))
    parts.append(_txt(1322, 64, "综合成熟度得分 D", 14, "#5B6B7B"))
    parts.append(_txt(1322, 126, _fmt(d_score), 52, d_color, "bold"))
    parts.append(_txt(1300 + 296, 74, d_code, 15, d_color, "bold", "end"))
    parts.append(_txt(1300 + 296, 100, d_name, 20, d_color, "bold", "end"))
    parts.append(_txt(1300 + 296, 126, "等级", 12, "#9AA6B2", "normal", "end"))

    parts.append(_layers_svg(layer_sc))
    parts.append(_txt(430, 760, "三层递进：支撑条件（输入）→ 教学实践（过程）→ 发展成效（输出）", 13, "#7A8794", "normal", "middle"))
    parts.append(_stairs_svg(d_score, d_code))
    if payload.get("has_detail"):
        parts.append(_bars_svg(ind_sc))
    else:
        parts.append(_role_bars_svg(role))

    # 页脚口径说明
    parts.append(_rect(70, 1288, 1540, 1.2, "#DCE3EA"))
    parts.append(_txt(70, 1316,
                      "口径：指标得分 = 该指标下全部计分量表题均值；层得分 = 层内指标等权平均；"
                      "综合得分 D = 三层加权（AHP 权重经专家赋权后替换，当前为三层等权）。", 12, "#7A8794"))
    parts.append(_txt(70, 1338,
                      "等级判定：初始级 [1.0,1.8) ｜ 发展级 [1.8,2.6) ｜ 成熟级 [2.6,3.4) ｜ 优化级 [3.4,4.2) ｜ 引领级 [4.2,5.0]。",
                      12, "#7A8794"))
    parts.append("</svg>")
    return "\n".join(parts)


# ---------------- 数据装配 ----------------
def report_payload(conn, school):
    ind_sc, unmapped = ms.indicator_scores(conn, school)
    layer_sc = ms.layer_scores(ind_sc)
    d_score = ms.overall_score(layer_sc)

    # 明细缺失时，用已有答卷分兜底（仅作参考，图上会标注）
    has_detail = any(v["n"] for v in ind_sc.values())
    roles = ms.role_scores(conn, school)
    counts = {}
    for role in ("teacher", "education_manager", "student"):
        counts[role + "_n"] = conn.execute(
            "SELECT COUNT(*) FROM responses WHERE school=? AND role=?", (school, role)).fetchone()[0]

    if not has_detail and d_score is None:
        # 完全没有明细，也没有逐题数据：D 取三类主体加权总分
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
    sec.page_width, sec.page_height = Cm(42.0), Cm(29.7)  # A3 横向，与图面比例接近
    for m in ("left_margin", "right_margin"):
        setattr(sec, m, Cm(1.6))
    sec.top_margin = Cm(1.4)
    sec.bottom_margin = Cm(1.2)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run(f"{payload['school']} · 中小学教学数字化转型成熟度评估图")
    run.bold = True
    run.font.size = Pt(16)
    run.font.name = "黑体"

    pic_p = doc.add_paragraph()
    pic_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.add_picture(io.BytesIO(png_bytes), width=Cm(28.5))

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
    names = src.namelist()
    doc_xml = src.read("word/document.xml").decode("utf-8")
    rels_xml = src.read("word/_rels/document.xml.rels").decode("utf-8")
    ctypes = src.read("[Content_Types].xml").decode("utf-8")

    # 找到 PNG 图片的 rId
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
    # 去掉没被替换的情况直接返回
    if svg_blip not in doc_xml:
        return docx_bytes

    rels_xml = rels_xml.replace(
        "</Relationships>",
        f'<Relationship Id="{svg_rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" '
        f'Target="media/{svg_name}"/></Relationships>')
    if 'Extension="svg"' not in ctypes:
        ctypes = ctypes.replace("<Types ", "<Types ", 1)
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
#（注：内容由AI生成）
