# Changelog

Forked from [GearQuest](https://github.com/Henrik8210/gear-quest) `v0.1.1-beta.3-bcc` for **World of Warcraft: Forever**.

## v1.6.2

The log header reads **GearQuest Forever v1.6.2**. `/reload` after the update.

**Hunt Companion** is a new page that picks up to five upgrades worth your time, the ones that stay among the best for their slot the longest. Item effects are scored again with one model for every level, Ranged hit is its own weight for hunters, and Survival ranks a pair of one-handers against a two-hander. Conqueror's Pendant and 24 other items that were hidden by mistake are back, more Barrow Deeps and Hyjal Summit loot has its source, and the map now finds the nearest spot across zones. All nine classes were scored again.

### Hunt Companion

**Who:** Every class, both factions, every level. Cowboy asked for a way to see how long a piece stays strong before spending gold or time on it. This page grew out of that idea, and Cowboy is now listed under **Collaborators from the community** in Settings.

**What you see now:** The **Hunt Companion** handle sits just under Log. The first time you open GearQuest after this update, a short note points at it once per account. The page shows at most five upgrades for your class, spec, and level, one per slot. Pick a view on the left:

- **Best hunts right now** shows the hunts that stay in the top 5 of their slot the longest.
- **Best hunts until a level** keeps only hunts that stay in the top 5 through the level you type. It starts five levels ahead, and **Max** beside the box is the furthest level any of your hunts reaches.
- **Best quest reward hunts** shows quest rewards you can pick up now and names the quest.
- **Best dungeon and raid hunts** covers boss drops, trash, rares, caches, and quests that take you inside, and names the dungeon or raid.
- **Best investment hunts** shows gear you can buy and wear now with your gold, honor, and tokens. Type a cost to keep only hunts at or under that price. With Auctionator, bind-on-equip gear also uses the auction house price, including the price of that random roll when Auctionator has one.

Each row shows the item, its rank and slot, where it comes from, and a line such as **Stays in the top 5 until level 34.** with your upgrade in green. When two hunts last equally long, the bigger upgrade comes first. At level 60 the rows follow the upgrade size and show the GearQuest score. Click a row to open that hunt in the Log.

Items you own or removed, rewards from quests you finished, and Unsourced items stay off the page. A list holds one reward from each quest.

**Apply your filters to the companion view** is the switch above the list. It starts off. Turn it on to use your Log filters, play styles, and armor types. Your weapon and ranged filters always apply.

Hunt Companion is marked **Under development**. Please share what works and what does not on [Discord](https://discord.gg/Rx36kzD4YZ).

### Item effects are scored with one model

**Who:** Every class, both factions, every level. Agouha reviewed more than 200 effects and pointed out where the old numbers disagreed.

**What you see now:** A damage proc is worth the extra damage it adds each second, times your spec's weapon damage weight. A proc from casting spells uses spell power. A proc with no stated chance and no measured rate is counted as two procs a minute. A hit plus a damage over time counts both parts, and a heal counts as healing. Levels 1–59 and level 60 use the same rules. The numbers are on the **On use & hit effect items** tab of [GearQuest Forever - Class Stat Weights](https://docs.google.com/spreadsheets/d/1jMC89KgzHpPZHYgcjOq6ef7lENhh8OGgypG2rC2m0Ok/edit).

- Ironfoe is main-hand rank 1 for Protection warrior from 55 through 60. Quel'Serrar is rank 2 at 60, and rank 16 for Protection paladin.
- Heart of Wyrmthalak stays strong for physical damage dealers. Protection paladin scores its fire as spell damage.
- Rumination now counts its extra swing after a miss. The Left and Right Tusk of Umbrinoth count their demon-only damage at a quarter. Adaptive Combat Assistant counts its absorb shield.
- Highborne Research Tablet, Bolt's Charged Eyeball, Red Whelp Gloves, Helm of Fire, and Mindtap Talisman score at most 10 for their effect. Gloves of Holy Might have that limit at 60. Mana Channeling Wand scores at most 30 and is still rank 1 for Holy priest at 60. Mark of the Dragon Lord is limited for tanks.
- The Blackrock Slicer wound is worth 49.14 for Enhancement and 63.82 for Survival. Fiery War Axe is rank 1 for Enhancement at 40.
- Enhancement keeps Armor of the Fang at chest rank 1 through 22 for both factions. Survival keeps it at 18, and Horde Survival also at 19.

### Ranged hit and new weights

**Who:** Every hunter spec, Protection warrior, and Enhancement shaman, at every level. Adirelle reported that the hit cap missed ranged-only hit. Agouha suggested the Enhancement weapon weight.

**What you see now:** An item that says chance to hit with ranged weapons now gives **Ranged hit**. Only hunters score it. Trueaim Gauntlets (3%), Infernal Trickster Leggings, Marksman Bands, Stoneshatter, and Sash of the Grand Hunt have that line. Trueaim Gauntlets are hands rank 2 for every hunter spec at 54.

- Beast Mastery, Marksmanship, and Survival score Hit and Ranged hit at 9.25. Hit was 11, 11.75, and 11.
- Protection warrior Hit is 9.25, down from 25. Vigilance Charm leads the trinkets at 60, and Prism of Duality is rank 19.
- Enhancement weapon damage is 7.7, down from 18, so the stats on a weapon matter more.
- Importing a Pawn scale for a hunter also uses its Hit weight for Ranged hit.

The Filter window has one **Hit** row. For Beast Mastery and Marksmanship it adds ranged-only hit, so 5% hit and 3% ranged hit read 8%. Caster and healer specs add spell-only hit the same way. Survival, paladins, and melee specs use ordinary hit.

The unused Levels 1–9 columns are gone from the weight sheet. Those levels use each spec's own column.

### Survival ranks weapon pairs

**Who:** Survival hunter from level 20, both factions.

**What you see now:** From Dual Wield at 20, a one-hander is ranked together with the best off-hand weapon you can wear with it, so a strong pair can beat a two-hander. Shadowfang is rank 1 at 20. At 60 Riftbite is rank 1 and Deathbringer is rank 2. Two reward choices from the same quest, such as Black Menace and Sword of Serenity, are never paired. The list keeps up to ten two-handers, so the Two-hand filter still has choices.

Before 20, no hunter rank counts a second weapon. One-hand weapons such as Shadowfang now count for the obtain popup and appear on the character panel's main-hand list when your weapon filter allows them.

### Conqueror's Pendant and other hidden items

**Who:** Casters, healers, and tanks on both factions, and Horde players from level 52. Prendki reported that Conqueror's Pendant was not ranked.

**What you see now:** Items whose names looked like a class set were hidden. GearQuest now follows the Classes line on the tooltip first, and a set name only matters for armor of item level 50 and up.

- **Conqueror's Pendant** is a Horde neck from level 52. It is rank 1 from 52 through 54 for Affliction, Demonology, every priest spec, Balance, and Shockadin, and rank 1 at 52 for Destruction. Frost and Fire mage, Elemental, Holy paladin, and Restoration druid have it at rank 2. The chain is both KILL ON SIGHT quests, Grark Lorkrub, Precarious Predicament, and Operation: Death to Angerforge. The pin is the WANTED poster in the Badlands.
- **Conqueror's Medallion**, the other choice from that quest, is now open to other classes. It is rank 4 for Retribution at 52.
- **Predator's Shroud** is cloak rank 1 for Protection warrior at 55 and 56.
- **Talons of Wrath** is rank 1 for Balance druid from 40 through 59.
- **Stormrager** is wand rank 1 for every mage and warlock spec at 56.
- **Redemption**, the staff from Stratholme, is rank 2 for Restoration shaman and rank 3 for Restoration druid, Holy priest, and Discipline at 56.
- **Vindicator's Belt** is rank 5 for Retribution at 60.
- Medal of Valor and the green Sorcerer pieces are back as well.

### More Barrow Deeps and Hyjal Summit loot

**Who:** Level 60, both factions.

**What you see now:** These pieces were Unsourced, or missing, and now show where they drop.

Umbrinoth in Barrow Deeps:

- Felclaw Gauntlets, rank 1 for Enhancement Tank.
- Drape of the Black March, rank 1 for Destruction.
- Destructive Bindings, rank 1 for Feral, Assassination, and Enhancement.
- Doomseer Breastplate, rank 2 for Holy paladin.
- Dreadbound Sabatons, rank 1 for Protection paladin and Shockadin.
- Right Tusk of Umbrinoth, rank 2 for Beast Mastery and Marksmanship, and Left Tusk of Umbrinoth.
- Hood of Fractured Halls is new and is rank 2 for Feral.

In Hyjal Summit, Wild God's Favor drops from Valdrus Blackthorne and is rank 5 for Fury. Chaps of Faded Reverie come from the Dreambound Cache and are rank 1 for Restoration shaman.

### Dungeon & Raid quests

**Who:** Every class, both factions.

**What you see now:** The Dungeon quest filter is now **Dungeon & Raid quest**, and the play style is **Dungeon & Raid Enjoyer**. Your saved choices stay. Quel'Shalla, the Perfect Darkness from The Darkened Glaive now counts as a raid quest. 38 more quest rewards count because a step of their chain goes into a dungeon or raid, including Seal of Wrynn, Brutal Hauberk, Wolfsbane, and Rage of the Storm. No Dungeons! hides the same quests.

### The nearest spot, and Remove from map

**Who:** Every class, both factions.

**What you see now:** When a hunt has several spots, GearQuest picks the nearest one across zones. In Thunder Bluff you get the Mulgore camp. This also works in caves, and inside a dungeon or raid it measures from the entrance. The (i) list of spots is sorted nearest first.

After **Show on map**, the button reads **Remove from map**. Click it to remove the pin and the guide arrow.

### The score on the hunt page

**Who:** Every class.

**What you see now:** A **Score:** box beside **Rank #N** above the item name shows the hunt score for that piece. For hunters and casters, a worn one-hander that has dropped off your list is now counted together with its partner, so the upgrade shown is realistic.

### v1.6.1

Use, chance on hit, and when-struck effects are scored from the effects sheet. Spell hit is its own weight. Survival starts with every weapon hand on. A reputation change no longer freezes the client.

### v1.6.0

Ukrainian is in the language menu, and hunt names that were still English are translated in every language. Restoration druid at 60 uses Ben's healing weights. New Barrow Deeps and Hyjal Summit pieces are on the level 60 lists. Horde can hunt the Watchers rings. A custom spec can pick a Pawn scale or paste a Pawn string.

### v1.5.9

Level 60 scores from its own stat weights. Priest 60 lists follow Suibee's suggestions. Each spec keeps its own tier and dungeon-set version. GearQuest tooltip rows wrap.

### v1.5.8

Hovering a plain name with " of " and no random roll no longer hides later GearQuest tooltip lines. A token tier hunt names the crafted copy. The hunt row number matches the rank list.

### v1.5.7

Sageblade, The Persuader, and Quel'Serrar are on the lists they belong on. Hammer of the Fallen Thane is paladin only. Rank-titled dungeon drops stay on both factions when both can loot them. The rank on a hunt, the (i) list, and the item tooltip are the same unfiltered place. Holy priest healing is 0.85, spirit 0.73, and stamina 0.45. All nine classes were scored again.

### v1.5.6

Seventy Hyjal Summit and Barrow Deeps drops are on the level 60 lists, each with its boss and a pin at the entrance. Live tooltips replaced more than 600 old stat rows. Lookup scores match the rank beside them. The 72 Classic tier 0.5 copies are gone, and Deliana and Mokvar sell the Forever pieces again. Engineering goggles start at the level their skill can be reached. Hunters have at least ten off-hand weapons from level 20. Survival strength is 0.2. The custom spec spinner closes when the list is ready. Hakkari Urn rewards show from level 46.

### v1.5.5

The lag spikes from v1.5.4 are gone: the score other players see is the number your score bar already shows, and it is worked out again only when it is old, never in combat. Your GearQuest Score is the first row in the character window's stats pane, and it shows at the character's feet when you inspect a player who has GearQuest. The player tooltip reads out of 100. Another player's spec is shown in your language, and a custom spec reads as Custom-Marksmanship. Dreamer is on The GearQuest Community list. Hunt lists and scores were the same as v1.5.4.

### v1.5.4

GearQuest put a score on other players' tooltips: hovering a player who has GearQuest showed their score bar number and the spec they play, asked over a hidden addon channel, with no gear inspect and nothing in chat. The item tooltip rank became the rank at your own level, and a piece with no rank there reads **Last ranked at level 43**. Feral idols scored their effects, so Idol of Ferocity is cat rank 1 at 60 and Idol of the Ursine Twins is bear rank 1. Protection warrior crit dropped to 7.5 per percent. Slot headings such as **Wrist (6/35)** count the rows you see. Six Timbermaw pieces are on Alliance lists, and GearQuest chat messages are off by default.

### v1.5.3

Eskhandar's Pelt drops from Chillhowl in Barrow Deeps and is a hunt again, rank 1 or 2 at 60 for most melee specs, and the score bar and tooltip agree on it. Eskhandar's Left Claw (Bandalar, Summit Guardian) and Right Claw (Sylvestris Dusksong) drop in Hyjal Summit and are back on rogue and Fury warrior lists. Cleansed Vilebranch Medallion lists its seven Saving Sharpbeak steps, is a dungeon quest, and pins Gryphon Master Talonaxe. All nine classes were scored again.

### v1.5.2

One **Filter** window replaces the Filter, Stats, and Play style buttons, and nothing changes until you press **Apply filters**. Basic filters show one source's boxes at a time, with an on/total count, an **Only** button on hover, and one **All** box per list. Every stat can have a **cap**: once your Character Stats panel reaches it, hunts with that stat hide, and they come back when you drop below. The play styles are one row of cards you move with the arrows or the mouse wheel. Hunt lists and scores were the same as v1.5.1.

### v1.5.1

A hotfix for v1.5.0. Shields and held items no longer count as weapons, so Protection warrior and the other shield specs have full Weapons lists again, about 30 at level 47. A custom spec scores a worn piece and every tooltip with its own weights, and the tooltip names it as your selected spec. The 240 rank-titled Premier epic armor pieces are seal upgrades on the Vendor filter under Honor (PvP): buy the blue Premier piece and that slot's Premier Emboldened Seal from Lady Palanseer in Orgrimmar or Captain Dirgehammer in Stormwind, then right-click the seal. All nine classes were scored again.

### v1.5.0

Built from your Discord reports between 10 and 16 December. 1,061 random-enchant greens are scored on the best suffix they can roll, including Forever-only rolls such as Ebon Scimitar of Magic. A (2) or (6) set line and a short proc no longer count as stats on one piece, so Stalwart Helm is Shockadin rank 1 from 56 and Sang'thraze the Deflector left the top of the Protection lists. Both copies of a dungeon-set piece are listed when their stats differ. Shapeshifting Sentinel's Strides and Furs of the Earthen Ring are Horde only, and Redemption is back for Restoration shaman. The item tooltip names your own spec and gives the rank at another level. Resistances count per school, spell piercing is scored, and a worn piece is scored on the same lines as the hunt list. Custom specs got Expertise and Spell piercing boxes and a fuller Pawn import. Alts keep their own hunts, quest turn-ins no longer freeze, and the Boss drop and trash menus have Dungeons and Raids headings.

### v1.4.9

Onyxia's Lair, Hyjal Summit, and Barrow Deeps opened, and 718 pieces joined the level-60 lists for all nine classes: the raid bosses and trash, the nine Tier 1 sets with their tokens and quests, the crafted tier from Aisarra Nightmeadow, Taldramir and Bough of the World Tree, the sixteen Watchers signets from Nelanna Keeneye, and the Premier PvP weapons from Sergeant Thunderhorn and Captain O'Neal. The raids are checkboxes on the Boss drop and trash filters. Pieces the new client brought back, such as Boots of Ferocity, Idol of Rejuvenation, and the epic Feralheart and Virtuous copies, are hunts again. All 26 level-60 guide pages were read again for Season 1. The new names are translated, and the worn-piece tooltip shows Not ranked for your class only once.

### v1.4.8

Simulation keeps Rank #1 BiS acquired and drops Recommended. A slot header narrowed by a filter reads Chest (6/20). Focus Zone keeps crafts. Clicking a tracked hunt opens its slot. Hide character panel list stops the paper-doll list. The three December raids showed as Coming soon. A secret tooltip line no longer errors. Essene's Hope is Alliance only, the Tremors of the Earth rewards follow each faction's chain, Sul'thraze the Lasher is a hunt again, and Stormshroud Pants and Armor name their recipes. A filtered hand keeps its other weapon types, and hunts with a stored source no longer show as Unsourced.

### v1.4.7

Stats sits beside Filter and hides hunts by the stats they have. The equipped compare tooltip names the worn piece and its rank. Both rings and both trinkets can read 100. At 60 the dungeon filters named the three raids that were dated 9 December. Gill's Gills, Tidebound Dagger, Cloudkeeper Legplates, the chromatic quest rewards, and Titanic Leggings came back. Crafts that need Malleable Essence of Nature left the lists. Retribution no longer lists a shield. Pristine Scorpid Leggings, Devilsaur Gauntlets, Stormshroud Gloves and Shoulders, Gloves of Spell Mastery, Wit's Edge, Crownroar Chestplate, and the Alcaz Prison trash name their real sources. The minimap icon sits in the addon compartment. Ehmantel is on the donators list.

### v1.4.6

Raids that are not open left the hunts, including pieces that had been filed as outdoor drops. Stillwind String is gone. Premier Dragonhide Helm is druid only. Vindicator's Belt is paladin only. Rune of Duty, Relentless Raider's Seal, and Darkspear Voodoo Seal are labeled (PvP). Champion's Girdle of the Falcon is not. New at this level means the piece just entered the hunts on screen.

### v1.4.5

Pix Xizzix prices his gear in Tarnished Undermine Real, and hovering the coin shows that currency. The lookup (i) tooltip is one heading per spec and faction. Bloodmaster's Ring, Bloodsport Band, and Ogre Horn Ring are Horde, from Clugfist. Black Mageweave Shoulders pin Daryl Stack, Meilosh, and Timothy Worthington. Maw of Min'loth pins the Drowned City entrance. Rune of Perfection asks for your own battleground faction. Crimson Silk Vest and Pantaloons use the green Forever stats. Jerome is on the donators list.

### v1.4.4

Test gear and Rune Broker relics stay off the hunts. Unconfirmed pieces such as Felstriker are Unsourced again. The hunt tooltip no longer stacks Auctionator prices. A bind-on-equip hunt shows the auction price after a full scan. A drawback is labeled Drawback. Tooltip settings keep their checks. Tracked hunts stay tracked. Dungeon upgrade sets name the right quest and the right armor, and stay level 60. The level 60 guide pages were refreshed. Dawn Armor drops from Gordok Ogre-Mage. Don Julio's Band uses your faction's quartermaster. The Gnomeregan rewards start with Mekkatorque or Nogg. Fallen Guard's Pendant is Alliance. Shift on a secret tooltip no longer errors. Bugri is a top donator.

### v1.4.3

Play style sits beside Filter. A custom spec can import its weights from Pawn. Ranged attack power counts for hunters and for nobody else. The compare tooltip repeats the rank of the piece you are wearing. Monstrous War Axe ranks each client suffix, including of Agility. Premier Plate, Beasthide, Chainmail, Dreadweave, Lunarhide, and Dreamhide are bought from Sergeant Major Clate or First Sergeant Hola'mahi. The classic rare rank sets and the thirteen Silithus badge rewards stay off the lists. Marbled Buckler is both factions. Clobrok's Block Rock and Jom-jom's Gabbar are Horde. Skyfury Gauntlets are shaman only. Timbermaw Tunic and Swift Flight Bracers name the mob that drops the pattern. A Better Ingredient marks Forest's Embrace, Grizzled Pelt, and Moonshadow Stave obtained together. Garrett is a top donator.

### v1.4.2

Black Dragonscale Helm drops as a pattern from Blackhand Assassin in Blackrock Spire. Living Crown drops as a pattern from Warpwood Treant in Dire Maul. Cat and bear price Increased Feral Combat. The score bar stays on the gear you are wearing. Opening the world map no longer errors. Ice Barbed Spear, Bloodseeker, and Wand of Biting Cold are the Alterac weapon choice at 58. A crafted hunt names the seller of the recipe.

### v1.4.1

Raids that are not open leave the hunts, including the Scarlet Enclave sets. Only Guide Gear numbers the page for your faction. Greater Friend of the Library rewards show from level 50. A worn random enchant compares to the listed jackpot, and the (i) list keeps the roll you are wearing. Vanquisher's Sword is on both factions. Bag changes hitch less. Goadah and Shengjie are on the credits.

### v1.4.0

Level 60 stays on GearQuest's score. A Wowhead page piece is labeled (Guide), and Only Guide Gear, which starts off, shows just that page. Season 1 epic PvP that vendors do not sell yet is off the hunts. The Premier pieces stay. A green arrow stays off gear your class cannot wear. Hunter weapon enchants recommend agility for Beast Mastery and Marksmanship. **Filcher's Cowl**, **Wyvern Heart Band**, **Skin-Flayed Footguards**, **Brinebelly Leggings**, and **Rocket Pilot Gloves** were corrected.

### v1.3.9

Every class was scored again. An Equip percent is that percent, and hit was halved on every spec so 1% hit sits near 1% crit. Ranged attack power is attack power. Hunter attack power is 0.45 at levels 1–9, 0.4 for Beast Mastery, 0.38 for Marksmanship, and 0.34 for Survival. Armor of the Fang stays Feral rank 1 at 18 and leaves at 21. Enhancement keeps the Fang chest through 24. Only Guide Gear includes weapons. Ashbringer and the four Atiesh staves stay off.

### v1.3.8

Only Guide Gear no longer rebuilds the hunt list once a second while you stand still. Turning a play style off gives that extra copy back over about 20 seconds. Closing the guide arrow still does the same. Hunts, ranks, scores, and pins are unchanged.

### v1.3.7

An Equip percent is scored as that percent, on every class and spec, including a custom spec. Chance on hit is a proc. A crit line for one spell is not your crit. Critical strike with spells is still crit. Only Guide Gear is a level-60 play style and starts off. Off, level 60 is the scored list, and a Wowhead Forever page piece is labeled (Guide). Raids that are not open stay off the hunt until 8 December 2026, including the Onyxia and Nefarian head rewards, Quel'Serrar, the green dragons, Lord Kazzak, Azuregos, the Silithus lords, and Ivus. Blackrock Spire stays. Orb of Soran'ruk and Staff of Soran'ruk show for Alliance and Horde. The Web of Magic lists its chain from Sergeant Yohwa. Crafting orders show the recipe and the Auctionator material price. Recommended enchantment wraps onto its own lines. Guiggiani is a top donator.

### v1.3.6

Level 60 guide pages were the hunt for specs with a Wowhead Forever page. Stamina, armor, intellect, spirit, and mana use the sheet number while you level. Removing a hunt hides the row and leaves the rank and the score. Plans: Lionheart Helm drops from Ferra in Dire Maul. Krol'dok Stronghold and Shaper's Terrace have entrance pins. In Dreams starts with Tirion Fordring. Top donators are listed under Donations.

### v1.3.4

A piece stays while it still scores at least a quarter of the best in that slot, and inside the top 30 once you are past its item level. Weapons stay capped at 30. **Heavy Woolen Pants** stay on Affliction through 24 Alliance and 25 Horde. A one-faction zone does not hide a hunt the other faction can get. **Orb of Soran'ruk** is both factions. Right-click a hunt for Track, Add order, Copy name, and Show on map. Thanks **nohemeier**, **cope7736**, and **ja.he**.

### v1.3.3

Level **60** specs with a Wowhead Forever Best in Slot page follow that list, marked **(Guide)**. Dungeon-set upgrades are the level **60** quest chain from **An Earnest Proposition** through **Saving the Best for Last**, pinned on **Deliana** or **Mokvar**. Pattern drops name the creature, including the dragonscale pieces, **Robe of the Archmage**, and the Stormcloth set. **Ancient Giant's Gaze**, **Shadow Scalper**, **Cannibal's Cleaver**, and **Reforged Atal'ai Spear** are new hunts with no pin. **Ward of the Dead** is gone. Lookup can be searched again without leaving the tab. A crafting order that is already on the list says so.

### v1.3.2

Account crafting orders are saved on the account. Collapse and Filter sit above the tabs, and a source header shows a star when a box under it is off. The parchment reward name is white, with the rarity color on the icon border. Holy, Protection, and Retribution price generic spell power and holy spell power the same. **Pauldrons of Vindication** are Alliance only. **Swiftrunner Cape**, **Deadliest Catch**, **Mark of the Pack Leader**, and the **Pioneer Tunic** pin were corrected. The minimap button comes back after login when it is not hidden. The Tooltips window can show when GearQuest is not scoring an item. Boss drops were checked against the Forever dungeon journal.

### v1.3.1

The log header reads **GearQuest Forever v1.3.1**. The **Hunts per gear slot** name is no longer painted on the bar. Hunt ranks are unchanged. **`/reload`** after updating.

### Hunts per gear slot

**Who:** Every class and spec, levels **1–60**, Alliance and Horde, including while you simulate. Mage, warlock, and priest still have no **Armor types** button, so their bar is the full width.

**What you see:** An (i) sits at the left of the slider, the same icon as the slot headers. The number stays on the right, and the slider fills the space between. Hovering the (i), or the slider, says **Hunts per gear slot** and that the list updates when you let go. Rank 1, 2, and 3 stay the best in the slot. The words are not painted on the bar, so a long translation is not cut off. **Armor types** is unchanged.

### v1.3.0

**GearQuest Forever v1.3.0** — **Armor types** beside the hunts bar (cloth classes keep the full bar). World-drop lines are a short list, at most ten a slot. The Tooltips example is **Elder Crag Coyote** with **Icemail Jerkin**, **Blackforge Cowl**, and **Blackforge Bracers**.

### v1.2.9

**GearQuest Forever v1.2.9** — Unit-gear world drops are scored off the hover frame. Hold **Shift** to see the lines. Hunt lists are unchanged.

### v1.2.8

**GearQuest Forever v1.2.8** — NPC tooltips stay cheap until Shift. The Tooltips window wheel scrolls again. The spec hover shows raw sheet weights. Druid Bear hit **0.88**, crit **0.58**, stamina **0.72**. Shaman Enhancement agility **0.6**. Enhancement Tank strength **1.0**.

### v1.2.7

**GearQuest Forever v1.2.7** — **v1.2.5 → v1.2.6** log-open hotfix shipped on CurseForge (`GQ.Log.GQ.Log.*` typos in `Log.lua`); CI guards the doubled prefix. Same hunts as **v1.2.6** if you already patched manually.

### v1.2.5

**GearQuest Forever v1.2.5** — Footer **Tooltips** window; unit tooltip settings; world-drop **%** data; opposite-faction NPC guard; hunter **Dual Wield (20+)** rescoring. **Do not stay on v1.2.5** — the log will not open until **v1.2.6+**.

### v1.2.4

**GearQuest Forever v1.2.4** — **Catalog.lua** lazy-loads hunt rows per query; same hunts, ranks, and saved ids. First install needs a full restart (not `/reload` alone). Thanks **kaeldrin-gh**.

### v1.2.3

**GearQuest Forever v1.2.3** — Unit BiS lines need **Shift**; grey hint when upgrades exist. Hunts unchanged.

### v1.2.2

**GearQuest Forever v1.2.2** — Other-spec tooltip ranks, **No crafted BoP!**, craft recipes, Lookup **(i)**, removed absent raids and client-missing hunts, **Krol'dok**, pins and unit-tip performance, gamepad and font fixes.

### v1.2.1

**GearQuest Forever v1.2.1** — Roughly half the memory of v1.2.0; one faction unpacked; **Item Stats** addon split; compact staging.

### v1.2.0

**GearQuest Forever v1.2.0** — Track / untrack boxes, **Get it now** profession wear, scoring and hunt fixes, new Forever pieces.

### v1.1.9

**GearQuest Forever v1.1.9** — Dungeon unit-tooltip error hotfix; knight pulse on first open.

### v1.1.8

**GearQuest Forever v1.1.8** — Unit tips show real upgrades only; **Disengagement Ring** on vendors.

### v1.1.7

**GearQuest Forever v1.1.7** — GearQuest score on tooltips, tooltip rescore, quest chains, unit BiS lines.

### v1.1.6

**GearQuest Forever v1.1.6** — Worn gear scoring on the bar; Twisted Evils greens; ding weapon warm.

### v1.1.5

**GearQuest Forever v1.1.5** — Craft and drop sourcing refresh; vendor hunts; Donations page.

### v1.1.4

**GearQuest Forever v1.1.4** — Translated knight guide; TomTom pins; 37 new hunts.

### v1.1.3

**GearQuest Forever v1.1.3** — Custom spec scoring; caster one-hand pairs; Brutal mail chain.

### v1.1.2

**GearQuest Forever v1.1.2** — Quest chain filters; localized parchment; **No Zephras!**; hide lower ranks and map pins.

### v1.1.1

**GearQuest Forever v1.1.1** — Languages addon; fury off-hand weapons; Lookup layout.

### v1.1.0

**GearQuest Forever v1.1.0** — **Their Cities**; 196 hunts; dungeon quest filter.

### v1.0.9

**GearQuest Forever v1.0.9** — Hunt source icons; client-first hovers.

### v1.0.8

**GearQuest Forever v1.0.8** — Two-line hunts; full parchment names; hunter dual-wield ranks.

### v1.0.7

**GearQuest Forever v1.0.7** — Discord invite update on Community page.

### v1.0.6

**GearQuest Forever v1.0.6** — Class icons in the AddOn list.

### v1.0.5

**GearQuest Forever v1.0.5** — Hunts-per-slot layout; knight speaker UI.

### v1.0.4

**GearQuest Forever v1.0.4** — Hunts-per-slot slider 3–10; 12-page knight intro.

### v1.0.3

**GearQuest Forever v1.0.3** — Rarity-colored rewards; flyout select all; dungeon entry line.

### v1.0.2

**GearQuest Forever v1.0.2** — Gamepad log navigation and filter focus.

### v1.0.1

**GearQuest Forever v1.0.1** — Optional recommended enchantment line; controller log.

### v1.0.0

**GearQuest Forever v1.0.0** — First release-channel build; GearQuest Index score bar.

### v0.6.1-beta

The window title reads **GearQuest Forever v0.6.1-beta**. Paladin and warrior levels 1–9 are scored per spec for both factions. Alliance Retribution hunts **Northshire Hammer**, **Empyrean Greatsword**, and **Ironforge Greathammer**. Horde Arms hunts **Rusty Cutlass**, **Goblin Smasher**, and **Riptear's Cleaver**. Turning the guide off frees the memory it used. **Recommended** follows the filters. **Dun Garok Rifle** and the Stormpike pieces are Horde only. **Friend of the Library** is both factions. **Ashbringer**, **Sulfuras**, and **Nature's Whisper** are on the lists. A priest, a mage, a warlock, and a balance or restoration druid start with two-hand and main hand both on. Hunters have Bow, Gun, and Crossbow on the Ranged header.

### v0.6.0-beta

You can make your own spec weights from **+ custom stat weights**. **Save and score items!** rebuilds that list, and the spinner stays on the GearQuest window. **Focus Zone** keeps hunts in the zone you are standing in. **Stormrider's Leather Pants** scores the damage-and-healing line as healing and damage. The window title reads **GearQuest Forever v0.6.0-beta**.

### v0.5.8-beta

**General → Window size** runs from 100% to 150%. A reputation vendor says the standing this character has. **Ratchet Wristwraps** says **Your standing is Neutral.** Auctionator prices sit under a hunt hover when that addon is on. Eight starter drops are green, including **Wispy Cloak** at 5 and **Ratty Old Belt** from Narg the Taskmaster. **The GearQuest Community** lists Thrayne. The window title reads **GearQuest Forever v0.5.8-beta**.

### v0.5.7-beta

The log has a **Lookup** tab. Quest text uses your character's name. **Wildhunter Cloak** no longer prints the code from the quest page. A piece you already have leaves the hunt list on that character only. **Hammerbone** on a druid does not hide it on a paladin. Protection and Shockadin score weapon speed at -2. **Manageable Dungeons** replaces Don't look back. A bind-on-equip craft stays under **Get it now**. Vendor prices use coin icons. 222 rare tooltips were checked against Wowhead Forever. **Rot-Covered Harpoon** and **Scoutmaster's Eyepatch** are uncommon. The minimap button sits on the rim. The window title reads **GearQuest Forever v0.5.7-beta**.

### v0.5.6-beta

Paladins have a fourth spec, **Shockadin**. Holy, Shockadin, Elemental, and Restoration hunt a two-hander and a one-hander together. Rogues can hunt one-hand axes. **Axe of the Deep Woods** is the Horde Combat main hand from 52 through 59. **Coldflame Saber** and **Blade of Silverlaine** match the Forever page. Ten new Forever pieces are on the lists, including **Firebird Leggings** at 43 and **Stone Keeper Spire** at 44. The Desolace centaur weapons require 35. The window title reads **GearQuest Forever v0.5.6-beta**.

### v0.5.5-beta

A vendor hunt names the person standing at the pin. **Dirty Leather Bracers** in Mulgore says **Bought from Varia Hardhide.** **Manageable Quests** hides a quest reward until the level you are viewing is 4 under that item's level. **Clergy Ring** can show from 18. The wait stops at 60. Leveling up, changing zone, and opening a cold log are spread across frames. The GearQuest index stays 0 to 100 at level 60. The window title reads **GearQuest Forever v0.5.5-beta**.


### v0.5.4-beta

Weapons have one filter: two-hand and one-hand, then the types in the current band. Rank numbers stay the real ones, and the (i) list stops at 30. Hunters can dual wield. Shamans cannot. **Invisible Dagger** and placeholder items are gone. The six camp leather chests and pants are bought from Pawani and Daniel Stitchsong. The score bar does not move when you filter weapons. **General → Hide chat messages** silences chat and leaves the log. A vendor only one faction sells stays off the other list. Protection paladin armor, spell power, and mana per 5 were rescored, and level 60 kept the leveling stamina and mana multipliers. The window title reads **GearQuest Forever v0.5.4-beta**.

### v0.5.3-beta

The hunt list shows an icon and a faded grey **#N** on every row, including **#4** and later. **Leafre's Ring** shows **#1** when that tooltip says it is first. A quest reward says **This quest can be picked up at level N.** **Windstorm Hammer** and **Dancing Flame** say 36. **Ragefire Wand**, **Icefury Wand**, and **Nether Force Wand** say 40. **Heart of Disruption** says 30. **- Recommended** skips an empty slot unless that piece's raw score beats the best upgrade in a slot that already has gear. On a level 11 Retribution paladin, **Hammerbone** is the hunt over **Talbar Mantle**. Hovering bags scores a slot once and does not load every other piece. **Armor of the Fang** is +3 Strength, +3 Intellect, and +10 Spirit. Beast Mastery and Marksmanship hunt the other Fang pieces from about 18 to 24. Survival and Feral keep the chest only through 21. Enhancement keeps it through 27. **Medal of Courage** requires 35. The five Zandalar wraps and robes require 58. The level 60 dungeon sets still require 60. The window title reads **GearQuest Forever v0.5.3-beta**.

### v0.5.2-beta

The log header shows a GearQuest Index Score bar while you are not simulating. Up to three rank #1 hunts are marked Recommended. Notables are gone. Heart of Disruption is the right faction, at level 30, pinned on the quest that starts the chain. The leather helms are boss drops. The guide samples your position every 5 seconds. The window title reads **GearQuest Forever v0.5.2-beta**.

### v0.5.1-beta

The hunt list marks **- Rank #1 BiS acquired** when you already have that slot's best piece, and **- Recommended** on the biggest rank #1 upgrade from what you are wearing. Rank lists count only hunts this character can get. The window title reads **GearQuest Forever v0.5.1-beta**.

Menethil Harbor, Southshore, and Auberdine are one Alliance ship. Stormwind Harbor and Auberdine are another. Steamwheedle Port and Powderfuse Port are one ship for both factions. Alliance skycutters run Valanaar to Dalaran. Horde zeppelins run Valanaar to Skywatcher Plateau. **Coldspire Staff** drops from Rath'Mael in the Ruins of Lordaeron and requires 19. Credits lists Click.

### v0.5.0-beta

Hover any piece of gear and the tooltip says **Rank #N for your level** and a GearQuest index from −100 to +100, with a green or red arrow against what you are wearing. **General → GearQuest score on tooltips** is on by default. The dungeon upgrade sets require 60, and the pin is An Earnest Proposition. Closing the world map with a gamepad no longer locks jump or talking to NPCs. The window title reads **GearQuest Forever v0.5.0-beta**.

### v0.4.2-beta

A tracked hunt can point the way. The arrow sits above the tracker, and dragging it moves the tracker. On another continent it aims at the boat or zeppelin and names the dock. `/reload` keeps the guided hunt. World-map pins use a different icon per source, including the sunset for a world drop. Through level 15 a generic world drop is pinned on a published mob: Kobold Vermin, Mottled Boar, Harvest Watcher, or Plainstrider. **Track** pulses gold the first time you can click it.

### v0.4.1-beta

Play style is five cards: **No Dungeons!**, **Dungeon Enjoyer**, **Get it now!**, **Don't look back**, and **Buy it**. The two dungeon cards turn each other off. The other three can be on with either. The green arrow stays on the real best pieces when a filter hides them, and on every hunt still showing. **Track** still toasts when you loot a hunt the list is hiding. A crafted hunt lists its materials. **Totemic Leather Hood** (Leatherworking 100) names Medium Leather, Cured Medium Hide, Pristine Leather, Fine Thread, and Sulfuric Acid. The skill line is green when you meet the recipe and red when you are short. **Dress Shoes** have no recipe. Reset on the Simulator returns the list to your character.

### v0.4.0-beta

**Play style** opened with **No Dungeons!** and **Get it now!**, and both could be on. The filter gained a profession list, a boss-drop dungeon list, and a separate trash list. The parchment shows **Rank #N** from the real slot rank. A crafted hunt states the recipe skill just before Source. **Windstorm Hammer** and **Dancing Flame** require **36**. **Ragefire Wand**, **Icefury Wand**, and **Nether Force Wand** require **40**. **Faded Hakkari Cloak** and **Tattered Hakkari Cape** require **58**. **Drakefire Amulet** requires **60**.

### v0.3.6-beta

Every class was scored again from the current Wowhead Forever tooltip. A reward that is new in Forever has a burnt mark beside the icon. Malignant Root and White Obsidian Wand have it. Blackened Defias Leggings does not. Holy paladin prefers healing mail and plate over cloth. Beast Mastery and Marksmanship no longer hunt Armor of the Fang. Survival and Feral keep Embrace of the Viper through 23. A gamepad no longer opens Blizzard's restrictions dialog on login.

### v0.3.5-beta

You can hold your hunts when you ding with **Enable Level Up On Demand**, then press **Level up!** when you are ready. **Apply filter** commits the source boxes at once. The simulator marks your faction and spec with a gold rim. The character panel's upgrade bar closes when you click outside it. **Goblin Hammer** is a Deadmines boss drop. A weapon whose tooltip says **Main Hand** is no longer an off-hand hunt. **Serrated Raptor Claw** is Horde only.


### v0.3.4-beta

Hunter ranged is bows, guns, and crossbows, ranked on the weapon's damage. Thrown weapons are not hunter hunts. Beast Mastery Horde at 22 is Alliance Outrunner Bow, Double-barreled Shotgun, and Naga Heartpiercer. At 26 it is Concealed Hand Crossbow, Dun Garok Rifle, and Outrider's Bow. Embrace of the Viper pins the Wailing Caverns entrance in the Barrens. Deadmines, Scarlet Monastery, Gnomeregan, Razorfen Kraul, Stratholme, Blackwing Lair, and Lord Kazzak have entrance pins. Simulation mode is yellow. Reset stays grey until you simulate. Hide upgrade arrows is on the Hunts page. GearQuest Commands is a settings page. Sharing a map pin no longer opens the Blizzard clipboard warning.

### v0.3.3-beta

Hunts with no known source are **Unsourced**, with no map pin. Dungeon bosses the tooltip already named are boss drops, pinned at the entrance, including Worgpelt Leggings in Shadowfang Keep. White Obsidian Wand, Unbreakable Golem Grips, Horseman's Unyielding Shroud, and Molok's Masher are hunts. Erudite's Amulet and Scholarly Pendant are greens. Priest, mage, and warlock wands rank on wand damage. Rotmender's Raiment and Embrace of the Viper count their set bonuses. **Removed** sits beside Active and Completed. Profession has a box per craft.

### v0.3.2-beta

The zone line names the parent zone. A quest reward with no Requires Level opens at the quest's pickup level. Fallen Guard's Pendant, Arcane Infused Rod, Restorer's Fine Gloves, Arena Master, and Dog Whistle are hunts.

### v0.3.1-beta

Hovers use the current Wowhead Forever tooltip. Dungeon bosses are boss drops. Open-world rares are Rare NPC, with a pin. Camp recipes point at the profession hubs. An Alliance-only quest stays off Horde.

### v0.3.0-beta

Hunts that have a place to go now say where, and **Show on map** opens that spot. Track and Untrack are one button. **Coldflame Saber** drops from Baron Silverlaine in Shadowfang Keep.

### v0.2.20-beta

Class art behind the log and the simulator class rows. Priest, mage, and warlock wands count damage from level 10. Greater Magic Wand is 17.5 dps. Lookie's Spyglass drops from Cookie. A green "of the …" hunt completes only when the full name matches.

### v0.2.19-beta

Weapon hovers show spell power again, and a hunt uses the tooltip's required level instead of item level. **Fang of Magmatus** requires **13**. Alliance Holy and Discipline: **Staff of Westfall** is main hand rank **1** from level **14**. Fishing follows the Profession filter. A name that was only "Item" plus a number uses the real item name.


### v0.2.18-beta

GearQuest loads one class at a time, so it uses far less memory. Hovers that used to say **Not found in the client** now show the Wowhead Forever tooltip. A toast only fires for a top upgrade, the notable, or a hunt you are tracking at your current level. **Wyvern Heart Band** is finger rank 1 from level 29 through 37 for Arms, Fury, Retribution, Combat, Subtlety, Survival, and Feral, and through 47 for Assassination.

### v0.2.17-beta

Hover the spec name or icon to see how that spec is scored. Below 60, Enhancement shaman intellect counts at **1.2**. **Wolfsbane** is Horde Retribution main hand rank 1 from level 20 through 26.

### v0.2.16-beta

The window title reads **GearQuest Forever** plus the version. Gear you already have stays on **Completed** when a source filter is on. After `/gq wipe data`, jumping the simulator to a higher level marks the pieces you are wearing as completed again.

### v0.2.15-beta

Profession windows stay responsive. A piece you already carry or wear leaves **Active** and sits on **Completed**. Horde lists no longer show Alliance-only librams or Stormwind quests. **Snake Eye Kaleidoscope** is a neck hunt from level 17 while it stays in the top three.

### v0.2.14-beta

Settings can hide the minimap icon. Set pieces are marked **(Set piece)**. **Embrace of the Viper** is the Wailing Caverns hunt for hunter, rogue, Enhancement, and Feral in the high teens and twenties. **Defias Leather** is legs at 14–15 and boots at 15–16 for rogues. **Chain of the Scarlet Crusade** ranks on its own stats for Retribution, Arms, Fury, and Protection around the low 30s.

### v0.2.13-beta

An upgrade toasts once, the first time it lands in your bags or on your character.

### v0.2.12-beta

Worn gear shows beside a hunt tooltip. Bag clicks and the profession book work again. Completed opens without freezing. Dungeon hunts name the boss, including Witherfang, The Baron, Magmatus, and Plunder. A spec you pick stays on this character. Duty Bound Leggings and Remembrance Armor are Alliance only. Heat Resistant Mitts and Safety Boots are Horde only.

### v0.2.11-beta

The source filter hides World drop, Boss drop, Raid trash, Quest reward, Seasonal quest, Vendor, Profession, Container, and Special. Quest rewards and vendor gear use the source you can actually use. **Healing Done** counts for healers. Damage specs score **+Damage Done** as spell power. Completed is per character.

### v0.2.10-beta

Your talent tree picks the spec again after `/reload`. The log spec menu is for this session. Wowhead PvP stats were refreshed, and **Death Prophet Spine** is an Enhancement shaman hunt at 26.

### v0.2.9-beta

Crafted hunts name who sells the recipe. Horde buys from Durotar Supply and Logistics in The Barrens. Alliance buys from Azeroth Commerce Authority in Redridge Mountains.

### v0.2.8-beta

Mage **Battle Mage** is in the spec menu. **Coldflame Saber** is the mage main hand from level 21, using the Forever client tooltip. The imbue line reads **Use: Combine the Blade of Silverlaine and Imbue Blade.**

### v0.2.7-beta

Talking to a profession trainer no longer freezes the client. GearQuest does not scan trainers for new items.

### v0.2.6-beta

Hunt tooltips follow Wowhead Forever, including set layout and quality color. **Enhancement Tank** is a one-hand and shield hunt: stamina and armor first, then threat.

### v0.2.5-beta

Leveling hunts rank damage first, then stamina and armor, then mana. A random-enchant green is ranked on its best suffix, not the average roll. Warrior Protection does not score spell power. **Silvered Gauntlets** are the Protection hands notable.

### v0.2.4-beta

Random-enchant greens show the suffix on the item tooltip, not only in the hunt text.

### v0.2.3-beta

Repo-only follow-up. The in-game build matches v0.2.2-beta.

### v0.2.2-beta

Lists aim for three different names per slot. Totem, idol, and libram hunts score the effect on the tooltip. The simulator has a faction dropdown.

### v0.2.1-beta

**Mirror of Rath'mael** was the new Wowhead piece. The “ring slot eligible” toast no longer fires for Horde characters who have no ring hunts at level 9.

### v0.2.0-forever-beta

Warsong Gulch rune trinkets are hunts for both factions from level 20. Classic items Wowhead Forever does not have are dropped from the lists.

### v0.1.0-beta.6-forever

The log uses the profession-style window. Hunt names come from stored facts, so login no longer requests every item. Early hunts are scored per spec.

### v0.1.0-beta.5-forever

Same Horde notes as beta.4. The CurseForge upload no longer breaks on changelog punctuation.

### v0.1.0-beta.4-forever

Horde phase-4 quest and crafted pieces compete on the generated lists.

### v0.1.0-beta.3-forever

CurseForge target is WoW Forever 1.60.1.

### v0.1.0-beta.2-forever

First zip that actually contained the addon.

### v0.1.0-beta.1-forever

First CurseForge beta, project **1698950**. Two-column log, Active and Completed, simulator capped at 60. The folder name is **GearQuestForever**, separate from TBC GearQuest. Lists are Classic-era, level 60, not TBC level 70.
