"""Khởi động, khay hệ thống và phần các bé tương tác với nhau."""
from __future__ import annotations

import sys
from pathlib import Path

from PyQt6.QtCore import QDir, QLockFile, QObject, QTimer, QUrl
from PyQt6.QtGui import QDesktopServices, QIcon
from PyQt6.QtWidgets import QApplication, QMenu, QMessageBox, QSystemTrayIcon

from . import brain
from .idle import idle_seconds
from .store import load_all
from .window import AWAY_SECONDS, PetWindow

PETS_DIR = Path(__file__).resolve().parents[1] / "pets"


class Montier(QObject):
    def __init__(self, root: Path = PETS_DIR):
        super().__init__()
        self.root = root
        self.windows: dict[str, PetWindow] = {}
        self.menu = QMenu()
        self.menu.aboutToShow.connect(self._fill_menu)
        self.tray = QSystemTrayIcon()
        self.tray.setToolTip("Montier")
        self.tray.setContextMenu(self.menu)
        self.rescan()
        self._fill_menu()
        self.tray.show()

        self.saver = QTimer(self)
        self.saver.timeout.connect(self.save)
        self.saver.start(60_000)
        self.watcher = QTimer(self)
        self.watcher.timeout.connect(self._check_away)
        self.watcher.start(2_000)

    def rescan(self) -> None:
        """Nạp lại data: nhận bé mới, bỏ bé đã xoá, cập nhật bé đã sửa."""
        errors = []
        for pet_id, window in list(self.windows.items()):
            if not (window.pet.folder / "pet.json").exists():
                window.timer.stop()
                window.close()
                window.deleteLater()
                del self.windows[pet_id]
                continue
            try:
                window.reload()
            except Exception as error:
                errors.append(str(error))
        pets, load_errors = load_all(self.root)
        for pet in pets:
            if pet.id in self.windows:
                continue
            try:
                window = PetWindow(pet)
            except Exception as error:
                errors.append(f"{pet.id}: {error}")
                continue
            window.emitted.connect(self._share)
            window.quit_asked.connect(QApplication.quit)
            self.windows[pet.id] = window
        if self.windows:
            first = next(iter(self.windows.values()))
            self.tray.setIcon(QIcon(first.look.pixmap(False, brain.tint(first.pet), 1.0)))
        errors = list(dict.fromkeys(errors + load_errors))
        if errors:
            QMessageBox.warning(None, "Montier", "Có data chưa nạp được:\n\n" + "\n".join(errors))

    def _share(self, sender: str, event: str) -> None:
        for pet_id, window in self.windows.items():
            if pet_id == sender or not window.isVisible():
                continue
            reaction = brain.react(window.pet, event)
            if reaction:
                window.show_reaction(reaction)
                window.save()

    def _check_away(self) -> None:
        away = idle_seconds() > AWAY_SECONDS
        for window in self.windows.values():
            window.user_away(away)

    def save(self) -> None:
        for window in self.windows.values():
            window.save()

    def _fill_menu(self) -> None:
        self.menu.clear()
        for window in self.windows.values():
            item = self.menu.addAction(window.pet.name)
            item.setCheckable(True)
            item.setChecked(window.pet.state["visible"])
            item.toggled.connect(lambda on, w=window: (w.set_visible(on), w.save()))
        self.menu.addSeparator()
        self.menu.addAction("Nạp lại data", self.rescan)
        self.menu.addAction(
            "Mở thư mục pets", lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.root)))
        )
        self.menu.addSeparator()
        self.menu.addAction("Thoát", QApplication.quit)


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Montier")
    app.setQuitOnLastWindowClosed(False)
    lock = QLockFile(QDir.temp().filePath("montier.lock"))
    lock.setStaleLockTime(0)
    if not lock.tryLock(100):
        QMessageBox.information(None, "Montier", "Các bé đang chạy rồi, bạn xem ở khay hệ thống nhé.")
        return 0
    montier = Montier()
    if not montier.windows:
        QMessageBox.critical(None, "Montier", f"Không tìm thấy bé nào trong {PETS_DIR}")
        return 1
    app.aboutToQuit.connect(montier.save)
    return app.exec()
