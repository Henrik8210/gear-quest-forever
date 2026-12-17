/**
 * Scrape Wowhead Classic random-enchant tables.
 * Cache: GearQuest/_generated/data/items_random.classic.json
 *
 * The default list is every item in generated picks with a suffix, plus one item
 * per random-property group that no row in pipeline/data/items_random.json covers.
 * Without the second half an item with no rows scores on its base stats, never
 * reaches a list, and is never scraped.
 *
 * A 403 stops the pass. The cache keeps what was read.
 *
 * Usage:
 *   node scripts/scrape-classic-random-enchants.mjs
 *   node scripts/scrape-classic-random-enchants.mjs --ids 9640,6570
 *   node scripts/scrape-classic-random-enchants.mjs --missing-only
 *   node scripts/scrape-classic-random-enchants.mjs --refresh
 * Then: node scripts/convert-classic-random-to-pipeline.mjs --fill-missing
 */
import fs from "fs";
import path from "path";
import { fileURLToPath } from "url";
import { parseRandomEnchantsFromHtml } from "./parse-wh-random-enchants.mjs";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const root = path.join(__dirname, "..");
const genDir = path.join(root, "GearQuest", "_generated");
const cachePath = path.join(genDir, "data", "items_random.classic.json");

const UA = "GearQuestForever-data/1.0";
const DELAY_MS = Number(process.env.GQ_SCRAPE_DELAY_MS || 12000);
const pipelineDir = path.join(root, "pipeline", "data");

function sleep(ms) {
  return new Promise((r) => setTimeout(r, ms));
}

class Blocked extends Error {}

async function fetchHtml(url) {
  const r = await fetch(url, { headers: { "User-Agent": UA } });
  if (r.status === 403) {
    throw new Blocked(`HTTP 403 for ${url}`);
  }
  if (!r.ok) {
    throw new Error(`HTTP ${r.status} for ${url}`);
  }
  return r.text();
}

function collectItemIdsFromGenerated() {
  const ids = new Set();
  for (const name of fs.readdirSync(genDir)) {
    if (!name.endsWith(".generated.lua")) continue;
    const text = fs.readFileSync(path.join(genDir, name), "utf8");
    // Pick rows (with rank) and notable rows (no rank) both carry suffix=
    for (const m of text.matchAll(/\{(\d+),"[^"]+",\d+,\d+,(?:\d+,)?[^}]*suffix="/g)) {
      ids.add(Number(m[1]));
    }
  }
  return [...ids].sort((a, b) => a - b);
}

function readJson(p) {
  return JSON.parse(fs.readFileSync(p, "utf8"));
}

// One item per random-property group that has no rows yet. Property tables
// belong to the group, so one page covers every item in it. A group whose
// member came back empty or without a Classic page tries the next member.
function collectMissingGroupReps(cache) {
  const items = readJson(path.join(pipelineDir, "items.json"));
  const sources = readJson(path.join(pipelineDir, "sources.json"));
  const rows = readJson(path.join(pipelineDir, "items_random.json"));
  const pool = new Set(readJson(path.join(pipelineDir, "classic_item_ids.json")).map(Number));
  const covered = new Set();
  for (const [id, it] of Object.entries(items)) {
    if (!it.randProp || it.randSuffix) continue;
    if (rows[id]?.length || cache[id]?.enchants?.length) covered.add(it.randProp);
  }
  const reps = new Map();
  const extra = [];
  for (const [id, it] of Object.entries(items)) {
    if (!it.randomEnchant || rows[id]?.length || cache[id]?.enchants?.length) continue;
    if (!pool.has(Number(id)) || !sources[id]?.obtainable) continue;
    const c = cache[id];
    if (c?.empty || c?.noClassicPage) continue;
    if (it.randProp && !it.randSuffix) {
      if (covered.has(it.randProp)) continue;
      const cur = reps.get(it.randProp);
      if (cur == null || Number(id) < cur) reps.set(it.randProp, Number(id));
    } else {
      extra.push(Number(id));
    }
  }
  return [...reps.values(), ...extra].sort((a, b) => a - b);
}

async function scrapeItem(id, era = "classic") {
  const urls = [
    `https://www.wowhead.com/${era}/item=${id}/random-enchants`,
    `https://www.wowhead.com/${era}/item=${id}?power`,
  ];
  let enchants = [];
  for (const url of urls) {
    const html = await fetchHtml(url);
    enchants = parseRandomEnchantsFromHtml(html);
    if (enchants.length > 0) break;
    await sleep(DELAY_MS);
  }
  if (enchants.length === 0) {
    return null;
  }
  const chanceSum = enchants.reduce((s, e) => s + e.chance, 0);
  return {
    itemId: id,
    era,
    scrapedAt: new Date().toISOString(),
    enchants,
    chanceSum: Math.round(chanceSum * 100) / 100,
  };
}

const args = process.argv.slice(2);
const refresh = args.includes("--refresh");
const retry403 = args.includes("--retry-403");
const reprobeEmpty = args.includes("--reprobe-empty");
const missingOnly = args.includes("--missing-only");
let idList = null;
const idsArg = args.find((a) => a.startsWith("--ids="));
if (idsArg) {
  idList = idsArg
    .slice(6)
    .split(",")
    .map((x) => Number(x.trim()))
    .filter(Boolean);
}

fs.mkdirSync(path.dirname(cachePath), { recursive: true });
let cache = {};
if (fs.existsSync(cachePath)) {
  cache = JSON.parse(fs.readFileSync(cachePath, "utf8"));
}

if (!idList) {
  const missing = collectMissingGroupReps(cache);
  console.log(`Groups and items with no suffix rows: ${missing.length}`);
  idList = missingOnly ? missing : [...new Set([...collectItemIdsFromGenerated(), ...missing])].sort((a, b) => a - b);
}
if (args.includes("--list")) {
  console.log(idList.join(","));
  process.exit(0);
}

console.log(`Items to scrape (Classic): ${idList.length}; cache has ${Object.keys(cache).length}`);

let ok = 0;
let skip = 0;
let fail = 0;

for (let i = 0; i < idList.length; i++) {
  const id = idList[i];
  const key = String(id);
  const force = refresh || (idsArg != null && idList.includes(id));
  if (!force && cache[key]?.enchants?.length) {
    skip++;
    continue;
  }
  if (!force && cache[key]?.empty && !reprobeEmpty) {
    skip++;
    continue;
  }
  if (!force && !retry403 && cache[key]?.failed403) {
    skip++;
    continue;
  }
  if (!force && cache[key]?.noClassicPage) {
    skip++;
    continue;
  }
  if (reprobeEmpty && cache[key]?.empty) {
    delete cache[key];
  }
  try {
    if ((i + 1) % 10 === 0 || i === 0) {
      console.log(`[${i + 1}/${idList.length}] item ${id}…`);
    }
    const row = await scrapeItem(id, "classic");
    if (row) {
      cache[key] = row;
      ok++;
    } else if (!cache[key]?.enchants?.length) {
      cache[key] = { itemId: id, era: "classic", enchants: [], empty: true, scrapedAt: new Date().toISOString() };
      skip++;
    } else {
      skip++;
    }
  } catch (e) {
    if (e instanceof Blocked) {
      fs.writeFileSync(cachePath, JSON.stringify(cache, null, 2));
      console.error(`${e.message} - stopping. ok=${ok} skip=${skip} fail=${fail}`);
      process.exit(2);
    }
    console.error(`FAIL ${id}:`, e.message);
    const msg = String(e.message);
    if (!cache[key]?.enchants?.length) {
      if (msg.includes("403")) {
        cache[key] = { itemId: id, failed403: true, scrapedAt: new Date().toISOString() };
      } else if (msg.includes("404")) {
        cache[key] = {
          itemId: id,
          era: "classic",
          noClassicPage: true,
          scrapedAt: new Date().toISOString(),
        };
      }
    }
    fail++;
  }
  if ((i + 1) % 25 === 0) {
    fs.writeFileSync(cachePath, JSON.stringify(cache, null, 2));
    console.log(`Progress ${i + 1}/${idList.length} (ok ${ok}, skip ${skip}, fail ${fail})`);
  }
  await sleep(DELAY_MS);
}

fs.writeFileSync(cachePath, JSON.stringify(cache, null, 2));
console.log(`Done. ok=${ok} skip=${skip} fail=${fail}`);
console.log(`Cache: ${cachePath}`);
