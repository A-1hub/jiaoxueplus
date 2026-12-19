# -*- coding: utf-8 -*-
"""评估模型口径：三层（A1—A3）· 十三项指标（B1—B13）· 五级成熟度。

指标与题库的对应关系以题干关键词建立，题库调整后无需改代码即可重新匹配。
"""
import scoring

# ---- 三层（A 层）----
LAYERS = [
    {"code": "A1", "name": "支撑条件", "stage": "输入层", "color": "#1F5FA8", "light": "#DCE9F7"},
    {"code": "A2", "name": "教学实践", "stage": "过程层", "color": "#E0812B", "light": "#FBE7D2"},
    {"code": "A3", "name": "发展成效", "stage": "输出层", "color": "#2E9E5B", "light": "#DAF0E3"},
]

# ---- 十三项指标（B 层）----
INDICATORS = [
    {"code": "B1", "name": "发展规划", "layer": "A1",
     "kw": ["转型规划，符合本校", "分解为具体的阶段任务", "常态化的转型进展监测",
            "转型规划符合我的日常教学需求", "根据一线教师的建议及时调整"]},
    {"code": "B2", "name": "统筹保障", "layer": "A1",
     "kw": ["领导小组或工作专班", "专职技术人员的配备", "经费供应充足", "数字化教学激励制度",
            "职责和任务", "数字化培训能够提升", "绩效考核或评优评先"]},
    {"code": "B3", "name": "数字化基础设施", "layer": "A1",
     "kw": ["校园内的网络稳定且高速", "智慧教室开展日常教学", "设备性能良好、操作流畅",
            "维修人员能快速响应", "学校的网络很稳定", "创客教室", "平板或电脑等设备，运行流畅",
            "参加体育、美术、劳动"]},
    {"code": "B4", "name": "数字化教学资源", "layer": "A1",
     "kw": ["校本数字资源建设", "优质数字资源的常态化机制", "资源准入审核标准",
            "便捷获取技术丰富型的教学资源", "修改现有的数字教学资源", "资源共享与更新",
            "资源内容更新速度", "轻松找到满足我学习需求的数字学习资源", "学习资源用起来很好"]},
    {"code": "B5", "name": "教学数据治理", "layer": "A1",
     "kw": ["统一标准规范采集", "支撑教师教学决策", "打通内部各教学系统",
            "区域或国家平台实现了互通", "数据安全与隐私制度", "数据分析报告，能帮助我精准掌握学情",
            "统一的账号（或身份认证）", "保护了隐私安全"]},
    {"code": "B6", "name": "教学内容创新", "layer": "A2",
     "kw": ["重新组织教学内容", "辅助编写教案", "设计跨学科教学活动", "数字化知识图谱",
            "解决生活中的实际问题", "多学科知识才能解决的任务", "思维导图软件"]},
    {"code": "B7", "name": "教学组织转型", "layer": "A2",
     "kw": ["安排适宜的数字教学组织形式", "同步课堂学习", "班内分层教学",
            "分层教学和推送差异化", "三个课堂", "小组合作或探究学习"]},
    {"code": "B8", "name": "教学模式转型", "layer": "A2",
     "kw": ["熟练使用混合式", "灵活组合或切换不同的数字化教学模式", "常态化应用数字化教学模式",
            "混合式、项目式、人机协同", "灵活组合和适配新型教学模式", "已成为我校绝大多数教师"]},
    {"code": "B9", "name": "教学流程转型", "layer": "A2",
     "kw": ["辅助我进行学情分析", "实时反馈的数据调整教学行为", "课后线上个性化作业推送",
            "及时和学生进行课堂互动", "调整讲课快慢", "我能很好地跟上",
            "根据我的学习情况安排", "跟老师互动"]},
    {"code": "B10", "name": "教学评价转型", "layer": "A2",
     "kw": ["智能阅卷、学情诊断", "伴随式的过程性评价", "针对性的反馈与指导",
            "数字化教学评价标准", "帮我查漏补缺"]},
    {"code": "B11", "name": "学生发展成效", "layer": "A3",
     "kw": ["五育教学活动", "提出质疑或不同看法", "用新颖的方法解决问题", "自学能力提高了",
            "沉迷网络", "过度依赖平台", "也会带来一些风险"]},
    {"code": "B12", "name": "教师发展成效", "layer": "A3",
     "kw": ["备课、授课与教学评价的能力提升", "以教为中心", "负担减轻", "数字化教学成果",
            "教师的角色发生了转变", "产出成果已切实应用于日常教学改进"]},
    {"code": "B13", "name": "学校发展成效", "layer": "A3",
     "kw": ["数字化教学文化氛围", "融入了我的日常教学", "示范引领作用",
            "办学理念中已深度融入了数字化愿景", "在区域内得到辐射推广"]},
]

# ---- 五级成熟度（左闭右开）----
LEVELS = [
    {"code": "L1", "name": "初始级", "min": 1.0, "max": 1.8, "color": "#9DB9D6"},
    {"code": "L2", "name": "发展级", "min": 1.8, "max": 2.6, "color": "#6E9FD0"},
    {"code": "L3", "name": "成熟级", "min": 2.6, "max": 3.4, "color": "#3F7CBF"},
    {"code": "L4", "name": "优化级", "min": 3.4, "max": 4.2, "color": "#17518F"},
    {"code": "L5", "name": "引领级", "min": 4.2, "max": 5.01, "color": "#0C3564"},
]

IND_BY_CODE = {i["code"]: i for i in INDICATORS}
LAYER_BY_CODE = {l["code"]: l for l in LAYERS}


def level_of(score):
    """返回 (code, name, color)。"""
    if score is None:
        return "—", "—", "#B9C2CC"
    for lv in LEVELS[::-1]:
        if score >= lv["min"]:
            return lv["code"], lv["name"], lv["color"]
    return LEVELS[0]["code"], LEVELS[0]["name"], LEVELS[0]["color"]


def find_level(code):
    for lv in LEVELS:
        if lv["code"] == code:
            return lv
    return None


# ---- 题库 → 指标 映射 ----
def map_questions(rows):
    """rows: [{id,title,q_type}]；返回 {q_id: Bcode} 与未匹配数量。"""
    mapping, unmapped = {}, []
    for r in rows:
        title = (r["title"] or "").replace("“", "").replace("”", "").replace(" ", "")
        hit = None
        for ind in INDICATORS:
            if any(k.replace("“", "").replace("”", "").replace(" ", "") in title for k in ind["kw"]):
                hit = ind["code"]
                break
        if hit:
            mapping[int(r["id"])] = hit
        else:
            unmapped.append((r["id"], r["title"]))
    return mapping, unmapped


# ---- 从逐题明细算指标分 ----
def _num(val):
    if val is None:
        return None
    s = str(val).strip()
    try:
        v = float(s)
    except ValueError:
        return None
    if 1 <= v <= 5:
        return v
    return None


def indicator_scores(conn, school):
    """返回 {Bcode: {"score": x, "n": k}}，以及参与计算的题量。"""
    mapping, unmapped = map_questions(
        conn.execute("SELECT id, title, q_type FROM questions WHERE status='active'").fetchall()
    )
    rows = conn.execute(
        """SELECT ri.q_id AS q_id, ri.answer AS answer
           FROM response_items ri JOIN responses r ON r.id = ri.response_id
           WHERE r.school = ?""",
        (school,),
    ).fetchall()
    bucket = {}
    for r in rows:
        b = mapping.get(int(r["q_id"]))
        v = _num(r["answer"])
        if not b or v is None:
            continue
        bucket.setdefault(b, []).append(v)
    result = {}
    for ind in INDICATORS:
        vals = bucket.get(ind["code"], [])
        result[ind["code"]] = {
            "score": round(sum(vals) / len(vals), 2) if vals else None,
            "n": len(vals),
        }
    return result, unmapped


def layer_scores(ind_scores):
    """A 层分 = 该层下可用 B 指标等权平均。"""
    out = {}
    for layer in LAYERS:
        vals = [ind_scores[i["code"]]["score"] for i in INDICATORS
                if i["layer"] == layer["code"] and ind_scores[i["code"]]["score"] is not None]
        out[layer["code"]] = round(sum(vals) / len(vals), 2) if vals else None
    return out


def overall_score(layer_sc):
    """综合得分 D = 三层权重 × 层得分（AHP 权重未下发前三层等权，可在此替换）。"""
    weights = {"A1": 1 / 3, "A2": 1 / 3, "A3": 1 / 3}
    avail = {k: v for k, v in layer_sc.items() if v is not None}
    if not avail:
        return None
    tw = sum(weights[k] for k in avail)
    return round(sum(avail[k] * weights[k] for k in avail) / tw, 2)


def role_scores(conn, school):
    """教师 / 教学管理者 / 学生 三类主体的平均分（与 scoring 权重口径一致）。"""
    group = {}
    for role in ("teacher", "education_manager", "student"):
        vals = [r["score"] for r in conn.execute(
            "SELECT score FROM responses WHERE school=? AND role=? AND score IS NOT NULL", (school, role))]
        group[role] = scoring.score_from_values(vals)
    return group
#（注：内容由AI生成）
