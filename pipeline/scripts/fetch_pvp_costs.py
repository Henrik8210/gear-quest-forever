"""Honor and battleground-mark prices for hunt descriptions.

The price is the Forever item page Quick Facts cost, the same numbers as the
sold-by list. It is not on the tooltip. One quartermaster page lists every
item that NPC sells. A vendor hunt that is not on those pages is read from
its own Forever item page. A gold-only cost is left alone.

  python pipeline/scripts/fetch_pvp_costs.py
"""
from __future__ import annotations

import gzip
import json
import re
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "pipeline" / "data"
CACHE_PATH = DATA / "forever_wowhead" / "pvp_cost_cache.json"
LUA_PATH = ROOT / "GearQuest" / "_generated" / "Data.HuntFacts.generated.lua"
UA = "GearQuestForever-data/1.0"
DELAY = 2.5
HONOR_CURRENCY = 1792
# Warsong Gulch, Arathi Basin, Alterac Valley, Darkspear Islands.
MARK_IDS = {20558, 20559, 20560, 274895}
# Seen on the Forever sold-by list for Premier Plate Helm, and not in the
# index under that name. The page is still fetched below with the others.
EXTRA_NPCS = {30885}

VENDOR_LINE = re.compile(r"^GQ\.Data\.vendorCost\[(\d+)\] = (\{.*\})$")
ICON_RE = re.compile(r"<icon[^>]*>([^<]+)</icon>")
TOKEN_RE = re.compile(r"\{(\d+),\s*\"([^\"]+)\"(?:,\s*(\d+))?\}")


def fetch(url: str) -> str:
    pauses = (20, 60, 120)
    for attempt in range(len(pauses) + 1):
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": UA,
                "Accept-Encoding": "gzip",
                "Accept": "text/html,application/xhtml+xml",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=45) as resp:
                raw = resp.read()
                if resp.headers.get("Content-Encoding") == "gzip":
                    raw = gzip.decompress(raw)
                time.sleep(DELAY)
                return raw.decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code in (403, 429) and attempt < len(pauses):
                pause = pauses[attempt]
                print(f"  HTTP {e.code} waiting {pause}s", flush=True)
                time.sleep(pause)
                continue
            if e.code == 404:
                time.sleep(DELAY)
                return ""
            raise
    return ""


def array_at(html: str, start: int):
    depth = 0
    in_str = False
    esc = False
    for i in range(start, min(len(html), start + 2_000_000)):
        ch = html[i]
        if in_str:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
            continue
        if ch == '"':
            in_str = True
        elif ch == "[":
            depth += 1
        elif ch == "]":
            depth -= 1
            if depth == 0:
                try:
                    return json.loads(html[start : i + 1])
                except json.JSONDecodeError:
                    return None
    return None


def listview(html: str, view_id: str) -> list[dict]:
    token = f"id: '{view_id}'"
    at = html.find(token)
    if at < 0:
        token = f'id: "{view_id}"'
        at = html.find(token)
    if at < 0:
        return []
    data_at = html.find("data:", at)
    if data_at < 0 or data_at - at > 1500:
        return []
    start = html.find("[", data_at)
    if start < 0 or start - data_at > 40:
        return []
    rows = array_at(html, start)
    if not isinstance(rows, list):
        return []
    return [row for row in rows if isinstance(row, dict)]


def load_cache() -> dict:
    if CACHE_PATH.exists():
        stored = json.loads(CACHE_PATH.read_text(encoding="utf-8"))
        if isinstance(stored, dict):
            stored.setdefault("npc", {})
            stored.setdefault("item", {})
            stored.setdefault("icon", {})
            return stored
    return {"npc": {}, "item": {}, "icon": {}}


def save_cache(cache: dict) -> None:
    CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp = CACHE_PATH.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")
    tmp.replace(CACHE_PATH)


def classify(cost) -> dict | None:
    """One Forever cost cell: [copper, [[currency, count]], [[item, count]]]."""
    if not isinstance(cost, list) or not cost:
        return None
    options = cost
    if options and isinstance(options[0], (int, float)):
        options = [options]
    honor = 0
    copper = 0
    marks: list[list[int]] = []
    seen: set[int] = set()
    for option in options:
        if not isinstance(option, list) or len(option) < 3:
            continue
        money = option[0] if isinstance(option[0], (int, float)) else 0
        groups = []
        for group in option[1:]:
            if isinstance(group, list):
                groups.append(group)
        got = False
        for group in groups:
            for pair in group:
                if not isinstance(pair, list) or len(pair) < 2:
                    continue
                try:
                    token_id = int(pair[0])
                    count = int(pair[1])
                except (TypeError, ValueError):
                    continue
                if count <= 0 or token_id in seen:
                    continue
                if token_id == HONOR_CURRENCY:
                    honor += count
                    seen.add(token_id)
                    got = True
                elif token_id in MARK_IDS:
                    marks.append([token_id, count])
                    seen.add(token_id)
                    got = True
        if got and money:
            copper = int(money)
    if honor <= 0 and not marks:
        return None
    row = {"honor": honor, "marks": marks}
    if copper > 0:
        row["copper"] = copper
    return row


def npc_ids(sources: dict) -> list[int]:
    found: set[int] = set(EXTRA_NPCS)
    cache_path = DATA / "forever_wowhead" / "pvp_vendor_cache.json"
    if cache_path.exists():
        stored = json.loads(cache_path.read_text(encoding="utf-8"))
        for row in (stored.get("xml") or {}).values():
            if not isinstance(row, dict):
                continue
            for seller in row.get("sellers") or []:
                if isinstance(seller, dict) and seller.get("id"):
                    found.add(int(seller["id"]))
    index_path = DATA / "forever_wowhead" / "index.json"
    if index_path.exists():
        index = json.loads(index_path.read_text(encoding="utf-8"))
        for row in index.get("items") or []:
            if not isinstance(row, dict) or not row.get("id"):
                continue
            src = sources.get(str(row["id"])) or {}
            text = src.get("instructions") or ""
            if "Honor Points" not in text and "Marks of Honor" not in text:
                continue
            for seller in row.get("sourcemore") or []:
                if isinstance(seller, dict) and seller.get("ti"):
                    found.add(int(seller["ti"]))
    return sorted(found)


def seal_upgrade_ids() -> set[int]:
    """The seal's price is written by apply_pvp_seal_upgrades.py. Leave those rows."""
    path = DATA / "pvp_seal_upgrades.json"
    if not path.exists():
        return set()
    return {int(k) for k in (json.loads(path.read_text(encoding="utf-8")).get("pairs") or {})}


def honor_vendor_ids(sources: dict) -> set[int]:
    ids = set()
    skip = seal_upgrade_ids()
    for key, src in sources.items():
        if not isinstance(src, dict) or int(key) in skip:
            continue
        if src.get("sourceType") != "vendor":
            continue
        text = src.get("instructions") or ""
        if "Honor Points" in text or "Marks of Honor" in text:
            ids.add(int(key))
    return ids


def absorb_npc(npc_id: int, cache: dict) -> None:
    key = str(npc_id)
    if key in cache["npc"]:
        return
    print(f"npc {npc_id}", flush=True)
    html = fetch(f"https://www.wowhead.com/forever/npc={npc_id}")
    priced = {}
    for row in listview(html, "sells"):
        item_id = row.get("id")
        parsed = classify(row.get("cost"))
        if not item_id or not parsed:
            continue
        priced[str(int(item_id))] = parsed
    cache["npc"][key] = priced
    save_cache(cache)
    print(f"  {len(priced)} honor costs", flush=True)


def absorb_item(item_id: int, cache: dict) -> None:
    key = str(item_id)
    if key in cache["item"]:
        return
    print(f"item {item_id}", flush=True)
    html = fetch(f"https://www.wowhead.com/forever/item={item_id}")
    parsed = None
    for row in listview(html, "sold-by"):
        parsed = classify(row.get("cost"))
        if parsed:
            break
    cache["item"][key] = parsed or {}
    save_cache(cache)


def icon_for(item_id: int, cache: dict) -> str:
    key = str(item_id)
    if key in cache["icon"]:
        return cache["icon"][key]
    print(f"icon {item_id}", flush=True)
    body = fetch(f"https://www.wowhead.com/forever/item={item_id}&xml")
    match = ICON_RE.search(body or "")
    icon = match.group(1).strip() if match else ""
    cache["icon"][key] = icon
    save_cache(cache)
    return icon


def merged_costs(cache: dict) -> dict[int, dict]:
    costs: dict[int, dict] = {}
    for priced in cache["npc"].values():
        if not isinstance(priced, dict):
            continue
        for key, row in priced.items():
            if isinstance(row, dict) and (row.get("honor") or row.get("marks")):
                costs[int(key)] = row
    for key, row in cache["item"].items():
        if isinstance(row, dict) and (row.get("honor") or row.get("marks")):
            costs[int(key)] = row
    return costs


def brace_slice(text: str, key: str) -> str | None:
    at = text.find(key)
    if at < 0:
        return None
    start = text.find("{", at)
    if start < 0:
        return None
    depth = 0
    for i in range(start, len(text)):
        ch = text[i]
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return text[start : i + 1]
    return None


def write_lua(costs: dict[int, dict], icons: dict[str, str]) -> int:
    text = LUA_PATH.read_text(encoding="utf-8")
    lines = text.splitlines()
    rows: dict[int, str] = {}
    others: list[str] = []
    for line in lines:
        match = VENDOR_LINE.match(line.strip())
        if match:
            rows[int(match.group(1))] = match.group(2)
        else:
            others.append(line)
    written = 0
    skip = seal_upgrade_ids()
    for item_id, cost in costs.items():
        if item_id in skip:
            continue
        marks = []
        for token_id, count in cost.get("marks") or []:
            icon = icons.get(str(token_id)) or ""
            if not icon:
                continue
            marks.append((int(count), icon, int(token_id)))
        honor = int(cost.get("honor") or 0)
        if honor <= 0 and not marks:
            continue
        body = rows.get(item_id, "{}")
        inner = body[1:-1].strip() if body.startswith("{") else ""
        copper = re.search(r"copper = (\d+)", inner)
        sellers = brace_slice(inner, "sellers")
        kept_tokens = []
        token_body = brace_slice(inner, "tokens")
        if token_body:
            for count, icon, token_id in TOKEN_RE.findall(token_body):
                if token_id and int(token_id) in MARK_IDS:
                    continue
                if token_id:
                    kept_tokens.append(f'{{{int(count)}, "{icon}", {int(token_id)}}}')
                else:
                    kept_tokens.append(f'{{{int(count)}, "{icon}"}}')
        for count, icon, token_id in marks:
            kept_tokens.append(f'{{{count}, "{icon}", {token_id}}}')
        parts = []
        cost_copper = int(cost.get("copper") or 0)
        if cost_copper > 0:
            parts.append(f"copper = {cost_copper}")
        elif copper:
            parts.append(f"copper = {int(copper.group(1))}")
        if honor > 0:
            parts.append(f"honor = {honor}")
        if kept_tokens:
            parts.append("tokens = { " + ", ".join(kept_tokens) + " }")
        if sellers:
            parts.append("sellers = " + sellers)
        rows[item_id] = "{ " + ", ".join(parts) + " }"
        written += 1
    head: list[str] = []
    tail: list[str] = []
    seen_vendor = False
    seen_quest = False
    for line in lines:
        if line.startswith("GQ.Data.vendorCost["):
            seen_vendor = True
            continue
        if line.startswith("GQ.Data.questChain"):
            seen_quest = True
        if not seen_vendor:
            head.append(line)
        elif seen_quest or (seen_vendor and not line.startswith("GQ.Data.vendorCost")):
            if line.strip() == "" and not seen_quest:
                continue
            tail.append(line)
    out = head[:]
    if out and out[-1] != "":
        pass
    for item_id in sorted(rows):
        out.append(f"GQ.Data.vendorCost[{item_id}] = {rows[item_id]}")
    if tail and tail[0] != "":
        out.append("")
    out.extend(tail)
    LUA_PATH.write_text("\n".join(out) + "\n", encoding="utf-8")
    return written


def main() -> None:
    sources = json.loads((DATA / "sources.json").read_text(encoding="utf-8"))
    cache = load_cache()
    npcs = npc_ids(sources)
    print(f"quartermasters {len(npcs)}", flush=True)
    for npc_id in npcs:
        absorb_npc(npc_id, cache)
    costs = merged_costs(cache)
    missing = sorted(honor_vendor_ids(sources) - set(costs))
    print(f"priced {len(costs)} vendor hunts still missing {len(missing)}", flush=True)
    for item_id in missing:
        absorb_item(item_id, cache)
    costs = merged_costs(cache)
    needed = set()
    for row in costs.values():
        for token_id, _count in row.get("marks") or []:
            needed.add(int(token_id))
    for token_id in sorted(needed):
        icon_for(token_id, cache)
    written = write_lua(costs, cache["icon"])
    sample = costs.get(272738)
    print(f"wrote {written}  helm {sample}", flush=True)
    still = sorted(honor_vendor_ids(sources) - set(costs))
    print(f"still without an honor or mark cost {len(still)}", flush=True)
    if still[:20]:
        print("sample", still[:20], flush=True)


if __name__ == "__main__":
    main()
