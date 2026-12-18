"""Source the rank-titled Premier epic armor as a seal upgrade of its blue piece.

No vendor sells Premier Warlord's Chain Helmet. Lady Palanseer sells Premier
Chain Headguard and the Premier Emboldened Head Seal. The seal needs Field
Marshal / Warlord (Rank 13) and costs 2650 Honor. Right-clicking it while
the player has the blue helm turns that helm into the epic. Each epic is "Premier <title>'s <material>
<piece>", and its blue is "Premier <material> <piece>" in the same slot from
the same faction's quartermaster.

Writes, for every pair in pipeline/data/pvp_seal_upgrades.json:
  sources.json       vendor row, the quartermaster, the seal rank (pvpRank)
  vendor_side.json   the quartermaster's faction
  hunt_revisions.json  one locked row per epic
  Data.HuntFacts.generated.lua  vendorCost = the seal's Honor. The blue piece
                     is its own hunt with its own price.
  Data.SealUpgrades.generated.lua  epic -> blue piece and seal, for the
                     parchment's required-item row and "Seal costs" line

  python pipeline/scripts/apply_pvp_seal_upgrades.py
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fetch_pvp_costs as costs_mod

DATA = Path(__file__).resolve().parents[1] / "data"
SEALS_PATH = DATA / "pvp_seal_upgrades.json"
ITEMS = DATA / "items.json"
SOURCES = DATA / "sources.json"
VENDOR_SIDE = DATA / "vendor_side.json"
REVISIONS = DATA / "hunt_revisions.json"
DATE = "2026-12-18"

ALLIANCE = ("Field Marshal's", "Marshal's", "Lieutenant Commander's", "Knight-Champion's", "Knight-Captain's")
HORDE = ("Warlord's", "General's", "Champion's", "Centurion's", "Legionnaire's")


def epic_title(name: str) -> tuple[str, str] | None:
    """(faction, title) for a rank-titled Premier name. Knight-Champion's is not Champion's."""
    rest = name[len("Premier "):]
    for title in sorted(ALLIANCE + HORDE, key=len, reverse=True):
        if rest.startswith(title + " "):
            return ("Alliance" if title in ALLIANCE else "Horde"), title
    return None


def material(name: str, title: str | None = None) -> str:
    rest = name[len("Premier "):]
    if title:
        rest = rest[len(title) + 1:]
    return rest.rsplit(" ", 1)[0]


def pair_all(items: dict, sources: dict, seal_slots: set[str], vendors: dict) -> tuple[dict, list]:
    side_of_npc = {v["npc"]: side for side, v in vendors.items()}
    blues = {}
    for key, it in items.items():
        name = it.get("name") or ""
        if not name.startswith("Premier ") or it.get("quality") != 3 or it.get("cls") != 4:
            continue
        side = side_of_npc.get((sources.get(key) or {}).get("npc"))
        if side:
            blues.setdefault((material(name), it.get("slot"), side), []).append(int(key))
    pairs, problems = {}, []
    for key, it in items.items():
        name = it.get("name") or ""
        if not name.startswith("Premier ") or it.get("quality") != 4 or it.get("cls") != 4:
            continue
        if it.get("slot") not in seal_slots:
            continue
        found = epic_title(name)
        if not found:
            continue
        side, title = found
        match = blues.get((material(name, title), it.get("slot"), side)) or []
        if len(match) != 1:
            problems.append((int(key), name, it.get("slot"), side, match))
            continue
        pairs[key] = {"name": name, "blue": match[0], "slot": it["slot"], "faction": side, "title": title}
    return pairs, problems


LUA_PATH = Path(__file__).resolve().parents[2] / "GearQuest" / "_generated" / "Data.SealUpgrades.generated.lua"


def lua_string(text: str) -> str:
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


def write_seal_costs(seal_honor: dict[int, int]) -> None:
    """vendorCost rows for the epics: the seal's Honor only."""
    path = costs_mod.LUA_PATH
    lines = path.read_text(encoding="utf-8").splitlines()
    out, placed = [], False
    for line in lines:
        match = costs_mod.VENDOR_LINE.match(line.strip())
        if match and int(match.group(1)) in seal_honor:
            continue
        if not placed and line.startswith("GQ.Data.vendorCost["):
            out += [f"GQ.Data.vendorCost[{i}] = {{ honor = {h} }}" for i, h in sorted(seal_honor.items())]
            placed = True
        out.append(line)
    if not placed:
        raise SystemExit(f"no vendorCost rows in {path}")
    path.write_text("\n".join(out) + "\n", encoding="utf-8")
    # One pass with no new prices puts the rows back in id order.
    costs_mod.write_lua({}, {})


COORDS_PATH = Path(__file__).resolve().parents[2] / "GearQuest" / "_generated" / "Data.Coordinates.generated.lua"


def copy_blue_pins(pairs: dict) -> int:
    """The epic's pin is its quartermaster, the same spot as the blue piece."""
    import re
    rows = {}
    for line in COORDS_PATH.read_text(encoding="utf-8").splitlines():
        match = re.match(r"    \[(\d+)\]=(\{.*\}),?$", line)
        if match:
            rows[int(match.group(1))] = match.group(2)
    updates = {}
    for key, pair in pairs.items():
        row = rows.get(pair["blue"])
        if not row:
            raise SystemExit(f"blue piece {pair['blue']} has no pin; index it first")
        updates[int(key)] = f"    [{int(key)}]={row},"
    import index_coordinates
    index_coordinates.patch_coordinate_rows(updates)
    return len(updates)


LOCALES = Path(__file__).resolve().parents[2] / "GearQuest" / "Locales"
CLIENT_BUILD = "1.60.1.70862"


def add_seal_names(seals: dict, cache: Path) -> int:
    """The seal names in each language's client-name table, from the client's ItemSparse.

    build-locale-db2.py keeps a name the addon texts use. A full rebuild would add
    these too. This puts only the seals in, so the rest of that table stays.
    """
    import csv
    csv.field_size_limit(1 << 30)
    ids = {int(s["id"]): s["name"] for s in seals.values()}
    added = 0
    for path in sorted(LOCALES.glob("????.db2.lua")):
        locale = path.name[:4]
        table = cache / f"ItemSparse.{CLIENT_BUILD}.{locale}.csv"
        if not table.exists():
            print(f"  no {table.name}; {locale} keeps the English seal names")
            continue
        with open(table, encoding="utf-8", newline="") as f:
            local = {int(r["ID"]): r["Display_lang"].replace("\u2019", "'")
                     for r in csv.DictReader(f) if int(r["ID"]) in ids and r["Display_lang"]}
        raw = path.read_bytes()
        nl = "\r\n" if b"\r\n" in raw else "\n"
        lines = raw.decode("utf-8").splitlines()
        start = lines.index("for k, v in pairs({") + 1
        for iid, english in sorted(ids.items(), key=lambda kv: kv[1]):
            if iid not in local or local[iid] == english:
                continue
            key = f"    [{lua_string(english)}] = "
            row = f"{key}{lua_string(local[iid])},"
            end = lines.index("}) do names.item[k] = v end")
            have = next((i for i in range(start, end) if lines[i].startswith(key)), None)
            if have is not None:
                lines[have] = row
                continue
            at = next((i for i in range(start, end) if lines[i][6:].split('"] = ', 1)[0] > english), end)
            lines.insert(at, row)
            added += 1
        path.write_bytes((nl.join(lines) + nl).encode("utf-8"))
    return added


def write_seal_lua(pairs: dict, seals: dict) -> None:
    lines = [
        "local _, GQ = ...",
        "",
        "-- AUTO-GENERATED by pipeline/scripts/apply_pvp_seal_upgrades.py - do not edit.",
        "-- Rank-titled Premier epic armor: the blue piece it upgrades and the seal",
        "-- that does it. { blue id, blue name, seal id, seal name }",
        "GQ.Data.sealUpgrade = {",
    ]
    for key in sorted(pairs, key=int):
        pair = pairs[key]
        seal = seals[pair["slot"]]
        lines.append(
            f"    [{int(key)}] = {{ {pair['blue']}, {lua_string(pair['blueName'])}, {seal['id']}, {lua_string(seal['name'])} }},"
        )
    lines.append("}")
    LUA_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    spec = json.loads(SEALS_PATH.read_text(encoding="utf-8"))
    seals, vendors = spec["seals"], spec["vendors"]
    items = json.loads(ITEMS.read_text(encoding="utf-8"))
    sources = json.loads(SOURCES.read_text(encoding="utf-8"))
    vendor_side = json.loads(VENDOR_SIDE.read_text(encoding="utf-8"))
    revisions = json.loads(REVISIONS.read_text(encoding="utf-8"))

    pairs, problems = pair_all(items, sources, set(seals), vendors)
    for row in problems:
        print("  no single blue piece", row)
    if problems:
        raise SystemExit(f"{len(problems)} epic pieces did not pair")

    seal_honor = {}
    for key, pair in sorted(pairs.items()):
        seal = seals[pair["slot"]]
        rank_title = pair["title"][:-2]
        if rank_title not in seal["pvpRank"]:
            raise SystemExit(f"{pair['name']}: title {rank_title} is not the seal rank {seal['pvpRank']}")
        vendor = vendors[pair["faction"]]
        blue_name = items[str(pair["blue"])]["name"]
        seal_honor[int(key)] = seal["honor"]
        instructions = (
            f"Right-click a {seal['name']} while you have {blue_name} to get this piece. "
            f"Both are sold by {vendor['npc']} in {vendor['zone']}."
        )
        src = sources.setdefault(key, {})
        src.update({
            "sourceType": "vendor",
            "instructions": instructions,
            "zone": vendor["zone"],
            "npc": vendor["npc"],
            "questName": None,
            "profession": None,
            "dropChance": None,
            "alts": [],
            "gateLevel": 60,
            "obtainable": True,
            "excludedBecause": None,
            "pvpRank": seal["pvpRank"],
        })
        src.pop("unconfirmedFrom", None)
        vendor_side[key] = pair["faction"]
        pair.update({"blueName": blue_name, "seal": seal["id"]})
        revisions["items"][key] = {
            "name": pair["name"],
            "reportedBy": "Henrik",
            "date": DATE,
            "where": "Chat with Henrik, in-game screenshots of Lady Palanseer's vendor window",
            "verifiedInGame": True,
            "wowheadSays": (
                f"The epic page lists no seller. {seal['name']} ({seal['id']}) says Requires {seal['pvpRank']}, "
                f"costs {seal['honor']} Honor from Lady Palanseer, Captain Dirgehammer, and Blazik Fireclaw, "
                "and is used to upgrade that slot's armor."
            ),
            "kept": (
                f"{blue_name} ({pair['blue']}) from {vendor['npc']} in {vendor['zone']} is the required item, "
                f"upgraded with the seal. Rank {seal['pvpRank']}. The price is the seal, {seal['honor']} Honor."
            ),
            "lock": {
                "sourceType": "vendor",
                "npc": vendor["npc"],
                "zone": vendor["zone"],
                "instructions": instructions,
                "pvpRank": seal["pvpRank"],
                "pin": vendor["npc"],
            },
        }

    write_seal_costs(seal_honor)
    write_seal_lua(pairs, seals)
    pinned = copy_blue_pins(pairs)
    cache = Path(os.environ.get("GQ_DB2_CACHE") or Path(tempfile.gettempdir()) / "gq_db2")
    named = add_seal_names(seals, cache)
    print(f"seal names added to the language tables: {named}")
    written = len(seal_honor)
    spec["pairs"] = {k: pairs[k] for k in sorted(pairs, key=int)}
    SEALS_PATH.write_text(json.dumps(spec, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    SOURCES.write_text(json.dumps(sources, separators=(",", ":")), encoding="utf-8")
    VENDOR_SIDE.write_text(json.dumps(dict(sorted(vendor_side.items(), key=lambda kv: int(kv[0]))), indent=1) + "\n", encoding="utf-8")
    REVISIONS.write_text(json.dumps(revisions, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    ids_path = DATA / "forever_wowhead" / "pvp_seal_upgrade_ids.json"
    ids_path.write_text(json.dumps(sorted(int(k) for k in pairs)), encoding="utf-8")
    by_side = {s: sum(1 for p in pairs.values() if p["faction"] == s) for s in vendors}
    print(f"paired {len(pairs)} {by_side}, vendorCost rows {written}, pins {pinned}, ids {ids_path}")


if __name__ == "__main__":
    main()
