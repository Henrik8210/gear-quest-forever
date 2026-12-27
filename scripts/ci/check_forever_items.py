#!/usr/bin/env python3
"""Honor Hold, Kurenai, Thrallmar, The Mag'har, and Tranquillien stay out.

Those five reputations are not in Forever. The check fails when a stored
item requires one of them, when one of the 67 known reward ids is stored
or hunted, or when a hunt row requires one of those reputations.

Classic ids below 200000 can still be in the game. This check does not
use the score pool.

Usage: python scripts/ci/check_forever_items.py
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
DATA = REPO / "pipeline" / "data"
GEN = REPO / "GearQuest" / "_generated"
OUTLAND_REPS = {
    "Honor Hold",
    "Kurenai",
    "Thrallmar",
    "The Mag'har",
    "Tranquillien",
}
# The stored rewards of those five reputations. A scrape that drops the
# reputation line must still fail if one of these ids comes back.
OUTLAND_IDS = {
    22985, 22986, 22987, 22990, 22991, 22992, 22993,
    25823, 25824, 25825, 25826,
    28155, 28158, 28162, 28164,
    29135, 29136, 29137, 29138, 29139, 29140, 29141, 29142,
    29145, 29146, 29147, 29148, 29151, 29152, 29153, 29155, 29156,
    29165, 29166, 29167, 29168, 29169,
    35332, 35337, 35339, 35343, 35360, 35364, 35366, 35371, 35377,
    35383, 35386, 35392, 35406, 35409, 35413,
    35464, 35465, 35466, 35467, 35468, 35469, 35470, 35471, 35472,
    35473, 35474, 35475, 35476, 35477, 35478,
}
HUNT_RE = re.compile(r"\{(\d+),\"")


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def rep_names(row: dict) -> list[str]:
    names = []
    for rep in row.get("reqRep") or []:
        names.append(rep[0] if isinstance(rep, (list, tuple)) else rep)
    return names


def main() -> int:
    items = load(DATA / "items.json")
    sources = load(DATA / "sources.json")
    failures: list[str] = []

    def reject(iid: int, where: str, why: str) -> None:
        failures.append(f"{where}: {iid} {why}")

    for key, row in items.items():
        iid = int(key)
        hit = [name for name in rep_names(row) if name in OUTLAND_REPS]
        if hit:
            reject(iid, "items.json", f"requires {hit[0]}")
        elif iid in OUTLAND_IDS:
            reject(iid, "items.json", "is an Outland reputation reward")

    for key in sources:
        iid = int(key)
        if iid in OUTLAND_IDS:
            reject(iid, "sources.json", "is an Outland reputation reward")
        row = items.get(key) or {}
        hit = [name for name in rep_names(row) if name in OUTLAND_REPS]
        if hit:
            reject(iid, "sources.json", f"requires {hit[0]}")

    for path in sorted(GEN.glob("Data.*.generated.lua")):
        if not (
            path.name.endswith("Early.1to9.generated.lua")
            or (path.name.startswith("Data.") and path.name.endswith(".generated.lua"))
        ):
            continue
        text = path.read_text(encoding="utf-8")
        if "Picks" not in text and "Early" not in path.name:
            continue
        seen = set()
        for match in HUNT_RE.finditer(text):
            iid = int(match.group(1))
            if iid in seen:
                continue
            seen.add(iid)
            if iid in OUTLAND_IDS:
                reject(iid, path.name, "is a hunt and is an Outland reputation reward")
                continue
            row = items.get(str(iid)) or {}
            hit = [name for name in rep_names(row) if name in OUTLAND_REPS]
            if hit:
                reject(iid, path.name, f"is a hunt and requires {hit[0]}")

    for line in failures[:80]:
        print(f"FAIL {line}")
    if len(failures) > 80:
        print(f"... and {len(failures) - 80} more")
    print(f"Outland reputation check: {len(failures)} failures")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
