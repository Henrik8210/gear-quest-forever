#!/usr/bin/env python3
"""Push pipeline/data/weights.json live grid to the class stat-weight Google Sheet.

First run opens a browser for OAuth (Desktop client). Tokens live in scripts/.google/
(gitignored). Requires Google Sheets API + Drive API enabled on the Cloud project.

  pip install gspread google-auth-oauthlib
  python scripts/sync_weights_google_sheet.py SHAMAN
  python scripts/sync_weights_google_sheet.py --all
  python scripts/sync_weights_google_sheet.py --all --layout-only
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WEIGHTS_PATH = ROOT / "pipeline" / "data" / "weights.json"
WEIGHTS_60_PATH = ROOT / "pipeline" / "data" / "weights_60.json"
BIS_PATH = ROOT / "pipeline" / "guides" / "forever_bis.json"
SPREADSHEET_ID = "1jMC89KgzHpPZHYgcjOq6ef7lENhh8OGgypG2rC2m0Ok"
SHEET_EDITORS = ["henrikjg2@hotmail.com", "Henrik.gandlose@gmail.com"]
NO_GUIDE = "No guide yet. Scored from the weights."
GOOGLE_DIR = ROOT / "scripts" / ".google"
CLIENT_SECRET = GOOGLE_DIR / "client_secret.json"
TOKEN_PATH = GOOGLE_DIR / "authorized_user.json"

# Worksheet title on each tab (class log scene name).
CLASS_WORKSHEETS = {
    "PALADIN": "Paladin",
    "WARRIOR": "Warrior",
    "HUNTER": "Hunter",
    "ROGUE": "Rogue",
    "DRUID": "Druid",
    "MAGE": "Mage",
    "PRIEST": "Priest",
    "SHAMAN": "Shaman",
    "WARLOCK": "Warlock",
}

# Header labels in the LIVE WEIGHTS grid (row with Stat / Key).
SPEC_COLUMNS = {
    "Elemental": "elemental",
    "Enhancement": "enhancement",
    "Enhancement Tank": "enhancement_tank",
    "Restoration": "restoration",
    "Holy": "holy",
    "Protection": "protection",
    "Retribution": "retribution",
    "Shockadin": "shockadin",
    "Arms": "arms",
    "Fury": "fury",
    "Beast Mastery": "beast_mastery",
    "Marksmanship": "marksmanship",
    "Survival": "survival",
    "Assassination": "assassination",
    "Combat": "combat",
    "Subtlety": "subtlety",
    "Balance": "balance",
    "Feral (Cat)": "feral",
    "Feral": "feral",
    "Guardian (Bear)": "bear",
    "Guardian": "bear",
    "Restoration": "restoration",
    "Shadow": "shadow",
    "Discipline": "discipline",
    "Frost": "frost",
    "Fire": "fire",
    "Arcane": "arcane",
    "Affliction": "affliction",
    "Demonology": "demonology",
    "Destruction": "destruction",
    "Battle Mage Frost": "battlemage_frost",
    "Battle Mage Fire": "battlemage_fire",
    "Battle Mage Arcane": "battlemage_arcane",
    "Battle Mage (Frost)": "battlemage_frost",
    "Battle Mage (Fire)": "battlemage_fire",
    "Battle Mage (Arcane)": "battlemage_arcane",
}


def get_client():
    try:
        import gspread
    except ImportError:
        raise SystemExit("pip install gspread google-auth-oauthlib")

    if not CLIENT_SECRET.is_file():
        raise SystemExit(f"Missing OAuth client: {CLIENT_SECRET}")

    return gspread.oauth(
        credentials_filename=str(CLIENT_SECRET),
        authorized_user_filename=str(TOKEN_PATH),
    )


def find_live_header(ws) -> tuple[int, dict[str, int]]:
    """Return (header_row_index_1based, label -> column_index_1based)."""
    values = ws.get_all_values()
    for i, row in enumerate(values):
        if len(row) >= 2 and row[0] == "Stat" and row[1] == "Key":
            cols = {}
            for j, label in enumerate(row):
                label = label.strip()
                if label in SPEC_COLUMNS:
                    cols[label] = j + 1
            return i + 1, cols
    raise ValueError(f"Live header (Stat, Key) not found on {ws.title}")


def sync_class(ws, class_file: str, class_data: dict) -> list[str]:
    import gspread.utils

    header_row, col_by_label = find_live_header(ws)
    updates: list[str] = []

    values = ws.get_all_values()
    stat_end = header_row
    for i in range(header_row, len(values)):
        row = values[i]
        if not row or not row[0]:
            break
        if row[0] in ("Weapon", "Armor type (multiplies the whole score)"):
            break
        stat_end = i + 1

    weapon_row = None
    ranged_row = None
    for i in range(header_row, min(stat_end + 8, len(values))):
        row = values[i]
        if row and row[0] == "Melee weapon damage" and len(row) > 1 and row[1] == "dpsWeight":
            weapon_row = i
        if row and row[0] == "Ranged weapon damage" and len(row) > 1 and row[1] == "dpsWeightRanged":
            ranged_row = i

    last_weapon = ranged_row if ranged_row is not None else weapon_row
    grid_end = (last_weapon + 1) if last_weapon is not None else stat_end
    cols = sorted(col_by_label.values())
    if not cols:
        return updates
    col_min, col_max = min(cols), max(cols)

    for row_idx in range(header_row - 1, grid_end):
        if row_idx >= len(values):
            values.append([""] * col_max)
        row = values[row_idx]
        while len(row) < col_max:
            row.append("")
        if header_row < row_idx + 1 <= stat_end and len(row) > 1:
            stat_key = row[1].strip()
            if stat_key:
                for label, col in col_by_label.items():
                    spec_id = SPEC_COLUMNS.get(label)
                    if not spec_id or spec_id not in class_data:
                        continue
                    weights = class_data[spec_id].get("weights") or {}
                    if stat_key not in weights:
                        continue
                    val = weights[stat_key]
                    if isinstance(val, (int, float)):
                        old = row[col - 1]
                        if str(old).replace(",", ".") != str(val):
                            updates.append(f"{label} {stat_key}={val}")
                        row[col - 1] = val
        if weapon_row is not None and row_idx == weapon_row:
            for label, col in col_by_label.items():
                spec_id = SPEC_COLUMNS.get(label)
                if not spec_id or spec_id not in class_data:
                    continue
                val = class_data[spec_id].get("dpsWeight")
                if val is not None:
                    row[col - 1] = val
                    updates.append(f"{label} dpsWeight={val}")
        if ranged_row is not None and row_idx == ranged_row:
            for label, col in col_by_label.items():
                spec_id = SPEC_COLUMNS.get(label)
                if not spec_id or spec_id not in class_data:
                    continue
                val = class_data[spec_id].get("dpsWeightRanged")
                if val is not None:
                    old = row[col - 1]
                    if str(old).replace(",", ".") != str(val):
                        updates.append(f"{label} dpsWeightRanged={val}")
                    row[col - 1] = val

    out_rows = [values[i][col_min - 1 : col_max] for i in range(header_row - 1, grid_end)]
    top_left = gspread.utils.rowcol_to_a1(header_row, col_min)
    bottom_right = gspread.utils.rowcol_to_a1(grid_end, col_max)
    ws.update(
        values=out_rows,
        range_name=f"{top_left}:{bottom_right}",
        value_input_option="USER_ENTERED",
    )

    return updates


RESIST_ROWS = [
    ("Fire resistance", "resFire"),
    ("Nature resistance", "resNature"),
    ("Frost resistance", "resFrost"),
    ("Shadow resistance", "resShadow"),
    ("Arcane resistance", "resArcane"),
]


def live_stat_rows(ws) -> tuple[int, int, list[list[str]]]:
    """(header row, last stat row, all values). Rows are 1-based."""
    values = ws.get_all_values()
    header_row, _ = find_live_header(ws)
    stat_end = header_row
    for i in range(header_row, len(values)):
        row = values[i]
        if not row or not row[0]:
            break
        stat_end = i + 1
    return header_row, stat_end, values


def ensure_stat_rows(ws) -> list[str]:
    """Add the Pawn stats the live grid lacks. The single Resistance row
    becomes Fire resistance, and the other four schools go under it.
    Expertise goes after Haste and Spell piercing at the end."""
    added: list[str] = []
    header_row, stat_end, values = live_stat_rows(ws)
    keys = {values[i][1].strip(): i + 1 for i in range(header_row, stat_end) if len(values[i]) > 1}

    if "resFire" not in keys and "resist" in keys:
        at = keys["resist"]
        ws.update(values=[list(RESIST_ROWS[0])], range_name=f"A{at}:B{at}")
        rest = [list(r) for r in RESIST_ROWS[1:]]
        ws.insert_rows(rest, row=at + 1, inherit_from_before=True)
        added += [r[1] for r in RESIST_ROWS]
        header_row, stat_end, values = live_stat_rows(ws)
        keys = {values[i][1].strip(): i + 1 for i in range(header_row, stat_end) if len(values[i]) > 1}

    if "hitRanged" not in keys and "hit" in keys:
        ws.insert_rows([["Ranged hit", "hitRanged"]], row=keys["hit"] + 1, inherit_from_before=True)
        added.append("hitRanged")
        header_row, stat_end, values = live_stat_rows(ws)
        keys = {values[i][1].strip(): i + 1 for i in range(header_row, stat_end) if len(values[i]) > 1}

    if "spellHit" not in keys and "hitRanged" in keys:
        ws.insert_rows([["Spell hit", "spellHit"]], row=keys["hitRanged"] + 1, inherit_from_before=True)
        added.append("spellHit")
        header_row, stat_end, values = live_stat_rows(ws)
        keys = {values[i][1].strip(): i + 1 for i in range(header_row, stat_end) if len(values[i]) > 1}
    elif "spellHit" not in keys and "hit" in keys:
        ws.insert_rows([["Spell hit", "spellHit"]], row=keys["hit"] + 1, inherit_from_before=True)
        added.append("spellHit")
        header_row, stat_end, values = live_stat_rows(ws)
        keys = {values[i][1].strip(): i + 1 for i in range(header_row, stat_end) if len(values[i]) > 1}

    if "expertise" not in keys and "haste" in keys:
        ws.insert_rows([["Expertise", "expertise"]], row=keys["haste"] + 1, inherit_from_before=True)
        added.append("expertise")
        header_row, stat_end, values = live_stat_rows(ws)
        keys = {values[i][1].strip(): i + 1 for i in range(header_row, stat_end) if len(values[i]) > 1}

    if "spellPen" not in keys:
        ws.insert_rows([["Spell piercing", "spellPen"]], row=stat_end + 1, inherit_from_before=True)
        added.append("spellPen")
    elif values[keys["spellPen"] - 1][0].strip() != "Spell piercing":
        ws.update(values=[["Spell piercing"]], range_name=f"A{keys['spellPen']}")
        added.append("Spell piercing label")
    return added


def delete_stat_row(ws, stat_key: str) -> bool:
    """Drop one live-grid stat row. Hunters have no ranged attack power row."""
    values = ws.get_all_values()
    for i, row in enumerate(values):
        if len(row) > 1 and row[1].strip() == stat_key and row[0].strip():
            ws.delete_rows(i + 1)
            return True
    return False


# The sheet says what the addon does. Every sync writes these three cells, so a
# tab cannot keep an old sentence about a level multiplier or a guide-only list.
SHEET_INTRO = (
    "These are the live stat weights the addon scores with from level 1 through 59. "
    "1.00 is one point of that spec's main stat. "
    "Nothing is multiplied by level, and no weight is changed behind this sheet. "
    "A 0 means the addon does not score that stat for that spec, "
    "so Healing is 0 for every spec that is not a healer. "
    "Spell hit is its own weight. It is 0 unless that spec casts damage spells. "
    "Ranged hit is its own weight. Beast Mastery, Marksmanship, and Survival score it at that row's Hit weight. "
    "Every other class leaves it at 0. "
    "The cells above the suggestion box are locked. Add a row in the suggestion box if a weight should change. "
    "A suggestion does not change the addon. Level 60 uses the matching class 60 tab."
)
SHEET_INTRO_60 = (
    "These are the live stat weights the addon scores with at level 60. "
    "1.00 is one point of that spec's main stat. "
    "Nothing is multiplied by level, and no weight is changed behind this sheet. "
    "A 0 means the addon does not score that stat for that spec, "
    "so Healing is 0 for every spec that is not a healer. "
    "Spell hit is its own weight. It is 0 unless that spec casts damage spells. "
    "Ranged hit is its own weight. Beast Mastery, Marksmanship, and Survival score it at that row's Hit weight. "
    "Every other class leaves it at 0. "
    "The cells above the suggestion box are locked. Add a row in the suggestion box if a weight should change. "
    "A suggestion does not change the addon. Levels 1 through 59 use the class tab without 60 in the name."
)
SHEET_INTRO_EXTRA = {
    "SHAMAN": (
        " Enhancement Tank: each point of agility also gives 2 armor, 1/20 of 1% dodge, and 1/20 of 1% crit. "
        "The addon adds those at the Armor, Dodge, and Critical strike weights in that column."
    ),
}
SHEET_GUIDE = (
    "Levels 1 through 59 score the hunt list with these weights. At 60 the hunt uses the class 60 tab."
)
SHEET_GUIDE_60 = (
    "At level 60 the hunt list is scored with these weights. A piece on this Wowhead Forever guide "
    "is marked (Guide). The Only Guide Gear! play style shows only the guide pieces, in the guide's order."
)
SHEET_SUGGEST = (
    "Anyone can add a row here. Pick the spec and the stat, write the weight you want, and say why. "
    "Weber8210 reads these. The live weights above stay locked, and a suggestion does not change the addon by itself."
)


def write_sheet_notes(ws, class_file: str, level_60: bool = False) -> int:
    """Rewrite the intro, the level note, and the suggestion note."""
    intro = SHEET_INTRO_60 if level_60 else SHEET_INTRO
    guide = SHEET_GUIDE_60 if level_60 else SHEET_GUIDE
    want = {
        "These are the live stat weights": intro + SHEET_INTRO_EXTRA.get(class_file, ""),
        "At level 60": guide,
        "Levels 1 through 59": guide,
        "Anyone can add a row here.": SHEET_SUGGEST,
    }
    column = ws.col_values(1)
    changed = 0
    for i, cell in enumerate(column):
        for prefix, text in want.items():
            if cell.startswith(prefix) and cell != text:
                ws.update(values=[[text]], range_name=f"A{i + 1}")
                changed += 1
    return changed


def mark_suggestions_implemented(ws, name: str, rows: list[tuple[str, str]]) -> int:
    """Set Weber8210's note column for matching suggestion rows."""
    values = ws.get_all_values()
    note_col = None
    header_idx = None
    for i, row in enumerate(values):
        if row and row[0] == "Your name":
            header_idx = i
            for j, cell in enumerate(row):
                if cell.strip().startswith("Weber8210"):
                    note_col = j
            break
    if note_col is None or header_idx is None:
        return 0
    count = 0
    for i in range(header_idx + 1, len(values)):
        row = values[i]
        if not row or not row[0]:
            break
        author = row[0].strip().lower()
        want = name.strip().lower()
        if author != want and want not in author and author not in want:
            continue
        if len(row) <= 2:
            continue
        spec = row[1].strip()
        stat = row[2].strip()
        for want_spec, want_stat in rows:
            if spec == want_spec and stat == want_stat:
                while len(row) <= note_col:
                    row.append("")
                if row[note_col].strip().lower() != "implemented":
                    ws.update_cell(i + 1, note_col + 1, "Implemented")
                    count += 1
                break
    return count


def bis_urls() -> dict[tuple[str, str], str]:
    """Wowhead Forever guide URL for each spec that has a stored Season 1 set."""
    tree = json.loads(BIS_PATH.read_text(encoding="utf-8"))
    out: dict[tuple[str, str], str] = {}
    for class_file, specs in tree.items():
        if not isinstance(specs, dict):
            continue
        for spec_id, page in specs.items():
            if isinstance(page, dict) and page.get("slots") and page.get("url"):
                out[(class_file, spec_id)] = page["url"]
    return out


def drop_guide_row(ws) -> bool:
    """The 1-59 tab does not carry the level-60 guide links."""
    for i, cell in enumerate(ws.col_values(1), start=1):
        if cell.strip() == "Level 60 guide":
            ws.delete_rows(i)
            return True
    return False


def drop_leveling_column(ws) -> bool:
    """Drop the unused Levels 1-9 weight column. Levels 1-9 use the spec column."""
    header_row, _ = find_live_header(ws)
    header = ws.row_values(header_row)
    for i, label in enumerate(header, start=1):
        if label.strip() == "Levels 1-9":
            ws.delete_columns(i)
            return True
    return False


def read_suggestion_block(ws) -> tuple[int, list[list[str]]] | tuple[None, None]:
    """Suggestion rows sit under the live grid. Column C is Stat, and that is
    also the Levels 1-9 weight column, so a delete has to put these rows back."""
    header_row = suggestion_header_row(ws)
    if not header_row:
        return None, None
    last = max(header_row + 40, len(ws.col_values(1)))
    block = ws.get(f"A{header_row}:F{last}")
    saved = []
    for row in block:
        row = list(row) + [""] * (6 - len(row))
        saved.append(row[:6])
    return header_row, saved


def restore_suggestion_block(ws, header_row: int, block: list[list[str]]) -> None:
    ws.update(values=block, range_name=f"A{header_row}:F{header_row + len(block) - 1}")


def drop_leveling_from_suggestions(ws) -> bool:
    """Keep Levels 1-9 out of the suggestion Spec dropdown."""
    header_row = suggestion_header_row(ws)
    if not header_row:
        return False
    meta = ws.spreadsheet.fetch_sheet_metadata(
        {
            "includeGridData": True,
            "ranges": [f"'{ws.title}'!B{header_row + 1}:B{header_row + 1}"],
        }
    )
    sheet = next(s for s in meta["sheets"] if s["properties"]["title"] == ws.title)
    spec_values = []
    for grid in sheet.get("data", []):
        rows = grid.get("rowData") or []
        if not rows:
            continue
        cells = rows[0].get("values") or []
        if cells:
            spec_dv = (cells[0].get("dataValidation") or {}).get("condition") or {}
            spec_values = [
                v.get("userEnteredValue")
                for v in spec_dv.get("values") or []
                if v.get("userEnteredValue") and v.get("userEnteredValue") != "Levels 1-9"
            ]
        break
    if not spec_values:
        return False
    ws.spreadsheet.batch_update(
        {
            "requests": [
                {
                    "setDataValidation": {
                        "range": {
                            "sheetId": ws.id,
                            "startRowIndex": header_row,
                            "endRowIndex": header_row + 40,
                            "startColumnIndex": 1,
                            "endColumnIndex": 2,
                        },
                        "rule": {
                            "condition": {
                                "type": "ONE_OF_LIST",
                                "values": [{"userEnteredValue": v} for v in spec_values],
                            },
                            "strict": True,
                            "showCustomUi": True,
                        },
                    }
                }
            ]
        }
    )
    return True


def suggestion_header_row(ws) -> int | None:
    for i, cell in enumerate(ws.col_values(1), start=1):
        if cell.strip() == "Your name":
            return i
    return None


def match_60_suggestion_look(ws60, ws159) -> list[str]:
    """Copy the 1-59 suggestion column widths and header format onto the 60 tab.

    Removing Levels 1-9 shifts the remaining column widths. Suggested weight
    then sits in the wide Why column, and the note header loses its fill.
    """
    notes: list[str] = []
    header_60 = suggestion_header_row(ws60)
    header_159 = suggestion_header_row(ws159)
    if not header_60 or not header_159:
        return notes
    meta = ws60.spreadsheet.fetch_sheet_metadata(
        {
            "includeGridData": True,
            "ranges": [
                f"'{ws159.title}'!A{header_159}:F{header_159}",
                f"'{ws60.title}'!A{header_60}:F{header_60}",
            ],
            "fields": "sheets(properties(sheetId,title),data(columnMetadata(pixelSize),rowData(values(userEnteredFormat))))",
        }
    )
    src = next(s for s in meta["sheets"] if s["properties"]["title"] == ws159.title)
    dst = next(s for s in meta["sheets"] if s["properties"]["title"] == ws60.title)
    src_data = (src.get("data") or [{}])[0]
    dst_data = (dst.get("data") or [{}])[0]
    src_widths = [c.get("pixelSize") for c in src_data.get("columnMetadata") or []]
    dst_widths = [c.get("pixelSize") for c in dst_data.get("columnMetadata") or []]
    src_cells = ((src_data.get("rowData") or [{}])[0].get("values") or [])
    dst_cells = ((dst_data.get("rowData") or [{}])[0].get("values") or [])
    requests = []
    for i, width in enumerate(src_widths[:6]):
        if not width:
            continue
        current = dst_widths[i] if i < len(dst_widths) else None
        if current == width:
            continue
        requests.append(
            {
                "updateDimensionProperties": {
                    "range": {
                        "sheetId": ws60.id,
                        "dimension": "COLUMNS",
                        "startIndex": i,
                        "endIndex": i + 1,
                    },
                    "properties": {"pixelSize": width},
                    "fields": "pixelSize",
                }
            }
        )
    for i in range(6):
        src_fmt = (src_cells[i].get("userEnteredFormat") if i < len(src_cells) else None) or {}
        dst_fmt = (dst_cells[i].get("userEnteredFormat") if i < len(dst_cells) else None) or {}
        if src_fmt == dst_fmt:
            continue
        requests.append(
            {
                "repeatCell": {
                    "range": {
                        "sheetId": ws60.id,
                        "startRowIndex": header_60 - 1,
                        "endRowIndex": header_60,
                        "startColumnIndex": i,
                        "endColumnIndex": i + 1,
                    },
                    "cell": {"userEnteredFormat": src_fmt},
                    "fields": "userEnteredFormat",
                }
            }
        )
    if requests:
        ws60.spreadsheet.batch_update({"requests": requests})
        notes.append(f"{ws60.title}: suggestion columns match {ws159.title}")
    return notes


def restore_60_suggestion_box(ws60, ws159) -> list[str]:
    """Put the Stat column back after Levels 1-9 was removed, and drop that
    spec from the 60 dropdown. The 60 suggestion boxes were empty."""
    notes: list[str] = []
    header_row = suggestion_header_row(ws60)
    src_header = suggestion_header_row(ws159)
    if not header_row or not src_header:
        return notes
    header = ws60.row_values(header_row)
    if len(header) < 3 or header[2].strip() != "Stat":
        # Shift Suggested weight / Why / note one column right, suggestion rows only.
        last = max(header_row + 40, len(ws60.col_values(1)))
        block = ws60.get(f"A{header_row}:F{last}")
        new_block = []
        for i, row in enumerate(block):
            row = list(row) + [""] * (6 - len(row))
            if i == 0:
                new_block.append(["Your name", "Spec", "Stat", "Suggested weight", "Why", "Weber8210's note"])
            else:
                new_block.append([row[0], row[1], "", row[2], row[3], row[4]])
        ws60.update(values=new_block, range_name=f"A{header_row}:F{header_row + len(new_block) - 1}")
        notes.append(f"{ws60.title}: restored the suggestion Stat column")

    src = ws159.spreadsheet.fetch_sheet_metadata(
        {
            "includeGridData": True,
            "ranges": [f"'{ws159.title}'!B{src_header}:C{src_header + 1}"],
        }
    )
    src_sheet = next(s for s in src["sheets"] if s["properties"]["title"] == ws159.title)
    spec_values = []
    stat_values = []
    for grid in src_sheet.get("data", []):
        rows = grid.get("rowData") or []
        if not rows:
            continue
        data_cells = (rows[1].get("values") or []) if len(rows) > 1 else (rows[0].get("values") or [])
        if data_cells:
            spec_dv = (data_cells[0].get("dataValidation") or {}).get("condition") or {}
            spec_values = [
                v.get("userEnteredValue")
                for v in spec_dv.get("values") or []
                if v.get("userEnteredValue") and v.get("userEnteredValue") != "Levels 1-9"
            ]
        if len(data_cells) > 1:
            stat_dv = (data_cells[1].get("dataValidation") or {}).get("condition") or {}
            stat_values = [
                v.get("userEnteredValue")
                for v in stat_dv.get("values") or []
                if v.get("userEnteredValue")
            ]
        break

    requests = [
        {
            "setDataValidation": {
                "range": {
                    "sheetId": ws60.id,
                    "startRowIndex": header_row - 1,
                    "endRowIndex": header_row,
                    "startColumnIndex": 1,
                    "endColumnIndex": 2,
                }
            }
        }
    ]
    end_row = header_row + 40
    if spec_values:
        requests.append(
            {
                "setDataValidation": {
                    "range": {
                        "sheetId": ws60.id,
                        "startRowIndex": header_row,
                        "endRowIndex": end_row,
                        "startColumnIndex": 1,
                        "endColumnIndex": 2,
                    },
                    "rule": {
                        "condition": {
                            "type": "ONE_OF_LIST",
                            "values": [{"userEnteredValue": v} for v in spec_values],
                        },
                        "strict": True,
                        "showCustomUi": True,
                    },
                }
            }
        )
    if stat_values:
        requests.append(
            {
                "setDataValidation": {
                    "range": {
                        "sheetId": ws60.id,
                        "startRowIndex": header_row,
                        "endRowIndex": end_row,
                        "startColumnIndex": 2,
                        "endColumnIndex": 3,
                    },
                    "rule": {
                        "condition": {
                            "type": "ONE_OF_LIST",
                            "values": [{"userEnteredValue": v} for v in stat_values],
                        },
                        "strict": True,
                        "showCustomUi": True,
                    },
                }
            }
        )

    meta = ws60.spreadsheet.fetch_sheet_metadata()
    sheet_meta = next(s for s in meta["sheets"] if s["properties"]["title"] == ws60.title)
    if not sheet_meta.get("protectedRanges"):
        src_meta = next(s for s in meta["sheets"] if s["properties"]["title"] == ws159.title)
        editors = {"users": list(SHEET_EDITORS)}
        desc = "Live GearQuest Forever weights. Only Henrik edits these. Suggestions stay in the open box."
        if src_meta.get("protectedRanges"):
            prot = src_meta["protectedRanges"][0]
            editors = prot.get("editors") or editors
            desc = prot.get("description") or desc
        requests.append(
            {
                "addProtectedRange": {
                    "protectedRange": {
                        "range": {"sheetId": ws60.id},
                        "description": desc,
                        "editors": editors,
                        "unprotectedRanges": [
                            {
                                "sheetId": ws60.id,
                                "startRowIndex": header_row,
                                "endRowIndex": end_row,
                                "startColumnIndex": 0,
                                "endColumnIndex": 5,
                            }
                        ],
                    }
                }
            }
        )
        notes.append(f"{ws60.title}: locked the live weights")
    if requests:
        ws60.spreadsheet.batch_update({"requests": requests})
        if spec_values:
            notes.append(f"{ws60.title}: suggestion specs exclude Levels 1-9")
    notes.extend(match_60_suggestion_look(ws60, ws159))
    return notes


def suggestion_stat_options(values: list[list[str]], header_row: int) -> list[str]:
    """Every row of the live grid, then any stat a player already wrote."""
    options: list[str] = []
    started = False
    for row in values[: header_row - 1]:
        label = row[0].strip() if row else ""
        key = row[1].strip() if len(row) > 1 else ""
        if label == "Stat" and key == "Key":
            started = True
            continue
        if started and label and key and label not in options:
            options.append(label)
    for row in values[header_row:]:
        used = row[2].strip() if len(row) > 2 else ""
        if used and used not in options:
            options.append(used)
    return options


def repair_suggestion_box(ws) -> list[str]:
    """Deleting the Levels 1-9 column took the Stat dropdown with it, cut Why
    out of the open box, and moved the formatting one column left. Put all of
    that back. Cell values are never written here."""
    values = ws.get_all_values()
    header_row = next(
        (i for i, row in enumerate(values, start=1) if row and row[0].strip() == "Your name"),
        None,
    )
    if not header_row:
        return []
    header = values[header_row - 1]
    if len(header) < 5 or header[2].strip() != "Stat" or header[4].strip() != "Why":
        return []
    meta = ws.spreadsheet.fetch_sheet_metadata(
        {
            "includeGridData": True,
            "ranges": [f"'{ws.title}'!A{header_row - 2}:G{header_row + 40}"],
            "fields": "sheets(properties(sheetId),merges,protectedRanges(protectedRangeId,unprotectedRanges),"
            "data(columnMetadata(pixelSize),rowData(values(userEnteredFormat,dataValidation))))",
        }
    )
    sheet = meta["sheets"][0]
    grid = (sheet.get("data") or [{}])[0]
    rows = grid.get("rowData") or []

    def cell(r: int, c: int) -> dict:
        cells = (rows[r].get("values") or []) if r < len(rows) else []
        return cells[c] if c < len(cells) else {}

    def fmt(r: int, c: int) -> dict:
        return cell(r, c).get("userEnteredFormat") or {}

    def area(r0: int, r1: int, c0: int, c1: int) -> dict:
        return {"sheetId": ws.id, "startRowIndex": r0, "endRowIndex": r1,
                "startColumnIndex": c0, "endColumnIndex": c1}

    def copy_format(src: dict, dst: dict) -> dict:
        return {"copyPaste": {"source": src, "destination": dst, "pasteType": "PASTE_FORMAT"}}

    # Grid row 2 is the header, so grid row r is sheet index header_row - 3 + r.
    top = header_row - 3
    end_row = header_row + 40
    for r in range(3, 43):
        if not fmt(r, 0).get("borders"):
            end_row = top + r
            break
    if end_row <= header_row:
        return []

    notes: list[str] = []
    requests: list[dict] = []

    # The box ended at D and Why sat in the dim note style.
    if fmt(3, 3).get("borders") and not fmt(3, 4).get("borders"):
        requests.append(copy_format(area(header_row - 1, end_row, 2, 5), area(header_row - 1, end_row, 3, 6)))
        requests.append(copy_format(area(header_row - 1, end_row, 1, 2), area(header_row - 1, end_row, 2, 3)))
        notes.append(f"{ws.title}: moved the suggestion formatting back under its columns")

    widths = [c.get("pixelSize") for c in grid.get("columnMetadata") or []]
    if len(widths) >= 6 and widths[3] == 360 and widths[4] == 220:
        for col, width in ((3, 150), (4, 360), (5, 220)):
            requests.append({"updateDimensionProperties": {
                "range": {"sheetId": ws.id, "dimension": "COLUMNS", "startIndex": col, "endIndex": col + 1},
                "properties": {"pixelSize": width}, "fields": "pixelSize"}})

    for merge in sheet.get("merges") or []:
        r0 = merge.get("startRowIndex", 0)
        if top <= r0 < header_row - 1 and merge.get("startColumnIndex", 0) == 0 and merge.get("endColumnIndex") == 4:
            r1 = merge["endRowIndex"]
            requests.append({"unmergeCells": {"range": area(r0, r1, 0, 4)}})
            requests.append({"mergeCells": {"range": area(r0, r1, 0, 5), "mergeType": "MERGE_ALL"}})

    for prot in sheet.get("protectedRanges") or []:
        open_ranges = prot.get("unprotectedRanges") or []
        if any(u.get("startRowIndex") == header_row and u.get("endColumnIndex") == 4 for u in open_ranges):
            fixed = []
            for u in open_ranges:
                u = dict(u, sheetId=ws.id)
                if u.get("startRowIndex") == header_row and u.get("endColumnIndex") == 4:
                    u["endColumnIndex"] = 5
                fixed.append(u)
            requests.append({"updateProtectedRange": {
                "protectedRange": {"protectedRangeId": prot["protectedRangeId"], "unprotectedRanges": fixed},
                "fields": "unprotectedRanges"}})
            notes.append(f"{ws.title}: opened the Why column for suggestions")

    options = suggestion_stat_options(values, header_row)
    condition = (cell(3, 2).get("dataValidation") or {}).get("condition") or {}
    current = [v.get("userEnteredValue") for v in condition.get("values") or []]
    if options and current != options:
        requests.append({"setDataValidation": {
            "range": area(header_row, end_row, 2, 3),
            "rule": {"condition": {"type": "ONE_OF_LIST",
                                   "values": [{"userEnteredValue": v} for v in options]},
                     "strict": True, "showCustomUi": True}}})
        notes.append(f"{ws.title}: {'updated' if current else 'restored'} the Stat dropdown")

    if requests:
        ws.spreadsheet.batch_update({"requests": requests})
    return notes


def write_guide_row_60(ws, class_file: str, urls: dict[tuple[str, str], str]) -> bool:
    """Write the Wowhead Forever guide link under each spec on a 60 tab.

    The sheet locale uses ';' in HYPERLINK. A spec with no stored page stays
    'No guide yet'.
    """
    header_row, cols = find_live_header(ws)
    guide_row = None
    for i, cell in enumerate(ws.col_values(1), start=1):
        if cell.strip() == "Level 60 guide":
            guide_row = i
            break
    if guide_row is None:
        return False
    header = ws.row_values(header_row)
    width = max(len(header), max(cols.values()) if cols else 2)
    row = [""] * width
    row[0] = "Level 60 guide"
    changed = False
    current = ws.row_values(guide_row)
    for label, col in cols.items():
        spec_id = SPEC_COLUMNS.get(label)
        if not spec_id:
            continue
        url = urls.get((class_file, spec_id))
        if url:
            cell = f'=HYPERLINK("{url}";"{label}")'
        else:
            cell = NO_GUIDE
        while len(row) < col:
            row.append("")
        row[col - 1] = cell
    # Keep the row as wide as the live header.
    while len(current) < width:
        current.append("")
    if current[:width] != row[:width]:
        end = gspread_a1(guide_row, width)
        ws.update(values=[row], range_name=f"A{guide_row}:{end}", value_input_option="USER_ENTERED")
        changed = True
    return changed


def gspread_a1(row: int, col: int) -> str:
    import gspread.utils

    return gspread.utils.rowcol_to_a1(row, col)


def layout_class_tabs(ws, ws60, class_file: str, urls: dict[tuple[str, str], str]) -> list[str]:
    """Both tabs drop the unused Levels 1-9 column. The 1-59 tab also drops the guide row."""
    notes = []
    if drop_guide_row(ws):
        notes.append(f"{ws.title}: removed the Level 60 guide row")
    saved_row, saved_block = read_suggestion_block(ws)
    if drop_leveling_column(ws):
        notes.append(f"{ws.title}: removed the Levels 1-9 column")
        if saved_row and saved_block:
            restore_suggestion_block(ws, saved_row, saved_block)
            notes.append(f"{ws.title}: restored the suggestion rows")
    if drop_leveling_from_suggestions(ws):
        notes.append(f"{ws.title}: suggestion specs exclude Levels 1-9")
    notes.extend(repair_suggestion_box(ws))
    if ws60 is None:
        return notes
    if drop_leveling_column(ws60):
        notes.append(f"{ws60.title}: removed the Levels 1-9 column")
    if write_guide_row_60(ws60, class_file, urls):
        notes.append(f"{ws60.title}: wrote the guide links")
    notes.extend(restore_60_suggestion_box(ws60, ws))
    notes.extend(repair_suggestion_box(ws60))
    return notes


def main() -> int:
    parser = argparse.ArgumentParser(description="Sync weights.json live grid to Google Sheets")
    parser.add_argument("classes", nargs="*", help="Class keys e.g. SHAMAN (default: SHAMAN)")
    parser.add_argument("--all", action="store_true", help="Sync every class in weights.json")
    parser.add_argument(
        "--layout-only",
        action="store_true",
        help="Fix 1-59 / 60 tab layout and guide links without rewriting weights",
    )
    args = parser.parse_args()

    weights = json.loads(WEIGHTS_PATH.read_text(encoding="utf-8"))
    weights_60 = json.loads(WEIGHTS_60_PATH.read_text(encoding="utf-8"))
    if args.all:
        classes = [
            k
            for k in weights
            if not k.startswith("_") and k in CLASS_WORKSHEETS
        ]
    else:
        classes = [c.upper() for c in (args.classes or ["SHAMAN"])]

    gc = get_client()
    sh = gc.open_by_key(SPREADSHEET_ID)
    urls = bis_urls()

    for class_file in classes:
        title = CLASS_WORKSHEETS.get(class_file)
        if not title:
            print(f"skip unknown class {class_file}")
            continue
        try:
            ws = sh.worksheet(title)
        except Exception:
            # fallback: title case of class name
            ws = sh.worksheet(title)
        title_60 = f"{title} 60"
        try:
            ws60 = sh.worksheet(title_60)
        except Exception:
            ws60 = None
            print(f"  missing tab {title_60}")
        if args.layout_only:
            for line in layout_class_tabs(ws, ws60, class_file, urls):
                print(" ", line)
            notes = write_sheet_notes(ws, class_file)
            if ws60 is not None:
                notes += write_sheet_notes(ws60, class_file, level_60=True)
            if notes:
                print(f"  rewrote {notes} note cell(s)")
            if len(classes) > 1:
                time.sleep(15)
            continue
        block = weights[class_file]
        added = ensure_stat_rows(ws)
        if added:
            print(f"  added rows: {', '.join(added)}")
        n = sync_class(ws, class_file, block)
        print(f"{class_file}: updated {len(n)} cells on tab {ws.title}")
        removed = delete_stat_row(ws, "rap")
        if removed:
            print("  removed the Ranged attack power row")
        notes = write_sheet_notes(ws, class_file)
        if ws60 is not None:
            block_60 = weights_60[class_file]
            added_60 = ensure_stat_rows(ws60)
            if added_60:
                print(f"  {title_60} added rows: {', '.join(added_60)}")
            n60 = sync_class(ws60, class_file, block_60)
            print(f"{class_file}: updated {len(n60)} cells on tab {ws60.title}")
            removed_60 = delete_stat_row(ws60, "rap")
            if removed_60:
                print(f"  {title_60} removed the Ranged attack power row")
            notes += write_sheet_notes(ws60, class_file, level_60=True)
        for line in layout_class_tabs(ws, ws60, class_file, urls):
            print(" ", line)
        if notes:
            print(f"  rewrote {notes} note cell(s)")
        marks = {
            "SHAMAN": [
                ("Maximus", "Enhancement", "Agility"),
                ("Maximus", "Levels 1-9", "Strength"),
            ],
            "DRUID": [
                (".eao.", "Guardian (Bear)", "Stamina"),
                (".eao.", "Guardian (Bear)", "Hit"),
                (".eao.", "Guardian (Bear)", "Critical strike"),
            ],
        }
        if class_file in marks:
            total = 0
            for row in marks[class_file]:
                total += mark_suggestions_implemented(ws, row[0], [row[1:]])
            if total:
                print(f"  marked {total} suggestion row(s) Implemented")
        if len(classes) > 1:
            # Google allows 60 reads a minute. One tab is about eight.
            time.sleep(10)

    print("done")
    return 0


if __name__ == "__main__":
    sys.exit(main())