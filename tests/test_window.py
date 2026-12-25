import os
import shutil
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PyQt6.QtCore import QPoint, Qt
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication, QMessageBox

from montier import i18n
from montier.app import Montier

PETS = Path(__file__).resolve().parents[1] / "pets"


@pytest.fixture(scope="session")
def qt():
    return QApplication.instance() or QApplication([])


@pytest.fixture
def world(qt, tmp_path):
    root = Path(shutil.copytree(PETS, tmp_path / "pets", ignore=shutil.ignore_patterns("state*")))
    world = Montier(root)
    yield world
    if world.settings_window:
        world.settings_window.close()
    for window in world.windows.values():
        window.timer.stop()
        window.close()
    i18n.set_language("vi")


def test_click_pats_and_saves(world):
    dragon = world.windows["dom"]
    before = dragon.pet.stats["joy"]
    QTest.mouseClick(dragon, Qt.MouseButton.LeftButton, pos=QPoint(dragon.width() // 2, dragon.height() - 60))
    assert dragon.pet.stats["joy"] > before + 5
    assert dragon.pet.state_path.exists()


def test_sneeze_reaches_the_bun_on_screen(world):
    bun = world.windows["banh-bao-may"]
    before = bun.pet.stats["food"]
    world.windows["dom"].do("play")
    assert bun.pet.stats["food"] > before
    assert bun.bubble


def test_dropped_pet_falls_to_the_floor(world):
    bun = world.windows["banh-bao-may"]
    bun.y_pos = 300.0
    QTest.qWait(1500)
    assert bun.y_pos == bun._area().bottom() + 1


def test_rescan_adds_updates_and_removes(world, monkeypatch):
    shown = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *a: shown.append(a[-1]))
    shutil.copytree(world.root / "dom", world.root / "dom-2", ignore=shutil.ignore_patterns("state*"))
    config = world.root / "muc-mo" / "pet.json"
    config.write_text(config.read_text(encoding="utf-8").replace("Mực Mơ", "Mực Mới"), encoding="utf-8")
    shutil.rmtree(world.root / "banh-bao-may")
    world.rescan()
    assert set(world.windows) == {"dom", "dom-2", "muc-mo"}
    assert world.windows["muc-mo"].pet.name == "Mực Mới"
    config.write_text("{", encoding="utf-8")
    world.rescan()
    assert shown and world.windows["muc-mo"].pet.name == "Mực Mới"


def test_scaling_keeps_the_feet_on_the_floor(world):
    dragon = world.windows["dom"]
    floor = dragon.y() + dragon.height()
    world.set_scale(2.0)
    dragon.set_scale(1.5)
    assert dragon.factor == 3.0
    assert dragon.y() + dragon.height() == floor
    assert dragon.height() > dragon.look.height * 3
    dragon.set_scale(0.5)
    assert dragon.factor == 1.0


def test_settings_manage_a_group(world):
    world.open_settings()
    ui = world.settings_window
    assert ui.table.rowCount() == 3 and not ui.panel.isEnabled()
    ui.select({"dom", "muc-mo"})
    ui.pet_scale.slider.setValue(30)
    assert world.windows["dom"].pet.state["scale"] == 1.5
    assert world.windows["banh-bao-may"].pet.state["scale"] == 1.0
    ui._for_selected(lambda w: w.set_visible(False))
    assert [w.isVisible() for w in world.windows.values()] == [True, False, False]
    before = world.windows["muc-mo"].pet.stats["food"]
    ui._for_selected(lambda w: w.do("feed", ask=False))
    assert world.windows["muc-mo"].pet.stats["food"] > before
    ui.search.setText("đốm")
    assert [w.pet.id for w in ui.selected()] == ["dom"]
    ui.select_all()
    assert [w.pet.id for w in ui.selected()] == ["dom"]


def test_tick_hides_and_call_brings_back(world):
    world.open_settings("dom")
    ui, dragon = world.settings_window, world.windows["dom"]
    assert ui.selected() == [dragon]
    row = next(r for r in range(3) if ui._window_at(r) is dragon)
    ui.table.item(row, 0).setCheckState(Qt.CheckState.Unchecked)
    assert not dragon.isVisible() and not dragon.pet.state["visible"]
    ui._for_selected(ui._call_here)
    assert dragon.isVisible() and dragon.pet.state["visible"]


def test_table_follows_rescan(world):
    world.open_settings("dom")
    shutil.rmtree(world.root / "banh-bao-may")
    world.rescan()
    ui = world.settings_window
    assert ui.table.rowCount() == 2
    assert [w.pet.id for w in ui.selected()] == ["dom"]


def test_tray_menu_is_short(world):
    texts = [a.text() for a in world.menu.actions() if a.text()]
    assert texts == ["Cài đặt…", "Ẩn tất cả", "Thoát"]
    world._toggle_all()
    world._fill_menu()
    assert world.menu.actions()[1].text() == "Hiện tất cả"


def test_switching_language_updates_everything_and_is_remembered(world):
    world.open_settings()
    old = world.settings_window
    old.tabs.setCurrentIndex(1)
    old.language.setCurrentIndex(old.language.findData("en"))
    old._pick_language(0)
    QTest.qWait(50)
    ui = world.settings_window
    assert ui is not old and ui.isVisible() and ui.tabs.currentIndex() == 1
    assert ui.tabs.tabText(0) == "Pets"
    names = {ui.table.item(r, 0).text() for r in range(3)}
    assert names == {"Dreamy Ink", "Cloud Bun", "Spot"}
    world._fill_menu()
    assert world.menu.actions()[0].text() == "Settings…"
    world.rescan()
    assert ui.table.rowCount() == 3
    assert Montier(world.root).settings.language == "en"


def test_smallest_size_is_still_clickable(world):
    dragon = world.windows["dom"]
    world.set_scale(0.3)
    dragon.set_scale(0.3)
    assert dragon.factor == 0.3
