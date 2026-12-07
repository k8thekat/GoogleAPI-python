# ruff: noqa
# pyright: reportUnusedImport=false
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

__title__ = "GAP - GoogleAPI-Python"
__author__ = "k8thekat"
__license__ = "GPL-3.0-or-later"
__version__ = "5.2.0"
__credits__ = "Google and related packages around their API."

from typing import Literal, NamedTuple

from . import _enums as enums
from . import _types as types
from . import modules as modules
from ._enums import *
from .modules import *
from .services import *


class VersionInfo(NamedTuple):
    Major: int
    Minor: int
    Revision: int
    releaseLevel: Literal["alpha", "beta", "pre-release", "release", "development"]


version_info: VersionInfo = VersionInfo(Major=5, Minor=2, Revision=0, releaseLevel="release")

del NamedTuple, Literal, VersionInfo
