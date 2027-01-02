"""Class locks, hunter weapon hands and pairs, and Pawn import, from the real Lua."""
from __future__ import annotations

import re
import unittest
from pathlib import Path

from lupa.lua51 import LuaRuntime

ADDON = Path(__file__).resolve().parents[2] / "GearQuest"

STUBS = r"""
GQ = { Data = {}, Log = {}, Custom = {}, L = setmetatable({}, { __index = function(_, k) return k end }) }
local D = GQ.Data
CLASS, SPEC, LEVEL = "HUNTER", "survival", 34
FACTS, LISTS, ENTRIES, WORN, WORNSCORE, LOCS = {}, {}, {}, {}, {}, {}
function GQ:GetEffectiveClass() return CLASS end
function GQ:GetEffectiveSpec() return SPEC end
function GQ:GetEffectiveLevel() return LEVEL end
function D:RuleSpec() return SPEC end
function D:GetItemFact(id) return FACTS[id] end
function D:GetForeverAudit(id) return self.foreverAudit[id] end
function D:CanDualWield() return CLASS == "HUNTER" or CLASS == "ROGUE" end
function D:EntryIsDamagingWeapon(e) return e.hand ~= nil end
function D:DropsTwoHandWeapon() return false end
function D:DropsNonDagger() return false end
function D:GetCandidatesForSlot(s) return LISTS[s] or {} end
function D:GetActiveBandCacheKey() return CLASS .. SPEC .. LEVEL end
function D:GetEntriesByItemId(id) return ENTRIES[id] end
function D:EntryMatchesPlayerBand(e) return e.listed end
function D:ShownPipelineScore() return nil end
function D:GetInventorySlots(s) return { s == "MainHand" and 16 or 17 } end
function D:EquippedItemId(inv) return WORN[inv] end
function D:WornRollScore(id) return WORNSCORE[id] end
function GetInventoryItemLink(_, inv) return WORN[inv] and ("item:" .. WORN[inv]) end
function GetItemInfoInstant(id) return id, nil, nil, LOCS[id] end
function GQ.Log:GetSlotRankList() return LISTS.all or {} end

function Weapon(id, slot, score, hand, quest)
    FACTS[id] = { sourceType = quest and "quest_reward" or "world_drop", questName = quest }
    local e = { itemId = id, slot = slot, pipelineScore = score, hand = hand, listed = true }
    LISTS[slot] = LISTS[slot] or {}
    table.insert(LISTS[slot], e)
    LISTS.all = LISTS.all or {}
    table.insert(LISTS.all, e)
    ENTRIES[id] = { e }
    return e
end
function Fits(id, class, slot)
    CLASS = class
    return D:EntryMatchesPlayerClass({ itemId = id, slot = slot })
end
"""

DATA_TABLES = ("TIP_CLASS_NAMES", "CLASS_SET_PREFIX", "CLASS_SET_SUFFIX", "SET_NAME_SKIP_SLOTS",
               "SET_NAME_SKIP_TIP_LINES", "QuestGaveAllRewards")
DATA_FUNCTIONS = (
    "NormalizeSlotName", "SetFamilyClass", "EntrySetFamilyClass", "TipRequiredClasses", "EntryMatchesPlayerClass",
    "QuestTitleKey", "ItemCountsAsTwoHand", "DualWieldReady", "WornHandScore", "WornWeaponHands",
    "TwoHandCompetesWithPair", "BestOffHandPartner", "QuestChoiceKey", "CanPairWeapons",
    "BestDualWieldPartnerFor", "HunterDualWieldPairScore", "LoadoutOffHandFor", "WeaponLoadoutPipelineDelta",
    "DisplayedWeaponScore", "GearScoreIndex", "GearScoreEquipKey", "WornListScore", "WornUnlistedWeaponScore",
    "GearScoreContext", "UsesHunterWeaponPairs", "UsesRogueWeaponHands", "UsesTwoHandOnlyWeapons",
    "PairsWeaponWithOffHand", "EntryIsMainHandOnly", "EntryIsEitherHand", "EntryIsOffHandOnly",
    "EntryFitsPaperDollSlot", "EntryIsTwoHand",
)
AUDIT_IDS = (270126, 12059, 287044, 272404, 226907)


def read(name: str) -> str:
    return (ADDON / name).read_text(encoding="utf-8-sig").replace("\r\n", "\n")


def block(text: str, head: str, end: str = "\nend\n") -> str:
    start = text.index(head)
    return text[start:text.index(end, start) + len(end)]


def real_code() -> str:
    data, log, custom = read("Data.lua"), read("Log.lua"), read("CustomSpec.lua")
    audit = read("_generated/Data.ForeverAudit.generated.lua")
    rows = [re.search(rf"^\s*\[{i}\]=\{{.*$", audit, re.M).group(0) for i in AUDIT_IDS]
    parts = ["GQ.Data.foreverAudit = {\n" + "\n".join(rows) + "\n}"]
    parts.append(next(line for line in data.splitlines() if line.startswith("local DUAL_WIELD_READY")))
    parts += [block(data, f"GQ.Data.{name} = {{", "\n}\n") for name in DATA_TABLES]
    parts += [block(data, f"function GQ.Data:{fn}(") for fn in DATA_FUNCTIONS]
    parts.append(block(log, "function GQ.Log:WeaponCompareScore("))
    parts.append("local L, FormatWeight = GQ.L, tostring")
    parts.append(block(custom, "local PAWN_STATS = {", "\n-- A spec name"))
    parts.append(block(custom, "function GQ.Custom:ApplyPawnValues("))
    return "\n".join(parts)


CODE = real_code()


class ClassAndWeaponTests(unittest.TestCase):
    def setUp(self) -> None:
        self.lua = LuaRuntime(unpack_returned_tuples=True)
        self.lua.execute(STUBS)
        self.lua.execute(CODE)
        self.ev = self.lua.eval

    def test_jewelry_and_cloaks_ignore_set_names(self) -> None:
        self.assertTrue(self.ev('Fits(270126, "PRIEST", "Neck")'))
        self.assertTrue(self.ev('Fits(12059, "ROGUE", "Neck")'))
        self.assertTrue(self.ev('Fits(287044, "ROGUE", "Back")'))
        # A row without a slot is read from the tooltip.
        self.lua.execute("GQ.Data._classMatchCache = nil")
        self.assertTrue(self.ev('Fits(270126, "PRIEST")'))

    def test_classes_line_wins_and_set_armor_stays_locked(self) -> None:
        self.assertTrue(self.ev('Fits(272404, "PALADIN", "Waist")'))
        self.assertFalse(self.ev('Fits(272404, "WARRIOR", "Waist")'))
        self.assertFalse(self.ev('Fits(226907, "MAGE", "Wrist")'))
        self.lua.execute("""
            GQ.Data.foreverAudit[1] = { name = "Deathmist Robe", tip = "Item Level 66\\nChest\\nCloth" }
            GQ.Data.foreverAudit[2] = { name = "Sorcerer Robe", tip = "Item Level 40\\nChest\\nCloth" }
            GQ.Data.foreverAudit[3] = { name = "Redemption", tip = "Item Level 60\\nTwo-Hand\\nStaff" }
        """)
        self.assertFalse(self.ev('Fits(1, "MAGE", "Chest")'))
        self.assertTrue(self.ev('Fits(1, "WARLOCK", "Chest")'))
        self.assertTrue(self.ev('Fits(2, "PRIEST", "Chest")'))
        self.assertTrue(self.ev('Fits(3, "DRUID", "MainHand")'))

    def test_hunter_main_hand_accepts_one_handers(self) -> None:
        self.lua.execute("""
            MAIN, ONE = Weapon(1, "MainHand", 50, "main"), Weapon(2, "MainHand", 40, "one")
            TWO, OFF = Weapon(3, "MainHand", 90, "two"), Weapon(4, "SecondaryHand", 30, "off")
            function In(e, slot) return GQ.Data:EntryFitsPaperDollSlot(e, slot) end
        """)
        for weapon in ("MAIN", "ONE", "TWO"):
            self.assertTrue(self.ev(f'In({weapon}, "MainHand")'), weapon)
        self.assertFalse(self.ev('In(OFF, "MainHand")'))
        self.assertTrue(self.ev('In(OFF, "SecondaryHand")'))
        self.assertFalse(self.ev('In(MAIN, "SecondaryHand")'))

    def test_two_rewards_of_one_quest_are_never_a_pair(self) -> None:
        self.lua.execute("""
            A = Weapon(6831, "MainHand", 50, "main", "In the Name of the Light")
            B = Weapon(6829, "SecondaryHand", 45, "one", "In the Name of the Light")
            Weapon(6830, "SecondaryHand", 44, "one", "In the Name of the Light")
            Weapon(7, "SecondaryHand", 20, "one")
            WORN[16], WORNSCORE[8], ENTRIES[8] = 8, 60, { { hand = "two" } }
        """)
        self.assertEqual(self.ev("GQ.Data:BestDualWieldPartnerFor(A).itemId"), 7)
        self.assertEqual(self.ev("GQ.Data:HunterDualWieldPairScore()"), 65)
        self.assertEqual(self.ev("(GQ.Data:WeaponLoadoutPipelineDelta(A))"), 10)

    def test_unlisted_worn_weapons_use_the_paired_scale(self) -> None:
        self.lua.execute("""
            Weapon(1, "MainHand", 60, "main") Weapon(2, "SecondaryHand", 40, "one")
            Weapon(3, "SecondaryHand", 30, "one")
            WORN[16], WORNSCORE[8], LOCS[8] = 8, 50, "INVTYPE_WEAPON"
            WORN[17], WORNSCORE[9], LOCS[9] = 9, 35, "INVTYPE_WEAPON"
            CTX = GQ.Data:GearScoreContext("MainHand", "both")
        """)
        self.assertEqual(self.ev("CTX.baselineScore"), 90)
        self.assertEqual(self.ev("CTX.minScore"), 70)
        self.assertAlmostEqual(self.ev("CTX.handBaseline.SecondaryHand"), 50 / 3, delta=1)
        self.assertIsNone(self.ev('GQ.Data:WornUnlistedWeaponScore(99, "SecondaryHand", 10)'))

    def test_pawn_import_gives_hunters_ranged_hit(self) -> None:
        self.lua.execute("""
            local C = GQ.Custom
            function C:ReadOverrides() return {} end
            function C:RefreshFields() end
            function C:ShowImportMessage() end
            function Import(class, values)
                C._editor = { baseId = "x", classFile = class }
                C:ApplyPawnValues(nil, values)
                return C._editor.overrides.hitRanged
            end
        """)
        self.assertEqual(self.ev('Import("HUNTER", { HitRating = 9 })'), 9)
        self.assertEqual(self.ev('Import("HUNTER", { HitRating = 9, RangedHit = 4 })'), 4)
        self.assertEqual(self.ev('Import("ROGUE", { HitRating = 9 })'), 0)


if __name__ == "__main__":
    unittest.main()
