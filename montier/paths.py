"""Data nằm ở đâu, và đưa các bé kèm trong bản đóng gói ra chỗ người dùng sửa được. Không dùng Qt."""
from __future__ import annotations

import hashlib
import os
import shutil
import sys
from pathlib import Path

SOURCE_ROOT = Path(__file__).resolve().parents[1]


def is_packaged() -> bool:
    return bool(getattr(sys, "frozen", False))


def data_root() -> Path:
    """Chạy từ code: thư mục dự án. Bản đóng gói: thư mục riêng của người dùng."""
    if not is_packaged():
        return SOURCE_ROOT
    base = os.environ.get("LOCALAPPDATA") or Path.home() / ".local" / "share"
    return Path(base) / "Montier"


def bundled_pets() -> Path:
    return Path(getattr(sys, "_MEIPASS", SOURCE_ROOT)) / "pets"


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def install_pets(source: Path, target: Path, installed: dict) -> dict:
    """Chép các bé kèm theo ứng dụng ra `target`.

    `installed` ghi file nào đã chép và nội dung lúc đó, nhờ vậy khi cập nhật ứng dụng:
    file người dùng đã sửa được giữ nguyên, bé người dùng đã xoá không sống lại.
    """
    installed = dict(installed)
    target.mkdir(parents=True, exist_ok=True)
    for file in sorted(source.glob("*/*")):
        if not file.is_file() or file.name.startswith("state"):
            continue
        key = f"{file.parent.name}/{file.name}"
        copy = target / file.parent.name / file.name
        known = installed.get(key)
        pet_was_installed = any(k.startswith(f"{file.parent.name}/") for k in installed)
        if copy.exists():
            if known is None or _digest(copy) != known:
                continue  # Bản riêng của người dùng.
        elif known is not None or (pet_was_installed and not copy.parent.exists()):
            continue  # Người dùng đã xoá.
        copy.parent.mkdir(exist_ok=True)
        shutil.copyfile(file, copy)
        installed[key] = _digest(file)
    return installed
