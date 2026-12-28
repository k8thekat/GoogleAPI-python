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

import getpass
import importlib
import json
import logging
import re
import socket
import sys
import threading
from configparser import ConfigParser
from datetime import UTC, datetime, timedelta
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from random import randrange
from typing import TYPE_CHECKING, Any, ClassVar, Self, Union

import requests

# Optional: only `KeepServicePersonal` needs it, and it is not a dependency of the
# package. Guarded so importing `gap` still works without the extra installed.
# Looked up by name, because a plain `import` needs a type ignore that is only correct while the extra
# is missing, and the `None` below needs another that is only correct while it is installed.
try:
    gpsoauth: Any = importlib.import_module("gpsoauth")
except ImportError:  # pragma: no cover - exercised only without the extra.
    gpsoauth = None

from google.auth.exceptions import RefreshError
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials as Credentials_oa
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from oauthlib.oauth2.rfc6749.errors import MismatchingStateError

from ._calendar import CalendarList, CalendarListEntry, Events, EventsDraft, EventsList
from ._enums import CalendarColorEnum, EventTypeEnum, KeepTypeEnum, MailFormatEnum, SheetsValueInputEnum, SheetsValueRenderEnum
from ._keep import (
    KEEP_EPOCH,
    KEEP_NODE_SETTINGS,
    KeepBasePersonal,
    KeepChecklistPersonal,
    KeepItemsPersonal,
    KeepNote,
    KeepNoteDraft,
    KeepNoteList,
    KeepNotePersonal,
    KeepSubItemPersonal,
    keep_now,
)
from ._mail import MailDraft, MailDraftList, MailMessage, MailMessageList, MailUserLabel, MailUserProfile
from ._sheets import Spreadsheet, SpreadsheetTab, SpreadsheetUpdate, SpreadsheetValues
from ._types import CalendarID

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from google.auth.external_account_authorized_user import Credentials
    from googleapiclient.http import HttpRequest

    from ._enums import (
        LocalTimeZoneEnum,
        SheetsAlignEnum,
        SheetsBorderEnum,
        SheetsNumberFormatEnum,
        SheetsVerticalAlignEnum,
        SheetsWrapEnum,
    )
    from ._resources import CalendarResource, KeepResource, MailUserResource, SheetsResource
    from ._types import (
        AddSheetResponseTyped,
        BandingPropertiesTyped,
        BatchUpdateSpreadsheetRequestTyped,
        BatchUpdateSpreadsheetResponseTyped,
        BatchUpdateValuesRequestTyped,
        BatchUpdateValuesResponseTyped,
        CellFormatTyped,
        ColorStyleTyped,
        ColorTyped,
        ConditionalFormatRuleTyped,
        DataValidationRuleTyped,
        EventsDraftTyped,
        GridRangeTyped,
        LabelID,
        NotePersonalPartsTyped,
        NotePersonalResponse,
        SheetsRequestTyped,
        SpreadsheetTyped,
        TextFormatTyped,
        UpdateBordersRequestTyped,
        ValueRangeTyped,
    )

__all__ = (
    "CalendarService",
    "GoogleService",
    "KeepService",
    "KeepServicePersonal",
    "KeepSyncError",
    "MailService",
    "SheetsService",
    "ini_load",
    "ini_load_calendars",
    "resolve_ini_path",
)

LOGGER: logging.Logger = logging.getLogger(__name__)

INI_SECTION = "GAP"
INI_CALENDAR_SECTION = "GAP.Calendars"


def ini_load(file: Path, options: list[str], section: str = INI_SECTION) -> list[Union[str, None]]:
    """Load a set of options out of an ini file.

    Parameters
    -----------
    file : :class:`Path`
        The ini file to read.
    options : list[:class:`str`]
        The option names to pull, e.g. ["TOKEN_PATH"].
    section : :class:`str`, optional
        The ini section to read them from, by default "GAP".

    Returns
    --------
    list[:class:`str` | None]
        The option values in the same order they were asked for. An option that is not
        present comes back as None rather than raising, so partial configs still load.

    Raises
    -------
    :exc:`FileNotFoundError`
        If `file` does not exist.
    :exc:`ValueError`
        If `section` is not in the file.

    """
    if not file.is_file():
        raise FileNotFoundError(f"<ini_load> | Failed to load file. | Path: {file.as_posix()}")

    settings = ConfigParser()
    settings.read(filenames=file)

    if section not in settings.sections():
        raise ValueError(f"<ini_load> | Failed to find the `{section}` section. | Path: {file.as_posix()}")

    return [settings.get(section=section, option=option, fallback=None) for option in options]


def resolve_ini_path(file: Path, value: str) -> Path:
    """Turn a path read out of an ini file into an absolute one.

    A relative value is anchored to the ini file's own directory rather than the CWD.
    Anchoring to the CWD would mean the same config resolved differently depending on
    where you happened to run from, which makes a checked in ini unusable.

    Parameters
    -----------
    file : :class:`Path`
        The ini file the value came out of.
    value : :class:`str`
        The path as written in the ini, absolute or relative.

    Returns
    --------
    :class:`Path`
        The resolved absolute path. `~` is expanded first, so `~/creds` still works.

    """
    path: Path = Path(value).expanduser()
    if path.is_absolute():
        return path

    return file.expanduser().resolve().parent.joinpath(path).resolve()


def ini_load_calendars(file: Path, section: str = INI_CALENDAR_SECTION) -> list[CalendarID]:
    """Load a set of `name = id` Calendar pairs out of an ini file.

    The section is a plain name to id mapping, which lines up with what
    `CalendarService.get_calendar_list()` prints, so populating it is copy/paste:

    ```ini
    [GAP.Calendars]
    personal = primary
    work = c_abc123@group.calendar.google.com
    ```

    Parameters
    -----------
    file : :class:`Path`
        The ini file to read.
    section : :class:`str`, optional
        The ini section to read them from, by default "GAP.Calendars".

    Returns
    --------
    list[:class:`CalendarID`]
        One entry per option in the section, in file order. A missing section comes back
        empty rather than raising, so an ini without any Calendars still loads.

    Raises
    -------
    :exc:`FileNotFoundError`
        If `file` does not exist.

    """
    if not file.is_file():
        raise FileNotFoundError(f"<ini_load_calendars> | Failed to load file. | Path: {file.as_posix()}")

    # Calendar names are user facing, so keep the case they were typed in. `ConfigParser`
    # lowercases option keys by default. That is fine for `TOKEN_PATH` in `ini_load`,
    # but it would turn a `Work` Calendar into `work`.
    settings = ConfigParser()
    settings.optionxform = str  # type: ignore[method-assign, assignment]
    settings.read(filenames=file)

    if section not in settings.sections():
        LOGGER.debug("<ini_load_calendars> | No `%s` section. | Path: %s", section, file.as_posix())
        return []

    return [CalendarID(name=name, id=calendar_id) for name, calendar_id in settings.items(section=section)]


class _RedirectServer(HTTPServer):
    """Waits on `localhost` for Google's redirect during :meth:`GoogleService.sign_in`."""

    # On Windows, address reuse lets another program bind the same port, so it's on only elsewhere.
    # Elsewhere it lets a second sign-in reuse the port straight after the first.
    allow_reuse_address: bool = sys.platform != "win32"
    redirect_path: str | None = None
    received: threading.Event

    def __init__(self, port: int) -> None:
        super().__init__(("localhost", port), _RedirectHandler)
        self.received = threading.Event()


class _RedirectHandler(BaseHTTPRequestHandler):
    """Stores the path of the redirect and tells the browser to go back to the terminal."""

    def do_GET(self) -> None:
        # The browser may also ask for eg. `/favicon.ico`, which carries no sign-in.
        if isinstance(self.server, _RedirectServer) and ("code=" in self.path or "error=" in self.path):
            self.server.redirect_path = self.path
            self.server.received.set()
        body: bytes = b"Signed in. Go back to the terminal and press Enter."
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002 - The base class names it `format`.
        LOGGER.debug(format, *args)


class GoogleService:
    """The shared OAuth2 handling every Google service in this package sits on.

    Subclasses declare `service_name`, `service_version`, `token_name` and `SCOPES`
    then add their own endpoint methods. They must NOT re-implement the credential
    dance below.

    The flow is: load a cached token if we have one, refresh it if it went stale,
    otherwise run the local-server login and cache whatever comes back.

    Parameters
    -----------
    token_path : :class:`Path`
        The directory holding your `client_secret.json`. The service's token file is
        written here after the first authorization.

    Raises
    -------
    :exc:`NotADirectoryError`
        If `token_path` is not an existing directory.
    :exc:`FileNotFoundError`
        If no client secret file can be found in `token_path`.

    """

    # Set by every subclass.
    service_name: ClassVar[str]
    service_version: ClassVar[str]
    token_name: ClassVar[str]
    SCOPES: ClassVar[list[str]] = []

    # Checked in order; the first one that exists wins. Lets a service keep its
    # historical, service-prefixed secret name while new setups use the shared one.
    secret_names: ClassVar[tuple[str, ...]] = ("client_secret.json",)

    token_path: Path
    creds: Union[Credentials_oa, Credentials]
    service: Any

    def __init__(self, token_path: Path) -> None:
        if not token_path.is_dir():
            raise NotADirectoryError(f"`token_path` must be an existing directory. | Value: {token_path}")

        self.token_path = token_path
        self.creds = self._authorize()
        self.service = build(
            serviceName=self.service_name,
            version=self.service_version,
            credentials=self.creds,
        )
        LOGGER.info("<%s> | Built the `%s` %s service.", type(self).__name__, self.service_name, self.service_version)

    @classmethod
    def from_ini(cls, file: Path, section: str = INI_SECTION) -> Self:
        """Build the service using the `TOKEN_PATH` from an ini file.

        Note this configures *where* the credentials live, it does not replace them.
        Google's `client_secret.json` and the cached `*_token.json` are Google's own
        formats and still have to be JSON.

        A relative `TOKEN_PATH` is resolved against the ini file's own directory, not the
        CWD, so `TOKEN_PATH = .` means "next to the ini" and a clone works unedited no
        matter where you run it from. An absolute path is used as written.

        ```ini
        [GAP]
        # The directory holding client_secret.json and the cached *_token.json files.
        # Relative to this file, so `.` is the directory the ini sits in.
        TOKEN_PATH = .
        ```

        Parameters
        -----------
        file : :class:`Path`
            The ini file to read, e.g. `Path("./local.ini")`.
        section : :class:`str`, optional
            The ini section to read from, by default "GAP".

        Returns
        --------
        :class:`Self`
            The configured service.

        Raises
        -------
        :exc:`ValueError`
            If the section has no `TOKEN_PATH` option.

        """
        token_path: Union[str, None] = ini_load(file=file, options=["TOKEN_PATH"], section=section)[0]
        if token_path is None:
            raise ValueError(f"<{cls.__name__}.from_ini> | The `{section}` section has no `TOKEN_PATH` option.")

        return cls(token_path=resolve_ini_path(file=file, value=token_path))

    def _authorize(self) -> Union[Credentials_oa, Credentials]:
        """Load, refresh or acquire the credentials for this service.

        The token file caches the account's access and refresh tokens and is written
        automatically once the authorization flow completes the first time.

        Returns
        --------
        :class:`Credentials_oa` | :class:`Credentials`
            Valid credentials for our `SCOPES`.

        Raises
        -------
        :exc:`FileNotFoundError`
            If the browser login is needed and no name in `secret_names` exists in `token_path`.

        """
        token_file: Path = self.token_path.joinpath(self.token_name)
        creds: Union[Credentials_oa, Credentials, None] = None

        if token_file.exists():
            creds = Credentials_oa.from_authorized_user_file(filename=str(token_file), scopes=self.SCOPES)

        if creds is not None and creds.valid:
            return creds

        # A stale token we can renew without bothering the account's owner.
        if creds is not None and creds.expired and creds.refresh_token:
            LOGGER.info("<%s> | Refreshing the expired token at %s.", type(self).__name__, token_file)
            try:
                creds.refresh(request=Request())
            except RefreshError as e:
                # Revoked, or cached against a different set of SCOPES than we now ask for.
                # Google rejects the renewal either way. Fall through to the browser login,
                # so the account's owner doesn't have to work out that the token file needs deleting.
                LOGGER.warning("<%s> | Could not renew %s, re-authorizing. | %s", type(self).__name__, token_file, e)
                creds = None
        else:
            creds = None

        if creds is None:
            # No usable token, send the account's owner through the browser login.
            LOGGER.info("<%s> | No valid token found, starting the local authorization flow.", type(self).__name__)

            flow: InstalledAppFlow = InstalledAppFlow.from_client_secrets_file(
                client_secrets_file=str(self._client_secret(token_path=self.token_path)),
                scopes=self.SCOPES,
            )
            creds = flow.run_local_server(port=0)

        # Cache whatever we ended up with for the next run.
        self._save_token(token_path=self.token_path, creds=creds)
        return creds

    @classmethod
    def _client_secret(cls, token_path: Path) -> Path:
        """The first file in `secret_names` that exists in `token_path`.

        Raises
        ------
        :exc:`FileNotFoundError`
            If no name in `secret_names` exists in `token_path`.

        """
        for name in cls.secret_names:
            candidate: Path = token_path.joinpath(name)
            if candidate.exists():
                return candidate

        raise FileNotFoundError(f"Unable to find a client secret in {token_path}. Expected one of: {', '.join(cls.secret_names)}")

    @classmethod
    def _save_token(cls, token_path: Path, creds: Union[Credentials_oa, Credentials]) -> None:
        """Write the credentials to `token_name` in `token_path`, readable by its owner only."""
        token_file: Path = token_path.joinpath(cls.token_name)
        # The token file holds a refresh token.
        # `touch` sets the mode on a new file, `chmod` fixes a file an older version wrote.
        token_file.touch(mode=0o600, exist_ok=True)
        token_file.chmod(mode=0o600)
        with token_file.open(mode="w") as token:
            token.write(creds.to_json())

    @classmethod
    def sign_in(cls, token_path: Path, *, port: int = 8765) -> Self:
        """Sign in once on a machine without a browser, eg. a server you reach over SSH, then build the service.

        Prints a sign-in link and waits in the terminal.
        1. Open the link in a browser on any computer, sign in and approve.
        2. Google sends the browser to `localhost` on `port`. On another computer that page fails to load.
        3. Copy the address from the browser's address bar and paste it in the terminal.

        With the printed `ssh -L` command open on the browser's computer, the tunnel carries the page to this machine
        instead. The page says you're signed in, and pressing Enter in the terminal finishes the sign-in.

        The token is saved to `token_path`, and building the service later reuses it with no browser.
        Running :meth:`sign_in` again replaces the token, eg. after a change to `SCOPES`.

        Parameters
        ----------
        token_path : :class:`Path`
            The directory holding your `client_secret.json`. The token is saved there.
        port : :class:`int`, optional
            The port Google sends the browser to, and the one the `ssh -L` command forwards, by default 8765.

        Returns
        -------
        :class:`Self`
            The service, built with the new token.

        Raises
        ------
        :exc:`NotADirectoryError`
            If `token_path` is not an existing directory.
        :exc:`FileNotFoundError`
            If no name in `secret_names` exists in `token_path`.
        :exc:`OSError`
            If `port` is already in use on this machine.
        :exc:`oauthlib.oauth2.rfc6749.errors.OAuth2Error`
            If you deny access, or Google refuses the code in the address.

        """
        if not token_path.is_dir():
            raise NotADirectoryError(f"`token_path` must be an existing directory. | Value: {token_path}")

        flow: InstalledAppFlow = InstalledAppFlow.from_client_secrets_file(
            client_secrets_file=str(cls._client_secret(token_path=token_path)),
            scopes=cls.SCOPES,
        )
        redirect: str = f"http://localhost:{port}/"
        flow.redirect_uri = redirect
        link, _ = flow.authorization_url()

        server: _RedirectServer = _RedirectServer(port=port)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        ask: str = "Paste the address here, or press Enter once the browser says you're signed in: "
        # The sign-in waits on someone at the terminal, so the instructions are the `input()` prompts.
        prompt: str = (
            f"Open this link in a browser, sign in and approve:\n{link}\n\n"
            f"Google then sends that browser to {redirect}\n"
            "- On another computer that page fails to load. Copy its address from the address bar and paste it here.\n"
            f"- Or first run `ssh -L {port}:localhost:{port} {getpass.getuser()}@{socket.gethostname()}` on that computer "
            "(use this machine's address if the name doesn't resolve), and the page says you're signed in.\n\n"
            f"{ask}"
        )
        try:
            while True:
                try:
                    pasted: str = input(prompt).strip()
                except EOFError:
                    # No terminal to paste into, so only the tunnel or a browser on this machine can finish it.
                    server.received.wait()
                    pasted = ""

                if pasted:
                    address: str = pasted
                elif server.redirect_path is not None:
                    address = f"http://localhost:{port}{server.redirect_path}"
                else:
                    prompt = f"The browser hasn't reached this machine yet.\n{ask}"
                    continue

                if "code=" not in address and "error=" not in address:
                    prompt = f"That isn't the address the browser went to. It starts with {redirect}\n{ask}"
                    continue

                try:
                    # oauthlib refuses an `http` address, the same swap `run_local_server()` makes.
                    flow.fetch_token(authorization_response=address.replace("http://", "https://", 1))
                except MismatchingStateError:
                    prompt = f"That address is from a different sign-in. Paste the one from the link above.\n{ask}"
                    continue
                break
        finally:
            server.shutdown()
            server.server_close()

        cls._save_token(token_path=token_path, creds=flow.credentials)
        LOGGER.info("<%s.sign_in> | Saved %s to %s.", cls.__name__, cls.token_name, token_path)
        return cls(token_path=token_path)


class CalendarService(GoogleService):
    """The Google Calendar v3 API.

    Store your `client_secret.json` in `token_path`; `calendar_token.json` is written
    beside it after the first authorization.

    Parameters
    -----------
    token_path : :class:`Path`
        The directory holding your `client_secret.json`.

    Attributes
    -----------
    calendars : list[:class:`CalendarID`]
        The Calendars this service knows about. Empty unless the service was built with
        `from_ini()`; see `resolve_calendar()` and `get_all_events()`.

    """

    service: CalendarResource
    service_name: ClassVar[str] = "calendar"
    service_version: ClassVar[str] = "v3"
    token_name: ClassVar[str] = "calendar_token.json"
    SCOPES: ClassVar[list[str]] = ["https://www.googleapis.com/auth/calendar"]

    # Per instance. Two services pointed at different accounts must not
    # share a Calendar list.
    calendars: list[CalendarID]

    def __init__(self, token_path: Path) -> None:
        super().__init__(token_path=token_path)
        self.calendars = []

    @classmethod
    def from_ini(cls, file: Path, section: str = INI_SECTION) -> Self:
        """Build the service from an ini file, picking up any configured Calendars.

        Handles `TOKEN_PATH` exactly as `GoogleService.from_ini()` does, then fills
        `calendars` from the `[GAP.Calendars]` section if the file has one.

        ```ini
        [GAP]
        TOKEN_PATH = ~/.config/gap

        [GAP.Calendars]
        personal = primary
        work = c_abc123@group.calendar.google.com
        ```

        Parameters
        -----------
        file : :class:`Path`
            The ini file to read, e.g. `Path("./local.ini")`.
        section : :class:`str`, optional
            The ini section to read `TOKEN_PATH` from, by default "GAP".

        Returns
        --------
        :class:`Self`
            The configured service.

        Raises
        -------
        :exc:`ValueError`
            If the section has no `TOKEN_PATH` option.

        """
        self: Self = super().from_ini(file=file, section=section)
        self.calendars = ini_load_calendars(file=file)
        LOGGER.info("<%s.from_ini> | Loaded %s Calendar(s) from %s.", cls.__name__, len(self.calendars), file.as_posix())
        return self

    def resolve_calendar(self, name: str) -> str:
        """Look up a configured Calendar's ID by its name.

        Saves pasting a raw `c_abc123@group.calendar.google.com` around your call sites.

        Parameters
        -----------
        name : :class:`str`
            The Calendar name as written in the ini, matched case insensitively.

        Returns
        --------
        :class:`str`
            The matching Calendar ID.

        Raises
        -------
        :exc:`ValueError`
            If no configured Calendar goes by that name.

        """
        for entry in self.calendars:
            if entry["name"].lower() == name.lower():
                return entry["id"]

        known: str = ", ".join(entry["name"] for entry in self.calendars) or "<none configured>"
        raise ValueError(f"<{type(self).__name__}.resolve_calendar> | No Calendar named `{name}`. | Known: {known}")

    def create_event(self, event: EventsDraft) -> Events:
        """Create an Event on the Calendar the draft points at.

        Fields the draft leaves unset get a default:
        - `colorId` is :attr:`CalendarColorEnum.bold_red`.
        - `eventType` is :attr:`EventTypeEnum.default`.
        - `reminders` uses the Calendar's default reminders.

        Parameters
        -----------
        event : :class:`EventsDraft`
            The draft to pull the fields from.

        Returns
        --------
        :class:`Events`
            The created Event as returned by the API.

        """
        # The defaults live in this method only. `update_event()` sends the caller's fields alone.
        body: dict[str, Any] = {
            "colorId": str(CalendarColorEnum.bold_red.value),
            "eventType": EventTypeEnum.default.value,
            "reminders": {"useDefault": True},
        }
        body.update(event.to_dict())
        request: HttpRequest = self.service.events().insert(calendarId=event.calendar_id, body=body)
        return Events(calendar_id=event.calendar_id, **request.execute())

    def delete_event(self, event: Events) -> None:
        """Delete the passed in Event.

        Parameters
        -----------
        event : :class:`Events`
            The Event to delete.

        Raises
        -------
        :exc:`HttpError`
            If the API refuses the delete, eg. the Event doesn't exist on that Calendar.
        :exc:`ValueError`
            If the API response is not the expected empty body.

        """
        request: HttpRequest = self.service.events().delete(calendarId=event.calendar_id, eventId=event.id)
        # try:
        #     result: Any = request.execute()
        # except HttpError as e:
        #     LOGGER.warning("<%s.delete_event> | We encountered an error. | %s", type(self).__name__, e)
        #     return
        result: Any = request.execute()

        # A successful delete comes back as an empty body.
        if not result:
            return
        raise ValueError(f"Unexpected response when calling CalendarService.delete_event. | Value: {result}")

    def get_event(self, event_id: str, calendar_id: str = "primary", timezone: Union[LocalTimeZoneEnum, None] = None) -> Events:
        """Retrieve a specific Event.

        Parameters
        -----------
        event_id : :class:`str`
            The ID of the Event. See the :attr:`Events.id` value.
        calendar_id : :class:`str`, optional
            The Calendar ID to look under, by default "primary".
        timezone : :class:`LocalTimeZoneEnum` | None, optional
            Time zone used in the response, by default None, which uses the Calendar's own.

        Returns
        --------
        :class:`Events`
            The requested Event.

        """
        if timezone is None:
            request: HttpRequest = self.service.events().get(calendarId=calendar_id, eventId=event_id)
        else:
            request = self.service.events().get(calendarId=calendar_id, eventId=event_id, timeZone=timezone)
        return Events(calendar_id=calendar_id, **request.execute())

    def get_calendar_events_by_date(
        self,
        calendar_id: str = "primary",
        since_time: Union[datetime, None] = None,
        upto_time: Union[datetime, None] = None,
        max_results: int = 10,
        single_events: bool = True,
        order_by: str = "startTime",
    ) -> EventsList:
        """Return the Events on a Calendar inside a time window.

        Parameters
        -----------
        calendar_id : :class:`str`, optional
            The Calendar ID to pull from, by default "primary".
        since_time : :class:`datetime` | None, optional
            The start of the window, by default None, which is `datetime.now()`.
        upto_time : :class:`datetime` | None, optional
            The end of the window, by default None, which is 30 days out from now.
        max_results : :class:`int`, optional
            How many Events to return at most, by default 10.
        single_events : :class:`bool`, optional
            Expand recurring Events into individual instances, by default True.
        order_by : :class:`str`, optional
            "startTime" orders by start date/time ascending and requires `single_events`.
            "updated" orders by last modification time ascending. By default "startTime".

        Returns
        --------
        :class:`EventsList`
            The matching Events.

        """
        # Resolved here. A `datetime.now()` default in the signature is
        # evaluated once at import and would pin the window to interpreter start.
        if since_time is None:
            since_time = datetime.now(tz=UTC)
        if upto_time is None:
            upto_time = datetime.now(tz=UTC) + timedelta(days=30)

        request: HttpRequest = self.service.events().list(
            calendarId=calendar_id,
            timeMin=self._to_rfc3339(value=since_time),
            timeMax=self._to_rfc3339(value=upto_time),
            maxResults=max_results,
            singleEvents=single_events,
            orderBy=order_by,
        )
        return EventsList(calendar_id=calendar_id, **request.execute())

    @staticmethod
    def _to_rfc3339(value: datetime) -> str:
        """Render a datetime as the RFC3339 UTC string `timeMin` / `timeMax` expect.

        We previously stripped the tzinfo and stapled a "Z" on the end, which labelled
        *local* time as UTC and shifted the whole query window by our UTC offset.

        Parameters
        -----------
        value : :class:`datetime`
            The boundary to render. A naive value is read as local time.

        Returns
        --------
        :class:`str`
            The value in UTC, e.g. "2026-07-24T18:30:00Z".

        """
        # `astimezone()` on a naive value attaches the system's local offset, so we
        # convert rather than mislabel it.
        if value.tzinfo is None:
            value = value.astimezone()
        return value.astimezone(tz=UTC).isoformat().replace("+00:00", "Z")

    def get_calendars(self) -> list[CalendarList]:
        """Return every Calendar available to the account, walking all pages.

        Returns
        --------
        list[:class:`CalendarList`]
            Every Calendar entry across every page of the response.

        """
        calendars: list[CalendarList] = []
        page_token: Union[str, None] = None
        while True:
            page = CalendarListEntry(**self.service.calendarList().list(pageToken=page_token).execute())
            if len(page.events) == 0:
                LOGGER.info("<%s.get_calendars> | Unable to find any Calendars in our CalendarList.", type(self).__name__)
            calendars.extend(page.events)

            # No token means that was the last page, break regardless of what we got.
            page_token = page.next_page_token
            if not page_token:
                break
        return calendars

    def get_calendar_list(self) -> str:
        """Return a human readable listing of every Calendar available to the account.

        Returns
        --------
        :class:`str`
            One "Name: ... | ID: ..." line per Calendar.

        """
        return "\n".join(f"Name: {entry.summary} | ID: {entry.id}" for entry in self.get_calendars())

    def get_all_events(
        self,
        calendar: Union[list[CalendarID], None] = None,
        *,
        since_time: Union[datetime, None] = None,
        upto_time: Union[datetime, None] = None,
        max_results: int = 10,
    ) -> list[Events]:
        """Get the upcoming Events across a set of Calendars, one :meth:`get_calendar_events_by_date` call per Calendar.

        Parameters
        -----------
        calendar : list[:class:`CalendarID`] | None, optional
            The Calendars to pull from, by default None. When omitted we use the
            Calendars from the ini (see `from_ini()`).
        since_time : :class:`datetime` | None, optional
            The start of the window, by default None, which is `datetime.now()`.
        upto_time : :class:`datetime` | None, optional
            The end of the window, by default None, which is 30 days out from now.
        max_results : :class:`int`, optional
            How many Events to return at most from each Calendar, by default 10.

        Returns
        --------
        list[:class:`Events`]
            The Events from every Calendar, flattened into one list.
            - Each Calendar adds its first `max_results` Events in the window, ordered by start time.

        Raises
        -------
        :exc:`ValueError`
            If no Calendars were passed and none are configured, otherwise this would
            quietly hand back an empty list.

        """
        if calendar is None:
            calendar = self.calendars
        if len(calendar) == 0:
            raise ValueError(
                f"<{type(self).__name__}.get_all_events> | No Calendars to pull from. Pass `calendar` or "
                f"add a `[{INI_CALENDAR_SECTION}]` section to your ini and build with `from_ini()`."
            )

        all_events: list[Events] = []
        for entry in calendar:
            event_list: EventsList = self.get_calendar_events_by_date(
                calendar_id=entry["id"],
                since_time=since_time,
                upto_time=upto_time,
                max_results=max_results,
            )
            if len(event_list.events) == 0:
                LOGGER.info("<%s.get_all_events> | No upcoming Events on %s.", type(self).__name__, entry["id"])
                continue
            all_events.extend(event_list.events)
        return all_events

    def update_event(self, old_event: Events, event_draft: Union[EventsDraft, EventsDraftTyped]) -> Events:
        """Update an existing Event with the fields from a draft.

        Only the fields set on `event_draft` change. Every other field of the Event keeps its value.

        Parameters
        -----------
        old_event : :class:`Events`
            The Event to update. Only its `id` and `calendar_id` are used.
        event_draft : :class:`EventsDraft` | :class:`EventsDraftTyped`
            The fields to overwrite on the Event.
            - A field left unset isn't sent. The Event keeps its own colour, type and reminders.

        Returns
        --------
        :class:`Events`
            The updated Event as returned by the API.

        Raises
        ------
        :exc:`HttpError`
            If the API refuses the update, eg. the Event no longer exists.

        """
        # event: Events = self.get_event(event_id=old_event.id, calendar_id=old_event.calendar_id)
        # # `changes` is the API's camelCase shape either way. `to_dict()` builds a request
        # # body, and `EventsDraftTyped` mirrors one. Our attributes are snake_case, so
        # # convert before applying or we set a shadow field the update body then dupes.
        # changes: dict[str, Any] = event_draft.to_dict() if isinstance(event_draft, EventsDraft) else dict(event_draft)
        # for key, value in changes.items():
        #     setattr(event, to_snake_case(key), value)

        # request: HttpRequest = self.service.events().update(
        #     calendarId=event.calendar_id,
        #     eventId=event.id,
        #     body=event.to_dict(),
        # )
        # return Events(calendar_id=event.calendar_id, **request.execute())

        # A dict goes through `EventsDraft` too, which validates `start` / `end` and turns snake_case keys into camelCase.
        if not isinstance(event_draft, EventsDraft):
            event_draft = EventsDraft(calendar_id=old_event.calendar_id, data=event_draft)

        # `patch` merges the body into the Event, where `update` would replace the whole Event with it.
        request: HttpRequest = self.service.events().patch(
            calendarId=old_event.calendar_id,
            eventId=old_event.id,
            body=event_draft.to_dict(),
        )
        return Events(calendar_id=old_event.calendar_id, **request.execute())


class MailService(GoogleService):
    """The Gmail v1 API.

    Store your `client_secret.json` in `token_path`; `mail_token.json` is written
    beside it after the first authorization.

    https://developers.google.com/workspace/gmail/api/quickstart/python

    Parameters
    -----------
    token_path : :class:`Path`
        The directory holding your `client_secret.json`.

    Attributes
    -----------
    LABELS : list[:class:`LabelID`]
        The name and ID of every label from the last :meth:`get_labels` call. Empty until the first call.

    """

    service: MailUserResource
    service_name: ClassVar[str] = "gmail"
    service_version: ClassVar[str] = "v1"
    token_name: ClassVar[str] = "mail_token.json"
    # Read plus draft/send, which is everything the methods below touch. This used to be
    # `https://mail.google.com/` (full mailbox control, delete included), which is far
    # more than we need to hand an application.
    SCOPES: ClassVar[list[str]] = [
        "https://www.googleapis.com/auth/gmail.readonly",
        "https://www.googleapis.com/auth/gmail.compose",
    ]
    # `mail_client_secret.json` is the name older setups used; still honored first.
    secret_names: ClassVar[tuple[str, ...]] = ("mail_client_secret.json", "client_secret.json")
    # The `maxResults` ceiling the messages/drafts list endpoints enforce.
    MAX_RESULTS: ClassVar[int] = 500

    LABELS: list[LabelID]

    def __init__(self, token_path: Path) -> None:
        super().__init__(token_path=token_path)
        self.LABELS = []  # pyright: ignore[reportConstantRedefinition]

    def get_profile(self, user_id: str = "me") -> MailUserProfile:
        """Get the profile of the authenticated account.

        Parameters
        -----------
        user_id : :class:`str`, optional
            The ID of the Google Account, by default "me".

        Returns
        --------
        :class:`MailUserProfile`
            The account profile.

        """
        request: HttpRequest = self.service.users().getProfile(userId=user_id)
        return MailUserProfile(**request.execute())

    def get_labels(self, user_id: str = "me") -> list[MailUserLabel]:
        """Get all the labels on the Mail account, also updating our `LABELS` attribute.

        Parameters
        -----------
        user_id : :class:`str`, optional
            The ID of the Google Account, by default "me".

        Returns
        --------
        list[:class:`MailUserLabel`]
            Every label on the account.

        """
        response: dict[str, Any] = self.service.users().labels().list(userId=user_id).execute()
        labels: list[MailUserLabel] = [MailUserLabel(**label) for label in response.get("labels", [])]

        # Replace the list. It mirrors the last response, and appending to it
        # gave us every label twice on the second call.
        # Uppercase because it is part of our public surface. It is a per-instance cache,
        # and pyright reads the casing as a constant.
        self.LABELS = [{"name": label.name, "id": label.id} for label in labels]  # pyright: ignore[reportConstantRedefinition]
        return labels

    def search_messages(
        self,
        query: str = "",
        label_ids: Union[list[str], None] = None,
        max_results: int = 100,
        page_token: Union[str, None] = None,
        include_spam_trash: bool = False,
        user_id: str = "me",
    ) -> MailMessageList:
        """Search the mailbox, using the same query syntax as the Gmail search bar.

        This is one page of results. The response only carries `id`/`threadId` stubs, so
        pass each `id` to :meth:`get_message` for the message itself. To walk the whole
        result set, feed the returned `nextPageToken` back in as `page_token` until it
        comes back None.

        https://developers.google.com/workspace/gmail/api/reference/rest/v1/users.messages/list

        Parameters
        -----------
        query : :class:`str`, optional
            A Gmail search query, e.g. "from:billing@example.com has:attachment",
            by default "", which matches every message.
        label_ids : list[:class:`str`] | None, optional
            Only match messages carrying all of these Label IDs, by default None.
            - These are IDs, see :meth:`get_labels` or the `LABELS` cache for the ID of a name.
        max_results : :class:`int`, optional
            How many results to return on this page, by default 100.
        page_token : :class:`str` | None, optional
            The `nextPageToken` of a previous call, by default None for the first page.
        include_spam_trash : :class:`bool`, optional
            If the search includes SPAM and TRASH or not, by default False.
        user_id : :class:`str`, optional
            The ID of the Google Account, by default "me".

        Returns
        --------
        :class:`MailMessageList`
            The matching message stubs plus any continuation token.

        Raises
        -------
        :exc:`ValueError`
            If `max_results` is outside the range the API accepts.

        """
        if not 1 <= max_results <= self.MAX_RESULTS:
            raise ValueError(f"Your max_results must be between 1 and {self.MAX_RESULTS}. | Value: {max_results}")

        # Only send the optional filters we were actually given; an empty `labelIds` is
        # not the same request as no `labelIds` at all.
        params: dict[str, Any] = {
            "userId": user_id,
            "q": query,
            "maxResults": max_results,
            "includeSpamTrash": include_spam_trash,
        }
        if label_ids:
            params["labelIds"] = label_ids
        if page_token is not None:
            params["pageToken"] = page_token

        request: HttpRequest = self.service.users().messages().list(**params)
        return MailMessageList(**request.execute())

    def get_message(
        self,
        message_id: str,
        message_format: Union[MailFormatEnum, str, None] = None,
        user_id: str = "me",
    ) -> MailMessage:
        """Get a single message from the mailbox.

        https://developers.google.com/workspace/gmail/api/reference/rest/v1/users.messages/get

        Parameters
        -----------
        message_id : :class:`str`
            The ID of the message to fetch; this is the :attr:`MailMessage.id` attribute
            off a :meth:`search_messages` result.
        message_format : :class:`MailFormatEnum` | :class:`str` | None, optional
            How much of the message to return, by default None for the API's own default.
            Use `MailFormatEnum.full` if you want the parsed headers and body parts.
        user_id : :class:`str`, optional
            The ID of the Google Account, by default "me".

        Returns
        --------
        :class:`MailMessage`
            The message.

        Raises
        -------
        :exc:`HttpError`
            If the API refuses the request, eg. no message has that ID.

        """
        if message_format is None:
            request: HttpRequest = self.service.users().messages().get(userId=user_id, id=message_id)
        else:
            request = self.service.users().messages().get(userId=user_id, id=message_id, format=message_format)
        return MailMessage(**request.execute())

    def create_draft(self, body: MailMessage, user_id: str = "me") -> MailDraft:
        """Create a Draft from a composed message.

        Parameters
        -----------
        body : :class:`MailMessage`
            The message to save as a Draft.
        user_id : :class:`str`, optional
            The ID of the Google Account, by default "me".

        Returns
        --------
        :class:`MailDraft`
            The created Draft.

        """
        request: HttpRequest = self.service.users().drafts().create(userId=user_id, body=body.prepared())
        return MailDraft(**request.execute())

    def send_message(self, body: MailMessage, user_id: str = "me") -> MailMessage:
        """Send a composed message straight away, without going through a Draft.

        `body` is an :class:`email.message.EmailMessage` underneath, so anything the stdlib
        can build (a text + HTML alternative, extra headers like `List-Unsubscribe`) goes
        through as is. Covered by the `gmail.compose` scope we already ask for.

        Parameters
        -----------
        body : :class:`MailMessage`
            The message to send, with its To/From/Subject headers set.
        user_id : :class:`str`, optional
            The ID of the Google Account, by default "me".

        Returns
        --------
        :class:`MailMessage`
            The sent message as the API reports it (id, thread id and labels, no payload).

        """
        # messages().send takes the raw message on its own, where drafts().create
        # wants it wrapped in {"message": ...}, so we don't reuse prepared() here.
        request: HttpRequest = self.service.users().messages().send(userId=user_id, body={"raw": body.to_base64()})
        return MailMessage(**request.execute())

    def get_drafts(self, user_id: str = "me", max_results: int = 100) -> MailDraftList:
        """List the Drafts in the mailbox.

        Parameters
        -----------
        user_id : :class:`str`, optional
            The ID of the Google Account, by default "me".
        max_results : :class:`int`, optional
            How many Drafts to return at most, by default 100.

        Returns
        --------
        :class:`MailDraftList`
            The Drafts plus any continuation token.

        """
        request: HttpRequest = self.service.users().drafts().list(userId=user_id, maxResults=max_results)
        return MailDraftList(**request.execute())

    def get_draft(
        self,
        message_id: str,
        message_format: Union[MailFormatEnum, str, None] = None,
        user_id: str = "me",
    ) -> MailMessage:
        """Get an existing Draft from the mailbox.

        Parameters
        -----------
        message_id : :class:`str`
            The ID of the Draft to fetch; this is the :attr:`MailDraft.id` attribute.
        message_format : :class:`MailFormatEnum` | :class:`str` | None, optional
            How much of the message to return, by default None for the API's own default.
        user_id : :class:`str`, optional
            The ID of the Google Account, by default "me".

        Returns
        --------
        :class:`MailMessage`
            The Draft's message.

        Raises
        -------
        :exc:`ValueError`
            If `message_id` is not a Draft ID.
        :exc:`HttpError`
            If the API refuses the request, eg. no Draft has that ID.

        """
        # Draft IDs start with "r". A message ID here would get a confusing 404.
        if not message_id.startswith("r"):
            raise ValueError(f"Your message_id is not of the right type, it will start with an 'r'. | Value: {message_id}")

        # try:
        #     if message_format is None:
        #         request: HttpRequest = self.service.users().drafts().get(userId=user_id, id=message_id)
        #     else:
        #         request = self.service.users().drafts().get(userId=user_id, id=message_id, format=message_format)
        #     draft = MailDraft(**request.execute())
        # except HttpError as e:
        #     LOGGER.warning("<%s.get_draft> | Failed to get the Draft %s. | %s", type(self).__name__, message_id, e)
        #     return None
        # return draft.message
        if message_format is None:
            request: HttpRequest = self.service.users().drafts().get(userId=user_id, id=message_id)
        else:
            request = self.service.users().drafts().get(userId=user_id, id=message_id, format=message_format)
        draft: MailDraft = MailDraft(**request.execute())
        return draft.message

    def update_draft(self, message_id: str, body: MailMessage, user_id: str = "me") -> MailMessage:
        """Overwrite an existing Draft with a new message.

        Parameters
        -----------
        message_id : :class:`str`
            The ID of the Draft to overwrite.
        body : :class:`MailMessage`
            The replacement message.
        user_id : :class:`str`, optional
            The ID of the Google Account, by default "me".

        Returns
        --------
        :class:`MailMessage`
            The updated Draft's message.

        """
        request: HttpRequest = self.service.users().drafts().update(userId=user_id, id=message_id, body=body.prepared())
        draft = MailDraft(**request.execute())
        return draft.message

    def append_draft(self, message_id: str, body: str, user_id: str = "me") -> MailMessage:
        """Append text to the end of an existing Draft, preserving its headers and its thread.

        A text and HTML Draft keeps only its plain text part. See :meth:`MailMessage.update_email`.

        Parameters
        -----------
        message_id : :class:`str`
            The ID of the Draft to append to.
        body : :class:`str`
            The text to append.
        user_id : :class:`str`, optional
            The ID of the Google Account, by default "me".

        Returns
        --------
        :class:`MailMessage`
            The updated message.

        Raises
        -------
        :exc:`ValueError`
            If `message_id` is not a Draft ID.
        :exc:`HttpError`
            If the API refuses to fetch the Draft, eg. no Draft has that ID.
        :exc:`HttpError`
            If the API refuses the update.

        """
        # `full` so we get the parsed headers/body back to rebuild the email from.
        existing: MailMessage = self.get_draft(
            message_id=message_id,
            message_format=MailFormatEnum.full,
            user_id=user_id,
        )
        # if existing is None:
        #     LOGGER.warning("<%s.append_draft> | Failed to find the Draft %s.", type(self).__name__, message_id)
        #     return None

        return self.update_draft(message_id=message_id, body=existing.update_email(body=body), user_id=user_id)


class KeepService(GoogleService):
    """The Google Keep v1 API.

    Store your `client_secret.json` in `token_path`; `keep_token.json` is written
    beside it after the first authorization.

    https://developers.google.com/workspace/keep/api/reference/rest

    Parameters
    -----------
    token_path : :class:`Path`
        The directory holding your `client_secret.json`.

    Notes
    ------
    The official Keep API is a **Google Workspace** service. It will not authorize a
    personal Gmail account, and :meth:`list_notes` only returns notes this app created
    plus notes explicitly shared with it. It is NOT a mirror of an account's Keep.
    See `ISSUES.md` for the details.

    """

    service: KeepResource
    service_name: ClassVar[str] = "keep"
    service_version: ClassVar[str] = "v1"
    token_name: ClassVar[str] = "keep_token.json"
    SCOPES: ClassVar[list[str]] = ["https://www.googleapis.com/auth/keep"]

    def create_note(self, draft: KeepNoteDraft) -> KeepNote:
        """Create a note from a draft.

        Parameters
        -----------
        draft : :class:`KeepNoteDraft`
            The note contents to create.

        Returns
        --------
        :class:`KeepNote`
            The created note as returned by the API.

        """
        request: HttpRequest = self.service.notes().create(body=draft.to_dict())
        return KeepNote(**request.execute())

    def get_note(self, name: str) -> KeepNote:
        """Fetch a single note by resource name.

        Parameters
        -----------
        name : :class:`str`
            The note resource name ("notes/xxxx") or the bare ID.

        Returns
        --------
        :class:`KeepNote`
            The requested note.

        """
        request: HttpRequest = self.service.notes().get(name=self._as_resource_name(name=name))
        return KeepNote(**request.execute())

    def list_notes(
        self,
        page_size: int = 20,
        note_filter: str = "trashed=false",
        page_token: Union[str, None] = None,
    ) -> KeepNoteList:
        """List the notes accessible to the authenticated app.

        Parameters
        -----------
        page_size : :class:`int`, optional
            How many notes to return per page, by default 20.
        note_filter : :class:`str`, optional
            A Keep API filter expression, by default "trashed=false".
        page_token : :class:`str` | None, optional
            A continuation token from a previous :attr:`KeepNoteList.next_page_token`, by default None.

        Returns
        --------
        :class:`KeepNoteList`
            The page of notes plus any continuation token.

        """
        request: HttpRequest = self.service.notes().list(pageSize=page_size, filter=note_filter, pageToken=page_token)
        return KeepNoteList(**request.execute())

    def delete_note(self, note: Union[KeepNote, str]) -> None:
        """Delete a note by object, resource name or bare ID.

        Parameters
        -----------
        note : :class:`KeepNote` | :class:`str`
            The note to delete.

        Raises
        -------
        :exc:`HttpError`
            If the API refuses the delete, eg. no note has that name.
        :exc:`ValueError`
            If the API response is not the expected empty body.

        """
        name: str = note.name if isinstance(note, KeepNote) else note
        request: HttpRequest = self.service.notes().delete(name=self._as_resource_name(name=name))
        result: Any = request.execute()

        # A successful delete comes back as an empty body.
        if not result:
            return
        raise ValueError(f"Unexpected response when calling KeepService.delete_note. | Value: {result}")

    @staticmethod
    def _as_resource_name(name: str) -> str:
        """Normalize a bare note ID into the "notes/xxxx" resource name the API wants."""
        return name if name.startswith("notes/") else f"notes/{name}"


# * Consumer Keep. It does NOT subclass `GoogleService`.
#   Uses Android master token auth against the consumer backend, not OAuth2.
#   One endpoint, delta sync rather than REST resources.

# * The only endpoint. Every operation is a delta exchange against it.
KEEP_CHANGES_URL: str = "https://www.googleapis.com/notes/v1/changes"

# The `parentId` a top level note carries.
KEEP_ROOT: str = "root"

# * What the Android Keep client identifies itself as when minting an access token.
KEEP_OAUTH_SCOPES: str = "oauth2:https://www.googleapis.com/auth/memento https://www.googleapis.com/auth/reminders"
KEEP_ANDROID_APP: str = "com.google.android.keep"
KEEP_CLIENT_SIG: str = "38918a453d07199354f8b19af05ec6562ced5788"

# ! Must stay constant. The master token is bound to it, and a new value registers a new device.
ANDROID_ID: str = "0123456789abcdef"

# ! Opaque server feature gates. Send verbatim; pruning them changes what comes back.
CAPABILITIES: tuple[str, ...] = ("NC", "PI", "LB", "AN", "SH", "DR", "TR", "IN", "SNB", "MI", "CO")

# * Default timeout, neither `requests` nor `httplib2` sets one by default.
REQUEST_TIMEOUT: float = 30.0


class KeepSyncError(Exception):
    """Raised when a consumer Keep sync fails, or `gpsoauth` isn't installed (`pip install googleapi-python[personal]`).

    See :meth:`KeepServicePersonal.sync` for what a failed sync leaves behind.
    """


class KeepServicePersonal:
    """Google Keep for a consumer `@gmail.com` account.

    NOT a :class:`GoogleService` subclass, it uses Android master token auth.
    See :class:`KeepService` for the Workspace API.

    Parameters
    -----------
    email : :class:`str`
        The account address.
    master_token : :class:`str`
        From :meth:`exchange_token`. See the warning below.

    Warnings
    ---------
    A master token is an *account* credential with no scope. It is exchangeable for
    tokens to any Google service on the account. Keep it in a secrets store, never beside
    `client_secret.json`.

    """

    # # Seconds between edit queue flushes. Mutable per instance.
    # QUEUE_INTERVAL: ClassVar[float] = 1.0

    # def __init__(self, email: str, master_token: str, queue_interval: Union[float, None] = None) -> None:
    def __init__(self, email: str, master_token: str) -> None:
        # ! Fail early, a missing dependency is a packaging problem.
        if gpsoauth is None:
            raise KeepSyncError(f"{type(self).__name__} needs the `personal` extra: pip install googleapi-python[personal]")

        self.email: str = email
        # self.queue_interval: float = self.QUEUE_INTERVAL if queue_interval is None else queue_interval

        self._master_token: str = master_token
        self._access_token: Union[str, None] = None
        self._version: Union[str, None] = None
        # * Client session identifier. It is no secret and is never used for auth.
        session_suffix: int = randrange(1000000000, 9999999999)  # noqa: S311
        self._session_id: str = f"s--{int(datetime.now(tz=UTC).timestamp() * 1000)}--{session_suffix}"

        # * Every part that exists, keyed by id.
        self._parts: dict[str, KeepBasePersonal] = {}
        # * Parts with unsent edits, keyed by id so repeated edits coalesce.
        self._queued: dict[str, KeepBasePersonal] = {}
        # * Current fold's entries by id. Empty outside of `_build_parts()`.
        self._pending: dict[str, NotePersonalPartsTyped] = {}
        # * True while folding a server response, it suppresses queueing server changes back.
        self._applying: bool = False

    @classmethod
    def exchange_token(cls, email: str, oauth_token: str, android_id: str = ANDROID_ID) -> dict[str, str]:
        """Exchange a browser `oauth_token` cookie for a long lived master token.

        Sign in at https://accounts.google.com/EmbeddedSetup, click "I agree" and read the
        `oauth_token` cookie. The page hangs after the click, which is expected. It starts with
        `oauth2_4/` and is single use.

        Parameters
        -----------
        email : :class:`str`
            The account address the token is minted for.
        oauth_token : :class:`str`
            The single use `oauth_token` cookie from the EmbeddedSetup flow.
        android_id : :class:`str`, optional
            The device identifier bound to the resulting token, by default ANDROID_ID.

        Returns
        --------
        dict[:class:`str`, :class:`str`]
            The raw gpsoauth response. The master token is under `"Token"`; on failure the
            dict carries Google's diagnostics in its place.

        """
        if gpsoauth is None:
            raise KeepSyncError(f"{cls.__name__}.exchange_token needs the `personal` extra: pip install googleapi-python[personal]")

        response: dict[str, str] = gpsoauth.exchange_token(email, oauth_token, android_id)
        # Only logged on the failure branch, a successful response holds the token.
        if "Token" not in response:
            LOGGER.warning("<%s.exchange_token> | No master token in response. | %s", cls.__name__, response)
        return response

    @property
    def version(self) -> Union[str, None]:
        """The sync cursor. `None` is a cold start, where the key is left out of the request."""
        return self._version

    @version.setter
    def version(self, value: Union[str, None]) -> None:
        # * Collapse "" to None, a single "I know nothing" value for the payload builder.
        self._version = value or None

    def __enter__(self) -> Self:
        self.sync()
        return self

    def __exit__(self, exc_type: Union[type[BaseException], None], *_: object) -> None:
        """Sync on the way out, unless the `with` body raised.

        - When the body raised, the edits stay queued for the next :meth:`sync`, and the body's error propagates.
        - A failed sync raises a :exc:`KeepSyncError`, and the edits stay queued for the next :meth:`sync`.
        """
        if exc_type is not None:
            return
        self.sync()

    # * Part bookkeeping, for the models to call.
    def get_part(self, part_id: str) -> Union[KeepBasePersonal, None]:
        """Look a part up by id. Local only, never a request."""
        return self._parts.get(part_id)

    def register_part(self, part: KeepBasePersonal) -> None:
        """Put a part in the id map so an incoming change can find it.

        Raises
        -------
        :exc:`ValueError`
            If a different object is already registered under that id. It is always a bug, and
            overwriting would orphan whatever was there.

        """
        existing: Union[KeepBasePersonal, None] = self._parts.get(part.id)
        if existing is not None and existing is not part:
            raise ValueError(f"{part.id} is already registered to a different {type(existing).__name__}.")
        self._parts[part.id] = part

    def queue_part(self, part: KeepBasePersonal) -> None:
        """Mark a part as having unsent edits. Keyed by id, so repeats coalesce.

        Ignored while a server response is being folded in, see `_applying`.
        """
        if self._applying is True:
            return
        self._queued[part.id] = part

    def dump_state(self, path: Path) -> None:
        """Write every part's raw payload and the cursor to disk.

        For recovery, and for checking the shapes this module assumes against a real
        response. Dump after a cold start and you have ground truth.

        Parameters
        -----------
        path : :class:`Path`
            The file to write. Overwritten if it exists.

        """
        state: dict[str, Any] = {
            "email": self.email,
            "version": self._version,
            "parts": {part_id: part.raw for part_id, part in self._parts.items()},
        }
        path.write_text(json.dumps(state, indent=2), encoding="utf-8")
        LOGGER.info("<%s.dump_state> | Wrote %s parts. | %s", type(self).__name__, len(self._parts), path)

    # * Notes.
    def create_checklist(self, title: str) -> KeepChecklistPersonal:
        """Create an empty checklist note, queued for the next :meth:`sync`.

        Entries added with :meth:`KeepChecklistPersonal.add_item` before the next :meth:`sync` are sent with the checklist.
        Call :meth:`sync` first, otherwise the new checklist sorts near the bottom of the notes.

        Parameters
        -----------
        title : :class:`str`
            The title of the new checklist.

        Returns
        --------
        :class:`KeepChecklistPersonal`
            The new checklist, with a :attr:`~KeepBasePersonal.sort_value` above every note from the last :meth:`sync`.

        """
        # * Ids copy the shape Keep gives a note, the creation time in milliseconds and two random numbers.
        #   The server already accepts ids of this shape from Keep's own clients.
        created_ms: int = int(datetime.now(tz=UTC).timestamp() * 1000)
        note_id: str = f"{created_ms}.{randrange(100000, 1000000)}.{randrange(1000000000, 10000000000)}"  # noqa: S311
        # Keep spaces sort values 1048576 apart on a checklist, so we leave the same gap above the top note.
        top_sort_value: int = max([note.sort_value for note in self.get_notes()], default=0)
        stamped: str = keep_now()

        checklist: KeepChecklistPersonal = KeepChecklistPersonal(
            id=note_id,
            type=KeepTypeEnum.checklist,
            _service=self,
            _parent_id=KEEP_ROOT,
            title=title,
            timestamps={"kind": "notes#timestamps", "created": stamped, "updated": stamped, "trashed": KEEP_EPOCH, "userEdited": stamped},
            _sort_value=str(top_sort_value + 1048576),
            _raw={"nodeSettings": dict(KEEP_NODE_SETTINGS), "annotationsGroup": {"kind": "notes#annotationsGroup"}},
        )
        self.queue_part(part=checklist)
        return checklist

    def find_note(self, title: str) -> Union[KeepNotePersonal, None]:
        """Find a note by title, ignoring the whitespace around `title` and around the note's title.

        Local only, never a request. Call :meth:`sync` first, otherwise no note is found.

        Parameters
        -----------
        title : :class:`str`
            The title to look for, eg. "Todo" finds a note titled "  Todo".

        Returns
        --------
        :class:`KeepNotePersonal` | None
            The first match in :meth:`get_notes`, or None when no note has that title.
            - A checklist comes back as a :class:`KeepChecklistPersonal`.

        """
        wanted: str = title.strip()
        for note in self.get_notes():
            if note.title.strip() == wanted:
                return note

        return None

    def get_notes(self) -> list[KeepNotePersonal]:
        """Get the top level notes this service holds, without trashed or deleted notes.

        Local only, never a request. Call :meth:`sync` first to fetch the account's notes.

        Returns
        --------
        list[:class:`KeepNotePersonal`]
            The notes and checklists, in the order :meth:`sync` received them.
            - A checklist comes back as a :class:`KeepChecklistPersonal`.
            - Archived notes are included.

        """
        notes: list[KeepNotePersonal] = []
        for part in self._parts.values():
            # Entries of a checklist sit in the same map, a note is the only top level type.
            if not isinstance(part, KeepNotePersonal):
                continue
            if part.trashed is False and part.deleted is False:
                notes.append(part)

        return notes

    # * Sync.
    def sync(self, **params: Any) -> None:
        """Send the queued edits to the server, then update the notes this service holds from the response.

        A failed sync keeps the queued edits, and the next call sends them again.
        - Sending an edit twice is safe. Each edit carries its note or entry's ID and whole state.
        - The server may hold the edits even when the sync fails.
        - A part whose `type` :class:`KeepTypeEnum` doesn't list is skipped. The rest of the response is kept.

        Parameters
        -----------
        **params : :class:`Any`
            Forwarded to :meth:`_post`, and from there to `requests.post`, eg. `timeout`
            and `proxies`. `timeout` defaults to `REQUEST_TIMEOUT`.

        Raises
        -------
        :exc:`KeepSyncError`
            If a request to the server fails. The notes this service holds don't change.
        :exc:`KeepSyncError`
            If the server asks for a full resync of a sync that started cold.
        :exc:`KeepSyncError`
            If the server's response can't be read into the notes this service holds. Some notes may be updated.

        """
        # * Edits go out with the first request only. Later pages are reads.
        outbound: list[dict[str, Any]] = [part.to_dict() for part in self._queued.values()]
        pages: list[NotePersonalPartsTyped] = []
        # * Local cursor until the whole exchange succeeds.
        version: Union[str, None] = self._version

        while True:
            try:
                response: NotePersonalResponse = self._post(nodes=outbound, version=version, **params)
            except Exception as e:
                LOGGER.warning("<%s.sync> | Exchange failed. Graph and queue untouched. | %s", type(self).__name__, self.email, exc_info=e)
                raise KeepSyncError(f"Sync failed for {self.email}.") from e

            outbound = []

            if response.get("forceFullResync") is True:
                # A cold request has no cursor to drop. Retrying a second demand would loop forever.
                if version is None:
                    raise KeepSyncError(f"Sync failed for {self.email}. The server demanded a full resync of a cold sync.")

                # ! Cursor unusable, restart cold. Pending edits go out again on the cold request.
                #   The cursor stays local, a failed retry leaves `version` as it was.
                LOGGER.warning("<%s.sync> | Full resync demanded. Restarting cold. | %s", type(self).__name__, self.email)
                outbound = [part.to_dict() for part in self._queued.values()]
                pages = []
                version = None
                continue

            pages.extend(response.get("nodes", []))
            version = response.get("toVersion", version)

            if response.get("truncated") is not True:
                break

        # Commit the graph, then the cursor, then the queue. Only reached on a clean exchange.
        try:
            self._build_parts(raws=pages)
        except Exception as e:
            LOGGER.warning("<%s.sync> | Folding the response failed, edits stay queued. | %s", type(self).__name__, self.email, exc_info=e)
            raise KeepSyncError(f"Sync failed for {self.email}. The response could not be folded into the graph.") from e

        self.version = version
        self._queued.clear()

    def _post(self, nodes: list[dict[str, Any]], version: Union[str, None], **params: Any) -> NotePersonalResponse:
        """Send one `changes` request, refreshing the access token if it has expired.

        Parameters
        -----------
        nodes : list[dict[:class:`str`, :class:`Any`]]
            The parts being sent. Empty for a read.
        version : :class:`str` | None
            The cursor. `None` omits `targetVersion` entirely, which is a cold start.
        **params : :class:`Any`
            Passed through to `requests.post`.

        Returns
        --------
        :class:`NotePersonalResponse`
            The decoded response body.

        """
        params.setdefault("timeout", REQUEST_TIMEOUT)
        if self._access_token is None:
            self._refresh_access_token()

        # The `changes` request envelope.
        payload: dict[str, Any] = {
            "nodes": nodes,
            "clientTimestamp": keep_now(),
            "requestHeader": {
                "clientSessionId": self._session_id,
                "clientPlatform": "ANDROID",
                "clientVersion": {"major": "9", "minor": "9", "build": "9", "revision": "9"},
                "capabilities": [{"type": capability} for capability in CAPABILITIES],
            },
        }
        # Omitted entirely on a cold start. An absent key is not the same as a null one.
        if version is not None:
            payload["targetVersion"] = version

        response: requests.Response = requests.post(KEEP_CHANGES_URL, json=payload, headers=self._headers(), **params)  # noqa: S113

        # * One retry for an expired token only.
        if response.status_code == HTTPStatus.UNAUTHORIZED:
            LOGGER.info("<%s._post> | Access token expired; refreshing. | %s", type(self).__name__, self.email)
            self._refresh_access_token()
            response = requests.post(KEEP_CHANGES_URL, json=payload, headers=self._headers(), **params)  # noqa: S113

        response.raise_for_status()
        return response.json()

    def _headers(self) -> dict[str, str]:
        """The auth header. Note the scheme is "OAuth", not "Bearer"."""
        return {"Authorization": f"OAuth {self._access_token}"}

    def _refresh_access_token(self) -> None:
        """Mint a short lived access token from the master token.

        Raises
        -------
        :exc:`KeepSyncError`
            If Google returns no `Auth` value.

        """
        # * Narrowing guard. `__init__` already refused, but pyright can't see across methods.
        if gpsoauth is None:  # pragma: no cover - unreachable via __init__.
            raise KeepSyncError(f"{type(self).__name__} needs the `personal` extra: pip install googleapi-python[personal]")

        response: dict[str, str] = gpsoauth.perform_oauth(
            self.email,
            self._master_token,
            ANDROID_ID,
            service=KEEP_OAUTH_SCOPES,
            app=KEEP_ANDROID_APP,
            client_sig=KEEP_CLIENT_SIG,
        )
        token: Union[str, None] = response.get("Auth")
        if token is None:
            raise KeepSyncError(f"No access token in the auth response for {self.email}. | {response}")
        self._access_token = token

    # * Building.
    def pending_children(self, parent_id: str) -> list[NotePersonalPartsTyped]:
        """Entries in the current fold belonging to `parent_id` and not nested under another."""
        return [raw for raw in self._pending.values() if raw.get("parentId") == parent_id and raw.get("superListItemId") is None]

    def pending_sub_items(self, item_id: str) -> list[NotePersonalPartsTyped]:
        """Entries in the current fold nested under `item_id`."""
        return [raw for raw in self._pending.values() if raw.get("superListItemId") == item_id]

    def _build_parts(self, raws: list[NotePersonalPartsTyped]) -> None:
        """Fold a whole exchange's worth of entries into the graph.

        Pages are collapsed by id first so ordering does not matter. Only root entries
        are constructed here, each one builds its own children from `_pending`.
        """
        self._pending = {raw["id"]: raw for raw in raws}
        self._applying = True
        try:
            for raw in list(self._pending.values()):
                if raw.get("parentId") != KEEP_ROOT:
                    continue

                existing: Union[KeepBasePersonal, None] = self._parts.get(raw["id"])
                if existing is not None:
                    existing.update(raw=raw)
                    continue

                KeepBasePersonal.from_raw(raw=raw, service=self)

            self._update_orphans()
        finally:
            self._applying = False
            self._pending = {}

    def _update_orphans(self) -> None:
        """Apply entries whose owner was not a root in this payload.

        Entries with no discoverable owner are discarded.
        """
        for raw in self._pending.values():
            if raw.get("parentId") == KEEP_ROOT:
                continue

            existing: Union[KeepBasePersonal, None] = self._parts.get(raw["id"])
            if existing is not None:
                existing.update(raw=raw)
                continue

            owner: Union[KeepBasePersonal, None] = self._parts.get(raw.get("superListItemId") or raw.get("parentId", ""))
            if owner is None:
                LOGGER.debug("<%s._update_orphans> | Discarding %s because no owner was found.", type(self).__name__, raw["id"])
                self._parts.pop(raw["id"], None)
                continue

            child: Union[KeepBasePersonal, None] = KeepBasePersonal.from_raw(raw=raw, service=self)
            if child is None:
                continue

            collection: Union[KeepItemsPersonal[Any], None] = getattr(
                owner,
                "sub_items" if isinstance(child, KeepSubItemPersonal) else "items",
                None,
            )
            if collection is not None and child not in collection:
                collection.append(child)


class SheetsService(GoogleService):
    """The Google Sheets v4 API.

    Store your `client_secret.json` in `token_path`. After the first sign in, `sheets_token.json`
    is written to `token_path` as well.
    - The first build opens a browser to sign in to Google.
    - The build waits until that sign in finishes.
    - A later build reuses `sheets_token.json`, and opens the browser again only if Google revokes the token.

    A method raises :exc:`googleapiclient.errors.HttpError` when the API refuses its request.

    https://developers.google.com/workspace/sheets/api/reference/rest

    .. code-block:: python

        sheets = SheetsService(token_path=Path(__file__).parent)
        spreadsheet = sheets.create_spreadsheet(title="Groceries")
        sheets.update_values(tab=spreadsheet.tabs[0], cells="A1", rows=[["Item", "Count"], ["Milk", 2]])

    - Create spreadsheets and add tabs to them.
    - Rename and delete tabs.
    - Read, overwrite, append to and clear the values of a range, or write single cells.
    - Insert and delete rows.
    - Bold and freeze a header row, and fit the columns to their content.
    - Format cells, set column widths, and merge cells.
    - Add checkboxes, dropdowns, banding, borders and highlights.
    - The methods that work on a tab take the :class:`SpreadsheetTab`, which carries its spreadsheet's ID.
      A method that changes a tab returns the tab as the spreadsheet now has it. Keep the returned tab for the next call,
      eg. `tab = sheets.format_header(tab=tab)`.

    .. note::
        With the `drive.file` scope in `SCOPES`, gap reaches only the spreadsheets gap created.
        A spreadsheet made in the browser or by another app is refused with an :exc:`googleapiclient.errors.HttpError`.
        To reach every spreadsheet on the account:
        - Set `SheetsService.SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]` before building the service.
        - Delete `sheets_token.json` from `token_path`, because a saved token keeps the scope it was signed in with.
        - Build the service, and sign in again in the browser to grant the wider scope.

    Parameters
    ----------
    token_path : :class:`Path`
        The directory holding your `client_secret.json`.

    """

    service: SheetsResource
    service_name: ClassVar[str] = "sheets"
    service_version: ClassVar[str] = "v4"
    token_name: ClassVar[str] = "sheets_token.json"
    # Reaches only the files this app created or opened. The class docstring says how to widen it.
    SCOPES: ClassVar[list[str]] = ["https://www.googleapis.com/auth/drive.file"]

    def _batch_update(self, spreadsheet_id: str, requests: list[SheetsRequestTyped]) -> BatchUpdateSpreadsheetResponseTyped:
        # We always ask for the spreadsheet back. A formatting call returns it as it now is.
        body: BatchUpdateSpreadsheetRequestTyped = {"requests": requests, "includeSpreadsheetInResponse": True}
        request: HttpRequest = self.service.spreadsheets().batchUpdate(spreadsheetId=spreadsheet_id, body=body)
        return request.execute()

    @staticmethod
    def _rgb_color(color: str) -> ColorTyped:
        # "#RGB" is short for "#RRGGBB", eg. "#FA0" is "#FFAA00".
        if re.fullmatch(r"#[0-9A-Fa-f]{3}", color):
            color = "#" + "".join([digit * 2 for digit in color[1:]])
        if not re.fullmatch(r"#[0-9A-Fa-f]{6}", color):
            raise ValueError(f'A colour must be "#RGB" or "#RRGGBB", eg. "#B7E1CD". | Value: {color}')
        # The API takes each channel from 0 to 1.
        return {"red": int(color[1:3], 16) / 255, "green": int(color[3:5], 16) / 255, "blue": int(color[5:7], 16) / 255}

    @staticmethod
    def _spreadsheet_id(tab: SpreadsheetTab) -> str:
        if not tab.spreadsheet_id:
            raise ValueError(f"`tab` has no `spreadsheet_id`. Use a tab from `Spreadsheet.tabs`. | Value: {tab!r}")
        return tab.spreadsheet_id

    @staticmethod
    def _updated_tab(res: BatchUpdateSpreadsheetResponseTyped, tab: SpreadsheetTab) -> SpreadsheetTab:
        # A method that changes a tab hands back that tab as the spreadsheet now has it, eg. with its new frozen rows.
        for updated in Spreadsheet(**res["updatedSpreadsheet"]).tabs:
            if updated.sheet_id == tab.sheet_id:
                return updated

        raise ValueError(f"Unexpected response, the spreadsheet no longer has the tab. | Value: {res['updatedSpreadsheet']}")

    def add_banding(
        self,
        tab: SpreadsheetTab,
        cells: str = "",
        header_color: Union[str, None] = "#BDBDBD",
        first_color: str = "#FFFFFF",
        second_color: str = "#F3F3F3",
        footer_color: Union[str, None] = None,
        replace: bool = False,
    ) -> SpreadsheetTab:
        """Fill the rows of a range with alternating colours, under a header row in `header_color`.

        Banding the whole tab, the default, also bands the rows added to the tab later.
        - A cell holds only one banding. A second banding over a banded cell raises :exc:`HttpError`.
          Pass `replace=True` to remove the tab's banding first.
        - A Sheets table has its row colours built in, so banding over a table raises :exc:`HttpError` too.
        - A fill set with :meth:`format_cells` shows over the banding colours.

        Parameters
        ----------
        tab : :class:`SpreadsheetTab`
            The tab to band, from :attr:`Spreadsheet.tabs` or :meth:`Spreadsheet.find_tab`.
        cells : :class:`str`, optional
            The cells to band, in A1 notation without the tab's name, eg. "A1:E20", by default "".
            - "" bands the whole tab.
        header_color : :class:`str` | None, optional
            The colour of the range's first row, as "#RGB" or "#RRGGBB", by default "#BDBDBD", a light grey.
            - None bands the first row like the rows under it.
        first_color : :class:`str`, optional
            The colour of the row under the header, and of every other row from there down, by default "#FFFFFF", white.
        second_color : :class:`str`, optional
            The colour of the rows between the rows in `first_color`, by default "#F3F3F3", a lighter grey.
        footer_color : :class:`str` | None, optional
            The colour of the range's last row, by default None.
            - None bands the last row like the rows above it.
        replace : :class:`bool`, optional
            If every banding on the tab is removed before the new banding is added or not, by default False.

        Returns
        -------
        :class:`SpreadsheetTab`
            The tab after the change. Keep it for the next call.

        Raises
        ------
        :exc:`ValueError`
            If a colour isn't "#RGB" or "#RRGGBB".
        :exc:`ValueError`
            If `cells` isn't A1 notation without the tab's name, eg. "Tools!A1" or "A:3".
        :exc:`ValueError`
            If `tab` has no :attr:`SpreadsheetTab.spreadsheet_id`, eg. a tab built by hand.
        :exc:`HttpError`
            If gap didn't create the spreadsheet and `SCOPES` is `drive.file`. See :class:`SheetsService` to widen the scope.
        :exc:`HttpError`
            If the spreadsheet no longer has the tab.
        :exc:`HttpError`
            If `cells` overlaps a banded range and `replace` is False.
        :exc:`HttpError`
            If `cells` overlaps a Sheets table.
        :exc:`ValueError`
            If the API response leaves out the tab. A successful call never sends that response.

        """
        row_properties: BandingPropertiesTyped = {
            "firstBandColorStyle": {"rgbColor": self._rgb_color(first_color)},
            "secondBandColorStyle": {"rgbColor": self._rgb_color(second_color)},
        }
        if header_color is not None:
            row_properties["headerColorStyle"] = {"rgbColor": self._rgb_color(header_color)}
        if footer_color is not None:
            row_properties["footerColorStyle"] = {"rgbColor": self._rgb_color(footer_color)}
        grid: GridRangeTyped = tab.grid_range(cells=cells)
        spreadsheet_id: str = self._spreadsheet_id(tab)

        requests: list[SheetsRequestTyped] = []
        if replace is True:
            # We only ask for each tab's ID and the IDs of its bandings.
            request: HttpRequest = self.service.spreadsheets().get(
                spreadsheetId=spreadsheet_id,
                fields="sheets(properties.sheetId,bandedRanges.bandedRangeId)",
            )
            spreadsheet: SpreadsheetTyped = request.execute()
            # The API leaves an ID of 0 out of a response, eg. the first tab's `sheetId`.
            for entry in spreadsheet.get("sheets", []):
                if entry.get("properties", {}).get("sheetId", 0) == tab.sheet_id:
                    banding_ids: list[int] = [banded.get("bandedRangeId", 0) for banded in entry.get("bandedRanges", [])]
                    requests.extend([{"deleteBanding": {"bandedRangeId": banding_id}} for banding_id in banding_ids])

        requests.append({"addBanding": {"bandedRange": {"range": grid, "rowProperties": row_properties}}})
        res: BatchUpdateSpreadsheetResponseTyped = self._batch_update(spreadsheet_id=spreadsheet_id, requests=requests)
        return self._updated_tab(res=res, tab=tab)

    def add_borders(
        self,
        tab: SpreadsheetTab,
        cells: str,
        *,
        outer: Union[SheetsBorderEnum, None] = None,
        inner_horizontal: Union[SheetsBorderEnum, None] = None,
        inner_vertical: Union[SheetsBorderEnum, None] = None,
        top: Union[SheetsBorderEnum, None] = None,
        bottom: Union[SheetsBorderEnum, None] = None,
        left: Union[SheetsBorderEnum, None] = None,
        right: Union[SheetsBorderEnum, None] = None,
        color: str = "#000000",
    ) -> SpreadsheetTab:
        """Draw borders around and inside a range of cells.

        A side with no style, from its own parameter or from `outer`, keeps the border it has.
        - `outer` sets the top, bottom, left and right sides together.
        - A side given by name wins over `outer`, eg. `outer=SheetsBorderEnum.solid, bottom=SheetsBorderEnum.double`.
        - :attr:`SheetsBorderEnum.none` removes the border of a side.
        - With no side given, the call sends no request and returns `tab`.

        Parameters
        ----------
        tab : :class:`SpreadsheetTab`
            The tab to draw on, from :attr:`Spreadsheet.tabs` or :meth:`Spreadsheet.find_tab`.
        cells : :class:`str`
            The cells to draw borders on, in A1 notation without the tab's name, eg. "A1:E20".
            - "" draws on the whole tab.
        outer : :class:`SheetsBorderEnum` | None, optional
            The style of the four outside edges of the range, by default None.
        inner_horizontal : :class:`SheetsBorderEnum` | None, optional
            The style of the lines between the rows of the range, by default None.
        inner_vertical : :class:`SheetsBorderEnum` | None, optional
            The style of the lines between the columns of the range, by default None.
        top : :class:`SheetsBorderEnum` | None, optional
            The style of the range's top edge, by default None.
            - None takes the style of `outer`.
        bottom : :class:`SheetsBorderEnum` | None, optional
            The style of the range's bottom edge, by default None.
            - None takes the style of `outer`.
        left : :class:`SheetsBorderEnum` | None, optional
            The style of the range's left edge, by default None.
            - None takes the style of `outer`.
        right : :class:`SheetsBorderEnum` | None, optional
            The style of the range's right edge, by default None.
            - None takes the style of `outer`.
        color : :class:`str`, optional
            The colour of the borders drawn by the call, as "#RGB" or "#RRGGBB", by default "#000000", black.

        Returns
        -------
        :class:`SpreadsheetTab`
            The refreshed `SpreadsheetTab`, or `tab` unchanged when no side is given.

        Raises
        ------
        :exc:`ValueError`
            If `color` isn't "#RGB" or "#RRGGBB".
        :exc:`ValueError`
            If `cells` isn't A1 notation without the tab's name, eg. "Tools!A1" or "A:3".
        :exc:`ValueError`
            If `tab` has no :attr:`SpreadsheetTab.spreadsheet_id`, eg. a tab built by hand.
        :exc:`HttpError`
            If gap didn't create the spreadsheet and `SCOPES` is `drive.file`. See :class:`SheetsService` to widen the scope.
        :exc:`HttpError`
            If the spreadsheet no longer has the tab.
        :exc:`ValueError`
            If the API response leaves out the tab. A successful call never sends that response.

        """
        color_style: ColorStyleTyped = {"rgbColor": self._rgb_color(color)}
        update: UpdateBordersRequestTyped = {"range": tab.grid_range(cells=cells)}
        # A side given by name wins over `outer`.
        top = top if top is not None else outer
        bottom = bottom if bottom is not None else outer
        left = left if left is not None else outer
        right = right if right is not None else outer
        if top is not None:
            update["top"] = {"style": top.value, "colorStyle": color_style}
        if bottom is not None:
            update["bottom"] = {"style": bottom.value, "colorStyle": color_style}
        if left is not None:
            update["left"] = {"style": left.value, "colorStyle": color_style}
        if right is not None:
            update["right"] = {"style": right.value, "colorStyle": color_style}
        if inner_horizontal is not None:
            update["innerHorizontal"] = {"style": inner_horizontal.value, "colorStyle": color_style}
        if inner_vertical is not None:
            update["innerVertical"] = {"style": inner_vertical.value, "colorStyle": color_style}

        # Only the range and no side, so we skip the request.
        if len(update) == 1:
            return tab

        res: BatchUpdateSpreadsheetResponseTyped = self._batch_update(
            spreadsheet_id=self._spreadsheet_id(tab),
            requests=[{"updateBorders": update}],
        )
        return self._updated_tab(res=res, tab=tab)

    def add_checkboxes(self, tab: SpreadsheetTab, cells: str) -> SpreadsheetTab:
        """Put a checkbox in each cell of a range. A cell holding TRUE shows a ticked box.

        - Name the cells under the header, eg. "D2:D", to keep the header cell as text.
        - The checkboxes replace any other data validation on the cells, eg. a dropdown.

        Parameters
        ----------
        tab : :class:`SpreadsheetTab`
            The tab to change, from :attr:`Spreadsheet.tabs` or :meth:`Spreadsheet.find_tab`.
        cells : :class:`str`
            The cells to give a checkbox, in A1 notation without the tab's name, eg. "D2:D".
            - :func:`column_ranges` gives the cells under each header.

        Returns
        -------
        :class:`SpreadsheetTab`
            The tab after the change. Keep it for the next call.

        Raises
        ------
        :exc:`ValueError`
            If `cells` isn't A1 notation without the tab's name, eg. "Tools!A1" or "A:3".
        :exc:`ValueError`
            If `tab` has no :attr:`SpreadsheetTab.spreadsheet_id`, eg. a tab built by hand.
        :exc:`HttpError`
            If gap didn't create the spreadsheet and `SCOPES` is `drive.file`. See :class:`SheetsService` to widen the scope.
        :exc:`HttpError`
            If the spreadsheet no longer has the tab.
        :exc:`ValueError`
            If the API response leaves out the tab. A successful call never sends that response.

        """
        grid: GridRangeTyped = tab.grid_range(cells=cells)
        res: BatchUpdateSpreadsheetResponseTyped = self._batch_update(
            spreadsheet_id=self._spreadsheet_id(tab),
            requests=[{"setDataValidation": {"range": grid, "rule": {"condition": {"type": "BOOLEAN"}}}}],
        )
        return self._updated_tab(res=res, tab=tab)

    def add_dropdown(self, tab: SpreadsheetTab, cells: str, options: Sequence[str], strict: bool = False) -> SpreadsheetTab:
        """Give each cell of a range a dropdown list of options to pick from.

        - The dropdown replaces any other data validation on the cells, eg. a checkbox.
        - A value already in a cell stays, even when it isn't one of `options`.

        Parameters
        ----------
        tab : :class:`SpreadsheetTab`
            The tab to change, from :attr:`Spreadsheet.tabs` or :meth:`Spreadsheet.find_tab`.
        cells : :class:`str`
            The cells to give a dropdown, in A1 notation without the tab's name, eg. "E2:E".
            - :func:`column_ranges` gives the cells under each header.
        options : Sequence[:class:`str`]
            The entries of the list, in the order the list shows them, eg. `["Ordered", "Arrived"]`.
        strict : :class:`bool`, optional
            If Sheets refuses a typed value that isn't one of `options` or not, by default False.
            - False accepts the value and marks the cell with a warning.
            - A value written through the API, eg. with :meth:`update_cell`, is accepted either way.

        Returns
        -------
        :class:`SpreadsheetTab`
            The tab after the change. Keep it for the next call.

        Raises
        ------
        :exc:`ValueError`
            If `options` is empty.
        :exc:`ValueError`
            If `cells` isn't A1 notation without the tab's name, eg. "Tools!A1" or "A:3".
        :exc:`ValueError`
            If `tab` has no :attr:`SpreadsheetTab.spreadsheet_id`, eg. a tab built by hand.
        :exc:`HttpError`
            If gap didn't create the spreadsheet and `SCOPES` is `drive.file`. See :class:`SheetsService` to widen the scope.
        :exc:`HttpError`
            If the spreadsheet no longer has the tab.
        :exc:`ValueError`
            If the API response leaves out the tab. A successful call never sends that response.

        """
        if len(options) == 0:
            raise ValueError("`options` must hold at least 1 entry for the dropdown's list.")
        grid: GridRangeTyped = tab.grid_range(cells=cells)
        # `showCustomUi` shows the list in the cell. Without it the cell only refuses or marks a value.
        rule: DataValidationRuleTyped = {
            "condition": {"type": "ONE_OF_LIST", "values": [{"userEnteredValue": option} for option in options]},
            "showCustomUi": True,
            "strict": strict,
        }
        res: BatchUpdateSpreadsheetResponseTyped = self._batch_update(
            spreadsheet_id=self._spreadsheet_id(tab),
            requests=[{"setDataValidation": {"range": grid, "rule": rule}}],
        )
        return self._updated_tab(res=res, tab=tab)

    def add_highlight(self, tab: SpreadsheetTab, cells: str, color: str = "#B7E1CD") -> SpreadsheetTab:
        """Fill each cell of a range with a colour while the cell holds a value. An empty cell keeps its fill.

        - Clearing a cell's value takes its fill away.
        - :meth:`clear_format` doesn't remove a highlight. Remove it in Sheets, under Format > Conditional formatting.

        Parameters
        ----------
        tab : :class:`SpreadsheetTab`
            The tab to change, from :attr:`Spreadsheet.tabs` or :meth:`Spreadsheet.find_tab`.
        cells : :class:`str`
            The cells to highlight, in A1 notation without the tab's name, eg. "A2:A".
        color : :class:`str`, optional
            The fill of a cell holding a value, as "#RGB" or "#RRGGBB", by default "#B7E1CD", a light green.

        Returns
        -------
        :class:`SpreadsheetTab`
            The tab after the change. Keep it for the next call.

        Raises
        ------
        :exc:`ValueError`
            If `color` isn't "#RGB" or "#RRGGBB".
        :exc:`ValueError`
            If `cells` isn't A1 notation without the tab's name, eg. "Tools!A1" or "A:3".
        :exc:`ValueError`
            If `tab` has no :attr:`SpreadsheetTab.spreadsheet_id`, eg. a tab built by hand.
        :exc:`HttpError`
            If gap didn't create the spreadsheet and `SCOPES` is `drive.file`. See :class:`SheetsService` to widen the scope.
        :exc:`HttpError`
            If the spreadsheet no longer has the tab.
        :exc:`ValueError`
            If the API response leaves out the tab. A successful call never sends that response.

        """
        color_style: ColorStyleTyped = {"rgbColor": self._rgb_color(color)}
        grid: GridRangeTyped = tab.grid_range(cells=cells)
        rule: ConditionalFormatRuleTyped = {
            "ranges": [grid],
            "booleanRule": {"condition": {"type": "NOT_BLANK"}, "format": {"backgroundColorStyle": color_style}},
        }
        res: BatchUpdateSpreadsheetResponseTyped = self._batch_update(
            spreadsheet_id=self._spreadsheet_id(tab),
            requests=[{"addConditionalFormatRule": {"rule": rule}}],
        )
        return self._updated_tab(res=res, tab=tab)

    def add_tab(self, spreadsheet_id: str, title: str) -> SpreadsheetTab:
        """Add a tab to the end of a spreadsheet.

        Parameters
        ----------
        spreadsheet_id : :class:`str`
            The ID of the spreadsheet. See :attr:`Spreadsheet.spreadsheet_id`.
        title : :class:`str`
            The name of the new tab.

        Returns
        -------
        :class:`SpreadsheetTab`
            The new tab, with the `sheet_id` the API gave it and the spreadsheet's ID.

        Raises
        ------
        :exc:`HttpError`
            If no spreadsheet has that ID.
        :exc:`HttpError`
            If gap didn't create the spreadsheet and `SCOPES` is `drive.file`. See :class:`SheetsService` to widen the scope.
        :exc:`HttpError`
            If the spreadsheet already has a tab named `title`.
        :exc:`ValueError`
            If the API response carries no new tab. A successful call never sends that response.

        """
        res: BatchUpdateSpreadsheetResponseTyped = self._batch_update(
            spreadsheet_id=spreadsheet_id,
            requests=[{"addSheet": {"properties": {"title": title}}}],
        )
        # One change sent, one reply back. The `addSheet` reply holds the new tab's properties.
        added: Union[AddSheetResponseTyped, None] = res["replies"][0].get("addSheet")
        if added is None:
            raise ValueError(f"Unexpected response when calling SheetsService.add_tab. | Value: {res['replies']}")
        return SpreadsheetTab(spreadsheet_id=spreadsheet_id, **added["properties"])

    def append_values(
        self,
        tab: SpreadsheetTab,
        rows: Sequence[Sequence[Union[str, int, float, bool]]],
        cells: str = "A1",
        value_input: SheetsValueInputEnum = SheetsValueInputEnum.user_entered,
    ) -> SpreadsheetUpdate:
        """Add rows after the last row of a table.

        The table is the block of filled rows around `cells`.
        - The new rows go under the table's last filled row, starting in the table's first column.
        - On an empty tab, the new rows start at the top left of `cells`.

        Parameters
        ----------
        tab : :class:`SpreadsheetTab`
            The tab holding the table, from :attr:`Spreadsheet.tabs` or :meth:`Spreadsheet.find_tab`.
        rows : Sequence[Sequence[:class:`str` | :class:`int` | :class:`float` | :class:`bool`]]
            The rows to add, each a list of cell values.
            - A :class:`bool` is written as the value TRUE or FALSE. The cell shows no checkbox.
        cells : :class:`str`, optional
            Cells inside the table, in A1 notation without the tab's name, by default "A1".
        value_input : :class:`SheetsValueInputEnum`, optional
            How the spreadsheet reads the values, by default :attr:`SheetsValueInputEnum.user_entered`.

        Returns
        -------
        :class:`SpreadsheetUpdate`
            The range the new rows were written to, and the range of the table before the append.

        Raises
        ------
        :exc:`ValueError`
            If `tab` has no :attr:`SpreadsheetTab.spreadsheet_id`, eg. a tab built by hand.
        :exc:`HttpError`
            If gap didn't create the spreadsheet and `SCOPES` is `drive.file`. See :class:`SheetsService` to widen the scope.
        :exc:`HttpError`
            If `cells` isn't valid A1 notation, or the spreadsheet no longer has the tab.

        """
        body: ValueRangeTyped = {"values": [list(row) for row in rows]}
        request: HttpRequest = (
            self.service.spreadsheets()
            .values()
            .append(spreadsheetId=self._spreadsheet_id(tab), range=tab.a1(cells), valueInputOption=value_input.value, body=body)
        )
        return SpreadsheetUpdate(**request.execute())

    def clear_format(self, tab: SpreadsheetTab, cells: str) -> SpreadsheetTab:
        """Reset the format of a range of cells to the spreadsheet's default, borders included.

        - The values stay.
        - Checkboxes and dropdowns stay. :meth:`clear_validation` removes them.
        - Banding from :meth:`add_banding` and highlights from :meth:`add_highlight` stay.

        Parameters
        ----------
        tab : :class:`SpreadsheetTab`
            The tab to change, from :attr:`Spreadsheet.tabs` or :meth:`Spreadsheet.find_tab`.
        cells : :class:`str`
            The cells to reset, in A1 notation without the tab's name, eg. "A2:E".
            - "" resets the whole tab.

        Returns
        -------
        :class:`SpreadsheetTab`
            The tab after the change. Keep it for the next call.

        Raises
        ------
        :exc:`ValueError`
            If `cells` isn't A1 notation without the tab's name, eg. "Tools!A1" or "A:3".
        :exc:`ValueError`
            If `tab` has no :attr:`SpreadsheetTab.spreadsheet_id`, eg. a tab built by hand.
        :exc:`HttpError`
            If gap didn't create the spreadsheet and `SCOPES` is `drive.file`. See :class:`SheetsService` to widen the scope.
        :exc:`HttpError`
            If the spreadsheet no longer has the tab.
        :exc:`ValueError`
            If the API response leaves out the tab. A successful call never sends that response.

        """
        grid: GridRangeTyped = tab.grid_range(cells=cells)
        # With no format given, the whole `userEnteredFormat` in `fields` clears the format.
        res: BatchUpdateSpreadsheetResponseTyped = self._batch_update(
            spreadsheet_id=self._spreadsheet_id(tab),
            requests=[{"repeatCell": {"range": grid, "cell": {}, "fields": "userEnteredFormat"}}],
        )
        return self._updated_tab(res=res, tab=tab)

    def clear_validation(self, tab: SpreadsheetTab, cells: str) -> SpreadsheetTab:
        """Remove the checkboxes, dropdowns and other data validation from a range of cells.

        - The values stay. A cell that showed a checkbox shows its value, TRUE or FALSE.
        - The format stays. :meth:`clear_format` resets it.

        Parameters
        ----------
        tab : :class:`SpreadsheetTab`
            The tab to change, from :attr:`Spreadsheet.tabs` or :meth:`Spreadsheet.find_tab`.
        cells : :class:`str`
            The cells to clear, in A1 notation without the tab's name, eg. "D2:D".
            - "" clears the whole tab.

        Returns
        -------
        :class:`SpreadsheetTab`
            The tab after the change. Keep it for the next call.

        Raises
        ------
        :exc:`ValueError`
            If `cells` isn't A1 notation without the tab's name, eg. "Tools!A1" or "A:3".
        :exc:`ValueError`
            If `tab` has no :attr:`SpreadsheetTab.spreadsheet_id`, eg. a tab built by hand.
        :exc:`HttpError`
            If gap didn't create the spreadsheet and `SCOPES` is `drive.file`. See :class:`SheetsService` to widen the scope.
        :exc:`HttpError`
            If the spreadsheet no longer has the tab.
        :exc:`ValueError`
            If the API response leaves out the tab. A successful call never sends that response.

        """
        grid: GridRangeTyped = tab.grid_range(cells=cells)
        # A data validation with no rule clears the checkboxes and dropdowns.
        res: BatchUpdateSpreadsheetResponseTyped = self._batch_update(
            spreadsheet_id=self._spreadsheet_id(tab),
            requests=[{"setDataValidation": {"range": grid}}],
        )
        return self._updated_tab(res=res, tab=tab)

    def clear_values(self, tab: SpreadsheetTab, cells: str) -> SpreadsheetUpdate:
        """Clear the values of cells on a tab. The cells keep their format.

        Parameters
        ----------
        tab : :class:`SpreadsheetTab`
            The tab to clear, from :attr:`Spreadsheet.tabs` or :meth:`Spreadsheet.find_tab`.
        cells : :class:`str`
            The cells to clear, in A1 notation without the tab's name, eg. "A2:C".

        Returns
        -------
        :class:`SpreadsheetUpdate`
            The range that was cleared, in :attr:`SpreadsheetUpdate.cleared_range`.

        Raises
        ------
        :exc:`ValueError`
            If `tab` has no :attr:`SpreadsheetTab.spreadsheet_id`, eg. a tab built by hand.
        :exc:`HttpError`
            If gap didn't create the spreadsheet and `SCOPES` is `drive.file`. See :class:`SheetsService` to widen the scope.
        :exc:`HttpError`
            If `cells` isn't valid A1 notation, or the spreadsheet no longer has the tab.

        """
        request: HttpRequest = (
            self.service.spreadsheets().values().clear(spreadsheetId=self._spreadsheet_id(tab), range=tab.a1(cells), body={})
        )
        return SpreadsheetUpdate(**request.execute())

    def create_spreadsheet(self, title: str, tab_titles: Union[list[str], None] = None) -> Spreadsheet:
        """Create a spreadsheet in the root of the account's Google Drive.

        Parameters
        ----------
        title : :class:`str`
            The title of the spreadsheet.
        tab_titles : list[:class:`str`] | None, optional
            The names of the tabs to create, in order, by default None.
            - None creates the API's one default tab, named "Sheet1" in English.

        Returns
        -------
        :class:`Spreadsheet`
            The new spreadsheet, with its ID, URL and tabs.

        Raises
        ------
        :exc:`HttpError`
            If two entries of `tab_titles` are the same name.

        """
        body: SpreadsheetTyped = {"properties": {"title": title}}
        if tab_titles is not None:
            body["sheets"] = [{"properties": {"title": tab_title}} for tab_title in tab_titles]

        request: HttpRequest = self.service.spreadsheets().create(body=body)
        return Spreadsheet(**request.execute())

    def delete_rows(
        self,
        tab: SpreadsheetTab,
        start: Union[int, None] = None,
        count: int = 1,
        numbers: Union[Sequence[int], None] = None,
    ) -> SpreadsheetTab:
        """Delete rows from a tab, `count` of them from `start` down. Everything below moves up.

        Pass `numbers` instead to delete a list of scattered rows in one request.

        Formulas follow the rows that moved, eg. "=SUM(C2:C5)" becomes "=SUM(C2:C4)" when row 3 is deleted.

        Parameters
        ----------
        tab : :class:`SpreadsheetTab`
            The tab to delete rows from, from :attr:`Spreadsheet.tabs` or :meth:`Spreadsheet.find_tab`.
        start : :class:`int` | None, optional
            The sheet row number to start deleting at, 1 for the top of the tab, by default None.
            - :meth:`SpreadsheetValues.find_row` returns this number.
        count : :class:`int`, optional
            The number of rows to delete from `start`, by default 1.
        numbers : Sequence[:class:`int`] | None, optional
            Sheet row numbers to delete in one request, in any order, eg. `[9, 3, 7]`, by default None.
            - Every number refers to the tab as it was before the call, eg. all numbers from one :meth:`get_values` read.
            - A number given twice is deleted once.
            - An empty list deletes nothing and sends no request.

        Returns
        -------
        :class:`SpreadsheetTab`
            The tab after the change, or `tab` itself when `numbers` is empty.

        Raises
        ------
        :exc:`ValueError`
            If neither `start` nor `numbers` is given.
        :exc:`ValueError`
            If both `start` and `numbers` are given.
        :exc:`ValueError`
            If `start`, or one of `numbers`, is below 1.
        :exc:`ValueError`
            If `count` is below 1.
        :exc:`ValueError`
            If `tab` has no :attr:`SpreadsheetTab.spreadsheet_id`, eg. a tab built by hand.
        :exc:`HttpError`
            If gap didn't create the spreadsheet and `SCOPES` is `drive.file`. See :class:`SheetsService` to widen the scope.
        :exc:`HttpError`
            If the spreadsheet no longer has the tab.
        :exc:`ValueError`
            If the API response leaves out the tab. A successful call never sends that response.

        """
        if start is None and numbers is None:
            raise ValueError("Pass `start` for a block of rows, or `numbers` for sheet row numbers.")
        if start is not None and numbers is not None:
            raise ValueError(f"Pass either `start` or `numbers`. | Start: {start} | Numbers: {numbers}")
        if start is not None and start < 1:
            raise ValueError(f"`start` must be 1 or more, the sheet row number of the top row. | Value: {start}")
        if numbers is not None and len(numbers) == 0:
            return tab
        if numbers is not None and min(numbers) < 1:
            raise ValueError(f"Every one of `numbers` must be 1 or more. | Value: {numbers}")
        if count < 1:
            raise ValueError(f"`count` must be 1 or more. | Value: {count}")

        # Each block is (first sheet row, number of rows). The bottom block goes first, so the numbers above it stay put.
        blocks: list[tuple[int, int]] = [(start, count)] if start is not None else []
        if numbers is not None:
            blocks = [(row, 1) for row in sorted(set(numbers), reverse=True)]

        # The API counts rows from 0 and leaves out the end row, eg. sheet rows 5 and 6 are 4 up to 6.
        requests: list[SheetsRequestTyped] = [
            {
                "deleteDimension": {
                    "range": {"sheetId": tab.sheet_id, "dimension": "ROWS", "startIndex": first - 1, "endIndex": first - 1 + size},
                },
            }
            for first, size in blocks
        ]
        res: BatchUpdateSpreadsheetResponseTyped = self._batch_update(spreadsheet_id=self._spreadsheet_id(tab), requests=requests)
        return self._updated_tab(res=res, tab=tab)

    def delete_tab(self, tab: SpreadsheetTab) -> Spreadsheet:
        """Delete a tab and everything on it.

        Parameters
        ----------
        tab : :class:`SpreadsheetTab`
            The tab to delete, from :attr:`Spreadsheet.tabs` or :meth:`Spreadsheet.find_tab`.

        Returns
        -------
        :class:`Spreadsheet`
            The spreadsheet after the change, without the deleted tab.

        Raises
        ------
        :exc:`ValueError`
            If `tab` has no :attr:`SpreadsheetTab.spreadsheet_id`, eg. a tab built by hand.
        :exc:`HttpError`
            If gap didn't create the spreadsheet and `SCOPES` is `drive.file`. See :class:`SheetsService` to widen the scope.
        :exc:`HttpError`
            If the spreadsheet no longer has the tab.
        :exc:`HttpError`
            If the spreadsheet has no other tab. The API refuses to delete a spreadsheet's last tab.

        """
        res: BatchUpdateSpreadsheetResponseTyped = self._batch_update(
            spreadsheet_id=self._spreadsheet_id(tab),
            requests=[{"deleteSheet": {"sheetId": tab.sheet_id}}],
        )
        return Spreadsheet(**res["updatedSpreadsheet"])

    def fit_columns(self, tab: SpreadsheetTab) -> SpreadsheetTab:
        """Fit the width of every column on a tab to its content.

        Parameters
        ----------
        tab : :class:`SpreadsheetTab`
            The tab to resize, from :attr:`Spreadsheet.tabs` or :meth:`Spreadsheet.find_tab`.

        Returns
        -------
        :class:`SpreadsheetTab`
            The tab after the change. Keep it for the next call.

        Raises
        ------
        :exc:`ValueError`
            If `tab` has no :attr:`SpreadsheetTab.spreadsheet_id`, eg. a tab built by hand.
        :exc:`HttpError`
            If gap didn't create the spreadsheet and `SCOPES` is `drive.file`. See :class:`SheetsService` to widen the scope.
        :exc:`HttpError`
            If the spreadsheet no longer has the tab.
        :exc:`ValueError`
            If the API response leaves out the tab. A successful call never sends that response.

        """
        # No `endIndex` means the resize runs to the last column of the tab.
        res: BatchUpdateSpreadsheetResponseTyped = self._batch_update(
            spreadsheet_id=self._spreadsheet_id(tab),
            requests=[{"autoResizeDimensions": {"dimensions": {"sheetId": tab.sheet_id, "dimension": "COLUMNS", "startIndex": 0}}}],
        )
        return self._updated_tab(res=res, tab=tab)

    def format_cells(
        self,
        tab: SpreadsheetTab,
        cells: str = "",
        *,
        bold: Union[bool, None] = None,
        italic: Union[bool, None] = None,
        underline: Union[bool, None] = None,
        strikethrough: Union[bool, None] = None,
        font: Union[str, None] = None,
        font_size: Union[int, None] = None,
        text_color: Union[str, None] = None,
        fill_color: Union[str, None] = None,
        align: Union[SheetsAlignEnum, None] = None,
        vertical_align: Union[SheetsVerticalAlignEnum, None] = None,
        wrap: Union[SheetsWrapEnum, None] = None,
        number_format: Union[SheetsNumberFormatEnum, None] = None,
        pattern: Union[str, None] = None,
    ) -> SpreadsheetTab:
        """Format the text, colours, alignment and number display of a range of cells.

        Only the settings passed change. The rest of each cell's format stays, eg. a currency format stays after `bold=True`.
        - None, the default for each setting, leaves that setting as it is.
        - False turns a setting off, eg. `bold=False`.
        - With no setting passed, the call sends no request and returns `tab`.

        Parameters
        ----------
        tab : :class:`SpreadsheetTab`
            The tab to format, from :attr:`Spreadsheet.tabs` or :meth:`Spreadsheet.find_tab`.
        cells : :class:`str`, optional
            The cells to format, in A1 notation without the tab's name, eg. "A2:C", by default "".
            - "" formats the whole tab.
            - Whole columns and rows work too, eg. "A:E" and "1:3".
            - :func:`column_ranges` gives the cells under each header.
        bold : :class:`bool` | None, optional
            If the text is bold or not, by default None.
        italic : :class:`bool` | None, optional
            If the text is italic or not, by default None.
        underline : :class:`bool` | None, optional
            If the text is underlined or not, by default None.
        strikethrough : :class:`bool` | None, optional
            If the text is struck through or not, by default None.
        font : :class:`str` | None, optional
            The name of the font, eg. "Roboto Mono", by default None.
        font_size : :class:`int` | None, optional
            The size of the text in points, eg. 12, by default None.
        text_color : :class:`str` | None, optional
            The colour of the text, as "#RGB" or "#RRGGBB", by default None.
        fill_color : :class:`str` | None, optional
            The background colour of the cells, as "#RGB" or "#RRGGBB", by default None.
        align : :class:`SheetsAlignEnum` | None, optional
            How the text lines up across the cell, by default None.
        vertical_align : :class:`SheetsVerticalAlignEnum` | None, optional
            How the text lines up from the top to the bottom of the cell, by default None.
        wrap : :class:`SheetsWrapEnum` | None, optional
            What the cell does with text longer than the cell is wide, by default None.
        number_format : :class:`SheetsNumberFormatEnum` | None, optional
            How the cell shows a number, eg. :attr:`SheetsNumberFormatEnum.currency`, by default None.
            - The new number format replaces the cell's earlier type and pattern, eg. a date pattern.
        pattern : :class:`str` | None, optional
            The pattern that shows the number, eg. `"$"#,##0.00` or `m/d/yyyy`, by default None.
            - Pass it with `number_format`.
            - None shows the default pattern of `number_format` for the spreadsheet's locale.

        Returns
        -------
        :class:`SpreadsheetTab`
            The refreshed `SpreadsheetTab`, or `tab` unchanged when no setting is passed.

        Raises
        ------
        :exc:`ValueError`
            If `pattern` is given without `number_format`.
        :exc:`ValueError`
            If `text_color` isn't "#RGB" or "#RRGGBB".
        :exc:`ValueError`
            If `fill_color` isn't "#RGB" or "#RRGGBB".
        :exc:`ValueError`
            If `cells` isn't A1 notation without the tab's name, eg. "Tools!A1" or "A:3".
        :exc:`ValueError`
            If `tab` has no :attr:`SpreadsheetTab.spreadsheet_id`, eg. a tab built by hand.
        :exc:`HttpError`
            If gap didn't create the spreadsheet and `SCOPES` is `drive.file`. See :class:`SheetsService` to widen the scope.
        :exc:`HttpError`
            If the spreadsheet no longer has the tab.
        :exc:`ValueError`
            If the API response leaves out the tab. A successful call never sends that response.

        """
        if pattern is not None and number_format is None:
            raise ValueError(f"`pattern` needs a `number_format` to go with it. | Pattern: {pattern}")

        text_format: TextFormatTyped = {}
        if bold is not None:
            text_format["bold"] = bold
        if italic is not None:
            text_format["italic"] = italic
        if underline is not None:
            text_format["underline"] = underline
        if strikethrough is not None:
            text_format["strikethrough"] = strikethrough
        if font is not None:
            text_format["fontFamily"] = font
        if font_size is not None:
            text_format["fontSize"] = font_size
        if text_color is not None:
            text_format["foregroundColorStyle"] = {"rgbColor": self._rgb_color(text_color)}

        cell_format: CellFormatTyped = {}
        if fill_color is not None:
            cell_format["backgroundColorStyle"] = {"rgbColor": self._rgb_color(fill_color)}
        if align is not None:
            cell_format["horizontalAlignment"] = align.value
        if vertical_align is not None:
            cell_format["verticalAlignment"] = vertical_align.value
        if wrap is not None:
            cell_format["wrapStrategy"] = wrap.value
        if number_format is not None:
            cell_format["numberFormat"] = {"type": number_format.value}
            if pattern is not None:
                cell_format["numberFormat"]["pattern"] = pattern
        grid: GridRangeTyped = tab.grid_range(cells=cells)

        # `fields` names each setting passed by its own path, eg. "userEnteredFormat.textFormat.bold".
        # A shorter path, eg. "userEnteredFormat.textFormat", would clear the italic and font this call leaves out.
        # The number format goes in whole, so an earlier pattern doesn't outlive a new type.
        fields: list[str] = [f"userEnteredFormat.{key}" for key in cell_format]
        fields.extend([f"userEnteredFormat.textFormat.{key}" for key in text_format])
        if not fields:
            return tab

        if text_format:
            cell_format["textFormat"] = text_format
        res: BatchUpdateSpreadsheetResponseTyped = self._batch_update(
            spreadsheet_id=self._spreadsheet_id(tab),
            requests=[{"repeatCell": {"range": grid, "cell": {"userEnteredFormat": cell_format}, "fields": ",".join(fields)}}],
        )
        return self._updated_tab(res=res, tab=tab)

    def format_header(self, tab: SpreadsheetTab) -> SpreadsheetTab:
        """Bold the first row of a tab and freeze it. A frozen row stays in view while scrolling.

        Parameters
        ----------
        tab : :class:`SpreadsheetTab`
            The tab to format, from :attr:`Spreadsheet.tabs` or :meth:`Spreadsheet.find_tab`.

        Returns
        -------
        :class:`SpreadsheetTab`
            The tab after the change, with its frozen header row.

        Raises
        ------
        :exc:`ValueError`
            If `tab` has no :attr:`SpreadsheetTab.spreadsheet_id`, eg. a tab built by hand.
        :exc:`HttpError`
            If gap didn't create the spreadsheet and `SCOPES` is `drive.file`. See :class:`SheetsService` to widen the scope.
        :exc:`HttpError`
            If the spreadsheet no longer has the tab.
        :exc:`ValueError`
            If the API response leaves out the tab. A successful call never sends that response.

        """
        # `fields` limits each change to the one setting. The rest of the row's format and the tab's properties are left alone.
        requests: list[SheetsRequestTyped] = [
            {
                "repeatCell": {
                    "range": {"sheetId": tab.sheet_id, "startRowIndex": 0, "endRowIndex": 1},
                    "cell": {"userEnteredFormat": {"textFormat": {"bold": True}}},
                    "fields": "userEnteredFormat.textFormat.bold",
                },
            },
            {
                "updateSheetProperties": {
                    "properties": {"sheetId": tab.sheet_id, "gridProperties": {"frozenRowCount": 1}},
                    "fields": "gridProperties.frozenRowCount",
                },
            },
        ]
        res: BatchUpdateSpreadsheetResponseTyped = self._batch_update(spreadsheet_id=self._spreadsheet_id(tab), requests=requests)
        return self._updated_tab(res=res, tab=tab)

    def get_spreadsheet(self, spreadsheet_id: str) -> Spreadsheet:
        """Get the details of a spreadsheet: its title, URL and tabs.

        The values in the cells aren't included. See :meth:`get_values`.

        Parameters
        ----------
        spreadsheet_id : :class:`str`
            The ID of the spreadsheet. See :attr:`Spreadsheet.spreadsheet_id`.

        Returns
        -------
        :class:`Spreadsheet`
            The requested spreadsheet.

        Raises
        ------
        :exc:`HttpError`
            If no spreadsheet has that ID.
        :exc:`HttpError`
            If gap didn't create the spreadsheet and `SCOPES` is `drive.file`. See :class:`SheetsService` to widen the scope.

        """
        request: HttpRequest = self.service.spreadsheets().get(spreadsheetId=spreadsheet_id)
        return Spreadsheet(**request.execute())

    def get_values(
        self,
        tab: SpreadsheetTab,
        cells: str = "",
        value_render: SheetsValueRenderEnum = SheetsValueRenderEnum.unformatted,
    ) -> SpreadsheetValues:
        """Read the values of cells on a tab as rows.

        Parameters
        ----------
        tab : :class:`SpreadsheetTab`
            The tab to read, from :attr:`Spreadsheet.tabs` or :meth:`Spreadsheet.find_tab`.
        cells : :class:`str`, optional
            The cells to read, in A1 notation without the tab's name, eg. "A1:C10", by default "".
            - "" reads every filled row of the tab.
        value_render : :class:`SheetsValueRenderEnum`, optional
            How each value is read, by default :attr:`SheetsValueRenderEnum.unformatted`.
            - :attr:`SheetsValueRenderEnum.unformatted` reads a price as 60 and a checkbox as True, and a formula as its result.
            - :attr:`SheetsValueRenderEnum.formula` reads a formula as "=SUM(C2:C4)". Use it for rows you will write
              back with :meth:`update_values`, because a formula read as its result is written back as a plain number.

        Returns
        -------
        :class:`SpreadsheetValues`
            The rows of the range, each a list of cell values.

        Raises
        ------
        :exc:`ValueError`
            If `tab` has no :attr:`SpreadsheetTab.spreadsheet_id`, eg. a tab built by hand.
        :exc:`HttpError`
            If gap didn't create the spreadsheet and `SCOPES` is `drive.file`. See :class:`SheetsService` to widen the scope.
        :exc:`HttpError`
            If `cells` isn't valid A1 notation, or the spreadsheet no longer has the tab.

        """
        request: HttpRequest = (
            self.service.spreadsheets()
            .values()
            .get(
                spreadsheetId=self._spreadsheet_id(tab),
                range=tab.a1(cells),
                valueRenderOption=value_render.value,
                # Without this, an unformatted date reads as a day count, eg. 46001.
                dateTimeRenderOption="FORMATTED_STRING",
            )
        )
        return SpreadsheetValues(**request.execute())

    def insert_rows(
        self,
        tab: SpreadsheetTab,
        start: int,
        rows: Union[Sequence[Sequence[Union[str, int, float, bool]]], None] = None,
        count: int = 1,
        inherit_format: bool = True,
        value_input: SheetsValueInputEnum = SheetsValueInputEnum.user_entered,
    ) -> SpreadsheetTab:
        """Insert rows into a tab at a sheet row number, and write values into them. The rows below move down.

        Formulas follow the rows that moved, eg. "=SUM(C2:C5)" becomes "=SUM(C2:C6)" when a row is inserted at row 3.
        A formula's range only grows for rows inserted inside the range, eg. rows inserted at a "Total" row land below
        the range of its "=SUM(C2:C5)", and the formula still sums C2:C5.

        By default the new rows copy the format of the row above them, eg. its checkboxes and currency.
        - At row 1, the format comes from the row below.
        - Under a frozen row, eg. a header bolded by :meth:`format_header`, the format comes from the row below.
          The frozen row count comes from `tab` as it was read. After freezing rows another way, read the spreadsheet again.
        - An insert at the top of the tab grows the frozen area, eg. from 1 frozen row to 2.

        .. note::
            The new rows copy whatever format the neighbouring row has, eg. a bold "Total" row or a filled background,
            without its values. Pass `inherit_format=False` when that format doesn't fit.

        Parameters
        ----------
        tab : :class:`SpreadsheetTab`
            The tab to insert rows into, from :attr:`Spreadsheet.tabs` or :meth:`Spreadsheet.find_tab`.
        start : :class:`int`
            The sheet row number the first new row gets, 1 for the top of the tab.
            - The row at `start` and the rows below it move down.
        rows : Sequence[Sequence[:class:`str` | :class:`int` | :class:`float` | :class:`bool`]] | None, optional
            The values to write into the new rows, each a list of cell values starting in column A, by default None.
            - One new row is inserted for each entry.
            - `count` is ignored when `rows` is given.
            - None inserts `count` empty rows.
            - The values are written after the insert. If that write fails, its :exc:`HttpError` is raised and the new rows
              stay in the tab, empty. :meth:`update_values` can write them again.
        count : :class:`int`, optional
            The number of empty rows to insert, by default 1. It's only read when no values are given.
        inherit_format : :class:`bool`, optional
            If the new rows copy the format of a neighbouring row, by default True.
            - False gives plain rows, without the format, checkboxes or dropdowns of the rows around them.
        value_input : :class:`SheetsValueInputEnum`, optional
            How the spreadsheet reads the values of `rows`, by default :attr:`SheetsValueInputEnum.user_entered`.

        Returns
        -------
        :class:`SpreadsheetTab`
            The tab after the rows were inserted, eg. with more frozen rows after an insert at row 1.

        Raises
        ------
        :exc:`ValueError`
            If `start` is below 1.
        :exc:`ValueError`
            If `rows` is an empty list.
        :exc:`ValueError`
            If `rows` is None and `count` is below 1.
        :exc:`ValueError`
            If `tab` has no :attr:`SpreadsheetTab.spreadsheet_id`, eg. a tab built by hand.
        :exc:`HttpError`
            If gap didn't create the spreadsheet and `SCOPES` is `drive.file`. See :class:`SheetsService` to widen the scope.
        :exc:`HttpError`
            If the spreadsheet no longer has the tab.
        :exc:`ValueError`
            If the API response leaves out the tab. A successful call never sends that response.

        """
        if start < 1:
            raise ValueError(f"`start` must be 1 or more, the sheet row number of the top row. | Value: {start}")
        if rows is not None and len(rows) == 0:
            raise ValueError("`rows` must hold at least 1 row. Pass `rows=None` to insert empty rows.")
        if rows is None and count < 1:
            raise ValueError(f"`count` must be 1 or more. | Value: {count}")

        spreadsheet_id: str = self._spreadsheet_id(tab)
        row_count: int = len(rows) if rows is not None else count
        # The API counts rows from 0 and leaves out the end row, eg. 2 rows inserted at sheet row 5 are 4 up to 6.
        new_rows: GridRangeTyped = {"sheetId": tab.sheet_id, "startRowIndex": start - 1, "endRowIndex": start - 1 + row_count}
        # Row 1 has no row above it, and a frozen row above is usually a header. Both copy the row below instead.
        inherit_from_before: bool = start - 1 > tab.grid_properties.get("frozenRowCount", 0)
        requests: list[SheetsRequestTyped] = [
            {
                "insertDimension": {
                    "range": {"sheetId": tab.sheet_id, "dimension": "ROWS", "startIndex": start - 1, "endIndex": start - 1 + row_count},
                    "inheritFromBefore": inherit_from_before,
                },
            },
        ]
        if inherit_format is False:
            # With no format given, the whole `userEnteredFormat` in `fields` clears the format the new rows copied.
            requests.append({"repeatCell": {"range": new_rows, "cell": {}, "fields": "userEnteredFormat"}})
            # A data validation with no rule clears the copied checkboxes and dropdowns.
            requests.append({"setDataValidation": {"range": new_rows}})
        res: BatchUpdateSpreadsheetResponseTyped = self._batch_update(spreadsheet_id=spreadsheet_id, requests=requests)

        if rows is not None:
            self.update_values(tab=tab, rows=rows, cells=f"A{start}", value_input=value_input)
        return self._updated_tab(res=res, tab=tab)

    def merge_cells(self, tab: SpreadsheetTab, cells: str) -> SpreadsheetTab:
        """Merge a range of cells into one cell, eg. a title across the top of a table.

        The merged cell keeps the value of the top left cell. The values of the other cells are lost.

        Parameters
        ----------
        tab : :class:`SpreadsheetTab`
            The tab to change, from :attr:`Spreadsheet.tabs` or :meth:`Spreadsheet.find_tab`.
        cells : :class:`str`
            The cells to merge, in A1 notation without the tab's name, eg. "A1:E1".

        Returns
        -------
        :class:`SpreadsheetTab`
            The tab after the change. Keep it for the next call.

        Raises
        ------
        :exc:`ValueError`
            If `cells` isn't A1 notation without the tab's name, eg. "Tools!A1" or "A:3".
        :exc:`ValueError`
            If `tab` has no :attr:`SpreadsheetTab.spreadsheet_id`, eg. a tab built by hand.
        :exc:`HttpError`
            If gap didn't create the spreadsheet and `SCOPES` is `drive.file`. See :class:`SheetsService` to widen the scope.
        :exc:`HttpError`
            If the spreadsheet no longer has the tab.
        :exc:`HttpError`
            If the range overlaps only part of a merged cell.
        :exc:`HttpError`
            If the range holds frozen and unfrozen rows together.
        :exc:`HttpError`
            If the range holds frozen and unfrozen columns together.
        :exc:`ValueError`
            If the API response leaves out the tab. A successful call never sends that response.

        """
        grid: GridRangeTyped = tab.grid_range(cells=cells)
        res: BatchUpdateSpreadsheetResponseTyped = self._batch_update(
            spreadsheet_id=self._spreadsheet_id(tab),
            requests=[{"mergeCells": {"range": grid, "mergeType": "MERGE_ALL"}}],
        )
        return self._updated_tab(res=res, tab=tab)

    def rename_tab(self, tab: SpreadsheetTab, title: str) -> SpreadsheetTab:
        """Rename a tab.

        Use the returned tab for the calls after the rename. :meth:`get_values`, :meth:`update_values` and the other
        methods that read or write cells find a tab by its name.
        - The `tab` passed in keeps its earlier name, so a later call with it raises :exc:`HttpError`.

        Parameters
        ----------
        tab : :class:`SpreadsheetTab`
            The tab to rename, from :attr:`Spreadsheet.tabs` or :meth:`Spreadsheet.find_tab`.
        title : :class:`str`
            The new name of the tab.

        Returns
        -------
        :class:`SpreadsheetTab`
            The renamed tab, with the new name and the spreadsheet's ID.

        Raises
        ------
        :exc:`ValueError`
            If `tab` has no :attr:`SpreadsheetTab.spreadsheet_id`, eg. a tab built by hand.
        :exc:`HttpError`
            If gap didn't create the spreadsheet and `SCOPES` is `drive.file`. See :class:`SheetsService` to widen the scope.
        :exc:`HttpError`
            If the spreadsheet no longer has the tab.
        :exc:`HttpError`
            If another tab of the spreadsheet is already named `title`.
        :exc:`ValueError`
            If the API response leaves out the tab. A successful call never sends that response.

        """
        # `fields` limits the change to the name. The rest of the tab's properties are left alone.
        res: BatchUpdateSpreadsheetResponseTyped = self._batch_update(
            spreadsheet_id=self._spreadsheet_id(tab),
            requests=[{"updateSheetProperties": {"properties": {"sheetId": tab.sheet_id, "title": title}, "fields": "title"}}],
        )
        return self._updated_tab(res=res, tab=tab)

    def set_column_widths(self, tab: SpreadsheetTab, widths: Mapping[str, int]) -> SpreadsheetTab:
        """Set the width of columns on a tab in pixels, eg. `{"A": 222, "C:D": 80}`.

        A new tab's columns are 100 pixels wide. :meth:`fit_columns` fits the columns to their content instead.

        Parameters
        ----------
        tab : :class:`SpreadsheetTab`
            The tab to resize, from :attr:`Spreadsheet.tabs` or :meth:`Spreadsheet.find_tab`.
        widths : Mapping[:class:`str`, :class:`int`]
            The width in pixels for each column, keyed by the column's letters, eg. "A", or a run of columns, eg. "C:D".
            - An empty mapping changes no column and sends no request.

        Returns
        -------
        :class:`SpreadsheetTab`
            The refreshed `SpreadsheetTab`, or `tab` unchanged when `widths` is empty.

        Raises
        ------
        :exc:`ValueError`
            If a key of `widths` isn't a column's letters or a run of columns, eg. "A1".
        :exc:`ValueError`
            If a width is below 1.
        :exc:`ValueError`
            If `tab` has no :attr:`SpreadsheetTab.spreadsheet_id`, eg. a tab built by hand.
        :exc:`HttpError`
            If gap didn't create the spreadsheet and `SCOPES` is `drive.file`. See :class:`SheetsService` to widen the scope.
        :exc:`HttpError`
            If the spreadsheet no longer has the tab.
        :exc:`ValueError`
            If the API response leaves out the tab. A successful call never sends that response.

        """
        requests: list[SheetsRequestTyped] = []
        for columns, width in widths.items():
            if width < 1:
                raise ValueError(f"A width must be 1 pixel or more. | Columns: {columns} | Value: {width}")
            grid: GridRangeTyped = tab.grid_range(cells=columns)
            # Only whole columns, eg. "C" or "C:D", have column indexes and no row indexes.
            if "startColumnIndex" not in grid or "endColumnIndex" not in grid or "startRowIndex" in grid:
                raise ValueError(f'A key of `widths` must be a column\'s letters or a run of columns, eg. "A" or "C:D". | Value: {columns}')

            requests.append(
                {
                    "updateDimensionProperties": {
                        "range": {
                            "sheetId": tab.sheet_id,
                            "dimension": "COLUMNS",
                            "startIndex": grid["startColumnIndex"],
                            "endIndex": grid["endColumnIndex"],
                        },
                        "properties": {"pixelSize": width},
                        "fields": "pixelSize",
                    },
                }
            )

        if not requests:
            return tab

        res: BatchUpdateSpreadsheetResponseTyped = self._batch_update(spreadsheet_id=self._spreadsheet_id(tab), requests=requests)
        return self._updated_tab(res=res, tab=tab)

    def update_cell(
        self,
        tab: SpreadsheetTab,
        cell: str,
        value: Union[str, int, float, bool],  # noqa: PYI041 - Typed like a cell of `update_values()`.
        value_input: SheetsValueInputEnum = SheetsValueInputEnum.user_entered,
    ) -> SpreadsheetUpdate:
        """Overwrite a single cell on a tab.

        Find the cell's column with :meth:`SpreadsheetValues.column` and its row with :meth:`SpreadsheetValues.find_row`.

        Parameters
        ----------
        tab : :class:`SpreadsheetTab`
            The tab to write, from :attr:`Spreadsheet.tabs` or :meth:`Spreadsheet.find_tab`.
        cell : :class:`str`
            The cell to write, in A1 notation without the tab's name, eg. "D3".
        value : :class:`str` | :class:`int` | :class:`float` | :class:`bool`
            The value to write.
            - A :class:`bool` is written as the value TRUE or FALSE. A cell with a checkbox shows the checkbox ticked or cleared.
        value_input : :class:`SheetsValueInputEnum`, optional
            How the spreadsheet reads the value, by default :attr:`SheetsValueInputEnum.user_entered`.

        Returns
        -------
        :class:`SpreadsheetUpdate`
            The cell that was written, in :attr:`SpreadsheetUpdate.updated_range`.

        Raises
        ------
        :exc:`ValueError`
            If `tab` has no :attr:`SpreadsheetTab.spreadsheet_id`, eg. a tab built by hand.
        :exc:`HttpError`
            If gap didn't create the spreadsheet and `SCOPES` is `drive.file`. See :class:`SheetsService` to widen the scope.
        :exc:`HttpError`
            If `cell` isn't valid A1 notation.
        :exc:`HttpError`
            If the spreadsheet no longer has the tab.

        """
        return self.update_values(tab=tab, rows=[[value]], cells=cell, value_input=value_input)

    def update_cells(
        self,
        tab: SpreadsheetTab,
        cells: Mapping[str, Union[str, int, float, bool]],
        value_input: SheetsValueInputEnum = SheetsValueInputEnum.user_entered,
    ) -> list[SpreadsheetUpdate]:
        """Overwrite several cells on a tab in one request, eg. tick a column of checkboxes.

        Build each cell's A1 notation with :meth:`SpreadsheetValues.column` and :meth:`SpreadsheetValues.find_row`.

        Parameters
        ----------
        tab : :class:`SpreadsheetTab`
            The tab to write, from :attr:`Spreadsheet.tabs` or :meth:`Spreadsheet.find_tab`.
        cells : Mapping[:class:`str`, :class:`str` | :class:`int` | :class:`float` | :class:`bool`]
            The value for each cell, keyed by the cell in A1 notation without the tab's name, eg. `{"C2": True, "C5": True}`.
            - A :class:`bool` is written as the value TRUE or FALSE. A cell with a checkbox shows the checkbox ticked or cleared.
            - An empty mapping writes nothing and sends no request.
        value_input : :class:`SheetsValueInputEnum`, optional
            How the spreadsheet reads the values, by default :attr:`SheetsValueInputEnum.user_entered`.

        Returns
        -------
        list[:class:`SpreadsheetUpdate`]
            One result for each entry of `cells`, in the same order. An empty list when `cells` is empty.

        Raises
        ------
        :exc:`ValueError`
            If `tab` has no :attr:`SpreadsheetTab.spreadsheet_id`, eg. a tab built by hand.
        :exc:`HttpError`
            If gap didn't create the spreadsheet and `SCOPES` is `drive.file`. See :class:`SheetsService` to widen the scope.
        :exc:`HttpError`
            If a key of `cells` isn't valid A1 notation. Nothing is written then.
        :exc:`HttpError`
            If the spreadsheet no longer has the tab.

        """
        if not cells:
            return []

        body: BatchUpdateValuesRequestTyped = {
            "valueInputOption": value_input.value,
            "data": [{"range": tab.a1(cell), "values": [[value]]} for cell, value in cells.items()],
        }
        request: HttpRequest = self.service.spreadsheets().values().batchUpdate(spreadsheetId=self._spreadsheet_id(tab), body=body)
        res: BatchUpdateValuesResponseTyped = request.execute()
        return [SpreadsheetUpdate(**response) for response in res.get("responses", [])]

    def update_values(
        self,
        tab: SpreadsheetTab,
        rows: Sequence[Sequence[Union[str, int, float, bool]]],
        cells: str = "A1",
        value_input: SheetsValueInputEnum = SheetsValueInputEnum.user_entered,
    ) -> SpreadsheetUpdate:
        """Overwrite cells on a tab with rows, starting at the top left cell.

        Parameters
        ----------
        tab : :class:`SpreadsheetTab`
            The tab to write, from :attr:`Spreadsheet.tabs` or :meth:`Spreadsheet.find_tab`.
        rows : Sequence[Sequence[:class:`str` | :class:`int` | :class:`float` | :class:`bool`]]
            The rows to write, each a list of cell values.
            - A :class:`bool` is written as the value TRUE or FALSE. The cell shows no checkbox.
        cells : :class:`str`, optional
            Where to write, in A1 notation without the tab's name, by default "A1".
            - A single cell is where the first row starts, and the rows run right and down from it.
            - A range with an end cell, eg. "A1:C3", must have room for all the rows.
        value_input : :class:`SheetsValueInputEnum`, optional
            How the spreadsheet reads the values, by default :attr:`SheetsValueInputEnum.user_entered`.

        Returns
        -------
        :class:`SpreadsheetUpdate`
            The range the rows were written to, and how many rows and cells changed.

        Raises
        ------
        :exc:`ValueError`
            If `tab` has no :attr:`SpreadsheetTab.spreadsheet_id`, eg. a tab built by hand.
        :exc:`HttpError`
            If gap didn't create the spreadsheet and `SCOPES` is `drive.file`. See :class:`SheetsService` to widen the scope.
        :exc:`HttpError`
            If `cells` isn't valid A1 notation, or the spreadsheet no longer has the tab.
        :exc:`HttpError`
            If the rows reach past the end of the range in `cells`.

        """
        body: ValueRangeTyped = {"values": [list(row) for row in rows]}
        request: HttpRequest = (
            self.service.spreadsheets()
            .values()
            .update(spreadsheetId=self._spreadsheet_id(tab), range=tab.a1(cells), valueInputOption=value_input.value, body=body)
        )
        return SpreadsheetUpdate(**request.execute())
