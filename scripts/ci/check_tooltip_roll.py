#!/usr/bin/env python3
"""A plain name with " of " is not a random roll.

v1.5.7 treated every item name containing " of " as a rolled suffix.
Rune of the Guard Captain, Emblem of Slamming, and Pauldrons of Conviction
have no ranked suffix. The rank line then formatted a nil suffix, the
tooltip paint threw, and GameTooltip.gqScoreBusy stayed set. Later bag and
character-panel hovers skipped the GearQuest lines until /reload. The
compare tooltip is a different frame, so its lines stayed.

This check fails when that path can come back:
- LinkHasRandomRoll treats " of " as a roll without a ranked suffix
- LinkSuffixName reads the name without asking LinkHasRandomRoll
- a rank line formats a suffix that was not checked non-empty
- a tooltip paint sets gqScoreBusy and can leave it set after an error

The shipped LinkHasRandomRoll and LinkSuffixName are also run in Lua 5.1
against those plain names.

Usage: python scripts/ci/check_tooltip_roll.py
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

from lupa.lua51 import LuaRuntime

REPO = Path(__file__).resolve().parents[2]
DATA = REPO / "GearQuest" / "Data.lua"
LOG = REPO / "GearQuest" / "Log.lua"


def function_body(text: str, signature: str) -> str:
    start = text.find(signature)
    if start < 0:
        return ""
    nxt = re.search(r"\n(?:local )?function ", text[start + len(signature) :])
    end = start + len(signature) + (nxt.start() if nxt else len(text) - start - len(signature))
    return text[start:end]


def fail(errors: list[str], message: str) -> None:
    errors.append(message)


def check_source(errors: list[str]) -> None:
    data = DATA.read_text(encoding="utf-8-sig")
    log = LOG.read_text(encoding="utf-8-sig")

    roll = function_body(data, "function GQ.Data:LinkHasRandomRoll(")
    if not roll:
        fail(errors, "Data.lua has no LinkHasRandomRoll")
    else:
        if 'string.find(fullName, " of "' not in roll and "string.find(fullName, ' of '" not in roll:
            fail(errors, "LinkHasRandomRoll no longer looks at a name with \" of \"")
        if "GetEntriesByItemId" not in roll or "entry.suffix" not in roll:
            fail(
                errors,
                "LinkHasRandomRoll treats a name with \" of \" as a roll without a ranked suffix. "
                "Rune of the Guard Captain is that case.",
            )
        # The v1.5.7 body returned true from the name alone.
        if re.search(
            r'return\s+fullName\s*~=\s*nil\s+and\s+string\.find\(fullName,\s*" of "',
            roll,
        ):
            fail(errors, "LinkHasRandomRoll returns true from the name alone")

    suffix = function_body(data, "function GQ.Data:LinkSuffixName(")
    if "LinkHasRandomRoll" not in suffix:
        fail(errors, "LinkSuffixName reads a suffix without LinkHasRandomRoll")

    score_line = function_body(data, "function GQ.Data:GearScoreTooltipLine(")
    if 'Rank #%d for your level (%s)' in score_line:
        if "listed.suffix and listed.suffix" not in score_line:
            fail(
                errors,
                "GearScoreTooltipLine formats a roll name without checking listed.suffix is non-empty",
            )

    current = function_body(log, "function GQ.Log:CurrentSpecRankLine(")
    if "(%s)" in current and "rolled and rolled ~=" not in current:
        fail(errors, "CurrentSpecRankLine formats a roll name without checking the suffix is non-empty")

    paint = function_body(data, "function GQ.Data:AddGearScoreToItemTooltip(")
    if "tooltip.gqScoreBusy = true" not in paint:
        fail(errors, "AddGearScoreToItemTooltip no longer sets gqScoreBusy")
    if "pcall(self.PaintItemScoreTooltip" not in paint:
        fail(errors, "AddGearScoreToItemTooltip paints the score without pcall")
    # The clear has to sit after the pcall, on the same path, or an error
    # leaves the next hover with no GearQuest lines.
    busy_at = paint.find("tooltip.gqScoreBusy = true")
    pcall_at = paint.find("pcall(self.PaintItemScoreTooltip")
    clear_at = paint.find("tooltip.gqScoreBusy = nil", pcall_at if pcall_at >= 0 else 0)
    if busy_at < 0 or pcall_at < busy_at or clear_at < pcall_at:
        fail(errors, "AddGearScoreToItemTooltip does not clear gqScoreBusy after the paint pcall")


def lua_functions() -> str:
    data = DATA.read_text(encoding="utf-8-sig")
    roll = function_body(data, "function GQ.Data:LinkHasRandomRoll(")
    suffix = function_body(data, "function GQ.Data:LinkSuffixName(")
    if not roll or not suffix:
        raise SystemExit("could not read LinkHasRandomRoll or LinkSuffixName")
    return (roll + "\n" + suffix).replace("GQ.Data", "Data")


def check_lua(errors: list[str]) -> None:
    lua = LuaRuntime()
    lua.execute(
        """
        Data = {}
        function Data:SuffixIdFromLink(link) return self.suffixId end
        function Data:ItemLinkFullName(link) return self.fullName end
        function Data:ItemLinkToId(link) return self.itemId end
        function Data:GetEntriesByItemId(itemId) return self.entries or {} end
        """
    )
    lua.execute(lua_functions())
    cases = [
        ("Rune of the Guard Captain", None, {}, False),
        ("Emblem of Slamming", None, {}, False),
        ("Pauldrons of Conviction", None, {}, False),
        ("Greater Insignia of the Horde", None, {}, False),
        ("Dervish Cape of Healing", None, {6604: [{"suffix": "of Healing"}]}, True),
        ("Rune of the Guard Captain", 12, {}, True),
    ]
    for name, suffix_id, entries, expect_roll in cases:
        lua.globals().Data.fullName = name
        lua.globals().Data.suffixId = suffix_id
        lua.globals().Data.itemId = 6604 if entries else 19120
        # lupa needs a Lua table for the entry list
        lua.execute("Data.entries = {}")
        if entries:
            lua.execute('Data.entries = { { suffix = "of Healing" } }')
        rolled = lua.eval('Data:LinkHasRandomRoll("item:1")')
        suffix_name = lua.eval('Data:LinkSuffixName("item:1")')
        if bool(rolled) != expect_roll:
            fail(errors, f"{name}: LinkHasRandomRoll returned {rolled}, expected {expect_roll}")
        if not expect_roll and suffix_name not in (None, False):
            fail(errors, f"{name}: LinkSuffixName returned {suffix_name!r} for a plain name")
        if expect_roll and name.endswith("Healing") and suffix_name != "of Healing":
            fail(errors, f"{name}: LinkSuffixName returned {suffix_name!r}")


def main() -> int:
    errors: list[str] = []
    check_source(errors)
    if not errors:
        check_lua(errors)
    if errors:
        for message in errors:
            print("FAIL", message)
        return 1
    print("Tooltip roll check passed: a plain \" of \" name is not a random roll")
    return 0


if __name__ == "__main__":
    sys.exit(main())
