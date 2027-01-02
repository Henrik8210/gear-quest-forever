-- One filter window. Sources, stats, and play styles stay a draft until
-- Apply filters. Exit and the X drop the draft.

local ADDON_NAME, GQ = ...
local L = GQ.L

local SOURCE_ROWS = {
    { id = "boss_drop", label = "Boss drop" },
    { id = "object_drop", label = "Container" },
    { id = "raid_trash", label = "Dungeon & Raid trash" },
    { id = "profession", label = "Profession" },
    { id = "quest_reward", label = "Quest reward" },
    { id = "rare_npc", label = "Rare NPC" },
    { id = "vendor", label = "Vendor" },
    { id = "world_drop", label = "World drop" },
    { id = "unsourced", label = "Unsourced" },
}

local SIDE_IDS = {
    boss_drop = true,
    raid_trash = true,
    profession = true,
    quest_reward = true,
    vendor = true,
}

local PLAY_STYLES = {
    { key = "playNoDungeons", enabled = "NoDungeonsEnabled", set = "SetNoDungeons", title = "No Dungeons!", art = "GQ-Play-NoDungeon.png",
        tip = "Hides hunts that send you into a dungeon or raid: boss drops, trash, and quests that enter an instance at any step. World bosses stay. Crafts you can buy stay. Turns off Dungeon & Raid Enjoyer." },
    { key = "playDungeonEnjoyer", enabled = "DungeonEnjoyerEnabled", set = "SetDungeonEnjoyer", title = "Dungeon & Raid Enjoyer", art = "GQ-Play-Dungeon.png",
        tip = "Shows only hunts from a dungeon or raid: boss drops, trash, and quests that enter an instance at any step. World bosses, crafts, vendors, and outdoor hunts stay hidden. Turns off No Dungeons!" },
    { key = "playGetItToday", enabled = "GetItTodayEnabled", set = "SetGetItToday", title = "Get it now!", art = "GQ-Play-GetItNow.png",
        tip = "Hides a hunt you cannot get yet. A vendor piece waits until you reach the standing stored on that item. A bind-on-pickup craft waits until you have that profession and the skill on the hunt. A bind-on-equip craft stays, unless the item itself requires the profession to wear. When you reach the standing or the skill, the hunt shows up on its own." },
    { key = "playManageableDungeons", enabled = "ManageableDungeonsEnabled", set = "SetManageableDungeons", title = "Manageable Dungeons", art = "GQ-Play-ManageableDungeons.png",
        tip = "Hides a boss drop, and dungeon and raid trash, until the level you are viewing is 4 under that item's level. An item of level 49 can show from 45. The wait stops at 60, so a raid drop with a higher item level still shows at 60. Other sources stay." },
    { key = "playManageableQuests", enabled = "ManageableQuestsEnabled", set = "SetManageableQuests", title = "Manageable Quests", art = "GQ-Play-Manageable.png",
        tip = "Hides a quest reward until the level you are viewing is 4 under that item's level. An item of level 49 can show from 45. The wait stops at 60, so a raid reward with a higher item level still shows at 60. Other sources stay." },
    { key = "playBuyIt", enabled = "BuyItEnabled", set = "SetBuyIt", title = "Buy it", art = "GQ-Play-BuyIt.png",
        tip = "Keeps hunts you can buy. Vendor pieces stay. So does anything that binds when equipped, binds when used, or does not bind. Bind on pickup stays hidden, unless a vendor sells it. Get it now still waits on the standing." },
    { key = "playFocusZone", enabled = "FocusZoneEnabled", set = "SetFocusZone", title = "Focus Zone", art = "GQ-Play-FocusZone.png",
        tip = "Shows only hunts with a spot in the zone you are standing in. Quests, vendors, crafts, world drops, and dungeon drops all follow that zone. A drop with a camp here stays, even when it also drops somewhere else. A hunt with no place stays hidden. Walk into another zone and the list changes." },
    { key = "playTheirCities", enabled = "TheirCitiesEnabled", set = "SetTheirCities", title = "Their Cities", art = "GQ-Play-TheirCities.png",
        tip = "Hides hunts from dungeons inside the other faction's cities. Alliance hides Ragefire Chasm and Ruins of Lordaeron. Horde hides Hall of Thanes and The Stockade. Boss drops, trash, rares, and quest rewards filed in those dungeons go. A piece filed in another dungeon stays." },
    { key = "playNoZephras", enabled = "NoZephrasEnabled", set = "SetNoZephras", title = "No Zephras!", art = "GQ-Play-NoZephras.png",
        tip = "Hides hunts you can only get on Zephras Isle, the Skyborne island. Quests, vendors, crafts, and drops that are only there go. A piece you can also get somewhere else stays." },
    { key = "playNoCraftedBoP", enabled = "NoCraftedBoPEnabled", set = "SetNoCraftedBoP", title = "No crafted BoP!", art = "GQ-Play-NoCraftedBoP.png",
        tip = "Hides crafted gear that binds when picked up until you can make it yourself, with that profession and the skill the recipe needs. That covers a craft whose recipe is bought from a vendor or drops from a boss. Crafted gear that binds when equipped stays, because you can buy it from another player." },
    { key = "playOnlyGuideGear", enabled = "OnlyGuideGearEnabled", set = "SetOnlyGuideGear", title = "Only Guide Gear!", art = "GQ-Play-OnlyGuideGear.png",
        tip = "At level 60, the hunts and the rank list for a slot are the Wowhead Forever guide, in the guide's order. Score does not reorder them. A slot with nothing on that guide keeps the scored list. Below 60 this does nothing." },
}

local VISIBLE_STYLES = 6
local ART = "Interface\\AddOns\\" .. tostring(ADDON_NAME) .. "\\Art\\"

local function tip(owner, title, body)
    GameTooltip:SetOwner(owner, "ANCHOR_RIGHT")
    GameTooltip:SetText(title, 1, 0.82, 0)
    if body and body ~= "" then
        GQ.AddTooltipLine(GameTooltip, body, 1, 1, 1)
    end
    GameTooltip:Show()
end

function GQ.Log:CopyStatDraft()
    local checked, caps = {}, {}
    local saved = self:StatCapMap() or {}
    local list = self:StatsOnList(true)
    for i = 1, #list do
        local key = list[i].key
        checked[key] = self:StatChecked(key) and true or false
        local n = tonumber(saved[key])
        if n and n >= 0 then
            caps[key] = n
        end
    end
    self._statDraft = { checked = checked, caps = caps, order = list }
    return self._statDraft
end

function GQ.Log:CopyPlayDraft()
    local draft = {}
    for i = 1, #PLAY_STYLES do
        local row = PLAY_STYLES[i]
        local enabled = self[row.enabled] and self[row.enabled](self)
        draft[row.key] = enabled and true or false
    end
    self._playDraft = draft
    return draft
end

function GQ.Log:ApplyStatDraft()
    local draft = self._statDraft
    local rec = self:StatFilterRecord()
    local caps = self:StatCapMap(true)
    if not draft or not rec or not caps then
        return
    end
    for key, on in pairs(draft.checked) do
        if on then
            rec[key] = nil
        else
            rec[key] = false
        end
        local n = tonumber(draft.caps[key])
        if n and n >= 0 then
            caps[key] = n
        else
            caps[key] = nil
        end
    end
    self._statTypesKey = nil
    self._entryStatCache = nil
    self._wornStatTotals = nil
    self._statCapSig = self:StatCapSignature()
end

function GQ.Log:ApplyPlayDraft()
    local draft = self._playDraft
    if not draft then
        return
    end
    local turnedOn, turnedOff = {}, {}
    for i = 1, #PLAY_STYLES do
        local row = PLAY_STYLES[i]
        local live = self[row.enabled] and self[row.enabled](self) and true or false
        local want = draft[row.key] and true or false
        if want ~= live then
            local bucket = want and turnedOn or turnedOff
            bucket[#bucket + 1] = row
        end
    end
    for i = 1, #turnedOn do
        local row = turnedOn[i]
        if self[row.set] then
            self[row.set](self, true)
        end
    end
    for i = 1, #turnedOff do
        local row = turnedOff[i]
        if self[row.set] then
            self[row.set](self, false)
        end
    end
end

function GQ.Log:ApplyUnifiedFilters()
    self:ApplyFilterDraft()
    self:ApplyStatDraft()
    self:ApplyPlayDraft()
    self:UpdateSourceFilterButton()
    self:CommitSourceFilter()
end

local function sideRows(log, sourceId)
    if sourceId == "profession" then
        local names = log:GetBisProfessionNames() or {}
        local rows = {}
        for i = 1, #names do
            rows[i] = { key = names[i], label = (GQ.TX and GQ.TX(names[i])) or names[i] }
        end
        return "professions", rows
    end
    if sourceId == "boss_drop" then
        local names = log:ReachableBossDungeons() or {}
        local rows = {}
        for i = 1, #names do
            rows[i] = { key = names[i], label = log:DungeonFlyoutLabel(names[i]) }
        end
        return "dungeons", rows, log._reachableDungeonSplit
    end
    if sourceId == "raid_trash" then
        local names = log:ReachableTrashDungeons() or {}
        local rows = {}
        for i = 1, #names do
            rows[i] = { key = names[i], label = log:DungeonFlyoutLabel(names[i]) }
        end
        return "trashDungeons", rows, log._reachableTrashSplit
    end
    if sourceId == "vendor" then
        local kinds = log.VENDOR_KINDS or {}
        local rows = {}
        for i = 1, #kinds do
            rows[i] = { key = kinds[i].id, label = L[kinds[i].label] or kinds[i].label }
        end
        return "vendors", rows
    end
    if sourceId == "quest_reward" then
        local kinds = log.QUEST_KINDS or {}
        local rows = {}
        for i = 1, #kinds do
            rows[i] = { key = kinds[i].id, label = L[kinds[i].label] or kinds[i].label }
        end
        return "quests", rows
    end
    return nil, nil
end

local WIN_W, WIN_H = 680, 536
local PAD = 14
local LIST_W = 216
local ROW_H = 19
local SUB_ROW_H = 17
local INFO_ICON = "Interface\\FriendsFrame\\InformationIcon"
local GOLD = { 1, 0.82, 0 }

local function setTri(check, state)
    check:SetChecked(state ~= "none")
    local tex = check.GetCheckedTexture and check:GetCheckedTexture()
    if tex then
        tex:SetDesaturated(state == "some")
        tex:SetAlpha(state == "some" and 0.55 or 1)
    end
end

local function formatAmount(n, percent)
    n = tonumber(n) or 0
    local text
    if math.abs(n - math.floor(n + 0.5)) < 0.05 then
        text = tostring(math.floor(n + 0.5))
    else
        text = string.format("%.1f", n)
    end
    return percent and (text .. "%") or text
end

function GQ.Log:ResetFilterDrafts()
    local draft = self._filterDraft or self:CopyFilterDraft()
    self:SetFilterDraftAll(draft, false)
    local statDraft = self._statDraft or self:CopyStatDraft()
    for key in pairs(statDraft.checked) do
        statDraft.checked[key] = true
    end
    statDraft.caps = {}
    local playDraft = self._playDraft or self:CopyPlayDraft()
    local level = (GQ.GetEffectiveLevel and GQ:GetEffectiveLevel()) or 1
    for key in pairs(playDraft) do
        -- Below 60 the guide card is not shown, so Reset leaves its check.
        if key ~= "playOnlyGuideGear" or level >= 60 then
            playDraft[key] = false
        end
    end
end

-- Buffs, talents, and a spec swap move the Character Stats panel without an
-- equipment change.
local statWatch = CreateFrame("Frame")
local function watch(event, unitEvent)
    if unitEvent and statWatch.RegisterUnitEvent then
        pcall(statWatch.RegisterUnitEvent, statWatch, event, "player")
    else
        pcall(statWatch.RegisterEvent, statWatch, event)
    end
end
watch("UNIT_AURA", true)
watch("UNIT_STATS", true)
watch("UNIT_ATTACK_POWER", true)
watch("UNIT_RANGED_ATTACK_POWER", true)
watch("UNIT_MAXHEALTH", true)
watch("UNIT_MAXPOWER", true)
watch("PLAYER_TALENT_UPDATE")
watch("ACTIVE_TALENT_GROUP_CHANGED")
watch("CHARACTER_POINTS_CHANGED")
watch("COMBAT_RATING_UPDATE")
statWatch:SetScript("OnEvent", function(_, event, unit)
    if unit ~= nil and unit ~= "player" and event:find("^UNIT_") then
        return
    end
    if GQ.Log and GQ.Log.ScheduleStatCapCheck then
        GQ.Log:ScheduleStatCapCheck()
    end
end)

-- A row that shows Only while the mouse is anywhere on it, its box included.
local function wireHover(row, onEnter)
    local function enter()
        row.hover:Show()
        if row.only then
            row.only:Show()
        end
        if row.count then
            row.count:Hide()
        end
        if onEnter then
            onEnter(row)
        end
    end
    local function leave()
        if row:IsMouseOver() then
            return
        end
        row.hover:Hide()
        if row.only then
            row.only:Hide()
        end
        if row.count then
            row.count:Show()
        end
        GameTooltip:Hide()
    end
    row:SetScript("OnEnter", enter)
    row:SetScript("OnLeave", leave)
    if row.check then
        row.check:HookScript("OnEnter", enter)
        row.check:HookScript("OnLeave", leave)
    end
    if row.only then
        row.only:HookScript("OnEnter", enter)
        row.only:HookScript("OnLeave", leave)
    end
end

local function makeOnly(row, onClick)
    local only = CreateFrame("Button", nil, row)
    only:SetSize(40, ROW_H - 2)
    only:SetFrameLevel(row:GetFrameLevel() + 3)
    local text = only:CreateFontString(nil, "OVERLAY", "GameFontNormalSmall")
    text:SetPoint("RIGHT", only, "RIGHT", -2, 0)
    text:SetText(L["Only"])
    text:SetTextColor(GOLD[1], GOLD[2], GOLD[3])
    only.text = text
    only:SetScript("OnClick", onClick)
    only:Hide()
    only.gqPadFilter = true
    row.only = only
    return only
end

local function makeRowChrome(row)
    local hover = row:CreateTexture(nil, "BACKGROUND", nil, 1)
    hover:SetAllPoints()
    hover:SetColorTexture(1, 1, 1, 0.06)
    hover:Hide()
    row.hover = hover
end

function GQ.Log:FilterWindowChanged()
    local panel = self.frame and self.frame.filterWindow
    if panel then
        panel.dirty = true
    end
    self:RefreshFilterWindow()
end

function GQ.Log:EnsureFilterWindow()
    local frame = self.frame
    if not frame then
        return nil
    end
    if frame.filterWindow then
        return frame.filterWindow
    end
    local log = self

    local panel = CreateFrame("Frame", "GearQuestFilterWindow", frame, "BackdropTemplate")
    panel:SetFrameStrata("FULLSCREEN_DIALOG")
    panel:SetFrameLevel(320)
    panel:EnableMouse(true)
    panel:SetSize(WIN_W, WIN_H)
    if panel.SetClampedToScreen then
        panel:SetClampedToScreen(true)
    end
    panel:SetPoint("CENTER", frame, "CENTER", 0, 10)
    panel:SetBackdrop({
        bgFile = "Interface\\Buttons\\WHITE8X8",
        edgeFile = "Interface\\Tooltips\\UI-Tooltip-Border",
        tile = true, tileSize = 16, edgeSize = 14,
        insets = { left = 3, right = 3, top = 3, bottom = 3 },
    })
    panel:SetBackdropColor(0.06, 0.055, 0.05, 0.97)
    panel:SetBackdropBorderColor(0.8, 0.68, 0.4, 1)
    panel:Hide()
    if UISpecialFrames then
        local listed = false
        for i = 1, #UISpecialFrames do
            if UISpecialFrames[i] == "GearQuestFilterWindow" then
                listed = true
                break
            end
        end
        if not listed then
            table.insert(UISpecialFrames, "GearQuestFilterWindow")
        end
    end
    panel.sideId = "boss_drop"
    panel.playOffset = 0
    frame.filterWindow = panel

    local function header(text, body, y, rightInset)
        local head = panel:CreateFontString(nil, "OVERLAY", "GameFontNormal")
        head:SetPoint("TOPLEFT", panel, "TOPLEFT", PAD + 2, y)
        head:SetText(text)
        head:SetTextColor(GOLD[1], GOLD[2], GOLD[3])
        if GQ.CalmFont then
            GQ:CalmFont(head)
        end
        local info = CreateFrame("Button", nil, panel)
        info:SetSize(15, 15)
        info:SetPoint("LEFT", head, "RIGHT", 5, 0)
        info.gqPadFilter = true
        local icon = info:CreateTexture(nil, "OVERLAY")
        icon:SetAllPoints()
        icon:SetTexture(INFO_ICON)
        info:SetScript("OnEnter", function(self)
            tip(self, text, body)
        end)
        info:SetScript("OnLeave", function()
            GameTooltip:Hide()
        end)
        local line = panel:CreateTexture(nil, "ARTWORK")
        line:SetColorTexture(0.8, 0.68, 0.4, 0.35)
        line:SetHeight(1)
        line:SetPoint("TOPLEFT", panel, "TOPLEFT", PAD, y - 16)
        line:SetPoint("TOPRIGHT", panel, "TOPRIGHT", -(rightInset or PAD), y - 16)
        return head
    end

    header(L["Basic filters"], L["Choose where your gear comes from. A source with an arrow has its own boxes. Click it to see them on the right. The number shows how many of those boxes are on. Hover a row and click Only to keep just that one."], -12, 36)
    header(L["Stat filters"], L["Stat filters hide hunts that have a stat when its box is off. A number is a cap. Once your character stats reach that number, hunts with that stat hide on their own. Leave the box empty for no cap."], -254)
    header(L["Playstyles"], L["Playstyles hide hunts that do not fit how you want to play. You can turn several on at once. Use the arrows or the mouse wheel to see them all."], -408)

    local closeX = CreateFrame("Button", nil, panel, "UIPanelCloseButton")
    closeX:SetPoint("TOPRIGHT", panel, "TOPRIGHT", 0, 0)
    closeX.gqPadFilter = true
    closeX:SetScript("OnClick", function()
        panel:Hide()
    end)

    -- Sources. The selected one is joined to the box panel like a tab.
    local listTop = -34
    local master = CreateFrame("Button", nil, panel)
    master:SetSize(LIST_W, ROW_H)
    master:SetPoint("TOPLEFT", panel, "TOPLEFT", PAD, listTop)
    makeRowChrome(master)
    local masterCheck = CreateFrame("CheckButton", nil, master, "UICheckButtonTemplate")
    masterCheck:SetSize(18, 18)
    masterCheck:SetPoint("LEFT", master, "LEFT", 0, 0)
    masterCheck.gqPadFilter = true
    master.check = masterCheck
    local masterLabel = master:CreateFontString(nil, "OVERLAY", "GameFontNormalSmall")
    masterLabel:SetPoint("LEFT", masterCheck, "RIGHT", 2, 0)
    masterLabel:SetText(L["All"])
    masterLabel:SetTextColor(0.75, 0.75, 0.75)
    local function toggleAllSources()
        local draft = log._filterDraft or log:CopyFilterDraft()
        local anyHidden = false
        for i = 1, #SOURCE_ROWS do
            if draft.sources[SOURCE_ROWS[i].id] then
                anyHidden = true
                break
            end
        end
        for i = 1, #SOURCE_ROWS do
            draft.sources[SOURCE_ROWS[i].id] = (not anyHidden) or nil
        end
        log:FilterWindowChanged()
    end
    masterCheck:SetScript("OnClick", toggleAllSources)
    master:SetScript("OnClick", toggleAllSources)
    wireHover(master)
    panel.masterCheck = masterCheck

    panel.sourceRows = {}
    for i, opt in ipairs(SOURCE_ROWS) do
        local row = CreateFrame("Button", nil, panel)
        row:SetSize(LIST_W, ROW_H)
        row:SetPoint("TOPLEFT", panel, "TOPLEFT", PAD, listTop - i * ROW_H - 2)
        row.sourceId = opt.id
        row.hasSide = SIDE_IDS[opt.id] and true or false
        row.gqPadFilter = true
        makeRowChrome(row)
        local sel = row:CreateTexture(nil, "BACKGROUND", nil, 2)
        sel:SetPoint("TOPLEFT", row, "TOPLEFT", 0, 0)
        sel:SetPoint("BOTTOMRIGHT", row, "BOTTOMRIGHT", 6, 0)
        sel:SetColorTexture(0.9, 0.7, 0.2, 0.2)
        sel:Hide()
        row.sel = sel
        local bar = row:CreateTexture(nil, "ARTWORK")
        bar:SetPoint("TOPLEFT", row, "TOPLEFT", 0, 0)
        bar:SetPoint("BOTTOMLEFT", row, "BOTTOMLEFT", 0, 0)
        bar:SetWidth(2)
        bar:SetColorTexture(GOLD[1], GOLD[2], GOLD[3], 1)
        bar:Hide()
        row.bar = bar

        local check = CreateFrame("CheckButton", nil, row, "UICheckButtonTemplate")
        check:SetSize(18, 18)
        check:SetPoint("LEFT", row, "LEFT", 3, 0)
        check.gqPadFilter = true
        row.check = check
        local icon = row:CreateTexture(nil, "ARTWORK")
        icon:SetSize(14, 14)
        icon:SetPoint("LEFT", check, "RIGHT", 2, 0)
        if GQ.Pins and GQ.Pins.ApplyIcon then
            GQ.Pins:ApplyIcon(icon, opt.id)
        end
        local label = row:CreateFontString(nil, "OVERLAY", "GameFontHighlight")
        label:SetPoint("LEFT", icon, "RIGHT", 5, 0)
        label:SetText(L[opt.label] or opt.label)
        if GQ.CalmFont then
            GQ:CalmFont(label)
        end
        row.label = label
        if row.hasSide then
            local arrow = row:CreateTexture(nil, "OVERLAY")
            arrow:SetSize(16, 16)
            arrow:SetPoint("RIGHT", row, "RIGHT", 0, 0)
            arrow:SetTexture("Interface\\Buttons\\UI-SpellbookIcon-NextPage-Up")
            row.arrow = arrow
            local count = row:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
            count:SetPoint("RIGHT", arrow, "LEFT", -1, 0)
            row.count = count
        end
        if GQ.FitCalmFont then
            GQ:FitCalmFont(label, LIST_W - 46 - (row.hasSide and 54 or 0), 9)
        end

        local function toggle()
            local draft = log._filterDraft or log:CopyFilterDraft()
            if draft.sources[opt.id] then
                draft.sources[opt.id] = nil
            else
                draft.sources[opt.id] = true
            end
            if row.hasSide then
                panel.sideId = opt.id
            end
            log:FilterWindowChanged()
        end
        check:SetScript("OnClick", toggle)
        row:SetScript("OnClick", function()
            if row.hasSide then
                panel.sideId = opt.id
                log:RefreshFilterWindow()
            else
                toggle()
            end
        end)
        local only = makeOnly(row, function()
            local draft = log._filterDraft or log:CopyFilterDraft()
            for j = 1, #SOURCE_ROWS do
                draft.sources[SOURCE_ROWS[j].id] = (SOURCE_ROWS[j].id ~= opt.id) or nil
            end
            if row.hasSide then
                panel.sideId = opt.id
            end
            log:FilterWindowChanged()
        end)
        only:SetPoint("RIGHT", row, "RIGHT", row.hasSide and -16 or -2, 0)
        wireHover(row)
        panel.sourceRows[i] = row
    end

    -- The boxes of the selected source.
    local listBottom = listTop - (#SOURCE_ROWS + 1) * ROW_H - 2
    local box = CreateFrame("Frame", nil, panel, "BackdropTemplate")
    box:SetPoint("TOPLEFT", panel, "TOPLEFT", PAD + LIST_W + 6, listTop)
    box:SetPoint("BOTTOMRIGHT", panel, "TOPRIGHT", -PAD, listBottom - 16)
    box:SetBackdrop({
        bgFile = "Interface\\Buttons\\WHITE8X8",
        edgeFile = "Interface\\Tooltips\\UI-Tooltip-Border",
        tile = true, tileSize = 16, edgeSize = 10,
        insets = { left = 2, right = 2, top = 2, bottom = 2 },
    })
    box:SetBackdropColor(0.9, 0.7, 0.2, 0.07)
    box:SetBackdropBorderColor(0.8, 0.68, 0.4, 0.7)
    panel.sideBox = box

    local sideIcon = box:CreateTexture(nil, "ARTWORK")
    sideIcon:SetSize(16, 16)
    sideIcon:SetPoint("TOPLEFT", box, "TOPLEFT", 8, -6)
    panel.sideIcon = sideIcon
    local sideTitle = box:CreateFontString(nil, "OVERLAY", "GameFontNormal")
    sideTitle:SetPoint("LEFT", sideIcon, "RIGHT", 5, 0)
    sideTitle:SetTextColor(GOLD[1], GOLD[2], GOLD[3])
    if GQ.CalmFont then
        GQ:CalmFont(sideTitle)
    end
    panel.sideTitle = sideTitle

    local sideAll = CreateFrame("CheckButton", nil, box, "UICheckButtonTemplate")
    sideAll:SetSize(18, 18)
    sideAll.gqPadFilter = true
    local sideAllLabel = box:CreateFontString(nil, "OVERLAY", "GameFontNormalSmall")
    sideAllLabel:SetPoint("TOPRIGHT", box, "TOPRIGHT", -10, -9)
    sideAllLabel:SetText(L["All"])
    sideAllLabel:SetTextColor(0.75, 0.75, 0.75)
    sideAll:SetPoint("RIGHT", sideAllLabel, "LEFT", -1, 0)
    sideAll:SetScript("OnClick", function()
        local draft = log._filterDraft or log:CopyFilterDraft()
        local field, rows = panel.rowCache[panel.sideId] and panel.rowCache[panel.sideId].field, panel.rowCache[panel.sideId] and panel.rowCache[panel.sideId].rows
        if not field or not rows then
            return
        end
        draft[field] = draft[field] or {}
        -- With the source off, All turns it back on with every box.
        local anyHidden = draft.sources[panel.sideId] and true or false
        for i = 1, #rows do
            if draft[field][rows[i].key] then
                anyHidden = true
                break
            end
        end
        for i = 1, #rows do
            draft[field][rows[i].key] = (not anyHidden) or nil
        end
        if anyHidden then
            draft.sources[panel.sideId] = nil
        end
        log:FilterWindowChanged()
    end)
    panel.sideAll = sideAll
    panel.sideAllLabel = sideAllLabel

    local side = CreateFrame("ScrollFrame", nil, box)
    side:SetPoint("TOPLEFT", box, "TOPLEFT", 6, -26)
    side:SetPoint("BOTTOMRIGHT", box, "BOTTOMRIGHT", -6, 4)
    side:EnableMouseWheel(true)
    local sideChild = CreateFrame("Frame", nil, side)
    sideChild:SetSize(WIN_W - PAD * 2 - LIST_W - 18, 40)
    side:SetScrollChild(sideChild)
    side:SetScript("OnMouseWheel", function(self, delta)
        local maxScroll = math.max(0, (sideChild:GetHeight() or 0) - (self:GetHeight() or 0))
        local nextScroll = (self:GetVerticalScroll() or 0) - delta * ROW_H * 2
        if nextScroll < 0 then
            nextScroll = 0
        elseif nextScroll > maxScroll then
            nextScroll = maxScroll
        end
        self:SetVerticalScroll(nextScroll)
    end)
    panel.side = side
    panel.sideChild = sideChild
    local sideEmpty = sideChild:CreateFontString(nil, "OVERLAY", "GameFontDisable")
    sideEmpty:SetPoint("TOPLEFT", sideChild, "TOPLEFT", 4, -4)
    sideEmpty:SetWidth(380)
    sideEmpty:SetJustifyH("LEFT")
    panel.sideEmpty = sideEmpty
    panel.sideRows = {}

    -- Stats. Four a row: box, name, cap.
    local statScroll = CreateFrame("ScrollFrame", nil, panel)
    statScroll:SetPoint("TOPLEFT", panel, "TOPLEFT", PAD, -276)
    statScroll:SetPoint("TOPRIGHT", panel, "TOPRIGHT", -PAD, -276)
    statScroll:SetHeight(122)
    statScroll:EnableMouseWheel(true)
    local statChild = CreateFrame("Frame", nil, statScroll)
    statChild:SetSize(WIN_W - PAD * 2, 122)
    statScroll:SetScrollChild(statChild)
    statScroll:SetScript("OnMouseWheel", function(self, delta)
        local maxScroll = math.max(0, (statChild:GetHeight() or 0) - (self:GetHeight() or 0))
        local nextScroll = (self:GetVerticalScroll() or 0) - delta * 20
        if nextScroll < 0 then
            nextScroll = 0
        elseif nextScroll > maxScroll then
            nextScroll = maxScroll
        end
        self:SetVerticalScroll(nextScroll)
    end)
    panel.statScroll = statScroll
    panel.statChild = statChild
    panel.statRows = {}

    -- Playstyles. Six at a time, spaced evenly between the arrows.
    local playStrip = CreateFrame("Frame", nil, panel)
    playStrip:SetPoint("TOPLEFT", panel, "TOPLEFT", PAD, -430)
    playStrip:SetPoint("TOPRIGHT", panel, "TOPRIGHT", -PAD, -430)
    playStrip:SetHeight(62)
    playStrip:EnableMouseWheel(true)
    local function wheel(_, delta)
        -- Wheel down moves the row left. Wheel up moves it right.
        log:ScrollPlayStyles(delta > 0 and -1 or 1)
    end
    playStrip:SetScript("OnMouseWheel", wheel)
    panel.playStrip = playStrip

    local function playArrow(sideName, step)
        local btn = CreateFrame("Button", nil, playStrip)
        btn:SetSize(26, 26)
        btn:SetPoint(sideName == "left" and "TOPLEFT" or "TOPRIGHT", playStrip, sideName == "left" and "TOPLEFT" or "TOPRIGHT", 0, -6)
        btn.gqPadFilter = true
        local base = "Interface\\Buttons\\UI-SpellbookIcon-" .. (sideName == "left" and "Prev" or "Next") .. "Page-"
        btn:SetNormalTexture(base .. "Up")
        btn:SetPushedTexture(base .. "Down")
        btn:SetDisabledTexture(base .. "Disabled")
        btn:SetHighlightTexture("Interface\\Buttons\\UI-Common-MouseHilight", "ADD")
        btn:SetScript("OnClick", function()
            log:ScrollPlayStyles(step)
        end)
        btn:EnableMouseWheel(true)
        btn:SetScript("OnMouseWheel", wheel)
        return btn
    end
    panel.playPrev = playArrow("left", -1)
    panel.playNext = playArrow("right", 1)

    panel.playCards = {}
    for i = 1, #PLAY_STYLES do
        local row = PLAY_STYLES[i]
        local card = CreateFrame("Button", nil, playStrip, "BackdropTemplate")
        card:SetSize(38, 38)
        card:SetBackdrop({
            bgFile = "Interface\\Buttons\\WHITE8X8",
            edgeFile = "Interface\\Tooltips\\UI-Tooltip-Border",
            tile = true, tileSize = 16, edgeSize = 10,
            insets = { left = 2, right = 2, top = 2, bottom = 2 },
        })
        card:SetBackdropColor(0, 0, 0, 0.9)
        local icon = card:CreateTexture(nil, "ARTWORK")
        icon:SetSize(32, 32)
        icon:SetPoint("CENTER")
        icon:SetTexture(ART .. row.art)
        card.icon = icon
        card:SetHighlightTexture("Interface\\Buttons\\ButtonHilight-Square", "ADD")
        local badge = card:CreateTexture(nil, "OVERLAY")
        badge:SetSize(18, 18)
        badge:SetPoint("TOPRIGHT", card, "TOPRIGHT", 7, 7)
        badge:SetTexture("Interface\\Buttons\\UI-CheckBox-Check")
        badge:Hide()
        card.badge = badge
        local name = playStrip:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
        name:SetJustifyH("CENTER")
        name:SetJustifyV("TOP")
        name:SetText(L[row.title] or row.title)
        card.name = name
        card.row = row
        card.gqPadFilter = true
        if card.CreateAnimationGroup then
            local pop = card:CreateAnimationGroup()
            local grow = pop:CreateAnimation("Scale")
            if grow.SetScaleFrom and grow.SetScaleTo then
                grow:SetScaleFrom(1.18, 1.18)
                grow:SetScaleTo(1, 1)
            elseif grow.SetScale then
                grow:SetScale(1, 1)
            end
            grow:SetDuration(0.15)
            card.pop = pop
        end
        card:EnableMouseWheel(true)
        card:SetScript("OnMouseWheel", wheel)
        card:SetScript("OnEnter", function(self)
            tip(self, L[row.title] or row.title, L[row.tip] or row.tip)
        end)
        card:SetScript("OnLeave", function()
            GameTooltip:Hide()
        end)
        card:SetScript("OnClick", function(self)
            local draft = log._playDraft or log:CopyPlayDraft()
            local on = not draft[row.key]
            draft[row.key] = on
            if on and row.key == "playNoDungeons" then
                draft.playDungeonEnjoyer = false
            elseif on and row.key == "playDungeonEnjoyer" then
                draft.playNoDungeons = false
            end
            if self.pop then
                self.pop:Stop()
                self.pop:Play()
            end
            log:FilterWindowChanged()
        end)
        panel.playCards[i] = card
    end

    local applyBtn = CreateFrame("Button", nil, panel, "UIPanelButtonTemplate")
    applyBtn:SetSize(140, 22)
    applyBtn:SetPoint("BOTTOMLEFT", panel, "BOTTOMLEFT", PAD, 10)
    applyBtn:SetText(L["Apply filters"])
    if GQ.FitButton then
        GQ:FitButton(applyBtn, 140, 220)
    end
    applyBtn.gqPadFilter = true
    applyBtn:SetScript("OnClick", function()
        log:ApplyUnifiedFilters()
        panel:Hide()
    end)
    panel.applyBtn = applyBtn

    local resetBtn = CreateFrame("Button", nil, panel, "UIPanelButtonTemplate")
    resetBtn:SetSize(100, 22)
    resetBtn:SetPoint("BOTTOM", panel, "BOTTOM", 0, 10)
    resetBtn:SetText(L["Reset"])
    if GQ.FitButton then
        GQ:FitButton(resetBtn, 100, 180)
    end
    resetBtn.gqPadFilter = true
    resetBtn:SetScript("OnClick", function()
        log:ResetFilterDrafts()
        log:FilterWindowChanged()
    end)

    local exitBtn = CreateFrame("Button", nil, panel, "UIPanelButtonTemplate")
    exitBtn:SetSize(100, 22)
    exitBtn:SetPoint("BOTTOMRIGHT", panel, "BOTTOMRIGHT", -PAD, 10)
    exitBtn:SetText(L["Exit"])
    if GQ.FitButton then
        GQ:FitButton(exitBtn, 100, 180)
    end
    exitBtn.gqPadFilter = true
    exitBtn:SetScript("OnClick", function()
        panel:Hide()
    end)

    panel:SetScript("OnShow", function()
        if log.frame and log.frame.sourceFilterMenu then
            log.frame.sourceFilterMenu:Hide()
        end
        if log.statMenu then
            log.statMenu:Hide()
        end
        if log.frame and log.frame.playStylePanel then
            log.frame.playStylePanel:Hide()
        end
    end)
    panel:SetScript("OnHide", function()
        GameTooltip:Hide()
    end)
    return panel
end

-- At level 60, Only Guide Gear is the first card. Below 60 it is not offered,
-- the same as the old Play style pages.
local function playOrder()
    local order = {}
    local level = (GQ.GetEffectiveLevel and GQ:GetEffectiveLevel()) or 1
    for i = 1, #PLAY_STYLES do
        if PLAY_STYLES[i].key == "playOnlyGuideGear" then
            if level >= 60 then
                table.insert(order, 1, i)
            end
        else
            order[#order + 1] = i
        end
    end
    return order
end

function GQ.Log:ScrollPlayStyles(step)
    local panel = self.frame and self.frame.filterWindow
    if not panel then
        return
    end
    local maxOffset = math.max(0, #playOrder() - VISIBLE_STYLES)
    local offset = (panel.playOffset or 0) + step
    if offset < 0 then
        offset = 0
    elseif offset > maxOffset then
        offset = maxOffset
    end
    if offset == panel.playOffset then
        return
    end
    panel.playOffset = offset
    self:RefreshFilterWindow()
end

local function sideState(draft, entry)
    if not entry or not entry.rows or #entry.rows == 0 then
        return nil, 0, 0
    end
    local hidden = draft[entry.field] or {}
    local on = 0
    for i = 1, #entry.rows do
        if not hidden[entry.rows[i].key] then
            on = on + 1
        end
    end
    local total = #entry.rows
    local state = (on == total and "all") or (on == 0 and "none") or "some"
    return state, on, total
end

function GQ.Log:RefreshFilterSources(panel, draft)
    local anyHidden, anyShown = false, false
    for i = 1, #SOURCE_ROWS do
        if draft.sources[SOURCE_ROWS[i].id] then
            anyHidden = true
        else
            anyShown = true
        end
    end
    setTri(panel.masterCheck, (not anyHidden and "all") or (not anyShown and "none") or "some")

    for _, row in ipairs(panel.sourceRows) do
        local hidden = draft.sources[row.sourceId]
        row.check:SetChecked(not hidden)
        local selected = row.hasSide and panel.sideId == row.sourceId
        if selected then
            row.sel:Show()
            row.bar:Show()
            row.label:SetTextColor(GOLD[1], GOLD[2], GOLD[3])
        else
            row.sel:Hide()
            row.bar:Hide()
            if hidden then
                row.label:SetTextColor(0.5, 0.5, 0.5)
            else
                row.label:SetTextColor(1, 1, 1)
            end
        end
        if row.arrow then
            row.arrow:SetDesaturated(not selected)
            row.arrow:SetAlpha(selected and 1 or 0.55)
        end
        if row.count then
            local state, on, total = sideState(draft, panel.rowCache[row.sourceId])
            if not state then
                row.count:SetText("")
            else
                row.count:SetText(on .. "/" .. total)
                if hidden then
                    row.count:SetTextColor(0.45, 0.45, 0.45)
                elseif state == "all" then
                    row.count:SetTextColor(0.6, 0.6, 0.6)
                elseif state == "some" then
                    row.count:SetTextColor(1, 0.6, 0.2)
                else
                    row.count:SetTextColor(1, 0.3, 0.3)
                end
            end
        end
    end
end

function GQ.Log:RefreshFilterSide(panel, draft)
    local log = self
    local entry = panel.rowCache[panel.sideId] or {}
    local field, rows = entry.field, entry.rows or {}
    local sourceOff = draft.sources[panel.sideId] and true or false
    local title = ""
    for i = 1, #SOURCE_ROWS do
        if SOURCE_ROWS[i].id == panel.sideId then
            title = L[SOURCE_ROWS[i].label] or SOURCE_ROWS[i].label
            break
        end
    end
    panel.sideTitle:SetText(title)
    if GQ.Pins and GQ.Pins.ApplyIcon then
        GQ.Pins:ApplyIcon(panel.sideIcon, panel.sideId)
    end
    panel.sideIcon:SetDesaturated(sourceOff)
    if sourceOff then
        panel.sideTitle:SetTextColor(0.55, 0.55, 0.55)
    else
        panel.sideTitle:SetTextColor(GOLD[1], GOLD[2], GOLD[3])
    end

    local hiddenMap = field and draft[field] or {}
    if #rows == 0 then
        panel.sideEmpty:SetText(L["No boxes for this source at this level."])
        panel.sideEmpty:Show()
        panel.sideAll:Hide()
        panel.sideAllLabel:Hide()
    else
        panel.sideEmpty:Hide()
        panel.sideAll:Show()
        panel.sideAllLabel:Show()
        local state = sideState(draft, entry)
        setTri(panel.sideAll, sourceOff and "none" or state)
    end

    local colW = math.floor((panel.sideChild:GetWidth() or 400) / 2)
    -- Boss drop and trash keep the flyout's Dungeons and Raids headings.
    -- Raids is only there when this band has a raid.
    local split = entry.split
    local headed = split ~= nil and #rows > 0
    split = math.min(split or #rows, #rows)
    local function heading(keyName, text)
        local fs = panel[keyName]
        if not fs then
            fs = panel.sideChild:CreateFontString(nil, "OVERLAY", "GameFontNormalSmall")
            fs:SetJustifyH("LEFT")
            fs:SetTextColor(GOLD[1], GOLD[2], GOLD[3])
            panel[keyName] = fs
        end
        fs:SetText(text)
        fs:Hide()
        return fs
    end
    local dungeonHead = heading("sideDungeonHead", L["Dungeons"])
    local raidHead = heading("sideRaidHead", L["Raids"])
    local places = {}
    local y = 0
    local function block(first, last, head)
        if last < first then
            return
        end
        if headed then
            head:ClearAllPoints()
            head:SetPoint("TOPLEFT", panel.sideChild, "TOPLEFT", 4, y - 1)
            head:Show()
            y = y - 15
        end
        for i = first, last do
            local n = i - first
            places[i] = { (n % 2) * colW, y - math.floor(n / 2) * SUB_ROW_H }
        end
        y = y - math.ceil((last - first + 1) / 2) * SUB_ROW_H - 4
    end
    block(1, split, dungeonHead)
    block(split + 1, #rows, raidHead)
    for i = 1, #rows do
        local row = panel.sideRows[i]
        if not row then
            row = CreateFrame("Button", nil, panel.sideChild)
            row:SetSize(colW - 4, SUB_ROW_H)
            row.gqPadFilter = true
            makeRowChrome(row)
            local check = CreateFrame("CheckButton", nil, row, "UICheckButtonTemplate")
            check:SetSize(18, 18)
            check:SetPoint("LEFT", row, "LEFT", 0, 0)
            check.gqPadFilter = true
            row.check = check
            local label = row:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
            label:SetPoint("LEFT", check, "RIGHT", 2, 0)
            label:SetPoint("RIGHT", row, "RIGHT", -40, 0)
            label:SetJustifyH("LEFT")
            label:SetWordWrap(false)
            row.label = label
            local function toggle()
                local pending = log._filterDraft or log:CopyFilterDraft()
                if not row.field or not row.key then
                    return
                end
                pending[row.field] = pending[row.field] or {}
                local wasOn = not pending[row.field][row.key] and not pending.sources[row.sourceId]
                if wasOn then
                    pending[row.field][row.key] = true
                else
                    pending[row.field][row.key] = nil
                    pending.sources[row.sourceId] = nil
                end
                log:FilterWindowChanged()
            end
            check:SetScript("OnClick", toggle)
            row:SetScript("OnClick", toggle)
            local only = makeOnly(row, function()
                local pending = log._filterDraft or log:CopyFilterDraft()
                local cached = panel.rowCache[row.sourceId]
                if not cached or not row.field then
                    return
                end
                pending[row.field] = pending[row.field] or {}
                for j = 1, #cached.rows do
                    local key = cached.rows[j].key
                    pending[row.field][key] = (key ~= row.key) or nil
                end
                pending.sources[row.sourceId] = nil
                log:FilterWindowChanged()
            end)
            only:SetPoint("RIGHT", row, "RIGHT", -2, 0)
            wireHover(row)
            panel.sideRows[i] = row
        end
        row:ClearAllPoints()
        row:SetPoint("TOPLEFT", panel.sideChild, "TOPLEFT", places[i][1], places[i][2])
        row.field = field
        row.key = rows[i].key
        row.sourceId = panel.sideId
        row.label:SetText(rows[i].label)
        local on = not hiddenMap[rows[i].key]
        row.check:SetChecked(on and not sourceOff)
        row:SetAlpha(sourceOff and 0.45 or 1)
        if on and not sourceOff then
            row.label:SetTextColor(1, 1, 1)
        else
            row.label:SetTextColor(0.55, 0.55, 0.55)
        end
        row:Show()
    end
    for i = #rows + 1, #panel.sideRows do
        panel.sideRows[i]:Hide()
    end
    local sideHeight = math.max(20, -y)
    panel.sideChild:SetHeight(sideHeight)
    local sideMax = math.max(0, sideHeight - (panel.side:GetHeight() or 0))
    local pos = panel.side:GetVerticalScroll() or 0
    if panel.sideShownId ~= panel.sideId then
        pos = 0
        panel.sideShownId = panel.sideId
    end
    if pos > sideMax then
        pos = sideMax
    end
    panel.side:SetVerticalScroll(pos)
end

function GQ.Log:RefreshFilterStatRow(row)
    local log = self
    local pending = log._statDraft
    local key = row.check.statKey
    if not pending or not key then
        return
    end
    local on = pending.checked[key] ~= false
    local cap = tonumber(pending.caps[key])
    local worn = log:WornStatTotals()[key] or 0
    if not on then
        row.label:SetTextColor(0.5, 0.5, 0.5)
    elseif cap and worn >= cap - 1e-6 then
        row.label:SetTextColor(1, 0.5, 0.2)
    elseif cap then
        row.label:SetTextColor(GOLD[1], GOLD[2], GOLD[3])
    else
        row.label:SetTextColor(1, 1, 1)
    end
end

function GQ.Log:RefreshFilterStats(panel)
    local log = self
    local statDraft = self._statDraft or self:CopyStatDraft()
    local order = statDraft.order or {}
    local cols = 4
    local colW = math.floor((panel.statChild:GetWidth() or 640) / cols)
    local statPos = panel.statScroll:GetVerticalScroll() or 0
    for i = 1, #order do
        local row = panel.statRows[i]
        if not row then
            row = CreateFrame("Frame", nil, panel.statChild)
            row:SetSize(colW, 20)
            local check = CreateFrame("CheckButton", nil, row, "UICheckButtonTemplate")
            check:SetSize(18, 18)
            check:SetPoint("LEFT", row, "LEFT", 0, 0)
            check.gqPadFilter = true
            local label = row:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
            label:SetPoint("LEFT", check, "RIGHT", 1, 0)
            label:SetWidth(colW - 70)
            label:SetJustifyH("LEFT")
            label:SetWordWrap(false)
            local box = CreateFrame("EditBox", nil, row, "InputBoxTemplate")
            box:SetSize(30, 16)
            box:SetPoint("RIGHT", row, "RIGHT", -16, 0)
            box:SetAutoFocus(false)
            box:SetMaxLetters(5)
            box:SetJustifyH("CENTER")
            box.gqPadFilter = true
            local percent = row:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
            percent:SetPoint("LEFT", box, "RIGHT", 2, 0)
            percent:SetText("%")
            percent:SetTextColor(0.7, 0.7, 0.7)
            row.check = check
            row.label = label
            row.box = box
            row.percent = percent
            check:SetScript("OnClick", function(self)
                local pending = log._statDraft
                if not pending or not self.statKey then
                    return
                end
                pending.checked[self.statKey] = self:GetChecked() and true or false
                local win = log.frame and log.frame.filterWindow
                if win then
                    win.dirty = true
                    win.applyBtn:Enable()
                end
                log:RefreshFilterStatRow(row)
            end)
            local function showBoxTip(self)
                local key = self.statKey
                GameTooltip:SetOwner(self, "ANCHOR_RIGHT")
                GameTooltip:SetText(row.label:GetText() or L["Stat filters"], GOLD[1], GOLD[2], GOLD[3])
                GQ.AddTooltipLine(GameTooltip, L["A cap hides hunts with this stat once your character stats reach the number. Leave it empty for no cap."], 1, 1, 1)
                local worn = key and log:WornStatTotals()[key] or 0
                GQ.AddTooltipLine(GameTooltip, string.format(L["Your character stats show %s now."], formatAmount(worn, key and GQ.Log.StatCapPercent[key])), 0.5, 0.85, 1)
                GameTooltip:Show()
            end
            box:SetScript("OnTextChanged", function(self, user)
                if not user then
                    return
                end
                local pending = log._statDraft
                if not pending or not self.statKey then
                    return
                end
                local text = self:GetText() or ""
                if text ~= "" and not text:match("^%d*%.?%d*$") then
                    self:SetText(text:match("^%d*%.?%d*") or "")
                    return
                end
                pending.caps[self.statKey] = tonumber(text)
                local win = log.frame and log.frame.filterWindow
                if win then
                    win.dirty = true
                    win.applyBtn:Enable()
                end
                log:RefreshFilterStatRow(row)
            end)
            box:SetScript("OnEnterPressed", function(self)
                self:ClearFocus()
            end)
            box:SetScript("OnEscapePressed", function(self)
                self:ClearFocus()
            end)
            box:SetScript("OnEnter", showBoxTip)
            box:SetScript("OnLeave", function()
                GameTooltip:Hide()
            end)
            panel.statRows[i] = row
        end
        local spec = order[i]
        local col = (i - 1) % cols
        local line = math.floor((i - 1) / cols)
        row:ClearAllPoints()
        row:SetPoint("TOPLEFT", panel.statChild, "TOPLEFT", col * colW, -line * 20)
        row.check.statKey = spec.key
        row.box.statKey = spec.key
        row.check:SetChecked(statDraft.checked[spec.key] ~= false)
        row.label:SetFontObject(GameFontHighlightSmall)
        row.label:SetText(L[spec.label] or spec.label)
        if GQ.FitCalmFont then
            GQ:FitCalmFont(row.label, colW - 72, 8)
        end
        local cap = statDraft.caps[spec.key]
        row.box:SetText(cap and formatAmount(cap) or "")
        if GQ.Log.StatCapPercent[spec.key] then
            row.percent:Show()
        else
            row.percent:Hide()
        end
        self:RefreshFilterStatRow(row)
        row:Show()
    end
    for i = #order + 1, #panel.statRows do
        panel.statRows[i]:Hide()
    end
    local statHeight = math.max(20, math.ceil(#order / cols) * 20)
    panel.statChild:SetHeight(statHeight)
    local statMax = math.max(0, statHeight - (panel.statScroll:GetHeight() or 0))
    if statPos > statMax then
        statPos = statMax
    end
    panel.statScroll:SetVerticalScroll(statPos)
end

function GQ.Log:RefreshFilterPlay(panel)
    local playDraft = self._playDraft or self:CopyPlayDraft()
    local offset = panel.playOffset or 0
    local order = playOrder()
    local maxOffset = math.max(0, #order - VISIBLE_STYLES)
    if offset > maxOffset then
        offset = maxOffset
        panel.playOffset = offset
    end
    panel.playPrev:SetEnabled(offset > 0)
    panel.playNext:SetEnabled(offset < maxOffset)
    local arrowW = panel.playPrev:GetWidth() or 26
    local stripW = panel.playStrip:GetWidth() or (WIN_W - PAD * 2)
    local slot = (stripW - arrowW * 2) / VISIBLE_STYLES
    local placeOf = {}
    for pos = 1, #order do
        placeOf[order[pos]] = pos
    end
    for i, card in ipairs(panel.playCards) do
        local pos = placeOf[i]
        local shown = pos and pos > offset and pos <= offset + VISIBLE_STYLES
        if shown then
            local place = pos - offset
            local centerX = arrowW + slot * (place - 0.5)
            card:ClearAllPoints()
            card:SetPoint("TOP", panel.playStrip, "TOPLEFT", centerX, -2)
            card.name:ClearAllPoints()
            card.name:SetPoint("TOP", card, "BOTTOM", 0, -3)
            card.name:SetWidth(slot - 6)
            local on = playDraft[card.row.key] and true or false
            if on then
                card:SetBackdropBorderColor(1, 0.82, 0.2, 1)
                card.icon:SetDesaturated(false)
                card.icon:SetAlpha(1)
                card.badge:Show()
                card.name:SetTextColor(GOLD[1], GOLD[2], GOLD[3])
            else
                card:SetBackdropBorderColor(0.35, 0.32, 0.26, 1)
                card.icon:SetDesaturated(true)
                card.icon:SetAlpha(0.75)
                card.badge:Hide()
                card.name:SetTextColor(0.7, 0.7, 0.7)
            end
            card:Show()
            card.name:Show()
        else
            card:Hide()
            card.name:Hide()
        end
    end
end

function GQ.Log:RefreshFilterWindow()
    local panel = self.frame and self.frame.filterWindow
    if not panel or not panel:IsShown() then
        return
    end
    local draft = self._filterDraft or self:CopyFilterDraft()
    draft.sources = draft.sources or {}
    if not panel.rowCache then
        panel.rowCache = {}
        for id in pairs(SIDE_IDS) do
            local field, rows, split = sideRows(self, id)
            panel.rowCache[id] = { field = field, rows = rows or {}, split = split }
        end
    end
    self:RefreshFilterSources(panel, draft)
    self:RefreshFilterSide(panel, draft)
    self:RefreshFilterStats(panel)
    self:RefreshFilterPlay(panel)
    panel.applyBtn:SetEnabled(panel.dirty and true or false)
end

function GQ.Log:ToggleFilterWindow()
    local frame = self.frame
    if not frame then
        return
    end
    local panel = self:EnsureFilterWindow()
    if not panel then
        return
    end
    if panel:IsShown() then
        panel:Hide()
        return
    end
    self:CopyFilterDraft()
    self:CopyStatDraft()
    self:CopyPlayDraft()
    self._wornStatTotals = nil
    panel.rowCache = nil
    panel.dirty = false
    panel.playOffset = 0
    if not SIDE_IDS[panel.sideId] then
        panel.sideId = "boss_drop"
    end
    panel:Show()
    self:RefreshFilterWindow()
end
