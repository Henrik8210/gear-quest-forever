local _, GQ = ...
local L = GQ.L

-- Hovering a player asks that player for their GearQuest Index Score.
-- The hover never inspects their gear. No reply means no extra line.
-- The local score is the same 0-100 average as the log bar, cached until
-- gear, spec, or level changes, so a mouseover does not rescore the bags.
-- The whisper target is first name and last name. The tooltip line adds the
-- title in front, as in "General Pvp Og", and whispering that line prints
-- "No player named '…' is currently playing." in chat.

GQ.PlayerScore = GQ.PlayerScore or {}
local PS = GQ.PlayerScore

local PREFIX = "GQ_Score"
local CACHE_SECONDS = 90
local QUERY_GAP = 8
local LOCAL_SCORE_GAP = 2

local cache = {}
local askedAt = {}
local localScore
local localScoreAt = 0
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
    name = GQ.PublicText and GQ.PublicText(name) or name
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
    guid = GQ.PublicText and GQ.PublicText(guid) or guid
    if type(guid) ~= "string" then
        return nil
    end
    if string.find(guid, "^Player%-") then
        return guid
    end
    return nil
end

local function PlainName(value)
    value = GQ.PublicText and GQ.PublicText(value) or value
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

function PS:RefreshLocalScore(force)
    if GQ.IsPreviewEnabled and GQ:IsPreviewEnabled() then
        return localScore
    end
    if GQ._playerLevelOverride then
        return localScore
    end
    local now = Now()
    if not force and localScore and (now - localScoreAt) < LOCAL_SCORE_GAP then
        return localScore
    end
    if not (GQ.Data and GQ.Data.GearScoreBarAverage) then
        return localScore
    end
    local ok, avg = pcall(GQ.Data.GearScoreBarAverage, GQ.Data)
    if not ok or type(avg) ~= "number" then
        return localScore
    end
    local n = math.floor(avg + 0.5)
    if n < 0 then
        n = 0
    elseif n > 100 then
        n = 100
    end
    localScore = n
    localScoreAt = now
    return localScore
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
local function LocalSpecLabel()
    local specApi = GQ.Spec
    if not specApi or not specApi.GetSpecLabel or not UnitClass then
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
    local label = specId and specApi:GetSpecLabel(specId, classFile)
    if type(label) ~= "string" or label == "" then
        return nil
    end
    label = string.gsub(label, "[|\r\n]", "")
    if #label > 40 then
        label = string.sub(label, 1, 40)
    end
    return label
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
        tooltip:AddLine(string.format(L["GearQuest Index Score: %d (%s)"], score, L[spec] or spec), 0.4, 0.75, 1)
        return
    end
    tooltip:AddLine(string.format(L["GearQuest Index Score: %d"], score), 0.4, 0.75, 1)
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
        Paint(tooltip, localScore or self:RefreshLocalScore(), LocalSpecLabel())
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

function PS:OnAddonMessage(message, sender)
    if type(message) ~= "string" or type(sender) ~= "string" then
        return
    end
    if message == "Q" then
        local score = self:RefreshLocalScore()
        if type(score) == "number" and C_ChatInfo and C_ChatInfo.SendAddonMessage then
            local spec = LocalSpecLabel()
            local payload = "S" .. tostring(score)
            if spec then
                payload = payload .. "|" .. spec
            end
            pcall(C_ChatInfo.SendAddonMessage, PREFIX, payload, "WHISPER", sender)
        end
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
    register(frame, "PLAYER_EQUIPMENT_CHANGED")
    register(frame, "PLAYER_ENTERING_WORLD")
    register(frame, "PLAYER_SPECIALIZATION_CHANGED")
    frame:SetScript("OnEvent", function(_, event, prefix, message, _, sender)
        if event == "CHAT_MSG_ADDON" then
            if prefix ~= PREFIX then
                return
            end
            pcall(PS.OnAddonMessage, PS, message, sender)
            return
        end
        localScore = nil
        if C_Timer and C_Timer.After then
            C_Timer.After(0.5, function()
                PS:RefreshLocalScore(true)
            end)
        else
            PS:RefreshLocalScore(true)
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
    if C_Timer and C_Timer.After then
        C_Timer.After(3, function()
            PS:RefreshLocalScore(true)
        end)
    end
end
