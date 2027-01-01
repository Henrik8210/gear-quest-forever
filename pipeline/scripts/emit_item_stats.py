"""Compact stat rows for the in-game custom spec scorer.

One row per item the class hunts already list. Suffix rolls are the jackpot
(top of the range), the same numbers score.py ranks on.
"""
import json
import re
import sys
from pathlib import Path

from equip_percents import merge_equip_percents

ROOT = Path(__file__).resolve().parents[2]
GEN = ROOT / "GearQuest" / "_generated"
ITEMS = ROOT / "pipeline" / "data" / "items.json"
EFFECTS = ROOT / "pipeline" / "data" / "effect_scores.json"
EFFECT_LUA = GEN / "Data.EffectScores.generated.lua"


def effect_lua_text():
    """The accepted effect scores, for the tooltip score and for custom specs."""
    raw = json.loads(EFFECTS.read_text(encoding="utf-8")) if EFFECTS.exists() else {}
    lines = [
        "-- AUTO-GENERATED from pipeline/data/effect_scores.json — do not edit.",
        "-- What a Use, chance-on-hit, or when-struck effect is worth, from the",
        "-- accepted rows of the On use & hit effect items sheet. The hunt score, the",
        "-- tooltip score, and a custom spec read the same number.",
        "-- [itemId] = { CLASS = { spec = { levels 1-59, level 60 } } }",
        "local _, GQ = ...",
        "GQ.EffectScores = {",
    ]
    for item_id in sorted((raw.get("items") or {}), key=lambda n: int(n)):
        classes = []
        for cls, specs in sorted((raw["items"][item_id].get("values") or {}).items()):
            body = ",".join("%s={%s,%s}" % (spec, num(float(pair[0])), num(float(pair[1])))
                            for spec, pair in sorted(specs.items()))
            classes.append("%s={%s}" % (cls, body))
        # An accepted item with no points still has a row, so no proc is added.
        lines.append("    [%s] = {%s}," % (item_id, ",".join(classes)))
    lines.append("}")
    lines.append("")
    return "\n".join(lines)


ROLLS = ROOT / "pipeline" / "data" / "items_random.json"
OUT = GEN / "Data.ItemStats.generated.lua"

FACT_RE = re.compile(r"^\s*\[(\d+)\]=\{")
ROW_RE = re.compile(r"^\s*\{(\d+),")
SKIP = {
    "Data.ForeverAudit.generated.lua",
    "Data.ForeverNew.generated.lua",
    "Data.Unconfirmed.generated.lua",
    "Data.ScoredStats.generated.lua",
    "Data.HuntFacts.generated.lua",
    "Data.QuestFaction.generated.lua",
    "Data.Coordinates.generated.lua",
    "Data.ItemStats.generated.lua",
}
UNIFIED = {
    "spellCrit": "crit",
    "critRanged": "crit",
    "spellHaste": "haste",
}
DEAD = ("armorPen", "resilience")
ARMOR_KIND = {"Cloth", "Leather", "Mail", "Plate"}
RELIC_KIND = {"Totem", "Idol", "Libram"}
LABEL = {
    "sta": "Stamina",
    "int": "Intellect",
    "str": "Strength",
    "agi": "Agility",
    "spi": "Spirit",
    "ap": "Attack Power",
    "rap": "Ranged Attack Power",
    "feralAp": "Feral Attack Power",
    "feralCombat": "Feral Combat",
    "heal": "Healing",
    "sp": "Spell Power",
    "spHoly": "Holy Spell Power",
    "spFire": "Fire Spell Power",
    "spFrost": "Frost Spell Power",
    "spNature": "Nature Spell Power",
    "spArcane": "Arcane Spell Power",
    "spShadow": "Shadow Spell Power",
    "crit": "Critical Strike",
    "hit": "Hit",
    "hitRanged": "Ranged Hit",
    "spellHit": "Spell Hit",
    "haste": "Haste",
    "expertise": "Expertise",
    "defense": "Defense",
    "dodge": "Dodge",
    "parry": "Parry",
    "blockRating": "Block",
    "blockValue": "Block Value",
    "mp5": "Mana per 5",
    "hp5": "Health per 5",
    "health": "Health",
    "mana": "Mana",
    "spellPen": "Spell Penetration",
    "resFire": "Fire Resistance",
    "resNature": "Nature Resistance",
    "resFrost": "Frost Resistance",
    "resShadow": "Shadow Resistance",
    "resArcane": "Arcane Resistance",
    "sp_from_heal": "Healing as spell power",
}


def forever_stats(stats):
    out = dict(stats or {})
    for src, dst in UNIFIED.items():
        if src in out:
            out[dst] = out.get(dst, 0) + (out[src] or 0)
            out[src] = 0
    for key in DEAD:
        if key in out:
            out[key] = 0
    # Keep Damage Done on its own key. The custom scorer folds it into spell
    # power when it scores, using whatever spell power weight is in effect.
    # A heal-only line, with no spell power and no Damage Done, is one third.
    damage = out.get("damageDone") or 0
    heal = out.get("heal") or 0
    explicit = out.get("sp") or 0
    if heal and not explicit and not damage:
        out["sp_from_heal"] = max(out.get("sp_from_heal") or 0, heal / 3.0)
    return out


def num(value):
    if isinstance(value, float) and abs(value - round(value)) < 1e-9:
        return str(int(round(value)))
    if isinstance(value, float):
        return f"{value:.4f}".rstrip("0").rstrip(".")
    return str(int(value) if isinstance(value, int) else value)


def lua_string(value):
    return '"' + str(value).replace("\\", "\\\\").replace('"', '\\"') + '"'


def fmt_range(lo, hi):
    parts = []
    for key, high in sorted(hi.items(), key=lambda kv: -(kv[1] or 0)):
        if not high:
            continue
        low = lo.get(key, high) or high
        label = LABEL.get(key, key)
        if abs(low - high) < 1e-9:
            parts.append("+%s %s" % (num(high), label))
        else:
            parts.append("+%s-%s %s" % (num(low), num(high), label))
    return ", ".join(parts)


def stat_body(stats, extra):
    parts = []
    for key in sorted(stats):
        value = stats[key]
        if not isinstance(value, (int, float)) or not value:
            continue
        parts.append("%s=%s" % (key, num(value)))
    for key, value in extra:
        parts.append("%s=%s" % (key, value))
    return ",".join(parts)


def main():
    ids = set()
    for path in GEN.glob("Data.*.generated.lua"):
        if path.name in SKIP:
            continue
        for line in path.read_text(encoding="latin-1").splitlines():
            found = FACT_RE.match(line) or ROW_RE.match(line)
            if found:
                ids.add(int(found.group(1)))

    raw_items = json.loads(ITEMS.read_text(encoding="utf-8"))
    if isinstance(raw_items, list):
        by_id = {it["id"]: it for it in raw_items}
    else:
        by_id = {int(it.get("id", key)): it for key, it in raw_items.items()}

    raw_rolls = json.loads(ROLLS.read_text(encoding="utf-8"))

    stat_lines = []
    roll_lines = []
    missing = 0
    for item_id in sorted(ids):
        it = by_id.get(item_id)
        if not it:
            missing += 1
            continue
        folded = forever_stats(it.get("stats") or {})
        merge_equip_percents(folded, it.get("effects") or [])
        extra = []
        if it.get("cls") == 2:
            if it.get("dps"):
                extra.append(("dps", num(it["dps"])))
            if it.get("speed"):
                extra.append(("spd", num(it["speed"])))
        kind = it.get("kind") or ""
        if kind in ARMOR_KIND or kind in RELIC_KIND:
            extra.append(("kind", lua_string(kind)))
        if it.get("ilvl"):
            extra.append(("ilvl", num(it["ilvl"])))
        stat_lines.append("[%s]={%s}" % (item_id, stat_body(folded, extra)))

        variants = raw_rolls.get(str(item_id)) or []
        rolls = []
        for variant in variants:
            hi = variant.get("stats") or {}
            hi = {k: v for k, v in hi.items() if isinstance(v, (int, float)) and v}
            if not hi:
                continue
            lo = variant.get("statsMin") or variant.get("stats") or {}
            chance = variant.get("chance")
            if chance is None:
                chance = variant.get("chanceAny")
            piece = ["n=" + lua_string(variant.get("suffix") or "")]
            if chance:
                piece.append("c=" + num(chance))
            if variant.get("suffixId"):
                piece.append("id=" + num(variant["suffixId"]))
            text = fmt_range(lo, hi)
            if text:
                piece.append("r=" + lua_string(text))
            piece.append(stat_body(hi, []))
            rolls.append("{" + ",".join(p for p in piece if p) + "}")
        if rolls:
            roll_lines.append("[%s]={%s}" % (item_id, ",".join(rolls)))

    body = [
        "-- AUTO-GENERATED by pipeline/scripts/emit_item_stats.py — do not edit.",
        "-- Stat rows for items the class hunts already list. Custom specs score these.",
        "local _, GQ = ...",
        "GQ.Data = GQ.Data or {}",
        "GQ.Data.itemStats = {",
        *("    %s," % line for line in stat_lines),
        "}",
        "GQ.Data.itemRolls = {",
        *("    %s," % line for line in roll_lines),
        "}",
        "",
    ]
    if "--check" in sys.argv[1:]:
        # Custom specs and the stat filter read this file. It sat at the
        # v1.5.0 stats until 22 Dec 2026 because a rescore does not write it.
        effect_have = EFFECT_LUA.read_text(encoding="utf-8").splitlines() if EFFECT_LUA.exists() else []
        if effect_have != effect_lua_text().splitlines():
            print("FAIL", EFFECT_LUA.name, "does not match effect_scores.json.")
            print("Run: python pipeline/scripts/emit_item_stats.py")
            sys.exit(1)
        have = OUT.read_text(encoding="utf-8").splitlines() if OUT.exists() else []
        want = "\n".join(body).splitlines()
        if have == want:
            print("OK item stats match items.json and the hunt lists:", len(stat_lines), "items")
            return
        have_set, want_set = set(have), set(want)
        stale = [line for line in want if line not in have_set]
        print("FAIL", OUT.name, "is out of date.", len(stale), "rows differ and",
              len([line for line in have if line not in want_set]), "stored rows are old.")
        for line in stale[:5]:
            print("  ", line.strip()[:160])
        print("Run: python pipeline/scripts/emit_item_stats.py")
        sys.exit(1)
    OUT.write_text("\n".join(body), encoding="utf-8", newline="\n")
    EFFECT_LUA.write_text(effect_lua_text(), encoding="utf-8", newline="\n")
    print("items", len(stat_lines), "rolls", len(roll_lines), "missing", missing, "bytes", OUT.stat().st_size)


if __name__ == "__main__":
    main()
