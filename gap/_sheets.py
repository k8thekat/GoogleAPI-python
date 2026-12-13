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

# * Google Sheets data models.
#   The API calls a tab a "sheet". We say tab, the word the spreadsheet itself shows.

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any, Union

from ._utils import to_snake_case

if TYPE_CHECKING:
    from collections.abc import Iterator

    from ._types import GridPropertiesTyped, SpreadsheetPropertiesTyped

__all__ = (
    "Spreadsheet",
    "SpreadsheetTab",
    "SpreadsheetUpdate",
    "SpreadsheetValues",
    "column_letter",
)

LOGGER: logging.Logger = logging.getLogger(__name__)


def column_letter(index: int) -> str:
    """Turn a column's position into its letters in A1 notation, eg. 0 into "A" and 26 into "AA".

    For a header's letters, :meth:`SpreadsheetValues.column` does the lookup, eg. `rows.column("Bought")`.

    Parameters
    ----------
    index : :class:`int`
        The position of the column, 0 for column A.

    Returns
    -------
    :class:`str`
        The column's letters, eg. "A", "Z", "AA" or "ZZ".

    Raises
    ------
    :exc:`ValueError`
        If `index` is below 0.

    """
    if index < 0:
        raise ValueError(f"`index` must be 0 or more. | Value: {index}")

    letters: str = ""
    # Column letters count in base 26 with no zero digit, eg. "Z" then "AA".
    # We count from 1 and take 1 off before each step.
    number: int = index + 1
    while number > 0:
        number, remainder = divmod(number - 1, 26)
        letters = chr(ord("A") + remainder) + letters
    return letters


class Spreadsheet:
    """A spreadsheet and its tabs, built from an API response.

    https://developers.google.com/workspace/sheets/api/reference/rest/v4/spreadsheets

    Parameters
    ----------
    **kwargs : :class:`Any`
        The JSON response for one spreadsheet.

    Attributes
    ----------
    spreadsheet_id : :class:`str`
        The ID of the spreadsheet, the part of its URL between `/d/` and `/edit`.
    spreadsheet_url : :class:`str`
        The link that opens the spreadsheet in a browser.
    properties : :class:`SpreadsheetPropertiesTyped`
        The spreadsheet's title, locale and time zone, under the API's camelCase keys.
        - Read the time zone as `properties["timeZone"]`.
    tabs : list[:class:`SpreadsheetTab`]
        The tabs of the spreadsheet, in the order they show along the bottom of the spreadsheet.
        - Each tab carries this spreadsheet's ID. The :class:`gap.services.SheetsService` methods read it from the tab.

    """

    spreadsheet_id: str
    spreadsheet_url: str
    properties: SpreadsheetPropertiesTyped
    tabs: list[SpreadsheetTab]

    def __init__(self, **kwargs: Any) -> None:
        self._raw: dict[str, Any] = kwargs
        self.spreadsheet_id = ""
        self.spreadsheet_url = ""
        self.properties = {}
        # `sheets` is the API's name for the tabs, each one carrying its own `properties`.
        self.tabs = [
            SpreadsheetTab(spreadsheet_id=kwargs.get("spreadsheetId", ""), **entry.get("properties", {}))
            for entry in kwargs.get("sheets", [])
        ]
        for key, value in kwargs.items():
            if key != "sheets":
                setattr(self, to_snake_case(key), value)

    @property
    def title(self) -> str:
        """The title of the spreadsheet."""
        return self.properties.get("title", "")

    def find_tab(self, title: str) -> Union[SpreadsheetTab, None]:
        """Find a tab by its name, ignoring the whitespace around `title` and around the tab's name.

        Parameters
        ----------
        title : :class:`str`
            The name of the tab, the text on the tab itself.

        Returns
        -------
        :class:`SpreadsheetTab` | None
            The first tab with that name, or None if no tab has that name.

        """
        for tab in self.tabs:
            if tab.title.strip() == title.strip():
                return tab
        return None

    def __repr__(self) -> str:
        return f"{self.title or '<untitled>'} | ID: {self.spreadsheet_id or '<no id>'} | Tabs: {len(self.tabs)}"


class SpreadsheetTab:
    """A tab of a spreadsheet, built from the API's sheet properties.

    https://developers.google.com/workspace/sheets/api/reference/rest/v4/spreadsheets/sheets#sheetproperties

    Parameters
    ----------
    spreadsheet_id : :class:`str`, optional
        The ID of the spreadsheet the tab belongs to, by default "".
    **kwargs : :class:`Any`
        The JSON `properties` of one tab.

    Attributes
    ----------
    spreadsheet_id : :class:`str`
        The ID of the spreadsheet the tab belongs to.
        - The :class:`gap.services.SheetsService` methods that take a tab read the ID from here.
        - Empty on a tab built by hand, which those methods refuse.
    sheet_id : :class:`int`
        The tab's ID, which the API calls `sheetId`. It is unique inside its spreadsheet.
        - The first tab of a new spreadsheet has the ID 0.
    title : :class:`str`
        The name of the tab, the text on the tab itself, as it was when the tab was read.
        - The values methods of :class:`gap.services.SheetsService` find the tab by this name.
          After :meth:`gap.services.SheetsService.rename_tab`, use the returned tab.
          After a rename made elsewhere, read the spreadsheet again with :meth:`gap.services.SheetsService.get_spreadsheet`.
    index : :class:`int`
        The position of the tab, 0 for the first tab.
    grid_properties : :class:`GridPropertiesTyped`
        The size and frozen rows of the tab, under the API's camelCase keys.
        - Read the number of frozen rows as `grid_properties["frozenRowCount"]`.

    """

    spreadsheet_id: str
    sheet_id: int
    title: str
    index: int
    grid_properties: GridPropertiesTyped

    def __init__(self, spreadsheet_id: str = "", **kwargs: Any) -> None:
        self._raw: dict[str, Any] = kwargs
        self.spreadsheet_id = spreadsheet_id
        # 0 is the first tab's `sheetId` and `index`, which we keep if a response leaves either key out.
        self.sheet_id = 0
        self.title = ""
        self.index = 0
        self.grid_properties = {}
        for key, value in kwargs.items():
            setattr(self, to_snake_case(key), value)

    @property
    def column_count(self) -> int:
        """The number of columns on the tab, filled or not."""
        return self.grid_properties.get("columnCount", 0)

    @property
    def row_count(self) -> int:
        """The number of rows on the tab, filled or not."""
        return self.grid_properties.get("rowCount", 0)

    def a1(self, cells: str = "") -> str:
        """Name cells of this tab in A1 notation, with the tab's name in front, eg. "'Garage Tools'!A1:C3".

        The name is always quoted. A name with spaces or an apostrophe works too.

        Parameters
        ----------
        cells : :class:`str`, optional
            The cells, eg. "A1", "A2:C" or "C", by default "".
            - "" names the whole tab.

        Returns
        -------
        :class:`str`
            The range, eg. "'Garage Tools'!A2:C", or "'Garage Tools'" for the whole tab.

        """
        # A1 notation escapes an apostrophe in a quoted tab name by doubling it.
        name: str = "'" + self.title.replace("'", "''") + "'"
        return f"{name}!{cells}" if cells else name

    def __repr__(self) -> str:
        return f"{self.title or '<untitled>'} | ID: {self.sheet_id} | Index: {self.index} | Size: {self.row_count}x{self.column_count}"


class SpreadsheetUpdate:
    """The result of writing, appending or clearing a range.

    Built from the response of :meth:`gap.services.SheetsService.update_values`, :meth:`gap.services.SheetsService.update_cell`,
    :meth:`gap.services.SheetsService.update_cells`, :meth:`gap.services.SheetsService.append_values` or
    :meth:`gap.services.SheetsService.clear_values`.

    Parameters
    ----------
    **kwargs : :class:`Any`
        The JSON response of the call.

    Attributes
    ----------
    spreadsheet_id : :class:`str`
        The ID of the spreadsheet that changed.
    updated_range : :class:`str` | None
        The range the rows were written to, in A1 notation, eg. "Sheet1!A1:C3".
        - None after a clear.
    updated_rows : :class:`int`
        The number of rows written to.
    updated_columns : :class:`int`
        The number of columns written to.
    updated_cells : :class:`int`
        The number of cells written to.
    table_range : :class:`str` | None
        The range of the table before the append, in A1 notation.
        - The table is the block of filled rows around the append's `cells`.
        - Empty or None when no table was found, eg. on an empty tab.
        - Only an append sets it.
    cleared_range : :class:`str` | None
        The range that was cleared, in A1 notation.
        - Only a clear sets it.

    """

    spreadsheet_id: str
    updated_range: Union[str, None]
    updated_rows: int
    updated_columns: int
    updated_cells: int
    table_range: Union[str, None]
    cleared_range: Union[str, None]

    def __init__(self, **kwargs: Any) -> None:
        self._raw: dict[str, Any] = kwargs
        self.spreadsheet_id = ""
        self.updated_range = None
        self.updated_rows = 0
        self.updated_columns = 0
        self.updated_cells = 0
        self.table_range = None
        self.cleared_range = None
        for key, value in kwargs.items():
            # An append nests the write's counts under `updates`, so we lift them up beside `table_range`.
            if key == "updates":
                for update_key, update_value in value.items():
                    setattr(self, to_snake_case(update_key), update_value)
            else:
                setattr(self, to_snake_case(key), value)

    def __repr__(self) -> str:
        if self.cleared_range is not None:
            return f"Cleared: {self.cleared_range}"
        return f"Updated: {self.updated_range} | Rows: {self.updated_rows} | Cells: {self.updated_cells}"


class SpreadsheetValues:
    """The rows read from a range of a spreadsheet.

    https://developers.google.com/workspace/sheets/api/reference/rest/v4/spreadsheets.values

    Index it like a list of rows, eg. `rows[0]` for the first row.
    Find a sheet row number with :meth:`find_row`, and a header's column letters with :meth:`column`.

    Parameters
    ----------
    **kwargs : :class:`Any`
        The JSON response of :meth:`gap.services.SheetsService.get_values`.

    Attributes
    ----------
    range : :class:`str`
        The range that was read, in A1 notation, eg. "Sheet1!A1:C3".
    major_dimension : :class:`str`
        How :attr:`values` is laid out. It is always "ROWS" here, so each inner list of :attr:`values` is a row.
    values : list[list[:class:`str` | :class:`int` | :class:`float` | :class:`bool`]]
        The rows, each a list of cell values.
        - Numbers and checkboxes are :class:`int`, :class:`float` and :class:`bool`, unless the read asked for
          :attr:`gap.SheetsValueRenderEnum.formatted`.
        - An empty cell is "".
        - Rows are padded to the length of the longest row. The API leaves out the empty cells at the end of a row,
          and they are added back as "".
        - An empty range reads as an empty list.
    first_row : :class:`int`
        The sheet row number of the first row in :attr:`values`, eg. 5 for a read of "A5:C".
        - Number the rows read with `enumerate(rows.values, start=rows.first_row)`.

    """

    range: str
    major_dimension: str
    values: list[list[Union[str, int, float, bool]]]
    first_row: int

    def __init__(self, **kwargs: Any) -> None:
        self._raw: dict[str, Any] = kwargs
        self.range = ""
        self.major_dimension = "ROWS"
        # The API sends no `values` key at all for an empty range.
        self.values = []
        for key, value in kwargs.items():
            setattr(self, to_snake_case(key), value)
        # New lists, so `_raw` keeps the rows exactly as the API sent them.
        width: int = max((len(row) for row in self.values), default=0)
        self.values = [[*row, *[""] * (width - len(row))] for row in self.values]

        # The range ends in its cells, eg. "'Tools'!C5:E". We split on the last "!", because a tab name can hold a "!" too.
        # A range without a row number starts at row 1, and a range without column letters starts at column A.
        first_cell: str = self.range.rpartition("!")[2].partition(":")[0] if "!" in self.range else ""
        digits: str = "".join([character for character in first_cell if character.isdigit()])
        self.first_row = int(digits) if digits else 1
        # Column letters count in base 26 with no zero digit, eg. "AA" is column 27.
        column_number: int = 0
        for letter in first_cell.upper():
            if letter.isalpha():
                column_number = column_number * 26 + ord(letter) - ord("A") + 1
        self._first_column: int = max(column_number - 1, 0)

    def _header_position(self, column: str) -> int:
        header_row: list[Union[str, int, float, bool]] = self.values[0] if self.values else []
        headers: list[Union[str, int, float, bool]] = [cell.strip() if isinstance(cell, str) else cell for cell in header_row]
        if column.strip() not in headers:
            raise KeyError(f"The first row read has no header named `column`. | Column: {column} | Headers: {header_row}")
        return headers.index(column.strip())

    def column(self, column: str) -> str:
        """Give the column letters of a header in the first row read, eg. "C" for "Bought".

        The letters count from column A of the tab, wherever the read started, eg. a read of "C1:E" puts its first header at "C".
        Join the letters and a row number from :meth:`find_row` into a cell, eg. `f"{rows.column('Bought')}{row}"`.

        Parameters
        ----------
        column : :class:`str`
            The header, as the first row read shows it, eg. "Bought".

        Returns
        -------
        :class:`str`
            The column letters, eg. "C".

        Raises
        ------
        :exc:`KeyError`
            If the first row read has no header named `column`.

        """
        return column_letter(self._first_column + self._header_position(column))

    def find_row(self, column: str, value: Union[str, int, float, bool]) -> Union[int, None]:  # noqa: PYI041 - Typed like a cell of `values`.
        """Find the first row whose cell under a header holds a value, and give its sheet row number.

        The first row read is the header row. The search starts on the row below it.
        - Text is compared without the whitespace around it, eg. " Milk " matches "Milk".
        - Case counts, eg. "milk" doesn't match "Milk".
        - A :class:`bool` only matches a checkbox's TRUE or FALSE, eg. True doesn't match 1.
        - The row number counts from the top of the tab, like the numbers down the side of the spreadsheet.
          A read of "A5:C" puts its header row at 5, and its first row below the header at 6.
        - The number goes straight into :meth:`gap.services.SheetsService.delete_rows`.
          Join it with the letters from :meth:`column` into a cell, eg. `f"{rows.column('Bought')}{row}"`.
        - Inserting or deleting rows above the found row puts its number out of date. Read the rows again before the next find.
        - Only the first match is returned. For every match, number the rows with :attr:`first_row`.

        Parameters
        ----------
        column : :class:`str`
            The header of the column to search, as the first row read shows it, eg. "Item".
        value : :class:`str` | :class:`int` | :class:`float` | :class:`bool`
            The value to find, eg. "Milk".

        Returns
        -------
        :class:`int` | None
            The sheet row number of the first match, or None if no cell below the header holds `value`.

        Raises
        ------
        :exc:`KeyError`
            If the first row read has no header named `column`.

        """
        position: int = self._header_position(column)
        target: Union[str, int, float, bool] = value.strip() if isinstance(value, str) else value
        for offset, row in enumerate(iterable=self.values[1:], start=1):
            cell: Union[str, int, float, bool] = row[position]
            if isinstance(cell, str):
                cell = cell.strip()

            # Python counts True as 1, so a checkbox only matches a bool.
            if isinstance(cell, bool) != isinstance(target, bool):
                continue
            if cell == target:
                return self.first_row + offset

        return None

    def __getitem__(self, index: int) -> list[Union[str, int, float, bool]]:
        return self.values[index]

    def __len__(self) -> int:
        return len(self.values)

    def __iter__(self) -> Iterator[list[Union[str, int, float, bool]]]:
        return iter(self.values)

    def __repr__(self) -> str:
        return f"Range: {self.range} | Rows: {len(self.values)}"
