#!/usr/bin/env python3
"""Review values for Use and on-hit effects on Forever gear a level 1-60 character can wear.

Writes pipeline/data/effect_review.json. Does not change hunt scores.
An item stays on the list only when Wowhead Forever lists it and its
required level is 60 or below. A dataEnv 16 miss, a client-missing row,
a level-30 beta copy, and a test name stay out. An item the hunt currently
keeps out stays out too: forever_absent.json, a closed raid, a world boss,
a classic Season 1 rank piece that Forever does not sell, Atiesh, and Ashbringer.
The Forever item page is checked for the red line "This item is not
available to players." A conjured item stays off, and so does an item
you attach to a weapon or a piece of gear. The list is the worn item
that has the effect.
A Premier piece the addon already hunts stays on the list.
A Classes: line on the Forever tooltip is the class lock. Armor type is not.
A line with no stated chance is two procs a minute. Heart of Wyrmthalak is
four procs a minute. A physical damage dealer scores that Heart at 70.
Highborne Research Tablet is two procs a minute and scores at most 10 for
every spec at every level. Gloves of Holy Might proc at most once a minute.
At level 60 a spec whose Gloves of Holy Might effect score is above 10
scores that effect at 10. Red Whelp Gloves score at most 10 for every spec
at every level. Mark of the Dragon Lord scores 0 for Protection warrior.
Protection paladin, Enhancement tank, and Bear score that ring at most 10.
Mana Channeling Wand scores at most 30. Helm of Fire and Mindtap Talisman
score at most 10.
Protection paladin scores that Heart at 9.33, the same un-doubled score
as Shockadin. Other tanks keep the score from their weapon damage weight.
Ironfoe prices the extra attacks for Protection warrior at 40 on both
bands, and for Enhancement tank at 20.12, the Enhancement price. Protection
paladin stays 1.31. Bear stays 12.8.
Healers and spell casters get nothing, because the line states no spell.
A miss that strikes again is an extra swing: 8% of swings miss, half of
those misses strike again, and the 6 second cooldown caps the rate.
Damage that fires only against demons is scored at one quarter of the
normal rate, because the hunt list is not a demon-only fight. Other
creature-type lines stay at 0. An absorb is priced as health per 5.
A tank also prices that absorb as stamina for the time the shield is up.
Melee and ranged attacks are physical melee and physical ranged. A line
that does not state a spell is not scored for a spell caster. A wand's
own chance on hit still scores for the priest, mage, or warlock who
shoots that wand. Battle Mage and Shockadin swing, so a physical attack
proc still scores for them.
Required level is at least 1. A profession skill on the tooltip sets the
earliest level that skill can be reached. When the tooltip also states a
required level, the later of those two levels is the required level.
A quest item stays off, and so does a toy with no combat effect. A
Season of Discovery copy Wowhead marks unconfirmed in Forever stays off.
The classic Insignia of the Horde and Insignia of the Alliance stay.
An Embrace of the Viper piece stays off. That set has no effect until
four pieces are worn, so a single piece is not scored here.
An attack-speed buff speeds up weapon swings and auto-shots. A healer
or a spell caster who does not swing gets no points from it. Shockadin
still swings, so that spec keeps the points.

Each number is the effect alone. A timed stat buff is amount times uptime
times that spec's weight. Damage is the extra damage a second, times that
spec's weapon damage weight. A spell-cast proc uses spell power. Levels
1-9 are omitted. The 1-59 columns use weights.json. The 60 columns use
weights_60.json.

Every number is priced from the tooltip. A sim gain is the whole item,
printed stats included, so the review does not use those sims.

An attack proc is priced from the attacks that fire it. A chance on hit
on a melee weapon fires on that weapon's swings. A chance on hit on a
bow, gun, crossbow, or wand fires on that ranged weapon. A trinket or
armor line that procs on melee and ranged attacks fires on both, including
a hunter's shots. A wand shot is not a physical ranged attack. A
spell-cast proc fires on spells, not on weapon swings. A line that fires
on a harmful spell or an attack fires for every damage spec that casts
or swings. A spell caster gets nothing from a melee or ranged line that
states no spell.
Proc damage is the extra damage a second, times that spec's weapon
damage weight. A spell-cast proc uses that spec's spell power. A
spec that does not fire the proc gets nothing: Beast Mastery and
Marksmanship use the ranged weapon, so a melee proc adds nothing. A
healer gets no points from a damage proc. A stated internal cooldown caps the
procs a minute. A chance-on-hit line with no stated chance uses the Forever
measured rate when one is stored, otherwise two procs a minute. Heart of
Wyrmthalak stays at 4 procs a minute. A physical damage dealer scores
that Heart at 70. Tanks keep the un-doubled score.
A summoned helper is priced from its damage while it is up, spread over
its cooldown, times that spec's weapon damage weight.
An extra attack is one swing of the weapon being used. A trinket has no
weapon of its own, so the swing is a strong weapon for that band: 30 DPS
from 1 to 59, and 60 DPS at 60. A spec that dual wields lands melee hits
with both weapons, so a trinket or armor melee proc uses both hit rates.
Both bands use this estimate. Pendulum of Doom keeps its 1-59 score, and
its level 60 effect score is 0.
"""
from __future__ import annotations

import json
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "pipeline" / "data"
GEN = ROOT / "GearQuest" / "_generated"
OUT = DATA / "effect_review.json"
PROBE = DATA / "effect_review_forever.json"
PAGES = DATA / "effect_review_pages.json"
SIM_DIR = Path(sys.argv[1]) if len(sys.argv) > 1 else None
ATTACH = re.compile(
    r"Conjured Item|Imbues your weapon|Enchants? (?:the |your )?(?:main[- ]hand )?weapon|"
    r"Use: Enchant |Item Enhancement|"
    r"Sharpening Stone|Weightstone|Wizard Oil|Mana Oil|Frost Oil|Shadow Oil|"
    r"Weapon Chain|Shield Spike|Armor Kit",
    re.I,
)
TEST_NAME = re.compile(
    r"UNUSED|\(DNT\)|\[DNT\]|Placeholder|^Restored |^DNT |^Test |^QA |^QATest|"
    r"\(TEST\)|Test Item|\(DND\)|^OLD",
    re.I,
)
# Same hunt locks as score.py. Atiesh and Ashbringer stay out until
# Naxxramas is open and the Ashbringer quest can be finished.
HAND_EXCLUDED = {15141, 6730, 2867, 13262, 22589, 22630, 22631, 22632}
TEST_ITEMS = {280304, 24358, 19503, 19504, 254679, 287648}
RUNE_BROKER = {
    205420, 208849, 208851, 211472,
    206381, 206382, 206386, 206387, 206388, 225838,
    206954, 208414, 208689, 210534, 220915, 227444,
}
# Quest items, toys, a Deprecated GM sword, and a Forever page marked
# not available to players. The classic PvP insignias stay. The Season of
# Discovery copies 209611-209626 are unconfirmed in Forever.
REVIEW_DROP = {
    997, 7297, 10515, 11522, 19986, 22206, 23714, 23716,
    5387, 7506, 210195, 226546, 276782, 277518,
    6473, 10410, 10411, 10412, 10413,
    *range(209611, 209627),
    # Closed raids. Thunderstrike is the Molten Core polearm. Benediction
    # needs the Eye of Divinity from Molten Core. The Zandalar charms need
    # Zul'Gurub. Sources currently say no obtain path, and the hunt keeps
    # them out until those raids open.
    17223, 18608, 18609,
    19951, 19952, 19953, 19954, 19955, 19956, 19957, 19958, 19959,
    # No obtain path in Forever. 17733 is a duplicate of Fist of Stone;
    # 17943 is the one the hunt keeps. Mutilator and Heart of the Scale
    # stay: Forever names a dungeon boss for Mutilator, and Heart of the
    # Scale is already on this list with a stored boss.
    12805, 17733, 17782, 17783, 20525,
    # Unearthed Barrier has a block line and no source.
    286982,
}
# The live Forever tooltip is the wear level. These four have no Requires
# Level and no profession line, so a character can wear them at 1. The hunt
# still waits for the item-level floor. That floor is not a wear requirement.
HUNT_WEAR_LEVEL = {}

CLASSES = (
    "PALADIN", "WARRIOR", "HUNTER", "ROGUE", "PRIEST",
    "DRUID", "SHAMAN", "MAGE", "WARLOCK",
)
CLASS_FILE = {
    "PALADIN": "Paladin", "WARRIOR": "Warrior", "HUNTER": "Hunter",
    "ROGUE": "Rogue", "PRIEST": "Priest", "DRUID": "Druid",
    "SHAMAN": "Shaman", "MAGE": "Mage", "WARLOCK": "Warlock",
}
CLASS_BIT = {
    "WARRIOR": 1, "PALADIN": 2, "HUNTER": 4, "ROGUE": 8, "PRIEST": 16,
    "SHAMAN": 64, "MAGE": 128, "WARLOCK": 256, "DRUID": 1024,
}
SPEC_LABEL = {
    ("PALADIN", "retribution"): "Paladin Retribution",
    ("PALADIN", "protection"): "Paladin Protection",
    ("PALADIN", "holy"): "Paladin Holy",
    ("PALADIN", "shockadin"): "Paladin Shockadin",
    ("WARRIOR", "arms"): "Warrior Arms",
    ("WARRIOR", "fury"): "Warrior Fury",
    ("WARRIOR", "protection"): "Warrior Protection",
    ("HUNTER", "beast_mastery"): "Hunter Beast Mastery",
    ("HUNTER", "marksmanship"): "Hunter Marksmanship",
    ("HUNTER", "survival"): "Hunter Survival",
    ("ROGUE", "combat"): "Rogue Combat",
    ("ROGUE", "assassination"): "Rogue Assassination",
    ("ROGUE", "subtlety"): "Rogue Subtlety",
    ("PRIEST", "holy"): "Priest Holy",
    ("PRIEST", "discipline"): "Priest Discipline",
    ("PRIEST", "shadow"): "Priest Shadow",
    ("DRUID", "bear"): "Druid Guardian",
    ("DRUID", "feral"): "Druid Feral",
    ("DRUID", "balance"): "Druid Balance",
    ("DRUID", "restoration"): "Druid Restoration",
    ("SHAMAN", "elemental"): "Shaman Elemental",
    ("SHAMAN", "enhancement"): "Shaman Enhancement",
    ("SHAMAN", "enhancement_tank"): "Shaman Enhancement Tank",
    ("SHAMAN", "restoration"): "Shaman Restoration",
    ("MAGE", "frost"): "Mage Frost",
    ("MAGE", "fire"): "Mage Fire",
    ("MAGE", "arcane"): "Mage Arcane",
    ("MAGE", "battlemage_frost"): "Mage Battle Mage Frost",
    ("MAGE", "battlemage_fire"): "Mage Battle Mage Fire",
    ("MAGE", "battlemage_arcane"): "Mage Battle Mage Arcane",
    ("WARLOCK", "affliction"): "Warlock Affliction",
    ("WARLOCK", "demonology"): "Warlock Demonology",
    ("WARLOCK", "destruction"): "Warlock Destruction",
}
# Swing Timer build used for the level-60 trinket sim. Specs with no
# published trinket sim stay on the tooltip estimate.
SIM_BUILD = {
    ("WARRIOR", "arms"): ("warrior-arms", "arms"),
    ("WARRIOR", "fury"): ("warrior-fury", "fury"),
    ("WARRIOR", "protection"): ("warrior-protection", "prot"),
    ("PALADIN", "retribution"): ("paladin-retribution", "ret"),
    ("PALADIN", "shockadin"): ("paladin-retribution", "shockadin"),
    ("PALADIN", "protection"): ("paladin-protection", "prot"),
    ("PALADIN", "holy"): ("paladin-holy", "holy"),
    ("HUNTER", "beast_mastery"): ("hunter-beast-mastery", "bm"),
    ("HUNTER", "marksmanship"): ("hunter-marksmanship", "mm"),
    ("HUNTER", "survival"): ("hunter-survival", "sv"),
    ("ROGUE", "assassination"): ("rogue-assassination", "mut"),
    ("ROGUE", "combat"): ("rogue-combat", "combat"),
    ("ROGUE", "subtlety"): ("rogue-subtlety", "sub"),
    ("PRIEST", "shadow"): ("priest-shadow", "shadow"),
    ("PRIEST", "holy"): ("priest-holy", "holy"),
    ("PRIEST", "discipline"): ("priest-discipline", "disc"),
    ("SHAMAN", "elemental"): ("shaman-elemental", "ele"),
    ("SHAMAN", "enhancement"): ("shaman-enhancement", "enh"),
    ("SHAMAN", "restoration"): ("shaman-restoration", "resto"),
    ("MAGE", "arcane"): ("mage-arcane", "arcane"),
    ("MAGE", "fire"): ("mage-fire", "fire"),
    ("MAGE", "frost"): ("mage-frost", "frost"),
    ("WARLOCK", "affliction"): ("warlock-affliction", "aff"),
    ("WARLOCK", "demonology"): ("warlock-demonology", "demo"),
    ("WARLOCK", "destruction"): ("warlock-destruction", "destro"),
    ("DRUID", "balance"): ("druid-balance", "balance"),
    ("DRUID", "feral"): ("druid-feral-dps", "cat"),
    ("DRUID", "bear"): ("druid-feral-tank", "bear"),
    ("DRUID", "restoration"): ("druid-restoration", "resto"),
}
SIM_STAT = {
    "str": "str", "agi": "agi", "sta": "sta", "int": "int", "spi": "spi",
    "ap": "ap", "rap": "rap", "sp": "sp", "heal": "heal", "mp5": "mp5",
    "crit": "crit", "hit": "hit", "haste": "haste", "defense": "def",
    "spellCrit": "spellCrit", "spellHit": "spellHit",
    "hitRanged": "hitRanged", "critRanged": "crit", "spellHaste": "haste",
}
# The hunt already scores these printed stats. A sim gain is the whole
# trinket, so every one of them has to come off before the leftover is
# the effect. A stat the sim did not weigh cannot be removed, and that
# cell stays on the tooltip estimate.
SIM_STAT_FOLD = {
    "hitRanged": "hitRanged",
    "spellCrit": "crit", "critRanged": "crit",
    "spellHaste": "haste",
}

PERM = re.compile(
    r"^Equip: ("
    r"Improves your chance|"
    r"Increases your chance to (hit|get a critical|block|dodge|parry)|"
    r"Decreases your chance to Parry|"
    r"Reduces chance to be"
    r")",
    re.I,
)
EFFECT = re.compile(
    r"(^Use:|chance on|when struck|when hit|proc chance|% chance|"
    r"have a chance|has a chance|chance to|"
    r"melee attacks with this weapon deal|melee attacks deal|"
    r"your melee weapon attacks deal|"
    r"anyone who strikes you|every time you block|whenever you block)",
    re.I,
)
ARMOR_PROF = {
    "WARRIOR": {"Cloth", "Leather", "Mail", "Plate", "Shield", "Buckler", "Misc"},
    "PALADIN": {"Cloth", "Leather", "Mail", "Plate", "Shield", "Buckler", "Misc", "Libram"},
    "HUNTER": {"Cloth", "Leather", "Mail", "Misc"},
    "SHAMAN": {"Cloth", "Leather", "Mail", "Shield", "Buckler", "Misc", "Totem"},
    "ROGUE": {"Cloth", "Leather", "Misc"},
    "DRUID": {"Cloth", "Leather", "Misc", "Idol"},
    "PRIEST": {"Cloth", "Misc"},
    "MAGE": {"Cloth", "Misc"},
    "WARLOCK": {"Cloth", "Misc"},
}
ARMOR_SLOTS = {"Head", "Shoulder", "Chest", "Wrist", "Hands", "Waist", "Legs", "Feet"}
CLASS_NAME = {
    "PALADIN": "Paladin", "WARRIOR": "Warrior", "HUNTER": "Hunter",
    "ROGUE": "Rogue", "PRIEST": "Priest", "DRUID": "Druid",
    "SHAMAN": "Shaman", "MAGE": "Mage", "WARLOCK": "Warlock",
}
FLAVOR = re.compile(
    r"conjure|disguise|transforms|mining|skinning|gather from|dirt pile|"
    r"opens? |creates? a |teleport|hearth|portal|look like|drunk|"
    r"detect you|fishing",
    re.I,
)
NUM = r"(\d[\d,]*)"


def n(text):
    return float(text.replace(",", ""))


def specs_of(weights):
    out = []
    for cls in CLASSES:
        for key, row in weights[cls].items():
            if key.startswith("_"):
                continue
            if isinstance(row, dict) and "weights" in row:
                out.append((cls, key, row))
    return out


def _digit_map(path):
    if not path.exists():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    return {k: v for k, v in data.items() if str(k).isdigit()}


def _tip_text(row):
    if isinstance(row, str):
        return row
    if not isinstance(row, dict):
        return ""
    return row.get("tip") or row.get("tooltip") or ""


def _req_level(text):
    m = re.search(r"Requires Level\s*(?:<!--rlvl-->)?\s*(\d+)", text or "")
    return int(m.group(1)) if m else 0


# Crafting ranks in Forever: Journeyman at 10 takes skill to 150, Expert at
# 20 takes it to 225, Artisan at 35 takes it to 300. A skill of 1 is not a
# level gate. Goblin and Gnomish specialization pieces start at 30.
PROFESSION_RANK_LEVEL = ((75, 1), (150, 10), (225, 20), (300, 35))
PROFESSION_SPECIALIZATION = {10542, 10543, 10545}
PROFESSION_SKILL = re.compile(
    r"Requires\s+(?:<a\b[^>]*>)?("
    r"Engineering|Blacksmithing|Leatherworking|Tailoring|Alchemy|Enchanting|"
    r"Mining|Skinning|Herbalism|Jewelcrafting|Inscription|First Aid|Cooking|Fishing"
    r")(?:</a>)?\s*\((\d+)\)",
    re.I,
)


def _profession_skill(text):
    m = PROFESSION_SKILL.search(text or "")
    return int(m.group(2)) if m else 0


def _skill_wear_level(iid, skill):
    if not skill:
        return 0
    level = next((lv for cap, lv in PROFESSION_RANK_LEVEL if skill <= cap), 35)
    if iid in PROFESSION_SPECIALIZATION:
        level = max(level, 30)
    return level


def wear_required_level(iid, item, text):
    """Earliest wearable level: stated level, profession skill, and never below 1."""
    stated = _req_level(text) or int(item.get("rlvl") or 0)
    skill = _profession_skill(text) or _profession_skill(item_tip_blob(iid, item))
    level = max(stated, _skill_wear_level(iid, skill), HUNT_WEAR_LEVEL.get(iid, 0), 1)
    return level if level <= 60 else None


def banned_now(iid, item):
    """True when the current hunt lock keeps this item out of the game."""
    if iid in forever_wear.banned_ids:
        return True
    name = item.get("name") or ""
    if name in forever_wear.unreleased_names:
        return True
    if any(part in name for part in forever_wear.unreleased_parts):
        return True
    src = forever_wear.sources.get(str(iid)) or {}
    if src.get("absentRaid"):
        return True
    quality = item.get("quality")
    if quality == 4 and not name.startswith("Premier "):
        if any(name.startswith(title) for title in forever_wear.epic_titles):
            return True
    if quality == 3 and not name.startswith("Premier "):
        source_type = src.get("sourceType")
        if source_type in (None, "vendor", "unsourced", "unknown"):
            if any(name.startswith(title) for title in forever_wear.rare_titles):
                return True
    return False


def item_tip_blob(iid, item):
    """Every stored Forever tooltip and effect line for this item."""
    key = str(iid)
    parts = [item.get("name") or ""]
    env16 = forever_wear.env16
    tips = forever_wear.tips
    hunt = forever_wear.hunt
    audit = forever_wear.audit
    probe = forever_wear.probe
    if key in env16:
        parts.append(_tip_text(env16[key]))
    if key in tips:
        parts.append(_tip_text(tips[key]))
    if key in hunt:
        parts.append(_tip_text(hunt[key]))
    if iid in audit:
        parts.append(audit[iid])
    if key in probe:
        parts.append(probe[key].get("tooltip") or "")
        parts.append(probe[key].get("name") or "")
    parts.extend(item.get("effects") or [])
    parts.extend(item.get("procs") or [])
    return "\n".join(part for part in parts if part)


def conjured_or_attachment(iid, item):
    """True for a conjured item, a consumable, or something attached onto gear."""
    if item.get("cls") == 0:
        return True
    blob = item_tip_blob(iid, item)
    if ATTACH.search(blob):
        return True
    return False


def page_unavailable(iid):
    """True when the Forever item page says the item is not available to players."""
    row = (forever_wear.pages or {}).get(str(iid)) or {}
    return (
        row.get("status") in {"unavailable", "missing"}
        or row.get("conjured")
        or row.get("deprecated")
        or row.get("unconfirmed")
        or row.get("quest")
    )


def quest_or_unconfirmed(iid, item):
    """True for a quest item, a toy, or a Season of Discovery copy Forever has not confirmed."""
    if iid in REVIEW_DROP:
        return True
    blob = item_tip_blob(iid, item)
    if re.search(r"Quest Item", blob):
        return True
    if "May not be in WoW: Forever" in blob:
        return True
    return False


def forever_wear(iid, item):
    """Forever required level, or None when the item is not a 1-60 Forever piece."""
    name = item.get("name") or ""
    if TEST_NAME.search(name) or "deprecated" in name.lower():
        return None
    if item.get("quality") == 0:
        return None
    if iid in forever_wear.beta:
        return None
    if str(iid) in forever_wear.client_missing:
        return None
    if banned_now(iid, item):
        return None
    if conjured_or_attachment(iid, item):
        return None
    if quest_or_unconfirmed(iid, item):
        return None
    if page_unavailable(iid):
        return None
    fw = DATA / "forever_wowhead"
    env16 = forever_wear.env16
    tips = forever_wear.tips
    hunt = forever_wear.hunt
    audit = forever_wear.audit
    probe = forever_wear.probe
    key = str(iid)
    text = ""
    if key in env16:
        text = _tip_text(env16[key])
    elif key in tips:
        text = _tip_text(tips[key])
    elif key in hunt and (hunt[key].get("status") or "ok") == "ok":
        text = _tip_text(hunt[key])
    elif iid in audit:
        text = audit[iid]
    elif key in probe and probe[key].get("status") == "ok":
        text = probe[key].get("tooltip") or ""
        return wear_required_level(iid, item, text)
    else:
        return None
    return wear_required_level(iid, item, text)


def load_forever_wear():
    fw = DATA / "forever_wowhead"
    forever_wear.beta = {int(x) for x in (json.loads((DATA / "forever_beta_copies.json").read_text(encoding="utf-8")).get("ids") or [])}
    forever_wear.client_missing = set(json.loads((DATA / "client_missing.json").read_text(encoding="utf-8")).get("items") or {})
    absent = json.loads((DATA / "forever_absent.json").read_text(encoding="utf-8"))
    forever_wear.banned_ids = (
        {int(k) for k in (absent.get("items") or {})}
        | HAND_EXCLUDED
        | TEST_ITEMS
        | RUNE_BROKER
        | forever_wear.beta
    )
    forever_wear.unreleased_names = set(absent.get("unreleasedNames") or [])
    forever_wear.unreleased_parts = list(absent.get("unreleasedNameParts") or [])
    forever_wear.epic_titles = tuple(absent.get("season1LockedEpicTitles") or [])
    forever_wear.rare_titles = tuple(absent.get("season1LockedRareTitles") or [])
    forever_wear.sources = json.loads((DATA / "sources.json").read_text(encoding="utf-8"))
    forever_wear.env16 = _digit_map(fw / "refresh_cache_env16.json")
    forever_wear.tips = _digit_map(fw / "tooltips.json")
    forever_wear.hunt = _digit_map(fw / "hunt_tooltips.json")
    forever_wear.probe = json.loads(PROBE.read_text(encoding="utf-8")) if PROBE.exists() else {}
    forever_wear.pages = json.loads(PAGES.read_text(encoding="utf-8")) if PAGES.exists() else {}
    audit = {}
    path = GEN / "Data.ForeverAudit.generated.lua"
    if path.exists():
        text = path.read_text(encoding="utf-8")
        for m in re.finditer(r'\[(\d+)\]=\{status="ok".*?tip="(.*?)"\}', text):
            audit[int(m.group(1))] = m.group(2).encode("utf-8").decode("unicode_escape")
        for m in re.finditer(r'\[(\d+)\]=\{status="missing"', text):
            audit.pop(int(m.group(1)), None)
    forever_wear.audit = audit
    forever_wear.class_locks = load_class_locks()


def catalog_ids():
    pick = re.compile(r"^\s*\{(\d+),")
    by_class = {}
    for cls, name in CLASS_FILE.items():
        ids = set()
        path = GEN / f"Data.{name}.generated.lua"
        for line in path.open(encoding="utf-8"):
            m = pick.match(line)
            if m:
                ids.add(int(m.group(1)))
        by_class[cls] = ids
    return by_class


def effect_lines(item):
    seen = set()
    lines = []
    for line in (item.get("procs") or []) + (item.get("effects") or []):
        text = " ".join((line or "").split())
        if not text or text in seen:
            continue
        seen.add(text)
        if PERM.search(text) and " for " not in text.lower():
            continue
        if EFFECT.search(text):
            lines.append(text)
    return lines


def plain_tip(text):
    text = re.sub(r"<br\s*/?>", "\n", text or "", flags=re.I)
    text = re.sub(r"</t[dh]>", "\n", text, flags=re.I)
    text = re.sub(r"<[^>]+>", "", text)
    return text.replace("&nbsp;", " ").replace("&quot;", '"')


def live_use_lines(text):
    lines = []
    for raw in plain_tip(text).splitlines():
        line = " ".join(raw.split())
        if line.startswith("Use:") or line.startswith("Chance on hit:"):
            lines.append(line)
        elif line.startswith("Equip:") and EFFECT.search(line) and not PERM.search(line):
            lines.append(line)
    return lines


def review_effect_lines(iid, item):
    """Keep the stored effect lines, and take the live Forever line when one exists."""
    stored = effect_lines(item)
    if not stored:
        return []
    key = str(iid)
    tip = ""
    probe = (forever_wear.probe or {}).get(key) or {}
    if probe.get("status") == "ok":
        tip = probe.get("tooltip") or ""
    if not tip:
        env = (forever_wear.env16 or {}).get(key)
        tip = _tip_text(env) if env else ""
    if not tip:
        hunt = (forever_wear.hunt or {}).get(key)
        tip = _tip_text(hunt) if hunt else ""
    if not tip:
        stored_tip = (forever_wear.tips or {}).get(key)
        tip = _tip_text(stored_tip) if stored_tip else ""
    live = live_use_lines(tip)
    if not live:
        return stored
    kept = [
        line for line in stored
        if not line.startswith("Use:")
        and not line.startswith("Chance on hit:")
        and not (line.startswith("Equip:") and EFFECT.search(line))
    ]
    return live + kept


def cooldown_seconds(low):
    m = re.search(r"\(([^)]*cooldown)\)", low)
    text = m.group(1) if m else ""
    if not text:
        m = re.search(r"((?:\d+\s*(?:hour|min|sec|[hms])(?:\s*,\s*)?)+cooldown)", low)
        text = m.group(1) if m else ""
    if not text:
        m = re.search(r"(?:once every|more than once every) (\d+)\s*(hour|min|sec|[hms])", low)
        if m:
            text = m.group(0)
    if not text:
        return None
    text = re.sub(r"\d+\s*ms\b", "", text)
    total = 0.0
    for amount, unit in re.findall(r"(\d+)\s*(hour|min|sec|h|m|s)\b", text):
        total += n(amount) * {"hour": 3600, "h": 3600, "min": 60, "m": 60, "sec": 1, "s": 1}[unit]
    # A 10 ms or 100 ms lock is not a real internal cooldown.
    if total and total < 1:
        return None
    return total or None


def duration_seconds(low):
    """Longest stated duration. A 2 sec stun does not replace a 20 sec buff.

    Decimals count: Ragged John's Cup lasts 2.1 min.
    """
    found = []
    for amount, unit in re.findall(
        r"(?:for|lasts(?: for)?|for the next) (\d+(?:\.\d+)?)\s*(sec|min)",
        low,
    ):
        found.append(n(amount) * (60 if unit == "min" else 1))
    return max(found) if found else None


def stated_chance(low):
    # The sentence is the general rate. A parenthetical Proc chance is often
    # the creature or area bonus: Hand of Justice prints 1% (3% against Dwarves),
    # Uther's Strength 2% (4% in Wasteland and Haunted areas). Hand of Justice
    # is then scored at 3%.
    m = re.search(r"(\d+(?:\.\d+)?)%\s*chance", low)
    if m:
        return n(m.group(1)) / 100.0
    m = re.search(r"proc chance:\s*(\d+(?:\.\d+)?)%", low)
    if m:
        return n(m.group(1)) / 100.0
    return None


# Level 60 is one raid boss. 6 min 30 sec lets a 2 minute cooldown fire
# four times: at the pull, and again at 2:00, 4:00, and 6:00.
RAID_SECONDS = 390.0


def fight_seconds(band):
    return RAID_SECONDS if band == 60 else 45.0


def raid_casts(cd, band):
    """How many times a cooldown can be used in one level-60 fight."""
    if band != 60 or not cd or cd <= 0:
        return None
    return 1 + int((RAID_SECONDS - 1) // cd)


def uses_per_minute(cd, band):
    casts = raid_casts(cd, band)
    if casts:
        return casts * 60.0 / RAID_SECONDS
    return 60.0 / max(cd or fight_seconds(band), 1.0)


def aoe_targets(low, band):
    """Score the effect on the target being fought.

    Three nearby enemies made a chance-on-hit area proc worth more than the
    weapon. A nearest ally, a cone, or one extra jump still counts two.
    Damage already split across targets stays the printed total.
    """
    if band == 60 or "split between" in low or "in front of the target" in low:
        return 1.0
    if re.search(
        r"all nearby|nearby enemies|nearby targets|8 yard radius|any enemy in an 8 yard|"
        r"all targets around|targets around you",
        low,
    ):
        return 1.0
    extra = re.search(r"up to (\d+) additional", low)
    if extra:
        return 1.0 + n(extra.group(1))
    jump = re.search(r"jumping to (\d+) additional", low)
    if jump and "reduces the damage by 50%" in low:
        # The jump deals half. One jump is 1.5 targets, not 2.
        return 1.0 + 0.5 * n(jump.group(1))
    capped = re.search(r"up to (\d+) targets", low)
    if capped:
        return min(3.0, n(capped.group(1)))
    if re.search(
        r"nearest ally|additional nearby|jumping to 1 additional|"
        r"in front of you|in front of the caster|cone in front|enemies in front",
        low,
    ):
        return 2.0
    return 1.0


def on_use_uptime(dur, cd, band):
    dur = dur or 20.0
    casts = raid_casts(cd, band)
    if casts:
        return min(1.0, casts * dur / RAID_SECONDS)
    if cd and cd > 0:
        return min(1.0, dur / cd)
    return min(1.0, dur / fight_seconds(band))


def proc_uptime(chance, dur, speed, band, spec="", item=None, low="", cls=""):
    dur = dur or 10.0
    # Same rate as the damage procs: measured PPM, and the wait after an
    # internal cooldown. A missing chance used to stay at one a minute even
    # when Forever had measured the item.
    rate = proc_rate(low, chance, speed, spec, item, cls)
    if known_proc_rate(item, chance):
        return min(0.85, 1.0 - math.exp(-rate * dur / 60.0)), rate
    return min(0.85, rate * dur / 60.0), rate


WAND_CLASSES = {"PRIEST", "MAGE", "WARLOCK"}
# Specs whose damage is spells or healing. An attack proc that deals
# spell-school damage uses spell power for these. A melee spec uses the
# weapon-damage weight of the attacks that fire the proc.
SPELL_SPECS = {
    ("PRIEST", "holy"), ("PRIEST", "discipline"), ("PRIEST", "shadow"),
    ("MAGE", "frost"), ("MAGE", "fire"), ("MAGE", "arcane"),
    ("MAGE", "battlemage_frost"), ("MAGE", "battlemage_fire"), ("MAGE", "battlemage_arcane"),
    ("WARLOCK", "affliction"), ("WARLOCK", "demonology"), ("WARLOCK", "destruction"),
    ("DRUID", "balance"), ("DRUID", "restoration"),
    ("SHAMAN", "elemental"), ("SHAMAN", "restoration"),
    ("PALADIN", "holy"), ("PALADIN", "shockadin"),
}
MELEE_SLOTS = {"MainHand", "OneHand", "TwoHand", "OffHand"}
RANGED_KINDS = {"Bow", "Gun", "Crossbow", "Thrown"}
# Forever: rogues, fury, and hunters can dual wield. A trinket melee proc
# fires on both weapons. Enhancement cannot dual wield.
DUAL_WIELD_SPECS = {
    ("WARRIOR", "fury"),
    ("ROGUE", "assassination"), ("ROGUE", "combat"), ("ROGUE", "subtlety"),
    ("HUNTER", "beast_mastery"), ("HUNTER", "marksmanship"), ("HUNTER", "survival"),
}


def dps_weight(row, slot):
    if slot == "Ranged":
        return float(row.get("dpsWeightRanged") or 0.0)
    return float(row.get("dpsWeight") or 0.0)


def item_attack(item):
    kind = item.get("kind") or ""
    slot = item.get("slot") or ""
    if kind == "Wand":
        return "wand"
    if slot in {"Ranged", "Thrown"} or kind in RANGED_KINDS:
        return "ranged"
    if slot in MELEE_SLOTS:
        return "melee"
    return None


def proc_trigger(low, item):
    """What has to happen for this line to fire."""
    if low.startswith("use:"):
        return "use"
    if (
        "when struck" in low
        or re.search(r"\bwhen hit\b", low)
        or "anyone who strikes you" in low
        or "strikes you with a melee" in low
    ):
        return "struck"
    spell = bool(re.search(
        r"harmful spell|damaging spell|spellcast|spell cast|healing spell|"
        r"successful spellcast|your \w+ spells|landing a damaging spell",
        low,
    ))
    attack = bool(re.search(
        r"chance on hit|melee and ranged|melee or ranged|ranged attack|"
        r"melee attack|successful melee|each attack|your attacks|"
        r"harmful spell or attack|abilities or spells",
        low,
    ))
    if spell and attack:
        return "spell_or_attack"
    if spell:
        return "spell"
    if re.search(r"melee and ranged|melee or ranged", low):
        return "both"
    if re.search(r"ranged attack", low):
        return "ranged"
    if re.search(r"melee attack|successful melee|melee hit|melee weapon attack", low):
        return "melee"
    if "dealing damage" in low:
        return "spell_or_attack"
    if "chance on hit" in low or "each attack" in low or "% chance" in low:
        return item_attack(item) or "both"
    return "other"


def caster_swings(cls, spec):
    return cls == "MAGE" and str(spec).startswith("battlemage")


def spec_fires_attacks(row, cls, spec, trigger):
    """Whether this spec's combat includes the attacks that fire the proc.

    Cat and Bear melee hits count. A Balance or Restoration druid, and an
    Elemental or Restoration shaman, cast spells and do not fire a proc
    that needs a melee or ranged attack.
    """
    if cls == "HUNTER" and spec in {"beast_mastery", "marksmanship"} and trigger == "melee":
        return False
    if trigger in {"use", "struck", "spell", "spell_or_attack", "other"}:
        return True
    if attack_weight(row, cls, spec, trigger):
        return True
    if cls in WAND_CLASSES and trigger in {"wand", "spell_or_attack"}:
        return True
    # A trinket line that says melee and ranged is physical. A wand shot
    # does not fire it for a spell caster.
    if cls in WAND_CLASSES and trigger == "both" and not caster_swings(cls, spec):
        return False
    if caster_swings(cls, spec) and trigger in {"melee", "both", "spell_or_attack"}:
        return True
    return False


def attack_weight(row, cls, spec, trigger):
    """Damage weight of the attacks that can fire this proc for this spec."""
    melee = float(row.get("dpsWeight") or 0.0)
    ranged = float(row.get("dpsWeightRanged") or 0.0)
    hunter_ranged = cls == "HUNTER" and spec in {"beast_mastery", "marksmanship"}
    if trigger == "wand":
        return ranged if cls in WAND_CLASSES else 0.0
    if trigger == "ranged":
        return ranged if cls == "HUNTER" else 0.0
    if trigger == "melee":
        if cls == "HUNTER" and spec in {"beast_mastery", "marksmanship"}:
            return 0.0
        if cls in WAND_CLASSES and not caster_swings(cls, spec):
            return 0.0
        return melee
    if trigger == "both":
        if hunter_ranged:
            return ranged
        if caster_swings(cls, spec):
            return melee
        if cls in WAND_CLASSES:
            return 0.0
        if spec == "survival":
            return max(melee, ranged)
        return melee
    if trigger == "spell_or_attack":
        if hunter_ranged:
            return ranged
        if cls in WAND_CLASSES:
            return ranged
        if spec == "survival":
            return max(melee, ranged)
        return melee
    if trigger == "spell":
        return 0.0
    return dps_weight(row, "")


def damage_weight(row, slot, school, cls="", spec="", trigger="other"):
    """A spell-cast proc uses spell power. An attack proc uses the weapon
    damage of the attacks that fire it. A caster prices spell-school attack
    damage with spell power. Retribution and the other melee specs use
    melee weapon damage, even when the proc deals Fire or Shadow damage."""
    sp = float((row.get("weights") or {}).get("sp") or 0.0)
    if trigger == "spell":
        return sp
    if trigger in {"use", "struck", "other"}:
        # A Use blast is a spell, not a weapon swing. A caster prices it
        # with spell power even when the line names no school.
        if trigger == "use" and (cls, spec) in SPELL_SPECS and (cls, spec) not in HEALER_SPECS:
            return sp
        dw = dps_weight(row, slot)
        if dw:
            return dw
        if school and school != "physical":
            return sp
        return 0.0
    if not spec_fires_attacks(row, cls, spec, trigger):
        return 0.0
    if (
        school and school != "physical" and sp > 0
        and (cls, spec) in SPELL_SPECS
    ):
        if trigger == "melee" and cls in WAND_CLASSES and not caster_swings(cls, spec):
            return 0.0
        if trigger == "ranged" and cls != "HUNTER":
            return 0.0
        if trigger == "wand" and cls not in WAND_CLASSES:
            return 0.0
        return sp
    return attack_weight(row, cls, spec, trigger)


def line_states_spell(low):
    return bool(re.search(
        r"\bspells?\b|spellcast|spell cast|harmful spell|damaging spell|healing spell",
        low,
    ))


def spell_caster_skips_physical(cls, spec, low, trigger, item):
    """A spell caster scores a physical attack line only when it states a spell.

    Melee and ranged attacks are physical. A wand's own chance on hit is the
    shot that priest, mage, or warlock fires, so that line still scores.
    """
    if (cls, spec) not in SPELL_CASTER_SPECS:
        return False
    if line_states_spell(low):
        return False
    if trigger == "wand" or (item or {}).get("kind") == "Wand":
        return False
    if trigger in {"melee", "ranged", "both"}:
        return True
    if "chance on hit" in low or "chance on melee" in low:
        return True
    return False


def trigger_zero(cls, spec, trigger, row=None):
    if trigger == "melee" and cls == "HUNTER" and spec in {"beast_mastery", "marksmanship"}:
        return "Beast Mastery and Marksmanship use the ranged weapon, so a melee proc adds nothing"
    if trigger == "melee" and cls in WAND_CLASSES and not caster_swings(cls, spec):
        return "this spec does not swing this weapon, and a chance on hit fires on melee hits"
    if trigger == "wand" and cls not in WAND_CLASSES:
        return "this spec does not shoot a wand"
    if trigger == "ranged" and cls != "HUNTER":
        return "this spec does not shoot a bow, gun, or crossbow"
    if (
        row is not None
        and trigger in {"melee", "both", "spell_or_attack"}
        and not spec_fires_attacks(row, cls, spec, trigger)
    ):
        return "this spec does not melee or shoot, and the proc does not fire on spell casts"
    return None


def stat_points(amount, uptime, weights, key):
    return amount * uptime * float(weights.get(key) or 0.0)


def key_word(key):
    return {"str": "strength", "agi": "agility", "sta": "stamina", "int": "intellect", "spi": "spirit"}[key]


STAT_LABEL = {
    "ap": "Attack power", "str": "Strength", "agi": "Agility", "sta": "Stamina",
    "int": "Intellect", "spi": "Spirit", "armor": "Armor", "defense": "Defense",
    "sp": "Spell power", "heal": "Healing", "crit": "Critical strike",
    "haste": "Attack speed", "parry": "Parry", "dodge": "Dodge", "mp5": "Mana per 5",
    "hit": "Hit", "spellHit": "Spell hit",
}
TANK_SPECS = {"protection", "enhancement_tank", "bear"}
SCHOOLS = ("holyfire", "holystorm", "shadowflame", "arcane", "fire", "frost", "nature", "shadow", "holy", "physical")


def avg_range(a, b=None):
    a = n(a)
    return (a + n(b)) / 2.0 if b else a


def damage_amount(low):
    """Full damage of one proc or use. A tick line is tick times the tick count."""
    school = None
    for name in SCHOOLS:
        if re.search(r"\b" + name + r"\b", low):
            school = {"holyfire": "holy", "holystorm": "holy", "shadowflame": "shadow"}.get(name, name)
            break
    # Forever often puts the duration after a clause: "every 2 sec to all
    # enemies ... for 10 sec", or "Lasts for 10 sec" in the next sentence.
    tick = re.search(
        NUM + r"(?:\s*to\s*" + NUM + r")?\s*(?:additional\s+)?"
        r"(?:total\s+)?(?:(?:arcane|fire|frost|nature|shadow|holy|holyfire|holystorm|shadowflame|physical)(?:\s+or\s+(?:arcane|fire|frost|nature|shadow|holy|holyfire|holystorm|shadowflame|physical))?\s+)?damage"
        r" every (\d+) sec\b",
        low,
    )
    over = re.search(
        NUM + r"(?:\s*to\s*" + NUM + r")?\s*(?:additional\s+)?"
        r"(?:total\s+)?(?:(?:arcane|fire|frost|nature|shadow|holy|holyfire|holystorm|shadowflame|physical)(?:\s+or\s+(?:arcane|fire|frost|nature|shadow|holy|holyfire|holystorm|shadowflame|physical))?\s+)?damage"
        r" over (\d+) (sec|min)",
        low,
    )
    direct = re.search(
        NUM + r"(?:\s*to\s*" + NUM + r")?\s*(?:additional\s+)?"
        r"(?:total\s+)?(?:(?:arcane|fire|frost|nature|shadow|holy|holyfire|holystorm|shadowflame|physical)(?:\s+or\s+(?:arcane|fire|frost|nature|shadow|holy|holyfire|holystorm|shadowflame|physical))?\s+)?damage",
        low,
    )
    tick_amt = None
    tick_each = None
    if tick:
        tick_each = avg_range(tick.group(1), tick.group(2))
        every = max(n(tick.group(3)), 1.0)
        dur = duration_seconds(low) or every
        tick_amt = tick_each * max(1.0, dur / every)
    over_amt = avg_range(over.group(1), over.group(2)) if over else None
    direct_amt = None
    # "Heals wielder of 78 damage" is healing. "but deals 100 to 500 damage"
    # on Skull of Impending Doom is damage to the wearer.
    self_harm = bool(re.search(
        r"heals? (?:the )?wielder|but deals .{0,40}damage|damage to you\b|"
        r"deal \d+ nature damage to you",
        low,
    )) and "to you or your current target" not in low
    if self_harm:
        tick_amt = None
        over_amt = None
    if (
        direct
        and not self_harm
        and "restores" not in low
        and "absorb" not in low
        and "protects you from" not in low
    ):
        direct_amt = avg_range(direct.group(1), direct.group(2))
        if "to you or your current target" in low:
            # Half the procs hit the wearer.
            direct_amt *= 0.5
    pair = re.search(
        NUM + r" (?:arcane|fire|frost|nature|shadow|holy|physical) and "
        + NUM + r" (?:arcane|fire|frost|nature|shadow|holy|physical) damage",
        low,
    )
    if pair:
        # "42 Fire and 14 Frost damage" is both schools.
        direct_amt = n(pair.group(1)) + n(pair.group(2))
    later = re.search(
        r"after \d+ sec.{0,48}additional " + NUM + r"(?:\s*to\s*" + NUM + r")?"
        r"(?:\s+(?:arcane|fire|frost|nature|shadow|holy|physical))? damage",
        low,
    )
    later_amt = avg_range(later.group(1), later.group(2)) if later else None
    # "231 to 293 Fire damage and an additional 60 damage over 6 sec" is both hits.
    if direct_amt and over_amt and "additional" in low and direct_amt != over_amt:
        total = direct_amt + over_amt
        if later_amt:
            total += later_amt
        return total, school
    if direct_amt and tick_amt and "additional" in low and direct_amt != tick_amt:
        return direct_amt + tick_amt, school
    # "causing 150 Shadow damage and dealing 34 damage every 2 sec" is both hits.
    # A tick line whose only damage number is the tick itself stays the tick total.
    if direct_amt and tick_amt and tick_each and abs(direct_amt - tick_each) > 0.01:
        return direct_amt + tick_amt, school
    if tick_amt:
        return tick_amt, school
    if over_amt:
        return over_amt, school
    if direct_amt and later_amt:
        return direct_amt + later_amt, school
    if direct_amt:
        return direct_amt, school
    lost = re.search(
        r"loses " + NUM + r" health(?: and mana)? every (\d+) sec for (\d+) sec",
        low,
    )
    if lost:
        ticks = max(1.0, n(lost.group(3)) / max(n(lost.group(2)), 1.0))
        return n(lost.group(1)) * ticks, "physical"
    leech = re.search(
        r"leeching " + NUM + r" health every (\d+) sec for (\d+) sec",
        low,
    )
    if leech:
        ticks = max(1.0, n(leech.group(3)) / max(n(leech.group(2)), 1.0))
        return n(leech.group(1)) * ticks, "physical"
    if self_harm:
        # "Heals wielder of 78 damage over 12 sec" and "but deals 100 to 500
        # damage" are not damage the wearer deals.
        return None, school
    return None, school


def spell_heal_amounts(low):
    """Healing and spell damage on a buff line. Both halves are kept."""
    heal = None
    sp = None
    combined = re.search(
        r"damage and healing(?: done)?(?: by magical spells and effects)? by up to " + NUM,
        low,
    )
    if combined:
        amount = n(combined.group(1))
        return amount, amount
    m = re.search(
        r"healing(?: done)?(?: by (?:spells|magical spells)(?: and effects)?)?(?: by)? up to " + NUM,
        low,
    )
    if not m:
        m = re.search(r"your healing by up to " + NUM, low)
    if m:
        heal = n(m.group(1))
    m = re.search(
        r"(?:spell damage|damage done by spells|damage done by up to)(?: done)?(?: by)?(?: up to )?" + NUM,
        low,
    )
    if not m:
        m = re.search(r"your spell damage by up to " + NUM, low)
    if not m:
        m = re.search(r"damage done by up to " + NUM, low)
    if m:
        sp = n(m.group(1))
    return heal, sp


def target_armor_line(low):
    return bool(re.search(
        r"armor of (?:the )?target|decrease the armor|lowering (?:the |target's |it by)|"
        r"reduc(?:e|es|ing) (?:the |an enemy's |targets? )?armor|"
        r"lowers? (?:their |the target's |target's )?armor|"
        r"punctur\w* target's armor|"
        r"ignore " + NUM + r" of your enemies' armor",
        low,
    ))


# Heart of Wyrmthalak has no stated chance. Henrik, 30 Dec 2026: it procs
# on average 4 times a minute.
ITEM_PPM = {22321: 4.0}
MEASURED_PPM = {}
HEALER_SPECS = {
    ("PALADIN", "holy"),
    ("PRIEST", "holy"), ("PRIEST", "discipline"),
    ("DRUID", "restoration"),
    ("SHAMAN", "restoration"),
}
# Spell casters who do not make physical melee or physical ranged attacks.
# Battle Mage and Shockadin swing, so they stay off this set.
SPELL_CASTER_SPECS = HEALER_SPECS | {
    ("PRIEST", "shadow"),
    ("MAGE", "frost"), ("MAGE", "fire"), ("MAGE", "arcane"),
    ("WARLOCK", "affliction"), ("WARLOCK", "demonology"), ("WARLOCK", "destruction"),
    ("DRUID", "balance"),
    ("SHAMAN", "elemental"),
}
# Highborne Research Tablet, Henrik 1 Jan 2027: 2 procs a minute, 69 to 81
# Arcane. A physical damage dealer scores it on the same scale as Heart of
# Wyrmthalak. Heart is 140 damage at 4 procs a minute and scores 70, so the
# tablet scores 18.75. The raw weapon weight put hunters at 51.62 and rogues
# at 55.31.
TABLET_PHYSICAL = 18.75
# Henrik, 2 Jan 2027: 18.75 ranked it too high. Every spec scores it at most
# 10 at every level.
TABLET_CAP = 10.0
# Bolt's Charged Eyeball, Henrik 2 Jan 2027: every spec scores it at most 10
# at every level.
BOLT_EYEBALL_CAP = 10.0
# Gloves of Holy Might, Henrik 1 Jan 2027: at level 60 a spec whose effect
# score is above 10 scores that effect at 10. The 1-59 score stays.
HOLY_MIGHT_60_CAP = 10.0
# Henrik, 1 Jan 2027. A score already at or under the cap stays.
RED_WHELP_CAP = 10.0
MANA_WAND_CAP = 30.0
HELM_OF_FIRE_CAP = 10.0
MINDTAP_CAP = 10.0
DRAGON_LORD_TANK_CAP = 10.0
DRAGON_LORD_TANKS = {
    ("PALADIN", "protection"),
    ("SHAMAN", "enhancement_tank"),
    ("DRUID", "bear"),
}
# Heart of Wyrmthalak, Henrik 30 Dec 2026: a physical damage dealer scores 70.
# Protection paladin, Henrik 31 Dec 2026: 9.33, the un-doubled score.
# Other tanks keep the score from their weapon damage weight.
# Healers and spell casters get nothing.
# Battle Mage and Shockadin swing, and they stay on 9.33.
HEART_PROT_PALADIN = 9.33
# Ironfoe, Henrik 1 Jan 2027: Protection warrior prices the extra attacks
# at 40, both bands, because the weapon is worn from 55. Enhancement tank
# uses the Enhancement price, 20.12. Other tanks keep the score from their
# weapon damage weight.
IRONFOE_TANK = {
    ("WARRIOR", "protection"): 40.0,
    ("SHAMAN", "enhancement_tank"): 20.12,
}
# Rumination: 8% of swings miss, and half of those misses strike again.
MISS_CHANCE = 0.08
# A demon-only proc is real, and most fights are not against demons.
DEMON_SHARE = 0.25
HEART_PHYSICAL_DPS = {
    ("PALADIN", "retribution"),
    ("WARRIOR", "arms"), ("WARRIOR", "fury"),
    ("HUNTER", "beast_mastery"), ("HUNTER", "marksmanship"), ("HUNTER", "survival"),
    ("ROGUE", "combat"), ("ROGUE", "assassination"), ("ROGUE", "subtlety"),
    ("DRUID", "feral"),
    ("SHAMAN", "enhancement"),
}
# Damage while the helper is up, and how long it stays. Classic measures.
# Mechanical Dragonling about 18 DPS, Mithril about 38, Arcanite about 60.
# Battle Chicken about 1,500 damage over 1.5 min.
SUMMON_DPS = {
    4396: (18.21, 60.0),
    10576: (38.3, 60.0),
    10725: (16.7, 90.0),
    16022: (60.0, 60.0),
}


def load_measured_ppm():
    path = DATA / "effect_review_ppm.json"
    if not path.exists():
        return
    raw = json.loads(path.read_text(encoding="utf-8")).get("ppm") or {}
    MEASURED_PPM.clear()
    for key, value in raw.items():
        MEASURED_PPM[int(key)] = float(value)
    MEASURED_PPM.update(ITEM_PPM)


def hits_per_minute(low, speed, trigger, cls="", spec="", item=None):
    if trigger == "spell":
        return 20.0
    if trigger in {"spell_or_attack", "both"}:
        return 24.0
    if "when struck" in low or "when hit" in low:
        return None
    hits = 60.0 / (speed or 2.6)
    slot = (item or {}).get("slot") or ""
    # A weapon proc fires on that weapon. A trinket or armor melee proc
    # fires on every melee hit, including the off-hand.
    if trigger == "melee" and slot not in MELEE_SLOTS and (cls, spec) in DUAL_WIELD_SPECS:
        hits += 60.0 / (speed or 2.6)
    return hits


def icd_rate_cap(cd):
    if cd and cd >= 1.0:
        return 60.0 / cd
    return None


# Bigger Rock to the Face rolls on white swings only. Forever measured 2.0 PPM
# in Cat Form and Dire Bear Form, and 1.5 PPM for everyone else.
FERAL_PPM = {279480: 2.0}
# Forever measured these chances. The tooltip percent is the boosted rate,
# or a stale sentence.
MEASURED_CHANCE = {
    7284: 0.10,   # Red Whelp Gloves: tooltip 5%, logs 10%
    11684: 0.03,  # Ironfoe: tooltip 6% is the Orc rate
    11815: 0.03,  # Hand of Justice: Henrik, 30 Dec 2026, score the 3%
}


def proc_rate(low, chance, speed, spec, item=None, cls=""):
    iid = int((item or {}).get("id") or 0)
    unstated = MEASURED_PPM.get(iid) or ITEM_PPM.get(iid, 2.0)
    if spec in {"bear", "feral"} and iid in FERAL_PPM:
        unstated = FERAL_PPM[iid]
    if iid in MEASURED_CHANCE:
        chance = MEASURED_CHANCE[iid]
    cd = cooldown_seconds(low)
    cap = icd_rate_cap(cd)
    trigger = proc_trigger(low, item or {})
    struck_line = (
        "when struck" in low or "when hit" in low
        or "anyone who strikes you" in low or "strikes you with a melee" in low
    )
    every_swing = bool(re.search(
        r"melee attacks with this weapon deal|your melee weapon attacks deal|"
        r"melee attacks deal \d",
        low,
    )) and "additional" not in low and "frozen" not in low
    if struck_line:
        struck = 30.0 if spec in TANK_SPECS else 8.0
        # No chance on the line: every hit taken. Two procs a minute is the
        # fallback for a chance-on-hit with no stated chance, not for this.
        rate = (chance * struck) if chance else struck
    elif every_swing:
        rate = 60.0 / (speed or 2.6)
    elif chance:
        rate = chance * hits_per_minute(low, speed, trigger, cls, spec, item)
    else:
        rate = unstated
    # An internal cooldown is the cooldown plus the wait for the next proc,
    # not 60/cooldown on its own.
    if cd and cd >= 1.0 and rate > 0:
        rate = 60.0 / (cd + 60.0 / rate)
    # Gloves of Holy Might, Henrik 1 Jan 2027: reported proc issues.
    # Score at most one proc a minute.
    if iid == 867 and rate > 1.0:
        rate = 1.0
    return rate


def known_proc_rate(item, chance):
    """True when the tooltip or a Forever measurement gives the proc rate."""
    iid = int((item or {}).get("id") or 0)
    return bool(chance) or iid in MEASURED_PPM or iid in ITEM_PPM or iid in FERAL_PPM


def refresh_factor(rate, dur):
    """A proc that refreshes itself does not add a full second copy.

    Instant damage has no duration, so this is not applied there. The factor
    is the real uptime divided by the naive procs-times-duration uptime.
    """
    if not rate or not dur or dur <= 0:
        return 1.0
    naive = rate * dur / 60.0
    if naive <= 0:
        return 1.0
    return (1.0 - math.exp(-naive)) / naive


def heal_rate_points(amount, per_minute, weights):
    """Healing per second, priced as health per 5 seconds."""
    hp5 = (amount * per_minute / 60.0) * 5.0
    return hp5 * float(weights.get("hp5") or 0.0)


def mana_rate_points(amount, per_minute, weights):
    """Restored mana per second, priced as mana per 5 seconds."""
    mp5 = (amount * per_minute / 60.0) * 5.0
    return mp5 * float(weights.get("mp5") or 0.0)


def proc_damage_weight(row, slot, school, cls, spec, trigger):
    """Hunt points for one point of proc damage a second.

    An attack proc uses that spec's weapon damage weight. A spell-cast
    proc uses spell power. A healer gets nothing from a damage proc.
    """
    if (cls, spec) in HEALER_SPECS:
        return 0.0
    return damage_weight(row, slot, school, cls, spec, trigger)


def buff_uptime(low, on_use, chance, dur, speed, band, spec, cd, item=None, cls=""):
    if on_use:
        return on_use_uptime(dur, cd, band)
    rate = proc_rate(low, chance, speed, spec, item, cls)
    window = dur or 10.0
    if known_proc_rate(item, chance):
        # A buff that can proc again refreshes. Unknown rates stay on the old uptime.
        return min(0.85, 1.0 - math.exp(-rate * window / 60.0))
    return min(0.85, rate * window / 60.0)


def capped_effect(iid, cls, spec, total):
    """Apply the named effect caps. A score already at or under the cap stays."""
    if total <= 0:
        return total
    if iid == 7284 and total > RED_WHELP_CAP:
        return RED_WHELP_CAP
    if iid == 13143 and cls == "WARRIOR" and spec == "protection":
        return 0.0
    if iid == 13143 and (cls, spec) in DRAGON_LORD_TANKS and total > DRAGON_LORD_TANK_CAP:
        return DRAGON_LORD_TANK_CAP
    if iid == 18483 and total > MANA_WAND_CAP:
        return MANA_WAND_CAP
    if iid == 8348 and total > HELM_OF_FIRE_CAP:
        return HELM_OF_FIRE_CAP
    if iid == 18371 and total > MINDTAP_CAP:
        return MINDTAP_CAP
    if iid == 260205 and total > TABLET_CAP:
        return TABLET_CAP
    if iid == 280032 and total > BOLT_EYEBALL_CAP:
        return BOLT_EYEBALL_CAP
    return total


def estimate_line(line, item, row, band, spec="", cls=""):
    """Addon points for one effect line. Timed stats use uptime."""
    low = line.lower()
    weights = row["weights"]
    slot = item.get("slot") or ""
    speed = item.get("speed") or (3.4 if slot == "TwoHand" else 2.6)
    on_use = low.startswith("use:")
    cd = cooldown_seconds(low)
    dur = duration_seconds(low)
    chance = stated_chance(low)
    trigger = proc_trigger(low, item)
    zeros = []
    total = 0.0
    if spell_caster_skips_physical(cls, spec, low, trigger, item):
        return 0.0, "melee and ranged attacks are physical, and this line states no spell"
    blocked = trigger_zero(cls, spec, trigger, row)

    if re.match(r"use:\s*use\b", low):
        return 0.0, "quest script, not a combat effect"
    if re.match(r"\(\d+\) set:", low):
        return 0.0, "set bonus, scored with the set, not on this piece alone"
    if "remain seated" in low or "while drinking" in low:
        return 0.0, "a drink is not a combat effect"
    if re.search(r"party members?|party member's", low) and not re.search(r"\byou and\b|\byourself\b", low):
        return 0.0, "party buff, not scored on this character alone"
    if re.search(r"summon|activate|fight for you|tracking hound|control of a mechanical|battle chicken", low):
        helper = SUMMON_DPS.get(int(item.get("id") or 0))
        if helper:
            if (cls, spec) in HEALER_SPECS:
                return 0.0, "a healer gets no damage from a summoned helper"
            dps, dur = helper
            cd = cooldown_seconds(low) or 3600.0
            dw = proc_damage_weight(row, item.get("slot") or "", "physical", cls, spec, "use")
            if not dw:
                return 0.0, "this spec does not fire this proc"
            return dps * dur / cd * dw, ""
    if FLAVOR.search(low) and not re.search(r"damage|heal|attack power|spell", low):
        return 0.0, "no combat effect"
    if re.search(r"summons? and dismisses|rideable|summons? a mount", low):
        return 0.0, "summons a mount, no combat value"

    stun_only = bool(re.search(r"\bstun", low)) and not re.search(
        r"damage|heal|attack power|strength|armor|spell", low
    )
    if stun_only:
        return 0.0, "stun, bosses and most elites are immune"

    dmg, school = damage_amount(low)
    creature_only = bool(re.search(
        r"(?:attacks|casts|hits) against (?:demons|elves|undead|furbolg|swine|murlocs?)|"
        r"against (?:demons|elves|furbolg|swine|murlocs?) have a chance|"
        r"spell casts against demons",
        low,
    ))
    if int(item.get("id") or 0) == 22678:
        dmg = None
    if re.search(r"every time you block|whenever you block", low):
        zeros.append("block damage is not priced without a block rate")
        dmg = None
    if "against frozen" in low or "anyone who strikes you" in low or (
        "deal an additional" in low and "chance on hit" not in low and "chance on melee" not in low
    ):
        # Every-swing, frozen, and struck lines are scored below.
        # A chance on hit that deals additional damage stays on this path.
        dmg = None
    demon_only = bool(re.search(r"against demons", low))
    if dmg and creature_only and not demon_only:
        zeros.append("the bonus is limited to a creature type")
        dmg = None
    elif dmg and not demon_only and re.search(r"against elves|to elves|wolves and worgen|times as much damage to", low):
        zeros.append("the extra damage against that creature type is not scored")
    if dmg:
        long_dot = re.search(r"additional " + NUM + r" damage over (\d+) (sec|min)", low)
        if long_dot:
            dot_dur = n(long_dot.group(2)) * (60.0 if long_dot.group(3) == "min" else 1.0)
            if dot_dur > fight_seconds(band):
                # A 1-59 fight is 45 seconds. A 60-second disease does not
                # finish before that fight ends. A raid fight is 6 minutes 30 seconds.
                dot_amt = n(long_dot.group(1))
                dmg = (dmg - dot_amt) + dot_amt * fight_seconds(band) / dot_dur
        dmg *= aoe_targets(low, band)
        dw = proc_damage_weight(row, slot, school or "physical", cls, spec, trigger)
        if on_use:
            rate = uses_per_minute(cd, band)
        else:
            rate = proc_rate(low, chance, speed, spec, item, cls)
        dot = re.search(r"every \d+ sec", low) and duration_seconds(low)
        if dot and not on_use and known_proc_rate(item, chance):
            dmg *= refresh_factor(rate, duration_seconds(low))
        if blocked and trigger in {"melee", "wand", "ranged", "both"}:
            zeros.append(blocked)
        elif not spec_fires_attacks(row, cls, spec, trigger) and trigger in {"melee", "wand", "ranged", "both", "spell_or_attack"}:
            zeros.append(blocked or "this spec does not fire this proc")
        elif dw:
            share = DEMON_SHARE if demon_only else 1.0
            total += (dmg * rate / 60.0) * dw * share
        elif (cls, spec) in HEALER_SPECS:
            zeros.append("a healer gets no points from a damage proc")
        else:
            zeros.append("this spec does not fire this proc")

    spin = re.search(r"weapon damage plus " + NUM, low)
    if spin and "every" in low and dur:
        every = re.search(r"every (\d+) sec", low)
        ticks = max(1.0, (dur / max(n(every.group(1)), 1.0))) if every else 3.0
        swing = (item.get("dps") or 0) * speed
        if swing <= 0:
            swing = (60 if band == 60 else 30) * 1.05 * speed
        # The spin replaces the wearer's own swings for its duration.
        dealt = ticks * (swing + n(spin.group(1)))
        ordinary = (dur / max(speed, 0.1)) * swing
        gain = max(0.0, dealt - ordinary) * aoe_targets(low, band)
        rate = proc_rate(low, chance, speed, spec, item, cls)
        dw = proc_damage_weight(row, slot, "physical", cls, spec, trigger)
        if dw and spec_fires_attacks(row, cls, spec, trigger):
            total += (gain * rate / 60.0) * dw
        elif (cls, spec) in HEALER_SPECS:
            zeros.append("a healer gets no points from a damage proc")
        else:
            zeros.append("this spec does not fire this proc")

    if re.search(r"guaranteed to land and will be critical", low):
        rate = proc_rate(low, chance, speed, spec, item, cls)
        window = dur or 3.0
        if not dur:
            nxt = re.search(r"for the next (\d+) sec", low)
            if nxt:
                window = n(nxt.group(1))
        up = min(0.85, rate * window / 60.0)
        melee_w = attack_weight(row, cls, spec, "melee")
        if melee_w >= 1.0 and spec_fires_attacks(row, cls, spec, trigger):
            # All attacks, not only this weapon. 1-59 is leveling and dungeons.
            # Level 60 is a raid boss.
            baseline_crit = 0.25 if band == 60 else 0.15
            miss = 0.08 if band == 60 else 0.05
            extra_crit = up * (1.0 - baseline_crit) * 100.0
            extra_hit = up * miss * 100.0
            total += extra_crit * float(weights.get("crit") or 0.0)
            total += extra_hit * float(weights.get("hit") or 0.0)
        elif spec_fires_attacks(row, cls, spec, trigger):
            dps_gain = (item.get("dps") or 0) * up
            dw = proc_damage_weight(row, slot, "physical", cls, spec, trigger)
            if dw and dps_gain:
                total += dps_gain * dw
            else:
                zeros.append("this spec does not fire this proc")
        elif (cls, spec) in HEALER_SPECS:
            zeros.append("a healer gets no points from a damage proc")
        else:
            zeros.append("this spec does not fire this proc")

    leech = re.search(
        r"transfers " + NUM + r" health every (\d+) seconds? from the target to the caster for (\d+) sec",
        low,
    )
    if leech:
        ticks = max(1.0, n(leech.group(3)) / max(n(leech.group(2)), 1.0))
        amt = n(leech.group(1)) * ticks
        rate = proc_rate(low, chance, speed, spec, item, cls)
        dw = proc_damage_weight(row, slot, "physical", cls, spec, trigger)
        if dw and spec_fires_attacks(row, cls, spec, trigger):
            total += (amt * rate / 60.0) * dw
        if spec_fires_attacks(row, cls, spec, trigger):
            total += heal_rate_points(amt, rate, weights)
        if not dw and not float(weights.get("hp5") or 0):
            zeros.append("life steal needs damage or health per 5, and this spec prices both at 0")

    if re.search(r"extra attack", low):
        rate = proc_rate(low, chance, speed, spec, item, cls)
        swing = (item.get("dps") or 0) * speed
        if swing <= 0:
            swing = (60 if band == 60 else 30) * 1.05 * speed
        extra = 1.0
        counted = re.search(r"(\d+) extra attacks?", low)
        if counted:
            extra = n(counted.group(1))
        dw = proc_damage_weight(row, slot, "physical", cls, spec, trigger)
        if dw and spec_fires_attacks(row, cls, spec, trigger):
            total += (swing * extra * rate / 60.0) * dw
        elif (cls, spec) in HEALER_SPECS:
            zeros.append("a healer gets no points from a damage proc")
        else:
            zeros.append("this spec does not fire this proc")

    steal = re.search(r"steal(?:s|ing)? " + NUM + r"(?:\s*to\s*" + NUM + r")? (?:life|health)", low)
    if steal:
        amt = avg_range(steal.group(1), steal.group(2))
        rate = proc_rate(low, chance, speed, spec, item, cls)
        dw = proc_damage_weight(row, slot, "physical", cls, spec, trigger)
        if dw and spec_fires_attacks(row, cls, spec, trigger):
            total += (amt * rate / 60.0) * dw
        if spec_fires_attacks(row, cls, spec, trigger):
            total += heal_rate_points(amt, rate, weights)
        if not dw and not float(weights.get("hp5") or 0):
            zeros.append("life steal needs damage or health per 5, and this spec prices both at 0")
    elif dmg and "transferred to the caster" in low:
        # Barovian Family Sword heals the damage the drain dealt.
        rate = proc_rate(low, chance, speed, spec, item, cls)
        if spec_fires_attacks(row, cls, spec, trigger):
            total += heal_rate_points(dmg, rate, weights)

    wielder_heal = re.search(
        r"heals? (?:the )?wielder (?:of|for) " + NUM + r"(?:\s*to\s*" + NUM + r")? damage",
        low,
    )
    if wielder_heal:
        amt = avg_range(wielder_heal.group(1), wielder_heal.group(2))
        rate = proc_rate(low, chance, speed, spec, item, cls)
        if spec_fires_attacks(row, cls, spec, trigger):
            total += heal_rate_points(amt, rate, weights)

    extra_swing = re.search(
        r"melee attacks deal an additional " + NUM + r" (?:fire|frost|nature|shadow|arcane|holy)? ?damage for",
        low,
    )
    if extra_swing and on_use:
        amt = n(extra_swing.group(1))
        up = on_use_uptime(dur, cd, band)
        swings = 60.0 / (speed or 2.6)
        dw = proc_damage_weight(row, slot, school or "fire", cls, spec, "melee")
        if dw and spec_fires_attacks(row, cls, spec, "melee"):
            total += amt * swings / 60.0 * up * dw
        else:
            zeros.append("this spec does not swing this weapon")

    struck_use = re.search(
        r"deals " + NUM + r"(?:\s*to\s*" + NUM + r")? (?:fire|frost|nature|shadow|arcane|holy|physical) damage to anyone who strikes you",
        low,
    )
    if struck_use:
        amt = avg_range(struck_use.group(1), struck_use.group(2))
        hits = 30.0 if spec in TANK_SPECS else 8.0
        dw = proc_damage_weight(row, slot, school or "fire", cls, spec, "struck")
        if on_use:
            up = on_use_uptime(dur, cd, band)
        else:
            # No chance on the line: every melee hit taken.
            up = 1.0
        if dw:
            total += amt * hits / 60.0 * up * dw
        elif (cls, spec) in HEALER_SPECS:
            zeros.append("a healer gets no points from a damage proc")

    if "against frozen" in low:
        frozen = re.search(r"deal " + NUM + r" (?:additional )?fire", low)
        up = {"battlemage_frost": 0.25, "battlemage_fire": 0.15, "battlemage_arcane": 0.15}.get(spec, 0.0)
        if frozen and up:
            amt = n(frozen.group(1))
            swings = 60.0 / (speed or 2.6)
            dw = proc_damage_weight(row, slot, "fire", cls, spec, "melee")
            if dw:
                total += amt * swings * up / 60.0 * dw
        elif not up:
            zeros.append("this spec does not keep the target frozen")

    sp_buff = re.search(
        r"(?:spell damage|arcane spell damage|damage of your spells and effects|increase your spell damage) by " + NUM,
        low,
    )
    if sp_buff and (dur or on_use or "for " in low):
        up = buff_uptime(low, on_use, chance, dur, speed, band, spec, cd, item, cls)
        pts = stat_points(n(sp_buff.group(1)), up, weights, "sp")
        total += pts
        if pts == 0:
            zeros.append("Spell power is worth 0 for this spec")

    heal_amt, sp_amt = spell_heal_amounts(low)
    if (heal_amt or sp_amt) and (dur or on_use or "for " in low):
        up = buff_uptime(low, on_use, chance, dur, speed, band, spec, cd, item, cls)
        if re.search(r"reduced by \d+ spell damage|bonus is reduced", low):
            # The opening amount falls after each cast. Half is the average over the buff.
            if heal_amt:
                heal_amt *= 0.5
            if sp_amt:
                sp_amt *= 0.5
        scored = False
        if heal_amt and float(weights.get("heal") or 0) > 0:
            total += stat_points(heal_amt, up, weights, "heal")
            scored = True
        if sp_amt and float(weights.get("sp") or 0) > 0:
            # A combined damage-and-healing line is one pool. A healer already
            # took the heal half. A damage spec takes the spell-power half.
            if not (heal_amt and sp_amt and heal_amt == sp_amt and float(weights.get("heal") or 0) > float(weights.get("sp") or 0)):
                total += stat_points(sp_amt, up, weights, "sp")
                scored = True
        if not scored:
            if heal_amt and not sp_amt:
                zeros.append("Healing is worth 0 for this spec")
            elif sp_amt and not heal_amt:
                zeros.append("Spell power is worth 0 for this spec")
            else:
                zeros.append("Healing and spell power are worth 0 for this spec")

    stat_words = (
        ("attack power", "ap"), ("strength", "str"), ("agility", "agi"),
        ("stamina", "sta"), ("intellect", "int"), ("spirit", "spi"),
        ("armor", "armor"), ("defense", "defense"),
        ("spell power", "sp"), ("critical strike", "crit"),
        ("mana per 5", "mp5"), ("attack speed", "haste"),
    )
    if (dur or on_use) and not heal_amt and not sp_amt:
        up = buff_uptime(low, on_use, chance, dur, speed, band, spec, cd, item, cls)
        if "all stats" in low or "all attributes" in low:
            m = re.search(r"all (?:stats|attributes) by " + NUM, low)
            if m:
                amt = n(m.group(1))
                gained = False
                for key in ("str", "agi", "sta", "int", "spi"):
                    pts = stat_points(amt, up, weights, key)
                    total += pts
                    if pts:
                        gained = True
                if not gained:
                    zeros.append("Strength, Agility, Stamina, Intellect, and Spirit are worth 0 for this spec")
        defense_plus = re.search(r"defense \+ ?" + NUM, low)
        if defense_plus:
            pts = stat_points(n(defense_plus.group(1)), up, weights, "defense")
            total += pts
            if pts == 0:
                zeros.append("Defense is worth 0 for this spec")
        rating = re.search(r"(spell critical strike|critical strike|spell hit|hit|haste|dodge) rating by " + NUM, low)
        if rating:
            kind = rating.group(1)
            raw = n(rating.group(2))
            per = {"spell critical strike": 14, "critical strike": 14, "spell hit": 10, "hit": 10, "haste": 10, "dodge": 12}[kind]
            key = {"spell critical strike": "crit", "critical strike": "crit", "spell hit": "spellHit", "hit": "hit", "haste": "haste", "dodge": "dodge"}[kind]
            pts = stat_points(raw / per, up, weights, key)
            total += pts
            if pts == 0:
                zeros.append(f"{STAT_LABEL.get(key, key)} is worth 0 for this spec")
        hit_chance = re.search(r"(?:spell hit|critical strike) chance(?: against them)? by " + NUM + r"%", low)
        if not hit_chance:
            hit_chance = re.search(r"increases your spell hit chance by " + NUM + r"%", low)
        if not hit_chance:
            hit_chance = re.search(r"critical strike chance with all spells and attacks by " + NUM + r"%", low)
        if not hit_chance:
            hit_chance = re.search(r"critical hit chance of (?:your )?(?:(\w+) )?spells by " + NUM + r"%", low)
        if hit_chance:
            school_lock = None
            if hit_chance.lastindex and hit_chance.lastindex >= 2 and hit_chance.group(1):
                school_lock = hit_chance.group(1)
            school_spec = {
                "destruction": "destruction",
                "arcane": "arcane",
                "fire": "fire",
                "frost": "frost",
                "shadow": "shadow",
            }.get(school_lock or "")
            if school_spec and spec != school_spec and not str(spec).endswith(school_spec):
                zeros.append("this critical-strike bonus is limited to one spell school")
            elif spec in {"bear", "feral"} and "spell" in hit_chance.group(0):
                zeros.append("spell hit and spell crit do not apply in Bear Form or Cat Form")
            else:
                if "spell hit" in hit_chance.group(0):
                    key = "spellHit"
                elif "hit" in hit_chance.group(0):
                    key = "hit"
                else:
                    key = "crit"
                amt = n(hit_chance.group(hit_chance.lastindex))
                pts = stat_points(amt, up, weights, key)
                total += pts
                if pts == 0:
                    zeros.append(STAT_LABEL.get(key, key) + " is worth 0 for this spec")
        pct_stat = re.search(
            r"chance to (parry|dodge|block)(?: attacks)?(?: with a shield)? by " + NUM + r"%",
            low,
        )
        if not pct_stat:
            block_chance = re.search(r"block chance by " + NUM + r"%", low)
            if block_chance:
                pct_stat = block_chance
                # Reuse the block branch below by shaping the match.
        if pct_stat and pct_stat.re.pattern.startswith("block chance"):
            amt = n(pct_stat.group(1))
            pts = amt * up * float(weights.get("blockRating") or weights.get("block") or 0.0)
            total += pts
            if pts == 0:
                zeros.append("Block is worth 0 for this spec")
        elif pct_stat:
            key = {"parry": "parry", "dodge": "dodge", "block": "blockRating"}[pct_stat.group(1)]
            amt = n(pct_stat.group(2))
            weight_key = "blockRating" if key == "blockRating" else key
            pts = amt * up * float(weights.get(weight_key) or weights.get("block") or 0.0)
            total += pts
            if pts == 0:
                zeros.append(f"{pct_stat.group(1).capitalize()} is worth 0 for this spec")
        for word, key in stat_words:
            if word not in low:
                continue
            if key == "armor" and (
                target_armor_line(low)
                or re.search(r"reduces? targets? armor|lowers? (?:their|target's) armor|reduce armor by", low)
                or (re.search(r"\bally\b", low) and not re.search(r"\byou\b|\byourself\b", low))
            ):
                # Armor removed from the target, or given to an ally, is not armor on the wearer.
                continue
            if key == "ap" and re.search(
                r"reducing their attack power|lowers their attack power|"
                r"attack power of the target|reducing the target.{0,24}attack power|"
                r"reduces? (?:the )?target(?: enemy)?'s attack power|"
                r"reduces the target enemy's attack power",
                low,
            ):
                # Target attack-power reduction is not attack power on the wearer.
                continue
            if key in {"str", "agi", "sta", "int", "spi"} and re.search(
                r"(?:reducing|lowers|reduces) (?:\w+ and )?" + key_word(key) + r"\b|"
                r"(?:reducing|lowers|reduces) " + key_word(key),
                low,
            ):
                # A penalty is subtracted below, after the gains.
                continue
            if (
                key == "haste"
                and (cls, spec) in SPELL_SPECS
                and spec != "shockadin"
                and not caster_swings(cls, spec)
            ):
                # Attack speed speeds up weapon swings and auto-shots.
                # It does not speed up spell casts. Shockadin still swings.
                zeros.append("Attack speed speeds up weapon swings, not spell casts")
                continue
            if key == "ap" and "against dragonkin" in low and "additional attack power" in low:
                # The ordinary attack-power amount is scored below with the other stats.
                pass
            # Prefer the number that belongs to this stat. A loose
            # "Defense ... 300" match would steal the next stat's amount.
            m = re.search(NUM + r"\s+" + word, low)
            if not m:
                m = re.search(word + r"(?: by | up to | by up to )" + NUM, low)
            if not m:
                continue
            if low.startswith("equip:") and "for " not in low and "chance" not in low:
                continue
            amt = n(m.group(1))
            if key == "ap" and "additional attack power against dragonkin" in low:
                # Keep the ordinary 30. The Dragonkin 36 is added at one third.
                ordinary = re.search(NUM + r" attack power, and " + NUM + r" additional attack power against dragonkin", low)
                if ordinary:
                    amt = n(ordinary.group(1))
            pts = stat_points(amt, up, weights, key)
            total += pts
            if pts == 0:
                zeros.append(f"{STAT_LABEL[key]} is worth 0 for this spec")
        dragon = re.search(NUM + r" additional attack power against dragonkin", low)
        if dragon:
            pts = stat_points(n(dragon.group(1)) / 3.0, up, weights, "ap")
            total += pts
            if pts == 0:
                zeros.append("Attack power is worth 0 for this spec")
        for key, word in (("str", "strength"), ("agi", "agility"), ("int", "intellect")):
            lost = re.search(
                r"(?:reducing|lowers|reduces) (?:\w+ and )?" + word + r"(?: and \w+)? by " + NUM,
                low,
            )
            if not lost and word == "agility":
                lost = re.search(r"strength and agility by " + NUM, low)
            if lost:
                # The penalty lasts for its own duration, which can differ from the buff.
                penalty_dur = duration_seconds(low[lost.start():]) or dur
                penalty_up = on_use_uptime(penalty_dur, cd, band) if on_use else up
                total -= n(lost.group(lost.lastindex)) * penalty_up * float(weights.get(key) or 0.0)

    # The amount has to be health, mana, or life. A cooldown or a duration
    # is not a heal: "10 Min Cooldown" and "heal you for 20 sec" are not 10 or 20.
    m = re.search(
        r"(?:restor\w*|heals?|healing yourself for)\b.{0,48}?"
        + NUM + r"(?:\s*to\s*" + NUM + r")?\s*(health|mana|life)",
        low,
    )
    if not m:
        m = re.search(r"healing yourself for " + NUM + r"(?:\s*to\s*" + NUM + r")?", low)
    if m and ("heal" in low or "restor" in low) and not heal_amt:
        amt = avg_range(m.group(1), m.group(2))
        tick = re.search(
            r"restores? " + NUM + r" (?:mana|health) every (\d+) sec(?:onds)? for (\d+) sec",
            low,
        )
        if tick:
            amt = n(tick.group(1)) * max(1.0, n(tick.group(3)) / max(n(tick.group(2)), 1.0))
        rate = uses_per_minute(cd, band) if on_use else proc_rate(low, chance, speed, spec, item, cls)
        spell_lock = None
        if "frostbolt" in low and spec not in {"frost", "battlemage_frost"}:
            spell_lock = "this mana return only fires on Frostbolt"
        if re.search(r"\bwrath\b", low) and spec != "balance":
            spell_lock = "this mana return only fires on Wrath"
        if spell_lock:
            zeros.append(spell_lock)
        elif (m.lastindex and m.lastindex >= 3 and m.group(3) == "mana") or ("mana" in low and "health" not in low and "life" not in low):
            pts = mana_rate_points(amt, rate, weights)
            total += pts
            if pts == 0:
                zeros.append("Mana per 5 is worth 0 for this spec, so restored mana adds nothing")
        elif re.search(r"heals them|your target|onto your target|party", low) and "yourself" not in low:
            heal_w = float(weights.get("heal") or 0.0)
            pts = (amt * rate / 60.0) * heal_w
            total += pts
            if pts == 0:
                zeros.append("Healing is worth 0 for this spec")
        else:
            pts = heal_rate_points(amt, rate, weights)
            total += pts
            if pts == 0:
                zeros.append("Health per 5 is worth 0 for this spec, so restored health adds nothing")
        mana_too = re.search(
            r"health and " + NUM + r"(?:\s*to\s*" + NUM + r")? mana|"
            + NUM + r"(?:\s*to\s*" + NUM + r")? mana",
            low,
        )
        if mana_too and "health" in low and "mana" in low and not spell_lock:
            mana_amt = avg_range(mana_too.group(1) or mana_too.group(3), mana_too.group(2) or mana_too.group(4))
            pts = mana_rate_points(mana_amt, rate, weights)
            total += pts

    m = re.search(r"absorb\w*\s+" + NUM + r"(?:\s*to\s*" + NUM + r")?", low)
    if not m:
        m = re.search(r"protects you from the next " + NUM + r" damage", low)
    if m:
        amt = avg_range(m.group(1), m.group(2) if m.lastindex and m.lastindex >= 2 else None)
        if chance or "when struck" in low or "chance on hit" in low or "chance" in low:
            rate = proc_rate(low, chance, speed, spec, item, cls)
        else:
            rate = uses_per_minute(cd, band)
        pts = heal_rate_points(amt, rate, weights)
        total += pts
        if spec in TANK_SPECS and float(weights.get("sta") or 0):
            # The shield is extra health while it is up, priced as stamina.
            up = on_use_uptime(dur, cd, band) if on_use else min(0.85, (dur or 15.0) * rate / 60.0)
            total += (amt / 10.0) * float(weights.get("sta") or 0.0) * up
        if pts == 0 and spec not in TANK_SPECS:
            zeros.append("Health per 5 is worth 0 for this spec, so an absorb adds nothing")
        expire = re.search(
            r"shield expires.{0,40}" + NUM + r"(?:\s*to\s*" + NUM + r")?\s+\w+\s+damage",
            low,
        )
        if expire:
            boom = avg_range(expire.group(1), expire.group(2) if expire.lastindex and expire.lastindex >= 2 else None)
            dw = proc_damage_weight(row, slot, "nature", cls, spec, "use")
            if dw:
                total += (boom * uses_per_minute(cd, band) / 60.0) * dw * aoe_targets(low, band)

    shred = None
    m = re.search(r"(?:lowering|decrease) (?:the |target's )?armor(?: of (?:the )?target)? by " + NUM, low)
    if not m:
        m = re.search(r"armor(?: of (?:the )?target)? by " + NUM, low)
    if not m:
        m = re.search(r"(?:lowering it by|reduces an enemy's armor by|ignore) " + NUM, low)
    if not m:
        m = re.search(r"ignore " + NUM + r" of your enemies' armor", low)
    if m and target_armor_line(low):
        shred = n(m.group(1))
        dw = attack_weight(row, cls, spec, trigger) if trigger not in {"use", "struck", "other", "spell"} else dps_weight(row, slot)
        up = proc_uptime(chance, dur or 20.0, speed, band, spec, item, low, cls)[0] if not on_use else on_use_uptime(dur, cd, band)
        if dw:
            total += (shred / 100.0) * up * dw * 0.4
        else:
            zeros.append("armor reduction on the target helps physical damage, and this spec's weapon damage weight is 0")

    health = re.search(r"(?:maximum health|max health) by " + NUM, low)
    if health and (dur or on_use):
        up = buff_uptime(low, on_use, chance, dur, speed, band, spec, cd, item, cls)
        pts = stat_points(n(health.group(1)), up, weights, "health")
        total += pts
        if pts == 0:
            zeros.append("Health is worth 0 for this spec")

    if re.search(r"all resistances|resistances to all schools|spell resistances", low) and (dur or on_use):
        m = re.search(r"(?:all resistances|resistances to all schools of magic|spell resistances) by " + NUM, low)
        if not m:
            m = re.search(r"increases all resistances by " + NUM, low)
        if m:
            up = buff_uptime(low, on_use, chance, dur, speed, band, spec, cd, item, cls)
            if "reduced by" in low:
                amt = n(m.group(1)) * 0.5
            else:
                amt = n(m.group(1))
            gained = False
            for key in ("resFire", "resNature", "resFrost", "resShadow", "resArcane"):
                pts = stat_points(amt, up, weights, key)
                total += pts
                if pts:
                    gained = True
            if not gained:
                zeros.append("Resistance is worth 0 for this spec")

    slow = re.search(
        r"(?:slow\w*|reduc\w*)[^.]{0,40}attack speed by (\d+)%|"
        r"increas\w* (?:the )?time between (?:their|its|the target's|target's) attacks by (\d+)%",
        low,
    )
    if slow:
        pct = n(slow.group(1) or slow.group(2)) / 100.0
        up = buff_uptime(low, on_use, chance, dur or 12.0, speed, band, spec, cd, item, cls)
        level = 60 if band == 60 else 59
        hp = 60 + level * 55.0
        red = pct * 0.70 * up
        ehp = hp * red / max(1e-6, 1.0 - red)
        mit = 1.0 if spec in TANK_SPECS else 0.35
        pts = ehp / 10.0 * float(weights.get("sta") or 0.0) * mit
        total += pts
        if pts == 0:
            zeros.append("Stamina is worth 0 for this spec, so an attack-speed slow adds nothing")

    mana_save = re.search(r"mana cost of your next spell.{0,40}by " + NUM, low)
    if mana_save:
        rate = proc_rate(low, chance, speed, spec, item, cls)
        saved = n(mana_save.group(1))
        # Saved mana, priced the same way as a mana restore.
        pts = mana_rate_points(saved, rate, weights)
        total += pts
        if pts == 0:
            zeros.append("Intellect is worth 0 for this spec, so saved mana adds nothing")

    mana_cut = re.search(r"reduces the mana cost of all spells by " + NUM, low)
    if mana_cut and on_use:
        if (cls, spec) in SPELL_SPECS or (cls, spec) in HEALER_SPECS:
            # A 12-second window is about four casts. The cooldown is longer
            # than a leveling fight, so the share is fight length over cooldown.
            casts = max(1.0, (dur or 10.0) / 2.5)
            saved = n(mana_cut.group(1)) * casts
            if band == 60 and cd:
                share = on_use_uptime(dur or 10.0, cd, band)
            else:
                share = min(1.0, fight_seconds(band) / max(cd or fight_seconds(band), 1.0))
            # Level 60 is a raid. The Swing Timer gain for Burst of Knowledge
            # is near 0 for most casters, because raid regen covers the window.
            if band == 60:
                share *= 0.35
            pts = (saved * share / 15.0) * float(weights.get("int") or 0.0)
            total += pts
            if pts == 0:
                zeros.append("Intellect is worth 0 for this spec, so saved mana adds nothing")
        else:
            zeros.append("mana-cost reduction helps a spell caster, and this spec does not cast")

    if int(item.get("id") or 0) == 22678:
        # Each of the next spells adds 40 spell damage and 75 healing, up to
        # 5 stacks, for 20 sec. The average during the window is about three
        # stacks. Level 60 casters use the raid sim when that sim is present.
        up = on_use_uptime(20.0, cd or 60.0, band)
        if (cls, spec) in HEALER_SPECS:
            pts = stat_points(225.0, up, weights, "heal")
            total += pts
            if pts == 0:
                zeros.append("Healing is worth 0 for this spec")
        elif spec in {"retribution", "shockadin"} or (cls, spec) == ("PALADIN", "protection"):
            # These specs weave casts with swings, so the stack stays lower
            # than a pure caster. Protection paladin still casts Holy spells.
            pts = stat_points(80.0, up, weights, "sp")
            total += pts
            if pts == 0:
                zeros.append("Spell power is worth 0 for this spec")
        elif (cls, spec) in SPELL_SPECS or spec == "enhancement":
            pts = stat_points(120.0, up, weights, "sp")
            total += pts
            if pts == 0:
                zeros.append("Spell power is worth 0 for this spec")
        else:
            zeros.append("this spec does not cast the spells that gain the bonus")
        dmg = None

    if int(item.get("id") or 0) == 12592:
        rate = MEASURED_PPM.get(12592) or 2.0
        # Shahram picks Flames 34, Will 25, Might 11, Blessing 10, Fist 10, Curse 10.
        flames = 125.0 * 0.34
        dw = proc_damage_weight(row, slot, "fire", cls, spec, trigger)
        if dw and spec_fires_attacks(row, cls, spec, trigger):
            total += (flames * rate / 60.0) * dw
        will_up = min(0.85, rate * 0.25 * 20.0 / 60.0)
        for key in ("str", "agi", "sta", "int", "spi"):
            total += stat_points(50.0, will_up, weights, key)
        fist_up = min(0.85, rate * 0.10 * 8.0 / 60.0)
        if (cls, spec) not in HEALER_SPECS and (
            float(row.get("dpsWeight") or 0) >= 1.0 or cls == "HUNTER"
        ):
            total += stat_points(30.0, fist_up, weights, "haste")
        bless_up = min(0.85, rate * 0.10 * 20.0 / 60.0)
        total += (200.0 / 10.0) * bless_up * float(weights.get("sta") or 0.0)
        total += (200.0 / 15.0) * bless_up * float(weights.get("int") or 0.0)

    if int(item.get("id") or 0) == 280080 and total:
        # Wax deals the Arcane hit. Wane grants the Strength. One proc is one or the other.
        total *= 0.5

    if int(item.get("id") or 0) == 260205 and (cls, spec) in HEART_PHYSICAL_DPS and total > 0:
        total = TABLET_PHYSICAL
    if int(item.get("id") or 0) == 22321 and (cls, spec) in HEART_PHYSICAL_DPS and total > 0:
        total = 70.0
    if int(item.get("id") or 0) == 22321 and cls == "PALADIN" and spec == "protection" and total > 0:
        total = HEART_PROT_PALADIN
    if int(item.get("id") or 0) == 11684 and (cls, spec) in IRONFOE_TANK and total > 0:
        total = IRONFOE_TANK[(cls, spec)]
    if re.search(r"misses with .+ strike again|strike again", low):
        if (cls, spec) in HEALER_SPECS:
            return 0.0, "a healer gets no points from a damage proc"
        dw = proc_damage_weight(row, slot, "physical", cls, spec, "melee")
        if not dw or not spec_fires_attacks(row, cls, spec, "melee"):
            return 0.0, "this spec does not fire this proc"
        hits = 60.0 / (speed or 2.6)
        raw = hits * MISS_CHANCE * (chance or 0.5)
        rate = raw
        if cd and cd >= 1.0 and rate > 0:
            rate = 60.0 / (cd + 60.0 / rate)
        swing = (item.get("dps") or 0.0) * (speed or 2.6)
        extra = swing * rate / 60.0
        return extra * dw, ""
    if int(item.get("id") or 0) == 9425 and band >= 60:
        return 0.0, "Pendulum of Doom scores 0 for its effect at level 60"
    if int(item.get("id") or 0) == 867 and band >= 60 and total > HOLY_MIGHT_60_CAP:
        total = HOLY_MIGHT_60_CAP
    iid = int(item.get("id") or 0)
    if iid == 13143 and cls == "WARRIOR" and spec == "protection":
        return 0.0, "Protection warrior does not score the Mark of the Dragon Lord effect"
    total = capped_effect(iid, cls, spec, total)

    if total > 0:
        return total, ""
    if total < 0:
        return 0.0, "the penalty on this line is larger than the gain"

    if zeros:
        return 0.0, "; ".join(dict.fromkeys(zeros))
    if "mana cost" in low:
        return 0.0, "mana-cost reduction is not a scored stat"
    if "damage caused by the target is reduced" in low:
        return 0.0, "flat damage reduction on the target is not a scored stat"
    leftover = leftover_reason(low)
    if leftover:
        return 0.0, leftover
    if re.search(r"run speed|movement speed|slowing movement|slows the target's movement|slowing its movement|slows nearby enemies", low) and "attack speed" not in low:
        return 0.0, "movement speed is not a scored combat stat"
    if re.search(r"\brage\b|\benergy\b", low):
        return 0.0, "rage and energy are not scored stats"
    if "dispel" in low or "purif" in low or "removes 1" in low or "cure 1 poison" in low:
        return 0.0, "a dispel is not a scored stat"
    if "instant" in low and "spell" in low:
        return 0.0, "an instant next spell is not a scored stat"
    if re.search(r"\bstun|sleep|silence|disarm|incapacit", low):
        return 0.0, "crowd control, bosses and most elites are immune"
    if re.search(
        r"lowers the attack power of the target|attack power of the target|"
        r"reducing their attack power|lowers their attack power",
        low,
    ):
        return 0.0, "attack-power reduction on the target is not a scored stat"
    if re.search(r"physical damage taken by", low):
        return 0.0, "a flat damage-taken increase is not a scored stat"
    if re.search(r"summon|activate|fight for you|tracking hound|control of a mechanical", low):
        return 0.0, "a summoned helper is not priced without a measured damage amount"
    if re.search(r"invisible|invisibility|cloak", low):
        return 0.0, "invisibility is not a scored combat stat"
    if re.search(r"immune to immobil|removes existing immobil", low):
        return 0.0, "immobilize immunity is not a scored stat"
    if "fall speed" in low or "treasure" in low or "finds the nearest" in low:
        return 0.0, "no combat effect"
    if "holy shield" in low or "protects the caster" in low:
        return 0.0, "the shield amount is not stated on the tooltip"
    if re.search(r"transfers? " + NUM + r" health", low):
        return 0.0, "the health transfer amount is a tick, and this line does not state a combat stat"
    return 0.0, "this line has no scored amount for this spec"


def leftover_reason(low):
    checks = (
        (r"party members|party member", "party buff, not scored on this character alone"),
        (r"warsong gulch", "battleground-only bonus, not scored for the open-world hunt"),
        (r"avoid interruption|pushback", "cast pushback is not a scored stat"),
        (r"returns you to|transport yourself|transports you to|launch yourself", "a teleport is not a combat effect"),
        (r"look far into|speak to the facet|firework|rose petals|dance|hot feet|heroic you are|alcoholic|reach into", "no combat effect"),
        (r"threat", "threat is not a scored stat"),
        (r"skin a humanoid|dig up a grave|experience gained", "no combat effect"),
        (r"immune to fear|resist fear|invulnerable", "immunity is not a scored stat"),
        (r"mind control|charm|chicken|disorient|net for|freezing the attacker|rooted|root the target|fear", "crowd control, bosses and most elites are immune"),
        (r"calls forth|raise a skeleton|whelpling|servants of", "a summoned helper is not priced without a sim"),
        (r"reflects ", "spell reflect is not a scored stat"),
        (r"invulnerable|immune to fear|resist fear", "immunity is not a scored stat"),
        (r"remove(?:s)? all movement|escape all immobil|knockback", "crowd-control removal is not a scored stat"),
        (r"walk on water|stealth detection|sonar", "no combat effect"),
        (r"skill rating", "weapon skill is not a scored stat"),
        (r"defense rating|block rating", "this rating line is not converted in this review"),
        (r"additional stamina to party", "party buff, not scored on this character alone"),
        (r"guaranteed to land and will be critical", "guaranteed critical strikes are not priced in this review"),
        (r"spell haste|haste rating", "this haste line is not converted in this review"),
        (r"block value|block chance|block rating", "this block line is not converted in this review"),
        (r"healing done by the next|healing received", "this heal line does not state a lasting amount"),
        (r"mana regeneration|energize you|drain 2 mana|health into mana", "mana restore on this line is not a scored stat"),
        (r"magic resistances|magical resistances", "resistance reduction on the target is not a scored stat"),
        (r"casting time|casting speed", "cast-speed change on the target is not a scored stat"),
        (r"clears the cooldowns|reset the cooldown", "a cooldown reset is not a scored stat"),
        (r"lightning shield|instant poison|deadly poison|searing pain|mind blast", "a spell-specific bonus is not a scored stat"),
        (r"sword skill", "weapon skill is not a scored stat"),
        (r"resurrect", "a resurrection is not a scored stat"),
        (r"lava", "no combat effect"),
        (r"look-alike|decoy", "no combat effect"),
        (r"breaks? this on a monster|balance the powers|combines |reconstruct", "quest script, not a combat effect"),
        (r"wind, fire, all that kind of thing|no damage amount|states no", "the tooltip states no damage amount"),
        (r"blasts enemies in front of you with the power", "the tooltip states no damage amount"),
        (r"knock", "a knockback is not a scored stat"),
        (r"against elves|wolves and worgen|orcs and ogres|swine|against undead|against furbolg", "the bonus is limited to a creature type"),
        (r"remove 1 poison|healing allies", "a dispel or ally heal is not a scored stat"),
        (r"reduce all damage taken by", "flat damage reduction is not a scored stat"),
        (r"physical attacks by \d+", "a flat damage-taken increase is not a scored stat"),
        (r"spell damage taken by target", "a percent damage-taken increase is not a scored stat"),
        (r"melee and ranged damage by", "this decaying damage buff is not converted in this review"),
        (r"arcane spell damage|spell damage by", "this spell-damage line is not converted in this review"),
        (r"rocket boots|increase your speed", "movement speed is not a scored combat stat"),
        (r"hulking red ogre|center of attention|embed a seed", "no combat effect"),
        (r"enchanted targets|additional damage from holy", "the tooltip states no damage amount"),
        (r"protective enchantments around", "quest script, not a combat effect"),
        (r"mental combat", "crowd control, bosses and most elites are immune"),
        (r"electrical charge", "the tooltip states no damage amount"),
        (r"dragon breath", "a school-specific damage reduction is not a scored stat"),
        (r"removes one bleed", "a dispel is not a scored stat"),
        (r"pet's next attack", "a pet critical strike is not a scored stat"),
        (r"corrupting|corruption deals", "a spell-specific bonus is not a scored stat"),
    )
    for pattern, reason in checks:
        if re.search(pattern, low):
            return reason
    return None


CLASS_TITLE = {
    "WARRIOR": "Warrior", "PALADIN": "Paladin", "HUNTER": "Hunter",
    "ROGUE": "Rogue", "PRIEST": "Priest", "SHAMAN": "Shaman",
    "MAGE": "Mage", "WARLOCK": "Warlock", "DRUID": "Druid",
}
# Classic set names stay class-locked when Forever omits Classes:.
# The tooltip line wins when it is present. Vindicator's Belt says Paladin.
_CLASS_SET_PREFIX = [
    ("beaststalker", "HUNTER"), ("giantstalker", "HUNTER"), ("dragonstalker", "HUNTER"),
    ("cryptstalker", "HUNTER"), ("predator", "HUNTER"), ("striker", "HUNTER"),
    ("beastmaster", "HUNTER"),
    ("deathmist", "WARLOCK"), ("dreadmist", "WARLOCK"), ("felheart", "WARLOCK"),
    ("nemesis", "WARLOCK"), ("plagueheart", "WARLOCK"), ("demoniac", "WARLOCK"),
    ("doomcaller", "WARLOCK"),
    ("magister", "MAGE"), ("sorcerer", "MAGE"), ("arcanist", "MAGE"),
    ("netherwind", "MAGE"), ("frostfire", "MAGE"), ("illusionist", "MAGE"),
    ("enigma", "MAGE"),
    ("devout", "PRIEST"), ("virtuous", "PRIEST"), ("prophecy", "PRIEST"),
    ("transcendence", "PRIEST"), ("confessor", "PRIEST"),
    ("shadowcraft", "ROGUE"), ("darkmantle", "ROGUE"), ("nightslayer", "ROGUE"),
    ("bloodfang", "ROGUE"), ("bonescythe", "ROGUE"), ("madcap", "ROGUE"),
    ("deathdealer", "ROGUE"),
    ("wildheart", "DRUID"), ("feralheart", "DRUID"), ("cenarion", "DRUID"),
    ("stormrage", "DRUID"), ("dreamwalker", "DRUID"), ("haruspex", "DRUID"),
    ("genesis", "DRUID"),
    ("lightforge", "PALADIN"), ("soulforge", "PALADIN"), ("lawbringer", "PALADIN"),
    ("judgement", "PALADIN"), ("judgment", "PALADIN"), ("redemption", "PALADIN"),
    ("freethinker", "PALADIN"), ("avenger", "PALADIN"),
    ("earthfury", "SHAMAN"), ("earthshatter", "SHAMAN"), ("augur", "SHAMAN"),
    ("stormcaller", "SHAMAN"),
    ("dreadnaught", "WARRIOR"), ("vindicator", "WARRIOR"), ("conqueror", "WARRIOR"),
]
_CLASS_SET_PREFIX.sort(key=lambda kv: len(kv[0]), reverse=True)
_CLASS_SET_SUFFIX = [
    (" of the gathering storm", "SHAMAN"),
    (" of the earthshatterer", "SHAMAN"),
    (" of the five thunders", "SHAMAN"),
    (" of the ten storms", "SHAMAN"),
    (" of the unseen path", "HUNTER"),
    (" of the oracle", "PRIEST"),
    (" of elements", "SHAMAN"),
    (" of heroism", "WARRIOR"),
    (" of valor", "WARRIOR"),
    (" of faith", "PRIEST"),
    (" of might", "WARRIOR"),
    (" of wrath", "WARRIOR"),
]
_CLASS_SET_SUFFIX.sort(key=lambda kv: len(kv[0]), reverse=True)


def parse_tip_classes(tip):
    """Classes: on a Forever tooltip. The line ends at the newline."""
    idx = (tip or "").find("Classes:")
    if idx < 0:
        return set()
    after = tip[idx + 8:].lstrip()
    names = set()
    titles = sorted(CLASS_TITLE.values(), key=len, reverse=True)
    while after:
        hit = False
        for title in titles:
            if after.startswith(title):
                rest = after[len(title):]
                if rest == "" or rest[0] in ", \n\r\t" or rest[0].isupper():
                    names.add(title.upper())
                    after = rest.lstrip(" ,\n\r\t")
                    hit = True
                    break
        if not hit:
            break
    return names


# Same slots as score.py. A neck or cloak with a set word is not that set.
_SET_NAME_SKIP_SLOTS = {"Neck", "Finger", "Trinket", "Back", "Held", "OffHand", "Ranged"}


def family_class_lock(name, ilvl=0, slot=None):
    if not name or (ilvl or 0) < 50:
        return None
    if slot in _SET_NAME_SKIP_SLOTS:
        return None
    nm = name.lower()
    for prefix, cls in _CLASS_SET_PREFIX:
        if nm == prefix:
            continue
        if nm.startswith(prefix) and nm[len(prefix)] in (" ", "'"):
            return {cls}
    for suf, cls in _CLASS_SET_SUFFIX:
        if nm.endswith(suf):
            return {cls}
    return None


def load_class_locks():
    """Tooltip Classes: is the lock. allowClass -1 and armor type are not."""
    locks = {}
    path = DATA / "class_tooltip_locks.json"
    if path.exists():
        raw = json.loads(path.read_text(encoding="utf-8"))
        for key, names in raw.items():
            if str(key).isdigit() and names:
                locks[int(key)] = {str(c).upper() for c in names}
    tips = []
    tips.extend((forever_wear.audit or {}).items())
    for store in (forever_wear.hunt, forever_wear.env16, forever_wear.tips, forever_wear.probe):
        for key, row in (store or {}).items():
            if not str(key).isdigit():
                continue
            tips.append((int(key), _tip_text(row) if isinstance(row, dict) else str(row or "")))
    for iid, tip in tips:
        parsed = parse_tip_classes(tip)
        if parsed:
            locks[iid] = parsed
    return locks


def class_lock_for(item):
    iid = int(item.get("id") or 0)
    locked = (forever_wear.class_locks or {}).get(iid)
    if locked:
        return locked
    tip = {str(c).upper() for c in (item.get("tipClasses") or [])}
    if tip:
        return tip
    return family_class_lock(item.get("name"), item.get("ilvl") or 0, item.get("slot"))


def wear_reason(item, cls, weights):
    """Why this class cannot wear the item. None means the class can wear it."""
    name = CLASS_NAME[cls]
    locked = class_lock_for(item)
    if locked and cls not in locked:
        shown = ", ".join(CLASS_TITLE[c] for c in CLASSES if c in locked)
        return f"{name} cannot wear this. The tooltip says Classes: {shown}."
    allow = item.get("allowClass")
    if allow not in (-1, 0, None) and not (int(allow) & CLASS_BIT[cls]):
        return f"{name} cannot wear this. The item's class mask does not include {name}."
    kind = item.get("kind") or ""
    slot = item.get("slot") or ""
    if slot == "Shield" or item.get("inv") == 14:
        kind = "Shield"
    armorish = (
        item.get("cls") == 4
        or slot in ARMOR_SLOTS
        or kind in {"Shield", "Buckler", "Libram", "Idol", "Totem", "Cloth", "Leather", "Mail", "Plate"}
    )
    if armorish and slot not in {"MainHand", "OneHand", "TwoHand", "OffHand", "Ranged"}:
        if kind not in ARMOR_PROF[cls] and slot not in {"Finger", "Neck", "Back", "Trinket", "Held", "Shirt", "Tabard"}:
            return f"{name} cannot wear {kind or slot}."
        return None
    weapons = weights[cls].get("_weaponSubclasses") or []
    if kind and kind not in weapons and slot in {"MainHand", "OneHand", "TwoHand", "OffHand", "Ranged"}:
        return f"{name} cannot equip {kind}."
    return None


def load_sim(sim_dir):
    if not sim_dir:
        return {}, {}, {}
    weights = json.loads((sim_dir / "stat-weights.json").read_text(encoding="utf-8"))
    trinkets = json.loads((sim_dir / "trinkets.json").read_text(encoding="utf-8"))
    per = {}
    for build in weights["builds"]:
        key = (build["specId"], build["variantId"])
        per[key] = {w["key"]: w["per"] for w in build["weights"]}
        per[key]["_primary"] = build["reference"]
    gains = {}
    for build in trinkets["builds"]:
        key = (build["specId"], build["variantId"])
        gains[key] = {int(t["id"]): t for t in build.get("trinkets") or []}
    return per, gains, weights


def sim_effect_points(item, cls, spec, row, sim_per, sim_gains):
    build = SIM_BUILD.get((cls, spec))
    if not build or item.get("slot") != "Trinket":
        return None
    gain_row = (sim_gains.get(build) or {}).get(int(item["id"]))
    weights = sim_per.get(build)
    if not gain_row or not weights:
        return None
    if gain_row.get("inWowsims") is False:
        return None
    stats = dict(item.get("stats") or {})
    for src, dst in SIM_STAT_FOLD.items():
        if stats.get(src):
            stats[dst] = float(stats.get(dst) or 0) + float(stats[src])
            stats[src] = 0
    if stats.get("damageDone"):
        stats["sp"] = float(stats.get("sp") or 0) + float(stats["damageDone"])
        stats["damageDone"] = 0
    stat_metric = 0.0
    for key, amount in stats.items():
        if not amount:
            continue
        sim_key = SIM_STAT.get(key)
        # A printed stat the sim did not weigh would be counted as the effect.
        if not sim_key or sim_key not in weights:
            return None
        stat_metric += float(amount) * float(weights[sim_key])
    effect_metric = float(gain_row["gain"]) - stat_metric
    if effect_metric < 0:
        return None
    addon = row.get("weights") or {}
    tank = (cls, spec) in {
        ("WARRIOR", "protection"), ("PALADIN", "protection"),
        ("DRUID", "bear"), ("SHAMAN", "enhancement_tank"),
    }
    # Tanks are bridged through strength. The sim's stamina value is threat,
    # and the addon's stamina weight is survival, so that bridge inflates.
    order = ("str", "ap", "agi") if tank else ("agi", "str", "sp", "heal", "int", "sta")
    bridge = None
    for key in order:
        if float(addon.get(key) or 0) <= 0:
            continue
        sim_key = SIM_STAT.get(key, key)
        if weights.get(sim_key):
            bridge = key
            break
    if not bridge:
        return None
    sim_per_primary = float(weights[SIM_STAT.get(bridge, bridge)])
    addon_primary = float(addon[bridge])
    points = effect_metric / sim_per_primary * addon_primary
    return points, "sim", float(gain_row["gain"]), effect_metric


def main():
    items = json.loads((DATA / "items.json").read_text(encoding="utf-8"))
    w59 = json.loads((DATA / "weights.json").read_text(encoding="utf-8"))
    w60 = json.loads((DATA / "weights_60.json").read_text(encoding="utf-8"))
    load_forever_wear()
    load_measured_ppm()
    by_class = catalog_ids()
    spec_rows_59 = specs_of(w59)
    spec_rows_60 = {(cls, spec): row for cls, spec, row in specs_of(w60)}

    hunted = set()
    for ids in by_class.values():
        hunted |= ids

    rows = []
    for iid_s, item in items.items():
        try:
            iid = int(item.get("id") or iid_s)
        except (TypeError, ValueError):
            continue
        if not effect_lines(item):
            continue
        lines = review_effect_lines(iid, item)
        if not lines:
            continue
        rlvl = forever_wear(iid, item)
        if rlvl is None:
            continue
        values = {}
        sources = set()
        wear = []
        for cls, spec, row59 in spec_rows_59:
            label = SPEC_LABEL[(cls, spec)]
            blocked = wear_reason(item, cls, w59)
            if blocked:
                values[label + " 1-59"] = "No value: " + blocked
                values[label + " 60"] = "No value: " + blocked
                continue
            if cls not in wear:
                wear.append(cls)
            row60 = spec_rows_60[(cls, spec)]
            if rlvl and rlvl > 59:
                values[label + " 1-59"] = (
                    "No value: required level "
                    + str(rlvl)
                    + ", this item is not worn from 1 to 59."
                )
            else:
                pts = 0.0
                reasons = []
                for line in lines:
                    add, why = estimate_line(line, item, row59, 59, spec, cls)
                    pts += add
                    if why:
                        reasons.append(why)
                if iid == 13143 and cls == "WARRIOR" and spec == "protection":
                    values[label + " 1-59"] = (
                        "No value: Protection warrior does not score the Mark of the Dragon Lord effect"
                    )
                else:
                    pts = capped_effect(iid, cls, spec, pts)
                    if pts:
                        values[label + " 1-59"] = round(pts, 2)
                    else:
                        values[label + " 1-59"] = "No value: " + "; ".join(dict.fromkeys(reasons))
                sources.add("estimate")
            if rlvl and rlvl > 60:
                values[label + " 60"] = (
                    "No value: required level "
                    + str(rlvl)
                    + ", this item is not worn at 60."
                )
                continue
            pts = 0.0
            reasons = []
            for line in lines:
                add, why = estimate_line(line, item, row60, 60, spec, cls)
                pts += add
                if why:
                    reasons.append(why)
            if iid == 9425:
                values[label + " 60"] = 0.0
            elif iid == 13143 and cls == "WARRIOR" and spec == "protection":
                values[label + " 60"] = (
                    "No value: Protection warrior does not score the Mark of the Dragon Lord effect"
                )
            elif iid == 867 and pts > HOLY_MIGHT_60_CAP:
                # Henrik, 1 Jan 2027: a level 60 effect score above 10 is 10.
                values[label + " 60"] = HOLY_MIGHT_60_CAP
            elif iid == 22321 and (cls, spec) in HEART_PHYSICAL_DPS and pts:
                # Henrik, 30 Dec 2026: every physical damage dealer scores Heart at 70.
                values[label + " 60"] = 70.0
            elif iid == 22321 and cls == "PALADIN" and spec == "protection" and pts:
                values[label + " 60"] = HEART_PROT_PALADIN
            elif pts:
                values[label + " 60"] = round(capped_effect(iid, cls, spec, pts), 2)
            else:
                values[label + " 60"] = "No value: " + "; ".join(dict.fromkeys(reasons))
            sources.add("estimate")
        rows.append({
            "id": iid,
            "name": item.get("name"),
            "slot": item.get("slot"),
            "rlvl": rlvl,
            "classes": wear,
            "onHuntList": iid in hunted,
            "effect": " | ".join(lines),
            "valued": " and ".join(sorted(sources)) if sources else "none",
            "values": values,
        })
    rows.sort(key=lambda row: row["id"])

    payload = {
        "about": (
            "Review only. Effect points, not added to hunt scores. "
            "Timed effects use uptime. Proc damage is the damage a second, times that spec's weapon damage weight. "
            "A spell-cast proc uses spell power. "
            "1-59 uses weights.json. 60 uses weights_60.json. "
            "Every number is priced from the tooltip."
        ),
        "specs": [SPEC_LABEL[(cls, spec)] for cls, spec, _row in spec_rows_59],
        "items": rows,
    }
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"wrote {OUT} items {len(rows)}")


if __name__ == "__main__":
    main()
