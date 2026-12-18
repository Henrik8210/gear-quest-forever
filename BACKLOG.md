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

## Unscored Forever stat lines

Some Forever tooltip lines are stored as `unscored:` flags and have no weight, so an item that carries one ranks without it. Henrik chose to leave them out in December 2026, during the spell piercing pass, and pick them up later:

- Weapon skill, such as `Increased Axes +5` (rating ids 90 to 103). It is worth the most to a melee spec below its weapon skill cap and needs a weight per weapon type.
- `+N Weapon Damage` (rating id 83). It adds to each swing, so it is worth more on a slow weapon.
- Spell damage against a creature type, such as `Increases damage done to Undead by magical spells and effects by up to N` (rating ids 133 to 139). Attack power against a creature type is already scored at a third of attack power (`apVs`). This would be the caster half of that.

Each one is a new key in `weights.json`, a row on every class tab of the sheet, a pattern in `parse_tooltip` and in `ParseTooltipStatLine`, a label in every locale, and a rescore. The table in `docs/DATA_RULES.md` ("Forever tooltip lines and the stat they become") lists them as unscored until then.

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

## Resolved in v1.5.2

- **One filter for Play style.** cowboybenalman and cookiesshorts, 27 Nov 2026, #feature-ideas. Filter, Stats, and Play style are one Filter window with one Apply filters button, so the combination is set and seen in one place. CookiesShorts' current-zone view stays the Focus Zone play style. Still open: CookiesShorts also asked that every play style be something you can build from the plain boxes. The play styles are still their own cards in that window.
- **Stat caps (hide).** The shaman channel, Svježi (#feature-ideas thread), and Marius, December 2026. Each stat in the Filter window has a cap box. Once the Character Stats panel reaches the number, hunts with that stat hide, and they come back when the character drops under it. The score still counts the stat; that part is Stat caps in the score, above.
