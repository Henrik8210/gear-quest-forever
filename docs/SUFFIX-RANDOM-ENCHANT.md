# Random enchant: two systems, one rule

WoW has **two** random-enchant systems. They are not interchangeable.

| System | DB table | Value source | Link field 7 |
|---|---|---|---|
| `ItemRandomProperties` | fixed tiers (hard-coded stat pairs) | **Positive** id |
| `ItemRandomSuffix` | `RandPropPoints[ilvl][quality][slot] × allocationPct` | **Negative** id |

The sign is deliberate and load-bearing. Field 7 in an item link uses the same sign as
the table id — no translation, no sign flip, no separate branch in the addon.

Across the generated data: ~9,897 positive ids, ~882 negative ids. Both ship in
`suffixId`.

---

## Addon rules (do not violate)

### 1. Match on `suffixId`, never on suffix name

A suffix name maps to many tiers. Examples:

| Name | tiers | consequence of name lookup |
|---|---|---|
| `of Healing` | 38 | wrong stat band |
| `of the Tiger` | 85 | Infiltrator Cap showed +29/+29 instead of +7/+8 |

Each tier has its own client id. Data ships `suffixId` + `suffixRange` per row.

### 2. Never compute stats for positive-id items

The old probe/RandPropPoints path computed values from ilvl. That produced:

- Shimmering Sash `6570` → computed **11** instead of tier `2032` (+11–13 / +4–5)
- Bandit Cinch `9775` → computed **8** instead of tier `2031` (+9–11 / +3–4)

**Delete computation paths.** The scaling formula is only ever correct for negative
ids, and even then a lookup is safer.

### 3. Negative `suffixId` is an identifier, not a failure marker

`of Concentration` on Spectral Necklace `12047` is `suffixId=-30`. That builds:

```
item:12047:0:0:0:0:0:-30:{ilvl}:0
```

The client renders the tooltip. Do **not** write a "negative-id family cannot be
resolved" fallback — it permanently downgrades every `of Concentration`, `of Power`,
and scaling-item roll to a text hint when a real client tooltip is available.

For negative ids, field 8 is the ilvl factor (`GetSuffixLinkLevel` → item level, required
level, or `minLevel` fallback).

### 4. Enrichment lookup is item-scoped only

When filling a missing `suffixId`, lookup by **item + suffix + level band** only.

Never cross-item or take the max id for a suffix name at a level — that caused Infiltrator
Cap `7413` to resolve to family max `753` instead of the correct item tier `690`.

### 5. Notable tables need the same fields as picks

Notables (`*Notable` tables) are separate rows from main picks. They must emit
`suffixId` and `suffixRange` on the **notable emit path**, not just the picks path.

Coverage after fix (six class files):

| | count |
|---|---|
| notable rows with a suffix | 8,458 |
| …with `suffixId` | 8,372 (**99%**) |
| …with `suffixRange` | 8,458 (**100%**) |

`BuildNotableEntry` passes `row.suffixId` / `row.suffixRange` into entries.
`BuildSuffixLookup` ingests both picks and notable tables.

---

## Runtime priority order

For any row carrying a random enchant:

1. **`suffixId` present** → build suffixed link via `MakeSuffixTargetLink`, let the
   client render the tooltip. Works for both signs. ~98% of suffixed picks, ~99% of
   notables.
2. **`suffixId` absent** (~1%) → show base item tooltip + print `suffixRange` as stat
   lines (`AppendSuffixRangeLines`). Never compute.
3. **Completion** → read field 7 from the owned item link; compare with `rolled >= entry.suffixId`.
   Same rule for positive and negative ids.

### Tooltips and async cache

Suffixed links need a client round trip before stats appear. Keep
`GET_ITEM_INFO_RECEIVED` retry (`TrackPendingItemTooltip`) for **all** suffixed rows,
not only the no-`suffixId` fallback — first hover can show base stats until the client
caches the link.

**Forever client:** `SetHyperlink("item:id:0:0:0:0:0:suffixId:0:0")` often paints the
**unsuffixed** base green (name + armor, no roll). `GetItemInfo` still returns ready.
After `SetTooltipItem`, `TooltipShowsEntrySuffix` checks that the tooltip title contains
the suffix (`of Nature's Wrath`). If it does not, `ShowSuffixFallbackTooltip` replaces
the tooltip: hunt display name + base lines + green `suffixRange` stats. This is the
path for **every class / spec / level**, not shaman-only.

Log list quality colors: prime `GetItemInfo` on list build and refresh on
`GET_ITEM_INFO_RECEIVED` so uncached items do not render white (quality 1 default).

---

## Data fields

| field | meaning |
|---|---|
| `suffix` | display name only (`"of Healing"`) — **not** an identifier |
| `suffixId` | client tier id; positive = Property, negative = Suffix |
| `suffixRange` | human-readable stat band for fallback tooltips and log hints |
| `suffixChance` | drop probability from Wowhead enchant tables. Shown so the player knows a jackpot BiS is slim (~9.5% for of Agility). Chance never hides the item from the top 3. |

Emit all four on suffixed pick rows **and** notable rows.

**Scoring:** `score.py` ranks the item on the jackpot (top of `suffixRange`), not the average of every suffix. A 9.5% +7 Agi roll that would be slot #1 is BiS #1. The chance column is information, not a rank penalty.

---

## Filling the suffix tables (v1.5.0)

`pipeline/data/items_random.json` holds one row per suffix an item can roll. An item with no rows scores on its base stats, never reaches a list, and is never scraped again. In v1.5.0 that was 1,061 items, including Abjurer's Cloak of Shadow Wrath (9938), which Phil reported as unscored.

1. `node scripts/scrape-classic-random-enchants.mjs --missing-only` reads the Wowhead Classic random-enchant table for the items that have no rows, one page at a time, 12 seconds apart (`GQ_SCRAPE_DELAY_MS`). A 403 stops the pass, and the cache keeps what was read.
2. `node scripts/convert-classic-random-to-pipeline.mjs --fill-missing` adds rows only for items that have none. It copies the rows of another item in the same random-property group first, then the item's own scrape, then a scraped group member.
3. Rescore every class, one at a time.

Do not run the converter without `--fill-missing`. The full rebuild writes the Classic tables over the rows that only Forever has, and those came from tooltips players posted in game:

| item | Forever-only roll |
|---|---|
| Ebon Scimitar `8196` | of Magic |
| Greater Scythe `15234`, Murphstar `1207` | of the Sorcerer |
| Duskwoven Gloves `10062` | of Shadow Wrath |
| Monstrous War Axe `1640` | all 17 client suffix rows, including of Agility +16-17 |

`StoredFacts.test_forever_suffix_rows_survive_a_rebuild` in `tests/pipeline/test_score.py` fails when one of them is gone. A new Forever-only roll is added by hand from a player's tooltip, gets a `hunt_revisions.json` row naming that player, and is added to that test.

Resistance suffixes are stored per school (`resFire`, `resNature`, `resFrost`, `resShadow`, `resArcane`). `build_random.py` maps `+N Fire Resistance` to `resFire`. There is no single `resist` key any more.

---

## Regression cases

| item | level | suffix | correct `suffixId` | wrong approaches |
|---|---|---|---|---|
| Shimmering Sash `6570` | 17 | of Healing | `2032` | computed 11; `2031` must not complete |
| Bandit Cinch `9775` | 14 | of Healing | `2031` | computed 8 |
| Infiltrator Cap `7413` | 28 | of the Tiger | `690` | family max 753 |
| Rigid Shoulders `15116` | 21 | of the Owl | `766` | notable missing id → hint-only tooltip |
| Spectral Necklace `12047` | 25 | of Concentration | `-30` | treating negative as unresolved |

Link field 7 for `6570` holy @17: **2031** must not complete, **2032** must.

---

## Verification

```powershell
node scripts/verify-generated-bis.mjs
python scripts/check_suffix_ids.py   # full id/value audit when bundle updates
```

Expect ≥95% `suffixId` coverage on suffixed pick rows; notable rows should be ~99%.
If notables still lack ids after import, the old generated files are still loaded.

After `/reload` in-game:

- Client applied the suffix → native tooltip (name includes `of …`, stats from the roll)
- Forever ignored the suffix link → fallback tooltip titled `Bandit Cloak of Nature's Wrath` with green `+3-4 Nature Spell Power` (from `suffixRange`)
- Notable without `suffixId` (rare) → same fallback using `suffixRange`
- Never computed stat values

---

## Code map

| file | role |
|---|---|
| `GearQuest/Data.lua` | `MakeSuffixTargetLink`, `EntrySuffixMatchesLink`, `BuildNotableEntry`, tooltip paths |
| `GearQuest/DataAdapter.lua` | `BuildSuffixLookup`, `EnrichEntrySuffix`, passes `suffixId` from generated rows. In a staged class file, `BuildSuffixLookup` reads `suffixRows` from the packed table, which covers both factions, so the lookup is the same as when both factions were expanded |
| `GearQuest/Log.lua` | list quality colors, tooltip hover |
| `GearQuest/Core.lua` | clears legacy `GearQuestDB.suffixLinks` cache on login |

See also [`CURSOR-NOTE-ROOT-CAUSE.md`](../pipeline/docs/CURSOR-NOTE-ROOT-CAUSE.md) for the original diagnosis.
