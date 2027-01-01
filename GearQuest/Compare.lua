local _, GQ = ...
local L = GQ.L

GQ.Compare = GQ.Compare or {}

-- Damage specs ignore Healing Done at score time (pipeline score.py and CustomSpec.lua).
local HEALER_SPEC = {
    PALADIN = { holy = true },
    DRUID = { restoration = true },
    SHAMAN = { restoration = true },
    PRIEST = { holy = true, discipline = true },
}

local function GetItemLevel(itemLinkOrId, entry)
    if type(entry) == "table" and entry.minLevel then
        local itemId = entry.itemId or itemLinkOrId
        if itemId then
            local _, _, _, itemLevel = GetItemInfo(itemId)
            if itemLevel and itemLevel > 0 then
                return itemLevel
            end
        end
        return entry.minLevel
    end

    if not itemLinkOrId then
        return 0
    end

    if type(itemLinkOrId) == "number" then
        local _, _, _, itemLevel = GetItemInfo(itemLinkOrId)
        return itemLevel or 0
    end

    local _, _, _, itemLevel = GetItemInfo(itemLinkOrId)
    return itemLevel or 0
end

function GQ.Compare:GetEquippedItemLevel(slotName)
    local invSlots = GQ.Data:GetInventorySlots(slotName)
    if #invSlots == 0 then
        return 0
    end

    if #invSlots == 1 then
        local link = GetInventoryItemLink("player", invSlots[1])
        return GetItemLevel(link)
    end

    -- Rings/trinkets: compare against the weaker equipped slot.
    local lowestIlvl
    for _, invSlot in ipairs(invSlots) do
        local ilvl = GetItemLevel(GetInventoryItemLink("player", invSlot))
        if lowestIlvl == nil or ilvl < lowestIlvl then
            lowestIlvl = ilvl
        end
    end

    return lowestIlvl or 0
end

-- Lower-tier armor only ranks if it is clearly stronger than the best preferred-tier option.
local LOWER_ARMOR_ILVL_MARGIN = 8
local LOWER_ARMOR_SCORE_PENALTY = 500

-- Stat-based BiS reordering applies to generated sub-60 picks only.
-- Hand-curated Data.lua rows (generated=false, curatedRank) keep their
-- professional list order. A Wowhead page piece is still the scored rank.
-- Only Guide Gear chooses which rows show. It does not move one ahead.
-- Weights come from GearQuest/_generated/*.weights.json (TBC stat priorities) via
-- StatWeights.generated.lua — spec-aware at every level when the player has
-- picked (or defaulted) a spec. levelling_1_9 is only the no-spec fallback.
-- Weapons still rank on pipeline DPS, not these weights.
-- https://www.wowhead.com/tbc/guide/classic-the-burning-crusade-stats-overview

local STAT_NAME_TO_KEY = {
    Agility = "agi",
    Strength = "str",
    Intellect = "int",
    Stamina = "sta",
    Spirit = "spi",
    ["Attack Power"] = "ap",
    ["Ranged Attack Power"] = "rap",
    ["Feral Attack Power"] = "feralAp",
    ["Feral Combat"] = "feralCombat",
    Healing = "heal",
    ["Spell Damage"] = "sp",
    ["Spell Power"] = "sp",
    ["Hit Rating"] = "hit",
    ["Ranged Hit Rating"] = "hitRanged",
    ["Critical Strike Rating"] = "crit",
    ["Critical Strike"] = "crit",
    ["Haste Rating"] = "haste",
    ["Expertise Rating"] = "expertise",
    ["Armor Penetration Rating"] = "armorPen",
    ["Spell Hit Rating"] = "spellHit",
    ["Spell Critical Strike Rating"] = "spellCrit",
    ["Spell Critical Strike"] = "spellCrit",
    ["Spell Haste Rating"] = "spellHaste",
    ["Shadow Spell Power"] = "spShadow",
    ["Fire Spell Power"] = "spFire",
    ["Frost Spell Power"] = "spFrost",
    ["Nature Spell Power"] = "spNature",
    ["Arcane Spell Power"] = "spArcane",
    ["Holy Spell Power"] = "spHoly",
    Armor = "armor",
    Parry = "parry",
    Dodge = "dodge",
    Block = "blockRating",
    ["Mana per 5"] = "mp5",
    ["Health per 5"] = "hp5",
    Defense = "defense",
    ["Block Value"] = "blockValue",
    ["Spell Penetration"] = "spellPen",
    ["Fire Resistance"] = "resFire",
    ["Nature Resistance"] = "resNature",
    ["Frost Resistance"] = "resFrost",
    ["Shadow Resistance"] = "resShadow",
    ["Arcane Resistance"] = "resArcane",
}

-- Pawn's stats that the spec row may leave at 0. A 0 is not written to
-- ScoringWeights, and the 0.5 fallback must not price them.
local ZERO_WHEN_UNSET = {
    spellPen = true, blockValue = true,
    resFire = true, resNature = true, resFrost = true, resShadow = true, resArcane = true,
}

local DEFAULT_STAT_WEIGHT = {
    agi = 0.5,
    str = 0.5,
    int = 0.5,
    sta = 0.35,
    spi = 0.25,
    ap = 0.15,
    heal = 0.5,
    sp = 0.5,
}

local function GetStatWeightProfile(classFile, playerLevel, specId)
    local classWeights = GQ.StatWeights and GQ.StatWeights[classFile]
    if not classWeights then
        return nil
    end

    if specId and classWeights[specId] then
        return classWeights[specId]
    end

    if playerLevel <= 9 and classWeights.levelling_1_9 then
        return classWeights.levelling_1_9
    end

    return classWeights.default
end

-- A custom spec ranks its hunt list with GQ.Custom:Weights. A worn link
-- scored with any other row lands on another scale than that list, and the
-- worn piece can read above rank #1.
local customWeightCache = {}
local function CustomSpecWeights(classFile, specId, level)
    local custom = GQ.Custom and classFile and specId and GQ.Custom.Get and GQ.Custom:Get(classFile, specId)
    if not custom or not GQ.Custom.Weights then
        return nil, nil
    end
    local now = GetTime and GetTime() or 0
    local cache = customWeightCache
    if cache.record ~= custom or cache.level ~= level or cache.at ~= now then
        cache.record, cache.level, cache.at = custom, level, now
        cache.weights = GQ.Custom:Weights(classFile, custom, level)
    end
    return cache.weights, custom
end

local function ResolveStatWeightKey(statName)
    local key = STAT_NAME_TO_KEY[statName]
    if key then
        return key
    end

    if statName:find("forms only", 1, true) then
        return "feralAp"
    end
    if statName:lower():find("feral combat", 1, true) then
        return "feralCombat"
    end

    local lower = statName:lower()
    if lower:find("spell hit", 1, true) then
        return "spellHit"
    end
    if lower:find("ranged hit", 1, true) or lower:find("hit with ranged", 1, true) then
        return "hitRanged"
    end
    if lower:find("spell crit", 1, true) or lower:find("spell critical", 1, true) then
        return "spellCrit"
    end
    if lower:find("spell haste", 1, true) then
        return "spellHaste"
    end
    if lower:find("hit rating", 1, true) or lower:find("improves hit", 1, true) then
        return "hit"
    end
    if lower:find("crit rating", 1, true) or lower:find("critical strike", 1, true) then
        return "crit"
    end
    if lower:find("haste rating", 1, true) then
        return "haste"
    end
    if lower:find("expertise", 1, true) then
        return "expertise"
    end
    if lower:find("armor penetration", 1, true) then
        return "armorPen"
    end

    return nil
end

-- Hunters and warlocks rely on pets for mitigation; mail/leather/cloth tier should not
-- reorder DPS gear — only stat totals matter for BiS display.
local ARMOR_CLASS_NEUTRAL_CLASSES = {
    HUNTER = true,
    WARLOCK = true,
}

local function GetArmorClassMultiplier(itemId)
    if not itemId or not GQ.StatWeightsArmorClass or not GQ.Equip or not GQ.Equip.GetItemArmorSubclass then
        return 1
    end

    local classFile = GQ.GetEffectiveClass and GQ:GetEffectiveClass() or "WARRIOR"
    if ARMOR_CLASS_NEUTRAL_CLASSES[classFile] then
        return 1
    end

    local subclass = GQ.Equip:GetItemArmorSubclass(itemId)
    if not subclass then
        return 1
    end

    local playerLevel = GQ.GetEffectiveLevel and GQ:GetEffectiveLevel() or 1
    local specId = GQ.GetEffectiveSpec and GQ:GetEffectiveSpec() or nil
    local classTable = GQ.StatWeightsArmorClass[classFile]
    if not classTable then
        return 1
    end

    local specTable
    local custom = GQ.Custom and specId and GQ.Custom.Get and GQ.Custom:Get(classFile, specId)
    if custom then
        specTable = classTable[custom.base] or classTable.default
    elseif specId and classTable[specId] then
        specTable = classTable[specId]
    elseif playerLevel <= 9 and classTable.levelling_1_9 then
        specTable = classTable.levelling_1_9
    else
        specTable = classTable.default
    end

    if not specTable then
        return 1
    end

    return specTable[subclass] or 1
end

local LEGACY_STAT_WEIGHT = {
    Agility = 1.0,
    Strength = 1.0,
    Stamina = 0.35,
    Intellect = 0.8,
    Spirit = 0.5,
    ["Attack Power"] = 0.15,
    ["Spell Damage"] = 0.8,
    Healing = 0.5,
}

local function TrimStatName(name)
    if strtrim then
        return strtrim(name)
    end
    return (name:gsub("^%s*(.-)%s*$", "%1"))
end

local function SuffixStatWeight(statName)
    return GQ.Compare:GetStatWeight(statName)
end

function GQ.Compare:GetStatWeight(statName)
    statName = TrimStatName(statName)
    local classFile = GQ.GetEffectiveClass and GQ:GetEffectiveClass() or "WARRIOR"
    local playerLevel = GQ.GetEffectiveLevel and GQ:GetEffectiveLevel() or 1
    local specId = GQ.GetEffectiveSpec and GQ:GetEffectiveSpec() or nil
    local customWeights, custom = CustomSpecWeights(classFile, specId, playerLevel)
    if custom then
        specId = custom.base
    end

    local profile = GetStatWeightProfile(classFile, playerLevel, specId)
    local key = ResolveStatWeightKey(statName)
    -- Spell crit and spell haste are the same crit and haste. Spell hit
    -- and ranged hit stay their own stats and use those weights.
    local unified = {
        spellCrit = "crit", critRanged = "crit",
        spellHaste = "haste",
    }
    if key and unified[key] then
        key = unified[key]
    end
    -- The scoring row is weights.json, the sheet number the hunt list uses.
    -- It wins over the older per-class table for every stat it covers. A
    -- stat it leaves out is 0 for that spec. WARRIOR.weights.json still had
    -- Protection hit at 2.5 and crit at 3.5 after the sheet said 25 and 42.
    if key then
        local weights = customWeights
        if not weights then
            local scoring = GQ.ScoringClassTable and GQ:ScoringClassTable(classFile, playerLevel)
            local specRow = scoring and specId and scoring[specId]
            weights = specRow and specRow.weights
        end
        if weights then
            if weights[key] ~= nil then
                return weights[key]
            end
            if GQ.ScoringWeightLabels and GQ.ScoringWeightLabels[key] then
                return 0
            end
        end
    end
    if profile then
        if key and profile[key] ~= nil then
            return profile[key]
        end
    end
    -- A ranged attack power line uses the rap weight. Hunters store the same
    -- number as attack power. A spec that does not price it scores 0, not
    -- the attack power weight and not the generic 0.5 fallback.
    if key == "rap" or key == "feralCombat" or (key and ZERO_WHEN_UNSET[key]) then
        return 0
    end

    return LEGACY_STAT_WEIGHT[statName] or DEFAULT_STAT_WEIGHT[STAT_NAME_TO_KEY[statName]] or 0.5
end

-- Best possible roll from a suffixRange string ("+1-2 Agility", "+11 Agility", etc.).
function GQ.Compare:ScoreSuffixRangeMax(suffixRange)
    if not suffixRange or suffixRange == "" then
        return 0
    end

    local total = 0
    local ranged = {}

    for minVal, maxVal, statName in suffixRange:gmatch("+(%d+)-(%d+) ([^,]+)") do
        ranged[minVal .. "-" .. maxVal .. " " .. statName] = true
        total = total + tonumber(maxVal) * SuffixStatWeight(statName)
    end

    for val, statName in suffixRange:gmatch("+(%d+) ([^,]+)") do
        local token = val .. " " .. statName
        local isRangeHalf = false
        for key in pairs(ranged) do
            if key:find("^" .. val .. "-", 1, false) and key:find(statName, 1, true) then
                isRangeHalf = true
                break
            end
        end
        if not isRangeHalf then
            total = total + tonumber(val) * SuffixStatWeight(statName)
        end
    end

    return total
end

function GQ.Compare:ScoreSuffixRangeExpected(suffixRange, suffixChance)
    if not suffixRange or suffixRange == "" then
        return 0
    end

    local maxScore = self:ScoreSuffixRangeMax(suffixRange)
    if maxScore <= 0 then
        return 0
    end

    local chance = suffixChance
    if not chance or chance <= 0 then
        chance = 10
    elseif chance > 100 then
        chance = 100
    end

    local midpoint = 0
    local ranged = {}
    local hasRange = false

    for minVal, maxVal, statName in suffixRange:gmatch("+(%d+)-(%d+) ([^,]+)") do
        hasRange = true
        ranged[minVal .. "-" .. maxVal .. " " .. statName] = true
        midpoint = midpoint + ((tonumber(minVal) + tonumber(maxVal)) / 2) * SuffixStatWeight(statName)
    end

    for val, statName in suffixRange:gmatch("+(%d+) ([^,]+)") do
        local isRangeHalf = false
        for key in pairs(ranged) do
            if key:find("^" .. val .. "-", 1, false) and key:find(statName, 1, true) then
                isRangeHalf = true
                break
            end
        end
        if not isRangeHalf then
            hasRange = true
            midpoint = midpoint + tonumber(val) * SuffixStatWeight(statName)
        end
    end

    if not hasRange then
        midpoint = maxScore
    end

    return midpoint * (chance / 100)
end

local function ParseStatAmount(statKey)
    if not statKey then
        return nil, nil
    end

    local amount, statName = statKey:match("+(%d+) (.+)")
    if amount and statName then
        return tonumber(amount), TrimStatName(statName)
    end

    amount, statName = statKey:match("(%d+) (.+)")
    if amount and statName then
        return tonumber(amount), TrimStatName(statName)
    end

    local modAliases = {
        ITEM_MOD_AGILITY_SHORT = "Agility",
        ITEM_MOD_STRENGTH_SHORT = "Strength",
        ITEM_MOD_STAMINA_SHORT = "Stamina",
        ITEM_MOD_INTELLECT_SHORT = "Intellect",
        ITEM_MOD_SPIRIT_SHORT = "Spirit",
        ITEM_MOD_ATTACK_POWER_SHORT = "Attack Power",
        ITEM_MOD_RANGED_ATTACK_POWER_SHORT = "Ranged Attack Power",
        ITEM_MOD_FERAL_ATTACK_POWER_SHORT = "Feral Attack Power",
        ITEM_MOD_HIT_RATING_SHORT = "Hit Rating",
        ITEM_MOD_HIT_RATING = "Hit Rating",
        ITEM_MOD_HIT_MELEE_RATING = "Hit Rating",
        ITEM_MOD_HIT_RANGED_RATING = "Ranged Hit Rating",
        ITEM_MOD_CRIT_RATING_SHORT = "Critical Strike Rating",
        ITEM_MOD_CRIT_RATING = "Critical Strike Rating",
        ITEM_MOD_CRIT_MELEE_RATING = "Critical Strike Rating",
        ITEM_MOD_CRIT_RANGED_RATING = "Critical Strike Rating",
        ITEM_MOD_HASTE_RATING_SHORT = "Haste Rating",
        ITEM_MOD_HASTE_RATING = "Haste Rating",
        ITEM_MOD_HASTE_MELEE_RATING = "Haste Rating",
        ITEM_MOD_HASTE_RANGED_RATING = "Haste Rating",
        ITEM_MOD_EXPERTISE_RATING_SHORT = "Expertise Rating",
        ITEM_MOD_EXPERTISE_RATING = "Expertise Rating",
        ITEM_MOD_ARMOR_PENETRATION_RATING_SHORT = "Armor Penetration Rating",
        ITEM_MOD_ARMOR_PENETRATION_RATING = "Armor Penetration Rating",
        ITEM_MOD_HIT_SPELL_RATING_SHORT = "Spell Hit Rating",
        ITEM_MOD_HIT_SPELL_RATING = "Spell Hit Rating",
        ITEM_MOD_CRIT_SPELL_RATING_SHORT = "Spell Critical Strike Rating",
        ITEM_MOD_CRIT_SPELL_RATING = "Spell Critical Strike Rating",
        ITEM_MOD_HASTE_SPELL_RATING_SHORT = "Spell Haste Rating",
        ITEM_MOD_HASTE_SPELL_RATING = "Spell Haste Rating",
        ITEM_MOD_SPELLPOWER_SHORT = "Spell Damage",
        ITEM_MOD_SPELL_POWER_SHORT = "Spell Damage",
        -- Classic healing and spell damage are separate stats. The combined
        -- "damage and healing" line arrives as spell power and is also added
        -- to Healing in ScoreNormalizedStats.
        ITEM_MOD_SPELL_HEALING_DONE_SHORT = "Healing",
        ITEM_MOD_SPELL_HEALING_DONE = "Healing",
        ITEM_MOD_SPELL_DAMAGE_DONE_SHORT = "Spell Damage",
        ITEM_MOD_SPELL_DAMAGE_DONE = "Spell Damage",
        ITEM_MOD_ARMOR_SHORT = "Armor",
        ITEM_MOD_SHADOW_SPELL_POWER = "Shadow Spell Power",
        ITEM_MOD_FIRE_SPELL_POWER = "Fire Spell Power",
        ITEM_MOD_FROST_SPELL_POWER = "Frost Spell Power",
        ITEM_MOD_NATURE_SPELL_POWER = "Nature Spell Power",
        ITEM_MOD_ARCANE_SPELL_POWER = "Arcane Spell Power",
        ITEM_MOD_HOLY_SPELL_POWER = "Holy Spell Power",
        ITEM_MOD_SPELL_PENETRATION_SHORT = "Spell Penetration",
        RESISTANCE2_NAME = "Fire Resistance",
        RESISTANCE3_NAME = "Nature Resistance",
        RESISTANCE4_NAME = "Frost Resistance",
        RESISTANCE5_NAME = "Shadow Resistance",
        RESISTANCE6_NAME = "Arcane Resistance",
    }
    local alias = modAliases[statKey]
    if alias then
        return nil, alias
    end

    return nil, nil
end

local function MergeItemStatTable(into, from)
    if type(from) ~= "table" then
        return
    end
    for statKey, amount in pairs(from) do
        if type(amount) == "number" and amount > 0 then
            into[statKey] = amount
        end
    end
end

local function CollectItemStats(itemLink, itemId)
    local statTable = {}

    if GetItemStats and itemLink then
        local base = {}
        if GetItemStats(itemLink, base) then
            MergeItemStatTable(statTable, base)
        end
    end

    if C_Item and C_Item.GetItemStats then
        local enriched = C_Item.GetItemStats(itemLink or itemId)
        MergeItemStatTable(statTable, enriched)
    end

    return statTable
end

local function IsSpellPowerKey(statKey)
    return statKey == "ITEM_MOD_SPELL_POWER_SHORT"
        or statKey == "ITEM_MOD_SPELLPOWER_SHORT"
        or statKey == "Spell Power"
end

-- The sheet number is the score. Do not multiply stamina, armor, or mana by level.
local function LeveledStatWeight(statName)
    return SuffixStatWeight(statName)
end

local function ScoreNormalizedStats(statTable, leveled)
    local byName = {}
    local spellPower = 0

    for statKey, amount in pairs(statTable) do
        if type(amount) == "number" and amount > 0 then
            local parsedAmount, statName = ParseStatAmount(statKey)
            if statName then
                local value = parsedAmount or amount
                -- The same aura can appear twice. Take the larger reading.
                byName[statName] = math.max(byName[statName] or 0, value)
                if IsSpellPowerKey(statKey) and value > spellPower then
                    spellPower = value
                end
            end
        end
    end

    -- Ranged attack power stays on its own weight. Hunters price it the same
    -- as attack power. Every other class leaves that weight at 0.

    -- Classic spell power is damage and healing. Healers score the healing
    -- half, and casters still score the damage half.
    if spellPower > 0 then
        byName.Healing = math.max(byName.Healing or 0, spellPower)
    end

    local weightOf = leveled and LeveledStatWeight or SuffixStatWeight
    local total = 0
    for statName, amount in pairs(byName) do
        total = total + amount * weightOf(statName)
    end

    return total
end

local function ParseTooltipStatLine(text, byName)
    text = GQ.PublicText(text)
    if not text then
        return
    end
    -- "Restores 30 Health per 5 sec in Swamp areas." works only in that
    -- terrain. Rune of Duty keeps "Increases all Resistances by 3." and drops
    -- the Forest sentence after it.
    if text:lower():find(" area", 1, true) then
        local kept = {}
        for sentence in text:gmatch("[^%.]+%.?") do
            local s = sentence:lower()
            if not (s:find("%sin%s") and s:find("%sareas?[%.%s]*$")) then
                kept[#kept + 1] = sentence
            end
        end
        text = table.concat(kept)
        if not text:find("%d") then
            return
        end
    end

    local lower = text:lower()
    -- A party-only line is not the wearer's stat.
    if not lower:find("party", 1, true) then
        local heal, damage = text:match("[Ii]ncreases healing done by up to (%d+) and damage done by up to (%d+)")
        if heal and damage then
            byName.Healing = math.max(byName.Healing or 0, tonumber(heal))
            byName["Spell Damage"] = math.max(byName["Spell Damage"] or 0, tonumber(damage))
        end
        local both = text:match("[Ii]ncreases damage and healing done by magical spells and effects by up to (%d+)")
            or text:match("^Equip: [Ii]ncreases spell damage and healing by up to (%d+)")
            -- Snowrunners. The Snowy-areas sentence after it only doubles the amount.
            or text:match("[Ii]ncreases damage and healing done by up to (%d+) for all magical spells")
        if both then
            local amount = tonumber(both)
            byName.Healing = math.max(byName.Healing or 0, amount)
            byName["Spell Damage"] = math.max(byName["Spell Damage"] or 0, amount)
        end
        -- "Increases damage done by Shadow spells and effects by up to 9."
        -- A school line is that school's spell power, not generic spell power.
        -- "magical" is the generic line above.
        local school, schoolAmount = text:match("[Ii]ncreases damage done by (%a+) spells and effects by up to (%d+)")
        if school and schoolAmount and school:lower() ~= "magical" then
            local schoolStat = {
                shadow = "Shadow Spell Power",
                fire = "Fire Spell Power",
                frost = "Frost Spell Power",
                nature = "Nature Spell Power",
                arcane = "Arcane Spell Power",
                holy = "Holy Spell Power",
            }
            local statName = schoolStat[school:lower()]
            if statName then
                byName[statName] = math.max(byName[statName] or 0, tonumber(schoolAmount))
            end
        end
    end
    -- "+5 All Resistances" is five points in each school. A set line is not the piece.
    local allResist = text:match("^%+(%d+) All Resistances")
        or text:match("^%+(%d+) to All Resistances")
        or text:match("^Equip: [Ii]ncreases all [Rr]esistances by (%d+)")
    if allResist then
        for _, name in ipairs({ "Fire Resistance", "Nature Resistance", "Frost Resistance", "Shadow Resistance", "Arcane Resistance" }) do
            byName[name] = math.max(byName[name] or 0, tonumber(allResist))
        end
    end
    local armorAmount = text:match("^(%d+) Armor%s*$")
    if armorAmount then
        byName.Armor = math.max(byName.Armor or 0, tonumber(armorAmount))
    end

    for amount, stat in text:gmatch("+(%d+) ([^+]+)") do
        stat = TrimStatName(stat)
        if ResolveStatWeightKey(stat) or STAT_NAME_TO_KEY[stat] then
            byName[stat] = math.max(byName[stat] or 0, tonumber(amount))
        end
    end

    local patterns = {
        { "(%d+) hit rating", "Hit Rating" },
        { "[Ii]mproves hit rating by (%d+)", "Hit Rating" },
        { "[Ii]ncreases attack power by (%d+)", "Attack Power" },
        { "[Ii]ncreases ranged attack power by (%d+)", "Ranged Attack Power" },
        { "(%d+) critical strike rating", "Critical Strike Rating" },
        { "[Ii]mproves critical strike rating by (%d+)", "Critical Strike Rating" },
        { "[Ii]ncreases damage done by magical spells and effects by up to (%d+)", "Spell Damage" },
        { "[Ii]ncreases healing done by spells and effects by up to (%d+)", "Healing" },
        { "[Ii]ncreas[a-z]* [Ff]eral [Cc]ombat %+(%d+)", "Feral Combat" },
        { "[Rr]estores %+?(%d+) mana per 5", "Mana per 5" },
        { "[Rr]estores %+?(%d+) health per 5", "Health per 5" },
        { "[Ii]ncreased [Dd]efense %+(%d+)", "Defense" },
        { "[Ii]ncreases your defense skill by (%d+)", "Defense" },
        { "[Ii]ncreases defense by (%d+)", "Defense" },
        { "^Equip: [Ii]ncreases the block value of your shield by (%d+)", "Block Value" },
        { "^Equip: [Ii]ncreases your spell penetration by (%d+)", "Spell Penetration" },
        { "^Equip: [Yy]our spells pierce (%d+) [Mm]agical [Rr]esistance", "Spell Penetration" },
        { "^Equip: [Dd]ecreases the magical resistances of your spell targets by (%d+)", "Spell Penetration" },
    }

    for _, pattern in ipairs(patterns) do
        local amount = text:match(pattern[1])
        if not amount and lower then
            amount = lower:match(pattern[1]:lower())
        end
        if amount then
            local statName = pattern[2]
            byName[statName] = math.max(byName[statName] or 0, tonumber(amount))
        end
    end
end

local RATING_REPLACED_BY_PERCENT

local function ScoreItemStatsFromTooltip(itemId, itemLink, leveled)
    if not GQ.Data or not GQ.Data.GetTooltipScanner then
        return 0
    end

    local scanner = GQ.Data:GetTooltipScanner()
    if not scanner then
        return 0
    end

    scanner:SetOwner(UIParent, "ANCHOR_NONE")
    scanner:ClearLines()

    if itemLink then
        scanner:SetHyperlink(itemLink)
    elseif itemId then
        scanner:SetHyperlink("item:" .. itemId)
    else
        return 0
    end

    local byName = {}
    local percentByName = {}
    local dps
    local penalty = 0
    local scannerName = scanner:GetName()
    local weightOf = leveled and LeveledStatWeight or SuffixStatWeight
    -- A percent on the Equip line is that many percent. A stored rating
    -- beside it is the old scale and must not be scored as well. A timed
    -- proc ("for 9 sec") and a Chance on hit are not permanent stats.
    local chancePercent = {
        { "^equip: improves your chance to hit with ranged weapons by ([%d%.]+)%%", "Ranged Hit Rating" },
        { "^equip: improves your chance to hit with spells by ([%d%.]+)%%", "Spell Hit Rating" },
        { "^equip: increases your spell hit chance by ([%d%.]+)%%", "Spell Hit Rating" },
        { "^equip: improves your chance to hit by ([%d%.]+)%%", "Hit Rating" },
        { "^equip: improves your chance to get a critical strike with spells by ([%d%.]+)%%", "Critical Strike" },
        { "^equip: improves your chance to get a critical strike by ([%d%.]+)%%", "Critical Strike" },
        { "^equip: increases your chance to dodge an attack by ([%d%.]+)%%", "Dodge" },
        { "^equip: increases your chance to parry an attack by ([%d%.]+)%%", "Parry" },
        { "^equip: increases your chance to block attacks with a shield by ([%d%.]+)%%", "Block" },
        { "^equip: increases your attack speed and casting speed by ([%d%.]+)%%", "Haste Rating" },
        { "^equip: reduces chance to be dodged or parried by ([%d%.]+)%%", "Expertise Rating" },
    }
    local chancePenalty = {
        { "^equip: decreases your chance to parry an attack by ([%d%.]+)%%", "Parry" },
        { "^equip: decreases your chance to dodge an attack by ([%d%.]+)%%", "Dodge" },
        { "^equip: decreases your chance to hit with ranged weapons by ([%d%.]+)%%", "Ranged Hit Rating" },
        { "^equip: decreases your chance to hit with spells by ([%d%.]+)%%", "Spell Hit Rating" },
        { "^equip: decreases your spell hit chance by ([%d%.]+)%%", "Spell Hit Rating" },
        { "^equip: decreases your chance to hit by ([%d%.]+)%%", "Hit Rating" },
        { "^equip: decreases your chance to get a critical strike by ([%d%.]+)%%", "Critical Strike" },
        { "^equip: decreases your chance to block attacks with a shield by ([%d%.]+)%%", "Block" },
    }
    for i = 1, scanner:NumLines() do
        local line = _G[scannerName .. "TextLeft" .. i]
        local text = line and GQ.PublicText(line:GetText())
        if text then
            ParseTooltipStatLine(text, byName)
            local lower = text:lower()
            for _, pattern in ipairs(chancePenalty) do
                local amount = lower:match(pattern[1])
                if amount then
                    -- A minus chance retracts that stat. It is not a benefit.
                    penalty = penalty - tonumber(amount) * weightOf(pattern[2])
                    break
                end
            end
            local timed = lower:find(" for %d+ sec", 1) or lower:find("chance on hit", 1, true)
            if not timed then
                for _, pattern in ipairs(chancePercent) do
                    local amount = lower:match(pattern[1])
                    if amount then
                        local value = tonumber(amount)
                        if value and value > 0 then
                            local statName = pattern[2]
                            percentByName[statName] = math.max(percentByName[statName] or 0, value)
                        end
                        break
                    end
                end
            end
            if not dps then
                local found = text:match("%(([%d%.]+) damage per second%)")
                    or text:match("([%d%.]+) damage per second")
                dps = found and tonumber(found)
            end
        end
    end

    -- The visible percent replaces a rating on the same tooltip. 1% crit
    -- must not sit beside 14 critical strike rating.
    for statName, value in pairs(percentByName) do
        local names = RATING_REPLACED_BY_PERCENT[statName]
        if names then
            for name in pairs(names) do
                byName[name] = nil
            end
        end
        byName[statName] = value
    end

    -- Mana per 5, health per 5, and defense are not in the client stat
    -- table. They ride with the percent lines so the worn score still
    -- counts them when the tooltip total is not the one that wins.
    for _, name in ipairs({ "Mana per 5", "Health per 5", "Defense" }) do
        if byName[name] then
            percentByName[name] = byName[name]
        end
    end

    local total = 0
    for statName, amount in pairs(byName) do
        total = total + amount * weightOf(statName)
    end

    return total, dps, penalty, percentByName
end

-- GetItemStats still reports the old rating (14 crit rating is 1% crit).
-- When the tooltip states the percent, that rating is not a second bonus.
RATING_REPLACED_BY_PERCENT = {
    ["Hit Rating"] = { ["Hit Rating"] = true },
    ["Ranged Hit Rating"] = { ["Ranged Hit Rating"] = true },
    ["Spell Hit Rating"] = { ["Spell Hit Rating"] = true },
    ["Critical Strike"] = {
        ["Critical Strike Rating"] = true,
        ["Critical Strike"] = true,
        ["Spell Critical Strike Rating"] = true,
        ["Spell Critical Strike"] = true,
    },
    Dodge = { Dodge = true },
    Parry = { Parry = true },
    Block = { Block = true },
    ["Haste Rating"] = { ["Haste Rating"] = true, ["Spell Haste Rating"] = true },
    ["Expertise Rating"] = { ["Expertise Rating"] = true },
}

local function WithoutReplacedRatings(statTable, percentByName)
    if not percentByName or not next(percentByName) then
        return statTable
    end
    local drop = {}
    for statName in pairs(percentByName) do
        local names = RATING_REPLACED_BY_PERCENT[statName]
        if names then
            for name in pairs(names) do
                drop[name] = true
            end
        end
    end
    local cleaned = {}
    for key, amount in pairs(statTable) do
        local _, parsed = ParseStatAmount(key)
        if not (parsed and drop[parsed]) then
            cleaned[key] = amount
        end
    end
    return cleaned
end

local function PercentStatScore(percentByName)
    local total = 0
    if not percentByName then
        return total
    end
    for statName, amount in pairs(percentByName) do
        if type(amount) == "number" and amount > 0 then
            total = total + amount * SuffixStatWeight(statName)
        end
    end
    return total
end

-- What a Use, chance-on-hit, or when-struck effect is worth to this spec at this
-- level: the number the hunt score adds. A custom spec takes its base spec's.
-- An item with no row here returns 0.
local function EffectScore(itemId)
    local row = itemId and GQ.EffectScores and GQ.EffectScores[itemId]
    if not row then
        return 0
    end
    local classFile = GQ.GetEffectiveClass and GQ:GetEffectiveClass()
    local specId = GQ.Data and GQ.Data.RuleSpec and GQ.Data:RuleSpec()
    local level = GQ.GetEffectiveLevel and GQ:GetEffectiveLevel() or 1
    local specs = classFile and row[classFile]
    local pair = specs and specId and specs[specId]
    if not pair then
        return 0
    end
    return pair[level >= 60 and 2 or 1] or 0
end

local function WeaponDpsWeight(slotName)
    local classFile = GQ.GetEffectiveClass and GQ:GetEffectiveClass()
    local specId = GQ.GetEffectiveSpec and GQ:GetEffectiveSpec()
    local level = GQ.GetEffectiveLevel and GQ:GetEffectiveLevel() or 1
    local dps, dpsRanged = 0, 0
    local custom = GQ.Custom and classFile and specId and GQ.Custom.Get and GQ.Custom:Get(classFile, specId)
    if custom and GQ.Custom.Weights then
        local _, dw, dr = GQ.Custom:Weights(classFile, custom, level)
        dps, dpsRanged = dw or 0, dr or 0
    else
        local classTable = GQ.ScoringClassTable and classFile and GQ:ScoringClassTable(classFile, level)
        local specRow = classTable and specId and classTable[specId]
        if specRow then
            dps = specRow.dpsWeight or 0
            dpsRanged = specRow.dpsWeightRanged or 0
        end
    end
    if slotName == "Ranged" then
        return dpsRanged
    end
    -- The hunt prices the printed damage the same in either hand.
    return dps
end

-- The worn random-suffix link, scored the way the hunt scores stats.
-- Spell power counts as healing and as spell damage. Weapon damage uses
-- this spec's weapon weight in either hand.
-- A zero means the item is not loaded yet.
function GQ.Compare:ScoreItemLinkStats(itemLink, slotName)
    if not itemLink or itemLink == "" then
        return 0
    end
    local itemId = tonumber(itemLink) or tonumber(string.match(tostring(itemLink), "item:(%d+)"))
    if itemId and GQ.Equip and GQ.Equip.IsItemDataCached and not GQ.Equip:IsItemDataCached(itemId) then
        if GQ.Equip.PrimeItem then
            GQ.Equip:PrimeItem(itemId)
        end
        return 0
    end

    local link = type(itemLink) == "string" and itemLink or nil
    local statTable = CollectItemStats(link, itemId)
    local dpsWeight = WeaponDpsWeight(slotName)
    local tooltipScore, dps, penalty, percentByName
    -- The percent lines decide whether a rating key is real. Read the
    -- tooltip first so 1% crit is not scored as 14 rating.
    tooltipScore, dps, penalty, percentByName = ScoreItemStatsFromTooltip(itemId, link, true)
    statTable = WithoutReplacedRatings(statTable, percentByName)
    local apiScore = next(statTable) and ScoreNormalizedStats(statTable, true) or 0
    apiScore = (apiScore or 0) + PercentStatScore(percentByName)
    local statScore = apiScore or 0
    if tooltipScore and tooltipScore > statScore then
        statScore = tooltipScore
    end
    if penalty then
        statScore = statScore + penalty
    end
    if dps and dps > 0 and dpsWeight > 0 then
        statScore = statScore + dps * dpsWeight
    end
    -- The armor-type share is on the stats. The effect is added after it, the
    -- same order as the hunt score.
    local effectScore = EffectScore(itemId)
    if statScore + effectScore <= 0 then
        return 0
    end
    if itemId then
        statScore = statScore * GetArmorClassMultiplier(itemId)
    end
    return statScore + effectScore
end

function GQ.Compare:ScoreItemStats(entry)
    if not entry or not entry.itemId then
        return 0
    end

    if GQ.Equip and GQ.Equip.PrimeItem then
        GQ.Equip:PrimeItem(entry.itemId)
    else
        GetItemInfo(entry.itemId)
    end

    local itemLink = select(2, GetItemInfo(entry.itemId))
    if not itemLink then
        itemLink = "item:" .. entry.itemId
    end

    local statTable = CollectItemStats(itemLink, entry.itemId)
    local tooltipScore, _, penalty, percentByName = ScoreItemStatsFromTooltip(entry.itemId, itemLink)
    statTable = WithoutReplacedRatings(statTable, percentByName)
    local apiScore = next(statTable) and ScoreNormalizedStats(statTable) or 0
    apiScore = (apiScore or 0) + PercentStatScore(percentByName)
    local statScore = math.max(apiScore, tooltipScore or 0)
    if penalty then
        statScore = statScore + penalty
    end
    local effectScore = EffectScore(entry.itemId)

    if statScore + effectScore <= 0 then
        return 0
    end

    return statScore * GetArmorClassMultiplier(entry.itemId) + effectScore
end

function GQ.Compare:GetEntryPowerScore(entry)
    if not entry then
        return 0
    end

    if entry.suffix and entry.suffixRange and entry.suffixRange ~= "" then
        local maxSuffix = self:ScoreSuffixRangeMax(entry.suffixRange)
        local score = maxSuffix
        if entry.pipelineScore then
            score = math.max(score, entry.pipelineScore)
        end
        return score
    end

    if entry.pipelineScore then
        return entry.pipelineScore
    end

    return self:ScoreItemStats(entry)
end

function GQ.Compare:ScoreEntry(entry, equippedIlvl, slotName, maxPreferredIlvl)
    local itemIlvl = GetItemLevel(entry.itemId, entry)
    local upgradeDelta = itemIlvl - equippedIlvl

    -- Simple relevance: prefer higher item level upgrades; slight bonus for quest/boss sources.
    local sourceBonus = 0
    if entry.sourceType == "quest_reward" then
        sourceBonus = 2
    elseif entry.sourceType == "boss_drop" or entry.sourceType == "raid_trash" then
        sourceBonus = 1
    elseif entry.sourceType == "vendor" then
        sourceBonus = 1
    elseif entry.sourceType == "profession" then
        sourceBonus = 1
    end

    local armorPenalty = 0
    if slotName and GQ.Equip and GQ.Equip.MeetsArmorPreference then
        local classFile = GQ:GetEffectiveClass()
        local playerLevel = GQ:GetEffectiveLevel()
        if not GQ.Equip:MeetsArmorPreference(entry.itemId, slotName, classFile, playerLevel) then
            if not maxPreferredIlvl or itemIlvl < maxPreferredIlvl + LOWER_ARMOR_ILVL_MARGIN then
                armorPenalty = -LOWER_ARMOR_SCORE_PENALTY
            end
        end
    end

    return upgradeDelta * 10 + sourceBonus + armorPenalty, itemIlvl
end

function GQ.Compare:UsesCuratedOrder(entry)
    if not entry or not entry.curatedRank then
        return false
    end

    local playerLevel = GQ.GetEffectiveLevel and GQ:GetEffectiveLevel() or 1
    if playerLevel >= 60 and not entry.generated then
        return true
    end

    return false
end

-- Unified display sort key: best possible item power first (left / top).
function GQ.Compare:GetSortScore(entry, slotName, equippedIlvl, maxPreferredIlvl)
    if not entry then
        return 0
    end

    if self:UsesCuratedOrder(entry) then
        return 1000000 - entry.curatedRank
    end

    -- Same order as the (i) rank list: curated place, then pipeline score.
    -- A hand-placed Forever piece is not marked generated. Scoring it as raw
    -- item power dropped it out of the three hunt rows while the rank list
    -- still counted it, so the rows read #1, #3, #4 or #1, #3, #2.
    if type(entry.curatedRank) == "number" and entry.curatedRank > 0 then
        return 500000 - entry.curatedRank + (tonumber(entry.pipelineScore) or 0) * 0.0001
    end

    local itemIlvl = GetItemLevel(entry.itemId, entry)
    local score = self:GetEntryPowerScore(entry)

    if score > 0 then
        return score + itemIlvl * 0.001
    end

    local runtimeScore = self:ScoreEntry(entry, equippedIlvl, slotName, maxPreferredIlvl)
    return runtimeScore / 100 + itemIlvl * 0.01
end

function GQ.Compare:RankEntries(entries, slotName, maxResults)
    maxResults = maxResults or 3
    local equippedIlvl = self:GetEquippedItemLevel(slotName)
    local classFile = GQ:GetEffectiveClass()
    local playerLevel = GQ:GetEffectiveLevel()
    local equip = GQ.Equip
    if equip and equip.WithoutItemPrime then
        return equip:WithoutItemPrime(function()
            return self:RankEntriesBody(entries, slotName, maxResults, equippedIlvl, classFile, playerLevel)
        end)
    end
    return self:RankEntriesBody(entries, slotName, maxResults, equippedIlvl, classFile, playerLevel)
end

function GQ.Compare:RankEntriesBody(entries, slotName, maxResults, equippedIlvl, classFile, playerLevel)
    local maxPreferredIlvl = 0
    if GQ.Equip and GQ.Equip.MeetsArmorPreference then
        for _, entry in ipairs(entries) do
            if (not GQ.Equip.MeetsRequiredLevel or GQ.Equip:MeetsRequiredLevel(entry.itemId, playerLevel))
                and GQ.Equip:MeetsArmorPreference(entry.itemId, slotName, classFile, playerLevel) then
                maxPreferredIlvl = math.max(maxPreferredIlvl, GetItemLevel(entry.itemId, entry))
            end
        end
    end

    local scored = {}

    for _, entry in ipairs(entries) do
        if GQ.Equip and GQ.Equip.EntryArmorIsWearable and not GQ.Equip:EntryArmorIsWearable(entry, slotName) then
            -- A hunter cannot wear mail until 40. Leave it out of the three rows.
        elseif not GQ.Equip or not GQ.Equip.MeetsRequiredLevel
            or GQ.Equip:MeetsRequiredLevel(entry.itemId, playerLevel) then
            local sortScore = self:GetSortScore(entry, slotName, equippedIlvl, maxPreferredIlvl)
            local _, itemIlvl = self:ScoreEntry(entry, equippedIlvl, slotName, maxPreferredIlvl)
            table.insert(scored, { entry = entry, sortScore = sortScore, itemIlvl = itemIlvl })
        end
    end

    table.sort(scored, function(a, b)
        if a.sortScore ~= b.sortScore then
            return a.sortScore > b.sortScore
        end

        local rankA = a.entry.curatedRank
        local rankB = b.entry.curatedRank
        if rankA and rankB and rankA ~= rankB then
            return rankA < rankB
        end
        if rankA and not rankB then
            return true
        end
        if rankB and not rankA then
            return false
        end

        return a.itemIlvl > b.itemIlvl
    end)

    local results = {}
    local seenName = {}
    for i = 1, #scored do
        if #results >= maxResults then
            break
        end
        local entry = scored[i].entry
        local name = GQ.Data and GQ.Data.GetItemDisplayName and GQ.Data:GetItemDisplayName(entry.itemId)
        if name and name ~= "" and seenName[name] then
            -- skip PvP rank twin
        else
            if name and name ~= "" then
                seenName[name] = true
            end
            results[#results + 1] = entry
        end
    end

    return results, equippedIlvl
end

local function FormatScoringWeight(value)
    local text = string.format("%.2f", value)
    text = text:gsub("0+$", ""):gsub("%.$", "")
    return text
end

local function ScoringRowsFromWeights(weights, dpsWeight, dpsRanged, speedWeight)
    local rows = {}
    for key, value in pairs(weights or {}) do
        if value > 0 then
            local label = (GQ.ScoringWeightLabels and GQ.ScoringWeightLabels[key]) or key
            rows[#rows + 1] = { label = label, value = value }
        end
    end
    if (dpsWeight or 0) > 0 then
        rows[#rows + 1] = { label = "Melee weapon DPS", value = dpsWeight }
    end
    if (dpsRanged or 0) > 0 then
        rows[#rows + 1] = { label = "Ranged weapon DPS", value = dpsRanged }
    end
    table.sort(rows, function(a, b)
        if a.value ~= b.value then
            return a.value > b.value
        end
        return a.label < b.label
    end)
    if (speedWeight or 0) ~= 0 then
        local at = #rows + 1
        for i = 1, #rows do
            if rows[i].label == "Melee weapon DPS" then
                at = i + 1
                break
            end
        end
        table.insert(rows, at, { label = "Weapon speed", value = speedWeight })
    end
    return rows
end

function GQ.Compare:GetEffectiveScoringRows(classFile, specId, playerLevel)
    playerLevel = playerLevel or 1
    local custom = GQ.Custom and classFile and specId and GQ.Custom.Get and GQ.Custom:Get(classFile, specId)
    if custom then
        local weights, dpsWeight, dpsRanged, speedWeight =
            GQ.Custom:SheetWeights(classFile, custom, playerLevel)
        local rows = ScoringRowsFromWeights(weights, dpsWeight, dpsRanged, speedWeight)
        return rows, custom.name, false, true
    end

    local classTable = GQ.ScoringClassTable and GQ:ScoringClassTable(classFile, playerLevel)
    local specRow = classTable and specId and classTable[specId]
    if not specRow or not specRow.weights then
        return nil
    end

    local weights = {}
    for key, raw in pairs(specRow.weights) do
        weights[key] = raw
    end

    local healers = HEALER_SPEC[classFile]
    if not (healers and healers[specId]) then
        weights.heal = 0
        weights.sp_from_heal = 0
    end

    local rows = ScoringRowsFromWeights(weights, specRow.dpsWeight, specRow.dpsWeightRanged, specRow.speedWeight)
    return rows, specRow.label, false, false
end

function GQ.Compare:ShowScoringWeightTooltip(owner)
    if not owner or not GameTooltip then
        return
    end

    local classFile = GQ.GetEffectiveClass and GQ:GetEffectiveClass()
    local specId = GQ.GetEffectiveSpec and GQ:GetEffectiveSpec()
    local playerLevel = GQ.GetEffectiveLevel and GQ:GetEffectiveLevel() or 1
    local rows, specLabel = self:GetEffectiveScoringRows(classFile, specId, playerLevel)

    GameTooltip:SetOwner(owner, "ANCHOR_RIGHT")
    local title = specLabel
    if GQ.Spec and GQ.Spec.GetSelectedSpecLabel then
        title = GQ.Spec:GetSelectedSpecLabel() or title
    end
    GameTooltip:SetText(title or L["Specialization"], 1, 0.82, 0)

    if not rows then
        GQ.AddTooltipLine(GameTooltip, L["Click to change specialization."], 1, 1, 1)
        GameTooltip:Show()
        return
    end

    GQ.AddTooltipLine(GameTooltip, L["How GearQuest ranks gear for this spec."], 1, 1, 1)
    GameTooltip:AddLine(" ")

    for i = 1, #rows do
        GameTooltip:AddDoubleLine(L[rows[i].label], FormatScoringWeight(rows[i].value), 1, 1, 1, 1, 0.82, 0)
    end
    GameTooltip:Show()
end
