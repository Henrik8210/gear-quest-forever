#!/usr/bin/env python3
"""Copy the accepted rows of the "On use & hit effect items" tab into effect_scores.json.

The tab is the reference for what a Use, a chance on hit, or a when-struck
effect is worth. A row marked Yes under Accepted is that item's whole effect
score: score.py adds the cell for the spec and the band, and procs.py is not
asked. A row that is not accepted scores 0 for that effect. An item never
gets both.

Read only. Nothing is written to the sheet. After a pull, rescore the classes
that wear the items it names, then run emit_item_stats.py.

  python pipeline/scripts/pull_effect_scores.py           write effect_scores.json
  python pipeline/scripts/pull_effect_scores.py --check   compare only
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_effect_review import SPEC_LABEL
from write_effect_review_sheet import ACCEPTED, HEADER_ROW, TAB

OUT = ROOT / "pipeline" / "data" / "effect_scores.json"
ITEMS = ROOT / "pipeline" / "data" / "items.json"
ABOUT = (
    "The accepted rows of the Google Sheet tab On use & hit effect items, "
    "written by pipeline/scripts/pull_effect_scores.py. Do not edit by hand. "
    "Each value is that item's whole effect score, in hunt-score points, as "
    "[levels 1-59, level 60]. An item listed here gets no procs.py points. "
    "An item that is not listed scores 0. A spec that is not listed scores 0."
)
NO_VALUE = "No value"


def cell_points(value, where):
    """A number, or 0 for a cell that says No value. Anything else stops the pull."""
    if isinstance(value, bool):
        raise SystemExit(f"{where}: {value!r} is not a number or No value")
    if isinstance(value, (int, float)):
        return round(float(value), 2)
    text = str(value or "").strip()
    if text.startswith(NO_VALUE):
        return 0.0
    raise SystemExit(f"{where}: {text!r} is not a number or No value")


def accepted_items(rows, names):
    """rows: the tab as unformatted values. names: item id -> stored name."""
    header = [str(cell).strip() for cell in rows[HEADER_ROW - 1]]
    missing = [
        label for label in ("Id", "Name", "Effect", ACCEPTED) if label not in header
    ] + [
        f"{label} {band}" for label in SPEC_LABEL.values() for band in ("1-59", "60")
        if f"{label} {band}" not in header
    ]
    if missing:
        raise SystemExit("the tab has no column named " + ", ".join(missing))
    at = {label: header.index(label) for label in header if label}
    out = {}
    for number, row in enumerate(rows[HEADER_ROW:], HEADER_ROW + 1):
        row = list(row) + [""] * (len(header) - len(row))
        if not str(row[at["Id"]]).strip().isdigit():
            if any(str(cell).strip() for cell in row):
                break  # the suggestion box starts here
            continue
        mark = str(row[at[ACCEPTED]]).strip().lower()
        if mark in ("", "no", "false"):
            continue
        item_id = str(int(row[at["Id"]]))
        if mark not in ("yes", "true"):
            raise SystemExit(f"row {number} ({item_id}): Accepted is {mark!r}, not Yes or No")
        if item_id not in names:
            raise SystemExit(f"row {number}: item {item_id} is not in items.json")
        if item_id in out:
            raise SystemExit(f"row {number}: item {item_id} is accepted twice")
        values = {}
        for (cls, spec), label in SPEC_LABEL.items():
            pair = [
                cell_points(row[at[f"{label} {band}"]], f"row {number} ({item_id}) {label} {band}")
                for band in ("1-59", "60")
            ]
            if any(pair):
                values.setdefault(cls, {})[spec] = pair
        out[item_id] = {
            "name": names[item_id],
            "effect": str(row[at["Effect"]]).strip(),
            "values": values,
        }
    return dict(sorted(out.items(), key=lambda pair: int(pair[0])))


def main():
    from sync_weights_google_sheet import SPREADSHEET_ID, get_client

    raw = json.loads(ITEMS.read_text(encoding="utf-8"))
    names = {str(row["id"]): row.get("name") for row in (raw.values() if isinstance(raw, dict) else raw)}
    sheet = get_client().open_by_key(SPREADSHEET_ID).worksheet(TAB)
    rows = sheet.get_all_values(value_render_option="UNFORMATTED_VALUE")
    items = accepted_items(rows, names)
    have = (json.loads(OUT.read_text(encoding="utf-8")).get("items") or {}) if OUT.exists() else {}
    changed = [key for key in sorted(set(items) | set(have), key=int) if items.get(key) != have.get(key)]
    for key in changed:
        state = "added" if key not in have else "removed" if key not in items else "changed"
        print(f"  {state} {key} {(items.get(key) or have.get(key)).get('name')}")
    print(f"{len(items)} accepted, {len(changed)} different from {OUT.name}")
    if "--check" in sys.argv[1:]:
        sys.exit(1 if changed else 0)
    OUT.write_text(
        json.dumps({"about": ABOUT, "items": items}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8", newline="\n",
    )
    classes = sorted({cls for key in changed for cls in (items.get(key) or have.get(key)).get("values") or {}})
    if classes:
        print("rescore: " + ", ".join(classes))


if __name__ == "__main__":
    main()
