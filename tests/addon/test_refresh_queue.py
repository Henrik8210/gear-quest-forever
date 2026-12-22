"""A cancelled arrow rebuild must not stop later hunt-list refreshes.

GQ:RefreshUI waits for Indicator:RebuildCacheAsync to call back. Turning on
simulation, or a second rebuild, cancelled the running one and dropped that
callback, so every later RefreshUI only queued. The next custom spec then kept
"Working on your BiS hunt lists..." on screen until /reload.

Runs the real RefreshUI, Indicator.lua, and CustomSpec.lua on a fake frame clock.
"""
from __future__ import annotations

import re
import unittest
from pathlib import Path

from lupa.lua51 import LuaRuntime

ADDON = Path(__file__).resolve().parents[2] / "GearQuest"

STUBS = """
local timers = {}
C_Timer = { After = function(delay, fn) timers[#timers + 1] = { delay, fn } end }
function Frame()
    local due, keep = {}, {}
    for _, t in ipairs(timers) do
        if t[1] <= 0 then due[#due + 1] = t[2] else keep[#keep + 1] = { t[1] - 0.016, t[2] } end
    end
    timers = keep
    for _, fn in ipairs(due) do fn() end
end
function Frames(n) for _ = 1, n do Frame() end end
ERRORS = {}
function geterrorhandler() return function(err) ERRORS[#ERRORS + 1] = tostring(err) end end
function hooksecurefunc() end
GQ = { L = setmetatable({}, { __index = function(_, k) return k end }) }
function GQ.LocaleTable(t) return t end
function GQ.TN(_, text) return text end
function GQ.TL(text) return text end
function GQ.TX(text) return text end
function GQ:IsPreviewEnabled() return PREVIEW end
function GQ:GetEffectiveClass() return "HUNTER" end
SLOTS = { "Head", "Chest", "Legs", "Feet", "Waist", "Hands" }
GQ.Data = {}
function GQ.Data:WarmQueryCacheAsync(fn) fn() end
function GQ.Data:GetSlotsForClass() return SLOTS end
PAINTS = 0
GQ.Log = { frame = { IsShown = function() return true end } }
function GQ.Log:ScheduleListRefresh()
    C_Timer.After(0.15, function()
        PAINTS = PAINTS + 1
        GQ.Custom:NoteListPainted()
    end)
end
"""

AFTER_LOAD = """
function GQ.Indicator:RebuildCacheForSlot(slot)
    if slot == FAIL_SLOT then error("slot failed") end
end
function GQ.Indicator:RefreshAll() end
SPINNER = false
GQ.Custom._working = { Hide = function() SPINNER = false end, IsShown = function() return SPINNER end }
-- What Pump leaves behind when a spec has been scored, then SetSelectedSpec.
function SpecScored()
    SPINNER = true
    GQ.Custom._awaitList = true
    GQ:RefreshUI({ reason = "spec" })
end
"""


class RefreshQueue(unittest.TestCase):
    def setUp(self) -> None:
        self.lua = LuaRuntime(unpack_returned_tuples=True)
        self.lua.execute(STUBS)
        load = self.lua.eval(
            "function(code, name) local f, e = loadstring(code, name); assert(f, e); return f('GearQuestForever', GQ) end"
        )
        core = (ADDON / "Core.lua").read_text(encoding="utf-8-sig")
        refresh = re.search(r"^function GQ:RefreshUI\(opts\)\n.*?^end\n", core, re.MULTILINE | re.DOTALL)
        self.assertIsNotNone(refresh, "GQ:RefreshUI not found in Core.lua")
        load("local _, GQ = ...\n" + refresh.group(0), "@Core.lua")
        for name in ("Indicator.lua", "CustomSpec.lua"):
            load((ADDON / name).read_text(encoding="utf-8-sig"), "@" + name)
        self.lua.execute(AFTER_LOAD)
        self.g = self.lua.globals()

    def start_rebuild(self) -> None:
        self.lua.execute("GQ:RefreshUI(); Frames(3)")
        self.assertTrue(self.lua.eval("GQ._refreshScheduled"), "the rebuild should still be running")

    def assert_spinner_closes(self) -> None:
        self.lua.execute("Frames(60)")
        self.assertFalse(self.lua.eval("GQ._refreshScheduled"), "RefreshUI is still waiting on a dropped callback")
        self.lua.execute("SpecScored(); Frames(60)")
        self.assertFalse(self.g.SPINNER, "the custom spec spinner never closed")

    def test_undisturbed(self) -> None:
        self.start_rebuild()
        self.assert_spinner_closes()

    def test_simulation_cancels_rebuild(self) -> None:
        self.start_rebuild()
        self.lua.execute("PREVIEW = true; GQ.Indicator:ClearUpgradeArrowCache()")
        self.assert_spinner_closes()

    def test_second_rebuild_replaces_first(self) -> None:
        self.start_rebuild()
        self.lua.execute("CALLS = 0; GQ.Indicator:RebuildCacheAsync(function() CALLS = CALLS + 1 end)")
        self.assert_spinner_closes()
        self.assertEqual(self.g.CALLS, 1)

    def test_full_rebuild_replaces_first(self) -> None:
        self.start_rebuild()
        self.lua.execute("GQ.Indicator:RebuildCache()")
        self.assert_spinner_closes()

    def test_failed_slot_still_calls_back(self) -> None:
        self.g.FAIL_SLOT = "Legs"
        self.lua.execute("GQ:RefreshUI(); pcall(Frames, 60)")
        self.assert_spinner_closes()
        self.assertTrue(self.lua.eval("#ERRORS > 0"), "the error must still reach the error handler")


if __name__ == "__main__":
    unittest.main()
