# -*- coding: utf-8 -*-
"""校级汇总页的"智能诊断"面板：选一所学校，点按钮，扣子写诊断，结果入库并显示。

单文件、零新增依赖（只用标准库 urllib），放进仓库根目录，在 views_admin.py 里加一行调用即可。
未配置令牌时按钮照常显示，点了只给提示，不影响系统其它功能。
"""
import json
import os
import time
import urllib.parse
import urllib.request

import streamlit as st

import scoring

API = "https://api.coze.cn/v3/chat"
ROLE_CN = {"teacher": "教师", "education_manager": "管理者", "student": "学生"}


def _cfg(key, default=""):
    v = os.getenv(key, "")
    if v:
        return v
    try:
        if key in st.secrets:
            return str(st.secrets[key])
    except Exception:
        pass
    return default


def _ensure(conn):
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS diagnoses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            school TEXT, payload TEXT, content TEXT,
            prompt_version TEXT, model TEXT, created_at TEXT
        );
        """
    )
    conn.commit()


def _scores(conn, school):
    buf = {}
    for role, score in conn.execute(
        "SELECT role, score FROM responses WHERE school=?", (school,)
    ):
        if role in ROLE_CN and score is not None:
            buf.setdefault(role, []).append(score)
    if not buf:
        return None
    group = {r: round(sum(v) / len(v), 2) for r, v in buf.items()}
    counts = {r: len(v) for r, v in buf.items()}
    w = scoring.school_weighted({r: group.get(r) for r in ROLE_CN})
    code, name, _ = scoring.level_from_score(w)
    return group, counts, w, "%s %s" % (code, name)


def _prompt(school, group, counts, w, level):
    lines = ["学校：%s" % school]
    for r in ("teacher", "education_manager", "student"):
        v = group.get(r)
        lines.append("%s均分：%s（样本 %d 份）" % (
            ROLE_CN[r], "未回收" if v is None else "%.2f" % v, counts.get(r, 0)))
    lines.append("加权总分：%.2f　等级：%s" % (w, level))
    lines.append("")
    lines.append("请按约定输出四段式诊断：结论、短板定位（比较三类主体中最低的一类，给出与最高一类的差值）、"
                 "改进动作（每条写清做什么—谁负责—什么算完成）、数据可信度（样本少于 3 份的类别要明说仅供参考）。")
    return "\n".join(lines)


def _answers(data):
    out = []
    for m in (data.get("data") or {}).get("messages") or []:
        if m.get("type") == "answer" and m.get("content"):
            out.append(m["content"].strip())
    return "\n\n".join(out).strip()


def _get(url, token):
    req = urllib.request.Request(url, headers={"Authorization": "Bearer %s" % token})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _call(token, bot_id, text, wait_seconds=180):
    """调用扣子 v3 对话接口。

    v3 接口在 stream=False 时通常立即返回 status=in_progress（模型还在生成），
    必须用 conversation_id + chat_id 轮询 /chat/retrieve 直到 completed，
    再取 /chat/message/list 里的 answer 消息，否则永远拿不到回答。
    """
    body = json.dumps({
        "bot_id": bot_id,
        "user_id": "eval-system",
        "stream": False,
        "auto_save_history": True,
        "additional_messages": [{"role": "user", "content": text, "content_type": "text"}],
    }).encode("utf-8")
    req = urllib.request.Request(API, data=body, method="POST", headers={
        "Authorization": "Bearer %s" % token,
        "Content-Type": "application/json",
    })
    with urllib.request.urlopen(req, timeout=120) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    if data.get("code") not in (0, None):
        raise RuntimeError("接口返回 code=%s msg=%s" % (data.get("code"), data.get("msg")))

    answer = _answers(data)
    if answer:
        return answer

    node = data.get("data") or {}
    chat_id, conv_id = node.get("id"), node.get("conversation_id")
    status = node.get("status")
    if not chat_id or not conv_id:
        raise RuntimeError("扣子没有返回会话信息：%s" % json.dumps(data, ensure_ascii=False)[:300])

    deadline = time.time() + wait_seconds
    query = urllib.parse.urlencode({"conversation_id": conv_id, "chat_id": chat_id})
    while status == "in_progress" and time.time() < deadline:
        time.sleep(2)
        try:
            data = _get("%s/retrieve?%s" % (API, query), token)
        except Exception:
            continue
        status = (data.get("data") or {}).get("status") or status

    if status == "in_progress":
        raise RuntimeError("扣子生成超过 %d 秒仍未完成，请稍后重试（会话 %s）" % (wait_seconds, conv_id))
    if status != "completed":
        node = data.get("data") or {}
        err = node.get("last_error") or {}
        raise RuntimeError("扣子任务结束状态 %s：%s" % (status, err.get("msg") or "无详细信息"))

    data = _get("%s/message/list?%s" % (API, query), token)
    answer = _answers(data)
    if answer:
        return answer
    raise RuntimeError("扣子已完成但没有返回 answer 内容，原始返回：%s"
                       % json.dumps(data, ensure_ascii=False)[:300])


def render(conn, summary):
    _ensure(conn)
    st.divider()
    st.markdown("**智能诊断（扣子）**")
    st.caption("选中一所学校 → 生成 → 结果写入 diagnoses 表，可在下方展开查看历史。")

    names = [str(x) for x in summary["学校"].tolist()] if len(summary) else []
    if not names:
        st.info("暂无可诊断的学校，先收集答卷。")
        return

    c1, c2 = st.columns([3, 1])
    school = c1.selectbox("选择学校", names, key="coze_school")
    go = c2.button("生成诊断", type="primary", key="coze_go")

    if go:
        token, bot_id = _cfg("COZE_TOKEN"), _cfg("COZE_BOT_ID")
        got = _scores(conn, school)
        if got is None:
            st.warning("该校没有有效答卷。")
        elif not token or not bot_id:
            st.error("未配置 COZE_TOKEN / COZE_BOT_ID")
            st.caption("去 Streamlit 的 Secrets 里填这两项，保存后重启即可。")
        else:
            group, counts, w, level = got
            prompt = _prompt(school, group, counts, w, level)
            try:
                with st.spinner("扣子正在写诊断…"):
                    content = _call(token, bot_id, prompt)
                conn.execute(
                    "INSERT INTO diagnoses (school,payload,content,prompt_version,model,created_at)"
                    " VALUES (?,?,?,?,?,datetime('now','localtime'))",
                    (school, prompt, content, _cfg("COZE_PROMPT_VERSION", "v1"), bot_id))
                conn.commit()
                st.session_state["coze_last"] = content
            except Exception as e:
                st.error(str(e))
                st.caption("没拿到模型输出时不会入库，系统其它功能不受影响。")

    if st.session_state.get("coze_last"):
        st.text_area("本次诊断", st.session_state["coze_last"], height=320)

    with st.expander("历史诊断"):
        rows = conn.execute(
            "SELECT id, school, prompt_version, created_at, content FROM diagnoses ORDER BY id DESC LIMIT 20"
        ).fetchall()
        if not rows:
            st.caption("还没有记录。")
        for r in rows:
            st.markdown("`#%s` %s ｜ 版本 %s ｜ %s" % (r["id"], r["school"], r["prompt_version"], r["created_at"]))
            st.text(r["content"])
            st.markdown("---")
