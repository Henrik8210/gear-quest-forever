"""Selecting a reputation hunt must not re-enter the standing read.

ReadFactionStandings opens a collapsed reputation header so a discovered
faction is visible, then closes it again. That fires UPDATE_FACTION. The
handler used to rebuild the parchment, which read standings again, until
the client hit a C stack overflow. Vilyawen hit that on a vendor hunt.
"""
from __future__ import annotations

import re
import unittest
from pathlib import Path

from lupa.lua51 import LuaRuntime

LOG_LUA = Path(__file__).resolve().parents[2] / "GearQuest" / "Log.lua"

FUNCS = (
    "function GQ.Log:ReadFactionStandings()",
    "function GQ.Log:FactionPanelBusy()",
    "function GQ.Log:ArmFactionPanelEcho()",
    "function GQ.Log:PlayerFactionStandings()",
    "function GQ.Log:NoteObtainabilityChanged()",
)


def extract(text: str, signature: str) -> str:
    start = text.find(signature)
    if start < 0:
        raise AssertionError(f"missing {signature}")
    rest = text[start:]
    match = re.search(r"\n(?:local )?function ", rest[len(signature) :])
    end = len(signature) + match.start() if match else len(rest)
    return rest[:end]


STUBS = r"""
GQ = { Log = {} }
READS = 0
EXPANDS = 0
COLLAPSES = 0
DETAIL = 0
TIMERS = {}
C_Timer = { After = function(_, fn) TIMERS[#TIMERS + 1] = fn end }
function FlushTimers()
    local due = TIMERS
    TIMERS = {}
    for i = 1, #due do due[i]() end
end

local otherOpen = false
C_Reputation = {
    GetNumFactions = function()
        return otherOpen and 2 or 1
    end,
    GetFactionDataByIndex = function(i)
        if i == 1 then
            return { name = "Other", isHeader = true, isCollapsed = not otherOpen, isHeaderWithRep = false }
        end
        return { name = "Theramore Expeditionary Force", reaction = 4, isHeader = false, isCollapsed = false }
    end,
    ExpandFactionHeader = function()
        EXPANDS = EXPANDS + 1
        otherOpen = true
        FireFaction()
    end,
    CollapseFactionHeader = function()
        COLLAPSES = COLLAPSES + 1
        otherOpen = false
        FireFaction()
    end,
}

function GQ.Log:PlayStyleWatchesProfessions()
    return true
end
function GQ.Log:PlayerProfessionRanks()
    return {}
end
function GQ.Log:SameRankMap()
    return true
end
function GQ.Log:InvalidateSourceFilterCache() end
function GQ.Log:ScheduleListRefresh() end

-- Same path as the tracker: UPDATE_FACTION clears the cache, then the
-- parchment asks for standings again.
function FireFaction()
    local log = GQ.Log
    if log.FactionPanelBusy and log:FactionPanelBusy() then
        return
    end
    log._playerRep = nil
    log:NoteObtainabilityChanged()
    DETAIL = DETAIL + 1
    log:PlayerFactionStandings()
end
"""


class FactionStandings(unittest.TestCase):
    def setUp(self) -> None:
        text = LOG_LUA.read_text(encoding="utf-8-sig")
        self.lua = LuaRuntime(unpack_returned_tuples=True)
        self.lua.execute(STUBS)
        load = self.lua.eval(
            "function(code) local f, e = loadstring(code); assert(f, e); f() end"
        )
        for signature in FUNCS:
            load(extract(text, signature))
        # Count real standing reads, including a nested one.
        self.lua.execute(
            """
            local read = GQ.Log.ReadFactionStandings
            function GQ.Log:ReadFactionStandings()
                READS = READS + 1
                return read(self)
            end
            """
        )

    def test_header_toggle_does_not_reenter_the_standing_read(self) -> None:
        standings = self.lua.eval("GQ.Log:PlayerFactionStandings()")
        self.assertEqual(self.lua.eval("READS"), 1)
        self.assertEqual(self.lua.eval("EXPANDS"), 1)
        self.assertEqual(self.lua.eval("COLLAPSES"), 1)
        self.assertEqual(self.lua.eval("DETAIL"), 0)
        self.assertEqual(standings["Theramore Expeditionary Force"], 4)
        self.assertTrue(self.lua.eval("GQ.Log:FactionPanelBusy()"))
        self.lua.execute("FireFaction()")
        self.assertEqual(self.lua.eval("READS"), 1)
        self.assertEqual(self.lua.eval("DETAIL"), 0)
        self.lua.execute("FlushTimers()")
        self.assertFalse(self.lua.eval("GQ.Log:FactionPanelBusy()"))

    def test_a_later_reputation_change_still_rereads(self) -> None:
        self.lua.execute("GQ.Log:PlayerFactionStandings()")
        self.lua.execute("FlushTimers()")
        self.lua.execute("FireFaction()")
        self.assertEqual(self.lua.eval("READS"), 2)
        self.assertEqual(self.lua.eval("DETAIL"), 1)

    def test_quest_turnin_reputation_read_does_not_reenter(self) -> None:
        # A turn-in that changes standing fires UPDATE_FACTION. With Get it
        # now or No crafted BoP on, that event reads standings again.
        self.lua.execute("GQ.Log:NoteObtainabilityChanged()")
        self.assertEqual(self.lua.eval("READS"), 1)
        self.assertEqual(self.lua.eval("EXPANDS"), 1)
        self.assertEqual(self.lua.eval("DETAIL"), 0)
        standings = self.lua.eval("GQ.Log._playerRep")
        self.assertEqual(standings["Theramore Expeditionary Force"], 4)


if __name__ == "__main__":
    unittest.main()
