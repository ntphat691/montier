import os
import shutil
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PyQt6.QtCore import QPoint, Qt
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication, QMessageBox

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
    for window in world.windows.values():
        window.timer.stop()
        window.close()


def test_click_pats_and_saves(world):
    dragon = world.windows["dom"]
    before = dragon.pet.stats["joy"]
    QTest.mouseClick(dragon, Qt.MouseButton.LeftButton, pos=QPoint(130, 230))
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
