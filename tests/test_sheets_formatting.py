"""Copyright (C) 2021-2026 Katelynn Cadwallader.

This file is part of GoogleAPI-Python.

GoogleAPI-Python is free software; you can redistribute it and/or modify
it under the terms of the GNU General Public License as published by
the Free Software Foundation; either version 3, or (at your option)
any later version.

GoogleAPI-Python is distributed in the hope that it will be useful, but WITHOUT
ANY WARRANTY; without even the implied warranty of MERCHANTABILITY
or FITNESS FOR A PARTICULAR PURPOSE.  See the GNU General Public
License for more details.

You should have received a copy of the GNU General Public License
along with GoogleAPI-Python; see the file COPYING.  If not, write to the Free
Software Foundation, 51 Franklin Street - Fifth Floor, Boston, MA
02110-1301, USA.

"""

# * The SheetsService formatting methods and `column_ranges()`, checked by the exact requests they hand the stub.
#   The A1 and colour helpers are private, so we check them through the requests of `merge_cells()` and `add_highlight()`.

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import pytest

import gap
from gap import (
    SheetsAlignEnum,
    SheetsBorderEnum,
    SheetsNumberFormatEnum,
    SheetsService,
    SheetsVerticalAlignEnum,
    SheetsWrapEnum,
    SpreadsheetTab,
    column_ranges,
)

from .conftest import SPREADSHEET_ID, TAB_ID, batch_requests

if TYPE_CHECKING:
    from .conftest import SheetsRecorder


def rgb(red: int, green: int, blue: int) -> dict[str, Any]:
    # The colour style a hex colour becomes, each channel from 0 to 1.
    return {"rgbColor": {"red": red / 255, "green": green / 255, "blue": blue / 255}}


# column_ranges()


def test_column_ranges_gives_the_cells_under_each_header() -> None:
    assert column_ranges(["Tool", "Brand", "Price"]) == {"Tool": "A2:A", "Brand": "B2:B", "Price": "C2:C"}


def test_column_ranges_starts_at_first_row() -> None:
    assert column_ranges(["Tool", "Price"], first_row=5) == {"Tool": "A5:A", "Price": "B5:B"}


def test_column_ranges_counts_past_column_z() -> None:
    header: list[str] = [f"Header {number}" for number in range(28)]
    assert column_ranges(header)["Header 27"] == "AB2:AB"


def test_column_ranges_refuses_a_duplicate_header() -> None:
    with pytest.raises(ValueError, match="same name"):
        column_ranges(["Tool", "Price", "Tool"])


@pytest.mark.parametrize("first_row", [0, -1])
def test_column_ranges_refuses_first_row_below_1(first_row: int) -> None:
    with pytest.raises(ValueError, match="must be 1 or more"):
        column_ranges(["Tool"], first_row=first_row)


def test_column_ranges_is_exported() -> None:
    assert gap.column_ranges is column_ranges
    assert gap.modules.column_ranges is column_ranges


# A1 notation, read through `merge_cells()`.


@pytest.mark.parametrize(
    ("cells", "grid"),
    [
        ("", {}),
        ("B5", {"startColumnIndex": 1, "endColumnIndex": 2, "startRowIndex": 4, "endRowIndex": 5}),
        ("b5", {"startColumnIndex": 1, "endColumnIndex": 2, "startRowIndex": 4, "endRowIndex": 5}),
        ("A1:C3", {"startColumnIndex": 0, "endColumnIndex": 3, "startRowIndex": 0, "endRowIndex": 3}),
        # A block named from its bottom right reads like Sheets reads it.
        ("C3:A1", {"startColumnIndex": 0, "endColumnIndex": 3, "startRowIndex": 0, "endRowIndex": 3}),
        ("A2:C", {"startColumnIndex": 0, "endColumnIndex": 3, "startRowIndex": 1}),
        ("C", {"startColumnIndex": 2, "endColumnIndex": 3}),
        ("A:E", {"startColumnIndex": 0, "endColumnIndex": 5}),
        ("aa:ab", {"startColumnIndex": 26, "endColumnIndex": 28}),
        ("3", {"startRowIndex": 2, "endRowIndex": 3}),
        ("1:3", {"startRowIndex": 0, "endRowIndex": 3}),
        ("101:", {"startRowIndex": 100}),
    ],
)
def test_a1_forms_become_grid_ranges(
    sheets: SheetsService,
    recorder: SheetsRecorder,
    tab: SpreadsheetTab,
    cells: str,
    grid: dict[str, int],
) -> None:
    sheets.merge_cells(tab=tab, cells=cells)
    assert batch_requests(recorder) == [{"mergeCells": {"range": {"sheetId": TAB_ID, **grid}, "mergeType": "MERGE_ALL"}}]


@pytest.mark.parametrize(
    "cells",
    ["Tools!A1", "A:3", "A1:", "A:C5", "1:B", ":", ":3", "A0", "0:3", "A1:B2:C3", " A1", "$A$1", "A-1", "1A"],
)
def test_a1_refuses_other_forms_before_sending(
    sheets: SheetsService,
    recorder: SheetsRecorder,
    tab: SpreadsheetTab,
    cells: str,
) -> None:
    with pytest.raises(ValueError, match="isn't A1 notation"):
        sheets.merge_cells(tab=tab, cells=cells)
    assert recorder.calls == []


# Hex colours, read through `add_highlight()`.


@pytest.mark.parametrize(
    ("color", "style"),
    [
        ("#B7E1CD", rgb(0xB7, 0xE1, 0xCD)),
        ("#b7e1cd", rgb(0xB7, 0xE1, 0xCD)),
        ("#FA0", rgb(0xFF, 0xAA, 0x00)),
        ("#000", rgb(0, 0, 0)),
        ("#FFFFFF", rgb(255, 255, 255)),
    ],
)
def test_colors_become_rgb_channels(
    sheets: SheetsService,
    recorder: SheetsRecorder,
    tab: SpreadsheetTab,
    color: str,
    style: dict[str, Any],
) -> None:
    sheets.add_highlight(tab=tab, cells="A2:A", color=color)
    assert batch_requests(recorder)[0]["addConditionalFormatRule"]["rule"]["booleanRule"]["format"] == {"backgroundColorStyle": style}


@pytest.mark.parametrize("color", ["B7E1CD", "#B7E1C", "#B7E1CDFF", "#GGGGGG", "red", "", "#"])
def test_colors_refuse_other_forms_before_sending(
    sheets: SheetsService,
    recorder: SheetsRecorder,
    tab: SpreadsheetTab,
    color: str,
) -> None:
    with pytest.raises(ValueError, match="A colour must be"):
        sheets.add_highlight(tab=tab, cells="A2:A", color=color)
    assert recorder.calls == []


# format_cells()


def test_format_cells_sends_each_setting_and_names_it_in_the_mask(
    sheets: SheetsService,
    recorder: SheetsRecorder,
    tab: SpreadsheetTab,
) -> None:
    res: SpreadsheetTab = sheets.format_cells(
        tab=tab,
        cells="A1:E1",
        bold=True,
        italic=False,
        underline=True,
        strikethrough=False,
        font="Roboto Mono",
        font_size=12,
        text_color="#FFFFFF",
        fill_color="#356854",
        align=SheetsAlignEnum.center,
        vertical_align=SheetsVerticalAlignEnum.middle,
        wrap=SheetsWrapEnum.wrap,
        number_format=SheetsNumberFormatEnum.currency,
        pattern='"$"#,##0.00',
    )
    # Every path is a single setting. The number format goes in whole, its type and pattern together.
    fields: list[str] = [
        "userEnteredFormat.backgroundColorStyle",
        "userEnteredFormat.horizontalAlignment",
        "userEnteredFormat.verticalAlignment",
        "userEnteredFormat.wrapStrategy",
        "userEnteredFormat.numberFormat",
        "userEnteredFormat.textFormat.bold",
        "userEnteredFormat.textFormat.italic",
        "userEnteredFormat.textFormat.underline",
        "userEnteredFormat.textFormat.strikethrough",
        "userEnteredFormat.textFormat.fontFamily",
        "userEnteredFormat.textFormat.fontSize",
        "userEnteredFormat.textFormat.foregroundColorStyle",
    ]
    assert batch_requests(recorder) == [
        {
            "repeatCell": {
                "range": {"sheetId": TAB_ID, "startColumnIndex": 0, "endColumnIndex": 5, "startRowIndex": 0, "endRowIndex": 1},
                "cell": {
                    "userEnteredFormat": {
                        "backgroundColorStyle": rgb(0x35, 0x68, 0x54),
                        "horizontalAlignment": "CENTER",
                        "verticalAlignment": "MIDDLE",
                        "wrapStrategy": "WRAP",
                        "numberFormat": {"type": "CURRENCY", "pattern": '"$"#,##0.00'},
                        "textFormat": {
                            "bold": True,
                            "italic": False,
                            "underline": True,
                            "strikethrough": False,
                            "fontFamily": "Roboto Mono",
                            "fontSize": 12,
                            "foregroundColorStyle": rgb(255, 255, 255),
                        },
                    },
                },
                "fields": ",".join(fields),
            },
        },
    ]
    assert isinstance(res, SpreadsheetTab)
    assert res.sheet_id == TAB_ID


def test_format_cells_leaves_none_out_of_the_mask(sheets: SheetsService, recorder: SheetsRecorder, tab: SpreadsheetTab) -> None:
    sheets.format_cells(tab=tab, cells="A:E", bold=False, align=SheetsAlignEnum.left)
    assert batch_requests(recorder) == [
        {
            "repeatCell": {
                "range": {"sheetId": TAB_ID, "startColumnIndex": 0, "endColumnIndex": 5},
                "cell": {"userEnteredFormat": {"horizontalAlignment": "LEFT", "textFormat": {"bold": False}}},
                "fields": "userEnteredFormat.horizontalAlignment,userEnteredFormat.textFormat.bold",
            },
        },
    ]


def test_format_cells_without_text_settings_sends_no_text_format(
    sheets: SheetsService,
    recorder: SheetsRecorder,
    tab: SpreadsheetTab,
) -> None:
    sheets.format_cells(tab=tab, cells="C2:C", number_format=SheetsNumberFormatEnum.date)
    assert batch_requests(recorder) == [
        {
            "repeatCell": {
                "range": {"sheetId": TAB_ID, "startColumnIndex": 2, "endColumnIndex": 3, "startRowIndex": 1},
                "cell": {"userEnteredFormat": {"numberFormat": {"type": "DATE"}}},
                "fields": "userEnteredFormat.numberFormat",
            },
        },
    ]


def test_format_cells_defaults_to_the_whole_tab(sheets: SheetsService, recorder: SheetsRecorder, tab: SpreadsheetTab) -> None:
    sheets.format_cells(tab=tab, italic=True)
    assert batch_requests(recorder)[0]["repeatCell"]["range"] == {"sheetId": TAB_ID}


def test_format_cells_with_no_settings_sends_nothing(sheets: SheetsService, recorder: SheetsRecorder, tab: SpreadsheetTab) -> None:
    assert sheets.format_cells(tab=tab, cells="A:E") is tab
    assert recorder.calls == []


def test_format_cells_refuses_pattern_without_number_format(
    sheets: SheetsService,
    recorder: SheetsRecorder,
    tab: SpreadsheetTab,
) -> None:
    with pytest.raises(ValueError, match="needs a `number_format`"):
        sheets.format_cells(tab=tab, cells="C2:C", pattern="m/d/yyyy")
    assert recorder.calls == []


# Data validation.


def test_add_checkboxes_sets_a_boolean_rule(sheets: SheetsService, recorder: SheetsRecorder, tab: SpreadsheetTab) -> None:
    res: SpreadsheetTab = sheets.add_checkboxes(tab=tab, cells="D2:D")
    assert batch_requests(recorder) == [
        {
            "setDataValidation": {
                "range": {"sheetId": TAB_ID, "startColumnIndex": 3, "endColumnIndex": 4, "startRowIndex": 1},
                "rule": {"condition": {"type": "BOOLEAN"}},
            },
        },
    ]
    assert isinstance(res, SpreadsheetTab)


@pytest.mark.parametrize("strict", [False, True])
def test_add_dropdown_sets_a_list_rule_that_shows_its_list(
    sheets: SheetsService,
    recorder: SheetsRecorder,
    tab: SpreadsheetTab,
    strict: bool,
) -> None:
    sheets.add_dropdown(tab=tab, cells="E2:E", options=["Ordered", "Arrived"], strict=strict)
    assert batch_requests(recorder) == [
        {
            "setDataValidation": {
                "range": {"sheetId": TAB_ID, "startColumnIndex": 4, "endColumnIndex": 5, "startRowIndex": 1},
                "rule": {
                    "condition": {"type": "ONE_OF_LIST", "values": [{"userEnteredValue": "Ordered"}, {"userEnteredValue": "Arrived"}]},
                    "showCustomUi": True,
                    "strict": strict,
                },
            },
        },
    ]


def test_add_dropdown_is_not_strict_by_default(sheets: SheetsService, recorder: SheetsRecorder, tab: SpreadsheetTab) -> None:
    sheets.add_dropdown(tab=tab, cells="E2:E", options=["Ordered"])
    assert batch_requests(recorder)[0]["setDataValidation"]["rule"]["strict"] is False


def test_add_dropdown_refuses_empty_options(sheets: SheetsService, recorder: SheetsRecorder, tab: SpreadsheetTab) -> None:
    with pytest.raises(ValueError, match="at least 1 entry"):
        sheets.add_dropdown(tab=tab, cells="E2:E", options=[])
    assert recorder.calls == []


def test_clear_validation_sends_no_rule(sheets: SheetsService, recorder: SheetsRecorder, tab: SpreadsheetTab) -> None:
    sheets.clear_validation(tab=tab, cells="D2:D")
    assert batch_requests(recorder) == [
        {"setDataValidation": {"range": {"sheetId": TAB_ID, "startColumnIndex": 3, "endColumnIndex": 4, "startRowIndex": 1}}},
    ]


# Banding.


def test_add_banding_bands_the_whole_tab_by_default(sheets: SheetsService, recorder: SheetsRecorder, tab: SpreadsheetTab) -> None:
    res: SpreadsheetTab = sheets.add_banding(tab=tab)
    assert [name for name, _ in recorder.calls] == ["spreadsheets.batchUpdate"]
    assert batch_requests(recorder) == [
        {
            "addBanding": {
                "bandedRange": {
                    "range": {"sheetId": TAB_ID},
                    "rowProperties": {
                        "firstBandColorStyle": rgb(255, 255, 255),
                        "secondBandColorStyle": rgb(0xF3, 0xF3, 0xF3),
                        "headerColorStyle": rgb(0xBD, 0xBD, 0xBD),
                    },
                },
            },
        },
    ]
    assert isinstance(res, SpreadsheetTab)


def test_add_banding_without_header_and_with_footer(sheets: SheetsService, recorder: SheetsRecorder, tab: SpreadsheetTab) -> None:
    sheets.add_banding(tab=tab, cells="A1:E20", header_color=None, first_color="#FFF", second_color="#F6F8F9", footer_color="#356854")
    assert batch_requests(recorder) == [
        {
            "addBanding": {
                "bandedRange": {
                    "range": {"sheetId": TAB_ID, "startColumnIndex": 0, "endColumnIndex": 5, "startRowIndex": 0, "endRowIndex": 20},
                    "rowProperties": {
                        "firstBandColorStyle": rgb(255, 255, 255),
                        "secondBandColorStyle": rgb(0xF6, 0xF8, 0xF9),
                        "footerColorStyle": rgb(0x35, 0x68, 0x54),
                    },
                },
            },
        },
    ]


def test_add_banding_replace_reads_then_deletes_and_adds_in_one_request(
    sheets: SheetsService,
    recorder: SheetsRecorder,
    tab: SpreadsheetTab,
) -> None:
    # The API leaves out an ID of 0, so the first tab's `sheetId` and a banding ID of 0 are both missing here.
    recorder.spreadsheet["sheets"] = [
        {"properties": {}, "bandedRanges": [{"bandedRangeId": 11}]},
        {"properties": {"sheetId": TAB_ID}, "bandedRanges": [{"bandedRangeId": 21}, {}]},
    ]
    sheets.add_banding(tab=tab, replace=True)
    assert [name for name, _ in recorder.calls] == ["spreadsheets.get", "spreadsheets.batchUpdate"]
    assert recorder.calls[0][1] == {
        "spreadsheetId": SPREADSHEET_ID,
        "fields": "sheets(properties.sheetId,bandedRanges.bandedRangeId)",
    }
    requests: list[dict[str, Any]] = batch_requests(recorder)
    assert requests[:2] == [{"deleteBanding": {"bandedRangeId": 21}}, {"deleteBanding": {"bandedRangeId": 0}}]
    assert list(requests[2]) == ["addBanding"]
    assert len(requests) == 3


def test_add_banding_replace_on_the_first_tab_reads_its_missing_id_as_0(sheets: SheetsService, recorder: SheetsRecorder) -> None:
    recorder.spreadsheet["sheets"] = [{"properties": {}, "bandedRanges": [{"bandedRangeId": 11}]}]
    first_tab: SpreadsheetTab = SpreadsheetTab(spreadsheet_id=SPREADSHEET_ID, sheetId=0, title="Tools")
    sheets.add_banding(tab=first_tab, replace=True)
    assert batch_requests(recorder)[0] == {"deleteBanding": {"bandedRangeId": 11}}


def test_add_banding_refuses_a_bad_colour_before_reading(sheets: SheetsService, recorder: SheetsRecorder, tab: SpreadsheetTab) -> None:
    with pytest.raises(ValueError, match="A colour must be"):
        sheets.add_banding(tab=tab, footer_color="green", replace=True)
    assert recorder.calls == []


# Borders.


def test_add_borders_draws_outer_and_a_named_side_wins(sheets: SheetsService, recorder: SheetsRecorder, tab: SpreadsheetTab) -> None:
    sheets.add_borders(
        tab=tab,
        cells="A1:E20",
        outer=SheetsBorderEnum.solid_medium,
        bottom=SheetsBorderEnum.double,
        inner_vertical=SheetsBorderEnum.solid,
    )
    black: dict[str, Any] = rgb(0, 0, 0)
    assert batch_requests(recorder) == [
        {
            "updateBorders": {
                "range": {"sheetId": TAB_ID, "startColumnIndex": 0, "endColumnIndex": 5, "startRowIndex": 0, "endRowIndex": 20},
                "top": {"style": "SOLID_MEDIUM", "colorStyle": black},
                "bottom": {"style": "DOUBLE", "colorStyle": black},
                "left": {"style": "SOLID_MEDIUM", "colorStyle": black},
                "right": {"style": "SOLID_MEDIUM", "colorStyle": black},
                "innerVertical": {"style": "SOLID", "colorStyle": black},
            },
        },
    ]


def test_add_borders_sends_only_the_sides_given(sheets: SheetsService, recorder: SheetsRecorder, tab: SpreadsheetTab) -> None:
    sheets.add_borders(tab=tab, cells="1", bottom=SheetsBorderEnum.none, inner_horizontal=SheetsBorderEnum.dotted, color="#999")
    grey: dict[str, Any] = rgb(0x99, 0x99, 0x99)
    assert batch_requests(recorder) == [
        {
            "updateBorders": {
                "range": {"sheetId": TAB_ID, "startRowIndex": 0, "endRowIndex": 1},
                "bottom": {"style": "NONE", "colorStyle": grey},
                "innerHorizontal": {"style": "DOTTED", "colorStyle": grey},
            },
        },
    ]


def test_add_borders_with_no_sides_sends_nothing(sheets: SheetsService, recorder: SheetsRecorder, tab: SpreadsheetTab) -> None:
    assert sheets.add_borders(tab=tab, cells="A1:E20") is tab
    assert recorder.calls == []


# Column widths.


def test_set_column_widths_sends_one_change_per_key(sheets: SheetsService, recorder: SheetsRecorder, tab: SpreadsheetTab) -> None:
    res: SpreadsheetTab = sheets.set_column_widths(tab=tab, widths={"A": 222, "c:d": 80})
    assert batch_requests(recorder) == [
        {
            "updateDimensionProperties": {
                "range": {"sheetId": TAB_ID, "dimension": "COLUMNS", "startIndex": 0, "endIndex": 1},
                "properties": {"pixelSize": 222},
                "fields": "pixelSize",
            },
        },
        {
            "updateDimensionProperties": {
                "range": {"sheetId": TAB_ID, "dimension": "COLUMNS", "startIndex": 2, "endIndex": 4},
                "properties": {"pixelSize": 80},
                "fields": "pixelSize",
            },
        },
    ]
    assert isinstance(res, SpreadsheetTab)


def test_set_column_widths_with_no_widths_sends_nothing(sheets: SheetsService, recorder: SheetsRecorder, tab: SpreadsheetTab) -> None:
    assert sheets.set_column_widths(tab=tab, widths={}) is tab
    assert recorder.calls == []


@pytest.mark.parametrize(
    ("widths", "message"),
    [
        ({"A1": 100}, "must be a column's letters"),
        ({"A2:C": 100}, "must be a column's letters"),
        ({"3": 100}, "must be a column's letters"),
        ({"": 100}, "must be a column's letters"),
        ({"Tools!A": 100}, "isn't A1 notation"),
        ({"A": 0}, "1 pixel or more"),
        ({"A": 100, "B": -5}, "1 pixel or more"),
    ],
)
def test_set_column_widths_refuses_bad_widths(
    sheets: SheetsService,
    recorder: SheetsRecorder,
    tab: SpreadsheetTab,
    widths: dict[str, int],
    message: str,
) -> None:
    with pytest.raises(ValueError, match=message):
        sheets.set_column_widths(tab=tab, widths=widths)
    assert recorder.calls == []


# Highlight, merge and clear.


def test_add_highlight_adds_a_not_blank_rule(sheets: SheetsService, recorder: SheetsRecorder, tab: SpreadsheetTab) -> None:
    res: SpreadsheetTab = sheets.add_highlight(tab=tab, cells="A2:A")
    assert batch_requests(recorder) == [
        {
            "addConditionalFormatRule": {
                "rule": {
                    "ranges": [{"sheetId": TAB_ID, "startColumnIndex": 0, "endColumnIndex": 1, "startRowIndex": 1}],
                    "booleanRule": {
                        "condition": {"type": "NOT_BLANK"},
                        "format": {"backgroundColorStyle": rgb(0xB7, 0xE1, 0xCD)},
                    },
                },
            },
        },
    ]
    assert isinstance(res, SpreadsheetTab)


def test_merge_cells_merges_all(sheets: SheetsService, recorder: SheetsRecorder, tab: SpreadsheetTab) -> None:
    res: SpreadsheetTab = sheets.merge_cells(tab=tab, cells="A1:E1")
    assert batch_requests(recorder) == [
        {
            "mergeCells": {
                "range": {"sheetId": TAB_ID, "startColumnIndex": 0, "endColumnIndex": 5, "startRowIndex": 0, "endRowIndex": 1},
                "mergeType": "MERGE_ALL",
            },
        },
    ]
    assert isinstance(res, SpreadsheetTab)


def test_clear_format_resets_the_whole_user_entered_format(
    sheets: SheetsService,
    recorder: SheetsRecorder,
    tab: SpreadsheetTab,
) -> None:
    sheets.clear_format(tab=tab, cells="A2:E")
    assert batch_requests(recorder) == [
        {
            "repeatCell": {
                "range": {"sheetId": TAB_ID, "startColumnIndex": 0, "endColumnIndex": 5, "startRowIndex": 1},
                "cell": {},
                "fields": "userEnteredFormat",
            },
        },
    ]


# A tab built by hand carries no spreadsheet ID. The formatting methods refuse it before sending anything.


@pytest.mark.parametrize(
    ("method", "arguments"),
    [
        ("format_cells", {"bold": True}),
        ("add_checkboxes", {"cells": "D2:D"}),
        ("add_dropdown", {"cells": "E2:E", "options": ["Ordered"]}),
        ("clear_validation", {"cells": "D2:D"}),
        ("add_banding", {}),
        ("add_banding", {"replace": True}),
        ("add_borders", {"cells": "A1:E5", "outer": SheetsBorderEnum.solid}),
        ("set_column_widths", {"widths": {"A": 222}}),
        ("add_highlight", {"cells": "A2:A"}),
        ("merge_cells", {"cells": "A1:E1"}),
        ("clear_format", {"cells": "A2:E"}),
    ],
)
def test_formatting_methods_refuse_a_hand_built_tab(
    sheets: SheetsService,
    recorder: SheetsRecorder,
    method: str,
    arguments: dict[str, Any],
) -> None:
    with pytest.raises(ValueError, match="has no `spreadsheet_id`"):
        getattr(sheets, method)(tab=SpreadsheetTab(sheetId=TAB_ID, title="Tools"), **arguments)
    assert recorder.calls == []


# The enums send the API's own constants.


@pytest.mark.parametrize(
    ("member", "value"),
    [
        (SheetsAlignEnum.left, "LEFT"),
        (SheetsAlignEnum.center, "CENTER"),
        (SheetsAlignEnum.right, "RIGHT"),
        (SheetsVerticalAlignEnum.middle, "MIDDLE"),
        (SheetsWrapEnum.overflow, "OVERFLOW_CELL"),
        (SheetsWrapEnum.clip, "CLIP"),
        (SheetsNumberFormatEnum.date_time, "DATE_TIME"),
        (SheetsBorderEnum.solid_medium, "SOLID_MEDIUM"),
        (SheetsBorderEnum.none, "NONE"),
    ],
)
def test_formatting_enum_values(member: str, value: str) -> None:
    assert member == value
