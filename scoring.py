LEVELS = [
    {"code": "L5", "name": "引领级", "color": "#0C3564", "min": 4.2},
    {"code": "L4", "name": "优化级", "color": "#17518F", "min": 3.4},
    {"code": "L3", "name": "成熟级", "color": "#3F7CBF", "min": 2.6},
    {"code": "L2", "name": "发展级", "color": "#6E9FD0", "min": 1.8},
    {"code": "L1", "name": "初始级", "color": "#9DB9D6", "min": 1.0},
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
    return "L1", "初始级", "#9DB9D6"


def school_weighted(group):
    """group: {role: average score or None}; 缺样本时其余权重重新归一。"""
    available = {r: v for r, v in group.items() if v is not None}
    if not available:
        return None
    total_w = sum(WEIGHTS[r] for r in available)
    weighted = sum(available[r] * WEIGHTS[r] for r in available) / total_w
    return round(weighted, 2)
