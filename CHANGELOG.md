# Version - 6.3.0 - [447c903](https://github.com/k8thekat/GoogleAPI-python/commit/447c903)
- *Claude AI-Assisted*

## Release notes
- `SheetsService` formats cells, sets column widths and merges cells. It adds checkboxes, dropdowns, banding, borders and highlights.
- `format_cells()` changes only the settings you pass, eg. `bold=True` keeps a currency format. A setting left as None stays as it is.
- The formatting methods take colours as "#RGB" or "#RRGGBB", and `cells=""` names the whole tab.
- `SpreadsheetTab.grid_range(cells)` turns A1 notation into the grid range a raw `batchUpdate` request takes.
- `column_ranges(header)` gives the cells under each header, eg. `{"Tool": "A2:A"}`, ready for a formatting method's `cells`.
- `add_banding()` raises `HttpError` over a banded cell. Pass `replace=True` to remove the tab's banding first.
- `add_dropdown(strict=True)` refuses a value typed in Sheets that isn't in the list. A value written through gap is accepted.

## Sheets formatting
- Added formatting methods to `SheetsService`.

### __init__.py
- Bumped the version to 6.3.0.

### _enums.py
- Added `SheetsAlignEnum`, `SheetsVerticalAlignEnum` and `SheetsWrapEnum`.
- Added `SheetsNumberFormatEnum` and `SheetsBorderEnum`.

### _sheets.py
- Added `column_ranges()` for the cells under each header.
- Added `SpreadsheetTab.grid_range()` for cells in A1 notation.

### _types.py
- Added TypedDicts for the formatting requests.
- Extended `CellFormatTyped`, `TextFormatTyped` and `SheetsRequestTyped`.

### modules.py
- Exported `column_ranges`.

### services.py
- Added `format_cells()`, `set_column_widths()` and `merge_cells()`.
- Added `add_checkboxes()`, `add_dropdown()` and `clear_validation()`.
- Added `add_banding()`, `add_borders()` and `add_highlight()`.
- Added `clear_format()`.

### README.md
- Added a "Formatting" section.

### tests
- Added tests for the formatting methods and parsers.
- Moved `batch_requests()` into `conftest.py`.
- Added a `spreadsheets().get` stub.

## neko_devkit 0.5.0

### pyproject.toml
- Moved the neko_devkit pin to v0.5.0.

### uv.lock
- Updated neko_devkit to v0.5.0.

### .github/workflows/changelog.yml
- Moved the neko_devkit pin to v0.5.0.

# Version - 6.2.0 - [c2e4efa](https://github.com/k8thekat/GoogleAPI-python/commit/c2e4efa)
## Release notes
- `SheetsService` inserts and deletes rows, renames and deletes tabs, and writes cells with `update_cell()` and `update_cells()`.
- `format_header()` and `fit_columns()` return the changed `SpreadsheetTab` instead of the `Spreadsheet`. Keep it, eg. `tab = sheets.format_header(tab=tab)`.
- A method that changes a tab returns that tab as it now is, eg. `insert_rows()`, `delete_rows()` and `rename_tab()`.
- `insert_rows()` copies the format of the row above, eg. checkboxes and currency. Under a frozen header it copies the row below, and `inherit_format=False` inserts plain rows.
- `rename_tab()` returns the renamed tab. Use it for the calls after the rename, because the methods that read or write cells find a tab by its name.
- `SpreadsheetValues.find_row()` gives the sheet row number of a value under a header, and `SpreadsheetValues.column()` gives a header's column letters.
- `SpreadsheetValues.first_row` numbers the rows read, eg. `enumerate(rows.values, start=rows.first_row)`.
- `delete_rows(numbers=[...])` deletes several rows in one request, and `update_cells()` writes several cells in one request.
- A formula's range only grows for rows inserted inside it. Rows inserted at a "Total" row stay out of its `=SUM(...)`.
- `SheetsService` creates spreadsheets and tabs, reads, overwrites, appends to and clears ranges, and bolds and freezes a header row.
- `SheetsService.get_values()` reads numbers and checkboxes as real values, eg. `60` and `True`. Read with `value_render=SheetsValueRenderEnum.formula` to write rows back with their formulas.
- The `SheetsService` methods take just the tab, which carries its spreadsheet's ID, plus `cells` in A1 notation without the tab's name. Find a tab of an existing spreadsheet with `Spreadsheet.find_tab()`.
- `GoogleService.sign_in()` signs in once on a machine without a browser, eg. a server you reach over SSH. It prints a link, and you paste the address the browser lands on back into the terminal. An `ssh -L` tunnel skips the paste. All the services have it.
- `SheetsService` signs in with the `drive.file` scope, which only reaches the spreadsheets gap created. To widen it, set `SheetsService.SCOPES`, delete `sheets_token.json` and sign in again.

## Sheets row and tab editing
- *Claude AI-Assisted*
- Added row and tab editing to `SheetsService`.
- Added an offline test suite.
- Bumped the version to `6.2.0`.

### gap/services.py
- Added `delete_rows()`, `insert_rows()`, `rename_tab()`, `delete_tab()`, `update_cell()` and `update_cells()`.
	- `insert_rows()` writes its rows after the insert, a second request.
	- `delete_rows()` takes a block from `start`, or a list of row numbers.
	- `delete_rows()` with no row numbers and `update_cells()` with no cells send no request.
- Returned the changed tab from the methods that change a tab.
	- `format_header()` and `fit_columns()` returned the `Spreadsheet` before.

### gap/_sheets.py
- Added `column_letter()`, `SpreadsheetValues.find_row()`, `column()` and `first_row`.
	- They count from the top left of the tab, wherever the read started.
- Updated the docstrings that pointed at a fresh read after a rename.

### gap/_types.py
- Added the request types for inserting, deleting and clearing validation.
- Added the types of a batch values write.

### gap/_resources.py
- Added `batchUpdate` to the values shim.

### gap/modules.py
- Exported `column_letter`.

### gap/__init__.py
- Bumped the version to `6.2.0`.

### README.md
- Added an "Editing rows and tabs" section.

### tests/
- Added pytest tests against a stand-in for Google's client.

### pyproject.toml
- Added pytest to the `dev` group, and the pytest settings.
- Added the test folder to the landing check and its lint ignores.

### uv.lock
- Locked pytest.

## Google Sheets service
- *Claude AI-Assisted*
- Added `SheetsService` for the Google Sheets v4 API.
- Bumped the version to `6.1.0`.

### gap/services.py
- Added `SheetsService` and its nine endpoint methods.
	- A failed request raises its `HttpError`.
	- The methods that work on a tab take the `SpreadsheetTab` and `cells`.
	- `get_values()` takes `value_render`, and reads real numbers and bools by default.
- Added `GoogleService.sign_in()`, a sign-in for a machine without a browser.
	- It takes the pasted address, or the redirect through an `ssh -L` tunnel.
- Moved finding the client secret and saving the token into `_client_secret()` and `_save_token()`.
	- `_authorize()` and `sign_in()` share them.

### gap/_sheets.py
- Added the `Spreadsheet`, `SpreadsheetTab`, `SpreadsheetUpdate` and `SpreadsheetValues` models.
	- `SpreadsheetTab` carries its spreadsheet's ID and quotes its own A1 ranges with `a1()`.
	- `Spreadsheet.find_tab()` finds a tab by its name.
	- `SpreadsheetValues` indexes like a list of rows, and pads short rows with "".

### gap/_types.py
- Added TypedDicts for the Sheets request and response shapes.

### gap/_resources.py
- Added the Sheets Resource typing shims.

### gap/_enums.py
- Added `SheetsValueInputEnum` for `RAW` and `USER_ENTERED` writes.
- Added `SheetsValueRenderEnum` for unformatted, formatted and formula reads.

### gap/modules.py
- Re-exported the Sheets models and Resource shims.

### gap/__init__.py
- Bumped `__version__` and `version_info` to 6.1.0.

### README.md
- Added a Sheets usage section and services table row.
- Added signing in on a remote machine.

### CLAUDE.md
- Added `SheetsService` and `_sheets.py` to the architecture notes.

# Version - 6.0.0 - [aff87d3](https://github.com/k8thekat/GoogleAPI-python/commit/aff87d3)
## Release notes
- BREAKING: `EventsDraft` no longer sets `color_id`, `event_type` and `reminders` on its own, and `EventsDraft.to_dict()` leaves them out. Set them on the draft to read them back. `CalendarService.create_event()` still fills them in when the draft leaves them unset.
- BREAKING: `CalendarService.delete_event()`, `KeepService.delete_note()`, `MailService.get_message()`, `MailService.get_draft()` and `MailService.append_draft()` raise the `HttpError` of a failed request. They no longer log it and return None. Catch `googleapiclient.errors.HttpError` where you checked for None.
- BREAKING: `KeepServicePersonal` no longer takes `queue_interval`, and `QUEUE_INTERVAL` is gone. The library never read either one. Drop the argument.
- BREAKING: The package installs as `googleapi-python` now, and still imports as `gap`. Install it with `pip install googleapi-python`, or `pip install googleapi-python[personal]` for `KeepServicePersonal`.
- `CalendarService.update_event()` changes only the fields set on the draft. The Event keeps its own colour, type and reminders.
- `CalendarService.get_all_events()` takes `since_time`, `upto_time` and `max_results`, the same as `get_calendar_events_by_date()`.
- `Events.color_id` holds the string the API sends, eg. "11".
- `MailService.append_draft()` keeps the Draft's plain text when the Draft also has an HTML part, and keeps every header and the thread. The HTML part is dropped.
- `MailService.get_message()`, `MailService.get_draft()` and `MailService.append_draft()` always return a `MailMessage`.
- `MailMessage.prepared()` sends `threadId` when `thread_id` is set.
- `MailService.LABELS` starts as an empty list. Reading it before `get_labels()` no longer raises an `AttributeError`.
- The OAuth token file a `GoogleService` writes is now readable by its owner only (mode 0600). A token file an older version wrote is changed to 0600 the next time the service is built.
- `KeepServicePersonal.sync()` follows an entry deleted, nested, un-nested or moved to another checklist in the Keep app. A deleted entry leaves its collection, a moved one joins its new collection.
- `KeepServicePersonal.sync()` skips a part of a `type` `KeepTypeEnum` doesn't list, and keeps the rest of the response.
- `KeepServicePersonal.sync()` raises `KeepSyncError` when the response can't be folded into the graph. The queued edits and the cursor are kept.
- Leaving a `with KeepServicePersonal(...)` block that raised no longer syncs. The edits stay queued and the block's error propagates.
- Assigning to `KeepItemsPersonal[index]` deletes the replaced entry on the next sync. A slice raises `TypeError` for assignment and `del`.
- The `personal` extra hint names the new distribution: `pip install googleapi-python[personal]`.

## Docstring follow-up
- *Claude AI-Assisted*

### gap/services.py
- Reworded `sync()` in plain terms, and said that sending an edit twice is safe.
- Added the `HttpError` an `update_event()` can raise.
- Said the edits stay queued when `with`'s closing sync fails.
- Named the install line in the `KeepSyncError` docstring.

### gap/_keep.py
- Reworded the collection docstrings: what a delete or replace sends, and which child is queued.
- Said where a delete or move made in the Keep app comes from.
- Said that moving an entry on a checklist isn't supported yet.

### gap/_calendar.py
- Fixed the `EventsDraft` docstring saying `start` and `end` are always required.
	- They're checked when given, and only `create_event()` needs them.

### TODO.md
- Added the partial update typing and the entry move items.

## Style sweep
- *Claude AI-Assisted*

### gap/services.py
- Imported the models from their own modules, as the rest of the package does.
- Moved the Resource shim imports under `TYPE_CHECKING`.
	- They only type the `service` attributes.
- Folded `_find_secret()` into `_authorize()`, its only caller.
- Folded `_build_payload()` into `_post()`, its only caller.
- Added blank lines between the blocks of `_update_orphans()`.
- Split the semicolon sentences in the `sync()` and `get_draft()` comments and log calls.
- Reworded the token comments to name the account's owner.
- Reworded `include_spam_trash` as "If X or not".
- Added the space before the colon in the class docstrings.
- Changed the `KEEP_ROOT` comment to a plain comment.

### gap/modules.py
- Changed the dashed banner to a region.
- Removed the whole file `# ruff: noqa`.
	- The project's ruff config ignores the star import rules it covered.
- Sorted `__all__`.

### gap/_types.py
- Corrected the `NotePersonalPartsTyped` comment.
	- A raw `type` only compares after `KeepTypeEnum(...)` converts it.
- Reworded `useDefault` as "If X or not".

### gap/_keep.py
- Added the space before the colon in the `Parameters` entries.
- Reworded the boolean parameters as "If X or not".
- Changed the `NotesPartTypes` comment to a plain comment.

### gap/_calendar.py
- Added the space before the colon in the `Attributes` entries.
- Reworded the `CalendarList` summary to name the Google Account.

### gap/_mail.py
- Added the space before the colon in the `Attributes` entries.

### gap/_enums.py
- Added the space before the colon in the `Enums` entries.

## Bug fixes for 6.0.0
- *Claude AI-Assisted*
- Bumped the version to `6.0.0`.

### gap/services.py
- Changed `update_event()` to send `events().patch()` with the draft's fields only.
	- The old body is commented out above the new one.
- Moved the draft defaults into `create_event()`.
- Added the window and `max_results` to `get_all_events()`.
- Removed the `HttpError` handling from `delete_event()`, `delete_note()`, `get_message()` and `get_draft()`.
	- The old code in `delete_event()`, `get_draft()` and `append_draft()` is commented out above the new code.
- Narrowed the return types of `get_message()`, `get_draft()` and `append_draft()`.
- Added `MailService.__init__()` to start `LABELS` empty.
- Changed `_authorize()` to write the token file with mode 0600.
- Wrapped a failed fold in `KeepSyncError`.
- Kept the cold cursor local on a forced resync.
	- A second resync demand on a cold sync raises instead of looping.
- Skipped the sync in `__exit__()` when the `with` body raised.
- Commented out `queue_interval` and `QUEUE_INTERVAL`.
- Removed the unused `list` converter from `ini_load()`.
- Updated the three `pip install` hints to `googleapi-python`.
- Reworded the `sync()` and `KeepSyncError` docstrings.
- Replaced a local path in the `from_ini()` example.

### gap/_calendar.py
- Removed the defaults from `EventsDraft.__init__()`.
- Changed `to_dict()` to send `colorId` as a string.
- Typed `Events.color_id` as a string.

### gap/_resources.py
- Added `patch` to `EventsResource`.

### gap/_mail.py
- Fixed `update_email()` wiping a text and HTML Draft's content.
	- It reads the `text/plain` part when the top level body is empty.
- Changed `update_email()` to copy every header of the fetched message.
	- The old body is commented out above the new one.
- Added `threadId` to `prepared()`.
- Removed the unused `_raw_response` attribute.

### gap/_keep.py
- Fixed `to_dict()` sending cleared or stale `superListItemId`, `parentServerId`, `sortValue` and `baseVersion`.
- Fixed a moved entry keeping its old `parentServerId`.
- Changed `KeepItemsPersonal.__setitem__()` to a delete and an insert.
- Rejected slices in `__setitem__()` and `__delitem__()`.
- Changed `KeepItemPersonal.update()` to drop deleted entries and move nested or moved ones.
	- The entry's class follows the move between `KeepItemPersonal` and `KeepSubItemPersonal`.
- Skipped a part of unknown type in `from_raw()`.
- Corrected the `on_attach`, `on_detach` and `items` docstrings.
- Removed the unused `_dirty` field.

### gap/__init__.py
- Bumped `__version__` and `version_info` to 6.0.0.

### TODO.md
- Removed the error policy and `queue_interval` items, both done.
- Kept the backoff item on its own.

## Repo upkeep
- *Claude AI-Assisted*
- Renamed the distribution to `googleapi-python`, it still imports as `gap`.

### pyproject.toml
- Renamed the project to `googleapi-python`.
- Added the `[tool.land_check]` and `[tool.vulture]` tables.
- Removed the docstring template from the package data.
- Removed a stale `docs/extensions` exclude.

### uv.lock
- Updated the project's name.

### gap/__init__.py
- Set `__license__` to `GPL-3.0-or-later`.
- Set `version_info.releaseLevel` to "release", to match the Production/Stable classifier.

### gap/numpy_templates/numpy_overwrite.mustache
- Removed it, autoDocstring uses neko_devkit's template.

### MANIFEST.in
- Removed the docstring template.

### .vscode/settings.json
- Pointed autoDocstring at neko_devkit's `numpy.mustache`.

### build.bash
- Added a check that the typed tag matches `__version__`.
- Quoted the variables.

### .github/workflows/build.yml
- Fixed the build making no wheel for the upload.

### .github/workflows/changelog.yml
- Removed the template's setup notes.

### .github/scripts/github_user_id.sh
- Removed a stray first line.

### README.md
- Updated the install lines and badge for the new name.

### CLAUDE.md
- Updated the docstring template, `build.bash`, shim and TODO format lines.

### NOTES.md
- Fixed what it says `build.bash` checks, added `version_info` to the version bump list.
- Pointed the commit format at the global instructions.

### TODO.md
- Rewrote it in plain bullets, each item checked against the code.

### ISSUES.md
- Changed the warnings and notes to GitHub alerts.

### local.py
- Added the GPL header and a named logger.

# Version - 5.2.0 - [a4014d3](https://github.com/k8thekat/GoogleAPI-python/commit/a4014d3)
## Release notes
- `KeepBasePersonal.sort_value` reads and sets a part's position. A new value is sent on the next `KeepServicePersonal.sync()`.
- `KeepChecklistPersonal.add_item()` adds an entry to a checklist, nested under `parent` when one is given. Without a `sort_value` the entry goes to the bottom, or last under `parent`.
- Setting `KeepNotePersonal.label_ids` is now sent on the next `sync()`.
- `KeepServicePersonal.create_checklist()` creates an empty checklist with a title.
- `KeepServicePersonal.get_notes()` lists the notes and checklists the service holds after a `sync()`.
- `KeepServicePersonal.find_note()` returns the first match for a title, ignoring the whitespace around it.

## Keep checklist writes
- *Claude AI-Assisted*
- Bumped the version to `5.2.0`.

### gap/_keep.py
- Added a public `sort_value` to `KeepBasePersonal`.
	- Tracked `_sort_value`, a change to it was never sent before.
- Added `KeepChecklistPersonal.add_item()`.
- Added `KEEP_NODE_SETTINGS` for the parts we create.
- Fixed `label_ids` edits never being sent.
	- It was missing from the tracked fields.

### gap/services.py
- Added `KeepServicePersonal.create_checklist()`.
- Added `KeepServicePersonal.get_notes()` and `find_note()`.

### gap/_types.py
- Added the Keep fields a live dump showed, eg. `moved` and `superListItemServerId`.

### README.md
- Fixed the consumer Keep example, `keep.notes` doesn't exist.
- Added checklist and master token examples.

### ISSUES.md
- Updated the wire shape and auth notes after the live run.

### gap/__init__.py
- Bumped `__version__` and `version_info` to 5.2.0.

### TODO.md
- Updated the consumer Keep items after the first live run.
- Removed the `gpsoauth` floor item, 2.0.0 worked live.
- Removed a finished `build.bash` item.
- Updated the wire shapes item after checking them against a live dump.

# Version - 5.1.1 - [5505415](https://github.com/k8thekat/GoogleAPI-python/commit/5505415)
## Release notes
- `CalendarService.get_calendar_list()` and `MailService.get_profile()` work again. In 5.1.0 each raised an `AttributeError`.

## Style pass
- *Claude AI-Assisted*
- Removed the em dashes from the code, the docs and the config comments.
- Reworded the sentences those dashes joined.

### gap/services.py
- Updated the optional `gpsoauth` import to a lookup by name.
	- A plain import needed a type ignore that was wrong whenever the extra was installed, or missing.
- Fixed 70 docstring parameters to read `name : type`.
- Added blank lines in `_build_parts()`.

### gap/_keep.py
- Fixed 13 docstring parameters to read `name : type`.
- Updated four docstring types to the `_KeepChildT` the signatures use.
- Reformatted with ruff.

### gap/_calendar.py
- Fixed 10 docstring parameters to read `name : type`.
- Updated the `data` type in `validate_keys()` to match its signature.

### gap/_mail.py
- Fixed 9 docstring parameters to read `name : type`.

### gap/_utils.py
- Fixed 2 docstring parameters to read `name : type`.

### gap/_resources.py
- Reformatted with ruff.

### local.py
- Fixed the docstring, which said the file is git ignored.

### CLAUDE.md
- Fixed the `local.py` line, which said the file is git ignored.

## Resource shim names
- *Claude AI-Assisted*
- Bumped the version to `5.1.1`.

### gap/_resources.py
- Fixed `calendar_list()` and `get_profile()`, renamed back to `calendarList()` and `getProfile()`.
	- `build()` returns Google's own Resource, which only has the camelCase names.
- Added a comment that a shim method keeps Google's name.

### gap/services.py
- Fixed the two calls that used the snake_case names.

## Dev tooling moved to neko_devkit
- *Claude AI-Assisted*

### local.py
- Removed the copied `LogHandler`, `Launcher`, `upgrade()` and the JSON dump TypedDicts.
	- Added imports of `Launcher`, `build_parser` and `run_launcher` from neko_devkit in their place.
- Updated `CONFIG_PATH` to read `.local.ini`.

### gap/numpy_templates/docstring_attrs.py
- Removed the script, `neko-docstring-attrs` from neko_devkit replaces it.
	- The wheel no longer ships it.

### .vscode/tasks.json
- Updated the docstring attribute tasks to run `neko-docstring-attrs` from the venv.
- Added the two "Docstring: Check Parameters" tasks from Python_Template.

### .local.ini.sample
- Renamed from `local_example.ini`.

### .gitignore
- Updated the project folders and the ini file to take a `.` prefix.
	- The old `local.ini` name stays ignored.

### pyproject.toml
- Added the `neko-devkit` dev dependency, sourced from git at `v0.4.0`.
- Updated the ruff and pyright excludes from `logs` to `.logs`.

### uv.lock
- Added `neko-devkit` 0.4.0.

### .github/workflows/changelog.yml
- Moved the neko_devkit pin to v0.4.0.

## License metadata
- *Claude AI-Assisted*

### pyproject.toml
- Updated `license` to the SPDX string `GPL-3.0-or-later`.
	- setuptools drops the table form on 2027-02-18.
- Added `license-files`.
- Removed the license classifier.
- Raised the `setuptools` minimum to `77.0`.

### CLAUDE.md
- Updated the `setuptools` minimum under Tooling.

## Global rules pointer
- *Claude AI-Assisted*

### CLAUDE.md
- Added a pointer to the global CLAUDE.md and CODING_STYLE.md.
- Fixed the docstring parameter rule to `name : type`.
	- Its own example and the global rule both put a space before the colon.

## neko_devkit pin
- *Claude AI-Assisted*

### .github/workflows/changelog.yml
- Moved the neko_devkit pin to v0.3.1.
	- It writes the subject line as the theme for a commit with no theme line.

## neko_devkit changelog
- *Claude AI-Assisted*

### .github/workflows/changelog.yml
- Replaced with the neko_devkit workflow, pinned to v0.2.0.
- Moved the trigger from `main` to `development`.
	- `neko-changelog` skips the commits on main.

### .github/scripts/gen_changelog.py
- Removed, `neko-changelog` replaces it.

### CHANGELOG.md
- Added the 5.1.0 version header for `neko-changelog`.

## Changelog generator fixes


### .github/scripts/gen_changelog.py *w/Claude
- Version lookup also accepts the older `## Version -` header.
- Fixed the first line of every commit being dropped; `git log` was passed `'--format="%B"'`, and without a shell the quotes are literal.
	- Theme headers were lost and a `$` first line was never skipped once a release spanned more than one commit.
- Headers are one `#` deeper than the commit line and always spaced, so `# file.py` becomes `## file.py` and `## Sub` nests as `### Sub`.
- Branch check uses `git branch --show-current` instead of the first line of `git branch`, which is alphabetical.
- The branch error message reported the closed `changelog` file instead of the branch.

## Docstring separator and docs alignment


### gap/numpy_templates/numpy_overwrite.mustache
- Fixed parameter separator from `name:` to `name :` (space before colon) to match numpydoc spec.

### CLAUDE.md
- Updated docstring example to match the corrected template.

### NOTES.md
- Corrected `$` prefix explanation; each hidden line needs its own `$`.

### .vscode/settings.json
- Enabled `python.analysis.supportRestructuredText` so Pylance renders `:class:` roles in hovers.

### uv.lock
- Added lockfile.

# Version - 5.1.0 - [c1a197e](https://github.com/k8thekat/GoogleAPI-python/commit/c1a197e)

# Changelog

## Added `MailService.send_message()` and Resource shim cleanup

# gap/services.py *w/Claude
- Added `send_message()` — sends a composed `MailMessage` directly via `users.messages.send`, without going through a Draft.
    - Uses `{"raw": ...}` body shape (not `prepared()`, which wraps for the drafts endpoint).
    - Covered by the existing `gmail.compose` scope; no re-consent needed.
- Renamed `getProfile()` call to `get_profile()` and `calendarList()` call to `calendar_list()` to match snake_case convention.

# gap/_resources.py *w/Claude
- Added `send` shim to `MailMessagesResource`, completing the `list`/`get`/`send` set.
- Renamed `getProfile` shim to `get_profile` and `calendarList` shim to `calendar_list`; the `super()` calls still reach the real camelCase methods.
- Removed unnecessary `**kwargs` from collection accessors (`labels`, `messages`, `drafts`, `users`) to match Calendar and Keep pattern.
- Added `# *` section headers between API groups.
- Added missing Google API reference link to `MailUsersResource`.

# gap/__init__.py
- Version bump to 5.1.0; reconciled `version_info` (was 5.0.2) with `__version__`.

## Keep sync log level fix

# gap/services.py
- Lowered `KeepServicePersonal.sync` exchange failure log from `exception` to `warning`; the caller handles the error and a full traceback at ERROR is noisy during initial setup.

## Style pass and typo fix

# gap/services.py
- Renamed generic `temp`/`res` variables to descriptive names (`request`, `calendars`, `all_events`, `labels`, `message`, `draft`, etc.)
- Changed `CalendarID.get("id")` to direct `["id"]` access on required TypedDict keys.
- Trimmed verbose block comments and section dividers to match AMPAPI style.
- Added Better Comments tags (`# *`, `# !`) for highlights and warnings.

# gap/_enums.py
- Fixed `MailLabelListVisiblityEnum` typo to `MailLabelListVisibilityEnum`.
    - Added backwards-compat alias for the old name.

# gap/_types.py
- Updated import and annotation for `MailLabelListVisibilityEnum`.

# gap/_mail.py
- Updated import and annotation for `MailLabelListVisibilityEnum`.
- Trimmed section header.

# gap/_utils.py
- Trimmed verbose block comments (field conversion, `_IRREGULAR_FIELDS`, `@lru_cache`) to concise `# *` style.

# gap/_resources.py
- Trimmed module header from 7 lines to 2.

# gap/_calendar.py
- Added `# !` tags on `_LOCAL_ATTRS` comments.
- Added `# ?SUGGESTION` comment on `CalendarListEntry.events` naming.

# gap/_keep.py
- Trimmed module headers, consumer section header, and verbose docstrings.
- Added Better Comments tags throughout.

# gap/__init__.py
- Version bump to 5.0.1.

## Module split and scaffolding conformance

# gap/modules.py
- Rewritten as a thin re-export hub; all models, Resource shims and utility functions now live in their own files.

# gap/_utils.py
- Extracted `to_snake_case()`, `to_camel_case()` and the `_IRREGULAR_FIELDS` map.

# gap/_resources.py
- Extracted all 10 Resource typing shims.

# gap/_calendar.py
- Extracted Calendar data models: `CalendarList`, `CalendarListEntry`, `Events`, `EventsList`, `EventsDraft`.

# gap/_mail.py
- Extracted Mail data models: `MailMessage`, `MailMessageBody`, `MailMessageHeader`, `MailMessagePart`, `MailDraft`, `MailDraftList`, `MailMessageList`, `MailUserLabel`, `MailUserProfile`.

# gap/_keep.py
- Extracted Keep data models for Workspace and consumer/personal.

# .github/scripts/gen_changelog.py
- Filled in template values: repo name, package name, branch.
- Set `_ignore = False` so the workflow actually runs.

# .github/ISSUE_TEMPLATE/issues_template.md
- Replaced `{project_name}` and `{branch}` placeholders.

# .github/workflows/changelog.yml
- Changed trigger branch from `developer` to `main`.

# build.bash
- Replaced `python -m build` with `uv build`.

# Build Notes.md
- Deleted; the build script is self-documenting.

# README.md
- Fixed MailService scope from `https://mail.google.com/` to `gmail.readonly` + `gmail.compose`.
- Added `KeepServicePersonal` to the services table and a usage section.

# CLAUDE.md
- Updated Architecture section to document the new file layout.

# TODO.md
- Moved items from `gap/modules.py` to their new file sections.

---

## 5.0.0

> ⚠️ **Breaking release**, and still `development` — not yet fully tested against a live
> account. The consumer Keep support in particular has only been exercised against canned
> payloads; the auth path has never made a real request.

### Added

- **`KeepServicePersonal`** — Google Keep for a consumer `@gmail.com` account, via the
  private Android `notes/v1/changes` endpoint. This is a different API to
  `keep.googleapis.com`: one endpoint, master token auth, and a delta sync rather than
  REST resources, so it is deliberately NOT a `GoogleService` subclass. `KeepService`
  (Workspace) is unchanged and unaffected.
- New models for it: `KeepBasePersonal`, `KeepNotePersonal`, `KeepChecklistPersonal`,
  `KeepItemPersonal`, `KeepSubItemPersonal`, and the `KeepItemsPersonal` collection.
  Every part registers itself with the service and queues its own edits; construction is
  an identity map, so a given id is one object for the life of the session.
- `KeepTypeEnum`, and the wire shapes in `_types.py` — `NotePersonalResponse`,
  `NotePersonalTyped`, `ItemPersonalTyped`, `BlobPersonalTyped` and friends. The part
  shapes are a discriminated union on `type`, so the build path narrows without a cast.
- `KeepServicePersonal.dump_state()` — writes every part's raw payload and the sync cursor
  to disk, for recovery and for diffing against a real capture.
- `KeepSyncError`.
- An optional extra: `pip install gap[personal]` pulls `gpsoauth`. Without it `gap` still
  imports cleanly and only `KeepServicePersonal` refuses to construct.

### Breaking

- **Dependencies moved from `requirements.txt` into `pyproject.toml`, and are floors
  rather than pins.** `==` on a library makes it un-installable next to anything wanting a
  different `google-api-python-client`. `requirements.txt` is gone; use
  `uv pip install -e .` or `-e .[personal]`.
- Dependency floors raised: `google-api-python-client>=2.198.0`,
  `google-auth-oauthlib>=1.4.0`, **`protobuf>=7.35.1` (major, was 6.30.2)**,
  `requests>=2.34.2`. `requests` is now declared rather than relied on transitively — it
  is imported at module scope by `services.py`.

### Notes

- Blob/attachment parts are parsed but not modelled; `from_raw` returns `None` for them.
- Removing an entry from a checklist marks it `deleted` on the wire. It has to: a `LIST`
  payload carries no array of its children, so a removal the server is never told about
  simply returns on the next sync.

## 4.0.0

> ⚠️ **Breaking release.** See "Migrating from 3.x" at the bottom.

### Breaking

- `MailService.__init__` now requires `token_path: Path`, matching `CalendarService`.
  It previously resolved `mail_token.json` and `mail_client_secret.json` against the
  current working directory, so it silently broke depending on where you launched from.
- `GoogleService` is now the base class for every service. `CalendarService`,
  `MailService` and `KeepService` inherit the OAuth2 flow and only declare
  `service_name`, `service_version`, `token_name` and `SCOPES`.
- The `Resource` typing shims were split out of the data models. `Calendar` is now
  `CalendarResource`, and `MailUser` is now `MailUserResource`. The names you actually
  consume — `Events`, `EventsList`, `CalendarList`, `CalendarListEntry`, `MailDraft`,
  `MailMessage`, `MailUserLabel` — kept their names but are plain classes now; they no
  longer inherit `Resource` or `dict`.
- `CalendarService.setup()` removed and reimplemented. It parsed a `[FreshDesk]` ini
  section, leftover from another project, and returned a `(url, token)` tuple that had
  no meaning here. Replaced by `ini_load()` + `GoogleService.from_ini()`, reading a
  `[GAP]` section.
- `_types.EventUser` renamed to `EventUserTyped`, for consistency with the rest of the module.
- **Every data model attribute is snake_case now.** They used to be whatever Google sent,
  because the models `setattr` straight off the response — so the wire's camelCase leaked
  into the Python surface. Models convert on the way in, and `to_dict()` / `prepared()`
  convert back, so the request bodies are unchanged. `event.htmlLink` → `event.html_link`,
  `message.labelIds` → `message.label_ids`, `draft_list.nextPageToken` →
  `draft_list.next_page_token`, and so on for every model in the package.
  Two things deliberately keep the API's casing: the `_types.py` TypedDicts, which *are*
  request bodies, and any raw dict we hold verbatim — `Events.start`, `reminders`, a Keep
  note `body`. `EventsDraft` accepts either spelling, as it did before.
- Services log through a module level `LOGGER` rather than a `_logger` class attribute.
- `MailService.SCOPES` narrowed from `https://mail.google.com/` — full mailbox control,
  permanent delete included — to `gmail.readonly` + `gmail.compose`, which covers every
  method on the class. **This invalidates your existing `mail_token.json`**; the next
  call re-runs the browser flow on its own (see the `_authorize` fix below) and you will
  be asked to grant the new pair.

### Fixed

- `EventsList` built its `events` list *inside* the response key loop and reset it on
  every iteration, so the list was empty unless `items` happened to be the last key
  in the JSON response. Events were silently dropped.
- `CalendarService.get_calendar_list()` had no `break` on the empty-CalendarList branch
  and would spin forever. It also rebuilt its accumulator inside the loop, so it only
  ever returned the final page.
- `Events.to_dict()` and `EventsDraft.to_dict()` returned the raw `__dict__`, sending
  our internal `_raw` and `calendar_id` attributes to Google as part of the Event body
  on every `create_event` / `update_event`.
- `MailDraft.__init__` read `self.id` while constructing its `MailMessage`, before `id`
  was guaranteed to have been set — it only worked when `id` preceded `message` in the
  response. `id` is now pulled explicitly first.
- `EventsDraft.transparency` was `= Literal["opaque", "transparent"]`, an assignment
  storing a typing object as a class attribute rather than an annotation. It is now
  typed against the new `EventTransparencyEnum`.
- `get_calendar_events_by_date` had `datetime.now()` as a parameter default, which is
  evaluated once at import — the query window was pinned to interpreter start time for
  the life of the process. Both time bounds now default to `None` and resolve per call.
- `MailUsersResource.labels()` / `.drafts()` chained through `users()` a second time in
  the shim, which mistyped the call chain.
- `raise ValueError("...%s", value)` in several spots built a two-element tuple instead
  of formatting the message. Now uses f-strings.
- `MailMessageBody` decoded its base64 `data` with a bare `.decode()`, so a body that was
  not valid UTF-8 raised `UnicodeDecodeError`. That fires while `MailMessage(**payload)`
  is being built, meaning one malformed message took down the whole response rather than
  just its own part. Now decodes with `errors="replace"`; `_raw["data"]` still holds the
  original base64 if you need the bytes.
- `MailService.get_labels()` extended the `LABELS` cache instead of replacing it, so every
  call after the first duplicated the entire label set.
- `GoogleService._authorize()` let a `RefreshError` out of `creds.refresh()`. A revoked
  token, or one cached under different `SCOPES` than the service now asks for, crashed
  every call until you worked out that the token file had to be deleted by hand. It now
  logs and falls through to the browser flow, which is what the token file being unusable
  means in the first place.

### Added

- `KeepService`, `KeepNote`, `KeepNoteDraft` and `KeepNoteList` folded into the package
  from the staged `_keep_service.py`. Note the Workspace-account caveat in `ISSUES.md`.
- `ini_load()` and `GoogleService.from_ini()` — configure `TOKEN_PATH` from a `[GAP]`
  section of a `local.ini` instead of hardcoding the path at every call site. Available
  on all three services since it lives on the base.
- `ini_load_calendars()` and `CalendarService.calendars` — keep your Calendar IDs in a
  `[GAP.Calendars]` `name = id` section instead of pasting them at call sites.
  `CalendarService.from_ini()` populates `calendars` from it; `resolve_calendar(name)`
  looks a single ID up by name. Names keep their case, unlike the rest of the ini.
- `CalendarService.get_all_events()` — `calendar` is now optional and defaults to the
  Calendars loaded from the ini. It raises `ValueError` when there are none either way,
  rather than returning an empty list that looks like "no upcoming Events".
- `CalendarService.get_calendars()` — the typed `list[CalendarList]` behind
  `get_calendar_list()`, so callers stop parsing the display string.
- `MailService.get_profile()` and `MailService.get_drafts()`.
- `MailService.search_messages()` — search the mailbox with the same query syntax as the
  Gmail search bar, optionally filtered by Label ID and scoped past SPAM/TRASH. Returns a
  page of results plus the `nextPageToken` to ask for the next one.
- `MailService.get_message()` — fetch one message by ID. Mirrors `get_draft`: logs and
  returns None on `HttpError` rather than raising.
- `MailMessageList`, the response model for the above, and `MailMessagesResource`, the
  typing shim for `users().messages()`. `MailUsersResource` grew a `messages()` accessor;
  the mail side previously had no typed entry point to the messages endpoints at all.
- `MailUsersResource` is now exported from `gap.modules`; it was reachable off
  `MailUserResource.users()` but was missing from `__all__`.
- `to_snake_case()` / `to_camel_case()` — the field name conversion the models run on,
  exported because `update_event` needs it to apply a camelCase change set onto a model,
  and because anything building request bodies by hand will want the same mapping.
- `EventTransparencyEnum`.
- `RemindersTyped` / `ReminderOverridesTyped`, replacing the bare `dict` annotation.
- `Keep` TypedDicts: `KeepNoteTyped`, `KeepNoteBodyTyped`, `KeepNoteListTyped`.
- `__len__` / `__iter__` on `EventsList`, `KeepNoteList` and `MailDraftList`.
- `__hash__` on `Events` — it defined `__eq__` without one, making it unhashable.
- `py.typed`, so the type information we advertise actually reaches consumers.
- `README.md`, `TODO.md`, `NOTES.md`, `ISSUES.md`, `CLAUDE.md`, `MANIFEST.in`.
- `build` and `changelog` GitHub workflows, and an issue template.

### Changed

- Every module carries the GPL header and `from __future__ import annotations`.
- All autoDocstring `_description_` / `_type_` placeholders filled in.
- Pyright moved from `standard` to `strict`; ruff to `select = ["ALL"]` with the shared
  ignore list; line length 125 → 140.
- `.gitignore` replaced with the full Python one plus explicit credential rules.
- `local.py` is now an argparse dev driver instead of a script that created a real
  calendar event as an import side effect.

### Migrating from 3.x

```python
# 3.x
mail = MailService()

# 4.0.0
mail = MailService(token_path=Path(__file__).parent)
```

If you referenced the shim classes directly, `Calendar` → `CalendarResource` and
`MailUser` → `MailUserResource`. If you relied on the data models being `dict`
subclasses (`event["summary"]`), use attribute access or `to_dict()` instead.

Model attributes are snake_case, so any multi-word field you read needs renaming:

```python
# 3.x
link, labels, token = event.htmlLink, message.labelIds, drafts.nextPageToken

# 4.0.0
link, labels, token = event.html_link, message.label_ids, drafts.next_page_token
```

Request bodies are unaffected — `to_dict()` and `prepared()` still emit Google's keys, and
anything you pass *in* as a `TypedDict` is still the API's camelCase shape.

`MailService` asks for narrower `SCOPES` than 3.x did, so your cached `mail_token.json`
cannot be renewed against them. Nothing to do by hand — the first call after upgrading
logs a warning and reopens the browser consent screen, then caches the new token.

`MailService` still looks for `mail_client_secret.json` before falling back to the
shared `client_secret.json`, so existing credential layouts keep working — you only
need to point `token_path` at the directory they already live in.

---

## 3.0.1

- Version bump to force client update.

## 3.0.0

- Updated the `__repr__` format for `Events` and `EventsList`.
- Fixed logic inside `update_event`.
- Fixed `EventsDraft.__init__` not setting the `start` and `end` attributes.
- Fixed typos in `_types.py`, `modules.py` and `services.py`.
- Started implementing logging in the `services.py` classes.
- Refactored `create_event` with Enums and Types for better data validation.
