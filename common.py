import json

import streamlit as st

import data
import db


def inject_css():
    st.markdown(
        """
        <style>
        .stApp { background-color: #f5f7fa; }
        .brand-mark { display:inline-flex; align-items:center; justify-content:center;
            width:34px; height:34px; border-radius:9px; background:#2563eb; color:#fff;
            font-weight:700; margin-right:10px; }
        .card { background:#fff; border:1px solid #e8edf3; border-radius:14px;
            padding:20px; box-shadow:0 2px 10px rgba(15,40,80,0.06); margin-bottom:16px; }
        .intro-card { border-left:4px solid #2563eb; }
        .muted { color:#6b7785; font-size:14px; }
        .dim-tag { display:inline-block; font-size:12px; color:#2563eb; background:#eaf1fe;
            border-radius:6px; padding:2px 8px; margin-left:8px; }
        .metric-card { background:#fff; border:1px solid #e8edf3; border-radius:14px; padding:18px; }
        .metric-value { font-size:30px; font-weight:700; color:#1f2d3d; }
        .metric-title { color:#6b7785; font-size:14px; }
        .evidence-slot { border:1px dashed #d4dde8; border-radius:12px; padding:16px; margin-bottom:14px; }
        .slot-no { display:inline-flex; align-items:center; justify-content:center; width:26px; height:26px;
            border-radius:50%; background:#fdeee0; color:#e8820c; font-weight:700; margin-right:10px; }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_header(side_links=None):
    role = st.session_state.get("role", "")
    label = data.ROLES.get(role, {}).get("label", "")
    cols = st.columns([3, 1])
    with cols[0]:
        st.markdown(
            f'<div style="display:flex;align-items:center;">'
            f'<span class="brand-mark">数</span>'
            f'<span style="font-weight:700;font-size:17px;color:#1f2d3d;">中小学教学数字化转型成熟度评估系统</span>'
            f'</div>',
            unsafe_allow_html=True,
        )
    with cols[1]:
        c1, c2, c3 = st.columns(3)
        if c1.button("退出登录", key="hdr_logout"):
            st.session_state.clear()
            st.rerun()


def get_questions(conn, role):
    rows = conn.execute(
        "SELECT * FROM questions WHERE role=? AND status='active' ORDER BY sort, id",
        (role,),
    ).fetchall()
    out = []
    for r in rows:
        out.append(
            {
                "id": r["id"],
                "section": r["section"],
                "sort": r["sort"],
                "title": r["title"],
                "q_type": r["q_type"],
                "options": json.loads(r["options"] or "[]"),
                "required": bool(r["required"]),
                "scored": bool(r["scored"]),
                "dimension": r["dimension"] or "",
                "status": r["status"],
            }
        )
    return out


def sections(role):
    return data.QUESTIONS[role]["sections"]


def role_display(role):
    return data.ROLES.get(role, {}).get("label", role)
