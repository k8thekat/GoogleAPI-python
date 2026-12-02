"""Developer driver for GAP. Gitignored and NOT shipped in the package.

Run things by hand without having to spin up a REPL:

    python local.py -local          # run local_test()
    python local.py -local -debug   # ... with DEBUG logging
    python local.py -info           # INFO logging
    python local.py --upgrade <pkg> # uv sync -n --upgrade-package <pkg>

Reads `.local.ini` for the token path and my Calendar IDs. Copy
`.local.ini.sample` over to it before the first run. Both this file and
`.local.ini` are gitignored.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import TYPE_CHECKING

from neko_devkit import Launcher, build_parser, run_launcher

from gap import CalendarColorEnum, CalendarService, EventsDraft, LocalTimeZoneEnum

if TYPE_CHECKING:
    from gap._types import EventsDraftTyped

LOGGER: logging.Logger = logging.getLogger()

# My gitignored dev config. Real Calendar IDs live in here, not in this file.
# Copy `.local.ini.sample` to `.local.ini` if you do not have one yet.
CONFIG_PATH: Path = Path(__file__).parent.joinpath(".local.ini")

# The Calendar I test against, as named in the ini's [GAP.Calendars] section.
DWEEB_FAMILY_NAME = "Dweeb Family"


def build_test_draft(calendar_id: str) -> EventsDraft:
    """Build the throwaway Event I use to smoke test `create_event`.

    Parameters
    -----------
    calendar_id: :class:`str`
        The Calendar to hang the Event off of — see `CalendarService.resolve_calendar()`.

    Returns
    --------
    :class:`EventsDraft`
        The unsent draft.

    """
    data: EventsDraftTyped = {
        "summary": "Kat - Google API Test Event",
        "location": "Seattle, Washington",
        "description": "The answer to everything is 42....",
        "start": {"dateTime": (datetime.now(tz=UTC) + timedelta(hours=4)).isoformat(), "timeZone": LocalTimeZoneEnum.PST},
        "end": {"dateTime": (datetime.now(tz=UTC) + timedelta(hours=5)).isoformat(), "timeZone": LocalTimeZoneEnum.PST},
        "reminders": {"useDefault": True},
        "colorId": CalendarColorEnum.bold_red,
    }
    return EventsDraft(calendar_id=calendar_id, data=data)


def local_test() -> None:
    """Scratch space — put whatever you are poking at right now in here."""
    calendar = CalendarService.from_ini(file=CONFIG_PATH)
    print(calendar.get_calendar_list())

    # ⚠ This writes a real Event to a real calendar. Uncomment deliberately.
    # event = calendar.create_event(event=build_test_draft(calendar_id=calendar.resolve_calendar(name=DWEEB_FAMILY_NAME)))
    # print(event)
    # calendar.delete_event(event=event)


if __name__ == "__main__":
    _parsed_args: Launcher = build_parser(description="GAP developer driver.").parse_known_args(namespace=Launcher())[0]
    run_launcher(_parsed_args, local=local_test)
