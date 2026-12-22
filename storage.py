"""本地 JSON 持久化存储（API 密钥与创作项目仅保存在本机 data/ 目录，已加入 .gitignore）。"""

import json
import os
import time
from datetime import datetime
from typing import Any, Dict, List, Optional

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
CONFIG_PATH = os.path.join(DATA_DIR, "config.json")
SESSIONS_PATH = os.path.join(DATA_DIR, "sessions.json")

DEFAULT_CONFIG: Dict[str, Any] = {
    "provider": "gemini",
    "base_url": "https://generativelanguage.googleapis.com/v1beta/openai",
    "api_key": "",
    "model": "gemini-2.5-flash",
    "temperature": 0.8,
}


def _ensure_dir() -> None:
    os.makedirs(DATA_DIR, exist_ok=True)


def _read_json(path: str, fallback: Any) -> Any:
    _ensure_dir()
    if not os.path.exists(path):
        _write_json(path, fallback)
        return fallback
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return fallback


def _write_json(path: str, data: Any) -> None:
    _ensure_dir()
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def get_config() -> Dict[str, Any]:
    cfg = _read_json(CONFIG_PATH, dict(DEFAULT_CONFIG))
    merged = dict(DEFAULT_CONFIG)
    merged.update(cfg or {})
    return merged


def save_config(updates: Dict[str, Any]) -> Dict[str, Any]:
    current = get_config()
    current.update(updates)
    _write_json(CONFIG_PATH, current)
    return current


def get_sessions() -> List[Dict[str, Any]]:
    data = _read_json(SESSIONS_PATH, [])
    return data if isinstance(data, list) else []


def save_sessions(sessions: List[Dict[str, Any]]) -> None:
    _write_json(SESSIONS_PATH, sessions)


def get_session(session_id: str) -> Optional[Dict[str, Any]]:
    for s in get_sessions():
        if s.get("id") == session_id:
            return s
    return None


def create_session(platform: str = "zhihu", title: str = "") -> Dict[str, Any]:
    now = datetime.now().isoformat(timespec="seconds")
    date_label = datetime.now().strftime("%Y-%m-%d")
    session: Dict[str, Any] = {
        "id": f"dir-{int(time.time() * 1000)}",
        "title": title or f"新短故事 · {date_label}",
        "platform": platform,
        "target_words": 13000 if platform == "fanqie" else 12000,
        "pov": "第一人称「我」",
        "genre_hints": "",
        "current_step": 1,
        "choices": {},
        "options_cache": {},
        "scenes_draft": [],
        "diagnosis": None,
        "framework_locked": False,
        "created_at": now,
        "updated_at": now,
    }
    sessions = get_sessions()
    sessions.insert(0, session)
    save_sessions(sessions)
    return session


def upsert_session(session: Dict[str, Any]) -> Dict[str, Any]:
    sessions = get_sessions()
    now = datetime.now().isoformat(timespec="seconds")
    session = dict(session)
    session["updated_at"] = now
    for i, item in enumerate(sessions):
        if item.get("id") == session.get("id"):
            sessions[i] = session
            save_sessions(sessions)
            return session
    session.setdefault("created_at", now)
    sessions.insert(0, session)
    save_sessions(sessions)
    return session


def delete_session(session_id: str) -> None:
    sessions = [s for s in get_sessions() if s.get("id") != session_id]
    save_sessions(sessions)
