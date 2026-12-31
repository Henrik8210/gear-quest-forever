"""Standalone emitter: levels 1-9 for the factions in GQ_FACTIONS.

Alliance,Horde writes Data.<Class>.Early.1to9.generated.lua. Nothing at level 10 or above.
"""
import json, os
from gq_paths import G, OUT, forever_missing_ids, unconfirmed_item_ids, require_effect_scores_stamp, EFFECT_SCORES_STAMP
EFFECT_SCORES_DIGEST = require_effect_scores_stamp(os.environ.get("GQ_OUT", "paladin.json"))
FOREVER_MISSING = forever_missing_ids()
UNCONFIRMED = unconfirmed_item_ids()
CLS=os.environ.get("GQ_CLASS","PALADIN"); LC=CLS.lower()
gen=json.load(open(os.path.join(OUT, os.environ.get("GQ_OUT","paladin.json")), encoding="utf-8")); items=json.load(open(G+"items.json", encoding="utf-8"))
srcs=json.load(open(G+"sources.json", encoding="utf-8"))
LORE=json.load(open(G+"lore.json", encoding="utf-8"))

def lua(v):
    if v is None: return "nil"
    if isinstance(v,bool): return "true" if v else "false"
    if isinstance(v,(int,float)): return repr(v)
    s=str(v)
    for a,b in (("\u201c","'"),("\u201d","'"),("\u2018","'"),("\u2019","'"),
                ("\u2014","-"),("\u2013","-"),("\u2026","..."),("\u00a0"," "),
                ("\ufffd","'")):
        s=s.replace(a,b)
    s=s.replace("\\","\\\\").replace('"','\\"').replace("\n"," ")
    return '"'+s+'"'

# Factions for this 1-9 file. reemit_all passes Alliance,Horde for every class.
FACTIONS=[f.strip() for f in os.environ.get("GQ_FACTIONS","Horde").split(",")]
used=set()
rows=[]
bands=[]
for sp, blob in gen.items():
    if sp == "levelling_1_9":
        continue
    for b in blob.get("bands") or []:
        if b.get("hi", 9) > 9 or b.get("lo", 1) > 9:
            continue
        if b.get("faction") not in FACTIONS:
            continue
        bands.append((sp, b))
        shipped=[]
        seen=set()
        for p in b["picks"]:
            if p["id"] in seen or p.get("name") in seen:
                continue
            # The same filters as payload.unique_picks.
            if p["id"] in FOREVER_MISSING:
                continue
            lname=(p.get("name") or "").lower()
            if "test copy" in lname or "animation as" in lname:
                continue
            seen.add(p["id"]); seen.add(p.get("name"))
            shipped.append(p)
        primary=set(id(p) for p in [p for p in shipped if not p.get("alt")][:3])
        for rank,p in enumerate(shipped,1):
            used.add(p["id"])
            extra=""
            if p.get("suffix"):
                extra=(f',suffix={lua(p["suffix"])},suffixChance={p.get("chanceAny") or 0}')
                if p.get("suffixId"):    extra+=f',suffixId={p["suffixId"]}'
                if p.get("suffixRange"): extra+=f',suffixRange={lua(p["suffixRange"])}'
            if p.get("hand"):
                extra+=f',hand={lua(p["hand"])}'
            if b.get("route"):
                extra+=f',route={lua(b["route"])}'
            if id(p) not in primary:
                extra+=",reserve=true"
            if p.get("healOnly"):
                extra+=",healOnly=true"
            rows.append('    {%d,%s,%d,%d,%d,%s,%s,%s%s},'%(
                p["id"], lua(b["slot"]), b["lo"], b["hi"], rank,
                lua(sp), lua(b["faction"]), p["score"], extra))
assert bands and all(b["hi"]<=9 for _, b in bands), "band range guard"
facts=[]
for iid in sorted(used):
    s=srcs[str(iid)]; it=items[str(iid)]
    stored = s.get("sourceType")
    # Same rule as payload.py. A stored source stays. Unconfirmed forces
    # Unsourced only when the row has no source type of its own.
    if int(iid) in UNCONFIRMED and stored in (None, "", "unsourced", "unknown"):
        st = "unsourced"
    else:
        st = stored
    kv=[f'sourceType={lua(st)}',f'instructions={lua(s["instructions"])}']
    for k,val in (("zone",s.get("zone")),("npc",s.get("npc")),
                  ("questName",s.get("questName")),("profession",s.get("profession"))):
        if val: kv.append(f'{k}={lua(val)}')
    skills = it.get("reqSkills") or []
    if skills:
        kv.append("reqSkills={" + ",".join(
            '{"%s",%d}' % (str(row[0]).replace("\\", "\\\\").replace('"', '\\"'), int(row[1]))
            for row in skills
        ) + "}")
    reps = it.get("reqRep") or []
    if reps:
        kv.append("reqRep={" + ",".join(
            '{"%s","%s"}' % (
                str(row[0]).replace("\\", "\\\\").replace('"', '\\"'),
                str(row[1]).replace("\\", "\\\\").replace('"', '\\"'),
            )
            for row in reps
        ) + "}")
    # Flavour shown under the item's name -- canonical quest text, a note about the boss,
    # or hand-written for a legendary. See build_lore.py. Absent where there is no story.
    if LORE.get(str(iid)): kv.append(f'lore={lua(LORE[str(iid)])}')
    extra=[]
    if it.get("quality") is not None: extra.append(f'quality={int(it["quality"])}')
    if it.get("ilvl"): extra.append(f'ilvl={int(it["ilvl"])}')
    if it.get("rlvl"): extra.append(f'reqLevel={int(it["rlvl"])}')
    facts.append(f'    [{iid}]={{name={lua(it["name"])},{",".join(extra+kv)}}},')

TAG = FACTIONS[0] if len(FACTIONS)==1 else "Early"
out=os.path.join(OUT,"Data.%s.%s.1to9.generated.lua"%(CLS.title(),TAG))
open(out,"w", encoding="utf-8", newline="\n").write("""local GQ = _G.GearQuest
if not GQ then
    error("GearQuest Forever class data loaded without the main addon")
end
GQ.Data = GQ.Data or {}

-- GENERATED -- """+CLS.title()+""", """+(", ".join(FACTIONS).upper())+""", levels 1-9.
-- Levels 10 and above stay in the class hunt file. Each row carries its faction.
"""+EFFECT_SCORES_STAMP+EFFECT_SCORES_DIGEST+"""
--
-- The race filter is the class's own playable races for that faction, not the whole
-- faction: a Horde warrior can be Orc, Undead, Tauren or Troll but never a Blood Elf,
-- so Blood Elf starting quests are gated out. Quests are gated on quest_template.RequiredRaces, and
-- faction-exclusive zones are gated by name -- a vendor standing in Darnassus is
-- not race-restricted, the city is.
--
-- Spec column: GearQuest lets the player pick a spec before talents, so 1-9
-- is scored per spec (enhancement agility vs resto intellect, etc.).
--
-- row = { itemId, slot, minLevel, maxLevel, rank, spec, faction, score }
--   optional: suffix, suffixChance  (random-enchantment items -- score assumes the
--   best roll, and suffixChance is the odds of getting any roll of that suffix)

GQ.Data."""+LC+TAG+"""1to9Facts = {
"""+"\n".join(facts)+"""
}

GQ.Data."""+LC+TAG+"""1to9 = {
"""+"\n".join(rows)+"""
}
""")
print(f"{os.path.basename(out)}  {os.path.getsize(out)/1024:.0f} KB  {len(rows)} picks, {len(facts)} items")
slots=sorted({b["slot"] for _, b in bands})
print("slots:", ", ".join(slots))
