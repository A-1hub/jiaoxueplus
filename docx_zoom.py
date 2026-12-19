# -*- coding: utf-8 -*-
"""给导出的 docx 补一个 word/settings.xml，让 Word / WPS 打开时按 100% 显示。"""
import io
import zipfile

SETTINGS_XML = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    '<w:settings xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
    '<w:zoom w:percent="100"/>'
    '<w:view w:val="print"/>'
    '<w:defaultTabStop w:val="720"/>'
    '</w:settings>'
)

CT_OVERRIDE = (
    '<Override PartName="/word/settings.xml" '
    'ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.settings+xml"/>'
)

SET_REL = (
    '<Relationship Id="rId9" '
    'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/settings" '
    'Target="settings.xml"/>'
)

CT_NAME = "[Content_Types].xml"
RELS_NAME = "word/_rels/document.xml.rels"
SETTINGS_NAME = "word/settings.xml"


def rezip(data):
    zin = zipfile.ZipFile(io.BytesIO(data))
    names = zin.namelist()
    if SETTINGS_NAME in names:
        return data
    ct = zin.read(CT_NAME).decode("utf-8")
    if "settings.xml" not in ct:
        ct = ct.replace("</Types>", CT_OVERRIDE + "</Types>")
    if RELS_NAME in names:
        rels = zin.read(RELS_NAME).decode("utf-8")
        if "settings.xml" not in rels:
            rels = rels.replace("</Relationships>", SET_REL + "</Relationships>")
    else:
        rels = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            + SET_REL +
            '</Relationships>'
        )
    buf = io.BytesIO()
    zout = zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED)
    zout.writestr(CT_NAME, ct)
    for n in names:
        if n in (CT_NAME, RELS_NAME):
            continue
        zout.writestr(n, zin.read(n))
    zout.writestr(RELS_NAME, rels)
    zout.writestr(SETTINGS_NAME, SETTINGS_XML)
    zout.close()
    return buf.getvalue()
