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
local ROW_GAP = 6
local LEVELS_PER_FRAME = 3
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

local function WornUpgradeDelta(entry, slotName)
    if GQ.IsPreviewEnabled and GQ:IsPreviewEnabled() then
        return entry and entry.pipelineScore or 0
    end
    if not entry or not GQ.Data or not GQ.Data.GearScoreUpgradeDelta then
        return nil
    end
    local delta = GQ.Data:GearScoreUpgradeDelta(entry, slotName)
    if type(delta) ~= "number" then
        return nil
    end
    return delta
end

local function BeatsWorn(entry, slotName)
    local delta = WornUpgradeDelta(entry, slotName)
    if delta == nil then
        return true, 0
    end
    return delta > 0, delta
end

-- The green number on the row. A missing arrow falls back to the raw gap.
local function UpgradeSize(row)
    if row and type(row.arrow) == "number" then
        return row.arrow
    end
    return (row and row.delta) or 0
end

-- A two-hander and a one-hand pair share one scale. The score is the weapon
-- set this hunt would leave you wearing, not the piece's place on one hand.
local function WeaponLoadoutView(entry)
    local data = GQ.Data
    if not data or not entry or not data.WeaponLoadoutPipelineDelta or not data.WornWeaponHands then
        return nil
    end
    local delta, worn = data:WeaponLoadoutPipelineDelta(entry)
    if not worn or type(delta) ~= "number" then
        return nil
    end
    local mainScore, offScore, mainIsTwo = data:WornWeaponHands()
    if type(mainScore) ~= "number" then
        return nil
    end
    local wornLoadout = mainIsTwo and mainScore or (mainScore + (offScore or 0))
    local candidate = wornLoadout + delta
    local best = data.BestWeaponLoadoutScore and data:BestWeaponLoadoutScore() or 0
    local top = best
    if wornLoadout > top then
        top = wornLoadout
    end
    if candidate > top then
        top = candidate
    end
    local index = data:GearScoreIndex(candidate, 0, top)
    return index
end

local function WeaponItemKey(row)
    local entry = row and row.entry
    if not entry or not entry.itemId then
        return nil
    end
    local slot = row.slot
    if slot ~= "MainHand" and slot ~= "SecondaryHand" then
        return nil
    end
    return tostring(entry.itemId) .. "\0" .. tostring(entry.suffix or "")
end

-- One quest, one drop, or one unique weapon is one row, even when that
-- one-hander can sit in either hand.
local function CollapseSameWeapon(rows)
    local bestAt = {}
    local out = {}
    for i = 1, #rows do
        local row = rows[i]
        local key = WeaponItemKey(row)
        if not key then
            out[#out + 1] = row
        else
            local at = bestAt[key]
            if not at then
                bestAt[key] = #out + 1
                out[#out + 1] = row
            else
                local prev = out[at]
                if (row.span or 0) > (prev.span or 0)
                    or ((row.span or 0) == (prev.span or 0) and UpgradeSize(row) > UpgradeSize(prev)) then
                    out[at] = row
                end
            end
        end
    end
    return out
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

function Companion:Mode()
    GearQuestForeverDB = GearQuestForeverDB or {}
    GearQuestForeverDB.ui = GearQuestForeverDB.ui or {}
    local mode = GearQuestForeverDB.ui.companionMode or "now"
    if mode == "cheap" then
        mode = "invest"
        GearQuestForeverDB.ui.companionMode = mode
    end
    for i = 1, #self.MODES do
        if self.MODES[i].id == mode then
            return mode
        end
    end
    return "now"
end

function Companion:SetMode(mode)
    GearQuestForeverDB = GearQuestForeverDB or {}
    GearQuestForeverDB.ui = GearQuestForeverDB.ui or {}
    GearQuestForeverDB.ui.companionMode = mode or "now"
    self:Refresh()
end

function Companion:TargetLevel()
    GearQuestForeverCharDB = GearQuestForeverCharDB or {}
    local level = tonumber(GearQuestForeverCharDB.companionTarget)
    local now = EffectiveLevel()
    if not level then
        return math.min(60, now)
    end
    if level < now then
        level = now
    end
    if level > 60 then
        level = 60
    end
    return math.floor(level)
end

function Companion:ApplyInputs()
    local page = self.page
    if not page then
        return
    end
    local mode = self:Mode()
    if mode == "until" and page.untilBox then
        self:SetTargetLevel(page.untilBox:GetText())
        page.untilBox:ClearFocus()
    elseif mode == "invest" and page.goldBox then
        self:SetCopperCap(page.goldBox:GetText(), page.silverBox and page.silverBox:GetText(), page.copperBox and page.copperBox:GetText())
        page.goldBox:ClearFocus()
        if page.silverBox then
            page.silverBox:ClearFocus()
        end
        if page.copperBox then
            page.copperBox:ClearFocus()
        end
    end
    self._pickKey = nil
    self:Refresh()
end

function Companion:SetTargetLevel(level)
    GearQuestForeverCharDB = GearQuestForeverCharDB or {}
    local n = tonumber(level)
    if not n then
        GearQuestForeverCharDB.companionTarget = nil
        return
    end
    if n < 1 then
        n = 1
    end
    if n > 60 then
        n = 60
    end
    GearQuestForeverCharDB.companionTarget = math.floor(n)
end

function Companion:CopperCap()
    GearQuestForeverCharDB = GearQuestForeverCharDB or {}
    local copper = tonumber(GearQuestForeverCharDB.companionCopper)
    if copper and copper >= 0 then
        return math.floor(copper)
    end
    local gold = tonumber(GearQuestForeverCharDB.companionGold)
    if gold and gold > 0 then
        return math.floor(gold) * 10000
    end
    return 0
end

function Companion:SetCopperCap(gold, silver, copper)
    GearQuestForeverCharDB = GearQuestForeverCharDB or {}
    local g = math.max(0, math.floor(tonumber(gold) or 0))
    local s = math.max(0, math.floor(tonumber(silver) or 0))
    local c = math.max(0, math.floor(tonumber(copper) or 0))
    GearQuestForeverCharDB.companionCopper = (g * 10000) + (s * 100) + c
    GearQuestForeverCharDB.companionGold = g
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

function Companion:ItemPrice(itemId)
    if not self:AuctionReady() then
        return nil
    end
    return GQ.Orders:UnitPrice(itemId)
end

function Companion:VendorCopper(entry)
    local data = GQ.Data
    local row = data and data.vendorCost and entry and entry.itemId and data.vendorCost[entry.itemId]
    if type(row) ~= "table" then
        return nil
    end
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

local function PlayerHonor()
    if type(GetHonorCurrency) == "function" then
        local ok, amount = pcall(GetHonorCurrency)
        if ok and type(amount) == "number" then
            return amount
        end
    end
    return nil
end

local function TokenCount(tokenId)
    tokenId = tonumber(tokenId)
    if not tokenId then
        return nil
    end
    if C_CurrencyInfo and C_CurrencyInfo.GetCurrencyInfo then
        local ok, info = pcall(C_CurrencyInfo.GetCurrencyInfo, tokenId)
        if ok and type(info) == "table" and type(info.quantity) == "number" and info.quantity > 0 then
            return info.quantity
        end
    end
    if GetItemCount then
        local ok, count = pcall(GetItemCount, tokenId)
        if ok and type(count) == "number" then
            return count
        end
    end
    return nil
end

function Companion:VendorBuyableNow(entry, mode)
    if SourceOf(entry) ~= "vendor" then
        return false
    end
    local log = GQ.Log
    if log and log.EntryBlockedToday and log:EntryBlockedToday(entry) then
        return false
    end
    local data = GQ.Data
    local fact = data and data.GetItemFact and entry.itemId and data:GetItemFact(entry.itemId)
    local pvpRank = fact and fact.pvpRank
    if (type(pvpRank) ~= "string" or pvpRank == "") and data and data.PvpRankLabel then
        pvpRank = data:PvpRankLabel(entry.name or (fact and fact.name))
    end
    if type(pvpRank) == "string" and pvpRank ~= "" and log and log.PlayerPvpRank then
        local need = tonumber(pvpRank:match("%(Rank (%d+)%)$"))
        local have = log:PlayerPvpRank()
        if need and type(have) == "number" and have < need then
            return false
        end
    end
    local cost = data and data.vendorCost and entry.itemId and data.vendorCost[entry.itemId]
    if type(cost) == "table" then
        local honor = tonumber(cost.honor)
        if honor and honor > 0 then
            local have = PlayerHonor()
            if type(have) == "number" and have < honor then
                return false
            end
        end
        if type(cost.tokens) == "table" then
            for i = 1, #cost.tokens do
                local token = cost.tokens[i]
                local need = token and tonumber(token[1])
                local tokenId = token and tonumber(token[3])
                if need and need > 0 and tokenId then
                    local have = TokenCount(tokenId)
                    if type(have) == "number" and have < need then
                        return false
                    end
                end
            end
        end
    end
    local copper = self:VendorCopper(entry)
    if mode == "invest" and copper and GetMoney and GetMoney() < copper then
        return false
    end
    return true
end

function Companion:InvestOffer(entry, mode)
    local vendorOk = self:VendorBuyableNow(entry, mode)
    local vendorPrice = vendorOk and self:VendorCopper(entry) or nil
    local ahPrice
    if IsBindOnEquip(entry.itemId) then
        ahPrice = self:ItemPrice(entry.itemId)
    end
    if mode == "invest" then
        local cap = self:CopperCap()
        if cap > 0 then
            if vendorPrice and vendorPrice > cap then
                vendorPrice = nil
                vendorOk = false
            end
            if ahPrice and ahPrice > cap then
                ahPrice = nil
            end
            if not vendorOk and not ahPrice then
                return nil
            end
            if vendorOk and not vendorPrice and not ahPrice then
                return nil
            end
        elseif not vendorOk and not ahPrice then
            return nil
        end
    elseif not vendorOk and not ahPrice then
        return nil
    end
    if vendorPrice and ahPrice then
        if ahPrice < vendorPrice then
            return ahPrice, "ah"
        end
        return vendorPrice, "vendor"
    end
    if vendorOk then
        return vendorPrice, "vendor"
    end
    if ahPrice then
        return ahPrice, "ah"
    end
    return nil
end

function Companion:RankContextKey()
    local spec = GQ.GetEffectiveSpec and GQ:GetEffectiveSpec() or ""
    local hand = GQ.Log and GQ.Log.WeaponHeaderKind and GQ.Log:WeaponHeaderKind() or ""
    return table.concat({
        tostring(GQ.GetEffectiveClass and GQ:GetEffectiveClass() or ""),
        tostring(GQ.GetEffectiveFaction and GQ:GetEffectiveFaction() or ""),
        tostring(spec),
        tostring(hand),
    }, ":")
end

-- One level's rows for this slot, spec, and faction. Longevity asks for each
-- later level on its own. The full band list materializes every stored row
-- for the slot, and that first walk is the hitch on the first companion list.
function Companion:SlotPoolAtLevel(slotName, level)
    local key = self:RankContextKey()
    if self._slotPoolKey ~= key then
        self._slotPoolKey = key
        self._slotPool = {}
        self._top5Cache = {}
    end
    local cacheKey = tostring(slotName) .. ":" .. tostring(level)
    local cached = self._slotPool[cacheKey]
    if cached then
        return cached
    end
    local data = GQ.Data
    local equip = GQ.Equip
    local log = GQ.Log
    local pool = {}
    local seen = {}
    if not data or not (data.GetClassSlotEntryListAtLevel or data.GetClassSlotEntryList) then
        self._slotPool[cacheKey] = pool
        return pool
    end
    local handKind
    if log and log.RankListCacheKey then
        _, handKind = log:RankListCacheKey(slotName)
    end
    local function collect()
        for _, slotKey in ipairs(data:GetCandidateSlotKeys(slotName) or { slotName }) do
            local list
            if data.GetClassSlotEntryListAtLevel then
                list = data:GetClassSlotEntryListAtLevel(slotKey, level)
            else
                list = data:GetClassSlotEntryList(slotKey, true)
            end
            for _, entry in ipairs(list or {}) do
                if entry and entry.id
                    and data:ShouldShowEntry(entry)
                    and (not entry.classes or entry.classes[GQ:GetEffectiveClass()])
                    and (not entry.factions or entry.factions[GQ:GetEffectiveFaction()])
                    and (not equip or not equip.EntryMatchesSpec or equip:EntryMatchesSpec(entry))
                    and (not equip or not equip.EntryArmorIsWearable or equip:EntryArmorIsWearable(entry, slotName))
                    and not (data.DropsTwoHandWeapon and data:DropsTwoHandWeapon(entry))
                    and not (data.DropsNonDagger and data:DropsNonDagger(entry))
                    and (not handKind or not log or not log.EntryInWeaponHand or log:EntryInWeaponHand(entry, slotName, handKind)) then
                    local seenKey = (EntryKey(entry) or "") .. "\0"
                        .. tostring(entry.minLevel or 0) .. "\0"
                        .. tostring(entry.maxLevel or 0)
                    if seenKey ~= "\0\0" and not seen[seenKey] then
                        seen[seenKey] = true
                        pool[#pool + 1] = entry
                    end
                end
            end
        end
    end
    if equip and equip.WithoutItemPrime then
        equip:WithoutItemPrime(collect)
    else
        collect()
    end
    self._slotPool[cacheKey] = pool
    return pool
end

function Companion:PassesMode(entry, mode, level)
    local src = SourceOf(entry)
    if mode == "quest" then
        if src ~= "quest_reward" then
            return false
        end
        return FactReq(entry) <= level
    end
    if mode == "dungeon" then
        if src ~= "boss_drop" and src ~= "raid_trash" then
            return false
        end
        return FactReq(entry) <= level
    end
    if mode == "invest" then
        return self:InvestOffer(entry, mode) ~= nil
    end
    return true
end

function Companion:CollectSlot(mode, level, slotName)
    local log = GQ.Log
    if not log or not log.GetSlotRankList or not slotName then
        return {}
    end
    local handKind
    if log.RankListCacheKey then
        _, handKind = log:RankListCacheKey(slotName)
    end
    local list = log:GetSlotRankList(slotName, handKind, true) or {}
    local rows = {}
    local invest = mode == "invest"
    local limit = invest and #list or math.min(TOP5, #list)
    for i = 1, limit do
        local entry = list[i]
        local beats, delta = BeatsWorn(entry, slotName)
        if entry and HuntOpen(entry, slotName) and beats and self:PassesMode(entry, mode, level) then
            local price, buyKind
            if invest then
                price, buyKind = self:InvestOffer(entry, mode)
            end
            local index, arrow
            if GQ.Data and GQ.Data.GearScoreContext then
                local ctx = GQ.Data:GearScoreContext(slotName, handKind)
                if ctx then
                    if GQ.Data.GearScoreIndex then
                        local indexScore = entry.pipelineScore
                        if GQ.Data.EntryIsDamagingWeapon and GQ.Data:EntryIsDamagingWeapon(entry) then
                            local shown = GQ.Data:DisplayedWeaponScore(entry)
                            if type(shown) == "number" then
                                indexScore = shown
                            end
                        end
                        index = GQ.Data:GearScoreIndex(indexScore, ctx.minScore, ctx.maxScore)
                    end
                    if GQ.Data.GearScoreArrowDelta then
                        arrow = GQ.Data:GearScoreArrowDelta(entry, ctx)
                    end
                    local loadoutIndex = WeaponLoadoutView(entry)
                    if loadoutIndex then
                        index = loadoutIndex
                    elseif (not arrow or arrow <= 0) and ctx.empty and index then
                        -- An empty slot has no worn baseline. The upgrade is the
                        -- piece's own GearQuest score, the same as the tooltip.
                        arrow = index
                    end
                end
            end
            local partner
            if GQ.Log and GQ.Log.OffHandPairNote then
                partner = GQ.Log:OffHandPairNote(entry)
            end
            rows[#rows + 1] = {
                entry = entry,
                slot = slotName,
                rank = i,
                score = entry.pipelineScore or 0,
                delta = delta or 0,
                index = index,
                arrow = arrow,
                partner = partner,
                price = price,
                buyKind = buyKind,
            }
        end
    end
    return rows
end

function Companion:EquipKey()
    if not GQ.Data or not GQ.Data.GearScoreEquipKey then
        return ""
    end
    local slots = GQ.Data.WarmSlotNames and GQ.Data:WarmSlotNames() or GQ.Data.BASE_SLOTS or {}
    local parts = {}
    for i = 1, #slots do
        parts[i] = GQ.Data:GearScoreEquipKey(slots[i])
    end
    return table.concat(parts, "|")
end

function Companion:ContextKey()
    local spec = GQ.GetEffectiveSpec and GQ:GetEffectiveSpec() or ""
    return table.concat({
        tostring(EffectiveLevel()),
        tostring(GQ.GetEffectiveClass and GQ:GetEffectiveClass() or ""),
        tostring(GQ.GetEffectiveFaction and GQ:GetEffectiveFaction() or ""),
        tostring(spec),
        tostring(GQ.Log and GQ.Log.WeaponHeaderKind and GQ.Log:WeaponHeaderKind() or ""),
        self:Mode(),
        tostring(self:TargetLevel()),
        tostring(self:CopperCap()),
        self:AuctionReady() and "scan" or "noscan",
        self:Mode() == "invest" and tostring(GetMoney and GetMoney() or 0) or "",
        Companion:EquipKey(),
    }, ":")
end

function Companion:Top5KeysAtLevel(slotName, level)
    local cacheKey = tostring(slotName) .. ":" .. tostring(level)
    self._top5Cache = self._top5Cache or {}
    local cached = self._top5Cache[cacheKey]
    if cached then
        return cached
    end
    local data = GQ.Data
    local grace = (GQ.Equip and GQ.Equip.LEVEL_GRACE) or 0
    local bandPool = {}
    for _, entry in ipairs(self:SlotPoolAtLevel(slotName, level)) do
        local minLevel = entry.minLevel or 1
        local maxLevel = entry.maxLevel or level
        if level >= minLevel and level <= (maxLevel + grace) then
            local req = FactReq(entry)
            if not (req > 1 and req > level) then
                bandPool[#bandPool + 1] = entry
            end
        end
    end
    local activeMin, activeMax = data:SelectActiveBand(bandPool, level)
    local ranked = {}
    for i = 1, #bandPool do
        local entry = bandPool[i]
        local keep = false
        if entry.foreverDelta then
            keep = level >= (entry.minLevel or 1) and level <= (entry.maxLevel or level)
        elseif activeMin and (entry.minLevel or 1) == activeMin then
            keep = (not activeMax) or (entry.maxLevel or activeMax) == activeMax
        end
        if keep then
            ranked[#ranked + 1] = entry
        end
    end
    ranked = data:DeduplicateEntriesByItem(ranked) or ranked
    local log = GQ.Log
    local scores = log and log.WeaponCompareScoreMap and log:WeaponCompareScoreMap(ranked) or nil
    table.sort(ranked, function(a, b)
        local rankA = a.curatedRank or 99
        local rankB = b.curatedRank or 99
        if rankA ~= rankB then
            return rankA < rankB
        end
        local scoreA = (scores and scores[a]) or a.pipelineScore or 0
        local scoreB = (scores and scores[b]) or b.pipelineScore or 0
        if scoreA ~= scoreB then
            return scoreA > scoreB
        end
        return (a.itemId or 0) < (b.itemId or 0)
    end)
    local keys = {}
    for i = 1, math.min(TOP5, #ranked) do
        local key = EntryKey(ranked[i])
        if key then
            keys[key] = true
        end
    end
    self._top5Cache[cacheKey] = keys
    return keys
end

function Companion:LastTop5FromCache(entry, fromLevel, keysByLevel)
    local key = EntryKey(entry)
    local last = fromLevel - 1
    for level = fromLevel, 60 do
        local keys = keysByLevel[level]
        if keys and key and keys[key] then
            last = level
        else
            break
        end
    end
    return last
end

function Companion:FinishPicks(mode, level, bySlot)
    local target = 60
    if mode == "until" then
        target = self:TargetLevel()
    end
    if mode == "invest" then
        local seen = {}
        local unique = {}
        local flat = {}
        for _, rows in pairs(bySlot) do
            for i = 1, #rows do
                flat[#flat + 1] = rows[i]
            end
        end
        table.sort(flat, function(a, b)
            if (a.span or 0) ~= (b.span or 0) then
                return (a.span or 0) > (b.span or 0)
            end
            if UpgradeSize(a) ~= UpgradeSize(b) then
                return UpgradeSize(a) > UpgradeSize(b)
            end
            if a.score ~= b.score then
                return a.score > b.score
            end
            return (a.entry.itemId or 0) < (b.entry.itemId or 0)
        end)
        flat = CollapseSameWeapon(flat)
        for i = 1, #flat do
            local row = flat[i]
            if not seen[row.slot] then
                seen[row.slot] = true
                unique[#unique + 1] = row
                if #unique >= TOP_N then
                    break
                end
            end
        end
        return unique
    end
    local chosen = {}
    for _, rows in pairs(bySlot) do
        local best
        for i = 1, #rows do
            local row = rows[i]
            if mode ~= "until" or (row.last or 0) >= target then
                if not best or (row.span or 0) > (best.span or 0)
                    or ((row.span or 0) == (best.span or 0) and UpgradeSize(row) > UpgradeSize(best)) then
                    best = row
                end
            end
        end
        if best then
            chosen[#chosen + 1] = best
        end
    end
    chosen = CollapseSameWeapon(chosen)
    table.sort(chosen, function(a, b)
        if (a.span or 0) ~= (b.span or 0) then
            return (a.span or 0) > (b.span or 0)
        end
        if UpgradeSize(a) ~= UpgradeSize(b) then
            return UpgradeSize(a) > UpgradeSize(b)
        end
        return (a.entry.itemId or 0) < (b.entry.itemId or 0)
    end)
    while #chosen > TOP_N do
        chosen[#chosen] = nil
    end
    return chosen
end

function Companion:FillSlotLongevity(slotName, rows, level)
    if not rows or #rows == 0 then
        return
    end
    local keysByLevel = {}
    for probe = level, 60 do
        keysByLevel[probe] = self:Top5KeysAtLevel(slotName, probe)
    end
    for i = 1, #rows do
        local row = rows[i]
        row.last = self:LastTop5FromCache(row.entry, level, keysByLevel)
        row.span = math.max(0, row.last - level + 1)
    end
end

function Companion:FillSlotLongevitySlice(slotName, rows, fromLevel, startLevel, stopLevel)
    if not rows or #rows == 0 then
        return stopLevel
    end
    local keysByLevel = self._longevityKeys
    if not keysByLevel then
        keysByLevel = {}
        self._longevityKeys = keysByLevel
    end
    local last = math.min(60, stopLevel)
    for probe = startLevel, last do
        keysByLevel[probe] = self:Top5KeysAtLevel(slotName, probe)
    end
    if last >= 60 then
        for i = 1, #rows do
            local row = rows[i]
            row.last = self:LastTop5FromCache(row.entry, fromLevel, keysByLevel)
            row.span = math.max(0, row.last - fromLevel + 1)
        end
        self._longevityKeys = nil
    end
    return last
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

function Companion:RowExtra(pick, mode)
    local entry = pick and pick.entry
    if not entry then
        return nil
    end
    if mode == "quest" then
        if GQ.Data and GQ.Data.RewardQuestTitle then
            return GQ.Data:RewardQuestTitle(entry)
        end
        return entry.questName
    end
    if mode == "invest" then
        if pick.buyKind == "ah" then
            return L["Auction House"]
        end
        if pick.buyKind == "vendor" and GQ.Log and GQ.Log.SourceMarkLabel then
            return GQ.Log:SourceMarkLabel(entry)
        end
        return nil
    end
    if mode == "now" or mode == "until" then
        if GQ.Log and GQ.Log.SourceMarkLabel then
            return GQ.Log:SourceMarkLabel(entry)
        end
        if GQ.GetSourceLabel then
            return GQ:GetSourceLabel(SourceOf(entry))
        end
    end
    return nil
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

    -- Same row as the spec picker: just above the companion section, on the left.
    local banner = CreateFrame("Frame", nil, page)
    banner:SetHeight(30)
    banner:SetPoint("BOTTOMLEFT", section, "TOPLEFT", 8, 4)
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
        GameTooltip:SetOwner(selfBtn, "ANCHOR_RIGHT")
        GameTooltip:SetText(L["Under development"], 1, 0.82, 0)
        GQ.AddTooltipLine(GameTooltip, L["Hunt Companion is under development. Expect bugs for now, and please share feedback on Discord."], 1, 1, 1)
        GameTooltip:Show()
    end)
    devInfo:SetScript("OnLeave", function()
        GameTooltip:Hide()
    end)
    page.devInfo = devInfo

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

    local untilLabel = CreateFrame("Button", nil, inputHost)
    untilLabel:SetHeight(18)
    untilLabel:SetPoint("TOPLEFT", inputHost, "TOPLEFT", 0, 0)
    untilLabel:SetPoint("RIGHT", inputHost, "RIGHT", 0, 0)
    local untilLabelText = untilLabel:CreateFontString(nil, "OVERLAY", "GameFontNormal")
    untilLabelText:SetPoint("LEFT", untilLabel, "LEFT", 0, 0)
    untilLabelText:SetText(L["Target level"])
    untilLabelText:SetTextColor(GOLD[1], GOLD[2], GOLD[3])
    untilLabel.text = untilLabelText
    untilLabel:SetScript("OnEnter", function(selfBtn)
        GameTooltip:SetOwner(selfBtn, "ANCHOR_RIGHT")
        GameTooltip:SetText(L["Target level"], 1, 0.82, 0)
        GQ.AddTooltipLine(GameTooltip, ModeHint("until"), 1, 1, 1)
        GameTooltip:Show()
    end)
    untilLabel:SetScript("OnLeave", function()
        GameTooltip:Hide()
    end)
    page.untilLabel = untilLabel

    local untilBox = CreateFrame("EditBox", "GearQuestCompanionTarget", inputHost, "InputBoxTemplate")
    untilBox:SetSize(48, 22)
    untilBox:SetPoint("TOPLEFT", untilLabel, "BOTTOMLEFT", 6, -6)
    untilBox:SetAutoFocus(false)
    untilBox:SetNumeric(true)
    untilBox:SetMaxLetters(2)
    untilBox:SetScript("OnEnterPressed", function(box)
        box:ClearFocus()
        Companion:ApplyInputs()
    end)
    untilBox:SetScript("OnEscapePressed", function(box)
        box:ClearFocus()
    end)
    page.untilBox = untilBox

    local untilMax = inputHost:CreateFontString(nil, "OVERLAY", "GameFontNormal")
    untilMax:SetPoint("LEFT", untilBox, "RIGHT", 8, 0)
    untilMax:SetText("60")
    untilMax:SetTextColor(GREY[1], GREY[2], GREY[3])
    page.untilMax = untilMax

    local goldLabel = CreateFrame("Button", nil, inputHost)
    goldLabel:SetHeight(18)
    goldLabel:SetPoint("TOPLEFT", inputHost, "TOPLEFT", 0, 0)
    goldLabel:SetPoint("RIGHT", inputHost, "RIGHT", 0, 0)
    local goldLabelText = goldLabel:CreateFontString(nil, "OVERLAY", "GameFontNormal")
    goldLabelText:SetPoint("LEFT", goldLabel, "LEFT", 0, 0)
    goldLabelText:SetText(L["Cost"])
    goldLabelText:SetTextColor(GOLD[1], GOLD[2], GOLD[3])
    goldLabel.text = goldLabelText
    goldLabel:SetScript("OnEnter", function(selfBtn)
        GameTooltip:SetOwner(selfBtn, "ANCHOR_RIGHT")
        GameTooltip:SetText(L["Cost"], 1, 0.82, 0)
        GQ.AddTooltipLine(GameTooltip, ModeHint("invest"), 1, 1, 1)
        GameTooltip:Show()
    end)
    goldLabel:SetScript("OnLeave", function()
        GameTooltip:Hide()
    end)
    page.goldLabel = goldLabel

    local goldBox = CreateFrame("EditBox", "GearQuestCompanionGold", inputHost, "InputBoxTemplate")
    goldBox:SetSize(52, 22)
    goldBox:SetPoint("TOPLEFT", goldLabel, "BOTTOMLEFT", 6, -6)
    goldBox:SetAutoFocus(false)
    goldBox:SetNumeric(true)
    goldBox:SetMaxLetters(6)
    goldBox:SetScript("OnEnterPressed", function(box)
        box:ClearFocus()
        Companion:ApplyInputs()
    end)
    goldBox:SetScript("OnEscapePressed", function(box)
        box:ClearFocus()
    end)
    page.goldBox = goldBox

    local goldIcon = inputHost:CreateTexture(nil, "OVERLAY")
    goldIcon:SetSize(14, 14)
    goldIcon:SetPoint("LEFT", goldBox, "RIGHT", 2, 0)
    goldIcon:SetTexture("Interface\\MoneyFrame\\UI-GoldIcon")
    page.goldIcon = goldIcon

    local silverBox = CreateFrame("EditBox", "GearQuestCompanionSilver", inputHost, "InputBoxTemplate")
    silverBox:SetSize(36, 22)
    silverBox:SetPoint("LEFT", goldIcon, "RIGHT", 8, 0)
    silverBox:SetAutoFocus(false)
    silverBox:SetNumeric(true)
    silverBox:SetMaxLetters(4)
    silverBox:SetScript("OnEnterPressed", function(box)
        box:ClearFocus()
        Companion:ApplyInputs()
    end)
    silverBox:SetScript("OnEscapePressed", function(box)
        box:ClearFocus()
    end)
    page.silverBox = silverBox

    local silverIcon = inputHost:CreateTexture(nil, "OVERLAY")
    silverIcon:SetSize(14, 14)
    silverIcon:SetPoint("LEFT", silverBox, "RIGHT", 2, 0)
    silverIcon:SetTexture("Interface\\MoneyFrame\\UI-SilverIcon")
    page.silverIcon = silverIcon

    local copperBox = CreateFrame("EditBox", "GearQuestCompanionCopper", inputHost, "InputBoxTemplate")
    copperBox:SetSize(36, 22)
    copperBox:SetPoint("LEFT", silverIcon, "RIGHT", 8, 0)
    copperBox:SetAutoFocus(false)
    copperBox:SetNumeric(true)
    copperBox:SetMaxLetters(4)
    copperBox:SetScript("OnEnterPressed", function(box)
        box:ClearFocus()
        Companion:ApplyInputs()
    end)
    copperBox:SetScript("OnEscapePressed", function(box)
        box:ClearFocus()
    end)
    page.copperBox = copperBox

    local copperIcon = inputHost:CreateTexture(nil, "OVERLAY")
    copperIcon:SetSize(14, 14)
    copperIcon:SetPoint("LEFT", copperBox, "RIGHT", 2, 0)
    copperIcon:SetTexture("Interface\\MoneyFrame\\UI-CopperIcon")
    page.copperIcon = copperIcon

    local applyBtn = CreateFrame("Button", "GearQuestCompanionApply", inputHost, "UIPanelButtonTemplate")
    applyBtn:SetSize(80, 22)
    applyBtn:SetPoint("TOPLEFT", goldBox, "BOTTOMLEFT", -6, -8)
    applyBtn:SetText(L["Apply"])
    applyBtn:SetScript("OnClick", function()
        Companion:ApplyInputs()
    end)
    page.applyBtn = applyBtn

    local hint = left:CreateFontString(nil, "OVERLAY", "GameFontNormal")
    hint:SetPoint("BOTTOMLEFT", left, "BOTTOMLEFT", 0, 0)
    hint:SetPoint("RIGHT", left, "RIGHT", 0, 0)
    hint:SetJustifyH("LEFT")
    hint:SetWordWrap(true)
    hint:SetTextColor(0.85, 0.8, 0.65)
    hint:Hide()
    page.hint = hint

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
        icon:SetPoint("LEFT", row, "LEFT", 8, 6)
        row.icon = icon

        local name = row:CreateFontString(nil, "OVERLAY", "GameFontNormal")
        name:SetPoint("TOPLEFT", icon, "TOPRIGHT", 8, -2)
        name:SetPoint("RIGHT", row, "RIGHT", -8, 0)
        name:SetJustifyH("LEFT")
        row.name = name

        local meta = row:CreateFontString(nil, "OVERLAY", "GameFontNormal")
        meta:SetPoint("TOPLEFT", name, "BOTTOMLEFT", 0, -2)
        meta:SetPoint("RIGHT", row, "RIGHT", -8, 0)
        meta:SetJustifyH("LEFT")
        meta:SetWordWrap(false)
        if meta.SetMaxLines then
            meta:SetMaxLines(1)
        end
        meta:SetTextColor(0.85, 0.8, 0.65)
        row.meta = meta

        local upgrade = row:CreateFontString(nil, "OVERLAY", "GameFontNormal")
        upgrade:SetPoint("BOTTOMRIGHT", row, "BOTTOMRIGHT", -8, 6)
        upgrade:SetJustifyH("RIGHT")
        row.upgrade = upgrade

        local lasts = row:CreateFontString(nil, "OVERLAY", "GameFontNormal")
        lasts:SetPoint("BOTTOMLEFT", row, "BOTTOMLEFT", 52, 6)
        lasts:SetPoint("RIGHT", upgrade, "LEFT", -8, 0)
        lasts:SetJustifyH("LEFT")
        lasts:SetWordWrap(false)
        if lasts.SetMaxLines then
            lasts:SetMaxLines(1)
        end
        lasts:SetTextColor(0.45, 0.85, 0.45)
        row.lasts = lasts

        row:SetScript("OnClick", function(selfRow)
            local entry = selfRow.entry
            if entry and GQ.Log and GQ.Log.SelectHunt then
                GQ.Log:SelectHunt(entry.id, true, entry)
            end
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
        end)
        row:SetScript("OnLeave", function()
            GameTooltip:Hide()
        end)
        row:Hide()
        page.rows[i] = row
    end

    local empty = right:CreateFontString(nil, "OVERLAY", "GameFontNormal")
    empty:SetPoint("TOPLEFT", right, "TOPLEFT", 4, -8)
    empty:SetPoint("RIGHT", right, "RIGHT", -4, 0)
    empty:SetJustifyH("LEFT")
    empty:SetWordWrap(true)
    empty:SetTextColor(0.8, 0.8, 0.8)
    empty:Hide()
    page.empty = empty

    return page
end

function Companion:PaintModes()
    local page = self.page
    if not page then
        return
    end
    if page.devTitle then
        page.devTitle:SetText(L["Under development"])
    end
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
    if showUntil then
        page.untilLabel:Show()
        page.untilBox:Show()
        page.untilMax:Show()
        if not page.untilBox:HasFocus() then
            page.untilBox:SetText(tostring(self:TargetLevel()))
        end
        page.applyBtn:ClearAllPoints()
        page.applyBtn:SetPoint("TOPLEFT", page.untilBox, "BOTTOMLEFT", -6, -8)
        page.applyBtn:Show()
    else
        page.untilLabel:Hide()
        page.untilBox:Hide()
        page.untilMax:Hide()
        page.untilBox:ClearFocus()
    end
    if showGold then
        local gold, silver, copper = self:CapParts()
        page.goldLabel:Show()
        page.goldBox:Show()
        page.goldIcon:Show()
        page.silverBox:Show()
        page.silverIcon:Show()
        page.copperBox:Show()
        page.copperIcon:Show()
        if not page.goldBox:HasFocus() then
            page.goldBox:SetText(tostring(gold))
        end
        if not page.silverBox:HasFocus() then
            page.silverBox:SetText(tostring(silver))
        end
        if not page.copperBox:HasFocus() then
            page.copperBox:SetText(tostring(copper))
        end
        page.applyBtn:ClearAllPoints()
        page.applyBtn:SetPoint("TOPLEFT", page.goldBox, "BOTTOMLEFT", -6, -8)
        page.applyBtn:Show()
    else
        page.goldLabel:Hide()
        page.goldBox:Hide()
        page.goldIcon:Hide()
        page.silverBox:Hide()
        page.silverIcon:Hide()
        page.copperBox:Hide()
        page.copperIcon:Hide()
        page.goldBox:ClearFocus()
        page.silverBox:ClearFocus()
        page.copperBox:ClearFocus()
    end
    if not showUntil and not showGold then
        page.applyBtn:Hide()
    end
    page.hint:Hide()
end

function Companion:PaintRows(picks, reason)
    local page = self.page
    if not page then
        return
    end
    for i = 1, TOP_N do
        page.rows[i]:Hide()
        page.rows[i].entry = nil
    end
    if reason == "scan" then
        page.empty:SetText(L["Scan the auction house with Auctionator to see investment hunts."])
        page.empty:Show()
        return
    end
    if not picks or #picks == 0 then
        if reason == "until" then
            page.empty:SetText(L["No hunt stays in the top 5 of its slot until that level. Lower the target level."])
        elseif reason == "invest" and self:CopperCap() > 0 then
            page.empty:SetText(L["No hunt you can buy is at or under that cost. Raise the gold, silver, or copper."])
        else
            page.empty:SetText(L["No hunts for this view right now."])
        end
        page.empty:Show()
        return
    end
    page.empty:Hide()
    for i = 1, #picks do
        local pick = picks[i]
        local entry = pick.entry
        local row = page.rows[i]
        row.entry = entry
        row.icon:SetTexture(ItemIcon(entry.itemId))
        local name = (GQ.Data.ShownEntryName and GQ.Data:ShownEntryName(entry))
            or (GQ.Data.GetEntryDisplayName and GQ.Data:GetEntryDisplayName(entry))
            or entry.name
            or ""
        row.name:SetText(name)
        row.name:SetTextColor(QualityColor(entry.itemId))
        local slot = GQ.Data.SlotLabel and GQ.Data:SlotLabel(pick.slot) or pick.slot
        local meta = string.format(L["Rank #%d"], pick.rank) .. "  ·  " .. tostring(slot)
        if pick.price then
            meta = meta .. "  ·  " .. CoinText(pick.price)
        end
        if type(pick.partner) == "string" and pick.partner ~= "" then
            meta = meta .. "  ·  " .. pick.partner
        end
        -- Source, quest, and Auction House sit on this line so the longevity
        -- line can keep the upgrade size beside it.
        local extra = self:RowExtra(pick, self:Mode())
        if type(extra) == "string" and extra ~= "" then
            meta = meta .. "  ·  |cffffd100" .. extra .. "|r"
        end
        row.meta:SetText(meta)
        local lasts
        if EffectiveLevel() >= 60 then
            lasts = string.format(L["GearQuest score: %d"], pick.index or 0)
        elseif pick.last and pick.last >= 60 then
            lasts = L["Stays in the top 5 through level 60."]
        else
            lasts = string.format(L["Stays in the top 5 until level %d."], pick.last or EffectiveLevel())
        end
        row.lasts:SetText(lasts)
        local upgrade = ""
        if type(pick.arrow) == "number" and pick.arrow > 0 and GQ.Data and GQ.Data.GearScoreDeltaText then
            upgrade = GQ.Data:GearScoreDeltaText(pick.arrow, 0)
        end
        row.upgrade:SetText(upgrade)
        row:Show()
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
    self:PaintModes()
    local mode = self:Mode()
    local key = self:ContextKey()
    if self._pickKey == key and self._picks then
        self:HideWorking()
        local emptyReason
        if #self._picks == 0 then
            emptyReason = mode
        end
        self:PaintRows(self._picks, emptyReason)
        return
    end
    -- Opening the tab and the log refresh both ask for the list. Keep the
    -- build that is already running for this same view.
    if self._buildingKey == key then
        self:ShowLooking()
        return
    end
    -- First open in a session used to load the class catalog and the rank
    -- lists on the click frame, so the spinner never painted. Show it, then
    -- build one slot or one later level on each later frame. Cheap slots
    -- share a frame until the frame budget is spent.
    self:ShowLooking()
    self._buildGen = (self._buildGen or 0) + 1
    self._buildingKey = key
    local gen = self._buildGen
    local level = EffectiveLevel()
    local data = GQ.Data
    local slots = data and data.WarmSlotNames and data:WarmSlotNames() or (data and data.BASE_SLOTS) or {}
    local bySlot = {}
    local index = 0
    local phase = "ready"
    local longevitySlot
    local longevityFrom = level
    local step
    local function later()
        if C_Timer and C_Timer.After then
            C_Timer.After(0, step)
        else
            step()
        end
    end
    local function finishBuild()
        Companion._buildingKey = nil
        local picks = Companion:FinishPicks(mode, level, bySlot)
        Companion._pickKey = key
        Companion._picks = picks
        local emptyReason
        if #picks == 0 then
            emptyReason = mode
        end
        Companion:HideWorking()
        Companion:PaintRows(picks, emptyReason)
    end
    step = function()
        if Companion._buildGen ~= gen then
            return
        end
        local logFrame = GQ.Log and GQ.Log.frame
        if not logFrame or not logFrame:IsShown() or not Companion.page or not Companion.page:IsShown() then
            Companion._buildingKey = nil
            Companion:HideWorking()
            return
        end
        local started = debugprofilestop and debugprofilestop() or 0
        local function spent()
            if not debugprofilestop then
                return true
            end
            return (debugprofilestop() - started) >= FRAME_MS
        end
        while true do
            if phase == "ready" then
                phase = "class"
                later()
                return
            end
            if phase == "class" then
                local classFile = GQ.GetEffectiveClass and GQ:GetEffectiveClass()
                if data and data.EnsureClassLoaded and classFile then
                    data:EnsureClassLoaded(classFile)
                end
                phase = "ranks"
                index = 0
                later()
                return
            end
            if phase == "ranks" then
                index = index + 1
                local slotName = slots[index]
                if slotName then
                    if log and log.GetSlotRankList then
                        local handKind
                        if log.RankListCacheKey then
                            _, handKind = log:RankListCacheKey(slotName)
                        end
                        log:GetSlotRankList(slotName, handKind, true)
                    end
                    if spent() then
                        later()
                        return
                    end
                else
                    index = 0
                    phase = "rows"
                end
            elseif phase == "rows" then
                index = index + 1
                local slotName = slots[index]
                if slotName then
                    bySlot[slotName] = Companion:CollectSlot(mode, level, slotName)
                    if spent() then
                        later()
                        return
                    end
                else
                    index = 0
                    phase = "longevity"
                    longevityFrom = level
                end
            elseif phase == "longevity" then
                if not longevitySlot then
                    index = index + 1
                    longevitySlot = slots[index]
                    longevityFrom = level
                    Companion._longevityKeys = nil
                    if not longevitySlot then
                        phase = "finish"
                    end
                end
                if phase == "longevity" and longevitySlot then
                    local rows = bySlot[longevitySlot]
                    if not rows or #rows == 0 then
                        longevitySlot = nil
                    else
                        local stop = math.min(60, longevityFrom + LEVELS_PER_FRAME - 1)
                        Companion:FillSlotLongevitySlice(longevitySlot, rows, level, longevityFrom, stop)
                        if stop >= 60 then
                            longevitySlot = nil
                        else
                            longevityFrom = stop + 1
                        end
                        later()
                        return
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
    later()
end

function Companion:ApplyPage(frame, pageName)
    self:Ensure(frame)
    if not self.page then
        return
    end
    if pageName == "companion" then
        self.page:Show()
        self:Refresh()
    else
        if self.page.untilBox then
            self.page.untilBox:ClearFocus()
        end
        if self.page.goldBox then
            self.page.goldBox:ClearFocus()
        end
        if self.page.silverBox then
            self.page.silverBox:ClearFocus()
        end
        if self.page.copperBox then
            self.page.copperBox:ClearFocus()
        end
        self.page:Hide()
        self._buildGen = (self._buildGen or 0) + 1
        self._buildingKey = nil
        self:HideWorking()
    end
end

local function IntroUI()
    GearQuestForeverDB = GearQuestForeverDB or {}
    GearQuestForeverDB.ui = GearQuestForeverDB.ui or {}
    return GearQuestForeverDB.ui
end

function Companion:IntroSeen()
    -- Reload shows the note again while the placement and the text are tested.
    -- The X still closes it until the next reload. companionIntroSeen stays
    -- written so the later one-time close can use it.
    if self._introClosedThisLoad then
        return true
    end
    return false
end

function Companion:MarkIntroSeen()
    self._introClosedThisLoad = true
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
    if not frame or self:IntroSeen() then
        return
    end
    if self._introTip and self._introTip:IsShown() then
        self:PlaceIntro(frame)
        return
    end
    if self._introWaiting then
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
        Companion:ShowIntro(log.frame)
    end)
end

function Companion:OnLogHidden()
    self:HideIntro()
end
