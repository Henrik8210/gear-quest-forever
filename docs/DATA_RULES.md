# GearQuest data rules

Rules for adding, importing, and maintaining gear quest entries in `GearQuest/Data.lua`. Follow these when curating data from Wowhead, in-game research, or leveling guides.

**GearQuest Forever — target vs today:** Forever’s **target** is Classic 1–60 (+ Forever deltas). **Today**, all nine classes are on the Forever scoring model (jackpot suffixes, leveling survivability + endurance, no TBC guide pin). See [FOREVER-SCORING.md](../pipeline/docs/FOREVER-SCORING.md).

**Effects sheet — read this before a rescore.** A Use, chance on hit, or when-struck line is scored only from the Google Sheet tab `On use & hit effect items`. `python pipeline/scripts/pull_effect_scores.py` writes the accepted rows to `pipeline/data/effect_scores.json`. `score.py` `effect_points` returns that sheet number, or 0 when the item is not accepted. Damage is the extra damage a second, times that spec's weapon damage weight. A spell-cast proc uses spell power. A line with no stated chance is two procs a minute. A stated chance or a measured rate wins. Gloves of Holy Might (867) proc at most once a minute. At level 60 a spec whose effect score is above 10 scores that effect at 10. Red Whelp Gloves (7284), Highborne Research Tablet (260205), and Bolt's Charged Eyeball (280032) score at most 10 for every spec at every level. Mark of the Dragon Lord (13143) scores 0 for Protection warrior, and at most 10 for Protection paladin, Enhancement tank, and Bear. Mana Channeling Wand (18483) scores at most 30. Helm of Fire (8348) and Mindtap Talisman (18371) score at most 10. A full rescore includes that file. After a sheet change, pull, rescore every class that can wear a changed item, then `python pipeline/scripts/emit_item_stats.py`. When a new item is indexed and its tooltip has one of those lines, add it to the effects list in the same pass and score it: `python pipeline/scripts/build_effect_review.py`, the sheet, accept, pull, emit item stats, and rescore the classes that can wear it. `score.py` writes the SHA-256 of `effect_scores.json` beside the class JSON. `payload.py` and `emit_early.py` copy that digest into the catalog header. `scripts/ci/check_effect_scores.py` fails when a Forever effect item is missing from the review list or from the accepted scores, and when a class catalog was not scored from the current sheet. CI and the release job both run that check.

**3 Dec 2026 — read this before a rescore.** These are the misses from that night. The sentences already existed further down, and the code did not match them. A later pass reads this block first, then the function it names, then the item.

- Spell hit is scored only when the tooltip states Spell hit, or chance to hit with spells. Ranged hit is scored only when the tooltip states chance to hit with ranged weapons. A unified `Improves your chance to hit by N%` stays Hit. Do not read a Spell hit line or a ranged-only hit line as ordinary Hit.
- Hit, Spell hit, and Ranged hit stay three stored keys. The split exists so a class that does not use Spell hit or Ranged hit does not receive Hit score from that line. Ordinary Hit in the game also grants spell hit and ranged hit. Spell hit grants only spell hit. Ranged hit grants only ranged hit. A rescore keeps `hit`, `spellHit`, and `hitRanged` apart.
- The Filter window names all three Hit. Beast Mastery and Marksmanship with 5% ordinary hit and 3% ranged-only hit see 8% Hit. A caster spec, including Holy priest, Discipline, Restoration druid, and Restoration shaman, adds spell-only hit into that same Hit number. Survival, paladins, Bear Tank, Feral, Enhancement, and levels 1-9 keep ordinary Hit only.

- `obtainable` false is `sources.json` only. The hunt leaves the addon when `python score_all.py` finishes in `pipeline/scripts` and the catalogs are copied. Ranks close in that pass. Deleting Lua rows and renumbering them is not a rescore.
- Lock every id in `forever_absent.json` and run `python pipeline/scripts/apply_forever_absent.py` before that command. One pass. The command is `python score_all.py` with the working directory `pipeline/scripts`.
- Closed raids are only the names in `absentRaids`: Molten Core, Blackwing Lair, Zul'Gurub, Ruins of Ahn'Qiraj, Temple of Ahn'Qiraj, Ahn'Qiraj, Naxxramas, Zul'Aman, and the Scarlet Enclave. Onyxia's Lair, Hyjal Summit, and Barrow Deeps are in `openRaids` since 9 December 2026.
- Upper Blackrock Spire and Lower Blackrock Spire are Blackrock Spire. For The Horde! stays: Blackhand's Breadth (13965), Mark of Tyranny (13966), Eye of the Beast (13968). Blackrock Depths is a dungeon. A Taste of Flame stays: Shaleskin Cape (12066), Wyrmhide Spaulders (12082), Valconian Sash (12083), from Bael'Gar. Drakefire Amulet is General Drakkisath in Blackrock Spire and stays. The Brood of Onyxia in Dustwallow Marsh stays. Dire Maul, Scholomance, Stratholme, Sunken Temple, Zul'Farrak, the Deadmines, and the other dungeon entrances stay. Atal'Hakkar is the Sunken Temple. Garrick Padfoot is not Garr.
- The Perfect Poison starts in Silithus, at Dirk Thunderwood in Cenarion Hold. The objective is a poison sac from Kurinnaxx in the Ruins of Ahn'Qiraj and one from High Priest Venoxis in Zul'Gurub. The rewards stay out: Fahrad's Reloading Repeater (22347), Doomulus Prime (22348), The Thunderwood Poker (22377), Ravenholdt Slicer (22378), Shivsprocket's Shiv (22379), Simone's Cultivating Hammer (22380). The quest name is `raidQuests` in `forever_absent.json`. A stored objective that names an `absentRaids` zone, Primal Hakkari, Zandalar Tribe, or Brood of Nozdormu is the same lock. The pickup zone is not the gate.
- Core Marksman Rifle (18282) and the other Molten Core crafts listed under `forever_absent.json` `items` stay out. The rifle was `unsourced` with an empty zone, so a zone check never saw Molten Core. The id is the lock. `scripts/ci/check_gear.py` fails when any id in that `items` list is a hunt.
- `Classes:` is the class lock, including a one-class line that ends at a newline. It wins over the set-name fallback. Premier Dragonhide Helm (272471) says `Classes: Druid`. It is a druid hunt. Leather does not put it on a hunter list. Vindicator's Belt (272404) says `Classes: Paladin`. The name starts with Vindicator, and that fallback used to file it as warrior. The tooltip wins. It is a paladin hunt. `scripts/ci/check_gear.py` reads `pipeline/data/class_tooltip_locks.json`. The Wowhead tooltip cache is not in git. A new `Classes:` line is copied into that file in the same change.
- Season 1 quality 4 strips a leading `Premier ` before the title test. Knight-Champion's is Alliance. Centurion's is Horde. A Wowhead Side of None does not put a rank title on both factions. The blue Premier sets stay: Plate, Beasthide, Chainmail, Dreadweave, Lunarhide, and Dreamhide.
- Horde can loot Edwin VanCleef's Deadmines boss drops (Cruel Barb 5191, Cape of the Brotherhood 5193, Corsair's Overshirt 5202, Blackened Defias Armor 10399). Horde cannot pick up The Defias Brotherhood. Tunic of Westfall (2041), Staff of Westfall (2042), and Chausses of Westfall (6087) stay Alliance.
- A pin is a published Forever coordinate. A Horde vendor does not get a Stormwind pin, and an Alliance vendor does not get an Orgrimmar pin.
- Stillwind String (254679) is a datamined placeholder, quality 0, with no source. It is a test item. `hidden_spell_item()` in `score.py` rejects that name, and the id is in `forever_absent.json` `items`. Finish the lock list before `score_all.py`. Do not start the pass and then add the next id after a class has already written its file. The class that already wrote is the only one scored again.
- World bosses stay off the hunt lists. The names in `worldBosses` are Azuregos, Lord Kazzak, Emeriss, Lethon, Taerar, and Ysondre. The names in `absentBosses` stay off too: Prince Skaldrenox, Lord Skwol, Baron Kazum, High Marshal Whirlaxis, the three Silithus colossi, Ivus the Forest Lord, and Lokholar the Ice Lord. The check is the dropper's name on a boss drop or a rare. Gill is a rare in The Drowned City, not an absent boss. Gill's Gills (286646) and Tidebound Dagger (286649) stay. The pin is the Stranglethorn Vale entrance. Seal of the Damned (23025) and Warmth of Forgiveness (23027) are the Four Horsemen chest in Naxxramas. The stored source says Bottle of Disease in Ashenvale. Ring of the Eternal Flame (23237) drops from Dread Creeper in Naxxramas. The stored source calls it an Eastern Plaguelands world drop. Ritssyn's Ring of Chaos (21836) and Gloves of the Immortal (21888) drop from Vekniss Soldier in the Temple of Ahn'Qiraj. The ring is stored as a Silithus world drop. Ritssyn's Wand of Bad Mojo is Baron Rivendare in Stratholme and stays. All of the raid pieces stay out. Atiesh (22589, 22630, 22631, 22632) stays out until Naxxramas is open.

**When a raid opens.** Take only that raid's name off `absentRaids` and put the same name in `openRaids`. `apply_forever_absent.py` reads `absentRaids`. `openRaids` is the record of what opened. On 9 December 2026 the three names are `Barrow Deeps`, `Hyjal Summit`, and `Onyxia's Lair`. Molten Core, Blackwing Lair, Zul'Gurub, both Ahn'Qiraj raids, Naxxramas, Zul'Aman, and the Scarlet Enclave stay in `absentRaids`. Then delete the single ids that exist only for the raid that opened. For Onyxia's Lair those ids were Quel'Serrar (18348), For All To See (18403, 18404, 18406), and Onyxia Scale Cloak (15138). They are hunts now. The Hyjal Summit trash piece (274560) left with that raid. Do not put 18348 back on `forever_absent.json`. Also delete every `items` id whose reason names Malleable Essence of Nature. That reagent is acquired from disenchanting Hyjal Summit or Barrow Deeps items, so those crafts stay out until the raids open. Outlaw's Collar (279253) is one of them. Leave Chromatic Cloak (18509). It still needs Blackwing Lair scales. Breastplate of the Chromatic Flight (12895), Legguards of the Chromatic Defier (12903), and Legplates of the Chromatic Defier (12945) are already hunts. Awbee in Upper Blackrock Spire starts them after Gyth drops the Chromatic Carapace. Cloudkeeper Legplates (14554) are a world drop from elites around level 55-63, not the Silithus colossi. Titanic Leggings (22385) are Blacksmithing 300 and Armorsmith. The pattern drops from Crimson Gallant in Stratholme. Leave The Perfect Poison (22347, 22348, 22377, 22378, 22379, 22380). That quest needs Ahn'Qiraj and Zul'Gurub. Run `apply_forever_absent.py`. A row stamped with the raid name comes back. A row stamped `item` stays out until its id is deleted. Then `apply_client_missing.py --refresh` on the new client build. The Onyxia boss drops stored today (Stormrage, Bloodfang, and the other classic helms) and the Hyjal Summit vendor rows (Onslaught and the rest) are missing from build 1.60.1.70938, so they stay out until a build has them. Barrow Deeps has no gear rows stored yet. New Forever loot is ingested after the name is off `absentRaids`, or the new rows get locked again. One `python score_all.py` from `pipeline/scripts` after that. Ranks close in that pass.

**15 December 2026 index (v1.4.9).** The DungeonJournal addon listed the loot of the three open raids. Every id was then read from its Wowhead Forever item page, one page at a time, and the stats are the dataEnv 16 tooltip. 718 pieces entered the class lists. Onyxia's Lair, Hyjal Summit, and Barrow Deeps boss drops are `boss_drop` with the boss as the npc and the raid entrance as the pin. Raid trash is `raid_trash`. The nine Tier 1 sets (Grovekeeper, Wildstalker's, Manaflare, Justice, Conviction, Grimstitch, Spiritcaller, Demonheart, Glory) are `boss_drop` on the boss that drops the token: head Onyxia (The Eyes of the Spire), shoulders Kathris the Haunted (The Weight of the World), chest The Wild King (Heart of Flesh, Heart of Stone), feet Tracker Stillwind (The Path of Frost). Loren Ravenlock in Mount Hyjal takes the token. Hands and legs are filed in Barrow Deeps with no boss, because the boss is not confirmed, and the chain says the quest will be added later. The crafted tier copies are Aisarra Nightmeadow's recipes for Malleable Essence of Nature or a Seal of Armorcrafting. The Watchers signets are Nelanna Keeneye in Winterspring: Initiate's at Friendly, Tracker's at Honored, Watcher's at Revered, Warden's at Exalted. The Premier High Warlord's weapons are Sergeant Thunderhorn in Orgrimmar and the Premier Grand Marshal's weapons are Captain O'Neal in Stormwind, rank 14, honor and Marks of Honor. The rank-titled Premier epic armor (Warlord's, General's, Legionnaire's, Centurion's, Champion's, Field Marshal's, Marshal's, Knight-Captain's, Knight-Champion's, Lieutenant Commander's) has no seller on Wowhead Forever and stays Unsourced. Quel'Serrar starts from Nostro's Compendium of Dragon Slaying in Dire Maul. Bough of the World Tree is the Taldramir chain from Twisted Bough of the World Tree (Nythus the Dreambound), and an exact score tie ranks the higher quality first, so Taldramir is rank 1 above it. The December client refresh brought back the Onyxia drops, three Dire Maul drops from Isalien and Mor Grayhoof, four rares, and the three Malyfous Darkhammer quests. It also brought back twelve Forever spec copies of the dungeon sets that the old build did not have: Feralheart (226773, 226776, 226783, 226786, 226792, 226795, 226801, 226804) and Virtuous (226945, 226947, 226957, 226960). They are the same Saving the Best for Last chain as the rest of those families and stay. No id indexed that day is on a banned list, and none of the ids that left `forever_absent.json` belongs to a raid that is still closed. Hyjal Summit Trash Weapon (274560) is a quality-0 record and is not a hunt.

**17 December 2026 (v1.5.0).** Built from player reports between 10 and 16 December. Every correction that a later scrape could undo has a row in `hunt_revisions.json` naming the reporter. The rules are in `.cursor/rules/forever-scoring.mdc` ("17 Dec 2026 (v1.5.0)") and `pipeline/docs/FOREVER-SCORING.md`. In short:

- A set line (`(2) Set:`, `(6) Set:`) is not a stat on the piece. The ingest cuts the tooltip at the item-set link. Blessed Plate Helm (250593) has no `spHoly` and no resistance from its set.
- A proc that lasts `for N sec` is not a passive stat. Sang'thraze the Deflector (9379) has no stored parry.
- Resistance is five keys: `resFire`, `resNature`, `resFrost`, `resShadow`, `resArcane`. The single `resist` key is gone from items, random suffix rows, weights, and saved custom specs (`CarryOldResist`). `pipeline/scripts/split_resistances.py` split the stored rows once.
- Spell piercing (`spellPen`) is read from `Your spells pierce N Magical Resistance`.
- 1,061 random-enchant items gained suffix rows. The Forever-only rolls (Ebon Scimitar of Magic, Greater Scythe and Murphstar of the Sorcerer, Duskwoven Gloves of Shadow Wrath) come from player tooltips. See [SUFFIX-RANDOM-ENCHANT.md](SUFFIX-RANDOM-ENCHANT.md), "Filling the suffix tables", before running the converter.
- A dungeon-set quest piece and its Forever spec copy are both listed when the stats differ (`hunt_name_key` in `score.py`, `pick_name_key` in `payload.py`).
- The addon's live score reads `GQ.ScoringWeights` from level 1 through 59 and `GQ.ScoringWeights60` at level 60. Those tables come from `pipeline/data/weights.json` and `pipeline/data/weights_60.json`. The Google Sheet has the same split: class tabs for 1–59, and `{Class} 60` tabs for 60. Hovering the spec name on the log shows the row for the level on screen. `score.py` `spec_row()` picks the JSON file from the level being scored. `scripts/sync_shipped_weights.py` copies `weights.json` into the older per-class files, `node scripts/generate-stat-weights-lua.mjs` writes both scoring tables, and `scripts/ci/check_scoring_weights_parity.py` fails when they differ. `scripts/ci/check_level_weight_tables.py` fails when a 1-59 hunt was scored from the 60 row, or a 60 hunt was scored from the 1-59 row. A 60 suggestion is copied into `weights_60.json`, then that class is re-scored. Do not copy a 60 number onto the 1–59 row.
- Faction and source rows: Shapeshifting Sentinel's Strides (284403) Horde in `drop_faction.json`, Furs of the Earthen Ring (271719) Horde in `quest_faction.json`, Waterlogged Burial Shroud (274612) and Heart of the Primeval (274615) `raid_trash` in The Drowned City, Shard of the Splithooves (10659) required level 50 from Petty Squabbles. Moonmist Mask (278929) is pinned in `client_item_overrides.json` to the in-game tooltip.
- Six named boss drops are still `obtainable: false` with "no obtain path found in the world database" (18316, 18320, 11743, 11768, 13164, 12469). That is a data bug, not a closed raid. See `BACKLOG.md`.

## Data sources (read this first)

GearQuest uses **two different pipelines**. Do not apply one pipeline’s rules to the other.

| Source | Levels | Classes | How it gets in | Authoritative doc |
|--------|--------|---------|----------------|-------------------|
| **Curated** (`Data.lua`) | Empty. The old Horde `foreverDelta` pins were duplicates of scored rows | None | Do not add a hand-written pin. The class catalog is the hunt list | This file (§ Curation workflow) |
| **Generated** (`_generated/*.lua` → `DataAdapter.lua`) | **1–9 and 10–60**, both factions, per spec | **Nine classes**, including paladin and warrior 1–9 | Forever `score.py` (`pipeline/`); damage then survivability then endurance | [`pipeline/docs/FOREVER-SCORING.md`](../pipeline/docs/FOREVER-SCORING.md) |

**Forever max level is 60** (`GQ.MAX_PLAYER_LEVEL` in `Core.lua`). TBC **level 70** curated data was removed; do not re-import Phase 3 AtlasLoot into this repo. Generated bands are capped at **60**. Migration phases: [FOREVER-DATA-MIGRATION.md](./FOREVER-DATA-MIGRATION.md).

**Paladin and warrior 1–9** come from the same scorer as every other class (`paladinEarly1to9`, `warriorEarly1to9`), both factions, per spec. Do not put a hand-written Alliance mail list back into `Data.lua`, and do not emit a Horde-only `Horde.1to9` file. **10–60** is `paladinPicks` and `warriorPicks`. All nine classes merge into `GQ.Data.entries` through `DataAdapter.lua` when that class is played or simulated. Only the class on screen is expanded, and only for the faction on screen. The other faction is read on demand. See [ADDON-DATA-LAYOUT.md](./ADDON-DATA-LAYOUT.md). Sanity check:

```powershell
node scripts/verify-generated-bis.mjs
```

Always use `node scripts/verify-generated-bis.mjs` for the live entry count, not a stale figure. All nine classes are Forever `score.py` regens with the Wowhead Forever pool (id ≥ 200000) merged in. Levels 1–9 are scored **per spec** for every class, both factions. Paladin and warrior are not a hand list. The Horde `foreverDelta` pins have been removed from `Data.lua`. Those items stay in the class catalogs at the scored rank.

### Ranking philosophy by source

| Source | What “top 3” means |
|--------|---------------------|
| **Forever pins** (`Data.lua`) | A few Forever pieces that compete with the scored bands. Not a 1–9 catalog. Do not hand-write a paladin or warrior leveling list. |
| **Generated (all classes 1–60)** | **Combat value** in this order: **damage** (spec primary) first, then the stamina, armor, intellect, and mana the sheet already gives a weight. The sheet number is the score. Do not multiply those stats by level. Random-enchant greens rank on the **jackpot** (top of the suffix range) — a 9.5% +7 Agi roll that would be #1 must appear as BiS #1. Warrior Protection does not score spell power; defense on a caster piece is a notable, not rank 1. Shaman **Enhancement Tank** is a hybrid (1h + shield, like paladin Protection). Max **3 unique names** per slot. There is no notable shelf. Level 60 uses `weights_60.json` and the class 60 sheet tab. A spec with a page in `pipeline/guides/forever_bis.json` keeps the scored list. The page stamps (Guide) and the page number. It does not replace the score or the order. Only Guide Gear is the runtime filter that shows the page alone, in page order. Specs with no page (Feral, Bear, Battle Mage, Shockadin, Enhancement Tank) stay on the scorer, and so does every level below 60. The sheet stores the Wowhead guide links on the class 60 tab only. `GQ_NO_GUIDES=1` only keeps the old Classic guide files out. It does not skip that Forever page. Item facts for scoring come from Forever hunt tips (`sync_forever_item_stats.py`), not stale Classic `items.json`. |

At **runtime**, a generated hunt with `curatedRank` keeps that pipeline order. `Compare.lua` `GetSortScore` sorts those rows as `500000 - curatedRank` for every class, including a Wowhead page piece. Level-60 hand-curated rows (`generated=false`) use `1000000 - curatedRank`. Item level versus what you have equipped is the fallback when a row has no `curatedRank`. The ≥8 ilvl lower-tier armor penalty is that fallback only. Generated picks were chosen by the Forever weights in [`FOREVER-SCORING.md`](../pipeline/docs/FOREVER-SCORING.md).

**Faction gating (pipeline):** wrong-faction rows are stripped at emit time using vendor stock analysis (`npc_faction.json`), PvP prefix rules (`pvp_prefix_faction.json`), reputation exclusivity (`REP_FACTION` in `score.py`), and quest/class locks on adjacent rows — **not** sub-zone lists alone (shared camps can host both factions’ vendors). Honor Hold, Kurenai, Thrallmar, The Mag'har, and Tranquillien are Burning Crusade factions and are not in that map. Kirin Tor is Side: Alliance on Wowhead Forever. Horde can earn the standing in the City of Dalaran and has no Kirin Tor vendor, so the reputation is not in that map. Archmage Alvareaux is Alliance in `npc_faction.json`. Azure Stormsewn Epaulets (277055) is Alliance in `vendor_side.json`. The 67 stored items that require Honor Hold, Kurenai, Thrallmar, The Mag'har, or Tranquillien are removed. Classic ids below 200000 stay. `scripts/ci/check_forever_items.py` fails when one of those five reputations is stored or hunted.

**18 Dec 2026 (v1.5.1) — do not undo these.** `scripts/ci/check_gear.py`, `scripts/ci/check_rules.py`, and `tests/pipeline/test_score.py` fail when one comes back.

- A shield or a held item is not an off-hand weapon. Only item class 2 goes through the hand tests in `score.py` (`is_weapon_item`). Shields had filled the 30-weapon cap, and Protection warrior kept one main-hand weapon at 41-59. From level 20 every main-hand band lists at least ten weapons.
- Rank-titled Premier epic armor is a vendor hunt. It is the blue Premier piece of the same material, slot, and faction, plus that slot's Premier Emboldened Seal. Right-click the seal while you have the blue piece. Lady Palanseer (Orgrimmar) sells both to the Horde, and Captain Dirgehammer (Stormwind) to the Alliance. The rank is the seal's: head and chest 13, shoulder and legs 12, hands 10, feet 9, wrist and waist 8. The price is the seal's honor, and the parchment names the blue piece as the required item. The pairs are `pipeline/data/pvp_seal_upgrades.json`, written by `apply_pvp_seal_upgrades.py`, and the rows are locked in `hunt_revisions.json`. `apply_pvp_vendors.py` and `fetch_pvp_costs.py` skip those ids. The seals themselves are not hunts.
- A custom spec scores tooltips and worn pieces with its own weights and is named with its own name.

**29 Nov 2026 (v1.4.4) — do not undo these.** A rescore that puts any of these back on a hunt list is wrong. `scripts/ci/check_gear.py` fails the build.

- Placeholder and test gear is never a hunt. Invisible Dagger (280304), QATest +1000 Spell Dmg Ring (24358), the 2200 Test swords (19503, 19504), and Stillwind String (254679) stay out. Stillwind String is a datamined placeholder, quality 0, with no source. So does a name that is UNUSED, (DNT), [DNT], or Placeholder, or that starts with Test, QA, QATest, DNT, or Restored. DNT HEAD (276719), DNT CHEST (276721), DNT LEGS (276725), and the Restored cloth, leather, mail, and plate sets (281685-281733) are that case. The filter is `hidden_spell_item()` in `score.py`. Do not score them as unsourced hunts.
- Rune Broker librams, idols, and totems are never hunts, on either faction. The ids are 205420, 208849, 208851, 211472, 206381, 206382, 206386, 206387, 206388, 225838, 206954, 208414, 208689, 210534, 220915, and 227444. Any source whose npc is Rune Broker stays out too. Do not faction-gate them back onto one list when Wowhead clears the unconfirmed flag.
- An item Wowhead Forever still marks Unconfirmed stays Unsourced, which starts hidden. The emit forces that source type from `env_change.json`. Felstriker and Spellshock Leggings are that case. Do not file them as boss drops again. Rune Broker relics are not this case. They are absent, not hidden.
- The hunt item tooltip does not ask Auctionator for vendor or auction lines. The parchment price on a bind-on-equip hunt stays. It shows only after a full Auctionator scan, and only when that item has a price.
- An Equip line that decreases parry, dodge, hit, crit, or block is that stat, negative. The parchment says Drawback. Do not list it as a benefit, and do not drop the penalty.
- Dungeon upgrade sets stay level 60. The parchment names that class's own tier 0 pieces, and both Deliana and Mokvar. Wrists start at An Earnest Proposition. The later pieces list the shared steps through Saving the Best for Last. Do not lower the required level to 58, and do not copy another class's tier 0 name onto the objective.
- Dawn Armor (252483) is Leatherworking 300. The pattern drops from Gordok Ogre-Mage in Dire Maul. Both factions. The pin is the Dire Maul entrance.
- Don Julio's Band is both factions. Each side buys it from that side's quartermaster. The reputation line is that side's standing, not both.
- Fallen Guard's Pendant (279837) and Arcane Infused Rod (279838) are Alliance only. Starving Arcane is Side: Alliance.
- Dual Reinforced Leggings, Civinad Robes, and Triprunner Dungarees are both factions. Alliance starts with High Tinker Mekkatorque. Horde starts with Nogg.
- Level 60 guide pages were refreshed from Wowhead Forever. A page piece on the scored list is labeled (Guide). Only Guide Gear shows just that page. Feral, bear, Battle Mage, Shockadin, and Enhancement Tank stay on the scorer. The Forever Feral and Guardian URLs still redirect to a retail page, so those two stay off `forever_bis.json`. Do not add a retail redirect. Assassination has a Forever page and is stored.
- The Tracked tab keeps a tracked hunt after the character leaves that level band. Class, faction, and spec still have to match.
- Tooltip settings read the saved checks after the boxes are built. Closing and opening that menu must not paint every box checked.
- Bugri is on the donators list, under Gabriyel. Jerome is under Bugri.

**2 Jan 2027 (v1.6.2) — do not undo these.** The detail is in `pipeline/docs/FOREVER-SCORING.md`, "2 Jan 2027 (v1.6.2)". The Ranged hit and combined Hit lines under v1.6.1 shipped here.

- Hunt Companion (`GearQuest/Companion.lua`) shows at most five upgrades, longest in the slot's top 5 first. It never shows an Unsourced item. Its intro shows once per account.
- Effects come only from the accepted sheet. Damage is extra damage a second times the weapon damage weight, and no stated chance is two procs a minute. `procs.py` is gone. Named caps live in `build_effect_review.py`.
- Hunter Hit and Ranged hit are 9.25, Protection warrior Hit is 9.25, and Enhancement weapon damage is 7.7, on both bands. There is no `levelling_1_9` row.
- A hunter has no off hand before 20, and a hunter weapon band does not cross 20. From 20 Survival ranks a one-hander with its best partner. Two reward choices of one quest are never a pair.
- A set name locks only armor of item level 50 and up. Jewelry, cloaks, held items, and ranged skip it, and the `Classes:` line wins. `EntrySetFamilyClass` in `Data.lua` matches `family_class_lock`.
- Conqueror's Pendant (270126) is Horde at 52, pinned at the WANTED poster in the Badlands.
- The Umbrinoth drops, Wild God's Favor, and Chaps of Faded Reverie keep their locked sources. Doomwarden Spaulders stays Unsourced.
- A new quest hunt whose chain enters a dungeon or raid is added by hand to `Data.InstanceQuests.generated.lua`.
- The nearest pin is measured in world yards. Run `emit_map_bounds.py` after editing `dungeon_entrances.json`.

**31 Dec 2026 (v1.6.1) — do not undo these.** The detail is in `pipeline/docs/FOREVER-SCORING.md`, "31 Dec 2026".

- The hunt scores a Use, chance on hit, or when-struck line from the accepted `On use & hit effect items` sheet. A full rescore includes that sheet. A newly indexed item with one of those lines is added to the list and scored before the next rescore. Each class catalog carries the digest of the `effect_scores.json` it was scored from. `scripts/ci/check_effect_scores.py` fails when that stamp is missing or stale. The release job runs that check before the zip.
- Spell hit is its own percent. Damage casters score it at that row's Hit weight. Every other spec leaves Spell hit at 0. Score it only when the tooltip states Spell hit, or chance to hit with spells. A unified `Improves your chance to hit by N%` stays Hit.
- Ranged hit is its own percent. Hunters score it. Beast Mastery, Marksmanship, and Survival score it at that row's Hit weight. Every other class leaves it at 0. Score it only when the tooltip states chance to hit with ranged weapons. A unified chance to hit line stays Hit.
- Those two stats exist so a class that does not use them does not receive Hit score from that line. Before the split, a Spell hit line was read as ordinary Hit, and a ranged-only hit line was read as ordinary Hit.
- Ordinary Hit in the game also grants spell hit and ranged hit. Spell hit grants only spell hit. Ranged hit grants only ranged hit. A hunter with 5% ordinary hit and 3% ranged-only hit has 5% melee hit and 8% ranged hit.
- A rescore keeps the three stored keys: `hit`, `spellHit`, and `hitRanged`. Do not fold Spell hit or Ranged hit back into Hit.
- The Filter window names all three Hit. Beast Mastery and Marksmanship include ranged-only hit, so 5% ordinary hit and 3% ranged-only hit show as 8% Hit. A caster spec includes spell-only hit the same way, including Holy priest, Discipline, Restoration druid, and Restoration shaman, whose Spell hit weight is 0, because a custom spec can be based on them. Survival, paladins, Bear Tank, Feral, Enhancement, and levels 1-9 keep ordinary Hit only. The sheet, the spec hover, and the custom spec editor still show Spell hit and Ranged hit, because those are the scoring weights.
- Survival starts with Two-hand, Main Hand, and Off Hand all on. Beast Mastery and Marksmanship still start with two-hand.
- **Hide unit gear tips** hides the target preview. The item preview still shows the score and the other-spec ranks when those boxes are on.
- Pendulum of Doom (9425) scores 0 for its effect at level 60. The 1–59 score stays.
- The Blackrock Slicer (13285) wound is extra damage a second, times that spec's weapon damage weight. Enhancement scores it at 49.14. Survival scores it at 63.82.
- Opening a collapsed reputation header, turning in a quest that grants reputation, or killing a mob that grants reputation does not freeze the client. `PlayerFactionStandings` ignores the echo from expanding those headers.
- The Purifier (22656) and the other Argent Dawn insignia rewards stay out until those turn-ins are active. Unbalanced Idol (210195) stays out.
- After the sheet rescore, Discipline has White Obsidian Wand at ranged rank 1 at 39. Protection warrior has Ironfoe at main-hand rank 1 from 55 through 60, and Quel'Serrar at rank 2 at 60. Protection paladin has Quel'Serrar at rank 16. Enhancement keeps Armor of the Fang at chest rank 1 through 22. Horde Survival keeps that chest at rank 1 at 19. Alliance Survival loses it at 19.

**27 Dec 2026 (v1.6.0) — do not undo these.** The detail is in `pipeline/docs/FOREVER-SCORING.md`, "27 Dec 2026".

- The Watchers is Side: None. Nelanna Keeneye sells the Winterspring signets to both factions. `REP_FACTION` does not list The Watchers. Horde and Alliance both rank Initiate's Signet of Ferocity (275968).
- Honor Hold, Kurenai, Thrallmar, The Mag'har, and Tranquillien items stay out. `scripts/ci/check_forever_items.py` fails when one of those reputations is stored or hunted. Kirin Tor crafts stay Alliance. Azure Stormsewn Epaulets (277055) is Alliance in `vendor_side.json`.
- Restoration druid at 60: healing 1, spirit 2.6, mana per 5 2.6, intellect 1.5, crit 9.2, haste 4, stamina 0.6, spell power 0.3. Ben suggested stamina 1.3. Do not put 4.9, 0.4, 2.2, 0.55, or 0.08 back unless the sheet says so. Levels 1–59 stay on the old restoration row. Grovekeeper Handguards (280965) are restoration hands rank 4 at 60.
- A physical spec ranks a spell-power piece on the stamina, armor, crit, and haste it has. Do not drop that piece past the top 8. Drape of the Black March (278917) is on hunter and warrior cloak lists.
- New 27 Dec hunts: Umbrinoth boss drops in Barrow Deeps, Warplate of Burden (278452) in Dreambound Cache in Hyjal Summit, Cache of the Warden pieces (278944, 278978, 279503), and Quel'Shalla (276786) from The Darkened Glaive. The pin for that chain is the Barrow Deeps entrances. On 2 Jan 2027 Felclaw Gauntlets, Drape of the Black March, Destructive Bindings, Doomseer Breastplate, Dreadbound Sabatons, and both Tusks of Umbrinoth became Umbrinoth boss drops, and Hood of Fractured Halls (278972) was added from the same loot table. Ravenlock's War Horn is Ravenlock's Quest. Wild God's Favor drops from Valdrus Blackthorne and Chaps of Faded Reverie is in Dreambound Cache, both in Hyjal Summit. Doomwarden Spaulders stays Unsourced until Wowhead Forever names a source.
- Ukrainian is a language. `ukUA` is in every locale pass. Slot headers, spec names, and source tags translate after the language pack loads. Hunt names go into `ukUA.names.lua` and `ukUA.db2.lua` in the same change as every other locale.
- Import stat weights from Pawn lists the scales. Paste a Pawn string works when Pawn is not loaded. SpellPower fills spell power only. A scoring failure names the class addon or Item Stats. An item tooltip lists a saved custom spec by its own name when another spec is selected.
- An alt never takes another character's obtained list. `CharProgress` clears a copied account row once (`sharedObtainCleared`).

**26 Dec 2026 (v1.5.9) — do not undo these.** The detail is in `pipeline/docs/FOREVER-SCORING.md`, "26 Dec 2026".

- Levels 1–59 score from `weights.json` and the class sheet tabs. Level 60 scores from `weights_60.json` and the `{Class} 60` tabs. `score.py` `spec_row()` and `GQ:ScoringClassTable` pick the table from the level. `scripts/ci/check_level_weight_tables.py` fails when a hunt was scored from the other file. CI and the release job both run it.
- Priest 1–59: Holy wand 7 and haste 0.1, Discipline wand 0.1, healing 0.85, and stamina 0.45, Shadow wand 0.2. Priest 60: Holy wand 0.1 and haste 4, Discipline wand 7, healing 1.0, and stamina 0.08, Shadow wand 7. Suibee suggested those rows.
- A class that turns in more than one version of a tier or dungeon set keeps only that spec's version. `tier_spec_ok` reads `pipeline/data/tier_spec_locks.json`. Restoration druid hands are Grovekeeper Handguards (280965). Grovekeeper Mitts (280997) are feral.
- A GearQuest tooltip row wraps at Blizzard's width. `GQ.AddTooltipLine` passes wrap true. `scripts/ci/check_tooltip_wrap.py` fails when a row can stretch the tip.

**24 Dec 2026 (v1.5.8) — do not undo these.** The detail is in `pipeline/docs/FOREVER-SCORING.md`, "24 Dec 2026".

- A name with ` of ` is a random roll only when that item has a ranked suffix. `LinkHasRandomRoll` reads the suffix id first, then looks up `GetEntriesByItemId`. Rune of the Guard Captain (19120), Emblem of Slamming (275009), and Pauldrons of Conviction (280917) have no ranked suffix. Treating those names as a roll made the rank line format a nil suffix, and `GameTooltip.gqScoreBusy` stayed set, so later bag and character-panel hovers skipped the GearQuest lines until `/reload`. `LinkSuffixName` returns nothing unless `LinkHasRandomRoll` is true. A rank line formats a roll name only when that suffix is non-empty. `AddGearScoreToItemTooltip` paints inside `pcall` and always clears `gqScoreBusy`. `scripts/ci/check_tooltip_roll.py` fails when that path comes back. CI and the release job both run it.
- A token tier piece and its crafted copy share a name. The hunt keeps the token. The parchment names the crafted copy from `GQ.Data.craftedTwin`. The hunt keeps the higher score of a shared name, so the crafted copy stays off the list.

**23 Dec 2026 (v1.5.7) — do not undo these.** The detail is in `pipeline/docs/FOREVER-SCORING.md`, "23 Dec 2026".

- Sageblade (22383) and The Persuader (22384) are off `forever_absent.json`. Their plans drop in open content. Sageblade's plan drops from Onyxia and from Tyranosaur in Shaper's Terrace. The Persuader's plan drops from Onyxia. A later `apply_forever_absent.py` must not put either id back.
- Quel'Serrar (18348) is a hunt. Onyxia's Lair is open. The chance on hit is scored from the accepted sheet row, not as permanent defense, armor, and attack power. Protection warrior has it at main-hand rank 2 at 60, behind Ironfoe. Protection paladin has it at rank 16. Do not put 18348 back on the banned list, and do not leave that proc unscored.
- The stored catalog is the unfiltered rank list. Ranks close up, and the same item and roll is on that list once. Outside MainHand and SecondaryHand, a higher rank never has a lower score, except a set piece. `check_gear.py` `check_unfiltered_ranks` fails when a raw list disagrees. A filter hides rows. It does not renumber them. The hunt list number, the (i) list, and the tooltip Rank #N are that same place. `HuntListRank` does not fall back to a stored `curatedRank`.
- A dungeon, trash, or world drop whose name starts with a rank title stays on both factions when both can loot it. Sentinel's Gloves (250552) are that case. A vendor with that title stays one faction. `check_pvp_drops` allows a one-faction row only when the missing faction's rank-30 score is already above that piece.
- Hammer of the Fallen Thane (227935) is paladin only. The quest A Thane's Gratitude is the lock. It stays off priest, druid, and shaman.
- Worn Shortsword (25) is bought from Brammold Deepmine in the City of Dalaran, Alliance only. Left-Handed Blades (15909) keep four pins and two prices. The zone stays empty so both factions keep the hunt.
- Holy Priest weights are heal 0.85, spirit 0.73, stamina 0.45. Do not put the old 1.0, 0.65, and 0.08 back unless the sheet says so.

**22 Dec 2026 (v1.5.6) — do not undo these.** The detail is in `pipeline/docs/FOREVER-SCORING.md`, "22 Dec 2026".

- The 72 Classic dungeon set 2 copies (21994 through 22113) are locked in `forever_absent.json`. The Forever copies in `pipeline/data/dungeon_set_vendors.json` are the hunts, and Deliana and Mokvar sell them again.
- An Engineering piece with no `Requires Level` starts at the level its skill can be reached: 75 at 1, 150 at 10, 225 at 20, 300 at 35.
- The hunts were compared with dataEnv 16 on 22 December, and 71 Hyjal Summit and Barrow Deeps drops were added. Run `emit_item_stats.py` after every rescore and `emit_forever_audit.py` after a tooltip refresh.
- The off hand keeps ten of the 30 weapon places.

**2 Dec 2026 (v1.4.5) — do not undo these.** The locks are in `pipeline/data/hunt_revisions.json`. A scrape must not put a locked field back.

- Rune of Perfection (21565, 21566) keeps both Friendly standings on `reqRep`: Silverwing Sentinels and Warsong Outriders. `npc` and `zone` stay empty. The parchment and Get it now show the character's faction only.
- Bloodmaster's Ring (275043), Bloodsport Band (275044), and Ogre Horn Ring (275045) are Horde. Quest 95063 is Side: Horde. Required level stays 40. The pin is Clugfist in Riverglades (64.4, 14.8), the first quest, not Jezap at the turn-in. The chain is the eleven steps from 94668 through 95063. Do not open them to Alliance because the item page omits a side.
- Black Mageweave Shoulders (10027) are taught by Daryl Stack (Hillsbrad Foothills 63.4, 20.8, Horde), Meilosh (Felwood 65.2, 1.5), and Timothy Worthington (Dustwallow Marsh 66.2, 51.6, Alliance). `lock.pin` keeps that row. Do not point the hunt at the Stormwind or Orgrimmar tailors. Other mageweave pieces stay on those city trainers.
- Maw of Min'loth (274608) is zone The Drowned City. No personal spawn is published, so the pin is the dungeon entrance in Stranglethorn Vale (21.0, 27.7). The life-steal line stays unread.
- Pix Xizzix (npc 227853) in Stranglethorn Vale (28.4, 75.8) sells the Booty Bay gear for Tarnished Undermine Real, currency 3469, icon `inv_misc_coin_16`. Belts are 100, rings and cloaks 75, relics 50, the four trinkets 125, and Libram of Holy Alacrity (228175) and Totem of Thunder (228176) are 15. The token is `{count, icon, 3469}`. Hovering the coin shows the client currency tooltip. A copper price on those rows is stale. Do not put it back. 228175 and 228176 name Pix Xizzix, not the item.
- Crimson Silk Vest (7058) and Crimson Silk Pantaloons (7062) are uncommon. Vest: 49 armor, 10 intellect, 12 damage and healing. Pantaloons: 45 armor, 13 intellect, 8 damage and healing. Do not score the old white armor-only rows.
- The lookup (i) tooltip is one heading per spec and faction, then the ranks under that heading. Do not go back to one line per level band.
- Jerome is on the donators list, under Bugri.

**3 Dec 2026 (v1.4.6) — do not undo these.** The raid locks are in the block at the top. These four are the PvP labels Cowboy reported in Discord feature-ideas.

- Rune of Duty (21567 required level 40, 21568 required level 20) is labeled (PvP). Both Friendly standings stay on `reqRep`: Silverwing Sentinels and Warsong Outriders. Both factions keep the hunt. The pins stay Illiyana Moonblaze and Kelm Hargunth.
- Champion's Girdle (7546), including of the Falcon, is a green world drop in Stranglethorn Vale, required level 41. The name is not the rank set. It is not labeled (PvP). A world drop does not become Honor because the name starts with Champion's.
- Relentless Raider's Seal (272062 required level 33, 272060 required level 48) and Darkspear Voodoo Seal (272059 required level 33, 272061 required level 48) are Creeg Bothunk and Darkspear Raiders. They are labeled (PvP).
- The Watchers is Side: None. The Nelanna Keeneye signets (275968 through 275984, skipping 275978) are on both faction lists. Darkspear Raiders stays Horde.
- Kirin Tor crafts stay Alliance. Archmage Alvareaux sells the Friendly recipes and reacts Alliance only. Azure Stormsewn Epaulets (277055) is the Tailoring craft of that pattern and stays off the Horde list.
- New at this level means the piece just entered the hunts shown at the level on screen, inside Hunts per gear slot. It is not the item's required level. Since level N is the first level of that run.

**23 Nov 2026 — do not undo these.** The same rules are the approach for every new item. `scripts/ci/check_gear.py` and `tests/pipeline/test_score.py` fail when a rescore breaks them.

- **25 Nov 2026 — level 60 stays scored, and Season 1 sells the blue Premier sets.** Do not let a Wowhead Forever page replace the level-60 band, reorder it, or turn the first page piece into a score of 100. `guidePlace` is a label. Only Guide Gear is the filter that shows the page alone. Do not put the Field Marshal, Grand Marshal, Warlord, High Warlord, Marshal, General, Lieutenant Commander, Knight-Champion, Knight-Captain, Legionnaire, Centurion, or Champion epics back until a later season sells them. That includes the Premier copies. Knight-Champion's is Alliance. Centurion's is Horde. A Side of None does not put either title on the other faction. `season1_epic_unavailable` strips a leading Premier before the title check, and it only applies to quality 4. The lock is `season1LockedEpicTitles` in `forever_absent.json`. Premier Plate, Beasthide, Chainmail, Dreadweave, Lunarhide, and Dreamhide stay. Rare sets keep the classic names and Honor, with no invented rank. Details: [FOREVER-SCORING.md](../pipeline/docs/FOREVER-SCORING.md).
- **A lower level stays while it is still a hunt.** Importing an item scores it into the later bands in the same pass. It stays while its score is at least a quarter of the best piece in that slot. Past its item level it also has to sit inside the top 30 of that band. A piece of the current item level can still fill out to 40. Weapons stay capped at 30. Heavy Woolen Pants (4316) stay on Affliction through 29 for both factions and are off at 30. Demonology keeps them through 26. Destruction keeps them through 24. They are off the list at 50. Do not drop the pants at 22 because newer profession pieces filled the source slots, and do not leave them as a deep rank at 50. Details: [FOREVER-SCORING.md](../pipeline/docs/FOREVER-SCORING.md).
- **A faction zone is not a lock.** The Barrens is the example, and the same rule is Elwynn, Durotar, and every other one-faction zone. A Horde-only hunt never shows to Alliance, and an Alliance-only hunt never shows to Horde. Only a hunt both factions can get is on both lists. The Barrens is Horde territory. Ratchet and the Crossroads are places in that zone. Look up each source. A quest is Alliance, Horde, or Both from that quest's own Wowhead Forever Side. Stolen Booty, Samophlange, The Escape, Root Samples, Raptor Horns, and the Orb of Soran'ruk series are Both, so both factions keep the reward. A world drop or a rare shows for both factions, whichever zone it stands in. Buckskin Cape (1355) is a Barrens rare and is on both lists. A vendor or a trainer the other faction cannot reach stays off that list. Halija Whitestrider and Nargal Deatheye at the Crossroads stay Horde. A neutral Ratchet seller, and a craft both factions can make, stay on both. The display reads questFaction, vendorSide, and dropFaction, so a locked row stays hidden even when it was stored on the wrong side. Do not hide every Barrens hunt from Alliance, and do not open a Horde-only quest, vendor, or trainer to Alliance because one quest in the zone is Both. Essene's Hope (281258) is Sentiments of the Lost, Alliance only. Blazewind Breastplate (11193), Prismscale Hauberk (11194), Warforged Chestplate (11195), and Mindburst Medallion (11196) are both factions: Alliance is Tremors of the Earth from Garek, Horde is Broken Alliances from Gorn.
- **Level 60 stays the scored list.** A Wowhead Forever page piece on that list is labeled (Guide), and the number is its page place. Only Guide Gear shows just that page, in page order. Shockadin, Feral, Bear, the Battle Mage specs, and Enhancement Tank stay on the scorer, and so does a slot the page leaves empty. Removing a hunt only hides the row. The piece stays on the (i) list at the same number, and the 0-100 score does not move.
- **A crafted hunt starts where the plans drop.** Lionheart Helm is Ferra in Dire Maul. Stalwart Helm is Bloodaxe Veteran in Blackrock Spire. Frozen Heart of the Mountain is Mor Grayhoof, and Dormant Heart of the Mountain is Mother Smolderweb, both in Blackrock Spire. Arcanite Reaper is Bannok Grimaxe. The pin is that dungeon entrance.
- **A quest pin is the first Wowhead Forever series step.** In Dreams starts at Redemption with Tirion Fordring in Eastern Plaguelands (7.6, 43.6), not the escort in Hearthglen. Every reward of that quest lists that series. Demon Dogs, Blood Tinged Skies, and Carrion Grubbage unlock Redemption and are not in the series box.
- **Krol'dok Stronghold and Shaper's Terrace have doors.** Krol'dok is Riverglades 37.5, 37.3. Shaper's Terrace is Un'Goro Crater 48.1, 6.1. Boss drop, trash, No Dungeons, Dungeon & Raid Enjoyer, Manageable Dungeons, and Focus Zone follow those doors. Their Cities stays the four capital dungeons.
- **Right-click a hunt row.** The menu is Track or Untrack, Add order or Remove order when the hunt is a craft, Copy name, and Show on map. Show on map stays disabled when the hunt has no spot. Copy name opens a box titled Press Ctrl+C with the name highlighted. Ctrl+C copies it and the box fades out with Name copied!. The key stays in the box, so C does not also open the character panel. Do not call `CopyToClipboard`. The client blocks an addon from writing the clipboard, and the error is the only thing the player sees. Add order and Remove order use the same fading notice as Name copied!.

**11 Nov 2026 (v1.1.4) — do not undo these:**

- Enhancement intellect is **0.75** and is **not** doubled through 60. Agility is **0.65**. Strength stays 1.1. Enhancement Tank is unchanged. The tooltip shows the raw 0.75.
- Rage of the Storm, Tidebringer's Claw, Lightning's Grasp, and Elementalist's Guard are shaman quest rewards (`TEMPEST_WEAPON_IDS`). A paladin list must not rank them.
- A crafted name is not a camp seller. `camp_profession()` returns None. Do not invent a Redridge or Barrens pin. The finished piece stays `sourceType` profession. The Wowhead Forever plan page names the seller or the dropper, and that sentence follows the craft line. Do not set `zone` or `npc` to one faction's stall when the other faction also sells the pattern. The Barrens is a Horde zone, so a Pawani pin removes the hunt from Alliance and a worn piece scores 0.
- The knight's 13 pages live in `GQ.LocaleGuidePages` for every language. Apply them when the parchment is shown. The language pack can load after `PortraitGuide.lua`.
- `Log.lua` is at 189 file-scope locals. CI fails above that. Lua 5.1 stops at 200, and one more file-scope `local` past that can stop the file compiling, and then the minimap button does nothing. When a new helper does not fit, define it as `function GQ.Log.Name(...)` (or `GQ.Log.Name = function(...)`) on the `GQ.Log` table — **never** `function GQ.Log.GQ.Log.Name`. A mass replace of `Name(` → `GQ.Log.Name(` must not touch the `function GQ.Log.Name` line (v1.2.5 shipped that typo and the log would not open). CI blocks `GQ.Log.GQ.Log.` in `scripts/ci/check_rules.py` and `tests/addon/test_log_lua.py`.

**17 Nov 2026 (v1.2.1, memory) — do not undo these:** Full details in [ADDON-DATA-LAYOUT.md](./ADDON-DATA-LAYOUT.md).

- Staging packs each class pick table into `GQ.Data.<name>Packed` (`scripts/stage_pack.py`). The repo files stay readable, and the pipeline keeps writing them. Staging reads every pack back and stops on any difference. Do not loosen that check. A new pick-row field goes into `EXTRA_KEYS` (`stage_pack.py`) and `OPTIONAL_ROW_FIELDS` (`DataAdapter.lua`) together.
- Only the class on screen is expanded, and only for the faction on screen (`HuntFactionFor`). Your own class keeps your faction while another class is simulated. Every Simulator change ends in `SyncEffectiveHuntData`. Do not expand both factions again.
- Hunt ids are unchanged (`gen:<class>:<itemId>:<slot>:<minLevel>:<spec>:<faction>`). The Completed prune keeps a saved id of the faction that is not expanded (`IsUnexpandedHuntId`) and waits while a custom spec is scoring.
- Lookup reads the other faction while its tab is open, merges it in file order (`FileBlockKey`), and holds those entries so Track works. The tooltip's Not ranked for your faction uses `UnexpandedRowSpecs`. Dismissing a completed hunt dismisses the other faction's ids (`UnexpandedItemEntries`).
- `Data.ItemStats.generated.lua` is not in the main TOC. It ships as `GearQuestForever_ItemStats` and loads when a custom spec is scored (`EnsureItemStats`).
- The staged coordinate file shares repeated spots and spot lists. The repo file does not. Never write into a spot at runtime, and do not intern coordinates at runtime.

**15 Nov 2026 (v1.2.0) — do not undo these:**

- The 96 level-30 Molten Core copies in `pipeline/data/forever_beta_copies.json` (288823–288925, skipping 288895–288900 and 288912) are not hunts. They spawned in the level-30 beta and do not drop on live servers. The level-60 ids are the ones that drop. A rescrape skips that list in the item scrape, tooltip refresh, ingest, the new-item scan, and scoring. Do not index one again because Forever still has the client row.
- Invisible Dagger (280304), QATest +1000 Spell Dmg Ring (24358), and the 2200 Test swords (19503, 19504) stay out of the catalog. A rescrape must not put them back. UNUSED, (DNT), and Placeholder names stay out too, and so does a name that starts with Test, QA, DNT, or Restored. DNT HEAD and the Restored cloth, leather, mail, and plate sets are that case.
- `reqSkills` is the tooltip wear line (`Requires Engineering (100)`). Get it now and the Profession filter honor it for every source, including a profession craft. Flying Tiger Goggles are Engineering 100 to equip. A bind-on-equip craft with no wear line stays. Do not skip `reqSkills` when `sourceType` is profession.
- Replica Crescent Necklace (281290) is Alliance only. Quest 98027, Gleaming Crescent Necklace, turns in to Maliynn in Astranaar. Do not put it back on a Horde list.
- The Tracked tab checkbox unchecks into `RequestUntrackHunt`. It does not select the row.

**15 Nov 2026 (v1.1.9) — do not undo these:**

- A world-cursor mouseover inside a dungeon, including Wailing Caverns, passes a secret unit token. `AddUnitGearLines` must not call `UnitExists`, `UnitIsPlayer`, `UnitGUID`, or `UnitName` with that token. Read the name through `GQ.PublicText` from `GetUnit`, the tooltip data line, or the first painted line. A secret name adds no lines and does not error. The v1.1.8 upgrade test stays: on this level's list and better than what is worn, or the slot is empty, and the line includes the green comparison number.
- The knight portrait pulses gold once per account (`GearQuestForeverDB.ui.portraitBlinkSeen`), the same wash as Play style. Opening the guide sets the flag, whether the player clicks the portrait or the first-run bubble opens on its own. After that, only the hover lights his face. Do not pulse it again.

**15 Nov 2026 (v1.1.7) — do not undo these:**

- The Forever audit went from **1,412** missing to **661** missing. **751** items now resolve, including Dragon's Eye (10829: 15 spirit, 13 healing, 4 spell damage, required level 51) and Woodseed Hoop (17768: 10 intellect and 6 damage and healing). Stats were written from dataEnv 16, then all nine classes were rescored. Do not rescore from the old rows. Blessed Prayer Beads stay unpriced.
- Coordinates were patched for recovered ids that already had a place in the local cache. Do not full-emit. **Guise of Battle** (287011) still has no creature and no pin. Do not invent one.
- **Target tooltip, do not break this.** `MobDrop.lua` lists up to three pieces from that creature, vendor, trainer, or quest giver. A line appears only when the piece is on this level's hunt list and it beats what is worn, or the slot is empty. A downgrade stays off. Being on the list is not enough. "Not the item you are wearing" is not enough. That test put downgrades on the tooltip. Do not put it back. The comparison is `GearScoreArrowDelta`, the same number as the item tooltip. Do not write a second comparison. Do not drop a real upgrade because the worn piece has no stored hunt score. Score the worn link the same way the item tooltip does. Rings and trinkets compare to the weaker piece when both slots are filled. One empty ring or trinket slot is an upgrade. An older band stays off. The line prints the rank, the item, the slot, the white index, the green arrow, and the green comparison number (`GearScoreDeltaText`). Never the arrow without that number. The three lines are the biggest upgrades. A mob you can attack also gets a second header, Your top world drops from this mob:, with up to three generic world drops by the same test. A generic world drop names no creature, so its stored range (World drop around level 42-52.) decides: the mob's level from the tooltip has to be inside it. A world drop with a named dropper stays on that creature's own rows and is not repeated. Friendly units, players, and pets get no world-drop lines. Hide unit gear tips hides both headers. Otherwise both headers stay off the tooltip until Shift is held, for every player, and the tooltip ends with one grey line instead, Hold Shift to see BiS items from this NPC, only when that unit has lines to show. Pressing or releasing Shift while hovering draws the tooltip again on the next frame (`MODIFIER_STATE_CHANGED`, then `RefreshData`). The grey hint flag is cleared whenever the tooltip clears, so remember the unit until the tooltip hides. **Show unit gear without holding Shift** (`settings.unitGearAlwaysShow`) lists the lines without Shift. Do not walk `genericWorldDropRanges` or a mob level's `worldDropIdsByLevel` list from the tooltip. World-drop lines ask for at most 10 generic world drops per slot on this level, class, faction, and spec, one slot a frame. A level, class, faction, or spec change starts that pass again. Zoning does not. **Hide unit gear tips** does not start the pass. Checking it drops a list that was already built. Unchecking it lets the next mob tooltip start that list once. Show unit gear without holding Shift does not start or rebuild it, and the tooltips preview does not either. The list is built once for this level, class, faction, and spec. When the pass finishes, refresh the open tooltip. Named mob, vendor, trainer, and quest lines do not wait on that pass. A hover is answered from a cache: the pieces a unit answers for are kept per level, spec, class, and faction, and the lines per worn gear on top of that. A blacksmith trainer walks every crafted hunt of that profession, and walking it again on every hover froze the game for a moment. An answer that waited on a worn piece the client had not loaded is not kept. **Disengagement Ring** (276202) is finger rank #8 for a hunter at 44 and beats Seal of Sylvanas and Monkey Ring, so Friz Frazzlespark lists it with the green number. A piece he sells that scores worse does not appear. Hunts settings **Hide unit gear tips** hides the lines. The unit token from a world-cursor tooltip (a dungeon nameplate, a mouseover inside Wailing Caverns) is a secret string. Do not pass it to `UnitExists`, `UnitIsPlayer`, `UnitGUID`, or `UnitName`. Read the name with `GQ.PublicText` from `GetUnit` or the tooltip's first line. When that text is secret too, add no lines and do not error. That is every unit inside a dungeon, world drops included. A quest giver outside who sends you into a dungeon still lists its rewards. Every line drops a hunt this character has obtained or removed, read on each hover so a looted piece leaves without waiting for the cache.
- Weapon rank is the comparison score, highest first, on every class. `CollectWeaponPool` must not sort by `minLevel`. Rank #1 is the weapon that reads 100. A one-hander on a pairing spec includes its best off hand. A two-hander is the piece alone. A shield stays off that scale. Beast Mastery Horde at 44: the off hand is 44–44 and the two-handers are 43–46, and Eyegouger is rank #1, not #22. Other slots keep one band. Do not merge those bands. A set piece can still be rank 1 inside its own band with a lower raw score.
- Hunt rows share item facts. `byClass` is not built. `byClassSlot` stays. Weights were not changed. (The pick-array drop described here in v1.1.7 was removed after v1.2.0. The packed rows now stay in memory so the other faction can be read again. See the 17 Nov 2026 entry.)
- The notable shelf is gone from the addon. Do not put `GetNotableForSlot` back.
- The other-camps (i) hangs on the last coordinate line. Lookup stays empty until a result is clicked. A completed quest whose reward was not taken stays on Active in red.

**14 Nov 2026 (v1.1.6) — do not undo these:**

- A worn piece with no stored hunt score is not 0. `WornSlotIndex` scores the worn link. A school line (`Increases damage done by Shadow spells and effects by up to N`) is that school's spell power, and `N Armor` is armor, on the scoring-row weights. A stored index of 0 must not hide a positive index from that link. **Scaled Cloak of Shadow Wrath** is +9 shadow spell power and reads about 74 for a shadow priest, the same place as Sage's Cloak of Shadow Wrath. A non-positive link score means the item is not loaded yet, and `GET_ITEM_INFO_RECEIVED` refreshes the bar. v1.1.5 returned 0 immediately, and players saw 0 on real gear.
- The hunt line color is the loaded client quality. A stale rare fact must not paint Sprightring Helm blue over a green tooltip.
- The four Twisted Evils rewards are the uncommon tooltips. Do not restore the rare scores (Sprightring 22.47, Hulkstone 36.06, Acumen Robes 47.26, Relentless Chain 14.15). A stat change and the rescore of every class that lists the item ship together.
- Dragon's Eye (10829) and Woodseed Hoop (17768) were 404s at v1.1.6 and are status ok as of 15 Nov 2026. Do not put the 404 back, and do not rescore them from the pre-recovery rows. Blessed Prayer Beads (19990) stays off until the use line is priced. A missed "by up to N" line is not a verdict that the item is weak.
- Beast Mastery list names keep the jackpot suffix, including of the Monkey.

**12 Nov 2026 (v1.1.5) — do not undo these:**

- A crafted piece stays a profession hunt. v1.1.5 copied the pattern's seller or dropper onto the item and stored the Horde camp as the zone, so Alliance lost the hunt and the worn piece scored 0. **Brawler's Leather Hood** and the other pieces Pawani and Daniel Stitchsong both sell stay profession, with no zone and no npc. The sentence names both stalls. **Veteran's Chain Helm** is the blacksmithing pattern those bosses drop, including The Stockade. A Forever page that rewards the pattern from a quest stays profession, and the next sentence is `Reward from the quest "Name".` Moonglow Vest (6709) is Alliance. On Iron Pauldrons and the other four Orgrimmar blacksmith quests (7913-7917) are Horde. Those ids are in `quest_faction.json`. A pattern that drops from many creatures uses `The {Profession} pattern is the drop.` A short list uses `The {Profession} pattern drops from`. Edge of Winter (17704) is `Found in Smokywood Pastures Special Gift.` A page that has not been read stays `Crafted with {Profession} (requires skill N).` A crafted Protector's, Sentinel's, or Champion's piece shares its name with a PvP rank. `pvp_side` skips a profession source, so both factions keep that craft. A vendor or quest piece with the same name stays on its faction. Leather helms whose own page names a boss stay boss drops. **Guise of Battle** is unchanged.
- **Guise of Battle** (287011) is a world drop. The line is `World drop.` No creature and no pin. **Idol of the Heckler** (213594) stays Unsourced.
- Cat and bear `dpsWeight` are **4.9**. v1.1.5 shipped bear at 2.52 with on-hit procs off. That was wrong, and v1.1.6 corrected it. Do not put 2.52 or the form-proc gate back. Bear attack power stays 0.18.
- **Whitemane's Chapeau** (7720) is 52 armor, 9 stamina, 10 intellect, 12 spirit, 20 healing, and 7 damage. **Jumanza Grips** (18083) is 43 armor, 10 stamina, 7 intellect, 4 mana per 5, 18 healing, and 6 damage. Both halves of the classic damage-and-healing line stay. Do not score the revive-cast line on the chapeau.
- Scout's Medallion (19534–19537, 20442) requires Honored with Warsong Outriders. Sentinel's Medallion (19538–19541, 20444) requires Honored with Silverwing Sentinels.
- Settings has **Donations** under The GearQuest Community. The copy box is `https://buymeacoffee.com/weber8210`. The same `GQ.L` key is in every locale file.

**Shared-ID PvP (do not pin one quartermaster):** Warsong Gulch **Rune of Duty** (21567/21568) and **Rune of Perfection** (21565/21566) are the **same item IDs** for both factions. Alliance buys them from Illiyana Moonblaze (Silverwing Grove); Horde from Kelm Hargunth (Mor'shan Base Camp). `sources.json` must keep `npc`/`zone` unset and put both vendors in `instructions`. Pinning Illiyana made `npc_ok` treat them as Alliance-only and left **Horde with no trinket hunts from 20–27** (first pick was Defiler's Talisman at 28). The Forever tooltip requires Friendly with Silverwing Sentinels and Friendly with Warsong Outriders. `reqRep` keeps both. The parchment and Get it now use the character's faction only. Forever tooltips have no `Classes:` line — `allowClass` is `-1`. Both runes are Unique-Equipped: Rune of Battle (1), so they are alternatives, not a pair. Details: [`pipeline/docs/FOREVER-SCORING.md`](../pipeline/docs/FOREVER-SCORING.md).

---

## Goal

Show **three hunts per slot** for the player’s **class, faction, spec, and level** — nothing they cannot equip. Empty slots are a data bug to chase, not an acceptable “nothing drops here” answer.

**Always strive for 3 items per slot per level.** Rank 2 and 3 may be a lower required-level piece the player can still wear (a level-20 Warsong Gulch rune at 22, a quest green from last zone). That is okay. Do not leave a slot blank because the only remaining candidates are “old.” An empty Trinket at 22 usually means a faction/vendor/class gate stripped the pool, not that Classic has no trinkets.

**How** the three are chosen depends on the source: curated bands favour realistic, level-appropriate picks; generated 10–60 favours stat score (with pipeline faction/rep/vendor gates). Compare still displays the top 3.

### Forever catalog is incomplete — keep re-indexing

Wowhead’s Forever item list and tooltips are still filling in. GearQuest will **scrape and ingest Wowhead many times over the coming months** (`scripts/scrape-forever-wowhead-items.mjs` → `pipeline/scripts/ingest_forever_wowhead.py` → re-score → copy `_generated/`). Each pass should add missing ids, retuned stats, and replacements for classic ids that 404 on `nether.wowhead.com/forever/tooltip/item/{id}`. Do not treat one ingest as finished product.

After a Wowhead scrape, run `node scripts/diff-veldt-wowhead.mjs` as an extra check against [veldt1’s Forever Item Explorer](https://veldt1.github.io/wowf-items/) (beta client diff + computed stats). Wowhead stays authoritative for ingest; veldt only flags gaps (ids not on the Wowhead index, or empty Wowhead tooltips where veldt already has stat/effect text).

**19 Sep 2026:** 3,245 → **3,586** Wowhead Forever items. Ingest added **316** new pool ids (25 list rows had no tooltip; 74 skipped). All nine classes × every spec were re-scored and emitted into `GearQuest/_generated/`. Classic rings **The 1 Ring (8350)** and **Woven Copper Ring (21931)** still 404 — Horde shaman Finger hunts start ~15, not at the level-9 Alliance paladin toast.

**20 Sep 2026 (morning):** index still 3,586 rows; **24** missing ids ingested (Silvered Gauntlets, Cultist's Armguards, Dark Ritual Leggings, plus ilvl-65 sets that did not crack 60 BiS). Hunt instructions cleaned; parchment no longer dumps mashed tooltips or eats spaces. Warrior prot spell-power weight removed — Silvered Gauntlets is a Hands notable for +3 Defense.

**21 Sep 2026:** index **3,625** (+4 held-in-off-hand greens). Re-scored mage/priest/warlock/druid/shaman/paladin; none made top 3. **Do not scan profession trainers in-game** — Collector is deleted; trainer hooks froze the client (`Script exceeded its execution time limit`). Details: [`FOREVER-SCORING.md`](../pipeline/docs/FOREVER-SCORING.md).

Classic ids that 404 are pruned from hunts at load (`GQ.Data:PruneMissingForever`, fed by `_generated/Data.ForeverAudit.generated.lua`). Items that exist but have no combat stats, suffixes, or effect lines show **Has not been datamined yet** — hunt source text is not a tooltip.

**Relics:** do not rank Totem/Idol/Libram by item level alone. Run `python pipeline/scripts/patch_relic_effects.py` after ingest so Equip lines land in `items.json`, then `relic_score.py` inside `score.py` prices casting mana reg, spell-line buffs, and small utility CD trims per spec.

**Local WoW install:** after changing addon Lua or `_generated/`, always run `scripts/sync-addon.ps1` from repo root (see [README.md](../README.md)). That copies only to `C:\Program Files (x86)\World of Warcraft\_forever_\Interface\AddOns`. Editing only the git tree does not update `GearQuestForever` there.

**Log — simulation banner:** when preview/simulation is on, the log header shows level, spec, class, and faction; when off, it tells the player they are viewing their character and can use the spec picker.

### Forever tooltip lines and the stat they become

Wowhead Forever words some stats differently from classic Wowhead and Pawn. A scrape reads the dataEnv 16 tooltip with `parse_tooltip` in `pipeline/scripts/ingest_forever_wowhead.py`. The game reads the client tooltip with `ParseTooltipStatLine` in `GearQuest/Compare.lua`. Both have to read the same line the same way. A new wording goes into both in the same change, with a test in `tests/pipeline/test_score.py`.

A green line with a rating comment (`<!--rtgN-->`) is read from that number (`MOD` in the ingest script). A line without one is read from its words (`PATS`). The stat key is the key stored in `items.json`. The sheet row for the level on screen is the weight that prices it on the Google Sheet and in the spec hover: the class tab from 1 through 59, and the `{Class} 60` tab at 60. `damageDone` is priced by the Spell power row, and `apVs` by a third of the Attack power row (`CONDITIONAL_SHARE` in `score.py`), so neither has a row of its own.

| Forever line | Stat key | Sheet row |
|---|---|---|
| `Equip: Your spells pierce 5 Magical Resistances.` | `spellPen` | Spell piercing |
| `Increases your spell penetration by N` and `Decreases the magical resistances of your spell targets by N` (older wordings) | `spellPen` | Spell piercing |
| `Increases damage and healing done by magical spells and effects by up to N` | `heal` N and `damageDone` N | Healing, Spell power |
| `Increases spell damage and healing by up to N` (Royal Seal of Eldre'Thalas, Runic Leather) | `heal` N and `damageDone` N | Healing, Spell power |
| `Increases damage and healing done by up to N for all magical spells and effects` (Snowrunners) | `heal` N and `damageDone` N | Healing, Spell power |
| `Increases healing done by up to X and damage done by up to Y for all magical spells and effects. When you have not moved for 5 sec, this effect is doubled.` (Legwraps of Gathering Flame) | `heal` X and `damageDone` Y, the always-on amount. Not `sp_from_heal`, which only healers score | Healing, Spell power |
| `Increases healing done by up to X and damage done by up to Y` | `heal` X and `damageDone` Y | Healing, Spell power |
| `+N Spell Power` (green) | `sp` | Spell power |
| `Increases damage done by Shadow spells and effects by up to N` | `spShadow` (one key per school) | Shadow spell power |
| `Improves your chance to hit by 1%`, critical strike, dodge, parry, block, attack and casting speed, `Reduces chance to be dodged or parried by N%` | `hit`, `crit`, `dodge`, `parry`, `blockRating`, `haste`, `expertise`, as the percent | the same names |
| `Improves your chance to hit with spells by 1%` and `Increases your Spell Hit chance by N%` | `spellHit`, as the percent | Spell hit. Score this only when the tooltip states Spell hit. `Improves your chance to hit by N%` stays `hit`. The Filter window names this Hit for a caster spec, including the healer specs. |
| `Improves your chance to hit with ranged weapons by N%` | `hitRanged`, as the percent | Ranged hit. Hunters score it. Beast Mastery, Marksmanship, and Survival score it at that row's Hit weight. Every other class leaves it at 0. A unified chance to hit line stays `hit`. The Filter window names this Hit for Beast Mastery and Marksmanship. |
| `Increases the block value of your shield by N` | `blockValue` | Block value |
| `Restores N mana per 5 sec` (either capital) | `mp5` | Mana per 5 |
| `Restores N health per 5 sec` (either capital) | `hp5` | Health per 5 |
| `+N Attack Power against Beasts` and `Increases attack power by N when fighting Undead` | `apVs` | Attack power, at a third |
| `+N Ranged Attack Power` | `rap` | Ranged attack power |
| `+N Fire Resistance` | `resFire` (Nature, Frost, Shadow, Arcane the same) | Fire resistance |
| `+N All Resistances`, `+N to All Resistances`, `Equip: Increases all Resistances by N` | N in each of the five schools, added to the green per-school lines | each resistance |

A sentence that only works in a terrain (`in Swamp areas`, `while in Mountainous areas`, `an additional 7 ... in Forest and Grassland areas`) is dropped. The rest of that line is still read, so Enriched Seal is 5 mana per 5 and Rune of Duty is 13 in each school (10 green and 3 from the Equip line).

These lines are left unscored on purpose. A scrape stores them as `unscored:` flags and does not invent a key:

- A proc or a `for N sec` effect, a `Use:` effect, and a `Chance on hit`. Earthstrike's 280 attack power is a Use.
- A `(N) Set:` bonus. Set bonuses are scored at rescore time from the set, not stored on each piece. Blessed Plate's Holy 29 is the six-piece bonus.
- Weapon skill (`Increased Axes +5`, rating ids 90 to 103), `+N Weapon Damage` (rating id 83), and spell damage against a creature type (rating ids 133 to 139). They have no weight yet.
- Holy resistance. It has no key and no sheet row.
- Armor penetration (`Your attacks ignore N of your opponent's armor`) is stored as `armorPen` and weighted 0 on every spec.
- A party aura, and a PvP-only line.

`UNKNOWN_RTG` in the ingest script counts rating ids `MOD` does not know. A scrape that reports a new id has found a new line. Look it up before you map it.

## Curation workflow (primary)

**You** define the BiS list: top 3 items per slot per level band per class (and faction/spec when relevant). **GearQuest** adds them to `Data.lua`, verifies item IDs, and flags problems.

When you send a batch, include for each item:

| Field | Example |
|-------|---------|
| Class + level band | Alliance Paladin, level 4 |
| Slot | Back |
| Rank | 1, 2, or 3 |
| Item | name + Wowhead/item ID |
| Source | vendor / quest / seasonal quest / drop / profession / event |
| How to get | 1–2 sentences |

When curating level bands, set **`minLevel`** to the level that band starts (e.g. `1` for level 1–4, `5` for level 5–10). At each player level, GearQuest shows only entries from the **highest `minLevel` band** that the player has reached for that slot — so level 5 lists replace level 4 lists automatically.

On import, the assistant will:

1. **Verify** item ID, slot, required level, class/faction, and armor tier rules.
2. **Compare** against existing entries for the same class + slot + level band — and warn if new gear is **worse** than something already indexed (lower item level, less armor on cloaks, grey vendor vs green stat item, wrong armor tier without a stat exception, etc.).
3. **Warn** on duplicates, wrong IDs, or items that outrank existing #1–#3 without you intending a reshuffle.
4. **Write** the entries with consistent `minLevel` / `maxLevel`, `sourceType`, and instructions.

Optional: note if an item is **seasonal** (e.g. Midsummer crown) or **spec-specific** so we set `specs` or realistic `maxLevel` bands correctly.

---

## 1. Source research (Wowhead and others)

Before adding an entry, verify **all** of the following on the item's Wowhead (or in-game) page:

| Check | Rule |
|-------|------|
| **Required level** | Must be ≤ the `maxLevel` band you assign. Never tag a level-19 item for a level-4 band. |
| **Item ID** | Confirm on [Wowhead Classic](https://www.wowhead.com/classic) or classicdb.ch — wrong IDs silently show the wrong item in-game. |
| **Class / armor type** | Confirm the class can wear it at that level (e.g. Paladins cannot use daggers; plate unlocks at 40). |
| **Faction** | Set `factions = { Alliance = true }` or `{ Horde = true }` when the source is faction-locked. |
| **Spec** (level 10+) | After talents unlock, note whether the item suits Holy / Protection / Retribution (etc.). Use optional `specs` on the entry when an item is spec-specific. |
| **Slot** | Item equip slot must match the entry `slot` (MainHand, SecondaryHand, Chest, …). |
| **Source type** | One of: `world_drop`, `boss_drop`, `raid_trash`, `quest_reward`, `seasonal_quest`, `vendor`, `profession`, `auction_house`. |
| **Instructions** | 1–3 sentences: where to go, what to kill, which vendor, or how to craft — written for a player at that level. |

### Check every source category

When curating a level band, **search all obtainable categories** before moving on:

| # | Source type | What to look for |
|---|-------------|------------------|
| 1 | **Vendor** | Starter-zone armorers, weapon smiths, and general goods sellers. |
| 2 | **Quest reward** | Quests reachable at that level. Verify reward item IDs on Wowhead Classic (not wiki summaries alone). |
| 3 | **World drop** | Grey and green BoE from zone mobs. |
| 4 | **Boss drop** | Dungeon and world bosses reachable at that level. |
| 5 | **Profession** | Crafted gear the class can wear at that level (Blacksmithing mail for paladins, Tailoring cloaks, etc.). |

You do not need all five in every slot, but do not stop after vendors alone if another category has a valid item.

For **profession** entries, also set optional `profession = "Blacksmithing"` (or Tailoring, Leatherworking, …) and mention the trainer, recipe, and where to craft in `instructions`. The hunt completes only when the player **crafts** the output item (`itemId`), not when they learn the recipe alone.

Forever camp crafts (Brawler's and Stormrider's leather, including Armor as well as Tunic, Veteran's mail, Shining cloth, and the other sets sold for Merchant's Favor) name both vendors in `instructions`: Horde buys from the profession vendor at the Durotar Supply and Logistics camp northwest of the Crossroads in The Barrens; Alliance buys from the matching vendor at the Azeroth Commerce Authority camp at Three Corners in Redridge Mountains. The list of sold outputs and the sentence live in `pipeline/scripts/commerce_camps.py`. Classic trainer recipes stay on the short "Crafted with …" line. A known craft skill is inserted into the first sentence and does not drop the vendor sentence.

**Profession learnable upgrades — green arrows (automatic):** Any entry with `sourceType = "profession"` whose output is a **top-3 upgrade** for the player’s class/level automatically gets the green ↑ in **both** places below. No extra flags or per-entry UI config — only correct `itemId`, ranking, and (for new recipes) a row in `PROFESSION_ITEM_NAMES` if name lookup is needed before `GetItemInfo` caches.

| Where | When |
|-------|------|
| **Profession trainer** (e.g. Smith Argus) | Player selects the recipe that teaches/crafts that item — arrow on the **bottom inset icon** (`ClassTrainerSkillIcon`). Works **before** the player learns the profession or recipe (name/tooltip match on the crafted item). |
| **Character’s Trade Skill window** | Player has that profession and selects the recipe — arrow on the **bottom inset icon** (`TradeSkillSkillIcon`). Same crafted `itemId` as the hunt entry. |

Applies to every crafting profession GearQuest indexes (Blacksmithing, Tailoring, Leatherworking, etc.) for any recipe whose **output item** is in the current top 3. The addon matches by **item name / item ID**, not by trainer NPC — any trainer that lists that recipe name gets the arrow when it is selected.

### Armor type (class best tier)

Prefer the **highest armor tier the class can wear** at that level:

| Class | Below 40 | Level 40+ |
|-------|----------|-----------|
| Paladin, Warrior | **Mail** | **Plate** |
| Hunter, Shaman | **Leather** | **Mail** |
| Druid, Rogue | **Leather** | **Leather** |
| Priest, Mage, Warlock | **Cloth** | **Cloth** |

**Data rule:** entries for a class/level band should use that class's best tier (mail for a level-4 paladin). Do not add cloth/leather filler unless the item is a genuine stat exception (see below).

**Ranking rule (runtime):** generated hunts keep pipeline `curatedRank` for every class. The ≥8 item-level armor penalty in `Compare.lua` applies only to a row that has no `curatedRank`. Cloaks (`Back`) and non-armor slots are exempt from that penalty. Armour multipliers and stat weights are in [`FOREVER-SCORING.md`](../pipeline/docs/FOREVER-SCORING.md).

When **hand-curating** early bands, prefer items that are **actually obtainable** at the target level (quest available, vendor visited, dungeon reachable). Generated 1–60 lists are the scorer's combat order.

### Class armor profiles (can wear vs should wear)

Every class can **equip** any armor tier at any level (subject to required level). What matters for GearQuest is what they **should** hunt for at each level band.

| Class | Can equip (always) | Preferred tier | Tier change |
|-------|-------------------|----------------|-------------|
| **Paladin** | Cloth, leather, mail, plate | Mail | Plate at **40** |
| **Warrior** | Cloth, leather, mail, plate | Mail | Plate at **40** |
| **Hunter** | Cloth, leather, mail | Leather | Mail at **40** |
| **Shaman** | Cloth, leather, mail | Leather | Mail at **40** |
| **Druid** | Cloth, leather | Leather | — |
| **Rogue** | Cloth, leather | Leather | — |
| **Priest, Mage, Warlock** | Cloth | Cloth | — |

**Slots outside armor-subclass rules:** weapons, shields, cloaks (`Back`), neck, rings, trinkets. Cloaks are **always cloth** for every class — rank them by item level (higher ilvl ≈ more armor on cloaks at low levels), not by mail/leather/plate preference.

**Import default:** for Head/Chest/Legs/Feet/Hands/Wrist/Waist/Shoulder, add the class's **preferred tier** for that level. Do not fill slots with lower-tier vendor greys when preferred-tier options exist at the same required level.

### When lower-tier armor is still a valid upgrade

The addon does not parse every stat line yet. It approximates “this green leather chest is worth wearing on a mail paladin” with an **item-level margin**: lower-tier armor is penalized unless its ilvl is **≥ 8 above** the best preferred-tier option in that slot (`Compare.lua`).

When **curating** data by hand, use the item tooltip on Wowhead Classic and ask: *would a player realistically equip this over grey mail/leather at the same level?*

| Situation | Include lower tier? | Example (verified on Wowhead Classic) |
|-----------|---------------------|----------------------------------------|
| Grey lower tier, no stats | **No** | White [Flimsy Chain Cloak (2652)](https://www.wowhead.com/classic/item/2652) — 5 armor, ilvl 5 — when [Battle Chain Cloak (4668)](https://www.wowhead.com/classic/item/4668) — 8 armor, ilvl 9, req 4 — exists |
| Same preferred tier, but **+stats** | **Yes** (preferred tier) | [Copper Chain Vest (3471)](https://www.wowhead.com/classic/item/3471) — mail, **+1 Strength**, ilvl 10 — beats grey [Tarnished Chain Vest (2379)](https://www.wowhead.com/classic/item/2379) with no stats |
| Green preferred tier with random stats | **Yes** | Green [Loose Chain Cloak (2644)](https://www.wowhead.com/classic/item/2644) uncommon drops can roll stats; still below the ilvl-9 / 8-armor cloak band at req 4 |
| Green **lower** tier with strong stat budget | **Rare — check ilvl + stats** | [Deviate Scale Belt (6468)](https://www.wowhead.com/classic/item/6468) — **leather**, +6 Sta / +5 Agi / +3 Spi, ilvl 23 — clearly beats grey mail belts for **Hunter** (preferred leather). A **Paladin** would only hunt leather if it massively outclasses mail (high ilvl + combat stats for Retribution, or +Int/+Spi for Holy) |
| Situational resist / spell gear | **Yes, spec-specific** | Use `specs = { holy = true }` when the item is cloth with +Int/+Spi and ilvl justifies it for healing |

**Why leather can beat mail (concept):** armor subclass gives more base armor per ilvl on higher tiers, but **green and blue items spend part of their budget on primary stats** (+Strength, +Stamina, +Agility, +Intellect, +Spirit). A white mail piece with armor only often loses to a green leather piece with several stat lines — especially for DPS specs. GearQuest's +8 ilvl margin is a stand-in until full stat weighting exists; when importing, prefer Wowhead stat blocks over name or grey quality alone.

**Back slot example (level 4 Alliance Paladin):** Wowhead TBC filter [`slot:16`, req 1–4](https://www.wowhead.com/tbc/items/min-req-level:1/max-req-level:4/side:1/class:2/slot:16) lists **8-armor** green cloaks at req 4 (Battle Chain, Ancestral, Tribal). A crafted [Linen Cloak (2570)](https://www.wowhead.com/classic/item/2570) only has **6 armor** (ilvl 6) — fine as a profession fallback, not as the top recommendation once the player hits level 4.

### Wowhead TBC item search (research workflow) — legacy (Forever)

**Not used in GearQuest Forever.** This is the parent TBC Anniversary hand-curation workflow. Forever item facts come only from Wowhead Forever (`dataEnv=16`) through the ingest in `pipeline/scripts/`. Do not take a name, a stat, or a source from the TBC or Classic Wowhead pages below. See [FOREVER-SCORING.md](../pipeline/docs/FOREVER-SCORING.md).

Use [Wowhead TBC items](https://www.wowhead.com/tbc/items) with filters, then narrow to what your class can **equip and obtain** at that level.

**Example — Alliance Paladin main-hand weapons, req level 1–4:**

```
https://www.wowhead.com/tbc/items/min-req-level:1/max-req-level:4/side:1/class:2/slot:21:13:17
```

| Filter | Meaning |
|--------|---------|
| `min-req-level` / `max-req-level` | Item required level band |
| `side:1` | Alliance |
| `class:2` | Paladin (Wowhead class id) |
| `slot:21:13:17` | Main Hand, One-Hand, Two-Hand |

From the results:

1. Drop items your class **cannot use** (daggers, axes/swords before skill training, etc.).
2. Confirm **vendor NPC** and zone on the item page (Janos ≠ Corina Steele — check “Sold by”).
3. For crafts, confirm **profession**, recipe source, and **required level** on the item tooltip.
4. Match **item ID**, **name**, and **instructions** exactly in `Data.lua`.
5. At level 4, Human Paladins start with **mace** skill only — swords need a weapon master first.

Work **one slot per level band** (e.g. Main Hand at 4, Chest at 4, …) before expanding.

**Example — Alliance Paladin cloaks, req level 1–4:**

```
https://www.wowhead.com/tbc/items/min-req-level:1/max-req-level:4/side:1/class:2/slot:16
```

At req 4, prefer the **8-armor** green world drops (item level 9) over grey 5–6 armor cloaks or the 6-armor Linen Cloak craft.

Each slot should have **at least three entries** in `Data.lua` for that level band so the popup and log can always show three choices. Ranking picks the best three by score; they stay visible even if one is already equipped.

---

## 2. Never import unusable items

**Do not add** an entry if the character cannot equip the item:

- Wrong weapon type (e.g. dagger, bow, wand for Paladin)
- Armor tier not yet available (e.g. plate on a low-level Paladin before 40)
- Required level above the entry's intended band
- Wrong faction, or a piece whose Wowhead Forever tooltip says `Classes:` and this class is not on that line. `allowClass` `-1` does not open it. Armor type does not open it. `Classes: Druid` ends at the newline and is still Druid only. Premier Dragonhide Helm (272471) is that case. `scripts/ci/check_gear.py` fails the GitHub **Gear lists** check, and the release job runs `--class-locks-only` before the zip.
- Wrong item ID (always verify — many numeric IDs map to unrelated items)

The addon validates at runtime with `IsEquippableItem` and required level from `GetItemInfo`. Bad data should still be caught in review using this checklist.

### Hunter-only ranged weapons

Some bows, guns, and crossbows have **ranged DPS procs** (e.g. “Chance to strike your ranged target…”) that only benefit **Hunter** — other classes use the Ranged slot for pull tagging, not damage. Do **not** add these to Warrior, Rogue, or other non-Hunter generated/curated lists.

Runtime filter: `GQ.Data.HUNTER_ONLY_RANGED_ITEMS` in `Data.lua` (`ShouldShowEntry`). When the pipeline surfaces a similar item for the wrong class, add its item ID there and strip it from that class’s generated file.

| Item ID | Name |
|---------|------|
| 2825 | Bow of Searing Arrows |

### Excluded items (novelty / non-upgrade procs)

Some trinkets and on-use items score in the pipeline but are not meaningful leveling upgrades (AOE novelty effects, etc.). Strip them from generated files and add the item ID to `GQ.Data.EXCLUDED_ITEMS` in `Data.lua` (`ShouldShowEntry` / notable build).

| Item ID | Name |
|---------|------|
| 13515 | Ramstein's Lightning Bolts |

Post-import script: `scripts/fix-ramstein-lightning-bolts.mjs`

---

## 3. Level bands and visibility

Each entry has:

```lua
minLevel = 4,   -- first level this hunt is relevant
maxLevel = 12,  -- last level it is normally shown
```

**While leveling:**

- New entries appear when the player reaches `minLevel` and can equip the item (`required level ≤ player level`).
- Entries **stop appearing** in the top-3 popup when the player is more than **5 levels above** `maxLevel` (`LEVEL_GRACE` in `Equip.lua`).
- Between `maxLevel + 1` and `maxLevel + 5`, an entry may **remain** only if it still ranks in the **top 3** for that slot (still a meaningful upgrade).
- Tracked/completed hunts follow the same level band rules in the log.

**Ranking** uses item level vs equipped item level, class-appropriate armor tier (`Equip.lua` + `Compare.lua`), and small bonuses for quest/boss/vendor/profession sources — not full sims.

---

## 4. Spec (talents, level 10+)

- **Below level 10:** no spec filter; all class-valid entries compete.
- **Level 10+:** GearQuest filters entries by the player's **active specialization** (Paladin: Holy, Protection, Retribution).
- **Default:** Retribution — the baseline leveling BiS path. Mail Strength/Stamina gear and melee weapons are tagged for Retribution + Protection unless noted otherwise.
- **Holy layer:** cloth/leather +Intellect/+Spirit quest alternatives get `specs = { holy = true }` (e.g. Minor Channeling Ring, Ridgeback Bracers, Wayfaring Gloves).
- **Protection-only:** tank-focused shields get `specs = { protection = true }` when they should not appear for Ret.
- **All specs:** omit `specs` on universal items (cloaks, seasonal head, etc.).

### Availability (Paladin, current)

| Spec | Selectable | Notes |
|------|------------|--------|
| **Retribution** | Yes | Default at level 10+ |
| **Holy** | Yes | Generated + curated data per spec |
| **Protection** | Yes | Generated + curated data per spec |

Other classes: all specs in `CLASS_SPECS` are selectable when data exists; `comingLater` is only used while a spec truly has no backing data.

### Preview / simulate (class, level, spec)

Players can browse another class/level/spec without changing their character:

| Method | Action |
|--------|--------|
| **Minimap** | Any click opens GearQuest. Simulator is the **Simulator** handle tab (class, faction, specialization, level 1–60). **Reset** = `/gq set me`. |
| **Chat** | `/gq class hunter`, `/gq level 37`, `/gq spec holy`, `/gq set on` / `/gq set off`, `/gq set me` |

Preview state lives in `GearQuestForeverDB.settings.preview` (class, level, faction, `specByClass`). Spec choice in preview does not overwrite the live character’s saved spec. Simulator spec is stored there and overrides the log spec until Reset.

**Character login:** preview is account-wide. On `PLAYER_LOGIN`, if the character GUID differs from `settings.preview.loginCharacterKey`, preview mode turns off and class/level/faction sync to the new toon. Same-character `/reload` does not reset an active simulation.

### Player controls

- **Log UI:** two columns — hunt list left, parchment right. **GearQuest Log** / **Simulator** are square handle tabs on the right of the frame (active handle shares the frame edge; inactive sits behind and darkened). **Active** / **Completed** sit on the quest-list gold border (selected toggle shares that edge).
- **Spec picker:** above the parchment, far right — current spec **icon** plus a **dropdown arrow**. Only the arrow opens the picker. Uses `GetDisplaySpec()` so the chosen spec icon shows even below talent level 10. The Simulator tab has the same control; simulation spec overrides the log spec until Reset.
- **Spec picker chrome:** same metal border + black background as the quest log list panel. Unavailable specs are greyed, labelled `(coming later)`, and not clickable.
- **Chat:** `/gq spec ret` (aliases: `spec`, `specialization`, `talent`). Only selectable specs work; others return *"… is coming later."*
- **Persistence:** choice is saved per class in `GearQuestForeverDB.settings.specByClass`. In **preview mode** (`/gq set on` or Simulator), spec choice is stored in `settings.preview.specByClass` so preview browsing does not overwrite your real character’s saved spec.
- **Icons:** spec picker uses curated icons from `CLASS_SPECS` in `Spec.lua` (do not read `GetTalentTabInfo` for icons — it reflects the **live player’s** talent trees, not the preview/effective class). Texture paths must use `ADDON_NAME` (`GearQuestForever`), not a hard-coded `GearQuest` folder.
- **Talent detection:** `DetectSpecFromTalents` reads `pointsSpent` from `GetTalentTabInfo` — **5th return** on TBC Anniversary / modern Classic (`id, name, description, icon, pointsSpent, …`); legacy clients use the 3rd return. Always `tonumber()` before comparing.
- **Live characters:** if no saved choice, GearQuest infers spec from talent points **when that spec is selectable**; otherwise defaults to the class default.

### Entry field

```lua
local SPEC_MELEE = { retribution = true, protection = true }
local SPEC_HOLY = { holy = true }
local SPEC_PROT = { protection = true }

specs = SPEC_HOLY,  -- omit = all specs
```

### Spec definition (`Spec.lua`)

```lua
{ id = "holy", label = "Holy", icon = "Interface\\Icons\\Spell_Holy_HolyBolt", comingLater = true },
```

- `comingLater = true` — listed in the picker but not selectable; `SetSelectedSpec` rejects it.
- `default = true` — used when no saved/talent spec applies (Retribution for Paladin).

### Level-up message

At level 10, a one-time chat message (milestone key `specSwitch` in `Core.lua`):

> Congratulations — you've reached level 10! Specializations are now available in GearQuest. Open `/gq log` to browse spec-specific upgrades; **Retribution** is selected by default.

Do **not** mention Holy/Protection availability in the message — the picker already shows `(coming later)`.

---

## 5. Entry template

```lua
{
    id = "unique_snake_case_id",
    itemId = 12345,
    slot = "MainHand",
    minLevel = 4,
    maxLevel = 12,
    classes = { PALADIN = true },           -- omit if any class can use
    factions = { Alliance = true },         -- omit if both factions
    specs = { retribution = true },         -- omit if not spec-specific
    sourceType = "quest_reward",            -- or vendor, world_drop, boss_drop, seasonal_quest, profession, auction_house
    curatedRank = 1,                        -- optional; 1 = best in slot for this band (preserves your order)
    profession = "Blacksmithing",           -- optional; use with sourceType = "profession"
    suffix = "of Strength",                 -- required on random-enchant greens; omit on whites/quest-fixed
    suffixChance = 9.8,                     -- from pipeline/data/items_random.json
    suffixId = 97,                          -- Classic ItemRandomProperties id when present
    suffixRange = "+3-4 Strength",
    instructions = "Short how-to for the player.",
    zone = "Elwynn Forest",
    npc = "Optional NPC name",
    questName = "Optional quest name",          -- use the in-game quest title, never quest ID in the log
},
```

---

## 6. Review checklist (before commit)

- [ ] Item ID opens the correct item in Wowhead Classic
- [ ] In-game item name matches the entry instructions (same weapon/armor name throughout)
- [ ] Required level fits the `minLevel`–`maxLevel` band
- [ ] Class can equip weapon/armor type at that level
- [ ] Armor entries use the class's best tier (mail for paladin/warrior below 40, etc.)
- [ ] Lower-tier armor included only with a genuine stat/ilvl reason (see Class armor profiles)
- [ ] Back slot: highest armor / ilvl at that req level (cloaks are always cloth)
- [ ] Checked vendor, quest, world drop, boss, and profession sources where items exist
- [ ] Faction and spec filters are correct or omitted
- [ ] If a spec is not yet selectable, `comingLater = true` is set in `Spec.lua` (not just missing data)
- [ ] Instructions match the source type and zone
- [ ] Random-enchant greens have `suffix` / `suffixChance` / `suffixRange` (and `suffixId` when Classic data has one) — otherwise the log shows the base name with no roll. Forever item tooltips must still show that roll (`TooltipShowsEntrySuffix` / `ShowSuffixFallbackTooltip`) even when the client paints the unsuffixed base item.
- [ ] `instructions` use ASCII hyphen/quotes only — WoW fonts draw em-dash/middle-dot as boxes or stray periods (`Data:SanitizeText` is the runtime backstop)
- [ ] Test in-game at `/gq preview set class paladin level N` (or on a real character) and confirm top 3 look sane

---

## Related code

| File | Role |
|------|------|
| `GearQuest/Data.lua` | Curated entries |
| `GearQuest/DataAdapter.lua` | Expands the class on screen for the faction on screen into `entries` (packed or raw rows); reads the other faction on demand; suffix lookup/enrichment; loads Item Stats ([ADDON-DATA-LAYOUT.md](./ADDON-DATA-LAYOUT.md)) |
| `scripts/stage-class-addons.py`, `scripts/stage_pack.py` | Build the load-on-demand class and Item Stats addons, pack pick rows, share coordinate spots, and check every pack against the repo files |
| `GearQuest/_generated/*.generated.lua` | Generated picks + item facts + notables (1–60, nine classes) |
| `pipeline/docs/FOREVER-SCORING.md` | Forever scoring model: weights, sets, tooltips, coordinates |
| `docs/SUFFIX-RANDOM-ENCHANT.md` | **Random enchant addon rules** — suffixId matching, negative ids, notables, tooltips |
| `scripts/verify-generated-bis.mjs` | Post-merge entry count + suffixId spot checks (all nine classes) |
| `GearQuest/Spec.lua` | Spec definitions, icons, `comingLater`, saved choice, picker filtering |
| `GearQuest/Log.lua` | Spec icon + arrow UI, spec picker chrome |
| `GearQuest/Equip.lua` | Equippability, required level, armor tier, spec, level grace |
| `GearQuest/Compare.lua` | Top-3 ranking vs equipped item |
| `GearQuest/Preview.lua` | Effective class / level / faction (and spec) |
| `GearQuest/Core.lua` | Source type labels and colors |

See also [PROJECT_BRIEF.md](./PROJECT_BRIEF.md).

---

## 7. UI behavior authors should know (log, tracker, popup)

When adding quests, these player-facing rules explain **what shows up where** and **how labels behave**. Use them so new data matches what players see in-game.

### Level bands in the log vs tracked hunts

| Behavior | Rule |
|----------|------|
| **Active band** | At player level N, the log and popup only rank entries whose `minLevel` equals the **highest band reached** (`FilterToActiveBand` in `Data.lua`). Level 6 entries replace level 5 entries once the player hits 6. |
| **"New" label** | On the **Active** tab, items from the current band show a gold **New** tag after the item name. Older-band items still visible (e.g. a tracked level-5 hunt after leveling to 6) do **not** get **New**. |
| **Tracked persistence** | A tracked hunt stays on the **Active** tab even if it falls out of the top 3 after leveling, as long as class/faction still match. It is appended below the current top 3 for that slot. |
| **Untrack** | Untracking normally keeps the detail panel open on the same item. If the hunt would **vanish from the log** (tracked but not in current top 3), the player gets a confirmation: *"It will become unavailable once you do"*. |

### Popup (right-click character slot)

- Every slot in `PaperDoll.lua` `SUPPORTED_SLOTS` must be wired, or right-click does nothing — include **Neck**, **Head**, **Shoulder**, etc.
- If there are no upgrades for a slot at the current level, print: `No upgrade hunts found for <Slot>.` (same as shoulder with no entries).
- Popup shows top **3** from the **active band only** (`GetCandidatesForSlot` → `FilterToActiveBand`).

### Detail panel (parchment)

| Field | Display rule |
|-------|----------------|
| Item title | Item name (uppercase), not quest ID |
| Description | `instructions` + zone / quest / **NPC:** / source |
| **REWARD** | Always show reward block: item icon + dark name strip; hover = item tooltip; Shift+click = chat link |
| BoE world drops | Detail text may note Auction House when bind-on-equip |
| Fonts | Use vanilla quest-log fonts (`QuestFont`, `QuestFont_Large`). Do **not** add outline/heavy post-processing on parchment body text. Run `instructions` through `Data:SanitizeText` — em-dash becomes `[]` and middle-dot wraps like a stray period. |

### List row labels

Example at level 6 with a tracked level-5 item still showing:

```
Charger's Armor New          ← current band, not tracked
Warrior's Tunic (Tracked)    ← older band, still tracked
```

Order within a slot: top 3 by `curatedRank` / score first, then extra tracked hunts.

### Floating tracker

- Shows all **tracked** hunts (not completed).
- Description length scales with tracker width (10–30 words).
- No chat message on Track/Untrack (keep chat quiet).
- Tracker is resizable; position and size persist in `GearQuestDB.settings`.

### Slots often skipped at low levels

Document in the batch when a slot has **no entries** on purpose:

| Slot | Typical low-level rule |
|------|------------------------|
| **Shoulder** | Skip until a meaningful upgrade exists (e.g. level 9+). Hide from log via `SLOT_UNLOCK_LEVEL` until then. |
| **Finger** | Skip until the first curated ring hunt exists (level 9 band). See **Slot unlock & level-up messages** below. |
| **Trinket** | Skip until the first curated trinket hunt exists; same unlock/milestone pattern as rings when added. |
| **Neck** | Add when valid neck items exist for the band; otherwise popup correctly reports no hunts. |
| **Head** | Often covered from level 1 (seasonal crown). Defer only if you intentionally have no head entries in early bands. |

When adding a new band (e.g. `early6_*`), copy the slot coverage pattern from the previous band and adjust — do not assume shoulder/neck carry over.

### Slot unlock & level-up messages

Some equipment slots are **hidden from `/gq log` and upgrade lists** until the player reaches a configured level, even though the character panel may show the slot earlier. Others stay visible but have **no entries** until you add data for a band.

This keeps low-level logs focused and avoids empty categories. When a slot **first becomes relevant**, the player gets a **one-time chat message** (saved in `GearQuestDB.settings.milestones`).

#### Two mechanisms (keep both in sync when curating)

| Mechanism | Where | What it does |
|-----------|--------|----------------|
| **Slot unlock level** | `GQ.Data.SLOT_UNLOCK_LEVEL` in `Data.lua` | Slot category omitted from log/popup/indicators until `GetEffectiveLevel()` ≥ unlock level. |
| **Level-up milestone** | `GQ:CheckLevelMilestones` in `Core.lua` | One-time chat print when the player **crosses** the level where new slot content applies. Fires on a real level-up and `/gq level N`. Login and `/reload` do not print it; they only mark milestones this character has already passed. |

#### Message wording (principle)

Match the message to **how many upgrades exist for that slot at that level**, not WoW’s raw equip rules:

| Situation | Message intent | Example (rings) |
|-----------|----------------|-----------------|
| **First hunt for a dual-slot category** | One of the two slots can now be filled | *“One of your ring slots is now eligible for an upgrade!”* |
| **Second hunt for a dual-slot category** (later band) | The other slot can now be filled | *“Your other ring slot is now eligible for an upgrade!”* |
| **First hunt for a single-slot category** | That slot category is now in the log | *“Shoulder upgrades are now available!”* (word similarly for head/neck when you add them) |

**Dual-slot categories in WoW:** `Finger` (two rings), `Trinket` (two trinkets). GearQuest merges each pair into one log section (`Finger`, `Trinket`) but milestone copy should reflect that the player fills **one slot at a time** as curated hunts appear — not “both slots unlocked” on day one unless you actually add two ranked rings/trinkets in the same band.

**Single-slot categories** often deferred: **Shoulder**, sometimes **Neck** / **Head** if you skip early bands. Use unlock level + a milestone when the **first** entry appears in data.

#### Author checklist when adding deferred slots

1. Set `SLOT_UNLOCK_LEVEL.<Slot>` to the band’s `minLevel` when the slot first appears in `Data.lua`.
2. Add at least one `Finger` / `Trinket` / `Shoulder` / … entry at that band with `curatedRank = 1`.
3. Wire a milestone in `Core.lua` (`NotifyMilestoneOnce`) when the player crosses that level — or set `GQ.Data.RING_SLOT_2_MILESTONE_LEVEL` (and future constants) for the **second** ring/trinket hunt at a later band.
4. Use milestone keys like `ringSlot1`, `ringSlot2`, `trinketSlot1`, `shoulderSlot1` — one key per message, never repeat after first show.
5. Point players to `/gq log` in the message; keep tone short and factual.

#### Current implementation (reference)

| Level | Slot | Unlock | Milestone key | Notes |
|-------|------|--------|---------------|--------|
| 9 | Finger | yes | `ringSlot1` | Alliance paladin/warrior curated rings only. Milestone fires only if **this character** has Finger hunts; Horde shaman has none until ~15 (The 1 Ring 8350 is missing on Forever). |
| 9 | Shoulder | yes | — | No separate milestone yet; shoulder shares level 9 band with ring. Add a `shoulderSlot1` message if you want an explicit shoulder callout. |
| TBD | Finger #2 | — | `ringSlot2` | Set `GQ.Data.RING_SLOT_2_MILESTONE_LEVEL` when second `Finger` entry is added. |
| TBD | Trinket | — | `trinketSlot1` / `trinketSlot2` | Same pattern as rings when trinket data is curated. |

Triggers: `PLAYER_LEVEL_UP`, preview `/gq level N` (`Preview.lua`), and `PLAYER_LOGIN` (catch-up if already at level).

### Level 6 band constants (example)

```lua
local LEVEL6_MIN = 6
local LEVEL6_MAX = 12
```

Use `id` prefix `early6_<slot>_<snake_name>`. Order legs (and similar) by **real stat value**, not alphabetically — set `curatedRank = 1` for the best piece in that slot/band.

### Copy & instructions checklist (player-facing)

- [ ] `questName` = in-game quest title (never show quest ID in UI)
- [ ] `npc` = vendor/quest giver name (log shows **NPC:** label)
- [ ] `instructions` = 1–3 sentences a level-N player can follow immediately
- [ ] Each slot in the band has up to **3** ranked entries (`curatedRank` 1 = best) where items exist
- [ ] Verify right-click popup and log **Active** tab both show the new band after `/gq preview set level N`
- [ ] Confirm **New** appears on band entries and disappears on older tracked hunts for the same slot

### Related UI code (2026-03)

| File | Role |
|------|------|
| `GearQuest/Log.lua` | Quest log, Active/Completed tabs, reward row, **New** label, untrack confirm |
| `GearQuest/Tracker.lua` | Floating tracked-hunt panel |
| `GearQuest/Popup.lua` | Character-slot upgrade bar |
| `GearQuest/PaperDoll.lua` | Right-click slot hooks (`SUPPORTED_SLOTS`) |
| `GearQuest/Indicator.lua` | Green ↑ on BiS items in loot/quest/profession UI |
| `GearQuest/Toast.lua` | “BiS upgrade obtained!” celebration toast |
| `GearQuest/Data.lua` | `GetActiveBandMinLevel`, `IsEntryNewForPlayer`, `SLOT_UNLOCK_LEVEL`, `RING_SLOT_2_MILESTONE_LEVEL` |
| `GearQuest/Core.lua` | `CheckLevelMilestones`, `NotifyMilestoneOnce` — slot unlock chat messages |

### Upgrade indicators (`Indicator.lua`)

GearQuest shows a **green ↑** on item icons when that item is one of your current **top-3 upgrades** for its slot (ranked by `Compare.lua` for your preview class/level/faction). The arrow uses the crafted **output item** for profession recipes, not the recipe spell itself.

| UI | When the arrow appears |
|----|------------------------|
| **Loot window** | Lootable BiS upgrade drops |
| **Need/Greed roll frames** | Group loot rolls on BiS upgrades |
| **Quest log reward choices** | Quest rewards that match a top-3 hunt |
| **Vendor window** | Items the merchant sells that are BiS upgrades |
| **Trainer window** | **Removed (v0.2.7).** Scanning trainer recipes on `TRAINER_UPDATE` froze the client. Do not re-hook class trainers. |
| **Trade Skill window** | **Detail inset icon only** — large icon at bottom when a recipe is selected (e.g. Rough Copper Vest in Blacksmithing) |
| **Craft window** | Detail icon when the recipe produces an equippable BiS item (First Aid, etc.) |

**Icons only, never list text:** In trainer and tradeskill windows, recipe **list rows are text buttons** (no item icon). The arrow must **not** appear next to recipe names in the scroll list — only on the **bottom detail/inset icon** (`ClassTrainerSkillIcon`, `TradeSkillSkillIcon`). List-row overlays are explicitly cleared on every refresh.

#### Trainer window (Class Trainer / profession trainers)

**Removed in v0.2.7.** Do not register `TRAINER_SHOW` / `TRAINER_UPDATE`, hook `ClassTrainerFrame_*`, or call `GameTooltip:SetTrainerService`. That scrape exceeded the Lua time cap and froze the client. New items come from Wowhead ingest only. Green arrows still apply on the player's **Trade Skill** window.

#### Trade Skill window (your profession UI)

| Topic | Detail |
|-------|--------|
| **Detail icon frame** | `TradeSkillSkillIcon` on classic clients (not `TradeSkillDetailIcon`). |
| **Hooks** | `TradeSkillFrame_Update`, `TradeSkillFrame_SetSelection` — register on `TRADE_SKILL_SHOW` / `ADDON_LOADED` if needed. |
| **Output link** | `GetTradeSkillItemLink(index)` when available; else tooltip `SetTradeSkillItem`. |

#### After obtain / profession completion

| Behavior | Rule |
|----------|------|
| **Arrow removal** | Once an item is obtained (`GearQuestDB.obtained`), its `itemId` is excluded from the indicator cache — arrows disappear on vendors, loot, recipes, and trainer UIs. Checkmarks on the character upgrade bar remain. |
| **Celebration toast** | `Toast.lua` shows “BiS upgrade obtained!” when a top-3 item is obtained or a tracked hunt completes. Click opens log on **Completed** tab. |
| **Profession hunts** | `sourceType = "profession"` completes only when the player **crafts** the item (`CHAT_MSG_SKILL` / `CHAT_MSG_LOOT`: “You create …”). Learning the recipe, buying, or looting the same item does **not** complete the hunt. **Party loot chat must be ignored** — only lines containing `You create`, `You receive loot`, or `You loot` may set `GearQuestDB.crafted[itemId]`. `GearQuestDB.crafted[itemId]` tracks craft completion; `obtained` persists if the item is sold. |

#### Data requirements for profession indicators

- `sourceType = "profession"`, valid crafted `itemId`, entry ranks in top 3 for the slot at the target level band.
- Add crafted output names to `PROFESSION_ITEM_NAMES` in `Data.lua` when trainer name-matching must work before `GetItemInfo` caches the item (new profession recipes).
- Optional `profession = "Blacksmithing"` (etc.) for labels; not used for arrow placement.

#### Maintainer checklist (trainer / tradeskill regressions)

- [ ] After `/reload`, open trainer **without** clicking the list — arrow on detail icon within ~1 s
- [ ] Arrow on **inset icon**, not on recipe name in scroll list
- [ ] Works **before** learning the profession (name / tooltip fallback)
- [ ] Blacksmithing window: arrow on `TradeSkillSkillIcon` when recipe selected
- [ ] Arrow gone after item obtained / hunt completed
- [ ] Profession hunt completes on **craft**, not on learning recipe at trainer

#### Related indicator code

| File / symbol | Role |
|---------------|------|
| `GearQuest/Indicator.lua` | `EnsureTrainerHooks`, `OnTrainerOpen`, `UpdateTrainerDetailIcon`, `UpdateTradeSkillDetailIcon`, `IsProfessionListRow`, `PROFESSION_ITEM_NAMES` via `Data:GetItemDisplayName` |
| `GearQuest/Data.lua` | `PROFESSION_ITEM_NAMES`, `GetItemDisplayName` |
| `GearQuest/Toast.lua` | Obtain celebration toast |
| `GearQuest/Log.lua` | Obtain detection, craft-only profession completion, Completed tab |
| `GearQuest/Popup.lua` | Green checkmarks on obtained upgrade bar icons |

---

## TBC endgame (level 70) — legacy (Forever)

**Not used in GearQuest Forever.** The section below documents the parent TBC Anniversary addon import workflow. Level 70 curated data was removed in migration phase 1.

## TBC endgame (level 70) — token vendors and drop descriptions (reference only)

When adding **Tier 5 / Tier 6 vendor pieces**, the `instructions` field must name the **actual item** and the **token boss** (not a random BT boss). Shaman uses **Defender** tokens (T5) and **Protector** tokens (T6).

### T6 token bosses (Protector — Warrior, Hunter, Shaman)

| Slot | Token | Boss | Zone |
|------|-------|------|------|
| Head | Helm of the Forgotten Protector | Archimonde | Hyjal Summit |
| Shoulder | Pauldrons of the Forgotten Protector | Mother Shahraz | Black Temple |
| Chest | Chestguard of the Forgotten Protector | Illidan Stormrage | Black Temple |
| Hands | Gloves of the Forgotten Protector | Azgalor | Hyjal Summit |
| Legs | Leggings of the Forgotten Protector | Illidari Council | Black Temple |

Vendor: **Tydormu** at Hyjal Summit. Set `sourceType = "vendor"`, `zone = "Hyjal Summit"`, `npc = "Tydormu"`.

### T5 token bosses (Defender — Warrior, Hunter, Shaman)

| Slot | Token | Boss | Zone |
|------|-------|------|------|
| Head | Helm of the Vanquished Defender | Lady Vashj | Serpentshrine Cavern |
| Shoulder | Pauldrons of the Vanquished Defender | Void Reaver | Tempest Keep (The Eye) |
| Chest | Chestguard of the Vanquished Defender | Kael'thas Sunstrider | Tempest Keep (The Eye) |
| Hands | Gloves of the Vanquished Defender | Leotheras the Blind | Serpentshrine Cavern |
| Legs | Leggings of the Vanquished Defender | Fathom-Lord Karathress | Serpentshrine Cavern |

Vendor: **Arodis Sunblade** in Shattrath. Set `sourceType = "vendor"`, `zone = "Shattrath City"`, `npc = "Arodis Sunblade"`.

### Special sources (not direct boss drops)

| Item | Correct description |
|------|-------------------|
| **The Sun King's Talisman** | `quest_reward` — Verdant Sphere from Kael'thas → quest *Kael'thas and the Verdant Sphere* with A'dal in Shattrath |
| **Totem of the Void** | Cache of the Legion in The Mechanar — combine crystals from Gatewatcher Gyro-Kill and Gatewatcher Iron-Hand |
| **Ring of Ancient Knowledge**, **Chestguard of Relentless Storms** | `raid_trash` — trash mobs in Black Temple (chest also drops Hyjal trash) |

### QA after endgame imports

```powershell
node scripts/import-atlasloot-p3-bis.mjs              # all Phase 3 spec lists → scripts/output/
node scripts/import-atlasloot-p3-bis.mjs ShamanElemental_P3   # single list
node scripts/qa-level70-drops.mjs
node scripts/qa-level70-verify-bosses.mjs
```

### AtlasLoot Phase 3 import (BT/Hyjal)

GearQuest can draft level-70 entries from **AtlasLootClassic_TBC_Phase_3_BT_Hyjal** (sliccer BiS lists in your WoW AddOns folder):

1. **`import-atlasloot-p3-bis.mjs`** reads ranked item IDs per class/spec/slot (top 3 by default).
2. **Wowhead TBC tooltip API** fills boss drops where available.
3. **Curated rules** handle T5/T6 token vendors, professions, PvP/badge vendors, quest rewards, raid trash, and Mechanar cache totem.

Output: `scripts/output/p3-bis-import.lua` + `.json` (review `needsReview` items before merging).

Requires AtlasLoot installed at  
`World of Warcraft\_anniversary_\Interface\AddOns\AtlasLootClassic_TBC_Phase_3_BT_Hyjal\phasethreeDB.lua`.

**Merge into Data.lua:**

```powershell
node scripts/import-atlasloot-p3-bis.mjs
node scripts/merge-all-p3-into-data.mjs
```

`merge-all-p3-into-data.mjs` replaces the entire `-- Level 70 band` section, injects class/spec constants, updates `CLASS_RANGED`, and **must** append the closing `}` for `GQ.Data.entries` (the import fragment is not a complete table).

Re-run after any `instructions` / `npc` / token-boss edits. Wowhead tooltip API is the primary check; token item IDs (e.g. 31095 Helm of the Forgotten Protector) confirm T6 boss assignments when vendor gear has no drop line.

---

## Data coverage (current)

| Band | Status |
|------|--------|
| **Level 1–9, both factions** | Scored for all nine classes (`*Early1to9`), per spec. Paladin and warrior included. No hand-written Alliance list. |
| **Level 10–60 all nine classes** | Generated (`*Picks`) on the Forever model. Faction-gated. Bands stop at 60. |
| **Level 60 cap** | Addon and preview simulate **1–60** only |
| **Total** | **67,320** entries (287 curated + 67,033 generated) — `node scripts/verify-generated-bis.mjs` |

Empty Neck / Trinket / Head slots while leveling usually mean **missing data** for that class/band, not a broken addon.

**Weapon headers** are labels. Rank 1 stays the best weapon. When a spec can use two hand styles, rank 2 is the other style. Forever Enhancement has no dual wield. Hunter ranged is a bow, gun, or crossbow. See [`FOREVER-SCORING.md`](../pipeline/docs/FOREVER-SCORING.md).

---

## External BiS data sources

| Source | Git / install | BiS lists? | Notes |
|--------|---------------|------------|-------|
| **[Hoizame/AtlasLootClassic](https://github.com/Hoizame/AtlasLootClassic)** | CurseForge “Source” link; `AtlasLootClassic-v3.2.0.zip` | **No** | Boss loot, crafting, factions, collections. **No** class/spec Phase 6 (Classic) or curated BiS sets in the official repo. |
| **AtlasLootClassic_TBC_Phase_* (Sliccer)** | Bundled with [AtlasLoot TBC 2026 Anniversary](https://www.curseforge.com/wow/addons/atlasloot-tbc-2026-anniversary); **no public Git** found | **Yes (TBC)** | `Phase_0` … `Phase_3` LoadOnDemand modules. The TBC addon imported **Phase 3** (`phasethreeDB.lua`). Legacy: Forever does not import it. |
| **[Warkdev/BestInSlotClassic](https://github.com/Warkdev/BestInSlotClassic)** | Abandoned ~2021 | **Yes (Classic 1–60)** | 34 specs, phases 1–6 for most classes. Different Lua format (`BIS_LINKS`). Best candidate if we add **level 60 Naxx** later — not AtlasLoot-shaped. |

Classic **Phase 6 (Naxx)** BiS is **not** in the Hoizame AtlasLoot zip. AtlasLoot **Favourites** can import item-ID lists from community gists; that is manual, not structured per slot.

---

## Known implementation notes (2026-08)

### Fixed

| Area | Issue | Fix |
|------|-------|-----|
| `Log.lua` | Any chat line with `item:` (including party loot) wrote `crafted` | Only `You create` / `You receive loot` / `You loot` |
| `Spec.lua` | Spec icons showed wrong class (talent-tab lookup on live player) | Curated icons from `CLASS_SPECS` only |
| `Spec.lua` | Preview spec choice overwrote real `specByClass` | `settings.preview.specByClass` when preview on |
| `Equip.lua` | Hunter/Shaman preferred Plate at 40 | `unlockMail = 40` → Mail |
| `Log.lua` | `arrowBtn` undefined → duplicate spec arrow | Removed bad assignment |
| Pipeline | Faction/rep leaks in generated 10–60 (BG sets, Tranquillien, mirrored reps) | Vendor/rep emit gates; `npc_faction.json` |
| `Compare.lua` | Level-60 guide bands re-sorted by runtime score | `origin="guide"` keeps pipeline `curatedRank` |
| `Compare.lua` | Generated hunts re-sorted by item level | Every class keeps pipeline `curatedRank` (`500000 - rank`) |
| `Data.lua` | Rogue item facts missing from `GetItemFact` | Added `rogueItemFacts` / `rogueEarly1to9Facts` |
| `Preview.lua` / `Minimap.lua` | Preview only via slash commands | Simulator handle tab (class/faction/spec/level); minimap any-click opens GearQuest |
| `Preview.lua` / `Core.lua` | Preview persisted across character logins | Reset preview on new character GUID at login |
| `Spec.lua` | `GetTalentTabInfo` 3rd return treated as points | Read 5th return on Anniversary; `tonumber` guard |

### Open (not yet addressed)

- Hunt state is **account-wide** (`SavedVariables`, not per-character) — `/gq wipe data` wording may mislead
- Tracker shows tracked hunts without re-checking current class/faction (cross-class hunts can linger)
- Hunter/enhancement shaman may show unequippable two-hand + off-hand weapon pairs at level 60 (data keeps both guide routes; needs UI labelling)
- `GET_ITEM_INFO_RECEIVED` registered on multiple frames without central debouncing (login/zoning cost)
- Quest-log reward arrows use retail frame names (likely inert on TBC 2.5)
- `Indicator.lua` `GetChildren()` unpacking; trainer frame allocation churn
- Repo root `_paladin-bis-extract/` is a superseded merge bundle — safe to delete; canonical files live under `GearQuest/_generated/`

### Code review reference

Internal review (Aug 2026) covered static analysis + coverage harness. Prioritize loot-handler and SavedVariables semantics before wide release; performance consolidation second; data breadth third.

