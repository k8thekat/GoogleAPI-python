# GAP TODO

A small todo list local to the project.
Completed work isn't tracked here, `CHANGELOG.md` is the record.

## General
- The offline tests in `tests/` cover `SheetsService` and its models only. Run them with `.venv/bin/python -m pytest -q`.
    - Calendar, Mail and Keep have no tests. The Sheets fixtures skip the sign in with `SheetsService.__new__` and a stub in place of the built service, and the other services can do the same.
    - The sign in itself, `GoogleService.sign_in()` and the OAuth flow, has no test.
    - Add the `to_camel_case(to_snake_case(key)) == key` round trip over every key in `_types.py`. A break there drops fields from request bodies without an error.
- No `docs/` or Read the Docs setup. AMPAPI_Python and Python_Template have both.
- `protobuf` moved from 6.30.2 to 7.35.1 with the floors bump. Confirm a live Calendar or Gmail call has gone through it.

## `gap/services.py`
- `ini_load_calendars()` builds its own parser with `optionxform = str`, so a `Work` Calendar doesn't come back as `work`. If a second case sensitive section shows up, factor that parser setup out of both loaders.
- `search_messages()` returns one page of id/threadId stubs, so reading N results costs N+1 requests.
    - A `walk` helper that follows `nextPageToken`, or a flag that fetches each message in full, would save callers the loop.
    - Kept out for now so the request count stays visible at the call site.
- Add pagination to `get_calendar_events_by_date`. It ignores `nextPageToken`, and `get_all_events` inherits the limit.

## `gap/_calendar.py`
- Add an `Events.from_draft()` helper. Turning a draft into an Event is manual.
- `EventsDraftTyped` marks `start` and `end` as `Required`. A type checker then refuses a dict holding only the fields an `update_event()` changes. A partial update type, or `total=False` with `create_event()` checking for `start` and `end`, would fix it.

## `gap/_mail.py`
- `MailMessagePart.parts` nests and nothing walks it. A `flatten()` or `get_part(mime_type=...)` helper would save callers the recursion.

## Google Keep - Workspace (`KeepService`)
- `KeepService` works on Workspace accounts only. See `ISSUES.md`.
- Check on a Workspace account whether `notes.list` returns only the notes the app created.

## Google Keep - consumer (`KeepServicePersonal`)
- `trash()` was ignored once on the first try. Keep took the edit but kept `trashed` at the epoch.
    - Five later tries worked, with microsecond and millisecond timestamps alike.
    - A read straight after a write also showed the old state once.
- Check `labelIds`, `collaborators` and `shareRequests` in `_types.py` against an account that uses labels and sharing.
    - The live dump of 2026-12-06 had none of them.
    - Keep never returned `baseVersion`.
- `KEEP_CLIENT_SIG` repeats gpsoauth's own default for `exchange_token()`. `perform_oauth()` still needs it, so give it a comment or a single source.
- `_update_orphans()` is the one build path that isn't parent driven. It handles a delta carrying a lone entry whose owner is already held. Fold it into the cascade if a neater shape shows up.
- Moving an entry on a checklist isn't supported. Appending a `KeepItemPersonal` to `sub_items` raises `TypeError`. Nesting an entry means removing it and adding a new entry, which gets a new ID.
- Blob parts are parsed and discarded. Modelling them needs `getMediaLink` style URL resolution, a separate piece of protocol.
- No backoff. A 429 raises `KeepSyncError` like any other failure.
