local _, GQ = ...
local L = GQ.L

-- Hovering a player asks that player for their GearQuest Index Score.
-- The hover never inspects their gear. No reply means no extra line.
-- The local score is the log bar's number. The bar hands it over each time
-- it paints, and it stays good while the gear, the level, and the spec are
-- the same. Without a current bar number, one recalculation runs a second
-- after the request, out of combat, and the waiting requests are answered
-- from it. A request never scores the gear by itself.
-- The whisper target is first name and last name. The tooltip line adds the
-- title in front, as in "General Pvp Og", and whispering that line prints
-- "No player named '…' is currently playing." in chat.

GQ.PlayerScore = GQ.PlayerScore or {}
local PS = GQ.PlayerScore

local PREFIX = "GQ_Score"
local CACHE_SECONDS = 90
local QUERY_GAP = 8
local RECALC_DELAY = 1
local MAX_WAITING = 40

local cache = {}
local askedAt = {}
local localScore
local localScoreKey
local waitingReplies = {}
local waitingCount = 0
local recalcQueued
local recalcAfterCombat
local watchingName
local hooked

local function Now()
    return (GetTime and GetTime()) or 0
end

local function Hidden()
    local settings = GearQuestForeverDB and GearQuestForeverDB.settings
    return settings and settings.hidePlayerGearScore == true
end

local function ShortName(name)
    name = GQ.PublicText and GQ.PublicText(name) or nil
    if type(name) ~= "string" or name == "" then
        return nil
    end
    if Ambiguate then
        local ok, short = pcall(Ambiguate, name, "none")
        if ok and type(short) == "string" and short ~= "" then
            name = short
        end
    end
    return string.lower(name)
end

local function IsSecret(value)
    if value == nil then
        return false
    end
    if issecretvalue then
        local ok, secret = pcall(issecretvalue, value)
        if not ok or secret then
            return true
        end
    end
    if canaccessvalue then
        local ok, accessible = pcall(canaccessvalue, value)
        if not ok or not accessible then
            return true
        end
    end
    return false
end

local function PlayerGuid(data)
    local guid = data and data.guid
    if IsSecret(guid) then
        return nil
    end
    guid = GQ.PublicText and GQ.PublicText(guid) or nil
    if type(guid) ~= "string" then
        return nil
    end
    if string.find(guid, "^Player%-") then
        return guid
    end
    return nil
end

local function PlainName(value)
    -- PublicText returns nil for a secret string. Falling back to that
    -- string makes the empty-name compare throw while the addon is tainted.
    if IsSecret(value) then
        return nil
    end
    value = GQ.PublicText and GQ.PublicText(value) or nil
    if type(value) ~= "string" or value == "" then
        return nil
    end
    return value
end

-- Forever's UnitName returns the first name and the last name. The second
-- value is the last name, not a realm. GetUnitName joins them with a space.
local function FullNameFromUnit(unit)
    if type(unit) ~= "string" or unit == "" or IsSecret(unit) then
        return nil
    end
    if GetUnitName then
        local ok, full = pcall(GetUnitName, unit, true)
        full = PlainName(ok and full or nil)
        if full then
            return full
        end
    end
    if not UnitName then
        return nil
    end
    local ok, first, last = pcall(UnitName, unit)
    if not ok then
        return nil
    end
    first = PlainName(first)
    last = PlainName(last)
    if not first then
        return nil
    end
    if last then
        return first .. " " .. last
    end
    return first
end

local function UnitHasGuid(unit, guid)
    if not UnitGUID or type(unit) ~= "string" then
        return false
    end
    local ok, unitGuid = pcall(UnitGUID, unit)
    unitGuid = ok and PlainName(unitGuid) or nil
    return unitGuid == guid
end

-- The tooltip line is title plus first name plus last name. The unit and the
-- GUID return the two names the whisper can reach.
local function NameFromGuid(guid)
    if type(guid) ~= "string" then
        return nil
    end
    if UnitHasGuid("mouseover", guid) then
        local full = FullNameFromUnit("mouseover")
        if full then
            return full
        end
    end
    if UnitTokenFromGUID then
        local ok, token = pcall(UnitTokenFromGUID, guid)
        token = ok and PlainName(token) or nil
        if token and UnitHasGuid(token, guid) then
            local full = FullNameFromUnit(token)
            if full then
                return full
            end
        end
    end
    if not GetPlayerInfoByGUID then
        return nil
    end
    local ok, _, _, _, _, _, name = pcall(GetPlayerInfoByGUID, guid)
    if not ok then
        return nil
    end
    return PlainName(name)
end

local function NameFromMouseover()
    if not UnitIsPlayer then
        return nil
    end
    local okPlayer, player = pcall(UnitIsPlayer, "mouseover")
    if not okPlayer or player ~= true then
        return nil
    end
    return FullNameFromUnit("mouseover")
end

local function WhisperTarget(data)
    if data then
        local guid = PlayerGuid(data)
        if not guid then
            return nil
        end
        return NameFromGuid(guid)
    end
    return NameFromMouseover()
end

local function SelfName()
    return ShortName(FullNameFromUnit("player"))
end

local function CachedScore(name)
    local key = ShortName(name)
    if not key then
        return nil
    end
    local row = cache[key]
    if not row or type(row.score) ~= "number" then
        return nil
    end
    if (Now() - (row.at or 0)) > CACHE_SECONDS then
        return nil
    end
    return row.score, row.spec
end

-- The spec the score was computed for. Simulation is left out: the other
-- player is asking for this character, not the preview.
local function LocalSpecId()
    local specApi = GQ.Spec
    if not specApi or not UnitClass then
        return nil
    end
    local ok, _, classFile = pcall(UnitClass, "player")
    if not ok or type(classFile) ~= "string" or classFile == "" then
        return nil
    end
    local specId
    local previewOn = GQ.IsPreviewEnabled and GQ:IsPreviewEnabled()
    if not previewOn and specApi.GetDisplaySpec then
        specId = specApi:GetDisplaySpec(classFile)
    end
    if not specId or specId == "" then
        local db = GearQuestForeverCharDB
        if type(db) == "table" and type(db.specPick) == "table" then
            specId = db.specPick[classFile]
        end
    end
    if (not specId or specId == "") and specApi.DetectSpecFromTalents then
        specId = specApi:DetectSpecFromTalents(classFile)
    end
    if (not specId or specId == "") and specApi.GetDefaultSpec then
        specId = specApi:GetDefaultSpec(classFile)
    end
    if not specId or specId == "" then
        return nil, classFile
    end
    return specId, classFile
end

-- english: the name sent to another player, which their GearQuest shows in
-- its own language. Otherwise the name in this character's language.
local function LocalSpecLabel(english)
    local specApi = GQ.Spec
    if not specApi or not specApi.GetSpecLabel then
        return nil
    end
    local specId, classFile = LocalSpecId()
    local base = specId and GQ.Custom and GQ.Custom.BaseOf and GQ.Custom:BaseOf(specId, classFile)
    local label
    if base and specApi.GetSpecEnglishLabel then
        local baseName = specApi:GetSpecEnglishLabel(base, classFile)
        label = baseName and ("Custom-" .. baseName) or nil
    elseif specId and english and specApi.GetSpecEnglishLabel then
        label = specApi:GetSpecEnglishLabel(specId, classFile)
    elseif specId then
        label = specApi:GetSpecLabel(specId, classFile)
    end
    if type(label) ~= "string" or label == "" then
        return nil
    end
    label = string.gsub(label, "[|\r\n]", "")
    if #label > 40 then
        label = string.sub(label, 1, 40):gsub("[\192-\255][\128-\191]*$", "")
    end
    return label
end

-- The spec as this client shows it. "Custom-Marksmanship" is a custom spec
-- on that base, and both halves follow the selected language.
local function SpecText(spec)
    if type(spec) ~= "string" or spec == "" then
        return nil
    end
    local base = string.match(spec, "^Custom%-(.+)$")
    if base then
        return string.format(L["Custom-%s"], L[base] or base)
    end
    return L[spec] or spec
end

local function CanScoreSelf()
    if GQ.IsPreviewEnabled and GQ:IsPreviewEnabled() then
        return false
    end
    return not GQ._playerLevelOverride
end

-- The worn links, the level, and the spec the number was made for. A
-- different key is a stale number.
local function ScoreKey()
    local parts = {
        tostring(LocalSpecId() or ""),
        tostring(UnitLevel and UnitLevel("player") or 0),
    }
    if GetInventoryItemLink then
        for slot = 1, 19 do
            parts[#parts + 1] = GetInventoryItemLink("player", slot) or ""
        end
    end
    return table.concat(parts, ";")
end

local function Clamp(avg)
    local n = math.floor(avg + 0.5)
    if n < 0 then
        return 0
    elseif n > 100 then
        return 100
    end
    return n
end

function PS:FreshScore()
    if localScore and localScoreKey and localScoreKey == ScoreKey() then
        return localScore
    end
    return nil
end

local function Reply(sender, score)
    if not (C_ChatInfo and C_ChatInfo.SendAddonMessage) then
        return
    end
    local payload = "S" .. tostring(score)
    local spec = LocalSpecLabel(true)
    if spec then
        payload = payload .. "|" .. spec
    end
    pcall(C_ChatInfo.SendAddonMessage, PREFIX, payload, "WHISPER", sender)
end

local function AnswerWaiting()
    local score = PS:FreshScore()
    if not score then
        return
    end
    for sender in pairs(waitingReplies) do
        Reply(sender, score)
    end
    wipe(waitingReplies)
    waitingCount = 0
end

local function RememberAsk(target)
    local now = Now()
    askedAt[target] = now
    for sent, at in pairs(askedAt) do
        if (now - at) > 15 then
            askedAt[sent] = nil
        end
    end
end

local function AskedRecently(name)
    local at = askedAt[name]
    return at and (Now() - at) < 10
end

local function Ask(name)
    local key = ShortName(name)
    if not key or not name then
        return
    end
    local now = Now()
    local row = cache[key]
    if row and row.asked and (now - row.asked) < QUERY_GAP then
        return
    end
    cache[key] = row or {}
    cache[key].asked = now
    if C_ChatInfo and C_ChatInfo.SendAddonMessage then
        RememberAsk(name)
        pcall(C_ChatInfo.SendAddonMessage, PREFIX, "Q", "WHISPER", name)
    end
end

local function Paint(tooltip, score, spec)
    if not tooltip or type(score) ~= "number" then
        return
    end
    if type(spec) == "string" and spec ~= "" then
        GQ.AddTooltipLine(tooltip, string.format(L["GearQuest Index Score: %d/100 (%s)"], score, SpecText(spec)), 0.4, 0.75, 1)
        return
    end
    GQ.AddTooltipLine(tooltip, string.format(L["GearQuest Index Score: %d/100"], score), 0.4, 0.75, 1)
end

function PS:AddToTooltip(tooltip, data)
    if not tooltip or Hidden() then
        return
    end
    local name = WhisperTarget(data)
    if not name then
        watchingName = nil
        return
    end
    watchingName = name
    local selfKey = SelfName()
    if selfKey and ShortName(name) == selfKey then
        local own = self:FreshScore()
        if own then
            Paint(tooltip, own, LocalSpecLabel())
        else
            self:QueueRecalculate()
        end
        return
    end
    local score, spec = CachedScore(name)
    if score then
        Paint(tooltip, score, spec)
        return
    end
    Ask(name)
end

local function TooltipDataIsSecret(tip)
    if not tip or not tip.GetTooltipData then
        return false
    end
    local ok, data = pcall(tip.GetTooltipData, tip)
    if not ok or IsSecret(data) then
        return true
    end
    return false
end

local function RefreshWatchedTooltip()
    if not watchingName or not GameTooltip or not GameTooltip.IsShown or not GameTooltip:IsShown() then
        return
    end
    if GameTooltip.RefreshData and not TooltipDataIsSecret(GameTooltip) then
        pcall(GameTooltip.RefreshData, GameTooltip)
    end
end

local function RefreshIfWatchingSelf()
    local selfKey = SelfName()
    if watchingName and selfKey and ShortName(watchingName) == selfKey then
        RefreshWatchedTooltip()
    end
end

-- The bar is the same average, scored for this character at this level.
function PS:NoteBarScore(avg)
    if type(avg) ~= "number" or not CanScoreSelf() then
        return
    end
    localScore = Clamp(avg)
    localScoreKey = ScoreKey()
    AnswerWaiting()
    self:UpdateStatsLineIfShown()
end

function PS:Recalculate()
    recalcQueued = nil
    if InCombatLockdown and InCombatLockdown() then
        recalcAfterCombat = true
        return
    end
    if not CanScoreSelf() then
        wipe(waitingReplies)
        waitingCount = 0
        return
    end
    if not self:FreshScore() and GQ.Data and GQ.Data.GearScoreBarAverage then
        local ok, avg = pcall(GQ.Data.GearScoreBarAverage, GQ.Data)
        if ok and type(avg) == "number" then
            localScore = Clamp(avg)
            localScoreKey = ScoreKey()
        end
    end
    if self:FreshScore() then
        AnswerWaiting()
        RefreshIfWatchingSelf()
        self:UpdateStatsLineIfShown()
        self:UpdateInspectLineFor(SelfName())
    end
end

-- The row above General in the character stats pane. The stats list is
-- moved down by the row's height, so General and the rest keep their order.
local STATS_ROW_MIN = 23
local statsRow

local function StatsRowEnabled()
    local settings = GearQuestForeverDB and GearQuestForeverDB.settings
    return not (settings and settings.showGearScoreBar == false)
end

local function PushStatsList(pane, drop)
    local box = pane and pane.ScrollBox
    if not box or pane.gqStatsDrop == drop then
        return
    end
    pane.gqStatsDrop = drop
    box:ClearAllPoints()
    box:SetPoint("TOPLEFT", pane, "TOPLEFT", 10, -8 - drop)
    box:SetPoint("BOTTOMRIGHT", pane, "BOTTOMRIGHT", -30, 30)
end

local function ScoreColorCode(score)
    local r, g, b = 1, 1, 1
    if GQ.Log and GQ.Log.GearScoreFillColor then
        r, g, b = GQ.Log:GearScoreFillColor(score)
    end
    return string.format("|cff%02x%02x%02x", r * 255, g * 255, b * 255)
end

function PS:EnsureStatsRow()
    if statsRow then
        return statsRow
    end
    local pane = CharacterStatsPaneScrollBox
    if not pane or not pane.ScrollBox or not CreateFrame then
        return nil
    end
    local row = CreateFrame("Frame", nil, pane)
    row:SetHeight(STATS_ROW_MIN)
    row:SetPoint("TOPLEFT", pane, "TOPLEFT", 10, -8)
    row:SetPoint("TOPRIGHT", pane, "TOPRIGHT", -30, -8)
    local bg = row:CreateTexture(nil, "BACKGROUND")
    if bg.SetAtlas then
        bg:SetAtlas("UI-Character-Info-Line-Bounce2", true)
    end
    bg:SetPoint("CENTER")
    local text = row:CreateFontString(nil, "ARTWORK", "GameFontNormal")
    text:SetPoint("LEFT", row, "LEFT", 6, 0)
    text:SetPoint("RIGHT", row, "RIGHT", -6, 0)
    text:SetJustifyH("CENTER")
    text:SetWordWrap(true)
    row.text = text
    row:EnableMouse(true)
    row:SetScript("OnEnter", function(self)
        if not GameTooltip then
            return
        end
        GameTooltip:SetOwner(self, "ANCHOR_RIGHT")
        GQ.AddTooltipLine(GameTooltip, L["GearQuest Score"], 1, 0.82, 0)
        GQ.AddTooltipLine(GameTooltip, L["The GearQuest Index Score bar from the log: the average of your worn slots, where 100 is the best piece for your level and spec."], 1, 1, 1)
        GameTooltip:Show()
    end)
    row:SetScript("OnLeave", function()
        if GameTooltip then
            GameTooltip:Hide()
        end
    end)
    pane:HookScript("OnShow", function()
        PS:UpdateStatsLine()
    end)
    statsRow = row
    return row
end

function PS:UpdateStatsLine()
    local pane = CharacterStatsPaneScrollBox
    local row = self:EnsureStatsRow()
    if not row then
        return
    end
    local score = self:FreshScore()
    if not StatsRowEnabled() or (not score and not CanScoreSelf()) then
        row:Hide()
        PushStatsList(pane, 0)
        return
    end
    local value
    if score then
        value = ScoreColorCode(score) .. string.format("%d/100", score) .. "|r"
    else
        value = "..."
        if pane:IsVisible() then
            self:QueueRecalculate()
        end
    end
    local spec = LocalSpecLabel()
    if spec then
        row.text:SetText(string.format(L["GearQuest Score: %s (%s)"], value, SpecText(spec)))
    else
        row.text:SetText(string.format(L["GearQuest Score: %s"], value))
    end
    local height = math.max(STATS_ROW_MIN, math.ceil((row.text:GetStringHeight() or 0) + 8))
    row:SetHeight(height)
    row:Show()
    PushStatsList(pane, height + 2)
end

function PS:UpdateStatsLineIfShown()
    local pane = CharacterStatsPaneScrollBox
    if pane and pane.IsVisible and pane:IsVisible() then
        self:UpdateStatsLine()
    end
end

-- The inspect window has no stats pane. The line sits at the character's
-- feet, above the weapon slots, and uses the same whispered answer as the
-- player tooltip. A player without GearQuest gets no line.
local inspectRow
local inspectKey

local function FormatScoreLine(score, spec)
    local value = ScoreColorCode(score) .. string.format("%d/100", score) .. "|r"
    if type(spec) == "string" and spec ~= "" then
        return string.format(L["GearQuest Score: %s (%s)"], value, SpecText(spec))
    end
    return string.format(L["GearQuest Score: %s"], value)
end

function PS:EnsureInspectRow()
    if inspectRow then
        return inspectRow
    end
    local doll = InspectPaperDollFrame
    local model = InspectModelFrame
    local slot = InspectSecondaryHandSlot
    if not doll or not model or not CreateFrame then
        return nil
    end
    local row = CreateFrame("Frame", nil, doll)
    row:SetFrameLevel((model:GetFrameLevel() or 0) + 20)
    row:SetSize(model:GetWidth() or 231, 20)
    if slot then
        row:SetPoint("BOTTOM", slot, "TOP", 0, 4)
    else
        row:SetPoint("BOTTOM", model, "BOTTOM", 0, 52)
    end
    local back = row:CreateTexture(nil, "BACKGROUND")
    back:SetColorTexture(0, 0, 0, 0.55)
    row.back = back
    local text = row:CreateFontString(nil, "OVERLAY", "GameFontNormal")
    text:SetPoint("BOTTOM", row, "BOTTOM", 0, 3)
    text:SetJustifyH("CENTER")
    row.text = text
    back:SetPoint("TOPLEFT", text, "TOPLEFT", -8, 3)
    back:SetPoint("BOTTOMRIGHT", text, "BOTTOMRIGHT", 8, -3)
    row:Hide()
    doll:HookScript("OnShow", function()
        PS:UpdateInspectLine()
    end)
    doll:HookScript("OnHide", function()
        inspectKey = nil
        row:Hide()
    end)
    inspectRow = row
    return row
end

function PS:UpdateInspectLine()
    local row = self:EnsureInspectRow()
    if not row then
        return
    end
    local frame = InspectFrame
    local unit = frame and frame.unit
    if Hidden() or not frame or not frame:IsShown() or type(unit) ~= "string" or IsSecret(unit) then
        inspectKey = nil
        row:Hide()
        return
    end
    local name = FullNameFromUnit(unit)
    local key = ShortName(name)
    if not key then
        inspectKey = nil
        row:Hide()
        return
    end
    inspectKey = key
    local score, spec
    if key == SelfName() then
        score, spec = self:FreshScore(), LocalSpecLabel()
        if not score then
            self:QueueRecalculate()
        end
    else
        score, spec = CachedScore(name)
        if not score then
            Ask(name)
        end
    end
    if not score then
        row:Hide()
        return
    end
    self:FitInspectText(row, FormatScoreLine(score, spec))
    row:Show()
end

-- A long spec name (Battle Mage (Arcane), a custom spec) first shrinks a
-- little, then wraps onto a second line above, so it never covers the item
-- slots beside the model or the weapon slots below.
local INSPECT_MIN_SCALE = 0.85

function PS:FitInspectText(row, line)
    local text = row.text
    local model = InspectModelFrame
    local maxWidth = ((model and model:GetWidth()) or 231) - 24
    if text.SetTextScale then
        text:SetTextScale(1)
    end
    text:SetWidth(0)
    text:SetWordWrap(false)
    text:SetText(line)
    local width = text.GetUnboundedStringWidth and text:GetUnboundedStringWidth() or text:GetStringWidth()
    if width > maxWidth then
        local scale = math.max(INSPECT_MIN_SCALE, maxWidth / width)
        if text.SetTextScale then
            text:SetTextScale(scale)
        else
            scale = 1
        end
        if width * scale > maxWidth then
            text:SetWordWrap(true)
            text:SetWidth(maxWidth)
        end
    end
    row:SetHeight(math.max(20, math.ceil((text:GetStringHeight() or 14) + 6)))
end

function PS:UpdateInspectLineFor(key)
    if inspectKey and key == inspectKey then
        self:UpdateInspectLine()
    end
end

-- One recalculation for every request that arrives in that second.
function PS:QueueRecalculate()
    if recalcQueued or recalcAfterCombat or not CanScoreSelf() then
        return
    end
    recalcQueued = true
    if C_Timer and C_Timer.After then
        C_Timer.After(RECALC_DELAY, function()
            PS:Recalculate()
        end)
    else
        self:Recalculate()
    end
end

function PS:OnAddonMessage(message, sender)
    if type(message) ~= "string" or type(sender) ~= "string" then
        return
    end
    if message == "Q" then
        if not CanScoreSelf() and not localScore then
            return
        end
        local score = self:FreshScore()
        if score then
            Reply(sender, score)
            return
        end
        if not waitingReplies[sender] and waitingCount < MAX_WAITING then
            waitingReplies[sender] = true
            waitingCount = waitingCount + 1
        end
        self:QueueRecalculate()
        return
    end
    local digits, spec = string.match(message, "^S(%d+)|(.+)$")
    if not digits then
        digits = string.match(message, "^S(%d+)$")
    end
    local score = digits and tonumber(digits)
    if not score or score < 0 or score > 100 then
        return
    end
    if type(spec) == "string" then
        spec = string.gsub(spec, "[|\r\n]", "")
        if spec == "" then
            spec = nil
        end
    else
        spec = nil
    end
    local key = ShortName(sender)
    if not key then
        return
    end
    cache[key] = { score = score, spec = spec, at = Now(), asked = Now() }
    if watchingName and ShortName(watchingName) == key then
        RefreshWatchedTooltip()
    end
    self:UpdateInspectLineFor(key)
end

local function MissingPlayerName(message)
    local fmt = ERR_CHAT_PLAYER_NOT_FOUND_S
    if type(fmt) ~= "string" or type(message) ~= "string" then
        return nil
    end
    local head, tail = string.match(fmt, "^(.*)%%s(.*)$")
    if not head then
        return nil
    end
    if string.sub(message, 1, #head) ~= head then
        return nil
    end
    if tail ~= "" and string.sub(message, -#tail) ~= tail then
        return nil
    end
    local name = string.sub(message, #head + 1, #message - #tail)
    if name == "" then
        return nil
    end
    return name
end

local function HideMissingPlayer(_, _, message)
    local name = MissingPlayerName(message)
    return name and AskedRecently(name) or false
end

function PS:Init()
    if self.started then
        return
    end
    self.started = true
    if type(ChatFrame_AddMessageEventFilter) == "function" then
        pcall(ChatFrame_AddMessageEventFilter, "CHAT_MSG_SYSTEM", HideMissingPlayer)
    end
    if C_ChatInfo and C_ChatInfo.RegisterAddonMessagePrefix then
        pcall(C_ChatInfo.RegisterAddonMessagePrefix, PREFIX)
    end
    local frame = CreateFrame("Frame")
    local register = GQ.RegisterEvent or function(f, event)
        return pcall(f.RegisterEvent, f, event)
    end
    register(frame, "CHAT_MSG_ADDON")
    register(frame, "PLAYER_REGEN_ENABLED")
    register(frame, "PLAYER_EQUIPMENT_CHANGED")
    register(frame, "PLAYER_LEVEL_UP")
    register(frame, "PLAYER_SPECIALIZATION_CHANGED")
    register(frame, "ACTIVE_TALENT_GROUP_CHANGED")
    register(frame, "ADDON_LOADED")
    frame:SetScript("OnEvent", function(_, event, prefix, message, _, sender)
        if event == "ADDON_LOADED" then
            if prefix == "Blizzard_InspectUI" then
                pcall(PS.EnsureInspectRow, PS)
            end
            return
        end
        if event == "CHAT_MSG_ADDON" then
            if prefix ~= PREFIX then
                return
            end
            pcall(PS.OnAddonMessage, PS, message, sender)
            return
        end
        if event ~= "PLAYER_REGEN_ENABLED" then
            pcall(PS.UpdateStatsLineIfShown, PS)
            return
        end
        if recalcAfterCombat then
            recalcAfterCombat = nil
            PS:QueueRecalculate()
        end
    end)
    if TooltipDataProcessor and TooltipDataProcessor.AddTooltipPostCall
        and Enum and Enum.TooltipDataType and Enum.TooltipDataType.Unit then
        TooltipDataProcessor.AddTooltipPostCall(Enum.TooltipDataType.Unit, function(tooltip, data)
            PS:AddToTooltip(tooltip, data)
        end)
        hooked = true
    elseif GameTooltip and GameTooltip.HookScript then
        GameTooltip:HookScript("OnTooltipSetUnit", function(tip)
            PS:AddToTooltip(tip, nil)
        end)
        hooked = true
    end
    pcall(self.EnsureStatsRow, self)
    if InspectPaperDollFrame then
        pcall(self.EnsureInspectRow, self)
    end
    -- A late reply must not redraw an item tooltip that replaced the player.
    if GameTooltip and GameTooltip.HookScript then
        GameTooltip:HookScript("OnTooltipCleared", function()
            watchingName = nil
        end)
        GameTooltip:HookScript("OnHide", function()
            watchingName = nil
        end)
    end
end
