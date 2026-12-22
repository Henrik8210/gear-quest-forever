# Backlog

Ideas that are worth doing later. This file is the list to pull up when choosing the next piece of work.

## When a rank changes

cowboybenalman, 28 Nov 2026, #feature-ideas. On a hunt, show the next level where that piece's rank changes, and list the later changes on the hover. Bow of Searing Arrows is rank 1 at 37, rank 2 at 43, and only worth replacing at 48. Today the player simulates one level at a time. Later.

## Upcoming hunts without changing the simulated level

mediocredota, 29 Nov 2026, #general. See the upgrades that become worth hunting a few levels from now, without typing a new level into the simulator. Today the player changes the simulated level. Later.

## Max gold on a hunt

scarfdeath, 28 Nov 2026, #feature-ideas. A filter for the most gold the player will spend, so a 50g to 300g piece stays off the list when they cannot afford a mount. karsinogens asked for the same price filter on 1 Dec 2026 in #feature-ideas. Later.

## Shopping cart

Reported by Phoenix (phoenix4231) on 25 Nov 2026 in #feature-ideas. CookiesShorts seconded it and compared it to the wishlist in Forever Leveling BiS.

A tab for the pieces the player actually wants. About one or two from each slot, in an order the player sets, so the list is their own priority from most important to least. Quest tracking and the craft order stay as they are. This one is the overview of what they are going after, and it can stay up while the rest of the window is closed.

Status: later. Not in the current build.

## Import and export stat weights

The custom spec editor has Import stat weights from Pawn. The button stays hidden until Pawn is loaded and a shipped spec is selected. The click matches that class and spec to a Pawn scale and fills the weight boxes. Saving is still the player's step. The button is 190 wide.

Still later: copy the current spec's weights back out, and a Forever Leveling BiS string in either direction.

## Stat caps in the score

The hide half of this request shipped in v1.5.2 (see Resolved in v1.5.2, below). A player types a cap after a stat in the Filter window, and hunts with that stat hide once the Character Stats panel reaches it. What is still open: the score itself still pays for hit past the cap, so the rank number, the (i) list, the tooltip index, and the green arrow still count it. Scoring a capped stat at 0 needs the live total at score time, and the stored ranks are built without the character's gear. Later.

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

Thrayne thinks Thrash Blade is the best Protection warrior weapon until 60. Its only bonus is a chance on hit for an extra attack, and the scorer leaves extra-attack procs unscored, so it ranks on DPS alone. Scoring it needs a proc rate and a weight that fits beside the weapon DPS weight. Later.

## "Only show the top 5 item slots"

PUG asked for this in December 2026. It is not clear whether that means five hunts per slot (Hunts per gear slot already goes from 3 to 10) or only the five slots with the biggest upgrades. Ask before building it.

## Hammer of the Fallen Thane is paladin only

mr_butterbear, 19 Dec 2026, #missing-or-wrong-items. The hunt sent a level 54 player to A Thane's Gratitude, which only a paladin can take. The hammer (227935) is still on the priest, druid, and shaman lists in v1.5.6, up to rank 2 for a Shadow priest at 54. The tooltip has no `Classes:` line, so the lock has to come from the quest. Read the quest page, lock the class, log it, and score priest, druid, and shaman again. Then check the other class quests the same way. Weber promised a fix in an upcoming version. Next.

## Sources left over from Outland

Henrik, 22 Dec 2026, found after v1.5.6. Two hunts still have a source in Outland, which is not in Forever. The rows most likely come from the old TBC database.

- Worn Shortsword (25). The hunt says Drops from Crazed Murkblood Miner in Netherwing Ledge and has no pin. It is new on the lists in v1.5.6, for hunter, mage, paladin, rogue, and warrior at levels 1-2, best rank 17. Read its Wowhead Forever page, then give it the real source and pin, or take it off the lists.
- Left-Handed Blades (15909). The sentence and the pins are right (Ariyell Skyshadow in Darnassus, Shoma in Orgrimmar, Ironforge, Alterac Mountains). Only the stored `npc` (Lissaf) and `zone` (Outland) are wrong. Set them to Ariyell Skyshadow and Darnassus, the same as Left-Handed Claw (15907), and add the City of Dalaran seller the Forever page lists. Check whether 15907 is missing that seller too.

Log both in `hunt_revisions.json`. Then add a check to `check_gear.py` that fails when a hunt's zone is not in Forever. Dalaran on Summoner's Wand (5245) is the one in Alterac Mountains and is fine. Do this in the same pass as Hammer of the Fallen Thane, above. Next.

## Sageblade is locked out on an old reason

Bagel (bagel1133), 22 Dec 2026, #paladin. Sageblade (22383) is on no list, for any class. `forever_absent.json` says its plan drops only in Molten Core, Blackwing Lair, Ahn'Qiraj, and Naxxramas, a lock from 17 Nov 2026. The Wowhead Forever page for Plans: Sageblade (22389) now lists droppers in open content: Onyxia, Warchief Rend Blackhand and other Blackrock Spire mobs, Stratholme, Scholomance, Dire Maul, Blackrock Depths, Deepfrost Spiderling and Frost Elemental in Barrow Deeps, and Winterspring and Azshara mobs. The plan needs Blacksmithing 300 and Master Swordsmith. The sword binds when equipped and requires level 59. The stored stats match the live tooltip.

Read the plan page again, give Sageblade its real source and pins, take 22383 out of `forever_absent.json`, log it in `hunt_revisions.json` with Bagel as the reporter, and score every class that can use a one-hand sword again. Check the other crafted epics locked the same way in that file, such as The Persuader (22384). Weber told Bagel it will be fixed in the upcoming version. Next.

## Tooltip rank leftovers

22 Dec 2026, found while checking v1.5.6. Two small faults that are older than v1.5.6. A random-suffix item on the Lookup page can say Last ranked at level N while another roll of it is on the current list. A few pieces that are not on the list still show Rank #N. Next.

Nexim (nexim5764), 22 Dec 2026, #warrior, on v1.5.5. A Horde Protection warrior at 55 wears Emerald Gauntlets of the Bear (10277). The Hands rank list shows them at #20, and they stay on the Protection list up to 59, but the tooltip says Last ranked at level 52, with a score of 30 and a red -54. The roll he wears is the roll the list ranks, so this is not the other-roll case above. Find why the worn link misses the current row. The bot answered him on 22 Dec.

## Dungeon and world drops hidden by a PvP name

Nexim (nexim5764), 22 Dec 2026, #warrior. His Sentinel's Gloves (250552) say Not ranked for your faction. They drop in Zul'Farrak, Blackrock Depths, and Maraudon, for both factions. `pvp_side` in `score.py` reads any name that starts with a rank title as that faction's PvP gear, unless the source is Profession. So a dungeon or world drop with such a name is scored for one faction only. Sentinel's Gloves are on the Alliance lists only, for warrior and paladin.

The same rule hides these non-vendor hunts from one faction:

- Alliance only: Sentinel's Gloves (250552), Sentinel's Boots (250547, Scarlet Monastery), Protector's Chain Shirt (250490) and Protector's Chain Leggings (250495) in the Deadmines, Protector's Chain Helm (250500, the Stockade).
- Horde only: Marksman's Girdle (22232, Blackrock Spire), Outrider's Gloves (287010), Warlord's Axe (15238), the ten green Champion's pieces (7536, 7538 through 7546), and the nine Grunt's pieces (15506 through 15514). The rules already say a green Champion's piece is not PvP.

The quest rewards with those names, such as Protector's Armguards (270105), Sentinel's Guard (9664), Sentinel's Plate (260181), Sentinel's Boots (270047), Sentinel's Slasher (286735), and Scout's Dagger (260180), follow their quest's Side and need a check of their own. The Alterac Valley insignias are right as they are.

The vendor pieces with these names are the real PvP rewards. Read each non-vendor page on Wowhead Forever, one page at a time, and confirm both factions can loot it. Then make the name rule skip a drop, the way it skips a profession, log each item in `hunt_revisions.json` with Nexim as the reporter for 250552, and score again. Add a check to `check_gear.py` that fails when a boss drop, trash drop, or world drop is on one faction's lists only because of its name. The bot told Nexim on 22 Dec that this is a bug. Next.

## Survival hunter starts on Two-hand

chump (okchump), 19 Dec 2026, #hunter. Survival hunters dual wield, and the Weapons filter starts on Two-hand for every hunter spec. The missing off-hand weapons are fixed in v1.5.6. The starting check is not changed. Ask the hunter channel first. Later.

## Play style for tier sets

Determined Bun (bunmun), 22 Dec 2026, #bug-report. A setting that puts tier sets first as the end goal. Weber liked it as a play style or a filter that shows only tier gear. Later.

## Stamina for healers in raids

SuiBee (thesuibee_), 22 Dec 2026, #priest. A green with no stamina should not be a top piece for a raiding healer. Weber will consider the level-60 weights. It needs an accepted number on the sheet before anything changes. Later.

## Unscored Forever stat lines

Some Forever tooltip lines are stored as `unscored:` flags and have no weight, so an item that carries one ranks without it. Henrik chose to leave them out in December 2026, during the spell piercing pass, and pick them up later:

- Weapon skill, such as `Increased Axes +5` (rating ids 90 to 103). It is worth the most to a melee spec below its weapon skill cap and needs a weight per weapon type.
- `+N Weapon Damage` (rating id 83). It adds to each swing, so it is worth more on a slow weapon.
- Spell damage against a creature type, such as `Increases damage done to Undead by magical spells and effects by up to N` (rating ids 133 to 139). Attack power against a creature type is already scored at a third of attack power (`apVs`). This would be the caster half of that.

Each one is a new key in `weights.json`, a row on every class tab of the sheet, a pattern in `parse_tooltip` and in `ParseTooltipStatLine`, a label in every locale, and a rescore. The table in `docs/DATA_RULES.md` ("Forever tooltip lines and the stat they become") lists them as unscored until then.

## Store weapon skill and on-hit or on-use effects

Henrik, 22 Dec 2026. Before those lines can be scored, the stored item needs a place for them. Today a weapon-skill line such as `Increased Two-Handed Maces +1` stays only as effect text. Taran Icebreaker (2915) is that case: the stored stats are 14 stamina, and the +1 is not a stored key. A chance-on-hit line is kept on `procs`, and a Use line is kept on `effects`, but neither is a stored fact the way stamina or hit is. The later job is a stored form for weapon skill, chance on hit, and Use, so a weight or a proc rule can read the same fact the tooltip shows. Scoring stays as it is until that storage exists. Later.

## Tooltip specs the player chooses

breeezx wants the item tooltip to list only the specs they care about (tank and retribution, for example) instead of every spec of the class. The current lines stay. A picker for which specs appear is later.

## Bag upgrade arrows

Reported by bart.2137 on 27 Nov 2026 in #feature-ideas. An arrow on the bag icon for a piece that beats what is worn. The loot window already draws that arrow. Walking the bags on every refresh hitched, so the bag icons stay plain.

Status: later.

## Stevestock's three greens

Reported by stevestock on 27 Nov 2026 in #missing-or-wrong-items. Horde discipline priest at 22. Dervish Cape of Healing (6604), Clay Ring of Concentration (11993), and Zircon Band of Concentration (11967). The stored rows have no suffix stats, so they are not ranked. Do not invent the rolls.

Status: later.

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

- The stored seller was not opened before Wowhead returned 405. Lovingly Crafted Boomstick (Fradd Swiftgear, Jinky Twizzlefixxit), Turtle Scale Gloves (Pratt McGrubben, Jangdor Swiftstrider), Nightscape Shoulders (Jangdor Swiftstrider, Nioma), Stormcloth Gloves (Molkar, Gorhak), Runecloth Gloves (Qia), Felcloth Pants (Lorelae Wintersong), Green Dragonscale Breastplate (Masat T'andr), Blue Dragonscale Breastplate (Blimo Gadgetspring), Black Dragonscale Breastplate (Plugger Spazzring, Blackrock Depths), Ironfeather Shoulders (Gigget Zipcoil), Wicked Leather Gauntlets (Leonard Porter, Werg Thickblade), Runic Leather Headband (Jase Farlane), Shadowskin Gloves (Rikqiz), Barbaric Bracers (Saenorion, Joseph Moore), Black Whelp Tunic (Amy Davenport), Phoenix Bindings (Elaine Compton, Jornah, Dokimi, Gishah, Tamelyn Aldridge, Marcy Baker), Iron Morningstar (Gorhak, Molkar), Mithril Warhammer (Martha Wellsworth, Hamur).
- Satchel of Iron Bombs is the same Fizzlefuse and Fritz Fizzle camp already on the other engineering patterns.
- About 400 crafted hunts still have a recipe and no seller on the stored scrape. Read the pattern page. Fill the vendor, the drop, or the quest, including the reputation when the tooltip has one. Stormshroud Pants (pattern 15741) are sold by Leonard Porter in Western Plaguelands and Werg Thickblade in Tirisfal Glades. The Forever sold-by list names them. Pattern: Stormshroud Armor (15753) drops from Arkkoran Oracle. Black Dragonscale Helm (252605) is done: pattern 252939 drops from Blackhand Assassin in Blackrock Spire.
- About 128 outdoor vendors already named on a hunt still have no map pin. The coordinate cache does not have them, and the page pass stopped on 405.
- Fifteen crafted pieces name a vendor and have no profession skill number yet: Storm Gauntlets, Primal Batskin Gloves, Bloodsoul Breastplate, Bloodvine Lens, Bloodvine Goggles, Dark Iron Boots, Turtle Scale Gloves (217270), Shining Gown, Radiant Waistcord, Radiant Sandals, Whimsical Waistwrap, Gizmo Girdle, Clanking Cord, Bent Goggles, Stuckbutton Goggles. The Zandalar and Bloodvine names in that list come off with the sixteen above. Do not invent a skill of 1. Look the spell up.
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

GODBANE (godbane), 18 Dec 2026, #general. Import stat weights from Pawn only matches the class and spec to Pawn's default scale. A scale the player built in Pawn, such as his max damage scale, cannot be imported. A picker for which Pawn scale to read would cover it. Later.

## Score Use effects

Lentash (lentash), 17 Dec 2026, #missing-or-wrong-items. She asked again for an item with a Use effect to be scored for her Restoration shaman. Her screenshot shows which one. The effect also reaches party members. Weber answered that Use effects are hard to score, that a party effect raises the question of how to count the others, and that it is really important because some items would rank much higher. He asked for a site that simulates these effects. Today `procs.py` prices only some Use lines, and a Use line that says by up to N is not read at all (Blessed Prayer Beads scores 0). Later.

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

Each one needs `refresh_forever_tips.py --ids`, a check that the Forever page still names that source, the audit emitted again, and a rescore of the classes that can wear it. The Lord Valthalak pieces need the Valthalak summoning quest checked first. Henrik decides. Later.

## Resolved in v1.5.6

- **Missing raid loot and changed tooltips.** SuiBee (thesuibee_), 22 Dec 2026, #priest. 71 Hyjal Summit and Barrow Deeps boss drops were missing. 70 are hunts. Bark of the Scale has only nature resistance and stays off. Every hunt was compared with its live dataEnv 16 tooltip, and all nine classes were scored again.
- **Rank and score disagree in Lookup.** Determined Bun (bunmun), 22 Dec 2026, #bug-report. The Lookup hover took the item's best row from any spec or level. `GQ.Data:ScoreLineEntry` now finds the row for the spec, level, and faction on screen first. Two small leftovers are under Tooltip rank leftovers, above.
- **Tier 0.5 listed twice.** Hannah (hannah_gbs), 22 Dec 2026, #bug-report. The 72 Classic copies are in `forever_absent.json`. The Forever copies stay.
- **Tier 0.5 marked No longer obtainable.** Robn (robngg), 9 Dec 2026, #bug-report. Deliana and Mokvar sell the pieces again, so a finished quest no longer closes the hunt. A quest reward that does not bind on pickup stays open too.
- **Green Tinted Goggles missing at 15.** Keeria (keeria_11637), 22 Dec 2026, #priest. An Engineering piece with no required level starts where its skill can be reached.
- **No off-hand weapons for a Survival hunter.** chump (okchump), 19 Dec 2026, #hunter. The off hand keeps ten of the 30 weapon places. v1.5.5 had none at 38-39 (Horde), 46-47, and 55-59.
- **Survival strength.** Henrik, 22 Dec 2026. 0.2 instead of 0.7, on the sheet, the spec tooltip, and the scorer.
- **Custom spec spinner never closes.** Henrik, 22 Dec 2026, in game. A cancelled or replaced arrow rebuild dropped its callback, so the refresh waited forever. The callbacks now pass to the next rebuild or run on the next frame.
- **Custom specs and stat boxes on v1.5.0 stats.** `Data.ItemStats.generated.lua` is written after every rescore, and CI checks it.

## Resolved in v1.5.5

- **Lag spikes in v1.5.4.** Henrik, 21 Dec 2026. Every gear change, loading screen, spec change, and login scored all worn slots for the player hover, and every hover from another player could score them again. The answer is now the score bar's stored number, and one recalculation runs only when it is stale, out of combat.
- **GearQuest Score in the character and inspect windows.** Dreamer, December 2026. A row above General in the character stats pane, and a line at the character's feet in the inspect window. The player tooltip reads 73/100. The spec is sent in English and shown in each player's language, and a custom spec is Custom-Marksmanship.

## Resolved in v1.5.4

- **GearQuest score on player tooltips.** Dreamer, December 2026. Hovering a player who also has GearQuest shows `GearQuest Index Score: 76 (Beast Mastery)`, their score bar average and the spec they are playing. No line for a player without GearQuest, no gear inspect, and nothing in chat. Tooltips, Target tooltips, Hide GearQuest score on player tooltips turns it off. The inspect profile stays open above.
- **Item tooltip rank from another level.** Determined Bun, December 2026. Red Mageweave Headband read Rank #1, last ranked at level 43, and its arrow compared that old score with a level 55 piece. The rank now comes from this level's rank list. A piece with no rank here reads Last ranked at level M with no old number, and the score and the arrow are this level's.
- **Feral idols unscored.** NubByForce, December 2026. Idol of Ferocity, Idol of the Dream, Idol of Brutality, Enraged Idol, and Idol of the Ursine Twins score their Forever effects, and the bear Mangle idols stay off the cat list. Druid was scored again. Idol of the Dream stores both Honored standings from its formula sellers.
- **Protection warrior crit too high.** Nexim, December 2026. Crit is 7.5 per percent instead of 42 on the sheet, the spec tooltip, and the scorer. Warrior was scored again.
- **Slot heading count.** CookiesShorts, 19 Dec 2026, #general. The first number is the hunt rows the heading shows when expanded, after Hunts per gear slot, as in Wrist (6/35).
- **Wisdom of the Timbermaw is Horde only.** Merric (merric_), 19 Dec 2026, #general. Meilosh sells it and the other five Timbermaw pieces (19043, 19044, 19048, 19049, 19050) to both factions. The Horde vendor lock is gone, and all nine classes were scored again.

## Resolved in v1.5.3

- **Cleansed Vilebranch Medallion has no quest chain.** Dreamer, 8 Dec 2026, Discord chat with Weber. The Medallion (270275) lists the seven Saving Sharpbeak steps from Witherbark Cages, with Nekrum's Medallion in Zul'Farrak, so it is a dungeon quest. It is Alliance only and pinned at Gryphon Master Talonaxe in The Hinterlands (9.8, 44.4). Logged in `hunt_revisions.json` with Dreamer as the reporter.
- **Eskhandar's Pelt scores 89 on the bar and is not scored on the tooltip.** Henrik, 18 Dec 2026, in game. The pelt was stored on Lord Kazzak and was on no list, so the tooltip said it was not scored while the bar scored the worn link. It drops from Chillhowl in Barrow Deeps and is a hunt for every class that wears a cloak. Eskhandar's Left Claw (Bandalar, Summit Guardian) and Right Claw (Sylvestris Dusksong) in Hyjal Summit came with it.

## Resolved in v1.5.2

- **One filter for Play style.** cowboybenalman and cookiesshorts, 27 Nov 2026, #feature-ideas. Filter, Stats, and Play style are one Filter window with one Apply filters button, so the combination is set and seen in one place. CookiesShorts' current-zone view stays the Focus Zone play style. Still open: CookiesShorts also asked that every play style be something you can build from the plain boxes. The play styles are still their own cards in that window.
- **Stat caps (hide).** The shaman channel, Svježi (#feature-ideas thread), and Marius, December 2026. Each stat in the Filter window has a cap box. Once the Character Stats panel reaches the number, hunts with that stat hide, and they come back when the character drops under it. The score still counts the stat; that part is Stat caps in the score, above.
