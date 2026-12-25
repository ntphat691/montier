"""Đọc và ghi data của từng bé. Mỗi bé là một thư mục độc lập, không dùng Qt ở đây.

pets/<id>/pet.json    tính cách, lời thoại, chỉ số (sửa tay thoải mái)
pets/<id>/pet.en.json lời thoại tiếng Anh, chỉ gồm phần khác với pet.json
pets/<id>/look.svg    hình vẽ
pets/<id>/state.json  trí nhớ của bé, ứng dụng tự ghi
"""
from __future__ import annotations

import json
import os
import time
from pathlib import Path

from .i18n import DEFAULT, LANGUAGES, language, t

STATS = ("food", "joy", "energy")
ACTIONS = ("feed", "pat", "play", "sleep")
MAX_OFFLINE_HOURS = 12
OFFLINE_FLOOR = 15
MIN_SCALE, MAX_SCALE = 0.3, 2.0


class PetError(Exception):
    """Data của một bé bị thiếu hoặc sai."""


def clamp(value: float) -> float:
    return max(0.0, min(100.0, float(value)))


def clamp_scale(value: float) -> float:
    return max(MIN_SCALE, min(MAX_SCALE, float(value)))


def read_json(path: Path) -> dict:
    # utf-8-sig: Notepad trên Windows có thể thêm BOM khi lưu.
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict):
        raise ValueError("phải là một object JSON")
    return data


def overlay(base: dict, extra: dict) -> dict:
    """Đè bản dịch lên bản gốc: object thì gộp, còn lại thì thay."""
    result = dict(base)
    for key, value in extra.items():
        old = result.get(key)
        both = isinstance(old, dict) and isinstance(value, dict)
        result[key] = overlay(old, value) if both else value
    return result


class Pet:
    def __init__(self, folder: Path):
        self.folder = Path(folder)
        self.id = self.folder.name
        self.reload_config()
        self.state = self._default_state()
        self._stamp = None
        if self.state_path.exists():
            self._read_state()
            self._apply_offline_time()

    @property
    def state_path(self) -> Path:
        return self.folder / "state.json"

    @property
    def look_path(self) -> Path:
        return self.folder / "look.svg"

    @property
    def name(self) -> str:
        return self.config["name"]

    @property
    def stats(self) -> dict:
        return self.state["stats"]

    def reload_config(self) -> None:
        base = self._read_config()
        translations = self._read_translations()
        self.base, self._translations = base, translations
        self.apply_language()

    def apply_language(self) -> None:
        """config = pet.json + bản dịch của ngôn ngữ đang dùng. Thiếu bản dịch thì giữ lời gốc."""
        self.config = overlay(self.base, self._translations.get(language(), {}))

    def _read_translations(self) -> dict:
        found = {}
        for code in LANGUAGES:
            path = self.folder / f"pet.{code}.json"
            if code != DEFAULT and path.exists():
                try:
                    found[code] = read_json(path)
                except (OSError, ValueError) as error:
                    raise PetError(f"{self.id}/{path.name}: {error}") from error
        return found

    def treasure_name(self, item: str) -> str:
        """Kho báu lưu theo tên gốc; hiện ra bằng ngôn ngữ đang dùng."""
        originals = self.base.get("collects", {}).get("items", [])
        shown = self.config.get("collects", {}).get("items", [])
        if item in originals and originals.index(item) < len(shown):
            return shown[originals.index(item)]
        return item

    def _read_config(self) -> dict:
        try:
            config = read_json(self.folder / "pet.json")
        except (OSError, ValueError) as error:
            raise PetError(f"{self.id}/pet.json: {error}") from error
        missing = [k for k in ("name", "height", "start", "decay_per_hour", "actions") if k not in config]
        missing += [f"actions.{a}" for a in ACTIONS if a not in config.get("actions", {})]
        missing += [f"start.{s}" for s in STATS if s not in config.get("start", {})]
        if missing:
            raise PetError(f"{self.id}/pet.json " + t("error.missing", what=", ".join(missing)))
        if not self.look_path.exists():
            raise PetError(f"{self.id} " + t("error.missing", what="look.svg"))
        return config

    def _default_state(self) -> dict:
        return {
            "stats": {s: clamp(self.config["start"][s]) for s in STATS},
            "sleeping": False,
            "visible": True,
            "x": None,
            "scale": 1.0,
            "words": [],
            "treasures": [],
            "last_seen": time.time(),
        }

    def _file_stamp(self):
        try:
            info = self.state_path.stat()
        except OSError:
            return None
        return info.st_mtime_ns, info.st_size

    def _read_state(self) -> None:
        """Nạp state.json. File hỏng thì giữ lại một bản để cứu, bé vẫn chạy tiếp."""
        try:
            raw = read_json(self.state_path)
            merged = {**self.state, **raw}
            merged["stats"] = {s: clamp(raw.get("stats", {}).get(s, self.stats[s])) for s in STATS}
            merged["last_seen"] = float(merged["last_seen"])
            merged["x"] = None if merged["x"] is None else min(1.0, max(0.0, float(merged["x"])))
            merged["scale"] = clamp_scale(merged["scale"])
            merged["words"] = [str(w) for w in merged["words"]]
            merged["treasures"] = [str(t) for t in merged["treasures"]]
            self.state = merged
        except (OSError, ValueError, TypeError, AttributeError):
            try:
                os.replace(self.state_path, self.folder / "state.broken.json")
            except OSError:
                pass
        self._stamp = self._file_stamp()

    def _apply_offline_time(self) -> None:
        """Lúc tắt máy bé ngủ: đói chậm lại, và không bao giờ đói lả."""
        hours = (time.time() - self.state["last_seen"]) / 3600
        hours = max(0.0, min(MAX_OFFLINE_HOURS, hours))
        food = self.stats["food"]
        hungry = food - hours * self.config["decay_per_hour"].get("food", 0) / 2
        self.stats["food"] = clamp(max(hungry, min(food, OFFLINE_FLOOR)))
        self.stats["energy"] = clamp(self.stats["energy"] + hours * 10)

    def sync(self) -> bool:
        """Nhận state.json nếu nó vừa được sửa tay hoặc chép từ máy khác sang."""
        stamp = self._file_stamp()
        if stamp is None or stamp == self._stamp:
            return False
        self._read_state()
        return True

    def save(self) -> None:
        if not self.folder.is_dir():
            return
        self.sync()
        self.state["last_seen"] = time.time()
        temp = self.folder / "state.json.tmp"
        try:
            temp.write_text(json.dumps(self.state, ensure_ascii=False, indent=2), encoding="utf-8")
            os.replace(temp, self.state_path)
        except OSError:
            return  # File đang bị khoá; lần lưu sau sẽ thử lại.
        self._stamp = self._file_stamp()


def load_all(root: Path) -> tuple[list[Pet], list[str]]:
    """Nạp mọi bé. Một bé lỗi không làm hỏng các bé còn lại."""
    pets, errors = [], []
    for folder in sorted(p for p in Path(root).iterdir() if (p / "pet.json").exists()):
        try:
            pets.append(Pet(folder))
        except PetError as error:
            errors.append(str(error))
    return pets, errors
