"""Show on map turns into Remove from map, which clears the pin and the guide."""
from __future__ import annotations

import unittest
from pathlib import Path

from lupa.lua51 import LuaRuntime

ADDON = Path(__file__).resolve().parents[2] / "GearQuest"

STUBS = r"""
GQ = { Data = {}, Log = {}, L = setmetatable({}, { __index = function(_, k) return k end }) }
GearQuest = GQ
function GQ.TN(_, text) return text end
function GQ:Chat() end
function GQ:CollectGarbageSoon() end
function GQ:SetLocaleFont() end
GearQuestForeverDB = { settings = {} }
GearQuestForeverCharDB = GearQuestForeverCharDB or {}

local W = {}
W.__index = function(t, k)
    if W[k] then return W[k] end
    if type(k) == "string" and k:match("^%u") then return function() end end
end
function W:SetScript(n, f) self.scripts[n] = f end
function W:Show() self.shown = true end
function W:Hide() self.shown = false end
function W:IsShown() return self.shown end
function W:SetText(t) self.text = t end
function W:GetText() return self.text end
function W:SetWidth(w) self.w = w end
function W:GetWidth() return self.w or 0 end
function W:SetEnabled(e) self.enabled = e end
function W:GetFont() return "font", 12 end
function W:GetFontString() return self end
function W:GetStringWidth() return #(self.text or "") * (CHAR or 7) end
function W:SetTextScale(s) self.scale = s end
function W:GetOwner() return self.owner end
function W:SetOwner(o) self.owner = o end
function CreateFrame() return setmetatable({ scripts = {}, shown = true }, W) end
W.CreateFontString = CreateFrame
W.CreateTexture = CreateFrame
GameTooltip, GameFontNormal, UIParent = CreateFrame(), CreateFrame(), CreateFrame()
GameTooltip.shown = false

WAY = WAY or nil
C_Map = {
    OpenWorldMap = function() end,
    CanSetUserWaypointOnMap = function() return true end,
    SetUserWaypoint = function(p) WAY = p end,
    GetUserWaypoint = function() return WAY end,
    ClearUserWaypoint = function() WAY = nil end,
}
UiMapPoint = { CreateFromCoordinates = function(m, x, y) return { uiMapID = m, position = { x = x, y = y } } end }

E = {
    a = { id = "gen:shaman:1422:Hands:1:elemental:Horde", itemId = 1422 },
    a2 = { id = "gen:shaman:1422:Hands:5:elemental:Horde", itemId = 1422 },
    b = { id = "gen:shaman:7:Chest:1:elemental:Horde", itemId = 7 },
}
function GQ.Data:GetEntryById(id) for _, e in pairs(E) do if e.id == id then return e end end end
GQ.Data.coordinates = {}
function GQ.Data:KnownMapId() return 1412 end
function GQ.Data:NearestCoordinateSpot(item) return { map = "Mulgore", x = item == 7 and 50 or 31.2, y = 41 } end

PAGE = "log"
function GQ.Log:GetPageTab() return PAGE end
F = { detailBg = CreateFrame(), trackBtn = CreateFrame(), mapBtn = CreateFrame(), removeBtn = CreateFrame() }
F.detailBg.w = 366
F.trackBtn.w, F.trackBtn.text = 106, "Track"
F.mapBtn.w, F.mapBtn.text, F.mapBtn.hasSpot = 120, "Show on map", true
F.removeBtn.w, F.removeBtn.text = 89, "Remove"
GQ.Log.frame = F
GQ.Log.selectedEntry = E.a
function Click() F.mapBtn.scripts.OnClick() end
"""


def read(name: str) -> str:
    return (ADDON / name).read_text(encoding="utf-8-sig").replace("\r\n", "\n")


def cut(text: str, start: str, end: str) -> str:
    a = text.index(start)
    return text[a:text.index(end, a)]


def boot(lua: LuaRuntime) -> None:
    lua.execute(STUBS)
    for name in ("Map.lua", "Guide.lua"):
        lua.execute("return function(...)\n" + read(name) + "\nend")("GearQuestForever", lua.globals().GQ)
    log = read("Log.lua")
    code = cut(log, "function GQ.Log:MapButtonEntry()", "function GQ.Log:UpdateFooterButtons()")
    click = cut(log, '    if frame.mapBtn then\n        frame.mapBtn:SetScript("OnClick"', "    frame.exitBtn:SetScript")
    lua.execute("local GQ = GQ\nlocal L = GQ.L\nlocal RIGHT_COLUMN_WIDTH = 366\nlocal frame = F\n" + code + click)
    lua.execute("GQ.Guide:Init(); GQ.Log:UpdateMapButton()")


class MapToggleTests(unittest.TestCase):
    def setUp(self) -> None:
        self.lua = LuaRuntime(unpack_returned_tuples=True)
        boot(self.lua)

    def run_lua(self, code):
        self.lua.execute(code)

    def label(self):
        return self.lua.eval("F.mapBtn.text")

    def assert_on(self):
        self.assertEqual(self.label(), "Remove from map")
        self.assertTrue(self.lua.eval("GQ.Guide.frame.shown"))
        self.assertIsNotNone(self.lua.eval("WAY"))

    def assert_off(self):
        self.assertEqual(self.label(), "Show on map")
        self.assertFalse(self.lua.eval("GQ.Guide.frame.shown"))
        self.assertIsNone(self.lua.eval("GQ.Guide:GuidedId()"))
        self.assertIsNone(self.lua.eval("WAY"))

    def test_toggle(self):
        self.assert_off()
        self.run_lua("Click()")
        self.assert_on()
        self.run_lua("Click()")
        self.assert_off()
        self.assertEqual(self.lua.eval("F.mapBtn.w"), 120)

    def test_other_hunt_and_same_item(self):
        self.run_lua("Click(); GQ.Log.selectedEntry = E.b; GQ.Log:UpdateMapButton()")
        self.assertEqual(self.label(), "Show on map")
        self.run_lua("PAGE = 'lookup'; GQ.Log.lookupEntry = E.a2; GQ.Log:UpdateMapButton()")
        self.assert_on()
        self.run_lua("Click()")
        self.assert_off()

    def test_closing_the_arrow_resets_the_button(self):
        self.run_lua("Click(); GQ.Guide:Dismiss()")
        self.assert_off()

    def test_after_reload(self):
        self.run_lua("Click()")
        boot(self.lua)
        self.assert_on()
        self.run_lua("Click()")
        self.assert_off()

    def test_hidden_arrow_still_removes_the_pin(self):
        self.run_lua("GearQuestForeverDB.settings.hideGuideArrow = true; Click()")
        self.assertEqual(self.label(), "Remove from map")
        self.assertIsNotNone(self.lua.eval("WAY"))
        self.run_lua("Click()")
        self.assert_off()

    def test_players_own_pin_stays(self):
        self.run_lua("Click(); WAY = UiMapPoint.CreateFromCoordinates(1412, 0.9, 0.9); Click()")
        self.assertEqual(self.label(), "Show on map")
        self.assertEqual(self.lua.eval("WAY.position.x"), 0.9)

    def test_tomtom(self):
        self.run_lua("""
            TT = {}
            TomTom = { waypoints = { [1412] = TT } }
            function TomTom:AddWaypoint(m, x, y, o) local u = { m, x, y, title = o.title }; TT[#TT + 1] = u; return u end
            function TomTom:RemoveWaypoint(u) for k, v in pairs(TT) do if v == u then TT[k] = nil end end end
            Click()
        """)
        self.assertEqual(self.lua.eval("#TT"), 1)
        self.run_lua("GQ.Map:Toggle(E.b)")
        self.assertEqual(self.lua.eval("#TT"), 1)
        self.run_lua("GQ.Guide._tomTomPin = nil; GQ.Map:Toggle(E.b)")  # after /reload
        self.assertEqual(self.lua.eval("#TT"), 0)
        self.assert_off()

    def test_row_fits_the_parchment(self):
        for char in (6, 7, 8, 9, 10):
            self.run_lua(f"CHAR = {char}; Click()")
            used = self.lua.eval("F.trackBtn.w + F.mapBtn.w + F.removeBtn.w + 24")
            self.assertLessEqual(used, 366, char)
            self.run_lua("Click()")
            self.assertEqual(self.lua.eval("F.trackBtn.w"), 106)
            self.assertEqual(self.lua.eval("F.mapBtn.scale or 1"), 1)


if __name__ == "__main__":
    unittest.main()
