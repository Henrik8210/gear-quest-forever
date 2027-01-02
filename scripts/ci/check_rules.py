#!/usr/bin/env python3
"""Addon code keeps the rules in .cursor/rules/forever-scoring.mdc.

Comments are stripped before matching, so a comment that explains a rule does
not trip it.

- No full garbage collection. GQ:CollectGarbageSoon steps the cycle.
- The world map: no AddDataProvider, no write to WorldMapFrame.pinPools, no
  WorldMapFrame OnShow hook, no SetIgnoreParentScale(true), no replacement of
  a WaypointLocationPinMixin method. Those taint the gamepad and the map.
- The gamepad: no SetUIFocusState and no FrameControlsManager method call.
  Reading FrameControlsManager.currentFrame is fine.
- Log.lua's main chunk is close to Lua 5.1's 200-local limit. It may not gain
  a file-scope local; put new state on GQ.Log instead.
- v1.3.8 idle memory. Only Guide Gear's upgrade cache, the unfiltered weapon
  pool, and the play-style reclaim stay wired. A mismatched cache key rebuilt
  the hunt list about once a second, and each toggle left another copy.

Usage: python scripts/ci/check_rules.py
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
ADDON = REPO / "GearQuest"
LOG_FILE_LOCALS = 189

BANNED = [
    (r"collectgarbage\s*\(\s*\)|collectgarbage\s*\(\s*[\"']collect[\"']|collectgarbage\s*[\"']collect[\"']",
     "full garbage collection; use GQ:CollectGarbageSoon"),
    (r"\bAddDataProvider\s*\(", "WorldMapFrame data provider taints the map"),
    (r"pinPools\s*(\[[^\]]*\]\s*)?=(?!=)", "writing WorldMapFrame.pinPools taints the map"),
    (r"WaypointLocationPinMixin\s*\.\s*\w+\s*=",
     "replacing a waypoint pin method taints AcquirePin and SetPassThroughButtons"),
    (r"WorldMapFrame\s*:\s*HookScript\s*\(\s*[\"']OnShow", "hooking WorldMapFrame OnShow taints the map"),
    (r"hooksecurefunc\s*\(\s*WorldMapFrame\s*,\s*[\"']OnShow", "hooking WorldMapFrame OnShow taints the map"),
    (r"SetIgnoreParentScale\s*\(\s*true", "ignoring the canvas scale makes map pins gigantic"),
    (r"\bSetUIFocusState\s*\(", "SetUIFocusState changes the gamepad binding stack"),
    (r"FrameControlsManager\s*:\s*\w+\s*\(|FrameControlsManager\s*\.\s*\w+\s*\(",
     "FrameControlsManager methods change the gamepad binding stack; read currentFrame only"),
    (r"GQ\.Log\.GQ\.Log\.",
     "double GQ.Log prefix; define as GQ.Log.Something only"),
    # `local x, y = ok and WorldXY(v) or nil` drops y. Cross-zone distances
    # were never measured from v0.4.2 through v1.6.1.
    (r"local\s+\w+\s*,\s*\w+\s*=\s*[\w.]+\s+and\s+[\w.:]*(?:XY|Pos|Position)\w*\(",
     "`a and f() or nil` keeps only the first return value"),
]

BLOCK_COMMENT = re.compile(r"--\[(=*)\[.*?\]\1\]", re.S)
LINE_COMMENT = re.compile(r"--[^\n]*")


def strip_comments(text: str) -> str:
    text = BLOCK_COMMENT.sub(lambda m: "\n" * m.group(0).count("\n"), text)
    return LINE_COMMENT.sub("", text)


def file_scope_locals(text: str) -> int:
    count = 0
    for line in strip_comments(text).splitlines():
        if re.match(r"^local\s+function\s+\w+", line):
            count += 1
            continue
        match = re.match(r"^local\s+([\w\s,]+?)\s*(=|$)", line)
        if match:
            count += len([n for n in match.group(1).split(",") if n.strip()])
    return count


def function_body(text: str, signature: str) -> str:
    start = text.find(signature)
    if start < 0:
        return ""
    rest = text[start + len(signature):]
    match = re.search(r"\n(?:local )?function ", rest)
    return rest[: match.start()] if match else rest


# v1.3.8. Only Guide Gear looked up slot:3 while it stored slot:3:guide, so the
# warm never finished and rebuilt the hunt list about once a second. A play
# style that only hides rows must reuse the weapon pool, and turning one off
# has to step the collector. Closing the guide arrow still does the same.
MEMORY_WIRING = [
    ("GearQuest/Data.lua", "function GQ.Data:InvalidateQueryCache()", "_warmUnfinished = nil"),
    ("GearQuest/Data.lua", "function GQ.Data:InvalidateSpecCache()", "_warmUnfinished = nil"),
    ("GearQuest/Data.lua", "function GQ.Data:BuildTopUpgradesForSlot(", "self:TopUpgradeCacheKey("),
    ("GearQuest/Data.lua", "function GQ.Data:IsQueryCacheWarm()", "self:TopUpgradeCacheKey("),
    ("GearQuest/Data.lua", "function GQ.Data:TopUpgradeCacheKey(", '":guide"'),
    ("GearQuest/Log.lua", "function GQ.Log:CheckAutoCompletion(", "_warmUnfinished"),
    ("GearQuest/Log.lua", "function GQ.Log:GetRankCacheKey()", "OnlyGuideGearEnabled"),
    ("GearQuest/Log.lua", "function GQ.Log:SetPlayStyleFlag(", "CollectGarbageSoon"),
    ("GearQuest/Log.lua", "function GQ.Log:SetOnlyGuideGear(", "_weaponPool = nil"),
    ("GearQuest/Log.lua", "function GQ.Log:SetFocusZone(", "CollectGarbageSoon"),
    ("GearQuest/Log.lua", "function GQ.Log:BuildCollectWeaponPool()", "GetRankCacheKey"),
    ("GearQuest/Log.lua", "function GQ.Log:UnfilteredWeaponList()", "GetRankCacheKey"),
    ("GearQuest/Log.lua", "function GQ.Log:HeldOffHandEntries()", "GetRankCacheKey"),
    ("GearQuest/Log.lua", "function GQ.Log:CasterBisOffHand()", "GetRankCacheKey"),
    ("GearQuest/Core.lua", "function GQ:CollectGarbageSoon()", "_gcTicker:Cancel"),
    ("GearQuest/Guide.lua", "local function HideGuide(", "CollectGarbageSoon"),
]

# v1.5.0. Each of these was a reported bug.
# - A custom spec is its base spec for weapon styles and the shield list. A
#   custom spec built on Shockadin started with Two-hand unchecked.
# - The score line already names the selected spec's rank, so the spec list
#   under it does not repeat that spec.
# - The 14 MB item-stats addon loads only when a Stats box is off.
# - The live tooltip score prices a stat from weights.json, the sheet. The
#   older per-class table kept Protection hit at 2.5 after the sheet said 25.
# - A quest turn-in spreads the reward arrows over frames. It froze rogues.
# - An alt does not take another character's obtained list.
# - The Shift hint stays off a unit already known to have nothing to show.
# - Boss drop and trash flyouts head the rows Dungeons and Raids.
RELEASE_WIRING = [
    ("GearQuest/Data.lua", "function GQ.Data:UsesBothWeaponStyles()", "self:RuleSpec()"),
    ("GearQuest/Data.lua", "function GQ.Data:UsesBothWeaponStyles()", 'spec == "survival"'),
    ("GearQuest/TooltipsPanel.lua", "function GQ.Log:RefreshTooltipsPanelPreview(", "if paint then"),
    ("GearQuest/Data.lua", "function GQ.Data:UsesTwoHandOnlyWeapons()", "self:RuleSpec()"),
    ("GearQuest/Data.lua", "function GQ.Data:OffHandShowsShieldOrHeld()", "self:RuleSpec()"),
    ("GearQuest/Data.lua", "function GQ.Data:DefaultWeaponStyle()", "self:RuleSpec()"),
    ("GearQuest/Data.lua", "function GQ.Data:CanDualWield()", "self:RuleSpec()"),
    ("GearQuest/Data.lua", "function GQ.Data:AppendGearScoreLine(", "gqSpecRankItem"),
    ("GearQuest/Data.lua", "function GQ.Data:AppendOtherSpecRanks(", "gqSpecRankItem"),
    ("GearQuest/Log.lua", "function GQ.Log:StatsOnList(", "StatFilterAnyOff"),
    ("GearQuest/Log.lua", "function GQ.Log:StatPassesFilter(", "StatFilterAnyOff"),
    ("GearQuest/Log.lua", "function GQ.Log:StatFilterNarrowed(", "StatFilterAnyOff"),
    ("GearQuest/Compare.lua", "function GQ.Compare:GetStatWeight(", "ScoringClassTable"),
    ("GearQuest/Core.lua", "function GQ:ScoringClassTable(", "GQ.ScoringWeights60"),
    ("pipeline/scripts/score.py", "def spec_row(", "W60 if level >= 60 else W"),
    # An accepted sheet row is the whole effect score.
    ("pipeline/scripts/score.py", "def run(", "effect_points("),
    ("pipeline/scripts/score.py", "def effect_points(", "sheet_effect_points("),
    ("GearQuest/CustomSpec.lua", "local function ProcPoints(", "GQ.EffectScores"),
    ("GearQuest/Compare.lua", "function GQ.Compare:GetStatWeight(", "CustomSpecWeights"),
    ("GearQuest/Compare.lua", "local function GetArmorClassMultiplier(", "GQ.Custom:Get"),
    ("GearQuest/Indicator.lua", "function GQ.Indicator:Init(", "RefreshAllSpread"),
    ("GearQuest/Log.lua", "local function CharProgress(", "claimChecked"),
    ("GearQuest/Log.lua", "local function CharProgress(", "sharedObtainCleared"),
    ("GearQuest/MobDrop.lua", "function GQ.Data:AddUnitGearHint(", "HintKnownEmpty"),
    ("GearQuest/MobDrop.lua", "function GQ.Data:AddUnitGearLines(", "HintKnownEmpty"),
    ("GearQuest/Log.lua", "function GQ.Log:PopulateDungeonBranch(", "PlaceFlyoutHeadings"),
    ("GearQuest/Log.lua", "function GQ.Log:PopulateTrashBranch(", "PlaceFlyoutHeadings"),
    # v1.5.1. A custom spec is named with its own name on the score line and
    # the spec rank line, and its live tooltip score uses its own weights
    # (the Compare.lua rows above). A seal upgrade is priced at the seal and
    # names the blue piece it upgrades as the required item.
    ("GearQuest/Data.lua", "function GQ.Data:GearScoreTooltipLine(", "GetSpecLabel"),
    ("GearQuest/Log.lua", "function GQ.Log:CurrentSpecRankLine(", "GetSpecLabel"),
    ("GearQuest/Log.lua", "function GQ.Log:LayoutDetailRank(", "LayoutDetailScore"),
    ("GearQuest/Log.lua", "function GQ.Log:LayoutDetailScore(", "Score: %s"),
    ("GearQuest/Data.lua", "function GQ.Data:VendorCostLine(", "Seal costs "),
    ("GearQuest/Log.lua", "function GQ.Log:BuildDetailLines(", "sealUpgrade"),
    ("GearQuest/Log.lua", "function GQ.Log:BuildDetailLines(", "RequiredItemHaveLine"),
    ("GearQuest/Log.lua", "function GQ.Log:BuildDetailLines(", "craftedTwin"),
    # Tooltip rank is this level's rank list. An item with no rank here names
    # the other level only, and the score is this level's link score.
    ("GearQuest/Data.lua", "function GQ.Data:EntryForItemLink(", "RankListEntryForLink"),
    ("GearQuest/Log.lua", "function GQ.Log:RankListEntryForLink(", "GetSlotRankList"),
    ("GearQuest/Data.lua", "function GQ.Data:OffLevelRankPhrase(", "Last ranked at level %d"),
    ("GearQuest/Data.lua", "function GQ.Data:GearScoreTooltipLine(", "CurrentLevelLinkScore"),
    ("GearQuest/Data.lua", "function GQ.Data:EquippedPipelineScore(", "ShownPipelineScore"),
    # A Lookup row is the item's best rank in any spec or band. The score line
    # prints this spec's row at this level, so Lookup and the item hook agree.
    ("GearQuest/Data.lua", "function GQ.Data:GearScoreTooltipLine(", "ScoreLineEntry"),
    ("GearQuest/Data.lua", "function GQ.Data:ScoreLineEntry(", "GetSlotRankList"),
    # Rank #N is this level's rank list. A Lookup row from another band still
    # finds that list by item and roll, and another roll on the list is named.
    ("GearQuest/Log.lua", "function GQ.Log:VisibleSlotRank(", "row.suffix or \"\""),
    ("GearQuest/Log.lua", "function GQ.Log:RankListRoll(", "GetSlotRankList"),
    ("GearQuest/Log.lua", "function GQ.Log:LookupDetailEntry(", "EntryMatchesPlayerBand"),
    ("GearQuest/Log.lua", "function GQ.Log:CurrentSpecRankLine(", "RankListRoll"),
    ("GearQuest/Data.lua", "function GQ.Data:GearScoreTooltipLine(", "RankListRoll"),
    # The nearest camp is measured in world yards. Inside a dungeon that is
    # the entrance, found by instance id. The (i) list is sorted on hover.
    ("GearQuest/Data.lua", "function GQ.Data:PlayerWorld(", "InstanceEntrance"),
    ("GearQuest/Data.lua", "function GQ.Data:InstanceEntrance(", "instanceEntrances"),
    ("GearQuest/Data.lua", "local function MapBox(", "mapBounds"),
    ("GearQuest/Data.lua", "function GQ.Data:SortedCoordinateSpots(", "self:SpotDistance("),
    ("GearQuest/Log.lua", "function GQ.Log:ShowCoordinateTooltip(", "SortedCoordinateSpots"),
    ("GearQuest/GearQuestForever.toc", "## Interface", "Data.MapBounds.generated.lua"),
    # A name with " of " is a random roll only when that item has a ranked
    # suffix. Rune of the Guard Captain is a plain item, and formatting its
    # missing suffix threw, then left GameTooltip.gqScoreBusy set so later
    # bag hovers skipped the GearQuest lines until /reload.
    ("GearQuest/Log.lua", "function GQ.Log:LayoutSideTabs(", "tabCompanion"),
    ("GearQuest/Log.lua", "local function SideTabRailHeight()", "SIDE_TAB_HEIGHT * 6"),
    ("GearQuest/Companion.lua", "function Companion:Top5KeysAtLevel(", "TOP5"),
    ("GearQuest/Companion.lua", "function Companion:FinishPicks(", "row.span"),
    ("GearQuest/Companion.lua", "function Companion:FinishPicks(", "UpgradeSize"),
    ("GearQuest/Companion.lua", "function Companion:FinishPicks(", "row.quest"),
    ("GearQuest/Companion.lua", "function Companion:Top5KeysAtLevel(", "RankContext"),
    ("GearQuest/Companion.lua", "function Companion:BuildList(", "pcall(work)"),
    ("GearQuest/Companion.lua", "function Companion:BuildList(", "CustomSpecPending"),
    ("GearQuest/Companion.lua", "function Companion:SchedulePreload(", "companionUsed"),
    ("GearQuest/Companion.lua", "function Companion:EnsureFilterToggle(", "Apply your filters to the companion view"),
    ("GearQuest/Companion.lua", "function Companion:SlotPoolAtLevel(", "EntryArmorIsWearable(entry, slotName, level)"),
    ("GearQuest/Companion.lua", "function Companion:PassesFilters(", "EntryMatchesPlayStyle(entry, level)"),
    ("GearQuest/Companion.lua", "function Companion:OpenHunt(", "_keepHiddenSelection"),
    ("GearQuest/Log.lua", "function GQ.Log:NoteObtainabilityChanged(", "Companion:NoteObtainabilityChanged"),
    ("GearQuest/Orders.lua", "function Orders:WatchAuctionator(", "Companion:NotePricesChanged"),
    ("GearQuest/Data.lua", "function GQ.Data:NoteCompletedQuestChange(", "Companion:NoteQuestsChanged"),
    ("GearQuest/Companion.lua", "function Companion:CollectSlot(", "WeaponTrueRank"),
    ("GearQuest/Companion.lua", "function Companion:CollectSlot(", "IsUnsourced"),
    ("GearQuest/Companion.lua", "function Companion:PassesMode(", "IsUnsourced"),
    ("GearQuest/Companion.lua", "function Companion:LayoutRows(", "GetHeight"),
    ("GearQuest/Companion.lua", "function Companion:Refresh(", "frame:IsShown()"),
    ("GearQuest/Companion.lua", "function Companion:BuildList(", "phase = \"ready\""),
    ("GearQuest/Companion.lua", "function Companion:BuildList(", "FRAME_MS"),
    ("GearQuest/Companion.lua", "function Companion:Preload(", "BuildList"),
    ("GearQuest/Companion.lua", "function Companion:SchedulePreload(", "Preload"),
    ("GearQuest/Core.lua", "function GQ:PLAYER_LOGIN(", "Companion:SchedulePreload"),
    ("GearQuest/Core.lua", "function GQ:RefreshUI(", "Companion:SchedulePreload"),
    ("GearQuest/Companion.lua", "function Companion:SlotPoolAtLevel(", "GetClassSlotEntryListAtLevel"),
    ("GearQuest/Companion.lua", "function Companion:SlotPoolAtLevel(", "IsUnsourced"),
    ("GearQuest/Companion.lua", "function Companion:Refresh(", "LayoutRows"),
    ("GearQuest/Companion.lua", "function Companion:Refresh(", "CachedPicks"),
    ("GearQuest/Companion.lua", "function Companion:BuildList(", "_buildingKey = nil"),
    ("GearQuest/Companion.lua", "function Companion:ChangeStamp(", "CompanionListStamp"),
    ("GearQuest/Log.lua", "function GQ.Log:CompanionListStamp(", "_companionListStamp"),
    ("GearQuest/Companion.lua", "function Companion:PaintUntilMax(", "Max %d"),
    ("GearQuest/Companion.lua", "function Companion:RememberMaxLast(", "rows[i].last"),
    ("GearQuest/Companion.lua", "function Companion:PaintModes(", "PaintUntilMax"),
    ("GearQuest/Companion.lua", "function Companion:Top5KeysAtLevel(", "SlotPoolAtLevel"),
    ("GearQuest/Companion.lua", "function Companion:OnLogShown(", "INTRO_DELAY"),
    ("GearQuest/Companion.lua", "function Companion:MarkIntroSeen(", "companionIntroSeen"),
    ("GearQuest/Companion.lua", "row:SetScript(\"OnEnter\"", "ShowEntryItemTooltip"),
    ("GearQuest/Companion.lua", "function Companion:PlaceIntro(", "LEFT\", tab, \"RIGHT"),
    ("GearQuest/Companion.lua", "function Companion:EnsureIntro(", "Introducing GearQuest Companion"),
    ("GearQuest/Companion.lua", "function Companion:EnsureIntro(", "GQ-GuideTail.png"),
    ("GearQuest/Companion.lua", "function Companion:Ensure(", "page.section"),
    ("GearQuest/Log.lua", "function GQ.Log:RepositionSpecButton(", "companionPage.section"),
    ("GearQuest/Log.lua", "function GQ.Log:EnsureSpecPicker(", "local parent = frame"),
    ("GearQuest/Companion.lua", "function Companion:SizeIntro(", "GetStringHeight"),
    ("GearQuest/Catalog.lua", "function Data:GetClassSlotEntryList(", "atLevel"),
    ("GearQuest/Log.lua", "function GQ.Log:Show(", "Companion:OnLogShown"),
    ("GearQuest/Log.lua", "function GQ.Log:Hide(", "Companion:OnLogHidden"),
    ("GearQuest/Log.lua", "function GQ.Log:LayoutSideTabs(", "Companion:OnLogHidden"),
    ("GearQuest/Companion.lua", "function Companion:PlaceIntro(", "frame:IsShown()"),
    ("GearQuest/Companion.lua", "function Companion:PaintRows(", "GearQuest score: %d"),
    ("GearQuest/Companion.lua", "function Companion:PaintRows(", "GearScoreDeltaText"),
    ("GearQuest/Companion.lua", "function Companion:CollectSlot(", "GearScoreArrowDelta"),
    ("GearQuest/Companion.lua", "function Companion:InvestOffer(", "VendorBuyableNow"),
    ("GearQuest/Companion.lua", "function Companion:EnsureWorking(", "Looking for hunts that last."),
    ("GearQuest/Companion.lua", "function Companion:RowExtra(", "RewardQuestTitle"),
    ("GearQuest/Data.lua", "function GQ.Data:GearScoreTooltipLine(", "type(rankText) ~= \"string\""),
    ("GearQuest/Data.lua", "function GQ.Data:LinkHasRandomRoll(", "GetEntriesByItemId"),
    ("GearQuest/Data.lua", "function GQ.Data:GearScoreTooltipLine(", "listed.suffix and listed.suffix"),
    ("GearQuest/Data.lua", "function GQ.Data:AddGearScoreToItemTooltip(", "PaintItemScoreTooltip"),
    ("GearQuest/Data.lua", "function GQ.Data:HookItemScoreTooltips(", "gqScoreBusy"),
    ("GearQuest/Data.lua", "function GQ.Data:HookOneShoppingTip(", "gqScoreBusy"),
    ("GearQuest/Log.lua", "function GQ.Log:CurrentSpecRankLine(", "Not ranked for %s."),
    ("GearQuest/Log.lua", "function GQ.Log:OtherSpecRankLines(", "Not ranked for %s."),
    # Forever tooltips can hand over only the item id. Scoring that bare
    # id drops a random roll, and a rank list built before the class
    # catalog opened stays empty until the band changes.
    ("GearQuest/Data.lua", "function GQ.Data:AddGearScoreToItemTooltip(", "ScoreTooltipLink"),
    ("GearQuest/Data.lua", "function GQ.Data:AddGearScoreToItemTooltip(", "EnsureClassLoaded"),
    ("GearQuest/Data.lua", "function GQ.Data:ScoreTooltipLink(", "OwnedLinkForItem"),
    ("GearQuest/Log.lua", "function GQ.Log:HuntDisplayRank(", "VisibleSlotRank"),
    # A bag roll the hunt does not rank is scored from the link. The hunt
    # row's jackpot score on that tooltip made both pieces look like upgrades.
    ("GearQuest/Data.lua", "function GQ.Data:GearScoreTooltipLine(", "LinkRollMatchesEntry"),
    ("GearQuest/Data.lua", "function GQ.Data:GearScoreTooltipLine(", "not rollMatches"),
    ("GearQuest/PlayerScore.lua", "local function PlainName(", "or nil"),
    # Deliana and Mokvar sell tier 0.5 again, and a reward that does not bind on
    # pickup can be bought from a player, so a completed quest does not close it.
    ("GearQuest/Log.lua", "function GQ.Log:QuestRewardMissed(", "QuestRewardStillOffered"),
    ("GearQuest/Data.lua", "function GQ.Data:QuestRewardStillOffered(", "RebuyVendors"),
    # The player hover asks with the character name from the GUID. The tooltip
    # line includes the rank or the title, and that whisper prints a missing
    # player line in chat.
    ("GearQuest/PlayerScore.lua", "local function NameFromGuid(", "GetPlayerInfoByGUID"),
    ("GearQuest/PlayerScore.lua", "local function FullNameFromUnit(", "GetUnitName"),
    ("GearQuest/PlayerScore.lua", "local function MissingPlayerName(", "ERR_CHAT_PLAYER_NOT_FOUND_S"),
    ("GearQuest/PlayerScore.lua", "function PS:Init(", "HideMissingPlayer"),
    # Hunt and Lookup rows keep the hover wash from the hover flag. IsMouseOver
    # misses some rows inside the scroll, so the tooltip opened with no highlight.
    # The cursor rectangle is what lights the row the mouse is actually over.
    ("GearQuest/Log.lua", "local function UpdateListRowHighlight(row)", "gqRowHover"),
    ("GearQuest/Log.lua", "function GQ.Log:PaintLookupRows()", "gqRowHover"),
    ("GearQuest/Log.lua", "function GQ.Log:ListRowUnderMouse(", "GamepadPointerFrame"),
    ("GearQuest/Log.lua", "function GQ.Log:CursorOverListRow(", "GetCursorPosition"),
    ("GearQuest/Log.lua", "function GQ.Log:RefreshListRowHovers()", "CursorOverListRow"),
    # The hunt list number is the unfiltered rank list. A stored curatedRank
    # from another band disagrees with that list and with the score.
    ("GearQuest/Log.lua", "function GQ.Log:HuntListRank(", "GetSlotRankList"),
    ("GearQuest/Log.lua", "function GQ.Log:HuntListRank(", "HuntDisplayRank"),
    ("GearQuest/Log.lua", "function GQ.Log:HuntDisplayRank(", "VisibleSlotRank"),
    # Opening a collapsed reputation header fires UPDATE_FACTION. That event
    # must not read standings again, or selecting a reputation hunt overflows
    # the client stack.
    ("GearQuest/Log.lua", "function GQ.Log:PlayerFactionStandings()", "_readingFactionStandings"),
    ("GearQuest/Log.lua", "function GQ.Log:PlayerFactionStandings()", "ArmFactionPanelEcho"),
    ("GearQuest/Log.lua", "function GQ.Log:NoteObtainabilityChanged()", "FactionPanelBusy"),
    ("GearQuest/Log.lua", "function GQ.Log:FactionPanelBusy()", "_factionEcho"),
]

# A function that still reads a stale rank prints a number the unfiltered
# list does not have.
FORBIDDEN_WIRING = [
    # The effect is added after the armor-type share, once, and never as stats.
    ("GearQuest/Compare.lua", "function GQ.Compare:ScoreItemLinkStats(", "statScore + EffectScore("),
    ("GearQuest/Compare.lua", "function GQ.Compare:ScoreItemStats(", "statScore + EffectScore("),
    ("pipeline/scripts/score.py", "def run(", "PROCS.value("),
    ("GearQuest/Log.lua", "function GQ.Log:HuntListRank(", "curatedRank"),
    # Hide unit gear tips is the target preview. The item preview still
    # paints the score and the other-spec ranks when those boxes are on.
    ("GearQuest/TooltipsPanel.lua", "function GQ.Log:RefreshTooltipsPanelPreview(",
     "paint and not settings.hideUnitGearTips"),
]

# GearQuestForever_ItemStats is 14 MB. These are the only places that load it.
ITEM_STATS_CALLERS = {
    "GearQuest/Log.lua": {"function GQ.Log:StatsOnList("},
    "GearQuest/CustomSpec.lua": {"function GQ.Custom:"},
}


def check_item_stats_callers() -> int:
    failures = 0
    for path in sorted(ADDON.rglob("*.lua")):
        if "_generated" in path.parts:
            continue
        rel = path.relative_to(REPO).as_posix()
        code = strip_comments(path.read_text(encoding="utf-8-sig"))
        for match in re.finditer(r"EnsureItemStats\s*\(", code):
            before = code[: match.start()]
            if re.search(r"function\s+GQ\.Data:\s*$", before):
                continue
            starts = list(re.finditer(r"(?m)^(?:local )?function [^\n]*", before))
            owner = starts[-1].group(0) if starts else ""
            allowed = ITEM_STATS_CALLERS.get(rel, set())
            if not any(owner.startswith(sig) for sig in allowed):
                line = code.count("\n", 0, match.start()) + 1
                print(f"FAIL {rel}:{line}: {owner or 'file scope'} loads the 14 MB item-stats addon; "
                      "only the Stats filter with a box off and the custom spec rescore may")
                failures += 1
    return failures


def check_memory_wiring() -> int:
    failures = 0
    loaded: dict[str, str] = {}
    for rel, signature, needle in MEMORY_WIRING + RELEASE_WIRING:
        if rel not in loaded:
            loaded[rel] = (REPO / rel).read_text(encoding="utf-8-sig")
        body = function_body(loaded[rel], signature)
        if not body:
            print(f"FAIL {rel}: missing {signature}")
            failures += 1
        elif needle not in body:
            print(f"FAIL {rel}: {signature} no longer contains {needle}")
            failures += 1
    for rel, signature, needle in FORBIDDEN_WIRING:
        if rel not in loaded:
            loaded[rel] = (REPO / rel).read_text(encoding="utf-8-sig")
        body = function_body(loaded[rel], signature)
        if not body:
            print(f"FAIL {rel}: missing {signature}")
            failures += 1
        elif needle in body:
            print(f"FAIL {rel}: {signature} still contains {needle}")
            failures += 1
    return failures


def main() -> int:
    failures = 0
    files = [p for p in sorted(ADDON.rglob("*.lua")) if "_generated" not in p.parts]
    for path in files:
        code = strip_comments(path.read_text(encoding="utf-8-sig"))
        rel = path.relative_to(REPO).as_posix()
        for pattern, why in BANNED:
            for match in re.finditer(pattern, code):
                line = code.count("\n", 0, match.start()) + 1
                print(f"FAIL {rel}:{line}: {why}")
                failures += 1

    failures += check_memory_wiring()
    failures += check_item_stats_callers()

    off_level = function_body((ADDON / "Data.lua").read_text(encoding="utf-8-sig"),
                              "function GQ.Data:OffLevelRankPhrase(")
    if "Rank #%d, last ranked" in off_level or "Rank #%d at level" in off_level:
        print("FAIL GearQuest/Data.lua: OffLevelRankPhrase still prints the other band's rank")
        failures += 1

    score_line = function_body((ADDON / "Data.lua").read_text(encoding="utf-8-sig"),
                               "function GQ.Data:GearScoreTooltipLine(")
    if "inBand and entry.curatedRank" in score_line:
        print("FAIL GearQuest/Data.lua: GearScoreTooltipLine still prints a rank the list does not have")
        failures += 1
    spec_line = function_body((ADDON / "Log.lua").read_text(encoding="utf-8-sig"),
                              "function GQ.Log:CurrentSpecRankLine(")
    if "rank = entry.curatedRank" in spec_line:
        print("FAIL GearQuest/Log.lua: CurrentSpecRankLine still prints a rank the list does not have")
        failures += 1

    log_text = strip_comments((ADDON / "Log.lua").read_text(encoding="utf-8-sig"))
    order_start = log_text.find("GQ.Log.StatFilterOrder = {")
    order_end = log_text.find("GQ.Log.StatFilterFacts = {")
    order = log_text[order_start:order_end] if order_start >= 0 and order_end > order_start else ""
    if '{ key = "hit", label = "Hit" }' not in order:
        print("FAIL GearQuest/Log.lua: StatFilterOrder no longer lists Hit")
        failures += 1
    if "hitRanged" in order or "spellHit" in order:
        print("FAIL GearQuest/Log.lua: StatFilterOrder lists Ranged hit or Spell hit; the Filter window names those Hit")
        failures += 1
    filter_key = function_body(log_text, "function GQ.Log:FilterStatKey(")
    if 'return "hit"' not in filter_key or "hitRanged" not in filter_key or "spellHit" not in filter_key:
        print("FAIL GearQuest/Log.lua: FilterStatKey no longer names ranged-only and spell-only hit as Hit")
        failures += 1
    absorb = function_body(log_text, "function GQ.Log:AbsorbCharacterStats(")
    if "HitUsesRanged" not in absorb or "HitUsesSpell" not in absorb or "CR_HIT_RANGED" not in absorb:
        print("FAIL GearQuest/Log.lua: AbsorbCharacterStats no longer reads Filter Hit from the spec's hit rating")
        failures += 1
    hit_ranged = function_body(log_text, "function GQ.Log:HitUsesRanged(")
    if 'spec == "beast_mastery"' not in hit_ranged or 'spec == "marksmanship"' not in hit_ranged:
        print("FAIL GearQuest/Log.lua: HitUsesRanged no longer limits ranged hit to Beast Mastery and Marksmanship")
        failures += 1
    if "survival" in hit_ranged:
        print("FAIL GearQuest/Log.lua: HitUsesRanged still treats Survival as ranged hit")
        failures += 1
    hit_spell = function_body(log_text, "function GQ.Log:HitUsesSpell(")
    if "PairsWeaponWithOffHand" in hit_spell:
        print("FAIL GearQuest/Log.lua: HitUsesSpell still follows the caster off-hand weapon rule")
        failures += 1
    if 'spec == "restoration"' not in hit_spell or 'classFile == "PRIEST"' not in hit_spell:
        print("FAIL GearQuest/Log.lua: HitUsesSpell no longer keeps spell hit on the healer caster specs")
        failures += 1
    if 'spec == "bear"' in hit_spell or "feral" in hit_spell:
        print("FAIL GearQuest/Log.lua: HitUsesSpell still treats a feral druid as spell hit")
        failures += 1

    log_locals = file_scope_locals((ADDON / "Log.lua").read_text(encoding="utf-8-sig"))
    if log_locals > LOG_FILE_LOCALS:
        print(f"FAIL GearQuest/Log.lua has {log_locals} file-scope locals, the limit is "
              f"{LOG_FILE_LOCALS}. Lua 5.1 stops at 200; put new state on GQ.Log.")
        failures += 1
    elif log_locals < LOG_FILE_LOCALS:
        print(f"Note: Log.lua has {log_locals} file-scope locals; lower LOG_FILE_LOCALS "
              f"in {Path(__file__).name} to {log_locals}")

    print(f"Checked {len(files)} addon files against the code rules, {failures} failures")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
