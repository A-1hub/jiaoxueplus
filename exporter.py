import os
import io
import zipfile
import sqlite3

import pandas as pd

import data
import db


def fetch_response_rows(conn):
    rows = conn.execute("""
        SELECT r.*, u.display_name
        FROM responses r LEFT JOIN users u ON r.username = u.username
        ORDER BY r.id
    """).fetchall()
    result = []
    for r in rows:
        items = conn.execute(
            "SELECT title, q_type, dimension, answer, sort FROM response_items WHERE response_id=? ORDER BY sort, id",
            (r["id"],),
        ).fetchall()
        record = {
            "编号": r["id"],
            "身份": data.ROLES.get(r["role"], {}).get("label", r["role"]),
            "学校": r["school"] or "",
            "地区": r["region"] or "",
            "联系人": r["contact"] or "",
            "渠道": "问卷星导入" if r["channel"] == "wjx" else "本系统在线填写",
            "得分": r["score"] if r["score"] is not None else "",
            "等级": (r["level"] or ""),
            "提交时间": r["submitted_at"] or "",
        }
        for it in items:
            record[it["title"]] = it["answer"]
        result.append(record)
    return result


def answers_dataframe(conn):
    return pd.DataFrame(fetch_response_rows(conn))


def to_csv_bytes(df):
    return df.to_csv(index=False).encode("utf-8-sig")


def to_excel_bytes(df):
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="答卷")
    return buf.getvalue()


def build_all_zip(conn):
    buf = io.BytesIO()
    rows = fetch_response_rows(conn)
    df = pd.DataFrame(rows)

    batches = conn.execute("SELECT * FROM evidence_batches ORDER BY id").fetchall()
    files = conn.execute("SELECT * FROM evidence_files ORDER BY batch_id, slot").fetchall()

    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        if not df.empty:
            zf.writestr("答卷汇总.xlsx", to_excel_bytes(df))
            zf.writestr("答卷汇总.csv", to_csv_bytes(df))
        for b in batches:
            batch_files = [f for f in files if f["batch_id"] == b["id"]]
            folder = f"佐证材料/{b['school'] or '未命名学校'}_批次{b['id']}"
            for f in batch_files:
                stored = os.path.join(db.UPLOAD_DIR, f["stored_name"])
                if os.path.exists(stored):
                    arc = f"{folder}/{f['slot']}_{f['filename']}"
                    zf.write(stored, arc)
    return buf.getvalue()
