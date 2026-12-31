"""Hình của một bé. Có anim.json thì bé cử động (xem players.py), không có thì dùng look.svg đứng yên.

Quy ước trong look.svg: id="eyes-open", id="eyes-shut" và class="tint-fill" / "tint-stroke".
"""
from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path

from PyQt6.QtCore import QByteArray, QRectF, Qt
from PyQt6.QtGui import QPainter, QPixmap
from PyQt6.QtSvg import QSvgRenderer

ET.register_namespace("", "http://www.w3.org/2000/svg")


def load_look(folder: Path, height: float):
    """Máy thiếu numpy/opencv thì vẫn chạy được bằng hình đứng yên."""
    if (Path(folder) / "anim.json").exists():
        try:
            from . import players
        except ImportError:
            pass
        else:
            return MovingLook(players.load(folder), height)
    return StillLook(Path(folder) / "look.svg", height)


class StillLook:
    """Một hình SVG. Mỗi biến thể (mắt, màu, độ nét) chỉ vẽ một lần rồi nhớ lại."""

    moving = False

    def __init__(self, path: Path, height: float):
        self.source = Path(path).read_text(encoding="utf-8-sig")
        self.height = float(height)
        box = QSvgRenderer(QByteArray(self._variant(False, None))).viewBoxF()
        if box.isEmpty():
            raise ValueError(f"{path} cần có viewBox")
        self.width = self.height * box.width() / box.height()
        self.half_width, self.top = self.width * 0.6, self.height * 1.1
        self._cache: dict = {}

    def _variant(self, asleep: bool, tint: str | None) -> bytes:
        root = ET.fromstring(self.source)
        hidden = "eyes-open" if asleep else "eyes-shut"
        for parent in root.iter():
            for child in list(parent):
                if child.get("id") == hidden:
                    parent.remove(child)
        if tint:
            for node in root.iter():
                if node.get("class") == "tint-fill":
                    node.set("fill", tint)
                elif node.get("class") == "tint-stroke":
                    node.set("stroke", tint)
        return ET.tostring(root)

    def forget(self) -> None:
        """Bỏ ảnh đã nhớ, dùng khi đổi kích thước."""
        self._cache.clear()

    def pixmap(self, asleep: bool, tint: str | None, ratio: float) -> QPixmap:
        key = (asleep, tint, ratio)
        if key not in self._cache:
            # Vẽ dư 1.25 lần để bé phồng to vẫn nét.
            density = ratio * 1.25
            pixmap = QPixmap(max(1, round(self.width * density)), max(1, round(self.height * density)))
            pixmap.fill(Qt.GlobalColor.transparent)
            painter = QPainter(pixmap)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            QSvgRenderer(QByteArray(self._variant(asleep, tint))).render(painter, QRectF(pixmap.rect()))
            painter.end()
            self._cache[key] = pixmap
        return self._cache[key]

    def icon(self, tint: str | None) -> QPixmap:
        return self.pixmap(False, tint, 1.0)

    def paint(self, painter: QPainter, size: float, factor: float, flip: bool, ratio: float,
              asleep: bool, tint: str | None) -> None:
        """Vẽ bé, chân đặt tại gốc toạ độ."""
        painter.scale(-size if flip else size, size)
        image = self.pixmap(asleep, tint, ratio * factor)
        target = QRectF(-self.width / 2, -self.height, self.width, self.height)
        painter.drawPixmap(target, image, QRectF(image.rect()))


class MovingLook:
    """Bé có động tác riêng: bộ xương hoặc chuỗi khung hình."""

    moving = True

    def __init__(self, player, height: float):
        self.player = player
        player.height = self.height = float(height)
        half, top, width = player.spec["reach"]  # Theo chiều cao thân.
        self.half_width, self.top, self.width = half * height, top * height, width * height

    def forget(self) -> None:
        pass

    def has(self, name: str) -> bool:
        return self.player.has(name)

    def play(self, name: str) -> None:
        self.player.play(name)

    def advance(self, seconds: float) -> None:
        self.player.advance(seconds)

    @property
    def busy(self) -> bool:
        """Đang diễn một động tác chỉ chạy một lần."""
        return not self.player.motions[self.player.motion].get("loop", True)

    @property
    def interval(self) -> int:
        """Mili giây giữa hai khung hình."""
        return 16 if self.player.spec["kind"] == "rig" and self.player.motion != "sleep" else 33

    def event_delay(self, name: str) -> float:
        """Bao lâu sau khi bắt đầu thì tới khoảnh khắc chính, ví dụ lúc Đốm hắt xì."""
        return self.player.motions.get(name, {}).get("event", 0.0)

    def icon(self, tint: str | None) -> QPixmap:
        side = 96
        pixmap = QPixmap(side, side)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        size = side * 0.92 / max(self.height, self.width)
        painter.translate(side / 2, (side + self.height * size) / 2)
        self.player.paint_still(painter, size, tint)
        painter.end()
        return pixmap

    def paint(self, painter: QPainter, size: float, factor: float, flip: bool, ratio: float,
              asleep: bool, tint: str | None) -> None:
        self.player.paint(painter, size, flip, ratio, tint)
