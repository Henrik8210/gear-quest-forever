"""Repo-relative paths for the BiS pipeline.

Not part of the CurseForge zip. Players never run this.
Set GQ_ROOT to override (defaults to the `pipeline/` folder).
"""
import os

ROOT = os.environ.get("GQ_ROOT") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.dirname(ROOT)
DATA = os.path.join(ROOT, "data")
GUIDES_DIR = os.path.join(ROOT, "guides")
OUT = os.path.join(ROOT, "out")
ADDON_GEN = os.path.join(REPO, "GearQuest", "_generated")
G = DATA + os.sep

os.makedirs(OUT, exist_ok=True)

def scored(name):
    """JSON written by score.py (pipeline/out/), not the input tables."""
    return os.path.join(OUT, name)

def forever_missing_ids():
    """Item ids Wowhead Forever 404'd. Those cannot be a hunt target."""
    import re
    path = os.path.join(ADDON_GEN, "Data.ForeverAudit.generated.lua")
    alt = os.path.join(os.path.dirname(REPO), "GearQuest", "GearQuest", "_generated",
                       "Data.ForeverAudit.generated.lua")
    for candidate in (path, alt):
        if os.path.exists(candidate):
            text = open(candidate, encoding="utf-8").read()
            return {int(m.group(1)) for m in re.finditer(r'\[(\d+)\]=\{status="missing"', text)}
    return set()

def forever_beta_copy_ids():
    """Level-30 epic copies of level-60 raid gear. Not live drops.

    Spawned during the level-30 beta, including from level-1 wolves.
    The level-60 ids are the ones that drop. A rescrape must skip these.
    """
    import json
    path = os.path.join(DATA, "forever_beta_copies.json")
    if not os.path.exists(path):
        return set()
    return set(json.load(open(path, encoding="utf-8")).get("ids") or [])

def unconfirmed_item_ids():
    """Ids Wowhead Forever still marks unconfirmed.

    Those hunts stay on the scored list. The log files one as Unsourced
    only when the stored row has no dropper, quest, vendor, profession,
    or zone. A stored source stays while Wowhead still says unconfirmed.
    """
    import json
    path = os.path.join(DATA, "forever_wowhead", "env_change.json")
    if not os.path.exists(path):
        return set()
    env = json.load(open(path, encoding="utf-8")).get("items") or {}
    return {
        int(k)
        for k, row in env.items()
        if (row.get("envChange") or {}).get("status") == "unconfirmed"
    }


def tbc_only_ids():
    """Item ids that exist only in TBC/Outland. Never a Forever hunt target."""
    import json
    path = os.path.join(ADDON_GEN, "data", "tbc_only_item_ids.json")
    if os.path.exists(path):
        return set(json.load(open(path, encoding="utf-8")).get("ids") or [])
    return set()
