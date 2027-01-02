"""Dungeon & Raid quest and Dungeon & Raid Enjoyer share one instance test.

Data.InstanceQuests.generated.lua was built before the raids opened, so
Quel'Shalla counted as a regular quest. Runs the real tests in Log.lua.
"""
from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

from lupa.lua51 import LuaRuntime

ROOT = Path(__file__).resolve().parents[2]
ADDON = ROOT / "GearQuest"


def read(name: str) -> str:
    return (ADDON / name).read_text(encoding="utf-8-sig").replace("\r\n", "\n")


def function_body(text: str, head: str) -> str:
    start = text.index(head)
    return text[start:text.index("\nend\n", start) + 5]


class InstanceQuests(unittest.TestCase):
    def setUp(self) -> None:
        self.lua = LuaRuntime()
        self.lua.execute("""
GQ = { Log = {}, Data = { questChain = {} } }
function GQ:GetEffectiveFaction() return "Alliance" end
setmetatable(GQ.Log, { __index = function(_, key)
    if key:match("Enabled$") then return function() return false end end
end })
function GQ.Log:DungeonEnjoyerEnabled() return true end
""")
        load = self.lua.eval("function(src) assert(loadstring(src))('GearQuest', GQ) end")
        load(read("_generated/Data.InstanceQuests.generated.lua"))
        chain = next(line for line in read("_generated/Data.HuntFacts.generated.lua").splitlines()
                     if line.startswith("GQ.Data.questChain[276786]"))
        self.lua.execute(chain)
        self.lua.execute(function_body(read("Data.lua"), "function GQ.Data:QuestChainSteps("))
        log = read("Log.lua")
        start = log.index("GQ.Log.DUNGEON_FILTERS = {")
        self.lua.execute(log[start:log.index("\n}\n", start) + 3])
        for name in ("DungeonFilterSet", "BossDungeonKey", "TextNamesInstance", "ChainEntersInstance",
                     "EntryRequiresInstance", "EntryMatchesPlayStyle"):
            self.lua.execute(function_body(log, f"function GQ.Log:{name}("))

    def requires_instance(self, item_id: int, source: str = "quest_reward", zone: str = "") -> bool:
        quest, enjoyer = self.lua.eval("""function(id, source, zone)
            local entry = { itemId = id, sourceType = source, zone = zone,
                questName = "The Darkened Glaive", instructions = "Quest reward." }
            return GQ.Log:EntryRequiresInstance(entry), GQ.Log:EntryMatchesPlayStyle(entry)
        end""")(item_id, source, zone)
        self.assertEqual(quest, enjoyer, "the quest filter and the play style must agree")
        return quest

    def test_darkened_glaive_is_an_instance_quest(self) -> None:
        self.assertTrue(self.requires_instance(276786))
        self.lua.execute("GQ.Data.instanceReward[276786] = nil")
        self.assertTrue(self.requires_instance(276786), "the chain alone must count")

    def test_unlisted_quest_stays_regular(self) -> None:
        self.assertFalse(self.requires_instance(1))
        # Hidden Treasures and Armaments of War are outdoor group quests.
        self.assertFalse(self.requires_instance(15855))
        self.assertFalse(self.requires_instance(20704))

    def test_raid_rewards(self) -> None:
        for item_id in (266152, 266153, 18403, 18399, 21526, 21531):
            self.assertTrue(self.requires_instance(item_id), item_id)
        for zone in ("Onyxia's Lair", "Hyjal Summit", "Barrow Deeps"):
            self.assertTrue(self.requires_instance(1, "boss_drop", zone), zone)
        for quest_id in (7490, 7495, 7509, 93314, 94915, 97267, 98969, 99602):
            self.assertTrue(self.lua.eval(f"GQ.Data.instanceQuest[{quest_id}]"), quest_id)

    def test_chains_with_a_dungeon_step(self) -> None:
        # Seal of Wrynn, Brutal Hauberk, Wolfsbane, Rage of the Storm, Tidebringer's Claw.
        for item_id in (2933, 7133, 267369, 280604, 280605):
            self.assertTrue(self.requires_instance(item_id), item_id)

    def test_locked_revisions_stay_listed(self) -> None:
        rows = json.loads((ROOT / "pipeline/data/hunt_revisions.json").read_text(encoding="utf-8"))["items"]
        quests = self.lua.eval("GQ.Data.instanceQuest")
        rewards = self.lua.eval("GQ.Data.instanceReward")
        for item_id, row in rows.items():
            for rev in [row, *row.get("later", [])]:
                quest_id = (rev.get("lock") or {}).get("instanceQuest")
                if quest_id:
                    self.assertTrue(quests[quest_id], quest_id)
                    self.assertTrue(rewards[int(item_id)], item_id)

    def test_names_keep_the_saved_ids(self) -> None:
        self.assertIn('{ id = "dungeon", label = L["Dungeon & Raid quest"] }', read("Log.lua"))
        self.assertRegex(read("FilterWindow.lua"),
                         re.compile(r'key = "playDungeonEnjoyer".*title = "Dungeon & Raid Enjoyer"'))


if __name__ == "__main__":
    unittest.main()
