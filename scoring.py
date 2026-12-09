LEVELS = [
    {"code": "L5", "name": "引领期", "color": "#0f766e", "min": 4.5},
    {"code": "L4", "name": "融合期", "color": "#1E90FF", "min": 4.0},
    {"code": "L3", "name": "规范期", "color": "#8A2BE2", "min": 3.0},
    {"code": "L2", "name": "探索期", "color": "#e8820c", "min": 2.0},
    {"code": "L1", "name": "起步期", "color": "#d93025", "min": 1.0},
]

WEIGHTS = {"teacher": 0.35, "education_manager": 0.35, "student": 0.30}


def score_from_values(values):
    vals = [v for v in values if v is not None]
    if not vals:
        return None
    return round(sum(vals) / len(vals), 2)


def level_from_score(score):
    if score is None:
        return "—", "—", "#999999"
    for lv in LEVELS:
        if score >= lv["min"]:
            return lv["code"], lv["name"], lv["color"]
    return "L1", "起步期", "#d93025"


def school_weighted(group):
    """group: {role: average score or None}; 缺样本时其余权重重新归一。"""
    available = {r: v for r, v in group.items() if v is not None}
    if not available:
        return None
    total_w = sum(WEIGHTS[r] for r in available)
    weighted = sum(available[r] * WEIGHTS[r] for r in available) / total_w
    return round(weighted, 2)
