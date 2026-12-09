import streamlit as st

import db
import data
import common
import views_respondent as vr
import views_admin as va

db.init_db()
common.inject_css()

if "login" not in st.session_state:
    st.session_state.login = False
if "rpage" not in st.session_state:
    st.session_state.rpage = "home"
if "edit_q" not in st.session_state:
    st.session_state.edit_q = None


def do_login(username, password):
    conn = db.get_conn()
    row = conn.execute("SELECT * FROM users WHERE username=? AND password=?", (username, password)).fetchone()
    if row is None:
        conn.close()
        return False, "账号或密码错误"
    if row["status"] == "停用":
        conn.close()
        return False, "该账号已停用，请联系管理员"
    conn.execute("UPDATE users SET last_login=? WHERE username=?", (db.now_str(), username))
    conn.commit()
    conn.close()
    st.session_state.login = True
    st.session_state.username = row["username"]
    st.session_state.role = row["role"]
    st.session_state.display_name = row["display_name"]
    st.session_state.school = row["school"]
    st.session_state.rpage = "home"
    return True, ""


if not st.session_state.login:
    st.markdown("<div class='card' style='max-width:420px;margin:40px auto;'>", unsafe_allow_html=True)
    st.title("账号登录")
    st.info("默认账号：manager / teacher / education_manager / student / school，密码均为 123456")
    with st.form("login_form"):
        username = st.text_input("账号", placeholder="例如 teacher")
        password = st.text_input("密码", type="password", placeholder="默认密码 123456")
        if st.form_submit_button("登录", use_container_width=True):
            ok, msg = do_login(username.strip(), password.strip())
            if ok:
                st.rerun()
            else:
                st.error(msg)
    st.markdown("</div>", unsafe_allow_html=True)

elif st.session_state.role == "admin":
    conn = db.get_conn()
    common.render_header()
    tabs = st.tabs(["总览看板", "答卷明细", "佐证材料", "校级汇总", "导入答卷/材料", "题库管理", "账号管理", "门户与链接配置"])
    with tabs[0]:
        va.dashboard(conn)
    with tabs[1]:
        va.submissions(conn)
    with tabs[2]:
        va.evidence(conn)
    with tabs[3]:
        va.schools(conn)
    with tabs[4]:
        va.import_data(conn)
    with tabs[5]:
        va.question_bank(conn)
    with tabs[6]:
        va.accounts(conn)
    with tabs[7]:
        va.portal(conn)
    conn.close()

else:
    role = st.session_state.role
    if role in ("teacher", "education_manager", "student"):
        if st.session_state.rpage == "questionnaire":
            vr.render_questionnaire(role)
        elif st.session_state.rpage == "done":
            vr.render_done()
        elif st.session_state.rpage == "my_records":
            vr.render_my_records()
        else:
            vr.respond_home()
    elif role == "school":
        if st.session_state.rpage == "evidence":
            vr.render_evidence()
        elif st.session_state.rpage == "evidence_done":
            vr.render_evidence_done()
        elif st.session_state.rpage == "evidence_list":
            vr.render_evidence_list()
        else:
            vr.respond_home()

st.markdown(
    "<div style='text-align:center;color:#6b7785;font-size:13px;padding:20px 0;'>"
    "陕西师范大学教育学部 · 信息技术课程与教学研究中心<br>"
    "本次调查以匿名方式进行，结果仅用于教育科学研究，材料严格保密。"
    "</div>",
    unsafe_allow_html=True,
)
