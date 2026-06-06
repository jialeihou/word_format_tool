from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .document_formatter import clone_default_settings


class SettingsStore:
    def __init__(self, path: Path):
        self.path = path

    def read(self) -> dict[str, Any]:
        if not self.path.exists():
            settings = clone_default_settings()
            self.write(settings)
            return settings
        with self.path.open("r", encoding="utf-8") as file:
            return json.load(file)

    def write(self, settings: dict[str, Any]) -> dict[str, Any]:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("w", encoding="utf-8") as file:
            json.dump(settings, file, ensure_ascii=False, indent=2)
        return settings
