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

# * A recording stand-in for the Sheets Resource chain `build()` returns.
#   Each call is recorded with its kwargs, and answered with a response shaped like the API's. Nothing reaches Google.

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Any, cast

import pytest

import gap
from gap import SheetsService, SpreadsheetTab

if TYPE_CHECKING:
    from gap.modules import SheetsResource

# We test the gap next to this folder, never an installed copy.
if Path(gap.__file__).parent.parent != Path(__file__).parent.parent:
    raise RuntimeError(f"The tests imported gap from outside this checkout. | Path: {gap.__file__}")

SPREADSHEET_ID: str = "test-spreadsheet-id"
TAB_ID: int = 7


class StubRequest:
    """The `HttpRequest` a stub method returns. `execute()` hands back the canned response."""

    def __init__(self, response: dict[str, Any]) -> None:
        self.response: dict[str, Any] = response

    def execute(self) -> dict[str, Any]:
        return self.response


class StubValues:
    """Stands in for `spreadsheets().values()`."""

    def __init__(self, recorder: SheetsRecorder) -> None:
        self.recorder: SheetsRecorder = recorder

    def get(self, **kwargs: Any) -> StubRequest:
        self.recorder.calls.append(("values.get", kwargs))
        return StubRequest(response={"range": kwargs["range"], "majorDimension": "ROWS", "values": self.recorder.values})

    def update(self, **kwargs: Any) -> StubRequest:
        self.recorder.calls.append(("values.update", kwargs))
        rows: list[list[Any]] = kwargs["body"]["values"]
        response: dict[str, Any] = {
            "spreadsheetId": kwargs["spreadsheetId"],
            "updatedRange": kwargs["range"],
            "updatedRows": len(rows),
            "updatedColumns": max(len(row) for row in rows),
            "updatedCells": sum(len(row) for row in rows),
        }
        return StubRequest(response=response)

    def batchUpdate(self, **kwargs: Any) -> StubRequest:
        self.recorder.calls.append(("values.batchUpdate", kwargs))
        # Every entry of `data` is a single cell here, as `update_cells()` sends them.
        spreadsheet_id: str = kwargs["spreadsheetId"]
        responses: list[dict[str, Any]] = [
            {"spreadsheetId": spreadsheet_id, "updatedRange": entry["range"], "updatedCells": 1} for entry in kwargs["body"]["data"]
        ]
        return StubRequest(response={"spreadsheetId": spreadsheet_id, "totalUpdatedCells": len(responses), "responses": responses})


class StubSpreadsheets:
    """Stands in for `spreadsheets()`."""

    def __init__(self, recorder: SheetsRecorder) -> None:
        self.recorder: SheetsRecorder = recorder

    def batchUpdate(self, **kwargs: Any) -> StubRequest:
        self.recorder.calls.append(("spreadsheets.batchUpdate", kwargs))
        # One empty reply per change, like the API sends for the changes gap makes here.
        response: dict[str, Any] = {
            "spreadsheetId": kwargs["spreadsheetId"],
            "replies": [{} for _ in kwargs["body"]["requests"]],
            "updatedSpreadsheet": self.recorder.spreadsheet,
        }
        return StubRequest(response=response)

    def get(self, **kwargs: Any) -> StubRequest:
        self.recorder.calls.append(("spreadsheets.get", kwargs))
        return StubRequest(response=self.recorder.spreadsheet)

    def values(self) -> StubValues:
        return StubValues(recorder=self.recorder)


class SheetsRecorder:
    """Stands in for the root Sheets service, and records the calls made through it.

    Set `spreadsheet` for what a batchUpdate or a get answers with, and `values` for the rows a read answers with.
    """

    def __init__(self) -> None:
        self.calls: list[tuple[str, dict[str, Any]]] = []
        self.spreadsheet: dict[str, Any] = {
            "spreadsheetId": SPREADSHEET_ID,
            "properties": {"title": "Garage"},
            "sheets": [{"properties": {"sheetId": TAB_ID, "title": "Tools", "index": 0, "gridProperties": {"rowCount": 1000}}}],
        }
        self.values: list[list[Any]] = []

    def spreadsheets(self) -> StubSpreadsheets:
        return StubSpreadsheets(recorder=self)


def batch_requests(recorder: SheetsRecorder) -> list[dict[str, Any]]:
    # The requests of the only batchUpdate sent, after checking its spreadsheet ID and `includeSpreadsheetInResponse`.
    batch_calls: list[dict[str, Any]] = [kwargs for name, kwargs in recorder.calls if name == "spreadsheets.batchUpdate"]
    assert len(batch_calls) == 1
    assert batch_calls[0]["spreadsheetId"] == SPREADSHEET_ID
    assert batch_calls[0]["body"]["includeSpreadsheetInResponse"] is True
    return batch_calls[0]["body"]["requests"]


@pytest.fixture
def recorder() -> SheetsRecorder:
    return SheetsRecorder()


@pytest.fixture
def sheets(recorder: SheetsRecorder) -> SheetsService:
    # `__new__` skips the sign in, and the stub takes the place of the built service.
    service: SheetsService = SheetsService.__new__(SheetsService)
    service.service = cast("SheetsResource", recorder)
    return service


@pytest.fixture
def tab() -> SpreadsheetTab:
    return SpreadsheetTab(spreadsheet_id=SPREADSHEET_ID, sheetId=TAB_ID, title="Tools", index=0, gridProperties={"rowCount": 1000})
