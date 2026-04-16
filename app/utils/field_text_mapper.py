from __future__ import annotations

FIELD_LABELS = {
    "task_type": "任务类型",
    "target": "目标对象",
    "attributes": "任务属性",
    "location": "执行位置",
    "priority": "优先级",
    "constraints": "约束条件",
    "return_condition": "返航条件",
}

TASK_TYPE_TEXT = {
    "搜救": "搜救任务，优先关注人员安全与定位效率。",
    "巡检": "巡检任务，重点识别设备或线路异常。",
    "巡逻": "巡逻任务，持续发现并上报异常事件。",
    "观察": "观察任务，强调态势监测与信息采集。",
    "避障": "避障任务，优先确保飞行安全。",
    "返航": "返航任务，按安全策略结束当前任务。",
    "未识别": "任务类型未完全识别，可手动确认。",
}

PRIORITY_TEXT = {
    "高": "高优先级，建议立即执行。",
    "中": "中优先级，建议尽快执行。",
    "低": "低优先级，可按计划排队执行。",
}

TARGET_TEXT = {
    "失联人员": "涉及人员搜寻，建议生命救援优先。",
    "设备": "设备目标，建议重点检查状态与故障信号。",
    "车辆": "车辆目标，建议优先确认位置与运行状态。",
    "火源": "火源目标，建议保持安全距离并持续监测。",
    "建筑": "建筑目标，建议重点关注结构与安全风险。",
}


def build_value_texts(parsed: dict) -> dict:
    task_type = (parsed.get("task_type") or "").strip() or "未识别"
    target = (parsed.get("target") or parsed.get("target_object") or "").strip()
    attributes = (parsed.get("attributes") or "").strip()
    location = (parsed.get("location") or parsed.get("location_desc") or "").strip()
    priority = (parsed.get("priority") or parsed.get("priority_condition") or "").strip() or "中"
    constraints = (parsed.get("constraints") or parsed.get("risk_area") or "").strip()
    return_condition = (parsed.get("return_condition") or "").strip()

    value_text = {
        "task_type": TASK_TYPE_TEXT.get(task_type, f"{task_type}任务。"),
        "target": _target_text(target),
        "attributes": _attributes_text(attributes),
        "location": f"任务执行位置：{location}。" if location else "位置未明确，建议补充区域描述。",
        "priority": PRIORITY_TEXT.get(priority, f"优先级：{priority}。"),
        "constraints": _constraints_text(constraints),
        "return_condition": (
            f"返航触发条件：{return_condition}。"
            if return_condition
            else "返航条件未明确，建议补充电量或通信阈值。"
        ),
    }
    return value_text


def field_label(field_key: str) -> str:
    return FIELD_LABELS.get(field_key, field_key)


def _target_text(target: str) -> str:
    if not target:
        return "目标未明确，建议补充具体对象。"
    for k, desc in TARGET_TEXT.items():
        if k in target:
            return desc
    return f"目标对象：{target}。"


def _attributes_text(attributes: str) -> str:
    if not attributes:
        return "未识别到补充属性。"
    parts = [x.strip() for x in attributes.split("；") if x.strip()]
    if not parts:
        return "未识别到补充属性。"
    return "；".join([f"属性[{item}]" for item in parts]) + "。"


def _constraints_text(constraints: str) -> str:
    if not constraints:
        return "未识别到显式约束，建议按标准安全规范执行。"
    parts = [x.strip() for x in constraints.split("；") if x.strip()]
    hints = []
    for item in parts:
        if "避开" in item or "远离" in item or "不得" in item or "禁止" in item:
            hints.append(f"{item}（安全规避约束）")
        else:
            hints.append(item)
    return "；".join(hints) + "。"

