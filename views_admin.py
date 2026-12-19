import os
import io
import csv
import json

import streamlit as st
import pandas as pd

import data
import db
import common
import scoring
import exporter
import coze_client
import views_report
import model_spec as ms

TYPE_CN = {"single": "单选题", "multi": "多选题", "scale": "量表题（1-5）", "text": "文本题"}
ROLE_ORDER = ["teacher", "education_manager", "student"]


def _conn():
    return db.get_conn()


# ---------------- 总览看板 ----------------
def dashboard(conn):
    st.subheader("总览看板")
    resp = conn.execute("SELECT * FROM responses").fetchall()
    batches = conn.execute("SELECT * FROM evidence_batches").fetchall()
    files = conn.execute("SELECT * FROM evidence_files").fetchall()
    schools = {r["school"] for r in resp if r["school"]}

    m1, m2, m3, m4, m5 = st.columns(5)
    m1.markdown(f"<div class='metric-card'><div class='metric-value'>{len(resp)}</div><div class='metric-title'>答卷总数</div></div>", unsafe_allow_html=True)
    m2.markdown(f"<div class='metric-card'><div class='metric-value'>{len(batches)}</div><div class='metric-title'>学校材料批次数</div></div>", unsafe_allow_html=True)
    m3.markdown(f"<div class='metric-card'><div class='metric-value'>{len(files)}</div><div class='metric-title'>材料文件数</div></div>", unsafe_allow_html=True)
    m4.markdown(f"<div class='metric-card'><div class='metric-value'>{len(schools)}</div><div class='metric-title'>覆盖学校数</div></div>", unsafe_allow_html=True)
    pending = sum(1 for r in resp if r["score"] is not None and not r["ai_note"])
    m5.markdown(f"<div class='metric-card'><div class='metric-value'>{pending}</div><div class='metric-title'>待生成AI分析</div></div>", unsafe_allow_html=True)

    st.markdown("<div class='card'>", unsafe_allow_html=True)
    left, right = st.columns([3, 2])
    with left:
        st.markdown("**分身份统计**")
        rows = []
        for role in ROLE_ORDER:
            rs = [r for r in resp if r["role"] == role]
            avg = scoring.score_from_values([r["score"] for r in rs])
            rows.append({
                "身份": common.role_display(role),
                "样本数": len(rs),
                "平均综合得分": avg if avg is not None else "—",
                "说明": data.ROLES[role]["code"],
            })
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
        c1, c2 = st.columns(2)
        if c1.button("导出全部答卷 Excel"):
            df = exporter.answers_dataframe(conn)
            if not df.empty:
                st.download_button("确认下载", exporter.to_excel_bytes(df), "答卷汇总.xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
            else:
                st.info("暂无答卷数据")
        if c2.button("打包下载（答卷+材料）"):
            st.download_button("确认下载", exporter.build_all_zip(conn), "答卷与材料打包.zip", "application/zip")
    with right:
        st.markdown("**成熟度等级分布**")
        for lv in scoring.LEVELS:
            cnt = sum(1 for r in resp if r["level"] and r["level"].startswith(lv["code"]))
            st.markdown(
                f"<span style='display:inline-block;width:90px;color:{lv['color']};font-weight:600;'>{lv['code']} {lv['name']}</span>"
                f"&nbsp;&nbsp;{cnt} 份",
                unsafe_allow_html=True,
            )
    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown("<div class='card'>", unsafe_allow_html=True)
    st.markdown("**校级汇总（前 12 所）**")
    st.caption("加权规则：教师 35%、教学管理者 35%、学生 30%；某身份无样本时按其余权重重新归一。")
    summary = _school_summary(conn)
    st.dataframe(summary.head(12), use_container_width=True, hide_index=True)
    coze_client.render(conn, summary)
    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown("<div class='card'>", unsafe_allow_html=True)
    st.markdown("**最新提交**")
    latest = resp[-12:][::-1]
    if latest:
        rows = [{
            "编号": r["id"], "身份": common.role_display(r["role"]), "学校": r["school"] or "—",
            "得分": r["score"] if r["score"] is not None else "—", "等级": r["level"] or "—",
            "渠道": "问卷星导入" if r["channel"] == "wjx" else "在线", "时间": r["submitted_at"],
        } for r in latest]
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
    else:
        st.info("暂无提交")
    st.markdown("</div>", unsafe_allow_html=True)

    ai_enabled = conn.execute("SELECT value FROM app_config WHERE key='AI_ENABLED'").fetchone()
    model = conn.execute("SELECT value FROM app_config WHERE key='AI_MODEL'").fetchone()
    ai_txt = f"大模型分析：{'已启用' if ai_enabled and ai_enabled['value']=='1' else '未启用'}"
    if model:
        ai_txt += f"，模型 {model['value']}"
    st.caption(ai_txt)


# ---------------- 答卷明细 ----------------
def submissions(conn):
    st.subheader("答卷明细")
    df = exporter.answers_dataframe(conn)
    f1, f2, f3 = st.columns(3)
    role_opt = f1.selectbox("全部身份", ["全部身份"] + [common.role_display(r) for r in ROLE_ORDER])
    channel_opt = f2.selectbox("全部渠道", ["全部渠道", "本系统在线填写", "问卷星导入"])
    level_opt = f3.selectbox("全部等级", ["全部等级"] + [f"{lv['code']} {lv['name']}" for lv in scoring.LEVELS])
    kw = st.text_input("按学校名称搜索")

    if not df.empty:
        mask = pd.Series(True, index=df.index)
        if role_opt != "全部身份":
            mask &= df["身份"] == role_opt
        if channel_opt != "全部渠道":
            mask &= df["渠道"] == channel_opt
        if level_opt != "全部等级":
            mask &= df["等级"].str.startswith(level_opt.split()[0])
        if kw:
            mask &= df["学校"].str.contains(kw, na=False)
        df = df[mask]

    c1, c2 = st.columns(2)
    c1.download_button("导出当前结果 Excel", exporter.to_excel_bytes(df) if not df.empty else b"", "答卷明细.xlsx",
                       "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", disabled=df.empty)
    c2.download_button("导出 CSV", exporter.to_csv_bytes(df) if not df.empty else b"", "答卷明细.csv", "text/csv", disabled=df.empty)
    st.dataframe(df, use_container_width=True, hide_index=True)
    st.caption("最多显示最近 300 条；导出会包含全部符合条件的数据。")


# ---------------- 佐证材料 ----------------
def evidence(conn):
    st.subheader("佐证材料提交记录")
    st.caption("学校可按清单分批提交；同一学校多次提交会分别保留，便于追踪补充过程。")
    batches = conn.execute("SELECT * FROM evidence_batches ORDER BY id DESC").fetchall()
    files = conn.execute("SELECT * FROM evidence_files").fetchall()

    c1, c2 = st.columns(2)
    c1.download_button("打包下载全部（答卷+材料）", exporter.build_all_zip(conn), "答卷与材料打包.zip", "application/zip")
    c2.info("批量归档材料请在“导入答卷/材料”页签操作")

    rows = []
    for b in batches:
        bf = [f for f in files if f["batch_id"] == b["id"]]
        rows.append({
            "编号": b["id"], "学校": b["school"], "地区": b["region"] or "—",
            "联系人": b["contact"] or "—", "文件数": len(bf), "提交时间": b["submitted_at"],
        })
    st.dataframe(pd.DataFrame(rows) if rows else pd.DataFrame(columns=["编号", "学校", "地区", "联系人", "文件数", "提交时间"]),
                 use_container_width=True, hide_index=True)


# ---------------- 校级汇总 ----------------
def schools(conn):
    st.subheader("校级汇总与诊断")
    st.caption("综合得分 D：有逐题作答记录的学校按 A1—A3 三层层得分加权计算；仅有汇总分数的学校暂按教师 35%、"
               "教学管理者 35%、学生 30% 加权（某身份无样本时按其余权重归一）。材料列表示该校是否提交过佐证材料。")
    summary = _school_summary(conn)
    st.dataframe(summary, use_container_width=True, hide_index=True)
    coze_client.render(conn, summary)
    views_report.render(conn)


def _school_summary(conn):
    resp = conn.execute("SELECT * FROM responses").fetchall()
    ev_schools = {b["school"] for b in conn.execute("SELECT DISTINCT school FROM evidence_batches").fetchall()}
    by_school = {}
    for r in resp:
        if not r["school"]:
            continue
        by_school.setdefault(r["school"], []).append(r)

    rows = []
    for school, rs in by_school.items():
        group = {}
        for role in ROLE_ORDER:
            vals = [x["score"] for x in rs if x["role"] == role and x["score"] is not None]
            group[role] = scoring.score_from_values(vals) if vals else None
        role_total = scoring.school_weighted(group)
        # 有逐题明细时按 A1—A3 / B1—B13 口径算综合得分 D，否则退回三类主体加权分
        ind_sc, _ = ms.indicator_scores(conn, school)
        layer_sc = ms.layer_scores(ind_sc)
        model_total = ms.overall_score(layer_sc)
        total = model_total if model_total is not None else role_total
        code, name, _ = ms.level_of(total)
        rows.append({
            "学校": school,
            "教师": group["teacher"] if group["teacher"] is not None else "—",
            "管理者": group["education_manager"] if group["education_manager"] is not None else "—",
            "学生": group["student"] if group["student"] is not None else "—",
            "综合得分D": total if total is not None else "—",
            "等级": f"{code} {name}" if total is not None else "—",
            "佐证": "已提交" if school in ev_schools else "未提交",
        })
    rows.sort(key=lambda x: (x["综合得分D"] == "—", -(x["综合得分D"] if isinstance(x["综合得分D"], float) else 0)))
    return pd.DataFrame(rows) if rows else pd.DataFrame(columns=["学校", "教师", "管理者", "学生", "综合得分D", "等级", "佐证"])


# ---------------- 导入答卷 / 材料 ----------------
LEVEL_TEXT = {"非常不符合": 1, "比较不符合": 2, "一般": 3, "比较符合": 4, "非常符合": 5}


def _normalize_scale(v):
    if v is None:
        return None
    s = str(v).strip()
    if s.isdigit():
        return int(s)
    for text, val in LEVEL_TEXT.items():
        if text in s:
            return val
    return None


def import_data(conn):
    st.subheader("导入答卷与佐证材料")
    st.caption("用于方向二：在问卷星或微信小程序收集后，把导出的表格与材料导入本系统，与在线通道的数据合并统计、统一导出。")

    st.markdown("<div class='card'>", unsafe_allow_html=True)
    st.markdown("**① 导入问卷星答卷（xlsx / csv）**")
    st.caption("在问卷星后台“分析&下载”→“下载答卷”选择 Excel 或 CSV，导入时选择对应身份。系统按题面自动匹配列；匹配不到的基本情况列会被忽略。若文件里没有学校列，可在下方统一指定学校名称。")
    role_label = st.selectbox("问卷身份 *", ["问卷1（教师版）", "问卷2（教学管理者版）", "问卷3（学生版）"])
    role_map = {"问卷1（教师版）": "teacher", "问卷2（教学管理者版）": "education_manager", "问卷3（学生版）": "student"}
    role = role_map[role_label]
    up = st.file_uploader("答题文件 *", type=["xlsx", "csv"])
    imp_school = st.text_input("统一学校名称（选填）", placeholder="例：XX市第X中学；文件内无学校列时使用")
    imp_region = st.text_input("地区（选填）", placeholder="例：陕西省西安市")
    if st.button("导入答卷", type="primary"):
        if up is None:
            st.error("请选择答题文件。")
        else:
            _import_answers(conn, role, up, imp_school.strip(), imp_region.strip())
    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown("<div class='card'>", unsafe_allow_html=True)
    st.markdown("**② 批量导入佐证材料**")
    st.caption("文件名以清单号开头即可自动归档，例如 1_数字化转型规划.pdf、05 创客空间照片.zip。没有编号的文件会归到“未标注”。")
    ev_school = st.text_input("学校名称 *")
    ev_region = st.text_input("地区（选填）")
    ev_contact = st.text_input("联系人（选填）")
    ev_note = st.text_input("说明（选填）", placeholder="例：由微信小程序收集后批量上传")
    ev_files = st.file_uploader("选择文件（可多选）", type=data.ALLOWED_EVIDENCE_EXT, accept_multiple_files=True)
    if st.button("批量归档材料", type="primary"):
        if not ev_school.strip():
            st.error("请填写学校名称。")
        elif not ev_files:
            st.error("请选择要归档的文件。")
        else:
            _import_evidence(conn, ev_school.strip(), ev_region.strip(), ev_contact.strip(), ev_note.strip(), ev_files)
    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown("**最近导入记录**")
    imp_resp = conn.execute("SELECT * FROM responses WHERE channel='wjx' ORDER BY id DESC LIMIT 20").fetchall()
    imp_ev = conn.execute("SELECT * FROM evidence_batches WHERE channel='wjx' ORDER BY id DESC LIMIT 20").fetchall()
    imp_rows = [
        {"类型": "答卷", "学校": r["school"] or "—", "身份": common.role_display(r["role"]), "时间": r["submitted_at"] or ""}
        for r in imp_resp
    ] + [
        {"类型": "材料批次", "学校": b["school"] or "—", "身份": "负责人", "时间": b["submitted_at"] or ""}
        for b in imp_ev
    ]
    imp_rows.sort(key=lambda x: x["时间"], reverse=True)
    if imp_rows:
        st.dataframe(pd.DataFrame(imp_rows), use_container_width=True, hide_index=True)
    else:
        st.info("暂无导入记录")


def _import_answers(conn, role, up, school_default, region_default):
    try:
        df = pd.read_excel(up) if up.name.endswith("xlsx") else pd.read_csv(up)
    except Exception as e:
        st.error(f"文件读取失败：{e}")
        return
    questions = common.get_questions(conn, role)
    col_map = {}
    for col in df.columns:
        col_s = str(col).strip()
        for q in questions:
            if q["title"] and (q["title"] in col_s or col_s in q["title"]):
                col_map[col] = q
                break

    school_col = next((c for c in df.columns if "学校" in str(c)), None)
    region_col = next((c for c in df.columns if "地区" in str(c) or "所在地" in str(c)), None)
    imported = 0
    for _, row in df.iterrows():
        school = str(row[school_col]).strip() if school_col and pd.notna(row[school_col]) else school_default
        region = str(row[region_col]).strip() if region_col and pd.notna(row[region_col]) else region_default
        scale_values = []
        items = []
        for col, q in col_map.items():
            val = row[col]
            if pd.isna(val):
                val = ""
            val = str(val).strip()
            answer = val
            if q["q_type"] == "scale":
                num = _normalize_scale(val)
                answer = str(num) if num is not None else val
                if q["scored"] and num is not None:
                    scale_values.append(num)
            items.append((q, answer))
        score = scoring.score_from_values(scale_values)
        level_code, level_name, _ = scoring.level_from_score(score)
        level = f"{level_code} {level_name}" if score is not None else "—"
        cur = conn.execute(
            """INSERT INTO responses (username, role, school, region, contact, channel, score, level, ai_note, submitted_at)
               VALUES (?,?,?,?,?,?,?,?,?,?)""",
            ("imported", role, school, region, "", "wjx", score, level, "", db.now_str()),
        )
        rid = cur.lastrowid
        for q, answer in items:
            conn.execute(
                """INSERT INTO response_items (response_id, q_id, sort, title, q_type, dimension, answer)
                   VALUES (?,?,?,?,?,?,?)""",
                (rid, q["id"], q["sort"], q["title"], q["q_type"], q["dimension"], answer),
            )
        imported += 1
    conn.commit()
    st.success(f"已导入 {imported} 份答卷。")


def _import_evidence(conn, school, region, contact, note, ev_files):
    cur = conn.execute(
        """INSERT INTO evidence_batches (school, region, contact, note, channel, submitted_at)
           VALUES (?,?,?,?,?,?)""",
        (school, region, contact, note, "wjx", db.now_str()),
    )
    batch_id = cur.lastrowid
    folder = os.path.join(db.UPLOAD_DIR, f"batch_{batch_id}")
    os.makedirs(folder, exist_ok=True)
    slot_by_name = {item["slot"]: item for item in data.EVIDENCE_ITEMS}
    for f in ev_files:
        slot = None
        for ch in f.name:
            if ch.isdigit():
                slot = int(ch)
                break
        item = slot_by_name.get(slot)
        stored = f"{slot}_{f.name}" if slot else f"未标注_{f.name}"
        with open(os.path.join(folder, stored), "wb") as out:
            out.write(f.getbuffer())
        conn.execute(
            """INSERT INTO evidence_files (batch_id, slot, title, filename, stored_name, uploaded_at)
               VALUES (?,?,?,?,?,?)""",
            (batch_id, slot or 0, item["title"] if item else "未标注", f.name, f"batch_{batch_id}/{stored}", db.now_str()),
        )
    conn.commit()
    st.success(f"已归档 {len(ev_files)} 个文件到批次 {batch_id}。")


# ---------------- 题库管理 ----------------
SECTION_CN = {"basic": "基本情况", "scale": "成熟度（量表）"}
SECTION_KEY = {v: k for k, v in SECTION_CN.items()}
TYPE_LIST = ["single", "multi", "scale", "text"]


def question_bank(conn):
    st.subheader("题库管理")
    role = st.radio("当前角色", ["teacher", "education_manager", "student"],
                    format_func=lambda r: common.role_display(r), horizontal=True)
    col_a, col_b = st.columns(2)
    if col_a.button("刷新"):
        st.rerun()
    if col_b.button("恢复内置题目"):
        db.reset_questions()
        st.success("已恢复内置题目。")
        st.rerun()

    st.caption("公用题库对全部填答者生效。删除已被作答过的题时，系统会自动改为停用，避免历史答卷失去题面。"
               "量表题可勾选“计入得分”并归属到某个维度：该维度得分按已作答题目均值计算，原有权重不变。")

    questions = common.get_questions(conn, role)
    rows = []
    for q in questions:
        rows.append({
            "范围": "公用", "分区": SECTION_CN.get(q["section"], q["section"]), "题号": q["sort"],
            "题型": TYPE_CN[q["q_type"]], "题干": q["title"], "必答": "是" if q["required"] else "否",
            "计分": "计分" if q["scored"] else "—", "维度": q["dimension"] or "—", "状态": "启用" if q["status"] == "active" else "停用",
            "id": q["id"],
        })
    df = pd.DataFrame(rows)
    st.dataframe(df.drop(columns=["id"]), use_container_width=True, hide_index=True)

    st.markdown("**题目操作**")
    for q in questions:
        c1, c2, c3, c4 = st.columns([3, 1, 1, 1])
        c1.write(f"{q['sort']}. {q['title']}")
        if c2.button("编辑", key=f"edit_q_{q['id']}"):
            st.session_state.edit_q = q["id"]
        if c3.button("停用" if q["status"] == "active" else "启用", key=f"toggle_q_{q['id']}"):
            new_status = "disabled" if q["status"] == "active" else "active"
            conn.execute("UPDATE questions SET status=? WHERE id=?", (new_status, q["id"]))
            conn.commit()
            st.rerun()
        if c4.button("删除", key=f"del_q_{q['id']}"):
            referenced = conn.execute("SELECT COUNT(*) FROM response_items WHERE q_id=?", (q["id"],)).fetchone()[0]
            if referenced > 0:
                conn.execute("UPDATE questions SET status='disabled' WHERE id=?", (q["id"],))
                st.warning("该题已有作答记录，已改为停用而非物理删除。")
            else:
                conn.execute("DELETE FROM questions WHERE id=?", (q["id"],))
            conn.commit()
            st.rerun()

    if st.session_state.get("edit_q"):
        _edit_question(conn, role, st.session_state.edit_q)

    with st.expander("新增题目"):
        _question_form(conn, role, None)


def _question_form(conn, role, q):
    with st.form("q_form"):
        sec_cn = st.selectbox("分区", list(SECTION_CN.values()),
                              index=list(SECTION_CN.values()).index(SECTION_CN[q["section"]]) if q else 0)
        type_cn = st.selectbox("题型", [TYPE_CN[t] for t in TYPE_LIST],
                                index=[TYPE_CN[t] for t in TYPE_LIST].index(TYPE_CN[q["q_type"]]) if q else 0)
        title = st.text_input("题干", value=q["title"] if q else "")
        options_text = ""
        if q and q["options"]:
            options_text = "\n".join(q["options"])
        options = st.text_area("选项（每行一个；量表题不需要填）", value=options_text)
        required = st.checkbox("必答", value=q["required"] if q else True)
        scored = st.checkbox("计入成熟度得分", value=q["scored"] if q else False)
        allow_unknown = st.checkbox("允许选择“不清楚”（不计分）", value=q.get("allow_unknown") if q else False)
        dimension = st.text_input("所属维度（仅计入得分的量表题需要）", value=q["dimension"] if q else "")
        if st.form_submit_button("保存题目" if q else "新增题目"):
            if not title.strip():
                st.error("题干不能为空。")
                return
            type_key = [k for k, v in TYPE_CN.items() if v == type_cn][0]
            opt_list = [x.strip() for x in options.splitlines() if x.strip()]
            sort = q["sort"] if q else conn.execute("SELECT COALESCE(MAX(sort),0)+1 FROM questions WHERE role=?", (role,)).fetchone()[0]
            if q:
                conn.execute(
                    """UPDATE questions SET section=?, sort=?, title=?, q_type=?, options=?, required=?, scored=?, dimension=?, allow_unknown=?
                       WHERE id=?""",
                    (SECTION_KEY[sec_cn], sort, title.strip(), type_key, json.dumps(opt_list, ensure_ascii=False),
                     1 if required else 0, 1 if scored else 0, dimension.strip(),
                     1 if allow_unknown else 0, q["id"]),
                )
            else:
                conn.execute(
                    """INSERT INTO questions (role, section, sort, title, q_type, options, required, scored, dimension, allow_unknown, status)
                       VALUES (?,?,?,?,?,?,?,?,?,?, 'active')""",
                    (role, SECTION_KEY[sec_cn], sort, title.strip(), type_key, json.dumps(opt_list, ensure_ascii=False),
                     1 if required else 0, 1 if scored else 0, dimension.strip(), 1 if allow_unknown else 0),
                )
            conn.commit()
            st.session_state.edit_q = None
            st.success("题目已保存。")
            st.rerun()


def _edit_question(conn, role, qid):
    qrow = conn.execute("SELECT * FROM questions WHERE id=?", (qid,)).fetchone()
    if not qrow:
        st.session_state.edit_q = None
        return
    q = {
        "section": qrow["section"], "sort": qrow["sort"], "title": qrow["title"],
        "q_type": qrow["q_type"], "options": json.loads(qrow["options"] or "[]"),
        "required": bool(qrow["required"]), "scored": bool(qrow["scored"]), "dimension": qrow["dimension"] or "",
        "allow_unknown": bool(qrow["allow_unknown"]) if "allow_unknown" in qrow.keys() else False,
    }
    _question_form(conn, role, q)


# ---------------- 账号管理 ----------------
ACCOUNT_ROLES = ["teacher", "education_manager", "student", "school"]
ROLE_ALIAS = {
    "teacher": ["teacher", "教师", "中小学教师"],
    "education_manager": ["education_manager", "manager", "管理者", "教学管理者"],
    "student": ["student", "学生", "中小学学生"],
    "school": ["school", "school_admin", "学校", "负责人"],
}


def accounts(conn):
    st.subheader("账号管理")
    st.caption("默认固定账号已自动创建（密码 123456）：manager / teacher / education_manager / student / school。"
               "新增账号后把账号与密码发给填答者即可；同一账号可多次填写。")

    st.markdown("<div class='card'>", unsafe_allow_html=True)
    st.markdown("**新增单个账号**")
    with st.form("add_account"):
        c1, c2 = st.columns(2)
        username = c1.text_input("账号 *", placeholder="例如 teacher02")
        password = c2.text_input("密码", placeholder="留空则为 123456")
        role_label = st.selectbox("身份 *", [f"{common.role_display(r)} · {data.ROLES[r].get('code', '')}" for r in ACCOUNT_ROLES])
        c3, c4 = st.columns(2)
        display_name = c3.text_input("显示名称", placeholder="例如 张老师")
        school = c4.text_input("学校", placeholder="例如 XX市第X中学")
        region = st.text_input("地区", placeholder="例如 陕西省西安市")
        if st.form_submit_button("创建账号"):
            if not username.strip():
                st.error("账号不能为空。")
            elif conn.execute("SELECT 1 FROM users WHERE username=?", (username.strip(),)).fetchone():
                st.error("该账号已存在。")
            else:
                role_key = ACCOUNT_ROLES[[f"{common.role_display(r)} · {data.ROLES[r].get('code', '')}" for r in ACCOUNT_ROLES].index(role_label)]
                conn.execute(
                    "INSERT INTO users (username, password, role, display_name, school, region, status) VALUES (?,?,?,?,?,?, '启用')",
                    (username.strip(), password.strip() or "123456", role_key, display_name.strip(), school.strip(), region.strip()),
                )
                conn.commit()
                st.success("账号已创建。")
                st.rerun()
    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown("<div class='card'>", unsafe_allow_html=True)
    st.markdown("**批量导入账号（CSV）**")
    st.caption("列顺序：账号,密码,身份,姓名,学校,地区（后三列可空；身份可写 teacher / education_manager / student / school_admin，也可写中文“教师/管理者/学生/学校”）。")
    csv_up = st.file_uploader("选择 CSV", type=["csv"])
    if st.button("导入"):
        if csv_up is None:
            st.error("请选择 CSV 文件。")
        else:
            _import_accounts(conn, csv_up)
    st.markdown("</div>", unsafe_allow_html=True)

    users = conn.execute("SELECT * FROM users ORDER BY username").fetchall()
    rows = []
    for u in users:
        rows.append({
            "账号": u["username"], "身份": common.role_display(u["role"]), "显示名称": u["display_name"] or "",
            "学校": u["school"] or "", "状态": u["status"], "最近登录": u["last_login"] or "—", "id": u["username"],
        })
    st.dataframe(pd.DataFrame(rows).drop(columns=["id"]), use_container_width=True, hide_index=True)

    st.markdown("**账号操作**")
    for u in users:
        c1, c2, c3 = st.columns([3, 1, 1])
        c1.write(f"{u['username']}（{common.role_display(u['role'])}）")
        if c2.button("重置密码", key=f"pwd_{u['username']}"):
            conn.execute("UPDATE users SET password='123456' WHERE username=?", (u["username"],))
            conn.commit()
            st.success(f"{u['username']} 密码已重置为 123456。")
        if c3.button("停用" if u["status"] == "启用" else "启用", key=f"act_{u['username']}"):
            new_status = "停用" if u["status"] == "启用" else "启用"
            conn.execute("UPDATE users SET status=? WHERE username=?", (new_status, u["username"]))
            conn.commit()
            st.rerun()


def _import_accounts(conn, csv_up):
    text = csv_up.getvalue().decode("utf-8-sig")
    reader = csv.reader(io.StringIO(text))
    imported = 0
    for row in reader:
        if not row or all(not x.strip() for x in row):
            continue
        row = (row + ["", "", "", "", "", ""])[:6]
        username, password, identity, name, school, region = [x.strip() for x in row]
        if not username:
            continue
        role_key = "school"
        for r, aliases in ROLE_ALIAS.items():
            if identity in aliases:
                role_key = r
                break
        if not conn.execute("SELECT 1 FROM users WHERE username=?", (username,)).fetchone():
            conn.execute(
                "INSERT INTO users (username, password, role, display_name, school, region, status) VALUES (?,?,?,?,?,?, '启用')",
                (username, password or "123456", role_key, name, school, region),
            )
            imported += 1
    conn.commit()
    st.success(f"已导入 {imported} 个账号。")
    st.rerun()


# ---------------- 门户与链接配置 ----------------
LINK_KEYS = [
    ("teacher_wjx", "教师问卷（问卷星）"),
    ("manager_wjx", "教学管理者问卷（问卷星）"),
    ("student_wjx", "学生问卷（问卷星）"),
    ("evidence_wx", "佐证材料收集（微信小程序／腾讯文档）"),
    ("wjx_admin", "问卷星后台（管理员）"),
]


def portal(conn):
    st.subheader("门户与链接配置")

    st.markdown("<div class='card'>", unsafe_allow_html=True)
    st.markdown("**本系统在线入口（分发账号，登录后按身份进入）**")
    st.caption("新流程是“先登录、再按账号身份进入”：把账号和密码发给填答者，登录后系统只展示其身份对应的问卷或材料页。")
    base = st.text_input("本系统部署域名", value="https://<your-streamlit-cloud-url>", help="部署到 Streamlit Cloud 后替换为实际域名")
    entry = {
        "teacher": f"{base}/q/teacher",
        "education_manager": f"{base}/q/education_manager",
        "student": f"{base}/q/student",
        "school": f"{base}/evidence",
    }
    for role, url in entry.items():
        st.write(f"{common.role_display(role)}：`{url}`")
    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown("<div class='card'>", unsafe_allow_html=True)
    st.markdown("**外部通道（问卷星 / 微信小程序 / 文档收集）**")
    st.caption("填入后，入口页对应身份卡片会出现“问卷星填写”或“小程序／文档提交”按钮。留空则显示“外部通道未配置”。问卷星答卷导出后，可在“导入答卷/材料”里归集。")
    with st.form("links_form"):
        values = {}
        for key, label in LINK_KEYS:
            row = conn.execute("SELECT * FROM ext_links WHERE key=?", (key,)).fetchone()
            values[key] = {
                "url": st.text_input(f"{label} 链接", value=row["url"] if row else "", key=f"url_{key}"),
                "title": st.text_input("显示名称", value=row["title"] if row else label, key=f"title_{key}"),
                "note": st.text_input("备注", value=row["note"] if row else "", key=f"note_{key}"),
            }
        if st.form_submit_button("保存配置", type="primary"):
            for key, val in values.items():
                conn.execute(
                    """INSERT INTO ext_links (key, url, title, note) VALUES (?,?,?,?)
                       ON CONFLICT(key) DO UPDATE SET url=?, title=?, note=?""",
                    (key, val["url"].strip(), val["title"].strip(), val["note"].strip(),
                     val["url"].strip(), val["title"].strip(), val["note"].strip()),
                )
            conn.commit()
            st.success("配置已保存。")
    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown("<div class='card'>", unsafe_allow_html=True)
    st.markdown("**大模型状态**")
    ai_enabled = conn.execute("SELECT value FROM app_config WHERE key='AI_ENABLED'").fetchone()
    model = conn.execute("SELECT value FROM app_config WHERE key='AI_MODEL'").fetchone()
    enabled = ai_enabled and ai_enabled["value"] == "1"
    st.write(f"当前：{'已启用' if enabled else '未启用'}" + (f"，模型 {model['value']}" if model else ""))
    st.caption("相关环境变量：AI_API_KEY、AI_BASE_URL、AI_MODEL、AI_TIMEOUT、AI_ENABLED。未配置 AI_API_KEY 时分析模块自动隐藏，不影响问卷收集与导出。")
    if st.button("测试连接"):
        if enabled:
            st.info("已启用大模型配置（实际调用以环境变量为准）。")
        else:
            st.warning("大模型未启用，请在环境变量中配置 AI_API_KEY 与 AI_MODEL 后再开启。")
    st.markdown("</div>", unsafe_allow_html=True)
