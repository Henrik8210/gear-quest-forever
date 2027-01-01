#!/usr/bin/env python3
"""The generated hunt lists keep the gear rules.

Reads every class catalog (`Data.<Class>.generated.lua`, levels 10-60, and
`Data.<Class>.Early.1to9.generated.lua`) in Lua 5.1, the same tables the addon
loads. A pick row is { itemId, slot, minLevel, maxLevel, rank, spec, faction,
score, suffix=... }.

Structure
- Ranks close up: each spec, faction, slot and level band is ranked 1..N.
- Level bands are 1 <= min <= max <= 60, and bands of one spec, faction and
  slot do not overlap.
- Every row's item has a facts row with a name and a known source type.
Order
- The stored list is the unfiltered rank list. Ranks close up, and the same
  item and roll is on that list once. Outside MainHand and SecondaryHand, a
  higher rank never has a lower score, except a set piece, which may lead
  for its set bonus. The weapon slots rank a one-hander with its off-hand
  partner, so their order is not the stored score. A filter hides rows. It
  does not renumber them, so this check reads the raw lists.
Banned
- The level-30 beta copies (pipeline/data/forever_beta_copies.json), the test
  items, UNUSED / (DNT) / Placeholder records, every id in
  forever_absent.json `items`, and the pieces the rules keep out are never
  a hunt. Core Marksman Rifle and The Perfect Poison rewards are on that
  list. Upper Blackrock Spire and Blackrock Depths are not.
- Paladin and warrior have no Horde 1-9 list: both factions are in the Early
  file.
Tooltips (the Wowhead Forever tip in Data.ForeverAudit)
- No Fishing Pole type is a hunt. The name is not the test: Primitive Fishing
  Pole is a polearm and Dwarven Fishing Pole is a gun in Forever.
- Hunter ranged is Bow, Gun and Crossbow.
- A main-hand row has DPS, and never says Off Hand or Held In Off-hand.
- A main-hand-only weapon stored on an off-hand list is a warning, because
  EntryIsMainHandOnly hides it in game.
Weapon depth
- From level 20 every main-hand band lists at least ten weapons. A shield or
  a held item is not a weapon and does not take one of the 30 weapon places.
Faction locks
- An item in quest_faction.json, vendor_side.json or drop_faction.json is only
  on that faction's list.
- A boss drop, trash drop, world drop, or rare whose name starts with a rank
  title, and that has no faction lock, is on both factions for a class that
  has both lists. A vendor piece with that name stays on the faction the
  title names.
- The Watchers is Side: None. A Watchers signet on one faction's list is on
  the other faction's list, unless that faction's rank-30 score is already
  above the ring.
Gone zones
- A hunt's stored zone is not Outland, Netherwing Ledge, or another zone
  Forever does not have.
Class locks
- A Wowhead Forever tooltip that says Classes: is only a hunt for those
  classes. The line ends at a newline, the same way score.py reads it.
- A tier or dungeon-set piece with more than one spec version is only a
  hunt for the specs in pipeline/data/tier_spec_locks.json.
PvP seal upgrades
- A Premier epic on a list has a source. Rank-titled Premier armor (the 240
  pairs in pvp_seal_upgrades.json) is a vendor hunt with that slot's seal
  rank, and Data.SealUpgrades.generated.lua names its blue piece.
Known answers
- gear_expectations.json: ranks and facts the rules state. A deliberate
  rescore that moves one updates that file in the same change. An entry with
  "knownIssue" is reported and does not fail; it fails once it passes, so the
  note gets removed.
Level 60 guides
- The level-60 band stays the scored list. A Wowhead Forever page piece on
  that list is marked origin="guide" and guidePlace is its page number,
  starting at 1. Scored pieces that are not on the page stay on the list.
  A faction with none of the page's pieces, a slot the page leaves empty,
  and a spec with no page, stay on the scorer with no guide mark.

Usage: python scripts/ci/check_gear.py [--banned-only] [--class-locks-only]

--banned-only loads the class catalogs and runs the banned-item check alone.
The release workflow does that before it zips, so a tag cannot upload while a
banned item is still a hunt.
--class-locks-only loads the catalogs and runs the Classes: lock and the
spec-version lock. CI runs those locks inside the full gear check. The
release workflow runs this flag before it zips, so a tag cannot upload a
piece whose tooltip names another class, or a tier version for the wrong spec.
"""
from __future__ import annotations

import json
import re
import sys
from collections import defaultdict
from pathlib import Path

from lupa.lua51 import LuaRuntime

REPO = Path(__file__).resolve().parents[2]
GENERATED = REPO / "GearQuest" / "_generated"
DATA = REPO / "pipeline" / "data"
CLASSES = ["Druid", "Hunter", "Mage", "Paladin", "Priest", "Rogue", "Shaman", "Warlock", "Warrior"]
WEAPON_PAIR_SLOTS = {"MainHand", "SecondaryHand"}
SOURCE_TYPES = {
    "boss_drop", "container", "crafted", "event", "fishing", "object_drop",
    "profession", "pvp", "quest_reward", "raid_trash", "rare_npc", "reputation",
    "unobtainable", "unsourced", "vendor", "world_boss", "world_drop",
}
TEST_ITEMS = {280304: "Invisible Dagger", 24358: "QATest +1000 Spell Dmg Ring",
              19503: "2200 Test sword", 19504: "2200 Test sword",
              254679: "Stillwind String",
              287648: "Gilded Blademaster's Greatsword"}
# Rune Broker relics stay out of every hunt list.
RUNE_BROKER = {
    205420, 208849, 208851, 211472,
    206381, 206382, 206386, 206387, 206388, 225838,
    206954, 208414, 208689, 210534, 220915, 227444,
}
def _unconfirmed_ids() -> set[int]:
    path = DATA / "forever_wowhead" / "env_change.json"
    if not path.exists():
        return set()
    env = json.loads(path.read_text(encoding="utf-8")).get("items") or {}
    return {
        int(k)
        for k, row in env.items()
        if (row.get("envChange") or {}).get("status") == "unconfirmed"
    }


def _absent_cfg() -> dict:
    path = DATA / "forever_absent.json"
    return json.loads(path.read_text(encoding="utf-8"))


def _season1_epic_titles() -> tuple[str, ...]:
    return tuple(_absent_cfg().get("season1LockedEpicTitles") or ())


def _absent_item_ids() -> dict[int, str]:
    # Single ids locked in forever_absent.json. A zone check missed Core
    # Marksman Rifle (unsourced, no zone) and The Perfect Poison (Silithus).
    return {int(k): v for k, v in (_absent_cfg().get("items") or {}).items()}


def _locked_source_types() -> dict[int, str]:
    # A hunt revision can keep the real source while Wowhead still says
    # unconfirmed. The three chromatic quest rewards are that case.
    path = DATA / "hunt_revisions.json"
    rows = json.loads(path.read_text(encoding="utf-8")).get("items") or {}
    return {
        int(k): (row.get("lock") or {}).get("sourceType")
        for k, row in rows.items()
        if (row.get("lock") or {}).get("sourceType")
    }


def _stored_source_types() -> dict[int, str]:
    path = DATA / "sources.json"
    rows = json.loads(path.read_text(encoding="utf-8"))
    return {
        int(k): row.get("sourceType")
        for k, row in rows.items()
        if isinstance(row, dict)
    }


SEASON1_EPIC_TITLES = _season1_epic_titles()
ABSENT_ITEMS = _absent_item_ids()
UNCONFIRMED = _unconfirmed_ids()
LOCKED_SOURCE = _locked_source_types()
STORED_SOURCE = _stored_source_types()
RECORD_NAME = re.compile(
    r"UNUSED|\(DNT\)|\[DNT\]|Placeholder|^Restored |^DNT |^Test |^QA |^QATest",
    re.I,
)
# Tooltips glue the slot onto the type ("Main HandAxe", "Binds when
# equippedRangedBow"), or put the type on the next line.
TIP_SLOT = re.compile(r"(Two-Hand|One-Hand|Main Hand|Off Hand|Held In Off-hand|Ranged|Thrown|Relic)"
                      r"[ \t]*(\n[ \t]*)?([A-Z][A-Za-z ]*)?")
HUNTER_RANGED = {"Bow", "Gun", "Crossbow"}

DUMP = """
function(t)
    local out = {}
    for i = 1, #t do
        local r = t[i]
        out[i] = { r[1], r[2], r[3], r[4], r[5], r[6], r[7], r[8] or 0, r.origin or false, r.guidePlace or false, r.suffix or "" }
    end
    return out
end
"""
FACTS = """
function(t)
    local out = {}
    for id, f in pairs(t) do
        out[id] = { f.name or false, f.sourceType or false, f.setPiece and true or false,
                    f.reqLevel or false, f.quality or false, f.npc or false, f.pvpRank or false }
    end
    return out
end
"""


class Catalog:
    def __init__(self) -> None:
        self.lua = LuaRuntime(unpack_returned_tuples=True)
        self.dump = self.lua.eval(DUMP)
        self.facts = self.lua.eval(FACTS)
        self.run = self.lua.eval("function(c, n) local f, e = loadstring(c, n); assert(f, e); f() end")
        # rows[cls] = list of (item, slot, lo, hi, rank, spec, faction, score,
        # origin, guidePlace, suffix)
        self.rows: dict[str, list[tuple]] = {}
        # facts[cls][item] = (name, sourceType, setPiece, reqLevel, quality)
        self.item: dict[str, dict[int, tuple]] = {}
        self.tips: dict[int, str] = {}

    def load_tips(self) -> None:
        text = (GENERATED / "Data.ForeverAudit.generated.lua").read_text(encoding="utf-8-sig")
        self.lua.execute("GearQuest = { Data = {} }")
        self.lua.eval("function(c, n) local f, e = loadstring(c, n); assert(f, e); f('GearQuestForever', GearQuest) end")(
            text, "@Data.ForeverAudit.generated.lua")
        tips = self.lua.eval("""function()
            local out = {}
            for id, row in pairs(GearQuest.Data.foreverAudit) do
                if row.status == "ok" and row.tip then out[id] = row.tip end
            end
            return out
        end""")()
        self.tips = {int(k): v for k, v in tips.items()}
        self.lua.execute("GearQuest = nil")

    def load(self, cls: str) -> None:
        rows: list[tuple] = []
        facts: dict[int, tuple] = {}
        for name in [f"Data.{cls}.generated.lua", f"Data.{cls}.Early.1to9.generated.lua"]:
            text = (GENERATED / name).read_text(encoding="utf-8-sig")
            tables = re.findall(r"^GQ\.Data\.(\w+)\s*=", text, re.M)
            facts_name = next(t for t in tables if t.endswith("Facts"))
            picks_name = next(t for t in tables if not t.endswith("Facts"))
            self.lua.execute("GearQuest = { Data = {} }")
            self.run(text, "@" + name)
            data = self.lua.globals().GearQuest.Data
            rows.extend(tuple(r.values()) for r in self.dump(data[picks_name]).values())
            for item, f in self.facts(data[facts_name]).items():
                facts.setdefault(item, tuple(v if v is not False else None for v in f.values()))
        self.lua.execute("GearQuest = nil")
        self.rows[cls], self.item[cls] = rows, facts


def check_unfiltered_ranks(cat: Catalog, fail) -> None:
    """The raw list is the unfiltered rank list. Rank and score agree there.

    A filter, a play style, and Hunts per gear slot hide rows. They do not
    change the rank number. A later rank with a higher score, or the same
    item and roll twice in one band, is a disagreement on that raw list.
    """
    for cls in CLASSES:
        facts = cat.item[cls]
        groups: dict[tuple, list[tuple]] = defaultdict(list)
        for row in cat.rows[cls]:
            item, slot, lo, hi, rank, spec, faction, score = row[:8]
            suffix = row[10] if len(row) > 10 else ""
            groups[(spec, faction, slot, lo, hi)].append((item, rank, score, suffix or ""))
        for (spec, faction, slot, lo, hi), group in groups.items():
            ranks = sorted(row[1] for row in group)
            if ranks != list(range(1, len(ranks) + 1)):
                fail(f"{cls} {spec} {faction} {slot} {lo}-{hi}: unfiltered ranks {ranks[:15]} do not close up")
            seen: dict[tuple, int] = {}
            for item, rank, _score, suffix in group:
                key = (item, suffix)
                if key in seen:
                    name = (facts.get(item) or (str(item),))[0]
                    fail(f"{cls} {spec} {faction} {slot} {lo}-{hi}: {name} is on the unfiltered list twice")
                seen[key] = rank
            if slot in WEAPON_PAIR_SLOTS:
                continue
            ordered = sorted(group, key=lambda row: row[1])
            for a, b in zip(ordered, ordered[1:]):
                if a[2] < b[2] - 1e-9 and not facts.get(a[0], (None, None, False))[2]:
                    fail(
                        f"{cls} {spec} {faction} {slot} {lo}-{hi}: unfiltered rank {a[1]} "
                        f"{facts.get(a[0], (a[0],))[0]} scores {a[2]}, below rank {b[1]} "
                        f"{facts.get(b[0], (b[0],))[0]} at {b[2]}"
                    )


def check_structure(cat: Catalog, fail) -> None:
    unknown_sources: dict[str, int] = defaultdict(int)
    for cls in CLASSES:
        facts = cat.item[cls]
        groups: dict[tuple, list[tuple]] = defaultdict(list)
        bands: dict[tuple, set] = defaultdict(set)
        for row in cat.rows[cls]:
            item, slot, lo, hi, rank, spec, faction, score = row[:8]
            groups[(spec, faction, slot, lo, hi)].append(row)
            bands[(spec, faction, slot)].add((lo, hi))
            if not (1 <= lo <= hi <= 60):
                fail(f"{cls} {spec} {faction} {slot}: item {item} has level band {lo}-{hi}")
            fact = facts.get(item)
            if not fact or not fact[0]:
                fail(f"{cls}: item {item} is on the {spec} {slot} list with no facts row")
            elif fact[1] not in SOURCE_TYPES:
                unknown_sources[fact[1]] += 1
        for (spec, faction, slot, lo, hi), group in groups.items():
            ranks = sorted(r[4] for r in group)
            if ranks != list(range(1, len(ranks) + 1)):
                fail(f"{cls} {spec} {faction} {slot} {lo}-{hi}: ranks {ranks[:15]} do not close up")
            if slot in WEAPON_PAIR_SLOTS:
                continue
            ordered = sorted(group, key=lambda r: r[4])
            for a, b in zip(ordered, ordered[1:]):
                if a[7] < b[7] - 1e-9 and not facts.get(a[0], (None, None, False))[2]:
                    fail(f"{cls} {spec} {faction} {slot} {lo}-{hi}: rank {a[4]} {facts[a[0]][0]} "
                         f"scores {a[7]}, below rank {b[4]} {facts[b[0]][0]} at {b[7]}")
        for (spec, faction, slot), spans in bands.items():
            spans = sorted(spans)
            for a, b in zip(spans, spans[1:]):
                if b[0] <= a[1]:
                    fail(f"{cls} {spec} {faction} {slot}: bands {a[0]}-{a[1]} and {b[0]}-{b[1]} overlap")
    for source, count in unknown_sources.items():
        fail(f"{count} facts rows have source type {source!r}, not one the log knows")


def check_banned(cat: Catalog, fail) -> None:
    beta = set(json.loads((DATA / "forever_beta_copies.json").read_text(encoding="utf-8"))["ids"])
    for cls in CLASSES:
        facts = cat.item[cls]
        seen: set[int] = set()
        for row in cat.rows[cls]:
            item = row[0]
            if item in seen:
                continue
            seen.add(item)
            name = (facts.get(item) or (None,))[0] or ""
            if item in beta:
                fail(f"{cls}: {item} {name} is a level-30 beta copy and must not be a hunt")
            if item in ABSENT_ITEMS:
                fail(f"{cls}: {item} {name} is locked in forever_absent.json and must not be a hunt")
            if item in TEST_ITEMS:
                fail(f"{cls}: {item} {TEST_ITEMS[item]} is a test item and must not be a hunt")
            npc = (facts.get(item) or (None,) * 6)
            npc_name = npc[5] if len(npc) > 5 else None
            if item in RUNE_BROKER or npc_name == "Rune Broker":
                fail(f"{cls}: {item} {name} is a Rune Broker relic and must not be a hunt")
            if RECORD_NAME.search(name):
                fail(f"{cls}: {item} {name} is a placeholder record and must not be a hunt")
            quality = facts.get(item)
            q = quality[4] if quality and len(quality) > 4 else None
            if (
                q in (4, 4.0)
                and not name.startswith("Premier ")
                and any(name.startswith(title) for title in SEASON1_EPIC_TITLES)
            ):
                fail(f"{cls}: {item} {name} is a classic rank epic and is not sold")
            source = (facts.get(item) or (None, None))[1]
            locked = LOCKED_SOURCE.get(item)
            stored_type = STORED_SOURCE.get(item)
            if locked and source != locked:
                fail(f"{cls}: {item} {name} source is {source}, and the hunt revision locks {locked}")
            elif (
                item in UNCONFIRMED
                and not locked
                and source != "unsourced"
                and stored_type in (None, "", "unsourced", "unknown")
            ):
                fail(f"{cls}: {item} {name} is Unconfirmed and must stay on the Unsourced filter")
    for path in GENERATED.glob("Data.*.generated.lua"):
        if re.match(r"Data\.(Paladin|Warrior)\.Horde\.1to9", path.name):
            fail(f"{path.name} must not exist: paladin and warrior 1-9 is the Early file")
    data_lua = (REPO / "GearQuest" / "Data.lua").read_text(encoding="utf-8-sig")
    for table in ("paladinHorde1to9", "warriorHorde1to9"):
        if re.search(rf"\bData\.{table}\s*=", data_lua):
            fail(f"Data.lua defines {table}; paladin and warrior 1-9 is the Early file")


def tip_slot(tip: str) -> tuple[str | None, str | None]:
    match = TIP_SLOT.search(tip)
    if not match:
        return None, None
    kind = (match.group(3) or "").strip() or None
    return match.group(1), kind


def check_tooltips(cat: Catalog, fail, warn) -> None:
    leftovers: dict[str, set[int]] = defaultdict(set)
    for cls in CLASSES:
        reported: set[tuple] = set()
        for item, slot, lo, hi, rank, spec, faction, score, *_ in cat.rows[cls]:
            tip = cat.tips.get(item)
            if not tip or (item, slot) in reported:
                continue
            hand, kind = tip_slot(tip)
            name = (cat.item[cls].get(item) or (None,))[0]
            problem = None
            if kind == "Fishing Pole":
                problem = "is a fishing pole and must not be a hunt"
            elif cls == "Hunter" and slot == "Ranged" and kind not in HUNTER_RANGED:
                problem = f"is a {kind or 'ranged item of unknown type'}; hunter ranged is Bow, Gun and Crossbow"
            elif slot == "MainHand" and "damage per second" not in tip:
                problem = "has no DPS and is not a weapon"
            elif slot == "MainHand" and hand in ("Off Hand", "Held In Off-hand"):
                problem = f"says {hand} and must stay out of the main hand"
            elif slot == "SecondaryHand" and hand == "Main Hand":
                leftovers[cls].add(item)
            if problem:
                reported.add((item, slot))
                fail(f"{cls}: {item} {name} on the {spec} {slot} list {problem}")
    # The game hid these with EntryIsMainHandOnly, but the off-hand rank
    # numbers still counted them. A Main Hand weapon is never stored there.
    for cls, items in sorted(leftovers.items()):
        fail(f"{cls}: {len(items)} main-hand-only weapons are stored on off-hand lists "
             f"({sorted(items)[:8]})")


MIN_MAIN_HAND_WEAPONS = 10
MIN_OFF_HAND_WEAPONS = 10


def check_weapon_depth(cat: Catalog, fail) -> None:
    """From level 20 a main-hand band lists at least ten weapons.

    v1.5.0 counted shields and held items as off-hand weapons. They filled the
    30-weapon cap, and Protection warrior kept one main-hand weapon at 41-59.
    """
    for cls in CLASSES:
        counts: dict[tuple, int] = defaultdict(int)
        for item, slot, lo, hi, rank, spec, faction, *_ in cat.rows[cls]:
            if slot == "MainHand" and lo >= 20:
                counts[(spec, faction, lo, hi)] += 1
        for (spec, faction, lo, hi), n in sorted(counts.items()):
            if n < MIN_MAIN_HAND_WEAPONS:
                fail(f"{cls} {spec} {faction} MainHand {lo}-{hi}: {n} weapons, expected at least "
                     f"{MIN_MAIN_HAND_WEAPONS}. A shield or a held item may be taking weapon places")
    # Main hand and off hand share 30 places, and the off hand keeps ten of
    # them. Without that reserve, two-handers filled the 30 and a hunter had
    # no off-hand weapon at some levels (Marksmanship Horde 35 and 47).
    counts = defaultdict(int)
    for item, slot, lo, hi, rank, spec, faction, *_ in cat.rows["Hunter"]:
        if slot == "SecondaryHand" and lo >= 20:
            counts[(spec, faction, lo, hi)] += 1
    for (spec, faction, lo, hi), n in sorted(counts.items()):
        if n < MIN_OFF_HAND_WEAPONS:
            fail(f"Hunter {spec} {faction} SecondaryHand {lo}-{hi}: {n} weapons, expected at least "
                 f"{MIN_OFF_HAND_WEAPONS}. Main-hand weapons may be taking the off-hand places")
    # Hunters cannot dual wield before 20. An off-hand weapon band, or a
    # weapon band that crosses 20, would combine two one-handers too early.
    for item, slot, lo, hi, rank, spec, faction, *_ in cat.rows["Hunter"]:
        if slot not in ("MainHand", "SecondaryHand"):
            continue
        if slot == "SecondaryHand" and lo < 20:
            fail(f"Hunter {spec} {faction} SecondaryHand {lo}-{hi}: off-hand weapons start before Dual Wield")
            break
        if lo < 20 <= hi:
            fail(f"Hunter {spec} {faction} {slot} {lo}-{hi}: weapon band crosses Dual Wield at 20")
            break


def classes_named_on_tip(tip: str) -> set[str] | None:
    """The Classes: line, matching pipeline/scripts/score.py. A class at the
    end of the line is followed by a newline and still counts."""
    idx = tip.find("Classes:")
    if idx < 0:
        return None
    after = tip[idx + 8:].lstrip()
    names: list[str] = []
    keys = sorted((c.upper() for c in CLASSES), key=len, reverse=True)
    while after:
        hit = False
        for key in keys:
            title = key[:1] + key[1:].lower()
            if after.startswith(title) or after.upper().startswith(key):
                rest = after[len(title):]
                if rest == "" or rest[0] in ", \n\r\t" or rest[0].isupper():
                    names.append(key)
                    after = rest.lstrip(" ,\n\r\t")
                    hit = True
                    break
        if not hit:
            break
    return set(names) if names else None


def check_class_locks(cat: Catalog, fail) -> None:
    # hunt_tooltips.json is a local cache and is not in git. CI reads the
    # extracted Classes: lines. A new tooltip lock is added to this file
    # in the same change as the catalog.
    path = DATA / "class_tooltip_locks.json"
    if not path.is_file():
        fail(f"missing {path.name}")
        return
    raw = json.loads(path.read_text(encoding="utf-8"))
    locks = {int(iid): set(names) for iid, names in raw.items()}
    for cls in CLASSES:
        key = cls.upper()
        seen: set[int] = set()
        for item, slot, lo, hi, rank, spec, faction, score, *_ in cat.rows[cls]:
            locked = locks.get(item)
            if not locked or key in locked or item in seen:
                continue
            seen.add(item)
            name = (cat.item[cls].get(item) or (None,))[0]
            who = ", ".join(sorted(c[:1] + c[1:].lower() for c in locked))
            fail(f"{cls}: {item} {name} says Classes: {who} and is on the {cls} list")


def check_spec_locks(cat: Catalog, fail) -> None:
    path = DATA / "tier_spec_locks.json"
    if not path.is_file():
        fail(f"missing {path.name}")
        return
    raw = json.loads(path.read_text(encoding="utf-8"))
    items = json.loads((DATA / "items.json").read_text(encoding="utf-8"))
    set_locks = {
        int(sid): (row["class"], set(row["specs"]), row.get("set") or sid)
        for sid, row in (raw.get("itemsets") or {}).items()
    }
    item_locks = {
        int(iid): (row["class"], set(row["specs"]), row.get("name") or iid)
        for iid, row in (raw.get("items") or {}).items()
    }
    for cls in CLASSES:
        key = cls.upper()
        seen: set[tuple] = set()
        for item, slot, lo, hi, rank, spec, faction, score, *_ in cat.rows[cls]:
            lock = item_locks.get(item)
            if not lock:
                itemset = (items.get(str(item)) or {}).get("itemset") or 0
                lock = set_locks.get(int(itemset))
            if not lock:
                continue
            want_class, specs, label = lock
            if key == want_class and spec in specs:
                continue
            mark = (item, spec, faction)
            if mark in seen:
                continue
            seen.add(mark)
            name = (cat.item[cls].get(item) or (None,))[0]
            who = ", ".join(sorted(specs))
            fail(f"{cls} {spec} {faction}: {item} {name} is {label} for {who}")


def check_factions(cat: Catalog, fail) -> None:
    locks: dict[int, tuple[str, str]] = {}
    for name in ("quest_faction.json", "vendor_side.json", "drop_faction.json"):
        for item, side in json.loads((DATA / name).read_text(encoding="utf-8")).items():
            locks.setdefault(int(item), (side, name))
    for cls in CLASSES:
        reported: set[tuple] = set()
        for item, slot, lo, hi, rank, spec, faction, score, *_ in cat.rows[cls]:
            lock = locks.get(item)
            if lock and faction and faction != lock[0] and (item, faction) not in reported:
                reported.add((item, faction))
                name = (cat.item[cls].get(item) or (None,))[0]
                fail(f"{cls}: {item} {name} is {lock[0]} only ({lock[1]}) and is on the {faction} list")


DROP_SOURCES = {"boss_drop", "raid_trash", "world_drop", "rare_npc"}


def _gone_zones() -> set[str]:
    text = (REPO / "pipeline" / "scripts" / "score.py").read_text(encoding="utf-8")
    match = re.search(r"GONE_ZONES=\{(.*?)\}", text, re.S)
    if not match:
        return {"Outland", "Netherwing Ledge"}
    return set(re.findall(r'"([^"]+)"', match.group(1)))


def _pvp_prefixes() -> list[tuple[str, str]]:
    raw = json.loads((DATA / "pvp_prefix_faction.json").read_text(encoding="utf-8"))
    return sorted(raw.items(), key=lambda kv: len(kv[0]), reverse=True)


def _band_scores(cat: Catalog, cls: str) -> dict[tuple, dict[int, float]]:
    """Rank -> score for each spec, faction, slot, and level band."""
    bands: dict[tuple, dict[int, float]] = defaultdict(dict)
    for item, slot, lo, hi, rank, spec, faction, score, *_ in cat.rows[cls]:
        if faction and rank:
            bands[(spec, faction, slot, lo, hi)][rank] = score
    return bands


def _lost_on_score(bands: dict[tuple, dict[int, float]], spec, faction, slot, lo, hi, score) -> bool:
    """Past its item level a piece stays only inside the other faction's top 30.

    Alliance shaman legs at 40 keep Protector's Chain Leggings off that list:
    the 30th Alliance score is 9.63 and the legs score 7.88. Horde's 30th is
    weaker, so Horde still lists them. That is the keep cut, not a faction lock.
    """
    ranks = bands.get((spec, faction, slot, lo, hi)) or {}
    cutoff = ranks.get(30)
    if cutoff is None:
        return False
    return score <= cutoff


def check_pvp_drops(cat: Catalog, fail) -> None:
    """A rank title does not lock a drop that both factions can loot."""
    prefixes = _pvp_prefixes()
    locks: set[int] = set()
    for name in ("quest_faction.json", "vendor_side.json", "drop_faction.json"):
        locks.update(int(item) for item in json.loads((DATA / name).read_text(encoding="utf-8")))
    sources = json.loads((DATA / "sources.json").read_text(encoding="utf-8"))
    for cls in CLASSES:
        factions_seen = {row[6] for row in cat.rows[cls] if row[6]}
        if factions_seen != {"Alliance", "Horde"}:
            continue
        by_item: dict[int, set[str]] = defaultdict(set)
        names: dict[int, str] = {}
        placed: dict[int, list] = defaultdict(list)
        bands = _band_scores(cat, cls)
        for item, slot, lo, hi, rank, spec, faction, score, *_ in cat.rows[cls]:
            if faction:
                by_item[item].add(faction)
                placed[item].append((spec, faction, slot, lo, hi, score))
            fact = cat.item[cls].get(item)
            if fact and fact[0]:
                names[item] = fact[0]
        for item, sides in by_item.items():
            if item in locks:
                continue
            src = sources.get(str(item)) or {}
            if src.get("sourceType") not in DROP_SOURCES:
                continue
            name = names.get(item) or ""
            titled = next((title for title, _side in prefixes if name.startswith(title)), None)
            if not titled:
                continue
            if sides != {"Alliance", "Horde"}:
                present = next(iter(sides))
                missing = "Alliance" if present == "Horde" else "Horde"
                rows = [row for row in placed[item] if row[1] == present]
                if rows and all(
                    _lost_on_score(bands, spec, missing, slot, lo, hi, score)
                    for spec, _faction, slot, lo, hi, score in rows
                ):
                    continue
                fail(f"{cls}: {item} {name} is a {src.get('sourceType')} with a rank title and is only on the {present} list")


WATCHERS_RINGS = {
    275968, 275969, 275970, 275971,
    275972, 275973, 275974, 275975,
    275976, 275977, 275979, 275980,
    275981, 275982, 275983, 275984,
}


def check_watchers_rings(cat: Catalog, fail) -> None:
    """The Watchers is Side: None. Nelanna Keeneye sells the rings to both factions."""
    score_text = (REPO / "pipeline" / "scripts" / "score.py").read_text(encoding="utf-8")
    match = re.search(r"REP_FACTION=\{(.*?)\}", score_text, re.S)
    if not match or "The Watchers" in match.group(1):
        fail("REP_FACTION still files The Watchers as one faction")
    for cls in CLASSES:
        factions_seen = {row[6] for row in cat.rows[cls] if row[6]}
        if factions_seen != {"Alliance", "Horde"}:
            continue
        by_item: dict[int, set[str]] = defaultdict(set)
        placed: dict[int, list] = defaultdict(list)
        bands = _band_scores(cat, cls)
        for item, slot, lo, hi, rank, spec, faction, score, *_ in cat.rows[cls]:
            if item in WATCHERS_RINGS and faction:
                by_item[item].add(faction)
                placed[item].append((spec, faction, slot, lo, hi, score))
        for item, sides in by_item.items():
            if sides == {"Alliance", "Horde"}:
                continue
            present = next(iter(sides))
            missing = "Alliance" if present == "Horde" else "Horde"
            rows = [row for row in placed[item] if row[1] == present]
            if rows and all(
                _lost_on_score(bands, spec, missing, slot, lo, hi, score)
                for spec, _faction, slot, lo, hi, score in rows
            ):
                continue
            name = (cat.item[cls].get(item) or (str(item),))[0]
            fail(f"{cls}: {item} {name} is a Watchers ring and is only on the {present} list")


def check_gone_zones(cat: Catalog, fail) -> None:
    gone = _gone_zones()
    sources = json.loads((DATA / "sources.json").read_text(encoding="utf-8"))
    seen: set[tuple] = set()
    for cls in CLASSES:
        for item, *_rest in cat.rows[cls]:
            zone = (sources.get(str(item)) or {}).get("zone")
            if zone in gone and (cls, item) not in seen:
                seen.add((cls, item))
                name = (cat.item[cls].get(item) or (None,))[0]
                fail(f"{cls}: {item} {name} is filed in {zone}, which is not in Forever")


def check_seal_upgrades(cat: Catalog, fail) -> None:
    """Rank-titled Premier epic armor is the blue piece of that slot plus its seal.

    Every epic Premier hunt has a source. A seal piece is a vendor hunt with the
    seal's rank, and the parchment row that names the blue piece ships with it.
    """
    spec = json.loads((DATA / "pvp_seal_upgrades.json").read_text(encoding="utf-8"))
    pairs, seals = spec.get("pairs") or {}, spec.get("seals") or {}
    lua = (GENERATED / "Data.SealUpgrades.generated.lua").read_text(encoding="utf-8")
    shipped = {int(m) for m in re.findall(r"^\s+\[(\d+)\] = \{", lua, re.M)}
    if len(pairs) < 240:
        fail(f"pvp_seal_upgrades.json pairs {len(pairs)} rank-titled Premier pieces, not 240")
    for cls in CLASSES:
        for item, fact in cat.item[cls].items():
            name, source, quality, rank = fact[0] or "", fact[1], fact[4], fact[6]
            if not name.startswith("Premier ") or quality != 4:
                continue
            pair = pairs.get(str(item))
            if not pair:
                if source in (None, "unsourced", "unknown"):
                    fail(f"{cls}: {item} {name} is a Premier epic with no source")
                continue
            want = seals[pair["slot"]]["pvpRank"]
            if source != "vendor" or rank != want:
                fail(f"{cls}: {item} {name} is {source} with rank {rank!r}, not the seal upgrade ({want})")
            if item not in shipped:
                fail(f"{cls}: {item} {name} has no row in Data.SealUpgrades.generated.lua")


def rank_at(cat: Catalog, cls: str, spec: str, faction: str, slot: str, level: int, item: int):
    for row in cat.rows[cls]:
        if (row[0] == item and row[5] == spec and row[6] == faction and row[1] == slot
                and row[2] <= level <= row[3]):
            return row[4]
    return None


def check_expectations(cat: Catalog, fail, warn) -> None:
    spec_file = json.loads(Path(__file__).with_name("gear_expectations.json").read_text(encoding="utf-8"))
    for exp in spec_file["ranks"]:
        cls, slot, item = exp["class"], exp["slot"], exp["item"]
        specs = exp["specs"] if isinstance(exp["specs"], list) else sorted(
            {r[5] for r in cat.rows[cls] if r[1] == slot})
        factions = exp.get("factions", ["Alliance", "Horde"])
        problems = []
        for spec in specs:
            for faction in factions:
                for level in exp["levels"]:
                    got = rank_at(cat, cls, spec, faction, slot, level, item)
                    where = f"{cls} {spec} {faction} {slot} @{level}"
                    if "rank" in exp and got != exp["rank"]:
                        problems.append(f"{where}: {exp['name']} is rank {got}, expected {exp['rank']}")
                    if exp.get("absent") and got is not None:
                        problems.append(f"{where}: {exp['name']} is rank {got}, expected off the list")
                    if "minRank" in exp and got is not None and got < exp["minRank"]:
                        problems.append(f"{where}: {exp['name']} is rank {got}, expected {exp['minRank']} or lower")
                    if "maxRank" in exp:
                        if got is None:
                            problems.append(f"{where}: {exp['name']} is off the list, expected rank {exp['maxRank']} or better")
                        elif got > exp["maxRank"]:
                            problems.append(f"{where}: {exp['name']} is rank {got}, expected rank {exp['maxRank']} or better")
        report(exp, problems, fail, warn)

    for exp in spec_file["facts"]:
        item, problems, found = exp["item"], [], False
        for cls in CLASSES:
            fact = cat.item[cls].get(item)
            if not fact:
                continue
            found = True
            if "reqLevel" in exp and fact[3] != exp["reqLevel"]:
                problems.append(f"{cls}: {exp['name']} ({item}) requires level {fact[3]}, expected {exp['reqLevel']}")
            if "quality" in exp and fact[4] != exp["quality"]:
                problems.append(f"{cls}: {exp['name']} ({item}) has quality {fact[4]}, expected {exp['quality']}")
        if exp.get("absent"):
            on_list = [cls for cls in CLASSES if any(r[0] == item for r in cat.rows[cls])]
            if on_list:
                problems.append(f"{exp['name']} ({item}) is on the {', '.join(on_list)} lists, expected off every list")
        elif not found:
            problems.append(f"{exp['name']} ({item}) is in no class catalog")
        report(exp, problems, fail, warn)


# The hunter pages name one faction's Premier bow. The other faction's bow
# is the same page place.
GUIDE_FACTION_TWIN = {272594: 272841, 272841: 272594}


def _hunter_offhand_page_ids(cat: Catalog, ids: list) -> set[int]:
    off = set()
    for iid in ids:
        item = int(iid)
        tip = cat.tips.get(item)
        hand = tip_slot(tip)[0] if tip else None
        if hand == "Off Hand":
            off.add(item)
    return off


def check_forever_guides(cat: Catalog, fail) -> None:
    """A Forever page piece on a level-60 band carries its page place."""
    pages = json.loads((REPO / "pipeline" / "guides" / "forever_bis.json").read_text(encoding="utf-8"))
    for cls in CLASSES:
        specs = pages.get(cls.upper()) or {}
        for spec, page in specs.items():
            if not isinstance(page, dict):
                continue
            slots = dict(page.get("slots") or {})
            hunter_off = set()
            if cls == "Hunter":
                main_ids = list(slots.get("MainHand") or [])
                hunter_off = _hunter_offhand_page_ids(cat, main_ids)
                if hunter_off and not slots.get("SecondaryHand"):
                    slots["SecondaryHand"] = [iid for iid in main_ids if int(iid) in hunter_off]
            for slot, ids in slots.items():
                if not ids:
                    continue
                order = {int(iid): index for index, iid in enumerate(ids)}
                if cls == "Hunter" and slot == "MainHand" and hunter_off:
                    order = {iid: index for iid, index in order.items() if iid not in hunter_off}
                if cls == "Hunter" and slot == "SecondaryHand" and not (page.get("slots") or {}).get("SecondaryHand"):
                    main_order = {int(iid): index for index, iid in enumerate((page.get("slots") or {}).get("MainHand") or [])}
                    order = {iid: main_order[iid] for iid in hunter_off if iid in main_order}
                for iid, index in list(order.items()):
                    twin = GUIDE_FACTION_TWIN.get(iid)
                    if twin is not None:
                        order.setdefault(twin, index)
                for faction in ("Alliance", "Horde"):
                    covering = [
                        row for row in cat.rows[cls]
                        if row[5] == spec and row[1] == slot and row[6] == faction
                        and row[2] <= 60 <= row[3]
                    ]
                    if not covering:
                        continue
                    for row in covering:
                        item = int(row[0])
                        origin = row[8] if len(row) > 8 else False
                        place = row[9] if len(row) > 9 else False
                        page_place = order.get(item)
                        name = (cat.item[cls].get(item) or (str(item),))[0]
                        if page_place is None:
                            if origin == "guide":
                                fail(f"{cls} {spec} {faction} {slot} marks {name} ({item}) as guide, "
                                     f"and it is not on the Forever page")
                            continue
                        if origin != "guide" or place != page_place + 1:
                            fail(f"{cls} {spec} {faction} {slot} {name} ({item}) is page "
                                 f"#{page_place + 1}, stored origin {origin!r} place {place!r}")


def report(exp: dict, problems: list[str], fail, warn) -> None:
    if exp.get("knownIssue"):
        if problems:
            warn(f"known issue, not failing: {exp['knownIssue']}")
        else:
            fail(f"'{exp['name']}' passes now; remove its knownIssue note from gear_expectations.json")
        return
    for problem in problems:
        fail(f"{problem} ({exp.get('why', 'gear_expectations.json')})")


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--banned-only",
        action="store_true",
        help="Fail if a banned item is still a hunt. The release workflow runs this before upload.",
    )
    parser.add_argument(
        "--class-locks-only",
        action="store_true",
        help="Fail if a Classes: line is a hunt for another class. The release workflow runs this before upload.",
    )
    args = parser.parse_args()
    failures: list[str] = []
    warnings: list[str] = []
    cat = Catalog()
    if not args.banned_only and not args.class_locks_only:
        cat.load_tips()
    for cls in CLASSES:
        cat.load(cls)
    if not args.class_locks_only:
        check_banned(cat, failures.append)
    if args.class_locks_only or not args.banned_only:
        check_class_locks(cat, failures.append)
        check_spec_locks(cat, failures.append)
    if not args.banned_only and not args.class_locks_only:
        check_structure(cat, failures.append)
        check_unfiltered_ranks(cat, failures.append)
        check_forever_guides(cat, failures.append)
        check_tooltips(cat, failures.append, warnings.append)
        check_weapon_depth(cat, failures.append)
        check_factions(cat, failures.append)
        check_pvp_drops(cat, failures.append)
        check_watchers_rings(cat, failures.append)
        check_gone_zones(cat, failures.append)
        check_seal_upgrades(cat, failures.append)
        check_expectations(cat, failures.append, warnings.append)
    for line in failures[:200]:
        print(f"FAIL {line}")
    if len(failures) > 200:
        print(f"... and {len(failures) - 200} more")
    for line in warnings:
        print(f"WARN {line}")
    total = sum(len(r) for r in cat.rows.values())
    if args.class_locks_only:
        label = "Class-lock check"
    elif args.banned_only:
        label = "Banned-item check"
    else:
        label = "Gear lists"
    print(f"{label}: {total} hunt rows in {len(CLASSES)} classes, {len(failures)} failures")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
