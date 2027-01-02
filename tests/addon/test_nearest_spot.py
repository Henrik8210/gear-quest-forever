"""The nearest hunt pin, on the real client map bounds and the real pins.

Worn Leather Gloves stores Elwynn Forest first. From v0.4.2 through v1.6.1
`local wx, wy = ok and WorldXY(world) or nil` dropped wy, so no distance
across zones was measured and a character in Thunder Bluff got Elwynn.
"""
from __future__ import annotations

import json
import math
import re
import unittest
from pathlib import Path

from lupa.lua51 import LuaRuntime

ROOT = Path(__file__).resolve().parents[2]
ADDON = ROOT / "GearQuest"
GLOVES = 1422

STUBS = r"""
GQ = { Data = {}, Log = {}, Guide = {}, L = setmetatable({}, { __index = function(_, k) return k end }) }
function GQ.TN(_, text) return text end
FACTION = "Horde"
function GQ:GetEffectiveFaction() return FACTION end
function UnitFactionGroup() return FACTION end
function GQ.Data:PinIgnoresFactionZone() return true end
function GQ.Data:SpotVisible(spot, faction) return not spot.faction or spot.faction == faction end
GearQuestForeverCharDB = {}
NOW = 100
function GetTime() return NOW end
function CreateVector2D(x, y)
    local v = { x = x or 0, y = y or 0 }
    function v:GetXY() return self.x, self.y end
    function v:SetXY(nx, ny) self.x, self.y = nx, ny end
    return v
end

P = {}
function Stand(mapId, x, y, zone)
    P = { map = mapId, x = x and x / 100, y = y and y / 100, zone = zone or "", inst = 1, kind = "none" }
    NOW = NOW + 1
end
function Enter(id, name, kind, mapId, x, y)
    P = { inst = id, instName = name, kind = kind or "party", zone = name, map = mapId,
          x = x and x / 100, y = y and y / 100 }
    NOW = NOW + 1
end
function IsInInstance() return P.kind ~= "none", P.kind end
function GetInstanceInfo() return P.instName or "Kalimdor", P.kind, 1, "", 5, 0, false, P.inst end
function GetRealZoneText() return P.zone end
function UnitPosition()
    if P.unit then return P.unit[1], P.unit[2], 0, P.unit[3] end
end

C_Map = {}
function C_Map.GetBestMapForUnit() return P.map end
function C_Map.GetPlayerMapPosition(mapId)
    if mapId == P.map and P.x then return CreateVector2D(P.x, P.y) end
    if P.also and P.also[1] == mapId then return CreateVector2D(P.also[2] / 100, P.also[3] / 100) end
end
-- In the client every city hangs straight off its continent.
function C_Map.GetMapInfo(mapId)
    local box = GQ.Data.mapBounds[mapId]
    if not box then return { parentMapID = 0, mapType = 1 } end
    if box[7] == "continent" or box[1] > 1 then return { parentMapID = 947, mapType = box[7] == "continent" and 2 or 3 } end
    return { parentMapID = box[1] == 1 and 1414 or 1415, mapType = 3 }
end
LIVE = true
function C_Map.GetWorldPosFromMapPos(mapId, v)
    if not LIVE then return nil end
    if ODD and ODD[mapId] then return ODD[mapId], CreateVector2D(-9000 - v.y * 500, 500 - v.x * 500) end
    local b = GQ.Data.mapBounds[mapId] or (EXTRA and EXTRA[mapId])
    if not b then return nil end
    return b[1], CreateVector2D(b[2] + (b[4] - b[2]) * v.y, b[3] + (b[5] - b[3]) * v.x)
end
"""


def read(name: str) -> str:
    return (ADDON / name).read_text(encoding="utf-8-sig")


def cut(text: str, start: str, end: str) -> str:
    a = text.index(start)
    return text[a:text.index(end, a)]


def load_runtime(live: bool = True) -> LuaRuntime:
    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.execute(STUBS)
    lua.globals().LIVE = live
    for name in ("Data.Coordinates", "Data.MapBounds"):
        lua.execute("return function(...)\n" + read(f"_generated/{name}.generated.lua") + "\nend")("GQ", lua.globals().GQ)
    code = cut(read("Data.lua"), "function GQ.Data:VisibleCoordinateSpots", "-- The checks below read only the entry")
    docks = cut(read("Guide.lua"), "local CROSSINGS = {", "local function DockLabel")
    lua.execute("local GQ = GQ\nlocal L = GQ.L\n" + docks + code)
    lua.execute("""
        function Spots(id)
            local out = {}
            for i, s in ipairs(GQ.Data:SortedCoordinateSpots(id) or {}) do
                out[i] = s.map .. "|" .. s.x .. "|" .. s.y
            end
            return table.concat(out, ";")
        end
    """)
    return lua


class NearestSpotTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.lua = load_runtime()
        cls.bounds = {}
        for map_id, b in cls.lua.globals().GQ.Data.mapBounds.items():
            cls.bounds[b[6]] = (map_id, b[1], b[2], b[3], b[4], b[5])

    def setUp(self) -> None:
        self.lua.execute("FACTION = 'Horde'; GQ.Data._nearestChoice = nil; GQ.Data._lastPlace = nil; GearQuestForeverCharDB = {}")

    def spots(self, item=GLOVES, lua=None):
        text = (lua or self.lua).globals().Spots(item)
        return [(m, float(x), float(y)) for m, x, y in (s.split("|") for s in text.split(";"))]

    def world(self, zone, x, y):
        _, c, n, w, s, e = self.bounds[zone]
        return c, n + (s - n) * y / 100, w + (e - w) * x / 100

    def stand(self, zone, x=50, y=50, lua=None):
        (lua or self.lua).globals().Stand(self.bounds[zone][0], x, y, zone)

    def assert_sorted(self, zone, x, y, spots):
        c, n, w = self.world(zone, x, y)
        last, left = -1.0, False
        for spot in spots:
            sc, sn, sw = self.world(*spot)
            if sc != c:
                left = True
                continue
            self.assertFalse(left, f"{spot} after another continent")
            d = math.hypot(sn - n, sw - w)
            self.assertGreaterEqual(d + 1, last, spot)
            last = d

    def test_thunder_bluff_offers_mulgore(self):
        self.stand("Thunder Bluff", 45, 50)
        spots = self.spots()
        self.assertEqual([s[0] for s in spots[:3]], ["Mulgore", "Mulgore", "The Barrens"])  # nearer than south Mulgore
        self.assertEqual(spots[0], ("Mulgore", 31.2, 41.0))
        self.assertEqual(len(spots), 34)
        self.assert_sorted("Thunder Bluff", 45, 50, spots)
        line = self.lua.eval(f"(GQ.Data:CoordinateLine({GLOVES}))")
        self.assertIn("Mulgore 31.2, 41.0", line)

    def test_every_city(self):
        for city, zone in (("Thunder Bluff", "Mulgore"), ("Orgrimmar", "Durotar"), ("Undercity", "Tirisfal Glades"),
                           ("Stormwind City", "Elwynn Forest"), ("Ironforge", "Dun Morogh"), ("Darnassus", "Teldrassil")):
            self.lua.execute("GQ.Data._nearestChoice = nil")
            self.stand(city)
            spots = self.spots()
            self.assertEqual(spots[0][0], zone, city)
            self.assert_sorted(city, 50, 50, spots)

    def test_zone_with_no_camp_of_its_own(self):
        self.stand("Stonetalon Mountains", 75, 90)
        spots = self.spots()
        self.assertIn(spots[0][0], ("Mulgore", "The Barrens"))
        self.assert_sorted("Stonetalon Mountains", 75, 90, spots)

    def test_without_the_client_conversion(self):
        lua = load_runtime(live=False)
        self.stand("Thunder Bluff", lua=lua)
        self.assertEqual(self.spots(lua=lua)[0][0], "Mulgore")

    def test_wrong_client_continent_is_ignored(self):
        lua = load_runtime()
        lua.execute("ODD = { [1456] = 0 }")
        self.stand("Thunder Bluff", lua=lua)
        self.assertEqual(self.spots(lua=lua)[0][0], "Mulgore")

    def test_cave_reporting_the_continent(self):
        _, n, w = self.world("Thunder Bluff", 50, 50)
        _, _, cn, cw, cs, ce = self.bounds["Kalimdor"]
        x, y = (w - cw) / (ce - cw) * 100, (n - cn) / (cs - cn) * 100
        self.lua.globals().Stand(1414, x, y, "Mulgore")
        self.assertEqual(self.spots()[0][0], "Mulgore")
        self.lua.execute(f"Stand(947, 20, 50, 'Mulgore'); P.also = {{1414, {x}, {y}}}")
        self.assertEqual(self.spots()[0][0], "Mulgore")

    def test_no_map_position(self):
        c, n, w = self.world("Thunder Bluff", 50, 50)
        self.lua.execute(f"Stand(nil, nil, nil, ''); P.unit = {{{n}, {w}, {c}}}")
        self.assertEqual(self.spots()[0][0], "Mulgore")
        self.lua.execute("Stand(nil, nil, nil, '')")  # remembers the last place
        self.assertEqual(self.spots()[0][0], "Mulgore")
        self.lua.execute("GQ.Data._lastPlace = nil; GearQuestForeverCharDB = {}; Stand(nil, nil, nil, 'Thunder Bluff')")
        self.assertEqual(self.spots()[0][0], "Mulgore")

    def test_map_added_by_a_later_patch(self):
        lua = load_runtime()
        lua.execute("EXTRA = { [4000] = GQ.Data.mapBounds[1456] }")
        lua.globals().Stand(4000, 50, 50, "New Cave")
        self.assertEqual(self.spots(lua=lua)[0][0], "Mulgore")

    def test_dungeons_and_raids_use_the_entrance(self):
        cases = ((43, "Wailing Caverns", "party", "The Barrens"), (389, "Ragefire Chasm", "party", "Orgrimmar"),
                 (34, "Stormwind Stockade", "party", "Stormwind City"), (2998, "Excavation Site: Wetlands", "party", "Wetlands"),
                 (3065, "The Hall of Thanes", "party", "Ironforge"), (3001, "The Shaper's Terrace", "party", "Un'Goro Crater"),
                 (3052, "The Barrow Deeps", "raid", "Mount Hyjal"), (2981, "Hyjal Summit", "raid", "Mount Hyjal"),
                 (249, "Onyxias Hort", "raid", "Dustwallow Marsh"))
        for inst, name, kind, zone in cases:
            self.lua.execute("GQ.Data._nearestChoice = nil")
            self.lua.globals().Enter(inst, name, kind)
            here = self.lua.eval("GQ.Data:PlayerWorld()")
            self.assertTrue(here["entrance"], name)
            self.assertEqual(here["mapId"], self.bounds[zone][0], name)
            self.assert_sorted(zone, here["x"], here["y"], self.spots())

    def test_every_instance_id_has_a_place(self):
        for inst in list(self.lua.globals().GQ.Data.instanceEntrances.keys()):
            self.lua.globals().Enter(inst, "?")
            self.assertTrue(self.lua.eval("GQ.Data:PlayerWorld().entrance"), inst)

    def test_door_walked_through(self):
        self.stand("Winterspring", 50, 47)
        self.lua.execute("GQ.Data:PlayerWorld()")
        self.lua.globals().Enter(3052, "The Barrow Deeps", "raid")
        self.assertEqual(self.lua.eval("GQ.Data:PlayerWorld().mapId"), 1452)

    def test_unknown_instance_and_tram_keep_the_last_place(self):
        self.stand("Thunder Bluff")
        self.lua.execute("GQ.Data:PlayerWorld(); GQ.Data._lastPlace = nil")  # survives /reload
        self.lua.globals().Enter(9999, "Somewhere New")
        self.assertEqual(self.spots()[0][0], "Mulgore")
        self.lua.execute("Stand(nil, nil, nil, 'Deeprun Tram'); P.inst = 369")
        self.assertEqual(self.spots()[0][0], "Mulgore")

    def test_battleground(self):
        self.lua.execute("""GQ.Data.coordinates[1] = { spots = {
            { map = 'Durotar', x = 50, y = 50 }, { map = 'Hillsbrad Foothills', x = 50, y = 20 },
            { map = 'Alterac Valley', x = 49, y = 82 } } }""")
        self.lua.globals().Enter(30, "Alterac Valley", "pvp", 1459, 50, 80)
        self.assertEqual([s[0] for s in self.spots(1)], ["Alterac Valley", "Hillsbrad Foothills", "Durotar"])

    def test_other_continent_follows_the_docks(self):
        self.lua.execute("""GQ.Data.coordinates[1] = { spots = {
            { map = 'Blasted Lands', x = 50, y = 50 }, { map = 'Tirisfal Glades', x = 61, y = 60 } } }""")
        self.stand("Orgrimmar")
        self.assertEqual(self.spots(1)[0][0], "Tirisfal Glades")  # zeppelin
        self.stand("Zephras Isle")
        self.assertEqual(self.spots()[0][0], "Zephras Isle")
        self.assertEqual(self.spots()[3][0], "Mulgore")  # Horde zeppelin to Mulgore

    def test_same_zone_and_hold(self):
        self.stand("Mulgore", 47, 71)
        self.assertEqual(self.spots()[0], ("Mulgore", 47.4, 71.2))
        self.lua.execute("""GQ.Data.coordinates[1] = { spots = {
            { map = 'Mulgore', x = 40, y = 50 }, { map = 'Mulgore', x = 50, y = 50 } } }""")
        self.stand("Mulgore", 44, 50)
        self.assertEqual(self.spots(1)[0][1], 40)
        self.stand("Mulgore", 45.05, 50)
        self.assertEqual(self.spots(1)[0][1], 40)
        self.stand("Mulgore", 47, 50)
        self.assertEqual(self.spots(1)[0][1], 50)

    def test_tooltip_sorts_on_hover(self):
        self.lua.execute("""
            LINES = {}
            GameTooltip = setmetatable({}, { __index = function() return function() end end })
            function GQ.AddTooltipLine(_, text) LINES[#LINES + 1] = text end
        """)
        code = cut(read("Log.lua"), "function GQ.Log:ShowCoordinateTooltip", "function GQ.Log:WrapCoordLines")
        self.lua.execute("local GQ = GQ\nlocal L = GQ.L\n" + code)
        self.lua.execute("GQ.Log:ShowCoordinateTooltip(nil)")
        self.stand("Stormwind City")
        self.lua.execute(f"B = {{ itemId = {GLOVES}, spots = GQ.Data:SortedCoordinateSpots({GLOVES}) }}")
        self.stand("Thunder Bluff")
        self.lua.execute("GQ.Log:ShowCoordinateTooltip(B)")
        lines = list(self.lua.globals().LINES.values())
        self.assertTrue(lines[0].startswith("Mulgore"))
        self.assertEqual(lines[-1], "And 24 more.")

    def test_every_stored_pin_can_be_measured(self):
        missing = self.lua.eval("""(function()
            local out, seen = {}, {}
            for _, row in pairs(GQ.Data.coordinates) do
                for _, s in ipairs(row.spots or {}) do
                    if not seen[s.map] and not (s.x == 0 and s.y == 0) and not GQ.Data:SpotWorld(s) then
                        seen[s.map] = true; out[#out + 1] = s.map
                    end
                end
            end
            return table.concat(out, ", ")
        end)()""")
        self.assertEqual(missing, "")

    def test_entrances_match_the_source(self):
        doors = json.loads((ROOT / "pipeline/data/dungeon_entrances.json").read_text(encoding="utf-8"))["entrances"]
        shipped = self.lua.globals().GQ.Data.dungeonEntrances
        for name, spots in doors.items():
            got = [(s["map"], s["x"], s["y"]) for s in shipped[name].values()] if shipped[name] else []
            self.assertEqual(got, [(s["map"], s["x"], s["y"]) for s in spots], f"{name}: run emit_map_bounds.py")
        self.assertTrue(re.search(r"_generated/Data\.MapBounds\.generated\.lua", read("GearQuestForever.toc")))


if __name__ == "__main__":
    unittest.main()
