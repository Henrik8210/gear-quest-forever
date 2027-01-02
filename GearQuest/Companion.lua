local ADDON_NAME, GQ = ...
local L = GQ.L

GQ.Companion = GQ.Companion or {}
local Companion = GQ.Companion

local TOP_N = 5
local TOP5 = 5
local LEFT_W = 248
local MODE_H = 32
local MODE_GAP = 4
local ROW_H = 58
local ROW_GAP = 4
local RIGHT_W = 464
local TEXT_LEFT = 52
-- Room for the toggle label, left of the spec picker on the same row.
local TOGGLE_ROOM = 470
local SWITCH_W = 36
local SWITCH_H = 18
local SWITCH_KNOB = 12
local SWITCH_INSET = 3
local SWITCH_GAP = 8
-- Only the switch turns grey. The label sits on the background art and stays gold.
local SWITCH_COLORS = {
    off = { edge = { 0.50, 0.50, 0.50 }, fill = { 0.30, 0.30, 0.30 }, knob = { 0.78, 0.78, 0.78 } },
    on = { edge = { 0.88, 0.62, 0.36 }, fill = { 0.64, 0.37, 0.16 }, knob = { 1, 0.92, 0.78 } },
}
local MIN_TEXT_SCALE = 0.8
local DEFAULT_AHEAD = 5
local WORN_WAIT = 8
local HONOR_CURRENCY = 1792
local UNDERMINE_REAL = 3469
local FRAME_MS = 8
local INTRO_DELAY = 5
local INTRO_FADE = 0.6
local GOLD = { 1, 0.82, 0 }
local GREY = { 0.62, 0.62, 0.62 }

Companion.MODES = {
    {
        id = "now",
        label = "Best hunts right now",
        hint = "The five hunts that stay in the top 5 of their slot the longest.",
        icon = "Interface\\Icons\\INV_Misc_PocketWatch_01",
    },
    {
        id = "until",
        label = "Best hunts until a level",
        hint = "Type the level you want these hunts to stay relevant until. Each row names the source.",
        icon = "Interface\\Icons\\INV_Misc_Note_01",
    },
    {
        id = "quest",
        label = "Best quest reward hunts",
        hint = "Quest rewards you can pick up now. Each row names the quest that rewards the item.",
        icon = "Interface\\GossipFrame\\AvailableQuestIcon",
    },
    {
        id = "dungeon",
        label = "Best dungeon and raid hunts",
        hint = "Dungeon and raid hunts you can wear now.",
        icon = "Interface\\TargetingFrame\\UI-RaidTargetingIcon_8",
    },
    {
        id = "invest",
        label = "Best investment hunts",
        hint = "Vendor hunts you can buy right now, longest lasting first. Type a gold, silver, and copper cap and click Apply to keep only hunts at or under that cost. Leave the cost at 0 to see every hunt you can buy. With Auctionator, bind-on-equip hunts also use the auction house price.",
        icon = "Interface\\Icons\\INV_Misc_Coin_01",
    },
}

local function ModeLabel(id)
    if id == "until" then
        return L["Best hunts until a level"]
    end
    if id == "quest" then
        return L["Best quest reward hunts"]
    end
    if id == "dungeon" then
        return L["Best dungeon and raid hunts"]
    end
    if id == "invest" then
        return L["Best investment hunts"]
    end
    return L["Best hunts right now"]
end

local function ModeHint(id)
    if id == "until" then
        return L["Type the level you want these hunts to stay relevant until, then click Apply. Each row names the source."]
    end
    if id == "quest" then
        return L["Quest rewards you can pick up now. Each row names the quest that rewards the item."]
    end
    if id == "dungeon" then
        return L["Dungeon and raid hunts you can wear now."]
    end
    if id == "invest" then
        return L["Vendor hunts you can buy right now, longest lasting first. Type a gold, silver, and copper cap and click Apply to keep only hunts at or under that cost. Leave the cost at 0 to see every hunt you can buy. With Auctionator, bind-on-equip hunts also use the auction house price."]
    end
    return L["The five hunts that stay in the top 5 of their slot the longest."]
end

local function EffectiveLevel()
    return (GQ.GetEffectiveLevel and GQ:GetEffectiveLevel()) or 1
end

local function SourceOf(entry)
    local src = entry and entry.sourceType or ""
    if GQ.NormalizeSourceType then
        return GQ:NormalizeSourceType(src)
    end
    return src
end

-- Companion never lists a hunt whose source is still Unsourced.
-- An empty source is labeled Unsourced the same way as the hunt list.
local function IsUnsourced(entry)
    local src = SourceOf(entry)
    return src == "unsourced" or src == ""
end

local function FactReq(entry)
    local fact = entry and entry.itemId and GQ.Data and GQ.Data.GetItemFact and GQ.Data:GetItemFact(entry.itemId)
    local req = fact and fact.reqLevel
    if type(req) == "number" then
        return req
    end
    return 1
end

local function AuditTip(itemId)
    local audit = itemId and GQ.Data and GQ.Data.GetForeverAudit and GQ.Data:GetForeverAudit(itemId)
    return audit and audit.tip or ""
end

local function IsBindOnEquip(itemId)
    local tip = AuditTip(itemId)
    if tip:find("Binds when equipped", 1, true) then
        return true
    end
    if tip:find("Binds when picked up", 1, true) or tip:find("Quest Item", 1, true) then
        return false
    end
    -- A stored Forever tip with no bind line is a bind-on-equip piece.
    return tip ~= ""
end

local function CoinText(copper)
    if type(copper) ~= "number" then
        return ""
    end
    if GetCoinTextureString then
        return GetCoinTextureString(copper)
    end
    if C_CurrencyInfo and C_CurrencyInfo.GetCoinTextureString then
        return C_CurrencyInfo.GetCoinTextureString(copper)
    end
    local gold = math.floor(copper / 10000)
    return tostring(gold) .. "g"
end

local function ItemIcon(itemId)
    if GQ.Equip and GQ.Equip.GetItemIconTexture then
        local tex = GQ.Equip:GetItemIconTexture(itemId)
        if tex then
            return tex
        end
    end
    if C_Item and C_Item.GetItemIconByID then
        return C_Item.GetItemIconByID(itemId)
    end
    if GetItemIcon then
        return GetItemIcon(itemId)
    end
    return "Interface\\Icons\\INV_Misc_QuestionMark"
end

local function QualityColor(itemId)
    local quality = GQ.Data and GQ.Data.GetItemQualityForDisplay and GQ.Data:GetItemQualityForDisplay(itemId) or 1
    local row = ITEM_QUALITY_COLORS and ITEM_QUALITY_COLORS[quality or 1]
    if row then
        return row.r, row.g, row.b
    end
    return 1, 1, 1
end

local function SlotName(entry)
    if not entry or not entry.slot or not GQ.Data then
        return nil
    end
    return GQ.Data:NormalizeSlotName(entry.slot)
end

local function EntryKey(entry)
    if GQ.Data and GQ.Data.EntryListKey then
        return GQ.Data:EntryListKey(entry)
    end
    return entry and tostring(entry.itemId)
end

local function Simulating()
    return GQ.IsPreviewEnabled and GQ:IsPreviewEnabled() and true or false
end

local function UI()
    GearQuestForeverDB = GearQuestForeverDB or {}
    GearQuestForeverDB.ui = GearQuestForeverDB.ui or {}
    return GearQuestForeverDB.ui
end

local function CharDB()
    GearQuestForeverCharDB = GearQuestForeverCharDB or {}
    return GearQuestForeverCharDB
end

local function After(delay, fn)
    if C_Timer and C_Timer.After then
        C_Timer.After(delay, fn)
        return true
    end
    return false
end

local function PageOpen()
    local frame = GQ.Log and GQ.Log.frame
    return (frame and frame:IsShown() and Companion.page and Companion.page:IsShown()) and true or false
end

local function IsWeapon(entry)
    return (GQ.Data and GQ.Data.EntryIsDamagingWeapon and GQ.Data:EntryIsDamagingWeapon(entry)) and true or false
end

local function Quiet(fn, ...)
    local equip = GQ.Equip
    if equip and equip.WithoutItemPrime then
        return equip:WithoutItemPrime(fn, ...)
    end
    return fn(...)
end

-- Saved filter tables as one string, so a changed box is a new list.
local function Serialize(value, depth)
    if type(value) ~= "table" then
        return tostring(value)
    end
    if (depth or 0) > 3 then
        return "{}"
    end
    local parts = {}
    for k, v in pairs(value) do
        parts[#parts + 1] = tostring(k) .. "=" .. Serialize(v, (depth or 0) + 1)
    end
    table.sort(parts)
    return "{" .. table.concat(parts, ",") .. "}"
end

local function AnyValue(map, wanted, skip)
    if type(map) ~= "table" then
        return false
    end
    for k, v in pairs(map) do
        if k ~= skip and (v and true or false) == wanted then
            return true
        end
    end
    return false
end

-- The green number on the row. A missing arrow falls back to the raw gap.
local function UpgradeSize(row)
    if row and type(row.arrow) == "number" then
        return row.arrow
    end
    return (row and row.delta) or 0
end

local function HuntOpen(entry, slotName)
    local log = GQ.Log
    if not entry or not log then
        return false
    end
    -- The hunt list reads worn and bagged items from one set built on a bag
    -- change. Walking the bags once per candidate is the hitch on that list.
    if log.EntryHiddenFromActiveFast then
        return not log:EntryHiddenFromActiveFast(entry, slotName)
    end
    if log.IsHuntRemoved and log:IsHuntRemoved(entry) then
        return false
    end
    if entry.id and log.IsEntryObtained and log:IsEntryObtained(entry.id) then
        return false
    end
    if entry.itemId and log.IsItemIdObtained and log:IsItemIdObtained(entry.itemId) then
        return false
    end
    return true
end

-- "Right now" and "until a level" read the same candidates.
local function GroupOf(mode)
    if mode == "until" then
        return "now"
    end
    return mode
end

function Companion:Mode()
    local ui = UI()
    local mode = ui.companionMode or "now"
    if mode == "cheap" then
        mode = "invest"
        ui.companionMode = mode
    end
    for i = 1, #self.MODES do
        if self.MODES[i].id == mode then
            return mode
        end
    end
    return "now"
end

function Companion:SetMode(mode)
    UI().companionMode = mode or "now"
    self._failedKey = nil
    self:ResetInputs()
    self:Refresh()
end

-- Off until the player turns it on. Saved on the account, like the source filter.
function Companion:FiltersEnabled()
    return UI().companionFilters and true or false
end

function Companion:SetFiltersEnabled(on)
    UI().companionFilters = on and true or nil
    self._failedKey = nil
    self:Refresh()
end

-- Simulation keeps its own target for the session, so the character's
-- saved target is still there when simulation is turned off.
local function TargetStore()
    if Simulating() then
        Companion._simTarget = Companion._simTarget or {}
        return Companion._simTarget
    end
    return CharDB()
end

function Companion:TargetLevel()
    local level = tonumber(TargetStore().companionTarget)
    local now = EffectiveLevel()
    if not level or level < now then
        -- Five levels ahead, or as far as the longest hunt lasts.
        level = now + DEFAULT_AHEAD
        local most = self:MaxLast()
        if most and most < level then
            level = math.max(now, most)
        end
    end
    if level > 60 then
        level = 60
    end
    return math.floor(level)
end

function Companion:SetTargetLevel(level)
    local db = TargetStore()
    local n = tonumber(level)
    if not n then
        db.companionTarget = nil
        return
    end
    n = math.max(EffectiveLevel(), math.min(60, math.floor(n)))
    db.companionTarget = n
end

function Companion:InputBoxes()
    local page = self.page
    if not page or not page.untilBox then
        return {}
    end
    return { page.untilBox, page.goldBox, page.silverBox, page.copperBox }
end

-- Put the applied numbers back. Escape and leaving the view drop a draft.
function Companion:ResetInputs()
    local page = self.page
    if not page or not page.untilBox then
        return
    end
    self._draft = nil
    for _, box in ipairs(self:InputBoxes()) do
        box:ClearFocus()
    end
    self:PaintInputs()
end

function Companion:PaintInputs()
    local page = self.page
    if not page or not page.untilBox or self._draft then
        return
    end
    for _, box in ipairs(self:InputBoxes()) do
        if box:HasFocus() then
            return
        end
    end
    local gold, silver, copper = self:CapParts()
    page.untilBox:SetText(tostring(self:TargetLevel()))
    page.goldBox:SetText(tostring(gold))
    page.silverBox:SetText(tostring(silver))
    page.copperBox:SetText(tostring(copper))
end

function Companion:ApplyInputs()
    local page = self.page
    if not page then
        return
    end
    local mode = self:Mode()
    if mode == "until" and page.untilBox then
        self:SetTargetLevel(page.untilBox:GetText())
    elseif mode == "invest" and page.goldBox then
        self:SetCopperCap(page.goldBox:GetText(), page.silverBox:GetText(), page.copperBox:GetText())
    end
    self._failedKey = nil
    self:ResetInputs()
    self:Refresh()
end

function Companion:CopperCap()
    local db = CharDB()
    local copper = tonumber(db.companionCopper)
    if copper and copper >= 0 then
        return math.floor(copper)
    end
    local gold = tonumber(db.companionGold)
    if gold and gold > 0 then
        return math.floor(gold) * 10000
    end
    return 0
end

function Companion:SetCopperCap(gold, silver, copper)
    local db = CharDB()
    local g = math.max(0, math.floor(tonumber(gold) or 0))
    local s = math.max(0, math.floor(tonumber(silver) or 0))
    local c = math.max(0, math.floor(tonumber(copper) or 0))
    db.companionCopper = (g * 10000) + (s * 100) + c
    db.companionGold = g
end

function Companion:CapParts()
    local copper = self:CopperCap()
    local gold = math.floor(copper / 10000)
    local silver = math.floor((copper % 10000) / 100)
    return gold, silver, copper % 100
end

function Companion:AuctionReady()
    return GQ.Orders and GQ.Orders.FullScanTime and GQ.Orders:FullScanTime()
        and GQ.Orders.UnitPrice
end

-- The price of this roll. With no price for the roll, the second answer
-- says the number is the cheapest roll of that item.
function Companion:ItemPrice(itemId, suffix)
    if not self:AuctionReady() then
        return nil
    end
    local orders = GQ.Orders
    if type(suffix) == "string" and suffix ~= "" then
        local price = orders.SuffixPrice and orders:SuffixPrice(itemId, suffix)
        if price then
            return price, false
        end
        return orders:UnitPrice(itemId), true
    end
    return orders:UnitPrice(itemId), false
end

local function CostRow(entry)
    local data = GQ.Data
    local row = data and data.vendorCost and entry and entry.itemId and data.vendorCost[entry.itemId]
    return type(row) == "table" and row or nil
end

function Companion:VendorCopper(entry)
    local row = CostRow(entry)
    if not row then
        return nil
    end
    local data = GQ.Data
    local copper = tonumber(row.copper)
    if type(row.sellers) == "table" and data.NearestCoordinateSpot then
        local spot = data:NearestCoordinateSpot(entry.itemId)
        local npc = spot and spot.npc
        if type(npc) == "string" and row.sellers[npc] then
            copper = tonumber(row.sellers[npc]) or copper
        end
    end
    if copper and copper > 0 then
        return copper
    end
    return nil
end

local function CurrencyCount(id)
    if C_CurrencyInfo and C_CurrencyInfo.GetCurrencyInfo then
        local ok, info = pcall(C_CurrencyInfo.GetCurrencyInfo, id)
        if ok and type(info) == "table" and type(info.quantity) == "number" then
            return info.quantity
        end
    end
    return nil
end

local function PlayerHonor()
    local have = CurrencyCount(HONOR_CURRENCY)
    if have then
        return have
    end
    if type(GetHonorCurrency) == "function" then
        local ok, amount = pcall(GetHonorCurrency)
        if ok and type(amount) == "number" then
            return amount
        end
    end
    return nil
end

local function ItemCount(itemId, bank)
    local getCount = (C_Item and C_Item.GetItemCount) or GetItemCount
    if not itemId or not getCount then
        return nil
    end
    local ok, count = pcall(getCount, itemId, bank)
    return ok and tonumber(count) or nil
end

local function TokenCount(tokenId)
    tokenId = tonumber(tokenId)
    if not tokenId then
        return nil
    end
    if tokenId == UNDERMINE_REAL then
        return CurrencyCount(tokenId)
    end
    return ItemCount(tokenId)
end

local function PlayerMoney()
    return GetMoney and GetMoney() or 0
end

-- Reputation, the profession skill to wear it, and the PvP rank.
function Companion:WearBlocked(entry)
    local log, data = GQ.Log, GQ.Data
    if log and log.EntryBlockedToday and log:EntryBlockedToday(entry) then
        return true
    end
    if log and log.ProfessionWearSkill and log.PlayerProfessionRanks then
        local memo = self._wearMemo or {}
        self._wearMemo = memo
        local wear = memo[entry.itemId]
        if wear == nil then
            local prof, need = log:ProfessionWearSkill(entry)
            wear = (prof and need) and { prof, need } or false
            memo[entry.itemId] = wear
        end
        if wear then
            local prof = log.EnglishProfession and log:EnglishProfession(wear[1]) or wear[1]
            if ((log:PlayerProfessionRanks() or {})[prof] or 0) < wear[2] then
                return true
            end
        end
    end
    local fact = data and data.GetItemFact and entry.itemId and data:GetItemFact(entry.itemId)
    local pvpRank = fact and fact.pvpRank
    if (type(pvpRank) ~= "string" or pvpRank == "") and data and data.PvpRankLabel and SourceOf(entry) == "vendor" then
        local name = entry.name or (fact and fact.name)
        if not (data.RarePvpSetBoughtWithHonor and data:RarePvpSetBoughtWithHonor(name)) then
            pvpRank = data:PvpRankLabel(name)
        end
    end
    if type(pvpRank) == "string" and pvpRank ~= "" and log and log.PlayerPvpRank then
        local need = tonumber(pvpRank:match("%(Rank (%d+)%)$"))
        local have = log:PlayerPvpRank()
        if need and type(have) == "number" and have < need then
            return true
        end
    end
    return false
end

-- A vendor hunt needs a stored price this character can pay. A balance the
-- client does not report counts as not enough.
function Companion:VendorBuyableNow(entry)
    if SourceOf(entry) ~= "vendor" then
        return false
    end
    local cost = CostRow(entry)
    if not cost then
        return false
    end
    local priced = false
    local copper = self:VendorCopper(entry)
    if copper then
        priced = true
        if PlayerMoney() < copper then
            return false
        end
    end
    local honor = tonumber(cost.honor)
    if honor and honor > 0 then
        priced = true
        local have = PlayerHonor()
        if not have or have < honor then
            return false
        end
    end
    if type(cost.tokens) == "table" then
        for i = 1, #cost.tokens do
            local token = cost.tokens[i]
            local need = token and tonumber(token[1])
            if need and need > 0 then
                priced = true
                local have = TokenCount(token[3])
                if not have or have < need then
                    return false
                end
            end
        end
    end
    if not priced or self:WearBlocked(entry) then
        return false
    end
    -- A Premier epic is a seal used on the blue piece.
    local seal = GQ.Data.sealUpgrade and GQ.Data.sealUpgrade[entry.itemId]
    if type(seal) == "table" and seal[1] and (ItemCount(seal[1], true) or 0) < 1 then
        local worn = false
        if IsEquippedItem then
            local ok, on = pcall(IsEquippedItem, seal[1])
            worn = ok and on and true or false
        end
        if not worn then
            return false
        end
    end
    return true
end

-- Returns the coin price (0 for honor and tokens), "vendor" or "ah", and
-- whether that auction price is for any roll.
function Companion:InvestOffer(entry)
    local cap = self:CopperCap()
    local function affordable(price)
        return price and price <= PlayerMoney() and (cap <= 0 or price <= cap)
    end
    local vendorPrice
    if self:VendorBuyableNow(entry) then
        vendorPrice = self:VendorCopper(entry) or 0
        -- A typed coin cap is a shopping budget, so honor and token gear wait
        -- for a cap of 0.
        if cap > 0 and (vendorPrice > cap or vendorPrice == 0) then
            vendorPrice = nil
        end
    end
    local ahPrice, anyRoll
    if self:AuctionReady() and IsBindOnEquip(entry.itemId) then
        ahPrice, anyRoll = self:ItemPrice(entry.itemId, entry.suffix)
        if ahPrice and (not affordable(ahPrice) or self:WearBlocked(entry)) then
            ahPrice = nil
        end
    end
    if vendorPrice and ahPrice and ahPrice < vendorPrice then
        return ahPrice, "ah", anyRoll
    end
    if vendorPrice then
        return vendorPrice, "vendor", false
    end
    if ahPrice then
        return ahPrice, "ah", anyRoll
    end
    return nil
end

function Companion:PriceText(pick)
    local parts = {}
    if pick.price and pick.price > 0 then
        parts[1] = CoinText(pick.price)
    end
    local cost = pick.buyKind == "vendor" and CostRow(pick.entry)
    if cost then
        local function add(count, texture)
            parts[#parts + 1] = tostring(math.floor(count)) .. "|T" .. texture .. ":0:0:2:0|t"
        end
        local honor = tonumber(cost.honor)
        if honor and honor > 0 then
            local horde = GQ.GetEffectiveFaction and GQ:GetEffectiveFaction() == "Horde"
            add(honor, horde and "Interface\\PVPFrame\\PVP-Currency-Horde" or "Interface\\PVPFrame\\PVP-Currency-Alliance")
        end
        for i = 1, type(cost.tokens) == "table" and #cost.tokens or 0 do
            local token = cost.tokens[i]
            local count = token and tonumber(token[1])
            if count and count > 0 and type(token[2]) == "string" then
                add(count, "Interface\\Icons\\" .. token[2])
            end
        end
    end
    return table.concat(parts, " ")
end

-- The quest is done and nothing else hands this reward out.
function Companion:QuestGone(entry)
    local data = GQ.Data
    if SourceOf(entry) ~= "quest_reward" or Simulating() or not data.QuestRewardClosed then
        return false
    end
    if not data:QuestRewardClosed(entry) then
        return false
    end
    if data.RebuyVendors and data:RebuyVendors(entry) then
        return false
    end
    local bind = GQ.Equip and GQ.Equip.GetItemBindType and GQ.Equip:GetItemBindType(entry.itemId)
    if bind == nil then
        return not IsBindOnEquip(entry.itemId)
    end
    return not (data.QuestRewardStillOffered and data:QuestRewardStillOffered(entry))
end

-- One list offers one choice from a quest.
function Companion:QuestChoiceKey(entry)
    local data = GQ.Data
    if SourceOf(entry) ~= "quest_reward" or type(entry.questName) ~= "string" or entry.questName == "" then
        return nil
    end
    if data.QuestGaveAllRewards and data.QuestGaveAllRewards[entry.itemId] then
        return nil
    end
    if data.RebuyVendors and data:RebuyVendors(entry) then
        return nil
    end
    local title = data.QuestTitleKey and data:QuestTitleKey(entry.questName) or entry.questName
    return title and ("t" .. title) or nil
end

function Companion:IsDungeonHunt(entry)
    local src = SourceOf(entry)
    if src == "vendor" then
        return false
    end
    local log = GQ.Log
    if log and log.EntryRequiresInstance then
        return log:EntryRequiresInstance(entry) and true or false
    end
    return src == "boss_drop" or src == "raid_trash"
end

function Companion:DungeonOf(entry)
    local data, log = GQ.Data, GQ.Log
    if SourceOf(entry) == "quest_reward" then
        local placed = data.instanceRewardDungeon and data.instanceRewardDungeon[entry.itemId]
        if placed then
            return placed
        end
        local known = log and log.DungeonFilterSet and log:DungeonFilterSet()
        if known and entry.zone and known[entry.zone] then
            return entry.zone
        end
        return nil
    end
    local dungeon = log and log.BossDungeonKey and log:BossDungeonKey(entry)
    if dungeon and dungeon ~= "" and dungeon ~= "Other" then
        return dungeon
    end
    return nil
end

-- Which Log filters narrow the list right now. Nil while the box is off.
function Companion:FilterState()
    local log = GQ.Log
    if not log or not self:FiltersEnabled() then
        return nil
    end
    local state = { parts = {} }
    local function note(name, value)
        state.parts[#state.parts + 1] = name .. Serialize(value)
    end
    local sources = { "GetHiddenSources", "GetHiddenProfessions", "GetHiddenDungeons",
        "GetHiddenTrashDungeons", "GetHiddenVendors", "GetHiddenQuests" }
    for i = 1, #sources do
        local getter = log[sources[i]]
        local map = getter and getter(log)
        if AnyValue(map, true, "unsourced") then
            state.source = true
            note(sources[i], map)
        end
    end
    if log.PlayStyleActive and log:PlayStyleActive() then
        state.play = true
        state.buy = log.BuyItEnabled and log:BuyItEnabled() or false
        state.guide = log.OnlyGuideGearEnabled and log:OnlyGuideGearEnabled() or false
        state.watch = (log.PlayStyleWatchesProfessions and log:PlayStyleWatchesProfessions()) and true or false
        note("play", log.GetActiveListCacheContextKey and log:GetActiveListCacheContextKey() or "")
        if state.watch then
            note("rep", log.PlayerFactionStandings and log:PlayerFactionStandings() or "")
            note("prof", log.PlayerProfessionRanks and log:PlayerProfessionRanks() or "")
        end
        note("guide", state.guide)
    end
    if log.ArmorFilterRecord and (not log.ArmorTypesOffered or log:ArmorTypesOffered()) then
        local rec = log:ArmorFilterRecord()
        if AnyValue(rec, false) then
            state.armor = true
            note("armor", rec)
        end
    end
    local statOff = log.StatFilterAnyOff and log:StatFilterAnyOff()
    local caps = log.StatCapAny and log:StatCapAny() and log.StatCapSignature and log:StatCapSignature() or ""
    if statOff or caps ~= "" then
        state.stat = true
        note("stat", statOff and log:StatFilterRecord() or "")
        note("caps", caps)
    end
    if log.HideLowerRanksEnabled and log:HideLowerRanksEnabled() then
        state.lower = true
        note("lower", true)
    end
    state.narrowed = (state.source or state.play or state.armor or state.stat) and true or false
    state.key = "F" .. table.concat(state.parts, ";")
    return state
end

function Companion:PassesFilters(entry, slotName, level, state)
    if not state or not state.narrowed then
        return true
    end
    local log = GQ.Log
    if state.source and not log:EntrySourceAllowed(entry) then
        return false
    end
    if state.play then
        if not log:EntryMatchesPlayStyle(entry, level) then
            return false
        end
        -- Buy it keeps a piece the client has not loaded. The stored tooltip knows.
        local src = SourceOf(entry)
        if state.buy and src ~= "vendor" and src ~= "auction_house" and AuditTip(entry.itemId) ~= "" and not IsBindOnEquip(entry.itemId) then
            return false
        end
    end
    if state.armor and not log:ArmorPassesFilter(entry, slotName) then
        return false
    end
    if state.stat and not log:StatPassesFilter(entry) then
        return false
    end
    return true
end

-- The Weapons and Ranged filters always apply. They are how a spec fights.
function Companion:WeaponFilterKey()
    local log = GQ.Log
    return log and log.WeaponFilterRecord and Serialize(log:WeaponFilterRecord()) or ""
end

-- Whether a hand is on. A hand with no weapon at this level is read from
-- the saved box or the spec's default, for the later levels.
function Companion:WeaponStyleOn(style)
    local log, data = GQ.Log, GQ.Data
    if not log or not log.WeaponStyleEnabled then
        return true
    end
    local available = log.WeaponStylesAvailable and log:WeaponStylesAvailable() or { style }
    for i = 1, #available do
        if available[i] == style then
            return log:WeaponStyleEnabled(style) and true or false
        end
    end
    if data.UsesTwoHandOnlyWeapons and data:UsesTwoHandOnlyWeapons() then
        return style == "two"
    end
    if style == "two" and data.UsesOneHandAndShield and data:UsesOneHandAndShield() then
        return false
    end
    if style == "off" and not (data.CanDualWield and data:CanDualWield()) then
        return false
    end
    local rec = log.WeaponFilterRecord and log:WeaponFilterRecord() or {}
    if rec.styles and rec.styles[style] ~= nil then
        return rec.styles[style] and true or false
    end
    if rec.styles and rec.styles.one ~= nil and rec.styles.main == nil and rec.styles.off == nil and style ~= "two" then
        return rec.styles.one and true or false
    end
    if data.UsesBothWeaponStyles and data:UsesBothWeaponStyles() then
        return true
    end
    local want = rec.style
    if want ~= "two" and want ~= "one" then
        want = data.DefaultWeaponStyle and data:DefaultWeaponStyle() or "two"
    end
    return (want == "two") == (style == "two")
end

function Companion:WeaponFitsHand(entry, slotName, ctx)
    local data, log = GQ.Data, GQ.Log
    local style
    if slotName == "SecondaryHand" then
        style = "off"
    elseif data:EntryIsTwoHand(entry) then
        style = "two"
    else
        style = "main"
    end
    if not ctx.styles[style] or not data:WeaponCanEquipHand(entry, style) then
        return false
    end
    return not log.WeaponTypeAllowed or log:WeaponTypeAllowed(entry, style) and true or false
end

local function DualWields(level)
    local data = GQ.Data
    if data.DualWieldReady then
        return data:DualWieldReady(level) and true or false
    end
    return data.CanDualWield and data:CanDualWield() and true or false
end

-- True when this slot is filled from the merged weapon list.
local function WeaponSlot(slotName)
    if slotName == "MainHand" then
        return true
    end
    return slotName == "SecondaryHand" and GQ.Data.CanDualWield and GQ.Data:CanDualWield() and true or false
end

function Companion:IdentityKey()
    local data = GQ.Data or {}
    return table.concat({
        tostring(EffectiveLevel()),
        tostring(GQ.GetEffectiveClass and GQ:GetEffectiveClass() or ""),
        tostring(GQ.GetEffectiveFaction and GQ:GetEffectiveFaction() or ""),
        tostring(GQ.GetEffectiveSpec and GQ:GetEffectiveSpec() or ""),
        Simulating() and "sim" or "play",
        tostring(data._entryGeneration or 0),
        tostring(data._indexGeneration or 0),
    }, ":")
end

-- Everything the top 5 of a later level depends on.
function Companion:RankContextKey(state)
    if state == nil then
        state = self:FilterState()
    end
    local guide = GQ.Log and GQ.Log.OnlyGuideGearEnabled and GQ.Log:OnlyGuideGearEnabled()
    return table.concat({ self:IdentityKey(), self:WeaponFilterKey(), state and state.key or "", guide and "g" or "" }, "#")
end

-- Drop every stored answer from another spec, class, faction, or filter.
function Companion:RankContext()
    local state = self:FilterState()
    local key = self:RankContextKey(state or false)
    if self._rankCtx and self._rankCtx.key == key then
        return self._rankCtx
    end
    local ctx = { key = key, filters = state or nil, styles = {}, top5 = {}, lists = {}, weapons = {} }
    -- The Log only drops its cached weapon style when the Log page repaints.
    -- A spec switch on this page would otherwise keep the old spec's style.
    if GQ.Log and GQ.Log.ClearWeaponFilterCache then
        GQ.Log:ClearWeaponFilterCache()
    end
    for _, style in ipairs({ "two", "main", "off" }) do
        ctx.styles[style] = self:WeaponStyleOn(style)
    end
    self._rankCtx = ctx
    self._pickCache = {}
    self:ReleaseProbes()
    return ctx
end

function Companion:ReleaseProbes()
    if self._rankCtx then
        self._rankCtx.weapons = {}
    end
    if GQ.Data then
        GQ.Data._catalogProbe = nil
    end
end

-- One level's rows for this slot, spec, and faction. Longevity asks for each
-- later level on its own. The full band list materializes every stored row
-- for the slot, and that first walk is the hitch on the first companion list.
function Companion:SlotPoolAtLevel(slotName, level)
    local data, equip = GQ.Data, GQ.Equip
    local pool = {}
    if not data or not (data.GetClassSlotEntryListAtLevel or data.GetClassSlotEntryList) then
        return pool
    end
    local grace = (equip and equip.LEVEL_GRACE) or 0
    local classFile, faction = GQ:GetEffectiveClass(), GQ:GetEffectiveFaction()
    Quiet(function()
        for _, slotKey in ipairs(data:GetCandidateSlotKeys(slotName) or { slotName }) do
            local list
            if data.GetClassSlotEntryListAtLevel then
                list = data:GetClassSlotEntryListAtLevel(slotKey, level)
            else
                list = data:GetClassSlotEntryList(slotKey, true)
            end
            for _, entry in ipairs(list or {}) do
                if entry and entry.id
                    and level >= (entry.minLevel or 1) and level <= ((entry.maxLevel or level) + grace)
                    and data:ShouldShowEntry(entry)
                    and (not entry.classes or entry.classes[classFile])
                    and (not entry.factions or entry.factions[faction])
                    and (not equip or not equip.EntryMatchesSpec or equip:EntryMatchesSpec(entry))
                    and (not equip or not equip.EntryArmorIsWearable or equip:EntryArmorIsWearable(entry, slotName, level))
                    and not (data.DropsTwoHandWeapon and data:DropsTwoHandWeapon(entry))
                    and not (data.DropsNonDagger and data:DropsNonDagger(entry))
                    and not IsUnsourced(entry) then
                    local req = FactReq(entry)
                    if not (req > 1 and req > level) then
                        pool[#pool + 1] = entry
                    end
                end
            end
        end
    end)
    local activeMin, activeMax = data:SelectActiveBand(pool, level)
    local ranked = {}
    for i = 1, #pool do
        local entry = pool[i]
        local keep = false
        if entry.foreverDelta then
            keep = level <= (entry.maxLevel or level)
        elseif activeMin and (entry.minLevel or 1) == activeMin then
            keep = (not activeMax) or (entry.maxLevel or activeMax) == activeMax
        end
        if keep then
            ranked[#ranked + 1] = entry
        end
    end
    return ranked
end

local function UniqueByName(list)
    local out, seen = {}, {}
    local data = GQ.Data
    for i = 1, #list do
        local entry = list[i]
        local name = data.GetEntryDisplayName and data:GetEntryDisplayName(entry) or tostring(entry.itemId)
        if name == "" or not seen[name] then
            seen[name] = true
            out[#out + 1] = entry
        end
    end
    return out
end

-- The merged weapon list at a later level, in the order the Log uses.
function Companion:WeaponsAtLevel(level, ctx)
    if ctx.weapons[level] then
        return ctx.weapons[level]
    end
    local data = GQ.Data
    local pool, held = {}, {}
    for _, entry in ipairs(self:SlotPoolAtLevel("MainHand", level)) do
        if IsWeapon(entry) and not entry.healOnly then
            pool[#pool + 1] = entry
        end
    end
    for _, entry in ipairs(self:SlotPoolAtLevel("SecondaryHand", level)) do
        if not entry.healOnly then
            if IsWeapon(entry) then
                pool[#pool + 1] = entry
                if not data:EntryIsTwoHand(entry) then
                    held[#held + 1] = entry
                end
            else
                held[#held + 1] = entry
            end
        end
    end
    pool = data:DeduplicateEntriesByItem(pool) or pool
    local hunter = GQ:GetEffectiveClass() == "HUNTER" and DualWields(level)
    local caster = data.PairsWeaponWithOffHand and data:PairsWeaponWithOffHand()
    local scores = {}
    for i = 1, #pool do
        local entry = pool[i]
        local score = entry.pipelineScore or 0
        if (hunter or caster) and not data:EntryIsTwoHand(entry) and (hunter or not data:EntryIsOffHandOnly(entry)) then
            local best = 0
            for j = 1, #held do
                local other = held[j]
                if other.itemId ~= entry.itemId and IsWeapon(other) == (hunter and true or false)
                    and (other.pipelineScore or 0) > best
                    and not (hunter and data.CanPairWeapons and not data:CanPairWeapons(entry, other)) then
                    best = other.pipelineScore
                end
            end
            score = score + best
        end
        scores[entry] = score
    end
    table.sort(pool, function(a, b)
        if scores[a] ~= scores[b] then
            return scores[a] > scores[b]
        end
        if (a.curatedRank or 99) ~= (b.curatedRank or 99) then
            return (a.curatedRank or 99) < (b.curatedRank or 99)
        end
        return (a.itemId or 0) < (b.itemId or 0)
    end)
    local list = UniqueByName(pool)
    ctx.weapons[level] = list
    return list
end

-- This level's list, in the order and with the numbers the Log shows.
function Companion:CurrentList(slotName, ctx)
    local log = GQ.Log
    local guideOn = log.OnlyGuideGearEnabled and log:OnlyGuideGearEnabled()
    local useGuide = ctx.filters and ctx.filters.guide
    if WeaponSlot(slotName) then
        if ctx.lists.weapons then
            return ctx.lists.weapons
        end
        local list
        if log.UnfilteredWeaponList and (useGuide or not guideOn) then
            list = log:UnfilteredWeaponList() or {}
        else
            list = UniqueByName(log:GetSlotRankList("MainHand", "both", true) or {})
        end
        ctx.lists.weapons = list
        return list
    end
    return log:GetSlotRankList(slotName, nil, not useGuide) or {}
end

-- Whether a row of that list competes for this slot.
function Companion:InSlot(entry, slotName, level, ctx)
    if WeaponSlot(slotName) then
        if slotName == "SecondaryHand" and not DualWields(level) then
            return false
        end
        if not self:WeaponFitsHand(entry, slotName, ctx) then
            return false
        end
    elseif slotName == "SecondaryHand" then
        if IsWeapon(entry) then
            return false
        end
    elseif slotName == "Ranged" and GQ.Log.RangedPassesFilter and not GQ.Log:RangedPassesFilter(entry, slotName) then
        return false
    end
    return self:PassesFilters(entry, slotName, level, ctx.filters)
end

function Companion:PassesMode(entry, mode, level)
    if IsUnsourced(entry) then
        return false
    end
    local src = SourceOf(entry)
    if mode == "quest" then
        return src == "quest_reward" and FactReq(entry) <= level
    end
    if mode == "dungeon" then
        return FactReq(entry) <= level and self:IsDungeonHunt(entry)
    end
    return true
end

-- What can change without a new level, spec, or gear set. False means out.
function Companion:Availability(entry, slotName, mode, ctx)
    local home = WeaponSlot(slotName) and (SlotName(entry) or slotName) or slotName
    if not HuntOpen(entry, home) then
        return false
    end
    if mode == "invest" then
        local price, kind, anyRoll = self:InvestOffer(entry)
        if not price then
            return false
        end
        return kind .. ":" .. price .. (anyRoll and ":any" or ""), price, kind, anyRoll
    end
    if self:QuestGone(entry) then
        return false
    end
    return true
end

-- The same weapon, read as worn in this hand.
local function InHand(entry, slotName)
    if SlotName(entry) == slotName then
        return entry
    end
    if GQ.Data.CopyEntry then
        local copy = GQ.Data:CopyEntry(entry)
        copy.slot = slotName
        return copy
    end
    return setmetatable({ slot = slotName }, { __index = entry })
end

local function ShownScore(entry)
    if IsWeapon(entry) and GQ.Data.DisplayedWeaponScore then
        local shown = GQ.Data:DisplayedWeaponScore(entry)
        if type(shown) == "number" then
            return shown
        end
    end
    return entry.pipelineScore or 0
end

local function ItemLoaded(itemId)
    local equip = GQ.Equip
    if not equip or not equip.IsItemDataCached then
        return true
    end
    return equip:IsItemDataCached(itemId) and true or false
end

-- Worn pieces in this slot that have no score and are still loading.
function Companion:UnloadedWorn(slotName)
    local data = GQ.Data
    if Simulating() or not data.GetInventorySlots or not data.EquippedItemId then
        return nil
    end
    local missing
    local slots = data:GetInventorySlots(slotName) or {}
    if #slots > 1 then
        for _, inv in ipairs(slots) do
            -- One empty ring or trinket slot is an upgrade whatever the other holds.
            if not data:EquippedItemId(inv) then
                return nil
            end
        end
    end
    if WeaponSlot(slotName) then
        slots = { 16, 17 }
    end
    for _, inv in ipairs(slots) do
        local itemId = data:EquippedItemId(inv)
        if itemId and not ItemLoaded(itemId) then
            local home = inv == 16 and "MainHand" or inv == 17 and "SecondaryHand" or slotName
            local link = GetInventoryItemLink and GetInventoryItemLink("player", inv)
            local score = data.WornRollScore and data:WornRollScore(itemId, home, link)
            if type(score) ~= "number" then
                missing = missing or {}
                missing[#missing + 1] = itemId
            end
        end
    end
    return missing
end

-- The scale and the worn baseline for one hand of the merged weapon list.
local function HandContext(ctx, slotName)
    local data = GQ.Data
    local inv = slotName == "SecondaryHand" and 17 or 16
    local wornId = data:EquippedItemId(inv)
    local hand = {}
    for k, v in pairs(ctx) do
        hand[k] = v
    end
    local baseline = ctx.handBaseline and ctx.handBaseline[slotName]
    hand.unscoredWorn = {}
    hand.unscoredStat, hand.candStat = nil, nil
    if slotName == "SecondaryHand" then
        hand.baselineScore = nil
        local link = wornId and GetInventoryItemLink and GetInventoryItemLink("player", inv)
        if wornId then
            local score = data.WornRollScore and data:WornRollScore(wornId, slotName, link)
            if type(score) == "number" then
                hand.baselineScore = score
                if baseline == nil then
                    -- The scale counts a hunter one-hander with its partner.
                    local shown = data.WornUnlistedWeaponScore and data:WornUnlistedWeaponScore(wornId, slotName, score)
                    baseline = data:GearScoreIndex(shown or score, ctx.minScore, ctx.maxScore)
                end
            elseif link then
                hand.unscoredWorn[1] = { link = link, slot = slotName }
            end
        end
    else
        hand.unscoredWorn = ctx.unscoredWorn or {}
    end
    hand.empty = not wornId
    hand.baseline = baseline
    hand.handBaseline = { [slotName] = baseline }
    return hand
end

function Companion:CollectSlot(mode, level, slotName, checks)
    local log, data = GQ.Log, GQ.Data
    local rows = {}
    if not log or not log.GetSlotRankList or not slotName then
        return rows
    end
    local ctx = self:RankContext()
    local weapon = WeaponSlot(slotName)
    if weapon and slotName == "SecondaryHand" and not (ctx.styles.off and DualWields(level)) then
        return rows
    end
    -- A feral druid's two-hander fills both hands. The empty off hand is
    -- not a free slot for a held item.
    if slotName == "SecondaryHand" and not weapon and not Simulating()
        and data.TwoHandCompetesWithPair and data.ItemCountsAsTwoHand
        and not data:TwoHandCompetesWithPair() and data:ItemCountsAsTwoHand(data:EquippedItemId(16)) then
        return rows
    end
    local missing = self:UnloadedWorn(slotName)
    if missing then
        -- Without the worn piece every hunt here would look like an upgrade.
        return rows, missing
    end
    local list = self:CurrentList(slotName, ctx)
    if #list == 0 then
        return rows
    end
    local sim = Simulating()
    local invest = mode == "invest"
    local scoreCtx, low, high
    if sim then
        -- The Simulator has no worn gear, so the scale is the list alone.
        local scored = weapon and (log:GetSlotRankList("MainHand", "both", true) or list)
            or (log:GetSlotRankList(slotName, nil, true) or list)
        for i = 1, #scored do
            local s = ShownScore(scored[i])
            low = (not low or s < low) and s or low
            high = (not high or s > high) and s or high
        end
    elseif data.GearScoreContext then
        scoreCtx = data:GearScoreContext(weapon and "MainHand" or slotName, weapon and "both" or nil)
        if scoreCtx and weapon and scoreCtx.handBaseline then
            scoreCtx = HandContext(scoreCtx, slotName)
        end
        if scoreCtx then
            low, high = scoreCtx.minScore, scoreCtx.maxScore
        end
    end
    local filters = ctx.filters
    local trueList = weapon and log.WeaponTrueRank and log.UnfilteredWeaponList and list == log:UnfilteredWeaponList()
    for i = 1, #list do
        local entry = list[i]
        if entry and not IsUnsourced(entry) and self:PassesMode(entry, mode, level) and self:InSlot(entry, slotName, level, ctx) then
            local lower = filters and filters.lower and log:EntryRankWorseThanWorn(entry, slotName)
            if not lower then
                local view = weapon and InHand(entry, slotName) or entry
                local delta
                if sim then
                    delta = ShownScore(entry)
                elseif data.GearScoreUpgradeDelta then
                    if weapon and slotName == "SecondaryHand" and scoreCtx then
                        local loadout, worn
                        if data.WeaponLoadoutPipelineDelta then
                            loadout, worn = data:WeaponLoadoutPipelineDelta(view)
                        end
                        if scoreCtx.equippedIds and scoreCtx.equippedIds[entry.itemId] and (not entry.suffix or entry.suffix == "") then
                            delta = 0
                        elseif worn and type(loadout) == "number" then
                            delta = loadout
                        elseif scoreCtx.baselineScore then
                            delta = (entry.pipelineScore or 0) - scoreCtx.baselineScore
                        else
                            local estimate = not scoreCtx.empty and data.EstimateUnscoredBaseline
                                and data:EstimateUnscoredBaseline(view, scoreCtx, slotName)
                            delta = (entry.pipelineScore or 0) - (estimate or 0)
                        end
                    elseif weapon then
                        -- Weapon against weapon, as the Log compares them. The
                        -- merged scale counts the worn one-hander with its partner.
                        local wornOff = data.EquippedItemId and data:EquippedItemId(17)
                        if wornOff and wornOff == entry.itemId and (not entry.suffix or entry.suffix == "") then
                            delta = 0
                        else
                            delta = data:GearScoreUpgradeDelta(view, "MainHand")
                        end
                    else
                        delta = data:GearScoreUpgradeDelta(entry, slotName)
                    end
                end
                if type(delta) ~= "number" or delta > 0 then
                    local open, price, buyKind, anyRoll = self:Availability(entry, slotName, mode, ctx)
                    if checks then
                        checks[#checks + 1] = { entry = entry, slot = slotName, open = open }
                    end
                    if open then
                        local index = low and data.GearScoreIndex and data:GearScoreIndex(ShownScore(entry), low, high) or nil
                        local arrow
                        if scoreCtx and data.GearScoreArrowDelta then
                            arrow = data:GearScoreArrowDelta(view, scoreCtx)
                            if (not arrow or arrow <= 0) and scoreCtx.empty and index then
                                -- An empty slot has no worn baseline. The upgrade is the
                                -- piece's own GearQuest score, the same as the tooltip.
                                arrow = index
                            end
                        end
                        local rank = i
                        if trueList then
                            rank = log:WeaponTrueRank(entry) or i
                        end
                        rows[#rows + 1] = {
                            entry = entry,
                            slot = slotName,
                            rank = rank,
                            score = entry.pipelineScore or 0,
                            delta = sim and (index or 0) or (delta or 0),
                            index = index,
                            arrow = arrow,
                            partner = log.OffHandPairNote and log:OffHandPairNote(view, sim) or nil,
                            price = price,
                            buyKind = buyKind,
                            anyRoll = anyRoll or nil,
                            filtered = filters and filters.narrowed or nil,
                            quest = not invest and self:QuestChoiceKey(entry) or nil,
                        }
                        if not invest and #rows >= TOP5 then
                            break
                        end
                    end
                end
            end
        end
    end
    return rows
end

function Companion:EquipKey()
    if Simulating() or not GQ.Data or not GQ.Data.GearScoreEquipKey then
        return ""
    end
    local slots = GQ.Data.WarmSlotNames and GQ.Data:WarmSlotNames() or GQ.Data.BASE_SLOTS or {}
    local parts = {}
    for i = 1, #slots do
        parts[i] = GQ.Data:GearScoreEquipKey(slots[i])
    end
    return table.concat(parts, "|")
end

-- The longest a current hunt stays in the top 5. Target level does not
-- change that number, so a new target can keep the last answer on screen.
function Companion:LongevityKey()
    return self:RankContextKey() .. "#" .. self:EquipKey()
end

function Companion:RememberMaxLast(bySlot)
    local maxLast
    for _, rows in pairs(bySlot or {}) do
        for i = 1, #rows do
            local last = rows[i] and rows[i].last
            if type(last) == "number" and (rows[i].span or 0) > 0 and (not maxLast or last > maxLast) then
                maxLast = last
            end
        end
    end
    self._maxLast = maxLast
    self._maxLastKey = self:LongevityKey()
end

function Companion:MaxLast()
    if self._maxLast and self._maxLastKey == self:LongevityKey() then
        return self._maxLast
    end
    return nil
end

function Companion:PaintUntilMax()
    local page = self.page
    if not page or not page.untilMax then
        return
    end
    local most = self:MaxLast()
    page.untilMax:SetText(most and string.format(L["Max %d"], most) or "")
end

function Companion:ContextKeyFor(mode)
    local group = GroupOf(mode or self:Mode())
    local extra = ""
    if group == "invest" then
        extra = tostring(self:CopperCap()) .. (self:AuctionReady() and "scan" or "noscan")
    end
    return group .. "#" .. extra .. "#" .. self:LongevityKey()
end

function Companion:ContextKey()
    return self:ContextKeyFor(self:Mode())
end

-- Bags, obtained and removed hunts, finished quests, money, and prices.
function Companion:ChangeStamp(group)
    local log = GQ.Log
    local stamp = tostring(log and log.CompanionListStamp and log:CompanionListStamp() or 0) .. ":" .. (self._changeStamp or 0)
    if group == "invest" then
        stamp = stamp .. ":" .. PlayerMoney() .. ":" .. (PlayerHonor() or 0) .. ":" .. (CurrencyCount(UNDERMINE_REAL) or 0)
            .. ":" .. (self._priceStamp or 0) .. ":" .. tostring(self:AuctionReady() and GQ.Orders:FullScanTime() or 0)
    end
    return stamp
end

-- A stored list stays while every candidate it looked at answers the same.
function Companion:StoredList(mode)
    local group = GroupOf(mode)
    local stored = self._pickCache and self._pickCache[group]
    if not stored then
        return nil
    end
    if stored.key ~= self:ContextKeyFor(mode) then
        self._pickCache[group] = nil
        return nil
    end
    if stored.pending then
        for _, itemId in ipairs(stored.pending) do
            if ItemLoaded(itemId) then
                self._pickCache[group] = nil
                GQ.Data._gearScoreCache = nil
                return nil
            end
        end
    end
    local stamp = self:ChangeStamp(group)
    if stored.stamp ~= stamp then
        local ctx = self:RankContext()
        local same = Quiet(function()
            for i = 1, #stored.checks do
                local check = stored.checks[i]
                if self:Availability(check.entry, check.slot, group, ctx) ~= check.open then
                    return false
                end
            end
            return true
        end)
        if not same then
            self._pickCache[group] = nil
            return nil
        end
        stored.stamp = stamp
    end
    return stored
end

function Companion:CachedPicks(mode)
    local stored = self:StoredList(mode)
    if not stored then
        return nil
    end
    local target = mode == "until" and self:TargetLevel() or 0
    if stored.picksMode ~= mode or stored.picksTarget ~= target then
        stored.picks = self:FinishPicks(mode, stored.level, stored.bySlot)
        stored.picksMode, stored.picksTarget = mode, target
    end
    return stored.picks
end

-- One list per view. A new one replaces the old.
function Companion:StorePicks(mode, stored)
    self._pickCache = self._pickCache or {}
    self._pickCache[GroupOf(mode)] = stored
end

function Companion:Top5KeysAtLevel(slotName, level, ctx)
    ctx = ctx or self:RankContext()
    local cacheKey = tostring(slotName) .. ":" .. tostring(level)
    local cached = ctx.top5[cacheKey]
    if cached then
        return cached
    end
    local data = GQ.Data
    local ranked
    if level == EffectiveLevel() then
        ranked = self:CurrentList(slotName, ctx)
    elseif WeaponSlot(slotName) then
        ranked = self:WeaponsAtLevel(level, ctx)
    else
        ranked = self:SlotPoolAtLevel(slotName, level)
        ranked = data:DeduplicateEntriesByItem(ranked) or ranked
        table.sort(ranked, function(a, b)
            local rankA = a.curatedRank or 99
            local rankB = b.curatedRank or 99
            if rankA ~= rankB then
                return rankA < rankB
            end
            local scoreA, scoreB = a.pipelineScore or 0, b.pipelineScore or 0
            if scoreA ~= scoreB then
                return scoreA > scoreB
            end
            return (a.itemId or 0) < (b.itemId or 0)
        end)
    end
    local keys, n = {}, 0
    Quiet(function()
        for i = 1, #ranked do
            local entry = ranked[i]
            if self:InSlot(entry, slotName, level, ctx) and not IsUnsourced(entry) then
                local key = EntryKey(entry)
                if key then
                    keys[key] = true
                    n = n + 1
                    if n >= TOP5 then
                        break
                    end
                end
            end
        end
    end)
    ctx.top5[cacheKey] = keys
    return keys
end

-- Walks later levels until every row has left the top 5. Returns the next
-- level to read, or nil when the slot is done.
function Companion:FillSlotLongevitySlice(slotName, rows, level, probe, ctx, spent)
    ctx = ctx or self:RankContext()
    probe = probe or level
    if probe == level then
        for i = 1, #rows do
            rows[i].last, rows[i].span, rows[i].alive = level - 1, 0, true
        end
    end
    while probe <= 60 do
        local keys = self:Top5KeysAtLevel(slotName, probe, ctx)
        local alive = false
        for i = 1, #rows do
            local row = rows[i]
            if row.alive then
                local key = EntryKey(row.entry)
                if key and keys[key] then
                    row.last = probe
                    row.span = probe - level + 1
                    alive = true
                else
                    row.alive = nil
                end
            end
        end
        if not alive then
            return nil
        end
        probe = probe + 1
        if spent and probe <= 60 and spent() then
            return probe
        end
    end
    return nil
end

function Companion:FinishPicks(mode, level, bySlot)
    local target = mode == "until" and self:TargetLevel() or nil
    local flat = {}
    for _, rows in pairs(bySlot) do
        for i = 1, #rows do
            local row = rows[i]
            if not target or ((row.span or 0) > 0 and (row.last or 0) >= target) then
                flat[#flat + 1] = row
            end
        end
    end
    table.sort(flat, function(a, b)
        if (a.span or 0) ~= (b.span or 0) then
            return (a.span or 0) > (b.span or 0)
        end
        if UpgradeSize(a) ~= UpgradeSize(b) then
            return UpgradeSize(a) > UpgradeSize(b)
        end
        if (a.score or 0) ~= (b.score or 0) then
            return (a.score or 0) > (b.score or 0)
        end
        if (a.entry.itemId or 0) ~= (b.entry.itemId or 0) then
            return (a.entry.itemId or 0) < (b.entry.itemId or 0)
        end
        -- The same weapon in both hands goes to the main hand.
        return (a.slot or "") < (b.slot or "")
    end)
    -- One row per slot, per item, and per quest. A hand that lost its first
    -- choice to the other hand takes its next one.
    local chosen, taken = {}, {}
    for i = 1, #flat do
        local row = flat[i]
        local slotKey, itemKey = "s" .. tostring(row.slot), "i" .. tostring(row.entry.itemId)
        if not taken[slotKey] and not taken[itemKey] and not (row.quest and taken[row.quest]) then
            taken[slotKey], taken[itemKey] = true, true
            if row.quest then
                taken[row.quest] = true
            end
            chosen[#chosen + 1] = row
            if #chosen >= TOP_N then
                break
            end
        end
    end
    return chosen
end

function Companion:EnsureWorking()
    local host = GQ.Log and GQ.Log.frame
    if not host then
        return nil
    end
    if self._working then
        if self._working:GetParent() ~= host then
            self._working:SetParent(host)
        end
        self._working:SetAllPoints(host)
        return self._working
    end
    local cover = CreateFrame("Frame", "GearQuestCompanionWorking", host)
    cover:SetAllPoints(host)
    cover:SetFrameStrata("FULLSCREEN_DIALOG")
    cover:SetFrameLevel(500)
    cover:EnableMouse(true)
    cover:Hide()
    local shade = cover:CreateTexture(nil, "BACKGROUND")
    shade:SetAllPoints()
    shade:SetColorTexture(0, 0, 0, 0.55)

    local holder = CreateFrame("Frame", nil, cover)
    holder:SetSize(84, 84)
    local face = holder:CreateTexture(nil, "ARTWORK")
    face:SetAllPoints()
    face:SetTexture("Interface\\AddOns\\" .. ADDON_NAME .. "\\Art\\GearQuest-Portrait")
    face:SetTexCoord(0, 1, 1, 0)
    if holder.CreateMaskTexture and face.AddMaskTexture then
        local mask = holder:CreateMaskTexture()
        mask:SetAllPoints(holder)
        mask:SetTexture("Interface\\CharacterFrame\\TempPortraitAlphaMask", "CLAMPTOBLACKADDITIVE", "CLAMPTOBLACKADDITIVE")
        pcall(face.AddMaskTexture, face, mask)
    end
    local spin = face:CreateAnimationGroup()
    local rot = spin:CreateAnimation("Rotation")
    rot:SetDegrees(-360)
    rot:SetDuration(1.1)
    pcall(function()
        rot:SetOrigin("CENTER", 0, 0)
    end)
    spin:SetLooping("REPEAT")
    cover.spin = spin
    cover.holder = holder

    local text = cover:CreateFontString(nil, "OVERLAY", "GameFontNormalLarge")
    text:SetPoint("TOP", holder, "BOTTOM", 0, -14)
    text:SetText(L["Looking for hunts that last."])
    text:SetTextColor(1, 0.82, 0)
    cover.text = text
    cover:SetScript("OnHide", function(selfCover)
        if selfCover.spin then
            selfCover.spin:Stop()
        end
    end)
    self._working = cover
    return cover
end

function Companion:ShowWorking()
    local cover = self:EnsureWorking()
    if not cover then
        return
    end
    cover.holder:ClearAllPoints()
    cover.holder:SetPoint("CENTER", cover, "CENTER", 0, 28)
    cover:Show()
    if cover.spin then
        cover.spin:Play()
    end
end

function Companion:HideWorking()
    if self._working then
        self._working:Hide()
    end
end

function Companion:ShowLooking()
    local log = GQ.Log
    local frame = log and log.frame
    if frame then
        self:Ensure(frame)
    end
    if not self.page then
        return
    end
    self:PaintModes()
    self:ShowWorking()
    self.page.empty:SetText(L["Looking for hunts that last."])
    self.page.empty:Show()
    for i = 1, TOP_N do
        self.page.rows[i]:Hide()
    end
end

local function QuestTitle(entry)
    if GQ.Data and GQ.Data.RewardQuestTitle then
        return GQ.Data:RewardQuestTitle(entry)
    end
    return entry.questName
end

function Companion:RowExtra(pick, mode)
    local entry = pick and pick.entry
    if not entry then
        return nil
    end
    local log = GQ.Log
    if mode == "quest" then
        if GQ.Data and GQ.Data.RewardQuestTitle then
            return GQ.Data:RewardQuestTitle(entry)
        end
        return entry.questName
    end
    if mode == "invest" then
        if pick.buyKind == "ah" then
            return pick.anyRoll and L["Auction House (any roll)"] or L["Auction House"]
        end
        if pick.buyKind == "vendor" and log and log.SourceMarkLabel then
            return log:SourceMarkLabel(entry)
        end
        return nil
    end
    local src = SourceOf(entry)
    if mode == "dungeon" then
        local dungeon = self:DungeonOf(entry)
        local shown = dungeon and (GQ.TX and GQ.TX(dungeon) or dungeon)
        if src == "quest_reward" then
            local title = QuestTitle(entry)
            if shown and title then
                return string.format(L["%s in %s"], title, shown)
            end
            if shown then
                return string.format(L["%s in %s"], L["Dungeon & Raid quest"], shown)
            end
            return title and (L["Dungeon & Raid quest"] .. ": " .. title) or L["Dungeon & Raid quest"]
        end
        if shown and GQ.GetSourceLabel then
            return string.format(L["%s in %s"], GQ:GetSourceLabel(src), shown)
        end
    end
    if log and log.SourceMarkLabel then
        return log:SourceMarkLabel(entry)
    end
    if GQ.GetSourceLabel then
        return GQ:GetSourceLabel(src)
    end
    return nil
end

local function TextWidth(fs)
    local width = fs.GetUnboundedStringWidth and fs:GetUnboundedStringWidth() or fs:GetStringWidth()
    return type(width) == "number" and width or 0
end

-- One line of text in `room` pixels. A long line shrinks a little first.
-- Returns true when the end is still cut off.
local function FitLine(fs, text, room)
    local scalable = fs.SetTextScale and true or false
    if scalable then
        fs:SetTextScale(1)
    end
    fs:SetWidth(0)
    fs:SetText(text or "")
    local width = TextWidth(fs)
    local cut = false
    if width > room and room > 0 then
        local scale = 1
        if scalable then
            scale = math.max(MIN_TEXT_SCALE, room / width)
            fs:SetTextScale(scale)
        end
        cut = width * scale > room + 0.5
    end
    fs:SetWidth(math.max(1, room))
    return cut
end

local function RowLine(row, justify)
    local fs = row:CreateFontString(nil, "OVERLAY", "GameFontNormal")
    fs:SetJustifyH(justify or "LEFT")
    fs:SetWordWrap(false)
    if fs.SetMaxLines then
        fs:SetMaxLines(1)
    end
    return fs
end

local function InputBox(name, parent, width, letters)
    local box = CreateFrame("EditBox", name, parent, "InputBoxTemplate")
    box:SetSize(width, 22)
    box:SetAutoFocus(false)
    box:SetNumeric(true)
    box:SetMaxLetters(letters)
    box:SetScript("OnEnterPressed", function()
        Companion:ApplyInputs()
    end)
    box:SetScript("OnEscapePressed", function()
        Companion:ResetInputs()
    end)
    box:SetScript("OnTextChanged", function(_, typed)
        if typed then
            Companion._draft = true
        end
    end)
    box:SetScript("OnTabPressed", function(selfBox)
        Companion:NextInput(selfBox, IsShiftKeyDown and IsShiftKeyDown())
    end)
    return box
end

function Companion:NextInput(box, back)
    local page = self.page
    local ring = { page.goldBox, page.silverBox, page.copperBox }
    for i = 1, #ring do
        if ring[i] == box then
            local nextBox = ring[((i - 1 + (back and -1 or 1)) % #ring) + 1]
            nextBox:SetFocus()
            nextBox:HighlightText()
            return nextBox
        end
    end
    return box
end

local function CoinIcon(parent, box, file)
    local icon = parent:CreateTexture(nil, "OVERLAY")
    icon:SetSize(14, 14)
    icon:SetPoint("LEFT", box, "RIGHT", 2, 0)
    icon:SetTexture("Interface\\MoneyFrame\\" .. file)
    return icon
end

local function InputLabel(parent, title, mode)
    local label = CreateFrame("Button", nil, parent)
    label:SetHeight(18)
    label:SetPoint("TOPLEFT", parent, "TOPLEFT", 0, 0)
    label:SetPoint("RIGHT", parent, "RIGHT", 0, 0)
    local text = label:CreateFontString(nil, "OVERLAY", "GameFontNormal")
    text:SetPoint("LEFT", label, "LEFT", 0, 0)
    text:SetText(title())
    text:SetTextColor(GOLD[1], GOLD[2], GOLD[3])
    label.text = text
    label:SetScript("OnEnter", function(selfBtn)
        GameTooltip:SetOwner(selfBtn, "ANCHOR_RIGHT")
        GameTooltip:SetText(title(), 1, 0.82, 0)
        GQ.AddTooltipLine(GameTooltip, ModeHint(mode), 1, 1, 1)
        GameTooltip:Show()
    end)
    label:SetScript("OnLeave", function()
        GameTooltip:Hide()
    end)
    return label
end

function Companion:OpenHunt(entry)
    local log = GQ.Log
    if entry and log and log.SelectHunt then
        -- The Log keeps this hunt open even when one of its filters hides it.
        log._keepHiddenSelection = entry.id
        log:SelectHunt(entry.id, true, entry)
    end
end

-- GQ-Toggle.png is 256 pixels square and holds white shapes at four pixels
-- per unit: the edge at the top, the fill from 80, and the knob from 160.
local function SwitchPiece(owner, layer, width, height, top)
    local tex = owner:CreateTexture(nil, layer)
    tex:SetSize(width, height)
    tex:SetTexture("Interface\\AddOns\\" .. ADDON_NAME .. "\\Art\\GQ-Toggle.png")
    tex:SetTexCoord(0, width * 4 / 256, top / 256, (top + height * 4) / 256)
    tex:SetPoint("LEFT", owner, "LEFT", 0, 0)
    return tex
end

local function TintSwitch(tex, color, lift)
    tex:SetVertexColor(math.min(1, color[1] + lift), math.min(1, color[2] + lift), math.min(1, color[3] + lift), 1)
end

-- The switch above the list, on the same row as the spec picker.
-- The button covers the switch and its label.
function Companion:EnsureFilterToggle(page)
    local toggle = CreateFrame("Button", "GearQuestCompanionFilters", page)
    toggle:SetSize(SWITCH_W, 30)
    toggle:SetPoint("BOTTOMLEFT", page.section, "TOPLEFT", 8, 4)
    toggle.edge = SwitchPiece(toggle, "BACKGROUND", SWITCH_W, SWITCH_H, 0)
    toggle.fill = SwitchPiece(toggle, "BORDER", SWITCH_W, SWITCH_H, 80)
    toggle.knob = SwitchPiece(toggle, "ARTWORK", SWITCH_KNOB, SWITCH_KNOB, 160)
    local label = RowLine(toggle)
    label:SetPoint("LEFT", toggle, "LEFT", SWITCH_W + SWITCH_GAP, 0)
    label:SetTextColor(GOLD[1], GOLD[2], GOLD[3])
    label:SetShadowColor(0, 0, 0, 1)
    label:SetShadowOffset(1, -1)
    toggle.label = label
    toggle:SetScript("OnClick", function()
        Companion:SetFiltersEnabled(not Companion:FiltersEnabled())
    end)
    toggle:SetScript("OnEnter", function(selfBtn)
        selfBtn.hover = true
        Companion:PaintFilterToggle()
        GameTooltip:SetOwner(selfBtn, "ANCHOR_RIGHT")
        GameTooltip:SetText(L["Apply your filters to the companion view"], 1, 0.82, 0)
        GQ.AddTooltipLine(GameTooltip, L["Uses the filters, play styles, and armor types you chose in the Log. How long a hunt lasts is then measured among the hunts your filters allow."], 1, 1, 1)
        GQ.AddTooltipLine(GameTooltip, L["Your weapon and ranged filters always apply here."], GREY[1], GREY[2], GREY[3])
        GameTooltip:Show()
    end)
    toggle:SetScript("OnLeave", function(selfBtn)
        selfBtn.hover = nil
        Companion:PaintFilterToggle()
        GameTooltip:Hide()
    end)
    toggle:SetScript("OnHide", function(selfBtn)
        selfBtn.hover = nil
    end)
    page.filterToggle = toggle
    self:PaintFilterToggle()
end

-- Grey with the knob on the left when off, warm brown with it on the right when on.
function Companion:PaintFilterToggle()
    local toggle = self.page and self.page.filterToggle
    if not toggle then
        return
    end
    local on = self:FiltersEnabled()
    local colors = on and SWITCH_COLORS.on or SWITCH_COLORS.off
    local lift = toggle.hover and 0.08 or 0
    toggle.on = on
    TintSwitch(toggle.edge, colors.edge, lift)
    TintSwitch(toggle.fill, colors.fill, lift)
    TintSwitch(toggle.knob, colors.knob, lift)
    toggle.knob:ClearAllPoints()
    toggle.knob:SetPoint("LEFT", toggle, "LEFT", on and (SWITCH_W - SWITCH_INSET - SWITCH_KNOB) or SWITCH_INSET, 0)
    FitLine(toggle.label, L["Apply your filters to the companion view"], TOGGLE_ROOM)
    local width = math.min(TOGGLE_ROOM, math.ceil(TextWidth(toggle.label)) + 2)
    toggle:SetWidth(SWITCH_W + SWITCH_GAP + width)
end

-- The footer controls sit above the window border.
function Companion:RaiseDevBanner(frame)
    local page = self.page
    if not frame or not page or not page.devBanner then
        return
    end
    local level = (frame:GetFrameLevel() or 1) + 40
    local border = frame.gqOuterBorder
    if border and border.GetFrameLevel then
        level = math.max(level, (border:GetFrameLevel() or 1) + 3)
    end
    page.devBanner:SetFrameLevel(level)
    page.devInfo:SetFrameLevel(level + 2)
end

function Companion:Ensure(frame)
    if self.page or not frame or not frame.logPage then
        return self.page
    end
    local page = CreateFrame("Frame", "GearQuestCompanionPage", frame)
    page:SetPoint("TOPLEFT", frame.logPage, "TOPLEFT", 0, 0)
    page:SetPoint("BOTTOMRIGHT", frame.logPage, "BOTTOMRIGHT", 0, 42)
    page:Hide()
    self.page = page

    local listTop = (GQ.Log and GQ.Log.ListTop) or -49
    local section = CreateFrame("Frame", nil, page)
    section:SetPoint("TOPLEFT", page, "TOPLEFT", 0, listTop)
    section:SetPoint("BOTTOMRIGHT", page, "BOTTOMRIGHT", 0, 0)
    page.section = section

    -- In the footer under the list, on the same row as Exit.
    local banner = CreateFrame("Frame", nil, page)
    banner:SetHeight(22)
    banner:SetPoint("BOTTOMLEFT", frame, "BOTTOMLEFT", 22, 14)
    banner:SetWidth(LEFT_W)
    page.devBanner = banner

    local devTitle = banner:CreateFontString(nil, "OVERLAY", "GameFontNormal")
    devTitle:SetPoint("LEFT", banner, "LEFT", 0, 0)
    devTitle:SetJustifyH("LEFT")
    devTitle:SetText(L["Under development"])
    devTitle:SetTextColor(GOLD[1], GOLD[2], GOLD[3])
    page.devTitle = devTitle

    local devInfo = CreateFrame("Button", nil, banner)
    devInfo:SetSize(14, 14)
    devInfo:SetPoint("LEFT", devTitle, "RIGHT", 4, 0)
    devInfo:SetFrameLevel((banner:GetFrameLevel() or 1) + 2)
    devInfo.icon = devInfo:CreateTexture(nil, "OVERLAY")
    devInfo.icon:SetAllPoints()
    devInfo.icon:SetTexture("Interface\\FriendsFrame\\InformationIcon")
    devInfo:SetScript("OnEnter", function(selfBtn)
        GameTooltip:SetOwner(selfBtn, "ANCHOR_TOP")
        GameTooltip:SetText(L["Under development"], 1, 0.82, 0)
        GQ.AddTooltipLine(GameTooltip, L["Hunt Companion is under development. Expect bugs for now, and please share feedback on Discord."], 1, 1, 1)
        GameTooltip:Show()
    end)
    devInfo:SetScript("OnLeave", function()
        GameTooltip:Hide()
    end)
    page.devInfo = devInfo
    self:RaiseDevBanner(frame)

    local shade = section:CreateTexture(nil, "BACKGROUND")
    shade:SetAllPoints()
    shade:SetTexture("Interface\\AddOns\\" .. ADDON_NAME .. "\\Art\\GQ-ListShade.png")
    page.shade = shade

    local left = CreateFrame("Frame", nil, section)
    left:SetPoint("TOPLEFT", section, "TOPLEFT", 8, -8)
    left:SetPoint("BOTTOMLEFT", section, "BOTTOMLEFT", 8, 8)
    left:SetWidth(LEFT_W)
    page.left = left

    page.modeButtons = {}
    for i = 1, #self.MODES do
        local mode = self.MODES[i]
        local btn = CreateFrame("Button", nil, left)
        btn:SetHeight(MODE_H)
        btn:SetPoint("TOPLEFT", left, "TOPLEFT", 0, -((i - 1) * (MODE_H + MODE_GAP)))
        btn:SetPoint("RIGHT", left, "RIGHT", 0, 0)
        btn.modeId = mode.id

        local bg = btn:CreateTexture(nil, "BACKGROUND")
        bg:SetAllPoints()
        bg:SetTexture("Interface\\Buttons\\WHITE8X8")
        bg:SetVertexColor(0.08, 0.07, 0.05, 0.92)
        btn.bg = bg

        local ring = btn:CreateTexture(nil, "ARTWORK")
        ring:SetSize(28, 28)
        ring:SetPoint("LEFT", btn, "LEFT", 6, 0)
        ring:SetTexture("Interface\\Minimap\\UI-Minimap-Background")
        ring:SetVertexColor(0.15, 0.12, 0.08, 1)
        btn.ring = ring

        local icon = btn:CreateTexture(nil, "OVERLAY")
        icon:SetSize(22, 22)
        icon:SetPoint("CENTER", ring, "CENTER", 0, 0)
        icon:SetTexture(mode.icon)
        icon:SetTexCoord(0.08, 0.92, 0.08, 0.92)
        btn.icon = icon

        if btn.CreateMaskTexture and icon.AddMaskTexture then
            local mask = btn:CreateMaskTexture()
            mask:SetTexture("Interface\\CharacterFrame\\TempPortraitAlphaMask", "CLAMPTOBLACKADDITIVE", "CLAMPTOBLACKADDITIVE")
            mask:SetAllPoints(icon)
            icon:AddMaskTexture(mask)
        end

        local label = btn:CreateFontString(nil, "OVERLAY", "GameFontNormal")
        label:SetPoint("LEFT", ring, "RIGHT", 8, 0)
        label:SetPoint("RIGHT", btn, "RIGHT", -6, 0)
        label:SetJustifyH("LEFT")
        label:SetText(ModeLabel(mode.id))
        btn.label = label

        btn:SetScript("OnClick", function(selfBtn)
            Companion:SetMode(selfBtn.modeId)
        end)
        btn:SetScript("OnEnter", function(selfBtn)
            GameTooltip:SetOwner(selfBtn, "ANCHOR_RIGHT")
            GameTooltip:SetText(ModeLabel(mode.id), 1, 0.82, 0)
            GQ.AddTooltipLine(GameTooltip, ModeHint(mode.id), 1, 1, 1)
            GameTooltip:Show()
        end)
        btn:SetScript("OnLeave", function()
            GameTooltip:Hide()
        end)
        page.modeButtons[i] = btn
    end


    local inputHost = CreateFrame("Frame", nil, left)
    inputHost:SetPoint("TOPLEFT", left, "TOPLEFT", 0, -(#self.MODES * (MODE_H + MODE_GAP) + 8))
    inputHost:SetPoint("RIGHT", left, "RIGHT", 0, 0)
    inputHost:SetHeight(96)
    page.inputHost = inputHost

    local untilLabel = InputLabel(inputHost, function() return L["Target level"] end, "until")
    page.untilLabel = untilLabel
    local untilBox = InputBox("GearQuestCompanionTarget", inputHost, 48, 2)
    untilBox:SetPoint("TOPLEFT", untilLabel, "BOTTOMLEFT", 6, -6)
    page.untilBox = untilBox

    local untilMax = inputHost:CreateFontString(nil, "OVERLAY", "GameFontNormal")
    untilMax:SetPoint("LEFT", untilBox, "RIGHT", 8, 0)
    untilMax:SetText("")
    untilMax:SetTextColor(GREY[1], GREY[2], GREY[3])
    page.untilMax = untilMax

    local goldLabel = InputLabel(inputHost, function() return L["Cost"] end, "invest")
    page.goldLabel = goldLabel
    local goldBox = InputBox("GearQuestCompanionGold", inputHost, 52, 6)
    goldBox:SetPoint("TOPLEFT", goldLabel, "BOTTOMLEFT", 6, -6)
    page.goldBox = goldBox
    page.goldIcon = CoinIcon(inputHost, goldBox, "UI-GoldIcon")
    local silverBox = InputBox("GearQuestCompanionSilver", inputHost, 36, 4)
    silverBox:SetPoint("LEFT", page.goldIcon, "RIGHT", 8, 0)
    page.silverBox = silverBox
    page.silverIcon = CoinIcon(inputHost, silverBox, "UI-SilverIcon")
    local copperBox = InputBox("GearQuestCompanionCopper", inputHost, 36, 4)
    copperBox:SetPoint("LEFT", page.silverIcon, "RIGHT", 8, 0)
    page.copperBox = copperBox
    page.copperIcon = CoinIcon(inputHost, copperBox, "UI-CopperIcon")

    local applyBtn = CreateFrame("Button", "GearQuestCompanionApply", inputHost, "UIPanelButtonTemplate")
    applyBtn:SetSize(80, 22)
    applyBtn:SetPoint("TOPLEFT", goldBox, "BOTTOMLEFT", -6, -8)
    applyBtn:SetText(L["Apply"])
    if GQ.FitButton then
        GQ:FitButton(applyBtn, 80, LEFT_W)
    end
    applyBtn:SetScript("OnClick", function()
        Companion:ApplyInputs()
    end)
    page.applyBtn = applyBtn

    local right = CreateFrame("Frame", nil, section)
    right:SetPoint("TOPLEFT", left, "TOPRIGHT", 12, 0)
    right:SetPoint("BOTTOMRIGHT", section, "BOTTOMRIGHT", -8, 8)
    page.right = right

    page.rows = {}
    for i = 1, TOP_N do
        local row = CreateFrame("Button", nil, right)
        row:SetHeight(ROW_H)
        row:SetPoint("TOPLEFT", right, "TOPLEFT", 0, -((i - 1) * (ROW_H + ROW_GAP)))
        row:SetPoint("RIGHT", right, "RIGHT", 0, 0)

        local bg = row:CreateTexture(nil, "BACKGROUND")
        bg:SetAllPoints()
        bg:SetTexture("Interface\\Buttons\\WHITE8X8")
        bg:SetVertexColor(0.06, 0.05, 0.04, 0.88)
        row.bg = bg

        local icon = row:CreateTexture(nil, "ARTWORK")
        icon:SetSize(36, 36)
        icon:SetPoint("LEFT", row, "LEFT", 8, 0)
        row.icon = icon

        -- Three single lines: the name and its rank, where it comes from,
        -- and how long it lasts beside the upgrade.
        row.rank = RowLine(row, "RIGHT")
        row.rank:SetPoint("TOPRIGHT", row, "TOPRIGHT", -8, -5)
        row.rank:SetTextColor(0.85, 0.8, 0.65)
        row.name = RowLine(row)
        row.name:SetPoint("TOPLEFT", row, "TOPLEFT", TEXT_LEFT, -5)
        row.meta = RowLine(row)
        row.meta:SetPoint("LEFT", row, "LEFT", TEXT_LEFT, 0)
        row.meta:SetTextColor(0.85, 0.8, 0.65)
        row.upgrade = RowLine(row, "RIGHT")
        row.upgrade:SetPoint("BOTTOMRIGHT", row, "BOTTOMRIGHT", -8, 5)
        row.lasts = RowLine(row)
        row.lasts:SetPoint("BOTTOMLEFT", row, "BOTTOMLEFT", TEXT_LEFT, 5)
        row.lasts:SetTextColor(0.45, 0.85, 0.45)

        row:SetScript("OnClick", function(selfRow)
            Companion:OpenHunt(selfRow.entry)
        end)
        row:SetScript("OnEnter", function(selfRow)
            local entry = selfRow.entry
            if not entry or not entry.itemId then
                return
            end
            if GQ.Data and GQ.Data.ShowEntryItemTooltip then
                GQ.Data:ShowEntryItemTooltip(GameTooltip, selfRow, entry, "ANCHOR_RIGHT")
            else
                GameTooltip:SetOwner(selfRow, "ANCHOR_RIGHT")
                if GameTooltip.SetItemByID then
                    pcall(GameTooltip.SetItemByID, GameTooltip, entry.itemId)
                end
                GameTooltip:Show()
            end
            -- Text the row had to cut off is written out here.
            if selfRow.cutLines and #selfRow.cutLines > 0 then
                for n = 1, #selfRow.cutLines do
                    GQ.AddTooltipLine(GameTooltip, selfRow.cutLines[n], 1, 0.82, 0)
                end
                GameTooltip:Show()
            end
        end)
        row:SetScript("OnLeave", function()
            GameTooltip:Hide()
        end)
        row:Hide()
        page.rows[i] = row
    end
    self:LayoutRows()

    local empty = right:CreateFontString(nil, "OVERLAY", "GameFontNormal")
    empty:SetPoint("TOPLEFT", right, "TOPLEFT", 4, -8)
    empty:SetPoint("RIGHT", right, "RIGHT", -4, 0)
    empty:SetJustifyH("LEFT")
    empty:SetWordWrap(true)
    empty:SetTextColor(0.8, 0.8, 0.8)
    empty:Hide()
    page.empty = empty

    self:EnsureFilterToggle(page)
    return page
end

local function SetShown(widget, on)
    if on then
        widget:Show()
    else
        widget:Hide()
    end
end

function Companion:PaintModes()
    local page = self.page
    if not page then
        return
    end
    if page.devTitle then
        page.devTitle:SetText(L["Under development"])
        self:RaiseDevBanner(GQ.Log and GQ.Log.frame)
    end
    self:PaintFilterToggle()
    local mode = self:Mode()
    for i = 1, #page.modeButtons do
        local btn = page.modeButtons[i]
        local on = btn.modeId == mode
        if on then
            btn.bg:SetVertexColor(0.28, 0.22, 0.08, 0.95)
            btn.label:SetTextColor(GOLD[1], GOLD[2], GOLD[3])
        else
            btn.bg:SetVertexColor(0.08, 0.07, 0.05, 0.92)
            btn.label:SetTextColor(0.9, 0.86, 0.74)
        end
    end
    local showUntil = mode == "until"
    local showGold = mode == "invest"
    for _, widget in ipairs({ page.untilLabel, page.untilBox, page.untilMax }) do
        SetShown(widget, showUntil)
    end
    for _, widget in ipairs({ page.goldLabel, page.goldBox, page.goldIcon, page.silverBox, page.silverIcon, page.copperBox, page.copperIcon }) do
        SetShown(widget, showGold)
    end
    if showUntil then
        self:PaintUntilMax()
    end
    self:PaintInputs()
    SetShown(page.applyBtn, showUntil or showGold)
    if showUntil or showGold then
        page.applyBtn:ClearAllPoints()
        page.applyBtn:SetPoint("TOPLEFT", showUntil and page.untilBox or page.goldBox, "BOTTOMLEFT", -6, -8)
        page.applyBtn:SetText(L["Apply"])
        if GQ.FitButton then
            GQ:FitButton(page.applyBtn, 80, LEFT_W)
        end
    end
end

-- Five rows stay inside the list panel. A fixed 58 left the fifth box
-- hanging below the shade.
function Companion:LayoutRows()
    local page = self.page
    local right = page and page.right
    if not right or not page.rows then
        return
    end
    local height = right:GetHeight() or 0
    if height < 1 then
        return
    end
    local gap = ROW_GAP
    local rowH = math.floor((height - gap * (TOP_N - 1)) / TOP_N)
    if rowH > ROW_H then
        rowH = ROW_H
    end
    if rowH < 48 then
        rowH = 48
    end
    for i = 1, TOP_N do
        local row = page.rows[i]
        if row then
            row:SetHeight(rowH)
            row:ClearAllPoints()
            row:SetPoint("TOPLEFT", right, "TOPLEFT", 0, -((i - 1) * (rowH + gap)))
            row:SetPoint("RIGHT", right, "RIGHT", 0, 0)
        end
    end
end

function Companion:LastsText(pick)
    if (pick.span or 0) <= 0 then
        return pick.filtered and L["Not in your filtered top 5."] or L["Not in the top 5 of this slot."]
    end
    if pick.last and pick.last >= 60 then
        return pick.filtered and L["In your filtered top 5 through 60."] or L["Stays in the top 5 through level 60."]
    end
    local last = pick.last or EffectiveLevel()
    if pick.filtered then
        return string.format(L["In your filtered top 5 until %d."], last)
    end
    return string.format(L["Stays in the top 5 until level %d."], last)
end

function Companion:PaintRows(picks, reason)
    local page = self.page
    if not page then
        return
    end
    self:LayoutRows()
    for i = 1, TOP_N do
        page.rows[i]:Hide()
        page.rows[i].entry = nil
    end
    if not picks or #picks == 0 then
        local text
        if reason == "error" then
            text = L["This list could not be built. Click a view on the left to try again."]
        elseif reason == "until" then
            text = L["No hunt stays in the top 5 of its slot until that level. Lower the target level."]
        elseif reason == "invest" and self:CopperCap() > 0 then
            text = L["No hunt you can buy is at or under that cost. Raise the gold, silver, or copper."]
        else
            text = L["No hunts for this view right now."]
        end
        if reason ~= "error" then
            local state = self:FilterState()
            if state and (state.narrowed or state.lower) then
                text = text .. "\n\n" .. L["Your Log filters are applied. Turn off the switch above to see every hunt."]
            end
        end
        page.empty:SetText(text)
        page.empty:Show()
        return
    end
    page.empty:Hide()
    local width = page.right:GetWidth() or 0
    if width < 200 then
        width = RIGHT_W
    end
    local room = width - TEXT_LEFT - 8
    local mode = self:Mode()
    for i = 1, math.min(#picks, TOP_N) do
        local pick = picks[i]
        local entry = pick.entry
        local row = page.rows[i]
        row.entry = entry
        row.cutLines = {}
        row.icon:SetTexture(ItemIcon(entry.itemId))
        local name = (GQ.Data.ShownEntryName and GQ.Data:ShownEntryName(entry))
            or (GQ.Data.GetEntryDisplayName and GQ.Data:GetEntryDisplayName(entry))
            or entry.name
            or ""
        row.name:SetTextColor(QualityColor(entry.itemId))
        local slot = GQ.Data.SlotLabel and GQ.Data:SlotLabel(pick.slot) or pick.slot
        local rank = string.format(L["Rank #%d"], pick.rank) .. " · " .. tostring(slot)
        row.rank:SetText(rank)
        FitLine(row.name, name, room - TextWidth(row.rank) - 8)

        local parts = {}
        local price = self:PriceText(pick)
        if price ~= "" then
            parts[#parts + 1] = price
        end
        local extra = self:RowExtra(pick, mode)
        if type(extra) == "string" and extra ~= "" then
            parts[#parts + 1] = "|cffffd100" .. extra .. "|r"
        end
        if type(pick.partner) == "string" and pick.partner ~= "" then
            parts[#parts + 1] = pick.partner
        end
        local meta = table.concat(parts, " · ")
        if FitLine(row.meta, meta, room) then
            row.cutLines[#row.cutLines + 1] = meta
        end

        local upgrade = ""
        if type(pick.arrow) == "number" and pick.arrow > 0 and GQ.Data and GQ.Data.GearScoreDeltaText then
            upgrade = GQ.Data:GearScoreDeltaText(pick.arrow, 0)
        end
        row.upgrade:SetText(upgrade)
        local lasts
        if EffectiveLevel() >= 60 then
            lasts = string.format(L["GearQuest score: %d"], pick.index or 0)
            row.lasts:SetTextColor(0.45, 0.85, 0.45)
        else
            lasts = self:LastsText(pick)
            if (pick.span or 0) > 0 then
                row.lasts:SetTextColor(0.45, 0.85, 0.45)
            else
                row.lasts:SetTextColor(GREY[1], GREY[2], GREY[3])
            end
        end
        local taken = upgrade ~= "" and (TextWidth(row.upgrade) + 4) or 0
        if FitLine(row.lasts, lasts, room - taken) then
            row.cutLines[#row.cutLines + 1] = lasts
        end
        row:Show()
    end
end

-- A custom spec whose rows are still being scored.
function Companion:CustomSpecPending(start)
    local custom = GQ.Custom
    if not custom or not custom.Get then
        return false
    end
    local classFile = GQ.GetEffectiveClass and GQ:GetEffectiveClass()
    local spec = GQ.GetEffectiveSpec and GQ:GetEffectiveSpec()
    if not classFile or not spec or not custom:Get(classFile, spec) then
        return false
    end
    if custom._job then
        return true
    end
    if custom._built and custom._built[spec] then
        return false
    end
    if start and custom.EnsureBuilt then
        custom:EnsureBuilt(classFile, spec)
        return custom._job and true or false
    end
    return false
end

function Companion:ReleaseCustomCover()
    if GQ.Custom and GQ.Custom.NoteListPainted then
        GQ.Custom:NoteListPainted()
    end
end

function Companion:CancelBuild()
    self._buildGen = (self._buildGen or 0) + 1
    self._buildingKey = nil
    self._buildingGroup = nil
    self._buildingBackground = nil
    self:ReleaseProbes()
end

function Companion:ShowPicks(mode, picks)
    self._shownKey = self:ContextKeyFor(mode)
    self._shownMode = mode
    self._picks = picks
    self:HideWorking()
    self:PaintModes()
    self:PaintRows(picks, #picks == 0 and mode or nil)
    self:ReleaseCustomCover()
end

function Companion:ShowFailure(key)
    self._failedKey = key
    self._shownKey = nil
    self:HideWorking()
    if PageOpen() then
        self:PaintRows(nil, "error")
        self:ReleaseCustomCover()
    end
end

local function Report(err)
    local handler = geterrorhandler and geterrorhandler()
    if handler then
        pcall(handler, err)
    end
end

function Companion:Refresh()
    local log = GQ.Log
    local frame = log and log.frame
    if not frame then
        return
    end
    self:Ensure(frame)
    -- The companion page stays shown while the log window is closed. A
    -- reload with that tab selected must not start the hunt build.
    if not frame:IsShown() or not self.page or not self.page:IsShown() then
        return
    end
    CharDB().companionUsed = true
    self:WatchChanges()
    self:PaintModes()
    self:LayoutRows()
    local mode = self:Mode()
    local key = self:ContextKey()
    if self:CustomSpecPending(false) then
        if self._buildingKey ~= key then
            self:BuildList(mode, key, false)
        end
        self._buildingBackground = nil
        self:ShowLooking()
        return
    end
    local ok, cached = pcall(self.CachedPicks, self, mode)
    if not ok then
        self._pickCache = {}
        Report(cached)
        cached = nil
    end
    if cached then
        if self._buildingKey and self._buildingGroup ~= GroupOf(mode) then
            self:CancelBuild()
        end
        self:ShowPicks(mode, cached)
        return
    end
    if self._failedKey == key then
        self:ShowFailure(key)
        return
    end
    -- The same view after a bag, quest, or price change keeps its rows
    -- until the new ones are ready.
    local quiet = self._shownKey == key and self._shownMode == mode
    if not quiet then
        self._shownKey = nil
        self:ShowLooking()
    end
    self:ReleaseCustomCover()
    -- Opening the tab and the log refresh both ask for the list. Keep the
    -- build that is already running for this same view.
    if self._buildingKey == key then
        self._buildingBackground = nil
        return
    end
    -- First open in a session used to load the class catalog and the rank
    -- lists on the click frame, so the spinner never painted. Show it, then
    -- build one slot or one later level on each later frame. Cheap slots
    -- share a frame until the frame budget is spent.
    self:BuildList(mode, key, false)
end

function Companion:NoteChanged()
    self._changeStamp = (self._changeStamp or 0) + 1
    self:SchedulePreload()
end

function Companion:NoteQuestsChanged()
    self:NoteChanged()
end

function Companion:NoteObtainabilityChanged()
    if GQ.Log then
        GQ.Log._playerProf = nil
    end
    self:NoteChanged()
end

function Companion:NotePricesChanged()
    self._priceStamp = (self._priceStamp or 0) + 1
    self:SchedulePreload()
end

function Companion:WatchChanges()
    if GQ.Orders and GQ.Orders.WatchAuctionator then
        GQ.Orders:WatchAuctionator()
    end
    if self._watch then
        return
    end
    local watch = CreateFrame("Frame")
    self._watch = watch
    for _, event in ipairs({ "CURRENCY_DISPLAY_UPDATE", "HONOR_XP_UPDATE", "PLAYER_PVP_RANK_CHANGED" }) do
        if GQ.RegisterEvent then
            GQ.RegisterEvent(watch, event)
        end
    end
    watch:SetScript("OnEvent", function()
        Companion:NoteChanged()
    end)
end

-- Login, a level, and a spec change build the selected companion list in the
-- background for a character who has opened the page. Other characters pay
-- nothing for it.
function Companion:SchedulePreload()
    if not (GearQuestForeverCharDB and GearQuestForeverCharDB.companionUsed) and not PageOpen() then
        return
    end
    if self._preloadScheduled then
        return
    end
    self._preloadScheduled = true
    local function start()
        Companion._preloadScheduled = nil
        Companion:Preload()
    end
    if not After(0.4, start) then
        start()
    end
end

function Companion:Preload()
    if PageOpen() then
        self:Refresh()
        return
    end
    if not (GearQuestForeverCharDB and GearQuestForeverCharDB.companionUsed) then
        return
    end
    self:WatchChanges()
    local mode = self:Mode()
    local key = self:ContextKeyFor(mode)
    if self._buildingKey == key or self._failedKey == key then
        return
    end
    local ok, cached = pcall(self.CachedPicks, self, mode)
    if not ok then
        self._pickCache = {}
        cached = nil
    end
    if cached then
        if self._buildingKey then
            self:CancelBuild()
        end
        return
    end
    self:BuildList(mode, key, true)
end

-- Look again for worn pieces the client had not loaded.
function Companion:RetryPending(stored)
    self._pendingTries = (self._pendingTries or 0) + 1
    if self._pendingTries > 6 then
        return
    end
    for _, itemId in ipairs(stored.pending) do
        if GQ.Equip and GQ.Equip.RequestItemInfo then
            GQ.Equip:RequestItemInfo(itemId, true)
        end
    end
    After(3, function()
        if Companion._pickCache and Companion._pickCache[stored.group] == stored then
            Companion:SchedulePreload()
            for _, itemId in ipairs(stored.pending) do
                if ItemLoaded(itemId) then
                    return
                end
            end
            Companion:RetryPending(stored)
        end
    end)
end

function Companion:BuildList(mode, key, background)
    self:CancelBuild()
    self._buildingKey = key
    local group = GroupOf(mode)
    self._buildingGroup = group
    self._buildingBackground = background and true or nil
    local gen = self._buildGen
    local level = EffectiveLevel()
    local data, log = GQ.Data, GQ.Log
    local slots = {}
    local bySlot, checks, pending = {}, {}, {}
    local index, waited = 0, 0
    local phase = "ready"
    local ctx, identity, stamp, probe
    local step

    local function later(delay)
        if not After(delay or 0, function()
            if Companion._buildingBackground then
                After(0, step)
            else
                step()
            end
        end) then
            step()
        end
    end

    local function restart()
        Companion:CancelBuild()
        Companion._restarts = (Companion._restarts or 0) + 1
        if Companion._restarts > 5 then
            Companion._restarts = nil
            Companion:ShowFailure(Companion:ContextKeyFor(group))
            return
        end
        if PageOpen() then
            Companion:Refresh()
        else
            Companion:SchedulePreload()
        end
    end

    local function finishBuild()
        if Companion:ContextKeyFor(group) ~= key then
            restart()
            return
        end
        Companion._restarts = nil
        Companion._buildingKey = nil
        Companion._buildingGroup = nil
        Companion._buildingBackground = nil
        Companion:ReleaseProbes()
        local stored = { key = key, group = group, stamp = stamp, level = level, bySlot = bySlot, checks = checks }
        if #pending > 0 then
            stored.pending = pending
        else
            Companion._pendingTries = nil
        end
        Companion:StorePicks(group, stored)
        if group == "now" then
            Companion:RememberMaxLast(bySlot)
        end
        if stored.pending then
            Companion:RetryPending(stored)
        end
        if PageOpen() then
            Companion:Refresh()
        end
    end

    local function work()
        local started = debugprofilestop and debugprofilestop() or 0
        local budget = Companion._buildingBackground and 4 or FRAME_MS
        local function spent()
            if not debugprofilestop then
                return true
            end
            return (debugprofilestop() - started) >= budget
        end
        if identity and (identity ~= Companion:IdentityKey() or Companion._rankCtx ~= ctx or Companion:CustomSpecPending(false)) then
            restart()
            return
        end
        while true do
            if phase == "ready" then
                phase = "class"
                later()
                return
            elseif phase == "class" then
                local classFile = GQ.GetEffectiveClass and GQ:GetEffectiveClass()
                if data and data.EnsureClassLoaded and classFile then
                    data:EnsureClassLoaded(classFile)
                end
                if group ~= "invest" and not Simulating() and data.CompletedQuestMarks then
                    data:CompletedQuestMarks()
                    if log.EnsureCoordinateWatch then
                        log:EnsureCoordinateWatch()
                    end
                end
                phase = "custom"
                later()
                return
            elseif phase == "custom" then
                if Companion:CustomSpecPending(true) then
                    if not After(0.25, step) then
                        Companion:CancelBuild()
                        Companion:HideWorking()
                    end
                    return
                end
                -- Loading the class or the custom spec changes the key.
                key = Companion:ContextKeyFor(group)
                Companion._buildingKey = key
                level = EffectiveLevel()
                identity = Companion:IdentityKey()
                ctx = Companion:RankContext()
                slots = data.WarmSlotNames and data:WarmSlotNames() or data.BASE_SLOTS or {}
                if PageOpen() and GroupOf(Companion:Mode()) == group then
                    Companion:ReleaseCustomCover()
                end
                phase = "worn"
            elseif phase == "worn" then
                local missing = false
                for i = 1, #slots do
                    for _, itemId in ipairs(Companion:UnloadedWorn(slots[i]) or {}) do
                        missing = true
                        if waited == 0 and GQ.Equip.RequestItemInfo then
                            GQ.Equip:RequestItemInfo(itemId, true)
                        end
                    end
                end
                if missing and waited < WORN_WAIT and Companion._wornGaveUp ~= key and After(0.25, step) then
                    waited = waited + 1
                    return
                end
                if waited > 0 then
                    data._gearScoreCache = nil
                end
                Companion._wornGaveUp = missing and key or nil
                stamp = Companion:ChangeStamp(group)
                phase = "rows"
                index = 0
            elseif phase == "rows" then
                index = index + 1
                local slotName = slots[index]
                if slotName then
                    local rows, missing = Companion:CollectSlot(group, level, slotName, checks)
                    bySlot[slotName] = rows
                    for _, itemId in ipairs(missing or {}) do
                        pending[#pending + 1] = itemId
                    end
                else
                    index = 1
                    probe = level
                    phase = "longevity"
                end
            elseif phase == "longevity" then
                local slotName = slots[index]
                if not slotName then
                    phase = "finish"
                else
                    local rows = bySlot[slotName]
                    local nextLevel = rows and #rows > 0 and Companion:FillSlotLongevitySlice(slotName, rows, level, probe, ctx, spent)
                    if nextLevel then
                        probe = nextLevel
                    else
                        index = index + 1
                        probe = level
                    end
                end
            else
                finishBuild()
                return
            end
            if spent() then
                later()
                return
            end
        end
    end

    step = function()
        if Companion._buildGen ~= gen then
            return
        end
        local ok, err = pcall(work)
        if not ok then
            Companion:CancelBuild()
            Companion._rankCtx = nil
            Companion:ShowFailure(key)
            Report(err)
        end
    end
    later()
end

function Companion:ApplyPage(frame, pageName)
    self:Ensure(frame)
    if not self.page then
        return
    end
    if pageName == "companion" then
        if not self.page:IsShown() then
            self._failedKey = nil
        end
        -- The player found the page, so the note has done its job.
        if self._introTip and self._introTip:IsShown() then
            self:HideIntro()
        end
        self.page:Show()
        self:Refresh()
    else
        self:ResetInputs()
        self.page:Hide()
        self._shownKey = nil
        if self._buildingKey then
            self._buildingBackground = true
        end
        self:HideWorking()
    end
end

local function IntroUI()
    GearQuestForeverDB = GearQuestForeverDB or {}
    GearQuestForeverDB.ui = GearQuestForeverDB.ui or {}
    return GearQuestForeverDB.ui
end

-- The note appears once per account. It is saved the moment it shows, so
-- closing the log, a /reload, or another character does not bring it back.
function Companion:IntroSeen()
    return IntroUI().companionIntroSeen and true or false
end

function Companion:MarkIntroSeen()
    IntroUI().companionIntroSeen = true
end

function Companion:HideIntro()
    self._introWaitGen = (self._introWaitGen or 0) + 1
    self._introWaiting = nil
    local tip = self._introTip
    if not tip then
        return
    end
    if tip.fade then
        tip.fade:Stop()
    end
    tip:Hide()
end

function Companion:EnsureIntro()
    if self._introTip then
        return self._introTip
    end
    local tip = CreateFrame("Frame", "GearQuestCompanionIntro", UIParent)
    tip:SetSize(240, 168)
    tip:SetFrameStrata("TOOLTIP")
    tip:SetFrameLevel(200)
    tip:SetClampedToScreen(true)
    tip:EnableMouse(true)
    tip:Hide()
    tip:SetAlpha(0)

    local bg = tip:CreateTexture(nil, "BACKGROUND")
    bg:SetAllPoints()
    bg:SetTexture("Interface\\Buttons\\WHITE8X8")
    bg:SetVertexColor(0.08, 0.07, 0.05, 0.96)
    tip.bg = bg

    local edge = tip:CreateTexture(nil, "BORDER")
    edge:SetPoint("TOPLEFT", tip, "TOPLEFT", 0, 0)
    edge:SetPoint("BOTTOMRIGHT", tip, "BOTTOMRIGHT", 0, 0)
    edge:SetTexture("Interface\\Buttons\\WHITE8X8")
    edge:SetVertexColor(0.78, 0.61, 0.43, 0.9)
    tip.edge = edge
    local inset = tip:CreateTexture(nil, "ARTWORK")
    inset:SetPoint("TOPLEFT", tip, "TOPLEFT", 1, -1)
    inset:SetPoint("BOTTOMRIGHT", tip, "BOTTOMRIGHT", -1, 1)
    inset:SetTexture("Interface\\Buttons\\WHITE8X8")
    inset:SetVertexColor(0.08, 0.07, 0.05, 0.96)

    -- Same tail as the portrait guide, turned to point left at the Companion handle.
    local tail = tip:CreateTexture(nil, "BACKGROUND", nil, -1)
    tail:SetTexture("Interface\\AddOns\\" .. ADDON_NAME .. "\\Art\\GQ-GuideTail.png")
    tail:SetSize(28, 18)
    if tail.SetRotation then
        tail:SetRotation(-math.pi / 2)
    end
    tail:SetPoint("RIGHT", tip, "LEFT", 8, 0)
    tip.tail = tail

    local title = tip:CreateFontString(nil, "OVERLAY", "GameFontNormal")
    title:SetPoint("TOPLEFT", tip, "TOPLEFT", 10, -10)
    title:SetPoint("RIGHT", tip, "RIGHT", -28, 0)
    title:SetJustifyH("LEFT")
    title:SetWordWrap(false)
    title:SetText(L["Introducing GearQuest Companion"])
    title:SetTextColor(GOLD[1], GOLD[2], GOLD[3])
    tip.title = title

    local body = tip:CreateFontString(nil, "OVERLAY", "GameFontNormal")
    body:SetPoint("TOPLEFT", title, "BOTTOMLEFT", 0, -6)
    body:SetPoint("RIGHT", tip, "RIGHT", -10, 0)
    body:SetJustifyH("LEFT")
    body:SetWordWrap(true)
    body:SetText(L["The Companion is tailored to you for when you are on the go and only need a quick look at the few items you can get now. Those items stay relevant for longer, and they are still among your best options for a slot."])
    body:SetTextColor(0.92, 0.88, 0.78)
    tip.body = body

    local close = CreateFrame("Button", nil, tip, "UIPanelCloseButton")
    close:SetPoint("TOPRIGHT", tip, "TOPRIGHT", 2, 2)
    close:SetScript("OnClick", function()
        Companion:MarkIntroSeen()
        Companion:HideIntro()
    end)
    tip.close = close

    local fade = tip:CreateAnimationGroup()
    local alpha = fade:CreateAnimation("Alpha")
    alpha:SetFromAlpha(0)
    alpha:SetToAlpha(1)
    alpha:SetDuration(INTRO_FADE)
    fade:SetScript("OnFinished", function()
        tip:SetAlpha(1)
    end)
    tip.fade = fade

    self._introTip = tip
    return tip
end

function Companion:SizeIntro(tip)
    tip = tip or self._introTip
    if not tip or not tip.title or not tip.body then
        return
    end
    -- Measure the title unconstrained, then size the note to that length.
    tip.title:ClearAllPoints()
    tip.title:SetPoint("TOPLEFT", tip, "TOPLEFT", 10, -10)
    local titleW = tip.title:GetStringWidth() or 0
    if titleW < 8 then
        titleW = 210
    end
    tip:SetWidth(math.ceil(titleW) + 10 + 28)
    tip.title:SetPoint("RIGHT", tip, "RIGHT", -28, 0)
    -- The body wraps to the title width. Give it that width before measuring.
    tip.body:ClearAllPoints()
    tip.body:SetPoint("TOPLEFT", tip.title, "BOTTOMLEFT", 0, -6)
    tip.body:SetWidth(math.max(40, tip:GetWidth() - 20))
    local titleH = tip.title:GetStringHeight() or 0
    if titleH < 8 then
        titleH = 14
    end
    local bodyH = tip.body:GetStringHeight() or 0
    -- A long paragraph that still measures as one line has not wrapped yet.
    if bodyH < 40 then
        bodyH = 140
        if not tip._heightTried and C_Timer and C_Timer.After then
            tip._heightTried = true
            C_Timer.After(0, function()
                if not Companion._introTip or not Companion._introTip:IsShown() then
                    return
                end
                local log = GQ.Log
                if not log or not log.frame or not log.frame:IsShown() then
                    Companion:HideIntro()
                    return
                end
                Companion._introTip._heightTried = nil
                Companion:PlaceIntro(log.frame)
            end)
        end
    end
    tip:SetHeight(10 + titleH + 6 + bodyH + 12)
end

function Companion:PlaceIntro(frame)
    if not frame or not frame:IsShown() then
        self:HideIntro()
        return
    end
    local tip = self:EnsureIntro()
    self:SizeIntro(tip)
    local tab = frame and frame.tabCompanion
    tip:ClearAllPoints()
    if tab then
        tip:SetPoint("LEFT", tab, "RIGHT", 22, 0)
    elseif frame then
        tip:SetPoint("LEFT", frame, "RIGHT", 10, 80)
    end
end

function Companion:ShowIntro(frame)
    if self:IntroSeen() or not frame or not frame:IsShown() then
        return
    end
    local tip = self._introTip or self:EnsureIntro()
    self:MarkIntroSeen()
    tip:SetAlpha(0)
    tip:Show()
    self:PlaceIntro(frame)
    if tip.fade then
        tip.fade:Stop()
        tip.fade:Play()
    else
        tip:SetAlpha(1)
    end
end

function Companion:OnLogShown(frame)
    if not frame then
        return
    end
    if self._introTip and self._introTip:IsShown() then
        self:PlaceIntro(frame)
        return
    end
    if self:IntroSeen() or self._introWaiting then
        return
    end
    self._introWaiting = true
    local gen = self._introWaitGen or 0
    if not C_Timer or not C_Timer.After then
        self._introWaiting = false
        self:ShowIntro(frame)
        return
    end
    C_Timer.After(INTRO_DELAY, function()
        if gen ~= (Companion._introWaitGen or 0) then
            return
        end
        Companion._introWaiting = false
        if Companion:IntroSeen() then
            return
        end
        local log = GQ.Log
        if not log or not log.frame or not log.frame:IsShown() then
            return
        end
        -- The one showing waits until the tutorial is closed.
        local guide = GQ.PortraitGuide
        if guide and (guide._waiting or (guide.bubble and guide.bubble:IsShown())) then
            Companion:OnLogShown(log.frame)
            return
        end
        Companion:ShowIntro(log.frame)
    end)
end

function Companion:OnLogHidden()
    self:HideIntro()
    self._failedKey = nil
    self:ResetInputs()
    if self._buildingKey then
        self._buildingBackground = true
    end
end
