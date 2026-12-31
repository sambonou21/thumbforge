"""Persistent settings + history for ThumbForge."""
from __future__ import annotations

import json
import os
from typing import Any

APP_NAME = "ThumbForge"
HISTORY_LIMIT = 100


def config_dir() -> str:
    base = os.environ.get("APPDATA") or os.path.expanduser("~")
    path = os.path.join(base, APP_NAME)
    os.makedirs(path, exist_ok=True)
    return path


def config_path() -> str:
    return os.path.join(config_dir(), "config.json")


def faces_dir() -> str:
    path = os.path.join(config_dir(), "faces")
    os.makedirs(path, exist_ok=True)
    return path


def default_output_dir() -> str:
    downloads = os.path.join(os.path.expanduser("~"), "Downloads")
    if not os.path.isdir(downloads):
        downloads = os.path.expanduser("~")
    return os.path.join(downloads, "ThumbForge")


def defaults() -> dict[str, Any]:
    return {
        "output_dir": default_output_dir(),
        "jpg_quality": 92,
        "last_project": "",
        "history": [],
    }


def load() -> dict[str, Any]:
    data = defaults()
    path = config_path()
    if os.path.isfile(path):
        try:
            with open(path, "r", encoding="utf-8") as fh:
                stored = json.load(fh)
            if isinstance(stored, dict):
                data.update(stored)
        except (OSError, ValueError):
            pass
    if not isinstance(data.get("history"), list):
        data["history"] = []
    try:
        data["jpg_quality"] = max(60, min(100, int(data.get("jpg_quality", 92))))
    except (TypeError, ValueError):
        data["jpg_quality"] = 92
    return data


def save(data: dict[str, Any]) -> None:
    if isinstance(data.get("history"), list) and len(data["history"]) > HISTORY_LIMIT:
        data["history"] = data["history"][:HISTORY_LIMIT]
    tmp = config_path() + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
    os.replace(tmp, config_path())
