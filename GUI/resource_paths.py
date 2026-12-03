# PIURando - Pump it up chart offline randomizer
# Copyright (C) 2026 RoHSalinas
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.
# See the GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program. If not, see:
# https://www.gnu.org/licenses/

from pathlib import Path
from PySide6.QtCore import QUrl

# This file is inside GUI/, so its parent is the GUI folder.
GUI_DIR = Path(__file__).resolve().parent
ASSET_DIR = GUI_DIR / "assets"


def asset_path(filename: str) -> Path:
    """Return the absolute path to a bundled GUI asset."""
    return ASSET_DIR / filename


def asset_url(filename: str) -> str:
    return asset_path(filename).resolve().as_posix()
