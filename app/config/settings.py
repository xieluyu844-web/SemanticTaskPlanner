from __future__ import annotations

import json
from pathlib import Path

APP_NAME = "语义任务规划软件"
APP_VERSION = "1.1.1"

BASE_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = BASE_DIR / "data"
LOG_DIR = BASE_DIR / "logs"
REPORT_DIR = BASE_DIR / "reports"
BATCH_IMPORT_SAMPLE_CSV_PATH = BASE_DIR / "batch_import_sample.csv"

APP_SETTINGS_PATH = BASE_DIR / "app" / "config" / "app_settings.json"
SEMANTIC_RULES_PATH = BASE_DIR / "app" / "config" / "semantic_rules.json"
LOG_FILE = LOG_DIR / "app.log"

DEFAULT_DB_PATH = DATA_DIR / "semantic_task_planner.db"
DEFAULT_APP_SETTINGS = {
    "db_path": str(DEFAULT_DB_PATH),
    "default_export_path": str(REPORT_DIR),
}


def ensure_runtime_dirs() -> None:
    for directory in (DATA_DIR, LOG_DIR, REPORT_DIR):
        directory.mkdir(parents=True, exist_ok=True)
    db_path = get_db_path()
    db_path.parent.mkdir(parents=True, exist_ok=True)


def load_app_settings() -> dict:
    if not APP_SETTINGS_PATH.exists():
        _write_app_settings(DEFAULT_APP_SETTINGS)
        return dict(DEFAULT_APP_SETTINGS)

    try:
        data = json.loads(APP_SETTINGS_PATH.read_text(encoding="utf-8"))
    except Exception:
        _write_app_settings(DEFAULT_APP_SETTINGS)
        return dict(DEFAULT_APP_SETTINGS)

    merged = dict(DEFAULT_APP_SETTINGS)
    merged.update({k: str(v) for k, v in data.items() if k in merged})
    return merged


def save_app_settings(data: dict) -> dict:
    current = load_app_settings()
    current.update({k: str(v) for k, v in data.items() if k in current})
    _write_app_settings(current)
    return current


def get_db_path() -> Path:
    value = load_app_settings().get("db_path", str(DEFAULT_DB_PATH))
    path = Path(value).expanduser()
    return path if path.is_absolute() else (BASE_DIR / path).resolve()


def get_default_export_path() -> Path:
    value = load_app_settings().get("default_export_path", str(REPORT_DIR))
    path = Path(value).expanduser()
    return path if path.is_absolute() else (BASE_DIR / path).resolve()


def _write_app_settings(data: dict) -> None:
    APP_SETTINGS_PATH.parent.mkdir(parents=True, exist_ok=True)
    APP_SETTINGS_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
