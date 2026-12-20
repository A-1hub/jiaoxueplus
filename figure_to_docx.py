# -*- coding: utf-8 -*-
"""把评估图 SVG 转成「Word 原生形状」的 docx：打开即可直接点选、改字、改色、拖动。

思路：SVG 里的每一种基元（rect / polygon / ellipse / circle / 直线 path / text）
都映射成 DrawingML 的 wps:wsp 浮动形状，绝对定位到页面上；
Word / WPS 打开后每个文字块、色块、箭头都是独立形状，不需要“转换为形状”这一步。
"""
import re
import xml.etree.ElementTree as ET, docx_zoom as _docx_zoom

NS = {"s": "http://www.w3.org/2000/svg", "xlink": "http://www.w3.org/1999/xlink"}
EMU_PER_IN = 914400



# ---- 用真实字体量文字宽度，保证 Word 里与 SVG 排布一致 ----
_FONT_CACHE = {}
_FONT_CANDIDATES = {
    False: ["/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
            "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"],
    True: ["/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
           "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
           "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"],
}


def _font(bold, px):
    key = (bool(bold), max(int(px), 8))
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]
    f = None
    try:
        from PIL import ImageFont
        for path in _FONT_CANDIDATES[bool(bold)]:
            try:
                f = ImageFont.truetype(path, key[1])
                break
            except Exception:
                continue
    except Exception:
        f = None
    _FONT_CACHE[key] = f
    return f


def text_width(s, size, bold=False, ls=0):
    """返回文字在 SVG 坐标系里的像素宽度。"""
    f = _font(bold, max(size, 8) * 4)
    extra = ls * max(len(s) - 1, 0)
    if f is None:
        w = sum(1.0 if ord(c) > 127 else 0.56 for c in s) * size
        return w + extra
    try:
        w = f.getlength(s) / 4.0 * (size / max(size, 8))
    except Exception:
        w = sum(1.0 if ord(c) > 127 else 0.56 for c in s) * size
    return w + extra


GRAD_MAP = {"hdr": "24599B"}


def _hex(color, default=None):
    if not color or color in ("none", "transparent"):
        return default
    if str(color).startswith("url(#"):
        key = str(color)[5:].rstrip(")")
        return GRAD_MAP.get(key, default or "2E6FB7")
    color = color.strip()
    m = re.match(r"rgba?\(([\d.]+),\s*([\d.]+),\s*([\d.]+)", color)
    if m:
        r, g, b = [int(float(v)) for v in m.groups()]
        return "%02X%02X%02X" % (r, g, b)
    if color.startswith("#"):
        h = color[1:]
        if len(h) == 3:
            h = "".join(c * 2 for c in h)
        return h.upper()[:6]
    named = {"white": "FFFFFF", "black": "000000", "red": "FF0000"}
    return named.get(color.lower(), default)


def _num(v, default=0.0):
    try:
        return float(re.sub(r"[a-z%]+$", "", str(v)))
    except Exception:
        return default


def _fill_xml(fill, opacity=1.0):
    if not fill:
        return "<a:noFill/>"
    alpha = ""
    if opacity is not None and float(opacity) < 1:
        alpha = f'<a:alpha val="{int(round(float(opacity) * 100000))}"/>'
    return f'<a:solidFill><a:srgbClr val="{fill}">{alpha}</a:srgbClr></a:solidFill>'


def _line_xml(stroke, sw=1.0, opacity=1.0, dash=None):
    if not stroke:
        return "<a:ln><a:noFill/></a:ln>"
    alpha = ""
    if opacity is not None and float(opacity) < 1:
        alpha = f'<a:alpha val="{int(round(float(opacity) * 100000))}"/>'
    d = '<a:prstDash val="dash"/>' if dash else ""
    return (f'<a:ln w="{int(round(float(sw) * 9525))}"><a:solidFill><a:srgbClr val="{stroke}">{alpha}'
            f'</a:srgbClr></a:solidFill>{d}</a:ln>')


class Builder:
    def __init__(self, page_w_cm, page_h_cm, svg_w=1680.0, svg_h=1200.0,
                 left_cm=0.8, top_cm=0.6):
        self.pw = page_w_cm
        self.ph = page_h_cm
        self.left = left_cm
        self.top = top_cm
        # 图在页面上的可用宽度（cm）
        self.scale_cm = (page_w_cm - 2 * left_cm) / svg_w
        self.emu = int(self.scale_cm * 360000)  # 1cm = 360000 EMU
        self.shapes = []
        self.texts = []
        self.depth = 0

    # ---- 坐标换算 ----
    def cm(self, v):
        return (self.left + v * self.scale_cm) * 360000

    def cv(self, v):
        return (self.top + v * self.scale_cm) * 360000

    def sz(self, v):
        return max(int(v * self.scale_cm * 360000), 1)

    def add(self, xml):
        self.shapes.append(xml)

    def add_text(self, xml):
        self.texts.append(xml)

    # ---- 文本 ----
    def text(self, x, y, s, size, color, weight="normal", anchor="start", opacity=1.0,
             ls=0, italic=False, rot=0.0, rcx=0.0, rcy=0.0):
        if not s:
            return
        bold_w = str(weight) in ("bold", "700", "600", "800", "900")
        _b = 1.18 if size >= 22 else (1.30 if size >= 15 else 1.40)
        size = size * _b; ls = ls * _b; glyph = text_width(s, size, bold_w, ls)
        w = glyph * 1.18 + size * 0.6   # 文本框留余量，避免最后一个字被挤到下一行
        h = size * 1.9
        if rot:
            # 被 rotate(a cx cy) 包住的文字：以旋转中心为中心摆一个横排文本框，再整体旋转
            left = rcx - glyph / 2
            top = rcy - h / 2
        else:
            left = {"start": x, "middle": x - glyph / 2, "end": x - glyph}[anchor]
            top = y - size * 1.2
        align = "l"
        bold = ' b="1"' if str(weight) in ("bold", "700", "600", "800", "900") else ""
        it = ' i="1"' if italic else ""
        # 磅值 = px * 每 px 厘米数 * 360000 / 12700；w:sz 以半磅为单位，故再乘 2
        fsz = int(round(size * self.scale_cm * 360000 / 12700 * 2))  # 与 SVG 等号：磅值×2 得到半磅
        fill = _fill_xml(color or "000000", opacity)
        spc = f'<w:spacing w:val="{int(ls * 20)}"/>' if ls else ""
        self.add(f"""
<w:r><mc:AlternateContent><mc:Choice Requires="wps"><w:drawing>
<wp:anchor distT="0" distB="0" distL="0" distR="0" simplePos="0" relativeHeight="{120000+self.depth}" behindDoc="0" locked="0" layoutInCell="1" allowOverlap="1">
<wp:simplePos x="0" y="0"/>
<wp:positionH relativeFrom="page"><wp:posOffset>{int(self.cm(left))}</wp:posOffset></wp:positionH>
<wp:positionV relativeFrom="page"><wp:posOffset>{int(self.cv(top))}</wp:posOffset></wp:positionV>
<wp:extent cx="{self.sz(w)}" cy="{self.sz(h)}"/><wp:effectExtent l="0" t="0" r="0" b="0"/><wp:wrapNone/>
<wp:docPr id="{2000+self.depth}" name="Text {self.depth}"/>
<a:graphic><a:graphicData uri="http://schemas.microsoft.com/office/word/2010/wordprocessingShape">
<wps:wsp><wps:cNvSpPr txBox="1"/><wps:spPr><a:xfrm{(' rot="%d"' % int(round(rot*60000))) if rot else ''}><a:off x="0" y="0"/><a:ext cx="{self.sz(w)}" cy="{self.sz(h)}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/></wps:spPr>
<wps:txbx><w:txbxContent><w:p><w:pPr><w:spacing w:before="0" w:after="0" w:line="240" w:lineRule="auto"/><w:jc w:val="{align}"/>{spc}<w:rPr><w:rFonts w:ascii="微软雅黑" w:hAnsi="微软雅黑" w:eastAsia="微软雅黑"/><w:sz w:val="{fsz}"/><w:szCs w:val="{fsz}"/><w:color w:val="{color or '000000'}"/>{('<w:b/>' if bold else '')}{('<w:i/>' if italic else '')}</w:rPr></w:pPr>
<w:r><w:rPr><w:rFonts w:ascii="微软雅黑" w:hAnsi="微软雅黑" w:eastAsia="微软雅黑"/><w:sz w:val="{fsz}"/><w:szCs w:val="{fsz}"/><w:color w:val="{color or '000000'}"/>{('<w:b/>' if bold else '')}{('<w:i/>' if italic else '')}</w:rPr><w:t xml:space="preserve">{s}</w:t></w:r></w:p></w:txbxContent></wps:txbx>
<wps:bodyPr wrap="none" lIns="0" tIns="0" rIns="0" bIns="0" anchor="ctr" anchorCtr="0"><a:spAutoFit/></wps:bodyPr>
</wps:wsp></a:graphicData></a:graphic></wp:anchor></w:drawing></mc:Choice></mc:AlternateContent></w:r>""")
        self.depth += 1

    # ---- 形状 ----
    def shape(self, prst, x, y, w, h, fill=None, stroke=None, sw=1.0, opacity=1.0,
              stroke_opacity=1.0, dash=False, path=None):
        w = max(w, 0.6)
        h = max(h, 0.6)
        if path:
            geom = path
        else:
            geom = f'<a:prstGeom prst="{prst}"><a:avLst/></a:prstGeom>'
        self.add(f"""
<w:r><mc:AlternateContent><mc:Choice Requires="wps"><w:drawing>
<wp:anchor distT="0" distB="0" distL="0" distR="0" simplePos="0" relativeHeight="{1000+self.depth}" behindDoc="0" locked="0" layoutInCell="1" allowOverlap="1">
<wp:simplePos x="0" y="0"/>
<wp:positionH relativeFrom="page"><wp:posOffset>{int(self.cm(x))}</wp:posOffset></wp:positionH>
<wp:positionV relativeFrom="page"><wp:posOffset>{int(self.cv(y))}</wp:posOffset></wp:positionV>
<wp:extent cx="{self.sz(w)}" cy="{self.sz(h)}"/><wp:effectExtent l="0" t="0" r="0" b="0"/><wp:wrapNone/>
<wp:docPr id="{2000+self.depth}" name="Shape {self.depth}"/>
<a:graphic><a:graphicData uri="http://schemas.microsoft.com/office/word/2010/wordprocessingShape">
<wps:wsp><wps:cNvSpPr/><wps:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{self.sz(w)}" cy="{self.sz(h)}"/></a:xfrm>{geom}
{_fill_xml(fill, opacity)}{_line_xml(stroke, sw, stroke_opacity, dash)}</wps:spPr>
<wps:bodyPr/></wps:wsp></a:graphicData></a:graphic></wp:anchor></w:drawing></mc:Choice></mc:AlternateContent></w:r>""")
        self.depth += 1

    def polygon(self, pts, fill, stroke=None, sw=1.0, opacity=1.0):
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        x0, y0 = min(xs), min(ys)
        w, h = max(xs) - x0, max(ys) - y0
        if w < 0.6 or h < 0.6:
            return
        W = max(w, 0.6); H = max(h, 0.6)
        cmds = []
        for i, (px, py) in enumerate(pts):
            cx = int(round((px - x0) / W * 100000))
            cy = int(round((py - y0) / H * 100000))
            cmds.append(f'<a:{"moveTo" if i == 0 else "lnTo"}><a:pt x="{cx}" y="{cy}"/></a:{"moveTo" if i == 0 else "lnTo"}>')
        cmds.append("<a:close/>")
        geom = ('<a:custGeom><a:avLst/><a:gdLst/><a:ahLst/><a:cxnLst/><a:rect l="0" t="0" r="r" b="b"/>'
                f'<a:pathLst><a:path w="100000" h="100000">{"".join(cmds)}</a:path></a:pathLst></a:custGeom>')
        self.shape("rect", x0, y0, w, h, fill, stroke, sw, opacity, path=geom)

    def rect(self, x, y, w, h, fill=None, rx=0, stroke=None, sw=1.0, opacity=1.0, dash=False):
        prst = "roundRect" if rx and float(rx) > 0.5 else "rect"
        self.shape(prst, x, y, w, h, fill, stroke, sw, opacity, dash=dash)

    def ellipse(self, cx, cy, rx, ry, fill=None, stroke=None, sw=1.0, opacity=1.0):
        self.shape("ellipse", cx - rx, cy - ry, rx * 2, ry * 2, fill, stroke, sw, opacity)

    def line(self, x1, y1, x2, y2, stroke, sw=1.0, opacity=1.0, dash=False, arrow=False):
        # 用极细矩形画直线，避免 line 形状的翻转问题
        w = max(abs(x2 - x1), 0.8)
        h = max(abs(y2 - y1), 0.8)
        self.shape("rect", min(x1, x2), min(y1, y2), w, h,
                   fill=stroke, stroke=None, opacity=opacity, dash=False)
        if arrow and abs(y2 - y1) > abs(x2 - x1):
            tip = (x2, y2)
            d = 6 if y2 > y1 else -6
            self.polygon([(tip[0], tip[1]), (tip[0] - 5, tip[1] - d), (tip[0] + 5, tip[1] - d)], stroke, None, 0, opacity)


def parse_and_build(svg_text, builder):
    root = ET.fromstring(svg_text)
    _parents = {c: p for p in root.iter() for c in p}

    def _rot_of(el):
        a, cx, cy = 0.0, 0.0, 0.0
        node = _parents.get(el)
        while node is not None:
            tr = node.get("transform") or ""
            m = re.search(r"rotate\(\s*([-\d.]+)[ ,]+([-\d.]+)[ ,]+([-\d.]+)", tr)
            if m:
                a, cx, cy = float(m.group(1)), float(m.group(2)), float(m.group(3))
                break
            node = _parents.get(node)
        return a, cx, cy
    # 收集 marker 箭头颜色
    for el in root.iter():
        tag = el.tag.split("}")[-1]
        g = dict(el.attrib)
        op = _num(g.get("opacity", 1), 1)
        if op == 0:
            continue
        if tag == "rect":
            builder.rect(_num(g.get("x")), _num(g.get("y")), _num(g.get("width")), _num(g.get("height")),
                         _hex(g.get("fill")), _num(g.get("rx")), _hex(g.get("stroke")),
                         _num(g.get("stroke-width", 1), 1), op)
        elif tag == "polygon":
            pts = []
            for pair in g.get("points", "").split():
                if "," in pair:
                    a, b = pair.split(",")
                    pts.append((_num(a), _num(b)))
            if len(pts) >= 3:
                builder.polygon(pts, _hex(g.get("fill")), _hex(g.get("stroke")),
                                _num(g.get("stroke-width", 1), 1), op)
        elif tag == "ellipse":
            builder.ellipse(_num(g.get("cx")), _num(g.get("cy")), _num(g.get("rx")), _num(g.get("ry")),
                            _hex(g.get("fill")), _hex(g.get("stroke")), _num(g.get("stroke-width", 1), 1), op)
        elif tag == "circle":
            r = _num(g.get("r"))
            builder.ellipse(_num(g.get("cx")), _num(g.get("cy")), r, r, _hex(g.get("fill")),
                            _hex(g.get("stroke")), _num(g.get("stroke-width", 1), 1), op)
        elif tag == "path":
            d = g.get("d", "")
            m = re.match(r"\s*M\s*([-\d.]+)[ ,]+([-\d.]+)\s*L\s*([-\d.]+)[ ,]+([-\d.]+)", d)
            if m and not g.get("marker-end"):
                x1, y1, x2, y2 = [_num(v) for v in m.groups()]
                builder.line(x1, y1, x2, y2, _hex(g.get("stroke"), "000000"),
                             _num(g.get("stroke-width", 1), 1), op, bool(g.get("stroke-dasharray")))
            elif m:
                x1, y1, x2, y2 = [_num(v) for v in m.groups()]
                builder.line(x1, y1, x2, y2, _hex(g.get("stroke"), "000000"),
                             _num(g.get("stroke-width", 1), 1), op, bool(g.get("stroke-dasharray")), arrow=True)
        elif tag == "text":
            content = "".join(el.itertext()).strip()
            builder.text(_num(g.get("x")), _num(g.get("y")), content,
                         _num(g.get("font-size", 16), 16), _hex(g.get("fill"), "000000"),
                         g.get("font-weight", "normal"), g.get("text-anchor", "start"), op,
                         _num(g.get("letter-spacing", 0)), g.get("font-style") == "italic",
                         *_rot_of(el))
    return builder


DOC_HEAD = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
 xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
 xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
 xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"
 xmlns:wps="http://schemas.microsoft.com/office/word/2010/wordprocessingShape"
 xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006"
 mc:Ignorable="wps"><w:body>"""
DOC_TAIL = """<w:sectPr><w:pgSz w:w="{w}" w:h="{h}" w:orient="landscape"/>
<w:pgMar w:top="{mt}" w:right="{mr}" w:bottom="{mb}" w:left="{ml}" w:header="0" w:footer="0" w:gutter="0"/></w:sectPr></w:body></w:document>"""

CONTENT_TYPES = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="xml" ContentType="application/xml"/>
<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
</Types>"""

RELS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
</Relationships>"""


def write_docx(builder, path, title=""):
    body = "".join(builder.shapes) + "".join(builder.texts)
    head = DOC_HEAD + ('<w:p><w:pPr><w:spacing w:before="0" w:after="0"/></w:pPr>'
                       + body + '</w:p>')
    tail = DOC_TAIL.format(w=int(builder.pw / 2.54 * 1440), h=int(builder.ph / 2.54 * 1440),
                           mt=int(0.3 / 2.54 * 1440), mb=int(0.3 / 2.54 * 1440),
                           ml=int(builder.left / 2.54 * 1440), mr=int(builder.left / 2.54 * 1440))
    import zipfile
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", CONTENT_TYPES)
        z.writestr("_rels/.rels", RELS)
        z.writestr("word/document.xml", head + tail)
    return path


def build_docx_bytes(builder):
    """返回 docx 字节流（Streamlit 下载用）。"""
    import io as _io
    import zipfile as _zip
    body = "".join(builder.shapes) + "".join(builder.texts)
    head = DOC_HEAD + ('<w:p><w:pPr><w:spacing w:before="0" w:after="0"/></w:pPr>' + body + '</w:p>')
    tail = DOC_TAIL.format(w=int(builder.pw / 2.54 * 1440), h=int(builder.ph / 2.54 * 1440),
                           mt=int(0.3 / 2.54 * 1440), mb=int(0.3 / 2.54 * 1440),
                           ml=int(builder.left / 2.54 * 1440), mr=int(builder.left / 2.54 * 1440))
    buf = _io.BytesIO()
    with _zip.ZipFile(buf, "w", _zip.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", CONTENT_TYPES)
        z.writestr("_rels/.rels", RELS)
        z.writestr("word/document.xml", head + tail)
    return _docx_zoom.rezip(buf.getvalue())
