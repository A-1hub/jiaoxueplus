import os
import json
import sqlite3
from datetime import datetime

import data

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "eval_system.db")
UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_conn()
    c = conn.cursor()
    c.execute("""CREATE TABLE IF NOT EXISTS users (
        username TEXT PRIMARY KEY,
        password TEXT,
        role TEXT,
        display_name TEXT,
        school TEXT,
        region TEXT,
        status TEXT DEFAULT '启用',
        last_login TEXT
    )""")
    c.execute("""CREATE TABLE IF NOT EXISTS questions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        role TEXT,
        section TEXT,
        sort INTEGER,
        title TEXT,
        q_type TEXT,
        options TEXT,
        required INTEGER DEFAULT 1,
        scored INTEGER DEFAULT 0,
        dimension TEXT,
        status TEXT DEFAULT 'active'
    )""")
    c.execute("""CREATE TABLE IF NOT EXISTS responses (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT,
        role TEXT,
        school TEXT,
        region TEXT,
        contact TEXT,
        channel TEXT DEFAULT 'online',
        score REAL,
        level TEXT,
        ai_note TEXT,
        submitted_at TEXT
    )""")
    c.execute("""CREATE TABLE IF NOT EXISTS response_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        response_id INTEGER,
        q_id INTEGER,
        sort INTEGER,
        title TEXT,
        q_type TEXT,
        dimension TEXT,
        answer TEXT
    )""")
    c.execute("""CREATE TABLE IF NOT EXISTS evidence_batches (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        school TEXT,
        region TEXT,
        contact TEXT,
        note TEXT,
        channel TEXT DEFAULT 'online',
        submitted_at TEXT
    )""")
    c.execute("""CREATE TABLE IF NOT EXISTS evidence_files (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        batch_id INTEGER,
        slot INTEGER,
        title TEXT,
        filename TEXT,
        stored_name TEXT,
        uploaded_at TEXT
    )""")
    c.execute("""CREATE TABLE IF NOT EXISTS ext_links (
        key TEXT PRIMARY KEY,
        url TEXT,
        title TEXT,
        note TEXT
    )""")
    c.execute("""CREATE TABLE IF NOT EXISTS app_config (
        key TEXT PRIMARY KEY,
        value TEXT
    )""")

    seed_users(c)
    seed_questions(c)
    conn.commit()
    conn.close()


def seed_users(c):
    c.execute("SELECT COUNT(*) FROM users")
    if c.fetchone()[0] > 0:
        return
    defaults = [
        ("manager", "123456", "admin", "系统管理员", "", ""),
        ("teacher", "123456", "teacher", "中小学教师", "", ""),
        ("education_manager", "123456", "education_manager", "教学管理者", "", ""),
        ("student", "123456", "student", "中小学学生", "", ""),
        ("school", "123456", "school", "学校教务处／数字化负责人", "", ""),
    ]
    c.executemany(
        "INSERT INTO users (username, password, role, display_name, school, region) VALUES (?,?,?,?,?,?)",
        defaults,
    )


def seed_questions(c):
    c.execute("SELECT COUNT(*) FROM questions")
    if c.fetchone()[0] > 0:
        return
    for role, bundle in data.QUESTIONS.items():
        for q in bundle["questions"]:
            c.execute(
                """INSERT INTO questions (role, section, sort, title, q_type, options, required, scored, dimension, status)
                   VALUES (?,?,?,?,?,?,?,?,?, 'active')""",
                (
                    role,
                    q["section"],
                    q["sort"],
                    q["title"],
                    q["type"],
                    json.dumps(q["options"], ensure_ascii=False),
                    1 if q["required"] else 0,
                    1 if q["scored"] else 0,
                    q["dimension"],
                ),
            )


def reset_questions():
    conn = get_conn()
    c = conn.cursor()
    c.execute("DELETE FROM questions")
    seed_questions(c)
    conn.commit()
    conn.close()


def now_str():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
