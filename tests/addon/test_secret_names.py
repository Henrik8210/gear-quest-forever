"""A secret unit name must never be used as a player's name.

The client can mark unit names, GUIDs, and factions as secret, and comparing
one from addon code throws. GQ.PublicText returns nil for a secret, but
`GQ.PublicText(value) or value` handed the secret back.

Plain Lua cannot make a comparison throw, so these tests check that a secret
never gets through: not as a whisper target, and not as a faction.
"""
from __future__ import annotations

import re
import unittest
from pathlib import Path

from lupa.lua51 import LuaRuntime

ADDON = Path(__file__).resolve().parents[2] / "GearQuest"

STUBS = """
SECRET = "<secret>"
function issecretvalue(value) return value == SECRET end
function canaccessvalue(value) return value ~= SECRET end
GQ = { L = setmetatable({}, { __index = function(_, k) return k end }) }
Enum = { TooltipDataType = { Unit = 2 } }
TooltipDataProcessor = { AddTooltipPostCall = function(_, fn) HOVER = fn end }
function CreateFrame()
    return { RegisterEvent = function() end, SetScript = function() end }
end
WHISPERS = {}
C_ChatInfo = { SendAddonMessage = function(_, _, _, name) WHISPERS[#WHISPERS + 1] = name end }
GUID = "Player-1-0000000A"
NAME = "Bob Smith"
function UnitGUID() return GUID end
function UnitTokenFromGUID() return "party1" end
function GetUnitName(unit) return unit == "player" and "Me Self" or NAME end
function UnitName(unit) return GetUnitName(unit) end
function GetPlayerInfoByGUID() return nil, nil, nil, nil, nil, NAME end
function UnitFactionGroup() return FACTION end
"""


def lua_function(file: str, header: str) -> str:
    code = (ADDON / file).read_text(encoding="utf-8-sig")
    found = re.search(r"^" + re.escape(header) + r"\n.*?^end\n", code, re.MULTILINE | re.DOTALL)
    assert found, f"{header} not found in {file}"
    return found.group(0)


class SecretNames(unittest.TestCase):
    def setUp(self) -> None:
        self.lua = LuaRuntime(unpack_returned_tuples=True)
        self.lua.execute(STUBS)
        self.load = self.lua.eval(
            "function(code, name) local f, e = loadstring(code, name); assert(f, e); return f('GearQuestForever', GQ) end"
        )
        self.load("local _, GQ = ...\n" + lua_function("Core.lua", "function GQ.PublicText(value)"), "@Core.lua")
        self.load((ADDON / "PlayerScore.lua").read_text(encoding="utf-8-sig"), "@PlayerScore.lua")
        self.lua.execute("GQ.PlayerScore:Init()")

    def whispers(self) -> list[str]:
        return list(self.lua.globals().WHISPERS.values())

    def test_public_name_is_asked(self) -> None:
        self.lua.execute("HOVER({}, { guid = GUID })")
        self.assertEqual(self.whispers(), ["Bob Smith"])

    def test_secret_name_is_skipped(self) -> None:
        self.lua.execute("NAME = SECRET; HOVER({}, { guid = GUID })")
        self.assertEqual(self.whispers(), [])

    def test_plain_name_drops_secrets_and_failed_calls(self) -> None:
        plain = self.load(
            "local _, GQ = ...\n"
            + lua_function("PlayerScore.lua", "local function PlainName(value)")
            + "return PlainName",
            "@PlayerScore.lua",
        )
        self.assertIsNone(plain("<secret>"))
        self.assertIsNone(plain(False))
        self.assertEqual(plain("Bob Smith"), "Bob Smith")

    def test_secret_guid_and_data_are_skipped(self) -> None:
        self.lua.execute("HOVER({}, { guid = SECRET }); HOVER({}, SECRET)")
        self.assertEqual(self.whispers(), [])

    def test_secret_faction_is_unknown(self) -> None:
        faction = self.load(
            "local _, GQ = ...\n"
            + lua_function("MobDrop.lua", "local function UnitNpcFactionCode(token)")
            + "return UnitNpcFactionCode",
            "@MobDrop.lua",
        )
        for value, code in (("Alliance", 1), ("Horde", 2), ("Neutral", 0), ("<secret>", None)):
            self.lua.globals().FACTION = value
            self.assertEqual(faction("target"), code, value)


if __name__ == "__main__":
    unittest.main()
