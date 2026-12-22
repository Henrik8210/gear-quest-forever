"""Refresh live Forever tooltips onto items we already score.

The id list is every hunt id in the generated class files plus the Forever
index, including index ids that are not in items.json yet so a later ingest
can add them. Classic pieces are not in the index. Leaving them out keeps
the old rebuild hover. Do not shrink this list back to index.json.

The item page and `tooltip/item/{id}?dataEnv=16` are the live Forever
database. `nether.wowhead.com/forever/tooltip/item/` can lag that page
(Talbar Mantle stayed rare/blue there after the page turned uncommon/green).
This script stores its own cache and does not reuse that older feed.

Does not replace sources.json, except Grave Shroud's quest text and level.
Does not touch client-pinned items or Greater Magic Wand 11288. A stated
Requires Level wins over item level. Quality is taken from the live tooltip.

One request at a time. GQ_TIP_DELAY seconds between items (default 1.5).
`--ids 870,10657` refreshes only those rows. `--ids-file path` reads the same
comma-separated list from a file, for a list too long for the command line.
Add `--refetch` to ask Wowhead again for those ids instead of reading them
from the cache.
"""
from __future__ import annotations

import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gq_paths import DATA, forever_beta_copy_ids
from hunt_revisions import locked_rlvl, lock
from ingest_forever_wowhead import ARMOR_SUB, RESIST_KEYS, fill_equip_identity, parse_tooltip
from probe_forever_hunt_tooltips import plain as plain_tip

ITEMS = Path(DATA) / "items.json"
SOURCES = Path(DATA) / "sources.json"
HUNT = Path(DATA) / "forever_wowhead" / "hunt_tooltips.json"
INDEX = Path(DATA) / "forever_wowhead" / "index.json"
PINS = Path(DATA) / "client_item_overrides.json"
CACHE = Path(DATA) / "forever_wowhead" / "refresh_cache_env16.json"
TIPS = Path(DATA) / "forever_wowhead" / "tooltips.json"
URL = "https://nether.wowhead.com/tooltip/item/{}?dataEnv=16"
UA = "GearQuestForever-data/1.0"
DELAY = float(os.environ.get("GQ_TIP_DELAY", "1.5"))
# Quest or client levels the tooltip leaves blank. Do not let a missing line
# replace them, and do not let a stub of 1 win.
LOCK_RLVL = {279865: 16, 276765: 60}
# Client wand. Nether still prints the old 11.39 DPS line. Do not refresh it.
WAND = 11288

GRAVE = "279865"


def fetch(iid: int):
    delay = 4.0
    last = None
    for attempt in range(6):
        req = urllib.request.Request(URL.format(iid), headers={"User-Agent": UA})
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            if not data.get("tooltip"):
                return iid, {"error": "no tooltip"}
            return iid, data
        except urllib.error.HTTPError as e:
            last = f"http {e.code}"
            if e.code in (403, 429) and attempt < 5:
                time.sleep(delay)
                delay = min(delay * 2, 60)
                continue
            return iid, {"error": last}
        except Exception as e:
            last = str(e)
            if attempt < 2:
                time.sleep(delay)
                delay = min(delay * 2, 30)
                continue
            return iid, {"error": last}
    return iid, {"error": last or "fetch failed"}


def hunt_ids_from_addon() -> list[int]:
    root = Path(__file__).resolve().parents[2] / "GearQuest" / "_generated"
    ids = set()
    for path in root.glob("Data.*.generated.lua"):
        if any(x in path.name for x in ("Audit", "Scored", "Stat", "Coordinates", "QuestFaction")):
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        ids.update(int(n) for n in re.findall(r"\[(\d+)\]=\{name=", text))
    return sorted(ids)


def apply_row(item: dict, raw: dict) -> bool:
    html = raw.get("tooltip") or ""
    if not html:
        return False
    parsed = parse_tooltip(html)
    old = item.get("stats") or {}
    stats = dict(parsed.get("stats") or {})
    if not any(stats.get(k) for k in RESIST_KEYS.values()):
        for k in RESIST_KEYS.values():
            if old.get(k):
                stats[k] = old[k]
    if stats:
        item["stats"] = stats
    stated = int(parsed.get("rlvl") or 0)
    if stated > 1:
        item["rlvl"] = stated
    if parsed.get("dps"):
        item["dps"] = parsed["dps"]
    if parsed.get("speed"):
        item["speed"] = parsed["speed"]
        item["delay"] = int(round(parsed["speed"] * 1000))
    if parsed.get("dmgMin"):
        item["dmgMin"] = parsed["dmgMin"]
        item["dmgMax"] = parsed["dmgMax"]
    if parsed.get("ilvl"):
        item["ilvl"] = parsed["ilvl"]
    quality = raw.get("quality")
    if quality is not None:
        try:
            item["quality"] = int(quality)
        except (TypeError, ValueError):
            pass
    name = raw.get("name")
    if name:
        item["name"] = name
    iid = int(item.get("id") or 0)
    locked = LOCK_RLVL.get(iid) or locked_rlvl(iid)
    if locked:
        item["rlvl"] = locked
    # An empty parse means the span did not match. Leave a stored proc in place
    # rather than wiping it. A tooltip that did parse effect lines replaces both.
    if parsed.get("effects"):
        item["effects"] = parsed["effects"]
        item["procs"] = parsed.get("procs") or []
    if parsed.get("randomEnchant"):
        item["randomEnchant"] = True
    if parsed.get("reqRep"):
        item["reqRep"] = parsed["reqRep"]
    locked_rep = lock(iid).get("reqRep")
    if locked_rep:
        item["reqRep"] = locked_rep
    item["hasTip"] = True
    sub = item.get("sub")
    if item.get("kind") == "?" and sub in ARMOR_SUB:
        item["kind"] = ARMOR_SUB[sub]
    # A stored slot with no inventory type, or jewelry left as kind ?,
    # is not wearable. The tooltip slot line fills those fields.
    if item.get("kind") in (None, "?") or not item.get("inv") or item.get("cls") in (None, 0):
        fill_equip_identity(item, html)
    return True


def hunt_row(iid: int, raw: dict, item: dict) -> dict:
    name = raw.get("name") or item.get("name")
    tip = plain_tip(raw.get("tooltip") or "")
    if name and tip.lower().startswith(name.lower()):
        tip = tip[len(name):].lstrip(" -:\n")
    row = {
        "status": "ok",
        "name": name,
        "quality": raw.get("quality", item.get("quality")),
        "tip": tip.strip(),
        "source": "nether-env16",
    }
    if raw.get("icon"):
        row["icon"] = raw["icon"]
    return row


BETA_COPIES = forever_beta_copy_ids() | {24358, 19503, 19504, 280304, 254679, 287648}

def missing_ids():
    import re
    root = Path(__file__).resolve().parents[2]
    text = (root / "GearQuest" / "_generated" / "Data.ForeverAudit.generated.lua").read_text(encoding="utf-8")
    return [int(m.group(1)) for m in re.finditer(r'\[(\d+)\]=\{status="missing"', text)]


def main():
    items = json.loads(ITEMS.read_text(encoding="utf-8"))
    sources = json.loads(SOURCES.read_text(encoding="utf-8"))
    hunt = json.loads(HUNT.read_text(encoding="utf-8")) if HUNT.exists() else {}
    index = json.loads(INDEX.read_text(encoding="utf-8"))
    pins = set(json.loads(PINS.read_text(encoding="utf-8"))) if PINS.exists() else set()
    cache = json.loads(CACHE.read_text(encoding="utf-8")) if CACHE.exists() else {}

    fixed_kind = 0
    for it in items.values():
        sub = it.get("sub")
        if it.get("kind") == "?" and sub in ARMOR_SUB:
            it["kind"] = ARMOR_SUB[sub]
            fixed_kind += 1
        elif it.get("kind") in (None, "?") or not it.get("inv") or it.get("cls") in (None, 0):
            tip = ((hunt.get(str(it.get("id"))) or {}).get("tip")
                   or (cache.get(str(it.get("id"))) or {}).get("tooltip")
                   or "")
            if tip:
                fill_equip_identity(it, tip)
                fixed_kind += 1

    only = None
    if "--ids-file" in sys.argv:
        raw_ids = Path(sys.argv[sys.argv.index("--ids-file") + 1]).read_text(encoding="utf-8")
        only = {int(part) for part in raw_ids.split(",") if part.strip()}
    elif "--ids" in sys.argv:
        only = {
            int(part)
            for part in sys.argv[sys.argv.index("--ids") + 1].split(",")
            if part.strip()
        }
    if "--generic-world-drops" in sys.argv:
        pat = re.compile(r"^World drop around level (\d+)-(\d+)\.")
        generic = set()
        for raw_id, src in sources.items():
            if not isinstance(src, dict) or src.get("sourceType") != "world_drop" or src.get("npc"):
                continue
            if pat.match((src.get("instructions") or "").strip()):
                generic.add(int(raw_id))
        hunted = set(hunt_ids_from_addon())
        only = (generic & hunted) if only is None else (only & generic)

    if "--missing" in sys.argv:
        ids = [i for i in missing_ids() if str(i) in items and str(i) not in pins and i != WAND]
    else:
        # Forever index plus every hunt id. Classic pieces such as Ghostly
        # Mantle are not in the Forever index, so a cache hit there left the
        # rebuild tooltip in place. Index ids missing from items.json are
        # fetched too, so ingest can add them from this same live tooltip.
        ids = set()
        for row in index["items"]:
            iid = int(row["id"])
            if str(iid) in pins or iid == WAND or iid in BETA_COPIES:
                continue
            ids.add(iid)
        for iid in hunt_ids_from_addon():
            if str(iid) in pins or str(iid) not in items or iid == WAND or iid in BETA_COPIES:
                continue
            ids.add(iid)
        ids = sorted(ids)
    if only is not None:
        # A new tier piece is in neither the index nor a hunt list yet. The
        # tooltip still has to be fetched so the row can be added from it.
        ids = [i for i in sorted(only) if str(i) not in pins and i != WAND]
    ids = [i for i in ids if i not in BETA_COPIES]

    def retryable(raw: dict) -> bool:
        err = raw.get("error") or ""
        # 404 is a real miss. Do not hammer Wowhead for it again.
        return bool(err) and "404" not in err

    def dump(path: Path, obj, **kwargs) -> None:
        tmp = path.with_suffix(path.suffix + ".tmp")
        tmp.write_text(json.dumps(obj, **kwargs), encoding="utf-8")
        tmp.replace(path)

    # --refetch with --ids asks Wowhead again for those rows even when the
    # cache has them, so a tooltip that changed after the last pass is read.
    if "--refetch" in sys.argv and only is not None:
        for iid in ids:
            cache.pop(str(iid), None)
    pending = [i for i in ids if str(i) not in cache or retryable(cache[str(i)])]
    print(f"kind fixes {fixed_kind}; refresh {len(pending)} of {len(ids)}; delay {DELAY}s", flush=True)

    done = 0
    ok = err = 0
    for iid in pending:
        _, raw = fetch(iid)
        cache[str(iid)] = raw
        done += 1
        if raw.get("error"):
            err += 1
        else:
            ok += 1
        if done % 25 == 0 or done == len(pending):
            dump(CACHE, cache)
            print(f"  {done}/{len(pending)} ok={ok} err={err}", flush=True)
        if done != len(pending):
            time.sleep(DELAY)
    if pending:
        dump(CACHE, cache)

    changed = 0
    quality_changed = 0
    spell = []
    tips = json.loads(TIPS.read_text(encoding="utf-8")) if TIPS.exists() else {}
    for iid in ids:
        raw = cache.get(str(iid)) or {}
        if raw.get("error") or not raw.get("tooltip"):
            continue
        tips[str(iid)] = {
            "name": raw.get("name"),
            "quality": raw.get("quality"),
            "icon": raw.get("icon"),
            "tooltip": raw.get("tooltip"),
        }
        item = items.get(str(iid))
        if not item:
            continue
        item["id"] = iid
        before = (
            dict(item.get("stats") or {}),
            item.get("dps"),
            item.get("rlvl"),
            item.get("kind"),
            item.get("quality"),
        )
        apply_row(item, raw)
        after = (
            dict(item.get("stats") or {}),
            item.get("dps"),
            item.get("rlvl"),
            item.get("kind"),
            item.get("quality"),
        )
        hunt[str(iid)] = hunt_row(iid, raw, item)
        if before[4] != after[4]:
            quality_changed += 1
        if before != after:
            changed += 1
            st = item.get("stats") or {}
            if st.get("heal") or st.get("damageDone") or st.get("sp") or st.get("sp_from_heal"):
                if before[0] != st:
                    spell.append((iid, item.get("name"), before[0], st, before[2], item.get("rlvl")))

    grave = items.get(GRAVE)
    if grave:
        grave["rlvl"] = 16
        grave["kind"] = "Misc"
        src = sources.get(GRAVE) or {}
        src.update({
            "sourceType": "quest_reward",
            "instructions": (
                "Reward from Abominable Creatures (Alliance) or Unending Torment (Horde). "
                "The quest requires level 16."
            ),
            "zone": None,
            "npc": None,
            "questName": None,
            "profession": None,
            "dropChance": None,
            "alts": src.get("alts") or [],
            "gateLevel": 16,
            "questClasses": 0,
            "questRaces": 0,
            "seasonal": False,
            "obtainable": True,
            "excludedBecause": None,
        })
        sources[GRAVE] = src

    dump(ITEMS, items, separators=(",", ":"), ensure_ascii=True)
    dump(SOURCES, sources, separators=(",", ":"), ensure_ascii=True)
    dump(HUNT, hunt, ensure_ascii=False)
    dump(TIPS, tips, ensure_ascii=False)
    spell.sort()
    print(f"updated {changed} items; quality changes {quality_changed}; spell-line changes {len(spell)}")
    for row in spell:
        if row[0] in (2042, 270228, 271095, 281297, 279865) or len(spell) <= 30:
            print(f"  {row[0]} {row[1]}: {row[2]} -> {row[3]} rlvl {row[4]}->{row[5]}")
    focus = [870, 10657, 2042, 270228, 271095, 281297, 279865, 3324, 6461, 11288]
    print("--- focus ---")
    for iid in focus:
        it = items.get(str(iid)) or {}
        print(
            iid, it.get("name"), "quality", it.get("quality"),
            "rlvl", it.get("rlvl"), "kind", it.get("kind"),
            "stats", it.get("stats"), "dps", it.get("dps"),
        )


if __name__ == "__main__":
    main()
