"""Cài đặt chung của máy này (settings.json). Cài đặt riêng từng bé nằm trong state.json của bé."""
from __future__ import annotations

import json
import os
from pathlib import Path

from .i18n import DEFAULT, LANGUAGES
from .store import clamp_scale, read_json


class Settings:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.scale = 1.0
        self.language = DEFAULT
        self.installed: dict = {}  # Chỉ dùng cho bản đóng gói, xem paths.install_pets.
        try:
            data = read_json(self.path)
        except (OSError, ValueError):
            return  # Chưa có file hoặc file hỏng: dùng mặc định.
        try:
            self.scale = clamp_scale(data.get("scale", 1.0))
        except (ValueError, TypeError):
            pass
        if data.get("language") in LANGUAGES:
            self.language = data["language"]
        if isinstance(data.get("installed"), dict):
            self.installed = data["installed"]

    def save(self) -> None:
        data = {"scale": self.scale, "language": self.language}
        if self.installed:
            data["installed"] = self.installed
        temp = self.path.with_suffix(".json.tmp")
        try:
            temp.write_text(json.dumps(data, indent=2), encoding="utf-8")
            os.replace(temp, self.path)
        except OSError:
            pass
