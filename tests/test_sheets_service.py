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

# * The SheetsService methods, checked by the exact requests they hand the stub.

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import pytest

from gap import SheetsService, SheetsValueInputEnum, SheetsValueRenderEnum, Spreadsheet, SpreadsheetTab, SpreadsheetUpdate

from .conftest import SPREADSHEET_ID, TAB_ID

if TYPE_CHECKING:
    from .conftest import SheetsRecorder


def frozen_tab(frozen_rows: int) -> SpreadsheetTab:
    return SpreadsheetTab(
        spreadsheet_id=SPREADSHEET_ID,
        sheetId=TAB_ID,
        title="Tools",
        gridProperties={"rowCount": 1000, "frozenRowCount": frozen_rows},
    )


def batch_requests(recorder: SheetsRecorder) -> list[dict[str, Any]]:
    # The requests of the only batchUpdate sent, after checking its spreadsheet ID and `includeSpreadsheetInResponse`.
    batch_calls: list[dict[str, Any]] = [kwargs for name, kwargs in recorder.calls if name == "spreadsheets.batchUpdate"]
    assert len(batch_calls) == 1
    assert batch_calls[0]["spreadsheetId"] == SPREADSHEET_ID
    assert batch_calls[0]["body"]["includeSpreadsheetInResponse"] is True
    return batch_calls[0]["body"]["requests"]


# Delete rows.


def test_delete_rows_sends_one_delete_dimension(sheets: SheetsService, recorder: SheetsRecorder, tab: SpreadsheetTab) -> None:
    res: SpreadsheetTab = sheets.delete_rows(tab=tab, start=5, count=2)
    assert batch_requests(recorder) == [
        {"deleteDimension": {"range": {"sheetId": TAB_ID, "dimension": "ROWS", "startIndex": 4, "endIndex": 6}}},
    ]
    assert isinstance(res, SpreadsheetTab)
    assert res.spreadsheet_id == SPREADSHEET_ID


def test_delete_rows_deletes_one_row_by_default(sheets: SheetsService, recorder: SheetsRecorder, tab: SpreadsheetTab) -> None:
    sheets.delete_rows(tab=tab, start=1)
    assert batch_requests(recorder) == [
        {"deleteDimension": {"range": {"sheetId": TAB_ID, "dimension": "ROWS", "startIndex": 0, "endIndex": 1}}},
    ]


@pytest.mark.parametrize(("start", "count"), [(0, 1), (-3, 1), (2, 0), (2, -1)])
def test_delete_rows_refuses_start_or_count_below_1(
    sheets: SheetsService,
    recorder: SheetsRecorder,
    tab: SpreadsheetTab,
    start: int,
    count: int,
) -> None:
    with pytest.raises(ValueError, match="must be 1 or more"):
        sheets.delete_rows(tab=tab, start=start, count=count)
    assert recorder.calls == []


def test_delete_rows_with_numbers_deletes_from_the_bottom_up_once_each(
    sheets: SheetsService,
    recorder: SheetsRecorder,
    tab: SpreadsheetTab,
) -> None:
    sheets.delete_rows(tab=tab, numbers=[3, 9, 7, 9])
    assert batch_requests(recorder) == [
        {"deleteDimension": {"range": {"sheetId": TAB_ID, "dimension": "ROWS", "startIndex": first - 1, "endIndex": first}}}
        for first in (9, 7, 3)
    ]


def test_delete_rows_with_no_numbers_sends_nothing(sheets: SheetsService, recorder: SheetsRecorder, tab: SpreadsheetTab) -> None:
    assert sheets.delete_rows(tab=tab, numbers=[]) is tab
    assert recorder.calls == []


@pytest.mark.parametrize(
    ("arguments", "message"),
    [
        ({}, "Pass `start` for a block of rows"),
        ({"start": 2, "numbers": [3]}, "either"),
        ({"numbers": [4, 0]}, "must be 1 or more"),
    ],
)
def test_delete_rows_refuses_bad_row_arguments(
    sheets: SheetsService,
    recorder: SheetsRecorder,
    tab: SpreadsheetTab,
    arguments: dict[str, Any],
    message: str,
) -> None:
    with pytest.raises(ValueError, match=message):
        sheets.delete_rows(tab=tab, **arguments)
    assert recorder.calls == []


# Insert rows.


@pytest.mark.parametrize(
    ("frozen_rows", "start", "inherit_from_before"),
    [
        # Row 1 has no row above it.
        (0, 1, False),
        (0, 2, True),
        (0, 5, True),
        # The row above is frozen, so the new rows copy the row below.
        (1, 2, False),
        (2, 3, False),
        (2, 2, False),
        # The row above sits under the frozen rows.
        (1, 3, True),
        (2, 4, True),
    ],
)
def test_insert_rows_inherits_from_the_row_above_unless_it_is_frozen(
    sheets: SheetsService,
    recorder: SheetsRecorder,
    frozen_rows: int,
    start: int,
    inherit_from_before: bool,
) -> None:
    sheets.insert_rows(tab=frozen_tab(frozen_rows=frozen_rows), start=start)
    assert batch_requests(recorder) == [
        {
            "insertDimension": {
                "range": {"sheetId": TAB_ID, "dimension": "ROWS", "startIndex": start - 1, "endIndex": start},
                "inheritFromBefore": inherit_from_before,
            },
        },
    ]


def test_insert_rows_without_frozen_rows_key_inherits_from_above(
    sheets: SheetsService,
    recorder: SheetsRecorder,
    tab: SpreadsheetTab,
) -> None:
    sheets.insert_rows(tab=tab, start=3, count=4)
    assert batch_requests(recorder) == [
        {
            "insertDimension": {
                "range": {"sheetId": TAB_ID, "dimension": "ROWS", "startIndex": 2, "endIndex": 6},
                "inheritFromBefore": True,
            },
        },
    ]
    # Empty rows send no values write.
    assert [name for name, _ in recorder.calls] == ["spreadsheets.batchUpdate"]


def test_insert_rows_without_inherit_format_clears_format_and_validation(
    sheets: SheetsService,
    recorder: SheetsRecorder,
    tab: SpreadsheetTab,
) -> None:
    res: SpreadsheetTab = sheets.insert_rows(tab=tab, start=4, count=2, inherit_format=False)
    new_rows: dict[str, int] = {"sheetId": TAB_ID, "startRowIndex": 3, "endRowIndex": 5}
    assert batch_requests(recorder) == [
        {
            "insertDimension": {
                "range": {"sheetId": TAB_ID, "dimension": "ROWS", "startIndex": 3, "endIndex": 5},
                "inheritFromBefore": True,
            },
        },
        {"repeatCell": {"range": new_rows, "cell": {}, "fields": "userEnteredFormat"}},
        {"setDataValidation": {"range": new_rows}},
    ]
    assert isinstance(res, SpreadsheetTab)


def test_insert_rows_with_rows_inserts_then_writes(sheets: SheetsService, recorder: SheetsRecorder, tab: SpreadsheetTab) -> None:
    rows: list[list[str | int | float | bool]] = [["Drop light", 25.5, False], ["Socket set", 60, True]]
    # `count` is ignored when `rows` is given.
    sheets.insert_rows(tab=tab, start=3, rows=rows, count=9)
    assert [name for name, _ in recorder.calls] == ["spreadsheets.batchUpdate", "values.update"]
    assert batch_requests(recorder) == [
        {
            "insertDimension": {
                "range": {"sheetId": TAB_ID, "dimension": "ROWS", "startIndex": 2, "endIndex": 4},
                "inheritFromBefore": True,
            },
        },
    ]
    assert recorder.calls[1][1] == {
        "spreadsheetId": SPREADSHEET_ID,
        "range": "'Tools'!A3",
        "valueInputOption": "USER_ENTERED",
        "body": {"values": rows},
    }


def test_insert_rows_passes_value_input(sheets: SheetsService, recorder: SheetsRecorder, tab: SpreadsheetTab) -> None:
    sheets.insert_rows(tab=tab, start=2, rows=[["=SUM(B2:B4)"]], value_input=SheetsValueInputEnum.raw)
    assert recorder.calls[1][1]["valueInputOption"] == "RAW"


def test_insert_rows_with_rows_ignores_count_below_1(sheets: SheetsService, recorder: SheetsRecorder, tab: SpreadsheetTab) -> None:
    sheets.insert_rows(tab=tab, start=2, rows=[["Drop light"]], count=0)
    assert batch_requests(recorder)[0]["insertDimension"]["range"]["endIndex"] == 2


@pytest.mark.parametrize(
    ("start", "rows", "count", "message"),
    [
        (0, None, 1, "`start` must be 1 or more"),
        (-1, [["Drop light"]], 1, "`start` must be 1 or more"),
        (2, None, 0, "`count` must be 1 or more"),
        (2, None, -2, "`count` must be 1 or more"),
        (2, [], 1, "`rows` must hold at least 1 row"),
    ],
)
def test_insert_rows_refuses_bad_arguments(
    sheets: SheetsService,
    recorder: SheetsRecorder,
    tab: SpreadsheetTab,
    start: int,
    rows: list[list[str | int | float | bool]] | None,
    count: int,
    message: str,
) -> None:
    with pytest.raises(ValueError, match=message):
        sheets.insert_rows(tab=tab, start=start, rows=rows, count=count)
    assert recorder.calls == []


# Tabs.


def test_rename_tab_sends_title_only_and_returns_renamed_tab(
    sheets: SheetsService,
    recorder: SheetsRecorder,
    tab: SpreadsheetTab,
) -> None:
    recorder.spreadsheet["sheets"] = [
        {"properties": {"sheetId": 3, "title": "Other", "index": 0}},
        {"properties": {"sheetId": TAB_ID, "title": "Garage Tools", "index": 1, "gridProperties": {"frozenRowCount": 1}}},
    ]
    renamed: SpreadsheetTab = sheets.rename_tab(tab=tab, title="Garage Tools")
    assert batch_requests(recorder) == [
        {"updateSheetProperties": {"properties": {"sheetId": TAB_ID, "title": "Garage Tools"}, "fields": "title"}},
    ]
    assert renamed.title == "Garage Tools"
    assert renamed.sheet_id == TAB_ID
    assert renamed.spreadsheet_id == SPREADSHEET_ID
    assert renamed.a1("A1") == "'Garage Tools'!A1"
    # The old tab object keeps the old name.
    assert tab.title == "Tools"


def test_rename_tab_raises_when_response_lacks_tab(sheets: SheetsService, recorder: SheetsRecorder, tab: SpreadsheetTab) -> None:
    recorder.spreadsheet["sheets"] = [{"properties": {"sheetId": 3, "title": "Other"}}]
    with pytest.raises(ValueError, match="Unexpected response"):
        sheets.rename_tab(tab=tab, title="Garage Tools")


def test_delete_tab_sends_delete_sheet(sheets: SheetsService, recorder: SheetsRecorder, tab: SpreadsheetTab) -> None:
    res: Spreadsheet = sheets.delete_tab(tab=tab)
    assert batch_requests(recorder) == [{"deleteSheet": {"sheetId": TAB_ID}}]
    assert isinstance(res, Spreadsheet)


# Values.


@pytest.mark.parametrize("value", ["Socket set", 60, 25.5, True])
def test_update_cell_writes_one_cell(
    sheets: SheetsService,
    recorder: SheetsRecorder,
    tab: SpreadsheetTab,
    value: str | float | bool,
) -> None:
    res: SpreadsheetUpdate = sheets.update_cell(tab=tab, cell="D3", value=value)
    assert recorder.calls == [
        (
            "values.update",
            {
                "spreadsheetId": SPREADSHEET_ID,
                "range": "'Tools'!D3",
                "valueInputOption": "USER_ENTERED",
                "body": {"values": [[value]]},
            },
        ),
    ]
    assert res.updated_range == "'Tools'!D3"
    assert res.updated_cells == 1


def test_update_cell_passes_value_input(sheets: SheetsService, recorder: SheetsRecorder, tab: SpreadsheetTab) -> None:
    sheets.update_cell(tab=tab, cell="A1", value="=1+1", value_input=SheetsValueInputEnum.raw)
    assert recorder.calls[0][1]["valueInputOption"] == "RAW"


# Update several cells.


def test_update_cells_writes_every_cell_in_one_request(sheets: SheetsService, recorder: SheetsRecorder, tab: SpreadsheetTab) -> None:
    res: list[SpreadsheetUpdate] = sheets.update_cells(tab=tab, cells={"C2": True, "C5": False, "A9": "Saw"})
    assert [name for name, _ in recorder.calls] == ["values.batchUpdate"]
    kwargs: dict[str, Any] = recorder.calls[0][1]
    assert kwargs["spreadsheetId"] == SPREADSHEET_ID
    assert kwargs["body"] == {
        "valueInputOption": "USER_ENTERED",
        "data": [
            {"range": "'Tools'!C2", "values": [[True]]},
            {"range": "'Tools'!C5", "values": [[False]]},
            {"range": "'Tools'!A9", "values": [["Saw"]]},
        ],
    }
    assert [update.updated_range for update in res] == ["'Tools'!C2", "'Tools'!C5", "'Tools'!A9"]


def test_update_cells_passes_value_input(sheets: SheetsService, recorder: SheetsRecorder, tab: SpreadsheetTab) -> None:
    sheets.update_cells(tab=tab, cells={"A1": "=1+1"}, value_input=SheetsValueInputEnum.raw)
    assert recorder.calls[0][1]["body"]["valueInputOption"] == "RAW"


def test_update_cells_with_no_cells_sends_nothing(sheets: SheetsService, recorder: SheetsRecorder, tab: SpreadsheetTab) -> None:
    assert sheets.update_cells(tab=tab, cells={}) == []
    assert recorder.calls == []


# The methods that change a tab return it as the spreadsheet now has it.


def test_format_header_returns_the_tab_with_its_frozen_row(
    sheets: SheetsService,
    recorder: SheetsRecorder,
    tab: SpreadsheetTab,
) -> None:
    recorder.spreadsheet["sheets"][0]["properties"]["gridProperties"]["frozenRowCount"] = 1
    res: SpreadsheetTab = sheets.format_header(tab=tab)
    assert isinstance(res, SpreadsheetTab)
    assert res.sheet_id == TAB_ID
    assert res.spreadsheet_id == SPREADSHEET_ID
    assert res.grid_properties.get("frozenRowCount") == 1


def test_fit_columns_returns_the_tab(sheets: SheetsService, tab: SpreadsheetTab) -> None:
    res: SpreadsheetTab = sheets.fit_columns(tab=tab)
    assert isinstance(res, SpreadsheetTab)
    assert res.sheet_id == TAB_ID


def test_get_values_reads_unformatted_by_default(sheets: SheetsService, recorder: SheetsRecorder, tab: SpreadsheetTab) -> None:
    recorder.values = [["Tool", "Price"], ["Drop light", 25.5]]
    rows = sheets.get_values(tab=tab, cells="A:B")
    assert recorder.calls[0][1]["valueRenderOption"] == SheetsValueRenderEnum.unformatted.value == "UNFORMATTED_VALUE"
    assert recorder.calls[0][1]["range"] == "'Tools'!A:B"
    assert rows.find_row(column="Tool", value="Drop light") == 2


# A tab built by hand carries no spreadsheet ID. The row, tab and cell methods refuse it before sending anything.


@pytest.mark.parametrize(
    ("method", "arguments"),
    [
        ("delete_rows", {"start": 2}),
        ("insert_rows", {"start": 2}),
        ("insert_rows", {"start": 2, "rows": [["Drop light"]]}),
        ("rename_tab", {"title": "Garage"}),
        ("delete_tab", {}),
        ("update_cell", {"cell": "A1", "value": 1}),
    ],
)
def test_methods_refuse_a_hand_built_tab(
    sheets: SheetsService,
    recorder: SheetsRecorder,
    method: str,
    arguments: dict[str, Any],
) -> None:
    with pytest.raises(ValueError, match="has no `spreadsheet_id`"):
        getattr(sheets, method)(tab=SpreadsheetTab(sheetId=TAB_ID, title="Tools"), **arguments)
    assert recorder.calls == []
