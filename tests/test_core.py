import json
import shutil
import time
from pathlib import Path

import pytest

from montier import brain
from montier.store import Pet, PetError, load_all

PETS = Path(__file__).resolve().parents[1] / "pets"


@pytest.fixture
def pets_dir(tmp_path):
    return Path(shutil.copytree(PETS, tmp_path / "pets", ignore=shutil.ignore_patterns("state*")))


def test_three_pets_load(pets_dir):
    pets, errors = load_all(pets_dir)
    assert not errors
    assert {p.name for p in pets} == {"Mực Mơ", "Bánh Bao Mây", "Đốm"}


def test_copying_a_folder_carries_the_memory(pets_dir, tmp_path):
    pet = Pet(pets_dir / "muc-mo")
    brain.act(pet, "feed", "bảng lảng")
    pet.save()
    other = Pet(shutil.copytree(pet.folder, tmp_path / "may-khac" / "muc-mo"))
    assert other.state["words"] == ["bảng lảng"]
    assert other.stats["joy"] == pytest.approx(pet.stats["joy"])


def test_hand_edit_is_not_overwritten(pets_dir):
    pet = Pet(pets_dir / "dom")
    pet.save()
    data = json.loads(pet.state_path.read_text(encoding="utf-8"))
    data["stats"]["joy"] = 3
    pet.state_path.write_text(json.dumps(data), encoding="utf-8-sig")
    pet.save()
    assert pet.stats["joy"] == 3
    assert Pet(pet.folder).stats["joy"] == 3


@pytest.mark.parametrize("text", ["{hỏng", "[]", '{"stats": 5}', '{"x": "abc"}'])
def test_broken_state_keeps_a_copy(pets_dir, text):
    folder = pets_dir / "dom"
    (folder / "state.json").write_text(text, encoding="utf-8")
    assert Pet(folder).stats["food"] == pytest.approx(60)
    assert (folder / "state.broken.json").read_text(encoding="utf-8") == text


def test_one_broken_pet_does_not_stop_the_others(pets_dir):
    (pets_dir / "dom" / "pet.json").write_text("{", encoding="utf-8")
    pets, errors = load_all(pets_dir)
    assert len(pets) == 2 and "dom" in errors[0]
    with pytest.raises(PetError):
        Pet(pets_dir / "dom")


def test_sneeze_puffs_the_bun(pets_dir):
    dragon, bun = Pet(pets_dir / "dom"), Pet(pets_dir / "banh-bao-may")
    before = brain.size(bun)
    event = brain.act(dragon, "play").emit
    assert brain.react(bun, event)
    assert brain.size(bun) > before
    assert brain.react(dragon, event) is None


def test_long_absence_never_starves(pets_dir):
    pet = Pet(pets_dir / "banh-bao-may")
    pet.save()
    data = json.loads(pet.state_path.read_text(encoding="utf-8"))
    data["last_seen"] = time.time() - 30 * 86400
    data["stats"]["food"] = 50
    pet.state_path.write_text(json.dumps(data), encoding="utf-8")
    assert Pet(pet.folder).stats["food"] >= 15


def test_new_word_is_tastier_and_mood_changes_colour(pets_dir):
    pet = Pet(pets_dir / "muc-mo")
    pet.stats["joy"] = 40
    assert brain.tint(pet) == "#378ADD"
    brain.act(pet, "feed", "liêu xiêu")
    assert pet.stats["joy"] == 53
    brain.act(pet, "feed", "Liêu Xiêu")
    assert pet.stats["joy"] == 58 and len(pet.state["words"]) == 1


def test_sleep_restores_energy_then_wakes(pets_dir):
    pet = Pet(pets_dir / "dom")
    brain.act(pet, "sleep")
    assert brain.tick(pet, 3600)
    assert not pet.state["sleeping"]
