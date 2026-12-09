import os
import json

import streamlit as st

import data
import db
import common
import scoring


def respond_home():
    role = st.session_state.role
    common.render_header()
    st.markdown("<div class='card intro-card'>", unsafe_allow_html=True)
    st.subheader("中小学教学数字化转型成熟度评估系统")
    st.write(f"当前身份：{common.role_display(role)}")
    st.markdown("</div>", unsafe_allow_html=True)

    if role == "school":
        c1, c2 = st.columns(2)
        if c1.button("提交学校佐证材料", use_container_width=True):
            st.session_state.rpage = "evidence"
            st.rerun()
        if c2.button("查看材料提交记录", use_container_width=True):
            st.session_state.rpage = "evidence_list"
            st.rerun()
    else:
        bundle = data.QUESTIONS[role]
        c1, c2 = st.columns(2)
        if c1.button("进入填写问卷", use_container_width=True):
            st.session_state.rpage = "questionnaire"
            st.rerun()
        if c2.button("查看我的填写记录", use_container_width=True):
            st.session_state.rpage = "my_records"
            st.rerun()
        st.caption(bundle["intro"])

    link_map = {
        "teacher": "teacher_wjx",
        "education_manager": "manager_wjx",
        "student": "student_wjx",
        "school": "evidence_wx",
    }
    conn = db.get_conn()
    link = conn.execute("SELECT * FROM ext_links WHERE key=?", (link_map.get(role),)).fetchone()
    conn.close()
    if link and link["url"]:
        st.link_button(link["title"] or "外部通道", link["url"], use_container_width=True)
    else:
        st.caption("外部通道未配置")


def render_questionnaire(role):
    common.render_header()
    bundle = data.QUESTIONS[role]
    conn = db.get_conn()
    questions = common.get_questions(conn, role)

    st.markdown("<div class='card intro-card'>", unsafe_allow_html=True)
    st.markdown(f"**{data.ROLES[role]['code']}**")
    st.subheader(f"中小学教学数字化转型成熟度评估问卷（{data.ROLES[role]['short']}版）")
    st.write(bundle["intro"])
    st.markdown("</div>", unsafe_allow_html=True)

    with st.form("questionnaire_form"):
        st.markdown("<div class='card'>", unsafe_allow_html=True)
        st.markdown("**0 填答者信息**")
        st.caption("问卷本身匿名，学校名称用于后续按学校汇总成熟度，请如实填写。")
        school = st.text_input("学校名称 *", placeholder="例如：XX市第X中学")
        region = st.text_input("学校所在地（选填）", placeholder="例如：陕西省西安市")
        contact = st.text_input("联系方式（选填）", placeholder="手机号或微信号，便于回访")
        st.markdown("</div>", unsafe_allow_html=True)

        answers = {}
        scale_values = []
        sections = common.sections(role)
        for sec in sections:
            sec_questions = [q for q in questions if q["section"] == sec["key"]]
            if not sec_questions:
                continue
            st.markdown("<div class='card'>", unsafe_allow_html=True)
            st.markdown(f"**{sec['name']}**")
            if sec["intro"]:
                st.info(sec["intro"])
            for q in sec_questions:
                st.markdown(f"**{q['sort']}. {q['title']}** " + ("*" if q["required"] else ""))
                if q["dimension"]:
                    st.markdown(f"<span class='dim-tag'>{q['dimension']}</span>", unsafe_allow_html=True)
                ans = _render_question(q)
                answers[q["id"]] = ans
                if q["scored"] and q["q_type"] == "scale" and ans is not None and ans != "":
                    scale_values.append(int(ans))
            st.markdown("</div>", unsafe_allow_html=True)

        submitted = st.form_submit_button("提交问卷", use_container_width=True)

    if submitted:
        missing = [q["sort"] for q in questions if q["required"] and _is_blank(answers.get(q["id"]))]
        if not school.strip():
            st.error("请填写学校名称。")
        elif missing:
            st.error(f"还有必答题未作答：第 {', '.join(map(str, missing))} 题。")
        else:
            _save_response(conn, role, school.strip(), region.strip(), contact.strip(), questions, answers, scale_values)
            conn.close()
            st.session_state.rpage = "done"
            st.rerun()

    conn.close()


def _render_question(q):
    if q["q_type"] == "single":
        return st.radio(q["id"], q["options"], label_visibility="hidden", key=f"q_{q['id']}")
    if q["q_type"] == "multi":
        picked = []
        for idx, opt in enumerate(q["options"]):
            if st.checkbox(opt, key=f"q_{q['id']}_{idx}"):
                picked.append(opt)
        return "；".join(picked)
    return st.radio(
        q["id"], [1, 2, 3, 4, 5], label_visibility="hidden", horizontal=True,
        format_func=lambda x: f"{x} {data.SCALE_LABELS[x-1]}", key=f"q_{q['id']}"
    )


def _is_blank(v):
    return v is None or v == "" or (isinstance(v, list) and not v)


def _save_response(conn, role, school, region, contact, questions, answers, scale_values):
    score = scoring.score_from_values(scale_values)
    level_code, level_name, _ = scoring.level_from_score(score)
    level = f"{level_code} {level_name}" if score is not None else "—"
    cur = conn.execute(
        """INSERT INTO responses (username, role, school, region, contact, channel, score, level, ai_note, submitted_at)
           VALUES (?,?,?,?,?,?,?,?,?,?)""",
        (st.session_state.username, role, school, region, contact, "online", score, level, "", db.now_str()),
    )
    response_id = cur.lastrowid
    for q in questions:
        ans = answers.get(q["id"])
        if _is_blank(ans):
            ans = ""
        conn.execute(
            """INSERT INTO response_items (response_id, q_id, sort, title, q_type, dimension, answer)
               VALUES (?,?,?,?,?,?,?)""",
            (response_id, q["id"], q["sort"], q["title"], q["q_type"], q["dimension"], str(ans)),
        )
    conn.commit()


def render_done():
    common.render_header()
    st.markdown("<div class='card'>", unsafe_allow_html=True)
    st.success("问卷已提交，感谢您的支持与配合！")
    if st.button("返回首页"):
        st.session_state.rpage = "home"
        st.rerun()
    st.markdown("</div>", unsafe_allow_html=True)


def render_my_records():
    common.render_header()
    conn = db.get_conn()
    rows = conn.execute(
        "SELECT * FROM responses WHERE username=? ORDER BY id DESC",
        (st.session_state.username,),
    ).fetchall()
    st.subheader("我的填写记录")
    if not rows:
        st.info("暂无填写记录，您还没有提交过问卷。")
    for r in rows:
        items = conn.execute(
            "SELECT * FROM response_items WHERE response_id=? ORDER BY sort", (r["id"],)
        ).fetchall()
        level_text = f"　{r['level']}" if r["level"] and r["level"] != "—" else ""
        with st.expander(f"第 {r['id']} 次提交 · {r['school']} · {r['submitted_at']}{level_text}"):
            st.write(f"地区：{r['region'] or '—'}　联系方式：{r['contact'] or '—'}　提交渠道：{r['channel'] or '在线'}")
            for it in items:
                ans = it["answer"] if it["answer"] else "未作答"
                if it["q_type"] == "scale" and ans.isdigit():
                    idx = int(ans) - 1
                    if 0 <= idx < len(data.SCALE_LABELS):
                        ans = f"{ans} {data.SCALE_LABELS[idx]}"
                st.markdown(f"**{it['sort']}. {it['title']}**")
                st.write(ans)
    conn.close()
    if st.button("返回首页"):
        st.session_state.rpage = "home"
        st.rerun()


def render_evidence():
    common.render_header()
    conn = db.get_conn()

    st.markdown("<div class='card intro-card'>", unsafe_allow_html=True)
    st.caption("佐证材料提交说明")
    st.subheader("中小学教学数字化转型相关佐证材料提交")
    st.write(
        "尊敬的学校领导、负责老师：您好！我们是陕西师范大学教育学部信息技术课程与教学研究中心。"
        "为评估贵校教学数字化转型成熟度水平，特邀请贵校在测评平台上提交佐证材料，建议由分管校领导统筹，"
        "教务处或信息中心（电教馆）负责整理与上传。填报时请确保材料真实客观；方案制度类请提供正式发布稿或盖章件，"
        "台账名单等请保证数据清晰完整。课题组郑重承诺，所有提交材料仅用于本次教育科学研究并严格保密。"
    )
    st.markdown("</div>", unsafe_allow_html=True)

    with st.form("evidence_form"):
        st.markdown("<div class='card'>", unsafe_allow_html=True)
        st.markdown("**0 学校信息**")
        school = st.text_input("学校名称 *", placeholder="例如：XX市第X中学")
        region = st.text_input("所在地区（选填）", placeholder="例如：陕西省西安市雁塔区")
        contact = st.text_input("联系人及联系方式（选填）", placeholder="姓名 手机号／微信号")
        note = st.text_area("补充说明（选填）", placeholder="例如：部分材料涉密，已做脱敏处理；第 8 项材料尚在整理中……")
        st.markdown("</div>", unsafe_allow_html=True)

        st.markdown("<div class='card'>", unsafe_allow_html=True)
        st.markdown("**1 按清单上传材料**")
        st.caption(
            "支持 docx、doc、pdf、jpg、jpeg、png、zip，单个文件不超过 30MB，可一次选择多个文件。"
            "材料可分批提交，未备齐的项目可留空，后续再次提交即可（同一学校多次提交都会保留）。"
        )
        uploaded = {}
        for item in data.EVIDENCE_ITEMS:
            st.markdown("<div class='evidence-slot'>", unsafe_allow_html=True)
            st.markdown(
                f"<span class='slot-no'>{item['slot']}</span>**{item['title']}**",
                unsafe_allow_html=True,
            )
            st.write(item["desc"])
            st.caption(item["hint"])
            files = st.file_uploader(
                f"slot_{item['slot']}",
                type=data.ALLOWED_EVIDENCE_EXT,
                accept_multiple_files=True,
                label_visibility="hidden",
                key=f"ev_{item['slot']}",
            )
            uploaded[item["slot"]] = files or []
            st.markdown("</div>", unsafe_allow_html=True)

        submitted = st.form_submit_button("提交佐证材料", use_container_width=True)

    if submitted:
        if not school.strip():
            st.error("请填写学校名称。")
        else:
            _save_evidence(conn, school.strip(), region.strip(), contact.strip(), note.strip(), uploaded)
            conn.close()
            st.session_state.rpage = "evidence_done"
            st.rerun()
    conn.close()


def _save_evidence(conn, school, region, contact, note, uploaded):
    cur = conn.execute(
        """INSERT INTO evidence_batches (school, region, contact, note, channel, submitted_at)
           VALUES (?,?,?,?,?,?)""",
        (school, region, contact, note, "online", db.now_str()),
    )
    batch_id = cur.lastrowid
    folder = os.path.join(db.UPLOAD_DIR, f"batch_{batch_id}")
    os.makedirs(folder, exist_ok=True)
    for item in data.EVIDENCE_ITEMS:
        for f in uploaded.get(item["slot"], []):
            stored = f"{item['slot']}_{f.name}"
            with open(os.path.join(folder, stored), "wb") as out:
                out.write(f.getbuffer())
            conn.execute(
                """INSERT INTO evidence_files (batch_id, slot, title, filename, stored_name, uploaded_at)
                   VALUES (?,?,?,?,?,?)""",
                (batch_id, item["slot"], item["title"], f.name, f"batch_{batch_id}/{stored}", db.now_str()),
            )
    conn.commit()


def render_evidence_done():
    common.render_header()
    st.markdown("<div class='card'>", unsafe_allow_html=True)
    st.success("佐证材料已提交，系统已生成本次材料编号，可用于查询与补充提交。")
    if st.button("返回首页"):
        st.session_state.rpage = "home"
        st.rerun()
    st.markdown("</div>", unsafe_allow_html=True)


def render_evidence_list():
    common.render_header()
    conn = db.get_conn()
    st.subheader("我的材料提交记录")
    batches = conn.execute(
        "SELECT * FROM evidence_batches ORDER BY id DESC"
    ).fetchall()
    if not batches:
        st.info("暂无材料提交")
    for b in batches:
        files = conn.execute(
            "SELECT * FROM evidence_files WHERE batch_id=? ORDER BY slot", (b["id"],)
        ).fetchall()
        with st.expander(f"批次 {b['id']} · {b['school']} · {b['submitted_at']}（{len(files)} 个文件）"):
            st.write(f"地区：{b['region'] or '—'}　联系人：{b['contact'] or '—'}")
            if b["note"]:
                st.write(f"说明：{b['note']}")
            for f in files:
                st.write(f"{f['slot']}. {f['title']} — {f['filename']}")
    conn.close()
    if st.button("返回首页"):
        st.session_state.rpage = "home"
        st.rerun()
