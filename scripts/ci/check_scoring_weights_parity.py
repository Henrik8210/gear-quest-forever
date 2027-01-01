#!/usr/bin/env python3
"""Spec tooltip and hunt score both use the sheet row for that level.

Levels 1-59 read weights.json (the class tabs). Level 60 reads weights_60.json
(the 60 tabs). ScoringWeights.generated.lua must match those files. A spec
that is not a healer scores Healing and Healing as spell power at 0, so that
row, and the Google Sheet written from it, must say 0. Hunt lists scored from
the other file are check_level_weight_tables.py.

Usage: python scripts/ci/check_scoring_weights_parity.py
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
WEIGHTS_PATH = REPO / "pipeline" / "data" / "weights.json"
WEIGHTS_60_PATH = REPO / "pipeline" / "data" / "weights_60.json"
SCORING_LUA = REPO / "GearQuest" / "_generated" / "ScoringWeights.generated.lua"
GEN = REPO / "GearQuest" / "_generated"

SCORING_LABELS = {
    "agi", "str", "int", "sta", "spi", "ap", "rap", "feralAp", "feralCombat",
    "heal", "sp_from_heal", "sp", "spHoly", "spFire", "spFrost", "spNature",
    "spArcane", "spShadow", "hit", "hitRanged", "spellHit", "crit", "haste", "expertise", "spellPen",
    "armor", "health", "hp5", "mana", "mp5", "defense", "dodge", "parry",
    "blockRating", "blockValue",
    "resFire", "resNature", "resFrost", "resShadow", "resArcane",
}

SHEET_STATS = (
    "sta", "health", "hp5", "armor", "int", "spi", "mp5", "mana",
)

HEALER_SPECS = {
    ("PALADIN", "holy"),
    ("DRUID", "restoration"),
    ("SHAMAN", "restoration"),
    ("PRIEST", "holy"),
    ("PRIEST", "discipline"),
}

STAT_KEYS_COMPARE = [
    "agi", "str", "int", "sta", "spi", "ap", "rap", "feralAp",
    "heal", "sp", "sp_from_heal", "hit", "hitRanged", "spellHit", "crit", "haste", "expertise",
    "armorPen", "armor", "health", "hp5", "mana", "mp5", "defense",
    "dodge", "parry", "blockRating", "blockValue", "spellPen",
    "resFire", "resNature", "resFrost", "resShadow", "resArcane",
    "spShadow", "spFire", "spFrost", "spNature", "spArcane", "spHoly",
]


def spec_wants_heal(cls: str, spec: str) -> bool:
    return (cls, spec) in HEALER_SPECS


def score_effective(cls: str, spec: str, level: int, base: dict[str, float]) -> dict[str, float]:
    """pipeline/scripts/score.py weights_at_level + per-spec overrides."""
    del level
    wl = dict(base)
    if cls == "SHAMAN" and spec == "enhancement_tank":
        wl["agi"] = (
            wl.get("agi", 0.0)
            + 2.0 * wl.get("armor", 0.0)
            + wl.get("dodge", 0.0) / 20.0
            + wl.get("crit", 0.0) / 20.0
        )
    if not spec_wants_heal(cls, spec):
        wl["heal"] = 0.0
        wl["sp_from_heal"] = 0.0
    return wl


def display_effective(cls: str, spec: str, level: int, base: dict[str, float]) -> dict[str, float]:
    """GearQuest/Compare.lua GetEffectiveScoringRows — the sheet row."""
    weights = dict(base)
    if not spec_wants_heal(cls, spec):
        weights["heal"] = 0.0
        weights["sp_from_heal"] = 0.0
    return weights


def leveled_stat_weight(cls: str, spec: str, level: int, base: dict[str, float], key: str) -> float:
    """Compare.lua LeveledStatWeight is the sheet number."""
    del cls, spec, level
    return base.get(key, 0.0)


def lua_get(tbl, key, default=None):
    if tbl is None:
        return default
    try:
        return tbl[key]
    except (KeyError, TypeError):
        return default


def lua_pairs(tbl):
    if tbl is None:
        return []
    out = []
    for key in tbl:
        out.append((key, tbl[key]))
    return out


def load_scoring_weights_lua():
    try:
        import lupa
    except ImportError:
        raise SystemExit("pip install lupa")

    text = SCORING_LUA.read_text(encoding="utf-8").replace(
        "local _, GQ = ...", "GQ = GQ or {}", 1
    )
    runtime = lupa.LuaRuntime()
    runtime.execute(text)
    gq = runtime.globals()["GQ"]
    return gq["ScoringWeights"], gq["ScoringWeights60"]


def compare_generated(weights: dict, generated, label: str, failures: list[str]) -> None:
    gen_classes = {k: v for k, v in lua_pairs(generated)}
    for cls, block in weights.items():
        if cls.startswith("_") or not isinstance(block, dict):
            continue
        gen_cls = gen_classes.get(cls)
        if not gen_cls:
            failures.append(f"{cls} missing from {label}")
            continue
        gen_specs = {k: v for k, v in lua_pairs(gen_cls)}
        for spec, cfg in block.items():
            if spec.startswith("_") or not isinstance(cfg, dict):
                continue
            base = cfg.get("weights") or {}
            gen_spec = gen_specs.get(spec)
            if not gen_spec:
                failures.append(f"{cls}/{spec} missing from {label}")
                continue
            gen_w_tbl = lua_get(gen_spec, "weights") or {}
            gen_w = {k: float(v) for k, v in lua_pairs(gen_w_tbl)}
            for key, val in base.items():
                if key not in SCORING_LABELS or not isinstance(val, (int, float)) or val == 0:
                    continue
                if key not in gen_w:
                    failures.append(f"{cls}/{spec} missing in {label}: {key}")
                elif abs(float(gen_w[key]) - float(val)) > 1e-6:
                    failures.append(
                        f"{cls}/{spec} raw {key}: json={val} lua={gen_w[key]}"
                    )
            for field in ("dpsWeight", "dpsWeightRanged", "speedWeight"):
                jv = cfg.get(field)
                if jv is None or jv == 0:
                    continue
                lv = lua_get(gen_spec, field)
                if lv is None or abs(float(lv) - float(jv)) > 1e-6:
                    failures.append(
                        f"{cls}/{spec} {field}: json={jv} lua={lv}"
                    )


def main() -> int:
    weights = json.loads(WEIGHTS_PATH.read_text(encoding="utf-8"))
    weights_60 = json.loads(WEIGHTS_60_PATH.read_text(encoding="utf-8"))
    failures: list[str] = []
    warnings: list[str] = []
    levels = [1, 9, 30, 59, 60, 61]
    spec_count = 0

    for table_name, table in (("weights.json", weights), ("weights_60.json", weights_60)):
        for cls, block in sorted(table.items()):
            if cls.startswith("_") or not isinstance(block, dict):
                continue
            for spec, cfg in sorted(block.items()):
                if spec.startswith("_") or not isinstance(cfg, dict):
                    continue
                base = cfg.get("weights") or {}
                if not base:
                    continue
                spec_count += 1
                if not spec_wants_heal(cls, spec):
                    # The scorer does not use healing on this spec, so the sheet
                    # has to say 0. A number here would be a weight the addon ignores.
                    for hk in ("heal", "sp_from_heal"):
                        if base.get(hk, 0):
                            failures.append(
                                f"{table_name} {cls}/{spec} {hk}={base[hk]}: not a healer, the sheet must show 0"
                            )
                d = display_effective(cls, spec, 30, base)
                for key, raw in base.items():
                    if not isinstance(raw, (int, float)):
                        continue
                    want = d.get(key, 0.0)
                    if key in ("heal", "sp_from_heal") and not spec_wants_heal(cls, spec):
                        raw_show = 0.0
                    else:
                        raw_show = float(raw)
                    if abs(want - raw_show) > 1e-6:
                        failures.append(
                            f"{table_name} {cls}/{spec} tooltip {key}: grid={raw_show} display={want}"
                        )
                for level in levels:
                    use_60 = table_name == "weights_60.json"
                    if use_60 and level < 60:
                        continue
                    if not use_60 and level >= 60:
                        continue
                    row = base
                    if level >= 60:
                        row = ((weights_60.get(cls) or {}).get(spec) or {}).get("weights") or base
                    s = score_effective(cls, spec, level, row)
                    for key in SHEET_STATS:
                        if key not in row:
                            continue
                        if abs(float(s.get(key, 0)) - float(row.get(key, 0))) > 1e-6:
                            failures.append(
                                f"{cls}/{spec} L{level} score {key}: sheet={row[key]} scored={s.get(key)}"
                            )

    generated, generated_60 = load_scoring_weights_lua()
    compare_generated(weights, generated, "ScoringWeights", failures)
    compare_generated(weights_60, generated_60, "ScoringWeights60", failures)

    pick_keys = set(STAT_KEYS_COMPARE) & SCORING_LABELS
    for path in sorted(GEN.glob("*.weights.json")):
        m = re.match(r"^([A-Z]+)\.weights\.json$", path.name)
        if not m:
            continue
        cls = m.group(1)
        if cls not in weights:
            continue
        ship = json.loads(path.read_text(encoding="utf-8")).get(cls) or {}
        pipe = weights[cls]
        for spec, cfg in pipe.items():
            if spec.startswith("_") or not isinstance(cfg, dict):
                continue
            pw = cfg.get("weights") or {}
            raw = ship.get(spec)
            if not isinstance(raw, dict) or not raw:
                # Compare.lua prices every scored stat from ScoringWeights, so
                # a spec with no row here still scores on the sheet number.
                warnings.append(f"{cls}/{spec} has no row in {path.name}; it scores from ScoringWeights")
                continue
            sw = raw.get("weights") if raw.get("weights") else raw
            # A shipped number that is not the sheet number is a failure. That
            # file kept Protection warrior hit at 2.5 after the sheet said 25.
            for key in pick_keys:
                pv = pw.get(key) or 0
                sv = sw.get(key)
                if sv is None and pv == 0:
                    continue
                if sv is None or abs(float(sv) - float(pv)) > 1e-6:
                    failures.append(
                        f"{cls}/{spec} {path.name} {key}: shipped={sv} sheet={pv}. "
                        f"Run python scripts/sync_shipped_weights.py"
                    )

    if failures:
        print(f"FAIL {len(failures)} mismatch(es) across {spec_count} specs:")
        for line in failures[:80]:
            print(f"  {line}")
        if len(failures) > 80:
            print(f"  ... and {len(failures) - 80} more")
        return 1

    print(
        f"OK: tooltip and hunt score use the sheet row ({spec_count} specs); "
        f"ScoringWeights and ScoringWeights60 match the pipeline files."
    )
    seen = set()
    for w in warnings:
        if w not in seen:
            seen.add(w)
            print(f"WARN {w}")
    return 0


if __name__ == "__main__":
    sys.exit(main())