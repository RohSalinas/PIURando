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

from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QFontDatabase, QIcon
from GUI.texts import stylesheets
from GUI.resource_paths import asset_path

from GUI import gui

ASSET_DIR = Path(__file__).resolve().parent / "GUI" / "assets"

app = QApplication()
app.setWindowIcon(QIcon(str(asset_path("icon_tr.ico"))))

app.setStyleSheet(stylesheets["toolTip"])

QFontDatabase.addApplicationFont(
    str(ASSET_DIR / "Oswald-VariableFont_wght.ttf")
)

window = gui.MainWindow()

window.showMaximized()

app.exec()


# In work:
# Save filtered songs
# Roulette doesnt work nice in online mode
# For some reason, sometimes, newest songs doesnt appear
