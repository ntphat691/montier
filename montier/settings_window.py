"""Cửa sổ cài đặt: quản lý các bé, kích thước chung, cách chơi."""
from __future__ import annotations

from typing import TYPE_CHECKING

from PyQt6.QtCore import QSize, Qt, QTimer, QUrl
from PyQt6.QtGui import QDesktopServices, QIcon, QPainter, QPixmap
from PyQt6.QtWidgets import (
    QAbstractItemView, QComboBox, QGroupBox, QHBoxLayout, QHeaderView, QLabel, QLineEdit, QPushButton,
    QSlider, QTableWidget, QTableWidgetItem, QTabWidget, QTextBrowser, QVBoxLayout, QWidget,
)

from . import brain
from .i18n import LANGUAGES, language, t
from .store import MAX_SCALE, MIN_SCALE, STATS

if TYPE_CHECKING:
    from .app import Montier
    from .window import PetWindow

COLUMNS = {  # Tên cột: độ rộng. Cột đầu tự giãn.
    "pet": 0, "food": 80, "joy": 80, "energy": 80, "size": 90, "doing": 130,
}


def square_icon(window: PetWindow) -> QIcon:
    """Đặt bé vào giữa khung vuông để tên các bé thẳng hàng."""
    image = window.look.icon(brain.tint(window.pet))
    side = max(image.width(), image.height())
    canvas = QPixmap(side, side)
    canvas.fill(Qt.GlobalColor.transparent)
    painter = QPainter(canvas)
    painter.drawPixmap((side - image.width()) // 2, (side - image.height()) // 2, image)
    painter.end()
    return QIcon(canvas)


class ScaleSlider(QWidget):
    """Thanh kéo 30–200% kèm số và nút về 100%."""

    def __init__(self, on_change):
        super().__init__()
        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setRange(round(MIN_SCALE * 20), round(MAX_SCALE * 20))  # Mỗi nấc 5%.
        self.slider.setPageStep(2)
        self.slider.setAccessibleName(t("size"))
        self.label = QLabel()
        self.label.setMinimumWidth(48)
        reset = QPushButton(t("size_reset"))
        reset.clicked.connect(lambda: self.slider.setValue(20))
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        for widget in (QLabel(t("size")), self.slider, self.label, reset):
            row.addWidget(widget)
        row.setStretch(1, 1)
        self.slider.valueChanged.connect(self._show_number)
        self.slider.valueChanged.connect(lambda v: on_change(v / 20))
        self.show_scale(1.0)

    def _show_number(self, value: int) -> None:
        self.label.setText(f"{value * 5}%")

    def show_scale(self, scale: float) -> None:
        """Hiện giá trị mà không kích hoạt thay đổi."""
        self.slider.blockSignals(True)
        self.slider.setValue(round(scale * 20))
        self.slider.blockSignals(False)
        self._show_number(self.slider.value())


class SettingsWindow(QWidget):
    def __init__(self, world: Montier):
        super().__init__(None, Qt.WindowType.Window)
        self.world = world
        self.filling = False
        self.setWindowTitle(t("settings.title"))
        self.resize(760, 560)

        self.tabs = QTabWidget()
        self.tabs.addTab(self._pets_tab(), t("tab.pets"))
        self.tabs.addTab(self._general_tab(), t("tab.general"))
        guide = QTextBrowser()
        guide.setHtml(t("guide"))
        guide.setFrameShape(QTextBrowser.Shape.NoFrame)
        self.tabs.addTab(guide, t("tab.guide"))
        QVBoxLayout(self).addWidget(self.tabs)

        # Kéo thanh cỡ thì bé đổi ngay, còn file chỉ ghi khi tay đã dừng.
        self.save_soon = QTimer(self)
        self.save_soon.setSingleShot(True)
        self.save_soon.setInterval(400)
        self.save_soon.timeout.connect(world.save)
        self.refresher = QTimer(self)
        self.refresher.timeout.connect(self.refresh)
        world.pets_changed.connect(self.rebuild)
        self.rebuild()

    # Dựng giao diện ----------------------------------------------------------

    def _pets_tab(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)

        self.search = QLineEdit()
        self.search.setPlaceholderText(t("search"))
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self._filter)
        select_all = QPushButton(t("select_all"))
        select_all.clicked.connect(self.select_all)
        top = QHBoxLayout()
        top.addWidget(self.search, 1)
        top.addWidget(select_all)
        layout.addLayout(top)

        self.table = QTableWidget(0, len(COLUMNS))
        self.table.setHorizontalHeaderLabels([t(f"column.{name}") for name in COLUMNS])
        self.table.horizontalHeaderItem(0).setToolTip(t("column.pet_tip"))
        self.table.verticalHeader().hide()
        self.table.verticalHeader().setDefaultSectionSize(44)
        self.table.setIconSize(QSize(36, 36))
        self.table.setShowGrid(False)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        header = self.table.horizontalHeader()
        header.setHighlightSections(False)
        for column, width in enumerate(COLUMNS.values()):
            header.resizeSection(column, width)
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.table.itemChanged.connect(self._on_tick)
        self.table.itemSelectionChanged.connect(self._on_select)
        layout.addWidget(self.table, 1)

        self.panel = QGroupBox()
        inner = QVBoxLayout(self.panel)
        buttons = QHBoxLayout()
        for text, job in (
            (t("show"), lambda w: w.set_visible(True)),
            (t("hide"), lambda w: w.set_visible(False)),
            (t("call"), self._call_here),
            (t("action.feed"), lambda w: w.do("feed", ask=False)),
            (t("action.sleep"), lambda w: w.do("sleep")),
        ):
            button = QPushButton(text)
            button.clicked.connect(lambda _=False, j=job: self._for_selected(j))
            buttons.addWidget(button)
        inner.addLayout(buttons)
        self.pet_scale = ScaleSlider(self._scale_selected)
        inner.addWidget(self.pet_scale)
        layout.addWidget(self.panel)

        bottom = QHBoxLayout()
        reload = QPushButton(t("reload"))
        reload.setToolTip(t("reload_tip"))
        reload.clicked.connect(self.world.rescan)
        folder = QPushButton(t("open_folder"))
        folder.clicked.connect(
            lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.world.root)))
        )
        bottom.addWidget(reload)
        bottom.addWidget(folder)
        bottom.addStretch(1)
        layout.addLayout(bottom)
        return page

    def _general_tab(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        box = QGroupBox(t("size_all"))
        inner = QVBoxLayout(box)
        self.world_scale = ScaleSlider(self._scale_world)
        inner.addWidget(self.world_scale)
        note = QLabel(t("size_note"))
        note.setWordWrap(True)
        inner.addWidget(note)
        layout.addWidget(box)

        self.language = QComboBox()
        for code, name in LANGUAGES.items():
            self.language.addItem(name, code)
        self.language.setCurrentIndex(self.language.findData(language()))
        self.language.activated.connect(self._pick_language)
        self.language.setMinimumWidth(160)
        row = QHBoxLayout()
        row.addWidget(QLabel(t("language")))
        row.addWidget(self.language)
        row.addStretch(1)
        layout.addLayout(row)
        layout.addStretch(1)
        return page

    # Bảng các bé -------------------------------------------------------------

    def rebuild(self) -> None:
        """Dựng lại bảng khi danh sách bé thay đổi, giữ nguyên các bé đang chọn."""
        chosen = {w.pet.id for w in self.selected()}
        self.filling = True
        self.table.clearSelection()
        self.table.setRowCount(0)
        for pet_id, window in self.world.windows.items():
            row = self.table.rowCount()
            self.table.insertRow(row)
            for column in range(len(COLUMNS)):
                item = QTableWidgetItem()
                if column:
                    item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.table.setItem(row, column, item)
            first = self.table.item(row, 0)
            first.setData(Qt.ItemDataRole.UserRole, pet_id)
            first.setIcon(square_icon(window))
        self.filling = False
        self.refresh()
        self._filter(self.search.text())
        self.select(chosen)
        self.world_scale.show_scale(self.world.settings.scale)

    def refresh(self) -> None:
        self.filling = True
        for row in range(self.table.rowCount()):
            window = self._window_at(row)
            if window is None:
                continue
            pet = window.pet
            visible = pet.state["visible"]
            doing = t("doing.hidden" if not visible else "doing.heavy" if window.too_heavy else "doing.asleep" if pet.state["sleeping"] else "doing.awake")
            texts = [pet.name, *(str(round(pet.stats[s])) for s in STATS),
                     f"{round(pet.state['scale'] * 100)}%", doing]
            for column, text in enumerate(texts):
                self.table.item(row, column).setText(text)
            self.table.item(row, 0).setCheckState(
                Qt.CheckState.Checked if visible else Qt.CheckState.Unchecked
            )
        self.filling = False

    def _window_at(self, row: int) -> PetWindow | None:
        return self.world.windows.get(self.table.item(row, 0).data(Qt.ItemDataRole.UserRole))

    def selected(self) -> list[PetWindow]:
        rows = sorted(i.row() for i in self.table.selectionModel().selectedRows())
        return [w for w in map(self._window_at, rows) if w is not None]

    def select(self, pet_ids) -> None:
        model = self.table.selectionModel()
        model.clearSelection()
        for row in range(self.table.rowCount()):
            if not self.table.isRowHidden(row) and self._window_at(row).pet.id in pet_ids:
                model.select(
                    self.table.model().index(row, 0),
                    model.SelectionFlag.Select | model.SelectionFlag.Rows,
                )
        self._on_select()

    def select_all(self) -> None:
        self.select(set(self.world.windows))
        self.table.setFocus()

    def _filter(self, text: str) -> None:
        """Ẩn dòng không khớp và bỏ chọn nó, để thao tác nhóm không đụng bé không nhìn thấy."""
        chosen = {w.pet.id for w in self.selected()}
        needle = text.strip().casefold()
        for row in range(self.table.rowCount()):
            self.table.setRowHidden(row, needle not in self.table.item(row, 0).text().casefold())
        self.select(chosen)

    def _on_tick(self, item: QTableWidgetItem) -> None:
        if self.filling or item.column() != 0:
            return
        window = self._window_at(item.row())
        visible = item.checkState() == Qt.CheckState.Checked
        if window and window.pet.state["visible"] != visible:
            window.set_visible(visible)
            window.save()
            self.refresh()

    def _on_select(self) -> None:
        windows = self.selected()
        self.panel.setEnabled(bool(windows))
        if not windows:
            self.panel.setTitle(t("none_selected"))
        elif len(windows) == 1:
            self.panel.setTitle(windows[0].pet.name)
        else:
            self.panel.setTitle(t("many_selected", count=len(windows)))
        if windows:
            self.pet_scale.show_scale(windows[0].pet.state["scale"])

    # Thao tác ----------------------------------------------------------------

    def _for_selected(self, job) -> None:
        for window in self.selected():
            job(window)
            window.save()
        self.refresh()

    def _call_here(self, window: PetWindow) -> None:
        windows = self.selected()
        gap = min(110, self.width() // max(1, len(windows)))
        shift = (windows.index(window) - (len(windows) - 1) / 2) * gap
        window.call_to(self.frameGeometry().center().x() + shift, self.screen())

    def _scale_selected(self, scale: float) -> None:
        for window in self.selected():
            window.set_scale(scale)
        self.refresh()
        self.save_soon.start()

    def _scale_world(self, scale: float) -> None:
        self.world.set_scale(scale)
        self.save_soon.start()

    def _pick_language(self, _index: int) -> None:
        code = self.language.currentData()
        if code != language():
            self.world.set_language(code)

    # Mở, đóng ----------------------------------------------------------------

    def open(self, pet_id: str | None = None) -> None:
        self.refresh()
        if pet_id:
            self.tabs.setCurrentIndex(0)
            self.search.clear()
            self.select({pet_id})
        self.showNormal() if self.isMinimized() else self.show()
        self.raise_()
        self.activateWindow()

    def showEvent(self, event) -> None:
        self.refresher.start(1000)
        super().showEvent(event)

    def hideEvent(self, event) -> None:
        self.refresher.stop()
        super().hideEvent(event)
