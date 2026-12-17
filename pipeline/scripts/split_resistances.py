"""Split the old single `resist` stat into the five schools Pawn prices.

`resist` held the first school on the tooltip only. An item with Fire and
Frost kept one of them, and "+5 All Resistances" kept nothing. Each item is
read again from the stored Forever tooltip, in this order: the dataEnv 16
hunt tooltip, the dataEnv 16 refresh cache, then the ingest tooltip file.
Set bonuses are not the piece. No request is made.

  python pipeline/scripts/split_resistances.py          # dry run
  python pipeline/scripts/split_resistances.py --write
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ingest_forever_wowhead import RESIST_KEYS, parse_tooltip  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "pipeline" / "data"
FW = DATA / "forever_wowhead"
ITEMS = DATA / "items.json"
OVERRIDES = DATA / "client_item_overrides.json"
SET_LINE = re.compile(r"^\s*\(\d+\) Set")


def from_plain(tip: str) -> dict[str, int]:
    out: dict[str, int] = {}
    for line in tip.split("\n"):
        if SET_LINE.match(line):
            continue
        m = re.match(r"^\+(\d+) (Arcane|Fire|Frost|Nature|Shadow) Resistance", line.strip())
        if m:
            key = RESIST_KEYS[m.group(2)]
            out[key] = out.get(key, 0) + int(m.group(1))
        m = re.match(r"^\+(\d+) All Resistances", line.strip())
        if m:
            for key in RESIST_KEYS.values():
                out[key] = out.get(key, 0) + int(m.group(1))
    return out


def from_html(html: str) -> dict[str, int]:
    stats = parse_tooltip(html).get("stats") or {}
    return {k: v for k, v in stats.items() if k in RESIST_KEYS.values() and v}


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}


def main() -> int:
    write = "--write" in sys.argv
    items = load(ITEMS)
    hunt = load(FW / "hunt_tooltips.json")
    env16 = load(FW / "refresh_cache_env16.json")
    ingest = load(FW / "tooltips.json")

    changed = 0
    gained = []
    unread = []
    for iid, it in items.items():
        stats = it.get("stats") or {}
        tip = hunt.get(iid) if isinstance(hunt.get(iid), dict) else None
        found: dict[str, int] | None = None
        if tip and tip.get("tip"):
            found = from_plain(tip["tip"])
        elif isinstance(env16.get(iid), dict) and env16[iid].get("tooltip"):
            found = from_html(env16[iid]["tooltip"])
        elif isinstance(ingest.get(iid), dict) and ingest[iid].get("tooltip"):
            found = from_html(ingest[iid]["tooltip"])
        old = stats.get("resist")
        if found is None:
            if old:
                unread.append((iid, it.get("name"), old))
                stats.pop("resist", None)
                changed += 1
            continue
        before = {k: stats.get(k) for k in RESIST_KEYS.values() if stats.get(k)}
        if not found and not old and not before:
            continue
        if found != before or old is not None:
            for key in RESIST_KEYS.values():
                stats.pop(key, None)
            stats.pop("resist", None)
            stats.update(found)
            it["stats"] = stats
            changed += 1
            if sum(found.values()) > (old or 0):
                gained.append((iid, it.get("name"), old, found))

    overrides = load(OVERRIDES)
    pins = 0
    for iid, row in overrides.items():
        st = row.get("stats") or {}
        if "resist" not in st:
            continue
        school = re.search(r"\+\d+ (Arcane|Fire|Frost|Nature|Shadow) Resistance", row.get("tip") or "")
        if not school:
            print("override", iid, "has resist and no school on its tip; left as is")
            continue
        st[RESIST_KEYS[school.group(1)]] = st.pop("resist")
        pins += 1

    print(f"items changed {changed}; gained resistance {len(gained)}; overrides {pins}")
    for row in gained[:40]:
        print("  gained", row)
    print(f"no stored tooltip, old resist dropped: {len(unread)}")
    for row in unread:
        print("  unread", row)
    if write:
        ITEMS.write_bytes(json.dumps(items, separators=(",", ":")).encode("utf-8"))
        OVERRIDES.write_bytes((json.dumps(overrides, indent=2) + "\n").encode("utf-8"))
        print("wrote", ITEMS.name, OVERRIDES.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
