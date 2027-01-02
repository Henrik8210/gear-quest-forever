"""Score every eligible item per class/spec/level/slot, take top 3, collapse to bands."""
import json, collections, re, sys, unicodedata, os
import relic_score as RELIC

# Set-bonus pricing. 10 health is 1 stamina. A chance with no stated rate
# is 2 procs a minute.
HP_PER_STA = 10.0
PPM_DEFAULT = 2.0

# One point of weapon DPS versus one point of Strength, for a paladin:
#   1 Strength = 2 attack power, which buys
#       white dps      2/14           = 0.143
#       seal dps       0.022 * 2      = 0.044   (Seal of Righteousness AP coefficient)
#       judgement dps  0.225 * 2 / 10 = 0.045   (10s cooldown)
#                                     = 0.232 dps
#   1 weapon DPS = 1.000 white dps
# so 1 weapon dps is worth 1/0.232 = 4.31 Strength, independent of weapon speed.
# The old hand-set dpsWeight of 1.75 for retribution was 2.5x too low, which let
# a rare with big crit rating (Blade of Misfortune, 68.8 dps) outrank the level-60
# PvP epics (Grand Marshal's Sunderer, 77.4 dps). Scaling by each spec's own
# Strength weight keeps the physics ratio intact inside that spec's scale.
DPS_PER_STR = 4.31

from gq_paths import G, GUIDES_DIR, OUT, forever_missing_ids, tbc_only_ids, forever_beta_copy_ids, write_effect_scores_stamp
FOREVER_MISSING = forever_missing_ids()
TBC_ONLY = tbc_only_ids()
BETA_COPIES = forever_beta_copy_ids()

def _season1_locked_titles():
    path = os.path.join(G, "forever_absent.json")
    try:
        cfg = json.load(open(path, encoding="utf-8"))
    except OSError:
        return ()
    return tuple(cfg.get("season1LockedEpicTitles") or ())

SEASON1_LOCKED_EPIC_TITLES = _season1_locked_titles()

def _season1_locked_rare_titles():
    path = os.path.join(G, "forever_absent.json")
    try:
        cfg = json.load(open(path, encoding="utf-8"))
    except OSError:
        return ()
    return tuple(cfg.get("season1LockedRareTitles") or ())

SEASON1_LOCKED_RARE_TITLES = _season1_locked_rare_titles()

def _unreleased_name_locks():
    path = os.path.join(G, "forever_absent.json")
    try:
        cfg = json.load(open(path, encoding="utf-8"))
    except OSError:
        return (), ()
    return tuple(cfg.get("unreleasedNames") or ()), tuple(cfg.get("unreleasedNameParts") or ())

UNRELEASED_NAMES, UNRELEASED_NAME_PARTS = _unreleased_name_locks()

def unreleased_content(it):
    """Scarlet Enclave token sets, and the Ahn'Qiraj signet rings.

    The client already has some Inquisition pieces. A tooltip refresh must
    not score those names until the Scarlet Enclave is open. Fireleaf and
    Waywatcher are the same vendor. Signet Ring of the Bronze Dragonflight
    is The Path of the Protector, the Conqueror, and the Invoker.
    """
    if not it:
        return False
    name = it.get("name") or ""
    if name in UNRELEASED_NAMES:
        return True
    return any(part in name for part in UNRELEASED_NAME_PARTS)

def season1_epic_unavailable(it):
    """Classic rank-titled epics.

    A quality-4 piece whose name starts with a rank title is the classic
    honor epic and is not sold. The Premier epics (Premier High Warlord's,
    Premier Grand Marshal's, Premier Knight-Champion's, and the rest) are
    the Forever copies and are hunts. Quality 3 rares stay on
    season1_rare_unavailable. Warsong leggings and Alterac insignias are
    not these titles.
    """
    if not it or it.get("quality") != 4:
        return False
    name = it.get("name") or ""
    if name.startswith("Premier "):
        return False
    return any(name.startswith(title) for title in SEASON1_LOCKED_EPIC_TITLES)

def season1_rare_unavailable(it, source_type=None):
    """Classic rare PvP rank sets. Season 1 sells the Premier blue.

    Warsong leggings, Alterac insignias, and Highlander's pieces are not
    these titles. A Premier blue keeps its name and stays. A boss drop that
    happens to start with one of these titles is not the honor set.
    """
    if not it or it.get("quality") != 3:
        return False
    if source_type not in (None, "vendor", "unsourced", "unknown"):
        return False
    name = it.get("name") or ""
    if name.startswith("Premier "):
        return False
    return any(name.startswith(title) for title in SEASON1_LOCKED_RARE_TITLES)
NO_GUIDES = os.environ.get("GQ_NO_GUIDES") == "1"
# Wowhead Forever level-60 lists. Classic guides_*.json stay behind NO_GUIDES.
# A spec with no page (feral, battle mage, shockadin, enhancement tank) is absent,
# so that spec keeps the scored list at 60.
_FOREVER_BIS_PATH = os.path.join(GUIDES_DIR, "forever_bis.json")
FOREVER_BIS = json.load(open(_FOREVER_BIS_PATH, encoding="utf-8")) if os.path.exists(_FOREVER_BIS_PATH) else {}
# The hunter pages name one faction's Premier bow. The other faction's bow
# is the same page place. Wowhead listed one because the page shows one id.
GUIDE_FACTION_TWIN = {
    272594: 272841,  # Premier High Warlord's Recurve / Premier Grand Marshal's Bullseye
    272841: 272594,
}

# ilvl -> typical RequiredLevel, median over every item that states one.
ILVL_FLOOR = json.load(open(G+"ilvl_floor.json"))

items  = json.load(open(G+"items.json", encoding="utf-8"))
# "Increases damage done by Shadow spells and effects by up to N" is the
# item's spell damage. Some rows kept that sentence on effects and never
# copied it into stats, so a +14 shadow circlet scored as stamina only.
_SCHOOL_EQUIP = re.compile(
    r"Increases damage done by (Shadow|Fire|Frost|Nature|Arcane|Holy) spells and effects by up to (\d+)"
)
for _it in items.values():
    _st = _it.get("stats")
    if not isinstance(_st, dict):
        continue
    for _school, _amt in _SCHOOL_EQUIP.findall(" ".join(_it.get("effects") or [])):
        _key = "sp" + _school
        if not _st.get(_key):
            _st[_key] = int(_amt)
rand   = json.load(open(G+"items_random.json"))
srcs   = json.load(open(G+"sources.json"))
W      = json.load(open(G+"weights.json"))
# Level 60 uses its own copy. It starts identical to weights.json, and a
# later 60 retune stays in this file. Levels 1-59 keep reading weights.json.
W60    = json.load(open(G+"weights_60.json"))

CLASS_BIT={"WARRIOR":1,"PALADIN":2,"HUNTER":4,"ROGUE":8,"PRIEST":16,"SHAMAN":64,
           "MAGE":128,"WARLOCK":256,"DRUID":1024}

# The Tempest's Weapons, the end of the shaman Call of Air chain. The mace,
# the two fists, and the shield have no "Classes:" line, so any class that
# can hold the weapon was scoring them. Only a shaman is offered the quest.
# Rage of the Storm (280604), Tidebringer's Claw (280605), Lightning's Grasp
# (280607), Elementalist's Guard (280696).
TEMPEST_WEAPON_IDS = {280604, 280605, 280607, 280696}
# A Thane's Gratitude is paladin only. The hammer has no Classes line.
THANE_HAMMER_ID = 227935

# Wowhead Forever "Classes: Priest" (and multi-class lists). Item allowClass is
# often -1 on remakes, so the tooltip line is the lock.
TIP_CLASS_LOCK = {}
_TIPS_PATH = os.path.join(G, "forever_wowhead", "hunt_tooltips.json")
if os.path.exists(_TIPS_PATH):
    _tips = json.load(open(_TIPS_PATH, encoding="utf-8"))
    for _id, _row in _tips.items():
        tip = _row.get("tip") if isinstance(_row, dict) else _row
        if not tip:
            continue
        idx = tip.find("Classes:")
        if idx < 0:
            continue
        after = tip[idx + 8:].lstrip()
        names = []
        while after:
            hit = None
            for key in sorted(CLASS_BIT, key=len, reverse=True):
                title = key[:1] + key[1:].lower()
                if after.startswith(title) or after.upper().startswith(key):
                    rest = after[len(title):]
                    # "Classes: Druid" ends at the newline. A comma, a space,
                    # or the end of the line is the same lock. A newline used
                    # to fail this test, so a one-class line locked nobody.
                    if rest == "" or rest[0] in ", \n\r\t" or rest[0].isupper():
                        names.append(key)
                        after = rest.lstrip(" ,\n\r\t")
                        hit = True
                        break
            if not hit:
                break
        if names:
            TIP_CLASS_LOCK[int(_id)] = set(names)

# Forever tier and dungeon-set pieces exist in more than one spec version.
# The Classes: line is the same for every version, so the hunt keeps only
# the version for that spec. Hyjal crafts share the token itemset. Dungeon
# set versions share one itemset and one set name, so those locks are ids.
TIER_SET_LOCK = {}
TIER_ITEM_LOCK = {}
_TIER_LOCK_PATH = os.path.join(G, "tier_spec_locks.json")
if os.path.exists(_TIER_LOCK_PATH):
    _tier_locks = json.load(open(_TIER_LOCK_PATH, encoding="utf-8"))
    for _sid, _row in (_tier_locks.get("itemsets") or {}).items():
        TIER_SET_LOCK[int(_sid)] = (_row["class"], set(_row["specs"]))
    for _iid, _row in (_tier_locks.get("items") or {}).items():
        TIER_ITEM_LOCK[int(_iid)] = (_row["class"], set(_row["specs"]))

def tier_spec_ok(it, cls, spec):
    lock = TIER_ITEM_LOCK.get(it["id"])
    if not lock:
        lock = TIER_SET_LOCK.get(it.get("itemset") or 0)
    if not lock:
        return True
    return cls == lock[0] and spec in lock[1]

# The hand line on the Forever tooltip. The stored slot can lag it: Bloodrazor,
# Ironfoe, and Krol Blade were stored One-Hand while the client says Main Hand,
# and that put them on rogue, warrior, and hunter off-hand lists. A glued
# line ("Main HandSword") is the same hand.
TIP_HAND = {}
_HAND_LINE = re.compile(r"^(Two-Hand|One-Hand|Main Hand|Off Hand|Held In Off-hand)", re.M)
if os.path.exists(_TIPS_PATH):
    for _id, _row in _tips.items():
        tip = _row.get("tip") if isinstance(_row, dict) else _row
        m = _HAND_LINE.search(tip or "")
        if m:
            TIP_HAND[int(_id)] = m.group(1)

# Class dungeon/raid/ZG/AQ sets whose Forever remakes omit "Classes:" on some
# pieces (Deathmist Robe has no hunt tip; siblings say Classes: Warlock).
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

# Classic class sets are armor. A neck, ring, cloak, or trinket that starts
# with a set word is not that set. Conqueror's Pendant is the Horde caster
# neck from Operation: Death to Angerforge, not Conqueror's Crown.
_SET_NAME_SKIP_SLOTS = {"Neck", "Finger", "Trinket", "Back", "Held", "OffHand", "Ranged"}


def family_class_lock(name, ilvl=0, slot=None):
    """Classic set names stay class-locked even when Forever omits Classes:."""
    if not name or (ilvl or 0) < 50:
        return None
    if slot in _SET_NAME_SKIP_SLOTS:
        return None
    nm = name.lower()
    for prefix, cls in _CLASS_SET_PREFIX:
        # "Redemption Headpiece" is the paladin set. The staff Redemption
        # is the whole name, and it is not that set.
        if nm == prefix:
            continue
        if nm.startswith(prefix) and nm[len(prefix)] in (" ", "'"):
            return {cls}
    for suf, cls in _CLASS_SET_SUFFIX:
        if nm.endswith(suf):
            return {cls}
    return None

# BloodElf/Draenei bits stay so leftover TBC item masks still parse, but they are
# not playable in Forever and are absent from CLASS_RACES and the faction masks.
# Skyborne is on both factions; the bit is unused on Classic items (allowRace=-1
# on Wowhead Forever ingest). Wrong bit only hides Skyborne-only masks, if any.
RACE_BIT={"Human":1,"Orc":2,"Dwarf":4,"NightElf":8,"Undead":16,"Tauren":32,
          "Gnome":64,"Troll":128,"BloodElf":512,"Draenei":1024,"Skyborne":2048}
ALLIANCE=RACE_BIT["Human"]|RACE_BIT["Dwarf"]|RACE_BIT["NightElf"]|RACE_BIT["Gnome"]|RACE_BIT["Skyborne"]
HORDE   =RACE_BIT["Orc"]|RACE_BIT["Undead"]|RACE_BIT["Tauren"]|RACE_BIT["Troll"]|RACE_BIT["Skyborne"]
FACTION_MASK={"Alliance":ALLIANCE,"Horde":HORDE}

# Forever character-create matrix (no Draenei, no Blood Elf). Skyborne shaman is
# Horde-only; Skyborne mage is Alliance-only; Skyborne cannot be paladin/priest/warlock.
R=RACE_BIT
CLASS_RACES={
 "PALADIN":{"Alliance":R["Human"]|R["Dwarf"], "Horde":R["Undead"]},
 "WARRIOR":{"Alliance":R["Human"]|R["Dwarf"]|R["NightElf"]|R["Gnome"]|R["Skyborne"],
            "Horde":R["Orc"]|R["Undead"]|R["Tauren"]|R["Troll"]|R["Skyborne"]},
 "HUNTER" :{"Alliance":R["Human"]|R["Dwarf"]|R["NightElf"]|R["Skyborne"],
            "Horde":R["Orc"]|R["Tauren"]|R["Troll"]|R["Skyborne"]},
 "ROGUE"  :{"Alliance":R["Human"]|R["Dwarf"]|R["NightElf"]|R["Gnome"]|R["Skyborne"],
            "Horde":R["Orc"]|R["Undead"]|R["Troll"]|R["Skyborne"]},
 "PRIEST" :{"Alliance":R["Human"]|R["Dwarf"]|R["NightElf"]|R["Gnome"],
            "Horde":R["Undead"]|R["Troll"]},
 "SHAMAN" :{"Alliance":R["Dwarf"], "Horde":R["Orc"]|R["Tauren"]|R["Troll"]|R["Skyborne"]},
 "MAGE"   :{"Alliance":R["Human"]|R["Gnome"]|R["Skyborne"],
            "Horde":R["Undead"]|R["Troll"]|R["Orc"]},
 "WARLOCK":{"Alliance":R["Human"]|R["Gnome"], "Horde":R["Orc"]|R["Undead"]|R["Troll"]},
 "DRUID"  :{"Alliance":R["NightElf"]|R["Skyborne"], "Horde":R["Tauren"]|R["Skyborne"]},
}

# Faction-exclusive zones. The item and quest tables gate by race, but a vendor
# standing in Darnassus is not race-restricted -- the city is. Without this, a Blood
# Elf paladin's level 1-9 list was drawing on Darnassus, Northshire and Dun Morogh.
# Only the genuinely one-faction zones are listed; contested and Outland zones are
# reachable by both and stay absent.
ALLIANCE_ZONES={"Northshire Valley","Elwynn Forest","Dun Morogh","Coldridge Valley","Kharanos",
 "Teldrassil","Shadowglen","Darnassus","Ironforge","Stormwind City","Loch Modan","Westfall",
 "Darkshore","Redridge Mountains","Duskwood","Dustwallow Marsh - Theramore",
 "Nesingwary's Expedition","Feathermoon Stronghold",
 "Nijel's Point","Refuge Pointe","Sentinel Hill","Lakeshire","Darkshire","Menethil Harbour",
 "Menethil Harbor","Southshore","Chillwind Camp","Booty Bay - Alliance","Astranaar",
 "Auberdine","Talrendis Point","Silverwind Refuge","Forest Song","Theramore Isle"}
HORDE_ZONES={"Valley of Trials","Durotar","Razor Hill","Orgrimmar","Mulgore","Camp Narache",
 "Thunder Bluff","Deathknell","Tirisfal Glades","Brill","Undercity","Silverpine Forest",
 "Sen'jin Village","The Barrens",
 "Camp Mojache","Hammerfall","Kargath",
 "Stonard","Grom'gol Base Camp","Brackenwall Village","Splintertree Post","Zoram'gar Outpost",
 "Valormok"}
# The Barrens is Horde territory. Ratchet and the Crossroads are places in
# that zone, not zones of their own. The zone does not decide a quest, a
# world drop, or a rare. Each quest reward is Horde, Alliance, or both from
# that quest's Side. A world drop or a rare stays on both lists. A vendor
# or a trainer standing in the Barrens stays Horde, unless that seller is
# neutral (the Ratchet names below) or the craft is taught for both factions
# and stores no zone.
RATCHET_VENDORS = {"Vexspindle", "Grazlix", "Lizzarik", "Ironzar"}
# TBC race hubs and Outland towns do not exist in Forever. Deny both factions so
# leftover item zones cannot leak after those names left the faction lists.
# Zephras Isle is the shared Skyborne start and stays unlisted (reachable by both).
GONE_ZONES={"Outland","Netherwing Ledge",
 "Azuremyst Isle","Bloodmyst Isle","The Exodar","Ammen Vale",
 "Eversong Woods","Sunstrider Isle","Ghostlands","Silvermoon City","Tranquillien",
 "Honor Hold","Telaar","Temple of Telhamat","Wildhammer Stronghold","Sylvanaar",
 "Toshley's Station","Allerian Stronghold",
 "Thrallmar","Garadar","Falcon Watch","Shadowmoon Village","Zabra'jin",
 "Thunderlord Stronghold","Mok'Nathal Village"}
# Faction-exclusive reputations. The other side cannot earn these, so the
# piece must not show up as something they can buy. Honor Hold, Kurenai,
# Thrallmar, The Mag'har, and Tranquillien are Burning Crusade factions and
# are not in Forever. GONE_ZONES still keeps leftover Outland rows out.
# The Watchers is Side: None. Both factions buy the Winterspring rings.
# Kirin Tor is Side: Alliance. Horde can still earn the standing in the
# City of Dalaran, and Horde has no Kirin Tor vendor. The seller lock is
# Archmage Alvareaux, React Alliance, not this reputation map.
REP_FACTION={
 "The League of Arathor":"Alliance", "Stormpike Guard":"Alliance",
 "Silverwing Sentinels":"Alliance",
 "Theramore Expeditionary Force":"Alliance",
 "The Defilers":"Horde", "Frostwolf Clan":"Horde",
 "Warsong Outriders":"Horde", "Darkspear Raiders":"Horde",
 "Azeroth Commerce Authority":"Alliance",
 "Durotar Supply and Logistics":"Horde",
}
# Vendor-based faction gate. Better than the zone whenever a camp hosts BOTH sides'
# quartermasters -- "Mor'shan Base Camp" holds Illiyana Moonblaze (Alliance) and Kelm
# Hargunth (Horde), so putting that zone in a faction list gated Sentinel's Medallion
# out of Alliance AND out of Horde, leaving it nowhere. Derived, not asserted: a vendor
# is claimed for a side only when its entire prefix-identified stock is that side and
# there are at least three such items. 14 vendors qualify; none stock both sides.
#
# Caretaker's Cape is Alliance while Battle Healer's Cloak is Horde -- those are
# faction pairs sold by Illiyana vs Kelm. Rune of Duty (21567/21568) and Rune of
# Perfection (21565/21566) are the SAME item IDs on both sides; both quartermasters
# sell them. sources.json must not pin npc to Illiyana or npc_ok gates Horde out of
# the only trinkets available at 20-27.
NPC_FACTION=json.load(open(G+"npc_faction.json"))
def npc_ok(src, faction):
    side=NPC_FACTION.get(src.get("npc") or "")
    return side is None or side==faction

# A vendor item belongs to one faction only when every Wowhead seller is that
# faction. A neutral seller, or one seller on each side, stays on both lists.
# Anachronos is left out of this file: both factions turn quests in to him.
_VENDOR_SIDE_PATH = os.path.join(G, "vendor_side.json")
VENDOR_SIDE = {}
if os.path.exists(_VENDOR_SIDE_PATH):
    VENDOR_SIDE = {int(k): v for k, v in json.load(open(_VENDOR_SIDE_PATH, encoding="utf-8")).items()}

def vendor_side_ok(it, faction):
    side = VENDOR_SIDE.get(it["id"])
    return side is None or side == faction

# Wowhead react is [Alliance, Horde]. 1 is friendly, -1 is hostile. A dropper
# who is friendly to one faction and hostile to the other can only be looted
# by the side that can attack them. Dun Garok Rifle is the same keep: Tamra
# Stormpike is friendly to the Alliance, so the rifle is Horde only.
_DROP_FACTION_PATH = os.path.join(G, "drop_faction.json")
DROP_FACTION = {}
if os.path.exists(_DROP_FACTION_PATH):
    DROP_FACTION = {int(k): v for k, v in json.load(open(_DROP_FACTION_PATH, encoding="utf-8")).items()}

def drop_side_ok(it, faction):
    side = DROP_FACTION.get(it["id"])
    return side is None or side == faction

# Wowhead Side: Alliance / Side: Horde. Side: Both is absent, so both factions score it.
# Written by index_coordinates.py --repair-quests.
_QUEST_FACTION_PATH = os.path.join(G, "quest_faction.json")
QUEST_FACTION = {}
if os.path.exists(_QUEST_FACTION_PATH):
    QUEST_FACTION = {int(k): v for k, v in json.load(open(_QUEST_FACTION_PATH, encoding="utf-8")).items()}

def quest_side_ok(it, faction):
    side = QUEST_FACTION.get(it["id"])
    return side is None or side == faction

def rep_ok(it, faction):
    reps = it.get("reqRep") or []
    sides = []
    for r in reps:
        name = r[0] if isinstance(r, (list, tuple)) else r
        side = REP_FACTION.get(name)
        if side:
            sides.append(side)
    # Don Julio's Band requires Stormpike Guard and Frostwolf Clan because
    # each faction buys it from its own quartermaster. The character needs
    # their side's standing, not both.
    if sides and faction in sides and any(side != faction for side in sides):
        return True
    for r in reps:
        name = r[0] if isinstance(r, (list, tuple)) else r
        side = REP_FACTION.get(name)
        if side and side != faction:
            return False
    return True

def zone_ok(zone, faction):
    if not zone: return True
    if zone in GONE_ZONES: return False
    if faction=="Horde"    and zone in ALLIANCE_ZONES: return False
    if faction=="Alliance" and zone in HORDE_ZONES:    return False
    return True

# armour proficiency: (allowed kinds, level at which the heaviest unlocks)
ARMOR_PROF={
 "WARRIOR":{"Cloth":1,"Leather":1,"Mail":1,"Plate":40,"Shield":1,"Buckler":1,"Misc":1},
 "PALADIN":{"Cloth":1,"Leather":1,"Mail":1,"Plate":40,"Shield":1,"Buckler":1,"Misc":1,"Libram":1},
 "HUNTER" :{"Cloth":1,"Leather":1,"Mail":40,"Misc":1},
 "SHAMAN" :{"Cloth":1,"Leather":1,"Mail":40,"Shield":1,"Buckler":1,"Misc":1,"Totem":1},
 "ROGUE"  :{"Cloth":1,"Leather":1,"Misc":1},
 "DRUID"  :{"Cloth":1,"Leather":1,"Misc":1,"Idol":1},
 "PRIEST" :{"Cloth":1,"Misc":1},
 "MAGE"   :{"Cloth":1,"Misc":1},
 "WARLOCK":{"Cloth":1,"Misc":1},
}
AC_SLOTS={"Head","Shoulder","Chest","Wrist","Hands","Waist","Legs","Feet"}
# Level at which the class learns Dual Wield. None = never. Without this gate any
# off-hand-only weapon (InventoryType 22) was a legal off-hand pick from its own
# RequiredLevel -- Left-Handed Brass Knuckles, RequiredLevel 10, sat at rank 1 in a
# level-10 warrior's off hand, ten levels before the character can equip it.
# Dual Wield. None = never. Forever Enhancement has no dual-wield talent and can
# equip 2H without one; shaman off-hand weapons are never legal. Hunter still
# learns Dual Wield at 20 (class trainer).
DUAL_WIELD_LEVEL={"WARRIOR":20,"ROGUE":10,"HUNTER":20}
def dual_wield_level(cls, spec):
    v=DUAL_WIELD_LEVEL.get(cls)
    if isinstance(v,dict): return v.get(spec)
    return v

ARMOR_SLOTS=["Head","Neck","Shoulder","Back","Chest","Wrist","Hands","Waist","Legs","Feet","Finger","Trinket"]
RATING_KEYS={"hit","crit","haste","expertise","defense","dodge","parry","blockRating",
             "resilience","spellHit","spellCrit","spellHaste","hitRanged","critRanged"}
SPELL_OFFENSE_KEYS=("sp","spSchool","spHoly","heal","sp_from_heal","damageDone",
                    "spShadow","spFire","spFrost","spNature","spArcane")
PHYS_OFFENSE_KEYS=("str","agi","ap","rap","feralAp")
TANK_SKILL_KEYS=("defense","dodge","parry","blockRating","blockValue")

def spec_uses_spell_power(w):
    return max((w.get(k, 0) or 0) for k in SPELL_OFFENSE_KEYS) >= 0.05

def item_is_spell_gear(it):
    """A piece whose offense is spell power or healing, with no str/agi/ap.

    A physical spec still ranks it on the stamina, armor, crit, and haste it
    has. Dropping it past the top 8 hid Drape of the Black March from warrior
    and Beast Mastery lists even when that score belonged on the rank list.
    A piece with defense, dodge, parry, or block is tank gear even when it
    also has spell power. Protector's Chain Leggings are that case.
    """
    st = forever_stats(it.get("stats") or {})
    spell = sum((st.get(k, 0) or 0) for k in SPELL_OFFENSE_KEYS)
    spell += st.get("damageDone") or 0
    phys = sum((st.get(k, 0) or 0) for k in PHYS_OFFENSE_KEYS)
    tank = sum((st.get(k, 0) or 0) for k in TANK_SKILL_KEYS)
    return spell > 0 and phys <= 0 and tank <= 0

def item_is_heal_only(it):
    """Healing with no spell damage. A DPS caster should not hunt these."""
    st = it.get("stats") or {}
    if (st.get("heal") or 0) <= 0:
        return False
    for k in ("sp", "damageDone", "spFire", "spFrost", "spNature", "spArcane", "spShadow", "spHoly"):
        if st.get(k):
            return False
    return True

HEALER_SPECS = {
    ("PALADIN", "holy"),
    ("DRUID", "restoration"),
    ("SHAMAN", "restoration"),
    ("PRIEST", "holy"),
    ("PRIEST", "discipline"),
}

def spec_wants_heal(cls, spec_key):
    # Healing Done is a healer stat. Damage specs, including Balance and Shadow,
    # score Damage Done (folded into spell power) and do not treat +healing as power.
    return (cls, spec_key) in HEALER_SPECS

def item_tank_skill_note(it):
    st = it.get("stats") or {}
    notes = []
    for k, lab in (("defense", "Defense"), ("dodge", "Dodge"), ("parry", "Parry"),
                   ("blockRating", "Block"), ("blockValue", "Block Value")):
        v = st.get(k) or 0
        if v:
            n = int(v) if float(v) == int(v) else v
            notes.append("+%s %s" % (n, lab))
    return notes

def slot_for(it, cls):
    s=it["slot"]
    if s in ARMOR_SLOTS: return s
    if s in ("OneHand","TwoHand","MainHand"): return "MainHand"
    if s in ("OffHand","Held","Shield"): return "SecondaryHand"
    if s in ("Ranged","Thrown"): return "Ranged"
    if s=="Relic": return "Ranged"
    return None

def eff_req(it):
    """The level at which this item becomes eligible: its own RequiredLevel. Nothing else.

    This used to add an obtainability gate on top -- for a BoP item, the level of
    the creature that drops it, minus two. The intent was "you cannot realistically
    kill a level 63 boss at 55", but it was wrong twice over. It contradicted the
    ranking policy, which is pure stat score regardless of how gettable something
    is; and it silently delayed 3,748 BoP items past the level Wowhead says they
    are usable from. Might of Menethil (Requires Level 60, dropped by a level 63
    Kel'Thuzad) vanished from level 60 and reappeared at 61, which is exactly the
    discontinuity Henrik spotted at the 60/61 boundary.

    The fix is narrow on purpose. When an item states a RequiredLevel, that number
    is authoritative and nothing may push it later. But 1,400-odd items -- mostly
    quest rewards and raid epics -- carry RequiredLevel 0 in this DB, which does not
    mean "usable at level 1"; it means no requirement was recorded and something
    else does the gating. For those, and only those, the source gate still stands.
    Dropping it for everything made every level-1 band pick raid epics.

    Requirements that gate *obtaining* an item -- boss level, profession skill,
    reputation -- still travel with the pick as `src`, `reqSkills` and `reqRep`, so
    the addon can show them. For an item with a stated RequiredLevel they no longer
    move it to a later level."""
    r=it["rlvl"]
    # A profession skill on the tooltip sets the earliest level that skill
    # can be reached. When the item also states a required level, the later
    # of those two is the wear level. Keeria wore Green Tinted Goggles at 15.
    wear=engineering_wear_level(it)
    if r>0:
        return max(r, wear) if wear else r
    # Fishing 1 is not a level gate. A crafting skill of 75 still starts at 1.
    if wear and not (wear==1 and PROFESSION_NAME.get(it["id"])=="Fishing"):
        return wear
    # No stated requirement. Wowhead agrees these are genuinely unrestricted --
    # 1,369 items of item level 60+ have no "Requires Level" line at all -- so a
    # level 1 character really could equip one if handed it. But most are Binds
    # when Picked Up, so the only real gate is reaching the source, and taking the
    # stated 0 at face value put an item level 55 chest (Hakkari Breastplate) at
    # rank 1 for level 1. Fall back to the source gate, backstopped by the typical
    # RequiredLevel of items at that item level -- the median over the ~28.5k items
    # that do state one, so it is measured rather than picked.
    return max(1, srcs[str(it["id"])].get("gateLevel") or 0, ILVL_FLOOR.get(str(it["ilvl"]), 0))

# Profession ranks in Forever: Journeyman at level 10 takes skill to 150,
# Expert at 20 takes it to 225, Artisan at 35 takes it to 300 (Wowhead's
# Forever Engineering guide, 26 Nov 2026). The skill is read from the
# "Requires <Profession> (N)" line on the stored tooltip, not from reqSkills:
# a stored skill can disagree with the live tooltip. Goblin Rocket Boots
# store Engineering 225, and the Forever tooltip has no such line.
ENGINEERING_RANK_LEVEL = ((75, 1), (150, 10), (225, 20), (300, 35))
# Bind on pickup, and the Goblin or Gnomish specialization starts at level 30.
ENGINEERING_SPECIALIZATION = {10542, 10543, 10545}
PROFESSION_SKILL = re.compile(
    r"^Requires (Engineering|Blacksmithing|Leatherworking|Tailoring|Alchemy|"
    r"Enchanting|Mining|Skinning|Herbalism|Jewelcrafting|Inscription|"
    r"First Aid|Cooking|Fishing) \((\d+)\)",
    re.M,
)
ENGINEERING_WEAR = {}
PROFESSION_WEAR = {}
PROFESSION_NAME = {}
if os.path.exists(_TIPS_PATH):
    for _id, _row in json.load(open(_TIPS_PATH, encoding="utf-8")).items():
        _tip = _row.get("tip") if isinstance(_row, dict) else _row
        _m = PROFESSION_SKILL.search(_tip or "")
        if _m and str(_id).isdigit():
            PROFESSION_WEAR[int(_id)] = int(_m.group(2))
            PROFESSION_NAME[int(_id)] = _m.group(1)
            if _m.group(1) == "Engineering":
                ENGINEERING_WEAR[int(_id)] = int(_m.group(2))

def engineering_wear_level(it):
    """The level a profession skill on the tooltip can be reached, or 0."""
    skill = ENGINEERING_WEAR.get(it["id"]) or PROFESSION_WEAR.get(it["id"])
    if not skill:
        return 0
    level = next((lv for cap, lv in ENGINEERING_RANK_LEVEL if skill <= cap), 35)
    if it["id"] in ENGINEERING_SPECIALIZATION:
        level = max(level, 30)
    return level

# PvP rank rewards are faction-exclusive, but the gate is the quartermaster, not the
# item: every one of these carries AllowableRace = -1, so Field Marshal's Plate Helm
# and Warlord's Plate Headpiece both sat in both factions' level-60 lists. Same shape
# as the class lock living on the quest (R8) -- the restriction is one join away from
# the item row.
#
# The side of each name family is DERIVED, not remembered: for every rank-set prefix,
# look at which quartermaster the world DB says sells it. A prefix is gated only when
# every vendor row for it is on one side. "Sergeant's" has items on both and is left
# ungated; "Knight's", "Commander's", "Corporal's" and "Senior Sergeant's" have no
# vendor row at all and are also left ungated. See pvp_prefix_faction.json.
PVP_PREFIX = json.load(open(G+"pvp_prefix_faction.json"))
_PVP_ORDER = sorted(PVP_PREFIX, key=len, reverse=True)
# A rank title gates a vendor purchase. A drop or a world drop with that
# name is loot both factions can take, unless drop_faction says otherwise.
# Sentinel's Gloves are the case: the plan drops in Sunken Temple for both.
PVP_DROP_SOURCES = {"boss_drop", "raid_trash", "world_drop", "rare_npc"}

# Legionnaire's Leggings starts with a Horde rank title. Forever sells it to
# both factions: Grazlix, Vrang Wildgore, Robert Aebischer, and Morg Gnarltree.
PVP_NAME_BOTH_VENDOR = {4816}

def pvp_side(name, source_type=None, item_id=None):
    # A crafted Protector's or Sentinel's piece is the Merchant's Favor set.
    # The same words are also an Alliance PvP family. The craft is made by
    # both factions, so the rank-title gate does not apply to a profession.
    # A quest reward follows that quest's Side. Scout's Cloak is an Alliance
    # quest, and Protector's Armguards are a Horde quest, whatever the name.
    if source_type == "profession" or source_type == "quest_reward" or source_type in PVP_DROP_SOURCES:
        return None
    if item_id in PVP_NAME_BOTH_VENDOR:
        return None
    # Premier is the Forever name in front of the same rank title.
    if name.startswith("Premier "):
        name = name[8:]
    for p in _PVP_ORDER:
        if name.startswith(p): return PVP_PREFIX[p]
    return None

# Rune Broker librams, idols, and totems are not hunts. Wowhead Forever
# still marks them unconfirmed. A rescore must not put them back.
RUNE_BROKER_ALLIANCE = {205420, 208849, 208851, 211472}
RUNE_BROKER_HORDE = {206381, 206382, 206386, 206387, 206388, 225838}
RUNE_BROKER_BOTH = {206954, 208414, 208689, 210534, 220915, 227444}
RUNE_BROKER_RELICS = RUNE_BROKER_ALLIANCE | RUNE_BROKER_HORDE | RUNE_BROKER_BOTH

def eligible(it, cls, spec, level, faction, prof, wsubs):
    # Level-30 copies of Molten Core gear. The level-60 ids stay eligible.
    if it["id"] in BETA_COPIES or it["id"] in RUNE_BROKER_RELICS:
        return False
    src=srcs[str(it["id"])]
    if src.get("npc") == "Rune Broker":
        return False
    if not src["obtainable"]: return False
    # Classic rank-titled epics stay out. The Premier epics are hunts.
    if season1_epic_unavailable(it): return False
    if season1_rare_unavailable(it, src.get("sourceType")): return False
    # Scarlet Enclave sets and the Ahn'Qiraj signet rings. The client has
    # some of these rows, so a missing-item refresh must not score them.
    if unreleased_content(it): return False
    if it.get("temporary"): return False        # conjured / duration-limited, not gear
    nm=(it.get("name") or "").lower()
    if "test copy" in nm or "animation as" in nm:
        return False
    if eff_req(it)>level: return False
    ac=it["allowClass"]
    if ac not in (-1,0) and not (ac & CLASS_BIT[cls]): return False
    # Forever remakes often have AllowableClass -1, but the tooltip says
    # "Classes: Priest". Virtuous Robe must not score for mage/warlock.
    # The Classes: line is the lock. The set-name fallback is only for a
    # piece whose tooltip omits that line. Vindicator's Belt says Paladin.
    # The name used to win first and file it as warrior.
    locked=TIP_CLASS_LOCK.get(it["id"])
    if not locked:
        locked=family_class_lock(it.get("name"), it.get("ilvl") or 0, it.get("slot"))
    if not locked:
        locked=set()
        for n in (it.get("tipClasses") or []):
            if CLASS_BIT.get(str(n).upper()):
                locked.add(str(n).upper())
    if locked and cls not in locked: return False
    # Grovekeeper Raiment is restoration. Grovekeeper Ferocity is feral.
    # The same split holds for the other classes that turn in more than one
    # version, and for the dungeon-set copies chosen at the turn-in.
    if not tier_spec_ok(it, cls, spec): return False
    # Class lock carried by the quest that grants the item, not by the item itself.
    # Vanilla tier-3 pieces have AllowableClass 32767 ("anyone") but each is handed
    # over by a class-locked quest, so without this a paladin's list happily picked
    # Warrior, Druid, Hunter, Rogue, Priest and Shaman tier 3.
    qc=src.get("questClasses") or 0
    if it["id"] in TEMPEST_WEAPON_IDS:
        qc = CLASS_BIT["SHAMAN"]
    if it["id"] == THANE_HAMMER_ID:
        qc = CLASS_BIT["PALADIN"]
    if qc and not (qc & CLASS_BIT[cls]): return False
    ar=it["allowRace"]
    mask=(CLASS_RACES.get(cls) or {}).get(faction, FACTION_MASK[faction])
    if ar not in (-1,0) and not (ar & mask): return False
    qr=src.get("questRaces") or 0
    if qr and not (qr & mask): return False          # captured all along, never used
    # An open-world rare keeps its pin in whichever zone it patrols, even when
    # that zone is the other faction's leveling territory (Rohh in Redridge).
    # zoneOpen is a world drop that was listed under a subzone name (Tower of
    # Ilgalar). The label is now the parent zone, and the drop stays listed.
    if src.get("zone") in GONE_ZONES:
        return False
    neutral_ratchet = (
        src.get("sourceType") == "vendor" and (src.get("npc") or "") in RATCHET_VENDORS
    )
    # The Barrens is the example, not the only zone. A world drop or a rare
    # is hostile wherever it stands, so Elwynn does not hide a wolf from Horde
    # and the Barrens does not hide a drop from Alliance. A quest is Alliance,
    # Horde, or both from its own Side, never from the zone. A Horde-only
    # hunt stays off Alliance, and the reverse. Only a hunt both factions can
    # get is on both lists. A vendor or a trainer in the other faction's zone
    # stays off unless that seller is neutral or the craft stores no zone.
    if (src.get("sourceType") not in ("rare_npc", "quest_reward", "world_drop")
            and not src.get("zoneOpen")
            and not neutral_ratchet
            and not zone_ok(src.get("zone"), faction)):
        return False
    if not quest_side_ok(it, faction): return False
    if not drop_side_ok(it, faction): return False
    side=pvp_side(it["name"], src.get("sourceType"), it["id"])
    if side and side!=faction: return False
    if not rep_ok(it, faction): return False
    if not npc_ok(src, faction): return False
    if not vendor_side_ok(it, faction): return False
    if it["cls"]==4:                                     # armour / shield / relic
        kind = it["kind"]
        # Inventory type Shield is a shield even when the stored subclass is
        # miscellaneous. Thrash's Trash (276204) is that row. A priest, mage,
        # warlock, druid, rogue, or hunter cannot equip it.
        if it.get("slot") == "Shield" or it.get("inv") == 14:
            kind = "Shield"
        need=prof.get(kind)
        if need is None or level<need: return False
    else:                                                # weapon
        if it["kind"] not in wsubs: return False
    return True

# A stat that only applies against one creature type is not that stat. "Increases
# attack power by 60 when fighting Undead" was parsed as a flat +60 AP, which put
# Gauntlets of Undead Slaying at rank 1 on Hands at level 59 for both DPS specs --
# ahead of a guaranteed epic -- on a bonus that is zero against most of what you
# fight while levelling. Counted at a third, and the condition stays in the
# instruction text so the player can judge it. 41 items carry one.
CONDITIONAL_SHARE = 1/3.0

# A relic's effect names the ABILITY it buffs, and abilities belong to specs. Without
# this, ilvl ordering alone handed every paladin spec the same three healing librams
# and gave a Balance druid healing idols. Keywords are read off the effect text itself
# ("Increases healing done by Flash of Light", "Increases the damage of your Claw and
# Rake abilites"), not invented. A relic naming an ability the spec does not have is
# not eligible for that spec; one naming nothing recognised is kept, which is the
# conservative direction.
RELIC_ABILITIES={
 "PALADIN":{
   "holy":["Flash of Light","Holy Light","Cleanse","Blessing of Light","Holy Shock","Holy Strike"],
   "protection":["Holy Shield","Devotion Aura","block","Consecration","Judgement","Judgment",
                 "Seal of Fury","Holy Strike"],
   "retribution":["Seal","Judgement","Judgment","Holy Strike","Exorcism","Holy Wrath",
                  "Consecration"],
   "shockadin":["Holy Shock","Exorcism","Holy Wrath","Consecration","Seal",
                "Judgement","Judgment","Holy Strike"]},
 "DRUID":{
   "restoration":["Rejuvenation","Healing Touch","Lifebloom","Regrowth","Tree of Life","Swiftmend","Tranquility"],
   "feral":["Claw","Rake","Shred","Rip","Mangle (Cat)","Ferocious Bite","combo point","finishing move"],
   "bear":["Maul","Swipe","Lacerate","Mangle (Bear)","Enrage","Frenzied Regeneration"],
   "balance":["Moonfire","Starfire","Wrath","Insect Swarm","Hurricane"]},
 "SHAMAN":{
   "restoration":["Lesser Healing Wave","Healing Wave","Chain Heal","Water Shield","Riptide"],
   "elemental":["Lightning Bolt","Chain Lightning","Earth Shock","Flame Shock","Frost Shock",
                "Shock"],
   "enhancement":["Stormstrike","Windfury","Shock","Lightning Bolt","Maelstrom"],
   "enhancement_tank":["Rockbiter","Stormstrike","Shock","Earth Shock","Flame Shock",
                      "Frost Shock","Lightning Shield"]},
}
def relic_ok(it, cls, spec):
    """True if this relic's effect names an ability the spec actually uses."""
    tbl=RELIC_ABILITIES.get(cls)
    if not tbl or spec not in tbl: return True
    text=" ".join(it.get("effects") or [])
    if not text: return True
    low=text.lower()
    # "Mangle" without a form is both feral forms. A line that names the
    # other form stays off this spec.
    if cls=="DRUID" and spec=="feral" and "mangle (bear)" in low and "mangle (cat)" not in low:
        return False
    if cls=="DRUID" and spec=="bear" and "mangle (cat)" in low and "mangle (bear)" not in low:
        return False
    mine=[k for k in tbl[spec] if k.lower() in low]
    if spec in ("feral","bear") and "mangle" in low and "mangle (cat)" not in low and "mangle (bear)" not in low:
        mine.append("Mangle")
    if mine: return True
    every=set()
    for v in tbl.values(): every.update(v)
    return not any(k.lower() in low for k in every)   # names nothing -> keep

STAT_LABEL={"sta":"Stamina","int":"Intellect","str":"Strength","agi":"Agility",
 "spi":"Spirit","ap":"Attack Power","heal":"Healing","sp":"Spell Damage and Healing",
 "sp_from_heal":"Spell Damage","spSchool":"Spell Damage","spHoly":"Holy Damage",
 "crit":"Crit","spellCrit":"Crit","hit":"Hit","spellHit":"Spell Hit","haste":"Haste",
 "defense":"Defense","dodge":"Dodge","blockRating":"Block",
 "mp5":"Mana per 5","resArcane":"Arcane Resistance","resNature":"Nature Resistance",
 "resFire":"Fire Resistance","resFrost":"Frost Resistance","resShadow":"Shadow Resistance",
 "damageDone":"Spell Damage","spShadow":"Shadow Spell Power","spFire":"Fire Spell Power",
 "spFrost":"Frost Spell Power","spNature":"Nature Spell Power","spArcane":"Arcane Spell Power"}
def fmt_range(lo,hi):
    """'+11-13 Healing, +4-5 Spell Damage' -- what the roll can actually come out as,
    so the addon shows the range rather than implying the jackpot."""
    parts=[]
    for k,h in sorted(hi.items(), key=lambda kv:-kv[1]):
        l=lo.get(k,h)
        lbl=STAT_LABEL.get(k,k)
        parts.append("+%d %s"%(h,lbl) if l==h else "+%d-%d %s"%(l,h,lbl))
    return ", ".join(parts)

ROLL_POLICY="bestRoll"       # bestRoll | expectedValue | chanceFloor
CHANCE_FLOOR=1.0             # used by chanceFloor policy (% for the whole suffix family)

# The sheet number is the score. Do not multiply stamina, health, hp5, armor,
# intellect, spirit, mp5, or mana by level. A hidden x3 / x2 made the hunt
# disagree with the Google Sheet. scripts/ci/check_no_leveling_multipliers.py
# fails if this function stops returning the sheet row.
# Levels 1-59 pass the weights.json row. Level 60 passes the weights_60.json
# row. This function copies whichever row it is given.
def weights_at_level(base_w, level):
    return dict(base_w)

def spec_row(cls, spec_key, level):
    """The spec block for this level. 60 reads weights_60.json."""
    table = W60 if level >= 60 else W
    return table[cls][spec_key]

# Forever combat: one Hit, one Crit, one Haste. Spell crit and spell haste
# fold into those, and so does ranged crit. Spell hit and ranged hit stay
# their own percents. Spell hit uses the Spell hit weight. Ranged hit uses
# the Ranged hit weight. The stored point is the percent. The weight is per
# 1%. Against the old rating scale that is crit ×14, haste ×10, dodge ×12,
# parry ×15, expertise ×10, and hit ×5 (the ×10 hit scale was halved).
# Do not multiply the sheet again.
# Armour pen and resilience stay dead.
# Heal-only tooltips still grant SP at 1/3 (Blizzard rule); combined
# "healing + damage" lines already carry sp_from_heal -- take the larger.
UNIFIED_STAT={"spellCrit":"crit","critRanged":"crit",
              "spellHaste":"haste"}
DEAD_STATS=("armorPen", "resilience")

def _stat_penalty(line):
    """An Equip line that takes a chance away. It is scored as a negative stat,
    not as a proc that adds points, and the parchment does not call it a benefit."""
    low = (line or "").strip().lower()
    return low.startswith("equip:") and "decreases your chance" in low


def forever_stats(st):
    out=dict(st or {})
    for src,dst in UNIFIED_STAT.items():
        if src in out:
            out[dst]=out.get(dst,0)+out[src]
            out[src]=0
    for k in DEAD_STATS:
        if k in out:
            out[k]=0
    # Damage Done (rtg 42) is spell damage only. Fold into sp for scoring so
    # casters value it like Spell Power. Healers still get `heal` separately.
    dmg = out.get("damageDone") or 0
    if dmg:
        out["sp"] = (out.get("sp") or 0) + dmg
        # sc() runs forever_stats again. Leaving damageDone in place counted it twice.
        out["damageDone"] = 0
    heal = out.get("heal") or 0
    # Heal-only items grant 1/3 SP. A piece that already has Damage Done does not
    # also convert its Healing Done; that number is for healers.
    explicit_sp = out.get("sp") or 0
    if heal and explicit_sp == 0:
        out["sp_from_heal"] = max(out.get("sp_from_heal") or 0, heal / 3.0)
    return out

def _effect_score_rows():
    path = os.path.join(G, "effect_scores.json")
    try:
        raw = json.load(open(path, encoding="utf-8"))
    except OSError:
        return {}
    return raw.get("items") or {}


# The accepted rows of the "On use & hit effect items" sheet tab.
# pull_effect_scores.py writes the file.
EFFECT_SCORES = _effect_score_rows()


def sheet_effect_points(it, cls, spec_key, level):
    """This item's effect score from the sheet, or None when it is not accepted.

    An accepted item is scored from the sheet alone. A spec with no number on
    that row gets 0."""
    row = EFFECT_SCORES.get(str(it.get("id")))
    if row is None:
        return None
    pair = ((row.get("values") or {}).get(cls) or {}).get(spec_key)
    if not pair:
        return 0.0
    return float(pair[1] if level >= 60 else pair[0])


def effect_points(it, cls, spec_key, wl, proc_dw, level, on_use_only=False):
    """Points for a Use, chance-on-hit, or when-struck effect. One source, once.

    The effects sheet is the score. An item the sheet does not list scores 0."""
    listed = sheet_effect_points(it, cls, spec_key, level)
    if listed is not None:
        return listed
    return 0.0


def _level60_stats(it, level):
    """Stats the score uses. Percent lines count as that percent at every level."""
    from equip_percents import merge_equip_percents
    base = forever_stats(it.get("stats") or {})
    effects = it.get("effects") or []
    if level >= 60:
        equip = "\n".join(e for e in effects if e.lower().startswith("equip:")).lower()
        for line in effects:
            low = line.lower()
            if not low.startswith("use:"):
                continue
            # Earthstrike stores the on-use 280 attack power as a passive stat
            # and the proc model prices the use again. A Use amount with no Equip
            # line is not a passive.
            m = re.search(r"attack power by (\d+)", low)
            if m and "attack power" not in equip:
                if base.get("ap", 0) <= float(m.group(1)) + 0.01:
                    base["ap"] = 0
    merge_equip_percents(base, effects)
    return base

def best_variant(it, w, level, rscale, fold_rap=False):
    """-> (score, suffixName or None, chance or None, statsUsed)

    No level scaling on rating stats. Ratings do buy more percent at low level,
    but the relative value of a primary stat point rises even faster there (base
    weapon damage and attack power are tiny), so scaling only ratings made them
    wildly overvalued below 60. Keeping every weight level-invariant is both
    simpler and closer to the truth.
    """
    base=_level60_stats(it, level)
    def sc(st):
        folded = forever_stats(st)
        if fold_rap:
            rap = folded.get("rap") or 0
            if rap:
                folded["ap"] = (folded.get("ap") or 0) + rap
                folded["rap"] = 0
        # Ranged attack power uses the rap weight. Hunters set that equal to
        # attack power. Every other class leaves it at 0, so a ranged attack
        # power line is not scored as attack power.
        t=0.0
        for k,v in folded.items():
            wt=w.get(k,0.0)
            if not wt: continue
            t+= v*wt
        return t
    bs=sc(base)
    vs=rand.get(str(it["id"]))
    if not vs: return bs, None, None, base, None, bs, None, None
    if ROLL_POLICY=="expectedValue":
        ev=bs; tot=0.0
        for v in vs:
            merged=dict(base)
            for k,x in v["stats"].items(): merged[k]=merged.get(k,0)+x
            merged=forever_stats(merged)
            ev+= (sc(merged)-bs)*v["chance"]/100.0; tot+=v["chance"]
        return ev, "<random roll>", round(tot,2), base, round(tot,2), ev, None, None
    # RANK and DISPLAY the jackpot (top of the winning suffix range).
    #
    # A green "of Agility" that can roll +7 Agi (~9.5%) is BiS if that roll lands.
    # Expected-value ranking hid it at ~2.68 while the hunt name still said of Agility
    # -- the player never saw the real #1. Slim odds stay on the row as suffixChance;
    # they do not bury the item. Each suffix is itself a RANGE: hunt target and rank
    # both use the TOP of that range ("+6-7 Agility" -> +7).
    best=None
    for v in vs:
        if ROLL_POLICY=="chanceFloor" and (v.get("chanceAny") or 0)<CHANCE_FLOOR: continue
        hi=v["stats"]; lo=v.get("statsMin") or hi
        mHi=dict(base)
        for k,x in hi.items():  mHi[k]=mHi.get(k,0)+x
        mHi=forever_stats(mHi)
        s2=sc(mHi)
        if best is None or s2>best[0]: best=(s2,v["suffix"],v.get("chance"),mHi,v.get("chanceAny"),lo,hi,v.get("suffixId"))
    if not best or best[0]<=bs: return bs, None, None, base, None, bs, None, None
    # score = jackpot; suffix/chance/stats = that same roll; 6th = jackpot again
    # (legacy notable-shelf slot; gain is now zero because rank == display);
    # 7th = the printable range, so the addon shows "+6-7 Agility" not just "7".
    return best[0], best[1], best[2], best[3], best[4], best[0], fmt_range(best[5],best[6]), best[7]

# ---------------------------------------------------------------------------
# Obtainability exclusions. Built by obtainability.py, which traces each item's
# acquisition chain in the world DB and reports dead ends. Two tiers:
#
#   AUTO -- items whose ONLY source is a quest titled "BETA ..." / "TEST ...".
#           Unambiguous test content; excluded without review.
#   HAND -- craft dead ends (a pattern item exists but drops from nothing). This
#           rule is right but not perfectly reliable, because npc_vendor and
#           npc_trainer in this DB are incomplete. Every one is checked against
#           Wowhead before being added here.
#
# Verified against Wowhead, kept OUT:
#   15141 Onyxia Scale Breastplate  -- "This item is not available to players"
#    6730 Ironforge Chain           -- "the actual recipe ... is no longer available"
#    2867 Rough Bronze Bracers      -- "no way to make or find this item. A way to
#                                       learn the recipe was never made"
# Verified against Wowhead, kept IN (do NOT add):
#    7929 Orcish War Leggings       -- plans come from the Horde quest "The Old Ways"
#   15138 Onyxia Scale Cloak        -- The Journey Has Just Begun teaches it after the Head of Onyxia turn-in
#                                       in Orgrimmar; this world DB is missing that
#                                       quest reward, so the audit flagged it wrongly.
#   10020 Stormcloth Vest           -- inconclusive; only player speculation. Left in
#                                       and surfaced in the review page instead.
# Not obtainable yet. Ashbringer's quest is not finished in the game.
# The four Atiesh staves need Naxxramas, which is not open.
# 22589 mage, 22630 warlock, 22631 priest, 22632 druid.
HAND_EXCLUDED={15141, 6730, 2867, 13262, 22589, 22630, 22631, 22632}
# Forever lists these, but they are spells or QA items rather than gear you can hunt.
# 280304 Invisible Dagger is spell 1308095, a hidden dummy aura.
# 24358 is QATest +1000 Spell Dmg Ring. 19503 and 19504 are the 2200 Test swords.
# 254679 Stillwind String is a datamined placeholder, quality 0, no source.
# 287648 Gilded Blademaster's Greatsword is a test item. Item level 1, no source.
SPELL_NOT_GEAR={280304, 24358, 19503, 19504, 254679, 287648}

def hidden_spell_item(it):
    """A hidden spell or an unused placeholder. Not gear a player can hunt."""
    if not it:
        return False
    if it.get("id") in SPELL_NOT_GEAR:
        return True
    name = it.get("name") or ""
    if name.startswith("UNUSED") or name.startswith("[UNUSED]"):
        return True
    if "(DNT)" in name or "[DNT]" in name:
        return True
    if name in ("Placeholder", "Invisible Dagger", "Stillwind String"):
        return True
    low = name.lower()
    # "Test Dagger", "QA Test Ring", "QATest +1000 Spell Dmg Ring".
    # "DNT HEAD" has no parentheses. "Restored Cloth Helm" is the same
    # unsourced placeholder set.
    if low.startswith(("test ", "qa ", "qatest", "dnt ", "restored ")):
        return True
    return False

# The Weapons list (main hand and off hand together) keeps this many names
# per level band. Lower scores stay in items.json and can return if weights change.
WEAPON_LIST_CAP=30
# A lower level is not a reason to drop a piece. It stays while it still
# scores at least this share of the best piece in that slot. The
# three-per-source cap does not remove it. Heavy Woolen Pants stays on
# cloth legs past 22 while it is still in that range.
# Once the character is past the item level, that piece also has to sit
# inside the top VIABLE_LATER names of the band. A level-22 craft can still
# be the hunt at 25. It does not stay as a deep rank at 50. A piece of the
# current item level can still fill out to VIABLE_KEEP.
VIABLE_SHARE=0.25
VIABLE_LATER=30
VIABLE_KEEP=40

def rank_order(r):
    """Score first. An exact tie goes to the higher quality: Taldramir's wisp is
    unscored, so it ties Bough of the World Tree and must still rank above it."""
    return (-r[0], -(r[1].get("quality") or 0), r[1]["id"])

def load_exclusions():
    try: ob=json.load(open("obtainability.json"))
    except FileNotFoundError:
        print(f"  !! obtainability.json missing -- excluding {len(HAND_EXCLUDED)} hand-verified items")
        return set(HAND_EXCLUDED), {}
    auto={int(k) for k in ob.get("questDeadEnd",{})}
    reasons={}
    for k,v in ob.get("questDeadEnd",{}).items(): reasons[int(k)]=v
    for i in HAND_EXCLUDED: reasons.setdefault(i,"verified unobtainable on Wowhead")
    ex=auto|HAND_EXCLUDED
    # never exclude something that also has a real source
    reach=ob.get("sources",{})
    ex={i for i in ex if str(i) not in reach or i in HAND_EXCLUDED}
    flagged={int(k):v for k,v in ob.get("craftDeadEnd",{}).items() if int(k) not in ex}
    print(f"  obtainability: excluding {len(ex)} items ({len(auto)} test-quest, {len(HAND_EXCLUDED)} hand-verified); "
          f"{len(flagged)} craft dead-ends flagged for review, not removed")
    return ex, flagged

EXCLUDED, FLAGGED = load_exclusions()

def slug(s):
    s=unicodedata.normalize("NFKD",s).encode("ascii","ignore").decode()
    return re.sub(r"_+","_",re.sub(r"[^a-z0-9]+","_",s.lower())).strip("_")

# Embrace of the Viper (Forever set 162). Five leather pieces, all from
# Wailing Caverns. Each piece is scored on its own stats first. The 2/3/4/5
# bonuses are not on any one piece, so a chest with no agility never reaches
# the top 3 alone, and the player never sees the set that makes those pieces
# worth wearing.
#
# After the slot lists exist, compare two packages in the same point currency:
#   the five pieces + the set bonuses
#   the best item already chosen for each of those slots
# If the set wins, every piece in that package becomes the hunt for its slot.
# A 4-piece package (the low-health save, no stun) can win when the fifth
# piece is not worth it. Specs that do not melee for a living are not on this
# list: the 5-piece is a melee stun.
EMBRACE_PIECES = {
    6473: "Chest",   # Armor of the Fang, Lord Pythas, req 18
    10410: "Legs",    # Leggings of the Fang, Lord Cobrahn, req 17
    10413: "Hands",   # Gloves of the Fang, Druid of the Fang, req 14
    10412: "Waist",   # Belt of the Fang, Lady Anacondra, req 16
    10411: "Feet",    # Footpads of the Fang, Lord Serpentis, req 17
}
EMBRACE_SPECS = {
    "HUNTER": {"beast_mastery", "marksmanship", "survival"},
    "ROGUE": {"combat", "assassination", "subtlety"},
    "SHAMAN": {"enhancement"},
    "DRUID": {"feral"},
}
# The pieces are item level 19-23. Dream Venom does not scale with the
# wearer, so the stun is priced at this level even when the character is higher.
EMBRACE_ITEM_LEVEL = 22
# The Fang stun stays at 14 agility of white DPS for a cat, even though the
# hunt now prices weapon DPS at 14 attack power (dpsWeight 4.9). Hunters with
# no melee dpsWeight still swing sometimes; that is a smaller share, priced
# off their agility the same way weapon dps is priced off strength at the
# top of this file.

def embrace_bonus(wl, _level, dps_w, spec_key, pieces):
    """Points for wearing `pieces` of Embrace of the Viper. Same currency as stats."""
    pts = 0.0
    if pieces >= 2:
        pts += 10.0 * wl.get("int", 0.0)
    if pieces >= 3:
        pts += 10.0 * wl.get("ap", 0.0)
    if pieces >= 4:
        # 100 health is 10 stamina, paid when you are about to die.
        # The 5-minute lockout is why this is not a permanent aura on top.
        pts += (100.0 / HP_PER_STA) * wl.get("sta", 0.0)
        mana_w = wl.get("mana", 0.0)
        if mana_w:
            pts += 100.0 * mana_w
        elif wl.get("int", 0.0):
            # Classic: 1 intellect = 15 mana. Enhancement weights intellect
            # and leaves raw mana at 0; the 100 mana is still their stat.
            pts += (100.0 / 15.0) * wl.get("int", 0.0)
    if pieces >= 5:
        dw = dps_w or 0.0
        if spec_key == "feral":
            dw = 14.0
        elif dw <= 0 and spec_key in ("beast_mastery", "marksmanship"):
            dw = DPS_PER_STR * wl.get("agi", 0.0)
        if dw > 0:
            # Trash stuns. Raid stuns score 0 because bosses are immune;
            # this set is gone before a raid. One second of white
            # melee per proc, at the default proc rate. Priced at the set's
            # item level so a level-18 stun does not grow into a level-40 one.
            white = EMBRACE_ITEM_LEVEL * 1.05
            pts += white * (PPM_DEFAULT * 1.0 / 60.0) * dw
        # A feral cat is the one swinging. Fourteen agility per white DPS
        # leaves the full set 0.24 short at 23, and the 5-piece is why those
        # slots stay together through that level.
        if spec_key == "feral":
            pts += 1.0
    return pts

def _embrace_cost(per, faction, level, chosen):
    """How many points you give up by wearing `chosen` instead of the best other item."""
    cost = 0.0
    for sl, row in chosen.items():
        best_other = 0.0
        for r in (per.get((faction, level, sl)) or []):
            if r[1]["id"] == row[1]["id"]:
                continue
            best_other = r[0]
            break
        cost += max(0.0, best_other - row[0])
    return cost

def apply_embrace_package(per, faction, level, cls, spec_key, wl, dps_w, found):
    """If the set outscores the mixed best, hunt those pieces."""
    if spec_key not in EMBRACE_SPECS.get(cls, ()):
        return
    if len(found) < 4:
        return
    options = []
    if len(found) == 5:
        options.append(dict(found))
    # Every 4-piece subset. The piece you skip is the one the set does not need.
    if len(found) >= 4:
        slots = list(found)
        for drop in slots:
            if len(found) == 4 and drop:
                options.append(dict(found))
                break
            sub = {sl: row for sl, row in found.items() if sl != drop}
            if len(sub) == 4:
                options.append(sub)
    best = None
    best_margin = None
    for chosen in options:
        n = len(chosen)
        bonus = embrace_bonus(wl, level, dps_w, spec_key, n)
        margin = bonus - _embrace_cost(per, faction, level, chosen)
        # Prefer the full set when it wins. Otherwise the best 4-piece.
        if margin < 0:
            continue
        if best is None or n > len(best) or (n == len(best) and margin > best_margin):
            best = chosen
            best_margin = margin
    if not best:
        return
    bonus = embrace_bonus(wl, level, dps_w, spec_key, len(best))
    share = bonus / float(len(best))
    for sl, row in best.items():
        key = (faction, level, sl)
        cur = [r for r in (per.get(key) or []) if r[1]["id"] != row[1]["id"]]
        promoted = (row[0] + share,) + row[1:]
        cur.insert(0, promoted)
        per[key] = cur[:8]

# Rotmender's Raiment (Forever set 2133). Five cloth pieces from the Ruins
# of Lordaeron, requires 17-19. The item-set page is the bonus list. Two of
# the piece tooltips also print an older pair (+10 Intellect at 2, and 5%
# less threat at 3). The set page and the garb, gloves, and sash do not, so
# those two lines are not scored.
#
#   (2) +5 Shadow Resistance
#   (3) +10 Intellect
#   (4) Below 15% mana, restore 200 mana over 10 sec, once per 5 min.
#       Twice as much in Haunted and Wasteland. That doubling is the zone,
#       not the baseline.
#   (5) Healing spells can add 40 health every 3 sec for 15 sec (200 per
#       proc). The chance is not stated, so this is priced as one proc of
#       health, not as +200 healing power.
ROTMENDER_PIECES = {
    286978: "Chest",   # Rotmender's Garb
    286980: "Waist",   # Rotmender's Sash
    271207: "Legs",    # Rotmender's Leggings
    271214: "Feet",    # Rotmender's Treads
    286979: "Hands",   # Rotmender's Gloves
}
ROTMENDER_SPECS = {
    "PRIEST": {"holy", "discipline"},
    "DRUID": {"restoration"},
    "PALADIN": {"holy"},
    "SHAMAN": {"restoration"},
}

def rotmender_bonus(wl, pieces):
    """Points for wearing `pieces` of Rotmender's Raiment. Same currency as stats."""
    pts = 0.0
    if pieces >= 2:
        pts += 5.0 * wl.get("resShadow", 0.0)
    if pieces >= 3:
        pts += 10.0 * wl.get("int", 0.0)
    if pieces >= 4:
        # 200 mana when you fall under 15%, once per 5 min. Same treatment
        # as Embrace's 100 mana: the lockout is why this is not a permanent
        # aura, and the amount is still their mana.
        mana_w = wl.get("mana", 0.0)
        if mana_w:
            pts += 200.0 * mana_w
        elif wl.get("int", 0.0):
            pts += (200.0 / 15.0) * wl.get("int", 0.0)
    if pieces >= 5 and wl.get("heal", 0.0) > 0:
        pts += (200.0 / HP_PER_STA) * wl.get("sta", 0.0)
    return pts

def apply_rotmender_package(per, faction, level, cls, spec_key, wl, found):
    """If the cloth set outscores the mixed best, hunt those pieces."""
    if spec_key not in ROTMENDER_SPECS.get(cls, ()):
        return
    if len(found) < 4:
        return
    options = []
    if len(found) == 5:
        options.append(dict(found))
    if len(found) >= 4:
        slots = list(found)
        for drop in slots:
            if len(found) == 4 and drop:
                options.append(dict(found))
                break
            sub = {sl: row for sl, row in found.items() if sl != drop}
            if len(sub) == 4:
                options.append(sub)
    best = None
    best_margin = None
    for chosen in options:
        n = len(chosen)
        bonus = rotmender_bonus(wl, n)
        margin = bonus - _embrace_cost(per, faction, level, chosen)
        if margin < 0:
            continue
        if best is None or n > len(best) or (n == len(best) and margin > best_margin):
            best = chosen
            best_margin = margin
    if not best:
        return
    bonus = rotmender_bonus(wl, len(best))
    share = bonus / float(len(best))
    for sl, row in best.items():
        key = (faction, level, sl)
        cur = [r for r in (per.get(key) or []) if r[1]["id"] != row[1]["id"]]
        promoted = (row[0] + share,) + row[1:]
        cur.insert(0, promoted)
        per[key] = cur[:8]

def run(cls, spec_key, levels=range(1,70), factions=("Alliance","Horde")):
    cfg=W[cls][spec_key]
    prof=ARMOR_PROF[cls]; wsubs=set(W[cls]["_weaponSubclasses"])
    notable={}; full60={}; source_alts={}
    pool=[it for it in items.values() if slot_for(it,cls) and it['id'] not in EXCLUDED and it['id'] not in BETA_COPIES and not hidden_spell_item(it)]
    pool=[it for it in pool if (it["id"] in CLASSIC_IDS or it["id"] in FOREVER_SCORE_IDS) and it["id"] not in TBC_ONLY]
    per={}
    for faction in factions:
        for level in levels:
            row=spec_row(cls, spec_key, level)
            w=dict(row["weights"]); style=row["weaponStyle"]; dpsW=row.get("dpsWeight",0.0)
            w["apVs"]=w.get("ap",0.0)*CONDITIONAL_SHARE
            # Defaults to 0, NOT to the melee weight. Warrior carried no dpsWeightRanged key,
            # so it silently inherited dpsWeight -- a warrior's gun was scored as though its
            # damage mattered as much as its axe's. A ranged weapon is a stat stick for every
            # class but the hunter, so a class that really fights with it must say so.
            dpsWRanged=row.get("dpsWeightRanged", 0.0)
            # Points per swing per second. Seal specs want a faster weapon because
            # the seal lands on each hit. DPS already pays for damage per second, so
            # this is only the extra swings. Zero for every spec that does not set it.
            speedW=row.get("speedWeight", 0.0)
            mhKinds=set(row["mainHandKinds"]) if row.get("mainHandKinds") else None
            armorClass=row.get("armorClass") or {}
            rscale=70.0/max(1,level)
            wl=weights_at_level(w, level)
            if cls == "SHAMAN" and spec_key == "enhancement_tank":
                # 1 agility is 2 armor, 1% dodge per 20, and 1% crit per 20.
                # The listed agility weight is the rest. Armor from agility
                # uses the sheet armor weight, the same number as armor on the piece.
                wl["agi"] = (wl.get("agi", 0.0)
                    + 2.0 * wl.get("armor", 0.0)
                    + wl.get("dodge", 0.0) / 20.0
                    + wl.get("crit", 0.0) / 20.0)
            if not spec_wants_heal(cls, spec_key):
                # Healing Done is a healer stat. Damage specs score Damage Done
                # (folded into spell power) and do not treat +healing as spell power.
                wl["heal"] = 0.0
                wl["sp_from_heal"] = 0.0
            buckets=collections.defaultdict(list)
            embrace_found={}
            rotmender_found={}
            for it in pool:
                if not eligible(it,cls,spec_key and spec_key or "",level,faction,prof,wsubs): continue
                sl=slot_for(it,cls)
                if sl=="MainHand":
                    # Optional. A spec sets mainHandKinds only when a weapon type
                    # cannot be equipped. Assassination is daggers in both hands.
                    # Combat and Subtlety do not set this, and the Weapons menu
                    # is where the player turns a type off.
                    if mhKinds and it["kind"] not in mhKinds: continue
                    twoh = it["inv"]==17
                    # Protection wears a one-hander and a shield. A polearm or
                    # two-hand sword with a bad inventory type is still a two-hander.
                    if cls == "PALADIN" and spec_key == "protection" and is_two_hand_item(it):
                        twoh = True
                    if style=="twohand" and not twoh and level>=20: continue
                    # Elemental and restoration wear a staff or a one-hander
                    # and a shield. Holy and Shockadin wear a two-hander or a
                    # one-hander and a shield. The shield style used to drop
                    # every two-hander, so those weapons never reached the hunt.
                    # Protection stays one-hand and shield.
                    if style in ("onehand_shield","onehand_dual") and twoh:
                        keep_two = (
                            (cls == "SHAMAN" and spec_key in ("elemental", "restoration"))
                            or (cls == "PALADIN" and spec_key in ("holy", "shockadin"))
                        )
                        if not keep_two:
                            continue
                if sl=="SecondaryHand":
                    # Retribution is two-hand only. A shield or a held item
                    # is not a hunt for that spec. Holy and Shockadin still
                    # keep a shield beside the two-hander. Protection stays
                    # one-hand and shield.
                    if cls == "PALADIN" and spec_key == "retribution":
                        continue
                    # Assassination cannot put a sword, mace, axe, or fist in the off hand.
                    if mhKinds and it.get("cls") == 2 and it.get("kind") not in mhKinds:
                        continue
                    dw=dual_wield_level(cls,spec_key)
                    canDW = dw is not None and level>=dw
                    if it["cls"]==2 and it["inv"] in (13,22):
                        if not canDW: continue
                    # InventoryType 23 is "Held In Off-hand" -- an orb, tome or stein.
                    # Any class can equip one, but it DISABLES off-hand attacks, so for
                    # anyone who can dual wield it is strictly worse than a weapon.
                    # Hunters never hunt a held item here: the off-hand category is a
                    # second weapon. Enhancement shaman off-hands are shields and held
                    # items, never a weapon.
                    if cls == "SHAMAN" and spec_key == "enhancement" and it.get("cls") == 2:
                        continue
                    if it["inv"]==23 and (canDW or cls == "HUNTER"): continue
                    # Two-hand specs still get a shield list: the log has an Off Hand
                    # row, and a warrior/paladin can swap to a shield. Skipping the
                    # whole slot left Arms/Ret empty from 20 up.
                    if style=="twohand" and level>=20 and it.get("kind") not in ("Shield","Buckler"):
                        continue
                    # Fury dual-wields: the off hand holds a second one-hander, not a
                    # shield. Without this the off-hand list fills with shields, which a
                    # Fury warrior would never equip.
                    # Dual Wield is a level-20 skill. Below 20 a Fury-spec warrior
                    # still holds a shield in the off hand, so excluding shields there
                    # left the list to caster held-in-off-hand junk (Buccaneer's Orb,
                    # Ritual Stein) scoring 1.4 against a shield's 20+.
                    if style=="onehand_dual" and level>=20 and it.get("kind")in("Shield","Buckler"): continue
                s,suf,ch,st,chAny,sBest,srange,sid=best_variant(
                    it, wl, level, rscale, False)
                _roll_gain=sBest-s
                # Armour-class preference. A multiplier, never a filter: Protection strongly
                # favours plate, Retribution mildly. Holy paladin solos in melee, so cloth
                # is penalized and a cloth piece wins only when its healing pays for the
                # missing armor. This was described in the review page from
                # the start but was never actually wired in -- armorClass was None for every
                # spec -- so until now only the raw `armor` stat weight distinguished them,
                # which is far too weak: plate vs leather at level 60 is ~200 armour, worth
                # 3 points to Retribution, nothing against a tier set's stat budget. That is
                # why Hunter and Rogue tier 3 were outranking Paladin tier 2.
                # Only the eight slots that actually have an armour class. Back, Neck,
                # Finger, Trinket and Ranged have none -- every class wears the same
                # cloth cloak -- so applying the Cloth multiplier to a cloak was
                # wrong. It was ranking-neutral (a uniform factor inside one slot,
                # and Back is the only non-armour slot whose kind is in the table),
                # but it made cloak scores look 5x smaller than they are.
                if sl in AC_SLOTS:
                    s *= armorClass.get(it.get("kind"), 1.0)
                # Weapon damage is worth different amounts in different hands. For a
                # hunter BM/MM the RANGED weapon is the weapon -- Auto Shot and Aimed
                # Shot scale off it -- while the melee weapon is a stat stick.
                # Survival swings: that spec sets a real melee dpsWeight. One dpsWeight for both would either price a
                # bow like a sword or a sword like a bow. dpsWeightRanged defaults to
                # dpsWeight, so classes that do not care are unaffected.
                if it["cls"]==2:
                    dw = dpsWRanged if sl=="Ranged" else dpsW
                    # The tooltip damage is the weapon's damage in either hand.
                    # An off-hand copy and an off-hand-only weapon both keep it.
                    if dw: s+= it["dps"]*dw
                    spd = it.get("speed") or 0
                    if speedW and sl not in ("Ranged", "SecondaryHand") and spd > 0:
                        s += speedW * spd
                # A row accepted on the "On use & hit effect items" sheet is that
                # item's effect score. An item that is not accepted scores 0.
                procDw = dpsWRanged if sl=="Ranged" else dpsW
                onUseOnly = (sl in ("Ranged","MainHand","SecondaryHand")
                             and not procDw)
                s+=effect_points(it, cls, spec_key, wl, procDw, level, onUseOnly)
                # RELICS: Totem, Idol, Libram. 108 of them in the dataset and only
                # TWO carry a single stat -- their whole value is an effect line
                # ("Increases healing done by Lesser Healing Wave by up to 80"),
                # which a stat-weight model cannot price at all. Scoring them
                # normally gave every one of them 0, and `if s<=0: continue` then
                # deleted the entire slot: paladin, druid AND shaman all shipped
                # with an empty relic slot and nothing flagged it, because the
                # guide-agreement denominator only counts slots that produced a band.
                #
                # Relics improve strictly within a spell line, so ITEM LEVEL is a
                # genuinely good ordering for them, and at 60 the guide decides.
                # The score is deliberately tiny -- it is an ordering key, not a
                # value -- and scores are only ever compared inside one slot.
                if it["cls"]==4 and it["kind"] in ("Totem","Idol","Libram"):
                    if not relic_ok(it,cls,spec_key): continue
                    # The relic formula reads the same effect line, so an
                    # accepted sheet row keeps its own number instead.
                    listed = sheet_effect_points(it, cls, spec_key, level) is not None
                    rs = 0.0 if listed else RELIC.score_relic(it, cls, spec_key, wl, level)
                    if rs > 0:
                        s = rs
                    elif s <= 0:
                        s = it["ilvl"] * 0.01
                if s>0:
                    row=(s,it,suf,ch,st,chAny,s+_roll_gain,srange,sid)
                    buckets[sl].append(row)
                    if it["id"] in EMBRACE_PIECES:
                        embrace_found[sl]=row
                    if it["id"] in ROTMENDER_PIECES:
                        rotmender_found[sl]=row

                # A one-hander (InventoryType 13) can be held in EITHER hand. slot_for
                # returns one slot per item, so every inv-13 weapon was MainHand-only
                # and the off-hand pool was limited to the handful of items flagged
                # off-hand-only (inv 22). For a dual-wielding Fury warrior that is
                # almost the whole candidate pool missing: the guide's own off-hand
                # list is inv-13 swords and axes (The Hungering Cold, The Castigator,
                # Iblis, Maladath). Give the off hand its own copy of every one-hander.
                #
                # The off-hand copy keeps that same score. Dual wield itself is a
                # level-20 skill.
                # Previously gated on style=="onehand_dual", which meant a hunter --
                # style twohand_or_onehand, because its guide offers both -- never got a
                # single one-hander in the off hand. The right condition is simply
                # "can this class dual wield at this level", whatever its main-hand style.
                # ...but only for a spec that would actually put a WEAPON there.
                # "can this class dual wield" alone was too broad: a protection
                # warrior can dual wield mechanically, so one-handers appeared on its
                # off-hand notable shelf, where the answer is always a shield.
                _dw=dual_wield_level(cls,spec_key)
                # A Forever tooltip that says "Main Hand" is that hand only.
                # InventoryType 13 is the either-hand weapon. Do not copy the other.
                if (it["inv"]==13 and it.get("slot") != "MainHand" and it["cls"]==2
                        and _dw is not None and level>=_dw
                        and style in ("onehand_dual","twohand_or_onehand")):
                    if s>0: buckets["SecondaryHand"].append((s,it,suf,ch,st,chAny,s+_roll_gain,srange,sid))
            for sl,rows in buckets.items():
                rows.sort(key=rank_order)
                # Best item in this slot whose value is an effect the score cannot
                # price, when it did not make the top 3 on stats alone. Thunderfury
                # prints 5 Agility and 8 Stamina and scores 30.9 against a 118-point
                # field, yet Wowhead's tank guide ranks it first in slot for the proc.
                # We do not invent a number for the proc -- we surface the item next to
                # the top 3 and let the player judge.
                # search the whole slot, not just the top 8 we keep, or a proc item
                # scoring 30 against a 118-point field is never even considered
                # Keep the COMPLETE level-60 list. The override matches guide items by
                # name, and truncating to 8 hid any guide pick the model ranked 9th or
                # worse -- which is exactly the case for the items whose value is a
                # proc or a set bonus. Hand of Justice, Onyxia Tooth Pendant and
                # Wristguards of True Flight were all eligible and all invisible.
                if level==60: full60[(faction,sl)]=list(rows)
                ranked_all=rows
                if sl == "SecondaryHand":
                    # Every class and spec: a tooltip "Main Hand" weapon is never
                    # an off-hand hunt. scripts/ci/check_gear.py fails on one.
                    ranked_all = [r for r in ranked_all if not is_mainhand_only(r[1])]
                    rows = ranked_all
                if cls == "SHAMAN" and spec_key == "enhancement" and sl == "SecondaryHand":
                    # Enhancement shows two-handers only. Shields and held items stay off the list.
                    rows = []
                    ranked_all = []
                if cls == "HUNTER" and sl == "SecondaryHand":
                    # Off hand is One-Hand or Off Hand. A Main Hand weapon stays
                    # on the main hand. Same split as a rogue.
                    ranked_all = [r for r in ranked_all if is_either_hand(r[1]) or is_offhand_only(r[1])]
                    rows = ranked_all
                if cls == "ROGUE" and sl == "SecondaryHand":
                    # Off hand is One-Hand or Off Hand, at the same weapon damage.
                    # A tooltip "Main Hand" stays on the main hand. A caster
                    # dagger ranks on that damage against the One-Hand daggers.
                    ranked_all = [r for r in ranked_all if is_either_hand(r[1]) or is_offhand_only(r[1])]
                    rows = ranked_all
                if cls == "WARRIOR" and spec_key == "fury" and sl == "SecondaryHand":
                    # Same off hand as a rogue once Dual Wield is learned.
                    # A shield carried up from the earlier levels drops here.
                    fury_dw = dual_wield_level(cls, spec_key)
                    if fury_dw is not None and level >= fury_dw:
                        ranked_all = [r for r in ranked_all if is_either_hand(r[1]) or is_offhand_only(r[1])]
                        rows = ranked_all
                split_hands = sl == "MainHand" and cls == "HUNTER"
                dw_level = dual_wield_level(cls, spec_key)
                enh_two_only = sl == "MainHand" and cls == "SHAMAN" and spec_key == "enhancement"
                elem_both = sl == "MainHand" and (
                    (cls == "SHAMAN" and spec_key in ("elemental", "restoration"))
                    or (cls == "PALADIN" and spec_key in ("holy", "shockadin"))
                )
                if split_hands:
                    # Two-handers, then one-handers. A One-Hand weapon stays on
                    # the main hand after Dual Wield, and it is also on the off
                    # hand. An Off Hand weapon stays off this list.
                    two = unique_name_rows([r for r in ranked_all if is_two_hand_item(r[1])], 4)
                    one = unique_name_rows(
                        [r for r in ranked_all if hunter_main_one_hand(r[1], level, dw_level)], 4)
                    rows = two + one
                elif enh_two_only:
                    rows = unique_name_rows([r for r in ranked_all if is_two_hand_item(r[1])], 8)
                elif elem_both:
                    # Keep two-handers beside one-handers. A pure top-8 was
                    # all one-handers, so the two-hand filter had nothing to
                    # show. Shamans reserve staves inside that two-hand slice
                    # so a mace does not crowd out Odo's Ley Staff.
                    if cls == "SHAMAN":
                        staves = unique_name_rows(
                            [r for r in ranked_all if r[1].get("kind") == "Staff"], 2)
                        other_two = unique_name_rows(
                            [r for r in ranked_all if is_two_hand_item(r[1]) and r[1].get("kind") != "Staff"], 2)
                        two = staves + other_two
                    else:
                        two = unique_name_rows([r for r in ranked_all if is_two_hand_item(r[1])], 4)
                    one = unique_name_rows([r for r in ranked_all if not is_two_hand_item(r[1])], 4)
                    rows = sorted(two + one, key=rank_order)
                else:
                    rows=unique_name_rows(rows, 8)
                # Spell-power pieces stay in this list and take whatever rank
                # their score earns. There is no separate notable shelf.
                if sl == "MainHand" and style == "twohand_or_onehand" and not split_hands:
                    rows = pair_weapon_styles(rows)
                rows = rows[:8] + carry_through_ilvl(
                    per.get((faction, level - 1, sl)), rows[:8], level, sl, cls, spec_key)
                # Anything still within a quarter of the best stays, including
                # a lower-level craft the source cap would have dropped.
                # Past its item level it only stays inside the top 30.
                if rows:
                    floor = max(r[0] for r in rows) * VIABLE_SHARE
                    have = {r[1]["id"] for r in rows}
                    names = {hunt_name_key(r[1]) for r in rows}
                    skip_spell = not spec_uses_spell_power(wl)
                    for r in ranked_all:
                        if r[0] < floor:
                            break
                        it = r[1]
                        ilvl = it.get("ilvl") or 0
                        later = ilvl and ilvl < level
                        if len(rows) >= VIABLE_KEEP:
                            break
                        if later and len(rows) >= VIABLE_LATER:
                            continue
                        if it["id"] in FOREVER_MISSING or it["id"] in have or hunt_name_key(it) in names:
                            continue
                        if slot_rejects_item(it, sl, cls, spec_key, level, dw_level, skip_spell):
                            continue
                        have.add(it["id"])
                        names.add(hunt_name_key(it))
                        rows.append(r)
                    head, tail = rows[:8], rows[8:]
                    tail.sort(key=rank_order)
                    rows = head + tail
                    kept = []
                    for r in rows:
                        ilvl = r[1].get("ilvl") or 0
                        if ilvl and ilvl < level and len(kept) >= VIABLE_LATER:
                            continue
                        kept.append(r)
                    rows = kept
                # Last level's weapons can fill the kept list. A weapon that
                # first scores at this level still enters when it ranks inside
                # the top 30. Eskhandar's Right Claw is that case at 60.
                if sl in ("MainHand", "SecondaryHand") and ranked_all:
                    have = {r[1]["id"] for r in rows}
                    names = {hunt_name_key(r[1]) for r in rows}
                    skip_spell = not spec_uses_spell_power(wl)
                    for r in ranked_all[:VIABLE_LATER]:
                        it = r[1]
                        if it["id"] in FOREVER_MISSING or it["id"] in have or hunt_name_key(it) in names:
                            continue
                        if slot_rejects_item(it, sl, cls, spec_key, level, dw_level, skip_spell):
                            continue
                        rows.append(r)
                        have.add(it["id"])
                        names.add(hunt_name_key(it))
                    # A faction can have two extra weapons, which pushes the
                    # next weapon to place 31. Carry-through can still leave a
                    # weaker weapon inside the stored 30. Keep a weapon whose
                    # score beats that 30th place. Warlord's Axe is that case
                    # for Alliance protection at 53.
                    ordered = sorted(rows, key=rank_order)
                    if len(ordered) >= VIABLE_LATER:
                        cutoff = ordered[VIABLE_LATER - 1][0]
                        for r in ranked_all[VIABLE_LATER:]:
                            if r[0] <= cutoff:
                                break
                            it = r[1]
                            if it["id"] in FOREVER_MISSING or it["id"] in have or hunt_name_key(it) in names:
                                continue
                            if slot_rejects_item(it, sl, cls, spec_key, level, dw_level, skip_spell):
                                continue
                            rows.append(r)
                            have.add(it["id"])
                            names.add(hunt_name_key(it))
                    head, tail = rows[:8], rows[8:]
                    tail.sort(key=rank_order)
                    rows = head + tail
                rows = keep_missing_weapon_types(
                    rows, ranked_all, sl, cls, spec_key, level, dw_level)
                # A token piece and its crafted copy share a name. The source
                # cap can skip the higher token and then keep the weaker craft.
                # The same-name pass sorts by score, which would put the
                # staves back in front of the one-hand. Pair again after it.
                rows = prefer_higher_same_name(rows, ranked_all)
                if sl == "MainHand" and style == "twohand_or_onehand" and not split_hands:
                    rows = pair_weapon_styles(rows)
                per[(faction,level,sl)]=rows
                # Alternates for the source filter. The shipped top stays as
                # ranked above. The tail is weapons kept through their item
                # level. These extras are the next items of each source, so a
                # filtered list can still fill three hunts.
                held_ids={r[1]["id"] for r in rows}
                held_names={hunt_name_key(r[1]) for r in rows}
                # A source that already has three pieces in the scored list
                # does not add weaker ones past them. That cap used to drop
                # Heavy Woolen Pants and keep a much lower score from a
                # source that had nothing in the list.
                counts={}
                for r in rows:
                    src=(srcs.get(str(r[1]["id"])) or {}).get("sourceType") or "unknown"
                    counts[src]=counts.get(src,0)+1
                extra=[]
                for r in ranked_all:
                    it=r[1]
                    if it["id"] in FOREVER_MISSING or it["id"] in held_ids or hunt_name_key(it) in held_names:
                        continue
                    if cls == "HUNTER" and sl == "MainHand" and not is_two_hand_item(it) and not is_mainhand_only(it):
                        if not hunter_main_one_hand(it, level, dw_level):
                            continue
                    # Past its item level, a piece is on the list only when the
                    # scored pass kept it inside the top 30. Do not add it back
                    # here, or a level-22 craft returns as a deep rank at 50.
                    ilvl = it.get("ilvl") or 0
                    if ilvl and ilvl < level:
                        continue
                    if cls == "HUNTER" and sl == "SecondaryHand" and not (is_either_hand(it) or is_offhand_only(it)):
                        continue
                    if cls == "ROGUE" and sl == "SecondaryHand" and not (is_either_hand(it) or is_offhand_only(it)):
                        continue
                    if cls == "SHAMAN" and spec_key == "enhancement" and sl == "MainHand" and not is_two_hand_item(it):
                        continue
                    if cls == "SHAMAN" and spec_key == "enhancement" and sl == "SecondaryHand":
                        continue
                    if not spec_wants_heal(cls, spec_key) and item_is_heal_only(it):
                        continue
                    src=(srcs.get(str(it["id"])) or {}).get("sourceType") or "unknown"
                    if counts.get(src,0)>=3:
                        continue
                    counts[src]=counts.get(src,0)+1
                    held_ids.add(it["id"]); held_names.add(hunt_name_key(it))
                    extra.append(r)
                extra = prefer_higher_same_name(extra, ranked_all)
                held_ids = {r[1]["id"] for r in rows}
                held_names = {hunt_name_key(r[1]) for r in rows}
                extra = [r for r in extra
                         if r[1]["id"] not in held_ids and hunt_name_key(r[1]) not in held_names]
                source_alts[(faction,level,sl)]=extra
            # Survival wears two one-handers. From Dual Wield the main-hand
            # list ranks that pair against a two-hander. The piece score stays.
            if cls == "HUNTER" and spec_key == "survival":
                dw = dual_wield_level(cls, spec_key)
                if hunter_pairs_one_hand(level, dw):
                    mh = per.get((faction, level, "MainHand"))
                    oh = per.get((faction, level, "SecondaryHand")) or []
                    if mh:
                        per[(faction, level, "MainHand")] = rank_survival_mainhand(mh, oh)
            apply_embrace_package(per, faction, level, cls, spec_key, wl, dpsW, embrace_found)
            apply_rotmender_package(per, faction, level, cls, spec_key, wl, rotmender_found)
    return per,cfg,notable,full60,source_alts

# ---------------------------------------------------------------------------
# Level-60 override.
#
# At exactly level 60 we do not trust the model. Wowhead's Classic-era BiS guides
# for all three paladin specs are the work of people who sim and raid this content,
# and they encode things a stat-weight model structurally cannot see: tier set
# bonuses, proc quality (a world-class proc versus a mediocre one), threat
# mechanics, and hit/defense caps. The effects sheet narrowed that gap -- Thunderfury went
# from 30.9 to 92.2 for Protection -- but it did not close it, and inflating the
# constants until it did would be fitting the answer rather than deriving it.
#
# So at 60 the guide's order wins, and the model only gets a say when it disagrees
# by a wide margin -- Henrik's "as long as nothing in TBC can take a spot in the
# race". A non-guide item must beat the guide's own top pick by DISPLACE_MARGIN to
# claim a slot, which is deliberately hard: these guides are Classic-era, so a TBC
# item genuinely unavailable to their authors is exactly what should be able to win.
#
# Every displacement is logged. Slots the guides do not cover keep the model's
# answer, and so does every level other than 60.
DISPLACE_MARGIN = 0.20
# Only an item that did not exist in Classic may displace a guide entry. This is
# Henrik's rule taken literally: "as long as nothing in TBC can take a spot in the
# race". The guides' authors were looking at the whole of Classic itemisation, so
# when they ranked Avenger's Breastplate above Plated Abomination Ribcage -- buying
# the tier-2 set bonus my model cannot see -- that is a considered judgement and it
# stands. A TBC item is different: they never saw it.
# Membership from the cmangos Classic 1.12 world DB, 17,718 ids, spot-checked both
# directions (Thunderfury and Wraith Blade classic; King's Defender and Gronn-Bone
# Club not).
CLASSIC_IDS = set(json.load(open(G+"classic_item_ids.json")))
# These staves are not in the Classic 1.12 id list. The item pages exist.
# Twisted Bough is the Communing with Dreamers staff. Bough of the World
# Tree and Taldramir, the Whispering Wood have no drop and no quest on
# their pages yet, so they stay unsourced.
FOREVER_SCORE_IDS = {266151, 266152, 266153}
GUIDEFILE = os.path.join(GUIDES_DIR, os.environ.get("GQ_GUIDES","guides.json"))
GUIDES = json.load(open(GUIDEFILE)) if os.path.exists(GUIDEFILE) else {}
_displaced=[]

def guide_tiers(gl):
    """A guide list is either bare names (positional ranking, the old paladin format)
    or [tier, name] pairs carrying the guide's own Rank column. Returns
    (ordered_names, {name: tier}); tier is None for the positional format."""
    if gl and isinstance(gl[0],(list,tuple)):
        return [n for _,n in gl], {n:t for t,n in gl}
    return list(gl), None

def guide_slot_ids(cls, spec, sl):
    """Page ids for this slot, plus the other faction's Premier bow.

    A hunter Off Hand weapon filed on the Main Hand page belongs on the
    off-hand list. The page place stays the Main Hand place.
    """
    page = (FOREVER_BIS.get(cls) or {}).get(spec) or {}
    slots = page.get("slots") or {}
    ids = list(slots.get(sl) or [])
    if cls == "HUNTER" and sl == "SecondaryHand":
        for iid in slots.get("MainHand") or []:
            it = items.get(str(iid)) or items.get(iid)
            if it and is_offhand_only(it) and iid not in ids:
                ids.append(iid)
    if cls == "HUNTER" and sl == "MainHand":
        ids = [iid for iid in ids if not is_offhand_only(items.get(str(iid)) or items.get(iid) or {})]
    out = []
    for iid in ids:
        if iid not in out:
            out.append(iid)
        twin = GUIDE_FACTION_TWIN.get(iid)
        if twin and twin not in out:
            out.append(twin)
    return out


def guide_page_places(cls, spec, sl):
    """Page place for each id on this slot. A faction twin keeps that place."""
    page = (FOREVER_BIS.get(cls) or {}).get(spec) or {}
    slots = page.get("slots") or {}
    places = {}
    if cls == "HUNTER" and sl == "SecondaryHand" and not (slots.get("SecondaryHand") or []):
        for index, iid in enumerate(slots.get("MainHand") or [], 1):
            it = items.get(str(iid)) or items.get(iid) or {}
            if is_offhand_only(it):
                places.setdefault(iid, index)
        return places
    for index, iid in enumerate(slots.get(sl) or [], 1):
        if cls == "HUNTER" and sl == "MainHand":
            it = items.get(str(iid)) or items.get(iid) or {}
            if is_offhand_only(it):
                continue
        places.setdefault(iid, index)
        twin = GUIDE_FACTION_TWIN.get(iid)
        if twin:
            places.setdefault(twin, index)
    return places


def forever_guide_rows(cls, spec, sl, rows):
    """Level-60 Wowhead Forever order for this slot, or None when this spec has no list.

    Matched by item id against every item that can be worn at 60, not the top 8.
    Document order is kept. A name the model scored higher does not move up.
    An id that is not eligible for this faction stays out.
    """
    ids = guide_slot_ids(cls, spec, sl)
    if not ids:
        return None
    by = {}
    for row in rows or []:
        by.setdefault(row[1]["id"], row)
    picks = []
    seen = set()
    for iid in ids:
        if iid in seen:
            continue
        row = by.get(iid)
        if not row:
            continue
        seen.add(iid)
        picks.append(row)
    return picks or None


def guide_override(spec, sl, faction, rows, cls):
    """rows = scored candidates at level 60. -> (picks, origins) or None."""
    gl=(GUIDES.get(spec) or {}).get(sl)
    if not gl: return None
    names, tiers = guide_tiers(gl)
    by={r[1]["name"]:r for r in rows}
    guide=[by[n] for n in names if n in by]
    if not guide: return None
    # With a Rank column, the tier is the guide's judgement and the order inside a
    # tier is not. Wowhead lists The Hungering Cold and Thunderfury both as "Best"
    # main-hand swords; taking them in printed order put Thunderfury second even
    # though it outscores the other by 15%. Sort by (tier, -score) so the guide
    # decides the tier and the model breaks the tie it never made.
    if tiers:
        guide.sort(key=lambda r:(tiers[r[1]["name"]], -r[0], r[1]["id"]))
    other=[r for r in rows if r[1]["name"] not in set(names)]
    picks=list(guide); origin=["guide"]*len(picks)
    other=[r for r in other if r[1]["id"] not in CLASSIC_IDS]
    # The bar is the BEST-SCORING item the guide lists in this slot, not whichever
    # one it happened to rank first. Measuring against guide[0] made the test
    # trivially easy whenever the guide's top pick is an item the model underprices:
    # Kiss of the Spider's whole value is a 20%-attack-speed on-use, which scores
    # 12.2 for Protection, so a 20% margin over *that* let TBC items in even when
    # another item on the same guide list scored four times higher. Mark of the
    # Champion scores 82.5 for Fury -- more than the displacer did.
    gbest = max(guide, key=lambda r:r[0])
    if other and guide and other[0][0] > gbest[0]*(1+DISPLACE_MARGIN):
        picks.insert(0, other[0]); origin.insert(0,"model")
        _displaced.append((spec,sl,faction,other[0][1]["name"],round(other[0][0],1),
                           gbest[1]["name"],round(gbest[0],1)))
        other=other[1:]
    while len(picks)<3 and other:
        picks.append(other[0]); origin.append("model"); other=other[1:]
    picks, origin = unique_name_pairs(picks, origin, 3)
    while len(picks)<3 and other:
        name=other[0][1]["name"]
        if name not in {r[1]["name"] for r in picks}:
            picks.append(other[0]); origin.append("model")
        other=other[1:]
    return picks[:3], origin[:3]

TWO_HAND_KINDS = {"Staff", "Polearm", "Mace2H", "Sword2H", "Axe2H", "FishingPole"}

def is_two_hand_item(it):
    return it.get("inv") == 17 or it.get("slot") == "TwoHand" or it.get("kind") in TWO_HAND_KINDS

def is_weapon_item(it):
    """Item class 2. A shield or a held item says Off Hand too and is not a weapon."""
    return it.get("cls") == 2

def is_mainhand_only(it):
    """Tooltip says Main Hand. One-handed, and it cannot go in the off hand."""
    if not is_weapon_item(it) or is_two_hand_item(it):
        return False
    hand = TIP_HAND.get(it.get("id"))
    if hand:
        return hand == "Main Hand"
    return it.get("slot") == "MainHand" or it.get("inv") == 21

def is_either_hand(it):
    """Tooltip says One-Hand. It can be equipped in either hand."""
    if not is_weapon_item(it) or is_two_hand_item(it) or is_mainhand_only(it):
        return False
    hand = TIP_HAND.get(it.get("id"))
    if hand:
        return hand == "One-Hand"
    return it.get("slot") == "OneHand" or it.get("inv") == 13

def is_offhand_only(it):
    """Tooltip says Off Hand. It cannot go in the main hand."""
    if not is_weapon_item(it) or is_two_hand_item(it) or is_mainhand_only(it) or is_either_hand(it):
        return False
    hand = TIP_HAND.get(it.get("id"))
    if hand in ("Off Hand", "One-Hand", "Main Hand"):
        return hand == "Off Hand"
    return it.get("slot") == "OffHand" or it.get("inv") == 22

def hunter_main_one_hand(it, level, dw):
    """A hunter main hand keeps a Main Hand weapon and a One-Hand weapon.

    A One-Hand weapon is also on the off hand after Dual Wield. An Off Hand
    weapon stays off the main hand. `level` and `dw` stay on the call.
    """
    if is_mainhand_only(it):
        return True
    return is_either_hand(it)

# A Better Ingredient hands out all three rewards. Same ids as
# GQ.Data.QuestGaveAllRewards in Data.lua.
QUEST_GAVE_ALL_REWARDS = {22272, 22274, 22458}
_QUEST_CHOICE = {}

def quest_choice_key(iid):
    """The quest whose rewards are one choice. None for any other source."""
    if iid in _QUEST_CHOICE:
        return _QUEST_CHOICE[iid]
    src = srcs.get(str(iid)) or {}
    key = None
    if src.get("sourceType") == "quest_reward" and iid not in QUEST_GAVE_ALL_REWARDS:
        title = re.sub(r"[\"'`]", "", (src.get("questName") or "").lower())
        key = " ".join(title.split()) or None
    _QUEST_CHOICE[iid] = key
    return key

def same_quest_choice(a, b):
    """Black Menace and Sword of Serenity are one pick from one quest."""
    key = quest_choice_key(a)
    return key is not None and key == quest_choice_key(b)

def hunter_offhand_partner_score(it, off_rows):
    """Best other off-hand weapon for a hunter one-hander.

    The partner is a One-Hand or Off Hand weapon with a different id.
    A Main Hand weapon is not an off-hand partner, and neither is another
    reward choice from the same quest.
    """
    best = None
    iid = it.get("id")
    for row in off_rows or []:
        other = row[1]
        if other.get("id") == iid or same_quest_choice(iid, other.get("id")):
            continue
        if not (is_either_hand(other) or is_offhand_only(other)):
            continue
        if best is None or row[0] > best:
            best = row[0]
    return best or 0.0

def hunter_pairs_one_hand(level, dw=20):
    """Hunters combine two one-hand weapons only from Dual Wield.

    A Main Hand weapon, a One-Hand weapon, and an Off Hand weapon are
    one-handers. A two-hander stays in the main hand and is never paired.
    """
    return dw is not None and level >= dw

def hunter_pair_compare_score(row, off_rows):
    """A two-hander stays the piece. Any one-hander adds its off-hand partner."""
    it = row[1]
    if is_two_hand_item(it):
        return row[0]
    return row[0] + hunter_offhand_partner_score(it, off_rows)

def rank_survival_mainhand(rows, off_rows):
    """Survival from Dual Wield ranks two one-handers against a two-hander.

    The stored score stays the piece. The list order is the pair score, so a
    one-hander plus its best off hand can sit above a higher-scoring two-hander.
    """
    return sorted(
        rows,
        key=lambda r: (
            -hunter_pair_compare_score(r, off_rows),
            -r[0],
            -(r[1].get("quality") or 0),
            r[1]["id"],
        ),
    )

def hand_still_legal(it, sl, cls, spec_key, level, dw):
    """The hand this weapon was kept on is still a hand it can use."""
    if cls == "HUNTER" and sl == "MainHand":
        if is_two_hand_item(it) or is_mainhand_only(it):
            return True
        return is_either_hand(it)
    if sl == "SecondaryHand" and is_mainhand_only(it):
        return False
    if cls == "HUNTER" and sl == "SecondaryHand":
        return is_either_hand(it) or is_offhand_only(it)
    if cls == "ROGUE" and spec_key == "assassination" and sl in ("MainHand", "SecondaryHand"):
        if it.get("kind") != "Dagger":
            return False
    if cls == "ROGUE" and sl == "SecondaryHand":
        return is_either_hand(it) or is_offhand_only(it)
    if cls == "WARRIOR" and spec_key == "fury" and sl == "SecondaryHand":
        # Dual Wield is 20. A shield kept from before that level leaves once
        # the off hand is a second weapon. Below 20 the shield is still legal.
        if dw is not None and level >= dw:
            return is_either_hand(it) or is_offhand_only(it)
        return True
    if cls == "SHAMAN" and spec_key == "enhancement":
        if sl == "SecondaryHand":
            return False
        if sl == "MainHand":
            return is_two_hand_item(it)
    if cls == "PALADIN" and spec_key == "protection" and sl == "MainHand":
        return not is_two_hand_item(it)
    return True

WEAPON_TYPE_OF_KIND = {
    "Dagger": "Dagger",
    "Sword1H": "Sword",
    "Sword2H": "Sword",
    "Axe1H": "Axe",
    "Axe2H": "Axe",
    "Mace1H": "Mace",
    "Mace2H": "Mace",
    "Fist": "Fist",
    "Polearm": "Polearm",
    "Staff": "Staff",
}

def weapon_type_name(it):
    return WEAPON_TYPE_OF_KIND.get(it.get("kind"))

def keep_missing_weapon_types(rows, ranked_all, sl, cls, spec_key, level, dw):
    """A type box only appears when that type is still in the band.

    The best dagger used to be the only one-hand weapon left, so a sword,
    axe, or fist the class can equip had no box. Keep the best eligible
    weapon of each missing type. It is appended, so it does not take rank 1.
    """
    if sl not in ("MainHand", "SecondaryHand") or not ranked_all:
        return rows
    rows = list(rows or [])
    have = {r[1]["id"] for r in rows}
    names = {hunt_name_key(r[1]) for r in rows}

    def hand_key(it):
        kind = weapon_type_name(it)
        if not kind:
            return None
        if is_two_hand_item(it):
            return ("two", kind)
        return ("one", kind)

    present = set()
    for r in rows:
        key = hand_key(r[1])
        if key:
            present.add(key)
    best = {}
    for r in ranked_all:
        it = r[1]
        if it["id"] in have or hunt_name_key(it) in names:
            continue
        if slot_rejects_item(it, sl, cls, spec_key, level, dw, False):
            continue
        key = hand_key(it)
        if not key or key in present:
            continue
        if sl == "SecondaryHand" and key[0] != "one":
            continue
        cur = best.get(key)
        if cur is None or r[0] > cur[0]:
            best[key] = r
    for r in best.values():
        if len(rows) >= VIABLE_LATER:
            break
        rows.append(r)
        have.add(r[1]["id"])
        names.add(hunt_name_key(r[1]))
    return rows

def slot_rejects_item(it, sl, cls, spec_key, level, dw, skip_spell):
    """The piece cannot be worn in this slot for this spec at this level."""
    if sl == "SecondaryHand" and is_mainhand_only(it):
        return True
    if cls == "HUNTER" and sl == "MainHand" and not is_two_hand_item(it) and not is_mainhand_only(it):
        if not hunter_main_one_hand(it, level, dw):
            return True
    if cls == "HUNTER" and sl == "SecondaryHand" and not (is_either_hand(it) or is_offhand_only(it)):
        return True
    if cls == "ROGUE" and spec_key == "assassination" and sl in ("MainHand", "SecondaryHand") and it.get("kind") != "Dagger":
        return True
    if cls == "ROGUE" and sl == "SecondaryHand" and not (is_either_hand(it) or is_offhand_only(it)):
        return True
    if cls == "WARRIOR" and spec_key == "fury" and sl == "SecondaryHand":
        fury_dw = dual_wield_level(cls, spec_key)
        if fury_dw is not None and level >= fury_dw and not (is_either_hand(it) or is_offhand_only(it)):
            return True
    if cls == "SHAMAN" and spec_key == "enhancement" and sl == "MainHand" and not is_two_hand_item(it):
        return True
    if cls == "SHAMAN" and spec_key == "enhancement" and sl == "SecondaryHand":
        return True
    if cls == "PALADIN" and spec_key == "protection" and sl == "MainHand" and is_two_hand_item(it):
        return True
    if not spec_wants_heal(cls, spec_key) and item_is_heal_only(it):
        return True
    return False

def carry_through_ilvl(prev_rows, rows, level, sl, cls, spec_key):
    """Keep a weapon that earned a place until the character passes its item level.

    The next level's top slice used to drop a quest sword the moment one
    newer weapon took the last slot. Past the item level it has to earn
    the place again, so a weak dagger does not linger for ten more levels.
    """
    if sl not in ("MainHand", "SecondaryHand") or not prev_rows:
        return []
    dw = dual_wield_level(cls, spec_key)
    held = {r[1]["id"] for r in rows}
    names = {hunt_name_key(r[1]) for r in rows}
    out = []
    for r in prev_rows:
        it = r[1]
        if it["id"] in held or hunt_name_key(it) in names:
            continue
        ilvl = it.get("ilvl") or 0
        if not ilvl or ilvl < level:
            continue
        if not hand_still_legal(it, sl, cls, spec_key, level, dw):
            continue
        held.add(it["id"])
        names.add(hunt_name_key(it))
        out.append(r)
    return out

def weapon_hand(it, sl):
    """two = two-hand, main = Main Hand, one = One-Hand, off = Off Hand."""
    if sl == "MainHand":
        if is_two_hand_item(it):
            return "two"
        if is_mainhand_only(it):
            return "main"
        if is_either_hand(it):
            return "one"
        return None
    if sl == "SecondaryHand":
        if is_either_hand(it):
            return "one"
        if is_offhand_only(it):
            return "off"
    return None

def pair_weapon_styles(rows):
    """Rank 1 stays the best weapon. Rank 2 is the best of the other hand style.

    A staff at rank 1 used to be followed by two more staves, so the one-hand
    that the off-hand rank 1 pairs with never appeared in the top 3.
    """
    if len(rows) < 2:
        return rows

    def is_two(r):
        return is_two_hand_item(r[1])

    two = next((r for r in rows if is_two(r)), None)
    one = next((r for r in rows if not is_two(r)), None)
    if not two or not one:
        return rows
    best = rows[0]
    other = one if is_two(best) else two
    if other[1]["id"] == best[1]["id"]:
        return rows
    rest = [r for r in rows if r[1]["id"] not in (best[1]["id"], other[1]["id"])]
    return [best, other] + rest

# Dungeon set 2 quests. The Forever spec copy and the classic piece share a
# name. When the stats differ, both stay. Beastmaster's Cap is 22/21/12 in
# hand and 23/23/14 on the copy. Identical stats still collapse (the belt).
DUNGEON_SET_QUESTS = {
    "An Earnest Proposition",
    "Just Compensation",
    "Anthion's Parting Words",
    "Saving the Best for Last",
}

def hunt_name_key(it):
    """One display name is one hunt, except a dungeon-set piece with its own stats."""
    name = it.get("name")
    if not it.get("itemset"):
        return name
    src = srcs.get(str(it.get("id"))) or {}
    if (src.get("questName") or "") not in DUNGEON_SET_QUESTS:
        return name
    st = it.get("stats") or {}
    frozen = tuple(sorted((k, st[k]) for k in st))
    return (name, frozen)

def prefer_higher_same_name(rows, ranked_all):
    """Keep the higher score when two ids share a hunt name.

    The source-alternate cap counts each source on its own. A token boss drop
    can be skipped because that source already has three pieces, and the
    weaker crafted copy can still enter because profession has room. The list
    keeps one name, and that name is the higher score.
    """
    best = {}
    for r in ranked_all or []:
        it = r[1]
        if it["id"] in FOREVER_MISSING:
            continue
        key = hunt_name_key(it)
        prev = best.get(key)
        if prev is None or r[0] > prev[0]:
            best[key] = r
    out = []
    seen_ids = set()
    seen_names = set()
    for r in rows:
        it = r[1]
        key = hunt_name_key(it)
        winner = best.get(key)
        if winner is not None and winner[1]["id"] != it["id"] and winner[0] > r[0]:
            r = winner
            it = r[1]
            key = hunt_name_key(it)
        if it["id"] in seen_ids or key in seen_names:
            continue
        seen_ids.add(it["id"])
        seen_names.add(key)
        out.append(r)
    # The replacement keeps the old place. Crusader's Boots 250507 score 7.75
    # and used to stay under Shieldplate Sabatons at 7.11, because the world
    # drop they replaced scored 7.1. Rank order follows the score again.
    out.sort(key=rank_order)
    return out

def unique_name_rows(rows, n=3):
    """Keep the best-scoring id per display name so PvP rank twins do not eat the list."""
    seen=set(); out=[]
    for r in rows:
        if r[1]["id"] in FOREVER_MISSING:
            continue
        name=hunt_name_key(r[1])
        if name in seen:
            continue
        seen.add(name)
        out.append(r)
        if len(out)>=n:
            break
    return out

def unique_name_pairs(picks, origins, n=3):
    seen=set(); out_p=[]; out_o=[]
    for r, o in zip(picks, origins):
        if r[1]["id"] in FOREVER_MISSING:
            continue
        name=hunt_name_key(r[1])
        if name in seen:
            continue
        seen.add(name)
        out_p.append(r); out_o.append(o)
        if len(out_p)>=n:
            break
    return out_p, out_o


# Two-hander, or one-hander plus off-hand? For any spec that can legally do both, the
# model ranks MainHand and SecondaryHand independently, so it can name a staff as the
# best main hand AND an off-hand item as the best off hand -- a pair you cannot equip.
# Henrik: over three quarters of caster main-hand picks are staves, so this is the common
# case for priest, warlock and mage, and it is the two-hand-versus-dual-wield question
# for a hunter or an enhancement shaman.
#
# The lists stay as they are -- each slot still answers "what is the best item for this
# slot". What is added is which ROUTE wins, so the addon can grey the row that does not
# apply instead of showing an impossible combination.
AMBIGUOUS_STYLES = {"twohand_or_onehand"}

def best_distinct_weapon_pair_score(rows):
    """Two best one-handed weapons for a dual-wield loadout (distinct ids)."""
    seen_ids = set()
    picked = []
    for r in sorted(rows, key=rank_order):
        rid = r[1]["id"]
        if rid in seen_ids:
            continue
        seen_ids.add(rid)
        picked.append(r)
        if len(picked) >= 2:
            break
    if not picked:
        return None
    if len(picked) == 1:
        return round(picked[0][0], 2)
    return round(picked[0][0] + picked[1][0], 2)

def route_for(per, faction, level, cls=None, dw_level=None):
    """-> (route, twoHandScore, pairScore) or None when the question does not arise."""
    mh = per.get((faction, level, "MainHand")) or []
    oh = per.get((faction, level, "SecondaryHand")) or []
    if not mh:
        return None
    two = max([r[0] for r in mh if is_two_hand_item(r[1])], default=None)
    one = max([r[0] for r in mh if not is_two_hand_item(r[1])], default=None)
    off = max([r[0] for r in oh], default=0.0)
    pair = None
    if cls == "HUNTER" and hunter_pairs_one_hand(level, dw_level):
        # After Dual Wield the off hand holds One-Hand and Off Hand weapons.
        # Main Hand weapons stay on the main hand. The dual-wield route is the
        # best pair of those weapons, not one plus a held item.
        dw_pool = [r for r in oh if is_either_hand(r[1]) or is_offhand_only(r[1])]
        dw_pool += [r for r in mh if not is_two_hand_item(r[1]) and is_mainhand_only(r[1])]
        pair = best_distinct_weapon_pair_score(dw_pool)
        one = None
    if cls == "HUNTER" and not hunter_pairs_one_hand(level, dw_level):
        # Before Dual Wield a hunter wears one weapon. Do not add an off hand.
        pair = None
        off = 0.0
    if pair is None and one is not None:
        pair = round(one + off, 2)
    # If only one route appears among the candidates at all, that IS the answer -- it
    # means nothing of the other kind scores well enough to reach the list. Returning
    # "no opinion" here left priest holy without a route for thirteen straight levels.
    if two is None and pair is None:
        return None
    if pair is None:
        return "twohand", round(two, 2), None
    if two is None:
        return "onehand", None, pair
    return ("twohand" if two >= pair else "onehand"), round(two, 2), pair

def style_band_key(rows):
    """Packed two-hand then main-hand-only lists change identity when either group does."""
    two, main, other = [], [], []
    for r in rows:
        if is_two_hand_item(r[1]):
            two.append(r)
        elif is_mainhand_only(r[1]):
            main.append(r)
        else:
            other.append(r)
    if two and main and not other:
        picked = two[:3] + main[:3]
    elif two and not main and not other:
        picked = two[:3]
    else:
        picked = rows[:3]
    # The tail is the weapons kept through their item level. When one of
    # them ages out, the band ends, so the earlier levels still list it.
    tail = tuple(r[1]["id"] for r in rows[8:])
    return (tuple((r[1]["id"], r[2]) for r in picked), tail)

def starts_unstated(rows, level):
    """A piece with no stored required level becomes wearable at this level.

    The addon hides a piece below its stored level. With none stored, the band
    start is the only gate, so the band has to start here. Gnomish Harm
    Prevention Belt starts at 20 and sat in an 18-22 band."""
    return any(not r[1].get("rlvl") and eff_req(r[1]) == level for r in rows)

def collapse(per, factions, slots, levels, alts=None, cls=None):
    """merge adjacent levels whose top-3 pick is identical"""
    bands=[]
    for faction in factions:
        for sl in slots:
            run_key=None; start=None; prev=None
            for lv in list(levels)+[None]:
                rows=per.get((faction,lv,sl),[]) if lv else []
                key=style_band_key(rows) if rows else None
                extra=((alts or {}).get((faction,lv,sl)) or []) if lv else []
                # Dual Wield starts at 20. A hunter weapon band does not cross
                # that level, or a pair rank from 20 would cover level 19.
                crosses_dual = (
                    cls == "HUNTER"
                    and sl in ("MainHand", "SecondaryHand")
                    and start is not None and lv == 20 and start < 20
                )
                if key!=run_key or crosses_dual or (key and starts_unstated(list(rows)+list(extra), lv)):
                    if run_key: bands.append((faction,sl,start,prev,run_key,per[(faction,prev,sl)]))
                    run_key=key; start=lv
                prev=lv
    return bands


def pick_is_ranked_weapon(slot, pick):
    """A damaging weapon on the combined Weapons list. A shield has no hand."""
    if slot not in ("MainHand", "SecondaryHand"):
        return False
    if hidden_spell_item(pick):
        return False
    if slot == "SecondaryHand" and not pick.get("hand"):
        return False
    if slot == "MainHand" and not pick.get("hand") and not pick.get("dps"):
        return False
    return True

def _survival_pair_cap(cls, spec, band):
    """Survival from 20 keeps a main-hand weapon by its pair score.

    A band that starts before Dual Wield stays on the piece score.
    """
    return (
        cls == "HUNTER" and spec == "survival"
        and (band.get("lo") or 0) >= 20
        and (band.get("hi") or 0) >= 20
    )

def _pick_pair_score(pick, off_picks):
    """Pair score of a stored pick. A two-hander stays the piece.

    Main Hand, One-Hand, and Off Hand are one-handers. Each adds the best
    other off-hand weapon.
    """
    score = pick.get("score") or 0
    if pick.get("hand") == "two":
        return score
    best = None
    iid = pick.get("id")
    for other in off_picks or []:
        if other.get("id") == iid or same_quest_choice(iid, other.get("id")):
            continue
        if other.get("hand") not in ("one", "off"):
            continue
        other_score = other.get("score") or 0
        if best is None or other_score > best:
            best = other_score
    return score + (best or 0)

def rank_survival_picks(picks, off_picks):
    """Survival from Dual Wield ranks a stored one-hander by the pair score."""
    return sorted(
        picks,
        key=lambda p: (
            -_pick_pair_score(p, off_picks),
            -(p.get("score") or 0),
            -(p.get("q") or 0),
            p.get("id") or 0,
        ),
    )

def rerank_survival_mainhand_bands(bands):
    """A page piece or a source alternate can land by piece score.

    Survival from Dual Wield puts that one-hander back in pair order.
    """
    off_by = {}
    for band in bands:
        if band.get("slot") == "SecondaryHand":
            off_by.setdefault(band.get("faction"), []).append(band)
    for band in bands:
        if band.get("slot") != "MainHand" or (band.get("lo") or 0) < 20:
            continue
        lo = band.get("lo") or 0
        hi = band.get("hi") or 0
        off_picks = []
        for off in off_by.get(band.get("faction")) or []:
            if (off.get("lo") or 0) <= hi and (off.get("hi") or 0) >= lo:
                off_picks.extend(off.get("picks") or [])
        picks = band.get("picks") or []
        weapons = [p for p in picks if p.get("hand")]
        rest = [p for p in picks if not p.get("hand")]
        band["picks"] = rank_survival_picks(weapons, off_picks) + rest
    return bands

def cap_weapon_bands(bands, limit=WEAPON_LIST_CAP, cls=None, spec=None):
    """Keep the highest-scored weapons for each faction and level band.

    Main hand and off hand share one list, the same list the (i) tooltip
    shows. Shields and held items stay. A weapon below the cap stays in
    items.json so a later weight change can score it back in.
    Survival from Dual Wield keeps a main-hand one-hander by the pair
    score, so the best off-hand partner is not dropped for a two-hander
    whose piece score is higher.
    """
    groups = {}
    off_by_faction = {}
    for band in bands:
        if band.get("slot") not in ("MainHand", "SecondaryHand"):
            continue
        key = (band.get("faction"), band.get("lo"), band.get("hi"))
        groups.setdefault(key, []).append(band)
        if band.get("slot") == "SecondaryHand":
            off_by_faction.setdefault(band.get("faction"), []).append(band)
    for blist in groups.values():
        if blist and all(band.get("guideList") for band in blist):
            # Wowhead order is the rank. A higher model score does not move a
            # later option in front of the Best in Slot piece, and the cap
            # drops the tail of that same order.
            for band in blist:
                kept = []
                weapons = 0
                for pick in band.get("picks") or []:
                    if pick_is_ranked_weapon(band["slot"], pick):
                        if weapons >= limit:
                            continue
                        weapons += 1
                    kept.append(pick)
                band["picks"] = kept
            continue
        ranked = []
        pair_cap = any(_survival_pair_cap(cls, spec, band) for band in blist)
        off_picks = []
        if pair_cap:
            faction = blist[0].get("faction")
            lo = min(band.get("lo") or 0 for band in blist)
            hi = max(band.get("hi") or 0 for band in blist)
            for off in off_by_faction.get(faction) or []:
                if (off.get("lo") or 0) <= hi and (off.get("hi") or 0) >= lo:
                    off_picks.extend(off.get("picks") or [])
        for band in blist:
            for index, pick in enumerate(band.get("picks") or []):
                if not pick_is_ranked_weapon(band["slot"], pick):
                    continue
                # Off-hand weapons keep their piece score. A pair score on
                # that hand would fill the shared 30 and drop the two-handers.
                if pair_cap and band.get("slot") == "MainHand":
                    keep_score = _pick_pair_score(pick, off_picks)
                else:
                    keep_score = pick.get("score") or 0
                ranked.append((
                    -keep_score,
                    pick.get("curatedRank") or 99,
                    pick.get("id") or 0,
                    band,
                    index,
                    (pick.get("name") or "", pick.get("suffix") or ""),
                ))
        # Score, rank, and id can match on the two hands. The band is a dict.
        ranked.sort(key=lambda item: (item[0], item[1], item[2], item[5], id(item[3]), item[4]))

        def _name_key(item):
            _score, _rank, iid, _band, _index, name = item
            return name if name[0] else ("id", iid)

        def _pick(item):
            _score, _rank, _iid, band, index, _name = item
            return (band.get("picks") or [])[index]

        def _is_two(item):
            return _pick(item).get("hand") == "two"

        def _is_staff(item):
            return _pick(item).get("kind") == "Staff"

        def _take(item, seen, keep):
            key = _name_key(item)
            _score, _rank, _iid, band, index, _name = item
            if key in seen:
                # The other hand already has this weapon. The hunt shows it
                # once. The slot keeps its own copy.
                keep.add((id(band), index))
                return False
            # A guide weapon stays even past the cap, so Only Guide Gear can
            # still list the page when that weapon is not a top score.
            if len(seen) >= limit and not _pick(item).get("guidePlace"):
                return False
            seen.add(key)
            keep.add((id(band), index))
            return True

        keep = set()
        seen = set()
        # A page weapon stays even when the shared 30 is already full.
        # The fill below stops at 30, and the off hand stops at ten, so a
        # guide weapon past those cuts has to be taken first.
        for item in ranked:
            if _pick(item).get("guidePlace"):
                _take(item, seen, keep)
        # A shield spec that can also swing a two-hander needs those weapons
        # inside the 30. Filling by score alone left the two-hand filter empty.
        # Staves are reserved first so a higher-scoring two-hand mace does not
        # push Odo's Ley Staff off the shaman list.
        if any(_is_staff(item) for item in ranked):
            reserved = 0
            for item in ranked:
                if not _is_staff(item):
                    continue
                if _take(item, seen, keep):
                    reserved += 1
                if reserved >= 2:
                    break
        both_styles = any(_is_two(item) for item in ranked) and any(not _is_two(item) for item in ranked)
        if both_styles:
            # Survival ranks a pair above a two-hander. Four reserved
            # two-handers left the two-hand filter with almost nothing.
            two_keep = 10 if pair_cap else 4
            reserved = sum(1 for item in ranked if _is_two(item) and _name_key(item) in seen)
            two_ranked = ranked
            if pair_cap:
                two_ranked = sorted(
                    (item for item in ranked if _is_two(item)),
                    key=lambda item: (-(_pick(item).get("score") or 0), item[2]),
                )
            for item in two_ranked:
                if reserved >= two_keep:
                    break
                if not _is_two(item):
                    continue
                if _take(item, seen, keep):
                    reserved += 1
        # The off hand keeps ten of the shared places. Without this, two-handers
        # filled all 30 and a hunter had no off-hand weapon at some levels.
        off = 0
        off_ranked = ranked
        if pair_cap:
            off_ranked = sorted(
                (item for item in ranked if item[3].get("slot") == "SecondaryHand"),
                key=lambda item: (-(_pick(item).get("score") or 0), item[2]),
            )
        for item in off_ranked:
            if off >= 10:
                break
            if item[3].get("slot") != "SecondaryHand":
                continue
            if _take(item, seen, keep):
                off += 1
        for item in ranked:
            if len(seen) >= limit and not _pick(item).get("guidePlace"):
                continue
            # Survival off-hand places are the ten reserved above. A later
            # off-hand weapon does not take a main-hand place.
            if pair_cap and item[3].get("slot") == "SecondaryHand" and not _pick(item).get("guidePlace"):
                if _name_key(item) not in seen:
                    continue
            _take(item, seen, keep)
        for band in blist:
            kept = []
            for index, pick in enumerate(band.get("picks") or []):
                if hidden_spell_item(pick):
                    continue
                if pick_is_ranked_weapon(band["slot"], pick) and (id(band), index) not in keep:
                    continue
                kept.append(pick)
            band["picks"] = kept
    kept_bands = [band for band in bands if band.get("picks")]
    if cls == "HUNTER" and spec == "survival":
        kept_bands = rerank_survival_mainhand_bands(kept_bands)
    return kept_bands

if __name__=="__main__":
    cls=os.environ.get("GQ_CLASS","PALADIN")
    only=os.environ.get("GQ_SPEC")
    specs=[k for k in W[cls] if not k.startswith("_")]
    if only:
        if only not in specs:
            raise SystemExit("unknown spec %s" % only)
        specs=[only]
    out={}
    for spec in specs:
        # Stop at 69. Level 70 is deliberately NOT generated: at 70 the things that
        # decide BiS -- gem sockets, tier set bonuses, libram/relic effects, weapon
        # speed breakpoints, phase tier, PvE-vs-PvP intent -- are all invisible to a
        # linear stat-weight model, and Henrik already has professionally curated
        # Phase 3 lists for 70 in Data.lua. Generated picks there would only
        # compete with better data. Measured: 0/44 exact, 0.55/3 overlap.
        # Forever / Classic: stop at 60 (was 69 for TBC Anniversary).
        # Score 1-9 per spec so enhancement/arms/etc. get their own early BiS.
        # Collapse 1-9 and 10-60 separately so a stable top-3 cannot fuse into
        # a band that crosses the talent breakpoint.
        level_ranges = [range(1,10), range(10,61)]
        out[spec]=None
        for lv in level_ranges:
            per,cfg,notable,full60,source_alts=run(cls,spec,lv)
            if out[spec] is None:
                out[spec]={"label":cfg["label"],"bands":[]}
            slots=sorted({k[2] for k in per})
            bands=collapse(per,("Alliance","Horde"),slots,lv,source_alts,cls)
            early_band = max(lv)==9
            def emit(faction,sl,lo,hi,rows,origins=None, guide_list=False, guide_places=None, guide_rows=None, _spec=spec, _notable=notable, _alts=source_alts):
                # Place source alternates where their score belongs. Appending
                # them left a lower rank with a higher score. A set piece may
                # lead with a lower score; the insert does not land in that dip.
                # A Forever BiS list is the whole order, so those extras stay off it.
                have={r[1]["id"] for r in rows}
                have_names={hunt_name_key(r[1]) for r in rows}
                merged=list(rows)
                alt_ids=set()
                if not guide_list:
                    for r in (_alts.get((faction,hi,sl)) or []):
                        if r[1]["id"] in have or hunt_name_key(r[1]) in have_names:
                            continue
                        have.add(r[1]["id"]); have_names.add(hunt_name_key(r[1]))
                        alt_ids.add(r[1]["id"])
                        score=r[0]
                        index=len(merged)
                        for i, existing in enumerate(merged):
                            if existing[0] + 1e-9 < score:
                                later=max(item[0] for item in merged[i:])
                                if later <= score + 1e-9:
                                    index=i
                                    break
                        merged.insert(index, r)
                # A page piece the scored list missed is inserted where its
                # score belongs, after the alternates, so it does not sit in
                # front of a higher-scoring alternate. A set piece may lead
                # with a lower score; the insert does not land in that dip.
                for r in (guide_rows or []):
                    if r[1]["id"] in have:
                        continue
                    # The page names this id. A different item with the same
                    # name is not the guide piece. Darkmantle Cap is both
                    # 22005 and 226829.
                    # Keep the other item. The page id is a different piece
                    # that happens to share the name, and the scored list
                    # still ranks it. Only Guide Gear shows the page id.
                    if r[1]["name"] in have_names:
                        have_names.discard(r[1]["name"])
                    score = r[0]
                    index = len(merged)
                    for i, existing in enumerate(merged):
                        if existing[0] + 1e-9 < score:
                            later = max(item[0] for item in merged[i:])
                            if later <= score + 1e-9:
                                index = i
                                break
                    merged.insert(index, r)
                    have.add(r[1]["id"]); have_names.add(r[1]["name"])
                rows=merged
                out[_spec]["bands"].append({"faction":faction,"slot":sl,"lo":lo,"hi":hi,
                  "picks":[{"id":r[1]["id"],"name":r[1]["name"],"q":r[1]["quality"],
                            "ilvl":r[1]["ilvl"],"rlvl":r[1]["rlvl"],"req":eff_req(r[1]),"bind":r[1].get("bonding"),"kind":r[1]["kind"],
                            "score":round(r[0],2),"suffix":r[2],"chance":r[3],"chanceAny":r[5],
                            "suffixRange":(r[7] if len(r)>7 else None),"suffixId":(r[8] if len(r)>8 else None),
                            "dps":r[1]["dps"],"speed":r[1]["speed"],
                            "stats":r[4],"src":srcs[str(r[1]["id"])],"seasonal":srcs[str(r[1]["id"])].get("seasonal",False),
                            "effects":r[1].get("effects") or [],
                            "reqSkills":r[1].get("reqSkills") or [],"reqRep":r[1].get("reqRep") or [],
                            "hand": weapon_hand(r[1], sl)} for r in rows]})
                for p in out[_spec]["bands"][-1]["picks"]:
                    place = (guide_places or {}).get(p["id"])
                    if place:
                        p["guidePlace"] = place
                        p["origin"] = "guide"
                    if not spec_wants_heal(cls, _spec) and item_is_heal_only({"stats": p.get("stats") or {}}):
                        p["healOnly"] = True
                # Placed extras stay in score order. Marking them alt made
                # payload skip them for the first three ranks, so a higher
                # score sat under a lower one.
                if origins: out[_spec]["bands"][-1]["origins"]=origins
                if guide_list:
                    out[_spec]["bands"][-1]["guideList"]=True
                if sl in ("MainHand","SecondaryHand") and cfg["weaponStyle"] in AMBIGUOUS_STYLES:
                    rt=route_for(per,faction,hi,cls,dual_wield_level(cls,spec))
                    if rt:
                        out[_spec]["bands"][-1]["route"]=rt[0]
                        out[_spec]["bands"][-1]["routeTwoHand"]=rt[1]
                        out[_spec]["bands"][-1]["routeOneHand"]=rt[2]
            for faction,sl,lo,hi,key,rows in bands:
                if early_band or not (lo<=60<=hi):
                    emit(faction,sl,lo,hi,rows); continue
                r60=full60.get((faction,sl)) or []
                guided=forever_guide_rows(cls, spec, sl, r60)
                # Level 60 stays the scored list. A Wowhead page piece is
                # stamped with its page place. Only Guide Gear shows that
                # page, in page order. A slot with no page stays scored.
                if guided:
                    places = guide_page_places(cls, spec, sl)
                    emit(faction, sl, lo, hi, rows, guide_places=places, guide_rows=guided)
                    continue
                if NO_GUIDES:
                    emit(faction,sl,lo,hi,rows); continue
                ov=guide_override(spec,sl,faction,r60 or rows,cls)
                if lo<60: emit(faction,sl,lo,59,per.get((faction,59,sl)) or rows)
                if ov: emit(faction,sl,60,60,ov[0],ov[1])
                else:   emit(faction,sl,60,60,(r60 or rows)[:8])
        out[spec]["bands"] = cap_weapon_bands(out[spec]["bands"], cls=cls, spec=spec)
        print(f"{spec:<16} slots={len(slots):<3} bands={len(out[spec]['bands'])}")
    if _displaced:
        print(f"level-60 guide override: {len(_displaced)} slot(s) where the model beat the guide by >{int(DISPLACE_MARGIN*100)}%")
        for d in _displaced[:14]:
            print(f"    {d[0]:<12}{d[2]:<9}{d[1]:<14}{d[3]} ({d[4]}) displaced {d[5]} ({d[6]})")
    out_path=os.path.join(OUT, os.environ.get("GQ_OUT","paladin.json"))
    if only and os.path.exists(out_path):
        prev=json.load(open(out_path, encoding="utf-8"))
        prev[only]=out[only]
        out=prev
    json.dump(out, open(out_path, "w", encoding="utf-8"))
    write_effect_scores_stamp(os.path.basename(out_path))
    print("wrote "+out_path)
