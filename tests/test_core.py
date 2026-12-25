import json
import re
import shutil
import tempfile
import time
from pathlib import Path

import pytest

from montier import brain, i18n, paths
from montier.settings import Settings
from montier.store import Pet, PetError, load_all

PETS = Path(__file__).resolve().parents[1] / "pets"


@pytest.fixture(autouse=True)
def vietnamese():
    i18n.set_language("vi")
    yield
    i18n.set_language("vi")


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


def test_scale_travels_with_the_pet_and_is_clamped(pets_dir):
    pet = Pet(pets_dir / "dom")
    pet.state["scale"] = 1.5
    pet.save()
    assert Pet(pet.folder).state["scale"] == 1.5
    pet.state_path.write_text('{"scale": 99}', encoding="utf-8")
    assert Pet(pet.folder).state["scale"] == 2.0
    pet.state_path.write_text('{"scale": 0.01}', encoding="utf-8")
    assert Pet(pet.folder).state["scale"] == 0.3


def test_settings_survive_restart_and_a_broken_file(tmp_path):
    settings = Settings(tmp_path / "settings.json")
    settings.scale = 0.75
    settings.save()
    assert Settings(settings.path).scale == 0.75
    settings.path.write_text("{", encoding="utf-8")
    assert Settings(settings.path).scale == 1.0


def test_interface_text_is_complete_in_both_languages():
    for key, texts in i18n.TEXT.items():
        assert len(texts) == 2 and all(texts), key
        assert re.findall(r"{\w+}", texts[0]) == re.findall(r"{\w+}", texts[1]), key


def _missing(base, extra, path=""):
    """Phần chữ có trong pet.json mà bản dịch thiếu."""
    for key, value in base.items():
        here = f"{path}.{key}"
        if key in ("say", "words", "old_word", "items", "hungry", "tired", "happy", "idle"):
            if len(extra.get(key, [])) == 0 or (key == "items" and len(extra[key]) != len(value)):
                yield here
        elif isinstance(value, dict):
            yield from _missing(value, extra.get(key, {}), here)


@pytest.mark.parametrize("folder", sorted(PETS.iterdir()), ids=lambda f: f.name)
def test_pet_translation_is_complete(folder):
    pet = Pet(shutil.copytree(folder, Path(tempfile.mkdtemp()) / folder.name, ignore=shutil.ignore_patterns("state*")))
    assert not list(_missing(pet.base, pet._translations["en"]))
    i18n.set_language("en")
    pet.apply_language()
    for action in ("feed", "pat", "play", "sleep"):
        assert pet.config["actions"][action].get("stats") == pet.base["actions"][action].get("stats")
    assert pet.name != pet.base["name"]


def test_treasures_follow_the_language(pets_dir):
    pet = Pet(pets_dir / "dom")
    pet.state["treasures"] = ["một đồng xu cũ", "món lạ"]
    i18n.set_language("en")
    pet.apply_language()
    assert [pet.treasure_name(i) for i in pet.state["treasures"]] == ["an old coin", "món lạ"]


def test_update_keeps_user_edits_and_deletions(pets_dir, tmp_path):
    (pets_dir / "dom" / "state.json").write_text("{}")
    home = tmp_path / "home" / "pets"
    done = paths.install_pets(pets_dir, home, {})
    assert len(load_all(home)[0]) == 3 and not (home / "dom" / "state.json").exists()

    (home / "dom" / "pet.json").write_text("của tôi", encoding="utf-8")
    (home / "muc-mo" / "state.json").write_text("nhớ", encoding="utf-8")
    shutil.rmtree(home / "banh-bao-may")
    for pet in ("dom", "muc-mo", "banh-bao-may"):
        (pets_dir / pet / "pet.json").write_text("bản mới", encoding="utf-8")
        (pets_dir / pet / "them.svg").write_text("mới", encoding="utf-8")
    shutil.copytree(pets_dir / "dom", pets_dir / "be-moi")
    paths.install_pets(pets_dir, home, done)
    assert (home / "dom" / "pet.json").read_text(encoding="utf-8") == "của tôi"
    assert (home / "muc-mo" / "pet.json").read_text(encoding="utf-8") == "bản mới"
    assert (home / "muc-mo" / "state.json").read_text(encoding="utf-8") == "nhớ"
    assert not (home / "banh-bao-may").exists()
    assert (home / "be-moi" / "pet.json").exists()
