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

from enum import IntEnum, StrEnum

__all__ = (
    "CalendarColorEnum",
    "EventTransparencyEnum",
    "EventTypeEnum",
    "KeepTypeEnum",
    "LocalTimeZoneEnum",
    "MailFormatEnum",
    "MailLabelColorEnum",
    "MailLabelListVisibilityEnum",
    "MailMessageListVisibilityEnum",
    "MailTypeEnum",
    "SheetsAlignEnum",
    "SheetsBorderEnum",
    "SheetsNumberFormatEnum",
    "SheetsValueInputEnum",
    "SheetsValueRenderEnum",
    "SheetsVerticalAlignEnum",
    "SheetsWrapEnum",
)


class CalendarColorEnum(IntEnum):
    """The color swatches a Calendar Event can use.

    The Google API takes these as a stringified int via the `colorId` field.
    https://developers.google.com/calendar/api/v3/reference/colors
    """

    blue = 1
    green = 2
    purple = 3
    red = 4
    yellow = 5
    orange = 6
    turquoise = 7
    gray = 8
    bold_blue = 9
    bold_green = 10
    bold_red = 11


class EventTypeEnum(StrEnum):
    """The category of a Calendar Event.

    https://developers.google.com/calendar/api/v3/reference/events#eventType
    """

    default = "default"
    birthday = "birthday"
    focus = "focusTime"
    from_gmail = "fromGmail"
    out_of_office = "outOfOffice"
    working_location = "workingLocation"


class EventTransparencyEnum(StrEnum):
    """Whether an Event blocks time on the Calendar.

    Enums
    ------
    opaque : str
        The Event blocks time. Equivalent to "Show me as: Busy" in the Calendar UI.
    transparent : str
        The Event does not block time. Equivalent to "Show me as: Available".

    """

    opaque = "opaque"
    transparent = "transparent"


class KeepTypeEnum(StrEnum):
    """The kind of object a consumer Keep payload entry describes.

    This is the wire's `type` field. The names are ours; the values are Google's, and
    the mismatch is deliberate. A `LIST` on the wire is a Checklist here.

    Enums
    ------
    note : str
        A plain text note. Always top level.
    checklist : str
        A note that owns items. Always top level.
    item : str
        An entry belonging to a checklist, or to another item when nested.
    blob : str
        An image, drawing or audio attachment.

    """

    note = "NOTE"
    checklist = "LIST"
    item = "LIST_ITEM"
    blob = "BLOB"


class LocalTimeZoneEnum(StrEnum):
    """The US timezones, as IANA names, which is the format the Google API expects."""

    EST = "America/New_York"
    CST = "America/Chicago"
    MTN = "America/Denver"
    PST = "America/Los_Angeles"


class MailFormatEnum(StrEnum):
    """How much of a Mail message the API should hand back.

    Enums
    ------
    minimal : str
        Metadata and labels only, no body.
    full : str
        The parsed payload including headers and body parts.
    raw : str
        The entire message base64url encoded in the `raw` field.
    metadata : str
        Headers and labels only.

    """

    minimal = "minimal"
    full = "full"
    raw = "raw"
    metadata = "metadata"


class MailMessageListVisibilityEnum(StrEnum):
    """Whether messages with this label show in the message list."""

    show = "show"
    hide = "hide"


class MailLabelListVisibilityEnum(StrEnum):
    """Whether the label itself shows in the label list."""

    label_show = "labelShow"
    label_show_if_unread = "labelShowIfUnread"
    label_hide = "labelHide"


# TODO: Remove in the next major version.
#  Backwards compatible alias for the typo in the original class name.
MailLabelListVisiblityEnum = MailLabelListVisibilityEnum


class MailTypeEnum(StrEnum):
    """Who owns a Mail label.

    Enums
    ------
    system: str
        Labels created by Gmail.
    user: str
        Custom labels created by the user or application.

    """

    system = "system"
    user = "user"


class MailLabelColorEnum(StrEnum):
    """The subset of Gmail's allowed label colors we care about.

    Gmail only accepts colors from a fixed palette; passing anything else is a 400.
    https://developers.google.com/workspace/gmail/api/reference/rest/v1/users.labels
    """

    black = "#000000"
    gray60 = "#999999"
    light_green = "#89d3b2"
    green = "#094228"
    white = "#ffffff"
    pumpkin_orange = "#aa8831"
    light_blue = "#6d9eeb"


class SheetsAlignEnum(StrEnum):
    """How Google Sheets lines up text across a cell.

    https://developers.google.com/workspace/sheets/api/reference/rest/v4/spreadsheets/cells#horizontalalign

    Enums
    -----
    left : str
        The text starts at the left edge of the cell.
    center : str
        The text sits in the middle of the cell.
    right : str
        The text ends at the right edge of the cell.

    """

    left = "LEFT"
    # The member hides `str.center()` on the members only. Plain strings keep it.
    center = "CENTER"  # pyright: ignore[reportAssignmentType]
    right = "RIGHT"


class SheetsBorderEnum(StrEnum):
    """The line style of a cell border in Google Sheets.

    https://developers.google.com/workspace/sheets/api/reference/rest/v4/spreadsheets/cells#style

    Enums
    -----
    dotted : str
        A thin dotted line.
    dashed : str
        A thin dashed line.
    solid : str
        A thin solid line.
    solid_medium : str
        A medium solid line.
    solid_thick : str
        A thick solid line.
    double : str
        Two thin solid lines.
    none : str
        No line. It removes a border drawn earlier.

    """

    dotted = "DOTTED"
    dashed = "DASHED"
    solid = "SOLID"
    solid_medium = "SOLID_MEDIUM"
    solid_thick = "SOLID_THICK"
    double = "DOUBLE"
    none = "NONE"


class SheetsNumberFormatEnum(StrEnum):
    """How Google Sheets shows the number in a cell.

    https://developers.google.com/workspace/sheets/api/reference/rest/v4/spreadsheets/cells#numberformattype

    Each type shows the default pattern of the spreadsheet's locale.
    A pattern passed with the type decides the display instead, eg. `"$"#,##0.00`.

    Enums
    -----
    text : str
        The value as plain text, eg. "1000.12".
    number : str
        A number, eg. "1,000.12".
    percent : str
        A percentage, eg. "10.12%".
    currency : str
        An amount of money, eg. "$1,000.12".
    date : str
        A date, eg. "9/26/2008".
    time : str
        A time of day, eg. "3:59:00 PM".
    date_time : str
        A date and a time, eg. "9/26/08 15:59:00".
    scientific : str
        A number in scientific notation, eg. "1.01E+03".

    """

    text = "TEXT"
    number = "NUMBER"
    percent = "PERCENT"
    currency = "CURRENCY"
    date = "DATE"
    time = "TIME"
    date_time = "DATE_TIME"
    scientific = "SCIENTIFIC"


class SheetsValueInputEnum(StrEnum):
    """How Google Sheets reads the values written to a range.

    https://developers.google.com/workspace/sheets/api/reference/rest/v4/ValueInputOption

    Enums
    -----
    raw : str
        The values are stored exactly as sent. "=SUM(A1:A3)" stays text.
    user_entered : str
        The values are read as if typed into the spreadsheet.
        - "=SUM(A1:A3)" becomes a formula.
        - "2026-12-06" becomes a date.

    """

    raw = "RAW"
    user_entered = "USER_ENTERED"


class SheetsValueRenderEnum(StrEnum):
    """How Google Sheets returns the values read from a range.

    https://developers.google.com/workspace/sheets/api/reference/rest/v4/ValueRenderOption

    A date reads as the text the spreadsheet shows, whichever option is used, eg. "12/11/2025".

    Enums
    -----
    unformatted : str
        Each cell's value, eg. 60 and True for a price and a checkbox.
        - A formula reads as its result, eg. 80 for "=SUM(C2:C4)".
    formatted : str
        Each cell as the text the spreadsheet shows, eg. "$60.00" and "TRUE".
    formula : str
        Each cell's value, with a formula read as the formula itself, eg. "=SUM(C2:C4)".
        - Rows read this way write back through `update_values()` with nothing lost.

    """

    unformatted = "UNFORMATTED_VALUE"
    formatted = "FORMATTED_VALUE"
    formula = "FORMULA"


class SheetsVerticalAlignEnum(StrEnum):
    """How Google Sheets lines up text from the top to the bottom of a cell.

    https://developers.google.com/workspace/sheets/api/reference/rest/v4/spreadsheets/cells#verticalalign

    Enums
    -----
    top : str
        The text sits at the top of the cell.
    middle : str
        The text sits halfway down the cell.
    bottom : str
        The text sits at the bottom of the cell.

    """

    top = "TOP"
    middle = "MIDDLE"
    bottom = "BOTTOM"


class SheetsWrapEnum(StrEnum):
    """What Google Sheets does with text longer than its cell is wide.

    https://developers.google.com/workspace/sheets/api/reference/rest/v4/spreadsheets/cells#wrapstrategy

    Enums
    -----
    overflow : str
        The text runs on into the next cell while that cell is empty. A filled next cell cuts the text off.
    clip : str
        The text is cut off at the edge of the cell.
    wrap : str
        The text breaks onto more lines, and the row grows to fit them.

    """

    overflow = "OVERFLOW_CELL"
    clip = "CLIP"
    wrap = "WRAP"
