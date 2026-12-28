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

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Literal, NotRequired, Required, TypedDict, Union

if TYPE_CHECKING:
    from ._enums import (
        CalendarColorEnum,
        EventTransparencyEnum,
        EventTypeEnum,
        KeepTypeEnum,
        LocalTimeZoneEnum,
        MailLabelColorEnum,
        MailLabelListVisibilityEnum,
        MailMessageListVisibilityEnum,
        MailTypeEnum,
    )

__all__ = (
    "AddBandingRequestTyped",
    "AddConditionalFormatRuleRequestTyped",
    "AddSheetRequestTyped",
    "AddSheetResponseTyped",
    "AppendValuesResponseTyped",
    "AutoResizeDimensionsRequestTyped",
    "BandedRangeTyped",
    "BandingPropertiesTyped",
    "BatchUpdateSpreadsheetRequestTyped",
    "BatchUpdateSpreadsheetResponseTyped",
    "BatchUpdateValuesRequestTyped",
    "BatchUpdateValuesResponseTyped",
    "BlobPersonalTyped",
    "BooleanConditionTyped",
    "BooleanRuleTyped",
    "BorderTyped",
    "CalendarID",
    "CellDataTyped",
    "CellFormatTyped",
    "ClearValuesResponseTyped",
    "ColorStyleTyped",
    "ColorTyped",
    "ConditionValueTyped",
    "ConditionalFormatRuleTyped",
    "DataValidationRuleTyped",
    "DeleteBandingRequestTyped",
    "DeleteDimensionRequestTyped",
    "DeleteSheetRequestTyped",
    "DimensionPropertiesTyped",
    "DimensionRangeTyped",
    "EventListsTyped",
    "EventTimeTyped",
    "EventUserTyped",
    "EventsDraftTyped",
    "EventsTyped",
    "GridPropertiesTyped",
    "GridRangeTyped",
    "InsertDimensionRequestTyped",
    "ItemPersonalTyped",
    "KeepNoteBodyTyped",
    "KeepNoteListTyped",
    "KeepNoteTyped",
    "LabelID",
    "MailLabelTyped",
    "MergeCellsRequestTyped",
    "NotePersonalLabelTyped",
    "NotePersonalPartTyped",
    "NotePersonalPartsTyped",
    "NotePersonalResponse",
    "NotePersonalTimestampsTyped",
    "NotePersonalTyped",
    "NumberFormatTyped",
    "ReminderOverridesTyped",
    "RemindersTyped",
    "RepeatCellRequestTyped",
    "SetDataValidationRequestTyped",
    "SheetPropertiesTyped",
    "SheetTyped",
    "SheetsRequestTyped",
    "SheetsResponseTyped",
    "SpreadsheetPropertiesTyped",
    "SpreadsheetTyped",
    "TextFormatTyped",
    "UpdateBordersRequestTyped",
    "UpdateDimensionPropertiesRequestTyped",
    "UpdateSheetPropertiesRequestTyped",
    "UpdateValuesResponseTyped",
    "ValueRangeTyped",
)


class EventTimeTyped(TypedDict, total=False):
    """The start/end boundary of a Calendar Event.

    You must supply either `date` OR `dateTime`, never both. `timeZone` is required
    alongside `dateTime` so the API knows how to anchor it.

    Notes
    ------
    date:
        An all-day date in "YYYY-MM-DD" format.
    dateTime:
        A specific point in time, ISO8601 format.
    timeZone:
        An IANA timezone name, e.g. "America/Los_Angeles".

    """

    date: str
    dateTime: str
    timeZone: LocalTimeZoneEnum


class EventUserTyped(TypedDict, total=False):
    """A creator, organizer or attendee attached to a Calendar Event."""

    id: str
    email: str
    displayName: str
    self: bool
    resource: bool
    optional: bool
    responseStatus: str
    comment: str
    additionalGuests: int


class ReminderOverridesTyped(TypedDict, total=False):
    """A single reminder override on an Event."""

    method: str
    minutes: int


class RemindersTyped(TypedDict, total=False):
    """The reminder block on an Event.

    Notes
    ------
    useDefault:
        If the Calendar's default reminders apply to this Event or not.
    overrides:
        Event specific reminders. Maximum of 5, and only read when `useDefault` is False.

    """

    useDefault: bool
    overrides: list[ReminderOverridesTyped]


class EventsDraftTyped(TypedDict, total=False):
    """The payload accepted by :class:`gap.modules.EventsDraft`."""

    summary: str
    end: Required[EventTimeTyped]
    start: Required[EventTimeTyped]
    colorId: CalendarColorEnum
    color_id: CalendarColorEnum
    description: str
    eventType: EventTypeEnum
    event_type: EventTypeEnum
    id: str | None
    location: str | None
    transparency: EventTransparencyEnum
    reminders: RemindersTyped


class CalendarID(TypedDict):
    """A name/id pair identifying one Calendar on the account."""

    name: str
    id: str


class EventsTyped(TypedDict, total=False):
    """A Calendar Event as returned by the API.

    https://developers.google.com/calendar/api/v3/reference/events
    """

    kind: str | None
    etag: str
    id: str
    status: str
    htmlLink: str
    created: str
    updated: str
    summary: str
    description: str
    location: str
    colorId: str
    creator: EventUserTyped
    organizer: EventUserTyped
    start: EventTimeTyped
    end: EventTimeTyped
    endTimeUnspecified: bool
    recurrence: list[str]
    recurringEventId: str
    originalStartTime: EventTimeTyped
    transparency: str
    visibility: str
    iCalUID: str
    sequence: int
    attendees: list[EventUserTyped]
    attendeesOmitted: bool
    extendedProperties: dict[str, dict[str, str]]
    reminders: RemindersTyped


class EventListsTyped(TypedDict, total=False):
    """The response body of an `events.list` call.

    https://developers.google.com/calendar/api/v3/reference/events/list
    """

    kind: str
    etag: str
    summary: str
    description: str
    updated: str
    timeZone: str
    accessRole: str
    defaultReminders: list[ReminderOverridesTyped]
    nextPageToken: str
    nextSyncToken: str
    items: list[EventsTyped]


class LabelID(TypedDict):
    """A name/id pair identifying one Mail label."""

    name: str
    id: str


class MailLabelTyped(TypedDict, total=False):
    """A Mail label as returned by the API.

    https://developers.google.com/workspace/gmail/api/reference/rest/v1/users.labels
    """

    id: str
    name: str
    messageListVisibility: MailMessageListVisibilityEnum
    labelListVisibility: MailLabelListVisibilityEnum
    type: MailTypeEnum
    messagesTotal: int
    messagesUnread: int
    threadsTotal: int
    threadsUnread: int
    color: MailLabelColorEnum


class KeepNoteBodyTyped(TypedDict, total=False):
    """The body of a Keep note, either a `text` block or a `list` of checklist items."""

    text: dict[str, str]
    list: dict[str, list[dict[str, Any]]]


class KeepNoteTyped(TypedDict, total=False):
    """A Keep note as returned by the API.

    https://developers.google.com/workspace/keep/api/reference/rest/v1/notes
    """

    name: str
    title: str
    body: KeepNoteBodyTyped
    createTime: str
    updateTime: str
    trashed: bool
    trashTime: str
    permissions: list[dict[str, Any]]


class KeepNoteListTyped(TypedDict, total=False):
    """The response body of a `notes.list` call."""

    notes: list[KeepNoteTyped]
    nextPageToken: str


# ---------------------------------------------------------------------------
# Consumer Keep, the `changes` endpoint.
#
# These are the shapes `KeepServicePersonal` sees, and they share nothing with the
# Workspace `KeepNote*Typed` above. Every entry in the `nodes` array is one of the three
# part shapes below, flat, related only by `parentId`.
# ---------------------------------------------------------------------------
class NotePersonalTimestampsTyped(TypedDict, total=False):
    """The timestamp block carried by every part.

    `trashed` and `deleted` are always present, set to the epoch when false, which is
    why both read as a comparison rather than a null check.
    """

    kind: str
    created: str
    updated: str
    trashed: str
    deleted: str
    userEdited: str
    # Seen on shared notes only.
    recentSharedChangesSeen: str
    shareRequestProcessed: str


class NotePersonalLabelTyped(TypedDict, total=False):
    """One label reference on a note.

    A removed label stays in the array with a real `deleted` timestamp rather than being
    dropped. That tombstone is how the removal propagates.
    """

    labelId: str
    deleted: str


class NotePersonalPartTyped(TypedDict, total=False):
    """What every entry in the `nodes` array carries, whatever its kind.

    Deliberately does NOT declare `type`. That key is the discriminator the two concrete
    shapes below narrow on, and a TypedDict subclass may not re-declare an inherited key
    with a narrower type. Pyright rejects it as an incompatible variable override. Left
    off the base, each subclass is free to pin it to its own `Literal`.
    """

    id: Required[str]
    kind: str
    parentId: str
    serverId: str
    sortValue: str
    baseVersion: str
    text: str
    timestamps: NotePersonalTimestampsTyped
    nodeSettings: dict[str, str]
    annotationsGroup: dict[str, Any]


class NotePersonalTyped(NotePersonalPartTyped, total=False):
    """A top level entry, where `parentId` is "root". Covers both a note and a checklist."""

    # Required so the key can be read without a `reportTypedDictNotRequiredAccess` guard;
    # the server always sends it.
    type: Required[Literal[KeepTypeEnum.note, KeepTypeEnum.checklist]]
    title: str
    color: str
    isArchived: bool
    isPinned: bool
    labelIds: list[NotePersonalLabelTyped]
    collaborators: list[dict[str, Any]]
    shareRequests: list[dict[str, Any]]
    moved: str
    baseNoteRevision: str
    xplatModel: bool
    representation: str
    lastModifierEmail: str
    background: dict[str, Any]
    shareState: str
    roleInfo: list[dict[str, Any]]
    tasks: list[dict[str, Any]]


class ItemPersonalTyped(NotePersonalPartTyped, total=False):
    """An entry belonging to a checklist, or nested under another entry."""

    type: Required[Literal[KeepTypeEnum.item]]
    checked: bool
    parentServerId: str
    superListItemId: str
    superListItemServerId: str


class BlobPersonalTyped(NotePersonalPartTyped, total=False):
    """An image, drawing or audio attachment. Hangs off a note by `parentId`."""

    type: Required[Literal[KeepTypeEnum.blob]]
    blob: dict[str, Any]


# One entry of the `nodes` array, told apart by its `type`.
# A raw payload holds `type` as a plain string, so `raw["type"] is KeepTypeEnum.item` is always False.
# Convert it first, `KeepTypeEnum(raw["type"]) is KeepTypeEnum.item` works.
NotePersonalPartsTyped = Union[NotePersonalTyped, ItemPersonalTyped, BlobPersonalTyped]


class NotePersonalResponse(TypedDict, total=False):
    """The response body of a `changes` request."""

    nodes: list[NotePersonalPartsTyped]
    toVersion: str
    truncated: bool
    forceFullResync: bool
    upgradeRecommended: bool


# * Google Sheets v4.
#   The shapes `SheetsService` sends and reads, from the API's discovery document.
#   Only the fields gap uses or hands back are listed. The API has many more.


class GridPropertiesTyped(TypedDict, total=False):
    """The size and frozen rows of a tab.

    https://developers.google.com/workspace/sheets/api/reference/rest/v4/spreadsheets/sheets#gridproperties
    """

    rowCount: int
    columnCount: int
    frozenRowCount: int
    frozenColumnCount: int
    hideGridlines: bool


class SheetPropertiesTyped(TypedDict, total=False):
    """The properties of a tab, what the API calls a sheet.

    https://developers.google.com/workspace/sheets/api/reference/rest/v4/spreadsheets/sheets#sheetproperties
    """

    sheetId: int
    title: str
    index: int
    sheetType: str
    gridProperties: GridPropertiesTyped
    hidden: bool
    rightToLeft: bool


class SheetTyped(TypedDict, total=False):
    """A tab of a spreadsheet as returned by the API.

    https://developers.google.com/workspace/sheets/api/reference/rest/v4/spreadsheets/sheets
    """

    properties: SheetPropertiesTyped
    bandedRanges: list[BandedRangeTyped]


class SpreadsheetPropertiesTyped(TypedDict, total=False):
    """The properties of a spreadsheet.

    https://developers.google.com/workspace/sheets/api/reference/rest/v4/spreadsheets#spreadsheetproperties
    """

    title: str
    locale: str
    timeZone: str
    autoRecalc: str


class SpreadsheetTyped(TypedDict, total=False):
    """A spreadsheet as returned by the API, also the body of a `spreadsheets.create` call.

    https://developers.google.com/workspace/sheets/api/reference/rest/v4/spreadsheets
    """

    spreadsheetId: str
    spreadsheetUrl: str
    properties: SpreadsheetPropertiesTyped
    sheets: list[SheetTyped]


class ValueRangeTyped(TypedDict, total=False):
    """The values of a range, read from or written to a spreadsheet.

    https://developers.google.com/workspace/sheets/api/reference/rest/v4/spreadsheets.values

    Notes
    -----
    range:
        The range the values cover, in A1 notation, eg. "Sheet1!A1:C3".
    majorDimension:
        "ROWS" when each inner list is a row, the API's default.
    values:
        The rows, each a list of cell values. A read leaves the key out when the range is empty.

    """

    range: str
    majorDimension: Literal["ROWS", "COLUMNS"]
    values: list[list[Any]]


class UpdateValuesResponseTyped(TypedDict, total=False):
    """The response body of a `spreadsheets.values.update` call.

    https://developers.google.com/workspace/sheets/api/reference/rest/v4/UpdateValuesResponse
    """

    spreadsheetId: str
    updatedRange: str
    updatedRows: int
    updatedColumns: int
    updatedCells: int


class BatchUpdateValuesRequestTyped(TypedDict):
    """The request body of a `spreadsheets.values.batchUpdate` call, one range per entry of `data`.

    https://developers.google.com/workspace/sheets/api/reference/rest/v4/spreadsheets.values/batchUpdate
    """

    valueInputOption: str
    data: list[ValueRangeTyped]


class BatchUpdateValuesResponseTyped(TypedDict, total=False):
    """The response body of a `spreadsheets.values.batchUpdate` call, one entry of `responses` per range written.

    https://developers.google.com/workspace/sheets/api/reference/rest/v4/spreadsheets.values/batchUpdate#response-body
    """

    spreadsheetId: str
    totalUpdatedRows: int
    totalUpdatedColumns: int
    totalUpdatedCells: int
    totalUpdatedSheets: int
    responses: list[UpdateValuesResponseTyped]


class AppendValuesResponseTyped(TypedDict, total=False):
    """The response body of a `spreadsheets.values.append` call.

    https://developers.google.com/workspace/sheets/api/reference/rest/v4/spreadsheets.values/append#response-body
    """

    spreadsheetId: str
    tableRange: str
    updates: UpdateValuesResponseTyped


class ClearValuesResponseTyped(TypedDict, total=False):
    """The response body of a `spreadsheets.values.clear` call.

    https://developers.google.com/workspace/sheets/api/reference/rest/v4/spreadsheets.values/clear#response-body
    """

    spreadsheetId: str
    clearedRange: str


class GridRangeTyped(TypedDict, total=False):
    """A block of cells on a tab. Indexes start at 0, the start is included and the end is not.

    https://developers.google.com/workspace/sheets/api/reference/rest/v4/spreadsheets/other#gridrange
    """

    sheetId: int
    startRowIndex: int
    endRowIndex: int
    startColumnIndex: int
    endColumnIndex: int


class DimensionRangeTyped(TypedDict, total=False):
    """A run of rows or columns on a tab. Indexes start at 0, the start is included and the end is not.

    https://developers.google.com/workspace/sheets/api/reference/rest/v4/DimensionRange
    """

    sheetId: int
    dimension: Literal["ROWS", "COLUMNS"]
    startIndex: int
    endIndex: int


class ColorTyped(TypedDict, total=False):
    """A colour as its red, green and blue channels, each from 0 to 1.

    The API leaves a channel of 0 out of a response, so black reads back as `{}`.

    https://developers.google.com/workspace/sheets/api/reference/rest/v4/spreadsheets/other#color
    """

    red: float
    green: float
    blue: float
    alpha: float


class ColorStyleTyped(TypedDict, total=False):
    """A colour, either as RGB channels or as a colour of the spreadsheet's theme. gap sends `rgbColor`.

    https://developers.google.com/workspace/sheets/api/reference/rest/v4/spreadsheets/other#colorstyle
    """

    rgbColor: ColorTyped
    themeColor: str


class TextFormatTyped(TypedDict, total=False):
    """The text style of a cell.

    https://developers.google.com/workspace/sheets/api/reference/rest/v4/spreadsheets/cells#textformat
    """

    bold: bool
    italic: bool
    strikethrough: bool
    underline: bool
    fontFamily: str
    fontSize: int
    foregroundColorStyle: ColorStyleTyped


class NumberFormatTyped(TypedDict):
    """How a cell shows its number. The pattern, when given, decides the display over the type.

    https://developers.google.com/workspace/sheets/api/reference/rest/v4/spreadsheets/cells#numberformat
    """

    type: str
    pattern: NotRequired[str]


class CellFormatTyped(TypedDict, total=False):
    """The format of a cell.

    https://developers.google.com/workspace/sheets/api/reference/rest/v4/spreadsheets/cells#cellformat
    """

    textFormat: TextFormatTyped
    backgroundColorStyle: ColorStyleTyped
    horizontalAlignment: str
    verticalAlignment: str
    wrapStrategy: str
    numberFormat: NumberFormatTyped


class CellDataTyped(TypedDict, total=False):
    """The contents and format of a cell.

    https://developers.google.com/workspace/sheets/api/reference/rest/v4/spreadsheets/cells#celldata
    """

    userEnteredFormat: CellFormatTyped


class AddSheetRequestTyped(TypedDict):
    """Add a tab to a spreadsheet. The API picks the `sheetId` when the properties leave it out."""

    properties: SheetPropertiesTyped


class RepeatCellRequestTyped(TypedDict):
    """Apply one cell's contents or format to every cell of a range.

    `fields` names what changes, eg. "userEnteredFormat.textFormat.bold". The rest of each cell is left as it was.
    """

    range: GridRangeTyped
    cell: CellDataTyped
    fields: str


class UpdateSheetPropertiesRequestTyped(TypedDict):
    """Change the properties of a tab.

    `fields` names what changes, eg. "gridProperties.frozenRowCount". The rest of the properties are left as they were.
    """

    properties: SheetPropertiesTyped
    fields: str


class AutoResizeDimensionsRequestTyped(TypedDict):
    """Fit a run of rows or columns to the size of their contents."""

    dimensions: DimensionRangeTyped


class InsertDimensionRequestTyped(TypedDict):
    """Insert empty rows or columns, which take the format of the row or column next to them.

    `inheritFromBefore` True copies the format from above the inserted range, and False from below it.
    True needs a `startIndex` above 0.
    """

    range: DimensionRangeTyped
    inheritFromBefore: bool


class DeleteDimensionRequestTyped(TypedDict):
    """Delete rows or columns. The rows below move up, and formulas that point at them follow."""

    range: DimensionRangeTyped


class DeleteSheetRequestTyped(TypedDict):
    """Delete a tab by its `sheetId`."""

    sheetId: int


class ConditionValueTyped(TypedDict, total=False):
    """One value a condition compares against, eg. an entry of a dropdown's list.

    https://developers.google.com/workspace/sheets/api/reference/rest/v4/spreadsheets/other#conditionvalue
    """

    userEnteredValue: str


class BooleanConditionTyped(TypedDict):
    """A test a cell passes or fails, eg. "BOOLEAN" for a checkbox or "NOT_BLANK" for a filled cell.

    https://developers.google.com/workspace/sheets/api/reference/rest/v4/spreadsheets/other#booleancondition
    """

    type: str
    values: NotRequired[list[ConditionValueTyped]]


class DataValidationRuleTyped(TypedDict):
    """The values a cell accepts, eg. a checkbox or a dropdown's list.

    `showCustomUi` shows a dropdown's list in the cell. `strict` refuses a value typed in Sheets that isn't in the list.

    https://developers.google.com/workspace/sheets/api/reference/rest/v4/spreadsheets/other#datavalidationrule
    """

    condition: BooleanConditionTyped
    showCustomUi: NotRequired[bool]
    strict: NotRequired[bool]


class SetDataValidationRequestTyped(TypedDict):
    """Set the data validation of the cells in a range, eg. a checkbox or a dropdown.

    No `rule` clears the data validation of the range.
    """

    range: GridRangeTyped
    rule: NotRequired[DataValidationRuleTyped]


class BorderTyped(TypedDict):
    """One side of a cell's border.

    https://developers.google.com/workspace/sheets/api/reference/rest/v4/spreadsheets/cells#border
    """

    style: str
    colorStyle: ColorStyleTyped


class UpdateBordersRequestTyped(TypedDict):
    """Draw the borders of a range. A side left out keeps the border it has.

    `innerHorizontal` and `innerVertical` are the lines between the cells of the range.

    https://developers.google.com/workspace/sheets/api/reference/rest/v4/spreadsheets/request#updatebordersrequest
    """

    range: GridRangeTyped
    top: NotRequired[BorderTyped]
    bottom: NotRequired[BorderTyped]
    left: NotRequired[BorderTyped]
    right: NotRequired[BorderTyped]
    innerHorizontal: NotRequired[BorderTyped]
    innerVertical: NotRequired[BorderTyped]


class BandingPropertiesTyped(TypedDict, total=False):
    """The colours of a banded range: the header row, the first and second alternating rows, and the footer row.

    https://developers.google.com/workspace/sheets/api/reference/rest/v4/spreadsheets/sheets#bandingproperties
    """

    headerColorStyle: ColorStyleTyped
    firstBandColorStyle: ColorStyleTyped
    secondBandColorStyle: ColorStyleTyped
    footerColorStyle: ColorStyleTyped


class BandedRangeTyped(TypedDict, total=False):
    """A range of rows filled with alternating colours.

    The API gives a new banded range its `bandedRangeId`, so a request to add one leaves the ID out.

    https://developers.google.com/workspace/sheets/api/reference/rest/v4/spreadsheets/sheets#bandedrange
    """

    bandedRangeId: int
    range: GridRangeTyped
    rowProperties: BandingPropertiesTyped


class AddBandingRequestTyped(TypedDict):
    """Fill a range with alternating row colours. A range that overlaps another banded range is refused."""

    bandedRange: BandedRangeTyped


class DeleteBandingRequestTyped(TypedDict):
    """Remove a banded range by its `bandedRangeId`. The cells keep their values and format."""

    bandedRangeId: int


class DimensionPropertiesTyped(TypedDict, total=False):
    """The properties of a run of rows or columns.

    https://developers.google.com/workspace/sheets/api/reference/rest/v4/spreadsheets/sheets#dimensionproperties
    """

    pixelSize: int


class UpdateDimensionPropertiesRequestTyped(TypedDict):
    """Change the properties of a run of rows or columns, eg. their width.

    `fields` names what changes, eg. "pixelSize". The rest of the properties are left as they were.
    """

    range: DimensionRangeTyped
    properties: DimensionPropertiesTyped
    fields: str


class BooleanRuleTyped(TypedDict):
    """A conditional format: the format a cell takes while it passes the condition.

    https://developers.google.com/workspace/sheets/api/reference/rest/v4/spreadsheets/sheets#booleanrule
    """

    condition: BooleanConditionTyped
    format: CellFormatTyped


class ConditionalFormatRuleTyped(TypedDict):
    """A conditional format rule and the ranges it covers.

    https://developers.google.com/workspace/sheets/api/reference/rest/v4/spreadsheets/sheets#conditionalformatrule
    """

    ranges: list[GridRangeTyped]
    booleanRule: BooleanRuleTyped


class AddConditionalFormatRuleRequestTyped(TypedDict):
    """Add a conditional format rule to a tab. With no `index`, the new rule goes first and wins over the older rules."""

    rule: ConditionalFormatRuleTyped


class MergeCellsRequestTyped(TypedDict):
    """Merge the cells of a range. "MERGE_ALL" merges the whole range into one cell."""

    range: GridRangeTyped
    mergeType: str


class SheetsRequestTyped(TypedDict, total=False):
    """One change in a `spreadsheets.batchUpdate` call. Each entry sets exactly one of these keys.

    https://developers.google.com/workspace/sheets/api/reference/rest/v4/spreadsheets/request
    """

    addSheet: AddSheetRequestTyped
    repeatCell: RepeatCellRequestTyped
    updateSheetProperties: UpdateSheetPropertiesRequestTyped
    autoResizeDimensions: AutoResizeDimensionsRequestTyped
    insertDimension: InsertDimensionRequestTyped
    deleteDimension: DeleteDimensionRequestTyped
    deleteSheet: DeleteSheetRequestTyped
    setDataValidation: SetDataValidationRequestTyped
    updateBorders: UpdateBordersRequestTyped
    addBanding: AddBandingRequestTyped
    deleteBanding: DeleteBandingRequestTyped
    updateDimensionProperties: UpdateDimensionPropertiesRequestTyped
    addConditionalFormatRule: AddConditionalFormatRuleRequestTyped
    mergeCells: MergeCellsRequestTyped


class BatchUpdateSpreadsheetRequestTyped(TypedDict):
    """The request body of a `spreadsheets.batchUpdate` call. The changes are applied in order.

    https://developers.google.com/workspace/sheets/api/reference/rest/v4/spreadsheets/batchUpdate#request-body
    """

    requests: list[SheetsRequestTyped]
    includeSpreadsheetInResponse: NotRequired[bool]


class AddSheetResponseTyped(TypedDict):
    """The reply to an `addSheet` change, the new tab's properties."""

    properties: SheetPropertiesTyped


class SheetsResponseTyped(TypedDict, total=False):
    """The reply to one change in a `spreadsheets.batchUpdate` call. A change with nothing to report replies with `{}`.

    https://developers.google.com/workspace/sheets/api/reference/rest/v4/spreadsheets/response
    """

    addSheet: AddSheetResponseTyped


class BatchUpdateSpreadsheetResponseTyped(TypedDict):
    """The response body of a `spreadsheets.batchUpdate` call.

    https://developers.google.com/workspace/sheets/api/reference/rest/v4/spreadsheets/batchUpdate#response-body
    """

    spreadsheetId: str
    # One reply per change, in the order they were sent.
    replies: list[SheetsResponseTyped]
    # Only sent when the request set `includeSpreadsheetInResponse`, which `SheetsService` always does.
    updatedSpreadsheet: SpreadsheetTyped
