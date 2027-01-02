local _, GQ = ...
local L = GQ.L

GQ.Custom = GQ.Custom or {}

local NAME_LIMIT = 20
local ARMOR_SLOTS = {
    Head = true, Shoulder = true, Chest = true, Wrist = true,
    Hands = true, Waist = true, Legs = true, Feet = true,
}
local SKIP_STAT = { dps = true, spd = true, kind = true, ilvl = true }
local RELIC_KIND = { Totem = true, Idol = true, Libram = true }
local FOLD_INTO = {
    spellCrit = "crit", critRanged = "crit",
    spellHaste = "haste",
}
local DEAD_STAT = { armorPen = true, resilience = true }

local FIELDS = {
    { key = "dpsWeight", label = "Weapon DPS", weapon = true },
    { key = "dpsWeightRanged", label = "Ranged weapon DPS", weapon = true },
    { key = "speedWeight", label = "Weapon speed", weapon = true },
    { key = "str", label = "Strength" },
    { key = "agi", label = "Agility" },
    { key = "sta", label = "Stamina" },
    { key = "int", label = "Intellect" },
    { key = "spi", label = "Spirit" },
    { key = "ap", label = "Attack power" },
    { key = "rap", label = "Ranged attack power" },
    { key = "feralAp", label = "Feral attack power" },
    { key = "feralCombat", label = "Feral combat" },
    { key = "sp", label = "Spell power" },
    { key = "heal", label = "Healing" },
    { key = "sp_from_heal", label = "Healing as spell power" },
    { key = "spHoly", label = "Holy spell power" },
    { key = "spFire", label = "Fire spell power" },
    { key = "spFrost", label = "Frost spell power" },
    { key = "spNature", label = "Nature spell power" },
    { key = "spArcane", label = "Arcane spell power" },
    { key = "spShadow", label = "Shadow spell power" },
    { key = "hit", label = "Hit" },
    { key = "hitRanged", label = "Ranged hit" },
    { key = "spellHit", label = "Spell hit" },
    { key = "crit", label = "Critical strike" },
    { key = "haste", label = "Haste" },
    { key = "expertise", label = "Expertise" },
    { key = "spellPen", label = "Spell piercing" },
    { key = "armor", label = "Armor" },
    { key = "health", label = "Health" },
    { key = "hp5", label = "Health per 5" },
    { key = "mana", label = "Mana" },
    { key = "mp5", label = "Mana per 5" },
    { key = "defense", label = "Defense" },
    { key = "dodge", label = "Dodge" },
    { key = "parry", label = "Parry" },
    { key = "blockRating", label = "Block" },
    { key = "blockValue", label = "Block value" },
    { key = "resFire", label = "Fire resistance" },
    { key = "resNature", label = "Nature resistance" },
    { key = "resFrost", label = "Frost resistance" },
    { key = "resShadow", label = "Shadow resistance" },
    { key = "resArcane", label = "Arcane resistance" },
}

local EMBRACE = {
    [6473] = "Chest", [10410] = "Legs", [10413] = "Hands",
    [10412] = "Waist", [10411] = "Feet",
}
local EMBRACE_SPEC = {
    HUNTER = { beast_mastery = true, marksmanship = true, survival = true },
    ROGUE = { combat = true, assassination = true, subtlety = true },
    SHAMAN = { enhancement = true },
    DRUID = { feral = true },
}
local ROTMENDER = {
    [286978] = "Chest", [286980] = "Waist", [271207] = "Legs",
    [271214] = "Feet", [286979] = "Hands",
}
local ROTMENDER_SPEC = {
    PRIEST = { holy = true, discipline = true },
    DRUID = { restoration = true },
    PALADIN = { holy = true },
    SHAMAN = { restoration = true },
}
-- Healing Done is a healer stat. Damage specs score Damage Done, folded into
-- spell power, and an empty healing box stays at 0. A typed number still scores.
local HEALER_SPEC = {
    PALADIN = { holy = true },
    DRUID = { restoration = true },
    SHAMAN = { restoration = true },
    PRIEST = { holy = true, discipline = true },
}

local function Trim(text)
    if not text then
        return ""
    end
    if strtrim then
        return strtrim(text)
    end
    return (text:gsub("^%s*(.-)%s*$", "%1"))
end

local function FormatWeight(value)
    if type(value) ~= "number" then
        return "0"
    end
    if value == math.floor(value) then
        return tostring(value)
    end
    local text = string.format("%.4f", value)
    text = text:gsub("0+$", "")
    text = text:gsub("%.$", "")
    return text
end

local function RoundScore(value)
    return math.floor((value * 100) + 0.5) / 100
end

function GQ.Custom:Store()
    if type(GearQuestForeverDB) ~= "table" then
        return nil
    end
    GearQuestForeverDB.customSpecs = GearQuestForeverDB.customSpecs or {}
    return GearQuestForeverDB.customSpecs
end

function GQ.Custom:List(classFile)
    classFile = classFile and string.upper(classFile)
    local store = self:Store()
    if not classFile or not store or type(store[classFile]) ~= "table" then
        return {}
    end
    return store[classFile]
end

function GQ.Custom:Get(classFile, specId)
    if not specId then
        return nil
    end
    local list = self:List(classFile)
    for i = 1, #list do
        if list[i].id == specId then
            return list[i]
        end
    end
end

function GQ.Custom:FindByName(classFile, name)
    name = Trim(name):lower()
    if name == "" then
        return nil
    end
    local list = self:List(classFile)
    for i = 1, #list do
        if Trim(list[i].name):lower() == name then
            return list[i].id
        end
    end
end

function GQ.Custom:BaseOf(specId, classFile)
    local record = self:Get(classFile or (GQ.GetEffectiveClass and GQ:GetEffectiveClass()), specId)
    return record and record.base
end

function GQ.Custom:Option(classFile, specId)
    local record = self:Get(classFile, specId)
    if not record then
        return nil
    end
    local icon = "Interface\\Icons\\INV_Misc_QuestionMark"
    if GQ.Spec and GQ.Spec.GetSpecIcon then
        icon = GQ.Spec:GetSpecIcon(record.base, classFile)
    end
    return {
        id = record.id,
        label = record.name,
        icon = icon,
        custom = true,
        base = record.base,
    }
end

local function NextId(list)
    local highest = 0
    for i = 1, #list do
        local n = tonumber((list[i].id or ""):match("^c:(%d+)$"))
        if n and n > highest then
            highest = n
        end
    end
    return "c:" .. tostring(highest + 1)
end

function GQ.Custom:Shipped(classFile, baseSpec, level)
    local block = GQ.ScoringClassTable and GQ:ScoringClassTable(classFile, level)
    local spec = block and block[baseSpec]
    if not spec then
        return nil
    end
    local weights = {}
    for key, value in pairs(spec.weights or {}) do
        weights[key] = value
    end
    return {
        label = spec.label or baseSpec,
        weights = weights,
        dpsWeight = spec.dpsWeight or 0,
        dpsWeightRanged = spec.dpsWeightRanged or 0,
        speedWeight = spec.speedWeight or 0,
    }
end

-- A spec saved before the five schools typed one Resistance number. It is
-- each school's number until that school is typed.
local RESIST_SCHOOLS = { "resFire", "resNature", "resFrost", "resShadow", "resArcane" }
local function CarryOldResist(weights, overrides, typed)
    local old = overrides.resist
    weights.resist = nil
    if type(old) ~= "number" then
        return
    end
    for i = 1, #RESIST_SCHOOLS do
        local key = RESIST_SCHOOLS[i]
        if overrides[key] == nil then
            weights[key] = old
            typed[key] = true
        end
    end
end

function GQ.Custom:Weights(classFile, record, level)
    local shipped = self:Shipped(classFile, record.base, level)
    if not shipped then
        return {}, 0, 0, 0
    end
    local weights = {}
    for key, value in pairs(shipped.weights) do
        weights[key] = value
    end
    local dps = shipped.dpsWeight
    local dpsRanged = shipped.dpsWeightRanged
    local speed = shipped.speedWeight
    local overrides = record.overrides or {}
    local typed = {}
    for key, value in pairs(overrides) do
        if key == "dpsWeight" then
            dps = value
        elseif key == "dpsWeightRanged" then
            dpsRanged = value
        elseif key == "speedWeight" then
            speed = value
        elseif type(value) == "number" then
            weights[key] = value
            typed[key] = true
        end
    end
    CarryOldResist(weights, overrides, typed)
    -- Enhancement tank: 1 agility is also 2 armor, plus 1% dodge and 1% crit
    -- per 20. A typed agility replaces that whole number. An empty box uses
    -- the armor, dodge, and crit already on the weights. The sheet number
    -- is the score. Do not multiply an empty box by level.
    if record.base == "enhancement_tank" and not typed.agi then
        weights.agi = (weights.agi or 0)
            + 2 * (weights.armor or 0)
            + (weights.dodge or 0) / 20
            + (weights.crit or 0) / 20
    end
    local healers = HEALER_SPEC[classFile]
    if not (healers and healers[record.base]) then
        if not typed.heal then
            weights.heal = 0
        end
        if not typed.sp_from_heal then
            weights.sp_from_heal = 0
        end
    end
    -- Attack power against one creature type is one third of attack power,
    -- the same share the hunt uses.
    if not typed.apVs then
        weights.apVs = (weights.ap or 0) / 3
    end
    return weights, dps, dpsRanged, speed
end

-- Raw grid weights for the spec tooltip (matches pipeline / Google Sheet).
function GQ.Custom:SheetWeights(classFile, record, level)
    local shipped = self:Shipped(classFile, record.base, level)
    if not shipped then
        return {}, 0, 0, 0
    end
    local weights = {}
    for key, value in pairs(shipped.weights) do
        weights[key] = value
    end
    local dps = shipped.dpsWeight
    local dpsRanged = shipped.dpsWeightRanged
    local speed = shipped.speedWeight
    local overrides = record.overrides or {}
    local typed = {}
    for key, value in pairs(overrides) do
        if key == "dpsWeight" then
            dps = value
        elseif key == "dpsWeightRanged" then
            dpsRanged = value
        elseif key == "speedWeight" then
            speed = value
        elseif type(value) == "number" then
            weights[key] = value
            typed[key] = true
        end
    end
    CarryOldResist(weights, overrides, typed)
    local healers = HEALER_SPEC[classFile]
    if not (healers and healers[record.base]) then
        if not typed.heal then
            weights.heal = 0
        end
        if not typed.sp_from_heal then
            weights.sp_from_heal = 0
        end
    end
    return weights, dps, dpsRanged, speed
end

-- "Increases damage and healing by up to N" is stored as heal and damageDone.
-- Damage Done always folds into spell power, including when that weight was
-- typed. Leaving it off made a typed spell power ignore the classic line and
-- score it as healing only. A heal-only line, with no spell power and no
-- Damage Done, is one third spell power.
local function Fold(stats, foldRap)
    local out = {}
    for key, value in pairs(stats) do
        if type(value) == "number" and not SKIP_STAT[key] and not DEAD_STAT[key] then
            out[key] = value
        end
    end
    for src, dst in pairs(FOLD_INTO) do
        if out[src] then
            out[dst] = (out[dst] or 0) + out[src]
            out[src] = nil
        end
    end
    local damage = out.damageDone
    out.damageDone = nil
    if damage and damage ~= 0 then
        out.sp = (out.sp or 0) + damage
    end
    if out.heal and not out.sp and not (damage and damage ~= 0) then
        local fromHeal = out.heal / 3
        if not out.sp_from_heal or out.sp_from_heal < fromHeal then
            out.sp_from_heal = fromHeal
        end
    end
    -- Ranged attack power stays ranged. Hunters price it on its own weight.
    if foldRap and out.rap then
        out.ap = (out.ap or 0) + out.rap
        out.rap = nil
    end
    return out
end

local function StatScore(stats, weights)
    local total = 0
    for key, value in pairs(stats) do
        local weight = weights[key]
        if weight and weight ~= 0 then
            total = total + value * weight
        end
    end
    return total
end

-- Proc text is priced in the same points as stats. The channels match
-- pipeline/scripts/procs.py: damage becomes DPS times the hand's weapon
-- weight, a stat buff is the stat times uptime, and a slow or absorb is
-- effective health times stamina. A stun is worth nothing.
local PPM_DEFAULT = 2
local FIGHT_SECONDS = 45
local SWING_1H = 2.6
local SWING_2H = 3.4
local MELEE_SHARE = 0.70
local AOE_TARGETS = 4
local HP_PER_STA = 10
local FROZEN_MELEE = {
    battlemage_frost = 0.25,
    battlemage_fire = 0.15,
    battlemage_arcane = 0.15,
}
local MIT_RELEVANCE = {
    protection = 1, retribution = 0.35, holy = 0.35, shockadin = 0.35,
}
local THREAT_RELEVANCE = {
    protection = 1, retribution = 0.10, holy = 0.05, shockadin = 0.10,
}
local STAT_WORDS = {
    { "strength", "str" },
    { "agility", "agi" },
    { "stamina", "sta" },
    { "intellect", "int" },
    { "spirit", "spi" },
    { "attack power", "ap" },
    { "haste rating", "haste" },
    { "critical strike rating", "crit" },
    { "spell critical strike rating", "spellCrit" },
    { "spell hit rating", "spellHit" },
    { "ranged hit rating", "hitRanged" },
    { "hit rating", "hit" },
    { "dodge rating", "dodge" },
    { "parry rating", "parry" },
    { "defense rating", "defense" },
    { "block value", "blockValue" },
    { "armor", "armor" },
    { "healing", "heal" },
    { "damage and healing done by magical spells and effects", "sp" },
    { "spell damage", "sp" },
    { "fire resistance", "resFire" },
    { "nature resistance", "resNature" },
    { "frost resistance", "resFrost" },
    { "shadow resistance", "resShadow" },
    { "arcane resistance", "resArcane" },
}
local CREATURE = {
    furbolg = true, furbolgs = true, beast = true, beasts = true,
    demon = true, demons = true, undead = true, dragon = true, dragons = true,
    dragonkin = true, elemental = true, elementals = true, giant = true, giants = true,
    humanoid = true, humanoids = true, mechanical = true, mechanicals = true,
    plant = true, plants = true, aberration = true, aberrations = true,
}

local function ProcNum(text)
    if not text then
        return nil
    end
    return tonumber((tostring(text):gsub(",", "")))
end

local function StatKey(word)
    if not word then
        return nil
    end
    for i = 1, #STAT_WORDS do
        local phrase = STAT_WORDS[i][1]
        if word:find(phrase, 1, true) then
            return STAT_WORDS[i][2]
        end
    end
end

local function CreatureLimited(low)
    local word = low:match("against ([%a]+)")
    return word and CREATURE[word] or false
end

local function CooldownSeconds(low)
    local minutes = low:match("%((%d+)%s*min[^%)]*cooldown%)")
    if minutes then
        return ProcNum(minutes) * 60
    end
    local seconds = low:match("%((%d+)%s*sec[^%)]*cooldown%)")
    if seconds then
        return ProcNum(seconds)
    end
end

local function DamageAmounts(slice)
    if not slice or not slice:find("damage", 1, true) then
        return nil
    end
    local a, b = slice:match("(%d[%d,]*)%s+to%s+(%d[%d,]*)")
    if a then
        return (ProcNum(a) + ProcNum(b)) / 2
    end
    a = slice:match("(%d[%d,]*)")
    if a then
        return ProcNum(a)
    end
end

local function FirstTrigger(low)
    local words = { "causing", "causes", "blasts", "blast", "bolts", "bolt", "dealing", "deals", "deal", "for" }
    local at
    for i = 1, #words do
        local pos = 1
        while true do
            local found = low:find(words[i], pos, true)
            if not found then
                break
            end
            local prev = found > 1 and low:sub(found - 1, found - 1) or ""
            if not prev:match("%a") then
                if not at or found < at then
                    at = found
                end
                break
            end
            pos = found + 1
        end
    end
    return at
end

local function ClassifyProc(text)
    local low = string.lower(" " .. tostring(text or "") .. " ")
    low = low:gsub("%s+", " ")
    local out = {}
    if low:match("^%s*use:%s*use%s") or low:match("^%s*use:%s*use$") then
        return out
    end
    local frozen = low:match("melee attacks deal (%d[%d,]*)%s+%a+%s+additional damage against frozen")
        or low:match("melee attacks deal (%d[%d,]*)%s+additional damage against frozen")
    if frozen then
        out[#out + 1] = { kind = "frozen_melee", amt = ProcNum(frozen) }
        return out
    end
    local onUse = low:match("^%s*use:") ~= nil
    local cd = CooldownSeconds(low)
    local pct = low:match("(%d+)%%%s*chance")
    if pct then
        pct = ProcNum(pct) / 100
    end
    if low:find("attack speed", 1, true) and (low:find("slow", 1, true) or low:find("reduc", 1, true)) then
        local slowPct, slowDur = low:match("attack speed by (%d+)%%%s*for%s*(%d+)%s*sec")
        if not slowPct then
            slowPct = low:match("attack speed by (%d+)%%")
        end
        if slowPct then
            out[#out + 1] = {
                kind = "slow",
                pct = ProcNum(slowPct) / 100,
                dur = ProcNum(slowDur) or 12,
            }
        end
    end
    local stun = low:match("stuns the target for ([%d%.]+) sec")
        or low:match("stun the target for ([%d%.]+) sec")
        or low:match("stuns target for ([%d%.]+) sec")
        or low:match("stun target for ([%d%.]+) sec")
    if stun then
        out[#out + 1] = { kind = "stun", dur = ProcNum(stun) }
    end
    local absorbA, absorbB = low:match("absorb%a*%s+(%d[%d,]*)%s+to%s+(%d[%d,]*)")
    if not absorbA then
        absorbA = low:match("absorb%a*%s+(%d[%d,]*)")
        absorbB = absorbA
    end
    if absorbA and low:find("damage", 1, true) then
        out[#out + 1] = { kind = "absorb", amt = (ProcNum(absorbA) + ProcNum(absorbB)) / 2, cd = cd }
    end
    if low:find("extra attack", 1, true) then
        out[#out + 1] = { kind = "extra_attack", pct = pct }
    end
    local stealA, stealB = low:match("steal%a*%s+(%d[%d,]*)%s+to%s+(%d[%d,]*)")
    if not stealA then
        stealA = low:match("steal%a*%s+(%d[%d,]*)")
        stealB = stealA
    end
    if stealA and (low:find("life", 1, true) or low:find("health", 1, true)) then
        out[#out + 1] = { kind = "lifesteal", amt = (ProcNum(stealA) + ProcNum(stealB)) / 2 }
        return out
    end
    local dotA, dotB, dotDur = low:match("(%d[%d,]*)%s+to%s+(%d[%d,]*)%s+%a*%s*damage over%s+(%d+)%s*sec")
    if not dotA then
        dotA, dotDur = low:match("(%d[%d,]*)%s+damage over%s+(%d+)%s*sec")
        dotB = dotA
    end
    local sawDot = false
    if dotA then
        sawDot = true
        out[#out + 1] = {
            kind = "dot",
            amt = (ProcNum(dotA) + ProcNum(dotB)) / 2,
            dur = ProcNum(dotDur),
            cd = cd,
            onUse = onUse,
            pct = pct,
        }
    end
    if not sawDot then
        local trigger = FirstTrigger(low)
        if trigger then
            local amount = DamageAmounts(low:sub(trigger, trigger + 90))
            if amount then
                out[#out + 1] = { kind = "dmg", amt = amount, cd = cd, onUse = onUse, pct = pct }
            end
        end
    end
    local function AddBuff(amt, word, dur)
        local key = StatKey(word)
        if not key or not amt then
            return
        end
        out[#out + 1] = {
            kind = "stat_buff",
            stat = key,
            amt = ProcNum(amt),
            dur = ProcNum(dur),
            cd = cd,
            onUse = onUse,
        }
    end
    local grantAt = low:find("grant", 1, true)
    if grantAt then
        local slice = low:sub(grantAt, grantAt + 120)
        local amt1, word1, amt2, word2, dur = slice:match("(%d[%d,]*)%s+([%a ]+)%s+and%s+(%d[%d,]*)%s+([%a ]+)%s+for%s+(%d+)%s*sec")
        if amt1 then
            AddBuff(amt1, word1, dur)
            AddBuff(amt2, word2, dur)
        else
            amt1, word1, dur = slice:match("(%d[%d,]*)%s+([%a ]+)%s+for%s+(%d+)%s*sec")
            AddBuff(amt1, word1, dur)
        end
    end
    local critDur = low:match("guaranteed to land and will be critical strikes for the next (%d+) sec")
    if critDur then
        out[#out + 1] = { kind = "guaranteed_crit", dur = ProcNum(critDur) }
    end
    local buffWord, buffAmt, buffDur = low:match("increas%a+%s+your%s+maximum%s+(.-)%s+by%s+(%d[%d,]*)%s+for%s+(%d+)%s*sec")
    if not buffWord then
        buffWord, buffAmt, buffDur = low:match("increas%a+%s+your%s+(.-)%s+by%s+(%d[%d,]*)%s+for%s+(%d+)%s*sec")
    end
    if not buffWord then
        buffWord, buffAmt, buffDur = low:match("increas%a+%s+maximum%s+(.-)%s+by%s+(%d[%d,]*)%s+for%s+(%d+)%s*sec")
    end
    if not buffWord then
        buffWord, buffAmt, buffDur = low:match("increas%a+%s+(.-)%s+by%s+(%d[%d,]*)%s+for%s+(%d+)%s*sec")
    end
    if not buffWord then
        buffWord, buffAmt = low:match("increas%a+%s+your%s+maximum%s+(.-)%s+by%s+(%d[%d,]*)")
    end
    if not buffWord then
        buffWord, buffAmt = low:match("increas%a+%s+(.-)%s+by%s+(%d[%d,]*)")
    end
    if buffWord then
        if not buffDur then
            buffDur = onUse and 20 or 10
        end
        AddBuff(buffAmt, buffWord, buffDur)
    end
    if low:find("nearby enemies", 1, true) or low:find("all enemies", 1, true)
        or (low:find("jump", 1, true) and low:find("to additional", 1, true)) then
        out[#out + 1] = { kind = "aoe_threat" }
    end
    return out
end

local function ProcPoints(entry, row, weights, dpsWeight, specId, level, onUseOnly, classFile)
    -- An accepted effect keeps the base spec's number. The proc text is not
    -- priced again on top of it.
    local listed = entry and entry.itemId and GQ.EffectScores and GQ.EffectScores[entry.itemId]
    if listed then
        local pair = classFile and listed[classFile] and listed[classFile][specId]
        return pair and pair[(level or 1) >= 60 and 2 or 1] or 0
    end
    local text = entry and entry.proc
    if not text or text == "" then
        return 0
    end
    local effects = ClassifyProc(text)
    if #effects == 0 then
        return 0
    end
    local speed = (row and row.spd) or 0
    if speed <= 0 then
        speed = entry.hand == "two" and SWING_2H or SWING_1H
    end
    local swings = 60 / speed
    local hp = 60 + (level or 1) * 55
    local mit = MIT_RELEVANCE[specId] or 0.35
    local threat = THREAT_RELEVANCE[specId] or 0.1
    local stamina = weights.sta or 0.25
    local weapon = dpsWeight or 0
    local total = 0
    local lineDamage = 0
    local function DamagePoints(amount, perMin)
        return (amount * perMin / 60) * weapon
    end
    for i = 1, #effects do
        local effect = effects[i]
        if not (onUseOnly and not effect.onUse) then
            if effect.kind == "frozen_melee" then
                local up = FROZEN_MELEE[specId] or 0
                if up > 0 and weapon ~= 0 then
                    total = total + DamagePoints(effect.amt, swings * up)
                end
            elseif effect.kind == "dmg" or effect.kind == "dot" then
                if not CreatureLimited(string.lower(text)) then
                    local rate
                    if effect.onUse then
                        rate = 60 / math.max(effect.cd or FIGHT_SECONDS, 1)
                    elseif effect.pct then
                        rate = effect.pct * swings
                    else
                        rate = PPM_DEFAULT
                    end
                    local points = DamagePoints(effect.amt, rate)
                    lineDamage = lineDamage + points
                    total = total + points
                end
            elseif effect.kind == "lifesteal" then
                local points = DamagePoints(effect.amt, PPM_DEFAULT)
                local heal = effect.amt * PPM_DEFAULT / 60
                total = total + points + (heal * FIGHT_SECONDS / HP_PER_STA * stamina * mit)
            elseif effect.kind == "extra_attack" then
                local rate = effect.pct and (effect.pct * swings) or PPM_DEFAULT
                local swing = ((row and row.dps) or 0) * speed
                if swing <= 0 then
                    local base = entry.hand == "two" and SWING_2H or SWING_1H
                    swing = (level or 1) * 1.05 * base
                end
                total = total + DamagePoints(swing, rate)
            elseif effect.kind == "stat_buff" then
                local up
                if effect.onUse then
                    local wait = math.max(effect.cd or FIGHT_SECONDS, effect.dur or 0)
                    if wait <= FIGHT_SECONDS then
                        up = math.min(1, (effect.dur or 0) / wait)
                    else
                        up = math.min(1, (effect.dur or 0) / FIGHT_SECONDS) * math.min(1, FIGHT_SECONDS / wait)
                    end
                else
                    up = math.min(1, PPM_DEFAULT * (effect.dur or 0) / 60)
                end
                total = total + (effect.amt or 0) * up * (weights[effect.stat] or 0)
            elseif effect.kind == "slow" then
                local up = math.min(0.85, PPM_DEFAULT * (effect.dur or 12) / 60 + 0.15)
                local red = (effect.pct or 0) * MELEE_SHARE * up
                local ehp = hp * red / math.max(1e-6, 1 - red)
                total = total + ehp / HP_PER_STA * stamina * mit
            elseif effect.kind == "absorb" then
                local wait = effect.cd or FIGHT_SECONDS
                local share = math.min(1, FIGHT_SECONDS / math.max(wait, 1))
                total = total + (effect.amt or 0) * share / HP_PER_STA * stamina * mit
            elseif effect.kind == "guaranteed_crit" then
                local up = math.min(1, PPM_DEFAULT * (effect.dur or 0) / 60)
                total = total + ((row and row.dps) or 0) * up * weapon
            elseif effect.kind == "aoe_threat" then
                total = total + lineDamage * (AOE_TARGETS - 1) * threat
            end
        end
    end
    return total
end

local function ScorePiece(entry, row, weights, dpsWeight, dpsRanged, speedWeight, armorClass, specId, level, classFile)
    local base = {}
    if row then
        for key, value in pairs(row) do
            if type(value) == "number" and not SKIP_STAT[key] then
                base[key] = value
            end
        end
    end
    local folded = Fold(base, false)
    local best = StatScore(folded, weights)
    local suffix, suffixChance, suffixRange, suffixId
    local rolls = GQ.Data.itemRolls and entry.itemId and GQ.Data.itemRolls[entry.itemId]
    if rolls then
        for i = 1, #rolls do
            local roll = rolls[i]
            local merged = {}
            for key, value in pairs(base) do
                merged[key] = value
            end
            for key, value in pairs(roll) do
                if type(value) == "number" and key ~= "c" and key ~= "id" then
                    merged[key] = (merged[key] or 0) + value
                end
            end
            local score = StatScore(Fold(merged, false), weights)
            if score > best then
                best = score
                suffix = roll.n
                suffixChance = roll.c
                suffixRange = roll.r
                suffixId = roll.id
            end
        end
    end
    local slot = entry.slot
    if ARMOR_SLOTS[slot] and armorClass and row and row.kind then
        best = best * (armorClass[row.kind] or 1)
    end
    local weaponWeight = dpsWeight or 0
    if slot == "Ranged" then
        weaponWeight = dpsRanged or weaponWeight
    end
    local dps = row and row.dps or 0
    if dps > 0 then
        -- Printed damage is the damage in either hand. An off-hand weapon
        -- keeps the full weapon-damage weight.
        best = best + dps * weaponWeight
        if speedWeight and speedWeight ~= 0 and slot ~= "Ranged" and slot ~= "SecondaryHand" then
            best = best + speedWeight * (row.spd or 0)
        end
    end
    local attacksWithItem = slot == "Ranged" or slot == "MainHand" or slot == "SecondaryHand"
    best = best + ProcPoints(entry, row, weights, weaponWeight, specId, level or 1, attacksWithItem and weaponWeight == 0, classFile)
    if row and RELIC_KIND[row.kind] and best <= 0 then
        best = (row.ilvl or 0) * 0.01
    end
    return best, suffix, suffixChance, suffixRange, suffixId
end

local function AssignRanks(list)
    local names = {}
    local unique = 0
    for i = 1, #list do
        local entry = list[i]
        entry.curatedRank = i
        local name = tostring(entry.itemId)
        if GQ.Data.GetEntryDisplayName then
            name = GQ.Data:GetEntryDisplayName(entry) or name
        end
        if not names[name] then
            names[name] = true
            unique = unique + 1
        end
        if unique <= 3 then
            entry.reserve = nil
        else
            entry.reserve = true
        end
    end
end

local function BestOther(list, itemId)
    local best = 0
    for i = 1, #list do
        local entry = list[i]
        if entry.itemId ~= itemId and (entry.pipelineScore or 0) > best then
            best = entry.pipelineScore
        end
    end
    return best
end

local function PairsOffHand(classFile, base)
    if classFile == "PRIEST" or classFile == "MAGE" or classFile == "WARLOCK" then
        return true
    end
    if classFile == "DRUID" and base ~= "feral" then
        return true
    end
    if classFile == "SHAMAN" and (base == "elemental" or base == "restoration") then
        return true
    end
    return false
end

local function PromotesWeaponStyle(classFile, base)
    if PairsOffHand(classFile, base) then
        return true
    end
    return classFile == "DRUID" and (base == "feral" or base == "bear")
end

local function BestHeldScore(list)
    local best = 0
    if not list then
        return 0
    end
    for i = 1, #list do
        local entry = list[i]
        local damaging = GQ.Data and GQ.Data.EntryIsDamagingWeapon and GQ.Data:EntryIsDamagingWeapon(entry)
        if not entry.healOnly and not damaging and (entry.pipelineScore or 0) > best then
            best = entry.pipelineScore
        end
    end
    return best
end

local function CompareMain(entry, offScore)
    local score = entry.pipelineScore or 0
    if offScore > 0 and (entry.hand == "one" or entry.hand == "main") then
        return score + offScore
    end
    return score
end

-- Rank 1 stays the best weapon. Rank 2 is the best of the other hand style,
-- so a second staff does not hide the one-hander that pairs with the off hand.
local function PromoteOtherStyle(list)
    if #list < 2 then
        return
    end
    local two, one
    for i = 1, #list do
        if list[i].hand == "two" then
            if not two then
                two = list[i]
            end
        elseif not one then
            one = list[i]
        end
    end
    if not two or not one then
        return
    end
    local best = list[1]
    local other = best.hand == "two" and one or two
    if other == best then
        return
    end
    local rest = {}
    for i = 1, #list do
        if list[i] ~= best and list[i] ~= other then
            rest[#rest + 1] = list[i]
        end
    end
    for i = #list, 3, -1 do
        list[i] = nil
    end
    list[1] = best
    list[2] = other
    for i = 1, #rest do
        list[i + 2] = rest[i]
    end
end

local function Promote(list, entry)
    for i = 1, #list do
        if list[i] == entry then
            table.remove(list, i)
            break
        end
    end
    table.insert(list, 1, entry)
end

local function SetChoices(found)
    local slots = {}
    for slot in pairs(found) do
        slots[#slots + 1] = slot
    end
    local count = #slots
    local options = {}
    if count == 5 then
        options[#options + 1] = found
    end
    if count == 4 then
        options[#options + 1] = found
    elseif count > 4 then
        for drop = 1, count do
            local sub = {}
            for i = 1, count do
                if i ~= drop then
                    sub[slots[i]] = found[slots[i]]
                end
            end
            options[#options + 1] = sub
        end
    end
    return options
end

local function EmbracePoints(weights, dpsWeight, specId, pieces)
    local points = 0
    if pieces >= 2 then
        points = points + 10 * (weights.int or 0)
    end
    if pieces >= 3 then
        points = points + 10 * (weights.ap or 0)
    end
    if pieces >= 4 then
        points = points + (100 / 10) * (weights.sta or 0)
        if weights.mana and weights.mana ~= 0 then
            points = points + 100 * weights.mana
        elseif weights.int then
            points = points + (100 / 15) * weights.int
        end
    end
    if pieces >= 5 then
        local weapon = dpsWeight or 0
        if weapon <= 0 and specId == "feral" then
            weapon = 14
        elseif weapon <= 0 and (specId == "beast_mastery" or specId == "marksmanship") then
            weapon = 4.31 * (weights.agi or 0)
        end
        if weapon > 0 then
            points = points + (22 * 1.05) * (2 * 1 / 60) * weapon
        end
        if specId == "feral" then
            points = points + 1
        end
    end
    return points
end

local function RotmenderPoints(weights, pieces)
    local points = 0
    if pieces >= 2 then
        points = points + 5 * (weights.resShadow or 0)
    end
    if pieces >= 3 then
        points = points + 10 * (weights.int or 0)
    end
    if pieces >= 4 then
        if weights.mana and weights.mana ~= 0 then
            points = points + 200 * weights.mana
        elseif weights.int then
            points = points + (200 / 15) * weights.int
        end
    end
    if pieces >= 5 and (weights.heal or 0) > 0 then
        points = points + (200 / 10) * (weights.sta or 0)
    end
    return points
end

local function ApplyPackage(slots, found, bonusFor)
    local best, bestCount, bestMargin
    for _, chosen in ipairs(SetChoices(found)) do
        local count = 0
        for _ in pairs(chosen) do
            count = count + 1
        end
        local bonus = bonusFor(count)
        local cost = 0
        for slot, entry in pairs(chosen) do
            cost = cost + math.max(0, BestOther(slots[slot], entry.itemId) - (entry.pipelineScore or 0))
        end
        local margin = bonus - cost
        if margin >= 0 and (not best or count > bestCount or (count == bestCount and margin > bestMargin)) then
            best = chosen
            bestCount = count
            bestMargin = margin
        end
    end
    if not best then
        return
    end
    local share = bonusFor(bestCount) / bestCount
    for slot, entry in pairs(best) do
        entry.pipelineScore = RoundScore((entry.pipelineScore or 0) + share)
        Promote(slots[slot], entry)
    end
end

function GQ.Custom:Strip(specId)
    local entries = GQ.Data and GQ.Data.entries
    if not entries or not specId then
        return
    end
    local kept = {}
    for i = 1, #entries do
        local entry = entries[i]
        if not (entry and entry.customSpec == specId) then
            kept[#kept + 1] = entry
        end
    end
    GQ.Data.entries = kept
end

function GQ.Custom:ScoreFailText(classFile)
    classFile = classFile and string.upper(classFile)
    if classFile and GQ.Data and GQ.Data.IsClassExpanded and not GQ.Data:IsClassExpanded(classFile) then
        local label = classFile:sub(1, 1) .. classFile:sub(2):lower()
        return string.format(L["Scoring failed. Enable GearQuest Forever: %s in the addon list, then /reload. You need that addon before you can create a custom spec and score it."], label)
    end
    return L["Scoring failed. Enable GearQuest Forever: Item Stats in the addon list, then /reload. You need that addon before you can create a custom spec and score it."]
end

function GQ.Custom:Prepare(classFile, specId)
    classFile = classFile and string.upper(classFile)
    local record = self:Get(classFile, specId)
    if not record or not GQ.Data or not GQ.Data.entries then
        return nil
    end
    if GQ.Data.EnsureItemStats and not GQ.Data:EnsureItemStats() then
        return nil
    end
    self:Strip(specId)
    local armorTables = GQ.StatWeightsArmorClass and GQ.StatWeightsArmorClass[classFile]
    local armorClass = armorTables and (armorTables[record.base] or armorTables.default)
    local weightCache = {}
    local function weightsAt(level)
        local cached = weightCache[level]
        if not cached then
            local weights, dpsWeight, dpsRanged, speedWeight = self:Weights(classFile, record, level)
            cached = { weights, dpsWeight, dpsRanged, speedWeight }
            weightCache[level] = cached
        end
        return cached[1], cached[2], cached[3], cached[4]
    end

    local entries = GQ.Data.entries
    local cursor = GQ.Data.NewCatalogCursor and GQ.Data:NewCatalogCursor(classFile, record.base)
    return {
        classFile = classFile,
        specId = specId,
        record = record,
        armorClass = armorClass,
        weightsAt = weightsAt,
        bands = {},
        stats = GQ.Data.itemStats,
        entries = entries,
        count = cursor and cursor.count or #entries,
        catalogCursor = cursor,
        catalogGeneration = GQ.Data._entryGeneration,
    }
end

function GQ.Custom:Consume(job, entry)
    local record = job.record
    local classFile = job.classFile
    local specId = job.specId
    if entry and not entry.customSpec and entry.classes and entry.classes[classFile] then
        job.classRows = (job.classRows or 0) + 1
        if entry.generated then
            job.generatedSeen = (job.generatedSeen or 0) + 1
        end
    end
    local base = record.base
    local specHit = entry and entry.specs and base and (entry.specs[base] or entry.specs[string.lower(base)])
    local specMatch = entry and not entry.customSpec and entry.classes and entry.classes[classFile]
        and (specHit or (not entry.specs and not entry.generated))
    if specMatch then
        job.matched = (job.matched or 0) + 1
            local copy = GQ.Data:CopyEntry(entry)
            copy.specs = { [specId] = true }
            copy.customSpec = specId
            copy.id = tostring(entry.id) .. ":" .. specId
            local level = entry.minLevel or 1
            local weights, dpsWeight, dpsRanged, speedWeight = job.weightsAt(level)
            local stats = job.stats
            local row = stats and stats[entry.itemId]
            if row then
                local score, suffix, chance, range, suffixId = ScorePiece(
                    entry, row, weights, dpsWeight, dpsRanged, speedWeight, job.armorClass, base, level, classFile
                )
                copy.pipelineScore = RoundScore(score)
                if GQ.Data.itemRolls and GQ.Data.itemRolls[entry.itemId] then
                    copy.suffix = suffix
                    copy.suffixChance = chance
                    copy.suffixRange = range
                    copy.suffixId = suffixId
                end
            end
            local faction = "Both"
            if entry.factions then
                local names = {}
                for name, on in pairs(entry.factions) do
                    if on then
                        names[#names + 1] = name
                    end
                end
                table.sort(names)
                if names[1] then
                    faction = table.concat(names, "/")
                end
            end
            local bandKey = faction .. "|" .. tostring(level)
            local bands = job.bands
            local band = bands[bandKey]
            if not band then
                band = { level = level, slots = {} }
                bands[bandKey] = band
            end
            local slot = entry.slot or ""
            local list = band.slots[slot]
            if not list then
                list = {}
                band.slots[slot] = list
            end
            list[#list + 1] = copy
    end
end

function GQ.Custom:Finish(job)
    local classFile = job.classFile
    local record = job.record
    local bands = job.bands
    local entries = GQ.Data and GQ.Data.entries
    if not entries then
        return false
    end
    local added = 0
    local weightsAt = job.weightsAt
    local embraceSpecs = EMBRACE_SPEC[classFile]
    local rotmenderSpecs = ROTMENDER_SPEC[classFile]
    local useEmbrace = embraceSpecs and embraceSpecs[record.base]
    local useRotmender = rotmenderSpecs and rotmenderSpecs[record.base]
    for _, band in pairs(bands) do
        for slot, list in pairs(band.slots) do
            table.sort(list, function(a, b)
                local as, bs = a.pipelineScore or 0, b.pipelineScore or 0
                if as ~= bs then
                    return as > bs
                end
                return (a.itemId or 0) < (b.itemId or 0)
            end)
            local seenItem = {}
            local unique = {}
            for i = 1, #list do
                local itemId = list[i].itemId
                if not seenItem[itemId] then
                    seenItem[itemId] = true
                    unique[#unique + 1] = list[i]
                end
            end
            band.slots[slot] = unique
        end
        if PromotesWeaponStyle(classFile, record.base) and band.slots.MainHand then
            local hands = band.slots.MainHand
            if PairsOffHand(classFile, record.base) then
                local offScore = BestHeldScore(band.slots.SecondaryHand)
                table.sort(hands, function(a, b)
                    local as, bs = CompareMain(a, offScore), CompareMain(b, offScore)
                    if as ~= bs then
                        return as > bs
                    end
                    return (a.itemId or 0) < (b.itemId or 0)
                end)
            end
            PromoteOtherStyle(hands)
        end
        if useEmbrace or useRotmender then
            local weights, dpsWeight = weightsAt(band.level)
            if useEmbrace then
                local found = {}
                for slot, list in pairs(band.slots) do
                    for i = 1, #list do
                        if EMBRACE[list[i].itemId] == slot then
                            found[slot] = list[i]
                            break
                        end
                    end
                end
                ApplyPackage(band.slots, found, function(pieces)
                    return EmbracePoints(weights, dpsWeight, record.base, pieces)
                end)
            end
            if useRotmender then
                local found = {}
                for slot, list in pairs(band.slots) do
                    for i = 1, #list do
                        if ROTMENDER[list[i].itemId] == slot then
                            found[slot] = list[i]
                            break
                        end
                    end
                end
                ApplyPackage(band.slots, found, function(pieces)
                    return RotmenderPoints(weights, pieces)
                end)
            end
        end
        for _, list in pairs(band.slots) do
            AssignRanks(list)
            for i = 1, #list do
                entries[#entries + 1] = list[i]
                added = added + 1
            end
        end
    end

    self._built = self._built or {}
    -- Curated rows live in the core file for every class. A walk that only
    -- saw those, before the simulated class's generated hunts were in the
    -- table, must not count as scored. Level 27 would stay empty.
    local generatedSeen = job.generatedSeen or 0
    if added > 0 and generatedSeen > 0 then
        self._built[job.specId] = true
    elseif generatedSeen > 0 and added == 0 and (job.classRows or 0) > 0 then
        self._failed = self._failed or {}
        self._failed[job.specId] = true
        if GQ.Chat then
            local name = record.name or record.base or job.specId
            GQ:Chat("|cffff0000GearQuest|r: " .. string.format(L["custom spec %s found no %s hunts to rescore."], name, tostring(record.base)))
        end
    elseif generatedSeen == 0 and job.retried and GQ.Data and GQ.Data.IsClassExpanded and GQ.Data:IsClassExpanded(job.classFile) then
        self._failed = self._failed or {}
        self._failed[job.specId] = true
    end
    if GQ.Data.BuildIndex then
        GQ.Data:BuildIndex()
    end
    if GQ.Data.InvalidateQueryCache then
        GQ.Data:InvalidateQueryCache()
    end
    return true
end

function GQ.Custom:EnsureWorking()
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
    local cover = CreateFrame("Frame", "GearQuestCustomWorking", host)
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
    local addon = (GQ and GQ.ADDON_NAME) or "GearQuestForever"
    face:SetTexture("Interface\\AddOns\\" .. addon .. "\\Art\\GearQuest-Portrait")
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
    text:SetText(L["Working on your BiS hunt lists..."])
    text:SetTextColor(1, 0.82, 0)
    cover.text = text
    cover:SetScript("OnHide", function(self)
        if self.spin then
            self.spin:Stop()
        end
    end)
    self._working = cover
    return cover
end

function GQ.Custom:ShowWorking()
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

function GQ.Custom:NoteListPainted()
    if self._job or not self._awaitList then
        return
    end
    -- The class import for Simulate is still on this click. The list that
    -- just painted is the previous one.
    if GQ.Log and GQ.Log._simApplyPending then
        return
    end
    self._awaitList = nil
    self:HideWorking()
end

function GQ.Custom:HideWorking()
    if self._working then
        self._working:Hide()
    end
end

function GQ.Custom:EnsureWorker()
    if self._worker then
        return self._worker
    end
    local worker = CreateFrame("Frame")
    worker:Hide()
    worker:SetScript("OnUpdate", function()
        GQ.Custom:Pump()
    end)
    self._worker = worker
    return worker
end

function GQ.Custom:StartBuild(classFile, specId, onDone, modal)
    classFile = classFile and string.upper(classFile)
    local job = self:Prepare(classFile, specId)
    if not job then
        if onDone then
            onDone(false, self:ScoreFailText(classFile))
        end
        return false
    end
    job.onDone = onDone
    job.modal = modal and true or false
    job.i = 1
    self._job = job
    local logShown = GQ.Log and GQ.Log.frame and GQ.Log.frame.IsShown and GQ.Log.frame:IsShown()
    if job.modal or logShown then
        self:ShowWorking()
    end
    local worker = self:EnsureWorker()
    worker:Show()
    return true
end

function GQ.Custom:Pump()
    local job = self._job
    if not job then
        if self._worker then
            self._worker:Hide()
        end
        return
    end
    local live = GQ.Data and GQ.Data.entries
    if job.catalogCursor then
        if job.catalogGeneration ~= GQ.Data._entryGeneration then
            local replacement = self:Prepare(job.classFile, job.specId)
            if not replacement then self:CancelJob(job.classFile) return end
            replacement.onDone, replacement.modal, replacement.retried = job.onDone, job.modal, job.retried
            replacement.i = 1
            job, self._job = replacement, replacement
        end
    elseif live and live ~= job.entries then
        -- Class load replaced the table. Score the new one from the start.
        job.entries = live
        job.count = #live
        job.i = 1
        job.bands = {}
        job.classRows = 0
        job.matched = 0
        job.generatedSeen = 0
    elseif live and #live > job.count then
        -- Rows were appended after this job started. Keep what is already scored.
        job.count = #live
    end
    local limit = debugprofilestop and (debugprofilestop() + 12) or nil
    local entries = job.entries
    while job.i <= job.count do
        local entry = job.catalogCursor and GQ.Data:GetCursorEntry(job.catalogCursor, job.i) or entries[job.i]
        local ok, err = pcall(self.Consume, self, job, entry)
        if not ok and not job.consumeError then
            job.consumeError = err
            if GQ.Chat then
                GQ:Chat("|cffff0000GearQuest|r: " .. L["custom spec scoring failed: "] .. tostring(err))
            end
        end
        job.i = job.i + 1
        if limit and debugprofilestop() >= limit then
            return
        end
        if not limit and (job.i % 250) == 0 then
            return
        end
    end
    local ok, err = pcall(self.Finish, self, job)
    local built = self._built and self._built[job.specId]
    local failed = self._failed and self._failed[job.specId]
    if ok and not built and not failed and not job.retried
        and GQ.Data and GQ.Data.IsClassExpanded and GQ.Data:IsClassExpanded(job.classFile) then
        local again = self:Prepare(job.classFile, job.specId)
        if again then
            again.onDone = job.onDone
            again.modal = job.modal
            again.i = 1
            again.retried = true
            self._job = again
            return
        end
    end
    self._job = nil
    if self._worker then
        self._worker:Hide()
    end
    local logShown = GQ.Log and GQ.Log.frame and GQ.Log.frame:IsShown()
    if ok and logShown and self._working and self._working:IsShown() then
        -- The hunt rows are built one slot per frame after this. Leave the
        -- spinner on the log until that list is painted and can scroll.
        self._awaitList = true
    else
        self._awaitList = nil
        self:HideWorking()
    end
    if job.onDone then
        job.onDone(ok, err)
    end
    if not ok then
        self._awaitList = nil
        self:HideWorking()
    end
end

function GQ.Custom:SpecIsIndexed(classFile, specId)
    local by = GQ.Data and GQ.Data.byClassSlotSpec
    local slots = by and classFile and by[classFile]
    if not slots or not specId then
        return false
    end
    for _, specMap in pairs(slots) do
        local list = specMap[specId]
        if type(list) == "table" and list[1] then
            return true
        end
    end
    return false
end

function GQ.Custom:ClearFlags(classFile)
    local list = self:List(classFile)
    self._built = self._built or {}
    self._failed = self._failed or {}
    self._rebuilt = self._rebuilt or {}
    for i = 1, #list do
        local id = list[i].id
        self._built[id] = nil
        self._failed[id] = nil
        self._rebuilt[id] = nil
    end
end

function GQ.Custom:CancelJob(classFile)
    local job = self._job
    if not job or (classFile and job.classFile ~= classFile) then
        return
    end
    self._job = nil
    self._awaitList = nil
    if self._worker then
        self._worker:Hide()
    end
    self:HideWorking()
    local panel = self._editor
    if job.modal and panel and panel.saveButton then
        panel.saveButton:Enable()
        panel.saveButton:SetText(L["Save and score items!"])
        GQ:FitButton(panel.saveButton, 180, 460)
    end
end

function GQ.Custom:EnsureBuilt(classFile, specId)
    classFile = classFile and string.upper(classFile)
    if not self:Get(classFile, specId) then
        return false
    end
    if self._built and self._built[specId] then
        if self:SpecIsIndexed(classFile, specId) then
            return true
        end
        self._built[specId] = nil
        if self._rebuilt and self._rebuilt[specId] then
            return false
        end
        self._rebuilt = self._rebuilt or {}
        self._rebuilt[specId] = true
    end
    if self._failed and self._failed[specId] then
        return false
    end
    if self._job and self._job.specId == specId then
        return false
    end
    if not (GQ.Data and GQ.Data.IsClassExpanded and GQ.Data:IsClassExpanded(classFile)) then
        if GQ.Data and GQ.Data.EnsureClassLoaded then
            GQ.Data:EnsureClassLoaded(classFile)
        end
        if not (GQ.Data and GQ.Data.IsClassExpanded and GQ.Data:IsClassExpanded(classFile)) then
            return false
        end
    end
    self:StartBuild(classFile, specId, function()
        if GQ.RefreshUI then
            GQ:RefreshUI({ reason = "spec" })
        end
        if GQ.Log and GQ.Log.UpdateSpecButton then
            GQ.Log:UpdateSpecButton()
        end
    end)
    return false
end

function GQ.Custom:OnClassExpanded(classFile)
    -- Scoring starts after the caller indexes the new rows. A score that
    -- starts in here walks the table the class load is about to replace,
    -- and that walk was latching the spec before the simulated class's
    -- hunts were in it.
    self:ClearFlags(classFile)
end

function GQ.Custom:OnClassReleased(classFile)
    self:CancelJob(classFile)
    self:ClearFlags(classFile)
end

function GQ.Custom:Forget(classFile, specId)
    local store = self:Store()
    local list = store and store[classFile]
    if not list then
        return
    end
    local kept = {}
    for i = 1, #list do
        if list[i].id ~= specId then
            kept[#kept + 1] = list[i]
        end
    end
    store[classFile] = kept
    self:Strip(specId)
    if self._built then
        self._built[specId] = nil
    end
    if GQ.Data and GQ.Data.BuildIndex then
        GQ.Data:BuildIndex()
    end
    if GQ.Data and GQ.Data.InvalidateQueryCache then
        GQ.Data:InvalidateQueryCache()
    end
end

-- Editor -----------------------------------------------------------------

local function FieldLabel(field)
    local labels = GQ.ScoringWeightLabels
    if labels and labels[field.key] then
        return L[labels[field.key]]
    end
    return L[field.label]
end

function GQ.Custom:EnsureEditor()
    if self._editor then
        return self._editor
    end
    local parent = (GQ.Log and GQ.Log.frame) or UIParent
    local panel = CreateFrame("Frame", "GearQuestCustomSpecPanel", parent, "BackdropTemplate")
    -- Above the log title. PortraitFrame keeps that title at a high level on the same strata.
    panel:SetFrameStrata("FULLSCREEN_DIALOG")
    panel:SetFrameLevel(300)
    panel:EnableMouse(true)
    panel:SetClampedToScreen(true)
    panel:SetSize(700, 520)
    panel:SetPoint("CENTER", parent, "CENTER", 0, 16)
    panel:SetBackdrop({
        bgFile = "Interface\\Buttons\\WHITE8X8",
        edgeFile = "Interface\\DialogFrame\\UI-DialogBox-Border",
        tile = true, tileSize = 16, edgeSize = 16,
        insets = { left = 4, right = 4, top = 4, bottom = 4 },
    })
    panel:SetBackdropColor(0.07, 0.06, 0.05, 1)
    panel:SetBackdropBorderColor(0.78, 0.72, 0.58, 1)
    panel:Hide()
    panel:SetScript("OnHide", function()
        GQ.Custom:HideEditorPopups()
    end)

    local title = panel:CreateFontString(nil, "OVERLAY", "GameFontNormalLarge")
    title:SetPoint("TOP", panel, "TOP", 0, -16)
    title:SetText(L["Custom stat weights"])
    title:SetTextColor(1, 0.82, 0)
    panel.title = title

    local nameLabel = panel:CreateFontString(nil, "OVERLAY", "GameFontHighlight")
    nameLabel:SetPoint("TOPLEFT", panel, "TOPLEFT", 22, -52)
    nameLabel:SetText(L["Name"])
    local nameBox = CreateFrame("EditBox", "GearQuestCustomSpecName", panel, "InputBoxTemplate")
    nameBox:SetSize(180, 22)
    nameBox:SetPoint("TOPLEFT", nameLabel, "BOTTOMLEFT", 6, -6)
    nameBox:SetAutoFocus(false)
    nameBox:SetMaxLetters(NAME_LIMIT)
    nameBox:SetScript("OnEscapePressed", function(box) box:ClearFocus() end)
    nameBox:SetScript("OnTabPressed", function(box)
        GQ.Custom:FocusNextBox(box, IsShiftKeyDown())
    end)
    panel.nameBox = nameBox

    local specLabel = panel:CreateFontString(nil, "OVERLAY", "GameFontHighlight")
    specLabel:SetPoint("TOPLEFT", nameBox, "BOTTOMLEFT", -6, -16)
    specLabel:SetText(L["Based on"])
    local specButton = CreateFrame("Button", "GearQuestCustomSpecBase", panel, "UIPanelButtonTemplate")
    specButton:SetSize(180, 22)
    specButton:SetPoint("TOPLEFT", specLabel, "BOTTOMLEFT", 0, -6)
    specButton:SetText(L["Select a spec"])
    specButton:SetScript("OnClick", function()
        GQ.Custom:ToggleBaseMenu()
    end)
    panel.specButton = specButton

    local pawnButton = CreateFrame("Button", "GearQuestCustomPawnImport", panel, "UIPanelButtonTemplate")
    pawnButton:SetSize(190, 22)
    pawnButton:SetPoint("TOPLEFT", specButton, "BOTTOMLEFT", 0, -8)
    pawnButton:SetText(L["Import stat weights from Pawn"])
    if GQ.FitButton then
        GQ:FitButton(pawnButton, 190)
    end
    pawnButton:Hide()
    pawnButton:SetScript("OnClick", function()
        GQ.Custom:TogglePawnMenu()
    end)
    panel.pawnButton = pawnButton

    local pasteButton = CreateFrame("Button", "GearQuestCustomPawnPasteButton", panel, "UIPanelButtonTemplate")
    pasteButton:SetSize(190, 22)
    pasteButton:SetPoint("TOPLEFT", pawnButton, "BOTTOMLEFT", 0, -6)
    pasteButton:SetText(L["Paste a Pawn string"])
    if GQ.FitButton then
        GQ:FitButton(pasteButton, 190)
    end
    pasteButton:Hide()
    pasteButton:SetScript("OnClick", function()
        GQ.Custom:ShowPawnPaste()
    end)
    panel.pasteButton = pasteButton

    local hint = panel:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
    hint:SetPoint("TOPLEFT", pasteButton, "BOTTOMLEFT", 0, -12)
    hint:SetPoint("RIGHT", panel, "LEFT", 230, 0)
    hint:SetJustifyH("LEFT")
    hint:SetJustifyV("TOP")
    hint:SetWordWrap(true)
    hint:SetText(L["The grey number is the weight an empty box uses. Type a number to replace it, including 0. Right-click a custom spec in the list to edit it."])
    panel.hint = hint

    local errorText = panel:CreateFontString(nil, "OVERLAY", "GameFontHighlight")
    errorText:SetPoint("BOTTOMLEFT", panel, "BOTTOMLEFT", 22, 54)
    errorText:SetPoint("RIGHT", panel, "LEFT", 230, 0)
    errorText:SetJustifyH("LEFT")
    errorText:SetTextColor(1, 0.35, 0.35)
    panel.errorText = errorText

    local scroll = CreateFrame("ScrollFrame", "GearQuestCustomWeightScroll", panel, "UIPanelScrollFrameTemplate")
    scroll:SetPoint("TOPLEFT", panel, "TOPLEFT", 248, -48)
    scroll:SetPoint("BOTTOMRIGHT", panel, "BOTTOMRIGHT", -32, 52)
    local content = CreateFrame("Frame", nil, scroll)
    content:SetSize(400, 40)
    scroll:SetScrollChild(content)
    panel.scroll = scroll
    panel.content = content
    panel.rows = {}

    local placeholder = content:CreateFontString(nil, "OVERLAY", "GameFontHighlight")
    placeholder:SetPoint("TOPLEFT", content, "TOPLEFT", 4, -4)
    placeholder:SetText(L["Select a spec to see its weights."])
    panel.placeholder = placeholder

    for i = 1, #FIELDS do
        local field = FIELDS[i]
        local row = CreateFrame("Frame", nil, content)
        row:SetSize(390, 24)
        row:SetPoint("TOPLEFT", content, "TOPLEFT", 0, -((i - 1) * 24))
        row.label = row:CreateFontString(nil, "OVERLAY", "GameFontHighlight")
        row.label:SetPoint("LEFT", row, "LEFT", 0, 0)
        row.label:SetWidth(168)
        row.label:SetJustifyH("LEFT")
        row.label:SetText(FieldLabel(field))
        row.box = CreateFrame("EditBox", nil, row, "InputBoxTemplate")
        row.box:SetSize(64, 20)
        row.box:SetPoint("LEFT", row.label, "RIGHT", 10, 0)
        row.box:SetAutoFocus(false)
        row.box:SetMaxLetters(12)
        row.box.gqRow = row
        row.box:SetScript("OnEscapePressed", function(box) box:ClearFocus() end)
        row.box:SetScript("OnTabPressed", function(box)
            GQ.Custom:FocusNextBox(box, IsShiftKeyDown())
        end)
        row.box:SetScript("OnTextChanged", function(box)
            local owner = box.gqRow
            if not owner or not owner.ghost then
                return
            end
            if (box:GetText() or "") == "" then
                owner.ghost:Show()
            else
                owner.ghost:Hide()
            end
        end)
        row.ghost = row.box:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
        row.ghost:SetPoint("LEFT", row.box, "LEFT", 5, 0)
        row.ghost:SetWidth(52)
        row.ghost:SetJustifyH("LEFT")
        row.ghost:SetTextColor(0.5, 0.48, 0.42)
        row.shipped = row:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
        row.shipped:SetPoint("LEFT", row.box, "RIGHT", 10, 0)
        row.shipped:SetTextColor(0.72, 0.66, 0.5)
        row.field = field
        row:Hide()
        panel.rows[i] = row
    end

    local deleteButton = CreateFrame("Button", nil, panel, "UIPanelButtonTemplate")
    deleteButton:SetSize(90, 24)
    deleteButton:SetPoint("BOTTOMLEFT", panel, "BOTTOMLEFT", 18, 16)
    deleteButton:SetText(L["Delete"])
    GQ:FitButton(deleteButton, 90)
    deleteButton:SetScript("OnClick", function()
        GQ.Custom:DeleteEditing()
    end)
    deleteButton:Hide()
    panel.deleteButton = deleteButton

    local closeButton = CreateFrame("Button", nil, panel, "UIPanelButtonTemplate")
    closeButton:SetSize(80, 24)
    closeButton:SetPoint("BOTTOMRIGHT", panel, "BOTTOMRIGHT", -18, 16)
    closeButton:SetText(L["Close"])
    GQ:FitButton(closeButton, 80)
    closeButton:SetScript("OnClick", function()
        panel:Hide()
    end)

    local saveButton = CreateFrame("Button", nil, panel, "UIPanelButtonTemplate")
    saveButton:SetSize(180, 24)
    saveButton:SetPoint("RIGHT", closeButton, "LEFT", -8, 0)
    saveButton:SetText(L["Save and score items!"])
    GQ:FitButton(saveButton, 180, 460)
    saveButton:SetScript("OnClick", function()
        GQ.Custom:SaveAndScore()
    end)
    panel.saveButton = saveButton

    local menu = CreateFrame("Frame", "GearQuestCustomSpecMenu", panel, "BackdropTemplate")
    menu:SetFrameLevel(panel:GetFrameLevel() + 5)
    menu:SetPoint("TOPLEFT", specButton, "BOTTOMLEFT", 0, -2)
    menu:SetSize(180, 22)
    menu:SetBackdrop({
        bgFile = "Interface\\Buttons\\WHITE8X8",
        edgeFile = "Interface\\DialogFrame\\UI-DialogBox-Border",
        tile = true, tileSize = 16, edgeSize = 12,
        insets = { left = 3, right = 3, top = 3, bottom = 3 },
    })
    menu:SetBackdropColor(0.07, 0.06, 0.05, 1)
    menu:SetBackdropBorderColor(0.78, 0.72, 0.58, 1)
    menu:Hide()
    menu.rows = {}
    panel.baseMenu = menu

    self._editor = panel
    return panel
end

function GQ.Custom:ToggleBaseMenu()
    local panel = self:EnsureEditor()
    local menu = panel.baseMenu
    if menu:IsShown() then
        menu:Hide()
        return
    end
    self:HideEditorPopups()
    local classFile = panel.classFile
    local options = GQ.Spec and GQ.Spec:GetOptions(classFile) or {}
    for i, row in ipairs(menu.rows) do
        row:Hide()
    end
    local shown = 0
    for i = 1, #options do
        local opt = options[i]
        if not opt.comingLater then
            shown = shown + 1
            local row = menu.rows[shown]
            if not row then
                row = CreateFrame("Button", nil, menu)
                row:SetSize(168, 20)
                row:SetHighlightTexture("Interface\\QuestFrame\\UI-QuestTitleHighlight", "ADD")
                row.label = row:CreateFontString(nil, "OVERLAY", "GameFontHighlight")
                row.label:SetPoint("LEFT", row, "LEFT", 8, 0)
                row.label:SetJustifyH("LEFT")
                menu.rows[shown] = row
            end
            row:SetPoint("TOPLEFT", menu, "TOPLEFT", 6, -4 - ((shown - 1) * 20))
            row.label:SetText(opt.label)
            row.baseId = opt.id
            row:SetScript("OnClick", function(self)
                GQ.Custom:SelectBase(self.baseId)
            end)
            row:Show()
        end
    end
    menu:SetHeight(8 + (shown * 20))
    menu:Show()
end

-- Pawn import --------------------------------------------------------------

local PAWN_CLASS_IDS = {
    WARRIOR = 1, PALADIN = 2, HUNTER = 3, ROGUE = 4, PRIEST = 5,
    SHAMAN = 7, MAGE = 8, WARLOCK = 9, DRUID = 11,
}

-- { our weight, Pawn's names for it }. The first name the scale has wins.
-- SpellPower fills Spell power only. Healing stays on Healing and SpellHealing.
local PAWN_STATS = {
    { "str", "Strength" }, { "agi", "Agility" }, { "sta", "Stamina" },
    { "int", "Intellect" }, { "spi", "Spirit" }, { "armor", "Armor" },
    { "hit", "HitRating", "Hit" },
    { "hitRanged", "RangedHitRating", "RangedHit" },
    { "spellHit", "SpellHitRating", "SpellHit" },
    { "crit", "CritRating", "Crit", "SpellCritRating" },
    { "haste", "HasteRating", "Haste", "SpellHasteRating" },
    { "expertise", "ExpertiseRating", "Expertise" },
    { "ap", "Ap", "AttackPower" }, { "rap", "Rap", "RangedAttackPower" },
    { "feralAp", "FeralAp" },
    { "sp", "SpellDamage", "SpellPower" },
    { "heal", "Healing", "SpellHealing" },
    { "defense", "DefenseRating" }, { "dodge", "DodgeRating" }, { "parry", "ParryRating" },
    { "blockRating", "BlockRating" }, { "blockValue", "BlockValue" },
    { "mp5", "Mp5" }, { "hp5", "Hp5" }, { "spellPen", "SpellPenetration" },
    { "spHoly", "HolySpellDamage" }, { "spFire", "FireSpellDamage" },
    { "spFrost", "FrostSpellDamage" }, { "spNature", "NatureSpellDamage" },
    { "spArcane", "ArcaneSpellDamage" }, { "spShadow", "ShadowSpellDamage" },
    { "resFire", "FireResist" }, { "resNature", "NatureResist" },
    { "resFrost", "FrostResist" }, { "resShadow", "ShadowResist" },
    { "resArcane", "ArcaneResist" },
}
-- Written only when the scale has them. Pawn prices weapon damage per point
-- of DPS, the same unit as ours, and a melee or ranged value wins over the
-- plain Dps value for that hand.
local PAWN_OPTIONAL = {
    { "health", "Health" }, { "mana", "Mana" },
    { "dpsWeight", "MeleeDps", "Dps" },
    { "dpsWeightRanged", "RangedDps", "Dps" },
}
local PAWN_KNOWN = {}
for _, list in ipairs({ PAWN_STATS, PAWN_OPTIONAL }) do
    for i = 1, #list do
        for n = 2, #list[i] do
            PAWN_KNOWN[list[i][n]] = true
        end
    end
end

local function ScaleValues(scale)
    if type(scale) ~= "table" then
        return nil
    end
    if type(scale.Values) == "table" then
        return scale.Values
    end
    if type(scale.values) == "table" then
        return scale.values
    end
end

local function ScaleName(scale, key)
    if type(scale) == "table" then
        if scale.Name and scale.Name ~= "" then
            return scale.Name
        end
        if scale.LocalizedName and scale.LocalizedName ~= "" then
            return scale.LocalizedName
        end
    end
    return key
end

-- Pawn marks a stat the class cannot use with -1000000. That is not a weight.
local function PawnAmount(value)
    value = tonumber(value)
    if not value or value ~= value or value >= 1000000 then
        return nil
    end
    if value <= -1000000 then
        return 0
    end
    return value
end

local function PawnValue(values, stat)
    for n = 2, #stat do
        local amount = PawnAmount(values[stat[n]])
        if amount then
            return amount
        end
    end
end

-- A spec name is limited in bytes. Do not cut a letter in half.
local function ShortName(name)
    name = Trim(name)
    if #name <= NAME_LIMIT then
        return name
    end
    local stop = NAME_LIMIT
    while stop > 0 do
        local following = string.byte(name, stop + 1)
        if following < 128 or following > 191 then
            break
        end
        stop = stop - 1
    end
    return Trim(name:sub(1, stop))
end

function GQ.Custom:ShowImportMessage(text, good)
    local errorText = self._editor and self._editor.errorText
    if not errorText then
        return
    end
    if good then
        errorText:SetTextColor(0.4, 0.85, 0.45)
    else
        errorText:SetTextColor(1, 0.35, 0.35)
    end
    errorText:SetText(text)
end

-- ( Pawn: v1: "Name": Intellect=1.1, Healing=1 ) -> name, values
function GQ.Custom:ParsePawnString(text)
    if type(text) ~= "string" then
        return nil
    end
    -- Chat apps and web pages turn straight quotes into curly ones.
    text = text:gsub("\226\128[\156\157\158]", '"'):gsub("\194\160", " "):gsub("%s+", " ")
    local name, list = text:match('Pawn%s*:%s*v%d+%s*:%s*"([^"]+)"%s*:%s*([^%)]+)')
    if not name then
        return nil
    end
    local values, found = {}, false
    for pair in list:gmatch("[^,]+") do
        local stat, value = pair:match("^%s*(%w+)%s*=%s*(%S+)%s*$")
        if stat and stat ~= "Class" and stat ~= "Spec" then
            if value == "X" or value == "x" then
                value = -1000000
            else
                value = PawnAmount(value)
            end
            if value then
                values[stat] = value
                found = true
            end
        end
    end
    if not found then
        return nil
    end
    return Trim(name), values
end

-- Every scale the player could mean, best guesses first. Pawn keeps a custom
-- scale's name only as its key in PawnCommon.Scales. Scales that Pawn or a
-- plugin ships carry a LocalizedName and a Provider. A scale that came from a
-- string often has no class, so a missing class never hides one.
function GQ.Custom:PawnScaleList(classFile)
    local pawn = _G.PawnCommon
    local scales = type(pawn) == "table" and pawn.Scales
    local out = {}
    if type(scales) ~= "table" then
        return out
    end
    local classId = PAWN_CLASS_IDS[classFile]
    for key, scale in pairs(scales) do
        local values = ScaleValues(scale)
        if values then
            local shippedByAddon = scale.Provider ~= nil
            local mine = scale.ClassID == classId
            local group
            if not shippedByAddon then
                group = (mine or scale.ClassID == nil) and 1 or 3
            elseif scale.ProviderActive and (mine or scale.ClassID == nil) then
                group = mine and 2 or 4
            end
            if group then
                out[#out + 1] = {
                    key = key,
                    name = tostring(ScaleName(scale, key)),
                    source = shippedByAddon and tostring(scale.Header or scale.Provider) or L["Custom"],
                    custom = not shippedByAddon,
                    group = group,
                }
            end
        end
    end
    table.sort(out, function(a, b)
        if a.group ~= b.group then
            return a.group < b.group
        end
        local an, bn = a.name:lower(), b.name:lower()
        if an ~= bn then
            return an < bn
        end
        return tostring(a.key) < tostring(b.key)
    end)
    return out
end

-- The scale replaces the whole row of weights. Pawn leaves a stat out when it
-- is worth 0, so a stat Pawn has and this scale does not is 0, not our shipped
-- number and not what an earlier import left. Weapon damage the scale leaves
-- out and the stats Pawn does not have keep what the box held.
function GQ.Custom:ApplyPawnValues(name, values)
    local panel = self._editor
    if not panel or not panel.baseId or type(values) ~= "table" then
        return false
    end
    local wrote = 0
    local imported = {}
    for i = 1, #PAWN_STATS do
        local amount = PawnValue(values, PAWN_STATS[i])
        if amount then
            wrote = wrote + 1
        end
        local key = PAWN_STATS[i][1]
        -- Pawn has no ranged hit stat. A hunter scale prices it as Hit,
        -- the same way the shipped hunter specs do.
        if key == "hitRanged" and not amount and panel.classFile == "HUNTER" then
            imported[key] = imported.hit or 0
        else
            imported[key] = amount or 0
        end
    end
    for i = 1, #PAWN_OPTIONAL do
        local amount = PawnValue(values, PAWN_OPTIONAL[i])
        if amount then
            wrote = wrote + 1
            imported[PAWN_OPTIONAL[i][1]] = amount
        end
    end
    if wrote == 0 then
        self:ShowImportMessage(L["That scale has no stat weights GearQuest can use."])
        return false
    end
    local overrides = self:ReadOverrides() or panel.overrides or {}
    -- Weapon numbers from the scale imported before this one go, unless the
    -- player typed over them since.
    for key, shown in pairs(panel.pawnOptional or {}) do
        if overrides[key] and FormatWeight(overrides[key]) == shown then
            overrides[key] = nil
        end
    end
    panel.pawnOptional = {}
    for i = 1, #PAWN_OPTIONAL do
        local key = PAWN_OPTIONAL[i][1]
        if imported[key] then
            panel.pawnOptional[key] = FormatWeight(imported[key])
        end
    end
    for key, value in pairs(imported) do
        overrides[key] = value
    end
    panel.overrides = overrides
    self:RefreshFields()

    if name and Trim(panel.nameBox:GetText() or "") == "" then
        panel.nameBox:SetText(ShortName(name))
    end
    local skipped = {}
    for stat, value in pairs(values) do
        value = PawnAmount(value)
        if value and value ~= 0 and not PAWN_KNOWN[stat] and not tostring(stat):match("^Is%u%w*") and not tostring(stat):match("^Is2H") then
            skipped[#skipped + 1] = tostring(stat)
        end
    end
    local message = string.format(L["Imported %s."], name or "Pawn")
    if #skipped > 0 then
        table.sort(skipped)
        message = message .. " " .. string.format(L["Not used by GearQuest: %s."], table.concat(skipped, ", "))
    end
    self:ShowImportMessage(message, true)
    return true
end

function GQ.Custom:ImportPawnScale(key)
    local pawn = _G.PawnCommon
    local scale = type(pawn) == "table" and type(pawn.Scales) == "table" and pawn.Scales[key]
    if self._editor and self._editor.pawnMenu then
        self._editor.pawnMenu:Hide()
    end
    local values = ScaleValues(scale)
    if not values then
        self:ShowImportMessage(L["Pawn is not loaded."])
        return false
    end
    return self:ApplyPawnValues(ScaleName(scale, key), values)
end

function GQ.Custom:ImportPawnString(text)
    local name, values = self:ParsePawnString(text)
    if not name then
        return false
    end
    return self:ApplyPawnValues(name, values)
end

local PAWN_ROW = 20
local PAWN_ROWS_SHOWN = 14

function GQ.Custom:EnsurePawnMenu()
    local panel = self:EnsureEditor()
    if panel.pawnMenu then
        return panel.pawnMenu
    end
    local menu = CreateFrame("Frame", "GearQuestCustomPawnMenu", panel, "BackdropTemplate")
    menu:SetFrameLevel(panel:GetFrameLevel() + 20)
    menu:SetPoint("TOPLEFT", panel.pawnButton, "BOTTOMLEFT", 0, -2)
    menu:SetSize(380, 40)
    menu:EnableMouse(true)
    menu:SetBackdrop({
        bgFile = "Interface\\Buttons\\WHITE8X8",
        edgeFile = "Interface\\DialogFrame\\UI-DialogBox-Border",
        tile = true, tileSize = 16, edgeSize = 12,
        insets = { left = 3, right = 3, top = 3, bottom = 3 },
    })
    menu:SetBackdropColor(0.07, 0.06, 0.05, 1)
    menu:SetBackdropBorderColor(0.78, 0.72, 0.58, 1)
    menu:Hide()
    local scroll = CreateFrame("ScrollFrame", "GearQuestCustomPawnMenuScroll", menu, "UIPanelScrollFrameTemplate")
    scroll:SetPoint("TOPLEFT", menu, "TOPLEFT", 6, -6)
    scroll:SetPoint("BOTTOMRIGHT", menu, "BOTTOMRIGHT", -28, 6)
    local content = CreateFrame("Frame", nil, scroll)
    content:SetSize(346, PAWN_ROW)
    scroll:SetScrollChild(content)
    menu.scroll = scroll
    menu.content = content
    menu.rows = {}
    panel.pawnMenu = menu
    return menu
end

function GQ.Custom:TogglePawnMenu()
    local panel = self._editor
    if not panel or not panel.baseId then
        return
    end
    local menu = self:EnsurePawnMenu()
    local wasShown = menu:IsShown()
    self:HideEditorPopups()
    if wasShown then
        return
    end
    if type(_G.PawnCommon) ~= "table" or type(_G.PawnCommon.Scales) ~= "table" then
        self:ShowImportMessage(L["Pawn is not loaded."])
        return
    end
    local list = self:PawnScaleList(panel.classFile)
    if #list == 0 then
        self:ShowImportMessage(L["Pawn has no scales to import."])
        return
    end
    for i = 1, #menu.rows do
        menu.rows[i]:Hide()
    end
    for i = 1, #list do
        local row = menu.rows[i]
        if not row then
            row = CreateFrame("Button", nil, menu.content)
            row:SetSize(346, PAWN_ROW)
            row:SetPoint("TOPLEFT", menu.content, "TOPLEFT", 0, -((i - 1) * PAWN_ROW))
            row:SetHighlightTexture("Interface\\QuestFrame\\UI-QuestTitleHighlight", "ADD")
            row.source = row:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
            row.source:SetPoint("RIGHT", row, "RIGHT", -6, 0)
            row.source:SetWidth(116)
            row.source:SetJustifyH("RIGHT")
            row.source:SetWordWrap(false)
            row.source:SetTextColor(0.72, 0.66, 0.5)
            row.label = row:CreateFontString(nil, "OVERLAY", "GameFontHighlight")
            row.label:SetPoint("LEFT", row, "LEFT", 6, 0)
            row.label:SetPoint("RIGHT", row.source, "LEFT", -6, 0)
            row.label:SetJustifyH("LEFT")
            row.label:SetWordWrap(false)
            row:SetScript("OnClick", function(button)
                GQ.Custom:ImportPawnScale(button.scaleKey)
            end)
            menu.rows[i] = row
        end
        row.scaleKey = list[i].key
        row.label:SetText(list[i].name)
        if list[i].custom then
            row.label:SetTextColor(1, 0.82, 0)
        else
            row.label:SetTextColor(1, 1, 1)
        end
        row.source:SetText(list[i].source)
        row:Show()
    end
    menu.content:SetHeight(#list * PAWN_ROW)
    menu:SetHeight(12 + math.min(#list, PAWN_ROWS_SHOWN) * PAWN_ROW)
    menu.scroll:SetVerticalScroll(0)
    local bar = menu.scroll.ScrollBar or _G.GearQuestCustomPawnMenuScrollScrollBar
    if bar and bar.SetShown then
        bar:SetShown(#list > PAWN_ROWS_SHOWN)
    end
    menu:Show()
end

function GQ.Custom:EnsurePawnPaste()
    local panel = self:EnsureEditor()
    if panel.pawnPaste then
        return panel.pawnPaste
    end
    local paste = CreateFrame("Frame", "GearQuestCustomPawnPaste", panel, "BackdropTemplate")
    paste:SetFrameLevel(panel:GetFrameLevel() + 40)
    paste:SetPoint("CENTER", panel, "CENTER", 0, 20)
    paste:SetSize(480, 210)
    paste:EnableMouse(true)
    paste:SetBackdrop({
        bgFile = "Interface\\Buttons\\WHITE8X8",
        edgeFile = "Interface\\DialogFrame\\UI-DialogBox-Border",
        tile = true, tileSize = 16, edgeSize = 16,
        insets = { left = 4, right = 4, top = 4, bottom = 4 },
    })
    paste:SetBackdropColor(0.07, 0.06, 0.05, 1)
    paste:SetBackdropBorderColor(0.78, 0.72, 0.58, 1)
    paste:Hide()

    local title = paste:CreateFontString(nil, "OVERLAY", "GameFontNormal")
    title:SetPoint("TOPLEFT", paste, "TOPLEFT", 18, -16)
    title:SetText(L["Paste a Pawn string"])

    local well = CreateFrame("Frame", nil, paste, "BackdropTemplate")
    well:SetPoint("TOPLEFT", paste, "TOPLEFT", 16, -38)
    well:SetPoint("BOTTOMRIGHT", paste, "BOTTOMRIGHT", -16, 66)
    well:EnableMouse(true)
    well:SetBackdrop({
        bgFile = "Interface\\Buttons\\WHITE8X8",
        edgeFile = "Interface\\Buttons\\WHITE8X8",
        edgeSize = 1,
    })
    well:SetBackdropColor(0, 0, 0, 0.6)
    well:SetBackdropBorderColor(0.4, 0.37, 0.3, 1)

    local scroll = CreateFrame("ScrollFrame", "GearQuestCustomPawnPasteScroll", well, "UIPanelScrollFrameTemplate")
    scroll:SetPoint("TOPLEFT", well, "TOPLEFT", 6, -6)
    scroll:SetPoint("BOTTOMRIGHT", well, "BOTTOMRIGHT", -28, 6)
    local box = CreateFrame("EditBox", "GearQuestCustomPawnPasteBox", scroll)
    box:SetMultiLine(true)
    box:SetAutoFocus(false)
    box:SetMaxLetters(0)
    box:SetFontObject(GameFontHighlight)
    if GQ.CalmFont then
        GQ:CalmFont(box)
    end
    box:SetSize(410, 80)
    scroll:SetScrollChild(box)
    box:SetScript("OnEscapePressed", function()
        paste:Hide()
    end)
    box:SetScript("OnEnterPressed", function()
        GQ.Custom:ImportPasted()
    end)
    box:SetScript("OnTextChanged", function()
        paste.errorText:SetText("")
    end)
    well:SetScript("OnMouseDown", function()
        box:SetFocus()
    end)
    paste.box = box

    local errorText = paste:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
    errorText:SetPoint("TOPLEFT", well, "BOTTOMLEFT", 2, -6)
    errorText:SetPoint("RIGHT", paste, "RIGHT", -18, 0)
    errorText:SetJustifyH("LEFT")
    errorText:SetTextColor(1, 0.35, 0.35)
    paste.errorText = errorText

    local cancel = CreateFrame("Button", nil, paste, "UIPanelButtonTemplate")
    cancel:SetSize(80, 24)
    cancel:SetPoint("BOTTOMRIGHT", paste, "BOTTOMRIGHT", -16, 14)
    cancel:SetText(L["Cancel"])
    if GQ.FitButton then
        GQ:FitButton(cancel, 80)
    end
    cancel:SetScript("OnClick", function()
        paste:Hide()
    end)
    local import = CreateFrame("Button", nil, paste, "UIPanelButtonTemplate")
    import:SetSize(80, 24)
    import:SetPoint("RIGHT", cancel, "LEFT", -8, 0)
    import:SetText(L["Import"])
    if GQ.FitButton then
        GQ:FitButton(import, 80)
    end
    import:SetScript("OnClick", function()
        GQ.Custom:ImportPasted()
    end)
    panel.pawnPaste = paste
    return paste
end

function GQ.Custom:ShowPawnPaste()
    local panel = self._editor
    if not panel or not panel.baseId then
        return
    end
    local paste = self:EnsurePawnPaste()
    self:HideEditorPopups()
    paste.box:SetText("")
    paste.errorText:SetText("")
    paste:Show()
    paste.box:SetFocus()
end

function GQ.Custom:ImportPasted()
    local paste = self._editor and self._editor.pawnPaste
    if not paste then
        return
    end
    local name, values = self:ParsePawnString(paste.box:GetText())
    if not name then
        paste.errorText:SetText(L['That is not a Pawn string. It looks like ( Pawn: v1: "Name": Intellect=1, Healing=1 )'])
        return
    end
    if self:ApplyPawnValues(name, values) then
        paste:Hide()
    else
        paste.errorText:SetText(L["That scale has no stat weights GearQuest can use."])
    end
end

function GQ.Custom:HideEditorPopups()
    local panel = self._editor
    if not panel then
        return
    end
    if panel.baseMenu then
        panel.baseMenu:Hide()
    end
    if panel.pawnMenu then
        panel.pawnMenu:Hide()
    end
    if panel.pawnPaste then
        panel.pawnPaste:Hide()
    end
end

function GQ.Custom:SelectBase(baseId)
    local panel = self._editor
    if not panel then
        return
    end
    if panel.baseId ~= baseId then
        panel.overrides = {}
    end
    panel.baseId = baseId
    panel.baseMenu:Hide()
    local label = GQ.Spec and GQ.Spec:GetSpecLabel(baseId, panel.classFile) or baseId
    panel.specButton:SetText(label)
    self:RefreshFields()
end

function GQ.Custom:FocusNextBox(box, backward)
    local panel = self._editor
    if not panel or not box then
        return
    end
    local chain = { panel.nameBox }
    for i = 1, #panel.rows do
        if panel.rows[i]:IsShown() then
            chain[#chain + 1] = panel.rows[i].box
        end
    end
    local index = 1
    for i = 1, #chain do
        if chain[i] == box then
            index = i
            break
        end
    end
    local nextIndex = index + (backward and -1 or 1)
    if nextIndex < 1 then
        nextIndex = #chain
    elseif nextIndex > #chain then
        nextIndex = 1
    end
    local target = chain[nextIndex]
    for i = 1, #panel.rows do
        if panel.rows[i].box == target then
            local scroll = panel.scroll
            local rowTop = (i - 1) * 24
            local view = scroll:GetHeight() or 0
            local offset = scroll:GetVerticalScroll() or 0
            if rowTop < offset then
                scroll:SetVerticalScroll(rowTop)
            elseif rowTop + 24 > offset + view then
                local maxScroll = math.max(0, (panel.content:GetHeight() or 0) - view)
                scroll:SetVerticalScroll(math.min(maxScroll, rowTop + 24 - view))
            end
            break
        end
    end
    target:SetFocus()
end

-- The grey number is what an empty box scores. Leveling, the enhancement-tank
-- agility conversion, and a damage spec's zeroed healing are already in Weights.
-- Other typed stats stay in, so a typed armor still changes the empty agility box.
local function EmptyBoxWeight(classFile, baseId, key, overrides)
    local record = { base = baseId, overrides = {} }
    if overrides then
        for stat, value in pairs(overrides) do
            if stat ~= key then
                record.overrides[stat] = value
            end
        end
    end
    local level = GQ.GetEffectiveLevel and GQ:GetEffectiveLevel() or 1
    local weights, dps, dpsRanged, speed = GQ.Custom:Weights(classFile, record, level)
    if key == "dpsWeight" then
        return dps or 0
    end
    if key == "dpsWeightRanged" then
        return dpsRanged or 0
    end
    if key == "speedWeight" then
        return speed or 0
    end
    return (weights and weights[key]) or 0
end

function GQ.Custom:PawnInstalled()
    if C_AddOns and C_AddOns.IsAddOnLoaded and C_AddOns.IsAddOnLoaded("Pawn") then
        return true
    end
    if IsAddOnLoaded and IsAddOnLoaded("Pawn") then
        return true
    end
    local pawn = _G.PawnCommon
    return type(pawn) == "table" and type(pawn.Scales) == "table"
end

function GQ.Custom:RefreshFields()
    local panel = self._editor
    if not panel then
        return
    end
    local level = GQ.GetEffectiveLevel and GQ:GetEffectiveLevel() or 1
    local shipped = panel.baseId and self:Shipped(panel.classFile, panel.baseId, level)
    local overrides = panel.overrides or {}
    local pawnOn = shipped and self:PawnInstalled()
    if panel.pawnButton then
        if pawnOn then
            panel.pawnButton:Show()
        else
            panel.pawnButton:Hide()
        end
    end
    -- A string needs no Pawn, so that button shows for every picked spec.
    if panel.pasteButton then
        panel.pasteButton:ClearAllPoints()
        if pawnOn then
            panel.pasteButton:SetPoint("TOPLEFT", panel.pawnButton, "BOTTOMLEFT", 0, -6)
        else
            panel.pasteButton:SetPoint("TOPLEFT", panel.specButton, "BOTTOMLEFT", 0, -8)
        end
        if shipped then
            panel.pasteButton:Show()
        else
            panel.pasteButton:Hide()
        end
    end
    if panel.hint and panel.specButton and panel.pasteButton then
        panel.hint:ClearAllPoints()
        if shipped then
            panel.hint:SetPoint("TOPLEFT", panel.pasteButton, "BOTTOMLEFT", 0, -12)
        else
            panel.hint:SetPoint("TOPLEFT", panel.specButton, "BOTTOMLEFT", 0, -12)
        end
        panel.hint:SetPoint("RIGHT", panel, "LEFT", 230, 0)
    end
    if not shipped then
        panel.placeholder:Show()
        for i = 1, #panel.rows do
            panel.rows[i]:Hide()
        end
        panel.content:SetHeight(30)
        return
    end
    panel.placeholder:Hide()
    local shownRows = 0
    for i = 1, #panel.rows do
        local row = panel.rows[i]
        local field = row.field
        local value = EmptyBoxWeight(panel.classFile, panel.baseId, field.key, overrides)
        local shown = FormatWeight(value)
        row.shipped:SetText(string.format(L["shipped %s"], shown))
        if row.ghost then
            row.ghost:SetText(shown)
        end
        local typed = overrides[field.key]
        if typed == nil then
            row.box:SetText("")
        else
            row.box:SetText(FormatWeight(typed))
        end
        row:ClearAllPoints()
        row:SetPoint("TOPLEFT", panel.content, "TOPLEFT", 0, -(shownRows * 24))
        row:Show()
        shownRows = shownRows + 1
    end
    panel.content:SetHeight(math.max(30, shownRows * 24))
end

function GQ.Custom:ShowEditor(classFile, specId)
    classFile = classFile or (GQ.GetEffectiveClass and GQ:GetEffectiveClass())
    classFile = classFile and string.upper(classFile)
    if GQ.Log and GQ.Log.HideSpecPicker then
        GQ.Log:HideSpecPicker()
    end
    local panel = self:EnsureEditor()
    local host = (GQ.Log and GQ.Log.frame) or UIParent
    if panel:GetParent() ~= host then
        panel:SetParent(host)
        panel:ClearAllPoints()
        panel:SetPoint("CENTER", host, "CENTER", 0, 16)
    end
    panel:SetFrameStrata("FULLSCREEN_DIALOG")
    panel:SetFrameLevel(300)
    panel.classFile = classFile
    panel.pawnOptional = nil
    panel.errorText:SetText("")
    self:HideEditorPopups()
    local record = specId and self:Get(classFile, specId)
    if record then
        panel.editingId = record.id
        panel.baseId = record.base
        panel.overrides = {}
        for key, value in pairs(record.overrides or {}) do
            panel.overrides[key] = value
        end
        panel.nameBox:SetText(record.name or "")
        panel.specButton:SetText(GQ.Spec:GetSpecLabel(record.base, classFile) or record.base)
        panel.deleteButton:Show()
        panel.title:SetText(L["Edit stat weights"])
    else
        panel.editingId = nil
        panel.baseId = nil
        panel.overrides = {}
        panel.nameBox:SetText("")
        panel.specButton:SetText(L["Select a spec"])
        panel.deleteButton:Hide()
        panel.title:SetText(L["Custom stat weights"])
    end
    self:RefreshFields()
    panel:Show()
    panel.nameBox:SetFocus()
end

function GQ.Custom:ReadOverrides()
    local panel = self._editor
    local overrides = {}
    for i = 1, #panel.rows do
        local row = panel.rows[i]
        if row:IsShown() then
            local text = Trim(row.box:GetText() or "")
            if text ~= "" then
                local value = tonumber(text)
                if not value then
                    return nil, row.field.label
                end
                overrides[row.field.key] = value
            end
        end
    end
    return overrides
end

function GQ.Custom:SaveAndScore()
    local panel = self._editor
    if not panel then
        return
    end
    panel.errorText:SetText("")
    local classFile = panel.classFile
    local name = Trim(panel.nameBox:GetText() or "")
    if name == "" then
        panel.errorText:SetText(L["Name the spec."])
        return
    end
    if #name > NAME_LIMIT then
        panel.errorText:SetText(string.format(L["The name can be %d characters."], NAME_LIMIT))
        return
    end
    if not panel.baseId then
        panel.errorText:SetText(L["Select the spec this is based on."])
        return
    end
    local existing = self:FindByName(classFile, name)
    if existing and existing ~= panel.editingId then
        panel.errorText:SetText(L["This class already has a spec with that name."])
        return
    end
    local overrides, badField = self:ReadOverrides()
    if not overrides then
        panel.errorText:SetText(string.format(L["%s needs a number, or leave it empty."], L[badField]))
        return
    end

    local store = self:Store()
    if not store then
        panel.errorText:SetText(L["The addon save is not ready yet."])
        return
    end
    store[classFile] = store[classFile] or {}
    local list = store[classFile]
    local record
    if panel.editingId then
        record = self:Get(classFile, panel.editingId)
    end
    if not record then
        record = { id = NextId(list) }
        list[#list + 1] = record
    end
    record.name = name
    record.base = panel.baseId
    record.overrides = overrides

    if GQ.Data and GQ.Data.EnsureClassLoaded and not (GQ.Data.IsClassExpanded and GQ.Data:IsClassExpanded(classFile)) then
        GQ.Data:EnsureClassLoaded(classFile)
    end
    panel.saveButton:Disable()
    panel.saveButton:SetText(L["Scoring..."])
    GQ:FitButton(panel.saveButton, 180, 460)
    self._built = self._built or {}
    self._built[record.id] = nil
    self._failed = self._failed or {}
    self._failed[record.id] = nil
    local specId = record.id
    self:StartBuild(classFile, specId, function(ok, err)
        if panel.saveButton then
            panel.saveButton:Enable()
            panel.saveButton:SetText(L["Save and score items!"])
            GQ:FitButton(panel.saveButton, 180, 460)
        end
        if not ok then
            local failText = err or self:ScoreFailText(classFile)
            if panel.errorText then
                panel.errorText:SetText(failText)
            end
            GQ:Chat("|cffff0000GearQuest|r: " .. failText)
            return
        end
        if GQ.Spec and GQ.Spec.SetSelectedSpec then
            GQ.Spec:SetSelectedSpec(specId, classFile)
        end
        panel:Hide()
        if GQ.Log and GQ.Log.UpdateSpecButton then
            GQ.Log:UpdateSpecButton()
        end
        GQ:Chat("|cff66ccffGearQuest|r: " .. string.format(L["Saved |cff00ff00%s|r and scored its hunt list."], name))
    end, true)
end

function GQ.Custom:DeleteSpec(classFile, specId)
    classFile = classFile and string.upper(classFile)
    local record = self:Get(classFile, specId)
    if not record then
        return
    end
    local name = record.name or L["that spec"]
    local base = record.base
    self:Forget(classFile, specId)
    if self._editor and self._editor.editingId == specId then
        self._editor:Hide()
    end
    local current = GQ.GetEffectiveSpec and GQ:GetEffectiveSpec()
    if current == specId and base and GQ.Spec and GQ.Spec.SetSelectedSpec then
        GQ.Spec:SetSelectedSpec(base, classFile)
    elseif GQ.RefreshUI then
        GQ:RefreshUI({ reason = "spec" })
    end
    if GQ.Log and GQ.Log.UpdateSpecButton then
        GQ.Log:UpdateSpecButton()
    end
    if GQ.Log and GQ.Log.RefreshSpecPickerRows and GQ.Log.frame and GQ.Log.frame.specPicker and GQ.Log.frame.specPicker:IsShown() then
        GQ.Log:RefreshSpecPickerRows()
    end
    GQ:Chat("|cff66ccffGearQuest|r: " .. string.format(L["Removed custom spec |cff00ff00%s|r."], name))

end

function GQ.Custom:DeleteEditing()
    local panel = self._editor
    if not panel or not panel.editingId then
        return
    end
    self:DeleteSpec(panel.classFile, panel.editingId)
end
