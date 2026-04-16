from __future__ import annotations

import json


def format_error(action: str, exc: Exception) -> str:
    if isinstance(exc, PermissionError):
        return _build(action, "失败：权限不足，请检查文件或目录写权限", exc)
    if isinstance(exc, FileNotFoundError):
        return _build(action, "失败：目标文件或路径不存在", exc)
    if isinstance(exc, json.JSONDecodeError):
        return _build(action, "失败：JSON 格式不正确", exc)
    if isinstance(exc, OSError):
        return _build(action, "失败：系统文件操作异常", exc)
    return f"{action}失败：{exc}"


def _build(action: str, reason: str, exc: Exception) -> str:
    return f"{action}{reason}\n系统信息：{exc}"
