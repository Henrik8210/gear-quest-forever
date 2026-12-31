#!/usr/bin/env python3
"""Every Forever effect item is on the effects list and has an accepted score.

The hunt reads pipeline/data/effect_scores.json. An item the sheet does not
list scores 0 for its Use, chance on hit, or when-struck line. A newly
indexed item with one of those lines has to be on effect_review.json and
accepted into effect_scores.json before the next rescore.

Each class catalog also carries the SHA-256 of the effect_scores.json it
was scored from. A sheet change that is not followed by a rescore leaves
that stamp behind, and this check fails.

Usage: python scripts/ci/check_effect_scores.py
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "pipeline" / "scripts"))

import build_effect_review as review  # noqa: E402

DATA = REPO / "pipeline" / "data"
GEN = REPO / "GearQuest" / "_generated"
REVIEW = DATA / "effect_review.json"
SCORES = DATA / "effect_scores.json"
PENDULUM = "9425"
STAMP = "-- effect_scores "
CLASSES = (
    "Druid", "Hunter", "Mage", "Paladin", "Priest",
    "Rogue", "Shaman", "Warlock", "Warrior",
)


def listed_effect_ids():
    items = json.loads((DATA / "items.json").read_text(encoding="utf-8"))
    review.load_forever_wear()
    found = set()
    for iid_s, item in items.items():
        try:
            iid = int(item.get("id") or iid_s)
        except (TypeError, ValueError):
            continue
        if not review.effect_lines(item):
            continue
        if not review.review_effect_lines(iid, item):
            continue
        if review.forever_wear(iid, item) is None:
            continue
        found.add(iid)
    return found


def catalog_paths():
    paths = []
    for title in CLASSES:
        paths.append(GEN / f"Data.{title}.generated.lua")
        paths.append(GEN / f"Data.{title}.Early.1to9.generated.lua")
    return paths


def catalog_stamp(path: Path) -> str | None:
    for line in path.read_text(encoding="utf-8").splitlines()[:40]:
        if line.startswith(STAMP):
            return line[len(STAMP):].strip()
    return None


def main() -> int:
    failures = 0
    review_ids = {int(row["id"]) for row in json.loads(REVIEW.read_text(encoding="utf-8")).get("items") or []}
    scores = json.loads(SCORES.read_text(encoding="utf-8")).get("items") or {}
    score_ids = {int(key) for key in scores}
    missing_review = sorted(listed_effect_ids() - review_ids)
    missing_score = sorted(review_ids - score_ids)
    extra_score = sorted(score_ids - review_ids)
    if missing_review:
        print("FAIL effect items missing from effect_review.json: "
              + ", ".join(str(i) for i in missing_review[:30]))
        failures += 1
    if missing_score:
        print("FAIL effect_review.json ids missing from effect_scores.json: "
              + ", ".join(str(i) for i in missing_score[:30]))
        failures += 1
    if extra_score:
        print("FAIL effect_scores.json ids missing from effect_review.json: "
              + ", ".join(str(i) for i in extra_score[:30]))
        failures += 1
    pendulum = (scores.get(PENDULUM) or {}).get("values") or {}
    for cls, specs in pendulum.items():
        for spec, pair in specs.items():
            if not isinstance(pair, list) or len(pair) < 2 or float(pair[1]) != 0:
                print(f"FAIL Pendulum of Doom {cls} {spec} level 60 is {pair}, expected 0")
                failures += 1
    digest = hashlib.sha256(SCORES.read_bytes()).hexdigest()
    stale = []
    missing_stamp = []
    for path in catalog_paths():
        if not path.is_file():
            print(f"FAIL {path.name} is missing")
            failures += 1
            continue
        stamped = catalog_stamp(path)
        if not stamped:
            missing_stamp.append(path.name)
        elif stamped != digest:
            stale.append(path.name)
    if missing_stamp:
        print("FAIL catalogs scored without the effects sheet stamp: "
              + ", ".join(missing_stamp))
        failures += 1
    if stale:
        print("FAIL catalogs were not scored from the current effects sheet: "
              + ", ".join(stale))
        failures += 1
    if failures:
        return 1
    print(f"Effect scores cover {len(score_ids)} items")
    print(f"Class catalogs match effect_scores.json {digest[:12]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
