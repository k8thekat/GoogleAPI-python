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

# region --- Re-export hub ---
# The models, Resource shims and utility functions used to live here. They are now
# split across `_utils.py`, `_resources.py`, `_calendar.py`, `_mail.py`, `_keep.py` and `_sheets.py`.
# This file re-exports every public name so existing code that imports from
# `gap.modules` continues to work unchanged.
from ._calendar import *
from ._keep import *
from ._mail import *
from ._resources import *
from ._sheets import *
from ._utils import *

__all__ = (
    "CalendarList",
    "CalendarListEntry",
    "CalendarListResource",
    "CalendarResource",
    "Events",
    "EventsDraft",
    "EventsList",
    "EventsResource",
    "KeepBasePersonal",
    "KeepChecklistPersonal",
    "KeepItemPersonal",
    "KeepItemsPersonal",
    "KeepNote",
    "KeepNoteDraft",
    "KeepNoteList",
    "KeepNotePersonal",
    "KeepNotesResource",
    "KeepResource",
    "KeepSubItemPersonal",
    "MailDraft",
    "MailDraftList",
    "MailDraftsResource",
    "MailLabelsResource",
    "MailMessage",
    "MailMessageBody",
    "MailMessageHeader",
    "MailMessageList",
    "MailMessagePart",
    "MailMessagesResource",
    "MailUserLabel",
    "MailUserProfile",
    "MailUserResource",
    "MailUsersResource",
    "NotesPartTypes",
    "SheetsResource",
    "SheetsSpreadsheetsResource",
    "SheetsValuesResource",
    "Spreadsheet",
    "SpreadsheetTab",
    "SpreadsheetUpdate",
    "SpreadsheetValues",
    "column_letter",
    "column_ranges",
    "keep_now",
    "to_camel_case",
    "to_snake_case",
)
# endregion
