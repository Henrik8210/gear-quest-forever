#!/usr/bin/env python3
"""Levels 1-59 score from the class tabs. Level 60 scores from the 60 tabs.

weights.json is the 1-59 row (Google Sheet tabs Druid, Mage, ...).
weights_60.json is the 60 row (Druid 60, Mage 60, ...). The shipped Lua
tables are checked by check_scoring_weights_parity.py. This check fails
when the scorer or the addon reads the other table, or when a hunt list
whose 1-59 row and 60 row differ was scored from the wrong file.

Usage: python scripts/ci/check_level_weight_tables.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_gear import CLASSES, Catalog  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
WEIGHTS = REPO / "pipeline" / "data" / "weights.json"
WEIGHTS_60 = REPO / "pipeline" / "data" / "weights_60.json"
SCORE_PY = REPO / "pipeline" / "scripts" / "score.py"
CORE_LUA = REPO / "GearQuest" / "Core.lua"
COMPARE_LUA = REPO / "GearQuest" / "Compare.lua"
ENCHANT_LUA = REPO / "GearQuest" / "Enchant.lua"
CUSTOM_LUA = REPO / "GearQuest" / "CustomSpec.lua"
GEN_LUA = REPO / "scripts" / "generate-stat-weights-lua.mjs"
ITEM_STATS = REPO / "GearQuest" / "_generated" / "Data.ItemStats.generated.lua"
ITEMS = REPO / "pipeline" / "data" / "items.json"

# Main hand and off hand can rank a one-hander with its partner, so the
# stored score is not the piece alone. Those slots stay out of the delta.
SKIP_SLOTS = {"MainHand", "SecondaryHand"}
# score.py multiplies armor class only on these slots. A cloak is Cloth
# and still scores without that multiplier.
AC_SLOTS = {"Head", "Shoulder", "Chest", "Wrist", "Hands", "Waist", "Legs", "Feet"}
# A stored score is rounded to two decimals. A larger gap is the other row.
DELTA_TOLERANCE = 0.2
# Below this, the two rows score the piece the same and it proves nothing.
PROOF_DELTA = 1.0
CLASS_FILE = {
    "Druid": "DRUID",
    "Hunter": "HUNTER",
    "Mage": "MAGE",
    "Paladin": "PALADIN",
    "Priest": "PRIEST",
    "Rogue": "ROGUE",
    "Shaman": "SHAMAN",
    "Warlock": "WARLOCK",
    "Warrior": "WARRIOR",
}


def spec_keys(table: dict) -> dict[str, set[str]]:
    out: dict[str, set[str]] = {}
    for cls, block in table.items():
        if cls.startswith("_") or not isinstance(block, dict):
            continue
        out[cls] = {
            spec
            for spec, cfg in block.items()
            if not spec.startswith("_") and isinstance(cfg, dict) and cfg.get("weights")
        }
    return out


def row_differs(a: dict, b: dict) -> bool:
    if (a.get("dpsWeight") or 0) != (b.get("dpsWeight") or 0):
        return True
    if (a.get("dpsWeightRanged") or 0) != (b.get("dpsWeightRanged") or 0):
        return True
    if (a.get("speedWeight") or 0) != (b.get("speedWeight") or 0):
        return True
    if (a.get("armorClass") or {}) != (b.get("armorClass") or {}):
        return True
    wa, wb = a.get("weights") or {}, b.get("weights") or {}
    keys = set(wa) | set(wb)
    return any(float(wa.get(k) or 0) != float(wb.get(k) or 0) for k in keys)


def armor_mult(cfg: dict, kind: str | None) -> float:
    table = cfg.get("armorClass") or {}
    if not kind:
        return 1.0
    return float(table.get(kind, 1.0))


def raw_delta(stats: dict, slot: str, cfg59: dict, cfg60: dict) -> float:
    """How much the stored score should move when the 60 row replaces the 1-59 row."""
    w59 = cfg59.get("weights") or {}
    w60 = cfg60.get("weights") or {}
    delta = 0.0
    for key, value in stats.items():
        if key in ("kind", "ilvl", "dps", "spd") or not isinstance(value, (int, float)):
            continue
        delta += float(value) * (float(w60.get(key) or 0) - float(w59.get(key) or 0))
    dps = float(stats.get("dps") or 0)
    if dps:
        if slot == "Ranged":
            delta += dps * (
                float(cfg60.get("dpsWeightRanged") or 0) - float(cfg59.get("dpsWeightRanged") or 0)
            )
        else:
            delta += dps * (float(cfg60.get("dpsWeight") or 0) - float(cfg59.get("dpsWeight") or 0))
    kind = stats.get("kind")
    if slot in AC_SLOTS:
        ac59 = armor_mult(cfg59, kind if isinstance(kind, str) else None)
        ac60 = armor_mult(cfg60, kind if isinstance(kind, str) else None)
    else:
        ac59 = ac60 = 1.0
    # The catalog stores the score after the armor multiplier. With the same
    # multiplier the delta scales with it. A changed multiplier needs the
    # unscaled score, which the catalog does not store, so that case is
    # checked only for the multiplier itself staying on the matching row.
    if abs(ac59 - ac60) > 1e-9:
        return 0.0
    return delta * ac59


def effect_item_ids() -> set[int]:
    """A Use or a proc is priced outside the stat row, and some of those
    points follow the stamina weight. The stat delta cannot see them."""
    raw = json.loads(ITEMS.read_text(encoding="utf-8"))
    found = set()
    for key, row in raw.items():
        if not isinstance(row, dict):
            continue
        if row.get("effects") or row.get("procs") or row.get("effectDriven"):
            found.add(int(key))
    return found


def load_item_stats() -> dict[int, dict]:
    try:
        import lupa
    except ImportError:
        raise SystemExit("pip install lupa")
    text = ITEM_STATS.read_text(encoding="utf-8-sig").replace(
        "local _, GQ = ...", "GQ = { Data = {} }", 1
    )
    runtime = lupa.LuaRuntime()
    runtime.execute(text)
    raw = runtime.globals()["GQ"]["Data"]["itemStats"]
    out: dict[int, dict] = {}
    for item_id, row in raw.items():
        stats = {}
        for key, value in row.items():
            stats[str(key)] = value
        out[int(item_id)] = stats
    return out


def covering(rows: list[tuple], spec: str, faction: str, level: int) -> dict[tuple, tuple]:
    found: dict[tuple, tuple] = {}
    for row in rows:
        item, slot, lo, hi, _rank, row_spec, row_faction, score = row[:8]
        suffix = row[10] if len(row) > 10 else ""
        if row_spec != spec or row_faction != faction:
            continue
        if not (lo <= level <= hi):
            continue
        if slot in SKIP_SLOTS:
            continue
        found[(int(item), slot, suffix or "")] = row
    return found


def check_code(fail) -> None:
    score = SCORE_PY.read_text(encoding="utf-8")
    if "weights_60.json" not in score:
        fail("score.py does not load weights_60.json")
    if "table = W60 if level >= 60 else W" not in score:
        fail("score.py spec_row does not read weights.json below 60 and weights_60.json at 60")
    if "row=spec_row(cls, spec_key, level)" not in score:
        fail("score.py run() does not score each level from spec_row")
    if "dpsWRanged=row.get(\"dpsWeightRanged\", 0.0)" not in score:
        fail("score.py run() does not take the ranged weapon weight from that level's row")

    core = CORE_LUA.read_text(encoding="utf-8-sig")
    if "function GQ:ScoringClassTable(classFile, level)" not in core:
        fail("Core.lua is missing ScoringClassTable")
    if "if level >= 60 and GQ.ScoringWeights60 then" not in core:
        fail("ScoringClassTable does not switch to ScoringWeights60 at level 60")
    if "local tables = GQ.ScoringWeights" not in core:
        fail("ScoringClassTable does not start from ScoringWeights")

    for path, label in (
        (COMPARE_LUA, "Compare.lua"),
        (ENCHANT_LUA, "Enchant.lua"),
        (CUSTOM_LUA, "CustomSpec.lua"),
    ):
        text = path.read_text(encoding="utf-8-sig")
        if "ScoringClassTable" not in text:
            fail(f"{label} does not read the level's weight table through ScoringClassTable")

    gen = GEN_LUA.read_text(encoding="utf-8")
    if "weights_60.json" not in gen or "GQ.ScoringWeights60" not in gen:
        fail("generate-stat-weights-lua.mjs does not write ScoringWeights60 from weights_60.json")
    if "weights.json" not in gen or "GQ.ScoringWeights" not in gen:
        fail("generate-stat-weights-lua.mjs does not write ScoringWeights from weights.json")


def check_files(weights: dict, weights_60: dict, fail) -> None:
    keys = spec_keys(weights)
    keys_60 = spec_keys(weights_60)
    if set(keys) != set(keys_60):
        fail(
            "weights.json and weights_60.json name different classes: "
            f"{sorted(set(keys) ^ set(keys_60))}"
        )
    for cls in sorted(set(keys) & set(keys_60)):
        if keys[cls] != keys_60[cls]:
            fail(
                f"{cls}: weights.json and weights_60.json name different specs: "
                f"{sorted(keys[cls] ^ keys_60[cls])}"
            )


def check_catalogs(weights: dict, weights_60: dict, fail) -> int:
    stats = load_item_stats()
    effect_ids = effect_item_ids()
    cat = Catalog()
    proofs = 0
    for cls_name in CLASSES:
        cls = CLASS_FILE[cls_name]
        block = weights.get(cls) or {}
        block_60 = weights_60.get(cls) or {}
        differing = [
            spec
            for spec, cfg in block.items()
            if not spec.startswith("_")
            and isinstance(cfg, dict)
            and cfg.get("weights")
            and isinstance(block_60.get(spec), dict)
            and row_differs(cfg, block_60[spec])
        ]
        if not differing:
            continue
        cat.load(cls_name)
        rows = cat.rows[cls_name]
        facts = cat.item[cls_name]
        for spec in differing:
            cfg59 = block[spec]
            cfg60 = block_60[spec]
            spec_proofs = 0
            for faction in ("Alliance", "Horde"):
                at59 = covering(rows, spec, faction, 59)
                at60 = covering(rows, spec, faction, 60)
                at39 = covering(rows, spec, faction, 39)
                w59 = float(cfg59.get("dpsWeightRanged") or 0)
                w60 = float(cfg60.get("dpsWeightRanged") or 0)
                if abs(w59 - w60) > 1e-9:
                    wand = at39.get((274425, "Ranged", ""))
                    wand_stats = stats.get(274425) or {}
                    dps = float(wand_stats.get("dps") or 0)
                    if wand and dps:
                        stored = float(wand[7])
                        # The DPS term alone separates a weight of 7 from 0.1.
                        # Stats on the wand move the score a little; the nearer
                        # of the two DPS terms is the row that was used.
                        if abs(stored - dps * w59) > abs(stored - dps * w60):
                            fail(
                                f"{cls_name} {spec} {faction} White Obsidian Wand at 39 "
                                f"scores {stored}, closer to the 60 wand weight {w60} "
                                f"than the 1-59 weight {w59}"
                            )
                        else:
                            spec_proofs += 1
                            proofs += 1
                for key, row59 in at59.items():
                    row60 = at60.get(key)
                    if not row60:
                        continue
                    item, slot, suffix = key
                    if suffix:
                        continue
                    fact = facts.get(item)
                    if fact and fact[2]:
                        continue
                    item_stats = stats.get(item)
                    if not item_stats or item in effect_ids:
                        continue
                    expect = raw_delta(item_stats, slot, cfg59, cfg60)
                    if abs(expect) < PROOF_DELTA:
                        continue
                    stored = float(row60[7]) - float(row59[7])
                    if abs(stored - expect) > DELTA_TOLERANCE:
                        fail(
                            f"{cls_name} {spec} {faction} {slot} {item} scores "
                            f"{row59[7]} at 59 and {row60[7]} at 60 (delta {stored:.2f}); "
                            f"the 60 row moves that piece by {expect:.2f}"
                        )
                    else:
                        spec_proofs += 1
                        proofs += 1
            if spec_proofs == 0:
                fail(
                    f"{cls_name} {spec}: the 1-59 row and the 60 row differ, and no "
                    f"hunt on both lists shows which row scored level 60"
                )
    return proofs


def main() -> int:
    failures: list[str] = []
    fail = failures.append
    weights = json.loads(WEIGHTS.read_text(encoding="utf-8"))
    weights_60 = json.loads(WEIGHTS_60.read_text(encoding="utf-8"))
    check_code(fail)
    check_files(weights, weights_60, fail)
    proofs = check_catalogs(weights, weights_60, fail)
    if failures:
        print(f"FAIL {len(failures)} level-weight problem(s):")
        for line in failures[:80]:
            print(f"  {line}")
        if len(failures) > 80:
            print(f"  ... and {len(failures) - 80} more")
        return 1
    print(
        "OK: levels 1-59 score from weights.json and level 60 from weights_60.json "
        f"({proofs} catalog proofs)."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
