#!/usr/bin/env python3
"""Copy the weights.json numbers into GearQuest/_generated/<CLASS>.weights.json.

Those eight files feed StatWeights.generated.lua, the table the addon reads
when it scores an item from its tooltip. They used to be edited by hand, and
WARRIOR.weights.json kept Protection hit at 2.5 and crit at 3.5 after the
sheet said 25 and 42. pipeline/data/weights.json is the sheet. Every scored
stat in a shipped spec is set to that row, and a stat the row leaves out is 0.

  python scripts/sync_shipped_weights.py           # write, then regenerate the Lua
  python scripts/sync_shipped_weights.py --check   # exit 1 when a file differs

After a write run: node scripts/generate-stat-weights-lua.mjs
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PIPELINE = ROOT / "pipeline" / "data" / "weights.json"
GEN = ROOT / "GearQuest" / "_generated"

# The stats both tables score. Keep in step with SCORING_LABELS in
# scripts/generate-stat-weights-lua.mjs.
SCORED = (
    "agi", "str", "int", "sta", "spi", "ap", "rap", "feralAp", "feralCombat",
    "heal", "sp_from_heal", "sp", "spHoly", "spFire", "spFrost", "spNature",
    "spArcane", "spShadow", "hit", "hitRanged", "spellHit", "crit", "haste", "expertise", "spellPen",
    "armor", "health", "hp5", "mana", "mp5", "defense", "dodge", "parry",
    "blockRating", "blockValue",
    "resFire", "resNature", "resFrost", "resShadow", "resArcane",
)


def sync(check: bool) -> int:
    pipe = json.loads(PIPELINE.read_text(encoding="utf-8"))
    differences: list[str] = []
    for path in sorted(GEN.glob("*.weights.json")):
        cls = path.name.split(".")[0]
        block = pipe.get(cls)
        if not isinstance(block, dict):
            continue
        doc = json.loads(path.read_text(encoding="utf-8"))
        ship = doc.get(cls) or {}
        changed = False
        for spec, cfg in block.items():
            if spec.startswith("_") or not isinstance(cfg, dict):
                continue
            row = ship.get(spec)
            if not isinstance(row, dict):
                continue
            want = cfg.get("weights") or {}
            have = row.get("weights") if isinstance(row.get("weights"), dict) else row
            for key in SCORED:
                pv = want.get(key, 0) or 0
                sv = have.get(key)
                if sv is None and pv == 0:
                    continue
                if sv is None or abs(float(sv) - float(pv)) > 1e-9:
                    differences.append(f"{cls}/{spec} {key}: shipped={sv} sheet={pv}")
                    have[key] = pv
                    changed = True
        if changed and not check:
            path.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
            print(f"wrote {path.relative_to(ROOT)}")
    for line in differences:
        print(("DIFF " if check else "set  ") + line)
    if check and differences:
        print(f"FAIL {len(differences)} shipped weight(s) differ from pipeline/data/weights.json. "
              "Run python scripts/sync_shipped_weights.py, then node scripts/generate-stat-weights-lua.mjs.")
        return 1
    if not differences:
        print("shipped class weights match pipeline/data/weights.json")
    return 0


if __name__ == "__main__":
    sys.exit(sync("--check" in sys.argv))
