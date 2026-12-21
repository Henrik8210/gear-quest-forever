"""Combat value for relics (Totem / Idol / Libram) from effect text."""
import re

# Specs that primarily cast in PvE — benefit from "mana reg while casting".
_CASTER_SPECS = {
    ("SHAMAN", "elemental"),
    ("SHAMAN", "restoration"),
    ("PRIEST", "holy"),
    ("PRIEST", "discipline"),
    ("PRIEST", "shadow"),
    ("MAGE", "arcane"),
    ("MAGE", "fire"),
    ("MAGE", "frost"),
    ("WARLOCK", "affliction"),
    ("WARLOCK", "demonology"),
    ("WARLOCK", "destruction"),
    ("DRUID", "balance"),
    ("DRUID", "restoration"),
    ("PALADIN", "holy"),
}

# Utility CD trims — small for DPS casters, modest for healers/enhancement.
_GROUNDING_CD_SPECS = {
    ("SHAMAN", "restoration"): 0.35,
    ("SHAMAN", "enhancement"): 0.12,
    ("SHAMAN", "enhancement_tank"): 0.22,
    ("SHAMAN", "elemental"): 0.04,
}


def relic_effect_text(it):
    parts = []
    for key in ("effects", "procs"):
        for line in it.get(key) or []:
            if line and line not in parts:
                parts.append(line)
    # Forever rewrote some idol lines. Idol of Ferocity now cuts Claw and
    # Rake energy, while the old unscored flag still says +20 damage. Score
    # the live effect. The flag is only a fallback when the effect is empty.
    if parts:
        return " ".join(parts)
    for flag in it.get("flags") or []:
        if isinstance(flag, str) and flag.startswith("unscored:"):
            parts.append(flag[9:])
    return " ".join(parts)


def score_relic(it, cls, spec, w, level=0):
    """Points in the same currency as stat weights (compare only within one slot)."""
    text = relic_effect_text(it)
    if not text:
        return 0.0

    low = text.lower()
    s = 0.0
    w = w or {}

    m = re.search(r"increases healing done by ([^b]+?) by up to (\d+)", low)
    if m:
        s += int(m.group(2)) * w.get("heal", w.get("sp", 1.0))

    m = re.search(r"increases the damage of (.+?) by up to (\d+)", low)
    if m:
        s += int(m.group(2)) * w.get("sp", 1.0)
    # Totem of the Storm: "Increases damage done by Chain Lightning and
    # Lightning Bolt by up to 33." Same number as the "damage of" line.
    m = re.search(r"increases damage done by (.+?) by up to (\d+)", low)
    if m:
        s += int(m.group(2)) * w.get("sp", 1.0)

    m = re.search(r"allows (\d+)% of your mana regeneration to continue while casting", low)
    if m and (cls, spec) in _CASTER_SPECS:
        pct = int(m.group(1))
        # Sustained casting mana. The 8/5/2 coefficients were tuned against
        # the sheet weights, where 8% regen ties +33 spell power. At 60 the
        # term is halved so Totem of the Storm and Totem of Life lead the
        # slot and the leveling totem stays on the list. The sheet weights
        # are not doubled first.
        term = pct * (
            w.get("mp5", 0.2) * 8.0
            + w.get("spi", 0.1) * 5.0
            + w.get("int", 0.3) * 2.0
        )
        if level >= 60:
            term *= 0.5
        s += term

    m = re.search(r"reduces the cooldown of ([^.]+?) by (\d+)\s*sec", low)
    if m:
        sec = int(m.group(2))
        mult = _GROUNDING_CD_SPECS.get((cls, spec), 0.05)
        if "grounding" in m.group(1).lower():
            s += sec * mult
        else:
            s += sec * mult * 0.5

    if "lava burst" in low and cls == "SHAMAN" and spec == "elemental":
        # Rune unlock is strong but secondary to in-combat mana for levelling BiS.
        s += 12.0 * w.get("sp", 1.0)

    # Feral idols. The live Forever line is the effect. A relic with no
    # scored line falls back to item level * 0.01, which put Idol of
    # Ferocity behind idols that do nothing for cat.
    if cls == "DRUID" and spec == "feral":
        m = re.search(r"reduces the energy cost of claw and rake by (\d+)", low)
        if m:
            s += int(m.group(1)) * 2.5
        m = re.search(r"increases the duration of rip by (\d+)\s*sec", low)
        if m:
            s += int(m.group(1)) * 2.0
        m = re.search(r"increases the damage of your claw and rake abilites by (\d+)", low)
        if m:
            s += int(m.group(1)) * 0.2
        m = re.search(r"increases the damage dealt by mangle \(cat\) by (\d+)", low)
        if m:
            s += int(m.group(1)) * 0.15
    if cls == "DRUID" and spec == "bear":
        m = re.search(r"reduces the rage cost of maul and swipe by (\d+)", low)
        if m:
            s += int(m.group(1)) * 2.5
        m = re.search(r"enrage ability generates an additional (\d+) rage", low)
        if m:
            s += int(m.group(1)) * 0.35
        m = re.search(r"lacerate hits have a (\d+)% chance to reset the cooldown on mangle", low)
        if m:
            s += int(m.group(1)) * 0.6
        m = re.search(r"increases your armor contribution from items by (\d+)%", low)
        if m:
            s += int(m.group(1)) * 1.5
        m = re.search(r"increases the damage dealt by mangle \(bear\) by (\d+)", low)
        if m:
            s += int(m.group(1)) * 0.08

    return s
