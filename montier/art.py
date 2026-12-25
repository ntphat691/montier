"""Biến look.svg thành ảnh. Mỗi biến thể (mắt, màu, độ nét) chỉ vẽ một lần rồi nhớ lại.

Quy ước trong look.svg: id="eyes-open", id="eyes-shut" và class="tint-fill" / "tint-stroke".
"""
from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path

from PyQt6.QtCore import QByteArray, QRectF, Qt
from PyQt6.QtGui import QPainter, QPixmap
from PyQt6.QtSvg import QSvgRenderer

ET.register_namespace("", "http://www.w3.org/2000/svg")


class Look:
    def __init__(self, path: Path, height: float):
        self.source = Path(path).read_text(encoding="utf-8-sig")
        self.height = float(height)
        box = QSvgRenderer(QByteArray(self._variant(False, None))).viewBoxF()
        if box.isEmpty():
            raise ValueError(f"{path} cần có viewBox")
        self.width = self.height * box.width() / box.height()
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
            pixmap = QPixmap(round(self.width * density), round(self.height * density))
            pixmap.fill(Qt.GlobalColor.transparent)
            painter = QPainter(pixmap)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            QSvgRenderer(QByteArray(self._variant(asleep, tint))).render(painter, QRectF(pixmap.rect()))
            painter.end()
            self._cache[key] = pixmap
        return self._cache[key]
