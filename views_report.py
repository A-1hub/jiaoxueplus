# -*- coding: utf-8 -*-
"""管理端：评估报告可视化（按学校数据生成矢量评估图，多格式下载）。"""
import os

import streamlit as st

import db
import model_spec as ms
import report_figure as rf


@st.cache_data(show_spinner=False)
def _build(school, cache_key):
    """生成评估图；转 PNG / PDF / Word 依赖系统 cairo 库，
    云端若缺库则自动降级为只出 SVG，绝不让整页崩掉。"""
    conn = db.get_conn()
    payload = rf.report_payload(conn, school)
    svg = rf.build_svg(payload)
    png = pdf = docx = None
    try:
        png = rf.to_png(svg, scale=1)
    except Exception:
        png = None
    try:
        pdf = rf.to_pdf(svg)
    except Exception:
        pdf = None
    try:
        hi = rf.to_png(svg, scale=2)
        docx = rf.to_docx(payload, svg, hi)
    except Exception:
        docx = None
    conn.close()
    return payload, svg.encode("utf-8"), png, pdf, docx


def render(conn):
    st.markdown("---")
    st.subheader("评估报告图（按学校数据生成）")
    st.caption("选择学校后，系统按该校问卷作答自动计算 A1—A3 层得分与十三项指标得分，"
               "生成矢量评估图；可下载 SVG、PNG、PDF，以及可在 Word 中二次编辑的文档。")

    rows = conn.execute(
        "SELECT school, COUNT(*) AS n FROM responses WHERE school IS NOT NULL AND school<>'' GROUP BY school ORDER BY school"
    ).fetchall()
    if not rows:
        st.info("暂无答卷数据，收到答卷后此处会自动出现可生成的评估图。")
        return

    names = [r["school"] for r in rows]
    counts = {r["school"]: r["n"] for r in rows}
    school = st.selectbox("选择学校", names, format_func=lambda s: f"{s}（{counts[s]} 份答卷）")
    payload, svg_bytes, png_bytes, pdf_bytes, docx_bytes = _build(school, _conn_key())

    d_score = payload["d_score"]
    code, name, color = ms.level_of(d_score)

    m1, m2, m3 = st.columns(3)
    m1.metric("综合得分 D", f"{d_score:.2f}" if d_score is not None else "—")
    m2.metric("成熟度等级", f"{code} {name}" if d_score is not None else "—")
    m3.metric("逐题明细", "已覆盖" if payload["has_detail"] else "缺失（汇总导入）")

    if png_bytes:
        st.image(png_bytes, width="stretch")
    else:
        import base64
        b64 = base64.b64encode(svg_bytes).decode("ascii")
        st.markdown(
            f'<img src="data:image/svg+xml;base64,{b64}" style="width:100%;height:auto;">',
            unsafe_allow_html=True,
        )
        st.caption("当前环境未装 cairo 库，预览用 SVG 直接显示；补齐 packages.txt 后 PNG / PDF / Word 会自动恢复。")

    safe = school.replace("/", "_")
    cols = st.columns(4)
    cols[0].download_button("下载 SVG（矢量）", svg_bytes, file_name=f"{safe}_评估图.svg",
                            mime="image/svg+xml", width="stretch")
    if png_bytes:
        cols[1].download_button("下载 PNG（高清）", png_bytes, file_name=f"{safe}_评估图.png",
                                mime="image/png", width="stretch")
    if pdf_bytes:
        cols[2].download_button("下载 PDF", pdf_bytes, file_name=f"{safe}_评估图.pdf",
                                mime="application/pdf", width="stretch")
    if docx_bytes:
        cols[3].download_button("下载 Word（可编辑）", docx_bytes,
                                file_name=f"{safe}_评估图（Word可编辑）.docx",
                                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                                width="stretch")

    if len(names) > 1:
        if st.button("批量打包全部学校（SVG + PNG + PDF + Word）"):
            try:
                st.session_state["_rpt_zip"] = rf.export_zip(conn, names)
            except Exception as e:
                st.warning(f"打包失败：{e}")
        if st.session_state.get("_rpt_zip"):
            st.download_button("下载全部学校的评估图（ZIP）", st.session_state["_rpt_zip"],
                               file_name="各校评估图.zip", mime="application/zip")

    with st.expander("Word 可编辑版怎么用"):
        st.markdown(
            "1. 下载后用 Word 打开，图中元素是以 **矢量 SVG** 嵌入的，放大不虚。\n"
            "2. 右键单击图片 → **转换为形状**（Word 2016 及以上），图就拆成一个个可改的形状，"
            "文字、颜色、位置都能直接编辑。\n"
            "3. 若右键没有该菜单（WPS 或较旧版本），直接用下载的 **SVG** 文件，"
            "或在 PPT 里打开 SVG 后另存为图片再插入。"
        )

    with st.expander("分级口径与指标对应关系"):
        st.markdown(
            "**综合得分 D** = A1/A2/A3 层得分加权（AHP 权重未下发前按三层等权）；"
            "**层得分** = 层内指标等权平均；**指标得分** = 该指标下全部计分量表题均值。\n\n"
            "| 层 | 指标 |\n|---|---|\n"
            + "\n".join(
                f"| {l['code']} {l['name']}（{l['stage']}） | "
                + "、".join(f"{i['code']} {i['name']}" for i in ms.INDICATORS if i["layer"] == l["code"])
                + " |"
                for l in ms.LAYERS
            )
            + "\n\n等级：初始级 [1.0,1.8)、发展级 [1.8,2.6)、成熟级 [2.6,3.4)、优化级 [3.4,4.2)、引领级 [4.2,5.0]。"
        )
        unmapped = payload.get("unmapped") or []
        if unmapped:
            st.caption(f"未纳入计分的主观题：{len(unmapped)} 题（开放题不计分）。")


def _conn_key():
    return os.path.getmtime(db.DB_PATH)
