# Backlog

Ideas that are worth doing later. This file is the list to pull up when choosing the next piece of work.

## Deathbringer, Ironfoe, and Amalgamation Splitter

Henrik, 1 Jan 2027. Survival Deathbringer (17068) is main-hand rank 2 at 60, behind Riftbite, because Survival ranks the one-hand pair against a two-hander. The guide page is still 1. Protection warrior Ironfoe (11684) prices the extra attacks at 40 on both bands and is main-hand rank 1 from 55 through 60. Protection paladin Amalgamation Splitter (280207) stays rank 29 against guide page 1, and Sageblade leads that slot on spell power. Henrik said to keep the Amalgamation case as it is. Do not retune class weights for this. Resolved in v1.6.2 on 2 Jan 2027. Deathbringer and Ironfoe shipped as described, and Amalgamation Splitter stays rank 29.

## Baganator and Dialogue UI upgrade arrows

Reported by sevineko (śmieciareczka) on 31 Dec 2026 in #feature-ideas, thread "Baganator/Dialogue UI compatibility". He asked for the upgrade arrow on Baganator and Dialogue UI icons. Dialogue UI's developer pointed him at `DialogueUIAPI.AddItemEvaluator(addonName, isItemUpgrade, tooltipWritter)`, documented at https://github.com/Peterodox/YUI-Dialogue/blob/main/Code/DialogueUIAPI/ItemEvaluator.lua. GearQuest already draws that arrow on the loot window and the paper doll. Bag icons stay plain. The related bag-arrow request is Bag upgrade arrows, below. Later.

## Remember items in this character's bank

Henrik, 31 Dec 2026. A hunt still says **No longer obtainable, you completed this quest already!** when the reward is in the character's bank. `PlayerOwnsEntryItem` reads the worn slots and the bags. It does not read the bank. The client only lists bank slots while the bank is open, so GearQuest needs to remember this character's own bank whenever the player visits it, and treat those remembered items as owned. An alt must not take another character's bank. Later.

## Gear planner for each slot

Cowboy (cowboybenalman), 27 Dec 2026, #general. He is a level 56 Beast Mastery hunter. He asked how to see his class and spec's pre-BiS items, and whether filtering raids and taking the leftover rank 1 pieces is the way. Henrik said a pre-BiS filter could come later, beside Only Guide Gear. Cowboy then said the hunt list is already useful, and a Protection warrior friend said the same. What he wants next is a way to plan future pickups, and a clearer answer for how long each piece stays highly scored. The choice is not only the gold or the time. It is also how long the piece stays powerful, and the rank it starts and ends at.

For each slot he wants a planner: when to acquire a piece, and when to acquire the next piece for that slot. Each slot's path can follow his priorities. If he will spend gold, the path favors costly auction house blues and epics over a quest chain. If he is broke and would rather run dungeons or do quests, the path favors those items. He thinks the rank data is already there. The work is the choice rule and a display that makes the path readable.

The display he sketched is a Gantt chart. He posted the SkillUp addon chart for learning recipes as the picture: rows of items along a skill axis. For GearQuest the X axis is level and the Y axis is slot. Each item the player should acquire is a bar. The start is when to try to get it. The end is when the next item for that slot replaces it.

He said the display is the easier part. The hard part is choosing a piece at a given level. The rules he uses himself:

- An expensive item has to stay a high rank for a long time. He would spend a lot of gold on a piece that stays rank 1, or in the top 5, for 10 levels.
- If rank 1 and rank 2 are hard to get, and rank 3 is close in score and easy to get, he takes rank 3.
- He does not want to replace a slot's item too often.
- If he will wear a piece for a while, he will pay for a decent enchant on it.
- If a later item has a long quest chain, he wants to know to start that chain before the level he can equip the reward.

He suggested asking other players how they choose items, then using those answers to model the choice. Henrik asked him to sketch it, then said the project goes on the backlog. Related later notes already on this list: When a rank changes, Upcoming hunts without changing the simulated level, Max gold on a hunt, and Shopping cart.

Hunt Companion shipped in v1.6.2 on 2 Jan 2027 as the first page from that note, and Cowboy is on the collaborators list. The handle sits under the Log. The page shows five hunts for the current spec, and each hunt says how long it stays in the top 5 of its slot, up to 60. Separate views cover a target level, quest rewards, dungeons and raids, and gear the player can afford. The Gantt chart, a per-slot path that follows gold or dungeon preference, and starting a long quest chain before the reward level are still later.

## Stored ids below 200000 outside the score pool

Henrik, 27 Dec 2026. `items.json` still holds 8,250 ids below 200000 that are not in `classic_item_ids.json`. `score.py` does not score them. The Forever-new scrape only covers ids at 200000 and above, so a later item with a classic-range id can exist on Wowhead Forever and still sit outside the pool. Spot checks on dataEnv 16: Winter Boots (34086), Red Winter Clothes (34085), and Green Winter Clothes (34087) exist. Mixologist's Gloves (30000), Springpaw Hide Leggings (22951), and 63 green shaman coif (20773) return 404. Recheck the 8,250 later, one Forever tooltip at a time. An id that Forever lists can be ingested and added to the pool. An id that 404s stays stored and unscored. Do not drop a stored row just because it is outside the pool. The 67 items that require Honor Hold, Kurenai, Thrallmar, The Mag'har, or Tranquillien stay out. Later.

## Restoration druid 60 weights

Ben (aesri), 26 Dec 2026, #druid. Healing 1.0, spirit 2.6, mana per 5 2.6, intellect 1.5, crit 9.2, haste 4. He uses stamina 1.3. Applied 27 Dec 2026 in v1.6.0 at stamina 0.6. Levels 1–59 stay on the old restoration row. Grovekeeper Handguards are restoration hands rank 4 at 60.

## Priest sheet suggestions

Henrik, 26 Dec 2026. Suibee's open Priest suggestions were applied. Levels 1–59: Holy haste 0.1, Discipline stamina 0.45, Discipline healing 0.85, Shadow ranged weapon damage 0.2, Discipline ranged weapon damage 0.1. Level 60: Holy ranged weapon damage 0.1. Holy 1–59 ranged stays 7. Discipline and Shadow 60 stay on the previous 60 row. The sheet rows are marked Implemented.

## Level 60 scoring sheet

Henrik, 23 Dec 2026. At level 60 the hunt should use stat weights for raiding, not the leveling weights. Applied 26 Dec 2026 in v1.5.9. Levels 1-59 stay on `weights.json` and the class tabs. Level 60 reads `weights_60.json` and the `{Class} 60` tabs. A 60 suggestion is written on the 60 tab. An accepted 60 change goes into `weights_60.json`, then a rescore of that class. The level-60 guide marks stay on the scored list. Only Guide Gear still shows the page. The older note that a green with no stamina should not lead a raiding healer still belongs on the 60 tabs.

## Token tier pieces missing from four spec lists

Henrik, 24 Dec 2026. Forever has two items with the same name: the token tier piece and the crafted Bind-on-Equip copy. The hunt list keeps one name. The token hunt parchment names the crafted copy. Applied 26 Dec 2026. A rescore alone left the crafted copy on four lists, because the source-alternate cap skipped the token boss drop and then kept the weaker craft. The hunt now keeps the higher score of a shared name. The later spec lock put each class on its own set version. Restoration druid hands are Grovekeeper Handguards 280965. Restoration shaman hands are Spiritcaller Gauntlets 280949. Enhancement shaman shoulders and feet are Spiritcaller Spaulders 280956 and Spiritcaller Treads 280953. The crafted copies stay off those hunts.

## Spec versions of tier and dungeon sets

Henrik, 26 Dec 2026. Restoration druid was ranking Grovekeeper Mitts, the feral Ferocity hands, beside the restoration Handguards. Classes that turn in more than one version of a set now keep only that spec's version. Druid: Raiment restoration, Eclipse balance, Ferocity feral, Rage bear. Shaman: The Spiritcaller restoration, Storm elemental, Rage enhancement and enhancement tank. Paladin: Justice Armor holy, Battlegear retribution and shockadin, Battleplate protection. Warrior: Battlegear of Glory arms and fury, Battleplate of Glory protection. Priest: Vestments of Conviction holy and discipline, Raiments of Conviction shadow. The dungeon-set copies chosen at the turn-in follow the same split. Hunter, rogue, mage, and warlock have one version each.

## When a rank changes

cowboybenalman, 28 Nov 2026, #feature-ideas. On a hunt, show the next level where that piece's rank changes, and list the later changes on the hover. Bow of Searing Arrows is rank 1 at 37, rank 2 at 43, and only worth replacing at 48. Partly covered in v1.6.2: Hunt Companion says how long each of its five hunts stays in the top 5. The next rank change on any hunt, and the list on hover, are still later.

## Upcoming hunts without changing the simulated level

mediocredota, 29 Nov 2026, #general. See the upgrades that become worth hunting a few levels from now, without typing a new level into the simulator. Today the player changes the simulated level. Later.

## Max gold on a hunt

scarfdeath, 28 Nov 2026, #feature-ideas. A filter for the most gold the player will spend, so a 50g to 300g piece stays off the list when they cannot afford a mount. karsinogens asked for the same price filter on 1 Dec 2026 in #feature-ideas. Partly covered in v1.6.2: Hunt Companion's Best investment hunts has a cost limit. A price filter on the Log is still later.

## Shopping cart

Reported by Phoenix (phoenix4231) on 25 Nov 2026 in #feature-ideas. CookiesShorts seconded it and compared it to the wishlist in Forever Leveling BiS.

A tab for the pieces the player actually wants. About one or two from each slot, in an order the player sets, so the list is their own priority from most important to least. Quest tracking and the craft order stay as they are. This one is the overview of what they are going after, and it can stay up while the rest of the window is closed.

Status: later. Not in the current build.

## Import and export stat weights

The custom spec editor has Import stat weights from Pawn. The button stays hidden until Pawn is loaded and a shipped spec is selected. The click opens the scales the player can choose. Paste a Pawn string works after a spec is chosen, even when Pawn is not loaded. Saving is still the player's step. The button is 190 wide.

Still later: copy the current spec's weights back out, and a Forever Leveling BiS string in either direction.

## Named boss drops stored as unobtainable

Reported by Hannah (hannah_gbs) on 16 Dec 2026 in #missing-or-wrong-items. Obsidian Bauble (18316) says "GearQuest is not scoring this item" for a warlock. It drops from Pusillin in Dire Maul East. The live tooltip is +9 Intellect, 0.5% crit, and up to 15 damage and healing, Requires Level 53. The stored row is the old 7 intellect and 19 spell power.

The cause is `sources.json`. Six boss drops with a named dungeon boss are `obtainable: false` with `excludedBecause` "no obtain path found in the world database", so the scorer never sees them:

- Obsidian Bauble (18316) and Demonheart Spaulders (18320), Pusillin, Dire Maul.
- Rockfist (11743), Phalanx, Blackrock Depths.
- Incendic Bracers (11768), Lord Incendius, Blackrock Depths.
- Heart of the Scale (13164), Overlord Wyrmthalak, Blackrock Spire.
- Mutilator (12469), Dustwraith, Zul'Farrak.

Each one needs its Wowhead Forever page read (one page at a time, 12 seconds apart), the live tooltip written, the source, zone, and dungeon entrance pin filled, a `hunt_revisions.json` row (Hannah for 18316, Henrik for the rest), then a rescore of every class that can wear it. Not in v1.5.0, because it needs a rescore of most classes.

## Melee hunter spec

Ven posted wowsims weights for a melee hunter in December 2026 and suggests expertise around 5.15. _GodFroa asked why Felstriker ranks low for a hunter. Every hunter spec prices melee weapon DPS at 0.05 and strength at 0 except Survival, so a melee build has no list of its own. A fourth hunter spec, the way Shockadin is a fourth paladin spec, would need its own row in `weights.json`, a sheet tab column, a weapon style, and a rescore. Later.

## Weapon pairings that respect removed hunts

Pifto (pifto), 16 Dec 2026, #feature-ideas thread "Filter item pairings to respect removed items". A caster's one-hander is ranked with the best off hand in the band. When the player removes that off hand (Shockadin removing a spell power shield), the pairing should be scored again without it, which could put a two-hander back at rank 1. Today the pairing is fixed when the band is scored, and removing a hunt only hides the row. Later.

## Extra-attack procs

Thrayne thinks Thrash Blade is the best Protection warrior weapon until 60. Its only bonus is a chance on hit for an extra attack, and the scorer leaves extra-attack procs unscored, so it ranks on DPS alone. Scoring it needs a proc rate and a weight that fits beside the weapon DPS weight. Since v1.6.1 extra attacks are scored from the effects sheet. In v1.6.2 Thrash Blade (17705) scores 2.77 for Protection warrior, because that spec's weapon damage weight is low, and Ironfoe has a fixed 40. Thrash Blade as the best tank weapon is still later.

## Resolved in v1.5.7

These shipped. The detail is in `CHANGELOG.md` and `pipeline/docs/FOREVER-SCORING.md`, "23 Dec 2026".

- Hammer of the Fallen Thane (227935) is paladin only. mr_butterbear.
- Worn Shortsword (25) is Brammold Deepmine in the City of Dalaran. Left-Handed Blades (15909) have the four pins and the two prices. `check_gone_zones` fails on Outland and Netherwing Ledge.
- Sageblade (22383) and The Persuader (22384) are off `forever_absent.json`. Their plans drop in open content. Bagel reported Sageblade.
- Quel'Serrar (18348) stays a hunt. Its chance on hit is scored as permanent for this item only.
- The hunt list, the (i) list, and the tooltip Rank #N are the unfiltered rank list. `check_unfiltered_ranks` fails when a raw list disagrees. Nexim's Emerald Gauntlets of the Bear, Determined Bun, and Blue-Yoshi2015.
- Rank-titled dungeon and world drops stay on both factions when both can loot them. Sentinel's Gloves (250552). Nexim. `check_pvp_drops` keeps the one-faction case only when the missing faction's rank-30 score is already above that piece.
- Beads of Ogre Mojo (22149) are both factions. The pin is the chain start. Determined Bun.
- eveningchill's secret player name no longer throws. A secret inspect item link no longer throws. The hunt row highlights under the cursor.

## Survival hunter starts on Two-hand

chump (okchump), 19 Dec 2026, #hunter. Survival hunters dual wield, and the Weapons filter starts on Two-hand for every hunter spec. The missing off-hand weapons are fixed in v1.5.6. Applied in v1.6.1: Survival starts with Two-hand, Main Hand, and Off Hand on. Since v1.6.2 Survival ranks a one-hand pair against a two-hander from 20.

## Play style for tier sets

Determined Bun (bunmun), 22 Dec 2026, #bug-report. A setting that puts tier sets first as the end goal. Weber liked it as a play style or a filter that shows only tier gear. Later.

## Play styles built from the plain boxes

CookiesShorts, 27 Nov 2026, #feature-ideas. Filter, Stats, and Play style are one Filter window. CookiesShorts also asked that every play style be something you can build from the plain boxes. The play styles are still their own cards in that window. Later.

## Score weapon skill

Henrik, December 2026. A weapon-skill line such as `Increased Axes +5` (rating ids 90 to 103) is stored as an `unscored:` flag and has no weight, so an item that carries one ranks without it. It is worth the most to a melee spec below its weapon skill cap and needs a weight per weapon type. Today the line stays only as effect text. Taran Icebreaker (2915) stores 14 stamina, and the `Increased Two-Handed Maces +1` is not a stored key. The table in `docs/DATA_RULES.md` ("Forever tooltip lines and the stat they become") lists weapon skill as unscored until then. Scoring it is a stored key, a weight, a row on the sheet, a parser line, a locale label, and a rescore. Later.

## Bag upgrade arrows

Reported by bart.2137 on 27 Nov 2026 in #feature-ideas. An arrow on the bag icon for a piece that beats what is worn. The loot window already draws that arrow. Walking the bags on every refresh hitched, so the bag icons stay plain.

Status: later.

## Stevestock's three greens

Reported by stevestock on 27 Nov 2026 in #missing-or-wrong-items. Horde discipline priest at 22. Dervish Cape of Healing (6604), Clay Ring of Concentration (11993), and Zircon Band of Concentration (11967).

Dervish Cape now has stored suffix rows, including of Healing, and that roll is on the priest lists. At 22 it is back rank 2 for Horde Discipline. Clay Ring has stored suffixes (Bear, Gorilla, Boar, Strength, Stamina) and ranks on those rolls. It is on the priest list at 17 and off it at 22. of Concentration is not one of the stored rolls. Zircon Band stores only the resistance suffixes, and it is off every hunt list. of Concentration is missing there too. Do not invent a Concentration roll. A later pass stores that suffix only from a Forever source that lists it.

Status: later. The cape is ranked. The two Concentration rolls are not stored.

## Quest pickup ahead of the item level

Reported by tropik2908 on 28 Nov 2026 in #bug-report. Bottle of Powderfuse Port shows as an off-hand hunt for a level 37 holy priest. The Monster Surfaces cannot be picked up until 38. The parchment already prints the pickup level in red. The hunt row itself still shows. A later pass can hold the row until that pickup level without turning Manageable Quests on.

Status: later.

## Other Sunken Temple class quests

A Better Ingredient gives Forest's Embrace, Grizzled Pelt, and Moonshadow Stave together, and finishing it marks all three obtained. The other class quests in Sunken Temple still print a choice on Wowhead. Do not mark those obtained together until each quest is checked.

Status: later.

## Unsourced recipe hunts that are in the game

27 Nov 2026. 363 recipe hunts now name the vendor on the Wowhead Forever pattern page, and 123 of those carry that pattern's reputation. The camps pin the Barrens stall and the Redridge stall. Lokhtos pins the Blackrock Depths entrances. The Shen'dralar Provisioner pins the Dire Maul doors.

The rest of the pass is only gear a player can get today. Leave out Ahn'Qiraj, Zandalar Tribe, Brood of Nozdormu, and any raid or raid trash. That is Molten Core, Blackwing Lair, Onyxia's Lair, Zul'Gurub, both Ahn'Qiraj raids, Naxxramas, Hyjal Summit, Barrow Deeps, Zul'Aman, and the Scarlet Enclave. A pattern that drops there, or a recipe that needs one of those reputations, stays off the hunt list.

These sixteen were given a vendor in that same pass and are marked unobtainable again, because they are not in the game yet. Zandalar Tribe, sold by Rin'wosho the Trader: Bloodvine Vest, Leggings, and Boots (19682, 19683, 19684), Primal Batskin Jerkin, Gloves, and Bracers (19685, 19686, 19687), Bloodsoul Breastplate, Shoulders, and Gauntlets (19690, 19691, 19692), Darksoul Breastplate, Leggings, and Shoulders (19693, 19694, 19695), Bloodvine Lens and Goggles (19998, 19999). Ahn'Qiraj, sold by Lieutenant General Andorov: Obsidian Mail Tunic (22191) and Jagged Obsidian Shield (22198). The reason key is Zandalar Tribe or Temple of Ahn'Qiraj, the same mark apply_forever_absent.py writes. Do not add any more from those two.

Still to read, one Forever page at a time, and only fill a hunt when that page names a seller, a drop, or a quest that is in the game:

- The stored seller was not opened before Wowhead returned 405. Lovingly Crafted Boomstick (Fradd Swiftgear, Jinky Twizzlefixxit), Nightscape Shoulders (Jangdor Swiftstrider, Nioma), Stormcloth Gloves (Molkar, Gorhak), Runecloth Gloves (Qia), Felcloth Pants (Lorelae Wintersong), Green Dragonscale Breastplate (Masat T'andr), Blue Dragonscale Breastplate (Blimo Gadgetspring), Black Dragonscale Breastplate (Plugger Spazzring, Blackrock Depths), Ironfeather Shoulders (Gigget Zipcoil), Wicked Leather Gauntlets (Leonard Porter, Werg Thickblade), Runic Leather Headband (Jase Farlane), Shadowskin Gloves (Rikqiz), Barbaric Bracers (Saenorion, Joseph Moore), Black Whelp Tunic (Amy Davenport), Phoenix Bindings (Elaine Compton, Jornah, Dokimi, Gishah, Tamelyn Aldridge, Marcy Baker), Iron Morningstar (Gorhak, Molkar), Mithril Warhammer (Martha Wellsworth, Hamur). Turtle Scale Gloves (217270) already name Pratt McGrubben and Jangdor Swiftstrider.
- Satchel of Iron Bombs still prints only Crafted with Engineering (requires skill 230). The camp is the same Fizzlefuse and Fritz Fizzle stall already on the other engineering patterns.
- 369 recipe hunts on the current catalogs still print only the craft line, with no seller, drop, or recipe sentence. Lovingly Crafted Boomstick (4372) is one of them: the hunt says Crafted with Engineering (requires skill 120), and no seller. Read the pattern page. Fill the vendor, the drop, or the quest, including the reputation when the tooltip has one. Stormshroud Pants (pattern 15741) already name Leonard Porter in Western Plaguelands and Werg Thickblade in Tirisfal Glades. Pattern: Stormshroud Armor (15753) drops from Arkkoran Oracle. Black Dragonscale Helm (252605) is done: pattern 252939 drops from Blackhand Assassin in Blackrock Spire.
- About 128 outdoor vendors already named on a hunt still have no map pin. The coordinate cache does not have them, and the page pass stopped on 405.
- Every recipe hunt on the catalogs now has a CraftSkills row. These pieces still name a seller and have no profession skill number: Turtle Scale Gloves (217270), Shining Gown, Radiant Waistcord, Radiant Sandals, Whimsical Waistwrap, Gizmo Girdle, Clanking Cord, Bent Goggles, Stuckbutton Goggles. Storm Gauntlets (12632) are bought from Magnus Frostwake, so they are a vendor hunt. Primal Batskin Gloves, Bloodsoul Breastplate, Bloodvine Lens, Bloodvine Goggles, and Dark Iron Boots are off the catalogs. Do not invent a skill of 1. Look the spell up.
- Camp recipes are bought with Soft Patches of Fur. The count is different on each pattern, so no single price was written.

Status: later. The in-game vendor hunts are in the current catalogs. The sixteen Zandalar and Ahn'Qiraj pieces are marked unobtainable and are off the lists. This pass is not.

## Profession specialization

9 Dec 2026. A craft that needs a specialization, such as Elemental Leatherworking on the Stormshroud pieces, only mentions it inside the description. The parchment already has a skill line for Leatherworking 250, and that line turns green when the character meets the skill and red when they are short.

The specialization needs the same check. When the recipe requires one, print it on its own line directly under the skill line. Green when the character has that specialization, red when they do not. Dragonscale Leatherworking, Tribal Leatherworking, Elemental Leatherworking, and the other profession specializations use that same line. A craft with no specialization does not get the line.

Status: later.

## Own spec still missing from the item tooltip

Reported by small_will_i_am (will_i_am_small) on 16 Dec 2026 in #ask-community, again on 18 Dec 2026 after updating. A Beast Mastery hunter's item tooltips list Marksmanship and Survival ranks and not Beast Mastery. The bot answered that v1.5.0 fixed it, and on 18 Dec he wrote that the latest version still does it. He checked without other tooltip addons (Mastercraft). Nobody has answered the 18 Dec message. Find out which version he is on and what he sees before calling it fixed again.

Status: open bug.

## Stockade shield leaves a custom spec's list at 31

Reported by GODBANE (godbane) on 18 Dec 2026 in #general. Protection paladin with his own custom weights. The shield from The Stockade is his best shield at 30. At 31 it is gone from the hunt list, and its tooltip still reads #1, last ranked at level 30, and still scores as his best shield. Weber asked him to repost it in #missing-or-wrong-items in the report format. He has not yet.

Status: open bug. Wait for the report, or reproduce it with a Protection-based custom spec at 30 and 31.

## Custom specs rank only the base spec's pieces

GODBANE (godbane), 18 Dec 2026, #general. He levels a Protection paladin built for Holy Strike burst damage. Zealot Blade (13033, a blue one-hand sword, Requires 29, 22.1 DPS, 5 Intellect, 6 Spirit) is likely his best weapon at 30, and it never shows for his custom spec. That is today's rule: a custom spec only reorders the pieces its base spec already hunts. He asks that a custom spec rank any gear the class can equip, so an off-meta build gets its own list. Later.

## Score weapons on max damage

GODBANE (godbane), 18 Dec 2026, #general. A burst build wants a weight for a weapon's top damage, not its DPS. Pawn has that option, and GearQuest's custom spec editor does not. He thinks it would help PvP burst builds too. Weber said he would add it here. It would be a new key in `weights.json`, a box in the custom spec editor, a label in every locale, and the scorer reading the weapon's top damage. Later.

## Import a custom Pawn scale

GODBANE (godbane), 18 Dec 2026, #general. Import stat weights from Pawn only matched the class and spec to Pawn's default scale. Ben asked for a picker and a paste box, and sent a patch. Applied 27 Dec 2026 in v1.6.0. The import lists the scales, and a pasted Pawn string works when Pawn is not loaded. SpellPower fills Spell power only. Healing as spell power stays as the player left it.

## Inspect profile with that player's item ranks

Dreamer, December 2026. Hovering a player who also has GearQuest already shows their GearQuest Index Score. He also asked for a profile tab with that player's item ranks after you inspect them. Similar score addons put that on the inspect window: GearScore and TacoTip print the total under the inspect model, GearScore Forever adds a talents button beside inspect, and Examiner opens its own inspect window with a gear list. Since v1.5.5 the inspect window shows that player's GearQuest Score at the character's feet. The item ranks are still open. Later.

## Gear and enchant window beside the character panel

Dreamer, 8 and 12 Dec 2026, Discord chat with Weber. He keeps Forever Leveling BiS installed only for its window beside the equipment panel. It scores with other weights, so on his level 47 hunter it marks 1 BiS piece where GearQuest shows 4. He asks for that window inside GearQuest, one row per slot:

- the worn item, whether it is BiS, and its GearQuest score if possible;
- whether the slot can be enchanted, and whether it already has an enchant;
- the recommended enchant GearQuest already picks.

Weber answered on 12 Dec that the native window makes the most sense, because the recommended enchants already exist. Today GearQuest has the recommended enchant on the item tooltip (off by default), the paper-doll upgrade arrows, and the Index Score bar in the log header. It does not read whether a worn item is enchanted. Dreamer will test it. Later.

## Recommended enchants overhaul

Weber, 12 Dec 2026. The recommended enchantment was built early, and newer Forever enchants are probably missing from `Enchant.lua`. Read the Wowhead Forever enchanting formulas, armor kits, and scopes, and compare them with the table before the gear and enchant window uses it. `scripts/ci/check_enchants.py` only checks that every enchantable hunt has a formula, not that it is the best one. Later.

## Search the auction house from a hunt

Dreamer, 12 and 16 Dec 2026, Discord chat with Weber. While the auction house is open, one click on a piece that can be bought (in the gear and enchant window, the tooltip, or the hunt list) puts its name in the auction house search and runs it. Filling the box without searching would already help. Today the hunt row's right-click menu has Copy name, built because Weber thought an addon could not do this. Dreamer points to Crafter's Journal (https://www.curseforge.com/wow/addons/crafters-journal), whose route button does it on Forever. The client usually allows the search when a click starts it. Test that in game before building. Later.

## Classic ids on the open raid loot tables

18 Dec 2026. The Barrow Deeps and Hyjal Summit ingest of 15 Dec read only ids from 200000. Chillhowl, Bandalar, Summit Guardian, and Sylvestris Dusksong also drop the classic Eskhandar pieces, and those were missed until v1.5.3. Other bosses in Onyxia's Lair, Hyjal Summit, and Barrow Deeps may drop a classic id that is still stored on a closed raid or a world boss. Read each boss page on Wowhead Forever, one page every 12 seconds in the browser, and retarget only the ids whose page names that open boss. Log each one in `hunt_revisions.json`, then rescore. Later.

## 52 audit items have a Forever tooltip again

18 Dec 2026. The 647 items the audit marks `http 404` were asked again on dataEnv 16. 52 now return a tooltip. Three are the Eskhandar pieces, fixed in v1.5.3. The other 49 are still off the lists, and nothing was ingested. Their stored source is an open dungeon or a world drop:

- Uldaman: Revelosh's Boots (9387), Revelosh's Armguards (9388), Ironaya's Bracers (9409), Cragfists (9410), Archaedic Stone (11118).
- Gnomeregan: Emissary Cuffs (9455). Razorfen Downs: Arachnid Gloves (10777).
- Sunken Temple: Atal'ai Spaulders, Breastplate, Leggings, Boots, Gloves, and Girdle (10783 through 10788), Drakeclaw Band (10795), Drakestone (10796), Darkwater Bracers (10800), Dire Nail (10828).
- Blackrock Depths: Flameweave Cuffs (11766), Emberplate Armguards (11767), Emperor's Seal (11934).
- Blackrock Spire: Flaming Band (12926), Dragoneye Coif (12953), Tribal War Feathers (12960), Slaghide Gauntlets (13258), Dragonskin Cowl (22225), and Lord Valthalak's Staff of Command, Draconian Aegis of the Legion, Shroud of Domination, Rune Band of Wizardry, Pendant of Celerity, Leggings of Torment, and Handguards of Savagery (22335 through 22343).
- Stratholme: Archivist Cape (13386). Scholomance: Dimly Opalescent Ring (18684), Amalgam's Band (22326), Band of the Steadfast Hero (22331), Hammer of Divine Might (22333).
- Dire Maul: Phasing Boots (18295), Fervent Helm (18319), Huntsman's Harpoon (22314), Tome of Divine Right (22319), Belt of the Trickster (22325), Totem of Tides (22345), Libram of Hope (22401).
- World drops and containers: Runed Ring (862), Unearthed Bands (9428), Ribsplitter (12527), Elemental Plate Girdle (18529), Scepter of Interminable Focus (22329).

The shipped audit still marks these ids `http 404`, and none of them is a hunt row. A live dataEnv 16 tooltip for Revelosh's Boots (9387) and Scepter of Interminable Focus (22329) returns the item. Each one needs `refresh_forever_tips.py --ids`, a check that the Forever page still names that source, the audit emitted again, and a rescore of the classes that can wear it. The Lord Valthalak pieces need the Valthalak summoning quest checked first. Do not clear a 404 and rescore from the stored stats. Henrik decides. Later.
