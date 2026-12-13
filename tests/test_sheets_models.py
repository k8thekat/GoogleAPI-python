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

# * The Sheets data models and `column_letter()`, built straight from response shaped dicts.

from __future__ import annotations

from typing import Any

import pytest

import gap
from gap import SheetsValueRenderEnum, SpreadsheetTab, SpreadsheetValues, column_letter

TOOLS: list[list[Any]] = [
    ["Tool", "Price", "Bought"],
    ["Drop light", 25.5, False],
    [" Socket set ", 60, True],
    ["Drop light", 30, True],
]


# column_letter()


@pytest.mark.parametrize(
    ("index", "letters"),
    [(0, "A"), (1, "B"), (25, "Z"), (26, "AA"), (27, "AB"), (51, "AZ"), (52, "BA"), (701, "ZZ"), (702, "AAA"), (16383, "XFD")],
)
def test_column_letter(index: int, letters: str) -> None:
    assert column_letter(index) == letters


@pytest.mark.parametrize("index", [-1, -26])
def test_column_letter_refuses_a_negative_index(index: int) -> None:
    with pytest.raises(ValueError, match="must be 0 or more"):
        column_letter(index)


def test_column_letter_is_exported() -> None:
    assert gap.column_letter is column_letter
    assert gap.modules.column_letter is column_letter
    assert "column_letter" in gap.modules.__all__


# SpreadsheetValues.find_row()


@pytest.mark.parametrize(
    ("range_read", "first_row"),
    [
        ("'Tools'!A1:C4", 1),
        ("'Tools'!A5:C", 5),
        ("'Tools'!B12:D20", 12),
        ("'Tools'!A:C", 1),
        ("'Tools'!5:9", 5),
        ("Tools!A3:C", 3),
        # A bare tab name reads from row 1, even with digits or a "!" in the name.
        ("Tools", 1),
        ("'Tools 2024'", 1),
        ("'Bang!'", 1),
        # A quoted name can hold a "!" and a doubled apostrophe.
        ("'Kat''s !Tools'!A7:C", 7),
        ("'A1!B2'!C9:D", 9),
        ("'Kat''s !Tools 3'!A:C", 1),
    ],
)
def test_find_row_offsets_by_the_first_row_read(range_read: str, first_row: int) -> None:
    rows: SpreadsheetValues = SpreadsheetValues(range=range_read, values=TOOLS)
    # "Socket set" sits 2 rows below the header.
    assert rows.find_row(column="Tool", value="Socket set") == first_row + 2


def test_find_row_returns_the_first_match() -> None:
    rows: SpreadsheetValues = SpreadsheetValues(range="'Tools'!A1:C4", values=TOOLS)
    assert rows.find_row(column="Tool", value="Drop light") == 2


def test_find_row_strips_whitespace_and_keeps_case() -> None:
    rows: SpreadsheetValues = SpreadsheetValues(range="'Tools'!A1:C4", values=TOOLS)
    assert rows.find_row(column="Tool", value="  Socket set") == 3
    assert rows.find_row(column="Tool", value="socket set") is None


def test_find_row_matches_numbers_and_bools() -> None:
    rows: SpreadsheetValues = SpreadsheetValues(range="'Tools'!A1:C4", values=TOOLS)
    assert rows.find_row(column="Price", value=60) == 3
    assert rows.find_row(column="Price", value=25.5) == 2
    assert rows.find_row(column="Bought", value=True) == 3
    # A number is never equal to its text.
    assert rows.find_row(column="Price", value="60") is None


def test_find_row_matches_a_bool_only_to_a_bool() -> None:
    rows: SpreadsheetValues = SpreadsheetValues(range="'Flags'!A1:B3", values=[["Item", "Count"], ["Milk", 1], ["Jam", True]])
    assert rows.find_row(column="Count", value=True) == 3
    assert rows.find_row(column="Count", value=1) == 2


def test_find_row_skips_the_header_row() -> None:
    rows: SpreadsheetValues = SpreadsheetValues(range="'Tools'!A1:C4", values=TOOLS)
    assert rows.find_row(column="Tool", value="Tool") is None


def test_find_row_returns_none_without_a_match() -> None:
    rows: SpreadsheetValues = SpreadsheetValues(range="'Tools'!A1:C4", values=TOOLS)
    assert rows.find_row(column="Tool", value="Torque wrench") is None


def test_find_row_reads_a_padded_cell() -> None:
    # The API leaves out the empty cells at the end of a row, and the padding adds them back as "".
    sent: list[list[Any]] = [["Tool", "Price", "Note"], ["Drop light", 25.5], ["Socket set"]]
    rows: SpreadsheetValues = SpreadsheetValues(range="'Tools'!A1:C3", values=sent)
    assert rows.find_row(column="Note", value="") == 2


def test_find_row_matches_a_header_with_whitespace() -> None:
    rows: SpreadsheetValues = SpreadsheetValues(range="'Tools'!A1:B2", values=[[" Tool ", "Price"], ["Drop light", 25.5]])
    assert rows.find_row(column="Tool", value="Drop light") == 2


def test_find_row_refuses_a_missing_header() -> None:
    rows: SpreadsheetValues = SpreadsheetValues(range="'Tools'!A1:C4", values=TOOLS)
    with pytest.raises(KeyError, match="no header named"):
        rows.find_row(column="Brand", value="Drop light")


def test_find_row_refuses_an_empty_read() -> None:
    rows: SpreadsheetValues = SpreadsheetValues(range="'Tools'!A1:C4")
    with pytest.raises(KeyError, match="no header named"):
        rows.find_row(column="Tool", value="Drop light")


# SpreadsheetValues.first_row and column()


@pytest.mark.parametrize(
    ("range_read", "first_row", "bought"),
    [
        ("'Tools'!A1:C4", 1, "C"),
        ("'Tools'!A5:C", 5, "C"),
        ("'Tools'!C5:E9", 5, "E"),
        ("'Tools'!Z3:AB", 3, "AB"),
        ("'Kat''s!Tools'!B2:D", 2, "D"),
        ("'Tools'!A:C", 1, "C"),
        ("'Tools'!7:9", 7, "C"),
        ("Tools", 1, "C"),
    ],
)
def test_first_row_and_column_follow_where_the_read_started(range_read: str, first_row: int, bought: str) -> None:
    rows: SpreadsheetValues = SpreadsheetValues(range=range_read, values=TOOLS)
    assert rows.first_row == first_row
    assert rows.column("Bought") == bought


def test_first_row_numbers_rows_with_enumerate() -> None:
    rows: SpreadsheetValues = SpreadsheetValues(range="'Tools'!A5:C8", values=TOOLS)
    numbered: list[int] = [number for number, row in enumerate(rows.values, start=rows.first_row) if row[0] == "Drop light"]
    assert numbered == [6, 8]


def test_column_strips_whitespace_and_refuses_a_missing_header() -> None:
    rows: SpreadsheetValues = SpreadsheetValues(range="'Tools'!A1:C4", values=TOOLS)
    assert rows.column(" Price ") == "B"
    with pytest.raises(KeyError, match="no header named"):
        rows.column("Brand")


# SpreadsheetValues padding and indexing


def test_values_pads_short_rows() -> None:
    sent: list[list[Any]] = [["Tool", "Price", "Bought"], ["Drop light"], []]
    rows: SpreadsheetValues = SpreadsheetValues(range="'Tools'!A1:C3", majorDimension="ROWS", values=sent)
    assert rows.values == [["Tool", "Price", "Bought"], ["Drop light", "", ""], ["", "", ""]]
    # The rows as sent stay untouched.
    assert sent == [["Tool", "Price", "Bought"], ["Drop light"], []]


def test_values_indexes_like_a_list_of_rows() -> None:
    rows: SpreadsheetValues = SpreadsheetValues(range="'Tools'!A1:C4", values=TOOLS)
    assert rows[0] == ["Tool", "Price", "Bought"]
    assert rows[-1] == ["Drop light", 30, True]
    assert len(rows) == 4
    assert list(rows) == TOOLS


def test_values_of_an_empty_range() -> None:
    # The API sends no `values` key for an empty range.
    rows: SpreadsheetValues = SpreadsheetValues(range="'Tools'!A1:C4", majorDimension="ROWS")
    assert rows.values == []
    assert len(rows) == 0
    assert list(rows) == []


# SheetsValueRenderEnum


@pytest.mark.parametrize(
    ("member", "value"),
    [
        (SheetsValueRenderEnum.unformatted, "UNFORMATTED_VALUE"),
        (SheetsValueRenderEnum.formatted, "FORMATTED_VALUE"),
        (SheetsValueRenderEnum.formula, "FORMULA"),
    ],
)
def test_value_render_enum_values(member: SheetsValueRenderEnum, value: str) -> None:
    assert member.value == value
    assert member == value


# SpreadsheetTab.a1()


@pytest.mark.parametrize(
    ("title", "cells", "expected"),
    [
        ("Tools", "A1", "'Tools'!A1"),
        ("Garage Tools", "A2:C", "'Garage Tools'!A2:C"),
        ("Garage Tools", "", "'Garage Tools'"),
        ("Kat's Tools", "B3", "'Kat''s Tools'!B3"),
        ("It''s", "C", "'It''''s'!C"),
        ("Bang!", "A1:B2", "'Bang!'!A1:B2"),
    ],
)
def test_a1_quotes_the_tab_name(title: str, cells: str, expected: str) -> None:
    assert SpreadsheetTab(title=title).a1(cells) == expected


def test_a1_defaults_to_the_whole_tab() -> None:
    assert SpreadsheetTab(title="Tools").a1() == "'Tools'"
