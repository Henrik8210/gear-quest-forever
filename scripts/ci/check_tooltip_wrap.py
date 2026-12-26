#!/usr/bin/env python3
"""GearQuest tooltip rows wrap at Blizzard's width.

A row added with AddLine and no wrap flag stays on one line and stretches
the tooltip. Stenotic's warlock hover grew to fit
"Affliction: Rank #1 for your level (only when combined with ...)".

Every GearQuest row goes through GQ.AddTooltipLine, which passes wrap true.
Blizzard then breaks the row at the tooltip's current width. A blank spacer
may still call AddLine(" ").

Usage: python scripts/ci/check_tooltip_wrap.py
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
ADDON = REPO / "GearQuest"
CORE = ADDON / "Core.lua"
DATA = ADDON / "Data.lua"

BLANK = re.compile(r''':AddLine\(\s*["'](?: |)\\s*["']\s*\)''')
ADD_LINE = re.compile(r":AddLine\(")


def fail(errors: list[str], message: str) -> None:
    errors.append(message)


def main() -> int:
    errors: list[str] = []
    core = CORE.read_text(encoding="utf-8-sig")
    if "function GQ.AddTooltipLine(" not in core:
        fail(errors, "GearQuest/Core.lua: GQ.AddTooltipLine is missing")
    helper = core.split("function GQ.AddTooltipLine(", 1)[-1].split("\nfunction ", 1)[0]
    if "tooltip:AddLine(text, r or 1, g or 1, b or 1, true)" not in helper:
        fail(errors, "GearQuest/Core.lua: GQ.AddTooltipLine must pass wrap true")

    data = DATA.read_text(encoding="utf-8-sig")
    for signature in (
        "function GQ.Data:AppendOtherSpecRanks(",
        "function GQ.Data:AppendGearScoreLine(",
        "function GQ.Data:PaintItemScoreTooltip(",
    ):
        start = data.find(signature)
        if start < 0:
            fail(errors, f"GearQuest/Data.lua: {signature} is missing")
            continue
        rest = data[start + len(signature) :]
        nxt = re.search(r"\nfunction ", rest)
        body = rest[: nxt.start()] if nxt else rest
        if "GQ.AddTooltipLine(" not in body:
            fail(errors, f"GearQuest/Data.lua: {signature} does not wrap its rows")

    for path in sorted(ADDON.rglob("*.lua")):
        if "_generated" in path.parts:
            continue
        text = path.read_text(encoding="utf-8-sig")
        rel = path.relative_to(REPO).as_posix()
        for number, line in enumerate(text.splitlines(), 1):
            stripped = line.strip()
            if stripped.startswith("--"):
                continue
            if not ADD_LINE.search(line):
                continue
            if path.name == "Core.lua" and "function GQ.AddTooltipLine(" in core:
                # The helper itself is the only AddLine that paints a row.
                if "tooltip:AddLine(" in line:
                    continue
            if BLANK.search(line) or ':AddLine(" ")' in line or ":AddLine(' ')" in line:
                continue
            fail(errors, f"{rel}:{number}: tooltip row must use GQ.AddTooltipLine")

    if errors:
        for message in errors:
            print("FAIL", message)
        return 1
    print("Tooltip wrap check passed: GearQuest rows wrap at Blizzard's width")
    return 0


if __name__ == "__main__":
    sys.exit(main())
