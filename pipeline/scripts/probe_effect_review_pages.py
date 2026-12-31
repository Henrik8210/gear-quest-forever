#!/usr/bin/env python3
"""Read each Forever item page the effect review would keep.

The dataEnv 16 tooltip does not carry Wowhead's red line
"This item is not available to players." That line is on the item page.
Writes pipeline/data/effect_review_pages.json. One page at a time, with a
pause of at least two seconds. Resume-safe.
"""
from __future__ import annotations

import gzip
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_effect_review as review

DATA = ROOT / "pipeline" / "data"
PAGES = DATA / "effect_review_pages.json"
UA = "wow-classic-data-research/1.0 (+contact: local script)"
DELAY = max(2.0, float(os.environ.get("GQ_PAGE_DELAY", "2.5")))
UNAVAILABLE = '<b style="color: red">This item is not available to players.</b>'
WALL = ("just a moment", "cf-challenge", "human verification", "attention required")


def fetch(url: str) -> tuple[int, str]:
    req = urllib.request.Request(
        url, headers={"User-Agent": UA, "Accept-Encoding": "gzip"}
    )
    try:
        with urllib.request.urlopen(req, timeout=40) as resp:
            raw = resp.read()
            if resp.headers.get("Content-Encoding") == "gzip":
                raw = gzip.decompress(raw)
            return resp.status, raw.decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        raw = e.read() if e.fp else b""
        if e.headers and e.headers.get("Content-Encoding") == "gzip" and raw:
            try:
                raw = gzip.decompress(raw)
            except OSError:
                pass
        text = raw.decode("utf-8", "replace") if raw else ""
        return e.code, text


def candidates():
    items = json.loads((DATA / "items.json").read_text(encoding="utf-8"))
    review.load_forever_wear()
    out = []
    for iid_s, item in items.items():
        try:
            iid = int(item.get("id") or iid_s)
        except (TypeError, ValueError):
            continue
        if not review.effect_lines(item):
            continue
        if review.forever_wear(iid, item) is None:
            continue
        out.append(iid)
    out.sort()
    return out


def main():
    cache = json.loads(PAGES.read_text(encoding="utf-8")) if PAGES.exists() else {}
    ids = candidates()
    todo = [iid for iid in ids if str(iid) not in cache]
    print(f"candidates {len(ids)} cached {len(ids) - len(todo)} todo {len(todo)}", flush=True)
    last = 0.0
    for n, iid in enumerate(todo, 1):
        wait = DELAY - (time.time() - last)
        if wait > 0:
            time.sleep(wait)
        url = f"https://www.wowhead.com/forever/item={iid}"
        last = time.time()
        status, body = fetch(url)
        low = body.lower()
        if status in (403, 429) or any(mark in low for mark in WALL):
            print(f"stopped at {iid}: HTTP {status} verification wall", flush=True)
            PAGES.write_text(json.dumps(cache, ensure_ascii=False, indent=2), encoding="utf-8")
            sys.exit(2)
        if status == 404 or not body:
            row = {"status": "missing", "http": status}
        elif UNAVAILABLE in body:
            row = {"status": "unavailable", "http": status}
        else:
            row = {"status": "ok", "http": status}
        if "Conjured Item" in body:
            row["conjured"] = True
        cache[str(iid)] = row
        if n % 25 == 0 or row["status"] != "ok":
            print(f"{n}/{len(todo)} {iid} {row['status']}", flush=True)
        if n % 25 == 0:
            PAGES.write_text(json.dumps(cache, ensure_ascii=False, indent=2), encoding="utf-8")
    PAGES.write_text(json.dumps(cache, ensure_ascii=False, indent=2), encoding="utf-8")
    unavailable = [iid for iid in ids if (cache.get(str(iid)) or {}).get("status") == "unavailable"]
    missing = [iid for iid in ids if (cache.get(str(iid)) or {}).get("status") == "missing"]
    print(f"wrote {PAGES} unavailable {len(unavailable)} missing {len(missing)}", flush=True)
    for iid in unavailable:
        print("unavailable", iid, flush=True)


if __name__ == "__main__":
    main()
