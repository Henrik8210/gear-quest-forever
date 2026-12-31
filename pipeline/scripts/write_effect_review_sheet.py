#!/usr/bin/env python3
"""Write the review tab "On use & hit effect items" to the stat-weight sheet.

Reads pipeline/data/effect_review.json. Does not change hunt scores.
The look follows the class stat-weight tabs: dark ground, gold headings,
and a suggestion box at the bottom.

A row marked Yes under Accepted is what the hunt scores that item's effect
with (pull_effect_scores.py). A rewrite keeps an accepted row exactly as it
stands on the sheet, and it keeps every suggestion.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from sync_weights_google_sheet import SPREADSHEET_ID, get_client

REVIEW = ROOT / "pipeline" / "data" / "effect_review.json"
TAB = "On use & hit effect items"
ACCEPTED = "Accepted"
HEADER_ROW = 5
SUGGEST_HEADER = ["Your name", "Item", "Spec", "Band", "Suggested value", "Why", "Henrik's note"]
SUGGEST_ROWS = 20

BG = {"red": 0.102, "green": 0.071, "blue": 0.047}
BG_ROW = {"red": 0.133, "green": 0.102, "blue": 0.071}
BG_HEAD = {"red": 0.227, "green": 0.165, "blue": 0.086}
GOLD = {"red": 0.878, "green": 0.765, "blue": 0.416}
CREAM = {"red": 0.965, "green": 0.929, "blue": 0.847}
MUTED = {"red": 0.851, "green": 0.796, "blue": 0.706}
BAR = {"red": 0.780, "green": 0.612, "blue": 0.431}
INK = {"red": 0.102, "green": 0.071, "blue": 0.047}

INTRO = (
    "A row marked Yes under Accepted is that item's whole effect score on the hunt, for every spec and band on the row. The older proc estimate is not added on top. "
    "A row marked No is still under review, and the hunt keeps the older estimate for it until it is accepted. "
    "Every Wowhead Forever item a level 1-60 character can wear, with a Use, chance-on-hit, or when-struck line, is on this list, "
    "including items that are not on a hunt list. Items Wowhead Forever does not list, items with a required level above 60, and items the hunt currently keeps out of the game are left off. "
    "A Deprecated name, a quality 0 leftover, a Forever page marked Deprecated, and an item Wowhead marks not available to players stay off. "
    "A conjured item stays off, and so does an item you attach to a weapon or a piece of gear. The list is the worn item that has the effect. "
    "A quest item stays off, and so does a toy or other item with no combat effect. A Season of Discovery copy Wowhead marks unconfirmed in Forever stays off. "
    "An Embrace of the Viper piece stays off, because that set has no effect until four pieces are worn. "
    "An attack-speed buff speeds up weapon swings and auto-shots. A healer or a spell caster who does not swing gets no points from it. Shockadin still swings, so that spec keeps the points. "
    "Required level is at least 1. A profession skill on the tooltip sets the earliest level that skill can be reached. When the tooltip also states a required level, the later of those two levels is the required level. "
    "That includes closed raids, Atiesh, Ashbringer, and the ids locked in forever_absent.json. "
    "A Premier piece the addon hunts stays on this list. A classic rank piece that Forever does not sell stays off. "
    "A Classes: line on the Forever tooltip is the class lock. Armor type does not open that piece to every class that can wear the armor. "
    "Each cell is the effect alone. A timed stat buff uses that spec's weight. "
    "Proc damage is the extra damage a second. The amount on the tooltip is the same for every spec that fires the proc. Iceblade Hacker's 41 Frost damage is 41 for an Arms warrior and 41 for an Enhancement shaman. A melee chance on hit scores nothing for Beast Mastery or Marksmanship, who use the ranged weapon. A healer gets no points from a damage proc. "
    "A stated internal cooldown caps the procs a minute. A summoned helper is its damage while it is up, spread over the cooldown. "
    "A timed buff is the amount times its uptime, never the full amount. At level 60 a raid fight is 6 minutes 30 seconds, so a cooldown counts the casts that fit in that fight. Healing, absorbs, and restored mana are priced per second. "
    "Levels 1-9 are not listed. The 1-59 columns use the 1-59 weights. The 60 columns use the level-60 weights. "
    "Most 1-59 items are read for leveling and dungeons. Most level 60 items are read for raids. A sub-60 raid piece and a level 60 dungeon piece keep that same split only when the fight is the same. "
    "An area effect counts the target being fought. A nearest ally, a cone, or one extra jump counts two. "
    "A community DPS number, a BiS rank, or a crit equivalent is converted onto these hunt-score points before it is compared with a cell. "
    "A cell that starts with No value says why that spec gets nothing from the effect. "
    "Every number is priced from the tooltip. A line with no stated chance is priced at one proc a minute. Heart of Wyrmthalak is priced at 4 procs a minute. A physical damage dealer scores that Heart at 70. Tanks keep the un-doubled score. Healers and spell casters get nothing from it. "
    "An extra attack is one swing of a strong weapon for that band. A spec that dual wields lands melee hits with both weapons, so a trinket melee proc uses both hit rates. "
    "An attack proc is priced from the attacks that fire it: a melee weapon on its swings, a bow on its shots, and a trinket that procs on melee and ranged attacks on those physical attacks. "
    "Melee and ranged attacks are physical melee and physical ranged. A line that does not state a spell scores nothing for a spell caster. Heart of Wyrmthalak is that case. "
    "Beast Mastery and Marksmanship score a proc that fires on shots. A priest, mage, or warlock scores a wand's own chance on hit, and a chance on hit on a staff fires on staff swings, not on spell casts. "
    "A line that fires on a harmful spell or an attack scores for every damage spec that casts or swings. "
    "Feral and Guardian fire a melee proc in Cat Form and Bear Form. Battle Mage and Shockadin swing, so a physical attack proc still scores for them. A spell caster gets nothing from a proc that needs a physical melee or ranged attack and states no spell. "
    "A damage-over-time tick is multiplied by the number of ticks. A direct hit plus an additional damage-over-time is both amounts. A disease that lasts longer than the fight only counts the part that lands during the fight. When the proc rate is known, a damage-over-time or a buff that can proc again is reduced for the refresh. An unknown rate stays as it is. Instant damage does not overlap. "
    "Target armor reduction is not scored as armor on the wearer. "
    "A decaying spell-damage buff uses half the opening amount. "
    "Dragonkin attack power is counted at one third. "
    "At level 60, when the review score and the procs.py score differ by more than 20, the cell keeps the procs.py score. Levels 1-59 stay on the review estimate."
)
SUGGEST = (
    "Anyone can add a row here. Name the item, the spec, and the band, write the value you want, and say why. "
    "A suggestion does not change the addon. The values above stay as they are until Henrik accepts a change."
)


def live_state(rows):
    """What a rewrite has to keep: the accepted rows by id, and the suggestions."""
    kept, suggestions = {}, []
    if len(rows) < HEADER_ROW:
        return kept, suggestions
    header = [str(cell).strip() for cell in rows[HEADER_ROW - 1]]
    in_box = False
    for row in rows[HEADER_ROW:]:
        if in_box:
            entry = (list(row) + [""] * len(SUGGEST_HEADER))[:len(SUGGEST_HEADER)]
            if any(str(cell).strip() for cell in entry):
                suggestions.append(entry)
        elif str(row[0]).strip() == SUGGEST_HEADER[0]:
            in_box = True
        elif str(row[0]).strip().isdigit() and ACCEPTED in header:
            cells = dict(zip(header, row))
            if str(cells.get(ACCEPTED, "")).strip().lower() in ("yes", "true"):
                kept[int(row[0])] = cells
    return kept, suggestions


def rgb(color):
    return {"red": color["red"], "green": color["green"], "blue": color["blue"]}


def cell_format(bg, fg, bold=False, size=10, wrap=False, align="LEFT"):
    fmt = {
        "backgroundColor": rgb(bg),
        "horizontalAlignment": align,
        "verticalAlignment": "MIDDLE",
        "textFormat": {
            "foregroundColor": rgb(fg),
            "bold": bold,
            "fontSize": size,
            "fontFamily": "Georgia",
        },
    }
    if wrap:
        fmt["wrapStrategy"] = "WRAP"
    return fmt


def accepted_choice(sheet_id, start_row, end_row, column):
    """The Accepted cells take Yes or No and nothing else."""
    return {
        "setDataValidation": {
            "range": {"sheetId": sheet_id, "startRowIndex": start_row, "endRowIndex": end_row,
                      "startColumnIndex": column, "endColumnIndex": column + 1},
            "rule": {
                "condition": {"type": "ONE_OF_LIST",
                              "values": [{"userEnteredValue": "Yes"}, {"userEnteredValue": "No"}]},
                "strict": True, "showCustomUi": True,
            },
        }
    }


def main():
    data = json.loads(REVIEW.read_text(encoding="utf-8"))
    specs = data["specs"]
    header = [
        "Id", "Name", "Slot", "Required level", "On a hunt list",
        "Classes that can wear it", "Effect", "How valued", ACCEPTED,
    ]
    for spec in specs:
        header.append(f"{spec} 1-59")
        header.append(f"{spec} 60")

    client = get_client()
    book = client.open_by_key(SPREADSHEET_ID)
    try:
        sheet = book.worksheet(TAB)
    except Exception as err:
        if type(err).__name__ != "WorksheetNotFound":
            raise
        sheet = None
    # Read the live tab before anything is cleared. A failed read stops here.
    kept, suggestions = live_state(
        sheet.get_all_values(value_render_option="UNFORMATTED_VALUE") if sheet else [])
    gone = sorted(set(kept) - {item["id"] for item in data["items"]})
    if gone:
        raise SystemExit("accepted on the sheet and missing from effect_review.json: "
                         + ", ".join(map(str, gone)))

    body = []
    for item in data["items"]:
        if item["id"] in kept:
            body.append([kept[item["id"]].get(label, "") for label in header])
            continue
        row = [
            item["id"],
            item["name"],
            item["slot"] or "",
            item["rlvl"],
            "Yes" if item.get("onHuntList") else "No",
            ", ".join(CLASS_LABEL.get(c, c) for c in item["classes"]),
            item["effect"],
            item["valued"],
            "No",
        ]
        for spec in specs:
            for band in ("1-59", "60"):
                row.append(item["values"].get(f"{spec} {band}", ""))
        body.append(row)

    # Rows are 1-based in the sheet.
    # 1 title, 2 subtitle, 3 intro, 4 section bar, 5 header, 6.. data
    title_row = 1
    header_row = HEADER_ROW
    first_data = 6
    last_data = first_data + len(body) - 1
    suggest_title = last_data + 2
    suggest_note = suggest_title + 1
    suggest_header = suggest_title + 2
    suggest_first = suggest_header + 1
    suggest_last = suggest_first + max(SUGGEST_ROWS, len(suggestions) + 5) - 1

    if sheet:
        sheet.clear()
    else:
        sheet = book.add_worksheet(
            title=TAB, rows=suggest_last + 5, cols=len(header)
        )

    sheet.resize(rows=suggest_last + 5, cols=len(header))
    sheet.update(range_name="A1", values=[["On use & hit effect items"]], value_input_option="RAW")
    sheet.update(range_name="A2", values=[["GearQuest Forever"]], value_input_option="RAW")
    sheet.update(range_name="A3", values=[[INTRO]], value_input_option="RAW")
    sheet.update(range_name="A4", values=[["EFFECT VALUES"]], value_input_option="RAW")
    sheet.update(range_name="A5", values=[header], value_input_option="RAW")

    # Write the item rows in batches so the request stays small.
    batch = 150
    for start in range(0, len(body), batch):
        chunk = body[start:start + batch]
        row = first_data + start
        sheet.update(range_name=f"A{row}", values=chunk, value_input_option="RAW")

    sheet.update(range_name=f"A{suggest_title}", values=[["SUGGEST A CHANGE"]], value_input_option="RAW")
    sheet.update(range_name=f"A{suggest_note}", values=[[SUGGEST]], value_input_option="RAW")
    sheet.update(
        range_name=f"A{suggest_header}",
        values=[SUGGEST_HEADER],
        value_input_option="RAW",
    )
    if suggestions:
        sheet.update(range_name=f"A{suggest_first}", values=suggestions, value_input_option="RAW")

    sid = sheet.id
    last_col = len(header)
    # clear() leaves merges. A later merge of part of an old merged row fails.
    existing = book.fetch_sheet_metadata({
        "fields": "sheets(properties(sheetId,title),merges)",
    })
    old_merges = []
    for meta_sheet in existing["sheets"]:
        if meta_sheet["properties"]["sheetId"] == sid:
            old_merges = meta_sheet.get("merges") or []
            break
    requests = [
        {"unmergeCells": {"range": merge}}
        for merge in old_merges
    ] + [
        {
            "updateSheetProperties": {
                "properties": {
                    "sheetId": sid,
                    "gridProperties": {"frozenRowCount": header_row, "frozenColumnCount": 0},
                    "tabColor": rgb(GOLD),
                },
                "fields": "gridProperties.frozenRowCount,gridProperties.frozenColumnCount,tabColor",
            }
        },
        {
            "repeatCell": {
                "range": {"sheetId": sid, "startRowIndex": 0, "endRowIndex": suggest_last, "startColumnIndex": 0, "endColumnIndex": last_col},
                "cell": {"userEnteredFormat": cell_format(BG, CREAM, size=10)},
                "fields": "userEnteredFormat",
            }
        },
        {
            "repeatCell": {
                "range": {"sheetId": sid, "startRowIndex": 0, "endRowIndex": 1, "startColumnIndex": 0, "endColumnIndex": last_col},
                "cell": {"userEnteredFormat": cell_format(BG, GOLD, bold=True, size=22)},
                "fields": "userEnteredFormat",
            }
        },
        {
            "repeatCell": {
                "range": {"sheetId": sid, "startRowIndex": 1, "endRowIndex": 2, "startColumnIndex": 0, "endColumnIndex": last_col},
                "cell": {"userEnteredFormat": cell_format(BG, GOLD, bold=True, size=13)},
                "fields": "userEnteredFormat",
            }
        },
        {
            "repeatCell": {
                "range": {"sheetId": sid, "startRowIndex": 2, "endRowIndex": 3, "startColumnIndex": 0, "endColumnIndex": last_col},
                "cell": {"userEnteredFormat": cell_format(BG, MUTED, size=10, wrap=True)},
                "fields": "userEnteredFormat",
            }
        },
        {
            "repeatCell": {
                "range": {"sheetId": sid, "startRowIndex": 3, "endRowIndex": 4, "startColumnIndex": 0, "endColumnIndex": last_col},
                "cell": {"userEnteredFormat": cell_format(BAR, INK, bold=True, size=12, align="LEFT")},
                "fields": "userEnteredFormat",
            }
        },
        {
            "repeatCell": {
                "range": {"sheetId": sid, "startRowIndex": 4, "endRowIndex": 5, "startColumnIndex": 0, "endColumnIndex": last_col},
                "cell": {"userEnteredFormat": cell_format(BG_HEAD, GOLD, bold=True, size=10, wrap=True, align="CENTER")},
                "fields": "userEnteredFormat",
            }
        },
        {
            "repeatCell": {
                "range": {"sheetId": sid, "startRowIndex": first_data - 1, "endRowIndex": last_data, "startColumnIndex": 0, "endColumnIndex": last_col},
                "cell": {"userEnteredFormat": cell_format(BG_ROW, CREAM, size=10, wrap=True)},
                "fields": "userEnteredFormat",
            }
        },
        {
            "repeatCell": {
                "range": {"sheetId": sid, "startRowIndex": suggest_title - 1, "endRowIndex": suggest_title, "startColumnIndex": 0, "endColumnIndex": 7},
                "cell": {"userEnteredFormat": cell_format(GOLD, INK, bold=True, size=14)},
                "fields": "userEnteredFormat",
            }
        },
        {
            "repeatCell": {
                "range": {"sheetId": sid, "startRowIndex": suggest_note - 1, "endRowIndex": suggest_note, "startColumnIndex": 0, "endColumnIndex": 7},
                "cell": {"userEnteredFormat": cell_format(BG, MUTED, size=10, wrap=True)},
                "fields": "userEnteredFormat",
            }
        },
        {
            "repeatCell": {
                "range": {"sheetId": sid, "startRowIndex": suggest_header - 1, "endRowIndex": suggest_header, "startColumnIndex": 0, "endColumnIndex": 7},
                "cell": {"userEnteredFormat": cell_format(BG_HEAD, GOLD, bold=True, size=11)},
                "fields": "userEnteredFormat",
            }
        },
        {
            "repeatCell": {
                "range": {"sheetId": sid, "startRowIndex": suggest_first - 1, "endRowIndex": suggest_last, "startColumnIndex": 0, "endColumnIndex": 7},
                "cell": {"userEnteredFormat": cell_format(BG_ROW, CREAM, size=10, wrap=True)},
                "fields": "userEnteredFormat",
            }
        },
        {
            "mergeCells": {
                "range": {"sheetId": sid, "startRowIndex": 0, "endRowIndex": 1, "startColumnIndex": 0, "endColumnIndex": 8},
                "mergeType": "MERGE_ALL",
            }
        },
        {
            "mergeCells": {
                "range": {"sheetId": sid, "startRowIndex": 2, "endRowIndex": 3, "startColumnIndex": 0, "endColumnIndex": 8},
                "mergeType": "MERGE_ALL",
            }
        },
        {
            "mergeCells": {
                "range": {"sheetId": sid, "startRowIndex": suggest_note - 1, "endRowIndex": suggest_note, "startColumnIndex": 0, "endColumnIndex": 7},
                "mergeType": "MERGE_ALL",
            }
        },
        {
            "updateDimensionProperties": {
                "range": {"sheetId": sid, "dimension": "ROWS", "startIndex": 2, "endIndex": 3},
                "properties": {"pixelSize": 72},
                "fields": "pixelSize",
            }
        },
        {
            "updateDimensionProperties": {
                "range": {"sheetId": sid, "dimension": "ROWS", "startIndex": 4, "endIndex": 5},
                "properties": {"pixelSize": 48},
                "fields": "pixelSize",
            }
        },
        accepted_choice(sid, first_data - 1, last_data, header.index(ACCEPTED)),
        {
            "setBasicFilter": {
                "filter": {
                    "range": {
                        "sheetId": sid,
                        "startRowIndex": header_row - 1,
                        "endRowIndex": last_data,
                        "startColumnIndex": 0,
                        "endColumnIndex": last_col,
                    }
                }
            }
        },
    ]

    widths = {
        0: 70, 1: 220, 2: 90, 3: 80, 4: 90, 5: 200, 6: 420, 7: 110, 8: 90,
    }
    for col in range(9, last_col):
        widths[col] = 168
    for col, width in widths.items():
        requests.append({
            "updateDimensionProperties": {
                "range": {"sheetId": sid, "dimension": "COLUMNS", "startIndex": col, "endIndex": col + 1},
                "properties": {"pixelSize": width},
                "fields": "pixelSize",
            }
        })

    # Lock the whole tab to Henrik. Only the suggestion input rows stay open.
    meta = book.fetch_sheet_metadata({
        "fields": "sheets(properties(sheetId,title),protectedRanges)",
    })
    sheet_meta = next(s for s in meta["sheets"] if s["properties"]["title"] == TAB)
    for prot in sheet_meta.get("protectedRanges") or []:
        requests.append({"deleteProtectedRange": {"protectedRangeId": prot["protectedRangeId"]}})
    requests.append({
        "addProtectedRange": {
            "protectedRange": {
                "range": {"sheetId": sid},
                "description": "Review values. Only Henrik edits these. Suggestions stay in the open box.",
                "editors": {"users": ["henrikjg2@hotmail.com", "henrik.gandlose@gmail.com"]},
                "warningOnly": False,
                "unprotectedRanges": [{
                    "sheetId": sid,
                    "startRowIndex": suggest_first - 1,
                    "endRowIndex": suggest_last,
                    "startColumnIndex": 0,
                    "endColumnIndex": 7,
                }],
            }
        }
    })

    book.batch_update({"requests": requests})
    print(f"wrote {TAB}: {len(body)} items, {last_col} columns, {len(kept)} accepted rows and {len(suggestions)} suggestions kept")
    print(f"suggestion box starts at row {suggest_title}")
    print(f"https://docs.google.com/spreadsheets/d/{SPREADSHEET_ID}/edit")


CLASS_LABEL = {
    "PALADIN": "Paladin", "WARRIOR": "Warrior", "HUNTER": "Hunter",
    "ROGUE": "Rogue", "PRIEST": "Priest", "DRUID": "Druid",
    "SHAMAN": "Shaman", "MAGE": "Mage", "WARLOCK": "Warlock",
}


if __name__ == "__main__":
    main()
