# -*- coding: utf-8 -*-
"""校级汇总页的"智能诊断"面板：选一所学校，点按钮，扣子写诊断，结果入库并显示。

单文件、零新增依赖（只用标准库 urllib）。
调用方式：扣子 v3 对话接口 + 流式（stream=True），直接从同一条 SSE 流里取回答，
不再依赖 /chat/retrieve 与 /chat/message/list（这两个接口在部分令牌下会返回
4100 authentication is invalid）。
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


def _stream(token, bot_id, text, wait_seconds=180):
    """流式调用：从 SSE 里累积 answer 内容。"""
    body = json.dumps({
        "bot_id": bot_id,
        "user_id": "eval-system",
        "stream": True,
        "auto_save_history": True,
        "additional_messages": [{"role": "user", "content": text, "content_type": "text"}],
    }).encode("utf-8")
    req = urllib.request.Request(API, data=body, method="POST", headers={
        "Authorization": "Bearer %s" % token,
        "Content-Type": "application/json",
        "Accept": "text/event-stream",
    })
    chunks = []
    final = ""
    event = ""
    with urllib.request.urlopen(req, timeout=wait_seconds) as resp:
        for raw in resp:
            line = raw.decode("utf-8", "ignore").strip("\r\n")
            if line.startswith("event:"):
                event = line[6:].strip()
                continue
            if not line.startswith("data:"):
                continue
            payload = line[5:].strip()
            if not payload or payload == "[DONE]":
                continue
            try:
                obj = json.loads(payload)
            except Exception:
                continue
            if event == "conversation.message.delta":
                if obj.get("type") == "answer" and obj.get("role") == "assistant":
                    chunks.append(obj.get("content") or "")
            elif event == "conversation.message.completed":
                if obj.get("type") == "answer" and obj.get("role") == "assistant":
                    c = (obj.get("content") or "").strip()
                    if c:
                        final = c
            elif event in ("conversation.chat.failed", "error"):
                msg = ((obj.get("last_error") or {}).get("msg")
                       or obj.get("msg")
                       or json.dumps(obj, ensure_ascii=False)[:200])
                raise RuntimeError("扣子返回错误：%s" % msg)
            elif event == "done":
                break
    if final:
        return final
    txt = "".join(chunks).strip()
    if txt:
        return txt
    raise RuntimeError("扣子没有返回任何回答内容")


def _plain(token, bot_id, text, wait_seconds=180):
    """非流式 + 轮询兜底（流式被中间层截断时使用）。"""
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
    query = urllib.parse.urlencode({"conversation_id": conv_id, "chat_id": chat_id})
    deadline = time.time() + wait_seconds
    while status == "in_progress" and time.time() < deadline:
        time.sleep(2)
        try:
            req = urllib.request.Request("%s/retrieve?%s" % (API, query),
                                         headers={"Authorization": "Bearer %s" % token})
            with urllib.request.urlopen(req, timeout=60) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            status = (data.get("data") or {}).get("status") or status
        except Exception:
            continue
    if status != "completed":
        raise RuntimeError("扣子任务未完成，状态 %s" % status)
    req = urllib.request.Request("%s/message/list?%s" % (API, query),
                                 headers={"Authorization": "Bearer %s" % token})
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    answer = _answers(data)
    if answer:
        return answer
    raise RuntimeError("扣子已完成但没有返回 answer 内容：%s"
                       % json.dumps(data, ensure_ascii=False)[:300])


def _call(token, bot_id, text, wait_seconds=180):
    try:
        return _stream(token, bot_id, text, wait_seconds)
    except Exception as e1:
        try:
            return _plain(token, bot_id, text, wait_seconds)
        except Exception as e2:
            raise RuntimeError("%s；兜底重试也失败：%s" % (e1, e2))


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
