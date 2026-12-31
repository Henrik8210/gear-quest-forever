"""Pull the Wowhead Forever level-60 Season 1 BiS pages into forever_bis.json.

The page's Season 1 set is the raid list: the Raid BiS / Phase 1 tab, not the
Pre-Raid tab and not the option tables under it. That set is the summary table
when the tab has one, otherwise the gear-planner hash in that tab.

Only pages whose final URL stays on /forever/ and whose title says WoW: Forever.
A retail redirect (feral, guardian) is not a Forever list and is left out.
The scorer reads this file at level 60. Classic guides_*.json stay unused.

One Wowhead page every 10 seconds. A burst gets a human-verification wall.
"""
from __future__ import annotations

import html
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gq_paths import DATA, GUIDES_DIR, ADDON_GEN, forever_beta_copy_ids

UA = "GearQuestForever-data/1.0"
BASE = "https://www.wowhead.com/forever/guide/classes/%s/bis-gear"

# Addon spec key, Wowhead slug. Specs with no Forever page are omitted on purpose
# (feral, guardian/bear, battle mage, shockadin, enhancement tank) so level 60
# stays scored. The Forever feral and guardian URLs still redirect to retail.
# Assassination has a Forever page and is listed below. After a fetch, run
# python scripts/sync_weights_google_sheet.py --all --layout-only so the
# class 60 tabs pick up the new links.
PAGES = [
    ("MAGE", "arcane", "mage/arcane"),
    ("MAGE", "fire", "mage/fire"),
    ("MAGE", "frost", "mage/frost"),
    ("PRIEST", "discipline", "priest/discipline"),
    ("PRIEST", "holy", "priest/holy"),
    ("PRIEST", "shadow", "priest/shadow"),
    ("WARLOCK", "affliction", "warlock/affliction"),
    ("WARLOCK", "demonology", "warlock/demonology"),
    ("WARLOCK", "destruction", "warlock/destruction"),
    ("DRUID", "balance", "druid/balance"),
    ("DRUID", "restoration", "druid/restoration"),
    ("HUNTER", "beast_mastery", "hunter/beast-mastery"),
    ("HUNTER", "marksmanship", "hunter/marksmanship"),
    ("HUNTER", "survival", "hunter/survival"),
    ("ROGUE", "assassination", "rogue/assassination"),
    ("ROGUE", "combat", "rogue/combat"),
    ("ROGUE", "subtlety", "rogue/subtlety"),
    ("SHAMAN", "elemental", "shaman/elemental"),
    ("SHAMAN", "enhancement", "shaman/enhancement"),
    ("SHAMAN", "restoration", "shaman/restoration"),
    ("WARRIOR", "arms", "warrior/arms"),
    ("WARRIOR", "fury", "warrior/fury"),
    ("WARRIOR", "protection", "warrior/protection"),
    ("PALADIN", "holy", "paladin/holy"),
    ("PALADIN", "protection", "paladin/protection"),
    ("PALADIN", "retribution", "paladin/retribution"),
]

# Longest name wins, so "ranged weapons" is not the generic Weapons slot
# and "offhand" is not Hands.
SLOT_NAMES = [
    ("one-handed weapons", "MainHand"),
    ("two-handed weapons", "MainHand"),
    ("one-handed weapon", "MainHand"),
    ("two-handed weapon", "MainHand"),
    ("held in off-hand", "SecondaryHand"),
    ("ranged weapons", "Ranged"),
    ("ranged weapon", "Ranged"),
    ("ranged", "Ranged"),
    ("off-hand", "SecondaryHand"),
    ("off hand", "SecondaryHand"),
    ("main hand", "MainHand"),
    ("main-hand", "MainHand"),
    ("one-handed", "MainHand"),
    ("two-handed", "MainHand"),
    ("shoulders", "Shoulder"),
    ("shoulder", "Shoulder"),
    ("trinkets", "Trinket"),
    ("trinket", "Trinket"),
    ("offhands", "SecondaryHand"),
    ("offhand", "SecondaryHand"),
    ("shields", "SecondaryHand"),
    ("shield", "SecondaryHand"),
    ("weapons", "MainHand"),
    ("librams", "Ranged"),
    ("libram", "Ranged"),
    ("relics", "Ranged"),
    ("relic", "Ranged"),
    ("totems", "Ranged"),
    ("totem", "Ranged"),
    ("idols", "Ranged"),
    ("idol", "Ranged"),
    ("wands", "Ranged"),
    ("wand", "Ranged"),
    ("thrown", "Ranged"),
    ("crossbow", "Ranged"),
    ("crossbows", "Ranged"),
    ("rings", "Finger"),
    ("ring", "Finger"),
    ("finger", "Finger"),
    ("bracers", "Wrist"),
    ("wrists", "Wrist"),
    ("wrist", "Wrist"),
    ("gloves", "Hands"),
    ("hands", "Hands"),
    ("boots", "Feet"),
    ("chest", "Chest"),
    ("cloak", "Back"),
    ("back", "Back"),
    ("waist", "Waist"),
    ("belt", "Waist"),
    ("head", "Head"),
    ("neck", "Neck"),
    ("legs", "Legs"),
    ("feet", "Feet"),
    ("guns", "Ranged"),
    ("gun", "Ranged"),
    ("bows", "Ranged"),
    ("bow", "Ranged"),
    ("hand", "Hands"),
    ("leg", "Legs"),
]
SLOT_NAMES.sort(key=lambda pair: len(pair[0]), reverse=True)

# The Forever pages label a row BiS, BiS - Set, Near BiS, Great - Hit, Okay, Optional.
RANK_LABEL = re.compile(
    r"^(?:Near\s+)?(?:BiS|Great|Good|Okay|Optional|Option)(?:\s*[-–—]\s*[A-Za-z]+)?$",
    re.I,
)
ITEM_BB = re.compile(r"\[item=(\d+)")
ITEM_HREF = re.compile(r"item=(\d+)")
ROW_BB = re.compile(r"\[tr\](.*?)\[/tr\]", re.S | re.I)
ROW_HTML = re.compile(r"<tr\b[^>]*>(.*?)</tr>", re.S | re.I)
H3 = re.compile(r"\[h3\b([^\]]*)\](.*?)(?=\[h3\b|\[/guide\]|\Z)", re.S | re.I)
TOC = re.compile(r'toc="([^"]+)"', re.I)
TEST_IDS = {280304, 24358, 19503, 19504, 254679, 287648}


def slot_of(toc: str):
    key = re.sub(r"\s+", " ", (toc or "").strip().lower())
    key = key.replace("–", "-").replace("—", "-")
    for name, slot in SLOT_NAMES:
        if key == name or key.endswith(" " + name) or key.endswith("- " + name):
            return slot
    return None


def banned_ids():
    out = set(TEST_IDS)
    out |= set(forever_beta_copy_ids())
    for name in ("forever_absent.json", "client_missing.json"):
        path = os.path.join(DATA, name)
        if not os.path.exists(path):
            continue
        raw = json.load(open(path, encoding="utf-8"))
        if isinstance(raw, dict) and isinstance(raw.get("items"), dict):
            raw = raw["items"]
        if isinstance(raw, dict):
            out |= {int(k) for k in raw if str(k).isdigit()}
        elif isinstance(raw, list):
            out |= {int(x) for x in raw}
    return out


def dungeon_set_copies():
    """Classic tier 0.5 id -> the Forever copy the quest now rewards.

    The combat rogue page still links Darkmantle Spaulders 22008 and
    Darkmantle Belt 22002. Only the Forever copy is in the game. None when
    that slot has several copies and the name matches none of them.
    """
    path = os.path.join(DATA, "dungeon_set_vendors.json")
    if not os.path.exists(path):
        return {}
    raw = json.load(open(path, encoding="utf-8"))
    return {
        int(k): (int(v) if isinstance(v, int) else None)
        for k, v in (raw.get("classic") or {}).items()
    }


_CLASS_TIP = {
    "MAGE": "Mage",
    "PRIEST": "Priest",
    "WARLOCK": "Warlock",
    "DRUID": "Druid",
    "HUNTER": "Hunter",
    "SHAMAN": "Shaman",
    "ROGUE": "Rogue",
    "WARRIOR": "Warrior",
    "PALADIN": "Paladin",
}
_TOKEN_CHAIN = re.compile(
    r"questChain\[(\d+)\] = \{ \{false, \"(Corrupted[^\"]+)\", item = (\d+)"
)


def tier_token_rewards(cls, spec, items):
    """Corrupted tier token -> the piece this spec turns it in for.

    The restoration page lists Grovekeeper Cover and then Corrupted Helm of
    the Warden. The helm is the token. The hunt is the Grovekeeper piece,
    already stored with the token on its quest chain.
    """
    facts = os.path.join(ADDON_GEN, "Data.HuntFacts.generated.lua")
    locks_path = os.path.join(DATA, "tier_spec_locks.json")
    if not os.path.exists(facts) or not os.path.exists(locks_path):
        return {}
    locks = json.load(open(locks_path, encoding="utf-8")).get("itemsets") or {}
    want = _CLASS_TIP.get(cls)
    rewards = {}
    text = open(facts, encoding="utf-8").read()
    for reward, _name, token in _TOKEN_CHAIN.findall(text):
        row = items.get(str(reward)) or items.get(int(reward)) or {}
        tips = row.get("tipClasses") or []
        if want and want not in tips:
            continue
        lock = locks.get(str(row.get("itemset") or 0)) or {}
        specs = lock.get("specs") or []
        if specs and spec not in specs:
            continue
        rewards[int(token)] = int(reward)
    return rewards


def fetch(url: str):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=40) as resp:
        body = resp.read().decode("utf-8", "replace")
        return resp.geturl(), body


def markup(page: str) -> str:
    text = html.unescape(page)
    text = text.replace("\\/", "/")
    text = text.replace("\\[", "[").replace("\\]", "]")
    text = text.replace('\\"', '"')
    # Some Forever pages store the rank cell with the two characters \r\n.
    text = text.replace("\\r\\n", " ").replace("\\n", " ").replace("\\r", " ")
    return text


# One Forever page, then wait. A burst gets the human-verification wall.
PAGE_DELAY = 10.0

B64 = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_"
B64_INDEX = {ch: i for i, ch in enumerate(B64)}
# Inventory type the gear planner stores, in the order the hash lists them.
PLANNER_SLOT = {
    1: "Head",
    2: "Neck",
    3: "Shoulder",
    5: "Chest",
    6: "Waist",
    7: "Legs",
    8: "Feet",
    9: "Wrist",
    10: "Hands",
    11: "Finger",
    12: "Finger",
    13: "Trinket",
    14: "Trinket",
    15: "Back",
    16: "MainHand",
    17: "SecondaryHand",
    18: "Ranged",
}
SUMMARY_SLOT = {
    "head": "Head",
    "neck": "Neck",
    "shoulder": "Shoulder",
    "shoulders": "Shoulder",
    "back": "Back",
    "cloak": "Back",
    "chest": "Chest",
    "wrist": "Wrist",
    "wrists": "Wrist",
    "bracers": "Wrist",
    "hands": "Hands",
    "gloves": "Hands",
    "waist": "Waist",
    "belt": "Waist",
    "legs": "Legs",
    "feet": "Feet",
    "boots": "Feet",
    "finger": "Finger",
    "ring": "Finger",
    "ring 1": "Finger",
    "ring 2": "Finger",
    "rings": "Finger",
    "trinket": "Trinket",
    "trinket 1": "Trinket",
    "trinket 2": "Trinket",
    "trinkets": "Trinket",
    "main hand": "MainHand",
    "main-hand": "MainHand",
    "weapon": "MainHand",
    "weapons": "MainHand",
    "2h weapon": "MainHand",
    "2h weapons": "MainHand",
    "two-hand": "MainHand",
    "two-handed": "MainHand",
    "off hand": "SecondaryHand",
    "off-hand": "SecondaryHand",
    "shield": "SecondaryHand",
    "held in off-hand": "SecondaryHand",
    "ranged": "Ranged",
    "ranged weapon": "Ranged",
    "wand": "Ranged",
    "relic": "Ranged",
    "libram": "Ranged",
    "totem": "Ranged",
    "idol": "Ranged",
    "gun": "Ranged",
    "bow": "Ranged",
}
SLOT_ORDER = [
    "Head", "Neck", "Shoulder", "Back", "Chest", "Wrist", "Hands", "Waist",
    "Legs", "Feet", "Finger", "Trinket", "MainHand", "SecondaryHand", "Ranged",
]
# Quoted names have spaces (Raid BiS). Unquoted names do not (Spendy).
TAB_BLOCK = re.compile(
    r'\[tab name=(?:"([^"]+)"|([^\s\]]+))\](.*?)\[/tab\]',
    re.S | re.I,
)
PLANNER = re.compile(r"\[gear-planner=[^/\]]+/[^/\]]+/([A-Za-z0-9_-]+)\]", re.I)
ROW_BB = re.compile(r"\[tr\](.*?)\[/tr\]", re.S | re.I)
CELL_BB = re.compile(r"\[td(?:\s[^\]]*)?\](.*?)\[/td\]", re.S | re.I)
ITEM_BB = re.compile(r"\[item=(\d+)")


def _has_bit(value: int, bit: int) -> bool:
    return (value // (2 ** bit)) % 2 == 1


def _planner_values(hash_: str):
    digits = []
    for ch in hash_:
        if ch not in B64_INDEX:
            return None
        digits.append(B64_INDEX[ch])
    pos = 0
    out = []
    while pos < len(digits):
        first = digits[pos]
        extra = 0
        while extra < 6 and _has_bit(first, 5 - extra):
            extra += 1
        if pos + extra >= len(digits):
            break
        value = (first % (2 ** (5 - extra))) if extra < 6 else 0
        offset = 0
        for i in range(1, extra + 1):
            value = value * 64 + digits[pos + i]
            offset += 2 ** (5 * i)
        out.append(value + offset)
        pos += extra + 1
    return out


def planner_items(hash_: str):
    """Item ids in gear-planner order. Enchants are not items."""
    vals = _planner_values(hash_)
    if not vals:
        return []
    best = []
    for i in range(len(vals) - 3):
        run = []
        seen = set()
        j = i
        while j + 2 < len(vals):
            flags, slot, iid = vals[j], vals[j + 1], vals[j + 2]
            if flags > 129 or slot not in PLANNER_SLOT or not (20 <= iid <= 400000):
                break
            if slot in seen:
                break
            if flags & ~129:
                break
            step = 3 + (1 if flags & 1 else 0) + (1 if flags & 128 else 0)
            if j + step - 1 >= len(vals):
                break
            run.append((PLANNER_SLOT[slot], iid))
            seen.add(slot)
            j += step
        if len(run) > len(best):
            best = run
    return best


def _cell_text(cell: str) -> str:
    text = re.sub(r"\[[^\]]+\]", " ", cell)
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", text).strip().lower()


def summary_items(tab_body: str):
    """The Raid BiS summary table. Option tables start with BiS/Great, not a slot."""
    found = []
    for row in ROW_BB.findall(tab_body):
        cells = CELL_BB.findall(row)
        if len(cells) < 2:
            continue
        slot = SUMMARY_SLOT.get(_cell_text(cells[0]))
        if not slot:
            continue
        for iid in ITEM_BB.findall(cells[1]):
            found.append((slot, int(iid)))
    return found


def _tab_rank(name: str) -> int:
    key = name.lower()
    if any(part in key for part in ("pre-raid", "pre-bis", "pre bis", "prebis", "budget")):
        return 99
    if any(part in key for part in ("raid", "phase", "season")):
        return 0
    return 1


def _tabs(text: str):
    found = []
    for quoted, bare, body in TAB_BLOCK.findall(text):
        found.append((quoted or bare, body))
    return found


def _set_from_tab(body: str):
    table = summary_items(body)
    hashed = []
    planner = PLANNER.search(body)
    if planner:
        hashed = planner_items(planner.group(1))
    if len(table) >= 8:
        return table
    if len(hashed) >= 8:
        return hashed
    return table or hashed


def _raid_count(pairs) -> int:
    return sum(1 for _slot, iid in pairs if iid >= 278000)


def _is_bis_label(label: str) -> bool:
    """A primary BiS row. Situational rows such as 'bis against undead' stay out."""
    label = " ".join((label or "").split()).lower()
    if not (label == "bis" or label.startswith("bis ") or label.startswith("bis-") or label.startswith("bis(")):
        return False
    if any(part in label for part in (" against ", " vs ", " in ", "biome")):
        return False
    return True


def bis_column(text: str):
    """BiS rows of each slot heading, when the page has no Season 1 planner."""
    found = []
    for attrs, body in H3.findall(text):
        toc_m = TOC.search(attrs)
        toc = toc_m.group(1) if toc_m else ""
        slot = slot_of(toc)
        if not slot:
            continue
        for row in ROW_BB.findall(body):
            cells = CELL_BB.findall(row)
            if len(cells) < 2:
                continue
            if not _is_bis_label(_cell_text(cells[0])):
                continue
            for iid in ITEM_BB.findall(cells[1]):
                found.append((slot, int(iid)))
    return found


def season_set(page: str):
    """(tab name, [(slot, id), ...]) for the Season 1 set. Pre-Raid stays out.

    The slot tables are the guide list: every row marked BiS, in page order.
    The Raid BiS planner is one equipped set and can name a different trinket
    than the BiS rows. A page with no BiS rows falls back to the raid tab.
    """
    text = markup(page)
    column = bis_column(text)
    if len(column) >= 8:
        return "BiS column", column
    best_name = ""
    best_pairs = []
    ordered = sorted(
        enumerate(_tabs(text)),
        key=lambda row: (_tab_rank(row[1][0]), row[0]),
    )
    for _index, (name, body) in ordered:
        if _tab_rank(name) >= 99:
            continue
        pairs = _set_from_tab(body)
        if len(pairs) < 8:
            continue
        best_name, best_pairs = name, pairs
        break
    return best_name, best_pairs


def write_lua(tree: dict):
    lines = [
        "local _, GQ = ...",
        "GQ.Data = GQ.Data or {}",
        "",
        "-- Level 60 (i) link. Specs with no Forever page are absent, so the scored list stays.",
        "GQ.Data.ForeverBisUrl = {",
    ]
    for cls in (
        "MAGE", "PRIEST", "WARLOCK", "DRUID", "HUNTER",
        "ROGUE", "SHAMAN", "WARRIOR", "PALADIN",
    ):
        specs = tree.get(cls) or {}
        filled = [(spec, page) for spec, page in specs.items() if page.get("slots")]
        if not filled:
            continue
        lines.append(f"    {cls} = {{")
        for spec, page in filled:
            url = page["url"].replace("\\", "\\\\").replace('"', '\\"')
            lines.append(f'        {spec} = "{url}",')
        lines.append("    },")
    lines.append("}")
    lines.append("")
    path = os.path.join(ADDON_GEN, "Data.ForeverBis.generated.lua")
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write("\n".join(lines))
    print("wrote", path)


_TIP_404 = {}


def tooltip_missing(iid: int) -> bool:
    """A dataEnv=16 404 is not a Forever item. Do not put it on a hunt."""
    if iid in _TIP_404:
        return _TIP_404[iid]
    url = f"https://nether.wowhead.com/tooltip/item/{iid}?dataEnv=16"
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            missing = resp.status == 404
    except urllib.error.HTTPError as err:
        missing = err.code == 404
    except Exception:
        missing = False
    _TIP_404[iid] = missing
    return missing


def main():
    skip = banned_ids()
    copies = dungeon_set_copies()
    items = json.load(open(os.path.join(DATA, "items.json"), encoding="utf-8"))
    known = {int(k) for k in items}
    tree = {}
    missing = []
    skipped = []
    for index, (cls, spec, slug) in enumerate(PAGES):
        if index:
            time.sleep(PAGE_DELAY)
        url = BASE % slug
        try:
            final, page = fetch(url)
        except urllib.error.HTTPError as err:
            print(f"STOP {cls} {spec} HTTP {err.code}")
            print("Wowhead refused the page. Not requesting another.")
            break
        title_m = re.search(r"<title>(.*?)</title>", page, re.I | re.S)
        title = html.unescape(title_m.group(1)) if title_m else ""
        if "/forever/" not in final or "WoW: Forever" not in title:
            print(f"SKIP {cls} {spec} -> {final} | {title[:80]}")
            tree.setdefault(cls, {})[spec] = {"url": url, "slots": {}}
            continue
        tab, pairs = season_set(page)
        clean = {}
        order = []
        tokens = tier_token_rewards(cls, spec, items)
        for slot, iid in pairs:
            if iid in copies:
                if copies[iid] is None:
                    skipped.append((cls, spec, slot, iid))
                    continue
                iid = copies[iid]
            if iid in tokens:
                iid = tokens[iid]
            if iid in skip:
                skipped.append((cls, spec, slot, iid))
                continue
            if slot not in clean:
                clean[slot] = []
                order.append(slot)
            if iid not in clean[slot]:
                clean[slot].append(iid)
            if iid not in known:
                missing.append(iid)
        count = sum(len(v) for v in clean.values())
        raid = sum(1 for ids in clean.values() for iid in ids if iid >= 278000)
        print(f"{cls} {spec}: tab {tab or '-'} {count} items, raid-range {raid}")
        if count == 0:
            print("  no Season 1 set on this page")
        tree.setdefault(cls, {})[spec] = {"url": url, "slots": clean}

    out = os.path.join(GUIDES_DIR, "forever_bis.json")
    with open(out, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(tree, handle, indent=2)
        handle.write("\n")
    uniq = sorted(set(missing))
    miss_path = os.path.join(GUIDES_DIR, "forever_bis_missing.json")
    with open(miss_path, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(uniq, handle)
        handle.write("\n")
    write_lua(tree)
    print(
        f"pages {sum(len(v) for v in tree.values())} "
        f"missing {len(uniq)} skipped-banned {len(skipped)}"
    )
    if uniq:
        print("not in items.json:", ", ".join(str(iid) for iid in uniq))
    if skipped:
        print("banned left out:", ", ".join(str(row[3]) for row in skipped[:40]))


if __name__ == "__main__":
    main()
