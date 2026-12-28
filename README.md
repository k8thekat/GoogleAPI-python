# GAP - GoogleAPI-Python

---

A typed Python wrapper around Google's API client libraries, giving you Calendar, Gmail, Keep and Sheets behind a consistent, Pythonic interface instead of raw `googleapiclient` dicts.

![Version](https://img.shields.io/pypi/v/googleapi-python?label=PyPI)

### Key Features

---

- One shared OAuth2 flow (`GoogleService`): token caching, refresh and the local-server login handshake are handled once for every service.
- API responses are deserialized into typed model classes (`Events`, `EventsList`, `MailMessage`, `KeepNote`, ...) so you get attribute access and autocomplete instead of nested `dict` lookups.
- `Enum`-backed values for colors, event types, timezones and mail formats, no more magic strings.
- Draft classes (`EventsDraft`, `KeepNoteDraft`) validate your payload *before* it hits the API.
- Fully typed and verified with Pyright in strict mode. Ships `py.typed`.

## Table of Contents

- [Installation](#installation)
- [Services](#services)
- [Usage](#usage)
- [Credits](#credits)

# Installation

---

_Python 3.12 or higher is required_

```bash
# Linux/macOS/Windows
pip install googleapi-python
```

The package installs as `googleapi-python` and imports as `gap`.

## Google Credentials

---

Every service needs an OAuth2 client secret from the [Google Cloud Console](https://console.cloud.google.com/apis/credentials).

1. Create a project and enable the API you want (Calendar, Gmail, Keep and/or Sheets).
2. Create an **OAuth client ID** of type *Desktop app* and download the JSON.
3. Save it as `client_secret.json` in a directory of your choosing. That directory is your `token_path`.

On first run the wrapper opens a browser for you to authorize, then caches the token
next to your secret (`calendar_token.json`, `mail_token.json`, `keep_token.json`, `sheets_token.json`).
Those token files are per-service because each one carries different scopes.

### Signing in on a remote machine

On a server you reach over SSH there's no browser for that first sign-in. `sign_in()` prints a link and waits in the
terminal instead:

```python
from pathlib import Path

from gap import SheetsService

sheets = SheetsService.sign_in(token_path=Path("~/.config/gap").expanduser())
```

1. Open the printed link in a browser on any computer, sign in and approve.
2. Google sends the browser to `localhost:8765`, which fails to load on that computer.
3. Copy the address from the address bar, paste it in the terminal and press Enter. The token is saved in `token_path`.

To skip the copy and paste, first run the printed command on the browser's computer, eg.
`ssh -L 8765:localhost:8765 you@server`. The tunnel carries the page to the server, the page says you're signed in,
and pressing Enter in the terminal finishes.

From then on, building the service reuses the token with no browser. All the services have `sign_in()`, and `port` picks a
port other than 8765.

> ⚠️ Keep `client_secret.json` and every `*_token.json` out of version control.

## Configuring via `local.ini`

---

Rather than passing `token_path` at every call site, point a `[GAP]` section at the
directory your credentials live in:

```ini
[GAP]
# The directory holding client_secret.json and the cached *_token.json files.
# Relative paths are resolved against this file's directory, so `.` is next to the ini.
TOKEN_PATH = .
```

```python
from pathlib import Path

from gap import CalendarService

calendar = CalendarService.from_ini(file=Path("./local.ini"))
```

`from_ini` lives on `GoogleService`, so `MailService` and `KeepService` get it too.
A relative `TOKEN_PATH` is anchored to the ini file, never the CWD, so the same config
resolves the same way no matter which directory you run from. Absolute paths (and `~`)
are honoured as written.
Note this configures *where* the credentials live, it does not replace them, since
`client_secret.json` and the token cache are Google's own formats.

### Storing your Calendar IDs

`CalendarService` also picks up a `[GAP.Calendars]` section, a plain `name = id`
mapping, so you can keep as many Calendars as you like out of your source:

```ini
[GAP.Calendars]
personal = primary
Work = c_abc123@group.calendar.google.com
Holidays = en.usa#holiday@group.v.calendar.google.com
```

Names keep the case you typed them in, and `get_calendar_list()` prints the Calendars
on your account in nearly this format already, so filling the section is copy/paste.

```python
calendar = CalendarService.from_ini(file=Path("./local.ini"))

# Every configured Calendar, no arguments needed.
events = calendar.get_all_events()

# Or grab one ID by name instead of pasting it around.
events = calendar.get_calendar_events_by_date(calendar_id=calendar.resolve_calendar("Work"))
```

`calendars` is a `list[CalendarID]` you can also set yourself; it is empty on a service
built with `CalendarService(token_path=...)`. Calling `get_all_events()` with nothing
configured raises rather than handing back an empty list. Use `ini_load_calendars()`
directly if you want the pairs without a service attached.

# Services

---

| Service | Google API | Scope |
| --- | --- | --- |
| `CalendarService` | Calendar v3 | `https://www.googleapis.com/auth/calendar` |
| `MailService` | Gmail v1 | `gmail.readonly` + `gmail.compose` |
| `KeepService` | Keep v1 | `https://www.googleapis.com/auth/keep` |
| `KeepServicePersonal` | Private Android endpoint | Master-token auth via `gpsoauth` |
| `SheetsService` | Sheets v4 | `https://www.googleapis.com/auth/drive.file` |

> ⚠️ `KeepService` talks to the **official** Keep API, which is a Google Workspace
> service. It will not authorize a personal Gmail account, and `list_notes()` only
> returns notes your app created or that were explicitly shared with it.

> ⚠️ `KeepServicePersonal` uses the private Android `notes/v1/changes` endpoint
> for consumer `@gmail.com` accounts. It is **not** a `GoogleService` subclass,
> it handles its own auth via `gpsoauth` master-token exchange. Install with
> `pip install googleapi-python[personal]` to pull the `gpsoauth` dependency.

# Usage

---

## Calendar

```python
from datetime import datetime, timedelta
from pathlib import Path

from gap import CalendarColorEnum, CalendarService, EventsDraft, LocalTimeZoneEnum
from gap._types import EventsDraftTyped

calendar = CalendarService(token_path=Path(__file__).parent)

data: EventsDraftTyped = {
    "summary": "Google API Test Event",
    "location": "Seattle, Washington",
    "description": "The answer to everything is 42....",
    "start": {"dateTime": (datetime.now() + timedelta(hours=4)).isoformat(), "timeZone": LocalTimeZoneEnum.PST},
    "end": {"dateTime": (datetime.now() + timedelta(hours=5)).isoformat(), "timeZone": LocalTimeZoneEnum.PST},
    "reminders": {"useDefault": True},
    "colorId": CalendarColorEnum.bold_red,
}

draft = EventsDraft(calendar_id="primary", data=data)
event = calendar.create_event(event=draft)
print(event)
```

Finding the calendar you want, then pulling everything on it:

```python
# A human readable "Name | ID" listing of every calendar on the account.
print(calendar.get_calendar_list())

events = calendar.get_calendar_events_by_date(calendar_id="primary", max_results=25)
for event in events.events:
    print(event.summary, event.start)
```

## Gmail

```python
from pathlib import Path

from gap import MailMessage, MailService

mail = MailService(token_path=Path(__file__).parent)

message = MailMessage().to_email(
    to_email="someone@example.com",
    from_email="me@example.com",
    subject="Sent via GAP",
    body="Hello from the wrapper.",
)

# Save as a draft.
draft = mail.create_draft(body=message)

# Or send it straight away.
sent = mail.send_message(body=message)
```

## Keep (Workspace)

```python
from pathlib import Path

from gap import KeepNoteDraft, KeepService

keep = KeepService(token_path=Path(__file__).parent)
note = keep.create_note(draft=KeepNoteDraft(title="Groceries", list_items=[("Milk", False), ("Eggs", True)]))
print(note.text)
```

## Keep (Personal / consumer)

> Requires `pip install googleapi-python[personal]` for the `gpsoauth` dependency.

```python
from gap import KeepChecklistPersonal, KeepServicePersonal

keep = KeepServicePersonal(email="you@gmail.com", master_token="aas_et/...")
keep.sync()

for note in keep.get_notes():
    print(note.title)

# Add an entry to a checklist, at the bottom by default.
shopping = keep.find_note(title="Shopping")
if isinstance(shopping, KeepChecklistPersonal):
    milk = shopping.add_item("Milk")
    shopping.add_item("2%", parent=milk)

# Or make a new checklist.
packing = keep.create_checklist(title="Packing")
packing.add_item("Socks")

# Every change above is sent here.
keep.sync()
```

A master token comes from a one time `oauth_token`. Sign in at https://accounts.google.com/EmbeddedSetup, copy the
`oauth_token` cookie (it starts `oauth2_4/`), then exchange it once and keep the result somewhere safe:

```python
token = KeepServicePersonal.exchange_token(email="you@gmail.com", oauth_token="oauth2_4/...")["Token"]
```

## Sheets

Create a spreadsheet, write a header and some rows, then bold and freeze the header:

```python
from pathlib import Path

from gap import SheetsService

sheets = SheetsService(token_path=Path(__file__).parent)

spreadsheet = sheets.create_spreadsheet(title="Groceries", tab_titles=["Shopping"])
tab = spreadsheet.tabs[0]

sheets.update_values(tab=tab, rows=[["Item", "Count"], ["Milk", 2], ["Eggs", 12]])
# A method that changes a tab returns it as it now is, eg. with its frozen header row.
tab = sheets.format_header(tab=tab)
tab = sheets.fit_columns(tab=tab)
print(spreadsheet.spreadsheet_url)

# Add rows below the last filled row, then read the whole tab back.
sheets.append_values(tab=tab, rows=[["Bread", 1]])
for row in sheets.get_values(tab=tab):
    print(row)
```

Each tab carries its spreadsheet's ID, and the methods take just the tab. `cells` names cells inside it in A1
notation, eg. `cells="A2:C"`, and gap adds the quoted tab name. For an existing spreadsheet, find the tab
by name:

```python
tab = sheets.get_spreadsheet(spreadsheet_id="1abc...").find_tab("Shopping")
```

Values are written as if you typed them, so `"=SUM(B2:B4)"` becomes a formula. Pass
`value_input=SheetsValueInputEnum.raw` to store each value exactly as sent.

`get_values()` reads numbers and checkboxes as real values, eg. `60` and `True`, and rows index like a list
(`rows[0]` is the first row). To change rows and write them back, read them with
`value_render=SheetsValueRenderEnum.formula`. A formula then reads as `"=SUM(B2:B4)"` instead of its result,
and writing the rows back keeps it.

### Editing rows and tabs

A row is named by its sheet row number, the number down the side of the spreadsheet, starting at 1.
`find_row()` gives that number for the rows `get_values()` read, ready for `update_cell()`, `delete_rows()` and
`insert_rows()`. Inserting or deleting rows above a found row puts its number out of date, so read the rows again:

```python
rows = sheets.get_values(tab=tab)
row = rows.find_row(column="Item", value="Milk")
if row is not None:
    # Change the count on Milk's row. `column()` gives the letters of a header, eg. "B".
    sheets.update_cell(tab=tab, cell=f"{rows.column('Count')}{row}", value=3)

    # Or delete Milk's row. The rows below move up, and formulas follow them.
    tab = sheets.delete_rows(tab=tab, start=row)

# Insert two rows at row 2 and write them there. Row 2 and the rows below it move down.
tab = sheets.insert_rows(tab=tab, start=2, rows=[["Butter", 1], ["Jam", 2]])
```

For many rows at once, number them with `first_row` and send one request for each change:

```python
rows = sheets.get_values(tab=tab)
count = rows.column("Count")
# Set every count to 0, then delete the rows whose item ran out.
sheets.update_cells(tab=tab, cells={f"{count}{number}": 0 for number in range(rows.first_row + 1, rows.first_row + len(rows))})
empty = [number for number, row in enumerate(rows.values, start=rows.first_row) if row[0] in ("Jam", "Bread")]
tab = sheets.delete_rows(tab=tab, numbers=empty)
```

`delete_rows(numbers=...)` takes the sheet row numbers as the tab was before the call, in any order, and deletes
from the bottom up.

New rows copy the format of the row above them, eg. its checkboxes and currency. At row 1, or under a frozen
header, new rows copy the format of the row below them instead. The header's bold stays on the header.
The copy takes whatever format the neighbouring row has, eg. a bold "Total" row, without its values. Pass
`inherit_format=False` for plain rows. Without `rows`, `insert_rows()` inserts `count` empty rows, by default 1.

A formula's range only grows for rows inserted inside it. Rows inserted at a "Total" row land below its
`=SUM(B2:B5)` and stay out of the total. `=SUM(INDIRECT("B2:B" & ROW() - 1))` always sums down to the row above it.

`rename_tab()` returns the renamed tab. Use the returned tab for the calls after the rename, because the methods that
read or write cells find a tab by its name:

```python
tab = sheets.rename_tab(tab=tab, title="Groceries")
```

`delete_tab()` deletes a tab and everything on it. Google refuses to delete a spreadsheet's last tab.

### Formatting

`column_ranges()` gives the cells under each header, so a format finds its column by the header's name:

```python
from gap import SheetsAlignEnum, SheetsNumberFormatEnum, column_ranges

header = ["Tool", "Brand", "Price", "Bought", "Link"]
rows = [header, ["Drop light", "", 25.5, False, ""], ["Retractable power cord", "Vevor", 60, False, ""]]

spreadsheet = sheets.create_spreadsheet(title="Garage Tools", tab_titles=["Tools"])
tab = spreadsheet.tabs[0]
sheets.update_values(tab=tab, rows=rows)

columns = column_ranges(header)  # {"Tool": "A2:A", "Brand": "B2:B", "Price": "C2:C", ...}
tab = sheets.format_header(tab=tab)
tab = sheets.format_cells(tab=tab, cells="A:E", align=SheetsAlignEnum.center)
tab = sheets.format_cells(tab=tab, cells=columns["Price"], number_format=SheetsNumberFormatEnum.currency)
tab = sheets.add_checkboxes(tab=tab, cells=columns["Bought"])
# No `cells` bands the whole tab, and the rows added later are banded too.
tab = sheets.add_banding(tab=tab)
tab = sheets.set_column_widths(tab=tab, widths={"A": 222})
```

`format_cells()` changes only the settings you pass. `bold=True` on the price column keeps the column's currency format, and
`bold=False` turns bold off. A call with nothing to change sends nothing.

`add_dropdown()`, `add_borders()`, `add_highlight()`, `merge_cells()`, `clear_format()` and `clear_validation()`
take `cells` the same way. `cells=""` names the whole tab, and whole columns and rows work too, eg. `"A:E"` and
`"1:3"`. Colours are `"#RGB"` or `"#RRGGBB"` strings, eg. `fill_color="#B7E1CD"`.

A cell holds only one banding, so a second `add_banding()` over it is refused. `add_banding(replace=True)` removes
the tab's banding first.

`add_dropdown(strict=True)` refuses a value typed in Sheets that isn't in the list. A value written through gap
is accepted either way.

> ⚠️ `SheetsService` uses the `drive.file` scope, which only reaches the spreadsheets it created.
> To reach every spreadsheet on your account, set
> `SheetsService.SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]` before building the service,
> delete `sheets_token.json` and sign in again.

# Credits

---

Google and the related packages around their API.

[Repo]: https://github.com/k8thekat/GoogleAPI-python
[Issues]: https://github.com/k8thekat/GoogleAPI-python/issues
