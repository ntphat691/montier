"""Khởi động, khay hệ thống và phần các bé tương tác với nhau."""
from __future__ import annotations

import sys
from pathlib import Path

from PyQt6.QtCore import QByteArray, QDir, QLockFile, QObject, QTimer, pyqtSignal
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QApplication, QMenu, QMessageBox, QSystemTrayIcon

from . import brain, paths
from .i18n import set_language, t
from .idle import idle_seconds
from .settings import Settings
from .settings_window import SettingsWindow
from .store import load_all
from .window import AWAY_SECONDS, PetWindow


class Montier(QObject):
    pets_changed = pyqtSignal()

    def __init__(self, root: Path):
        super().__init__()
        self.root = root
        self.settings = Settings(root.parent / "settings.json")
        set_language(self.settings.language)
        if paths.is_packaged():
            self.settings.installed = paths.install_pets(
                paths.bundled_pets(), root, self.settings.installed
            )
            self.settings.save()
        self.settings_window: SettingsWindow | None = None
        self.windows: dict[str, PetWindow] = {}
        self.menu = QMenu()
        self.menu.aboutToShow.connect(self._fill_menu)
        self.tray = QSystemTrayIcon()
        self.tray.setToolTip("Montier")
        self.tray.setContextMenu(self.menu)
        self.tray.activated.connect(self._on_tray)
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
                window = PetWindow(pet, self.settings.scale)
            except Exception as error:
                errors.append(f"{pet.id}: {error}")
                continue
            window.emitted.connect(self._share)
            window.settings_asked.connect(self.open_settings)
            window.quit_asked.connect(QApplication.quit)
            self.windows[pet.id] = window
        if self.windows:
            first = next(iter(self.windows.values()))
            icon = QIcon(first.look.pixmap(False, brain.tint(first.pet), 1.0))
            self.tray.setIcon(icon)
            QApplication.setWindowIcon(icon)
        self.pets_changed.emit()
        errors = list(dict.fromkeys(errors + load_errors))
        if errors:
            QMessageBox.warning(self.settings_window, "Montier", t("error.data") + "\n\n" + "\n".join(errors))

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
        self.settings.save()
        for window in self.windows.values():
            window.save()

    def set_scale(self, scale: float) -> None:
        self.settings.scale = scale
        for window in self.windows.values():
            window.set_world_scale(scale)

    def open_settings(self, pet_id: str | None = None) -> None:
        if self.settings_window is None:
            self.settings_window = SettingsWindow(self)
        self.settings_window.open(pet_id)

    def set_language(self, code: str) -> None:
        self.settings.language = code
        set_language(code)
        for window in self.windows.values():
            window.apply_language()
        self.save()
        # Dựng lại cửa sổ cài đặt sau khi ô chọn ngôn ngữ xử lý xong sự kiện của nó.
        QTimer.singleShot(0, self._rebuild_settings_window)

    def _rebuild_settings_window(self) -> None:
        old = self.settings_window
        if old is None:
            return
        self.settings_window = SettingsWindow(self)
        self.settings_window.restoreGeometry(QByteArray(old.saveGeometry()))
        self.settings_window.tabs.setCurrentIndex(old.tabs.currentIndex())
        if old.isVisible():
            self.settings_window.open()
        self.pets_changed.disconnect(old.rebuild)
        old.close()
        old.deleteLater()

    def _on_tray(self, reason) -> None:
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            self.open_settings()

    def _any_visible(self) -> bool:
        return any(w.pet.state["visible"] for w in self.windows.values())

    def _toggle_all(self) -> None:
        show = not self._any_visible()
        for window in self.windows.values():
            window.set_visible(show)
            window.save()

    def _fill_menu(self) -> None:
        self.menu.clear()
        self.menu.addAction(t("menu.settings"), lambda: self.open_settings())
        self.menu.addAction(t("tray.hide_all" if self._any_visible() else "tray.show_all"), self._toggle_all)
        self.menu.addSeparator()
        self.menu.addAction(t("tray.quit"), QApplication.quit)


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Montier")
    app.setQuitOnLastWindowClosed(False)
    root = paths.data_root() / "pets"
    set_language(Settings(root.parent / "settings.json").language)
    lock = QLockFile(QDir.temp().filePath("montier.lock"))
    lock.setStaleLockTime(0)
    if not lock.tryLock(100):
        QMessageBox.information(None, "Montier", t("error.running"))
        return 0
    montier = Montier(root)
    if not montier.windows:
        QMessageBox.critical(None, "Montier", t("error.no_pets", folder=root))
        return 1
    app.aboutToQuit.connect(montier.save)
    return app.exec()
