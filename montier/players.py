"""Hai bộ phát hình cho các bé. Mỗi bé tự chọn trong anim.json: "kind": "rig" hoặc "frames".

rig     hình chia bộ phận (SVG hoặc PNG) gắn vào khớp xương; phần mềm thì uốn cong được
frames  chuỗi khung hình dựng sẵn (3D, pixel, ảnh vẽ tay...)

Cả hai cùng cách dùng: play(tên động tác), advance(giây), paint(painter, cỡ, lật).
"""
from __future__ import annotations

import json
import math
import random
import xml.etree.ElementTree as ET
from pathlib import Path

import cv2
import numpy as np
from PyQt6.QtCore import QByteArray, QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QImage, QPainter, QTransform
from PyQt6.QtSvg import QSvgRenderer

ET.register_namespace("", "http://www.w3.org/2000/svg")
SVG = "{http://www.w3.org/2000/svg}"
FORMAT = QImage.Format.Format_ARGB32_Premultiplied
BLEND_SECONDS = 0.18
TINT_RAMP = (0.46, 0.72, 1.0, 1.35, 1.7)  # Từ tối tới sáng, quanh màu chính.


def load(folder: Path):
    spec = json.loads((Path(folder) / "anim.json").read_text(encoding="utf-8-sig"))
    return {"rig": RigPlayer, "frames": FramePlayer}[spec["kind"]](Path(folder), spec)


def to_array(image: QImage) -> np.ndarray:
    image = image.convertToFormat(FORMAT)
    data = np.frombuffer(image.constBits().asarray(image.sizeInBytes()), np.uint8)
    return data.reshape(image.height(), image.bytesPerLine() // 4, 4)[:, : image.width()].copy()


def to_image(array: np.ndarray) -> QImage:
    h, w = array.shape[:2]
    return QImage(array.data, w, h, w * 4, FORMAT)


class Player:
    def __init__(self, folder: Path, spec: dict):
        self.folder, self.spec = folder, spec
        self.motions = spec["motions"]
        self.height = spec.get("height", 200)
        self.motion, self.time = "idle", 0.0

    def has(self, name: str) -> bool:
        return name in self.motions

    def play(self, name: str) -> None:
        name = name if self.has(name) else "idle"
        if name != self.motion or not self.motions[name].get("loop", True):
            self._changed()
            self.motion, self.time = name, 0.0

    def _changed(self) -> None:
        pass

    def paint_still(self, painter: QPainter, scale: float, tint: str | None = None) -> None:
        """Vẽ dáng đứng yên, dùng làm biểu tượng."""
        kept = self.motion, self.time
        self.motion, self.time = "idle", 0.0
        self.paint(painter, scale, tint=tint)
        self.motion, self.time = kept

    def advance(self, seconds: float) -> None:
        self.time += seconds
        motion = self.motions[self.motion]
        if not motion.get("loop", True) and self.time >= motion["seconds"]:
            self.play(motion.get("next", "idle"))


# Khung hình dựng sẵn ----------------------------------------------------------


class FramePlayer(Player):
    """Mỗi động tác là một dải ảnh ngang, các khung rộng bằng nhau."""

    def __init__(self, folder: Path, spec: dict):
        super().__init__(folder, spec)
        self.sheets: dict[tuple, QImage] = {}

    def _sheet(self, motion: str, tint: str | None) -> QImage:
        """Chỉ nạp động tác nào khi cần tới nó."""
        palette = self.spec.get("tint_palette")
        if not palette or tint == self.spec.get("tint_default"):
            tint = None
        key = (motion, tint)
        if key not in self.sheets:
            sheet = QImage(str(self.folder / self.motions[motion]["file"]))
            if sheet.isNull():
                raise ValueError(f"{self.folder.name}: không đọc được {self.motions[motion]['file']}")
            sheet = sheet.convertToFormat(FORMAT)
            if tint:
                sheet = self._recolour(sheet, palette, QColor(tint))
            for old in [k for k in self.sheets if k[1] != tint]:
                del self.sheets[old]
            self.sheets[key] = sheet
        return self.sheets[key]

    @staticmethod
    def _recolour(sheet: QImage, palette: list[str], tint: QColor) -> QImage:
        """Pixel art: đổi cả dải màu sang tông mới, giữ nguyên sáng tối."""
        pixels = to_array(sheet)
        flat = pixels.view(np.uint32)[:, :, 0].copy()
        main = np.array([tint.blue(), tint.green(), tint.red()], float)
        for name, level in zip(palette, TINT_RAMP):
            new = main * level if level <= 1 else main + (255 - main) * (level - 1)
            pixels[flat == QColor(name).rgba()] = [*new.round().astype(int), 255]
        return to_image(pixels).copy()

    def paint(self, painter: QPainter, scale: float = 1.0, flip: bool = False, ratio: float = 1.0,
              tint: str | None = None) -> None:
        motion = self.motions[self.motion]
        sheet = self._sheet(self.motion, tint)
        count = motion["frames"]
        index = int(self.time * motion["fps"])
        index = index % count if motion.get("loop", True) else min(index, count - 1)
        w, h = sheet.width() / count, sheet.height()
        size = self.height * scale / self.spec["body"]
        foot_x, foot_y = self.spec["foot"]
        painter.save()
        painter.scale(-1 if flip else 1, 1)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, not self.spec.get("pixel", False))
        painter.drawImage(QRectF(-foot_x * size, -foot_y * size, w * size, h * size), sheet,
                          QRectF(index * w, 0, w, h))
        painter.restore()


# Bộ xương ---------------------------------------------------------------------


class Part:
    def __init__(self, spec: dict):
        self.id = spec["id"]
        self.parent = spec.get("parent")
        self.pivot = spec.get("pivot", [0, 0])
        self.bend = spec.get("bend")
        self.slot, self.shape = spec.get("slot"), spec.get("shape")
        self.array = self.image = None

    def set_picture(self, canvas: np.ndarray, density: float) -> None:
        """Cắt bỏ phần trống quanh bộ phận để vẽ nhanh."""
        ys, xs = np.nonzero(canvas[:, :, 3])
        if not len(xs):
            self.image = None
            return
        x0, x1 = max(0, xs.min() - 2), xs.max() + 3
        y0, y1 = max(0, ys.min() - 2), ys.max() + 3
        self.array = np.ascontiguousarray(canvas[y0:y1, x0:x1])
        self.image = to_image(self.array)
        self.corner = (x0 / density, y0 / density)
        self.density = density
        if self.bend:
            self._prepare_bend(x0, y0)

    def _prepare_bend(self, x0: int, y0: int) -> None:
        d = self.density
        h, w = self.array.shape[:2]
        px, py = self.pivot[0] * d - x0, self.pivot[1] * d - y0
        reach = max(math.hypot(cx - px, cy - py) for cx in (0, w) for cy in (0, h))
        self.reach = int(reach) + 4
        v, u = np.mgrid[-self.reach:self.reach, -self.reach:self.reach].astype(np.float32)
        a = math.radians(self.bend["angle"])
        self.cos, self.sin = math.cos(a), math.sin(a)
        self.along, self.across = u * self.cos + v * self.sin, v * self.cos - u * self.sin
        self.base = (px, py)
        self.length = self.bend["length"] * d

    def bent(self, degrees: float) -> tuple[QImage, tuple[float, float]]:
        """Uốn bộ phận thành cung tròn quanh khớp; gốc giữ nguyên, ngọn cong nhiều nhất."""
        if abs(degrees) < 0.4:
            return self.image, self.corner
        k = math.radians(abs(degrees)) / self.length
        side = 1 if degrees > 0 else -1
        x, y = self.along, self.across * side
        s = np.arctan2(x, 1 / k - y) / k
        n = 1 / k - np.hypot(x, 1 / k - y)
        still = x < 0
        s, n = np.where(still, x, s), np.where(still, y, n) * side
        map_x = (s * self.cos - n * self.sin + self.base[0]).astype(np.float32)
        map_y = (s * self.sin + n * self.cos + self.base[1]).astype(np.float32)
        out = cv2.remap(self.array, map_x, map_y, cv2.INTER_LINEAR, borderValue=(0, 0, 0, 0))
        self._keep = out  # QImage dùng chung bộ nhớ này.
        r = self.reach / self.density
        return to_image(out), (self.pivot[0] - r, self.pivot[1] - r)


def ease(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def track_value(track, time: float, seconds: float, loop: bool) -> float:
    """Một đường chuyển động: số cố định, sóng {"wave": [biên độ, chu kỳ, pha, lệch]} hoặc {"keys": [[giây, giá trị]...]}."""
    if isinstance(track, (int, float)):
        return track
    if "wave" in track:
        size, period, phase, offset = (track["wave"] + [0, 0])[:4]
        return offset + size * math.sin(2 * math.pi * (time / period + phase))
    if "steps" in track:  # |sin|: nhún theo bước chân
        size, period, phase, offset = (track["steps"] + [0, 0])[:4]
        return offset + size * abs(math.sin(math.pi * (time / period + phase)))
    keys = track["keys"]
    t = time % seconds if loop else min(time, seconds)
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t <= t1:
            return v0 + (v1 - v0) * ease((t - t0) / max(1e-6, t1 - t0))
    return keys[-1][1]


class RigPlayer(Player):
    def __init__(self, folder: Path, spec: dict):
        super().__init__(folder, spec)
        self.parts = [Part(p) for p in spec["parts"]]
        self.by_id = {p.id: p for p in self.parts}
        self.density = 0.0
        self.clock = 0.0
        self.previous: dict = {}
        self.blend_from: dict = {}
        self.blend = 1.0
        self.next_blink = 2.0
        self.blink_until = 0.0

    def _changed(self) -> None:
        self.blend_from, self.blend = dict(self.previous), 0.0

    def advance(self, seconds: float) -> None:
        super().advance(seconds)
        self.clock += seconds
        self.blend = min(1.0, self.blend + seconds / BLEND_SECONDS)
        if self.clock >= self.next_blink:
            self.blink_until = self.clock + 0.13
            self.next_blink = self.clock + random.choice((0.3, 2.5, 3.5, 5))

    def _render_parts(self, density: float) -> None:
        """Vẽ từng bộ phận một lần ở đúng cỡ hiển thị rồi nhớ lại."""
        self.density = density
        w, h = self.spec["canvas"]
        root = ET.parse(self.folder / self.spec["picture"]).getroot() if self.spec.get("picture") else None
        for part in self.parts:
            canvas = QImage(math.ceil(w * density), math.ceil(h * density), FORMAT)
            canvas.fill(0)
            painter = QPainter(canvas)
            painter.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
            area = QRectF(0, 0, w * density, h * density)
            png = self.folder / "parts" / f"{part.id}.png"
            if png.exists():
                painter.drawImage(area, QImage(str(png)))
            else:
                one = ET.Element(root.tag, root.attrib)
                one.extend(n for n in root if n.tag == SVG + "defs" or n.get("id") == part.id)
                QSvgRenderer(QByteArray(ET.tostring(one))).render(painter, area)
            painter.end()
            part.set_picture(to_array(canvas), density)

    def pose(self) -> dict:
        motion = self.motions[self.motion]
        seconds, loop = motion.get("seconds", 1), motion.get("loop", True)
        now = {k: track_value(t, self.time, seconds, loop) for k, t in motion["tracks"].items()}
        if self.blend < 1:
            b = ease(self.blend)
            for key in set(now) | set(self.blend_from):
                rest = 1.0 if key.rsplit(".", 1)[1] in ("sx", "sy") else 0.0
                old = self.blend_from.get(key, rest)
                now[key] = old + (now.get(key, rest) - old) * b
        self.previous = now
        return now

    def shapes(self) -> dict:
        """Đang dùng kiểu mắt, kiểu miệng nào."""
        motion = self.motions[self.motion]
        chosen = {**self.spec.get("slots", {}), **motion.get("slots", {})}
        for start, end, change in motion.get("slot_times", []):
            if start <= self.time < end:
                chosen.update(change)
        if self.clock < self.blink_until and chosen.get("eyes") == "open":
            chosen["eyes"] = "shut"
        return chosen

    def paint(self, painter: QPainter, scale: float = 1.0, flip: bool = False, ratio: float = 1.0,
              tint: str | None = None) -> None:
        size = self.height * scale / self.spec["body"]
        # Cỡ đổi chút ít (no, đói) thì dùng lại hình cũ; lệch nhiều mới vẽ lại cho nét.
        needed = min(2.0, size * ratio)
        if not needed * 1.02 <= self.density <= needed * 1.6:
            self._render_parts(min(2.0, needed * 1.2) if needed < 2.0 else 2.04)
        pose, chosen = self.pose(), self.shapes()
        placed: dict[str, QTransform] = {}

        def place(part: Part) -> QTransform:
            if part.id not in placed:
                t = QTransform(place(self.by_id[part.parent])) if part.parent else QTransform()
                g = lambda prop, rest=0.0: pose.get(f"{part.id}.{prop}", rest)
                t.translate(part.pivot[0] + g("x"), part.pivot[1] + g("y"))
                t.rotate(g("rot"))
                t.scale(g("sx", 1.0), g("sy", 1.0))
                t.translate(-part.pivot[0], -part.pivot[1])
                placed[part.id] = t
            return placed[part.id]

        painter.save()
        painter.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
        painter.scale(-size if flip else size, size)
        painter.translate(-self.spec["foot"][0], -self.spec["foot"][1])
        base = painter.transform()
        for part in self.parts:
            if part.image is None or (part.slot and chosen.get(part.slot) != part.shape):
                continue
            image, corner = part.image, part.corner
            if part.bend:
                image, corner = part.bent(pose.get(f"{part.id}.bend", 0.0))
            painter.setTransform(place(part) * base)
            w, h = image.width() / part.density, image.height() / part.density
            painter.drawImage(QRectF(QPointF(*corner), QPointF(corner[0] + w, corner[1] + h)), image)
        painter.restore()
