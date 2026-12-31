"""Cửa sổ trong suốt của một bé: đi lại, kéo thả, rơi, bong bóng thoại, menu."""
from __future__ import annotations

import math
import random
import time

from PyQt6.QtCore import QPoint, QPointF, QRectF, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QColor, QCursor, QFont, QGuiApplication, QPainter
from PyQt6.QtWidgets import QApplication, QInputDialog, QMenu, QWidget

from . import brain
from .art import load_look
from .i18n import t
from .store import ACTIONS, MIN_SCALE, STATS, Pet, clamp_scale

MIN_WIDTH = 260  # Đủ chỗ cho bong bóng thoại.
HEADROOM = 130   # Chỗ phía trên đầu bé cho bong bóng và hiệu ứng.
FOOT_GAP = 6
MAX_FACTOR = 4.0
SLOW, TOO_SLOW = 0.012, 0.045  # Giây để vẽ một khung hình.
MEASURE_FRAMES = 60
AWAY_SECONDS = 300


class PetWindow(QWidget):
    emitted = pyqtSignal(str, str)
    settings_asked = pyqtSignal(str)
    quit_asked = pyqtSignal()

    def __init__(self, pet: Pet, world_scale: float = 1.0):
        super().__init__(
            None,
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
            | Qt.WindowType.NoDropShadowWindowHint,
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setWindowTitle(pet.name)
        self.pet = pet
        self.world_scale = world_scale
        self.look = load_look(pet.folder, pet.config["height"])
        self.too_heavy = False
        self.slow = False
        self.paint_cost, self.painted = 0.0, 0
        self.mode = "idle"
        self.until = 0.0
        self.direction = random.choice((-1, 1))
        self.fall_speed = 0.0
        self.move_name, self.move_start = "", 0.0
        self.bubble, self.bubble_until = "", 0.0
        self.particles: list[dict] = []
        self.press_at: QPoint | None = None
        self.dragged = False
        self.slept_because_away = False
        self.last = time.monotonic()

        area = QGuiApplication.primaryScreen().availableGeometry()
        spot = pet.state["x"] if pet.state["x"] is not None else random.uniform(0.15, 0.85)
        self.x_pos = area.left() + spot * area.width()
        self.y_pos = float(area.bottom() + 1)
        self.factor = 0.0
        self._fit()

        self.timer = QTimer(self)
        self.timer.setTimerType(Qt.TimerType.PreciseTimer)
        self.timer.timeout.connect(self._frame)
        if pet.state["visible"]:
            self.set_visible(True)

    # Vị trí -----------------------------------------------------------------

    def _area(self):
        """Vùng dùng được của màn hình mà bé đang đứng."""
        point = QPoint(round(self.x_pos), round(self.y_pos) - 20)
        screen = QGuiApplication.screenAt(point) or QGuiApplication.primaryScreen()
        return screen.availableGeometry()

    def _place(self) -> None:
        self.move(round(self.x_pos - self.box_w / 2), round(self.y_pos - self.box_h))

    def _wanted_factor(self) -> float:
        """Cỡ chung nhân cỡ riêng, không nhỏ tới mức không bấm trúng."""
        return min(MAX_FACTOR, max(MIN_SCALE, self.world_scale * self.pet.state["scale"]))

    def _fit(self) -> None:
        """Chỉnh cửa sổ vừa với kích thước hiện tại của bé, chân bé đứng yên."""
        factor = self._wanted_factor()
        rule = self.pet.config.get("size_by", {})
        biggest = factor * max(1.0, rule.get("from", 1), rule.get("to", 1))
        self.box_w = max(MIN_WIDTH, math.ceil(self.look.half_width * 2 * biggest + 40))
        self.box_h = math.ceil(max(self.look.height * biggest * 1.1 + HEADROOM, self.look.top * biggest + 20))
        self.foot = self.box_h - FOOT_GAP
        if factor != self.factor:
            self.factor = factor
            self.drawn_size = brain.size(self.pet) * factor
            self.look.forget()
        self.setFixedSize(self.box_w, self.box_h)
        self._place()
        self.update()

    def set_scale(self, scale: float) -> None:
        self.pet.state["scale"] = clamp_scale(scale)
        self._fit()

    def set_world_scale(self, scale: float) -> None:
        self.world_scale = scale
        self._fit()

    def call_to(self, x: float, screen) -> None:
        """Gọi bé về màn hình này; bé hiện ra và rơi từ trên xuống."""
        area = screen.availableGeometry()
        self.x_pos = min(area.right() - 40.0, max(area.left() + 40.0, float(x)))
        self.y_pos = area.top() + area.height() * 0.45
        self.mode, self.fall_speed = "idle", 0.0
        self._place()
        self.set_visible(True)
        self.raise_()

    def _edge(self) -> float:
        """Khoảng cách tối thiểu từ tâm bé tới mép màn hình."""
        return self.look.width * self.drawn_size / 2 + 6

    def _remember_spot(self) -> None:
        area = QGuiApplication.primaryScreen().availableGeometry()
        self.pet.state["x"] = round(min(1.0, max(0.0, (self.x_pos - area.left()) / area.width())), 4)

    # Hành động --------------------------------------------------------------

    def set_visible(self, visible: bool) -> None:
        self.pet.state["visible"] = visible
        self.setVisible(visible)
        self.too_heavy = False  # Hiện lại nghĩa là muốn thử thêm lần nữa.
        self.paint_cost, self.painted = 0.0, 0
        if visible:
            self.last = time.monotonic()
            self.timer.start(33)
        else:
            self.timer.stop()

    def do(self, action: str, ask: bool = True) -> None:
        word = ""
        if ask and action == "feed" and self.pet.config.get("eats_words"):
            dialog = QInputDialog(None, Qt.WindowType.WindowStaysOnTopHint)
            dialog.setWindowTitle(self.pet.name)
            dialog.setLabelText(t("ask.word"))
            dialog.setOkButtonText(t("button.ok"))
            dialog.setCancelButtonText(t("button.cancel"))
            if not dialog.exec():
                return
            word = dialog.textValue()
        self.slept_because_away = False
        self.show_reaction(brain.act(self.pet, action, word))
        self.save()

    def show_reaction(self, reaction: brain.Reaction) -> None:
        if reaction.say:
            self.say(reaction.say)
        if self.look.moving:
            motions = (reaction.motion, "pat" if reaction.motion == "feed" else "")
            for name in filter(None, motions):
                if name != "sleep" and self.look.has(name):
                    self.look.play(name)
                    break
        elif reaction.move:
            self.move_name, self.move_start = reaction.move, time.monotonic()
        self._spawn(reaction.fx)
        if self.mode == "walk":
            self.mode = "idle"
        self.until = time.monotonic() + 3
        if reaction.emit:
            delay = self.look.event_delay(reaction.motion) if self.look.moving else 0
            event = reaction.emit
            timer = QTimer(self)  # Thuộc về cửa sổ nên bé bị đóng thì hẹn giờ cũng mất theo.
            timer.setSingleShot(True)
            timer.timeout.connect(lambda: self.emitted.emit(self.pet.id, event))
            timer.timeout.connect(timer.deleteLater)
            timer.start(round(delay * 1000))

    def say(self, text: str) -> None:
        self.bubble = text
        self.bubble_until = time.monotonic() + 2.5 + len(text) * 0.05

    def save(self) -> None:
        self._remember_spot()
        self.pet.save()
        if self._wanted_factor() != self.factor:
            self._fit()  # state.json vừa được sửa từ ngoài.

    def reload(self) -> None:
        """Nạp lại data sau khi sửa file. Lỗi thì ném ra, bé giữ nguyên data cũ."""
        old = self.pet.base, self.pet._translations
        self.pet.reload_config()
        try:
            self.look = load_look(self.pet.folder, self.pet.config["height"])
        except Exception:
            self.pet.base, self.pet._translations = old
            self.pet.apply_language()
            raise
        self.pet.sync()
        self.setWindowTitle(self.pet.name)
        self._fit()

    def apply_language(self) -> None:
        self.pet.apply_language()
        self.setWindowTitle(self.pet.name)
        self.bubble = ""

    def user_away(self, away: bool) -> None:
        if away and not self.pet.state["sleeping"]:
            self.pet.state["sleeping"] = self.slept_because_away = True
        elif not away and self.slept_because_away:
            self.pet.state["sleeping"] = self.slept_because_away = False
            self.say(t("say.back"))

    # Chuyển động ------------------------------------------------------------

    def _frame(self) -> None:
        now = time.monotonic()
        passed, self.last = now - self.last, now
        step = min(passed, 0.1)
        if brain.tick(self.pet, passed):
            self.slept_because_away = False
            self.say(t("say.rested"))
        self.drawn_size += (brain.size(self.pet) * self.factor - self.drawn_size) * min(1, step * 5)
        area = self._area()
        floor = area.bottom() + 1

        if self.mode == "drag":
            pass
        elif self.y_pos < floor - 0.5:
            self.mode = "fall"
            self.fall_speed += 2200 * step
            self.y_pos = min(floor, self.y_pos + self.fall_speed * step)
            if self.y_pos >= floor:
                self.mode, self.until = "idle", now + 1.5
                self.move_name, self.move_start = "squash", now
                self.fall_speed = 0.0
        else:
            self.y_pos = float(floor)
            self._wander(now, step, area)
        if self.mode != "drag":
            edge = self._edge()
            self.x_pos = min(area.right() - edge, max(area.left() + edge, self.x_pos))
            self._place()

        ambient = self.pet.config.get("ambient")
        if ambient and random.random() < step * ambient.get("per_second", 1):
            self._spawn(ambient)
        if self.pet.state["sleeping"] and random.random() < step * 0.5:
            self._spawn({"text": "z", "color": "#FFFFFF"})
        self.particles = [p for p in self.particles if now - p["born"] < p["life"]]

        if self.look.moving:
            self._choose_motion(step)
            interval = self.look.interval
        else:
            calm = self.mode == "idle" and not self.move_name and not self.particles
            interval = 66 if calm else 33
        self._check_speed()
        interval = max(interval, 33) if self.slow else interval
        if self.timer.interval() != interval:
            self.timer.setInterval(interval)
        self.update()

    def _choose_motion(self, step: float) -> None:
        self.look.advance(step)
        if self.pet.state["sleeping"]:
            self.look.play("sleep")
        elif not self.look.busy:
            self.look.play("walk" if self.mode == "walk" else "idle")

    def _check_speed(self) -> None:
        """Máy yếu thì giảm còn 30 khung/giây; vẫn quá nặng thì cho bé nghỉ, không làm chậm máy.

        Chỉ tạm ẩn trên máy này, không ghi vào state.json vì bé có thể được chép sang máy mạnh hơn.
        """
        if self.painted < MEASURE_FRAMES:
            return
        average = self.paint_cost / self.painted
        self.paint_cost, self.painted = 0.0, 0
        self.slow = average > SLOW
        if average > TOO_SLOW:
            self.too_heavy = True
            self.timer.stop()
            self.hide()

    def _wander(self, now: float, step: float, area) -> None:
        if self.pet.state["sleeping"]:
            self.mode = "idle"
            return
        if self.mode == "walk":
            self.x_pos += self.direction * self.pet.config.get("walk_speed", 30) * step
            if self.x_pos <= area.left() + self._edge():
                self.direction = 1
            elif self.x_pos >= area.right() - self._edge():
                self.direction = -1
        if now < self.until:
            return
        if self.mode == "idle" and random.random() < 0.6:
            self.mode, self.until = "walk", now + random.uniform(3, 9)
            self.direction = random.choice((-1, 1))
        else:
            self.mode, self.until = "idle", now + random.uniform(4, 12)
            if self.look.moving and self.pet.stats["joy"] > 60 and random.random() < 0.25:
                self.look.play("hop")
            if random.random() < 0.15:
                self.say(brain.murmur(self.pet))

    def _spawn(self, fx: dict) -> None:
        for _ in range(int(fx.get("count", 1)) if fx else 0):
            self.particles.append({
                "born": time.monotonic(), "life": random.uniform(1.3, 2.0),
                "x": random.uniform(-22, 22), "drift": random.uniform(-14, 14),
                "text": fx.get("text", ""), "color": fx.get("color", "#FFFFFF"),
                "r": random.uniform(4, 9),
            })

    # Vẽ ---------------------------------------------------------------------

    def _pose(self, now: float) -> tuple[float, float, float, float]:
        """(nhấc lên, xoay, co ngang, co dọc)"""
        breath = math.sin(now * (1.3 if self.pet.state["sleeping"] else 2.1)) * 0.015
        if self.look.moving:  # Động tác đã có nhịp thở và bước đi riêng.
            breath = 0.0
        lift, turn, sx, sy = 0.0, 0.0, 1 + breath, 1 - breath
        if self.mode == "walk" and not self.look.moving:
            lift = abs(math.sin(now * 7)) * 5
            turn = math.sin(now * 7) * 3
        elif self.mode == "drag":
            turn = math.sin(now * 9) * 6
            sy += 0.05
        t = (now - self.move_start) / 0.6
        if self.move_name and t >= 1:
            self.move_name = ""
        elif self.move_name == "hop":
            lift += math.sin(t * math.pi) * 30
        elif self.move_name == "wiggle":
            turn += math.sin(t * math.pi * 4) * 7 * (1 - t)
        elif self.move_name == "squash":
            press = math.sin(t * math.pi * 3) * 0.16 * (1 - t)
            sx, sy = sx + press, sy - press
        return lift, turn, sx, sy

    def paintEvent(self, _event) -> None:
        now = started = time.monotonic()
        painter = QPainter(self)
        painter.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
        lift, turn, sx, sy = self._pose(now)
        painter.save()
        painter.translate(self.box_w / 2, self.foot - lift)
        painter.rotate(turn)
        painter.scale(sx, sy)
        self.look.paint(painter, self.drawn_size, self.factor, self.direction < 0, self.devicePixelRatioF(),
                        self.pet.state["sleeping"], brain.tint(self.pet))
        painter.restore()
        top = self.foot - lift - self.look.height * self.drawn_size
        self._paint_particles(painter, now, top)
        if self.bubble and now < self.bubble_until:
            self._paint_bubble(painter, top)
        painter.end()
        self.paint_cost += time.monotonic() - started
        self.painted += 1

    def _paint_particles(self, painter: QPainter, now: float, top: float) -> None:
        font = QFont(self.font())
        font.setPixelSize(17)
        font.setBold(True)
        painter.setFont(font)
        for p in self.particles:
            age = (now - p["born"]) / p["life"]
            fade = max(0.0, min(1.0, 4 * age, 2 * (1 - age)))
            x = self.box_w / 2 + p["x"] + p["drift"] * age
            y = top + 4 - 26 * age
            color = QColor(p["color"])
            if p["text"]:
                box = QRectF(x - 80, y - 14, 160, 28)
                painter.setPen(QColor(38, 33, 92, round(190 * fade)))
                painter.drawText(box.translated(1, 1), Qt.AlignmentFlag.AlignCenter, p["text"])
                color.setAlphaF(fade)
                painter.setPen(color)
                painter.drawText(box, Qt.AlignmentFlag.AlignCenter, p["text"])
            else:
                color.setAlphaF(fade * 0.55)
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(color)
                painter.drawEllipse(QPointF(x, y), p["r"], p["r"])

    def _paint_bubble(self, painter: QPainter, top: float) -> None:
        font = QFont(self.font())
        font.setPixelSize(14)
        painter.setFont(font)
        flags = Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap
        painter.setPen(QColor("#26215C"))  # Không có pen thì Qt đo chữ ra rỗng.
        text = painter.boundingRect(QRectF(0, 0, 196, 120), flags, self.bubble)
        w, h = text.width() + 24, text.height() + 16
        # Gần mép màn hình thì đẩy bong bóng vào trong cho khỏi bị cắt.
        area = self._area()
        x = min(max(self.box_w / 2 - w / 2, area.left() + 4 - self.x()), area.right() - 4 - self.x() - w)
        x = min(max(x, 1), self.box_w - w - 1)
        box = QRectF(x, max(1, top - h - 30), w, h)
        painter.setPen(QColor("#AFA9EC"))
        painter.setBrush(QColor("#FFFFFF"))
        painter.drawRoundedRect(box, 10, 10)
        painter.setPen(QColor("#26215C"))
        painter.drawText(box.adjusted(11, 7, -11, -7), flags, self.bubble)

    # Chuột ------------------------------------------------------------------

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.press_at = event.globalPosition().toPoint()
            self.grab_offset = QPointF(self.x_pos, self.y_pos) - event.globalPosition()
            self.dragged = False

    def mouseMoveEvent(self, event) -> None:
        if self.press_at is None:
            return
        far = (event.globalPosition().toPoint() - self.press_at).manhattanLength()
        if not self.dragged and far < QApplication.startDragDistance():
            return
        self.dragged, self.mode = True, "drag"
        spot = event.globalPosition() + self.grab_offset
        self.x_pos, self.y_pos = spot.x(), spot.y()
        self._place()

    def mouseReleaseEvent(self, event) -> None:
        if event.button() != Qt.MouseButton.LeftButton or self.press_at is None:
            return
        self.press_at = None
        if self.dragged:
            self.mode, self.fall_speed = "idle", 0.0
            self.y_pos = min(self.y_pos, float(self._area().bottom() + 1))
            self.save()
        else:
            self.do("pat")

    def closeEvent(self, event) -> None:
        # Alt+F4 chỉ ẩn bé; muốn hiện lại thì vào khay hệ thống.
        if event.spontaneous():
            event.ignore()
            self.set_visible(False)
            self.save()

    def contextMenuEvent(self, _event) -> None:
        self.build_menu().exec(QCursor.pos())

    def build_menu(self) -> QMenu:
        menu = QMenu(self)
        menu.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        menu.addSection(self.pet.name)
        for action in ACTIONS:
            menu.addAction(t(f"action.{action}"), lambda a=action: self.do(a))
        menu.addSeparator()
        for stat in STATS:
            menu.addAction(f"{t(f'stat.{stat}')}: {round(self.pet.stats[stat])}/100").setEnabled(False)
        treasures = [self.pet.treasure_name(item) for item in self.pet.state["treasures"]]
        for key, items in (("menu.words", self.pet.state["words"]), ("menu.treasures", treasures)):
            if items:
                shelf = menu.addMenu(f"{t(key)}: {len(items)}")
                for item in items[-15:]:
                    shelf.addAction(item).setEnabled(False)
        menu.addSeparator()
        menu.addAction(t("menu.settings"), lambda: self.settings_asked.emit(self.pet.id))
        menu.addAction(t("menu.hide_pet"), lambda: (self.set_visible(False), self.save()))
        menu.addAction(t("menu.quit"), self.quit_asked.emit)
        return menu
