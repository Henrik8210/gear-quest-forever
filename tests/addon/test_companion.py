"""Hunt Companion behavior: the real Companion.lua over a small made-up catalog.

The dungeon, play style, armor, and dual wield tests come from the real
Log.lua, Data.lua, and Equip.lua.
"""
from __future__ import annotations

import unittest
from pathlib import Path

from lupa.lua51 import LuaRuntime

ADDON = Path(__file__).resolve().parents[2] / "GearQuest"

STUBS = r"""
GQ = { Data = {}, Log = {}, Equip = {}, L = setmetatable({}, { __index = function(_, k) return k end }) }
local D, Log, E = GQ.Data, GQ.Log, GQ.Equip
GearQuestForeverDB = { settings = {}, ui = {} }
GearQuestForeverCharDB = {}

LEVEL, CLASS, SPEC, FACTION, SIM = 30, "WARRIOR", "arms", "Alliance", false
MONEY, HONOR, STAMP, BUILDS = 1000000, 0, 0, 0
ITEMS, FACTS, TIPS, WORN, OWNED, DONE, UNLOADED, BAGS, ERRORS, PROBED = {}, {}, {}, {}, {}, {}, {}, {}, {}, {}
SLOTS = { "Head", "Chest", "Legs", "Feet", "Hands", "Waist", "MainHand", "SecondaryHand", "Ranged" }
INV = { Head = 1, Chest = 5, Waist = 6, Legs = 7, Feet = 8, Hands = 10, MainHand = 16, SecondaryHand = 17, Ranged = 18 }

function GQ:GetEffectiveLevel() return LEVEL end
function GQ:GetEffectiveClass() return CLASS end
function GQ:GetEffectiveSpec() return SPEC end
function GQ:GetEffectiveFaction() return FACTION end
function GQ:IsPreviewEnabled() return SIM end
function GQ:NormalizeSourceType(s) return s end
function GQ:GetSourceLabel(s) return ({ boss_drop = "Boss drop", rare_npc = "Rare", object_drop = "Container" })[s] or s end
function GQ.TX(t) return t end
function GQ.AddTooltipLine(tip, text) tip.lines[#tip.lines + 1] = text end
function GQ:FitButton(btn, min) btn.w = math.max(min, #btn.text * 8 + 40) end
function GQ.RegisterEvent() return true end
function geterrorhandler() return function(err) ERRORS[#ERRORS + 1] = err end end
function GetMoney() return MONEY end
function GetItemCount(id) return BAGS[id] or 0 end
function GetCoinTextureString(c) return c .. "c" end
function GetInventoryItemLink(_, inv) return WORN[inv] and ("item:" .. WORN[inv]) end
C_CurrencyInfo = { GetCurrencyInfo = function(id) if id == 1792 and HONOR then return { quantity = HONOR } end end }

QUEUE = {}
C_Timer = { After = function(_, f) QUEUE[#QUEUE + 1] = f end }
function Step() local f = table.remove(QUEUE, 1) if f then f() end return f ~= nil end
function Pump() local n = 0 while Step() do n = n + 1 assert(n < 5000, "timer loop") end end

local W = {}
W.__index = function(_, k)
    if W[k] then return W[k] end
    if type(k) == "string" and k:match("^%u") then return function() end end
end
function CreateFrame(_, _, parent) return setmetatable({ scripts = {}, shown = true, parent = parent, lines = {} }, W) end
W.CreateFontString, W.CreateTexture, W.CreateMaskTexture = CreateFrame, CreateFrame, CreateFrame
W.CreateAnimationGroup, W.CreateAnimation = CreateFrame, CreateFrame
function W:SetScript(n, f) self.scripts[n] = f end
function W:Show() self.shown = true end
function W:Hide() self.shown = false end
function W:IsShown() return self.shown end
function W:SetText(t) self.text = t end
function W:GetText() return self.text end
function W:SetPoint(p, rel, rp, x, y) self.at = { p = p, rel = rel, rp = rp, x = x, y = y } end
function W:SetVertexColor(r, g, b) self.tint = { r, g, b } end
function W:SetHeight(h) self.h = h end
function W:GetHeight() return self.h or 303 end
function W:SetWidth(w) self.w = w end
function W:GetWidth() return 464 end
function W:SetSize(w, h) self.w, self.h = w, h end
function W:GetFrameLevel() return 1 end
function W:GetParent() return self.parent end
function W:GetStringWidth() return #(self.text or "") * 6 end
function W:GetStringHeight() return 60 end
W.GetUnboundedStringWidth = W.GetStringWidth
function W:SetTextScale(s) self.scale = s end
function W:SetWordWrap(v) self.wrap = v end
function W:SetTextColor(r, g, b) self.color = r .. "," .. g .. "," .. b end
function W:HasFocus() return self.focus or false end
function W:SetFocus() self.focus = true end
function W:ClearFocus() self.focus = false end
function W:SetOwner() self.lines = {} end
GameTooltip, UIParent = CreateFrame(), CreateFrame()

-- An item ranked from `from` through `to`. `over` is the level where six
-- better pieces push it out of the top 5.
function Add(id, slot, score, opts)
    opts = opts or {}
    local item = { itemId = id, slot = slot, score = score, from = opts.from or 1, to = opts.to or 60, opts = opts }
    ITEMS[#ITEMS + 1] = item
    FACTS[id] = { name = opts.name or ("Item " .. id), reqLevel = opts.req, ilvl = opts.ilvl, pvpRank = opts.pvpRank,
        sourceType = opts.src or "world_drop", questName = opts.quest }
    TIPS[id] = { tip = opts.tip or "Binds when picked up" }
    if opts.cost then D.vendorCost[id] = opts.cost end
    return item
end
function PushOut(slot, level, base, opts)
    for i = 1, 5 do
        local o = { from = level, src = "world_drop" }
        for k, v in pairs(opts or {}) do o[k] = v end
        Add(base + i, slot, 1000 + i, o)
    end
end
local function Entries(slot, level)
    local list = {}
    for _, it in ipairs(ITEMS) do
        local o = it.opts
        if it.slot == slot and level >= it.from and level <= it.to and (not o.spec or o.spec == SPEC)
            and (not o.faction or o.faction == FACTION) then
            list[#list + 1] = { id = it.itemId .. ":" .. level, itemId = it.itemId, slot = slot, name = FACTS[it.itemId].name,
                pipelineScore = it.score, minLevel = level, maxLevel = level, sourceType = o.src or "world_drop",
                questName = o.quest, zone = o.zone, suffix = o.suffix, hand = o.hand, kind = o.kind,
                armorSubclass = o.armor, stat = o.stat }
        end
    end
    table.sort(list, function(a, b) return a.pipelineScore > b.pipelineScore end)
    for i, e in ipairs(list) do e.curatedRank = i end
    return list
end

D.vendorCost, D.sealUpgrade, D.QuestGaveAllRewards, D.coordinates = {}, {}, {}, {}
D.instanceReward, D.instanceRewardDungeon, D.instanceQuest = {}, {}, {}
function D:WarmSlotNames() return SLOTS end
function D:NormalizeSlotName(s) return s end
function D:GetCandidateSlotKeys(s) return { s } end
function D:GetClassSlotEntryListAtLevel(s, level) PROBED[level] = true return Entries(s, level) end
function D:ShouldShowEntry() return true end
function D:DeduplicateEntriesByItem(l) return l end
function D:GetItemFact(id) return FACTS[id] end
function D:GetForeverAudit(id) return TIPS[id] end
function D:GetEntryDisplayName(e) return e.name end
function D:EntryListKey(e) return tostring(e.itemId) end
function D:CopyEntry(e) local c = {} for k, v in pairs(e) do c[k] = v end return c end
function D:RewardQuestTitle(e) return e.questName end
function D:QuestRewardClosed(e) return e.questName and DONE[e.questName] or false end
function D:QuestRewardStillOffered() return false end
function D:CanDualWield() return CLASS == "ROGUE" or CLASS == "HUNTER" end
function D:EntryIsDamagingWeapon(e) return e.hand ~= nil end
function D:EntryIsTwoHand(e) return e.hand == "two" end
function D:EntryIsOffHandOnly(e) return e.hand == "off" end
function D:WeaponCanEquipHand(e, hand)
    if not e.hand then return false end
    if hand == "two" then return e.hand == "two" end
    return e.hand == "one" or e.hand == hand
end
function D:GetInventorySlots(s) return { INV[s] } end
function D:EquippedItemId(inv) return WORN[inv] end
function D:GearScoreEquipKey(s) return tostring(WORN[INV[s]]) end
WORNSCORE = {}
function D:WornRollScore(id) if not UNLOADED[id] then return WORNSCORE[id] end end
function D:GearScoreContext(slot, hand)
    local base = WORN[INV[slot]] and self:WornRollScore(WORN[INV[slot]])
    local ctx = { minScore = 0, maxScore = 100, baselineScore = base, baseline = base, empty = not WORN[INV[slot]], equippedIds = {} }
    if hand == "both" then ctx.handBaseline = { MainHand = base } end
    return ctx
end
function D:GearScoreUpgradeDelta(e, slot, hand)
    local ctx = self:GearScoreContext(slot, hand)
    return e.pipelineScore - (ctx.baselineScore or 0)
end
function D:GearScoreArrowDelta(e, ctx)
    local base = ctx.baseline
    if ctx.handBaseline then base = ctx.handBaseline[e.slot] end
    return base and (e.pipelineScore - base) or nil
end
function D:GearScoreDeltaText(n) return "+" .. n end
function D:ShowEntryItemTooltip(tip, owner) tip:SetOwner(owner) end
function E:SlotUsesArmorSubclass(s) return s == "Chest" or s == "Head" end
function E:EntryArmorSubclass(e) return e.armorSubclass end
function E:IsItemDataCached(id) return not UNLOADED[id] end
function E:RequestItemInfo() end

setmetatable(Log, { __index = function(_, key)
    if type(key) == "string" and key:match("Enabled$") then
        return function() return GearQuestForeverDB.ui[key] or false end
    end
end })
function Log:OnlyGuideGearEnabled() return false end
function Log:HideLowerRanksEnabled() return false end
function Log:PlayStyleActive() return self:NoDungeonsEnabled() or self:ManageableQuestsEnabled() end
function Log:GetActiveListCacheContextKey()
    return tostring(self:NoDungeonsEnabled()) .. tostring(self:ManageableQuestsEnabled())
end
HIDDEN, ARMOR, STATS, WEAPONS = {}, {}, {}, { styles = { two = true, main = true, off = true } }
function Log:GetHiddenSources() return HIDDEN end
function Log:EntrySourceAllowed(e) return not HIDDEN[e.sourceType] end
function Log:ArmorTypesOffered() return true end
function Log:ArmorFilterRecord() return ARMOR end
function Log:ArmorPassesFilter(e) return ARMOR[e.armorSubclass] ~= false end
function Log:StatFilterRecord() return STATS end
function Log:StatFilterAnyOff() return next(STATS) ~= nil end
function Log:StatPassesFilter(e) return STATS[e.stat] ~= false end
function Log:CompanionListStamp() return STAMP end
function Log:EntryHiddenFromActiveFast(e) return OWNED[e.itemId] or false end
function Log:GetSlotRankList(slot, hand)
    local list = Entries(slot, LEVEL)
    if hand == "both" then
        for _, e in ipairs(Entries("SecondaryHand", LEVEL)) do if e.hand then list[#list + 1] = e end end
        table.sort(list, function(a, b) return a.pipelineScore > b.pipelineScore end)
    end
    return list
end
function Log:UnfilteredWeaponList() return self:GetSlotRankList("MainHand", "both") end
function Log:WeaponTrueRank(e) for i, w in ipairs(self:UnfilteredWeaponList()) do if w.itemId == e.itemId then return i end end end
function Log:WeaponFilterRecord() return WEAPONS end
function Log:WeaponStylesAvailable() return { "two", "main", "off" } end
function Log:WeaponStyleEnabled(s) return WEAPONS.styles[s] end
function Log:WeaponTypeAllowed(e) return not (WEAPONS.off and WEAPONS.off == e.kind) end
function Log:RangedPassesFilter(e) return not (WEAPONS.ranged and WEAPONS.ranged == e.kind) end
function Log:SourceMarkLabel(e) return e.sourceType end
function Log:PlayerProfessionRanks() return SKILLS or {} end
function Log:ProfessionWearSkill(e)
    local p, n = TIPS[e.itemId].tip:match("Requires (%a+) %((%d+)%)")
    return p, tonumber(n)
end
function Log:EntryBlockedToday(e) return BLOCKED == e.itemId end
function Log:SelectHunt(id) SELECTED = id end

PRICES, ROLLS = {}, {}
GQ.Orders = {
    FullScanTime = function() return 1 end,
    UnitPrice = function(_, id) return PRICES[id] end,
    SuffixPrice = function(_, id, s) return ROLLS[id .. s] end,
    WatchAuctionator = function() WATCHING = true end,
}

function Boot()
    C = GQ.Companion
    F = CreateFrame()
    F.logPage = CreateFrame()
    Log.frame = F
    local build = C.BuildList
    function C:BuildList(...) BUILDS = BUILDS + 1 return build(self, ...) end
end
function Open(mode)
    GearQuestForeverDB.ui.companionMode = mode or "now"
    C:ApplyPage(F, "companion")
    Pump()
    return C._picks
end
function Ids(mode)
    local out = {}
    for _, p in ipairs(Open(mode)) do out[#out + 1] = p.entry.itemId end
    return table.concat(out, ",")
end
function Pick(id, mode)
    for _, p in ipairs(Open(mode)) do if p.entry.itemId == id then return p end end
end
function Row(i) return C.page.rows[i] end
function Spinning() return C._working ~= nil and C._working.shown end
"""

REAL = {
    "Data.lua": ("SelectActiveBand", "DualWieldReady", "GearScoreIndex", "QuestTitleKey",
                 "QuestChoiceKey", "CanPairWeapons"),
    "Equip.lua": ("EntryArmorIsWearable", "ClassCanWearArmorSubclass"),
    "Log.lua": ("ClearWeaponFilterCache", "DungeonFilterSet", "BossDungeonKey", "TextNamesInstance", "ChainEntersInstance",
                "EntryRequiresInstance", "EntryMatchesPlayStyle", "QuestRewardItemLevel",
                "QuestRewardRecommendedLevel", "ItemLevelTooSoon", "QuestRewardTooHard", "DungeonDropTooSoon"),
}


def read(name: str) -> str:
    return (ADDON / name).read_text(encoding="utf-8-sig").replace("\r\n", "\n")


def function_body(text: str, head: str) -> str:
    start = text.index(head)
    return text[start:text.index("\nend\n", start) + 5]


def real_code() -> str:
    parts = []
    for name, functions in REAL.items():
        text = read(name)
        module = name[:-4]
        if name == "Data.lua":
            parts.append(next(line for line in text.splitlines() if line.startswith("local DUAL_WIELD_READY")))
        if name == "Log.lua":
            start = text.index("GQ.Log.DUNGEON_FILTERS = {")
            parts.append(text[start:text.index("\n}\n", start) + 3])
        parts += [function_body(text, f"function GQ.{module}:{fn}(") for fn in functions]
    return "\n".join(parts)


CODE = real_code()
COMPANION = read("Companion.lua")


class CompanionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.lua = LuaRuntime(unpack_returned_tuples=True)
        self.lua.execute(STUBS)
        self.lua.execute(CODE)
        self.lua.eval("function(src) assert(loadstring(src))('GearQuestForever', GQ) end")(COMPANION)
        self.lua.execute("Boot()")

    def run_lua(self, code: str) -> None:
        self.lua.execute(code)

    def ev(self, expr: str):
        return self.lua.eval(expr)

    def tearDown(self) -> None:
        if not getattr(self, "expect_error", False):
            self.assertEqual(self.ev("table.concat(ERRORS, '; ')"), "")

    # Longevity and order

    def test_longest_lasting_first_then_bigger_upgrade(self) -> None:
        self.run_lua("""
            Add(1, "Head", 50) PushOut("Head", 40, 100)
            Add(2, "Chest", 60) PushOut("Chest", 40, 200)
            Add(3, "Legs", 20) PushOut("Legs", 45, 300)
            Add(4, "Feet", 90, { src = "unsourced" })
        """)
        self.assertEqual(self.ev("Ids()"), "3,2,1")
        self.assertEqual(self.ev("Row(1).lasts.text"), "Stays in the top 5 until level 44.")
        self.assertEqual(self.ev("Row(1).upgrade.text"), "+20")

    def test_scan_stops_when_every_candidate_dropped(self) -> None:
        self.run_lua('Add(1, "Head", 50) PushOut("Head", 35, 100) Open()')
        self.assertTrue(self.ev("PROBED[35]"))
        self.assertIsNone(self.ev("PROBED[36]"))

    def test_spec_and_faction_switch_drop_old_answers(self) -> None:
        self.run_lua("""
            Add(1, "Head", 50) PushOut("Head", 35, 100, { spec = "arms" })
            PushOut("Head", 45, 200, { faction = "Horde" })
        """)
        self.assertEqual(self.ev("Pick(1).last"), 34)
        self.run_lua('SPEC = "fury"')
        self.assertEqual(self.ev("Pick(1).last"), 60)
        self.run_lua('FACTION = "Horde"')
        self.assertEqual(self.ev("Pick(1).last"), 44)

    def test_switch_during_a_build_starts_over(self) -> None:
        self.run_lua("""
            Add(1, "Head", 50, { spec = "arms" }) Add(2, "Head", 50, { spec = "fury" })
            C:ApplyPage(F, "companion")
            for i = 1, 5 do Step() end
            SPEC = "fury" Pump()
        """)
        self.assertEqual(self.ev("C._picks[1].entry.itemId"), 2)
        self.assertFalse(self.ev("Spinning()"))

    def test_plate_at_40_counts_from_below_40(self) -> None:
        self.run_lua('LEVEL = 36 Add(1, "Chest", 50, { armor = "Mail" }) PushOut("Chest", 40, 100, { armor = "Plate" })')
        self.assertEqual(self.ev("Pick(1).last"), 39)

    def test_outside_top_5_never_names_a_past_level(self) -> None:
        self.run_lua('PushOut("Head", 1, 100) Add(1, "Head", 50, { src = "quest_reward", quest = "Q" })')
        self.run_lua('Open("quest")')
        self.assertEqual(self.ev("Row(1).lasts.text"), "Not in the top 5 of this slot.")
        self.run_lua('C:RememberMaxLast({ Head = { { last = 29, span = 0 } } })')
        self.assertIsNone(self.ev("C:MaxLast()"))

    def test_target_level_default_and_max(self) -> None:
        self.run_lua('Add(1, "Head", 50) PushOut("Head", 40, 100) Add(2, "Chest", 60) PushOut("Chest", 33, 200)')
        self.assertEqual(self.ev('Ids("until")'), "1")
        self.assertEqual(self.ev("C.page.untilBox.text"), "35")
        self.assertEqual(self.ev("C.page.untilMax.text"), "Max 39")
        self.run_lua('GearQuestForeverCharDB.companionTarget = 20')
        self.assertEqual(self.ev("C:TargetLevel()"), 35)
        self.run_lua('C._maxLast = 32')
        self.assertEqual(self.ev("C:TargetLevel()"), 32)

    def test_simulated_target_level_stays_in_simulation(self) -> None:
        self.run_lua("C:SetTargetLevel(40) SIM = true")
        self.assertEqual(self.ev("C:TargetLevel()"), 35)
        self.run_lua("C:SetTargetLevel(50)")
        self.assertEqual(self.ev("C:TargetLevel()"), 50)
        self.run_lua("SIM = false")
        self.assertEqual(self.ev("C:TargetLevel()"), 40)

    # Quests and dungeons

    def test_finished_quests_and_one_choice_per_quest(self) -> None:
        self.run_lua("""
            Add(1, "Head", 50, { src = "quest_reward", quest = "Done" }) DONE.Done = true
            Add(2, "Chest", 60, { src = "quest_reward", quest = "Choice" })
            Add(3, "Legs", 40, { src = "quest_reward", quest = "Choice" })
            Add(4, "Legs", 30, { src = "quest_reward", quest = "Other" })
        """)
        self.assertEqual(self.ev('Ids("quest")'), "2,4")
        self.run_lua("DONE.Choice = true C:NoteQuestsChanged() Pump()")
        self.assertEqual(self.ev("C._picks[1].entry.itemId"), 4)
        self.run_lua("SIM = true")
        self.assertEqual(self.ev('Ids("quest")'), "2,1,4")

    def test_dungeon_view_covers_quests_rares_and_caches(self) -> None:
        self.run_lua("""
            GQ.Data.instanceReward[1] = true GQ.Data.instanceRewardDungeon[1] = "Gnomeregan"
            Add(1, "Head", 90, { src = "quest_reward", quest = "Rig Wars" })
            Add(2, "Chest", 80, { src = "rare_npc", zone = "Scarlet Monastery" })
            Add(3, "Legs", 70, { src = "object_drop", zone = "Hyjal Summit" })
            Add(4, "Feet", 60, { src = "quest_reward", quest = "Clear Uldaman" })
            Add(5, "Hands", 99, { src = "vendor", zone = "Uldaman" })
            Add(6, "Waist", 99, { src = "rare_npc", zone = "Westfall" })
        """)
        self.assertEqual(self.ev('Ids("dungeon")'), "1,2,3,4")
        extras = [self.ev(f'C:RowExtra(C._picks[{i}], "dungeon")') for i in range(1, 5)]
        self.assertEqual(extras, ["Rig Wars in Gnomeregan", "Rare in Scarlet Monastery",
                                  "Container in Hyjal Summit", "Dungeon & Raid quest: Clear Uldaman"])

    def test_shipped_dungeon_names_are_known(self) -> None:
        self.lua.eval("function(src) assert(loadstring(src))('GearQuestForever', GQ) end")(
            read("_generated/Data.InstanceQuests.generated.lua"))
        known = set(self.ev("GQ.Log:DungeonFilterSet()").keys())
        placed = dict(self.ev("GQ.Data.instanceRewardDungeon").items())
        self.assertGreater(len(placed), 300)
        self.assertEqual(set(placed.values()) - known, set())

    # Filters

    def test_filter_toggle_is_off_by_default_and_applies_log_filters(self) -> None:
        self.run_lua("""
            Add(1, "Head", 90, { src = "boss_drop", zone = "Uldaman" })
            Add(2, "Head", 50, { src = "quest_reward", quest = "Easy", ilvl = 30 })
            Add(3, "Chest", 80, { src = "quest_reward", quest = "Hard", ilvl = 45 })
            Add(4, "Chest", 40, { armor = "Mail" })
            Add(5, "Legs", 70, { src = "vendor" })
            Add(6, "Feet", 60, { stat = "spirit" })
            local ui = GearQuestForeverDB.ui
            ui.NoDungeonsEnabled, ui.ManageableQuestsEnabled = true, true
            HIDDEN.vendor, STATS.spirit, ARMOR.Mail = true, false, false
        """)
        self.assertEqual(self.ev("Ids()"), "1,3,5,6")
        self.assertFalse(self.ev("C.page.filterToggle.on"))
        self.assertEqual(self.ev("C.page.filterToggle.label.text"), "Apply your filters to the companion view")
        self.run_lua("C.page.filterToggle.scripts.OnClick() Pump()")
        self.assertTrue(self.ev("C.page.filterToggle.on"))
        self.assertEqual(self.ev("Ids()"), "2")
        self.assertEqual(self.ev("Row(1).lasts.text"), "In your filtered top 5 through 60.")
        self.run_lua('Open("dungeon")')
        self.assertIn("Your Log filters are applied.", self.ev("C.page.empty.text"))
        self.run_lua("C.page.filterToggle.scripts.OnClick() Pump()")
        self.assertEqual(self.ev("C._picks[1].entry.itemId"), 1)

    def test_filter_switch_sits_above_the_list_and_turns_brown(self) -> None:
        self.run_lua('Add(1, "Head", 50) Open() T = C.page.filterToggle')
        self.assertTrue(self.ev("T.at.rel == C.page.section and T.at.p == 'BOTTOMLEFT' and T.at.rp == 'TOPLEFT'"))
        self.assertTrue(self.ev("C.page.devBanner.at.rel == F and C.page.devBanner.at.rp == 'BOTTOMLEFT'"))
        r, g, b = self.ev("unpack(T.fill.tint)")
        self.assertTrue(r == g == b)
        self.assertEqual(self.ev("T.label.color"), "1,0.82,0")
        left = self.ev("T.knob.at.x")
        self.run_lua("T.scripts.OnEnter(T) T.scripts.OnClick(T) T.scripts.OnLeave(T) Pump()")
        r, g, b = self.ev("unpack(T.fill.tint)")
        self.assertTrue(r > g > b)
        self.assertGreater(self.ev("T.knob.at.x"), left)
        self.assertTrue((ADDON / "Art" / "GQ-Toggle.png").is_file())

    def test_filtered_longevity_reads_each_later_level(self) -> None:
        self.run_lua("""
            Add(1, "Head", 50)
            PushOut("Head", 30, 100, { src = "quest_reward", quest = "Hard", ilvl = 44 })
            GearQuestForeverDB.ui.ManageableQuestsEnabled = true
            GearQuestForeverDB.ui.companionFilters = true
        """)
        # Manageable Quests lets the harder rewards in at 40.
        self.assertEqual(self.ev("Pick(1).last"), 39)

    def test_click_keeps_a_filtered_hunt_open(self) -> None:
        self.run_lua('Add(1, "Head", 50) HIDDEN.world_drop = true Open() Row(1).scripts.OnClick(Row(1))')
        self.assertEqual(self.ev("SELECTED"), "1:30")
        self.assertEqual(self.ev("GQ.Log._keepHiddenSelection"), "1:30")

    # Weapons

    def test_weapons_follow_the_weapon_filter_and_log_rank(self) -> None:
        self.run_lua("""
            CLASS = "HUNTER"
            Add(1, "MainHand", 90, { hand = "one", kind = "sword" })
            Add(2, "MainHand", 80, { hand = "two", kind = "axe" })
            Add(3, "MainHand", 70, { hand = "two", kind = "staff" })
            Add(4, "Ranged", 60, { kind = "bow" }) Add(5, "Ranged", 50, { kind = "gun" })
            WEAPONS.styles = { two = true, main = false, off = false }
            WEAPONS.off, WEAPONS.ranged = "axe", "bow"
        """)
        self.assertEqual(self.ev("Ids()"), "3,5")
        self.assertEqual(self.ev("C._picks[1].rank"), 3)
        self.assertEqual(self.ev("Row(1).rank.text"), "Rank #3 · MainHand")

    def test_dual_wielder_keeps_both_hands(self) -> None:
        self.run_lua("""
            CLASS = "ROGUE"
            Add(1, "MainHand", 90, { hand = "one" }) Add(2, "MainHand", 80, { hand = "one" })
            WORN[17], WORNSCORE[50] = 50, 20
        """)
        self.assertEqual(self.ev("Ids()"), "1,2")
        self.assertEqual(self.ev("C._picks[1].slot"), "MainHand")
        self.assertEqual(self.ev("C._picks[2].slot"), "SecondaryHand")
        self.assertEqual(self.ev("C._picks[2].arrow"), 60)
        self.assertEqual(self.ev("C._picks[2].rank"), 2)

    def test_no_off_hand_before_dual_wield(self) -> None:
        self.run_lua('CLASS, LEVEL = "HUNTER", 15 Add(1, "MainHand", 90, { hand = "one" }) Add(2, "MainHand", 80, { hand = "one" })')
        self.assertEqual(self.ev("Ids()"), "1")

    def test_one_hander_is_compared_to_the_worn_weapon_alone(self) -> None:
        self.run_lua("""
            CLASS = "MAGE"
            Add(1, "MainHand", 60, { hand = "one" }) Add(2, "MainHand", 40, { hand = "one" })
            WORN[16], WORNSCORE[50] = 50, 50
            local plain = GQ.Data.GearScoreContext
            function GQ.Data:GearScoreContext(slot, hand)
                local ctx = plain(self, slot, hand)
                if hand == "both" then ctx.baselineScore = 80 end
                return ctx
            end
        """)
        self.assertEqual(self.ev("Ids()"), "1")
        self.assertEqual(self.ev("C._picks[1].delta"), 10)

    def test_spec_switch_drops_the_cached_weapon_style(self) -> None:
        self.run_lua("""
            SPEC = "protection"
            Add(1, "MainHand", 90, { hand = "one" }) Add(2, "MainHand", 80, { hand = "two" })
            function GQ.Log:WeaponStyleEnabled(style)
                self._weaponStyleNow = self._weaponStyleNow or (SPEC == "arms" and "two" or "main")
                return self._weaponStyleNow == style
            end
        """)
        self.assertEqual(self.ev("Ids()"), "1")
        self.run_lua('SPEC = "arms"')
        self.assertEqual(self.ev("Ids()"), "2")

    def test_feral_two_hander_fills_the_off_hand(self) -> None:
        self.run_lua("""
            CLASS, SPEC = "DRUID", "feral"
            Add(1, "SecondaryHand", 90)
            WORN[16], WORNSCORE[50] = 50, 50
            function GQ.Data:ItemCountsAsTwoHand(id) return id == 50 end
            function GQ.Data:TwoHandCompetesWithPair() return SPEC ~= "feral" end
        """)
        self.assertEqual(self.ev("Ids()"), "")
        self.run_lua('SPEC = "balance"')
        self.assertEqual(self.ev("Ids()"), "1")

    def test_unlisted_worn_off_hand_counts_its_partner(self) -> None:
        self.run_lua("""
            CLASS = "HUNTER"
            Add(1, "SecondaryHand", 90, { hand = "off" })
            WORN[17], WORNSCORE[50] = 50, 30
            function GQ.Data:WornUnlistedWeaponScore(_, _, score) return score + 40 end
        """)
        self.assertEqual(self.ev("Pick(1).arrow"), 20)

    def test_hunter_pair_skips_another_reward_of_the_same_quest(self) -> None:
        self.run_lua("""
            CLASS = "HUNTER"
            Add(1, "MainHand", 50, { hand = "main", src = "quest_reward", quest = "Choice" })
            Add(2, "MainHand", 70, { hand = "two" })
            Add(3, "SecondaryHand", 40, { hand = "off", src = "quest_reward", quest = "Choice" })
            Add(4, "SecondaryHand", 10, { hand = "off" })
            LIST = C:WeaponsAtLevel(30, C:RankContext())
        """)
        self.assertEqual(self.ev("LIST[1].itemId"), 2)
        self.assertEqual(self.ev("LIST[2].itemId"), 1)

    def test_simulator_ignores_worn_gear(self) -> None:
        self.run_lua('Add(1, "Head", 50) Add(2, "Chest", 80) WORN[5], WORNSCORE[50] = 50, 70 SIM = true')
        self.assertEqual(self.ev("Ids()"), "2,1")
        self.assertIsNone(self.ev("C._picks[1].arrow"))
        self.assertEqual(self.ev("Row(1).upgrade.text"), "")

    # Investment

    def test_auction_picks_need_money_and_wear_skill(self) -> None:
        self.run_lua("""
            local boe = "Binds when equipped"
            Add(1, "Head", 90, { tip = boe .. "\\nRequires Engineering (200)" }) PRICES[1] = 100
            Add(2, "Chest", 80, { tip = boe }) PRICES[2] = 5000
            Add(3, "Legs", 70, { tip = boe }) PRICES[3] = 100
            Add(4, "Feet", 60, { tip = boe }) PRICES[4] = 100 BLOCKED = 4
            MONEY = 1000
        """)
        self.assertEqual(self.ev('Ids("invest")'), "3")
        self.assertTrue(self.ev("WATCHING"))
        self.run_lua("PRICES[2] = 500 C:NotePricesChanged() Pump()")
        self.assertEqual(self.ev("C._picks[1].entry.itemId"), 2)
        self.run_lua("SKILLS = { Engineering = 200 } BLOCKED = nil C:NoteObtainabilityChanged() Pump()")
        self.assertEqual(self.ev('Ids("invest")'), "1,2,3,4")

    def test_suffix_price(self) -> None:
        self.run_lua("""
            Add(1, "Head", 90, { tip = "Binds when equipped", suffix = "of the Bear" })
            Add(2, "Chest", 80, { tip = "Binds when equipped", suffix = "of the Bear" })
            PRICES[1], PRICES[2], ROLLS["1of the Bear"] = 100, 100, 900
            Open("invest")
        """)
        self.assertEqual(self.ev("C._picks[1].price"), 900)
        self.assertIn("900c", self.ev("Row(1).meta.text"))
        self.assertIn("Auction House (any roll)", self.ev("Row(2).meta.text"))

    def test_honor_and_token_gear(self) -> None:
        self.run_lua("""
            Add(1, "Head", 90, { src = "vendor", cost = { honor = 500 } })
            Add(2, "Chest", 80, { src = "vendor", cost = { tokens = { { 5, "icon", 20558 } } } })
            Add(3, "Legs", 70, { src = "vendor", cost = { honor = 100 } }) GQ.Data.sealUpgrade[3] = { 77 }
            Add(4, "Feet", 60, { src = "vendor" })
            Add(5, "Hands", 50, { src = "vendor", cost = { copper = 200 } })
        """)
        self.assertEqual(self.ev('Ids("invest")'), "5")
        self.run_lua("HONOR, BAGS[20558] = 1000, 5")
        self.assertEqual(self.ev('Ids("invest")'), "1,2,5")
        self.assertIn("500|TInterface\\PVPFrame\\PVP-Currency-Alliance", self.ev("Row(1).meta.text"))
        self.run_lua("BAGS[77], STAMP = 1, STAMP + 1")
        self.assertEqual(self.ev('Ids("invest")'), "1,2,3,5")
        self.run_lua("C:SetCopperCap(1, 0, 0)")
        self.assertEqual(self.ev('Ids("invest")'), "5")
        self.run_lua("C:SetCopperCap(0, 0, 0) HONOR = nil")
        self.assertEqual(self.ev('Ids("invest")'), "2,5")

    # Building and caching

    def test_preload_only_for_companion_users(self) -> None:
        self.run_lua('Add(1, "Head", 50) F.shown = false C:SchedulePreload() Pump()')
        self.assertEqual(self.ev("BUILDS"), 0)
        self.run_lua("GearQuestForeverCharDB.companionUsed = true C:SchedulePreload() Pump()")
        self.assertEqual(self.ev("BUILDS"), 1)
        self.assertIsNotNone(self.ev('C:CachedPicks("now")'))
        self.assertIsNone(self.ev('C:CachedPicks("quest")'))

    def test_bag_change_rebuilds_quietly_and_only_when_needed(self) -> None:
        self.run_lua('Add(1, "Head", 50) Add(2, "Head", 40) Open() STAMP = 1 C:SchedulePreload() Pump()')
        self.assertEqual(self.ev("BUILDS"), 1)
        self.run_lua("OWNED[1], STAMP = true, 2 C:Refresh()")
        self.assertEqual(self.ev("BUILDS"), 2)
        self.assertFalse(self.ev("Spinning()"))
        self.assertTrue(self.ev("Row(1).shown"))
        self.run_lua("Pump()")
        self.assertEqual(self.ev("Row(1).entry.itemId"), 2)
        self.run_lua("LEVEL = 31 Open()")
        self.assertEqual(self.ev("(function() local n = 0 for _ in pairs(C._pickCache) do n = n + 1 end return n end)()"), 1)

    def test_unloaded_worn_item_is_waited_for(self) -> None:
        self.run_lua('Add(1, "Head", 50) WORN[1], WORNSCORE[9], UNLOADED[9] = 9, 20, true')
        self.run_lua('C:ApplyPage(F, "companion") for i = 1, 6 do Step() end UNLOADED[9] = nil Pump()')
        self.assertEqual(self.ev("C._picks[1].arrow"), 30)

    def test_worn_item_that_never_loads_is_not_an_upgrade(self) -> None:
        self.run_lua('Add(1, "Head", 50) WORN[1], WORNSCORE[9], UNLOADED[9] = 9, 80, true')
        self.assertEqual(self.ev("Ids()"), "")
        self.run_lua("UNLOADED[9], WORNSCORE[9] = nil, 10")
        self.assertEqual(self.ev("Pick(1).arrow"), 40)

    def test_error_releases_the_spinner(self) -> None:
        self.expect_error = True
        self.run_lua('Add(1, "Head", 50) local real = C.CollectSlot C.CollectSlot = function() error("boom") end Open() C.CollectSlot = real')
        self.assertFalse(self.ev("Spinning()"))
        self.assertIn("boom", self.ev("ERRORS[1]"))
        self.assertIn("could not be built", self.ev("C.page.empty.text"))
        self.run_lua('C:SetMode("now") Pump()')
        self.assertEqual(self.ev("C._picks[1].entry.itemId"), 1)

    def test_waits_for_a_custom_spec(self) -> None:
        self.run_lua("""
            SPEC = "custom1"
            GQ.Custom = { _built = {} }
            function GQ.Custom:Get(_, id) return id == "custom1" and {} or nil end
            function GQ.Custom:EnsureBuilt(_, id) self._job = { specId = id } end
            function GQ.Custom:NoteListPainted() if not self._job then RELEASED = true end end
            C:ApplyPage(F, "companion")
            for i = 1, 10 do Step() end
        """)
        self.assertTrue(self.ev("Spinning()"))
        self.assertIsNone(self.ev('C:CachedPicks("now")'))
        self.run_lua('Add(1, "Head", 50) GQ.Custom._job = nil GQ.Custom._built.custom1 = true GQ.Data._indexGeneration = 2 Pump()')
        self.assertEqual(self.ev("C._picks[1].entry.itemId"), 1)
        self.assertTrue(self.ev("RELEASED"))
        self.assertFalse(self.ev("Spinning()"))

    # Intro

    def reload(self) -> None:
        self.run_lua("GQ.Companion = nil GearQuestForeverCharDB = {}")
        self.lua.eval("function(src) assert(loadstring(src))('GearQuestForever', GQ) end")(COMPANION)
        self.run_lua("Boot()")

    def test_intro_shows_once_per_account(self) -> None:
        self.run_lua("C:OnLogShown(F) C:OnLogHidden() Pump()")
        self.assertIsNone(self.ev("GearQuestForeverDB.ui.companionIntroSeen"))
        self.run_lua("C:OnLogShown(F) Pump() C:OnLogShown(F) Pump()")
        self.assertTrue(self.ev("C._introTip.shown"))
        self.assertTrue(self.ev("GearQuestForeverDB.ui.companionIntroSeen"))
        self.run_lua("C:OnLogHidden() C:OnLogShown(F) Pump()")
        self.assertFalse(self.ev("C._introTip.shown"))
        self.reload()
        self.run_lua("C:OnLogShown(F) Pump()")
        self.assertIsNone(self.ev("C._introTip"))

    def test_intro_waits_for_the_tutorial_and_closes_on_the_page(self) -> None:
        self.run_lua("GQ.PortraitGuide = { bubble = CreateFrame() } C:OnLogShown(F) for i = 1, 5 do Step() end")
        self.assertIsNone(self.ev("C._introTip"))
        self.run_lua("GQ.PortraitGuide.bubble:Hide() Pump()")
        self.assertTrue(self.ev("C._introTip.shown"))
        self.run_lua("Open()")
        self.assertFalse(self.ev("C._introTip.shown"))

    # Inputs and layout

    def test_tab_and_escape(self) -> None:
        self.run_lua('C:SetCopperCap(2, 0, 0) Open("invest") P = C.page P.goldBox:SetFocus()')
        self.run_lua('P.goldBox.text = "9" P.goldBox.scripts.OnTextChanged(P.goldBox, true) P.goldBox:ClearFocus()')
        self.run_lua("P.goldBox.scripts.OnTabPressed(P.goldBox) C:Refresh()")
        self.assertTrue(self.ev("P.silverBox.focus"))
        self.assertEqual(self.ev("P.goldBox.text"), "9")
        self.run_lua("P.silverBox.scripts.OnTabPressed(P.silverBox) P.copperBox.scripts.OnTabPressed(P.copperBox)")
        self.assertTrue(self.ev("P.goldBox.focus"))
        self.run_lua("P.goldBox.scripts.OnEscapePressed(P.goldBox)")
        self.assertEqual(self.ev("P.goldBox.text"), "2")
        self.assertFalse(self.ev("P.goldBox.focus"))
        self.assertEqual(self.ev("P.applyBtn.w"), 80)

    def test_rows_stay_on_single_lines_inside_the_panel(self) -> None:
        self.run_lua('Add(1, "Head", 50, { name = string.rep("N", 120), src = "quest_reward", quest = string.rep("Q", 120) }) Open("quest")')
        self.assertFalse(self.ev("Row(1).name.wrap"))
        self.assertLessEqual(self.ev("Row(1).h * 5 + 16"), 303)
        self.assertLessEqual(self.ev("Row(1).meta.w"), 464)
        self.run_lua("Row(1).scripts.OnEnter(Row(1))")
        self.assertIn("Q" * 120, self.ev("GameTooltip.lines[1]"))


if __name__ == "__main__":
    unittest.main()
