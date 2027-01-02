# Scoring Forever / Classic items

Player-edited stat weights (not built): [CURSOR-NOTE-PLAYER-WEIGHTS.md](CURSOR-NOTE-PLAYER-WEIGHTS.md).

This folder is the **authoring asset**. Players never see it. CurseForge zips
ignore `pipeline/` (`.pkgmeta`). The addon ships `GearQuest/_generated/*.lua`.

### Level 60 stat weights (26 Dec 2026)

Levels 1–59 and level 60 use two weight tables. They started as the same
numbers. A later 60 retune stays on the 60 table.

| Level on screen | Pipeline file | Google Sheet tab | Addon table |
|---|---|---|---|
| 1–59 | `pipeline/data/weights.json` | `Druid`, `Mage`, … | `GQ.ScoringWeights` |
| 60 | `pipeline/data/weights_60.json` | `Druid 60`, `Mage 60`, … | `GQ.ScoringWeights60` |

`score.py` `spec_row(cls, spec, level)` reads `weights.json` below 60 and
`weights_60.json` at 60. `weights_at_level()` copies that row. It does not
multiply a stat by level.

In the addon, `GQ:ScoringClassTable(classFile, level)` picks the table from
the level on screen. Hovering the spec name or icon beside the spec picker
calls `GQ.Compare:ShowScoringWeightTooltip`, which reads that table through
`GetEffectiveScoringRows`. At 60 the hover shows the 60 row. The hunt list,
the live item score, the enchant line, and a custom spec's empty box use
the same switch. A custom spec still starts from its base spec's row for
that level. A typed override stays the typed number.

The sheet is
[GearQuest Forever - Class Stat Weights](https://docs.google.com/spreadsheets/d/1jMC89KgzHpPZHYgcjOq6ef7lENhh8OGgypG2rC2m0Ok/edit).
Each class has two tabs. A suggestion on `Priest` is a 1–59 change. A
suggestion on `Priest 60` is a 60 change. Do not copy a 60 number onto the
1–59 row. Both tabs have one column per spec, and levels 1–9 use that spec's column. The 1–59 tab has no guide row.
The 60 tab's Level 60 guide row is the only
place the sheet stores the Wowhead Forever links.
`scripts/sync_weights_google_sheet.py` writes those links from
`pipeline/guides/forever_bis.json`. A spec with no stored page says
"No guide yet. Scored from the weights."

When Henrik accepts a 1–59 suggestion, copy it into `weights.json`. When he
accepts a 60 suggestion, copy it into `weights_60.json`. Then run
`python scripts/sync_shipped_weights.py`,
`node scripts/generate-stat-weights-lua.mjs`,
`python scripts/sync_weights_google_sheet.py CLASS`, and re-score that
class only. After `score_all.py` or a class rescore, run
`python pipeline/scripts/emit_item_stats.py`. CI
`scripts/ci/check_scoring_weights_parity.py` fails when either Lua table
drifts from its JSON file. `scripts/ci/check_level_weight_tables.py` fails
when a 1-59 hunt was scored from the 60 row, or a 60 hunt from the 1-59 row.

Do not change either weight file unless asked.

### Effects sheet — read this before a rescore

A Use, chance on hit, or when-struck line is scored only from the Google
Sheet tab `On use & hit effect items`. `python pipeline/scripts/pull_effect_scores.py`
writes the accepted rows to `pipeline/data/effect_scores.json`. `score.py`
`effect_points` returns that sheet number, or 0 when the item is not
accepted. Damage is the extra damage a second, times that spec's weapon
damage weight. A spell-cast proc uses spell power. A line with no stated
chance is two procs a minute. Highborne Research Tablet (260205) is two
procs a minute and scores at most 10 for every spec at every level. Gloves of
Holy Might (867) proc at most once a minute. At level 60 a spec whose
effect score is above 10 scores that effect at 10. Red Whelp Gloves
(7284) and Bolt's Charged Eyeball (280032) score at most 10 for every
spec at every level. Mark of the
Dragon Lord (13143) scores 0 for Protection warrior, and at most 10
for Protection paladin, Enhancement tank, and Bear. Mana Channeling
Wand (18483) scores at most 30. Helm of Fire (8348) and Mindtap
Talisman (18371) score at most 10. A full
rescore includes that file.
After a sheet change, pull, rescore every class that can wear a changed
item, then `python pipeline/scripts/emit_item_stats.py`.

When a new item is indexed and its tooltip has a Use, chance on hit, or
when-struck line, add that item to the effects list in the same pass and
score it. Run `python pipeline/scripts/build_effect_review.py`, put the
row on the sheet, accept it, pull, emit item stats, and rescore the
classes that can wear it. `score.py` writes the SHA-256 of
`effect_scores.json` beside the class JSON. `payload.py` and
`emit_early.py` refuse to emit when that stamp is missing or stale, and
they copy the digest into the catalog header. `scripts/ci/check_effect_scores.py`
fails when a Forever effect item is missing from the review list or from
the accepted scores, and when a class catalog was not scored from the
current sheet. CI and the release job both run that check.

### 3 Dec 2026 — read this before a rescore

The same rules are written again in [DATA_RULES.md](../../docs/DATA_RULES.md)
at the top. Read that block, then the function it names, then the item.

Spell hit is scored only when the item tooltip states Spell hit, or chance
to hit with spells. Most items print the unified line `Improves your chance
to hit by N%`. That line is Hit, including on a caster piece. Spell hit is
rare. Do not read a unified hit line as Spell hit.

Ranged hit is scored only when the item tooltip states chance to hit with
ranged weapons. Beast Mastery, Marksmanship, and Survival score it at that
row's Hit weight. Every other class leaves it at 0. A unified chance to hit
line stays Hit.

Hit, Spell hit, and Ranged hit stay three stored keys. The split exists so
a class that does not use Spell hit or Ranged hit does not receive Hit
score from that line. Before the split, a Spell hit line was read as
ordinary Hit, and a ranged-only hit line was read as ordinary Hit. Ordinary
Hit in the game also grants spell hit and ranged hit. Spell hit grants only
spell hit. Ranged hit grants only ranged hit. A rescore keeps `hit`,
`spellHit`, and `hitRanged` apart. Do not fold either extra key back into
Hit.

The Filter window names all three Hit. Beast Mastery and Marksmanship with
5% ordinary hit and 3% ranged-only hit see 8% Hit. A caster spec, including
Holy priest, Discipline, Restoration druid, and Restoration shaman, adds
spell-only hit into that same Hit number. Survival, paladins, Bear Tank,
Feral, Enhancement, and levels 1-9 keep ordinary Hit only. The sheet, the
spec hover, and the custom spec editor still show Spell hit and Ranged hit,
because those are the scoring weights.

`obtainable` false is `sources.json` only. The hunt leaves the addon when
`python score_all.py` finishes in `pipeline/scripts` and the catalogs are
copied. Ranks close in that pass. Lock `forever_absent.json` and run
`apply_forever_absent.py` before that command. One pass.

Closed raids are only `absentRaids`. Upper Blackrock Spire and Lower
Blackrock Spire are Blackrock Spire. For The Horde! stays. Blackrock Depths
is a dungeon. A Taste of Flame is Bael'Gar and stays. Drakefire Amulet is
General Drakkisath in Blackrock Spire and stays. The Brood of Onyxia in
Dustwallow Marsh stays. Atal'Hakkar is the Sunken Temple.

World bosses stay off the hunt lists: Azuregos, Lord Kazzak, Emeriss,
Lethon, Taerar, and Ysondre. Seal of the Damned (23025) and Warmth of
Forgiveness (23027) are the Four Horsemen chest in Naxxramas. The stored
source says Bottle of Disease in Ashenvale. Ring of the Eternal Flame
(23237) drops from Dread Creeper and stays out. Ritssyn's Ring of Chaos
(21836) and Gloves of the Immortal (21888) drop from Vekniss Soldier in
the Temple of Ahn'Qiraj and stay out. Ritssyn's Wand of Bad Mojo is
Stratholme and stays. Stillwind String (254679) is a datamined placeholder,
quality 0, with no source. It is a test item and stays out. Gilded Blademaster's
Greatsword (287648) is a test item, item level 1, with no source, and stays out.
Atiesh stays out until
Naxxramas is open. The Perfect Poison starts in
Silithus and needs Kurinnaxx and High Priest Venoxis. Fahrad's Reloading Repeater (22347) and the other five rewards stay
out. The pickup zone is not the gate. Core Marksman Rifle (18282) was
unsourced with an empty zone and still needs Molten Core. The id is the
lock. `scripts/ci/check_gear.py` fails when an id in `forever_absent.json`
`items` is a hunt.

`Classes: Druid` ends at the newline. That line wins over the set-name
fallback. Premier Dragonhide Helm (272471) is a
druid hunt. Vindicator's Belt (272404) says `Classes: Paladin`. The name
used to file it as warrior. The tooltip wins. It is a paladin hunt. A quality-4 name strips a leading `Premier ` before the
rank-title test. Knight-Champion's is Alliance. Centurion's is Horde. Side
None does not put a rank title on both factions.

When a raid opens, take only that name off `absentRaids` and put it in
`openRaids`. The script reads `absentRaids`. On 9 December 2026 that is
Barrow Deeps, Hyjal Summit, and Onyxia's Lair. The other raids stay listed.
Also delete the single ids that exist only for the raid that opened:
Quel'Serrar (18348), For All To See (18403, 18404, 18406), Onyxia Scale
Cloak (15138), and Hyjal trash (274560). Chromatic Cloak (18509) still needs the scales from Onyxia and Blackwing Lair, so it
stays. Breastplate of the Chromatic Flight (12895), Legguards of the Chromatic
Defier (12903), and Legplates of the Chromatic Defier (12945) are Jeziba's
quests. Awbee in Upper Blackrock Spire starts them after Gyth drops the
Chromatic Carapace. They stay. Wowhead still marks those three unconfirmed.
The locked source type is quest_reward, and a re-emit keeps that type. Cloudkeeper Legplates (14554) are a world drop
from elites around level 55-63, not the Silithus colossi. They stay. Titanic
Leggings (22385) are Blacksmithing 300 and Armorsmith. The pattern drops from
Crimson Gallant in Stratholme. They stay. Gill is a rare in The Drowned City.
Gill's Gills (286646) and Tidebound Dagger (286649) stay. Malleable Essence of Nature (274030) is acquired from disenchanting items from Hyjal Summit or Barrow Deeps. Every craft that requires it stays out until those raids are open, including Outlaw's Collar (279253). The Perfect
Poison stays until Ahn'Qiraj and Zul'Gurub are open. Run
`apply_forever_absent.py`, then `apply_client_missing.py --refresh` on the
new client build, then one `score_all.py`. Gear the client build does not
have stays out. New Forever loot is ingested after the name is off the list.

15 December 2026 (v1.4.9). The loot of Onyxia's Lair, Hyjal Summit, and
Barrow Deeps is indexed from the Wowhead Forever item pages, with the
DungeonJournal addon as the list of ids. Boss drops name the boss. Tier 1
is filed on the boss that drops the token, and Loren Ravenlock in Mount
Hyjal turns the token into the piece. Hands and legs have no confirmed boss
yet. The Watchers signets are Nelanna Keeneye, Friendly through Exalted.
The Watchers is Side: None, so those rings are on both faction lists.
The Premier rank-14 weapons are Sergeant Thunderhorn and Captain O'Neal.
The rank-titled Premier epic armor is a seal upgrade since v1.5.1 (below). An
exact score tie ranks the higher quality first (`rank_order` in
`score.py`), so Taldramir is above Bough of the World Tree. The client
refresh brought back twelve Forever spec copies of Feralheart and Virtuous
(226773 through 226804, 226945 through 226960). They are the same dungeon
set quest as the other spec copies and stay. No id indexed that day is on a
banned list.

18 December 2026 (v1.5.1, hotfix). Rank-titled Premier epic armor is the
blue Premier piece of that slot plus its Premier Emboldened Seal. Lady
Palanseer (Orgrimmar) and Captain Dirgehammer (Stormwind) sell both. The seal
costs honor and needs a rank: head and chest 13, shoulder and legs 12, hands
10, feet 9, wrist and waist 8. Right-click it while you have the blue piece
and the blue piece becomes the epic. `apply_pvp_seal_upgrades.py` pairs the
240 epics on material, slot, and faction and writes the vendor rows, the
rank, the seal price, the blue piece's pin, and `Data.SealUpgrades.generated.lua`.
The parchment prices the hunt at the seal (Seal costs) and shows the blue
piece as the required item on the recipe strip. The same hotfix stops
shields and held items from counting as off-hand weapons (`is_weapon_item`
in `score.py`). They had filled the 30-weapon cap, and Protection warrior
kept one main-hand weapon at 41-59. A custom spec scores tooltips with its
own weights and is named with its own name.

18 December 2026 (v1.5.3). Obtainability is the source, never the name.
Eskhandar's Pelt (18204), Left Claw (18202), and Right Claw (18203) were
stored on Lord Kazzak, Azuregos, and Magmadar, so `apply_forever_absent.py`
kept them unobtainable. Wowhead Forever lists a second dropper for each, in
a raid that is open: Chillhowl in Barrow Deeps for the pelt, Bandalar,
Summit Guardian in Hyjal Summit for the left claw, and Sylvestris Dusksong in
Hyjal Summit for the right claw. The source, zone, and instructions were
copied from a sibling drop of that boss (278607, 278210, 278219), and the
closed dropper is gone from `npc` and the alternates. The entrance pins are
the ones those siblings use. The stories in `lore.json` are keyed by item id
and still described the old bosses, so those three keys were removed. A
source that moves drops its lore in the same change. Eskhandar's Collar
(18205) is Onyxia and was already a hunt. The live right claw has no
agility, so its stats are empty and it ranks on DPS and its proc. The
Barrow Deeps and Hyjal Summit ingest of 15 December read only ids from
200000, so a classic id on those loot tables was missed. Read the boss
pages for classic ids before the next raid opens. Cleansed Vilebranch
Medallion (270275) now has the seven Saving Sharpbeak steps of its sibling,
Cleansed Vilebranch Icon (270276), and the Alliance pin at Gryphon Master
Talonaxe (Dreamer). All four rows are in `hunt_revisions.json` with a lock,
and `gear_expectations.json` keeps the pelt, the left claw, and the
Medallion's faction. The 647 audit ids marked `http 404` were asked again
on dataEnv 16. 52 return a tooltip now, most of them classic dungeon boss
drops. None were ingested. They are listed in `BACKLOG.md`.

## Philosophy: damage, then survive, then endure

Leveling BiS is not a raid spreadsheet. The model answers “what should I hunt
**now** so I kill faster, die less, and keep playing.” Weights apply in this
order of importance. Do not invert them.

1. **Damage first.** The spec primary still leads: Agility for a hunter,
   Strength for arms, spell power for a mage. A hunt that does not make you
   hit harder (or threaten harder, for a tank) is not BiS. Dual-wield rules,
   weapon style, and “does this proc even fire in this slot” stay in the
   damage layer.

2. **Survivability second.** Stamina, health, hp5, and armor matter when the
   sheet gives them a weight. The sheet number is the score. Do not multiply
   those stats by level.

3. **Endurance third.** Intellect, spirit, mana per 5, and mana matter when
   the sheet gives them a weight. They are not doubled.

The sheet number for that level is the score: `weights.json` from 1 through
59, and `weights_60.json` at 60. Hit, crit, and weapon damage are the sheet
numbers too. Do not put a hidden multiplier back.
`scripts/ci/check_no_leveling_multipliers.py` fails when one returns.

**Level 60 guardrail.** A spec with a page in `guides/forever_bis.json` keeps
the scored list. The page does not replace the band, does not reorder it,
and does not turn the first page piece into a score of 100. `score.py`
stamps `guidePlace` and `origin="guide"` on a scored row that is also on
the page, and inserts a page piece the scorer missed at the index its
score earns. The 0–100 index is `GearScoreIndex` of that pipeline score.
First on the page reads 100 only when it is also the best score in the slot.

**Only Guide Gear** is a level-60 play style and starts off. It is a
runtime filter. Off, level 60 is the scored list and a page piece is
labeled (Guide) on the hunt and (Guide #N) on the rank list. On, that
slot's hunt rows and rank list are only the page, in page order. The number
is this faction's place in that order. A piece the other faction cannot get
is left out and the numbers close up. The (Guide #N) label while the card
is off stays the page place. Weapons,
the shield and held off hand, the caster's paired off hand, and the
paper-doll upgrade list follow the same card. A slot the page leaves empty
stays the scored list, including a retribution shield when the page has no
off-hand piece. A hunter Off Hand weapon filed on the Main Hand page is
stamped on the off-hand list, with that Main Hand page place. The hunter
pages name one faction's Premier bow. Premier Grand Marshal's Bullseye
(272841) keeps the same page place as Premier High Warlord's Recurve
(272594). A faction with none of that slot's pieces, and a spec with
no page, stay on the scorer. Those specs today are Feral, Bear, Battle Mage
(frost, fire, and arcane), Shockadin, and Enhancement Tank.
Levels 1–59 always stay on the scorer.

Do not put the page order back into the stored band. That is the bug this
tree closed. The emit used to replace the level-60 rows with the page, the
paper doll treated `origin="guide"` as a curated rank, and the 0–100 index
followed the page place, so the first guide piece outranked a better scored
piece. The hunter one-hand checkboxes cached the page's hands and stayed
stuck after the card was turned off. `SetOnlyGuideGear` clears
`_slotRankCache`, `_weaponPool`, and `_weaponTrueList` before the play-style
flag changes. `WeaponStylesAvailable` appends `|guide` to the cache key
while the card is on. The warm key is `TopUpgradeCacheKey` only. Only Guide
Gear stores `slot:3:guide`. A lookup of `slot:3` while the card is on must
not count as a cold cache, or the hunt list rebuilds about once a second.
A warm that finishes and is still cold sets `_warmUnfinished` and does not
start another.

`GQ_NO_GUIDES=1` only keeps the old Classic guide files out
(`guide_override` after the Forever page stamp). It does not skip
`forever_bis.json`. Removing a hunt only hides that row. The piece stays
on the rank list and the 0–100 score does not move.

### Season 1 sells the blue Premier sets

Season 1 sells the blue Premier armor: Premier Plate, Beasthide, Chainmail,
Dreadweave, Lunarhide, and Dreamhide. Those stay. They are quality 3.
Captain Dirgehammer sells the Alliance families and Lady Palanseer the
Horde ones.

The rank-titled epics are not sold yet. `forever_absent.json`
`season1LockedEpicTitles` is the lock: `High Warlord's`, `Grand Marshal's`,
`Field Marshal's`, `Lieutenant Commander's`, `Knight-Champion's`,
`Knight-Captain's`, `Warlord's`, `Marshal's`, `General's`, `Legionnaire's`,
`Centurion's`, and `Champion's`. `Knight-Champion's` is checked as its own
title, so it is not treated as the Horde title `Champion's`.
`score.py` `season1_epic_unavailable` and `apply_forever_absent.py` drop a
quality-4 item whose name starts with one of those titles, so
`Field Marshal's Plate Helm` (16478) stays out. A Premier copy is not held
back: a name that starts with `Premier ` is a hunt (15 Dec 2026). Do not delete a title because the Wowhead page still exists. Do not
put that epic line back into a catalog, a guide page, or a
`forever_absent.json` `items` removal until a later season sells them. When
that season is live, remove the title from `season1LockedEpicTitles` and
rescore. Until then a scrape, an ingest, and a rescore keep the skip.

The same words on a quality-3 piece are the rare sets, not this lock.
They keep the classic names: Champion's, Lieutenant Commander's, Blood
Guard's, Legionnaire's, Knight-Lieutenant's, Knight-Captain's, Centurion's,
and Knight-Champion's.
They are bought with Honor. `apply_pvp_vendors.py` still knows which rank
a title is. That map must not invent a required rank on a rare set, and it
must not be used as a reason to bring the locked epics back. Warsong Gulch
leggings, Alterac insignias, tabards, mounts, and trinkets keep the classic
names and their rank when the tooltip states one. The hunt row and the
rank list label every Honor piece (PvP), at every level.
Champion's Girdle (7546), including of the Falcon, is a green world drop.
The name is not the rank set, so it is not labeled (PvP). Rune of Duty
(21567, 21568) keeps both Warsong Gulch standings and is labeled (PvP).
Relentless Raider's Seal (272062, 272060) and Darkspear Voodoo Seal
(272059, 272061) are Creeg Bothunk and Darkspear Raiders, and they are
labeled (PvP). Cowboy reported those four.

Plans are the start of a crafted hunt. **Plans: Lionheart Helm** drop from
**Ferra** in Dire Maul, not from a Lower Blackrock Spire boss. The pin is
the Dire Maul entrance in Feralas. The lock is in `hunt_revisions.json`.
**Stalwart Helm** plans drop from
**Bloodaxe Veteran** in Blackrock Spire. **Frozen Heart of the Mountain**
drops from **Mor Grayhoof**, and **Dormant Heart of the Mountain** from
**Mother Smolderweb**, both in Blackrock Spire. **Arcanite Reaper** plans
drop from **Bannok Grimaxe**. Those four pin the Blackrock Spire entrance.

### Corrections locked from player reports

`pipeline/data/hunt_revisions.json` is the list. A later scrape keeps a
locked field. Stats the client shows stay in `client_item_overrides.json`
and are not copied into that log. Rows added or kept on 26 Nov 2026:

- **Museum Keeper's Chain** (281636), **Artifact Seeker's Pendant** (277202),
  and **Antique Bulwark** (281637). Rango, in game at 50. Greater Friend of
  the Library has no Requires Level. The stored 53 was the item-level floor.
  Required level and gate stay 50. The level 20 and 40 library rewards were
  not moved.
- **Drake-scale Vest** (1677), **Gutrender** (1986), and **Onyx Shredder
  Plate** (5755). Zone locked to Stranglethorn Vale. Wowhead files Zul'Gurub.
  The droppers are Mosh'Ogg Lord, Mosh'Ogg Warmonger, and Venture Co.
  Shredder. Gutrender does not pin the Zul'Gurub door.
- **Soulsplatter Mace** (271804) and the other Magram rewards. Manuri.
  Alliance chain starts at Brutal Politics and skips Magram Alliance. Horde
  starts at Magram Alliance and skips Brutal Politics. Both continue at
  Broken Tears through Khan Jehn. Gelkis rewards split the same way. The
  mace stays on both lists. The pin is Nijel's Point, Desolace 66.4, 10.8.
- **Vanquisher's Sword** (10823). Kasku. Bring the Light is both factions.
  The Alliance lock is gone.
- **Lionheart Helm** (12640). Boss drop, Ferra, Dire Maul. Already locked.

Rows added on 10 to 16 Dec 2026 (v1.5.0):

- **Sang'thraze the Deflector** (9379). tinpppatin. `Increases your chance to parry an attack by 2% for 9 sec` is a proc. The parser had stored a permanent parry of 20, and it was rank 1 for Protection paladin at every level. A sentence with `for N sec` is not a stat (`parse_tooltip`), and the row keeps no parry.
- **Blessed Plate** (250586 to 250594). alexjustdoit on the helm, Henrik on the rest. The six-piece Holy 29 and the two-piece resistance 10 were stored on each piece, so Blessed Plate Helm beat Stalwart Helm for Shockadin. Set bonuses are scored from the set at rescore time. The same set-line stats came off Scarlet (10328 to 10333), Blackened Defias (10399 to 10403), Rotmender's (271207, 271214, 286978 to 286980), Violet Sorcerer's (273051, 286987 to 286989), and Defias Enforcer's (276741, 287019 to 287021). `parse_tooltip` cuts the tooltip at the item-set link, and `StoredFacts` fails if Blessed Plate Helm stores the set bonus again.
- **Shapeshifting Sentinel's Strides** (284403). Lipek. Sentinel Amarassan is friendly to the Alliance, so the drop is Horde only (`drop_faction.json`).
- **Furs of the Earthen Ring** (271719). DR. BRE. Earthen Echo is a Horde quest (`quest_faction.json`). The pin stays Elder Knowledge at the Excavation Site.
- **Waterlogged Burial Shroud** (274612) and **Heart of the Primeval** (274615). DR. BRE. Dungeon & Raid trash in The Drowned City, pinned at the Stranglethorn entrance. They were filed as world drops.
- **Shard of the Splithooves** (10659). agouha. The chain starts at Petty Squabbles, which Wowhead's Difficulty shows at 50. Required level 50.
- **Ebon Scimitar of Magic** (8196), **Greater Scythe of the Sorcerer** (15234), **Murphstar of the Sorcerer** (1207). sevence (Adam G). **Duskwoven Gloves of Shadow Wrath** (10062). clovie_owo. Those suffixes exist only in Forever, and neither Wowhead Classic nor Wowhead Forever lists them. Each row is the roll on the player's in-game tooltip, with no published chance. Do not invent another Forever suffix row without a player's tooltip.
- **Moonmist Mask** (278929). Lentash. The client shows 19 intellect, 27 spirit, 29 healing, and 10 damage. Wowhead says 27, 19, and 28. Pinned in `client_item_overrides.json`, not in the revision log.
- **Beastmaster's** and the other dungeon set 2 families. Claw. The classic copies (Beastmaster's Cap 22013, Mantle 22016, Pants 22017) and the Forever spec copies share names. For a set piece rewarded by An Earnest Proposition, Just Compensation, Anthion's Parting Words, or Saving the Best for Last, the one-name-per-slot key is the name plus the stats (`pick_name_key` in `payload.py`, `hunt_name_key` in `score.py`). Different stats ship both copies. Identical stats still collapse to one (the belt). The two keys must stay the same, or the scorer ranks a piece the catalog then drops. The check after a fix like this reads the emitted catalogs, not the scorer output.
- **Deathmist Bracers** (22071) and the other 71 classic dungeon set 2 copies. hannah_gbs, 22 December 2026. The Forever quests reward only the Forever copies (226907 for the bracers), with the Forever set bonuses, and Deliana and Mokvar sell those copies and no classic id. The classic ids are locked in `forever_absent.json`. `pipeline/data/dungeon_set_vendors.json` lists the 144 Forever copies, the two sellers, and the classic-to-Forever map. Robn (robngg) reported on 9 December that a completed quest marked those hunts No longer obtainable while the vendor still sells them. A reward on that list, or one that does not bind on pickup, keeps its hunt after the quest is done.

The (i) list keeps each random-enchant roll. Two greens of one item share
an entry id, so the list used to keep the first roll and drop the one the
character is wearing. `RankListSeenKey` adds the suffix. Equipped is that
worn roll. Only Guide Gear numbers the page pieces this faction can see.
The other faction's page piece does not hold a rank. With the card off,
(Guide #N) stays the Wowhead page place.

`GQ.ScoringLeveling` in `GearQuest/_generated/ScoringWeights.generated.lua`
is identity (every stat is 1). It is not applied. Hunt scoring, enchant
scoring, a custom spec's empty box, and the spec-name hover use the row
for the level on screen: `weights.json` / `GQ.ScoringWeights` from 1
through 59, and `weights_60.json` / `GQ.ScoringWeights60` at 60
(`score.py` `spec_row()`, `GQ:ScoringClassTable()`,
`GQ.Enchant:Weights`, `GQ.Custom:Weights`).
**Hovering the spec name or icon shows that same row** — the matching
Google Sheet tab. Do not multiply stamina, intellect, armor, or mana on
the hunt or on the tooltip. `GQ.StatWeights` is still the Compare.lua
reorder table; the spec tooltip does not read it. CI:
`scripts/ci/check_scoring_weights_parity.py`,
`scripts/ci/check_level_weight_tables.py`, and
`scripts/ci/check_no_leveling_multipliers.py`.

**Jackpot greens are BiS, not an average.** Rank a random-enchant on the
**best suffix it can roll** (top of that suffix’s range). Superior Shoulders
of Agility at 22 is +6–7 Agi (~9.5%). If +7 would be #1, the item **is** #1.
`suffixChance` tells the player the roll is slim; chance never buries the
hunt. Implemented in `score.py` `best_variant` (`ROLL_POLICY="bestRoll"`).

## Languages

English is the source text. `GQ.L["sentence"]` returns that sentence until a
language file has the same key. The files live in `GearQuest/Locales/`.
French, German, Spanish, Latin American Spanish, Portuguese, Russian,
Korean, Simplified Chinese, and Traditional Chinese are one LoadOnDemand
addon, **GearQuest Forever: Languages**, built by
`scripts/stage-locale-addons.py`. The main addon TOC does not load those
files. `scripts/sync-addon.ps1` and `.github/workflows/release.yml` both
run the stager. A file missing from disk is read from the local git ref
`more-locales`.

Every change that adds, removes, or rewords a player-facing sentence updates
each language file in the same pass. A new key with no translation shows
English. Do not leave a new sentence for a later language pass. A translated sentence does not keep an English word in the middle. German
keeps Hunt. French says traque. Spanish says caza, Portuguese caça, Russian
охота, Korean 사냥, Simplified Chinese 狩猎, Traditional Chinese 狩獵.
Slash commands and class file names stay English.

Item names, zones, factions, and enchant names come from the client tables
in the `*.db2.lua` and `*.names.lua` files. GearQuest prints those for the
selected language. The client item tooltip stays in the installed client's
language. Quest steps and objectives stay. Quest story paragraphs live in
`*.lore.lua`, keyed by the exact English paragraph. The old quest-id pairing
inside `*.quests.lua` is still dropped when the language addon is built.

A chain step on the parchment uses that quest's own title, the words the Forever client shows in the quest log. `GQ.Data:QuestStepTitle` asks `C_QuestLog.GetTitleForQuestID` first, then `GQ.LocaleQuestTitle[questId]` in the language file, then the English-name table. The id table is the Wowhead Forever tooltip name (`dataEnv=16`). Questie fills the name table when it has that exact English title. A Forever quest Questie does not have is taken from that tooltip, not written by hand. Wowhead's `[English]` placeholder is not a title and is not stored. Two quests that share an English name can have different client titles, so the step is looked up by id. Alliance Heart of Disruption is An Alarming Request (`Une requête alarmante`, `Eine alarmierende Bitte`) then Heart of Disruption (`Cœur de la perturbation`, `Das Herz der Störung`). The description header, the quest line, and the story paragraph use the selected language. The filter boxes are painted with `GQ.TX` when the menu opens, so a label captured before the language pack loads still translates.

When a hunt or an item is indexed or updated, that same pass fills every
locale: the name in `*.names.lua` and `*.db2.lua`, a new or changed sentence
in `*.sentences.lua` and the rules, a new or changed story paragraph in
`*.lore.lua`, and any new window sentence as a `GQ.L` key.

Do not `SetFont` player text from `GameFontHighlight`, and do not `SetFont` the path `GetFont()` returns. That path is only the roman file, so Russian, Korean, and Chinese draw as empty boxes. Use `GameFontNormal` and set the color. Parchment text drops ElvUI's outline. Russian uses `Fonts\FRIZQT___CYR.TTF`, Korean `Fonts\2002.TTF`, Simplified Chinese `Fonts\ARKai_T.ttf`, and Traditional Chinese `Fonts\bLEI00D.TTF`.

A client starts in its own language when the language addon is enabled.
An English client stays English until Settings → General → Language is
changed. The choice is `settings.locale` and applies after a reload. The
first time the client has not seen the language addon, it needs one
restart. `GQ.TClient` still follows the game client so map names match
the maps. Disable the language addon to keep GearQuest in English.

## Rules that stay unless you ask

**Do not change weights unless asked.** `pipeline/data/weights.json`,
`pipeline/data/weights_60.json`, the numbers in `score.py`
`weights_at_level()`, and
`GearQuest/_generated/ScoringWeights.generated.lua` stay as they are until
you explicitly ask for a retune. A piece ranking first because of an
existing weight is the model working.

**Level-30 Molten Core copies are not hunts.** The 96 ids in
`pipeline/data/forever_beta_copies.json` (288823 through 288925, skipping
the holes at 288895–288900 and 288912) are level-30 epic copies of the
Molten Core tier sets and raid gear. They were spawned during the level-30
beta, including from level-1 wolves, and they do not drop on live servers.
The level-60 ids are the ones that drop. A rescrape must skip that list
fully: the Forever item scrape, tooltip refresh, ingest, the new-item
scan, and scoring. Do not index them again. Do not turn one back into a
hunt because Forever still has the client row. The sets are Arcanist,
Felheart, Prophecy, Nightslayer, Cenarion, Earthfury, Giantstalker,
Lawbringer, and Might, plus the matching level-30 weapons and accessories
(Spinal Reaper, Bonereaver's Edge, Perdition's Blade, Band of Accuria, and
the rest of that id run).

**These records are never hunts.** A rescore, an ingest, a tooltip refresh,
and a new-item scan must not put one back. `eligible()` returns false, and
`scripts/ci/check_gear.py` fails if a catalog contains one. Hiding them
behind the Unsourced filter is not enough. They are not on the list at all.

- Invisible Dagger (280304) is spell 1308095, a hidden dummy aura.
- QATest +1000 Spell Dmg Ring (24358) and the 2200 Test swords (19503, 19504).
- A name that is UNUSED, (DNT), [DNT], or Placeholder, or that starts with
  Test, QA, QATest, DNT, or Restored. That includes DNT HEAD (276719),
  DNT CHEST (276721), DNT LEGS (276725), and the Restored cloth, leather,
  mail, and plate sets (281685 through 281733: helms, shoulders, chests,
  wrists, hands, belts, legs, feet, and the Restored cloak, jewelry, and
  weapons). "Restored" in the middle of a real rank name, such as
  Knight-Lieutenant's Restored Leather, is not this ban. Those classic rare
  rank titles stay out under the Season 1 rare lock instead.
- Every Rune Broker relic, for both factions. Alliance: Libram of Judgement
  (205420), Libram of Blessings (208849), Libram of Justice (208851),
  Libram of Banishment (211472). Horde: Dyadic Icon (206381), Tempest Icon
  (206382), Galvanic Icon (206386), Kajaric Icon (206387), Sulfurous Icon
  (206388), Voltaic Icon (225838). Both: Idol of Ursine Rage (206954),
  Lunar Idol (208414), Ferocious Idol (208689), Idol of the Wild (210534),
  Idol of the Raging Shambler (220915), Idol of the Huntress (227444).
  Any source whose npc is Rune Broker is the same ban, including a relic
  that is not in that id list yet. Do not faction-gate them. Do not file
  them as vendors. Do not bring them back when Wowhead stops marking them
  unconfirmed.
- The level-30 beta copies above, the ids in `forever_absent.json` (closed
  raids, world bosses, the unprefixed Season 1 epics, the classic rare rank
  titles, the Scarlet Enclave token sets, the Ahn'Qiraj signet rings, the
  Cenarion Circle badge rewards, Onyxia Scale Cloak, Quel'Serrar, the head
  turn-ins, Ashbringer, and the four Atiesh staves), and every id in
  `client_missing.json`. `apply_forever_absent.py` and
  `apply_client_missing.py` set obtainable false. A rescore still must not
  emit them if that flag was lost.

Wowhead Forever items marked Unconfirmed stay on the scored list only as
Unsourced, which starts hidden. `payload.py` and `emit_early.py` force that
source type from `env_change.json` even when `sources.json` still says boss,
quest, or vendor. Felstriker, Spellshock Leggings, and the rest of that
unconfirmed set are that case. A rescore must not show them as boss drops.
Rune Broker relics are the exception: they are not hunts at all, not even
Unsourced.

**Where to look up a weight change.** The community sheet is
[GearQuest Forever - Class Stat Weights](https://docs.google.com/spreadsheets/d/1jMC89KgzHpPZHYgcjOq6ef7lENhh8OGgypG2rC2m0Ok/edit).
Each class has two tabs: the class name for levels 1–59, and `{Class} 60`
for level 60 (`Druid` and `Druid 60`, and the same for Hunter, Mage,
Paladin, Priest, Rogue, Shaman, Warlock, and Warrior). The live grid is
the raw row from `weights.json` or `weights_60.json`. Do not pre-multiply
the leveling bonuses into it. Those cells are locked so only Henrik can
edit them. Anyone with the link can add a row under **Suggest a change**
(name, spec, stat, suggested weight, and why). Henrik's note column stays
locked. A suggestion does not change the addon. When a 1–59 suggestion is
accepted, copy it into `weights.json` and re-score that class. When a 60
suggestion is accepted, copy it into `weights_60.json` and re-score that
class. Do not retune from the sheet unless asked.

**Custom spec.** The spec menu has a divider, then any custom specs for this
class, then **+ custom stat weights**. The window sits on the log. The name
is at most 20 characters. The player picks which premade spec it is based on,
and the right side lists that spec's weights. The grey number in an empty box is the base spec's row for the level on
screen: `weights.json` from 1 through 59, and `weights_60.json` at 60.
That placeholder is the same raw grid as the premade spec weight tooltip. A typed number replaces the
grey baseline, including 0, with no extra multiplier. A typed Spell power
weight scores the Spell Power
stat only. The line "Increases damage and healing done" stays on Healing.
An empty Spell power box still counts that line's damage half as spell power,
which is how the premade list scores it.
**Save and score items!** reorders that spec's existing hunts for every level
band and saves the weights on the account (`GearQuestForeverDB.customSpecs`).
Which spec is selected stays on the character. Right-click a custom spec to
edit it. Delete removes it. The item pool, weapon style, and pins stay the
base spec's. A custom list cannot surface a piece that never ranked for that
class. Stats, weapon damage, armor class, the best suffix, Embrace of
the Viper, and Rotmender's Raiment are scored again. A proc such as
Thunderfury is not re-priced, so it ranks on the printed stats. The stat rows
live in `Data.ItemStats.generated.lua`, written by
`pipeline/scripts/emit_item_stats.py`. That file is not in
`GearQuestForever.toc`. Staging puts it in its own load-on-demand addon,
`GearQuestForever_ItemStats`, and `GQ.Data:EnsureItemStats()` loads it the
first time a custom spec is scored. The label **Healing as spell power**
is `sp_from_heal`.

While that score runs, a portrait spins on the GearQuest window only. The
shade covers the log, not the whole screen. It stays up through the
slot-by-slot list build and comes down when the hunt list is painted and
can scroll.

Simulating another class and choosing a custom spec for that class scores
after that class's hunts are indexed. **Turn off simulation** scores the
character's saved spec when that spec is custom. After a reload on a
simulated premade spec, a left click on a custom spec selects it. The
header and the spec button use the custom name.

Mage and warlock ranged damage (`dpsWeightRanged`) is **7**, the
same scale as a warrior's melee weapon. These classes cast, then wand. A
higher-DPS wand is the ranged hunt. **White Obsidian Wand** (274425) is
rank 1 ranged at 39 for mage (including Battle Mage) and warlock
because 7 × 41.47 DPS dominates the slot. Priest 1-59 Holy stays **7**
and White Obsidian stays rank 1 at 39. Shadow is **0.2** and White
Obsidian stays rank 1 at 39. Discipline is **0.1** and White Obsidian is
rank 5 at 39. Priest 60 Holy is **0.1**, so White Obsidian leaves that
list and Wand of Pale Light is rank 1. Discipline and Shadow stay **7**
at 60. Greater Magic Wand stays the client **17.5** DPS (22–41 Arcane,
+2 spell power, requires 13). Warlock school weights stay as written under
Stat weights: Affliction is shadow, Destruction is fire, Demonology is
generic spell power, and a healing-only line scores as nothing for those
three. Enhancement Tank armor stays **0.20**, with one
agility also counting as 2 armor plus dodge and crit.

**A hunt gets a coordinate when one can be found.** Quest start, dungeon or
raid entrance, named creature, vendor, or object. Shared dungeon, farm,
rare, boss, and object pins ignore the faction-zone deny. Do not invent a
pin, a zone center, or a city for a battleground vendor. An Unsourced item
has no pin until a source exists. Ruins of Lordaeron is **Undercity**
(map 1458) at 71.6, 11.4. Patch with
`python pipeline/scripts/index_coordinates.py --ids <json list>`. Do not
full-emit. `emit()` rewrites the whole coordinate file. A source `zone` is
not a pin. The log reads `Data.Coordinates.generated.lua`. A boss drop
whose zone is already a known door still has no **Show on map** until that
file has a row. On 5 Oct 2026, 25 boss drops had the dungeon and no row.
**Embrace of the Viper** (6473 Armor of the Fang, 10410 Leggings, 10411
Footpads, 10412 Belt, 10413 Gloves) now pins Wailing Caverns at The Barrens
46.0, 36.5, the same door as the other cavern hunts. The same pass pinned
Blackened Defias (Deadmines, Westfall 42.5, 71.7), Scarlet chest, legs,
wrists, Mantle of Doan, and Dog Training Gloves (Scarlet Monastery), the
four Gnomeregan boss weapons, Wind Spirit Staff and the two Agamaggan pieces
(Razorfen Kraul), Windshrieker Pauldrons (Stratholme), Emberweave Leggings
(Blackwing Lair), and Ring of Entropy (Lord Kazzak, Blasted Lands 45.3, 55.0).

**A re-score always counts set bonuses.** Embrace of the Viper,
Rotmender's Raiment, and any later `(N) Set` are part of the score for the
specs that wear them. Scoring the pieces on their own stats and skipping
`apply_embrace_package` / `apply_rotmender_package` produces the wrong list.

**Tooltip layout stays the Wowhead line order.** Slot and type are one
double line (`Feet` | `Cloth`), and so are Damage and Speed. The client set
is spliced where the Wowhead set sat. Drop Chance, Requires Level, and
Sell Price stay in the tail. If the stored tip already has `(N) Set`, do
not add the client set again. `Unique-Equipped` splits only when the next
character is not `:` or a space. Random-suffix greens keep the jackpot
tooltip. The hover background is opaque.

**A Wowhead Forever scrape also rechecks Unsourced.** See
[Scraping Wowhead Forever](#scraping-wowhead-forever).

## Embrace of the Viper (set 162)

Forever reworked this Wailing Caverns leather set. The pieces were already
in `items.json` on Classic stats, and the tooltip scrape had 404'd them, so
`forever_missing_ids()` hid every hunt. The 10 Oct 2026 dataEnv 16 tooltip
replaced the 27 Sep chest. **Armor of the Fang** (6473) is now 91 armor,
+3 Strength, +3 Intellect, +10 Spirit, required level 18, and no stamina.
Legs, feet, belt, and gloves did not change. Do not retune weights to
restore the older windows. The chest got worse, so the package stops
winning earlier.

A piece is still scored alone. After the slot lists exist,
`apply_embrace_package` compares two packages in the same point currency:
the set, and the best item already chosen for each of those slots. If the
set wins, those pieces become the hunt. Bonuses, same weights as printed
stats:

- 2 pieces: +10 Intellect
- 3 pieces: +10 Attack Power
- 4 pieces: 100 health (10 stamina) and 100 mana, once per 5 min at 25% health
- 5 pieces: Dream Venom, a 1-second melee stun. Raid stuns stay worth 0 in
  the effects sheet (bosses are immune). This stun is priced as one second of white
  melee at item level 22, because the proc does not grow with the wearer.

DPS specs only: hunter (all three), rogue (all three), enhancement, feral.
Bear, Balance, Restoration, Elemental, and Enhancement Tank are not on it.

Verified windows, both factions (10 Oct 2026, after the chest tooltip
above, with Beast Mastery and Marksmanship melee `dpsWeight` still **0.05**):

- Beast Mastery and Marksmanship: legs, feet, belt, and gloves from 18
  through about 24. **Armor of the Fang is not on the list.** The chest has
  no agility, and Dream Venom is priced at `dpsWeight` 0.05, so the stun is
  almost nothing. Do not force the chest back unless asked.
- Survival: the chest is rank 1 at 18 for both factions. Horde still has
  it at rank 1 at 19. Alliance loses it at 19. From 20 the chest is off
  both lists. The other four pieces can still carry the set.
- Combat, Assassination, Subtlety: the package still covers the early
  leather slots. Once it stops, **Blackened Defias Belt** (10402) enters
  the top 3 from 17 and is rank 1 from 22. That is the Fang chest getting
  worse, not a Defias stat change.
- Enhancement: the Fang chest is rank 1 through 22 for both factions.
  Both factions lose it at 24. At 23 it is rank 30 on Horde and rank 31
  on Alliance. Defender's Leather Pants require 25 on the client, so they
  are not the Alliance legs at 22.
- Feral: the chest is rank 1 at 18 for both factions. At 20 the v1.3.9
  percent weights drop the set share. Horde chest rank 1 is **Brawler's
  Leather Armor** (252490). **Armor of the Fang** is under a quarter of that
  score, so the chest leaves at 20. Legs stay rank 1 at 20 on agility.

Gloves (from 14) and legs (from 17) are already hunts on their own stats.
Dream Venom is priced at item level 22, not the wearer’s level, or
Enhancement keeps the chest too long. Cat and bear weapon `dpsWeight` is **4.9**. Cat is 14 times attack power 0.35. Bear attack power stays 0.18. Increased Feral Combat is 1 on cat and 0.6 on bear. The form white hit is the weapon's DPS for both forms, so bear does not price that hit at 14 times 0.18. Balance, Restoration, and levels 1–9 are unchanged.
Druid was scored again from these weights. On-hit weapon procs score in cat and bear, because those effects fire in form. The Fang stun still uses 14 plus 1 point. Do not drop that
extra point, and do not price the stun at 4.9. The 10 Oct chest no longer
pays for every slot through 23.

The 12 Nov 2026 dataEnv 16 tooltip is the score for **Whitemane's Chapeau**
(7720: 52 armor, stamina 9, intellect 10, spirit 12, healing 20, damage 7)
and **Jumanza Grips** (18083: 43 armor, stamina 10, intellect 7, mana per 5
4, healing 18, damage 6). The revive-cast line on the chapeau is not scored.
Priest, mage, warlock, druid, shaman, and paladin were scored again. Holy
paladin cloth `armorClass` 0.62 keeps both pieces off the kept list.

The list tags these rows `(Set piece)`, the same way a proc row is tagged
`(Notable)`. The drop text names the bonuses and the level window for that
class. A druid in all five pieces turns into a serpent (race colors it;
Prowl and Stealth slither). That is flavor on the description, not a stat.

Do not promote a set until the Forever bonus text is known and this package
comparison wins. A single piece is still scored on its own stats. The
package only inserts pieces at rank 1 when the bonuses pay for the slots
you give up. Do not copy a set-bonus line (`+15 Attack Power against
Humanoids`) onto the item’s own stats. `wpnSkill` is 0 on every spec, so
`+1 Daggers` does not move a rank.

**Defias Leather (161),** Deadmines. Forever stats, not the Classic row:
chest is item level 22, requires 17, 89 armor, +4 Strength, +3 Agility,
+10 Stamina. Bonuses: +5 arcane resist, +15 attack power vs humanoids, a
5% behind-only bleed, +1 daggers. Those bonuses do not carry the weak
slots. Defias stats did not change on 10 Oct 2026. For Combat, Assassination, and Subtlety, both factions: legs are a hunt at 14–16, boots at 15–16, and gloves are rank 3 at 14. The chest touches rank 2–3 at 17–19. The belt is in the top 3 from 17 and rank 1 from 22, after Fang stops paying for that slot.

**Chain of the Scarlet Crusade (163),** Scarlet Monastery mail. Bonuses:
+10 shadow resist, +30 attack power vs undead, Enraging Light (20 Holy on
melee, 60 vs undead), +1% hit at 5, and a 480 absorb at 20% health on a
4 minute cooldown at 6. Do not price that absorb as 48 permanent stamina.
Pieces that rank do it on their own stats:

- Retribution: belt 32–36, chest 34–39, legs at 39. Gauntlets are in the
  top 3 at 33–34.
- Arms and Fury: belt 32–39, chest 34–39, legs at 39. Gauntlets are in the
  top 3 around 33–34.
- Protection, paladin and warrior: boots 30–36, bracers 31–35, chest 34–39.

The list tags Defias and Scarlet rows `(Set piece)` on the classes above.

**Rotmender's Raiment (2133),** Ruins of Lordaeron cloth. Five pieces,
requires 17-19. Stats are the Forever tooltip (4 Oct 2026). The chest is
Rotmender's Garb, not Robes: +10 Intellect, healing 11 and damage 4 (10 Oct 2026; the older tip was healing 10 and damage 3). Legs, treads, gloves, and sash did not change.
Leggings are +5 Stamina and +4 mana per 5, not the old intellect and
spirit. Treads are +7 Stamina, healing 15 and damage 5. Gloves are +3
Intellect and +8 Spirit. Sash is +6 Stamina and +6 Intellect. Leggings
drop from The Abandoned, treads from Rath'mael, and the garb has no named
npc. Gloves drop from Stone Watcher. The sash drops from Shrieking Banshee.

`apply_rotmender_package` uses the item-set page. The leggings and treads
tooltips also print an older +10 Intellect at 2 pieces and 5% less threat
at 3. The set page, garb, gloves, and sash do not, so those two lines are
not scored. Bonuses:

- 2 pieces: +5 Shadow Resistance, at the resist weight
- 3 pieces: +10 Intellect
- 4 pieces: 200 mana when mana falls below 15%, once per 5 min. Priced
  like Embrace's 100 mana (the amount, not a permanent aura). The doubled
  restore in Haunted and Wasteland is not in the score
- 5 pieces: a chance to heal 40 every 3 sec for 15 sec. The chance is not
  stated, so one proc is priced as 200 health (20 stamina), not as +200
  healing power

Healer specs only: priest Holy and Discipline, druid Restoration, paladin
Holy, shaman Restoration. A piece is still scored alone. The package
promotes a 4- or 5-piece set only when the bonuses pay for the slots you
give up. Checked 4 Oct 2026, both factions:

- Holy and Discipline: at 18 the chest, sash, gloves, and leggings. At 19
  all five. From 20 the leggings fall off. Chest, sash, and gloves stay
  through 21. The treads stay in the top 3 into the high 20s.
- Restoration druid: all five at 19. On Horde the sash and gloves leave after 19. The chest stays in the top 3 through 21. Treads stay through about 29.
- Restoration shaman: all five at 19. Treads stay through about 29.
- Holy paladin: the treads are rank 6–7 at 17–28. **Acolyte's Boots** (250506), **Wisdom's Leather Boots** (252444), and **Stormrider's Leather Boots** (252443) outrank them. The treads' own stats did not change. The other four do not beat mail and plate.

Smaller sets left on their own stats until the same check: Stormshroud
(rogue energy, about 50), Black Dragon Mail (1% hit at 2 pieces, 2% melee
crit at 3, about 53), Ironfeather (2 pieces, +20 spell power, about 49),
Green Dragon Mail (mana regen, about 47), Imperial Plate (defense, hit,
strength, about 47). Level-60 dungeon sets stay unscored for bonuses.

Set tooltips follow the Wowhead block: the set name and `(0/N)`, one line
per piece, then one line per bonus such as `(2) Set : +10 Intellect.`
The `+N` stays on that bonus line.


**Healing Done is a healer stat.** Holy paladin, Restoration druid, Restoration
shaman, and Holy or Discipline priest score it. Every other spec, including
Elemental, Balance, and Shadow, scores **+Damage Done** as spell power (one
point equals one point of generic spell power) and ignores Healing Done.
School-only damage stays on that school’s weight (Elemental nature is 0.8,
because frost and fire still exist in the kit). Do not add Damage Done and
Healing Done together, and do not count Damage Done twice.

**Three.** Top 3 unique names per slot. There is no notable shelf. A proc, a
jackpot, or a spell-power piece on a physical spec takes whatever rank its
score earns, including rank 4 and later on the rank list. The hunt list
still shows three.

**A lower level stays while it is still a hunt.** Item level is not a reason to drop a piece when the next band is built. After the top 8 names, anything that still scores at least a quarter of the best piece in that slot is kept (`VIABLE_SHARE` in `score.py`). The three alternates per source do not push it off, and a source that already has three scored pieces does not append a weaker one past them. Heavy Woolen Pants (4316, item level 22, +6 spirit and +3 spell damage and healing) are the case: they used to vanish at 22 because newer profession pieces filled those slots, while the pants were still a real upgrade. Once the character is past the item's item level, the piece also has to sit inside the top 30 of that band (`VIABLE_LATER`). A piece whose item level is the level being scored can still fill out to 40 (`VIABLE_KEEP`). Weapons stay on their own cap of 30. Under a quarter of the best, or past that depth, the piece leaves. Do not bring it back by retuning weights.

On a warlock that means: Affliction keeps the pants through 29 for both factions. They are off at 30. Demonology keeps them through 26. Destruction keeps them through 24. They are off every warlock list at 50. `scripts/ci/gear_expectations.json` locks those levels. A new item, or a fresh import of an old one, is scored through the later levels in the same pass. Look at the band after its item level before calling the import done.

**Warrior Protection is physical.** No spell power / healing weight. A glove
with +SP and +healing (Silvered Gauntlets) ranks on the stamina, armor, and
defense it actually has. Paladin Protection still scores holy/spell threat;
Ret and Enhance stay hybrids.

**Wolfsbane (267369)** is the Horde paladin two-hander from the Diplomatic Incident chain (Danitha Morr, Bandarion Keep, Tirisfal). The quest can be finished at level 20. Wowhead has no Requires Level; the stored level 26 was inferred from item level 31. `client_item_overrides.json` pins required level 20 and Classes: Paladin, so Alliance and other classes do not get it. 25.59 weapon damage is why it is rank 1 for Horde Retribution at 20.

**Enhancement intellect is 0.75.** Mental Quickness is 100% of intellect as attack power (it was 150%). The scorer does not convert intellect into attack power, and it does not multiply intellect. The spec weight tooltip shows **0.75**. `Enchant.lua` and custom hunt rescoring use that same sheet number. Strength stays **1.1**, agility **0.65** (17 Nov 2026 retune from agility 1.0 and intellect 0.7), attack power **0.55**, spell power **0.2**, healing **0.05**, spell power from a healing line **0.2**, weapon damage **7.7**. Do not put intellect back above strength. Enhancement Tank stays stamina-first, and its intellect is the sheet number too.

**Shaman Enhancement Tank is a hybrid**, like paladin Protection: 1h + shield,
stamina / armor / defense first, then Rockbiter melee threat, then Earth Shock /
Lightning Shield spell threat. Not dual-wield (Forever has no shaman DW).
`enhancement_tank` in `weights.json`. No combat log sim — EP only. Do not
retune tankier vs threatier unless asked.

Armor weight is **0.20**. A mail shaman has no plate multiplier, so the armor on the piece is a large part of staying alive while questing. One agility is also **2 armor**, **1% dodge per 20**, and **1% crit per 20**. That is added on top of the listed agility weight, using the sheet armor weight. Do not multiply stamina or armor by level.

**Mage Battle Mage is a caster who swings.** Three specs, same pillars as every
other class: damage, then survivability, then endurance. Stamina is only a
step above frost (`0.15` vs `0.1`) because the build is usually behind a tank.
`battlemage_frost` is the one scored as the hunt; fire and arcane are the same
skeleton with that school in front.

- Damage is frost / fire / arcane spell power, plus a small weapon DPS weight
  (`0.35`, so a swing is real and still loses to spell power).
- **Coldflame Saber** (276631) is mage-only. The hover is the 14 Oct 2026
  dataEnv 16 page: 17–32 damage, 12.25 DPS, +7 Intellect, Durability 90,
  Classes: Mage, requires level 21, and `Equip: Increases damage and healing
  done by magical spells and effects by up to 32.` That sentence is stored as
  heal 32 and damageDone 32, never as two green `+32 Spell Power` /
  `+32 Healing Done` lines. The page says `Equip: Melee attacks deal 98
  additional Fire damage against Frozen targets.` Pinned in
  `client_item_overrides.json`. The 22 Sep nether tip (25–48 damage, 18.25
  DPS, no spell bonus) was the stale one. Do not sync an older cached tip
  back over it.
- The 98 Fire line is every swing while Frozen, priced at 25% of swings for
  frost battle mage and 15% for fire and arcane (`FROZEN_MELEE_UPTIME`).
  Retune if a melee hit breaks the freeze.
- **Blade of Silverlaine** (273637) is the sword Imbue Blade consumes. The
  hover is the 14 Oct 2026 dataEnv 16 page: 17–33 damage, 10.87 DPS, +6
  Shadow Resistance, Durability 80, requires level 21, and `Equip: Increases
  damage and healing done by magical spells and effects by up to 28.` That
  sentence is stored as spell power 28 and healing 28. Do not print two green
  `+28 Spell Power` and `+28 Healing Done` lines. It is not mage-locked.
  Dropped by Baron Silverlaine.
- The log shows the imbued saber. Intellect, spell power, and healing stay
  the normal colors. Only the effect the scroll adds is grey (98 Fire vs
  Frozen). Do not print that effect a second time. Under it:
  `Use: Combine the Blade of Silverlaine and Imbue Blade.`
  Same shape for any later imbue: `Use: Combine the <base weapon> and <scroll>.`
  Register the pair in `CLIENT_IMBUE` (`GearQuest/Data.lua`) and as
  `imbueBase` / `imbueScroll` on the client override. Hovering the grey
  effect still names the scroll.

These rules apply to **every class**. Re-score **one class at a time** after
a rule change. Do not `reemit_all.py` from stale JSON. After a tip sync or
rule change, run `python pipeline/scripts/rescore_hunter_shaman.py` (all nine
despite the name; `GQ_NO_GUIDES=1` keeps the old Classic guide files out and
still applies `guides/forever_bis.json`). Pass a class name to do one.

**Class lock is the tooltip line `Classes:`.** `allowClass` `-1` does not open
the piece, and the armor type does not either. Premier Dragonhide Helm (272471)
says `Classes: Druid`. It is a druid hunt. Leather does not put it on a hunter
list, and the same line locks every other class the same way. A class name at
the end of the line counts. The next character is a newline. `Classes: Druid`
is Druid only. A comma or a space separates names, so `Classes: Warrior, Paladin`
is both, and the last name still counts when the line ends. `score.py` reads
that line into `TIP_CLASS_LOCK`. `family_class_lock` still locks a classic set
name when Forever omits the line. Deathmist is warlock, Virtuous is priest, at
item level 50 and above. Names only gate class. Stats always come from the
Forever tip. `scripts/ci/check_gear.py` fails when a catalog lists a piece
whose tooltip names another class. CI runs that inside **Gear lists** on every
push and pull request. The release job runs `check_gear.py --class-locks-only`
before the zip. A failure uploads nothing.

## Item facts come from Wowhead Forever hunt tips

Ingest **never overwrites** an id that already exists in `items.json`. Classic
pieces that Forever remade (Serpent's Shoulders +9 Agi vs live +5, Marshal's
Chain Legguards +34 Agi and no AP, Jouster's Crest 1051+50 armor) keep stale
stats until you sync.

Scoring reads `items.json`. `foreverAudit.tip` is still stored for class
gates and the random-suffix score. The hunt hover uses the client item
tooltip. GearQuest adds the recommended enchantment, the rank line, and the
score after it. A random-suffix green uses that same client tooltip, which
is the base piece, and one line under it names the jackpot suffix and the
chance. That line wraps, so a long range does not widen the tooltip. Do not
paint the stored Wowhead tip on the hover when the client has the item. If the client has no such item, the hover shows that stored
tip, and two red lines under it read `Wowhead Forever lists this item.`
and `This game client does not have it yet.` The hunt description says
the same sentence in one line. A hover that is still waiting on the client
says it is retrieving the item. That wait is not the fallback.
An imbued weapon greys the scroll effect when that line is on the tooltip. The parchment adds `Use: Combine the <base> and <scroll>.` The Wowhead fallback adds that combine line too.

**A tip sync that only walks the Forever index is not a tip sync.** Classic
hunt ids (Ghostly Mantle **3324**, Slime-encrusted Pads **6461**) are not in
`index.json`. `refresh_forever_tips.py` must take every hunt id from the
generated class files **and** the Forever index. Skipping an id because it
is below 200000 leaves the old rebuild hover (`+3 Damage Done` / `+9 Healing
Done` instead of the Equip sentence). Do not run `sync_forever_item_stats.py`
to invent green `+N Damage Done` lines from a rebuild string.

`emit_forever_audit.py` `keep_rebuilt_tip` copies the previous audit line for
a random enchant and Greater Magic Wand **11288**. That stored line is what
the score uses for the jackpot roll. The hover is the client tooltip. A
random enchant adds the suffix line under it. Greater Magic Wand stays the
client **17.5** DPS. A quality-2 world drop is not a reason to keep the old
line on the hover.
Heavy Shortbow was still showing classic 17–33 (10.00 DPS) after Forever
had moved it to 10–20 (6.00 DPS). Daryl's Hunting Rifle **2904** is the
Forever gun: 11–21, 6.40 DPS. The classic 18–35 (10.60 DPS) line is a
different item (Blackrock Mace **1296**).

```powershell
python pipeline/scripts/refresh_forever_tips.py
python pipeline/scripts/emit_forever_audit.py
python pipeline/scripts/rescore_hunter_shaman.py
python pipeline/scripts/index_coordinates.py
.\scripts\sync-addon.ps1
```

`index_coordinates.py` is part of the scrape, not a later backfill. A new
hunt id is not finished until that script has stored the full coordinate
list for the item. An existing item is re-indexed only when its places
changed: new droppers, new sellers, a source that was empty, or a quest,
door, or object pin that moved. A stat change, a tooltip rewrite, or a
rename leaves the stored coordinates as they are. When coordinates are
indexed, that is every published camp the pattern under **Map tracking**
keeps, not one pin taken from the page. `NearestCoordinateSpot` then offers
the closest of those spots to wherever the player is standing.

A new hunt also matches the description the other hunts of that source already use. A quest reward from a chain lists every Wowhead series step from the first quest through the quest that rewards the item, then `This quest can be picked up at level N.` The next line is `Recommended to pick this quest up at level M.` M is the item level minus 4, the same wait as Manageable Quests, and it stops at 60. When that quest cannot be picked up until a higher level, M is that pickup level. A missing item level skips that line. A single quest has the pickup line and no step list. A vendor names the seller on the pin, the coin price, and any reputation or honor sentence after the first period. A boss drop and dungeon trash pin the entrance, and a dungeon with an attunement gets the access line. Those two sources also say `Recommended dungeon entry at level N.` N is the item level minus 4, and it stops at 60. A world drop names the creature and the camp. An empty source stays Unsourced. Do not invent a pin, a price, or a chain step.

`sync_forever_item_stats.py` dry-run first. `--apply` only when the parse of
known items is sane (Imperial Plate Helm **18/17** Str/Sta, not 38 from the
set bonus; Lionheart **+20 Hit**; Jouster's Crest **1101** armor).

### Client tooltip wins when Wowhead disagrees

A nether tip is not automatically the Forever client. Do not `--apply` a bulk
tip refresh over an id the client has already contradicted.

Pinned in `pipeline/data/client_item_overrides.json`. `sync_forever_item_stats.py`
and `ingest_forever_wowhead.py` skip these ids. `emit_forever_audit.py` paints
the client tip.

| Item | Wowhead nether | Forever client (22 Sep 2026) |
|------|----------------|------------------------------|
| Coldflame Saber (276631) | 25–48 damage, 18.25 DPS, +7 Int, no spell power, rlvl stored as 24 | 17–32 damage, 12.2 DPS, +7 Int, +32 spell power and healing, 98 Fire vs Frozen, requires 21, Classes: Mage. **30 Sep 2026:** Wowhead now serves the same numbers and prints `Equip: Increases damage and healing done by magical spells and effects by up to 32.` The hover uses that sentence. The hand-written `+32 Spell Power` / `+32 Healing Done` lines were wrong and are gone. |
| Blade of Silverlaine (273637) | 26–50 damage, 16.52 DPS, +6 Shadow Resistance, no spell power | 17–33 damage, 10.87 DPS, +6 Shadow Resistance, Equip spell bonus 28, requires 21. **14 Oct 2026:** the hover is that Equip line. The hand-written `+28 Spell Power` / `+28 Healing Done` lines were wrong and are gone. |

Coldflame is mage-only. After the client stats, it is the mage main hand from
21 until the level-60 raid staves, and it leaves rogue, warrior, and paladin
lists. Silverlaine is not mage-locked; +28 spell power puts it on paladin Holy
and warlock main hands at 21.

**Imbue tooltip.** Printed stats stay the normal colors. Only the effect the
scroll adds is grey. Do not repeat that Equip line from `entry.proc`. Under it:

`Use: Combine the <base weapon> and <scroll>.`

Coldflame: `Use: Combine the Blade of Silverlaine and Imbue Blade.` Register
the next pair in `CLIENT_IMBUE` (`GearQuest/Data.lua`) and as `imbueBase` /
`imbueScroll` on the override. Hovering the grey effect still names the scroll.

**22 Sep index: 3,634.** One new piece ingested: Shapeshifting Sentinel's
Strides (284403), leather feet, level 24, 70 armor, +8 Agility, +16 Attack
Power. Rank 1 feet at 24 for hunter, rogue, feral, and enhancement. Still no
tooltip: Death Prophet Spine (274158), Corsepickers (282012), Slimy Sword
(284702).

**Login chat** is the two welcome lines only. Ring and specialization notices
print when the character crosses that level, then never again on `/reload`.

### Merchant's Favor camps

A lot of the crafted BiS (Brawler's leather, Trapper's leather, Veteran's silvered
mail, Shining / Flame cloth, the enchanting staves and off-hands, the engineering
goggles and belts) is bought as a recipe for Merchant's Favor, then crafted.

| | Horde | Alliance |
|---|---|---|
| Camp | Durotar Supply and Logistics, northwest of the Crossroads in The Barrens | Azeroth Commerce Authority, Three Corners in Redridge Mountains |
| Leatherworking | Pawani | Daniel Stitchsong |
| Blacksmithing | Gor'mak | Stondry Darkhammer |
| Tailoring | Jim'bek | Mivin Shadowweave |
| Enchanting | Beneris | Alynsia |
| Engineering | Fizzlefuse | Fritz Fizzle |

Alchemy (Horde: Apothecary Durelle, Alliance: Nina Surefire) and cooking
(Horde: Aza'bek, Alliance: Kalsey Sanden) stand in the same camps. They do not
make worn gear, so those recipes are not hunt text.

`camp_profession()` returns None. A crafted name is not a seller. Forever's profession row has to name the vendor. Matching "Veteran's", or any name on the old OUTPUTS / SET_PREFIX catalog, pinned the Redridge and Barrens stalls onto plans those NPCs do not sell. The finished piece stays `profession`, so both factions keep it and a worn piece still has a score. The plan page's seller or dropper is the next sentence. Do not set `zone` to The Barrens or `npc` to one stall when the other faction sells the same pattern: that Horde zone removed the hunt from Alliance and the worn piece scored 0. Do not put Veteran's Chain Helm (250498), the silvered set, Edge of Winter (17704), Iron Morningstar (250606), or Enriched Thorium Helm (250597) back on Stondry or Gor'mak unless someone standing at that stall confirms that exact plan. The pieces Pawani and Daniel Stitchsong both sell, including Brawler's Leather Hood, name both camps and store no zone. A recipe whose Forever row names a trainer stays `Crafted with {Profession}.` Eighteen belts and slippers name a trainer and have no stored pin. Do not invent those coordinates. A city-trainer pin is only for a recipe whose `src` has `trainer` and no named `fv` (`generic_trainer_allowed` in `enrich_coordinates.py`). Green Iron Helm (3836) still points at Stormwind and Orgrimmar. `held_unsourced_ids()` keeps Idol of the Heckler (213594) and, when the file exists, every id in `pipeline/data/forever_wowhead/held_unsourced_crafts.json`. The camp vendor table above is the old catalog. It is not a source.

27 Nov 2026. The paragraph above is an unread pattern page. Once the Forever page names a seller or a dropper, the hunt uses that source. A pattern both camps sell is a vendor hunt. `sourceType` is `vendor`, `profession` is set, and `zone` and `npc` stay empty so The Barrens does not hide Alliance. The sentence names both stalls. Reputation comes from that pattern's Forever tooltip and is stored as `reqRep` on the crafted item. Do not copy one recipe's standing onto the rest of a vendor. Formula: Idol of the Dream says `Requires Honored with this faction` and does not name the faction. Alynsia is Azeroth Commerce Authority and Beneris is Durotar Supply and Logistics. The crafted idol stores both Honored rows, and `hunt_revisions.json` locks them, because a tooltip refresh would otherwise clear a standing the formula does not name. Each faction sees its own standing. A pattern that drops keeps the drop (`raid_trash`, `boss_drop`, or `world_drop`) and sets `profession`. The instruction starts with `Drops from `, and the log says the profession pattern drops from that creature. Living Crown (252561) is Leatherworking 300. Pattern 252891 drops from Warpwood Treant in Dire Maul. Black Dragonscale Helm (252605) is Leatherworking 300. Pattern 252939 drops from Blackhand Assassin in Blackrock Spire, 123 of 1290, hostile to both factions. The pin is the Blackrock Spire entrance. A recipe that needs Zandalar Tribe, or a seller in the Temple of Ahn'Qiraj, stays unobtainable. That is Rin'wosho's fourteen pieces, plus Obsidian Mail Tunic (22191) and Jagged Obsidian Shield (22198).

The coordinate for a camp recipe Forever actually names is that vendor, not a capital-city trainer. Horde is The Barrens (map 1413), northwest of the Crossroads. Alliance is Redridge Mountains (map 1433), at Three Corners. The note is `(vendor that sells the recipe)`. One pin per faction. Trainer recipes (linen, mageweave, mithril, scorpid, and the rest) stay on the short profession line.

| Profession | Horde | Alliance |
|---|---|---|
| Leatherworking | Pawani, 49.6, 29.6 | Daniel Stitchsong, 10.0, 72.4 |
| Blacksmithing | Gor'mak, 49.8, 29.6 | Stondry Darkhammer, 10.4, 74.4 |
| Tailoring | Jim'bek, 49.6, 29.4 | Mivin Shadowweave, 10.0, 72.2 |
| Enchanting | Beneris, 49.6, 29.8 | Alynsia, 11.2, 71.4 |
| Engineering | Fizzlefuse, 49.8, 29.6 | Fritz Fizzle, 10.4, 74.2 |

`camp_pins()` in `commerce_camps.py` is the test: the hunt sentence names the camp. A dye word is not enough (Black Mageweave and Golden Scale are trainer crafts). `index_coordinates.py` writes these pins. `enrich_coordinates.py` must not replace them with Stormwind or Orgrimmar.

Black Mageweave Shoulders (10027) are the exception that does have a trainer pin, and it is not the capital. Spell 12074 is taught by Daryl Stack (Hillsbrad Foothills 63.4, 20.8, Horde), Meilosh (Felwood 65.2, 1.5), and Timothy Worthington (Dustwallow Marsh 66.2, 51.6, Alliance). `lock.pin` in `hunt_revisions.json` keeps that row, and `index_item_ids` skips an id that has `lock.pin`. Do not point 10027 at Stormwind or Orgrimmar. The other mageweave pieces stay on those city trainers.

Bloodmaster's Ring (275043), Bloodsport Band (275044), and Ogre Horn Ring (275045) are Horde. Quest 95063 is Side: Horde. Required level stays 40. The pin is Clugfist in Riverglades (64.4, 14.8), where quest 94668 starts, not Jezap at the turn-in. The chain is 94668, 94669, 94670, 94739, 94962, 94964, 94733, 94734, 94737, 94965, 95063. Do not open them to Alliance because the item page omits a side.

Maw of Min'loth (274608) drops from Min'loth the Serpent. The zone is The Drowned City. Wowhead publishes no personal coordinates, so the pin is the dungeon entrance in Stranglethorn Vale (21.0, 27.7). The life-steal line stays unread.

Index listview rows are not item facts. Veldt is not item facts. A client
tooltip overrides a Forever tip only when it is pinned above. Otherwise the
client tooltip is the fallback when Forever has **no** tip.

### Tip parser pitfalls (nether text is mashed)

Wowhead Forever tips often have no spaces (`1051 Armor17 Block+9 Stamina+50 Bonus ArmorDurability`).

| Trap | Wrong | Right |
|------|--------|--------|
| Set listing / `(N) Set:` bonuses | Imperial Plate Helm 18+20 Str = 38 | `body_only()` cuts at the set header |
| `Restores +4 mana per 5` | miss mp5 | `Restores \+?N mana per 5` |
| `+N Bonus Armor` | 185 Feralheart, or **50** on a 1051 shield | base armor + bonus (185+140=325, 1051+50=1101) |
| `(\d+) Armor\b` | skips `1051 Armor17` (`1` is `\w`, no boundary) | no `\b`; do not take the Bonus Armor digit as base |
| `+20 Hit+28 Crit`, `+9 Defense+60`, `+6 DodgeClasses` | rating dropped | lookahead `+` / `Durability` / `Classes` |
| `re.I` + `(?![a-z])` | `HitDurability` fails (`D` matches `[a-z]`) | do not use case-insensitive letter lookahead |
| Listview armor vs tooltip | PvP 168 vs 128 | trust the hunt tip + bonus armor |
| `+N Damage Done` | ignored | store `damageDone`; `forever_stats()` folds it into SP |

Index listview rows are not item facts. Veldt is not item facts. Unless an id is pinned above, the client tooltip is the fallback only when Forever has **no** tip.

## Hunt tooltip (addon)

Players should see the Wowhead Forever tip, not the client's stale Equip
paragraph.

- **Quality** on the hunt line is the loaded client quality first
  (`GetItemQualityForDisplay` asks `GetKnownItemQuality`, then the Forever
  audit, then the fact). Sprightring Helm stayed blue on the list while its
  tooltip was already green, because the stored record was still rare and
  that record was painted first. Do not paint a stale stored quality over a
  loaded client item. When the client has not cached the item, the Forever
  audit still wins over a stale `items.json` quality. Reinforced Woolen
  Shoulders is **green** on that audit, even if `items.json` still says
  quality 1.
- **Layout:** slot on the left, armor type on the right (`Shoulder | Leather`).
  Same for `Damage | Speed`.
- **Sets:** Wowhead order. Stats, durability, required level, then the set
  name with `(0/N)`, one line per piece, then one line per bonus:
  `(2) Set : +10 Intellect.` Do not tear `+N` onto the next line. The old
  hand-written Viper tip (`Embrace of the Viper(2) Set:` above the level
  requirement) was that bug. `FormatAuditTip` keeps the bonus on the set
  line. A stored tip with real newlines from the nether HTML is the source.
  Client set-bonus overlay only when the bonuses are usable
  (`GetClientSetBlock` / `ApplyClientSetBlock`).
- **No Forever tip** goes to `ShowClientItemTooltip` (`SetItemByID`), then
  `AppendScoredStatLines` from `GQ.Data.scoredStats` for any of armor, str,
  agi, sta, int, spi, sp, heal, ap still missing from that tip. The same
  lines are added to the fact fallback. **Belt of the Stars** (7107) has no
  Forever tip: 117 armor, +6 Strength, +6 Stamina.
  `Data.ScoredStats.generated.lua` must start with `local _, GQ = ...`
  (`GQ` is the addon table, not a global). It loads after ForeverAudit.
- A green random enchant completes on the **full name**, not the base item
  id. `EntrySuffixMatchesLink` compares that name (case-insensitive).
  `of the Bear` is not `of the Falcon`. An exact suffix id is only the
  fallback when the name is not ready. Do not treat a higher suffix id as
  this hunt. `ownedAtLogin` stores the lowercased full name when the link
  contains ` of `, otherwise the item id.
- Keep the Equip sentence `Increases damage and healing done by magical
  spells and effects by up to N`. Store it as healing N and damage done N.
  Do not store that sentence as generic spell power. Premade scoring folds
  damage done into spell power, and a healer also scores the healing half.
  A typed Spell power weight on a custom spec does not. An empty Spell
  power box still folds the damage half, matching the premade list. A green
  `+N Spell Power` line is generic spell power only. Greater Magic Wand
  (11288) is the `+2 Spell Power` line and is not a hunt row. A party line
  (`of all party members`) is not personal spell power. Set bonuses start
  with `(N) Set`, not `Equip:`, and stay on the set block.
  **Stormrider's Leather Pants** (252502) says up to 10 and is stored as
  healing 10 and damage done 10. Elemental Horde, legs, 25–28, stays rank
  3 at 18.22. Restoration Shaman and Restoration Druid list it at 25–28,
  legs, rank 13, score 24.42. Holy Paladin lists it at 25–27, legs, rank
  14, score 35.55. **Totemic Leather Pants** (252446) is the same sentence
  at 7. Blade of Silverlaine and Coldflame Saber stay pinned.

## GearQuest score (tooltip display)

Armor, shields, and every other single slot keep one band: the band that contains this level and starts latest (`SelectActiveBand`). Inside that band the stored `curatedRank` is the order. A set piece can stay rank 1 with a lower raw score. Do not merge overlapping bands on those slots, and do not sort them by which band starts later. Checked across all nine classes, levels 1–60, on 15 Nov 2026: the band on screen never hid a higher score from an overlapping band. The weapons list is the exception, because it joins two slots.

Weapon rank is `WeaponCompareScore`, highest first. `CollectWeaponPool` and `GetSlotRankList` when `handKind` is `"both"` use that order. Do not sort that merge by `minLevel` or by `curatedRank`. The main hand and the off hand are filtered to their own bands first, so a shorter off-hand band does not drop the two-handers, and then the join is by score. Beast Mastery Horde at 44 keeps the off hand on 44–44 and the two-handers on 43–46. Eyegouger (9480) scores 25.09 and is rank #1. Nordic Longshank scores 10.97 and stays down the list. A band that starts one level later must not put those one-handers at #1 through #21.

`DisplayedWeaponScore` is the same number the rank uses, so rank #1 reads **100**. On a priest, mage, warlock, non-feral druid, or elemental or restoration shaman, a one-hander includes the best off hand (`CasterBisOffHand`, highest score in that band). A two-hander stays the piece alone. A shield stays on the off-hand scale. Crest of Darkshire scores about 286 and Blade of Silverlaine about 26, so a shared scale turned that rank #1 sword into a 9. The arrow and the score bar still use the loadout scale (`BestWeaponLoadoutScore`): a two-hander against the main hand plus the off hand, shield included. Do not retune weights to force this. The index matches the rank because both read the comparison score. The weapon filter still does not renumber.

The number on a tooltip is a display index only. Do not write the index back onto a pick.

A bag hover must not rebuild a slot it already scored, and it must not call
`GetItemInfo` for an item the client has not already cached. Doing that for
every piece in the slot is what dropped FPS on a bag hover. While item
priming is suppressed, `IsItemDataCached` returns false instead of calling
`GetItemInfo`. `GetEquipSlot` and `GetItemArmorSubclass` return before
`GetItemInfo` when the item is not already cached. `GetSlotRankList` is
cached per slot. `GearScoreContext` keeps every slot scored for this level,
spec, class, faction, and equipped gear, so leaving a slot and coming back
does not scan it again. The context remembers what is equipped, so the
arrow updates when gear changes. Required level on that list is the stored
fact, not a client item query. The first hover of a slot does the scan
once. The line the player sees does not change. The obtain toast does not
use this scan. It compares the item id in the bags to the hunt on the list.

`GearScoreIndex` maps that slot's comparison scores onto **0..100**. The best
score in that comparison is **100**. The worst is **0**. One score in
the slot is **100**. A Wowhead page piece uses that same scale. First on the page does not read 100 unless it is also the best score. Only Guide Gear only hides the other rows. The displayed index is clamped and rounded. The scale
is the live level's rank list (`GetSlotRankList`) and the
equipped piece's score on that same scale (so a worn piece that has aged out of the band
still sits on the same line). There is no notable shelf, and notables are
not part of the scale. Rank text is that piece's place on the list
this character can see: **Rank #N for your level**. A piece the other
faction cannot get is omitted and the numbers close up. Rank #N is only said when the piece is on the list for this level.

The line is inside the item tooltip, after the stats, before any addon
source line. `AppendGearScoreLine` runs before `Show()`, so the dark
backdrop grows to include it. It is not a second tooltip. It is not drawn
on hunt-list rows. It is drawn on:

- the hunt hover
- each line of the (i) slot-rank tooltip (`GearScoreTrail`)
- the character panel, including the upgrade hover (above **World drop**
  and **Left-click to see more details.**)
- chat links and quest-log items (`GameTooltip` and `ItemRefTooltip`,
  plus `TooltipDataProcessor` for items)

Bags, quivers, and ammo are skipped. **General → GearQuest score on
tooltips** is on unless `settings.showGearScore` is false. Off hides the
line on item tooltips and the (i) list. The hunt order does not change.

**Hunts → Recommended gear enchantment** (`settings.showGearEnchant`) is
off until the player turns it on. The checkbox reads **Recommended gear
enchantment**. The hint is **Enable the recommended enchantment line on
gear tooltips**. The gear tooltip then adds one line immediately above the
rank line, including while the score line is off and while simulation is
on. Simulation still replaces the rank line with **Turn off simulation
mode to see your GearQuest Score for this item.** The enchant line uses
the class and spec on screen. Only the words **Recommended enchantment**
are yellow. The rest is white: the formula name, then the effect. A score
of zero draws nothing.

The formula is the best one this level can reach for the spec on screen.
Enchanting formulas, armor kits, and scopes are for every character. You
take a piece to an enchanter. Anyone can apply a bought armor kit or a
scope. The level decides how high a formula is in reach: under 10 the cap
is 75, under 20 it is 150, under 35 it is 225, and after that it is 300.
A formula stored above 300 counts as 300. A kit or a scope also keeps its
own required level, and a kit keeps the minimum item level on its Use
line. An unknown item level leaves those kits off. Wowhead Forever does
not list a tailoring embroidery, an enchanter-only ring enchant, or any
other worn effect that says only one profession can wear it. A formula's
**Requires Enchanting** line is the recipe, not a wearer lock. Necklace
formulas are for everyone. Until a spell says only one profession can
wear it, nothing is hidden for lack of a profession.

Armor on an enchant counts for a tank only: warrior Protection, paladin
Protection, druid Bear, and shaman Enhancement Tank. Every other spec
scores the enchant's other stats and ignores its armor. Hunt scores are
unchanged. Flat stats use the same sheet weights as the hunt. A weapon proc is a judgment of what the
effect does. Insight is the healer proc. Revelation is the caster proc.
Recovery, Fiery Weapon, Crusader, Grand Crusader, and Lifestealing are
the melee and tank procs. A hunter does not take them. Beast Mastery and
Marksmanship take agility on the melee weapon, because that weapon barely
swings and strength is 0. Survival still prices weapon damage with its
melee weight, so a damage enchant can beat agility there. A flat stat can
still win at 60 when the weights say so.

Wrists, chest, hands, feet, cloak, neck, shield, and weapons have
formulas. Legs take an armor kit. The chest, hands, feet, and legs share
the kits. **Light Armor Kit** is +1 Stamina and +8 Armor. **Medium** is
+2 Stamina and +16 Armor. **Heavy** is +3 Stamina and +24 Armor, requires
20, and goes on items level 15 and above. **Thick** is +4 Stamina and +32
Armor at 30, items 25+. **Rugged** is +5 Stamina and +40 Armor at 40,
items 35+. The Forceful kits add attack power and the Mystic kits add
spell power, on the same armor. **Mystic Rugged Armor Kit** is +6 Spell
Power and +40 Armor, requires 50, and the pattern requires Leatherworking
235. The pattern page's Use sentence that says 75 and 0 is a broken
description. Spell 1254770 says Spell Power +6 and Armor +40.
**Enchant Cloak - Defense** is +30 Armor (spell 13635). **Greater
Defense** is +60 (13746). **Superior Defense** is +70 (20015). A non-tank
still prefers agility on a cloak.

A scope is only a bow, a gun, or a crossbow. The client names those
**Bows**, **Guns**, and **Crossbows**. **Crude Scope** is +1 ranged
damage at level 5, **Standard** +2 at 10, **Accurate** +3 at 20,
**Deadly** +5 at 30, and **Sniper** +7 at 40. A wand, a thrown weapon, a
fishing pole, a ring, and a trinket have no line. The enchant line uses
`GetItemInfoInstant` and does not call `GetItemInfo` on an id the client
has not already cached. A hover down the hunt list must not request every
piece. Rebuilding a tooltip clears the enchant flag with the rank flag,
or the line disappears on the refresh.

Comparison is `index(hovered) − index(equipped)`, rounded. A positive delta
is the green `GQ-ArrowUp.png` and a green **+N**. A negative delta is the
red `GQ-ArrowDown.png` and a red **−N**. The Forever font has no arrows
(they render as `[]`), and `Interface\BUTTONS\Arrow-Up-Up` is a caret, so
the pictures ship with the addon. An empty slot shows the index only. The
same item, or a delta of 0, shows no arrow. Rings and trinkets compare to
the weaker equipped piece only when **both** slots are filled. A free slot
is a fill, not a replacement.

The active hunt list points at the next hunt with the raw pipeline score, not the tooltip index. A slot whose rank #1 the character already has, obtained or worn, shows **- Rank #1 BiS acquired** just after the header (i). Among the rank #1 pieces they do not have, the three largest raw gains are marked **- Recommended** right after the item name, each with its own (i). A filled slot's gain is the rank #1 score minus the worn piece's score. An empty slot's gain is the rank #1 score itself. It is not an index jump from nothing to +100. That piece is recommended only when its score is larger than the best raw upgrade in a slot that already has gear. Talbar Mantle at 11 is a few points. Hammerbone, against the weapon already worn, is the hunt. A long item name truncates so that label stays whole. The hover says: "One of the best upgrades for your level. GearQuest marks up to three rank #1 pieces, the ones that improve what you are wearing the most." A downgrade is not marked. A later rank is never the recommendation. Fewer than three are marked when fewer rank #1 pieces would be an upgrade. Simulation hides both lines. Turning the score off hides the recommendation and leaves the acquired line. The recommendation only shows when that rank 1 is still on the active list: the weapon filter, the hunter ranged filter, the source filter, and the play style. **Rank #1 BiS acquired** still shows when you own that piece even if one of those hides the row.

Each hunt row shows a small item icon immediately before the name, the same height as the row font. A question mark stands in until the client has the icon. Slot headers stay the plus and minus. In the collapse-icon column, every hunt row shows `#N` in faded grey. N is that piece's place on the (i) rank tooltip (`GetSlotRankList`), including `#4` and later when an earlier piece was already obtained. Stored `curatedRank` is not that number: it still counts pieces this faction cannot see. **Leafre's Ring** can be stored rank 2 and still be `#1` on the list. A faction hole closes up, so the list number matches the tooltip.

A quest reward states `This quest can be picked up at level N.` on the line just before Source. N is the stored required level, the same gate the hunt list uses. Skip the line when that level is missing. The line is green when this character (the simulated level, when simulation is on) is at that level or above, and red when they are below. The following line is `Recommended to pick this quest up at level M.` M is the item level minus 4, the same wait as Manageable Quests, never past 60, and at least 1. When that quest cannot be picked up until a higher level, M is that pickup level. A missing item level skips it. That line uses the same green and red. **Replica Crescent Necklace** (281290) recommends 25, because the quest cannot be picked up until 25, which is above the item level minus 4. The pickup line stays the earliest the quest can be taken. A reward from a chain of at least two quests lists the Wowhead series from the first quest through the quest that gives the item, and no later quest. Each step the character has not completed stays in the parchment color and ends with `- not completed yet`. A completed step ends with `- completed` in green. A single quest does not get that list. A boss drop and dungeon or raid trash say `Recommended dungeon entry at level N.` on the line just before Source. N is the item level minus 4, the same wait as Manageable Dungeons, and it stops at 60. The line is green once the viewed level has reached it, and red before that. A missing item level skips it.

A vendor hunt states the price on its own line, `Costs` followed by the same icons the game uses, with the number beside each icon. Tarnished Undermine Real is currency 3469, icon `inv_misc_coin_16`. Pix Xizzix in Stranglethorn Vale (28.4, 75.8) sells the Booty Bay gear for that coin: belts 100, rings and cloaks 75, relics 50, Adaptive Combat Assistant, Weakness Analyzer, Serenity Field, and Defender's Grip Stabilizer 125, and Libram of Holy Alacrity (228175) and Totem of Thunder (228176) 15. The stored token is `{count, "inv_misc_coin_16", 3469}`. The coin is a button. Hovering it shows the client currency tooltip. A texture inside the description text does not receive the mouse. `fetch_hunt_descriptions.py` keeps a tokens clause, including the currency id, so a later copper fetch does not wipe it. A copper price on those rows is stale. Libram of Holy Alacrity and Totem of Thunder name Pix Xizzix. The number is the price of the seller named on the line when Wowhead's sellers disagree. Gold, silver, and copper use the money-frame coins. Honor uses the faction honor icon when Wowhead lists honor. A mark or other token uses that token's item icon, with the count, when Wowhead lists it. The old sentence `Costs Honor Points and tokens (Marks of Honor).` is left off once that line is present. A rank-named purchase states the required rank on the line just before Source (`Requires Sergeant (Rank 3).`). A reputation requirement is printed for every source that stores one, not only vendors, and the character's standing is green or red the same way. A weapon whose type this character has not learned (a priest starts with maces and buys daggers and staves from a weapon master) adds a red line, You have not learned to use Daggers yet., with the skill name the weapon master trains. The test is IsPlayerSpell on that skill (Daggers 1180, Staves 227, One-Handed Maces 198, and the rest in GQ.Data.WEAPON_SKILL_SPELLS). Simulation adds no such line. When none of the weapon skills reads as known, the check is not working and no line is added. A boss, trash, world, or rare drop in Onyxia's Lair says the lair requires the Drakefire Amulet.

`SanitizeText` decodes Wowhead quest entities before the parchment, the lore, and the tracker draw. `&nbsp;` is a space. `&lt;name&gt;` is `UnitName("player")`, or "you". `&lt;class&gt;` and `&lt;race&gt;` use this character. `&lt;sir/madam&gt;` follows `UnitSex`. A remaining `&lt;...&gt;` emote is the sentence inside it. `commended!Please` gains a space. **Wildhunter Cloak** (16658), The Hunt Completed, is the check.

**Lookup** is the log handle. It searches the loaded class database, 2000 rows a frame, and does not change the hunt selection or the Simulator. Results scroll, up to 100 (`LOOKUP_RESULT_LIMIT`); rows are made on demand. Clicking a slot's (i) on the hunt list, or the open (i) list, switches to Lookup and lists that slot's rank list in the (i) order, each row starting with its `#N` (`OpenSlotRankInLookup`). Weapons keep their true weapon rank. The search box shows `<slot> rank list` and selects that text on focus. Enter on the unchanged text keeps the list. Typing a search replaces it. The detail parchment is the same hunt detail, and it stays empty until a result is clicked. Opening the page does not paint the last log hunt. `ApplyEntryDetail` refuses any entry that is not `lookupEntry` while the page is Lookup. The nearest-camp refresh uses `DetailEntry`, which is the lookup entry on that page. A chain of at least two steps is the list in `GQ.Data.questChain`, from the first series quest through the reward. **Thunderbrew's Boot Flask** (744) is 5 steps. Hovering the (i) on a lookup result is one heading per spec and faction, then the ranks under that heading (`Beast Mastery - Alliance`, then `rank 4 at 30, rank 7 at 32`). The tooltip uses `SetMinimumWidth(460)`. Do not go back to one line per level band.

The minimap button center is half the minimap plus 5 (`MINIMAP_BORDER_OUTSET` in `Minimap.lua`).

**General → Window size** (`settings.windowScalePercent`, 100 when nil) is a slider from 100 to 150. Each step is one percent. 100 is the normal log. 150 is half again as tall and wide. The percent uses the same color as the **Window size** label. Dragging updates the percent and leaves the window alone until the mouse button is released, so the frame does not jump under the cursor. A click on the track, or the mouse wheel, applies that step immediately. An old `largeWindow` check still means 150 until the slider is moved. Hunt rows, icons, parchment, buttons, Play style, the filter and its flyouts, the weapon filter, and the spec picker are children of the log and grow with it. Do not set their scale again. The (i) rank list is parented to UIParent, so `ApplyWindowScale` sets that panel to the same scale. The filter click-catcher stays full screen. The tracker, the guide arrow, the toast, the map pins, and item tooltips stay at the normal size.

A hunt hover does not ask Auctionator to add vendor or auction lines. The item tooltip is the client tip, then the GearQuest score. Auctionator's own tooltip option can still add those lines on tooltips it hooks itself.

## Ranks for your other specs

The item tooltip lists, under the rank line, the rank the item has at this level for the spec on screen and for each other spec of the class, for example `Shadow: Rank #2 for your level`. The spec on screen is named the same way. The rank comes from this level's rank list. When this level has no rank, the line is `Last ranked at level 22` after the character has passed that band, or `Ranked at level 22` before it, with no rank number from the other band. The score and the arrow use this level: the item link is scored with this spec's weights and compared with what is worn now. It says it is not ranked only when no level ranks it. GearQuest score on tooltips off hides that line. The score line above already reads `Marksmanship (your selected spec): Rank #1 for your level`, so the list under it does not name that spec again when the score line printed a rank for this item (`GearScoreTooltipLine` returns that it did, `AppendGearScoreLine` sets `tooltip.gqSpecRankItem`, and `AppendOtherSpecRanks` skips the spec on screen for that item id). Every place that clears `gqScoreLineAdded` clears `gqSpecRankItem` too. The spec's own line still shows when the score line has no rank: the nearest level, or the grey not-ranked line. It works while simulating and needs no hunt. A spec that does not rank that item at any level gets a grey line, `Holy: Not ranked for your level`. A spec that ranks it at another level names that rank and level instead, for every class, so a missing rank does not look like a line that failed to load. Netherpearl Shoulders (Shadow damage only) reads Shadow #2 and Discipline and Holy not ranked at 47. When no spec of the class ranks the item at any level (plate on a mage, food), no line is added. A random-suffix hunt is matched on its suffix. Each spec ranks its own jackpot roll, so a spec that ranks a different roll shows that roll's rank and names it (`Marksmanship: Rank #1 for your level (of the Falcon)` on Fire Opal Necklace of Agility). **Tooltips, item column → Ranks for your other specs** (`settings.showOtherSpecRanks`) is on unless that setting is false. Off hides the specs that are not selected. The spec being played or simulated stays. When that spec has no rank at this level, the line is `Enhancement: Not ranked for your level`, and it stays when the others are hidden. `GQ.Log:WithSpecProbe` forces the spec through `GQ._ctx` and swaps in per-spec rank caches, so the active spec's hunt list and caches stay untouched. `InvalidateQueryCache` drops the probe caches.

## Settings pages

Both settings pages are grouped under headings (`GQ.Log:StackSettingsSections`). General: **Interface** (language, minimap icon, window size, background art, hide chat), then **Tooltips and score** (score on tooltips, ranks for other specs, score bar). Hunt settings: **Hunt list** (hide lower ranks, obtain popup), then **Arrows, map and tracker** (upgrade arrows, guide arrow, map pins, map pin size, and Hide tracker last).

**Tooltips window (v1.2.5).** Footer **Tooltips** opens TooltipsPanel.lua: live target and item previews; unit controls on the left; item controls on the right. First open pulses gold like **Play style** (GearQuestForeverDB.ui.tooltipsBtnSeen). **Hide unit gear tips** hides the target preview only. The item preview still shows **GearQuest score on tooltips** and **Ranks for your other specs** when those boxes are on.

## GearQuest Index Score bar

When you are not simulating, and the log page is open, the header is a four-section bar instead of "Viewing upgrades for your current level, class and faction". **General → GearQuest score bar** (`settings.showGearScoreBar`) is on unless that setting is false. Off hides the bar and shows that sentence. Simulation and Settings keep their own header sentences. White text above the bar reads **GearQuest Index Score - Collecting feedback on this**.

The fill is the average GearQuest index of every gear slot, then clamped to **0–100**. `GearScoreWornRows` builds one row per slot. Head, neck, shoulder, chest, waist, legs, feet, wrist, hands, back, main hand, and ranged each count once. Finger counts both rings. Trinket counts both trinkets. An empty off hand is left out when the main hand is a two-hand weapon, and Enhancement (`UsesTwoHandOnlyWeapons`) never counts an off hand. Hunter two-hand uses the two-hand list. Hunter one-hand main uses the main-hand list. Rogue main hand uses the main-hand list.

An empty slot is **0** and the tooltip writes **(empty slot)** after that score. A worn piece with no pipeline score is not an empty slot and is not a score of 0. v1.1.5 returned 0 from `WornSlotIndex` the moment `EquippedPipelineScore` missed, so a worn neck, ring, trinket, or craft the list had dropped painted 0 while the tooltip showed real stats. `WornSlotIndex` scores the worn link with `ScoreItemLinkStats` when the stored score is missing or indexes to 0. A school line (`Increases damage done by Shadow spells and effects by up to N`) is that school's spell power, and `N Armor` is armor, using the scoring-row weight. **Scaled Cloak of Shadow Wrath** (+9 shadow spell power) reads about 74 for a shadow priest, the same place as Sage's Cloak of Shadow Wrath. Do not print 0 for that link. `GearScoreWornRows` passes the link. A non-positive result means the client has not loaded the item yet. `GET_ITEM_INFO_RECEIVED` refreshes the bar when that worn item arrives. Do not return 0 as soon as the stored score is missing. Do not file a craft both factions can make under one faction's zone: Alliance then loses the hunt and the worn piece has nothing stored to score. A worn piece that aged out of the band still has an index, from the nearest same-spec, same-faction band (`EquippedPipelineScore`). The tooltip list shows that same 0–100 number. The line above the list is one sentence: "The average GearQuest index of the gear you are wearing."

Each 25 points is one section. The fill color uses the raw average, before it is rounded for the word: above 75 legendary orange, above 50 epic purple, above 25 rare blue, otherwise uncommon green. The hover word uses the rounded integer: **Below average** (0–25, green), **Fair** (26–50, blue), **Great** (51–75, purple), **Legend** (76–100, orange). The number stays white. The header is yellow **GearQuest Score**, then `N / 100 · WORD`.

Under a blank line the tooltip lists every slot in the average, highest index first. Equal indexes keep the original slot order. The slot name is gold. The item name uses its quality color. **Empty** is grey.

The bar does not tick while you hover it. Hover only draws the rows from the last update. `PLAYER_EQUIPMENT_CHANGED` clears the GearQuest score cache and refreshes the bar on the next tick. If the log is open, the hunt list refreshes too, so **- Recommended** and **- Rank #1 BiS acquired** follow the new gear. Bag updates do not rebuild the bar.

Do not call `GearScoreContext` once per slot to draw the bar. The bar uses `GearScoreWornRows` and `WornSlotIndex`. The score cache keeps every slot scored for this level, spec, and gear, so a bag hover reuses a slot it already scanned. A scan must not call `GetItemInfo` for an item the client has not already cached.

The weapon filter does not move the bar. Only Guide Gear, a play style, and a source filter do not move it either. The 0-100 span is the scored list. The main-hand index uses the whole main-hand list, with no hand style applied. The Weapons (i) list uses one scale for both hands. Each weapon arrow compares to the hand that weapon is worn in. An empty hand shows the index only.

Level 60 uses the same sheet weights as levels 1–59. Nothing is multiplied because the character reached 60. The index does not flip to a different scale at 60.

`EquippedPipelineScore` uses the current band only. A worn piece that has
left this level's list is scored from its item link with this level's
weights, the same way the item tooltip scores a piece that is not ranked
here. An older band's stored score stays out of that comparison.
**Slick Deviate Leggings** (6480) worn at 27 still compare, from the link
at level 27.

`EntryForItemLink` prefers the suffix, then filters to the active band
(exact min and max, not `LEVEL_GRACE`). If that lookup misses, it uses the
row on this level's rank list (`GQ.Log:RankListEntryForLink`). A chat link
then matches the hunt list. **Kodohide Legguards** (285338) stays on the Enhancement list: Alliance rank 5 at 25 and rank 6 at 27, Horde rank 5 at 25 and rank 6 at 27, and rank 8 at 28 for both factions. **Pathfinder Belt** (15347) is the unsuffixed base;
Enhancement ranks **Pathfinder Belt of the Falcon**.

When the hovered piece is gear and it is not the ranked row, say why
(`GearScoreMissText`) instead of leaving the tooltip blank:

- **Only &lt;Name of the Falcon&gt; is ranked for your level.** (one suffix)
- **Not this roll. Ranked for your level: …** (several)
- **Not ranked at your level. Ranked from N to M.** / **Ranked at level N.**
- **Not ranked for &lt;spec label&gt;.**
- **Not ranked for your class.** / **Not ranked for your faction.**
- **GearQuest is not scoring this item for your class.** Food, reagents, quest items, trade goods, bags, quivers, and ammo get no line at all.

Simulation mode does not score. The line is **Turn off simulation mode to
see your GearQuest Score for this item.** The Simulator page button says
**Turn off simulation** (148px). The old preview dialog's Reset is unchanged.

A set piece that is `curatedRank` 1, with `setPiece`, whose own stored
score is below another piece in that slot, adds **Rank 1 when you wear
multiple pieces of this set.** Embrace of the Viper inserts each piece at
the front of the slot (`apply_embrace_package`): the score is the piece
plus an equal share of the set bonus, which does not always beat the next
individual piece. Enhancement chest at 26–27, both factions: **Armor of
the Fang** (6473) rank 1, score 13.09; **Garb of Florid Feathers** rank 2,
score 16.34. Fang stays rank 1. Do not change the set
promotion or the weights to make those two numbers match.

## Player tooltips, character pane, and inspect (v1.5.4, v1.5.5)

Hovering another player who runs GearQuest adds one line,
`GearQuest Index Score: 76/100 (Beast Mastery)`. The number is that player's
own score bar average (`GQ.Data:GearScoreBarAverage()`), the 0–100 index,
not a sum of item scores. The spec in parentheses is the spec that player
is playing, not one they are simulating. A player without GearQuest gets no
line. The hover never inspects gear. `GearQuest/PlayerScore.lua` asks once
over the hidden addon channel (`C_ChatInfo.SendAddonMessage`, prefix
`GQ_Score`, `WHISPER`), keeps the answer 90 seconds, and asks the same
player at most every 8 seconds. Nothing is written to chat. The answer is
`S{score}|{spec}`. The version number is not checked, but a copy older than
v1.5.4 does not answer. The spec is sent as the English name, the `GQ.L` key
(`GQ.Spec:GetSpecEnglishLabel`, the `en` field on each spec option), and the
receiver shows it in its own language, or English without a language pack. A
custom spec is sent as `Custom-` and the English base name
(`Custom-Marksmanship`), never the name its player wrote, and the receiver
shows both halves in its language (`L["Custom-%s"]`, German
`Eigene-Treffsicherheit`). The player's own row, hover, and inspect use the
same form. A v1.5.4 sender still sends
the name in its own language, and that name is shown as it arrives.

The answer is the number the score bar last painted (`NoteBarScore`, called
from `UpdateGearScoreBar`). It is good while the worn item links, the level,
and the spec are the ones it was painted for. A request never scores the gear
on its own frame. When the bar has not painted this session, or the gear,
level, or spec changed since, one recalculation runs a second later, out of
combat, and every request that arrived in that second is answered from it.
Equipping gear, a ding, or a zone change does not recalculate. Simulation
never hands over a number, and a simulated level does not answer.

The character stats pane shows the same number on a row above General,
`GearQuest Score: 78/100 (Beast Mastery)`, the number in the bar's color.
The row sits in `CharacterStatsPaneScrollBox`, and the stats list
(`ScrollBox`) is moved down by the row's height. It reads the stored bar
number. When that is stale and the pane is open, it shows `...` and the same
one recalculation fills it. General settings, GearQuest score bar off hides
the row. The Camelot inspect window has no stats pane. Its line sits at the
character's feet, centered above the weapon slots, on a dark strip, in the
same words and colors. It asks over the same whisper as the player tooltip
and shares that 90-second answer, so a player without GearQuest gets no
line. Hide GearQuest score on player tooltips hides it too.

The whisper target is the first name and the last name with a space
(`GetUnitName(unit, true)`, then `UnitName` first and last). In Forever the
second return of `UnitName` is the surname, not a realm. The tooltip line is
never the target, because it carries the title, in front (`General Pvp Og`)
or after (`… Of the Magram`), and whispering that printed
`No player named '…' is currently playing.` A missing-player line for a name
GearQuest asked in the last 10 seconds is filtered out of chat
(`HideMissingPlayer`). **Tooltips → Target tooltips → Hide GearQuest score
on player tooltips** (`settings.hidePlayerGearScore`) turns the line off.

## Slot heading counts (v1.5.4)

A slot heading reads `Wrist (6/35)`. The first number is how many hunt rows
that heading shows when expanded: the source filter, play style, armor
types, stat filters, obtained and removed pieces, Hide lower ranks, and
Hunts per gear slot all apply. The second number is the (i) list. When the
two match, one number shows, as in `Head (27)`. CookiesShorts reported that
the first number used to count every (i) piece that passed the filters,
ignoring Hunts per gear slot.

## Staying smooth

A ding does not build the new list, the paper-doll arrows, and the obtain check on one frame. `PLAYER_LEVEL_UP` warms the query cache one slot per frame, then an idle frame (`WarmQueryCacheAsync` with gap 1). On that ding the weapon lists are walked a few milliseconds at a time. Other slots stay one frame. A warm that is not a ding still builds a weapon slot in one frame. Milestones, the obtain check, and the redraw each wait a frame after that. Paper-doll arrows on a ding are one slot per frame. The previous-level "new" probe idles between slots. The arrows you already have stay up until the new set is ready.

Changing zone, logging in, and opening a merchant rebuild those arrows in the background the same way. That pass paints one paper-doll slot per frame (`REBUILD_SLOTS_PER_FRAME` is 1 in `Indicator.lua`). Two slots in one frame was an 80 ms hitch right after login. The last slot paints on the next frame. The arrows are the same pieces. They arrive a few frames later. `IsItemIdObtained` remembers whether an item is already obtained until obtained items, completed hunts, or the catalog change. A piece just looted is still obtained on that same check, because `HasObtainedItemId` runs before the memo. A profession rank-up still turns the parchment skill line green. That line reads the live profession rank and does not use the obtain memo. Opening the log, changing a filter, or returning to Active, when the rank lists are not ready, keeps the rows on screen and swaps the whole list once they are built. Completed and Removed do not wait. A list that is already warm opens at once. Hovering an item tooltip, and switching class in the Simulator, stay on the frame they already used. Do not slice those.

After the active spec is warm, the other specs' rank lists are built one spec and slot per frame with an idle frame between (`WarmOtherSpecRanksAsync`), so the first hover finds the other-spec lines ready. A band change or a dropped query cache stops that pass. Do not run `collectgarbage("collect")`. `GQ:CollectGarbageSoon` steps the same cycle over frames. The active list reads owned and obtained items from two sets (`EnsureOwnedItemSets`), rebuilt after a bag or equipment change, so it does not walk the bags or the progress table once per hunt. Bag and equipment events rebuild those sets at most once per frame. `QUEST_LOG_UPDATE` counts completed quests only within 10 seconds of a turn-in, on the first check, or while the quest titles are still being read. A weapon sort scores each piece once (`WeaponCompareScoreMap`).

A quest turn-in used to freeze a rogue past level 25 (DeyBos, December 2026). The quest window, the completed-quest list, and every reward arrow all ran on the frame of the turn-in. `QUEST_DETAIL`, `QUEST_PROGRESS`, `QUEST_COMPLETE`, and `QUEST_FINISHED` now call `GQ.Indicator:RefreshAllSpread`, which paints loot, group loot, quest offer, quest log, trade skill, craft, and merchant one per frame. A `QUEST_LOG_UPDATE` inside the turn-in window (`GQ.Data._questCountArmedUntil`) does the same. An ordinary objective tick only schedules one repaint for the next frame. `ScheduleCompletedQuestTitles` reads the completed quest titles a few dozen at a time and repaints the open list once when they are known. Do not move any of those back onto the event's own frame.

`GearQuestForever_ItemStats` is a 14 MB load-on-demand addon with every item's stats. Only the stat filter reads it, and only when a stat box is off or a cap is set for this class and spec (`GQ.Log:StatFilterAnyOff`, `GQ.Log:StatCapAny`). Opening the log and hovering an item do not load it. Opening the Filter window loads it once (`StatsOnList(true)` in `CopyStatDraft`), and a custom spec rescore loads it. `scripts/ci/check_rules.py` fails when another function calls `EnsureItemStats`.

The unit tooltip's grey **Hold Shift to see BiS items from this NPC** is a guess from the drop index, so it can name a creature whose drops are all downgrades. `HintKnownEmpty` in `MobDrop.lua` turns it off when an answer is already in memory: the per-level hint memo found nothing to hunt (`UnitHintAnswer` false), or a finished scan for this band and this worn gear kept no upgrade (`cache.lines` empty, no retry pending). It reads only what is stored. It does not call `UnitGearCache`, read the worn gear, walk hunt rows, or start a scan. A changed band, changed gear, or a dirty worn signature is unknown and keeps the hint. The first hover of a creature at a level can still show it once.

## Obtained hunts belong to a character

The account tables in `GearQuestForeverDB` are the old shared list from before obtained hunts moved to the character. `CharProgress` in `Log.lua` decides once per character (`claimChecked`, `claimCheckedLevel`) what to do with it. The ceiling is the highest required level on that old list, capped at 60. A character below that ceiling strips every row it copied from the account tables (the same item with the same timestamp) and does not take the claim. A character at or above it takes the old list only when no character has claimed it and this character has no progress of its own (`progressReady`). Levelling an alt past the ceiling later does not run the check again, so a new alt never completes hunts another character received (PepsiZero, December 2026). An alt's own obtains are never copied into the account tables.

## Log window

- **Side handles** are Log (gold exclamation), Simulator (gold question mark,
  stem clear of the dot), and Settings (gold gear). Files are
  `GearQuest/Art/GQ-Handle-Log.png`, `GQ-Handle-Simulator.png`, and
  `GQ-Handle-Settings.png`, 64×64, drawn at 36px in the 53px tab. Hover
  shows `GQ-Handle-InnerGlow.png`: a soft gold rim just inside the metal
  edge. It must not halo the icon. Unselected icons are dimmed
  (0.55, 0.50, 0.42).
- **Active, Completed, and Removed** take a faint gold wash on hover
  (0.90, 0.75, 0.28, alpha 0.14). The selected tab keeps the brighter label.
- The status line uses `GameFontNormalLarge`. **Simulation mode:** is
  `|cffe6bf47` (gold 0.90, 0.75, 0.28). The rest of that sentence,
  **Settings**, and **Viewing upgrades…** are solid `1, 0.97, 0.88` with a
  1px black shadow, so the sky art does not wash them out. The spec control
  on that row is larger: icon 22, arrow 30, label width 130.
- **Turn off simulation** on the Simulator page is enabled only while a
  simulation is applied. On your own character it stays grey. The hover says
  you are already seeing your character unsimulated. The button is 148px.
  The older preview dialog still says Reset. **Simulate** shows the working
  spinner (the same portrait used while a custom spec is scoring) until the
  hunt list for that class is painted and can scroll. The click only shows
  the spinner. The class import and the list build run on the next frame.
- **Settings** pages are General settings, Hunt settings, GearQuest Commands, and Credits.
  Rows highlight on hover (0.62, 0.50, 0.18, 0.55). The selected row keeps
  its gold bar. The page heading is centered. The setting name is the large
  text; the note under it is smaller. Clicking the label toggles the
  checkbox. Hide minimap is `GearQuestForeverDB.settings.hideMinimapIcon`.
  **GearQuest score on tooltips** is on the General page, under the
  background-art row (`settings.showGearScore`, on when nil).
  **Hide upgrade arrows** is under Hunt settings
  (`settings.hideUpgradeArrows`). It removes the green arrow from the quest
  log, quest giver, loot, and vendors. Simulation hides those arrows as well,
  until simulation is turned off. **Hide lower ranks** is the first box on
  that page (`settings.hideLowerRanks`, off when nil). It hides a hunt row
  ranked worse than the piece worn in that slot. Rings and trinkets use the
  worse worn rank. An empty slot, or a worn piece that is not on that rank
  list, leaves the hunts up. Simulation does not use worn ranks. The (i)
  list stays the full order. Hunt settings scrolls, the same way General
  does. **Hide tracker** is the last box on that page
  (`settings.hideTracker`, off when nil). It hides the GearQuest tracker.
  Tracked hunts stay tracked. Turning it off shows the tracker again. **Hide map pins** sits above Hide tracker (`settings.hideMapPins`, off when nil). It removes the square GearQuest icons from the world map. Show on map and the guide still set the Blizzard waypoint. **Hide guide arrow** removes the arrow
  that points at a hunt. It does not hide the tracker. `/gq log` toggles
  the window. There is no keybind for the log. **Hide chat messages** is on General settings
  (`settings.hideChat`, on when nil). It stops every GearQuest line in chat,
  including login, obtain notices, errors, and `/gq` replies. The log,
  tooltips, obtain popup, and score bar stay. The General settings page scrolls when
  the options run past the pane. The chat box reads the saved check whenever
  Settings is shown and writes it on the next frame. **GearQuest Commands** lists each
  slash command with a 1px shadow and the explanation in plain text under it.
- The source filter and a play style apply together with the Weapons filter. Hunt rows, the shield list, and the character-panel bar hide a weapon that fails any of them. The Weapons menu and the hunter Ranged menu list a hand or a type only when something of that kind still passes those two. A box the player turned off stays off when it comes back. Rank numbers and the (i) list stay the unfiltered order, at most 30 weapons in the current band. Changing the source filter or a play style drops the cached weapon hunt rows and does not drop the rank cache. The Off Hand shield and held-item list is cached apart from those weapon rows (`_heldOffHand`). Drop that cache in the same pass, or a Boss drop filter keeps the world-drop shields from the previous filter. If the parchment is open on a hunt the filter or a play style just hid, close it. The green arrow stays on the unfiltered best piece when the weapon filter hides it. The paper doll follows the weapon filter, including hunter, rogue, and enhancement. Toggling a weapon checkbox clears the paper-doll upgrade cache. Do not clear that cache on every refresh.

- **Armor types** sits on the hunt list footer, to the right of Hunts per gear slot. The button is a quarter of the list width, the hunts bar takes the rest, and the button's right edge lines up with the hunt list. An (i) sits at the left of that bar. Hovering it names Hunts per gear slot and says the list updates when you let go. The words are not painted on the bar. Mage, warlock, and priest wear cloth only, so those classes keep the full bar and no button. A simulated class follows the class on screen, and the footer updates when that class changes. The menu lists Cloth, Leather, Mail, and Plate, and only a type on the current hunt list after the source filter, the play style, and Hunts per gear slot. Unchecking a type hides those pieces on Head, Shoulder, Chest, Wrist, Hands, Waist, Legs, and Feet. The checkbox stays. Weapons, shields, cloaks, jewelry, relics, and ranged stay. Rank numbers and the (i) list stay the unfiltered order. The paper doll and the score bar do not follow this filter. The choice is remembered per class and spec, and a filter set while simulating is remembered only for that simulated spec. The button reads Armor types* while any listed type is off. An armor slot with nothing left is not listed.

**Filter window (v1.5.2).** The hunt list header has one **Filter** button. It opens `GearQuest/FilterWindow.lua`, a 680 by 536 window with three sections: Basic filters, Stat filters, and Playstyles. The old Stats and Play style buttons are hidden; their menus are those sections. Weapons and Armor types stay where they are. Every change is a draft until **Apply filters**, which runs the same setters the old menus used and drops the cached hunt rows once (`ApplyUnifiedFilters`, then `CommitSourceFilter`). Exit, the X, and Escape drop the draft. **Reset** puts every source, box, stat, cap, and play style back to the default in the draft. Apply filters stays grey until something changed. Each section header has the hunt list's (i) icon (`Interface\FriendsFrame\InformationIcon`).

Basic filters lists the sources on the left, under one tri-state **All** box. Boss drop, Dungeon & Raid trash, Profession, Quest reward, and Vendor have an arrow and an on/total count, grey when all are on, orange when some, red when none. Clicking one of those rows selects it: the row turns gold, gets a gold bar, and joins the box panel on the right like a tab. That panel holds the selected source's boxes, with its own tri-state All at the top. The checkbox on the row turns the source on or off. A source with no boxes toggles on a row click. Hovering a row, or a box, shows **Only**, which keeps just that one. A box under a source that is off turns that source back on. There is one All per list, not a Select all and Deselect all pair. Boss drop and Dungeon & Raid trash keep the yellow **Dungeons** and **Raids** headings, and Raids is only there when the band has a raid.

Stat filters list the stats on the current hunt list after the source filter and the play style, including the jackpot line of a random suffix, four a row: box, name, cap. Unchecking a stat hides the hunts that have it. A chance-on-hit proc is not the Hit stat. "+Hit" and "chance to hit" are. The Filter window has one Hit row. Scoring still stores Hit, Spell hit, and Ranged hit apart. For Beast Mastery and Marksmanship, a ranged-only hit line counts as Hit, and the Hit number is ordinary hit plus ranged-only hit. For a caster spec, including Holy priest, Discipline, Restoration druid, and Restoration shaman, a spell-only hit line counts as Hit, and the Hit number is ordinary hit plus spell-only hit. Survival, paladins, Bear Tank, Feral, Enhancement, and levels 1-9 keep ordinary Hit only, so a ranged-only or spell-only piece is not a Hit hunt for that spec. A number in the cap box hides every hunt with that stat once the character stats reach it. An empty box is no cap. Caps are saved per character and spec in `GearQuestForeverDB.settings.statCaps`, including a custom spec and a simulated spec. Hit, crit, haste, expertise, dodge, parry, and block show a % after the box. The character stats are the Character Stats panel (`GQ.Log:AbsorbCharacterStats`): gear, set bonuses, the active spec's talents, and buffs. Hit is `GetHitModifier` (talents only on this client) plus `GetCombatRatingBonus` of the hit rating: ranged for Beast Mastery and Marksmanship, spell hit for a caster spec, and melee otherwise. A hunter with 2% from talents and 4.6% from gear reads 6.6%. A hunter with 5% ordinary hit and 3% ranged-only hit reads 8%. Crit and haste are ranged for a hunter, spell for those casters, melee otherwise. Mana per 5, health per 5, expertise, block value, feral attack power, and resistance are not on the panel, so they come from the worn gear lines, and a `(N) Set:` line the pieces do not have yet is not counted. A name is gold with a cap and orange once it is reached. Hovering a cap box says what the character stats show now. A gear, buff, or talent change that crosses a cap in either direction drops the cached hunt rows half a second after the last change (`ScheduleStatCapCheck`, `StatCapSignature`). A change that crosses nothing keeps them. Rank numbers and the (i) list stay the unfiltered order. The paper doll and the score bar do not follow this filter. The choice is remembered per class and spec, and a filter set while simulating is remembered only for that simulated spec.

Playstyles are one row of six cards between two arrows, spaced evenly. A card that is on is in color with a gold border and a check. The arrows and the mouse wheel move the row: wheel down moves it left, wheel up moves it right. At level 60 Only Guide Gear! is the first card. Below 60 it is not shown, and Reset leaves its saved check. The **Filter** button reads **Filter*** while a source, a stat, a cap, or a play style narrows the list.

Boss drop and Dungeon & Raid trash list the dungeons in the current band first. Raids sit at the bottom, in this order: UBRS (10), Barrow Deeps (10), Hyjal Summit (20), Onyxia's Lair (40). Blackrock Spire is that UBRS row from level 60, and below 60 it stays with the dungeons under its own name. A raid row is there only when the current band has that instance. A yellow **Dungeons** heading (`GameFontNormal`, color 1, 0.82, 0) sits over the first dungeon row, and a yellow **Raids** heading over the first raid row (`GQ.Log:PlaceFlyoutHeadings`). There is no separator line and no Coming soon block; the headings are enough. A flyout with no raid has no Raids heading, and a flyout with only raids has no Dungeons heading. `GQ.Log.RAID_FLYOUT` holds the order and the labels, and `OTHER_RAIDS` puts a closed raid that is somehow in the band under the Raids heading. Onyxia's Lair, Hyjal Summit, and Barrow Deeps are open. The other raids stay in `absentRaids`. Obtained hunts stay on the character. A character below the required level of the old account list does not inherit it, so an alt does not complete hunts another character already received.

In the Filter window, Boss drop lists only the dungeons that have a
  boss-drop hunt in the current level window, including ranks below the top 3.
  Dungeon & Raid trash lists the dungeons with trash hunts in that window, and
  those boxes are separate from Boss drop. Hall of Thanes and The Stockade are inside
  Alliance cities. Ragefire Chasm and Ruins of Lordaeron are inside Horde
  cities. Those hunts are on both faction lists. **Their Cities** hides the
  other faction's city dungeons. Alliance hides Ragefire Chasm and Ruins of
  Lordaeron. Horde hides Hall of Thanes and The Stockade. Boss drops, trash,
  rares, and quest rewards filed in that dungeon follow the play style. A
  piece filed in another dungeon stays. Rank numbers stay the unfiltered
  order. The flyout still lists a dungeon that has a hunt in the band.
  Excavation Site stays on both. Other is bosses
  that are not in an instance. The box panel scrolls when a list is long. A
  cleared box stays cleared. The All box on the source list covers the sources;
  Reset covers the sources and every box under them. Quest reward
  opens Regular quest, Dungeon & Raid quest, Quest chain, and Single quest. A Dungeon & Raid
  quest is one that sends you into a dungeon or raid, the same test as No Dungeons.
  A chain is a stored list of at least two steps. A single quest is the number 1,
  a quest that was checked and has no earlier step. A missing value, or 0, is
  neither, so it stays when only one of those two boxes is off. Unchecking Quest
  reward hides every quest reward. Unchecking one box hides only that kind.
  The two pairs apply together. Each box panel has its own All box, and it
  covers only the boxes on that panel.
  Each source row draws the source icon after the checkbox and before
  the name, the same art as the world-map pin. The Quest reward panel
  shows the yellow exclamation on Regular quest and the client's dungeon-quest
  icon on Dungeon & Raid quest. Quest chain and Single quest use the quest-reward icon.
  The four labels are drawn with `GQ.TX` when the panel opens. Profession rows use that profession's picture
  (Alchemy, Blacksmithing, Enchanting, Engineering, Fishing, Leatherworking,
  Tailoring, and the rest of the profession icon table in `Pins.lua`).
  The row's hit width includes the icon.
  Each hunt row draws that same picture at the right, 14px, alpha 0.7
  (`row.sourceMark`). A profession hunt uses that profession's picture.
  Hovering it names the source and the sub-filter. A boss drop says
  **Boss drop in Ragefire Chasm.** A profession says **Profession: Blacksmithing.**
  Dungeon & Raid trash is the Looking For Group portrait
  (`Interface\LFGFrame\UI-LFG-PORTRAIT`), not the raid-mark X. The parchment
  draws the same picture beside the reward name: the sub-filter icon when
  one exists, otherwise the main filter icon. A click still selects
  the hunt, and the mouse wheel still scrolls the list. Unsourced (source id `unsourced`) is
  `GearQuest/Art/GQ-Unsourced.png`, the orange circle.
- **Playstyles** are the bottom section of the Filter window. The old
  **Play style** and **Stats** buttons beside Filter are hidden. The
  **Tooltips** button keeps the
  footer spot. The onboarding page says Play Styles are at the bottom of the
  Filter window. `Guide-08.mp3` was recorded for the older wording, so the
  spoken line names the button beside Filter. The choice is saved in
  `GearQuestForeverDB.ui`. While any of them is on, the Filter button reads
  **Filter***. The row shows six cards at a time, in the order Only Guide Gear!
  (level 60 only), then the cards as before, ending with **No crafted BoP!**.
  **Get it now!** can be on
  with either dungeon card, and with **Manageable Dungeons**, **Manageable Quests**, **Buy it**, **Focus Zone**, **Their Cities**, **No Zephras!**, and **No crafted BoP!**.
  **No Dungeons!** and **Dungeon & Raid Enjoyer** turn each other off. A play
  style hides hunts across several sources. The filter still only chooses a source. Any of them widens the slot list the
  same way a filter does, so a later rank can show, and the rank box says why.
  The green arrow on the quest log, quest giver, loot, and vendors is on
  both lists. The unfiltered best pieces keep it when a filter or a play
  style hides them. Every hunt still on the list keeps it too, including a
  later rank, a notable, or a tracked hunt that the filter left showing.
  - **No Dungeons!** (`playNoDungeons`) hides a hunt that sends you into a
    dungeon or raid. Dungeon and raid trash always goes. A boss drop goes
    unless `BossDungeonKey` is **Other** (a world boss stays). A profession
    craft stays. A world drop stays, even when its zone is a dungeon or
    raid name or the pin is that entrance. **Melrache's Cape** drops from
    Captain Melrache in the outdoor graveyard, and the stored zone is
    Scarlet Monastery. A quest goes when any stored step up through the reward
    is a Wowhead Forever dungeon quest, or a raid quest filed in a raid, or
    when the reward itself is one of those quests. The same quest goes when
    its instructions, its name, or a step title contains a catalog dungeon,
    or when the pin note says `entrance to dungeon`. A chain that starts
    outside still goes once a step sends you in. The catalog match is
    case-sensitive: **Whelgar Excavation Site** is not **Excavation Site**.
    **Ahn'Qiraj** is its own catalog name, so The Savior of Kalimdor goes.
    Overmaster Pyron stays, because that kill is outside Blackrock Depths.
    The Restless Souls stays, because it looks for Egan outside Stratholme.
  - **Dungeon & Raid Enjoyer** (`playDungeonEnjoyer`) is that same test, kept
    instead of hidden. The list is dungeon and raid bosses, trash, and
    quests that enter an instance. World bosses, crafts, vendors, and
    outdoor hunts stay off.
  - **Get it now!** (`playGetItToday`) hides a hunt this character cannot
    get yet. Reputation uses the standing stored on that item (`reqRep`).
    A bind-on-pickup craft waits until the character has that profession
    and the recipe skill. A bind-on-equip craft stays, unless the item
    itself requires the profession to wear (`reqSkills`). That wear line
    is honored for every source, including a profession craft. Flying
    Tiger Goggles (4368) require Engineering (100) to equip, so Get it now
    hides them from a tailor who does not have Engineering, and unchecking
    Engineering hides them too. A linen craft with no wear line stays.
    Spellpower Goggles Xtreme require Engineering 215 to wear; the recipe
    is 225, and the hunt can show once the character can equip them. Reaching the
    standing or the skill shows the hunt without turning the style off.
    If the reputation scan fails, reputation hunts stay. A bind type that
    is still unknown does not hide the craft.
  - **Manageable Dungeons** (`playManageableDungeons`) hides a boss drop,
    and dungeon and raid trash, until the viewed level reaches 4 under
    that item's level (`ilvl` on the fact). The same floor as Manageable
    Quests: an item of level 49 can show from 45, and the floor is
    `min(ilvl - 4, 60)`, so a raid drop with a higher item level still
    shows at 60. A missing item level stays. Quests, vendors, crafts, and
    world drops stay. Replaces **Don't look back**.
  - **Manageable Quests** (`playManageableQuests`) hides a quest reward
    until the viewed level reaches 4 under
    that item's level (`ilvl` on the fact). When the quest cannot be
    picked up until a higher level, the wait uses that pickup level.
    Sprightring Helm is 49, so it
    stays hidden until 45. Clergy Ring is 22, so a level 13 list hides it
    and it can show from 18. The floor is `min(ilvl - 4, 60)`, so Cloak of
    the Fallen God (item level 88) still shows at 60. A missing item level
    stays. The hunt still leaves when its band ends. Boss drops, vendors,
    and crafts stay.
  - **Buy it** (`playBuyIt`) keeps a vendor or auction hunt, and any item
    that is not bind on pickup or quest-bound (bind when equipped, bind
    when used, or no bind). Bind on pickup stays hidden unless a vendor
    sells it. An unknown bind stays. **Get it now!** still hides a vendor
    piece until the stored standing is met.
  - **Focus Zone** (`playFocusZone`) keeps a hunt only when the zone the
    character is standing in is that hunt's zone or one of its spots.
    Quests, vendors, crafts, world drops, and dungeon drops all follow.
    A hunt with no place stays hidden. Changing zone keeps the current
    rows and builds the new zone one slot per frame, with an idle frame
    between slots, then swaps the list once. The art is
    `GearQuest/Art/GQ-Play-FocusZone.png`.
  - **Their Cities** (`playTheirCities`) hides hunts filed in a dungeon
    inside the other faction's capital. Alliance hides Ragefire Chasm and
    Ruins of Lordaeron. Horde hides Hall of Thanes and The Stockade. The
    test is the stored zone, or `BossDungeonKey` when that key is one of
    those four names. Boss drops, trash, rares, and quest rewards filed
    there go. A piece filed in another dungeon stays. The rows stay in the
    scored lists, so the rank number does not close up. The art is
    `GearQuest/Art/GQ-Play-TheirCities.png`.
  - **No Zephras!** (`playNoZephras`) hides a hunt you can only get on
    Zephras Isle, the Skyborne island. The stored zone is Zephras Isle, or
    every visible spot is that island (map 2521). Quests, vendors, crafts,
    and drops that are only there go. A piece with a spot somewhere else
    stays, including a world drop or a vendor that also sells on the
    mainland. The rows stay in the scored lists, so the rank number does
    not close up. The art is `GearQuest/Art/GQ-Play-NoZephras.png`.
  - **No crafted BoP!** (`playNoCraftedBoP`) hides a crafted piece that
    binds when picked up until the character has the profession that
    makes it and the skill the recipe needs (`CraftSkills` skill, then
    `ProfessionCraftRequirement`, then `requires skill N` in the text).
    The recipe can be bought or traded, the skill cannot. **Stalker's
    Mail Shoulders** needs Leatherworking 210, so a leatherworker at 195
    does not see it. A piece is crafted when `GQ.CraftSkills` has
    a recipe for it or the source is Profession. Fishing, skinning,
    mining, and herbalism are not crafts. The source the hunt is filed
    under does not matter, so a craft whose recipe is bought from a
    vendor and the six leather helms whose pattern drops from a boss go
    the same way. Bind on pickup is the Forever tooltip, then the client.
    A bind-on-equip craft stays, because another player can sell it.
    Learning the profession or a skill-up brings the hunts back without
    turning the style off.
    The rows stay in the scored lists, so the rank number does not close
    up. The art is `GearQuest/Art/GQ-Play-NoCraftedBoP.png`.
- **Rank on the parchment.** Above the item title, a black box reads
  `Rank #N` from that piece's place on the rank list this character can
  see. A hunt the other faction cannot get is left out and the numbers
  close up, for every class. A source filter or a play style does not
  change that number. A notable with no stored rank uses the scored twin
  in that slot (same item and minimum level). Hovering the box says this
  is the best, 2nd, 3rd, or 4th in that slot for a hunt on the unfiltered,
  no-play-style list. A hunt that is not on that list uses the same place,
  then one sentence: a filter is on, a play style is on, or both. Rank 1
  says **best**, not
  "1st best". Hunter and Enhancement two-hand say **Two-hand**. A hunter
  main-hand-only weapon says **Main hand**. The box watches the mouse
  itself. A frame inside the parchment scroll child often never receives
  OnEnter.
- Shift-click on a Blizzard map pin still inserts the chat link. Do not call
  `CopyToClipboard`. Open the map with `C_Map.OpenWorldMap`, not
  `ShowUIPanel` or `WorldMapFrame:SetMapID`. The close button is anchored
  `TOPRIGHT` **-6, 1**.
- **Scrollbars** on the hunt list and the parchment sit just outside the
  scroll frame, as children of it. `SetClipsChildren` on that frame hides
  them. Do not clip `GearQuestLogListScrollFrame` or
  `GearQuestLogDetailScrollFrame`. The ScrollFrame already clips its scroll
  child. The bar still hides when the content fits.
- **Remove background art** sits under Hide minimap icon.
  `GearQuestForeverDB.settings.hideLogArt`. Unchecked by default, so the
  class scene is on. Checked restores the plain brown log and the solid
  list fill.

### Class identity scenes

One backdrop per class, `GearQuest/Art/GQ-LogScene-<Class>.png`. `SetTexture`
must include `.png` (without the extension WoW looks for `.blp` / `.tga`).

Only the class you are playing or simulating is `SetTexture`'d
(`LOG_SCENE_TEXTURE` / `LogSceneTexture`). The other eight stay on disk.
Shared overlays, not per class: `GQ-LogScene-Vignette.png` (corner shadow)
and `GQ-ListShade.png` (list darker on the left). Parchment alpha is
**0.72** while a scene is showing.

Do not stretch a scene to the window. The log is 768×512 and the pictures
are wider. `ApplyLogSceneCrop` center-crops using `LOG_SCENE_SIZE` (the
file's real pixels) against the texture rect (frame size minus 2px). A
circle in the art stays a circle. Folder exports are **1024×572** except
**Rogue 1024×559**. Shaman stays the existing **1024×512** file. Do not
replace it with the folder `Shaman.jpg`. Export is color **0.58** and
brightness **0.90** on the native pixels. No non-uniform scale.

`ApplyBlackBackground` calls `SetColorTexture` on `listInset.blackBg`, which
is the same texture as the list shade. `UpdateLogScene` runs after that and
must `SetTexture` the shade again every time a scene is showing. A
"already loaded" flag leaves the list solid black.

### Simulator class rows

The nine class buttons fill `simClassInset`. That frame keeps the same
anchors as the parchment. No scroll. Rows share the inner width (10px pad,
1px gap). The "Classes" title is hidden.

Each row is a center horizontal band of that class's scene
(`ApplySimClassRowCrop`), full width of the picture, top and bottom cut so
the band matches the row. `GQ-ClassRowShade.png` darkens the left (about
the first two-thirds) so the class-colored name reads, and the right side
of the art stays clear. Names use `QuestFont_Super_Huge`.

Those nine files load only while the Simulator tab is open and
`hideLogArt` is off. Leaving the tab clears the textures.

**Do not scan the live client for new items.** `Collector.lua` is gone. Do not
hook `TRAINER_SHOW` / `TRAINER_UPDATE`, call `SetTrainerService`, rebuild the
BiS cache when speaking to a profession trainer, or walk every trainer recipe.
That path exceeded the Lua execution time limit (~90 times) and froze the
client. Item facts come from Wowhead ingest only. BiS arrows still paint on
loot, vendors, quests, and the player's own trade-skill window — not at a
trainer NPC.

## When you find a new or retuned item in Forever

Do not hand-edit generated Lua as the long-term fix. Do not hand-edit
`items.json` stats when a Forever hunt tip exists — sync from the tip, then
re-score the class, then copy Lua back.

1. **Item facts** — add or edit `pipeline/data/items.json` keyed by item id
   (string). Copy a nearby item of the same slot and fill:

   | Field | What it is |
   |---|---|
   | `id`, `name`, `slot`, `kind`, `inv` | Identity and inventory type |
   | `quality`, `ilvl`, `rlvl` | Quality, item level, required level |
   | `cls` / `sub` | Item class / subclass (armor, weapon, …) |
   | `allowClass`, `allowRace` | Bitmasks (`-1` = anyone) |
   | `stats` | Named stats the scorer weights (`str`, `agi`, `spFire`, …) |
   | `dps`, `speed` | Weapons only |
   | `effects`, `procs` | Tooltip lines; the accepted effects sheet prices `Chance on hit` / `Use:` |
   | `randomEnchant` | `true` if it rolls a suffix |

2. **How to get it** — same id in `pipeline/data/sources.json`:

   ```json
   {
     "sourceType": "quest_reward",
     "instructions": "One or two sentences the log can show.",
     "zone": "The Barrens",
     "npc": null,
     "questName": "Quest title",
     "profession": null,
     "dropChance": null,
     "alts": [],
     "gateLevel": 18,
     "questClasses": 0,
     "questRaces": 0,
     "seasonal": false,
     "obtainable": true,
     "excludedBecause": null
   }
   ```

3. **Pool** — append the numeric id to `pipeline/data/classic_item_ids.json`.
   `score.py` only considers ids in that list (TBC/Outland stays out).

   Forever-only items (id ≥ 200000) come from Wowhead `/forever/items`:

   ```powershell
   node scripts/scrape-forever-wowhead-items.mjs
   python pipeline/scripts/ingest_forever_wowhead.py
   ```

4. **Random green?** — scrape Classic/Forever suffix tables, then convert:

   ```powershell
   node scripts/scrape-classic-random-enchants.mjs --ids 12345
   node scripts/convert-classic-random-to-pipeline.mjs
   ```

   Era fingerprint: Vice Grips **9640** must stay **+17 Strength @ 9%**.

5. **Re-score** with the Forever model. One class at a time. `GQ_NO_GUIDES=1`
   is set inside the script. That flag keeps the old Classic guide files out.
   It does not skip `guides/forever_bis.json`. Level 60 stays the scored
   list. The page stamps `guidePlace` on a row that is also on the page.
   It does not replace the order. A spec with no page stays on the model.
   The script writes `pipeline/out/` and copies the Lua into
   `GearQuest/_generated/`.

   ```powershell
   python pipeline/scripts/rescore_hunter_shaman.py HUNTER
   .\scripts\sync-addon.ps1
   ```

   All nine classes is the same command with no class name. Do not
   `reemit_all.py` from stale `pipeline/out/*.json`. Do not run a bare
   `score.py` plus `payload.py` plus `emit_early.py` for a Forever list.

   After a Classic `score.py` regen, do **not** run `apply-classic-random-enchants.mjs`
   (that tool patches TBC-scored Lua). Suffixes already come from Classic
   `items_random.json`.

6. **Profession recipe skill.** Do this for every new hunt whose source is
   profession, and again whenever an existing indexed hunt with a profession
   source is updated. The old sentence `requires skill 1` is not a lookup.

   The Wowhead Forever profession spell is the skill. `learnedat` on that
   spell is the same number as `Requires Leatherworking (40)`. The item
   tooltip does not carry it. ForeverDB `made` is not the skill. It still
   says 145 for Shining Silver Breastplate, whose Forever spell page says 120.

   ```powershell
   python pipeline/scripts/fetch_craft_skills.py
   ```

   That rewrites `GearQuest/_generated/CraftSkills.generated.lua` for every
   profession hunt from `wowhead_recipe_skills.json`. A skill of 1 is real
   when the Wowhead spell says 1 (Linen Cloak, Copper Bracers, the first
   leather kits). Do not invent 1 when that spell has no learnedat. Dress
   Shoes (6836) has no recipe, so the parchment line stays off.

Python 3.12 is installed on the authoring PC.

## Levels 1–9

Every class is scored for levels 1–9, both factions, one list per spec. Paladin and warrior used to be the exception. Alliance had one shared hand-written mail list in `Data.lua`, and Horde had `Data.Paladin.Horde.1to9.generated.lua` and `Data.Warrior.Horde.1to9.generated.lua`. Those files and that list are gone. Do not put them back.

The emitter is `emit_early.py` with `GQ_FACTIONS=Alliance,Horde`. `reemit_all.py` and `rescore_hunter_shaman.py` use kind `early` for all nine classes. Do not run `emit_horde19.py` for paladin or warrior. The tables are `paladinEarly1to9` / `paladinEarly1to9Facts` and `warriorEarly1to9` / `warriorEarly1to9Facts`. `GetItemFact` reads those fact tables. A nil `paladinHorde1to9Facts` is not a source.

`Data.lua` is not a leveling catalog. The old Horde starter pins (`foreverDelta`) are gone. Those 18 items are already in the class catalogs at the rank the scorer gave them. Do not put a hand-written pin back. Do not add a hand-written 1–9 band for any class.

Retribution Alliance main hand: **Northshire Hammer** (248005) is rank 1 from 1 through 5, **Empyrean Greatsword** (263407) at 7 and 8, **Ironforge Greathammer** (279895) at 9. Holy Alliance at 8–9 is **Thornroot Club** (5587). Horde Arms main hand: **Rusty Cutlass** (270001) from 1 through 4, **Goblin Smasher** (4964) at 5, **Riptear's Cleaver** (286742) at 6. Back at 1–2 is **Linen Cloak** (2570) for Retribution Alliance and for Arms Horde.

## Guide memory

`HideGuide` always clears `frame.entryId`. A hidden frame still runs OnUpdate, and a leftover id kept sampling the map after Enable Guide was cleared. `collectgarbage("collect")` runs once, only when the frame was shown, after the aim and crossing tables are cleared. It does not run while the guide stays off. Do not add a background position poll. That is what used to climb memory, and it is why a proximity alert stays off.

## v0.6.1 facts

Premade spec hover shows the weight row for the level on screen: the class tab from 1 through 59, and the `{Class} 60` tab at 60. Hunt lists use that same row. Do not multiply the sheet, the tooltip, or the hunt.

`drop_faction.json` keeps a drop on the side that can attack the dropper when every Wowhead reaction is friendly to one faction and hostile to the other. Dun Garok Rifle (282710), Humbert's Helm, Humbert's Chestpiece, and Circlet of the Order are Horde only. Opportunistic Education is Horde, so Solid Gold Band (279845) and Larcenist's Belt (279846) stay off the Alliance list. Friend of the Library is 10 books and Greater Friend of the Library is 20. Both factions turn them in: Garion Wendell in Stormwind, Owen Thadd in Undercity.

Ashbringer (13262) stays out until that quest can be finished. Epic Armaments of Battle and Superior Armaments of Battle stay out until those Argent Dawn insignia turn-ins are active. The rewards are The Purifier (22656), Amulet of the Dawn (22657), Medallion of the Dawn (22659), Bracers of Hope (22667), Bracers of Subterfuge (22668), Talisman of Ascendance (22678), Band of Resolution (22680), Band of Piety (22681), Verimonde's Last Resort (22688), Sanctified Leather Helm (22689), and Leggings of the Plague Hunter (22690). They stay in `forever_absent.json`. The thirteen Silithus Cenarion Circle badge rewards stay out until those quests exist. Vargus does not offer them yet. Champion's Battlegear is Earthstrike (21180), Wrath of Cenarius (21190), and Fist of Cenarius (21188). Stalwart's Battlegear is Rockfury Bracers (21186), Deeprock Bracers (21184), Earthcalm Orb (21185), and Might of Cenarius (21189). Veteran's Battlegear is Earthpower Vest (21183), Grace of Earth (21181), and Band of Earthen Might (21182). Volunteer's Battlegear is Gloves of Earthen Power (21178), Earthweave Cloak (21187), and Band of Earthen Wrath (21179). They stay in `forever_absent.json`. The four Atiesh staves (22589 mage, 22630 warlock, 22631 priest, 22632 druid) stay out until Naxxramas is open. Do not invent a quest name for Ashbringer. Sulfuras (17182) is a boss drop from Ragnaros, and the description says you also need the Sulfuron Hammer. Nature's Whisper (20645) is A Terrible Purpose, required level 54, pinned in Silithus. Crown of the Fire Festival (23323) is not a hunt.

28 Nov 2026 corrections. Marbled Buckler (6725) is both factions: Alliance from The Crone of the Kraul, Horde from A Vengeful Fate. Clobrok's Block Rock (274955) and Jom-jom's Gabbar (274952) are Horde, from Jom-jom's Escape. Skyfury Gauntlets (20133) are shaman only, both factions, required level 58, pinned on the trainer. Timbermaw Tunic (252484) is the Leatherworking pattern from Blackmaw Druid, pinned at the Blackmaw Hold entrance in Azshara (42.4, 20.2). Swift Flight Bracers (18508) are the Dire Maul cache craft. The 41 ranged attack power counts for hunters and is not attack power for anyone else. Monstrous War Axe (1640) ranks the seventeen client suffix rows. Of Agility is +16–17 Agility, property 359, about 5.7%. A suffix with no client property row stays out. Every Premier piece a Wowhead Forever vendor page sells has that seller. The item page often has no Sold by tab, so the seller is read from the vendor page's Sells tab. Captain Dirgehammer (Stormwind 75.8, 67.0) sells the Alliance blue sets and Lady Palanseer (Orgrimmar 37.0, 65.6) the Horde ones, so each blue piece is on one faction's list (`vendor_side.json`). Captain O'Neal (Stormwind 74.4, 67.4) sells the Premier Grand Marshal's weapons and Sergeant Thunderhorn (Orgrimmar 36.6, 66.2) the Premier High Warlord's weapons. Master Sergeant Biggins and Brave Stonehide sell the Premier Sergeant's cloaks and capes and the two insignias. The vendor is filed in the city it stands in, not the battleground Wowhead names on the seller. The cost is that page's honor and marks (`fetch_pvp_costs.py`). The rank is the tooltip `Requires ... (Rank N)` line. The blue sets print none, and a Premier name does not invent one. The parchment names the title for the character's faction (Grand Marshal for Alliance, High Warlord for Horde) and says the current rank, green at or above it and red below, the same way it shows a reputation. With no rank it says the character has no PvP rank yet. Simulation shows only the requirement. The rank-titled Premier epic armor (240 pieces, `pipeline/data/pvp_seal_upgrades.json`) is that slot's blue Premier piece plus a Premier Emboldened Seal. Right-click the seal while you have the blue piece and it becomes the epic. Lady Palanseer in Orgrimmar sells both to the Horde, and Captain Dirgehammer in Stormwind to the Alliance. The pair is the same material, slot, and faction. Knight-Champion's is Alliance, not the Horde Champion's. The epic is a vendor hunt with the seal's rank: head and chest Rank 13, shoulder and legs 12, hands 10, feet 9, wrist and waist 8. The price is the seal's honor and reads Seal costs. The parchment shows the blue piece as the required item on the recipe strip, with the client tooltip on hover and a line that says whether you have it (`GQ.Data.sealUpgrade` in `Data.SealUpgrades.generated.lua`). `apply_pvp_seal_upgrades.py` writes the pairs, the sources, the faction locks, the seal prices, the blue piece's pin, the seal names in each `*.db2.lua`, and the hunt revisions. `apply_pvp_vendors.py` and `fetch_pvp_costs.py` skip those ids. The seals have no equip slot and are not hunts. `check_gear.py` fails when a Premier epic is unsourced or a pair loses its seal rank. Classic rare rank titles stay off the lists. A Better Ingredient gives Forest's Embrace (22272), Grizzled Pelt (22274), and Moonshadow Stave (22458) together. The compare tooltip repeats the worn piece's rank on the same cached score path, then Currently equipped. The custom spec editor shows Import stat weights from Pawn only when Pawn is loaded and a shipped spec is selected. The click fills that spec's boxes. The player still saves. The button is 190 wide. The ranged attack power row is on the editor. Priest, Rogue, Shaman, Warlock, and Warrior still need a zero Ranged attack power row on the Google Sheet. `weights.json` already stores 0 for those classes.

Lookup searches the loaded class, both factions. The index is released when you leave the Lookup tab. Closing the log while that tab is still selected keeps it.

## Three picks per slot

Generated lists should **aim for three items in every slot at every level**. A rank 2 or 3 that is a lower-`rlvl` leftover is still a hunt — show it. Empty bands (Horde enhancement Trinket 20–27 before the WSG rune fix) mean the pool was gated out, not that the player should see a blank slot.

`score.py` already considers every eligible item with `rlvl` ≤ the character level. If a slot still has fewer than three picks, chase **source/faction/class gates** and **Wowhead coverage**, then re-score. Do not hand-edit generated Lua as the long-term fill.

## Shared-ID Warsong Gulch runes

`21565`/`21566` Rune of Perfection and `21567`/`21568` Rune of Duty are sold by **both** WSG quartermasters under the **same item IDs**. They are not Alliance-only.

In `pipeline/data/sources.json` those four rows must have `npc: null` and `zone: null`. Instructions name both vendors (Illiyana at Silverwing Grove, Kelm at Mor'shan Base Camp). If `npc` is Illiyana, `npc_ok` + `npc_faction.json` drops every Horde pick and the first Horde trinket becomes Defiler's Talisman **21120** at 28.

The tooltip requires Friendly with Silverwing Sentinels and Friendly with Warsong Outriders. `reqRep` stores both standings, and `lock.reqRep` on Rune of Perfection (21565, 21566) keeps them. A tooltip refresh and an ingest must not drop a locked `reqRep`. The parchment and Get it now show the character's faction only, so a Horde player is not told to reach Friendly with Silverwing. Forever nether tooltips have no class restriction — set `allowClass` to `-1`. (A leftover negative mask excluded shaman/druid from Duty.) Unique-Equipped: Rune of Battle (1): list both as alternatives.

After changing those sources, re-score **all nine classes**, not only shaman.

## Re-scrape Wowhead as Forever fills in

The Forever catalog is not finished. Plan **many** scrape → ingest → re-score passes over the coming months:

```powershell
node scripts/scrape-forever-wowhead-items.mjs
python pipeline/scripts/ingest_forever_wowhead.py
python pipeline/scripts/refresh_forever_tips.py
python pipeline/scripts/index_coordinates.py --ids pipeline/data/forever_wowhead/coord_needed.json
node scripts/diff-veldt-wowhead.mjs
```

Then `score.py` one class at a time (`GQ_NO_GUIDES=1`) and copy the emitted Lua into `GearQuest/_generated/`. Ingest does **not** overwrite a source that already names a quest, vendor, drop, or profession. A row whose text is still `Source not listed yet` is replaced when the new listview names one, and that id is written to `coord_needed.json` so the coordinate lookup runs for it. New Forever-only ids (≥ 200000) merge in the same way. Stats on those rows come from the refreshed nether tooltip, not the listview.

Every id that scrape adds is indexed in that same pass with `index_coordinates.py --ids`. An existing id is indexed when its places changed (new droppers, new sellers, a source that was empty, or a pin that moved) and whenever its quest, source, or faction is updated. A stat change or a tooltip rewrite leaves the stored coordinates as they are. Updating an item's quest or faction without a pin is incomplete: the same pass runs `index_coordinates.py --ids` for those ids. The pin is the start of the first quest in the chain, not the reward step. When the index does run, it stores the full camp list for that item, not one coordinate. A world drop keeps a published camp in each zone its creatures live in (up to three when they are far apart, plus a dungeon entrance when a dropper is inside). A vendor keeps every NPC who sells it. The log, the guide, and the map pin then use the spot closest to the character, so a player in any zone is sent to a nearby farm or seller.

Quest Side is the word after `Side:` (`Alliance`, `Horde`, or `Both`). Do not read the end-NPC icon. A both-faction quest gets one pin per faction (Friend of the Library: Garion Wendell in Stormwind for Alliance, Owen Thadd in Undercity for Horde). An Alliance-only quest never scores or displays for Horde, and the reverse. `index_coordinates.py --repair-quests` rewrites those pins and `quest_faction.json`.

`diff-veldt-wowhead.mjs` is **not** a second ingest. It diffs the Wowhead cache against [veldt1 wowf-items](https://veldt1.github.io/wowf-items/) (client `1.60.1` vs `1.15.9`) and writes `pipeline/data/forever_wowhead/veldt_wowhead_diff.json`. Use that to chase empty tooltips and missing Wowhead pages; do not copy veldt stats into `items.json`.

Hunt-id probe (`pipeline/scripts/probe_forever_hunt_tooltips.py`) labels 200 vs 404. Missing classic ids are pruned at runtime; existing items with no combat stats get the datamine notice.

**19 Sep 2026 scrape:** 3,245 → **3,586** Forever items. Ingest **+316** pool ids. All nine classes × every spec re-scored and copied into `GearQuest/_generated/`.

**20 Sep 2026 scrape (morning):** index still **3,586** listview rows. `diff_forever_index.py` found **25** ids in the index that were missing from `items.json` (ingest **+24**; Wildstalker's Helm **280898** 404). Mid-level rares that made a list after re-score: **Silvered Gauntlets** (270025), **Cultist's Armguards** (270032), **Dark Ritual Leggings** (270031). Ilvl-65 set pieces (Manaflare, Grimstitch, Wildstalker, Conviction, Spiritcaller) were scored and did not beat existing 60 lists. `clean_source_instructions.py` rewrote world / quest / vendor / drop copy (no “364 creature types”, zone/NPC live in fields). Hunt parchment no longer dumps the mashed Forever audit tooltip; `QuestFont` was eating spaces — body/title use Friz (`GameFontNormal`). **Source** always prints.

**20 Sep 2026 scrape (evening) + tip sync:** index **3,621** listview rows, **0** new Forever remakes vs the morning catalog. Scoring `items.json` was still Classic/TBC on ~640 hunt pieces. After parser fixes, `sync_forever_item_stats.py --apply` brought those in line (0 dry-run mismatches). Hunt list **3,876** unique ids: **3,858** Forever tips, **18** Classic 404s still on lists (Ten Storms shoulders, Drillborer Disk, Amberseal Keeper, Eskhandar's Left Claw, Will of Arlokk, Staff of the Ruins, The 1 Ring / Woven Copper Ring, and a few unnamed early whites). Historical audit cache still has ~1,500 old 404 rows; current hunt count is the one that matters. Enhancement Tank scored 1–60 with the other shaman specs.

**21 Sep 2026 scrape:** index **3,625** (+4 vs 20 Sep evening). New held-in-off-hand greens: Gnawed Bone (282654), Apothecary's Concoction (284668), Kobold Firestarter (285192), Bael'dun Tankard (286541). Mage / priest / warlock / druid / shaman / paladin re-scored; none beat existing offhand top 3 (mage 22 is already ~6.4 EP). Hunter / rogue / warrior skipped — held offhands are gated once they can dual wield. Live client: Collector removed; class-trainer hooks disabled after a freeze on `TRAINER_UPDATE`.

**23 Sep 2026 scrape:** index **3,637** (same count as 22 Sep; six ids rotated into the list). Ingest **+6** pool ids after fetching missing tooltips. **397** nether tooltips re-fetched where the listview armor/DPS no longer matched `items.json` (mostly PvP / rank-set pieces). Re-ingest merged stats; `client_item_overrides.json` pins untouched. All nine classes × every spec re-scored. New pick on lists: **Death Prophet Spine** (274158) Enhancement shaman MainHand @ 26. Other new ids (274042 belt, 282012 hands, 282019 neck, 282658 back, 284702 sword) scored but did not take top-3 yet.

**27 Sep 2026.** Spec picker is no longer session-only. A manual pick is stored on `GearQuestForeverCharDB.specPick` and survives `/reload`. Talent tree (most points) is used only when this character has not picked a spec. Simulation preview still has its own spec.

**Jewelry and held items with kind `?` do not score.** Wowhead Forever subclasses: neck `-3`, finger `-2`, trinket `-4`, cloak `-6`, held `-5`. `ARMOR_SUB` maps those to `Misc` for **new** rows. Ingest does **not** overwrite `kind` on an id already in `items.json` (`kind` is not in the update field list). Do not mass-edit the leftover `?` rows. Hand-patched only:

- **Snake Eye Kaleidoscope** (273088) neck, `kind` Misc, +1 str/agi/sta/int/spi and `resist` 5. Boss pin: Lady Anacondra, Wailing Caverns. On neck lists from req 17 (level 20 Enhancement Tank Horde: rank 2 behind Scout's Medallion).
- **Heart of Alterac** (283254) held, `kind` Misc. Limited top-3 only (Guardian around 34–39, Destruction and Arcane Battle Mage at 34). Source still unknown. Do not invent a drop.

**Boss pins** live in `pipeline/data/forever_boss_sources.json`. `apply_pinned_boss_sources` runs after `source_from_row`, which would otherwise clear zone and instructions on every id ≥ 200000. A later ingest must keep that call. Ruins of Lordaeron: Witherfang, The Baron, Viktor the Vile, The Abandoned, Bjork, Rath'Mael. Hall of Thanes: Faldrim Anvilmar, Magmatus, Plunder, Durgen Dirgehammer. Kaleidoscope is on the same pin list. Wowhead renamed **Rotmender's Leggings** (271207) and **Rotmender's Treads** (271214).

**Coldspire Staff** (271215) is Rath'Mael's drop, required level 19. The Forever tooltip is +13 Frost Resistance and +32 frost spell damage. It does not have the old "damage and healing by up to 26" line. Drop chance 29.69%. Frost, both factions, stays rank 1 at 19 (score 29.83). Enhancement Alliance 19-20 is rank 23 (score 272.78). Priest, druid, and warlock were re-scored without that healing and generic spell-damage line, and the staff left their lists.

**Coldflame Saber (276631)** is on the same pin list: `boss_drop`, Baron Silverlaine, Shadowfang Keep. It was `world_drop` with "Source not listed yet" because the listview names no source. The Blade of Silverlaine it is made from drops there too. The log description adds `Use: Combine the Blade of Silverlaine and Imbue Blade.` The hover is the client tooltip, and that combine line is added on it. A re-score reads the pin from `sources.json`, so the generated mage file does not need a hand edit after one.

**Faction zone pins** live in `pipeline/data/forever_faction_zones.json`. `apply_pinned_faction_zones` sets `zone` only. `zone_ok` is what gates the faction; quest text that names Stormwind does nothing if zone is null. Stormwind City and Teldrassil are Alliance. Thunder Bluff is Horde. Wailing Caverns is both.

- 279868 Duty Bound Leggings, 279869 Remembrance Armor → Stormwind City (Bloodied Insignia, General Marcus Jonathan). Horde must not see them.
- 281250 Forest Oracle's Cloak → Teldrassil. `kind` is `Misc`, so it can score.
- 270008 Heat Resistant Mitts, 270009 Safety Boots → Thunder Bluff (Serpentbloom, Apothecary Zamah). Alliance must not see them. Instructions may still mention Wailing Caverns; the displayed zone is what gates.

**Clicks.** Do not parent a fullscreen mouse catcher to `UIParent`. `GearQuestPopupDismiss` exists only under `CharacterFrame`, and hides when that frame hides. Log list and detail scrolls use `SetClipsChildren`. Scroll children are not mouse-enabled. Tracker and log rows outside the visible scroll have mouse off and a shrunk hit rect. Opening the profession book (`TRADE_SKILL_SHOW` / `CRAFT_SHOW`) drops the log from DIALOG to MEDIUM so the book receives clicks. Clicking the log calls `BringLogWindowToFront` and puts it back on DIALOG.

**Chat.** Some `CHAT_MSG_LOOT` / skill lines are secret strings during a boss pull. `ExtractItemIdFromChatMessage` returns before `:find` when `issecretvalue(msg)`.

**Completed tab.** Once `byId` exists, `GetEntryById` must not walk `self.entries` (~467k). A miss is a stale saved id. `CollectCompletedBySlot` walks obtained hunts once. `MarkEntryObtained` does not record every sibling band from `GetEntriesByItemId`.

**Worn gear beside the hunt tooltip.** After the hunt tooltip, `ShowEquippedCompare` fills `ShoppingTooltip1` / `2` from `GetInventorySlots`. Finger 11+12, Trinket 13+14, other slots one. Gold line `Currently equipped`. Empty slot shows nothing.

**Obtain toast is once per item.** `AnnounceObtained` runs only from `MarkEntryObtained`, and only when that item id was not already in this character's `obtainedItems` and was not in `ownedAtLogin`. The first time it is in bags or equipped. Unequip and re-equip must not toast. `ToastReequippedUpgrades` is gone; do not toast from `PLAYER_EQUIPMENT_CHANGED`.

**Obtained is this character.** `GearQuestForeverCharDB.obtainedItems` is the record. Do not read or write `GearQuestForeverDB.obtainedItems` for a new obtain. Another character's copy stays on that character. **Hammerbone** on a druid stays on the paladin's Active list. Bags and gear on the character you are logged into still hide it here. The (i) list never used the account map.

**Spec switch does not scan gear.** `SetSelectedSpec` refreshes the UI and does not call `CheckAutoCompletion`. Completion is by item id (`obtainedItems`). A hunt already completed on this character is completed on the new spec immediately (`IsEntryObtained` checks the item id) and does not toast. A piece you are wearing that was never recorded stays on Active until the next bag update, equip change, or login scan. That scan marks it completed. No toast if `ownedAtLogin` or `obtainedItems` already has the id. A random-enchant hunt still needs the matching suffix.

**Finger gap (shaman, levels 9–14):** the old Alliance-only curated paladin and warrior rings are gone. Those classes' 1–9 rings come from the scorer for both factions. Generated shaman Finger starts at 10 with **The 1 Ring (8350)**, which 404s on Forever and is pruned. Jewelcrafting is not in the Forever client. Woven Copper Ring and the rest of that catalog are not hunts. Horde enhancement rings that exist are Bounty Hunter's Ring (5351, Barrens) and Ring of Scorn (3235, Silverpine) around 15. Do not toast “ring slot eligible” unless `SlotHasHunts("Finger")`.

**28 Sep 2026 (v0.2.15-beta).**

- **Profession book performance.** Do not paint green BiS arrows on the trade skill or craft windows (recipe list or detail icon). Switching profession tabs or crafting used to call `RebuildCache()` on every `TRADE_SKILL_*` event and scan every recipe via `CacheTradeSkillRecipes()` — full-slot rescans on each tab change. Arrows stay on loot, vendors, quests, and loot rolls. `Indicator.lua` only hides profession overlays now; no cache rebuild on profession events.
- **Owned gear and the log.** If you already have a top upgrade in bags or equipped, it is hidden on the **Active** list (less clutter). Auto-complete still records it on **Completed** when you enter that level band or on login scan. Real **`PLAYER_LEVEL_UP`** invalidates bands and runs `CheckAutoCompletion`. Preview / simulator level changes do the same via `Preview:SetLevel` (they do not fire `PLAYER_LEVEL_UP`). Simulator: typing a level only updates the hint until you click **Simulate** (or Enter in the level box); that applies preview and refreshes hunts.
- **Snake Eye Kaleidoscope (273088).** In generated data for all classes/specs from character level 17 while it stays in the top three neck picks for that band; it is not shown below 17. If you are already wearing it, Active hides it; Completed should list it after auto-complete. Re-score is not required for the item itself; `items.json` kind is `Misc`.
- **Horde faction leaks (runtime).** `Data.lua` `EntryMatchesPlayerFaction` denies one-faction zones on entries (Stormwind City on Horde, and the mirror), and tightens backfill and source-filter pools with `EntryMatchesPlayer`. Rune Broker relics are not a faction leak to repair. They are not hunts. `eligible()` rejects the alliance, horde, and both id sets, and any npc named Rune Broker. Do not put those rows back on one faction's list.

**27 Sep 2026 (v0.2.16-beta).**

- **Log header.** `GearQuestWindowTitle` in `Log.lua` is `GearQuest Forever v` plus `GQ.VERSION`. Every release bump of `GQ.VERSION` (and the TOC `## Version:`) updates the band. Do not hardcode a second version string in the title. See `RELEASE.md`.
- **Source filter must not duplicate Completed onto Active.** The same item can exist under several generated hunt ids (level band vs the wide filter pool). `IsItemIdObtained` is true if any hunt id for that item is in `obtained` or a completed hunt, or `obtainedItems`. `ShouldHideFromActiveList` also hides an item whose list key is already on **Completed** for that slot. With a filter on, Active starts from the normal top upgrades / notables / tracked hunts (source-gated), then backfills from `GetFilteredTopForSlot` only while the slot has fewer than 3 rows. Example: level 20 Beast Mastery, World drop unchecked, **Snake Eye Kaleidoscope** stays on Completed only.
- **Filter toggles stay cheap.** Do not bag-scan or walk every sibling hunt id per row in the wide pool. `EnsureActiveListCaches` builds completed keys, obtained item ids, and a bag/equip id set once per class/level/spec/faction. `GetFilteredTopForSlot` uses `EntryHiddenFromActiveFast` and caches per slot until `InvalidateSourceFilterCache`. Checkbox clicks call `ScheduleListRefresh` (debounced), not a synchronous `Refresh` plus a full indicator rebuild in the same frame. `InvalidateQueryCache` also drops the filtered-top cache.
- **`/gq wipe data` then sim up.** Wipe clears this character's progress. Obtained items are `GearQuestForeverCharDB.obtainedItems`. Do not read `GearQuestForeverDB.obtainedItems` when hiding an Active hunt, and do not write a new obtain into that account map or `completedItemBackup`. Another character's copy stays on that character. A jump from 10 to 20 does not pass through earlier bands, so wipe and `Preview:SetLevel` call `ScheduleAutoCompletionCheck(true)`. That path records owned hunts with `minLevel <=` effective level (class/spec/faction via `EntryMatchesTrackedHunt`) and **does not toast**. It looks up `GetEntriesByItemId` for items already in bags. It must not walk `GetClassSlotEntryList`.
- **Toasts are the current list only.** Bag, equip, loot, and a normal level-up call `CheckAutoCompletion()` with no reached-band scan. Complete and toast only top upgrades, the notable, and a tracked hunt that still `EntryMatchesPlayer`. A filter or a play style does not change that list. A rank 6 that is only showing because of a filter does not toast. Tracking it does. Hovering **Track** says so. A level 20 Enhancement shaman looting **Calico Cloak** (level 9 back) must not toast or complete it. Do not treat `GetCandidatesForSlot` as the list. The full catalog walk on `BAG_UPDATE` was the dungeon `Log.lua` "script ran too long" error.

**28 Sep 2026 (v0.2.17-beta).**

- **Spec weight tooltip.** Hover the spec name or icon. `GQ.Compare:GetEffectiveScoringRows` reads `GQ:ScoringClassTable` for the level on screen: `GQ.ScoringWeights` (`weights.json`) from 1 through 59, and `GQ.ScoringWeights60` (`weights_60.json`) at 60. It does **not** apply `GQ.ScoringLeveling`. The hover is the raw grid, same as that level's Google Sheet tab. Custom specs on the tooltip use `GQ.Custom:SheetWeights`. Do not show `GQ.StatWeights` (Compare.lua reorder table). Weapon `dpsWeight` / `dpsWeightRanged` are extra rows. Regenerate with `node scripts/generate-stat-weights-lua.mjs` after a weight edit. `sources.json` must stay ASCII JSON (`ensure_ascii=True`); `score.py` opens it with the Windows default encoding and rejects raw UTF-8.
- **Enhancement intellect.** `weights.json` Enhancement `int` was **0.6** in this pass. An older scorer multiplied intellect below 60. That multiply is gone, and the sheet number is the score. The scorer does not turn intellect into attack power; Mental Dexterity lives only in this weight. Enhancement Tank `int` stays the sheet number. Shaman was re-scored and `Data.Shaman.generated.lua` plus the early 1–9 file were copied. Do not `reemit_all.py` for this. Superseded 11 Nov 2026: intellect is **0.7**. See v1.1.4. Later the live row is **0.75**.
- **Wolfsbane (267369).** Horde Retribution main hand rank 1 from level **20 through 26** (score 124 vs Hammerbone 103 at 20). Pin in `client_item_overrides.json`: `rlvl` 20, `tipClasses` Paladin, Holystorm proc text. Source is Diplomatic Incident, Danitha Morr, Bandarion Keep, Tirisfal Glades (`sources.json` `gateLevel` 20). Tirisfal is a Horde zone, so Alliance never sees it. Warrior was re-scored after the class lock so Arms/Fury/Protection no longer list it. The paladin hunt file is `Data.Paladin.generated.lua`. Levels 1–9 are `Data.Paladin.Early.1to9.generated.lua` and do not include Wolfsbane.
- **Memory.** The full layout, the packed format, the functions that read the other faction, and a change checklist are in [docs/ADDON-DATA-LAYOUT.md](../../docs/ADDON-DATA-LAYOUT.md). Do not list class hunt files in `GearQuestForever.toc`, and do not put those class addons in `## OptionalDeps` (that loads every class before `Core.lua` sets `_G.GearQuest`, so each file errors and the hunt list stays empty). Each class is a load-on-demand addon `GearQuestForever_<CLASS>` (`scripts/stage-class-addons.py` copies the lua and writes `AuditTips.lua`). Login loads the player's class only. `Preview:SetClass` expands the simulated class. Your class and the class on screen keep their expanded rows. Switching to another sim class drops the previous one's expanded rows (`ReleaseIdleHuntClasses`). The addon stays in the memory list until `/reload` (WoW cannot unload it). The repo class files keep the row arrays. Staging (`scripts/stage_pack.py`) writes each pick table as `<picks>Packed`: one text line per row, grouped by faction, with the slot, spec, and named fields as indexes into small shared tables. The score token is copied as written, so it reads back as the same number. Staging fails if unpacking does not give back every row exactly. The adapter still reads a raw row array, so an unstaged copy works. Only the faction on screen is expanded (`HuntFactionFor`): the class on screen uses the Simulator faction, and your own class, while another class is simulated, keeps your faction. Every Simulator change calls `SyncEffectiveHuntData`, which expands the class on screen for that faction, drops the other faction's rows, drops idle classes, and rebuilds the index. Custom-spec copies follow the rows they were made from. Hunt ids stay `gen:<class>:<item>:<slot>:<minLevel>:<spec>:<faction>`, so saved progress keeps its ids. Code that needs the other faction reads the packed text: Lookup reads it in 2000-row slices while its tab is open and holds those entries for `GetEntryById` (`HoldDetachedEntries`), so Track works from Lookup; `GearScoreMissText` still says Not ranked for your faction (`UnexpandedRowSpecs`); `LinkIsGear` counts those rows; dismissing a completed hunt also dismisses the other faction's ids (`UnexpandedItemEntries`); `IsItemIdObtained` reads the item id from a saved id of that faction. The Completed prune does not delete a saved id of the faction that is not expanded (`IsUnexpandedHuntId`), and it waits while a custom spec is still scoring. The generated files are sorted by spec, then faction, then slot, level, and rank, so Lookup's item rows list the same pieces as before and its slot header is the same. Hunt rows share one fact table per item (`CopyEntry` copies the fields a later write must clear). `Expand` does not fill a second pipeline-score table, and `BuildIndex` does not build `byClass`. `byClassSlot` stays. Custom spec weights and `ScorePiece` were not changed. The repo `Data.Coordinates.generated.lua` stays one spot list per item. Only the staged copy shares them: identical spots become one table and identical spot lists one list (`share_coordinates`), and staging fails if any item's spots read back different from the repo file. Every reader of a spot list is read-only. Do not write into a spot or a spot list at runtime, because another item shares it. Do not intern coordinates at runtime. That pass was tried and removed after world-drop pins looked gone. The main `foreverAudit` keeps `status` / `name` / `quality` for every item. The long Wowhead `tip` for a class item ships in that class's `AuditTips.lua` and is applied when the class loads, so hunt tooltips stay the Forever text. Curated Data.lua items that are not in a class file keep their tip on the main audit.

**11 Nov 2026 (v1.1.4).**

- **Enhancement intellect.** Raw **0.7**, not doubled through 60. See the live paragraph above. Shaman was re-scored. Enhancement Tank was not.
- **The Tempest's Weapons are shaman.** Rage of the Storm (280604), Tidebringer's Claw (280605), Lightning's Grasp (280607), and Elementalist's Guard (280696) are the Call of Air rewards. The tooltips have no Classes line and `allowClass` is -1, so retribution was ranking the mace first at 30 and the shield on the off hand. `score.py` `TEMPEST_WEAPON_IDS` forces the shaman class bit. `ingest_forever_wowhead.py` `apply_tempest_quest_class` writes `questClasses` 64, because a listview ingest stores 0. Paladin, warrior, druid, and hunter were re-scored. Shaman keeps all four. The pins stay Call of Air: Alliance Ironforge 46.2, 13.0 (94789), Horde Orgrimmar 37.4, 37.2 (1531) and Thunder Bluff 24.2, 20.4 (1532).
- **Ceremonial Mallet (279885) still says no prequests.** A Tale Spun Around the Fire (96078) is stored as chain 1 because Wowhead's series box is only that quest. The quest continues The Drowned City: Kin'weelay at Grom'gol after The Vile Reef and Locating the Lost City, then the etchings go to Master Gadrin in Sen'jin. The choices are Ceremonial Mallet, Sacrificial Sword (279886), and I'lalai Flayer (279887). The earlier quest ids were not stored. Do not leave the parchment on "No prequests" once those ids are known, and do not invent the ids.
- **Knight pages.** `GQ.LocaleGuidePages` is 13 pages in deDE, frFR, esES (also esMX), ptBR, ruRU, ukUA, koKR, zhCN, and zhTW. Bold words are the existing `L[]` button labels. The language pack loads on `ADDON_LOADED` when `settings.locale` is not the client locale, which is after `PortraitGuide.lua` has already run. `ApplyLocalePages` runs again from `Refresh`, or the parchment stays English while the title and the button are already translated. The voice files stay English. Guide-17 is the Tracked page and has `-v2` and `-v3` takes. The default loudness step is 2. A missing variant plays the quiet original.
- **Log.lua locals.** A file-scope `local` at column 0 stays active until the end of the file. WoW's limit is 200. Crossing it fails the whole file with "main function has more than 200 local variables", and then `Minimap.lua` never loads, so the minimap button cannot open the log. The file is at 191. Do not add a file-scope local without removing one. New helpers go on `GQ.Log` as `function GQ.Log.Name(...)` — never `GQ.Log.GQ.Log.Name`. A replace-all that prefixes `GQ.Log.` on definitions caused the v1.2.5 open-log regression. CI: `check_rules.py`, `tests/addon/test_log_lua.py`.
- **Version notice.** `GQ_Version` is one addon message to GUILD after login. A higher `X.Y.Z` prints once, even when Hide chat messages is on. It does not go through `GQ:Chat`. Since v1.5.4 Hide chat messages is on by default.
- **TomTom.** `PlaceForeverPin` returns after `TomTom:AddWaypoint` and clears a Blizzard user waypoint. Each Show on map adds one TomTom pin and leaves the earlier ones.
- **(i) list.** `ShowSlotRankTooltip` writes Equipped only on the full-slot list, matched by inventory id and suffix. Two rolls of one item share an entry id. `GetSlotRankList` and `BuildCollectWeaponPool` keep both, keyed by `RankListSeenKey` (the id plus the suffix). The worn roll is the row that says Equipped. The same row prints the raw `pipelineScore` in parentheses after the 0–100 index. Hunt rows and the parchment do not.
- **New Forever pieces.** 37 gear ids were ingested and all nine classes re-scored. Named sources: Flightblade Throwing Axe (13173, War Master Voone), Blackmaw Reclamation rings 260216–260219, Plague Defiled Buckler (276456, Black Guard Swordsmith), Zarla's Snack Pouch and Beastbond Robe (276744, 276745, Blazeroar), Heartflame Gauntlets and Cinderedge Crescent (280028, 280029, Cinder), Horns of Varrox (280076), Furbolg Rib Protector (280084, Sabella No-Eyes). The rest of that batch stayed Unsourced. Do not invent a dropper. 8663 Mithril Insignia is a blacksmithing quest item and stayed out.

**15 Nov 2026 (v1.1.7, target tooltip corrected in v1.1.8).** Do not undo these.

- **Recovered Forever items.** v1.1.6 had **1,412** audit rows `status="missing"`. **751** of those now resolve on dataEnv 16, so the audit has **10,372** ok and **661** still missing. The row count stayed 11,034. Dragon's Eye (10829) is 15 spirit, 13 healing, 4 spell damage, required level 51. Woodseed Hoop (17768) is 10 intellect and 6 damage and healing. The audit, `Data.ItemStats.generated.lua`, and `items.json` were written from those tooltips, then all nine classes were rescored. Do not rescore from the old stored rows. Blessed Prayer Beads stay unpriced.
- **Coordinates.** `Data.Coordinates.generated.lua` was patched for recovered ids that already had a real place in the local cache. Do not call `emit()`. Creature-less world drops above level 15 still have no pin. **Guise of Battle** (287011) has never had one, including in v1.1.6. Do not invent a camp, and do not pin it in Elwynn or Durotar.
- **Target tooltip.** `MobDrop.lua`, `Data.MobDrops.generated.lua`, and `Data.WorldDropOpenChance.generated.lua`. Mousing over a creature, vendor, trainer, or quest giver lists up to three pieces that unit drops or sells. A line appears only when the piece is on this level's hunt list and `GearScoreArrowDelta` is positive, or the slot is empty. A downgrade stays off. Being on the list is not enough, and "not the item worn" is not enough. That second test shipped a downgrade onto the tooltip in v1.1.8's first draft. Do not put it back. The comparison is the item tooltip's number. Do not write a second one, and do not drop a real upgrade because the worn piece has no stored hunt score. Rings and trinkets compare to the weaker piece when both are filled. One empty ring or trinket slot is an upgrade. An older band stays off. Cloudy Skyforged Pauldrons is rank 19 for Beast Mastery at 40–41 only. It is not rank 21, and it is not Failed Flying Experiment. The line prints the rank, the item, the slot, the white index, the green arrow, and the green comparison number (`GearScoreDeltaText`). Never the arrow without that number. The three lines are the biggest upgrades. A mob you can attack also gets a second header, Your top world drops from this mob:, with up to three generic world drops by the same test. A generic world drop names no creature, so its stored range (World drop around level 42-52.) decides: the mob's level from the tooltip has to be inside it. A world drop with a named dropper stays on that creature's own rows and is not repeated. Friendly units, players, and pets get no world-drop lines. Hide unit gear tips hides both headers. Otherwise both headers stay off the tooltip until Shift is held, for every player, and the tooltip ends with one grey line instead, Hold Shift to see BiS items from this NPC, only when that unit has lines to show. Pressing or releasing Shift while hovering draws the tooltip again on the next frame (`MODIFIER_STATE_CHANGED`, then `RefreshData`). The grey hint flag is cleared whenever the tooltip clears, so remember the unit until the tooltip hides. **Show unit gear without holding Shift** (`settings.unitGearAlwaysShow`) lists the lines without Shift. Do not walk `genericWorldDropRanges` or a mob level's `worldDropIdsByLevel` list from the tooltip. World-drop lines ask for at most 10 generic world drops per slot on this level, class, faction, and spec, one slot a frame. A level, class, faction, or spec change starts that pass again. Zoning does not. **Hide unit gear tips** does not start the pass. Checking it drops a list that was already built. Unchecking it lets the next mob tooltip start that list once. Show unit gear without holding Shift does not start or rebuild it, and the tooltips preview does not either. The list is built once for this level, class, faction, and spec. When the pass finishes, refresh the open tooltip. Named mob, vendor, trainer, and quest lines do not wait on that pass. A hover is answered from a cache: the pieces a unit answers for are kept per level, spec, class, and faction, and the lines per worn gear on top of that. A blacksmith trainer walks every crafted hunt of that profession, and walking it again on every hover froze the game for a moment. An answer that waited on a worn piece the client had not loaded is not kept. **Disengagement Ring** (276202) is finger rank #8 for a hunter at 44 and beats Seal of Sylvanas and Monkey Ring, so Friz Frazzlespark lists it with the green number. A piece he sells that scores worse stays off. Hunts settings hides the lines (`settings.hideUnitGearTips`). The sentences are `GQ.L` keys in every locale. The unit token from a world-cursor tooltip (a dungeon nameplate, a mouseover inside Wailing Caverns) is a secret string. Do not pass it to `UnitExists`, `UnitIsPlayer`, `UnitGUID`, or `UnitName`. Read the name with `GQ.PublicText` from `GetUnit`, the tooltip data line, or the first painted line. When that text is secret too, add no lines and do not error. That is every unit inside a dungeon, world drops included. A quest giver outside who sends you into a dungeon still lists its rewards. Every line drops a hunt this character has obtained or removed, read on each hover so a looted piece leaves without waiting for the cache.
- **Two-hand against the pair.** `TwoHandCompetesWithPair` and `WeaponLoadoutPipelineDelta` compare a two-hander with the main hand plus the off hand, including a shield, and a one-hander with a worn two-hander. That is the arrow and the score bar. The white 0–100 number uses the same score as the hunt rank (`WeaponCompareScore`): the piece itself, or a one-hander plus its best off hand on a spec that pairs them. The highest of those scores is rank #1 and reads 100. A band that starts later does not outrank a higher score. Beast Mastery Horde at 44 keeps the off hand on 44–44 and the two-handers on 43–46, and Eyegouger (9480, 25.09) is rank #1 ahead of the off-hand band. The shield is not on that scale.
- **Hunter dual-wield pair (20+).** After Dual Wield, a One-Hand weapon ranks on both **MainHand** and **SecondaryHand**. An Off Hand weapon ranks on **SecondaryHand** only. A Main Hand weapon ranks on **MainHand** only. `route_for()` takes the best **two distinct** off-hand weapons as the dual-wield route, plus a Main Hand weapon from the main-hand list. In game, `WeaponCompareScore`, `HunterDualWieldPairScore`, and `BestDualWieldPartnerFor` add the best partner from the off-hand list so the merged **Weapons** filter and the 0–100 index compare **1H+1H** against a two-hander. Beast Mastery and Marksmanship main-hand rank rows stay two-hand-first. Survival from Dual Wield ranks a one-hander with its best off-hand partner against a two-hander, and the shared weapon cap keeps that pair winner on the main-hand list. A Main Hand weapon, a One-Hand weapon, and an Off Hand weapon are one-handers. A two-hander stays in the main hand and is never paired. Before Dual Wield at 20 a hunter wears one weapon, the off hand stays empty, and no rank adds a second one-hander. A hunter weapon band does not cross level 20. The stored score stays the piece. Off-hand rows use the combined score. Re-score hunter after changing this.
- **Memory.** Shared hunt-row facts, dropped player-class picks, no duplicate score table, no `byClass`. See the 28 Sep memory paragraph. Weights were not retuned for this.
- **Notables are gone from the addon.** `GetNotableForSlot` and the shelf are not in `Data.lua` or `Log.lua`. Hunt order is unchanged. `score.py` still has an empty `notable` dict. Do not rescore to delete it, and do not put the shelf back.
- **Other-camps (i).** The last coordinate line is its own text, and the icon anchors to that line's right edge. A guessed wrap offset left the icon in the blank space under "(a farming spot)". It still shows only when there is more than one spot.
- **Completed quest, reward not taken.** The hunt stays on Active, the row is red, and the parchment says the quest is no longer obtainable. Obtaining the reward still moves it to Completed.
- **Level-up** is unchanged. See Staying smooth. One slot per frame, an idle frame between slots, and the weapon lists sliced on a ding only.

**15 Nov 2026 (v1.1.9).**

- **Secret unit mouseover.** A world-cursor tooltip inside a dungeon, including Wailing Caverns, returns a secret unit token. `MobDrop.lua` `AddUnitGearLines` must not pass that token to `UnitExists`, `UnitIsPlayer`, `UnitGUID`, or `UnitName`. That call threw `bad argument #1 to 'UnitExists'`. Read the name with `GQ.PublicText` from `GetUnit`, the tooltip data line, or the first painted line. When the name is secret too, add no lines and do not error. The upgrade test from v1.1.8 stays.
- **Portrait pulse.** `PortraitGuide:StartPortraitIntro` pulses the circular gold wash on the knight, the same wave as Play style (`0.5 - 0.5 * cos(t * 1.4)`). It runs until the guide opens. `GearQuestForeverDB.ui.portraitBlinkSeen` keeps it off after that. Hover still shows `hit.glow`. Do not pulse it again, and do not hide the hover light.

**14 Nov 2026 (v1.1.6).**

- **Worn gear is not a score of 0.** See the score-bar paragraph above. Blessed Prayer Beads (19990) stay off the lists. procs.classify does not read "by up to N", so the stored use scores 0 and never enters a list. The live tooltip is 7 shadow resistance, equip 11 healing and 4 spell damage, and a use that heals for 583 to 713 on a 5 minute cooldown. Do not treat that 0 as a judgment that the trinket is weak. Dragon's Eye and Woodseed Hoop left the missing list on 15 Nov 2026. See that section. Do not put them back on a 404.
- **Hunt color follows the client.** GetItemQualityForDisplay prefers GetKnownItemQuality. A stale rare audit must not keep Sprightring Helm blue on the list.
- **Twisted Evils was rescored after the green tooltips.** Acumen Robes (17775), Sprightring Helm (17776), Relentless Chain (17777), and Hulkstone Pauldrons (17779) are uncommon. Shipping the green stats without a rescore left the rare scores in the hunt rows: Sprightring 22.47 rank 1 for Combat. The green stats score 16.86, and Combat ranks the helm 12 at 41-43. Hulkstone 36.06 rank 1 for Arms, now 23.91 rank 6 at 40-41. Acumen Robes 47.26, now 35.21 and holy rank 9 at 40-41. Relentless Chain left Beast Mastery. Do not ship a tooltip stat change until every class that lists the id has been rescored.
- **A random-enchant list name keeps the jackpot suffix.** Sentinel Cap, Cutthroat's Hat, and Archer's Cap of the Monkey are the Beast Mastery roll. Do not strip it.
- **No Dungeons** hides a quest reward when any step up to the reward sends you into an instance (ChainEntersInstance, Data.InstanceQuests.generated.lua). A chain that starts outside still hides. World drops stay.
- **Map pins.** Scale is the Hunt settings percent (50-150, settings.mapPinScalePercent) divided by the canvas scale. Do not SetIgnoreParentScale. OpenMap zooms the canvas, and ignoring the parent scale makes the icon gigantic.
- **Bear weapon DPS** stays **4.9**, the same as cat. On-hit procs score in form. v1.1.5 had shipped bear at 2.52 with procs off. Heavehammer at 24 for bear stays 153.64.

**12 Nov 2026 (v1.1.5).**

- **Cat and bear weapon damage.** `weights.json` feral and bear `dpsWeight` are **4.9**. Balance and restoration stay. `embrace_bonus` still forces the Fang stun to 14 for feral. On-hit weapon procs score in cat and bear. The form gate is gone. Druid was re-scored. At 30 a Horde cat ranks Ceremonial Mallet, Viscous Hammer, Striking Staff, then Manual Crowd Pummeler.
- **Whitemane's Chapeau (7720) and Jumanza Grips (18083).** Stats are the dataEnv 16 tooltip above. Priest, mage, warlock, druid, shaman, and paladin were re-scored. Holy cloth `armorClass` keeps both off the kept eight. Do not score the chapeau's revive line.
- **Named craft sources.** The finished piece stays `profession`. The plan page's seller or dropper is the next sentence. Do not store `zone` `The Barrens` or `npc` Pawani on a pattern Daniel Stitchsong also sells. That Horde zone removed the hunt from Alliance, and the worn piece scored 0. Brawler's Leather Hood (252504) is Leatherworking 100, both camps, no zone. A page that rewards the pattern from a quest stays profession. The next sentence is `Reward from the quest "Name".` Moonglow Vest (6709) is Alliance. The Orgrimmar blacksmith quests (7913-7917) are Horde, and those crafted ids are in `quest_faction.json`. A pattern that drops from many creatures uses `The {Profession} pattern is the drop.` A short list uses `The {Profession} pattern drops from`. Edge of Winter (17704) is found in Smokywood Pastures Special Gift. A page that has not been read stays the craft skill line. A crafted Protector's, Sentinel's, or Champion's piece shares its name with a PvP rank. `pvp_side` skips a profession source, so both factions keep that craft. A vendor or quest piece with the same name stays on its faction. Guise of Battle (287011) is `world_drop` with no npc. Idol of the Heckler (213594) stays unsourced.
- **Medallions.** `reqRep` Honored: Warsong Outriders on 19534–19537 and 20442, Silverwing Sentinels on 19538–19541 and 20444.
- **Donations.** Settings section `donations`, under The GearQuest Community. Copy target `https://buymeacoffee.com/weber8210`. The body is one `GQ.L` key in every locale file.

**7 Nov 2026 catalog.** Wowhead Forever listed 196 pieces that were not in the addon. All 196 return a classic nether tooltip 404, so all of them are stamped New in Forever (`new_in_forever.json` is 2,985). 33 are quest rewards and 163 stayed Unsourced. The gear list named no drop, seller, or recipe for those 163, and no farm was invented. They were added to `classic_item_ids.json` so the score pool keeps them, then all nine classes were rescored with `GQ_NO_GUIDES=1`. Weights were not changed. Wicked Ritualist's Kris (273832) is a quest item and was not added. Nine stored ids that are missing from the live gear list stay: Phoenix Bindings (210781), Invoker's Mantle (215365), Invoker's Cord (215366), Turtle Scale Gloves (217270), Golden Scale Gauntlets (217273), Greater Mystic Wand (217287), and the three Leafre rings (274978, 276765, 285326). A missing list row is not a 404. Leafre's Ring of Precise Spell Power stays required level 60.

Quest rewards and the pickup level. Horde 30, A Tale Spun Around the Fire (96078), the last step of the Drowned City chain: The Vile Reef (629), The Gurubashi Legends of Old (95748), Locating the Lost City (95770), The Drowned City (95775), then A Tale Spun Around the Fire. The pin is the first step, Stranglethorn Vale 32.2, 27.8: Ceremonial Mallet (279885), Sacrificial Sword (279886), I'lalai Flayer (279887). Alliance 30, Findings for the Explorer's League (95799): Ancient Voodoo Pouch (279880), Intrepid Explorer's Chainmail (279881). Alliance 30, The Web of Magic (95798): Apprentice Sorcerer's Slacks (279878), Rune-Etched Epaulets (279879). Alliance 35, The Lost Tablets of Will (1139, no series): Medal of Valor (270095), pin Ironforge 76.4, 10.8, required level 35. Horde 36, Death to the Executioner (95433): the series through the reward is Rise Up! (95432) then Death to the Executioner. Later steps stay off. Thud Hammer (275011). Horde 36, Farholde Scouting Report (93971): Head-Harvest Crossbow (275040), Bloodied Sash (275041), no pin. Alliance 36, Fit for a Princess (95913): Apple of My Eye (95561) then Fit for a Princess. Stepped Out is after the reward. Fur-Lined Bracers (274931), Coyote Hide Wraps (274932), no pin. Horde 36, Jom-jom's Escape (94556): Jom-jom's Gabbar (274952), chain 1, and the page names no giver and no coordinate, so there is no pin. Alliance 36, Preventative Measures (95064): Farholde Horns (274959). Alliance 36, The Rog'mar Situation (95066): Orc Bone Bow (275052). Alliance 37, The Hidden Chamber (2240): Guardian Staff (270078), pin Ironforge 73.8, 13.0, faction Alliance. The earlier quest 2398 has no stored name, so the chain line stays quiet. Horde 38, A Token of Vengeance (94975): Semblance of Twilight (267090). Alliance 38, Drop the Hammer (94926): Pauldron of Order (275036). Alliance 38, Dunston Checks Out (94927): Prisoner Handwraps (275021), Bolder'ok Loincloth (275023), Dunston's Ogre Duster (275025). Horde 38, Gordunni Cobalt (2987): Orwin's Axe (287073), chain 1, pin Feralas 75.6, 44.2. Tome of Twilight, pickup 39. Alliance 94984 is A Small Favor (94907) then Tome of Twilight: Twilight Initiate's Belt (279854), Torn Cultist Cloak (279855). Horde 94972 has no series: Indoctrinated Choker (279859), Convert's Bindings (279860). Both 40, Eye of Mugg (Horde 94968, Alliance 94982, no series, no pins): Bigger Rock on Bigger Stick (279480), Rock on Stick (279852), Stick No Rock (279853), required level 40. Both 43, Tiara of the Deep (2846), chain Tabetha's Task (2861) then Tiara of the Deep: Dank Shoulderpads (270098). Four trainer pins: Undercity 84.4, 11.0, Ironforge 26.4, 9.4, Stormwind 38.4, 79.4, Orgrimmar 37.8, 86.6. The log shows the closest of the viewer's faction. Both 44, Divino-matic Rod (2768, chain 1): Magister Cowl (270099), pin Tanaris 52.4, 28.4. Both 50, Jammal'an the Prophet (1446, chain 1): Leggings of Freedom and Sorrow (270115), pin the Hinterlands 33.6, 75.2. Required level was lowered from the item-level floor to the quest's Requires level only when the tooltip had no Requires Level above 1. `apply_quest_req_levels.py` runs only in the scrape pass, right after the tooltip write, as the pipeline order says. It never replaces a stated Requires Level above 1, and the `DUNGEON_SET_60` pieces stay at 60.

Stopping the Cycle (98297) rewards Subdued Dragon's Fang (281314), Trusty Sword (281313), and Fallen Dragon's Scepter (281312). Wowhead's series box is empty. The chain is still Old Habits (98223), Crocs of the Sky (98072), Crimson Crate Delivery (98240), Razormaw Needling (98245), Trying Times (98246), This Land Was Their Land (98230), Death to the Dragonmaw (98291), then Stopping the Cycle. Razormaw Needling's own series is the two steps before it. Word to Ironforge (98300) is after the reward and stays off. The pin is the Tattered Spellbook in the Wetlands at 53.4, 54.5, not Howin Kindfeather at 77.0, 45.4. Alliance. Do not write the chain back to 1, and do not move the pin back to the reward giver. `quest_faction.json` marks the three Alliance. A rescore is what drops them from a Horde list.

The Wrath of Rath'mael (92422) rewards Forsaken Greataxe (251533) and Gnarled Necromancer's Staff (251534). Wowhead's series box is empty. The chain is still Rear Guard Patrol (356), Rear Guard Patrol (99156), then The Wrath of Rath'mael. Both earlier steps start with Deathguard Linnea. The pin is her camp in Tirisfal Glades at 65.4, 60.2, not Deathguard Kristof at 65.2, 60.2. Horde. Do not write the chain back to 1.
**14 Oct 2026 index: 3,796** (10 Oct was 3,785). The listview armor column is base armor. Stored armor is base plus the green bonus, so a lower listview number is not a tooltip change. Live dataEnv 16 still matched Violet Sash, Gravewalker Boots, Desperate Barrier (1257), Feralheart Embrace, and Summit Guardian Polearm. Those rows were left as they were.

Eleven ids were new to the index. Jewelcrafting Chisel (271965) and the paladin monster shield (286140) stay skipped. Blackthorne Maul (273830) is a quest objective, not a reward, and stays out. The other ten were inserted from the dataEnv 16 tooltip. Wowhead names no drop, quest, vendor, or recipe for them, so the source is unsourced and the hunt says the source is not listed yet. No coordinate was invented. `build_forever_new.py` stamped the uncached ids. New in Forever is 2,785.

The ten, and where they lead:

- **Firebird Leggings** (286569), cloth legs, requires 43. +14 intellect, +17 fire spell power. Rank 1 legs from 43 through 50 for Fire and Battle Mage (Fire), both factions. Rank 3 legs from 43 through 49 for Destruction.
- **Stone Keeper Spire** (274432), staff, requires 44. 31.72 DPS, +19 stamina, +105 healing, +35 spell damage. Rank 1 main hand at 44 for Holy and Discipline, both factions. Rank 1 for Bear from 44 through 54, rank 2 at 55–59.
- **Moonchaser's Headdress** (283545), leather head, requires 41. Rank 2–3 for Balance around 41–44.
- **Abomination Chain** (274385), neck, requires 37. Rank 3 for Bear necks at 37–44.
- **Well-Worn Pitchfork** (281661) requires 33. **Surveyor's Gloves** (281896) requires 39. **Cliffbreaker's Pauldrons** (284064) requires 47. **Feardred's Gauntlets** (284285) requires 49. **Crown of Maldazzar** (284065) requires 53. **High Priestess's Kilt** (286640) requires 54. They are on the rank list below the hunt's top three.

The Desolace centaur weapons (271794–271805) were refreshed from the same tooltip. Required level is 35. Item level is 38 or 42, and damage and stats are lower than the previous row. **Centaur Spear** is 26.61 DPS, +9 strength, +11 stamina, from Test Your Theory. **Staff of Revelations** is +8 intellect, +11 spirit, +30 healing and spell damage, from Proof of Concept. **Desperate Barrier** stays 1257 armor. **Thrice-Damned Effigy** is the held item from Khan Jehn. Their quest names and pins were already stored.

**28 Sep 2026 index: 3,693** (26 Sep was 3,678). Fifteen new listview ids. Ingest added the seven that had a nether tooltip: Needletooth's Needletooth (282703), Bloodstained Pants (282713), Denmother's Hide (283253), Arcane Charged Robes (284697), Still Water Band (284699), Wyvern Heart Band (285190), Winds of Tanaris (286556). Eight still 404 and are not in the pool: Wail of Death (281600), Fishscale Hauberk (281891), Unmovable Sabatons (284154), Eternally Frozen Band (284253), Budding Leaf Belt (284382), Faerie Dragon's Skin (284383), Ursol'lok's Paws (284573), Snapped Branch Wand (284574). All nine classes were re-scored. **Wyvern Heart Band** is rank 1 finger from 29 through 37 for Arms, Fury, Retribution, Combat, Subtlety, Survival, and Feral, and through 47 for Assassination. The other six did not take a top-3 slot.

A full ingest rewrites sources.json for every id >= 200000. That cleared 162 zones, including Wolfsbane (Tirisfal / Diplomatic Incident became Old Fire-Eye) and dropped Kaleidoscope's hand-patched resist 5. After ingest, restore every source key that already existed and only add new ids. Keep Kaleidoscope resist 5. Client pins stay skipped. Do not rescore from the wiped sources.

**7 Oct 2026 (v0.3.6-beta). Score the stored row only when it matches the tooltip.**

`refresh_forever_tips.py` is the refresh. It reads the live Forever tooltip `https://nether.wowhead.com/tooltip/item/{id}?dataEnv=16` (the item-page database) and writes quality, required level, and stats to `items.json`. The older `nether.wowhead.com/forever/tooltip/item/` feed can lag that page: Talbar Mantle (10657) is uncommon/green on the page and on dataEnv 16, and was still rare/blue on the old feed. Do not reuse `refresh_cache.json` from that feed. The live cache is `refresh_cache_env16.json`. One request at a time, `GQ_TIP_DELAY` default 1.5 seconds. A full ingest is not a refresh: ingest inserts new ids and must not rewrite existing stat rows from `tooltips.json` (that reverted Erudite). It does fill an empty source, and when the listview names a different quest, vendor, dropper, or profession it updates that place and indexes coordinates for those ids. Client pins and Greater Magic Wand **11288** stay skipped. A stated Requires Level above 1 replaces the stored level. A tooltip with no Requires Level line does not. The hunt list hides a piece until the stored required level (Fiery War Axe is 35, so level 30 must not list it). On 7 Oct the previous feed updated **1186** items, then all nine classes were re-scored with `rescore_hunter_shaman.py`. Holy paladin and Beast Mastery / Marksmanship weights in this file are the weights that score used. Do not rescore from a stale row.

**Heart of Disruption** is two City of Dalaran quests that share the name. Alliance quest 92458 chooses Spellguard Pauldrons (279839), Renewing Footpads (279840), or Defender of Dalaran (279841). Horde quest 96984 chooses Battle Spaulders (279842), Enchanted Sandals (279843), or Striking Staff (279844). A Tauren does not see Defender of Dalaran. Those six ids are exclusive in `quest_faction.json`. The dungeon step says Requires level 24. The chain starts earlier, and that first quest says Requires level 30, so the hunts are level 30. Alliance begins at An Alarming Request (92432), Emissary Jacques in Hillsbrad Foothills (48.3, 60.1). Horde begins at Blood in the Streets (92434), Magus Wordeen Voidglare in Tarren Mill (61.4, 20.8). The pin is that start, not Image of Archmage Modera. The dungeon itself has two doors, both in Alterac Mountains (map 1416). Alliance is in front of the city at 14.2, 61.1. Horde is the outside sewer at 8.8, 59.6. Boss drops and dungeon trash in City of Dalaran use those doors. The parchment access line is faction-specific. Alliance starts at An Alarming Request, and Image of Archmage Modera teleports the group in. The dungeon pipe is inside the city, in the sewers at Cantrips & Crows. Horde starts with Key to the City from Magus Wordeen Voidglare, and Heart of Disruption awards the Dalaran Sewer Key. One person in the group needs the key. Defeating Shade of the Archmage and finishing Shrewd Negotiations makes the city guards neutral. Most citizens still will not offer their services. Do not pin Alliance in Silverpine Forest. Modera's quest coordinate is not the door.

**Malignant Root (282283)** is a finger. Alliance Arms and Fury, rank 1 at level **27** only. Source is the rare **Nightveiled Rotheap** in the Wetlands (pins 21.2, 43.2 / 21.9, 43.3 / 23.0, 43.6). Rotheap Inards are party loot at 100%. Turn them in to Rethiel the Greenwarden. The Greenwarden is hostile to Horde, so `questRaces` 77 and `GQ.Data.questFaction[282283] = "Alliance"`. Do not pin the turn-in. The classic nether tooltip 404s, so the reward carries the New in Forever stamp.

**29 Sep 2026 (v0.2.19-beta). Score from the refreshed Wowhead Forever tooltip.**

`pipeline/scripts/refresh_forever_tips.py` re-fetches nether tips for **every
hunt id** (the generated class files) plus the Forever index. The index
alone is not enough: classic ids are absent from it, and that is how Ghostly
Mantle kept a rebuild tooltip. Do not pass a list that is only `index.json`.
`emit_forever_audit.py` runs **before** the re-score, and it keeps the
previous line for jackpot greens and the wand. Then
`rescore_hunter_shaman.py` with `GQ_NO_GUIDES=1` for all nine classes. Do
not `reemit_all.py` from stale JSON. Do not run a full ingest to refresh
tips: a full ingest replaces existing `sources.json` rows for id ≥ 200000.
Restore existing source keys and only append new ids. Re-apply boss pins,
faction zone pins, and `apply_named_drop_kinds` (dungeon bosses stay
`boss_drop`; "(rare spawn)" stays `rare_npc`). Wolfsbane's Tirisfal zone is
hand-maintained. Kaleidoscope (273088) resist 5 must survive a refresh
(`refresh_forever_tips.py` keeps resist when the new parse has none). Client
pins (Coldflame, Silverlaine, Wolfsbane rlvl 20) must not be overwritten by
the nether tip. Greater Magic Wand **11288** is not refreshed: nether still
prints 11.39 DPS. `sources.json` stays ASCII (`ensure_ascii=True`).

**Spell line → stats.** The equal sentence `Increases damage and healing
done by magical spells and effects by up to N` stores **both** `heal=N` and
`damageDone=N`. Do not collapse it to `sp` only. `forever_stats` folds
`damageDone` into `sp` and zeros `damageDone`, so it is not counted twice.
Holy weights: heal 1.0, sp 0.3, `sp_from_heal` 0.3. Mage heal weight is 0
and sp is 1.0, so a mage gets the damage half only. The unequal sentence
`Increases healing done by up to X and damage done by up to Y` is
`heal=X`, `damageDone=Y` (Staff of Westfall: heal 48, damage done 16, from
`rtg41=48` and `rtg42=16`). Nether HTML tags the equal sentence as
`<!--rtg41-->` only. Keep the heal and **add** `damageDone` for that amount.
Skip that special case when `rtg42` is also present, or when the line says
`party`. A green `+N Spell Power` line stays `sp` only. Do not remap every
Spell Power piece into heal.

Checked after the refresh:

| Item | Stored stats | Level |
|---|---|---|
| Staff of Westfall (2042) | int 5, spi 6, heal 48, damageDone 16, 15.17 dps | 14, quest The Defias Brotherhood |
| Golemheart Stave (270228) | sta 3, int 6, spi 5, heal 18, damageDone 18, 11.88 dps | 13, Plunder, Hall of Thanes |
| Fang of Magmatus (271095) | int 4, heal 18, damageDone 18, 7.94 dps | 13, Magmatus, Hall of Thanes |
| Royal Dagger (281297) | int 4, heal 18, damageDone 18, 8.53 dps | 20, Alliance, A Friend of the Family |
| Grave Shroud (279865) | 20 armor, str 3, agi 2, sta 5, kind Misc | 16, both faction quests |

Fang is **not** Holy rank 1. Horde Holy 13–17: Crescent Staff (6505, Leaders
of the Fang, requires 10) is rank 1, Trogg Scepter (272996) is rank 2, Staff
of Orgrimmar (15444) is rank 3. Fang is rank 8 there. Alliance Holy at 13:
Trogg Scepter, Golemheart, Fang. From 14, Staff of Westfall is rank 1.
Frost mage 13–18: Golemheart rank 1, Fang rank 2. Do not pin Fang over
Golemheart.

**Required level is the tooltip, never item level.** `build_item`: if the
tip states `Requires Level` greater than 1, that number is the equip level.
Fang's tip is `<!--rlvl-->13`. It was never gated at item level 18. It
ranked low because spell power was stored as 0. Do not lower a stated equip
level. A quest reward may still be raised when the quest itself opens later
than that line. The hunt level is the higher of the two.

**No required level means look the item up.** Every time an item has no
`Requires Level` (nothing on the tip, or Wowhead's stub of 1), assume it is
a quest reward, or some other source that has a level gate, and look it up
on Wowhead Forever. Do not leave it on the item-level floor (`ILVL_FLOOR`:
ilvl 18 → 13, ilvl 23 → 18, ilvl 24 → 19). That floor is only a stand-in
until the lookup has been done. Find the quest attached to the item. The
**minimum** level required to pick up that quest becomes the item's `rlvl`
and the source `gateLevel`. Several quests: take the lowest. A chain of at least five steps that must enter a dungeon uses that step's quest level when it is at least 8 levels above the pickup. Final Passage (Windstorm Hammer 6804, Dancing Flame 6806) is 36 because Test of Lore in Scarlet Monastery Library is level 36. Mage's Wand (Ragefire Wand 7513, Icefury Wand 7514, Nether Force Wand 11263) is 40 because Rituals of Power is level 40. Confront Yeh'kinya (Faded Hakkari Cloak 20218, Tattered Hakkari Cape 20219) is 58 because The Final Tablets in Blackrock Spire are level 58. Drakefire Amulet (16309) is 60 because General Drakkisath is level 60. Leaders of the Fang stays 10. The Defias Brotherhood stays 14. Medal of Courage (6723) is 35. The five Zandalar pieces that the quest page listed at 58 are **Zandalar Illusionist's Wraps** (19846), **Zandalar Demoniac's Wraps** (19848), **Zandalar Demoniac's Mantle** (19849), **Zandalar Demoniac's Robe** (20033), and **Zandalar Illusionist's Robe** (20034). The level-60 dungeon upgrade sets stay locked at 60 in `DUNGEON_SET_60`. A quest lookup must not lower them to 58. `eff_req` then
uses `rlvl` when it is &gt; 0.

The dungeon upgrade sets are level **60** quests. Classic **Feralheart**,
**Beastmaster**, **Heroism**, **The Five Thunders**, **Darkmantle**,
**Deathmist**, **Soulforge**, **Virtuous**, and **Sorcerer's** (72 pieces)
were raised from the 58 pickup to required level 60 and gate 60. The Forever
spec copies (144 pieces) are the same quests at 60, not world drops or
vendors, with `questRaces` 0 so both factions see them. Slot to quest:
wrists **An Earnest Proposition**; hands and waist **Just Compensation**;
feet, legs, and shoulders **Anthion's Parting Words**; head and chest
**Saving the Best for Last**. The pin is the start of that chain, An Earnest
Proposition, not the turn-in for the piece. The hunt text is
`Reward from the quest '{quest}'. The chain starts with An Earnest Proposition.`
Leave these out of that retag: the Beaststalker drop set, Beastmaster's
Girdle (5355), Darkmoon Card: Heroism, Uncle's Heroism, Violet Sorcerer's,
Ogre Sorcerer Belt, and Sorcerer Collar. A piece with no quest and item
level 15 or below, and no real Requires Level, is wearable at 1. A higher
item level with no quest stays on the lookup. Do not mark the dungeon sets
wearable at 1.

The 72 Season of Discovery plain-name copies stay out. Those ids run
226815 through 227040, including Feralheart Helm (226819). The Forever
page says they were added in Season of Discovery and may not be in WoW:
Forever, and it names no source. Do not add them. The Forever spec copies
already in the addon stay, including Soulforge (226969 through 226977)
and the classic dungeon-set ids. Those are the level-60 quest chain above.
Do not score the page bonuses on set 1667 unless asked.

The item XML `https://www.wowhead.com/forever/item=ID&xml` first `<json>`
CDATA `reqlevel` matches the quest page `Requires level N`. `jsonEquip`
reqlevel is often the stub 1. Ignore it. Quest HTML `Requires level N` is
the pickup level. The scaling `minLevel` is the reward-scale level. Do not
use it. `sourcemore.ti` is the quest id (`t==5`, or source list contains 4).
If the page has no quest, use the real gate for whatever the source actually
is. Do not treat a drop's page level as a quest pickup. Staff of Nobles
(3902) is a drop (source `[2]`, reqlevel 15), not a quest.

`apply_quest_req_levels.py` writes through a `.json.tmp` then `Path.replace`
(`items.json` `write_text` raises `OSError` 22). Cache is
`pipeline/data/forever_wowhead/quest_req_cache.json`. Kris of Orgrimmar
(15443) and Staff of Orgrimmar (15444) are 9 (Hidden Enemies, 5730). Staff
of Westfall stays 14. Grave Shroud stays 16. Fang stays 13. Wolfsbane stays
the pinned 20. The first lookup used a browser user agent and cached HTTP
403 for most rows. Retry those with `wow-classic-data-research/1.0`. Do not
refetch a row that already has `reqlevel`. A cached 403 is not a level.

## Scraping Wowhead Forever

**Next data pass:** v1.2.5 shipped bulk **open-world drop %** averages for unit tooltips (`pipeline/docs/WORLD-DROP-OPEN-CHANCE.md`, `build_world_drop_open_chance.py`). Resume missing ids; Bulk fetches use classic `item={id}?power` with **10–15 seconds between pages** (`GQ_COORD_DELAY=12`), same UA rules as `index_coordinates.py`.

On 5 Oct 2026 the Forever listview and item XML on `www.wowhead.com`
returned HTTP 200 (`node scripts/scrape-forever-wowhead-items.mjs --index`,
then diff against `items.json`). Nether
(`https://nether.wowhead.com/forever/tooltip/item/{id}`) is still the
tooltip. When Nether 404s, the item page
`https://www.wowhead.com/forever/item={id}&xml` has `htmlTooltip`. A 403 is
not an empty source and is not cached as "no pin". Wait 12 seconds and
request that same page again until it loads. A 403 does not end the pass. A fact the Wowhead
Forever page does not list stays missing. ForeverDB is not that fallback.
The 5 Oct pieces were not in ForeverDB either.

Ingest **inserts new ids only**. An existing `items.json` row keeps its
facts. Refreshing every cached tooltip put Erudite's Amulet back to a stale
blue +4 Agility / +6 Stamina and dropped school damage. A source row is
replaced only when the old text is missing or still says
"Source not listed yet" **and** the new row names an npc, a quest, a
profession, or a source type other than world drop or unsourced. A real
boss pin, camp vendor, or hand edit stays.

**Then recheck every item that is still Unsourced.** If the new listview or
the tooltip now names a quest, a vendor, or `Dropped by`, fill that source
(`boss_drop` when the npc is in `dungeon_entrances.json` `bossNpcs`,
otherwise the specific type the page names) and run
`index_coordinates.py --ids` for those ids. On 5 Oct that pass filled 45
placeholder sources and turned tooltip-only droppers (Worgpelt Leggings /
Wolf Master Nandos, and the other named bosses in WC, SFK, RFK, Stockade,
and Scarlet Monastery) into real sources with entrance pins. Thirteen new
items stayed Unsourced because the tooltip named no dropper. Do not call
those world drops.

**Then check every newly indexed id for New in Forever.** Wowhead prints that badge when the id is absent from the classic item database. Probe `https://nether.wowhead.com/classic/tooltip/item/{id}`: HTTP 404 is the badge, HTTP 200 is a classic or Season of Discovery item and stays unstamped. `id >= 200000` is not the test. Privateer's Ornate Pistol (202256) is in that range and is not new. Run `python pipeline/scripts/build_forever_new.py`. It probes only ids missing from `pipeline/data/forever_wowhead/new_in_forever.json` and rewrites `GearQuest/_generated/Data.ForeverNew.generated.lua`. The log draws the burnt Forever mark beside the reward for those ids. Hovering it says "New in Forever".

**Then crawl the Unconfirmed flags.** The gear list `https://www.wowhead.com/forever/items?filter=195;1;0` carries `envChange` on every row: new, updated, unchanged, or unconfirmed. Crawl it in item-level slices (`/forever/items/min-level:A/max-level:B?filter=195;1;0`, split a slice again when it says fewer displayed than found) from the browser, and save the rows to `pipeline/data/forever_wowhead/env_change.json` (12,833 rows on 17 Nov 2026). An unconfirmed page shows the Unconfirmed label, and a Season of Discovery leftover also says "This item may not be in WoW: Forever". Rune of the Protector (221511) from the Rune Broker is that case. An updated row lists what changed (`Strength 9 instead of 16`). Refetch those hunts with `refresh_forever_tips.py --ids ... --refetch`, then run `apply_quest_req_levels.py --apply-only`, `apply_chain_gates.py`, and `emit_forever_audit.py`.

Run `python pipeline/scripts/apply_unconfirmed.py`. An unconfirmed item with no stored dropper, quest, vendor, profession, or zone moves to the `unsourced` source, which the log labels **Unsourced** and starts hidden. A row that already has one of those keeps that source. The old type is kept in `unconfirmedFrom` when a row is moved, so a later crawl that no longer flags it puts it back. The hover says Wowhead Forever marks the item unconfirmed (`GQ.Data.unconfirmed`, `Data.Unconfirmed.generated.lua`). The same pass copies Wowhead's item set id onto an item whose stored `itemset` is 0. Every piece with an item set gets the **(Set piece)** label in `payload.py`. Only Embrace of the Viper, Defias, Scarlet, and Rotmender carry bonus text and a set score package.

Run `python pipeline/scripts/apply_forever_absent.py` before the rescore. `pipeline/data/forever_absent.json` lists the raids the client has rows for that are not in the game (Molten Core, Blackwing Lair, Zul'Gurub, both Ahn'Qiraj raids, Naxxramas, Zul'Aman, and the Scarlet Enclave), the reputations that go with them (Brood of Nozdormu, Zandalar Tribe), and single ids with the reason. `openRaids` is Onyxia's Lair, Hyjal Summit, and Barrow Deeps since 9 December 2026. `unreleasedNames` is Signet Ring of the Bronze Dragonflight (The Path of the Protector, the Conqueror, and the Invoker). `unreleasedNameParts` is Inquisition, Fireleaf, and Waywatcher, the Scarlet Enclave token sets Bryon Steelblade sells. The client already has some Inquisition pieces. Those names stay out anyway. A boss drop, trash, rare, vendor, or quest reward filed in one of those raids, or dropped by a boss `bossNpcs` files there, gets `obtainable` false and `absentRaid`. A world drop keeps its row. Onyx Shredder Plate, Drake-scale Vest, and Gutrender are not Zul'Gurub mobs. They drop in Stranglethorn Vale, from Venture Co. Shredder, Mosh'Ogg Lord, and Mosh'Ogg Warmonger. The zone is locked there. Wowhead files it as Zul'Gurub. Single ids: Ice Barbed Spear, Bloodseeker, and Wand of Biting Cold (a choice from Hero of the Stormpike and Hero of the Frostwolf after the Alterac Valley battle quests; those battle quests pay gold and reputation; the weapon quests require level 58), Sageblade and Persuader (the plans drop only in those raids), Thunderfury, the Treasure of the Timeless One weapons, The Only Prescription, and the test items. Remove a raid from `absentRaids` when it opens and run the script again; its rows come back. Boss drop Other stays out: the green dragons, Lord Kazzak, Azuregos, the Silithus lords and colossi, Ivus, and a boss with no instance. Named bosses of Zul'Farrak, Razorfen Downs, Stratholme, Scholomance, Dire Maul, or Blackrock Spire are filed in that dungeon when the zone was empty. The Lord of Blackrock stays out. For All To See and Quel'Serrar are hunts since Onyxia's Lair opened. The Brood of Onyxia in Dustwallow Marsh stays. Upper Blackrock Spire is Blackrock Spire, a dungeon, and Blackrock Depths is a dungeon. For The Horde! stays. A Taste of Flame is Bael'Gar in Blackrock Depths and stays. The Perfect Poison starts in Silithus and needs Kurinnaxx in the Ruins of Ahn'Qiraj and High Priest Venoxis in Zul'Gurub. Fahrad's Reloading Repeater (22347), Doomulus Prime (22348), The Thunderwood Poker (22377), Ravenholdt Slicer (22378), Shivsprocket's Shiv (22379), and Simone's Cultivating Hammer (22380) stay out. A quest whose pickup is outdoors stays out when its objective names a raid in `absentRaids`.

Then run `python pipeline/scripts/apply_client_missing.py`. Wowhead Forever lists items the game client cannot load: `GetItemInfo` fails, and the hover could only show the stored tip with the red "This game client does not have it yet" lines. Those items stay out of the addon. `pipeline/data/client_missing.json` holds the list and the client build it was taken from. An item is in the client when that build's ItemSparse table (wago.tools) has the row, or the installed client's `Cache/ADB/enUS/DBCache.bin` holds a valid ItemSparse hotfix for it. An Item row alone is not enough, and the server answers those hotfix requests as invalid. Build 1.60.1.70938 is missing 10009 catalog items, 684 of them hunts: the Season of Discovery PvP rank sets, the Inquisition, Fireleaf, and Waywatcher sets, Baron Charr's Sceptre, and Abomination Skin Leggings among them. Each row gets `clientMissing` (the build) and `obtainable` false. The rows stay in `items.json` and `sources.json`. After a client patch, run it with `--refresh` (the installed build, or `--build`), then run `apply_forever_absent.py` again before the rescore. An item the new build has leaves the missing list. The Inquisition pieces the client already loads were never on that list. A Scarlet Enclave name, the Bronze Dragonflight signet, and anything still in `absentRaids` stays out. The red lines stay for anything the list does not catch.

Re-score with `python pipeline/scripts/rescore_hunter_shaman.py` after new
gear is actually ingested. One class name does one class. Do not
`reemit_all.py` from stale JSON.

`Requires Level` on the Wowhead Forever tooltip is the equip level. Item
level is not. Do not equip from item level, and do not read a ForeverDB
`rl` or `il` for either number. A stated level greater than 1 is never
replaced. An item with no required level (or Wowhead's stub of 1) is still
looked up, and the hunt level is the source gate, not the item-level floor.

Wowhead Forever (dataEnv 16) is the source. A fact that page does not list
stays missing. Do not fill the gap from ForeverDB.

A new equippable piece is built from the Nether tooltip
`https://nether.wowhead.com/tooltip/item/{id}?dataEnv=16` and the Forever
item page. An item with no inventory slot (seals, toys, hidden
placeholders, a deprecated name) is not hunt gear. The level-30 Molten
Core copies in `forever_beta_copies.json` and the four tester items
(280304, 24358, 19503, 19504) are not hunt gear either. Skip them in the
scrape, the tooltip refresh, ingest, the new-item scan, and scoring.

Quest pickup is the Wowhead Forever `Requires level`. Arachnophobia (6284)
is 15. The Tower of Althalaxx is 13. Only fill an item whose required level
is still missing or Wowhead's stub of 1. Do not lower a level the tooltip
already set.

The hunt zone is the zone, not a place inside it. Tower of Ilgalar is
Redridge Mountains. Ratchet and the Crossroads are places in The Barrens,
not zones. The parent zone is the one the Wowhead page names, and an
existing coordinate row that sits entirely on one zone map wins over the
area name. Do not rename a dungeon to the zone its entrance sits in. Do not
turn Refuge Pointe or Hammerfall into Arathi Highlands: that name is what
keeps the other faction off those vendors.

**The zone does not decide who can get the hunt.** The Barrens is the example. A Horde-only hunt never shows to Alliance, and an Alliance-only hunt never shows to Horde. Only a hunt both factions can get is on both lists. The same lookup is Elwynn, Durotar, and every other one-faction zone. The Barrens is Horde
territory, and it stays in `HORDE_ZONES` so a vendor or a trainer standing
there stays off the Alliance list. That map is not a reason to drop a quest,
a world drop, or a rare. `eligible()` skips the zone test for
`quest_reward`, `world_drop`, and `rare_npc`. `index_coordinates.py` keeps
The Barrens out of `HORDE_MAPS`, so a quest pin there takes the quest's
Side. Look the source up, then decide:

- **Quest reward.** Wowhead Forever `Side:` is Alliance, Horde, or Both.
  Side Both is absent from `quest_faction.json` and scores for both factions.
  Stolen Booty, Samophlange, The Escape, Root Samples, Raptor Horns, and the
  Orb of Soran'ruk series are Both. Their ids are in `BOTH_FACTION_QUEST_ITEMS`
  (5320, 5324, 5325, 5326, 5327, 5337, 5341, 5343, 6898, 15109, 6900, 15105,
  15106, 15107, 15108). Orb of Soran'ruk (6898) is rank 1 off hand for
  Affliction at 22 on both factions. A Horde-only Barrens quest stays off
  the Alliance list. Do not stamp a reward Horde because the pin is in the
  Barrens, and do not open every Barrens hunt to Alliance because one quest
  is Both.
- **World drop and rare.** Both factions, whichever zone the creature stands
  in. A wolf in Elwynn is a hunt for a Horde character. Buckskin Cape (1355)
  is a Barrens rare and rank 1 back at 12 for Beast Mastery on both factions.
  The log offers the camp closest to the character. A dropper who is friendly
  to one faction and hostile to the other stays on the side that can attack
  them (`drop_faction.json`). Through level 15, when Wowhead lists no dropper,
  each faction gets one published pin (`GENERIC_LOW_FARM`). Above 15 the drop
  stores a published camp in every zone a creature lives in, up to three
  spawns per zone when they are far apart.
- **Vendor and trainer.** A seller or a trainer the other faction cannot
  reach stays off that list. They would be hostile. Halija Whitestrider and
  Nargal Deatheye at the Crossroads are Horde (`vendor_side.json`: 4790,
  4792, 4793, 4765). A neutral seller stays on both. Vexspindle, Grazlix,
  Lizzarik, and Ironzar in Ratchet are that case. A craft both factions can
  make stores no zone and no npc, and the sentence names every seller. A
  trainer who teaches both factions, or one trainer on each side, stays on
  both lists.

A world drop that was listed under a subzone name stays listed after the
label becomes the parent zone (`zoneOpen`). `tests/pipeline/test_score.py`
keeps the zone skip, and `scripts/ci/check_gear.py` keeps the Barrens
examples above.

**Vendor reputation is a line of its own, just before Source.** A Forever tip
`Requires Booty Bay - Honored` is `reqRep`. The parchment reads
`Requires Honored with Booty Bay. Your standing is Friendly.` The standing
clause is green (`|cff0c4a1c`) when this character has reached it and red
(`|cff6e1212`) when they are short. Neutral still counts: a Ratchet vendor
that wants Friendly says `Your standing is Neutral` in red. `You have not
met this faction yet` is red, and only when this character's reputation
list has no row for that name. The list is `C_Reputation` on this
character. It is not saved and it is not read from another character. The
instructions can still say `Bought from Gezzy Gunkgear. Requires Booty Bay - Honored.`
Souvenier Sea Shell **274749** is that neck. Darkspear Raiders is Horde, so
those pieces are not on the Alliance list. League of Arathor is Alliance.
The Defilers are Horde. The Watchers is Side: None. Nelanna Keeneye sells
the Winterspring rings to both factions. Goblin towns (Booty Bay, Ratchet,
Gadgetzan, Everlook) stay on both lists, with the standing written out.

**Starter whites Forever turned green** (dataEnv 16). Ice-covered Bracers (763) is +1 Agility and 27 armor. Royal Frostmane Girdle (2546) is +2 Intellect and 73 armor. Wendigo Fur Cloak (3008) is +1 Strength. Wispy Cloak (3322) is item level 10, requires 5, +1 Spirit, and 10 armor. Ghostly Bracers (3323) is +1 Intellect. Lithe Boots (6201) is +2 Stamina and 42 armor. Fingerless Gloves (6202) is +2 Agility. Ratty Old Belt (6147) is +2 Strength and 35 armor, from Narg the Taskmaster in Elwynn Forest. It had been marked unobtainable because the word Old matched an unused-name rule. That flag is cleared. All nine classes were re-scored from these stats. Wispy Cloak is not on a list before level 5. Wendigo Fur Cloak is rank 1 back at 6 for arms and fury.

**Blank item kind.** Subclass −2 ring, −3 neck, −4 trinket, −5 held, −6
cloak must be `kind` `Misc` (`ARMOR_SUB`). `kind` `?` makes `eligible()`
reject the piece. A full ingest does not copy `kind` onto existing items.
`refresh_forever_tips.py` sets `kind` `?` to `Misc` for those subclasses.
Weapon subclass `?` (test spears and the like) stays. Grave Shroud was
`kind` `?` and `rlvl` 18 from the ilvl floor. It is now Misc, rlvl 16,
`gateLevel` 16, zone null, instructions naming Alliance **Abominable
Creatures** (95250) and Horde **Unending Torment** (97290). Horde and
Alliance Bear back: rank 1 at 16 (score ~21.15). Levels 19–22 Horde Bear:
rank 3 behind Sporid Cape (6629, 22.0) and Sentry Cloak (2059, 21.4).

**Weapon headers are display-only** (`Data.lua` `WeaponHeaderSuffix`). The
lists stay per slot. `pair_weapon_styles` in `score.py` runs when the slot
is MainHand and the style is `twohand_or_onehand`. Rank 1 stays the best
weapon. Rank 2 is the best weapon of the **other** hand style, so a staff
at rank 1 is followed by the one-hand that Off Hand rank 1 pairs with.
Rank 3+ keeps score order, so a second staff can sit at rank 3 with a
higher score than rank 2. That is intentional for casters. Off hand stays
score-sorted for them. `EntryOffWeaponRoute` is unused. Do not grey the off hand.

**Hunter and Enhancement weapon categories.** The log does not mix them
into one Main Hand list. **Two-hand** is its own block, the best two-handers
by themselves, and it is what the Main Hand paper-doll slot shows. Under it,
hunters get a **Main hand** block of main-hand-only weapons, then an
**Off Hand** slot. Main-hand weapons stay in that list. The Off Hand
character panel bar shows either-hand weapons only (InventoryType 13,
One-Hand), because a main-hand weapon cannot be equipped there. The Off
Hand paper-doll slot is that either-hand list. Enhancement shows the **Two-hand** block only. No one-hand list
and no off-hand list. Forever Enhancement does not dual wield.
Rogue **Main Hand** and **Off Hand** each list the one-hand types in the
current band. Assassination is daggers only, in both hands. Combat and
Subtlety are not dagger-locked. Combat and Subtlety each list the daggers,
swords, maces, axes, and fists a rogue can equip.
Combat still scores the axe highly. A One-Hand weapon belongs to both
hands, so a type can be off under one hand and on under the other.
Main-hand-only stays under Main Hand. Off-hand-only stays under Off Hand.
The hunt keeps a One-Hand weapon while either hand still allows that type. For every class, the
printed weapon damage is the damage in either hand. A caster dagger that
only says Main Hand stays on the main-hand list and ranks on its weapon
damage.

| Who | Main Hand header | Off Hand header |
|---|---|---|
| Mage, priest, warlock, balance and restoration druid | Two-hand and Main Hand, both start on, so a one-hander in the top three stays beside the staff. The hunt is still three names | Off Hand |
| Druid, paladin/warrior levelling when a route exists | Two-hand or main hand | Off Hand |
| Enhancement | Two-hand | (no off-hand list) |
| Hunter | Two-hand, then a Main hand list of main-hand-only weapons | Off Hand is either-hand only, and that is the character panel bar. The ranged slot title is **Ranged** |
| Rogue (combat, assassination, subtlety) | One-Hand and Main Hand, types under that hand | One-Hand and Off Hand, types under that hand |
| Warrior Fury | Dual wield | Off Hand |
| Paladin Retribution, Warrior Arms | Two-hand | Off Hand |
| Paladin Protection, Warrior Protection, Shaman Enhancement Tank | Main Hand | Shield |
| Paladin Holy and Shockadin, Shaman Elemental and Restoration | Two-hand and one-hand, both start on | Shield |

The weapon filter is saved for the class and spec on screen. A filter set while simulating is saved only for that simulated spec. It does not apply to another spec you simulate, and it does not apply after simulation is turned off. The character's own filter is unchanged.

Hunter ranged weapons are **Bow, Gun, and Crossbow** only. The slot title
is **Ranged**, the same word a warrior sees, because the list is not only
bows. A thrown weapon does not fire Auto Shot, so `HUNTER`
`_weaponSubclasses` does not include `Thrown`. Houndmaster Boomerang,
Quilrager Throwing Axe, Vicious Throwing Stars, and Assassin's Throwing Axe
are not hunter hunts. Rogue and warrior still list thrown weapons. Do not
put Thrown back on the hunter list.

The arrow on the hunter **Ranged** header, before the (i), is the filter.
Bow, Gun, and Crossbow are checkboxes, and a type is listed only when the
current band still has one after the source filter and the play style. Each
starts checked. A type with nothing left is not listed, and it comes back
with the same check when those filters allow it again. The header reads **Ranged*** while
any of those is off. Unchecking a type hides that type from the hunt rows
and from the character-panel list. Rank numbers and the (i) list stay the
unfiltered order. A piece whose type cannot be read stays out once any box
is off. The choice is remembered per hunter spec. Other classes do not get
this filter.

Ranged DPS, damage, and speed are the Forever tooltip, not a stale stored
number. Beast Mastery and Marksmanship melee `dpsWeight` is **0.05** (they also
melee: Raptor Strike, Wing Clip, Mongoose Bite). Strength is **0** for Beast
Mastery and Marksmanship, and **0.7** for Survival. Attack power is **0.4** for Beast Mastery, **0.38** for Marksmanship, and **0.34** for Survival. Ranged attack power uses the same weight as attack power for a hunter: 0.4 Beast Mastery, 0.38 Marksmanship, 0.34 Survival. Every other class stays at 0, and a ranged attack power line is not scored as attack power for them. Agility stays **1**.
Their `dpsWeightRanged` is
**14**. Survival melee is **10** and ranged is **6**. Defense on every hunter
spec is **0.02**. A gun with defense and a
lower DPS loses to the higher-DPS bow, gun, or crossbow. Do not retune
defense to bury it. **Hi-tech Supergun** (9487) is not rank 1 at 26 for that
reason. After the 5 Oct 2026 fact pass, level 22 Beast Mastery Horde ranged
is **Alliance Outrunner Bow** (285347, 13.33 DPS, +4 Agility, +3 Spirit),
**Double-barreled Shotgun** (2098), and **Naga Heartpiercer** (3078, same
13.33 DPS; the wound proc is not in `items.json`, so it is not scored).
Notable is **Venomstrike** (6469). **Steelarrow Crossbow** (6315) is 10.88
DPS, 29–45, speed 3.40, +3 Agility, and is not in that top 3. Level 26 Beast
Mastery Horde is **Concealed Hand Crossbow** (273829), **Dun Garok Rifle**
(282710), and **Outrider's Bow** (212585).

Forever Enhancement has no dual wield. Do not label it Dual-wield.
Rogues cannot wear two-hand. Hunters: the bow is its own slot.

Holy and Shockadin keep two-hand swords, maces, axes, and polearms beside
the shield. Elemental and Restoration keep staves and the other two-handers
a shaman can equip. **Odo's Ley Staff** (6318) is Restoration rank 2 at
21–23, behind Staff of the Friar, and it stays on that list through 29.
The two-hand slice reserves staves so a mace does not crowd the staff out.
Enhancement stays two-hand only. Shamans cannot dual wield.

Rogues include one-hand axes, swords, maces, fists, and daggers on Combat
and Subtlety. Assassination is daggers only: Ambush, Backstab, and Mutilate
require a dagger in both hands, and a saved sword or mace check cannot bring
one back. The Weapons menu is where a Combat or Subtlety player turns a type
off for one hand. Combat still scores the axe highly. **Axe of the Deep Woods** (811) is a main-hand axe and rank 1 for
Horde Combat at 52–59. The first view follows the spec: two-hand
for Beast Mastery, Marksmanship, a feral druid, an arms warrior, a retribution paladin, or
enhancement; Two-hand, Main Hand, and Off Hand all on for Survival; Main Hand and Off Hand for a rogue or a fury warrior; Main
Hand for a shield spec. Fury does not list a shield. Before Dual Wield at
20 the off hand is empty. From 20 the off hand is a One-Hand or Off Hand
weapon, the same split as a rogue (`UsesRogueWeaponHands`). A shield kept
from before 20 does not stay on that list (`hand_still_legal` in
`score.py`). Protection paladin never lists a two-hander. The main hand is a one-hander and the off hand is the shield. Retribution does not list a shield or a held off-hand. Only two-handers are on that hunt. The Two-hand box is not offered, and a saved check does not bring a two-hander back onto the hunt, the rank list, or the paper doll. A weapon the client equips as two-hand stays off those lists. Holy,
Shockadin, Elemental, and Restoration start with both styles on.

**Source filter.** `EntrySourceAllowed` used to return `not hidden[src]`.
A source type with no checkbox is never in `hidden`, so it showed on every
filtered list. The 1 Ring (8350), Steelscale Crushfish (6360), and Broken
Wine Bottle (6651) are `sourceType` `fishing` ("Fished up.") and leaked
onto a Boss drop only list. `GQ:NormalizeSourceType` maps `fishing` and
`skinning` to `profession`, and `container` to `object_drop` (the Container
checkbox). There is no Special source and no Seasonal quest source. While a filter is
active, a type that is still not a checkbox id is hidden. `unknown` stays
on the unfiltered list. `GetSourceLabel` prints Profession, not the raw
string `fishing`. `build_sources.py` stores new fishing and skinning rows
as `profession`. Instructions stay "Fished up." Do not add a Fishing
checkbox.

**Placeholder client names.** `GetItemInfo` returns `Item 23173` when the
Forever client has the id and not the name. `GetItemDisplayName` treats
`Item 23173`, `Item #23173`, and a bare id as missing, then uses the fact
name, then the audit name, then `PROFESSION_ITEM_NAMES`. 23173 is
Abomination Skin Leggings. 6750 is Snake Hoop. Every listed hunt already
has a real name in `items.json`. Do not display `Item` plus the id when
either of those names exists. `Indicator` must not cache the stub.

Set packages were not retuned by the tooltip refresh. Embrace of the
Viper, Defias Leather, and Chain of the Scarlet Crusade stay. Wolfsbane
stays Horde Retribution main hand rank 1 from 20 through 26. Snake Eye
Kaleidoscope keeps resist 5.

Eight Forever index items still have no tooltip and are not ingested:
281600 Wail of Death, 281891 Fishscale Hauberk, 284154 Unmovable Sabatons,
284253 Eternally Frozen Band, 284382 Budding Leaf Belt, 284383 Faerie
Dragon's Skin, 284573 Ursol'lok's Paws, 284574 Snapped Branch Wand. Do not
invent stats.

## Relic effect scoring

Totems/idols/librams often have **no flat stats** — only an Equip line. Without
effect text, `score.py` fell back to `ilvl × 0.01`, which wrongly ranked e.g.
**Totem of Ancestral Protection** above **Polished Driftwood Icon** for elemental.

1. `python pipeline/scripts/patch_relic_effects.py` — copies Equip/Engrave lines
   from `pipeline/data/forever_wowhead/tooltips.json` into `items.json` for
   relics missing `effects`.
2. `relic_score.py` — prices casting mana reg, “increases damage/healing of … by
   up to N”, grounding-totem CD trims (low for elemental), and spec-specific
   rune unlocks. Re-score shaman (or `score_all.py`) after changing weights or
   patterns.
   Feral idols score the live Forever line. Idol of Ferocity cuts Claw and Rake
   energy, Idol of the Dream lengthens Rip, Idol of Brutality cuts Maul and
   Swipe rage, Enraged Idol adds Enrage rage, and Idol of the Ursine Twins
   resets Mangle (Bear) from Lacerate. A stale `unscored:` flag is used only
   when the live effect is empty. `relic_ok` keeps a bear Mangle line off the
   cat list. A relic with no scored line still falls back to item level × 0.01.

Shaman **relic slot** is stored as pipeline slot **`Ranged`**; the log labels it
**Totem** via `Data.lua`.

## Pick quality checks

- **Forever 404:** `gq_paths.forever_missing_ids()` reads
  `Data.ForeverAudit.generated.lua`; `score.py` / `payload.py` skip those ids.
- **Same display name, different id:** `unique_name_rows` / `unique_picks` keep one
  id per name in the top 3 (PvP rank variants).
- **Audits:** `node scripts/audit-generated-slots.mjs` (overlap bands, short slots,
  duplicate names) and `node scripts/audit-unique-top3.mjs` after large regens.

## What is already wired

- Paths are repo-relative (`gq_paths.py`). No `/home/claude/gq/`.
- Scoring bands are **10–60** (not 69).
- `items_random.json` is converted Classic tables (TBC copy kept as
  `items_random.tbc.json`).
- `check_era.py` asserts Classic Vice Grips, not TBC.
- All nine classes have been re-scored into `GearQuest/_generated/`.

## Stat weights (Forever model)

`data/weights.json` is the Forever combat scale. Hit, crit, and haste are one
weight each, shared by melee and spells. Spell hit is its own percent. Damage
casters score it at that row's Hit weight. Every other spec leaves Spell hit
at 0. Score Spell hit only when the item tooltip states Spell hit, or chance
to hit with spells. Ranged hit is its own percent. Beast Mastery,
Marksmanship, and Survival score it at that row's Hit weight. Hunter levels
1-9 score it at 0. Every other class leaves it at 0. Score Ranged hit only when
the item tooltip states chance to hit with ranged weapons. Most items print
the unified line `Improves your chance to hit by N%`. That line is Hit,
including on a caster piece. Spell hit is rare. Do not read a unified hit
line as Spell hit or as Ranged hit when rescoring. The three keys stay
apart so a class that does not use Spell hit or Ranged hit does not receive
Hit score from that line. The Filter window still names all three Hit.
The stored
point is the printed percent, so 2% hit is the hit weight times 2 and 0.5%
is times 0.5. The same is true for spell hit, ranged hit, crit, haste, dodge, parry, and
expertise. Against the old rating scale the sheet is crit ×14, haste ×10,
dodge ×12, parry ×15, expertise ×10, and hit ×5. Hit was halved after the
first percent scale, because 1% hit was outranking hunter attack power and
crit. Do not multiply these weights again.
Armour pen and resilience stay 0. Ranged attack power uses the same weight as attack power for a hunter, and stays 0 on every other class. A ranged attack power line is not scored as attack power for those classes. Hunter attack power is
**0.4** Beast Mastery, **0.38** Marksmanship, and
**0.34** Survival. Shamans do not dual wield. Melee specs score expertise.
Casters leave expertise at 0.

**One weight table for every score at that level.** From level 1 through 59 the hunt list, the spec tooltip, the enchant line, a custom spec's empty box, and the live tooltip score all read the `weights.json` row. At level 60 they read `weights_60.json`. In the addon those rows are `GQ.ScoringWeights` and `GQ.ScoringWeights60` (`ScoringWeights.generated.lua`). `GQ:ScoringClassTable` picks the table from the level on screen. `GQ.Compare:GetStatWeight` reads it first. A stat the row leaves out is 0 when `GQ.ScoringWeightLabels` knows that stat, so the 0.5 fallback never prices block value, spell piercing, or a resistance. `GearQuest/_generated/<CLASS>.weights.json` and `GQ.StatWeights` are the older per-class table the live score fell back to. In December 2026 `WARRIOR.weights.json` still had Protection hit at 2.5 and crit at 3.5 after the sheet said 25 and 42, and every class had drifted (128 numbers). After any edit to `weights.json` or `weights_60.json`, run `python scripts/sync_shipped_weights.py`, then `node scripts/generate-stat-weights-lua.mjs`. `scripts/ci/check_scoring_weights_parity.py` fails when a shipped number differs from either file. A spec with no shipped row (the Battle Mage specs and Shockadin) is a warning, because it scores from `GQ.ScoringWeights` or `GQ.ScoringWeights60`.

**Resistance is five stats.** `resFire`, `resNature`, `resFrost`, `resShadow`, and `resArcane` replaced the one `resist` key, which only kept the school printed first. An All Resistances line adds to all five. A custom spec saved with the old Resistance box keeps that number on each school until a school is typed (`CarryOldResist` in `CustomSpec.lua`). The Rotmender two-piece bonus is 5 Shadow resistance. Holy resistance has no key. `pipeline/scripts/split_resistances.py` is the one-time conversion of stored rows. `tests/pipeline/test_score.py` (`StoredFacts`) fails when an item still stores `resist`.

The spec tooltip, the Google Sheet, and the hunt use the table for the
level on screen. A blank cell is 0 and stays off the tooltip. These are
the v1.3.9 numbers, and the 60 tabs started as the same numbers.

| Class | Spec | Hit | Crit | Haste | Dodge | Parry | Expertise | Attack power |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Paladin | Retribution | 6.85 | 7.98 | 4.7 | 0.48 | 0.6 | 1.4 | 0.5 |
| Paladin | Protection | 3.25 | 4.9 | 2.5 | 7.8 | 9 | 1 | 0.15 |
| Paladin | Holy | 0.25 | 11.2 | 5 | 0.36 | 0.3 |  |  |
| Paladin | Shockadin | 2 | 7.7 | 3 | 0.48 | 0.6 | 0.6 | 0.1 |
| Warrior | Arms | 6.75 | 8.4 | 4 | 0.72 | 0.9 | 4.5 | 0.5 |
| Warrior | Fury | 7.25 | 9.1 | 4.5 | 0.72 | 0.9 | 5 | 0.55 |
| Warrior | Protection | 9.25 | 7.5 | 1.7 | 7.8 | 9 | 3 | 0.48 |
| Hunter | Beast Mastery | 9.25 | 10.92 | 6.5 | 0.6 |  | 0.4 | 0.4 |
| Hunter | Marksmanship | 9.25 | 11.9 | 6.5 | 0.6 |  | 0.4 | 0.38 |
| Hunter | Survival | 9.25 | 11.2 | 6.5 | 0.6 |  | 1.2 | 0.34 |
| Druid | Guardian (Bear) | 4.4 | 8.12 | 1 | 8.4 |  | 1.2 | 0.18 |
| Druid | Feral (Cat) | 6.5 | 11.9 | 6 | 1.2 |  | 1.3 | 0.35 |
| Druid | Balance | 6 | 9.8 | 6 | 0.6 |  |  |  |
| Druid | Restoration |  | 4.9 | 4 | 0.6 |  |  |  |
| Shaman | Elemental | 6.25 | 10.5 | 6 | 0.6 | 0.3 |  |  |
| Shaman | Enhancement | 7 | 11.9 | 5.5 | 0.6 | 0.3 | 1.4 | 0.55 |
| Shaman | Enhancement Tank | 3.75 | 4.9 | 2 | 7.8 | 8.25 | 1.2 | 0.22 |
| Shaman | Restoration |  | 4.9 | 4 | 0.6 | 0.3 |  |  |
| Rogue | Combat | 10 | 11.9 | 6.5 | 1.2 | 0.45 | 1.6 | 0.35 |
| Rogue | Assassination | 9.25 | 12.6 | 8.5 | 1.2 | 0.45 | 1.9 | 0.4 |
| Rogue | Subtlety | 9.25 | 14 | 6 | 1.2 | 0.45 | 1.6 | 0.35 |
| Priest | Holy |  | 5.6 | 4 | 0.6 |  |  |  |
| Priest | Discipline |  | 4.9 | 4 | 0.6 |  |  |  |
| Priest | Shadow | 6.25 | 9.8 | 6 | 0.6 |  |  |  |
| Warlock | Affliction | 6.25 | 9.8 | 5 | 0.6 |  |  |  |
| Warlock | Demonology | 6.25 | 9.1 | 5 | 0.6 |  |  |  |
| Warlock | Destruction | 6.25 | 13.3 | 5 | 0.6 |  |  |  |
| Mage | Frost | 6.25 | 9.1 | 5.5 | 0.6 |  |  |  |
| Mage | Fire | 6.25 | 11.9 | 5.5 | 0.6 |  |  |  |
| Mage | Arcane | 6.25 | 9.8 | 5.5 | 0.6 |  |  |  |
| Mage | Battle Mage (Frost) | 6.25 | 9.1 | 5.5 | 0.6 |  |  |  |
| Mage | Battle Mage (Fire) | 6.25 | 11.9 | 5.5 | 0.6 |  |  |  |
| Mage | Battle Mage (Arcane) | 6.25 | 9.8 | 5.5 | 0.6 |  |  |  |

At level 60, a spec with a page in `guides/forever_bis.json` keeps the scored
list, and **Only Guide Gear** shows just that page. Specs with no page
(Feral, Bear, Battle Mage, Shockadin, Enhancement Tank) stay on the
model, and so does every level below 60. `GQ_NO_GUIDES=1` keeps the old
Classic guide files out and does not skip that Forever list. The sheet
stores those Wowhead links on the class 60 tab only.

`check_roles.py` enforces the role split: casters carry no str/ap/rap;
physical specs carry no sp/heal except Ret, Enhance, Enhancement Tank,
Paladin Protection, and Shockadin. Warrior Protection is physical (no SP/heal).
Shockadin is spell Retribution: spell power and holy spell power, healing 0.

### Wand damage

Mage and warlock `dpsWeightRanged` is **7**, the same scale as a
warrior's melee weapon. These classes cast, then wand. A higher-DPS wand
is the ranged hunt. Priest 1-59 Holy stays **7**. Shadow is **0.2**.
Discipline is **0.1**. Priest 60 Holy is **0.1**. Discipline and Shadow
stay **7** at 60. Greater Magic Wand is the client **17.5** DPS
(22–41 Arcane), not the older 11.39 Wowhead line.

### Warlock schools

Healing Done is not spell damage for Affliction, Demonology, or
Destruction. A line that is only healing scores as nothing. An unequal
"healing up to X and damage up to Y" scores the damage half.

`Increases damage done by Shadow/Fire/Frost/Nature/Arcane/Holy spells`
is that school's spell power. It has to be on the item stats, not only
in the effect sentence.

Affliction is shadow (`spShadow` 0.95, fire near 0). Spirit is raised
because Life Tap scales with it, and crit is real because DoTs can crit.
Demonology prefers generic spell power; shadow and fire are both partial.
Destruction prefers fire (`spFire` 0.95) over shadow (`spShadow` 0.2),
and crit is its highest of the three specs because of Ruin. After the
percent weights, crit is above hit on all three. Do not put hit back above
crit by hand.

### Holy paladin

Holy levels in melee, then wears mail and, from 40, plate. The row in
The Holy row for the level on screen is what the **spec weight tooltip**
and the matching Google Sheet tab show: `weights.json` / Paladin from 1
through 59, and `weights_60.json` / Paladin 60 at 60. Hunt scoring uses
that same row. Do not multiply those stats by level, on the hunt or on
the tooltip.

| Stat | Weight (`weights.json` / tooltip / sheet) |
|---|---|
| Healing | 1.3 |
| Spell power | 1 |
| Holy spell power | 1 |
| Intellect | 0.85 |
| Spirit | 0.3 |
| Mana per 5 | 1.1 |
| Mana | 0.04 |
| Crit | 11.2 |
| Hit | 0.25 |
| Haste | 5 |
| Stamina | 0.3 |
| Armor | 0.004 |

A note written in v0.3.6 said healing, spell power, and holy spell power
were **1.8**, intellect **1.2** (raw 0.60), spirit **1.5** (raw 0.75), and
armor **0.15** (raw 0.075). Those figures were never copied into the weight
row. Healing, intellect, spirit, mana, stamina, and armor stay as they were.
Crit, hit, and haste in the table are the v1.3.9 percent weights.
Do not retune the row to match that note. `+N Holy Spell Damage` is
`spHoly`. Holy, Protection, and Retribution each price it the same as generic spell power: Holy **1**, Protection **0.85**, Retribution **0.45**. Holy stays at **1**. Cloth is `armorClass` 0.62,
leather 0.82, mail 0.96, plate 1.0. A cloth piece shows up only when its
healing pays for the missing armor. Blacksmithing healing mail and plate
(Acolyte's, Prefect's, and the later plate sets) outrank tailoring cloth
of the same band.

Protection paladin armor is **0.2** on the grid, the tooltip, and the scorer.
Its `armorClass` is plate 1.0, mail 0.55, leather 0.35,
cloth 0.18. That armor weight is not why cloth loses on hunts — survivability
comes from the scored stats on the piece. Generic spell power is **0.85**.
`spHoly` is **0.85**, the same as generic spell power. Mana per 5 is **0.2**. Ranged attack power is **0** on every class except a hunter, where it matches that spec's attack power. A ranged attack power line is not scored as attack power on the other classes. Holy, Protection,
and Retribution each price holy spell power the same as generic spell power. `speedWeight` is **-2**: points per
second of weapon speed. A 2 second weapon loses 4 points and a 3 second
weapon loses 6, on top of melee weapon damage **0.5**. The seal lands on
each hit, so the faster weapon loses less when the stats are close. The
spec tooltip labels the row **Weapon speed** and prints **-2**. The grey
line says the same 2 second and 3 second examples. Holy and Retribution
do not use it.

### Shockadin

Shockadin is a fourth paladin spec in the log menu. It is not a talent tab.
`SPEC_BY_TAB` stays holy, protection, retribution, and the default spec stays
retribution. The label is **Shockadin**. Aliases are `shockadin` and `shock`.
It is spell Retribution: you swing, and the spell is what you are hunting.
It is not a healer. `HEALER_SPECS` does not include it.

A custom spec follows the spec it is built on for every weapon rule: which weapon styles start on, two-hand only, dual wield, the shield and held off hand, and the header words. The weapon functions in `Data.lua` read `self:RuleSpec()`, which turns a custom spec id into its base (`GQ.Spec:GetRuleSpec`). Reading `GQ:GetEffectiveSpec()` there compares the custom id against `shockadin` and fails. A custom spec built on Shockadin then started with Two-hand unchecked like a shield spec (Judgemental, December 2026). `scripts/ci/check_rules.py` fails when one of those functions stops calling `RuleSpec`. A rank, a band, or a cache key still uses the custom id itself, because the custom spec has its own rows.

The order is spell power, then holy spell power, then intellect, then crit.
The row below is what the sheet, the spec tooltip, and the hunt all use.
Do not multiply it by level:

| Stat | Weight (`weights.json` / tooltip / sheet) |
|---|---|
| Spell power | 1.0 |
| Holy spell power | 0.85 |
| Intellect | 0.4 |
| Crit | 7.7 |
| Hit | 2 |
| Haste | 3 |
| Strength | 0.2 |
| Stamina | 0.15 |
| Attack power | 0.1 |
| Spirit | 0.1 |
| Mana per 5 | 0.2 |
| Mana | 0.03 |
| Armor | 0.004 |
| Healing | 0 |

Weapon `dpsWeight` is **0.4**, so a swing still counts and a spell-power
weapon stays ahead. `speedWeight` is **-2**, the same weapon-speed penalty as
Protection. A faster weapon loses less when the spell power is close. Healing and `sp_from_heal` stay **0**. The damage half
of an Equip line still folds into spell power. Do not copy Holy's healing weight onto this row. Holy `spHoly` stays **1**, the same as generic spell power. Shockadin holy spell power stays **0.85**.
`armorClass` matches Holy: plate 1.0, mail 0.96, leather 0.82, cloth 0.62.
Do not flatten the cloth penalty.

`weaponStyle` is `onehand_shield`. Both weapon styles start checked, the
same as Holy, Elemental, and Restoration. Two-hand swords, maces, axes, and
polearms stay beside the shield. Paladins do not dual wield. The off-hand
slot stays the shield. Relics that count are Holy Shock, Exorcism, Holy
Wrath, Consecration, Seal, Judgement, and Holy Strike. Shockadin is not in
`ROTMENDER_SPECS`. The Paladin sheet column is the raw row. A suggestion
there does not change the addon until it is copied into `weights.json`
or `weights_60.json`, depending on the tab.

### Hunt instructions

`sources.json` `instructions` are one short sentence. Zone, quest name, and
NPC live in their own fields — the log prints them once. World drops:
`World drop around level X-Y.` Quests: `Reward from the quest 'Name'.`
Vendors/bosses: `Bought from X.` / `Drops from X.` Auction House is a
separate BoE line, not repeated inside the sentence.

A crafted hunt states the Forever recipe skill on the line just before
Source: `Requires Leatherworking (155) to craft. Your Leatherworking is 157.`
or `You don't have Leatherworking.` That clause is green when the character's skill is at least the recipe, and red when it is short or the profession is missing. The description does not repeat that
skill. `Crafted with Leatherworking (requires skill 130).` is stripped.
A craft the trainer teaches lists the recipe materials in its place, from
the Wowhead Forever spell tooltip, `Materials: Light Leather (8), Coarse Thread (4).`,
when that spell page has them. A craft with a recipe row leaves the
materials off the parchment, because the recipe's tooltip lists them. The
tracker keeps them. `fetch_craft_skills.py --reagents` writes
those onto `GQ.CraftSkills`.

The parchment drops stored sentences that repeat another line
(`CleanDetailIntro`). "Pick it over the other reward choices.", "Indexed
from Wowhead Forever.", and "Source not listed yet." go. A description
that is only "Quest reward." or "Bought from a vendor." is empty, because
Source says the same. "Requires <faction> - <standing>." goes when the hunt
has `reqRep`, since the standing line prints it with this character's
standing. A set piece drops the `(N)` bonus sentences, which the client
tooltip shows (with Rotmender's "Twice as much mana in Haunted and
Wasteland."), and the "A druid in all five turns into a serpent" note on
other classes. The set name, the spec advice, and the druid's own serpent
sentence stay. Stored data is not changed, and each sentence is still
translated one at a time. The random-vendor note, the recipe seller
sentence, the Auction House line, and Source stay. Look the skill up for every new
profession hunt, and again when an existing profession hunt is updated.
See step 6 under **When you find a new or retuned item**. The character's
rank is `GetProfessions` / `GetProfessionInfo`, then the skill-line list.
Do not print a stub skill of 1. Dress Shoes (6836) have no Forever recipe,
so that line stays off.

Just above that skill line, a craft taught by a recipe item shows that
item: its icon and name on a dark strip in the item's quality color, the
same look as the reward box. Hovering it is the client item tooltip, with
no GearQuest score. Shift-click links it in chat. The name is the client's
name for the item. The stored English name stands in until the client has
it, and when English is chosen on a client in another language.
`build_craft_recipes.py` writes `GQ.CraftRecipes` from the Wowhead Forever
profession lists (`src.items` on each recipe spell): 896 of the 1087 crafts.
A craft the trainer teaches, or one known from the start, has no row. When a
spell lists more than one item, the one named for the crafted piece wins,
then the lowest id, so Plans: Stronger-hold Gauntlets (228118) is not
Stronghold Gauntlets. Run it again after `fetch_craft_skills.py`.

A named dungeon boss is `boss_drop`, even when the old sentence said
"(rare elite)". Mutanus the Devourer is Wailing Caverns, not a world drop.
A generic mob in a dungeon or raid is not a boss. **Druid of the Fang**
drops **Gloves of the Fang**, and that source is `raid_trash`. The log
labels `raid_trash` **Dungeon & Raid trash**, one filter for dungeon trash
and raid trash. Wowhead leaves the boss flag off real bosses (Edwin
VanCleef has none), so a missing flag does not make a boss into trash.
`bossNpcs` stays a boss. A rare that is not on that list is `rare_npc`.
`apply_named_drop_kinds` in the ingest promotes those from
`dungeon_entrances.json` `bossNpcs` and sets the zone to that dungeon.
"(rare spawn)" and a "(rare elite)" that is not one of those bosses is
`rare_npc` ("Rare NPC"). The pin is where that rare spawns. A rare inside a
dungeon uses the entrance. A green from a world drop or a rare uses the
client tooltip. When it is a random suffix, the line under that tooltip
names the jackpot roll. Paint the stored Wowhead tip only when the client
has no such item, with the two red lines under it.

**Lookie's Spyglass** (273298) is `boss_drop`, "Drops from Cookie.", zone
The Deadmines, npc Cookie. Do not patch that by replacing the first shared
"Indexed from Wowhead Forever" sentence in a generated file. That sentence
belongs to other items. Patch the spyglass fact line, or re-score from
`sources.json`.

Wowhead HTML tooltips must replace `<br>` / `</div>` with newlines before
stripping tags (`probe_forever_hunt_tooltips.plain`). The log must not
paste `foreverAudit.tip` into the parchment (that is how
`ItemLevel27Bindswhenequipped` happened).

Full write-up: [../../docs/FOREVER-DATA-MIGRATION.md](../../docs/FOREVER-DATA-MIGRATION.md).

## Map tracking

### Coordinate line (built)

The log description prints one coordinate line **below** the Source line
when a pin exists. When a hunt has more than one spot this faction can
use, `NearestCoordinateSpot` picks the closest in world yards, so a
character in Thunder Bluff is offered the Mulgore camp.
Inside a dungeon or raid the character is standing at that entrance.
The last shown spot stays
until another is at least 20 yards closer, so a camp of spawns does not
swap the line on every step. The guide aims at that same spot. Show on map
opens the zone. Hunt pins are on the world map only.

```
Coordinates: Elwynn Forest 48.2, 42.8 (beginning of the quest or chain)
Coordinates: Ashenvale 61.4, 83.8 more coordinates for this (vendor that sells this)
```

The zone name is part of the line because a dungeon door sits on a different
map than the dungeon. Faction is a filter: the viewer sees their faction
(or the simulated faction) plus neutral spots. "more coordinates for this"
means another valid spot exists for that faction, even when only the first
pin is stored.

`GQ.Data.coordinates` lives in
`GearQuest/_generated/Data.Coordinates.generated.lua`. `Data.lua`
`CoordinateLine` formats it. Rebuild with
`python pipeline/scripts/index_coordinates.py` (resume cache in
`pipeline/data/forever_wowhead/coord_cache.json`). Items with no pin are
listed in `pipeline/data/coordinate_gaps.json`.

Notes by source:

- Quest: where the first step of the chain begins. Walk the Wowhead series
  to that quest and pin its start. A later step's giver is where you
  continue, not the pin. If the first step starts inside a dungeon, pin
  that entrance. Heavehammer's chain starts at Lost Relic Carry (Alliance,
  quest 95810) and Elder Knowledge (Horde, quest 95664), both at the
  Excavation Site door in the Wetlands (47.8, 56.3), not at Whelgar or
  Bashana. Rage of the Storm (280604) and the other Tempest's Weapons
  rewards start at Call of Air: Alliance Ironforge 46.2, 13.0 (94789),
  Horde Orgrimmar 37.4, 37.2 (1531) and Thunder Bluff 24.2, 20.4 (1532).
  Wowhead's Horde series begins at Elemental Aid with Rau Cliffrunner;
  that giver is the next step. In Dreams (5944) rewards Mark of Fordring
  (15411), Ornate Adamantium Breastplate (15413), Shimmering Platinum
  Warhammer (15418), Shroud of the Exile (15421), and Fordring's Seal
  (16058). The Forever series starts at Redemption (5742) with Tirion
  Fordring in Eastern Plaguelands (7.6, 43.6). The escort out of Hearthglen
  is the last step, not the pin. Demon Dogs, Blood Tinged Skies, and
  Carrion Grubbage unlock Redemption and are not in that series box, so
  they stay off the parchment. A second reward of the same last quest uses
  that series. A reward of an earlier step in a same-named chain stays a
  one-quest series when that is the step it comes from. `(beginning of the quest or chain)`
- Boss and raid trash: the dungeon or raid entrance, not the boss room.
  `(entrance to dungeon or raid)`
- Vendor: every NPC who sells it. The line shows the seller closest to
  the character. `(vendor that sells this)`
- World drop: a published camp in every zone a dropping creature lives in,
  up to three when they are far apart, plus a dungeon entrance when a
  dropper is inside. The line shows the closest camp. `(a farming spot)`
- World boss with an outdoor pin: `(where this boss spawns)`

Classic dungeon doors are the pre-Cataclysm Questie entrance table (Forever
still uses classic geography). Forever doors with exact numbers: Hall of
Thanes 43.6, 51.7 in Ironforge, Ruins of Lordaeron 71.6, 11.4 in
Undercity, Excavation Site 47.8, 56.3 in the Wetlands (Wowhead Forever
dungeon guide, zone 11 pin "Entrance to Excavation Site"), and City of
Dalaran in Alterac Mountains (map 1416): Alliance 14.2, 61.1 in front of
the city, Horde 8.8, 59.6 at the outside sewer. Forever's own dungeon
guide still says Coming Soon for three doors, so the pin is the published
spawn at that door. Blackmaw Hold is Azshara 42.4, 20.2, where Gatekeeper
Rageroar stands at the furbolg gate. Alcaz Prison is Dustwallow Marsh
75.6, 13.8, the north end of Alcaz Island. The Drowned City is
Stranglethorn Vale 21.0, 27.7, the west edge of the Brinescale Skirmisher
patrol at the underwater cave. Krol'dok Stronghold is Riverglades 37.5, 37.3 (map 2548), the small
cave west of the fortress gates above Sunnyglade, from the Forever dungeon
journal. Shaper's Terrace is Un'Goro Crater 48.1, 6.1 (map 1449), the titan
temple on the hill above Marshal's Refuge. Both names are on the Boss drop
and Dungeon & Raid trash filters, and No Dungeons, Dungeon & Raid Enjoyer,
Manageable Dungeons, and Focus Zone follow that door. Krol'dok's six bosses (Slavecrusher Grox,
Twilight Commander Zarmok, War Handler Ashka, Nar'gurk, Bossman Toof,
Overlord Mugg) are in `bossNpcs`, and their 19 pieces are Boss drop in
Krol'dok Stronghold. The nine pieces Wowhead lists only on the Krol'dok
elites (287007-287016, no 287010) are Dungeon & Raid trash, named on
Krol'dok Brute, who drops all nine.
Table: `pipeline/data/dungeon_entrances.json`.

### What could not be indexed (2 Oct 2026)

Of 8,096 hunt items, **5,555** have a line and **2,541** do not. A second
pass filled gaps from the Questie location index
(`pipeline/scripts/enrich_coordinates.py`) and left every pin we already
had in place. That index is not loaded at runtime.

| Source | With a line | Without | Why the rest are missing |
|---|---:|---:|---|
| Boss drop | 663 | 0 | Classic entrance, or the two Forever doors above |
| Profession | 1,082 | 0 | Capital-city trainer for each faction |
| Quest reward | 1,501 | 103 | Starter has no outdoor pin in either index |
| Vendor | 768 | 661 | 257 unnamed; the rest have no outdoor pin |
| World drop | 1,521 | 1,757 | No named creature, and Questie has no classic-map spawn either |
| Object | 15 | 9 | Container was not a named object |
| Container / fishing | 4 | 10 | The container or pool is still unnamed |

Do not invent a city pin for a battleground vendor, and do not invent
numbers for the six Forever doors above.

### Pins (built)

Tracking a gearquest puts one pin on the world map, the same spot the
coordinate line shows for the viewer's faction. The pin leaves when the
hunt is untracked. The minimap does not draw hunt pins.

`Pins.lua` `PIN_ICONS` is one texture per normalized source, drawn at 24px
on the map and 18px in the filter list. `ApplyIcon` sets the texture. It
does not clear the icon's anchors, so a filter icon keeps its own point.

| Source | Art |
|---|---|
| Boss drop | `Interface\TargetingFrame\UI-RaidTargetingIcon_8` (skull) |
| Container | `Interface\GossipFrame\BankerGossipIcon` (chest) |
| Dungeon & Raid trash | `Interface\LFGFrame\UI-LFG-PORTRAIT` (Looking For Group eye) |
| Profession | `Interface\QuestFrame\UI-QuestLog-BookIcon` |
| Quest reward | `Interface\GossipFrame\AvailableQuestIcon` (regular quests) |
| Dungeon & Raid quest | atlas `questlog-questtypeicon-dungeon`, else the dungeon crop of `Interface\QuestFrame\QuestTypeIcons`. The hunt, the parchment title, the Quest reward flyout, and the map pin use it when the quest sends you into an instance. |
| Rare NPC | atlas `nameplates-icon-elite-silver`, else a crop of `UI-TargetingFrame-Rare` |
| Unsourced | `GearQuest/Art/GQ-Unsourced.png` (orange circle). The old ready-check mark is not used. |
| Vendor | `Interface\Cursor\Buy` (the buy-cursor sack) |
| World drop | `GearQuest/Art/GQ-WorldDrop.png` (sunset over dark hills). `Interface\Icons\Spell_Nature_FarSight` is not in this client, so that path draws nothing. |

Fishing and skinning use the profession book. A container source uses the chest. `Interface\GossipFrame\VendorIcon`
is not on this client. The world-drop icon is not the micro-button globe:
that texture is a tall button, and a crop of it draws as a dash or as
nothing. It is also not `Spell_Nature_FarSight`: that file is not in this
client, and `SetTexture` on it leaves the pin blank. The sunset is
`GQ-WorldDrop.png` in the addon, and the path includes `.png`.

The guided pin gets a blue ring (`UI-Minimap-Ping-Center`). Other pins do
not. Left-click calls `GQ.Guide:ShowEntry`. Right-click calls
`GQ.Tracker:OpenHunt`, which opens the log on Active and selects that hunt.
The tooltip lines are exactly `Left-click to Guide` and
`Right click to open Hunt`.

The Filter menu draws the same icon after the checkbox and before the
label. Profession, Boss drop, and Dungeon & Raid trash flyout rows do not.
The row hit width includes the icon.

The pin table is ours. Questie is not required in game.

### Guide (built)

`Guide.lua` loads after `Tracker.lua`. One guided hunt per character,
`GearQuestForeverCharDB.guideEntryId`. `settings.hideGuideArrow` is
account-wide and hides the arrow without clearing the id. A logout
countdown (`PLAYER_CAMPING`, cleared again if the player cancels) clears
only `guideEntryId`. `/reload` keeps it. `ReloadUI` and `C_UI.Reload` are
not replaced: `C_UI.Reload` is protected, and a replacement makes the
AddOn List Reload button fail with `Interface action failed because of an AddOn`.
Tracked hunts are not cleared. An old account-wide `settings.guideEntryId`
is dropped on init.

The frame `GearQuestGuide` is anchored `BOTTOMLEFT` of the arrow to
`TOPLEFT` of the tracker, offset `0, 4`. Dragging the arrow calls
`StartMoving` on the tracker. The texture is
`Interface\AddOns\GearQuestForever\Art\GQ-GuideArrow3D.png`, 32 frames in
one horizontal strip. Display size is 110×110. Frame 0 is the tip pointing
forward. `SetTexCoord` selects the frame. `SetRotation` is never called.
Inside 12 yards (`HERE_YARDS`) the text is `Here` and the frame is 16,
which points back at the player.

Aim matches TomTom and HereBeDragons. `atan2(east, north)` is normalized so
0 is north and the angle grows counterclockwise, the same way
`GetPlayerFacing` works. The sprite frames then turn clockwise, so the
bearing is `facing - angle`. `angle - facing` points the wrong way,
including west. If facing is not a number, facing stays 0.

Yards come from `GetWorldPosFromMapPos`. `WorldBasis` samples a step east
and a step north on that map, because world x is not east on every map.
The player delta is projected onto those two axes.

A hunt on another continent aims at the dock this character should board.
The ride is the one with the shortest walk to that dock plus the shortest
walk after the last landing, including a walk between two ships. The arrow
text stays `Ship`, `Zeppelin`, or `Skycutter`. Hovering it names the dock
and where to get off, `Ship in Auberdine to Southshore`. Inside 12 yards it
still says `Here`. The user waypoint stays on the hunt (`PlaceForeverPin`).
On arrival both are on one continent and the arrow aims at the pin.

Menethil Harbor, Southshore, and Auberdine are one ship, both ways.
Southshore is the stop in the middle, so the return from Auberdine calls
at Southshore before Menethil. Stormwind Harbor and Auberdine are a
separate ship, both ways.

| Dock | Faction | Kind | Where |
|---|---|---|---|
| Durotar zeppelin | Horde | Zeppelin | 50.8, 13.6, to Tirisfal and Grom'gol |
| Tirisfal zeppelin | Horde | Zeppelin | 61.0, 59.0, to Durotar and Grom'gol |
| Grom'gol | Horde | Zeppelin | Stranglethorn Vale 31.5, 29.6, to Durotar and Tirisfal |
| Ratchet | Both | Ship | The Barrens 63.6, 38.7, to Booty Bay |
| Booty Bay | Both | Ship | Stranglethorn Vale 26.0, 73.2, to Ratchet |
| Auberdine | Alliance | Ship | Darkshore 32.7, 43.7, to Southshore and Stormwind Harbor |
| Menethil north | Alliance | Ship | Wetlands 4.7, 57.0, to Southshore |
| Southshore | Alliance | Ship | Hillsbrad Foothills 50.6, 61.0, to Auberdine and Menethil Harbor |
| Stormwind Harbor | Alliance | Ship | Stormwind City 22.6, 56.1, to Auberdine |
| Menethil south | Alliance | Ship | Wetlands 5.0, 63.0, to Theramore |
| Theramore | Alliance | Ship | Dustwallow Marsh 71.0, 56.0, to Menethil south |
| Steamwheedle Port | Both | Ship | Tanaris 66.6, 22.0, to Powderfuse Port |
| Powderfuse Port | Both | Ship | Riverglades 78.1, 51.9, to Steamwheedle Port |
| Valanaar east | Alliance | Skycutter | Zephras Isle 65.9, 83.5, to Dalaran |
| Dalaran | Alliance | Skycutter | Alterac Mountains 12.5, 51.8, to Valanaar east |
| Valanaar west | Horde | Zeppelin | Zephras Isle 57.9, 80.9, to Skywatcher Plateau |
| Skywatcher Plateau | Horde | Zeppelin | Mulgore 34.3, 25.8, to Valanaar west |

Each tracker row has an **Enable Guide** checkbox. Checking it
calls `ShowEntry`. Clearing it calls `Dismiss`.

### Indexing a new or updated item

Every Wowhead Forever item-database scrape indexes coordinates for each
item it adds, in the same pass as the usual facts: tooltip stats, required
level, source, zone, npc, and quest. An existing item is indexed in that
pass only when its places changed: new droppers, new sellers, a source that
was empty, or a quest, door, or object pin that moved. A stat change, a
tooltip rewrite, or a rename leaves the stored coordinates as they are.
The lookup, when it runs, stores every real spot the pattern below keeps.
It does not store one pin chosen from the page. That list is what lets
`NearestCoordinateSpot` offer a nearby farm or seller to a player standing
anywhere. Also recheck items that are still Unsourced; if Wowhead now
names a source, index those ids the same way. Every new id is also checked
for New in Forever (`build_forever_new.py`) and stamped on the parchment
when the classic nether tooltip 404s. A profession source, new or already
indexed, is also checked for its recipe skill in that same pass
(`fetch_craft_skills.py`, the Wowhead Forever spell `learnedat`, not ForeverDB). Coordinates are patched with
`python pipeline/scripts/index_coordinates.py --ids <json list>`. A full
`emit()` rewrites every coordinate. The cache is
`pipeline/data/forever_wowhead/coord_cache.json` (gitignored). Use the
research user agent in that script. A Chrome user agent is rejected. An
HTTP 403 is not cached as "no pin"; the next run retries it.

The script writes `GearQuest/_generated/Data.Coordinates.generated.lua`
and `pipeline/data/coordinate_gaps.json`. The toc must keep loading
`Data.Coordinates.generated.lua`, `Map.lua`, and `Pins.lua`. An item that
lands in the gap file ships without a coordinate line. **Show on map**
stays disabled, and hovering it says we are missing exact coordinates.
Do not invent a pin so the button lights up.

What the lookup uses:

- Quest reward: where the first step of the chain begins. Walk the Wowhead
  series to that quest and pin its start. A later step's giver is where you
  continue, not the pin. If the first step starts inside a dungeon, pin
  that entrance. Heavehammer starts at Lost Relic Carry (Alliance) and
  Elder Knowledge (Horde), both at the Excavation Site door. Tempest's
  Weapons starts at Call of Air (Alliance Ironforge 46.2, 13.0; Horde
  Orgrimmar 37.4, 37.2 and Thunder Bluff 24.2, 20.4), not at Rau
  Cliffrunner. Note `(beginning of the quest or chain)`.
- Boss drop and raid trash: the dungeon or raid entrance in
  `pipeline/data/dungeon_entrances.json`, not the boss's room. Note
  `(entrance to dungeon or raid)`. Classic doors are the pre-Cataclysm
  entrance table. Forever doors with numbers are Hall of Thanes
  (Ironforge 43.6, 51.7), Ruins of Lordaeron (Undercity 71.6,
  11.4), and Excavation Site (Wetlands 47.8, 56.3). The other six Forever
  doors have a description and no numbers.
  Leave them unpinned until someone measures the door.
- Vendor: every NPC who sells it, from the Forever sold-by list. Note
  `(vendor that sells this)`. Each spot stores that seller's name (`npc`).
  The log, the guide, and the map pin use the vendor closest to the
  character. The description and the tracker say **Bought from** that
  person, not the one name stored on the hunt. Dirty Leather Bracers in
  Mulgore is Varia Hardhide at 43.8, 77.6. Lauren Newcomb is the name when
  the closest pin is hers in Undercity. A sentence after the first period,
  such as a reputation or honor cost, stays. Changing zone updates the
  parchment and the tracker. A faction-only vendor stays on
  that faction's list. When both factions sell the item, the stored hunt
  line can still name one seller per side. The line the player reads is
  the seller at the pin. `vendor_side.json` keeps an item off the
  other list only when every Wowhead seller is that one faction. A
  neutral seller stays on both. Anachronos stays on both, because both
  factions turn quests in to him. A battleground quartermaster with no outdoor
  pin stays a gap.
- World drop: a published camp in every zone a dropping creature lives
  in, from the Forever dropped-by list. Up to three spawns per zone, and
  only when they sit far apart. A dropper inside a dungeon becomes that
  dungeon's entrance. Note `(a farming spot)`. The log, the guide, and
  the map pin use the camp closest to the character. Spots are not tagged
  by faction, so both sides can farm a contested zone. Through level 15,
  when Wowhead lists no dropper, give each faction one pin already
  published on a mob, not the quest hub (`GENERIC_LOW_FARM`): Kobold
  Vermin in Elwynn Forest 47.4, 35.0 and Mottled Boar in Durotar 41.2,
  64.4 for levels 1–7, Harvest Watcher in Westfall 36.4, 50.4 and
  Plainstrider in the Barrens 47.5, 26.8 for levels 8–15. Above 15, that
  same missing-dropper case uses one shared catalog spot. Do not invent a
  coordinate.
- Profession taught by a trainer: the trainer pin. Note
  `(the trainer that teaches this)`. A Forever recipe whose source is an
  item, and whose trainer has not been seen in Forever, is not that pin.
  `pipeline/scripts/fix_dropped_recipes.py` reads the Forever profession
  shards and the Wowhead Forever dropped-by list for the plans. The note
  becomes `(where the recipe drops)`. NPC camps come from the coordinate
  cache. A dungeon uses the stored entrance, including Hall of Thanes,
  The Stockade, Ragefire Chasm, and Ruins of Lordaeron. Do not fill a
  missing page from classic Wowhead, dataEnv 1 or 8, or a TBC loot table.
  A page that has not been fetched stays on the trainer. **Runed Copper
  Breastplate** (2864, plans 2881) is one of the dropped plans. An
  automatic recipe, with no item and no Forever trainer, loses the trainer
  pin. The six leather helms
  (Brawler's, Trapper's, Stormrider's, Wisdom's, Defender's, Totemic) are
  boss drops of the Leatherworking pattern, not the helm, and not Karolek
  or Pawani. The description says the pattern drops from those bosses and
  shows the Leatherworking skill line. The helm is crafted. All six
  patterns drop in Blackfathom Deeps, Razorfen Kraul, and the Stockade.
  Scarlet Monastery drops Brawler's, Trapper's, and Defender's only.
  Stormrider's, Wisdom's, and Totemic do not. The pin is each dungeon
  entrance that pattern drops in.
  The six Leather Armor chests and the six Leather Pants from those sets
  are Merchant's Favor patterns. Pawani sells them at the Barrens camp and
  Daniel Stitchsong sells them at the Redridge camp. Do not pin those on
  Orgrimmar or Stormwind.
- Profession bought at a Merchant's Favor camp: the vendor pin in the camps
  table above, for every leatherworking, blacksmithing, tailoring,
  enchanting, and engineering piece whose hunt sentence names that camp.
  Note `(vendor that sells the recipe)`. Do not put these on Orgrimmar or
  Stormwind. Trainer recipes stay on the trainer pins.
- World boss with an outdoor pin: `(where this boss spawns)`.

Faction is a filter on spots that carry one. A world-drop camp has no
faction, so both sides can farm it. A vendor spot keeps the seller's
faction. Set `more=true` when more than one spot is stored. The log prints
`more coordinates for this` and shows the closest spot. The guide and the
world-map pin use that same closest spot. The other spots stay in the row
so the closest one can change as the character moves. Continent overview
maps (Eastern Kingdoms, Kalimdor, Azeroth, Outland) and an exact 50, 50
center are not coordinates.

`enrich_coordinates.py` only fills gaps. It must not replace a Wowhead pin
or a dungeon door. It does not run on the scrape. Unnamed world drops that
Questie also cannot place stay in `coordinate_gaps.json`.

Show on map opens that zone and sets the user waypoint. With the mouse UI,
tracked hunts draw their frames on the map canvas through the pin mixin, so
the pin stays on the spot when the map zooms. They do not use
`AddDataProvider`, and they do not write `WorldMapFrame.pinPools`. Do not
hook `WorldMapFrame` OnShow. The map's hide must not run addon code: a data
provider, or `Hide()` on a pin while the map hides, calls
`SetPreferredGamepadInteractTarget` and taints gamepad focus, so jump and
talking to an NPC stop working after the map closes. While the gamepad UI
is on (`InputDeviceInterfaceStyle` is `1` or contains `gamepad`), the canvas
gets no frames. Show on map and the guide still set the Blizzard user waypoint.
The log itself takes the pad while it is open and GearQuest is the window
being used. On the hunt list the arrows and the left stick move a gold
chevron and a blue highlight through the hunts and skip the filters. The
chevron sits to the left of the focused control, a smaller arrow inside a larger
one, and it eases toward that control. A click on a hunt moves it onto that
row. A soft gold glow follows the portrait ring and the window edges while GearQuest is the focused window. A square
control gets the blue button highlight. A wide row gets a blue wash, and a
hunt icon gets the blue box. LB sits above the side handles and RB below
them. A dark bar under the window reads A Select, Y Filters, Navigate, and B Close.
An open filter, play style, weapon, or spec menu gets a smaller bar under it
that reads A Select, Navigate, and B Close. The arrow, the gold border, the bumper marks, and both bars
hide while another window has the pad. Opening a Blizzard window while GearQuest has the pad gives that window the pad. A click anywhere on GearQuest takes the pad back. That check only reads
FrameControlsManager.currentFrame. Do not call its methods. Down on the hunt list moves to the next hunt. Up from the top hunt reaches Active, Completed, and Removed. Left and right move among those tabs, and down from a tab returns to the first hunt. On Settings, Lookup, and the Simulator, up and down walk the next control in that column and stop at the ends. The column is the controls whose left and right edges overlap the focus. Only when it has nothing left does a control within 140 pixels to the side count (`GamepadVerticalStep`). Left and right move only when a control sits that way. The first pick on a page is never the window close button. One press is one action. A direction does not also confirm or close. Closing Play Style, the source filter, or the weapon menu clears the highlight, so a card that just closed does not leave the blue square on the list. The top face button (Y / Triangle) moves the arrow onto the filter controls: the source filter, Play style, each slot header's arrow and (i), Hunts per gear slot, the spec name, and Turn off simulation (`GamepadIsFilterTarget`). It does not change the list. A second Y returns to the hunts. A on a filter control opens it. In the source filter menu the pad opens on the first source, not Deselect all. Moving onto a source opens its flyout the same as a hover, and the flyout stays open while the pad is on that row or inside it (`PadFocusWithin`). A on the source still only toggles it. The language menu takes the pad, and B closes that menu. The bottom face
button (A / Cross) confirms. Moving onto a checkbox or a button does not
change it. A on a hunt moves the arrow to Track. The d-pad and the left stick
then move among Track, Show on map, and Remove, and back to the hunts. The
right stick scrolls the parchment. The bumpers do not change those tabs.
The left bumper goes to the previous page and the right
bumper to the next, wrapping across Log, Lookup, Simulator, and Settings.
The level box and the search box open the on-screen keyboard when the
highlight lands on them. While that box has focus, the pad belongs to the
keyboard, and B leaves the box. A slider still steps left and right. The right face
button closes a menu, then the filters, then the log. Button names come from the mapped pad state, lined up so the bottom face button is confirm and the right face button is back. The raw state only fills a bumper the mapped state left out. The left bumper is the previous page. Do not treat Ctrl as the left bumper, and do not relabel a direction as Jump. Do not call FrameControlsManager methods. Do not walk UIParent children. Do not call SetUIFocusState. Mouse mode never starts the driver, and the click that takes the pad back does nothing until the log is open in gamepad UI. The highlight ticks only while the log is
open. Mouse mode never starts it. Closing the log stops it. The gamepad
cursor is held off while the log is open so a direction does not click the
control under it, and it is restored when the log closes. Do not parent pin frames to the map in this mode.
Pins are placed from the addon's own update only while the map is shown.
The world-drop icon is the addon picture `GQ-WorldDrop.png`. The icon stays
the same size on screen at every zoom. Its scale is the Hunt settings map
pin size (50% to 150%, 100% when unset) divided by the canvas scale. Do not
`SetIgnoreParentScale`. OpenMap zooms that canvas, and ignoring the parent
scale makes the icon gigantic. The same pin is translated onto a continent
map. The minimap does not draw it. The guided pin has the blue ring.
Left-click guides. Right-click opens the hunt. Untrack removes the pin.
Track and Untrack are one button under the reward, beside Show on map.
Exit sits in the footer on the log, the simulator, and settings. The first
time that button is visible and enabled it pulses gold
(`GearQuestForeverDB.ui.trackSeen`), the same wash as Play Style. A greyed
or hidden button does not pulse. The first click sets `trackSeen`. Hover
text on Track is white: `Click to track this hunt. The Guide feature can be enabled.`
Show on map is white too: `See where you can find this on the world map, and let the guide show directions.`
Missing coordinates stay `We are missing exact coordinates for this item.`

The slot-rank list ("Ranked for your level") opens only from the 13×13 info
button on that header. The rest of the header still collapses the slot.
The open panel stays while the cursor is on that header or the panel.

Untrack removes the hunt immediately. There is no confirmation. A filtered
hunt, a hunt outside the top three, and a hunt tracked during a simulation
all untrack the same way.

A simulated character passes `CanPlayerEquip` after the required level.
Weapon skill and `IsEquippableItem` describe whoever is logged in, so a
level 2 would otherwise hide a level 15 hunt. The required level is still
enforced.

## 22 Dec 2026

- **Engineering pieces with no Requires Level.** Keeria wore Green Tinted Goggles (4385) on a level 15 priest while the list showed Flying Tiger Goggles at rank 1. The goggles have no `Requires Level`, only `Requires Engineering (150)`, and the scorer had guessed level 25 from the item level. `eff_req` now starts such a piece at the level its Engineering skill can be reached: 75 at level 1, 150 at 10, 225 at 20, 300 at 35 (Wowhead's Forever Engineering guide, 26 Nov 2026). The skill comes from that line on the stored tooltip. When the tooltip also states a `Requires Level`, the later of the two levels is the wear level. Required level is at least 1. Goblin Mining Helmet, Goblin Construction Helmet, and Gnomish Goggles bind on pickup and need the specialization, which starts at 30. Gnomish Mind Control Cap has the skill stored and no such line, so it keeps the old rule. Eighteen pieces move. At 15 a priest sees Shadow Goggles, Green Tinted Goggles, Flying Tiger Goggles, and a combat rogue sees Green Tinted Goggles first. At 20 Spellpower Goggles Xtreme is rank 1 for priests and frost mages.
- **Two tooltip lines the parser missed.** Legwraps of Gathering Flame (278970) say the healing and damage are doubled after 5 seconds without moving. The `for 5 sec` made the parser treat the line as a proc, so the piece stored no healing. The parser now drops that condition sentence and stores the always-on 44 healing and 15 damage. Snowrunners (278656) say `Increases damage and healing done by up to 21 for all magical spells and effects`, a wording with no pattern. It now stores 21 and 21. Across 11,808 cached tooltips only these two items changed.
- **The damage half is `damageDone`.** The parser stored the Y in `healing done by up to X and damage done by up to Y for all magical spells` as `sp_from_heal`, which only healers score. The scorer then read the piece as healing only and kept it off every damage caster's list. It is `damageDone` now, the same as Staff of Westfall. Four items used it: Legwraps of Gathering Flame (44 and 15), Moonwoven Leggings (278203, 22 and 7), Dawnbloom Bracers (278545, 18 and 6), and Black Horn Necklace (279863, 11 and 4).
- **A band starts where an unstated piece can be worn.** The addon hides a piece below its stored required level. A piece with none stored has only the band start, so `collapse` ends the band before it. Gnomish Harm Prevention Belt (10721) is worn from 20 and was listed from 18 for Horde Enhancement.
- **Two generated files a rescore does not write.** `Data.ItemStats.generated.lua` (custom specs, the stat filter) was last written for v1.5.0: 118 listed items had no row and 600 rows were old. Run `emit_item_stats.py` after every rescore. CI runs it with `--check`. `Data.ForeverAudit.generated.lua` (the stored tooltip) was from 18 December. Run `emit_forever_audit.py` after a tooltip refresh. CI cannot check that one, because the tooltip cache is not in git.
- **Off-hand places.** Main hand and off hand share 30 weapon places. The block that adds a weapon new at this level filled them with main-hand weapons, and hunters lost off-hand weapons: Marksmanship Horde had none at 35 and 47. The off hand now keeps ten of the 30. `check_gear.py` fails when a hunter off-hand band from level 20 lists fewer than ten.
- **The score line reads the spec on screen (v1.5.6).** The Lookup hover passed the item's lowest-numbered row from any spec and any level, and `GearScoreTooltipLine` put that row's score on the current spec's 0-100 span. Determined Bun saw rank #2 with a red -10 against his rank #6 (Burial Shawl, custom Arcane, 56). `GQ.Data:ScoreLineEntry` runs first in `GearScoreTooltipLine`: the current rank list, then this spec's row at this level, then its nearest band. `check_rules.py` fails when that call is gone. It changes no stored score.
- **A cancelled arrow rebuild calls back (v1.5.6).** `RebuildCacheAsync` keeps its callbacks, so a replaced rebuild hands them to the next one, and a cleared cache releases them on the next frame. Without that `RefreshUI` stayed queued and the custom spec spinner never closed. `tests/addon/test_refresh_queue.py` covers it.
- **Language files.** `build-locale-names.py` and `build-locale-db2.py` keep every key already in the file, including `GQ.LocaleQuestTitle`, and an existing translation wins over a generated one. `check_locales.py` fails when a key in the committed file is gone.

## 26 Dec 2026 (v1.5.9)

- **Level 60 has its own weight table.** Levels 1–59 read `pipeline/data/weights.json` and the class sheet tabs. Level 60 reads `pipeline/data/weights_60.json` and the `{Class} 60` tabs. `score.py` `spec_row()` picks the file from the level being scored. The addon reads `GQ.ScoringWeights` below 60 and `GQ.ScoringWeights60` at 60 through `GQ:ScoringClassTable`. Hovering a premade spec shows the row for the level on screen. A 60 suggestion is written on the 60 tab. An accepted 60 change goes into `weights_60.json`, then that class is re-scored. `scripts/ci/check_scoring_weights_parity.py` fails when either Lua table drifts from its JSON file. `scripts/ci/check_level_weight_tables.py` fails when a 1–59 hunt was scored from the 60 row, or a 60 hunt from the 1–59 row. CI and the release job both run it.
- **Priest 1–59 and 60 rows.** Suibee's suggestions. Levels 1–59: Holy wand 7 and haste 0.1, Discipline wand 0.1, healing 0.85, and stamina 0.45, Shadow wand 0.2. Level 60: Holy wand 0.1 and haste 4, Discipline wand 7, healing 1.0, and stamina 0.08, Shadow wand 7. White Obsidian Wand (274425) stays Holy rank 1 at 39. At 60 Holy ranged rank 1 is Wand of Pale Light (278305). Priest was re-scored.
- **Each spec keeps its own tier version.** Henrik reported on 26 Dec 2026 that restoration druid was using the DPS Grovekeeper hands. Grovekeeper Handguards (280965) are Grovekeeper Raiment. Grovekeeper Mitts (280997) are Grovekeeper Ferocity. The Classes: line is the same on every version, so scoring used to put every version on every spec of that class. `tier_spec_ok` reads `pipeline/data/tier_spec_locks.json`. Hyjal crafts share the token itemset. Dungeon-set copies share one itemset and one set name, so those locks are item ids. Restoration druid: Raiment, and the healer Feralheart pieces. Balance: Eclipse and the caster Feralheart pieces. Feral: Ferocity and the melee Feralheart pieces. Bear: Rage and the defense Feralheart pieces. Restoration shaman: The Spiritcaller and the healer Five Thunders pieces. Elemental: The Spiritcaller's Storm and the caster Five Thunders pieces. Enhancement and enhancement tank: The Spiritcaller's Rage and the strength Five Thunders pieces. Holy paladin: Justice Armor and the healer Soulforge pieces. Retribution and shockadin: Justice Battlegear and the strength Soulforge pieces. Protection paladin: Justice Battleplate and the defense Soulforge pieces. Arms and fury: Battlegear of Glory and the melee Heroism pieces. Protection warrior: Battleplate of Glory and the defense Heroism pieces. Holy and discipline: Vestments of Conviction and the healer Virtuous pieces. Shadow: Raiments of Conviction and the caster Virtuous pieces. After the 26 Dec 2026 rescore, restoration druid Handguards are hands rank 26, feral Mitts are hands rank 6, restoration shaman Gauntlets are hands rank 23, elemental Gloves are hands rank 10, and enhancement Spaulders and Treads are rank 3. `check_gear.py` fails when a locked piece is on another spec. Hunter, rogue, mage, and warlock have one version each. Druid, shaman, paladin, warrior, and priest were re-scored.
- **GearQuest tooltip rows wrap.** A row added with `AddLine` and no wrap flag stayed on one line and stretched the tip. Stenotic's warlock hover grew to fit a long rank line. Every GearQuest row goes through `GQ.AddTooltipLine`, which passes wrap true. `scripts/ci/check_tooltip_wrap.py` fails when a row can stretch the tip. CI and the release job both run it.

## 30 Dec 2026 — Spell hit is its own weight

Spell hit is a percent weight of its own. Damage casters score it at that
row's Hit weight. Every other spec leaves it at 0. Score it only when the
item tooltip states Spell hit, or chance to hit with spells. Most items
print the unified line `Improves your chance to hit by N%`. That line is
Hit, including on a caster piece. Spell hit is rare. A rescore reads the
tooltip wording. It does not treat unified hit as Spell hit.

## 27 Dec 2026

- **The Watchers rings are both factions.** Henrik hovered Initiate's Signet of Ferocity (275968) on a Horde Survival hunter at 60. The tooltip said Not ranked for your faction. `REP_FACTION` in `score.py` filed The Watchers as Alliance, so Horde lists dropped every Nelanna Keeneye signet. Wowhead Forever lists the faction, the item, and A Ring of Gems as Side: None. Both factions buy the rings in Winterspring. The Watchers is off that Alliance-only map. Darkspear Raiders stays Horde. All nine classes are re-scored. The rings require level 60. `check_gear.py` fails when a Watchers signet is on one faction's list and the other faction's rank-30 score is not already above it. `tests/pipeline/test_score.py` fails when `rep_ok` drops a Watchers ring for Horde.
- **Outland reputation items are gone.** Honor Hold, Kurenai, Thrallmar, The Mag'har, and Tranquillien are off `REP_FACTION`. The 67 stored items that require one of those five reputations are removed from `items.json` and `sources.json`. Classic ids below 200000 stay, because those items can still be in Forever. `scripts/ci/check_forever_items.py` fails when one of those five reputations is stored again or appears on a hunt. Ingest skips an item that requires one of them. CI and the release job both run the check.
- **Kirin Tor crafts stay Alliance.** Wowhead Forever lists Kirin Tor as Side: Alliance. Archmage Alvareaux reacts Alliance only and sells the Friendly recipes in the City of Dalaran. Horde can earn the standing in that dungeon and has no Kirin Tor vendor. The reputation is not in `REP_FACTION`. The seller is Alliance in `npc_faction.json`. Azure Stormsewn Epaulets (277055) is the craft of that Tailoring pattern and is Alliance in `vendor_side.json`, the same lock as the other seven Azure crafts.
- **Restoration druid at 60 follows Ben's healing row.** Ben (aesri) posted the row on 26 Dec 2026 in #druid, from 333 top boss kills. Healing 1.0, spirit 2.6, mana per 5 2.6, intellect 1.5, crit 9.2, haste 4. He uses stamina 1.3. The shipped 60 row uses stamina 0.6. Spell power stays 0.3. The other restoration weights stay. Levels 1–59 stay on `weights.json`. After the druid rescore, Grovekeeper Handguards (280965) are restoration hands rank 4 at 60. They were rank 26. Umbrinoth's Heart (278913) is restoration neck rank 1. Do not copy this row onto the 1–59 tab.
- **Umbrinoth and the DungeonJournal pieces are indexed.** 25 ids entered `items.json`. Umbrinoth drops are `boss_drop` in Barrow Deeps, pin at the entrance. Warplate of Burden (278452) is Dreambound Cache in Hyjal Summit. Waistguard of the Inexorable (278944), Bracers of Unending Watch (278978), and Talons of the Iron Raven (279503) are Cache of the Warden in Barrow Deeps. Quel'Shalla, the Perfect Darkness (276786) is The Darkened Glaive, both factions, required level 60, pin at the Barrow Deeps entrances. Those five corrections are locked in `hunt_revisions.json`. Felclaw Gauntlets (278655), Drape of the Black March (278917), Doomseer Breastplate (278956), Doomwarden Spaulders (278987), Left Tusk of Umbrinoth (278990), Right Tusk of Umbrinoth (280573), and Ravenlock's War Horn (286014) had no Wowhead Forever dropper on that day and stayed `unsourced`. The 2 Jan 2027 section below has the sources Wowhead listed later. Do not invent a source. The 60 lists were scored again. Levels 1–59 stayed.
- **A physical spec keeps a spell-power piece.** `slot_rejects_item` and the source-alternate pass no longer drop a piece because `item_is_spell_gear` is true. The piece ranks on the stamina, armor, crit, and haste it has. Drape of the Black March is on Beast Mastery, Marksmanship, Survival, and warrior cloak lists.
- **Caster weapons pair again after the same-name pass.** `prefer_higher_same_name` sorts by score and could put a staff back in front of the one-hand it should pair with. `pair_weapon_styles` runs again after that pass for a main hand whose style is two-hand or one-hand.
- **Ukrainian, and the hunt names that were still English.** `ukUA` is a full locale. The language pack loads after the window tables are built, so `TranslateCaptured` runs from `ApplyLanguageSetting`. `SlotLabel` translates the English slot key. `GetSpecLabel` returns `L[opt.en]`. `GetSourceTag` translates the source label. Hunt-list rows use `CalmFont`, and ukUA and ruRU use `Fonts\FRIZQT___CYR.TTF`. Every locale's missing hunt-name count is 0. Hunter's Trophy is Трофей мисливця. A later hunt name goes into every `*.names.lua` and `*.db2.lua` in that same change.
- **Pawn import lists the scales.** Ben sent the patch. GODBANE asked for a custom scale. Import stat weights from Pawn opens `PawnScaleList`. Paste a Pawn string works when Pawn is not loaded. SpellPower fills spell power only. Healing as spell power stays as the player left it. Agouha reported Scoring failed with no reason, and a custom spec missing from the item tooltip when another spec was selected. `ScoreFailText` names the class addon or Item Stats. `OtherSpecRankLines` lists a saved custom spec by its own name.
- **An alt does not inherit obtained hunts.** Deadlybrew saw a chest marked obtained on a rogue who did not have it. `CharProgress` drops a row whose stamp still matches the old account list, once, and the login scan marks what this character has. `sharedObtainCleared` records that pass.

## 31 Dec 2026

- **The Filter window names Hit, Spell hit, and Ranged hit as Hit.** Scoring still stores the three keys apart, so a class that does not use Spell hit or Ranged hit does not receive Hit score from that line. Beast Mastery and Marksmanship include ranged-only hit. A caster spec, including the healer specs, includes spell-only hit. Survival, paladins, Bear Tank, and levels 1-9 keep ordinary Hit only. The sheet, the spec hover, and the custom spec editor still show the three scoring weights.
- **The effects sheet is the hunt score.** A Use, chance on hit, or when-struck line is scored from the accepted rows of `On use & hit effect items`. `pull_effect_scores.py` writes `pipeline/data/effect_scores.json`. `score.py` `effect_points` returns that number, or 0 when the item is not accepted. A relic that is not on the sheet still uses `RELIC.score_relic`. After a sheet change, pull, rescore every class that can wear a changed item, then `emit_item_stats.py`. A full rescore includes this sheet. Do not score a class from a stale `effect_scores.json`. `score.py` writes the SHA-256 of that file beside the class JSON. `payload.py` and `emit_early.py` copy the digest into the catalog. `scripts/ci/check_effect_scores.py` fails when a class catalog was not scored from the current sheet. CI and the release job both run that check.
- **A new effect item is listed and scored in the same pass.** After ingest, if the new tooltip has a Use, chance on hit, or when-struck line, run `build_effect_review.py`, add the row to the sheet, accept it, pull, emit item stats, and rescore the classes that can wear it. `scripts/ci/check_effect_scores.py` fails when a Forever effect item is missing from `effect_review.json` or from the accepted scores.
- **Pendulum of Doom is not scored at 60.** The chance on hit on Pendulum of Doom (9425) keeps its 1–59 score. Every level 60 cell on that row is 0. Paladin, warrior, hunter, and shaman were scored again.
- **Heart of Wyrmthalak for Protection paladin is 9.33.** A physical damage dealer stays at 70. Protection paladin uses the un-doubled score. Other tanks keep the score from their weapon damage weight.
- **Ironfoe extra attacks for Protection warrior are 40 on both bands, and for Enhancement tank 20.12.** The mace is worn from 55, so the 1–59 band and the 60 band use the same 40. Enhancement tank uses the Enhancement price. Protection paladin stays 1.31. Bear stays 12.8.
- **Three guide effects that scored 0 now have a score.** Rumination (278218) is an extra swing after a miss: 8% of swings miss, half of those misses strike again, and the 6 second cooldown caps the rate. Combat scores that line at 25.84 at 60. Right Tusk of Umbrinoth (280573) and Left Tusk of Umbrinoth (278990) score demon-only damage at one quarter of the normal rate. Protection warrior scores Right Tusk at 5.00 at 60. Adaptive Combat Assistant (272437) prices the 450 absorb as health per 5, and a tank also prices it as stamina while the shield is up. Protection warrior scores that line at 3.69 at 60.
- **The Blackrock Slicer wound follows the weapon weight.** The chance on hit on The Blackrock Slicer (13285) is extra damage a second, times that spec's weapon damage weight. Enhancement scores it at 49.14. Survival scores it at 63.82. The 1-59 score and the 60 score are the same.
- **Spell hit is its own weight.** Damage casters score Spell hit at that row's Hit weight. Every other spec leaves it at 0. Score it only when the tooltip states Spell hit, or chance to hit with spells.
- **Ranged hit is its own weight.** Beast Mastery, Marksmanship, and Survival score Ranged hit at 9.25, the same as Hit. Every other class leaves it at 0. The same numbers are on the level 60 tabs. Score it only when the tooltip states chance to hit with ranged weapons. Trueaim Gauntlets (13255) store that 3% as Ranged hit. The hunt lists score that line as Ranged hit. The Filter window counts that line as Hit for Beast Mastery and Marksmanship. This shipped in v1.6.2.
- **Survival starts with every weapon hand on.** The first Survival view left only Two-hand checked. `UsesBothWeaponStyles` now includes Survival, so Two-hand, Main Hand, and Off Hand start on. Beast Mastery and Marksmanship still start with two-hand.
- **The item tooltip preview ignores Hide unit gear tips.** That box is a target-tooltip option. With it checked, the item preview dropped **GearQuest score on tooltips** and **Ranks for your other specs**. Those lines now follow their own boxes.
- **A reputation change does not freeze the client.** Vilyawen selected a Theramore reputation hunt, then turned in a quest that grants reputation, and killed a mob that grants reputation. Expanding a collapsed reputation header fires `UPDATE_FACTION`. The old handler read standings again and rebuilt the parchment until the client stack overflowed. `FactionPanelBusy` ignores that echo. A later real standing change still rereads. Quest chain steps still turn green from `C_QuestLog.IsQuestFlaggedCompleted`.
- **Argent Dawn insignia rewards and Unbalanced Idol stay out.** The Purifier (22656) and the other Epic and Superior Armaments of Battle rewards stay in `forever_absent.json` until those turn-ins are active. Unbalanced Idol (210195) is a Season of Discovery relic and stays out.
- **Sheet ranks that moved.** Discipline has White Obsidian Wand at ranged rank 1 at 39, because the sheet scores its mana-cost chance on hit at 17.62. Protection warrior has Ironfoe at main-hand rank 1 from 55 through 60, and Quel'Serrar at rank 2 at 60. Protection paladin has Quel'Serrar at rank 16. Enhancement keeps Armor of the Fang at chest rank 1 through 22, both factions. Horde Survival keeps that chest at rank 1 at 19. Alliance Survival loses it at 19. Enhancement has Kodohide Legguards at legs rank 5 at 25, both factions.

## 2 Jan 2027 (v1.6.2)

The Ranged hit, combined Hit filter, Heart of Wyrmthalak, Ironfoe, Rumination, Tusk, Adaptive Combat Assistant, and Blackrock Slicer notes under 31 Dec 2026 also shipped in v1.6.2.

- **Hunt Companion.** Cowboy (cowboybenalman) asked on 27 Dec 2026 in #general how long a piece stays strong. `GearQuest/Companion.lua` is the handle under Log. It shows at most five upgrades, one per slot, item, and quest. The hunt that stays in its slot's top 5 longest comes first, then the bigger upgrade. Unsourced, owned, and removed items and finished quests stay out. The views are now, until a level (default +5), quest rewards, dungeons and raids, and investment. Investment reads gold, honor, tokens, and Auctionator, including `Orders:SuffixPrice`. The filter switch starts off, and the weapon and ranged filters always apply. A worn one-hander is compared with a one-hand hunt alone. Later levels come from `GetClassSlotEntryListAtLevel`, and `ReleaseProbes` frees them. The intro shows once per account (`ui.companionIntroSeen`). `tests/addon/test_companion.py` covers this. Cowboy is on the collaborators list.
- **One effect model.** Agouha reviewed 211 effects on 31 Dec 2026 in #bug-report. `procs.py` is deleted. `build_effect_review.py` prices damage as extra damage a second times the spec's `dpsWeight` (`dpsWeightRanged` on a ranged weapon). A spell-cast proc uses spell power, and a healer gets nothing from damage. No stated chance is 2 procs a minute, and a measured rate in `effect_review_ppm.json` wins. A hit plus a damage over time counts both, every tick counts, and a heal stays a heal. Both bands use the same estimator. `write_effect_review_sheet.py --refresh-accepted` updates accepted rows and keeps them accepted. `score.py` holds `HP_PER_STA` and `PPM_DEFAULT` for set bonuses.
- **Effect caps.** `capped_effect` and the named limits in `build_effect_review.py`: Red Whelp Gloves (7284), Helm of Fire (8348), and Mindtap Talisman (18371) at most 10, Gloves of Holy Might (867) at most 10 at 60, Mana Channeling Wand (18483) at most 30, and Mark of the Dragon Lord (13143) 0 for Protection warrior and at most 10 for the other tanks. A score under the cap stays. Highborne Research Tablet and Bolt's Charged Eyeball are below.
- **Weights, both bands.** Hunter Hit went from 11, 11.75, and 11 to 9.25, and Ranged hit matches it. Adirelle reported the missing ranged hit on 31 Dec 2026 in #hunter. The five items are Trueaim Gauntlets (13255), Infernal Trickster Leggings (17754), Marksman Bands (18296), Stoneshatter (18388), and Sash of the Grand Hunt (22207). Trueaim is hands rank 2 for every hunter spec at 54. Protection warrior Hit went from 25 to 9.25, and Prism of Duality (278304) is trinket rank 19 at 60. Enhancement `dpsWeight` went from 18 to 7.7, Agouha's suggestion (14 attack power per DPS, 7 times strength 1.1). A Pawn import for a hunter copies Hit to Ranged hit.
- **No Levels 1-9 column.** `levelling_1_9` is gone from both weight files, the scorer, the emitters, the addon, and the sheet. Levels 1-9 use each spec's row. Deleting that column broke the suggestion box, and `repair_suggestion_box` in `sync_weights_google_sheet.py` restores the Stat dropdown and the open Why cell without writing values.
- **Hunter Dual Wield.** Before 20 `route_for` adds no off hand for a hunter, and `collapse` splits hunter weapon bands at 20. `check_gear.py` fails on an earlier off-hand band or a band that crosses 20. From 20 `rank_survival_mainhand` orders Survival by the one-hander plus its best off-hand partner. The stored score stays the piece. `cap_weapon_bands` keeps Survival main-hand weapons by that pair score and reserves ten two-handers. `same_quest_choice` in `score.py` and `CanPairWeapons` in `Data.lua` never pair two reward choices of one quest. Shadowfang is rank 1 at 20. Riftbite (278665) is rank 1 and Deathbringer (17068) rank 2 at 60. `EntryFitsPaperDollSlot` accepts one-handers for a hunter, and `WornUnlistedWeaponScore` puts a worn weapon that left the list on the paired scale.
- **Conqueror's Pendant (270126).** Prendki reported on 31 Dec 2026 in #warlock that it was not ranked. `family_class_lock` read Conqueror's as the warrior set. That fallback now skips neck, finger, trinket, back, held, off-hand, and ranged. The pendant is Horde, required level 52, from Operation: Death to Angerforge (4132). The chain is 4081, 4082, 4122, 4121, 4132, and the pin for it and Conqueror's Medallion (12059) is the WANTED poster in the Badlands 3.8, 47.5. It is rank 1 from 52 through 54 for Affliction, Demonology, every priest spec, Balance, and Shockadin.
- **The addon hid 25 scored items.** `EntryMatchesPlayerClass` in `Data.lua` used its own set-name list. It now reads the `Classes:` line first, and `EntrySetFamilyClass` follows `family_class_lock`: item level 50 and up, and none of the skipped slots. Predator's Shroud (287044), Talons of Wrath (249441), Stormrager (16997), Redemption (22406), Vindicator's Belt (272404), Medal of Valor (270095), and the Sorcerer greens show again. `tests/addon/test_class_and_weapons.py` covers this.
- **Score box and Remove from map.** The parchment shows `Score:` beside Rank #N. `GQ.Map:Toggle` turns Show on map into Remove from map while that hunt is guided, and removes only the pin GearQuest placed, including a TomTom pin. `tests/addon/test_map_toggle.py` covers it.
- **Seven more Umbrinoth drops.** Henrik saw Left Tusk of Umbrinoth still Unsourced. Wowhead Forever now lists Felclaw Gauntlets (278655), Drape of the Black March (278917), Destructive Bindings (278948), Doomseer Breastplate (278956), Dreadbound Sabatons (278974), Left Tusk of Umbrinoth (278990), and Right Tusk of Umbrinoth (280573) on the Umbrinoth loot table (npc 259913). They are `boss_drop` in Barrow Deeps, carry the hidden boss note in `lore.json`, and pin both entrances, Mount Hyjal 70.0, 62.0 and Winterspring 49.8, 47.2. Hood of Fractured Halls (278972) was on that table and not stored, so it was indexed the same way. The zone page for The Barrow Deeps leaves Umbrinoth out, so read the boss page.
- **Ravenlock's War Horn (286014)** is the reward from Ravenlock's Quest (92545), both factions, required level 60. The pin is Loren Ravenlock in Mount Hyjal 68.6, 47.6. The trinket has no stats and no effect score, so it is on no hunt list.
- **Two Hyjal Summit pieces.** Wild God's Favor (278487) drops from Valdrus Blackthorne. Chaps of Faded Reverie (278408) is Dreambound Cache. Both pin the entrance at Mount Hyjal 85.0, 33.0.
- **The Darkened Glaive is a raid quest.** Wowhead Forever marks 97273 Type: Raid in Barrow Deeps. `Data.InstanceQuests.generated.lua` was built on 13 Nov 2026 and missed it, so Quel'Shalla (276786) counted as a regular quest. 97273 is now in `instanceQuest` and 276786 in `instanceReward`. Henrik asked for only that, so the description and the four chain steps stay. `tests/addon/test_instance_quests.py` fails when either id is gone.
- Every correction above is locked in `hunt_revisions.json`. Doomwarden Spaulders (278987) stays `unsourced`. Wowhead Forever lists no source, and Cache of the Warden does not hold it. All nine classes were scored again.
- **Dungeon & Raid quest and Dungeon & Raid Enjoyer.** Henrik renamed the Dungeon quest filter and the Dungeon Enjoyer play style. The saved ids stay `dungeon`, `quest_dungeon`, and `playDungeonEnjoyer`. Both read `EntryRequiresInstance`, so one list covers them and No Dungeons!. `Data.InstanceQuests.generated.lua` has no generator, and a new quest hunt that enters a dungeon or raid is added there by hand.
- **38 more quest rewards count.** Every regular quest reward was checked against Wowhead Forever's dungeon and raid quests, Questie's prerequisites and objectives, and ForeverDungeonJournal. Most were chains whose dungeon step was not stored: An Audience with the King, Celestial Power, Gnome Improvement, Venom to the Undercity, In Nightmares, Suppression, Saving Sharpbeak, A Thane's Gratitude, The Price of Hope, Old Fire-Eye, Forlorn Necklace, Curios of Curiosity, Findings for the Explorer's League, and The Tempest's Weapons. Others have no Type: Dungeon on Wowhead: Fire Hardened Mail and Brutal Armor (Razorfen Kraul), The Horn of Xelthos, The Eye of Bhossca, The Talisman of Kazdor, and A Lesson in Literacy. A Hero's Reward, The Wrath of Neptulon, and The Nightmare Manifests need closed raids on the way and count too. Each is locked with `instanceQuest` in `hunt_revisions.json`.
- **Raid quests.** Bough of the World Tree and Taldramir, the Onyxia head quests, the Hyjal Summit and Barrow Deeps quests, Undying Leaves, and Loren Ravenlock's tier quests are on the list. The Onyxia head rewards, Quel'Serrar, and the tier pieces are stored as boss drops and already counted. Outdoor group quests Wowhead calls Type: Raid stay regular (The Battle of Darrowshire, Armaments of War). So do Maul or Nothing! in the outdoor arena, the outdoor Dalaran city quests, Gathering Storm at the Hyjal Summit entrance, and the two chains after the outer Uldaman caves (Forbidden Knowledge, An Ambassador of Evil).
- **The nearest pin is measured across zones.** Henrik stood in Thunder Bluff and Worn Leather Gloves (1422) offered Elwynn Forest. Since v0.4.2 `local wx, wy = ok and WorldXY(world) or nil` in `Data.lua` kept only wx, so only camps on the same map were measured. The first repair looked for a parent zone, and in the client every city's parent is the continent. `MapBox` now measures each map once from the client and falls back to the bounds `emit_map_bounds.py` ships in `Data.MapBounds.generated.lua`. `PlayerWorld` reads the current map, the maps above it, the continents, then `UnitPosition`. Inside an instance it uses the entrance for that instance id, and with several doors the one nearest the last outdoor place. That place is saved per character and covers battlegrounds, the Deeprun Tram, and unknown instances. Spots on the same continent come first. Other continents follow by the walk over the guide's docks. The (i) list is sorted again on hover. `tests/addon/test_nearest_spot.py` runs on the real bounds and pins.
- **Highborne Research Tablet (260205) scores its effect at most 10.** Henrik saw it rank too high. Physical damage dealers went from 18.75 to 10 and Bear from 12.25 to 10, on both bands. Specs at or under 10 stay.
- **Bolt's Charged Eyeball (280032) scores its effect at most 10.** Henrik asked for the cap. On both bands all three rogue specs went from 22.88 to 10, Beast Mastery and Marksmanship from 21.36, Survival from 15.25, Enhancement from 11.75, and Arms from 10.68. Specs at or under 10 stay. All nine classes were scored again.

## 24 Dec 2026 (v1.5.8)

- **A plain name with " of " is not a random roll.** Cowboy (cowboybenalman) hovered Rune of the Guard Captain (19120) and Emblem of Slamming (275009) on 23 Dec 2026 in #bug-report. SwiftSaint saw the same error. Promethel hovered Pauldrons of Conviction (280917) on a Holy priest at 60. OleSchweaty saw character-panel tooltips disappear after `/reload`. v1.5.7 `LinkHasRandomRoll` returned true for any name containing ` of `. Those items have no ranked suffix, so `GearScoreTooltipLine` formatted a nil suffix (`Data.lua` bad argument #3 to `format`). The paint threw, `GameTooltip.gqScoreBusy` stayed set, and later bag and character-panel hovers skipped the GearQuest lines until `/reload`. The compare tooltip is a different frame, so its lines stayed. Greater Insignia of the Horde (274444) did not trigger it, because that hunter catalog had no ranked row for the format path. `LinkHasRandomRoll` now counts a name with ` of ` only when `GetEntriesByItemId` has a ranked suffix. `LinkSuffixName` returns nothing unless that test is true. The rank line formats a roll name only when `listed.suffix` is non-empty. `AddGearScoreToItemTooltip` paints inside `pcall` and always clears `gqScoreBusy`. `scripts/ci/check_tooltip_roll.py` runs those functions in Lua 5.1 and fails when a plain ` of ` name is treated as a roll. CI and the release job both run it. Do not put the name-only test back.
- **The token hunt names the crafted copy.** Forever has two items with the same name and set: the token piece (boss drop, item level 70-72, binds when picked up) and the crafted copy (profession, item level 60, binds when equipped). `hunt_name_key` keeps one display name. The parchment reads `GQ.Data.craftedTwin`, written by `pipeline/scripts/build_crafted_twins.py` into `GearQuest/_generated/Data.CraftedTwins.generated.lua`. Wildstalker's Gauntlets: token 280893, crafted 273901. The source-alternate cap counts each source on its own. On four lists the token sat below the viable floor, the boss-drop cap skipped it, and the weaker craft then entered because profession still had room. `prefer_higher_same_name` keeps the higher score of that shared name. The crafted copies stay off those hunts.
- **The hunt row number is the rank list.** `HuntDisplayRank` returns only `VisibleSlotRank`. A spec that never ranked the item says `Not ranked for` that spec, and does not borrow another spec's last ranked level.

## 23 Dec 2026 (v1.5.7)

- **Sageblade and The Persuader are obtainable.** Bagel (bagel1133) reported Sageblade (22383) on 22 Dec 2026 in #paladin. `forever_absent.json` still said the plan dropped only in closed raids. Plans: Sageblade (22389) now drops in open content. The stored hunt is a boss drop: Onyxia in Onyxia's Lair, and Tyranosaur in Shaper's Terrace. The sword binds when equipped, requires level 59, and needs Blacksmithing 300 and Master Swordsmith. Protection paladin and Shockadin have it at main-hand rank 1 at 59, both factions. At 60 Protection paladin has it at rank 2, behind Quel'Serrar, and the guide place is 1. Protection warrior has it at rank 6 at 59. Frost, Fire, Arcane, and the Battle Mage specs have it at main-hand rank 2 at 59. The Persuader (22384) was locked the same way. Its plan drops from Onyxia. Protection warrior has it at main-hand rank 1 at 58 and 59. Fury has it at rank 2 in both hands at 58 and 59. Combat and Subtlety have it at rank 4. Both ids left `forever_absent.json`. A later `apply_forever_absent.py` must not put them back. World bosses stay off the hunt.
- **Quel'Serrar's chance on hit is scored for this sword.** The blade (18348) was already a hunt once Onyxia's Lair opened. The chance on hit was left unscored, so a protection tank ranked it below swords with printed defense. The accepted sheet row is now the score. In v1.6.2 Protection warrior has it at main-hand rank 2 at 60, behind Ironfoe. Protection paladin has it at rank 16. Fury has it at rank 18. Do not put 18348 back on the banned list, and do not leave this proc unscored.
- **The unfiltered list is the rank.** Determined Bun saw a rank that disagreed with the score. Nexim wore Emerald Gauntlets of the Bear (10277) on a Horde Protection warrior at 55: the Hands list ranked them, and the tooltip said Last ranked at level 52. Blue-Yoshi2015 saw a green arrow both ways on a random roll that was not the listed jackpot. The tooltip Rank #N is this level's rank list (`VisibleSlotRank`, `RankListRoll`). A piece the list left out says it is not ranked for your level. A roll that is not the listed roll is scored from the link, and the tooltip names the listed roll. `HuntListRank` no longer falls back to a stored `curatedRank`. The stored catalog is that unfiltered list. `check_unfiltered_ranks` in `scripts/ci/check_gear.py` fails when ranks do not close up, when the same item and roll is on one band twice, or when a higher rank has a lower score outside MainHand and SecondaryHand, except a set piece. A filter hides rows. It does not renumber them.
- **A rank title on a drop is not a faction lock.** Nexim (nexim5764) reported Sentinel's Gloves (250552) on 22 Dec 2026 in #warrior. The gloves drop in Zul'Farrak, Blackrock Depths, and Maraudon, and both factions can loot them. `pvp_side` used to file any name that starts with a rank title as one faction's PvP gear, unless the source was Profession. A boss drop, trash drop, or world drop now skips that name test. Sentinel's Gloves are on both faction lists. Protection warrior has them at Hands rank 3 at 50, both factions. The same pass put Sentinel's Boots, Protector's Chain Shirt, Protector's Chain Leggings, Protector's Chain Helm, Marksman's Girdle, Outrider's Gloves, Warlord's Axe, the green Champion's pieces, and the Grunt's pieces on the faction that can loot them. A vendor with a rank title stays one faction. `check_pvp_drops` allows a one-faction row only when the missing faction's rank-30 score is already above that piece. Protector's Chain Leggings (250495) are Protection paladin legs rank 1 from 20 through 24, both factions, and stay on the Protection warrior list through 25.
- **Hammer of the Fallen Thane is paladin only.** mr_butterbear reported it on 19 Dec 2026 in #missing-or-wrong-items. A Thane's Gratitude only a paladin can take. The hammer (227935) is off the priest, druid, and shaman lists. Protection and Shockadin have it at main-hand rank 1 at 54, both factions. Holy has it at rank 3 at 54.
- **Two sources that were still in Outland.** Worn Shortsword (25) is bought from Brammold Deepmine in the City of Dalaran, Alliance only. It is on Alliance lists at levels 1 and 2. Left-Handed Blades (15909) keep the two-seller sentence and four pins: Ariyell Skyshadow in Darnassus 58.6, 44.8; Thalgus Thunderfist in Ironforge 61.6, 89.0; Bartram Haller in Alterac Mountains 14.6, 71.2; Shoma in Orgrimmar 81.6, 19.0. The three city sellers cost 1g 98s 96c. Bartram Haller costs 2g 21s 7c. The zone stays empty so both factions keep the hunt. `check_gone_zones` fails when a hunt's zone is Outland or Netherwing Ledge.
- **Holy Priest weights.** Heal 0.85, spirit 0.73, stamina 0.45. The old row was 1.0, 0.65, and 0.08. Legwraps of Gathering Flame (278970) are Holy legs rank 3 at 60, both factions. After a `weights.json` change, run `python scripts/sync_shipped_weights.py` and `node scripts/generate-stat-weights-lua.mjs`.
- **Beads of Ogre Mojo.** Determined Bun reported Beads of Ogre Mojo (22149). The neck is on healer lists from 58. Holy priest has it at rank 8 Alliance and rank 7 Horde at 58. Falrin's Vendetta is step 14 of the dungeon-set chain. The pin is the chain start, An Earnest Proposition: Deliana in Ironforge 42.2, 52.6 for the Alliance, Mokvar in Orgrimmar 34.4, 37.4 for the Horde. The old pin was Ironforge only, so Horde lost the hunt.
- **Secret strings, inspect, and hover.** eveningchill's player tooltip compared a secret mouseover name. `PlainName`, `ShortName`, and `PlayerGuid` drop a secret. An inspect item link uses `PublicItemLink`, and the item-tooltip post-call is wrapped in `pcall`. The hunt row and the Lookup row highlight under the cursor (`CursorOverListRow`, `RefreshListRowHovers`).
