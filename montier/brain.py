"""Luật chơi: chỉ số thay đổi thế nào và bé nói gì. Không dùng Qt."""
from __future__ import annotations

import random
from dataclasses import dataclass, field

from .i18n import t
from .store import STATS, Pet, clamp

SLEEP_ENERGY_PER_HOUR = 60
MAX_WORDS = 300


@dataclass
class Reaction:
    say: str = ""
    move: str = "wiggle"
    fx: dict = field(default_factory=dict)
    emit: str | None = None
    motion: str = ""  # Động tác riêng, dành cho bé có anim.json.


def _pick(lines, **values) -> str:
    if not lines:
        return ""
    text = random.choice(lines)
    for key, value in values.items():
        text = text.replace("{" + key + "}", value)
    return text


def _apply(pet: Pet, effect: dict, **values) -> Reaction:
    for stat in STATS:
        pet.stats[stat] = clamp(pet.stats[stat] + effect.get("stats", {}).get(stat, 0))
    fx = dict(effect.get("fx", {}))
    if "text" in fx:
        fx["text"] = _pick([fx["text"]], **values)
    return Reaction(_pick(effect.get("say"), **values), effect.get("move", "wiggle"), fx, effect.get("emit"))


def act(pet: Pet, action: str, word: str = "") -> Reaction:
    if action == "sleep" and pet.state["sleeping"]:
        return Reaction(move="")
    if action == "feed" and pet.stats["food"] >= 99.5:
        return Reaction(t("say.full"))
    if action == "play" and pet.stats["energy"] < 15:
        return Reaction(t("say.too_tired"))

    pet.state["sleeping"] = action == "sleep"
    values = {}
    if action == "feed" and pet.config.get("eats_words"):
        word = " ".join(word.split())[:40] or random.choice(pet.config["words"])
        values["word"] = word
    result = _apply(pet, pet.config["actions"][action], **values)
    result.motion = action

    if values:
        eaten = pet.state["words"]
        if word.casefold() in (w.casefold() for w in eaten):
            result.say = _pick(pet.config.get("old_word"), word=word) or result.say
        else:
            pet.stats["joy"] = clamp(pet.stats["joy"] + 8)
            eaten.append(word)
            del eaten[:-MAX_WORDS]

    find = pet.base.get("collects", {})
    if find.get("on") == action and random.random() < find.get("chance", 0):
        left = [t for t in find["items"] if t not in pet.state["treasures"]]
        if left:
            item = random.choice(left)
            pet.state["treasures"].append(item)
            result.say = t("say.found", item=pet.treasure_name(item))
    return result


def react(pet: Pet, event: str) -> Reaction | None:
    """Phản ứng khi một bé khác phát ra sự kiện, ví dụ Đốm hắt xì."""
    effect = pet.config.get("reacts", {}).get(event)
    if effect is None:
        return None
    pet.state["sleeping"] = False
    result = _apply(pet, effect)
    result.motion = "hop"
    return result


def tick(pet: Pet, seconds: float) -> bool:
    """Thời gian trôi. Trả về True khi bé vừa tự thức dậy."""
    hours = seconds / 3600
    decay = pet.config["decay_per_hour"]
    sleeping = pet.state["sleeping"]
    slow = 0.5 if sleeping else 1.0
    for stat in ("food", "joy"):
        pet.stats[stat] = clamp(pet.stats[stat] - decay.get(stat, 0) * hours * slow)
    change = SLEEP_ENERGY_PER_HOUR if sleeping else -decay.get("energy", 0)
    pet.stats["energy"] = clamp(pet.stats["energy"] + change * hours)
    if sleeping and pet.stats["energy"] >= 100:
        pet.state["sleeping"] = False
        return True
    return False


def murmur(pet: Pet) -> str:
    """Câu bé tự nói theo tâm trạng."""
    lines = pet.config.get("murmurs", {})
    if pet.stats["food"] < 30:
        return _pick(lines.get("hungry"))
    if pet.stats["energy"] < 25:
        return _pick(lines.get("tired"))
    if pet.stats["joy"] > 80:
        return _pick(lines.get("happy"))
    return _pick(lines.get("idle"))


def tint(pet: Pet) -> str | None:
    for rule in pet.config.get("tints", []):
        if pet.stats[rule["stat"]] >= rule["min"]:
            return rule["color"]
    return None


def size(pet: Pet) -> float:
    rule = pet.config.get("size_by")
    if not rule:
        return 1.0
    return rule["from"] + (rule["to"] - rule["from"]) * pet.stats[rule["stat"]] / 100
