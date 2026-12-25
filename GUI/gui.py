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

from PySide6.QtCore import Qt, QSize, QTimer, QPropertyAnimation, QEasingCurve
from PySide6.QtWidgets import QLabel, QSizePolicy, QApplication, QListWidget, QListWidgetItem, QFormLayout, QSpinBox, QDialogButtonBox, QToolTip
from PySide6.QtWidgets import QMainWindow, QLabel, QFrame, QWidget, QGridLayout, QPushButton, QVBoxLayout, QHBoxLayout, QLineEdit, QComboBox, QCheckBox, QMessageBox, QProgressBar, QDialog, QGraphicsDropShadowEffect
from PySide6.QtGui import QPixmap, QColor
from PySide6.QtCore import Qt, QThread

from api.api_functions import RandomizerButton
from api.api_maincall import delete_cache, CacheWorker, get_charts_info_v2, load_json

from GUI.texts import cacheText, stylesheets, menuText, aboutText
from GUI.resource_paths import asset_path
from pathlib import Path

import os
import random
import shutil


class MainWindow(QMainWindow):

    def __init__(self):
        super().__init__()

        LOCAL_APP_DATA = Path(
            os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))

        APPCACHE_DIR = LOCAL_APP_DATA / "PIURando" / "appcache"
        SONGS_DIR = APPCACHE_DIR / "songcards"

        # =========================
        # Windows size
        # =========================
        self.resize(1280, 640)

        # =========================
        # Menu bar
        # =========================
        self.setWindowTitle("Pump it Up - Song Chart Randomizer")
        menubar = self.menuBar()
        fileMenu = menubar.addMenu("File")

        # =========================
        # Cache Sub Menu
        # =========================
        self.cache_flag = Path(SONGS_DIR / ".cache")
        self.json_dump = Path(APPCACHE_DIR / "dump_all_v2.json")

        self.token = Path(APPCACHE_DIR / "token.txt")

        cacheSubMenu = fileMenu.addMenu("Cache")
        cacheReloadCache = cacheSubMenu.addAction("Reload song cards cache")
        cacheDeleteCache = cacheSubMenu.addAction("Delete song cards cache")

        self.cacheProgressBar = QProgressBar()
        self.cacheProgressBar.setRange(0, 100)

        # =========================
        # User section
        # =========================

        userMenu = menubar.addMenu("User")
        APISubMenu = userMenu.addAction("API Key Configuration")
        rouletteMenu = userMenu.addAction("Roulette Settings")

        self.roulette_duration = 5000       # Total duration in milliseconds
        self.roulette_start_interval = 40   # Initial interval in milliseconds
        self.roulette_slowdown = 8          # Slowdown multiplier
        self.card_highlight_animations = []

        self.API_dialog = APITokenWindow(self)

        # =========================
        # Exit, Help and About section
        # =========================
        exitAction = fileMenu.addAction("Exit")

        helpMenu = menubar.addMenu("Help")
        aboutAction = helpMenu.addAction("About")

        # *************************
        # Menu Triggers
        # *************************
        exitAction.triggered.connect(self.close)
        aboutAction.triggered.connect(self.show_about)

        cacheReloadCache.triggered.connect(self.cacheReload_yes_no)
        cacheDeleteCache.triggered.connect(self.cacheDelete_yes_no)

        APISubMenu.triggered.connect(self.API_dialog.exec)

        rouletteMenu.triggered.connect(self.open_roulette_settings)
# ==========================================================================================================================================================
        # =========================
        # Central widget and main layout
        # =========================
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        main_layout = QGridLayout(central_widget)
        main_layout.setColumnStretch(0, 0.2)
        main_layout.setColumnStretch(1, 3)

        self.randomizer = RandomizerButton()

        # =========================
        # Song Card Art / Level section
        # =========================

        self.layout_songart = QGridLayout()

        self.layout_songart.setContentsMargins(10, 10, 10, 10)
        self.layout_songart.setSpacing(10)

        # Make both columns equal width
        self.layout_songart.setColumnStretch(0, 1)
        self.layout_songart.setColumnStretch(1, 1)

        self.song_images = []
        self.song_levels = []
        self.song_titles = []

        for i in range(6):

            image = ImageLabel()

            title = QLabel("")
            title.setAlignment(Qt.AlignCenter)
            title.setFixedHeight(50)
            title.setStyleSheet(stylesheets["defaultLevel"])

            level = QLabel("")
            level.setAlignment(Qt.AlignCenter)
            level.setFixedHeight(50)
            level.setStyleSheet(stylesheets["defaultLevel"])

            self.song_images.append(image)
            self.song_titles.append(title)
            self.song_levels.append(level)

        for i in range(6):

            row = i // 2
            col = i % 2

            self.layout_songart.addWidget(self.song_images[i], row * 2, col)

            layout_leveltitle = QHBoxLayout()
            layout_leveltitle.addWidget(self.song_levels[i], 1)
            layout_leveltitle.addWidget(self.song_titles[i], 3)

            self.layout_songart.addLayout(
                layout_leveltitle, row * 2 + 1, col)

        self.layout_songart.setColumnStretch(0, 1)
        self.layout_songart.setColumnStretch(1, 0)

        self.startupimage = str(asset_path("startup.png"))

        self.song_images[0].set_image(self.startupimage)
        self.song_images[0].show()

        self.song_levels[0].setText(
            "Choose your settings and press 'Randomize' to start!")
        self.song_levels[0].show()

        for i in range(1, 6):
            self.song_images[i].hide()
            self.song_levels[i].hide()
            self.song_titles[i].hide()

        self.song_titles[0].hide()

        # *************************
        # Song Card Art /Level Triggers
        # *************************

        self.randomizer.randomize_over.connect(
            self.randomizer.assign_chart_to_image)

        # self.randomizer.newcharts_ok.connect(self.update_song_cards)
        self.randomizer.newcharts_ok.connect(self.start_roulette)

# ==========================================================================================================================================================
        # =========================
        # Main settings: Mode, Levels
        # =========================
        layout_MainSettings = QVBoxLayout()
        layout_MainSettings.setAlignment(Qt.AlignTop)

        self.separator1 = QFrame()
        self.separator1.setFrameShape(QFrame.HLine)
        self.separator1.setFrameShadow(QFrame.Sunken)

        layout_MainH1 = QHBoxLayout()
        layout_MainH2 = QHBoxLayout()

        wg_mainsettingstitle = QLabel("Customize Settings")
        wg_mainsettingstitle.setFixedHeight(50)
        wg_mainsettingstitle.setStyleSheet(stylesheets["MainSettings"])
        wg_mainsettingstitle.setAlignment(Qt.AlignCenter)

        wg_modetext = QLabel("Step Type")
        wg_modetext.setAlignment(Qt.AlignLeft)

        self.wg_mode = QComboBox()
        self.wg_mode.setFixedWidth(200)
        self.wg_mode.addItems(["Single", "Double", "Co-Op"])

        self.wg_coop_text = QLabel("# Co-Op players")
        self.wg_coop_players = QComboBox()
        self.wg_coop_players.addItems(["any", "2", "3", "4", "5"])
        self.wg_coop_players.setEnabled(False)

        self.wg_leveltext = QLabel("Min Level")
        self.wg_level_from = QLineEdit(maxLength=2)
        self.wg_level_from.setFixedWidth(45)
        self.wg_checkbox_intervals = QCheckBox("Max Level")
        self.wg_checkbox_intervals.setToolTip(
            "If activated, chosen song(s) will not be higher than the selected level.")
        self.wg_level_to = QLineEdit(maxLength=2)
        self.wg_level_to.setFixedWidth(45)
        self.wg_level_to.setEnabled(False)

        self.wg_cardsperdrawtext = QLabel("Number of\nRandom Songs")
        self.wg_cardsperdrawtext.setAlignment(Qt.AlignRight)
        self.wg_cardsperdrawtext.setToolTip(
            "Determines how many songs charts will be given after a randomization.")

        self.wg_numberofcards = QComboBox()
        self.wg_numberofcards.addItems(["1", "2", "3", "4", "5", "6"])
        self.wg_numberofcards.setToolTip(
            "Determines how many songs charts will be given after a randomization.")

        layout_MainH1.addWidget(wg_modetext)
        layout_MainH1.addWidget(self.wg_mode)
        layout_MainH1.addWidget(self.wg_coop_text)
        layout_MainH1.addWidget(self.wg_coop_players)

        layout_MainH2.addWidget(self.wg_leveltext)
        layout_MainH2.addWidget(self.wg_level_from)
        layout_MainH2.addWidget(self.wg_checkbox_intervals)
        layout_MainH2.addWidget(self.wg_level_to)

        layout_MainH2.addWidget(self.wg_cardsperdrawtext)
        layout_MainH2.addWidget(self.wg_numberofcards)

        layout_MainSettings.addWidget(wg_mainsettingstitle)
        layout_MainSettings.addWidget(self.separator1)
        layout_MainSettings.addLayout(layout_MainH1)
        layout_MainSettings.addLayout(layout_MainH2)

        # *************************
        # Main Settings Triggers
        # *************************

        self.wg_checkbox_intervals.checkStateChanged.connect(
            lambda state: self.activate_maxlevel(
                state, self.wg_level_to))

        self.wg_mode.currentTextChanged.connect(self.activate_coop_players)

# ==========================================================================================================================================================
        # =========================
        # Sub settings: Song category, number of cards
        # =========================
        layout_SecSettingsV = QVBoxLayout()
        layout_SecSettingsH1 = QHBoxLayout()
        layout_SecSettingsH2 = QHBoxLayout()
        layout_SecSettingsH3 = QHBoxLayout()
        layout_SecSettingsExtra = QHBoxLayout()

        # layout_SecSettingsH1.setAlignment(Qt.AlignTop)

        self.wg_secsettingstitle = QLabel("Extra Filters")
        self.wg_secsettingstitle.setStyleSheet(stylesheets["SecSettings"])
        self.wg_secsettingstitle.setAlignment(Qt.AlignCenter)
        self.wg_secsettingstitle.setFixedHeight(35)

        self.wg_songtypestext = QLabel("Song Types")
        self.wg_songtypestext.setToolTip(
            "Activating this filter(s) will restrict the selected chart(s) to this specific channel(s)")
        self.wg_arcade_checkbox = QCheckBox("Arcade")
        self.wg_shortcut_checkbox = QCheckBox("Shorcut")
        self.wg_fullsong_checkbox = QCheckBox("Full Song")
        self.wg_remix_checkbox = QCheckBox("Remix")

        self.wg_cooptier_check = QCheckBox("Co-Op Tiers")
        self.wg_cooptier_list = QComboBox()
        self.wg_cooptier_check.setToolTip(
            "Filter Co-Op charts based on the 'ArcadeStat' difficulty tier list.")
        self.wg_cooptier_list.addItems(
            ["Bottom", "Low", "Lower-Mid", "Mid", "Upper-Mid", "High", "Top", "Unique"])
        self.wg_cooptier_list.setEnabled(False)

        self.wg_reset_button = QPushButton("Reset to default")
        self.wg_reset_button.clicked.connect(self.reset_defaults)

        self.wg_offlinemode_text = QLabel("Offline mode")
        self.wg_offlinemode_text.setStyleSheet("""
            QLabel {
                color: white;
                background-color: navyblue;
                font-weight: bold;
                border-radius:5px;
            }
            """)
        self.wg_offlinemode = QCheckBox()

        self.separator2 = QFrame()
        self.separator2.setFrameShape(QFrame.HLine)
        self.separator2.setFrameShadow(QFrame.Sunken)

        layout_SecSettingsH1.addWidget(self.wg_songtypestext)
        layout_SecSettingsH1.addWidget(self.wg_arcade_checkbox)
        layout_SecSettingsH1.addWidget(self.wg_shortcut_checkbox)
        layout_SecSettingsH1.addWidget(self.wg_fullsong_checkbox)
        layout_SecSettingsH1.addWidget(self.wg_remix_checkbox)

        layout_SecSettingsH2.addWidget(self.wg_cooptier_check)
        layout_SecSettingsH2.addWidget(self.wg_cooptier_list)
        layout_SecSettingsH2.setAlignment(Qt.AlignCenter)

        layout_SecSettingsH3.addWidget(self.wg_reset_button)
        layout_SecSettingsH3.addWidget(self.wg_offlinemode_text)
        layout_SecSettingsH3.addWidget(self.wg_offlinemode)
        layout_SecSettingsH3.setAlignment(Qt.AlignCenter)

        layout_SecSettingsV.addWidget(self.wg_secsettingstitle)
        layout_SecSettingsV.addWidget(self.separator2)
        layout_SecSettingsV.addLayout(layout_SecSettingsH1)
        layout_SecSettingsV.addLayout(layout_SecSettingsH2)
        layout_SecSettingsV.addLayout(layout_SecSettingsH3)

        # *************************
        # Sub Settings Triggers
        # *************************

        self.wg_offlinemode.toggled.connect(
            self.check_change_internet)

        self.wg_cooptier_check.checkStateChanged.connect(
            lambda state: self.activate_coop_tier(
                state, self.wg_cooptier_list))
# ==========================================================================================================================================================
        # =========================
        # Predefined Settings:
        # =========================
        # ComboBox with options:
        # =========================

        layout_pred_setting = QVBoxLayout()
        self.layout_pred_settingH1 = QHBoxLayout()
        self.layout_pred_settingH1.setAlignment(Qt.AlignCenter)

        self.wg_pred_settings_title = QLabel("Predefined Settings")
        self.wg_pred_settings_title.setStyleSheet(stylesheets["SecSettings"])
        self.wg_pred_settings_title.setAlignment(Qt.AlignCenter)
        self.wg_pred_settings_title.setFixedHeight(40)

        self.activate_predetermined_checkbox = QCheckBox()

        self.predetermined_settings_combobox = QComboBox()
        self.predetermined_settings_combobox.addItems([
            menuText["Settings1"],
            menuText["Settings2"],
            menuText["Settings3"],
            menuText["Settings4"],
            menuText["Settings5"],
            menuText["Settings6"]
        ])
        self.predetermined_settings_combobox.setEnabled(False)

        self.layout_pred_settingH1.addWidget(
            self.activate_predetermined_checkbox)
        self.layout_pred_settingH1.addWidget(
            self.predetermined_settings_combobox)

        layout_pred_setting.addWidget(self.wg_pred_settings_title)
        layout_pred_setting.addLayout(self.layout_pred_settingH1)

        # =========================
        # Predefined widgets:
        # =========================
        self.predefined_rows = []

        for i in range(6):
            self.layout_pf = QHBoxLayout()

            self.pf_row_active = QCheckBox()
            self.pf_row_active.setEnabled(False)

            self.pf_steptype_text = QLabel("Step Type")
            self.pf_steptype = QComboBox()
            self.pf_steptype.addItems(["Single", "Double"])
            self.pf_steptype.setEnabled(False)

            self.pf_minleveltext = QLabel("Min Level")
            self.pf_minlevel = QLineEdit(maxLength=2)
            self.pf_minlevel.setFixedWidth(45)
            self.pf_minlevel.setEnabled(False)

            self.pf_checkbox = QCheckBox("Max Level")
            self.pf_checkbox.setEnabled(False)

            self.pf_maxlevel = QLineEdit(maxLength=2)
            self.pf_maxlevel.setFixedWidth(45)
            self.pf_maxlevel.setEnabled(False)

            self.pf_checkbox.checkStateChanged.connect(
                lambda state, maxlevel=self.pf_maxlevel: self.activate_maxlevel(
                    state, maxlevel))

            self.layout_pf.addWidget(self.pf_row_active)
            self.layout_pf.addWidget(self.pf_steptype_text)
            self.layout_pf.addWidget(self.pf_steptype)
            self.layout_pf.addWidget(self.pf_minleveltext)
            self.layout_pf.addWidget(self.pf_minlevel)
            self.layout_pf.addWidget(self.pf_checkbox)
            self.layout_pf.addWidget(self.pf_maxlevel)

            self.predefined_rows.append({
                "active": self.pf_row_active,
                "steptype": self.pf_steptype,
                "layout": self.layout_pf,
                "min": self.pf_minlevel,
                "checkbox": self.pf_checkbox,
                "max": self.pf_maxlevel,
            })
        for i in range(6):
            layout_pred_setting.addLayout(self.predefined_rows[i]["layout"])

        # *************************
        # Predefined Settings Triggers
        # *************************

            self.activate_predetermined_checkbox.checkStateChanged.connect(
                self.activate_pred_settings)

            self.activate_predetermined_checkbox.checkStateChanged.connect(
                self.pred_menu_defaults)

            self.predetermined_settings_combobox.currentTextChanged.connect(
                self.pred_menu_defaults)

        # =========================
        # Extra Settings
        # =========================

        layout_ExtraSettings = QVBoxLayout()

        wg_extrasettingstitle = QLabel("Extra Settings")
        wg_extrasettingstitle.setFixedHeight(50)
        wg_extrasettingstitle.setStyleSheet(stylesheets["SecSettings"])
        wg_extrasettingstitle.setAlignment(Qt.AlignCenter)

        self.separator3 = QFrame()
        self.separator3.setFrameShape(QFrame.HLine)
        self.separator3.setFrameShadow(QFrame.Sunken)

        self.wg_rise_check = QCheckBox("Exclude 'Rise Mix'")
        self.wg_rise_check.setToolTip(
            "If activated, the randomizer won't include any songs from the 'Rise Mix' channel.")

        self.wg_roulette_check = QCheckBox("Roulette Animation")
        self.wg_roulette_check.setToolTip(
            "Song selection will be presented using a roulette animation.")

        self.wg_custom_song = QPushButton("Filter Specific Songs...")
        self.wg_custom_song.clicked.connect(self.open_filter_songs)

        ExtraHLayout = QHBoxLayout()
        ExtraHLayout.addWidget(self.wg_rise_check)
        ExtraHLayout.addWidget(self.wg_roulette_check)
        ExtraHLayout.addWidget(self.wg_custom_song)

        layout_ExtraSettings.addWidget(wg_extrasettingstitle)
        layout_ExtraSettings.addWidget(self.separator3)
        layout_ExtraSettings.addLayout(ExtraHLayout)


# ==========================================================================================================================================================
        # =========================
        # Randomize button execution
        # =========================
        layout_button = QHBoxLayout()
        # randomizer = RandomizerButton()

        wg_button = QPushButton("Randomize!")
        wg_button.setFixedHeight(80)
        wg_button.setStyleSheet(stylesheets["randomize"])

        bt_shadoweffect = QGraphicsDropShadowEffect(wg_button)
        bt_shadoweffect.setBlurRadius(15)
        bt_shadoweffect.setOffset(5, 5)
        bt_shadoweffect.setColor(QColor(0, 0, 0, 180))
        wg_button.setGraphicsEffect(bt_shadoweffect)

        layout_button.addWidget(wg_button)

        wg_button.clicked.connect(self.on_randomizer_event)

        self.randomizer.error_nominlvl.connect(lambda: QMessageBox.information(self,
                                                                               "Minimum level missing",
                                                                               "Please input a minimum song level for your search"))

        self.randomizer.error_minovermax.connect(lambda: QMessageBox.information(self,
                                                                                 "Max level too low",
                                                                                 "Your 'Max level' cannot be lower than your 'Min level'"))

        self.randomizer.error_nomaxlevel_whentrue.connect(lambda: QMessageBox.information(self,
                                                                                          "Maxium level missing",
                                                                                          "You have the 'Max Level' filter activated. Please input a maximum song level for your search"))

        self.randomizer.error_nolevel.connect(lambda: QMessageBox.information(self,
                                                                              "Chart not found",
                                                                              "No charts were found. Please try different value(s) and/or removing filters."))

        self.randomizer.error_nolevel_predefined.connect(lambda: QMessageBox.information(self,
                                                                                         "Chart not found",
                                                                                         "One or more charts were not found. Please try different value(s) and/or removing filters."))

        self.randomizer.error_notenoughcharts.connect(lambda requested, available: QMessageBox.information(self,
                                                                                                           "Not enough charts",
                                                                                                           f"While you asked for {requested} song cards, your filters give a total of {available} song cards.\n"
                                                                                                           "Please change your maximum number of song cards requested"))

        self.randomizer.error_notoken.connect(lambda: QMessageBox.information(self,
                                                                              "No token found",
                                                                              "An API token is required to download the songchart informations for song cards.\n"
                                                                              "This is necessary for randomization in Online mode.\n"
                                                                              "Please input your API token information in the User configuration"))

# ==========================================================================================================================================================
        # =========================
        # Add all layouts to Main Layout
        # =========================

        setting_layout = QVBoxLayout()
        setting_layout.addLayout(layout_MainSettings)
        setting_layout.addLayout(layout_SecSettingsV)
        setting_layout.addLayout(layout_pred_setting)
        setting_layout.addLayout(layout_ExtraSettings)

        setting_layout.addStretch()

        setting_layout.addLayout(layout_button)

        main_layout.addLayout(setting_layout, 0, 0)
        main_layout.addLayout(self.layout_songart, 0, 1)

        self.setLayout(main_layout)
        self.copy_json_tolocal()
        self.first_time_cache()

        self.catalog = self.build_song_catalog(self.json_dump)
        self.custom_song_selection = set()

# ==========================================================================================================================================================
# ==========================================================================================================================================================
# ==========================================================================================================================================================
# ==========================================================================================================================================================
# ==========================================================================================================================================================

    def copy_json_tolocal(self):
        LOCAL_APP_DATA = Path(
            os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local")
        )

        if not LOCAL_APP_DATA.exists():
            LOCAL_APP_DATA.mkdir()

        project_dir = Path(__file__).resolve().parent.parent

        COPY_DIR = project_dir / "api" / "dump_all_v2.json"
        PASTE_DIR = LOCAL_APP_DATA / "PIURando" / "appcache"

        PASTE_DIR.mkdir(parents=True, exist_ok=True)

        destination = PASTE_DIR / "dump_all_v2.json"

        if not COPY_DIR.is_file():
            raise FileNotFoundError(f"Bundled JSON file not found: {COPY_DIR}")

        if not destination.exists():
            shutil.copyfile(COPY_DIR, destination)

    def first_time_cache(self):

        LOCAL_APP_DATA = Path(
            os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local")
        )

        APPCACHE_DIR = LOCAL_APP_DATA / "PIURando" / "appcache"
        SONGS_DIR = APPCACHE_DIR / "songcards"

        APPCACHE_DIR.parent.mkdir(parents=True, exist_ok=True)
        SONGS_DIR.mkdir(parents=True, exist_ok=True)

        if self.cache_flag.exists():
            self.wg_offlinemode.setChecked(True)
            return

        if not self.cache_flag.exists():
            cache_answer = QMessageBox.question(
                self, "No Cache found", cacheText["FirstTime"])

        if cache_answer != QMessageBox.Yes:
            return

        else:

            api_flag = self.no_API_key_window()

            if not api_flag:
                QMessageBox.warning(
                    self,
                    "Connection failed",
                    "Could not access the remote server.\n\n"
                    "Please check your API key and try again."
                )
                return

            self.cache_gettingjson = QDialog(self)
            self.cache_gettingjson.setWindowTitle("Reloading songs cache")
            self.cache_gettingjson.setFixedSize(200, 75)

            layout_gettingjson = QVBoxLayout(self.cache_gettingjson)
            label = QLabel("Getting songs metadata...")
            label.setAlignment(Qt.AlignCenter)
            layout_gettingjson.addWidget(label)

            self.cache_gettingjson.show()
            self.cache_gettingjson.raise_()
            self.cache_gettingjson.activateWindow()

            for _ in range(3):
                QApplication.processEvents()
            self.cache_gettingjson.repaint()

            data = get_charts_info_v2(mix="phoenix2")

            self.cache_gettingjson.close()

            if data is None:
                QMessageBox.warning(
                    self,
                    "Connection failed",
                    "Could not access the remote server.\n\n"
                    "Please check your internet connection or API key and try again."
                )
                return

            jsondump_forsongcard = Path(APPCACHE_DIR / "dump_all_v2.json")

            # Keep references alive
            self.cache_dialog = CacheDialog(self)
            self.cache_thread = QThread()
            self.cache_worker = CacheWorker(jsondump_forsongcard)
            self.cache_worker.moveToThread(self.cache_thread)

            self.cache_thread.started.connect(self.cache_worker.run)

            self.cache_worker.progress.connect(
                self.cache_dialog.progress.setValue)
            self.cache_worker.status.connect(
                lambda current, total:
                self.cache_dialog.label.setText(
                    f"Downloaded {current} / {total} songs")
            )

            self.cache_worker.finished.connect(self.cache_dialog.accept)

            # Cleanup
            self.cache_worker.finished.connect(self.cache_thread.quit)

            self.cache_thread.finished.connect(self.cache_worker.deleteLater)
            self.cache_thread.finished.connect(self.cache_thread.deleteLater)

            # Start
            self.cache_thread.start()
            self.cache_dialog.exec()

            # Finish
            if self.cache_dialog.finished:
                self.wg_offlinemode.setChecked(True)
                self.cache_confirmation = QMessageBox.information(
                    self, "First Cache", "Song cards downloaded successfully!")

    def cacheReload_yes_no(self):

        LOCAL_APP_DATA = Path(
            os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local")
        )

        APPCACHE_DIR = LOCAL_APP_DATA / "PIURando" / "appcache"
        SONGS_DIR = APPCACHE_DIR / "songcards"

        APPCACHE_DIR.parent.mkdir(parents=True, exist_ok=True)
        SONGS_DIR.mkdir(parents=True, exist_ok=True)

        cache_answer = QMessageBox.question(
            self, "Reload Song Cards cache", cacheText["ReloadCache"])

        if cache_answer != QMessageBox.Yes:
            return

        if not self.token.exists():
            api_flag = self.no_API_key_window()

            if not api_flag:
                QMessageBox.warning(
                    self,
                    "Connection failed",
                    "Could not access the remote server.\n\n"
                    "Please check your API key and try again."
                )
                return

        self.cache_gettingjson = QDialog(self)
        self.cache_gettingjson.setWindowTitle("Reloading songs cards cache")
        self.cache_gettingjson.setFixedSize(300, 75)

        layout_gettingjson = QVBoxLayout(self.cache_gettingjson)
        label = QLabel("Getting charts metadata...")
        label.setAlignment(Qt.AlignCenter)
        layout_gettingjson.addWidget(label)

        self.cache_gettingjson.show()
        self.cache_gettingjson.raise_()
        self.cache_gettingjson.activateWindow()

        for _ in range(3):
            QApplication.processEvents()
        self.cache_gettingjson.repaint()

        data = get_charts_info_v2(mix="phoenix2")

        self.cache_gettingjson.close()

        if data is None:
            QMessageBox.warning(
                self,
                "Connection failed",
                "Could not access the remote server.\n\n"
                "Please check your internet connection and try again."
            )
            return

        print("Before json check")
        jsondump_forsongcard = Path(APPCACHE_DIR / "dump_all_v2.json")
        print("After json check")

        # Keep references alive
        self.cache_dialog = CacheDialog(self)
        self.cache_thread = QThread()
        self.cache_worker = CacheWorker(jsondump_forsongcard)
        self.cache_worker.moveToThread(self.cache_thread)

        self.cache_thread.started.connect(self.cache_worker.run)

        self.cache_worker.progress.connect(self.cache_dialog.progress.setValue)
        self.cache_worker.status.connect(
            lambda current, total:
            self.cache_dialog.label.setText(
                f"Downloaded {current} / {total} songs")
        )

        self.cache_worker.finished.connect(self.cache_dialog.accept)

        # Cleanup
        self.cache_worker.finished.connect(self.cache_thread.quit)

        self.cache_thread.finished.connect(self.cache_worker.deleteLater)
        self.cache_thread.finished.connect(self.cache_thread.deleteLater)

        # Start
        self.cache_thread.start()
        self.cache_dialog.exec()

        # Finish
        if self.cache_dialog.finished:
            self.wg_offlinemode.blockSignals(True)
            self.wg_offlinemode.setChecked(True)
            self.wg_offlinemode.blockSignals(False)
            self.rel_cache_confirmation = QMessageBox.information(
                self, "Reload Cache", "Song cards updated successfully!")

    def cacheDelete_yes_no(self):

        if QMessageBox.question(self, "Delete Song Cards cache", cacheText["DeleteCache"]) == QMessageBox.Yes:

            print("Deleting")
            delete_cache(self.API_dialog)
            print("Finish deleting")
            self.wg_offlinemode.blockSignals(True)
            self.wg_offlinemode.setChecked(False)
            self.wg_offlinemode.blockSignals(False)
            self.def_cache_confirmation = QMessageBox.information(
                self, "Delete Cache", "Song cards cache deleted successfully!")

        else:
            return

    def update_cacheProgressBar(self, value):
        self.cacheProgressBar.setValue(value)

    def activate_maxlevel(self, state, level_wg: QLineEdit):

        if state == Qt.Checked:
            level_wg.setEnabled(True)
        else:
            level_wg.setEnabled(False)
            level_wg.clear()

    def activate_coop_players(self):
        checkflag = self.wg_mode.currentText()
        if checkflag == "Co-Op":
            self.wg_coop_players.setEnabled(True)
            # self.wg_numberofcards.setEnabled(False)
            self.wg_level_from.clear()
            self.wg_level_from.setEnabled(False)
            self.wg_checkbox_intervals.setEnabled(False)
            self.wg_level_to.clear()
            self.wg_level_to.setEnabled(False)
            self.wg_arcade_checkbox.setEnabled(False)
            self.wg_shortcut_checkbox.setEnabled(False)
            self.wg_fullsong_checkbox.setEnabled(False)
            self.wg_remix_checkbox.setEnabled(False)

        else:
            self.wg_coop_players.setEnabled(False)
            # self.wg_numberofcards.setEnabled(True)
            self.wg_level_from.setEnabled(True)
            self.wg_level_to.setEnabled(True)
            self.wg_checkbox_intervals.setEnabled(True)
            self.wg_arcade_checkbox.setEnabled(True)
            self.wg_shortcut_checkbox.setEnabled(True)
            self.wg_fullsong_checkbox.setEnabled(True)
            self.wg_remix_checkbox.setEnabled(True)

    def activate_coop_tier(self, state, tier_box: QLineEdit):

        if state == Qt.Checked:
            tier_box.setEnabled(True)
        else:
            tier_box.setEnabled(False)

    def check_change_internet(self, checked):
        if checked:
            if self.cache_flag.exists():
                return

            self.online_cof = QMessageBox.information(
                self, "Internet Mode", cacheText["On_to_OfflineMode_nocache"])
            self.wg_offlinemode.blockSignals(True)
            self.wg_offlinemode.setChecked(False)
            self.wg_offlinemode.blockSignals(False)

        else:
            if self.cache_flag.exists():
                self.online_cof = QMessageBox.information(
                    self, "Internet Mode", cacheText["Off_to_OnlineMode_cache"])
            else:
                self.online_cof = QMessageBox.information(
                    self, "Internet Mode", cacheText["Off_to_OnlineMode_nocache"])

    def update_song_cards(self, charts):

        for image in self.song_images:
            image.hide()

        for level in self.song_levels:
            level.hide()

        for title in self.song_titles:
            title.hide()

        if len(charts) == 1:
            self.layout_songart.setColumnStretch(0, 1)
            self.layout_songart.setColumnStretch(1, 0)

            image = self.song_images[0]
            level = self.song_levels[0]
            title = self.song_titles[0]

            image.set_image(charts[0]["image"])
            level.setText(charts[0]["level"])
            title.setText(charts[0]["title"])

            self.set_level_style(level, charts[0]["level"])

            image.show()
            level.show()
            title.show()

            self.highlight_song_card(image)

        else:

            self.layout_songart.setColumnStretch(0, 1)
            self.layout_songart.setColumnStretch(1, 1)

            for i, chart in enumerate(charts):

                image = self.song_images[i]
                level = self.song_levels[i]
                title = self.song_titles[i]

                image.set_image(chart["image"])
                level.setText(chart["level"])
                title.setText(chart["title"])

                self.set_level_style(level, chart["level"])

                row = i // 2
                col = i % 2

                # self.layout_songart.addWidget(image, row * 2, col)
                # self.layout_songart.addWidget(level, row * 2 + 1, col)

                image.show()
                level.show()
                title.show()

                self.highlight_song_card(image)

    def set_level_style(self, label, level):

        if "D" in level:
            label.setStyleSheet(stylesheets["greenStyle"])

        elif "S" in level:
            label.setStyleSheet(stylesheets["redStyle"])

        elif "C" in level:
            label.setStyleSheet(stylesheets["coopStyle"])

        else:
            label.setStyleSheet(stylesheets["defaultLevel"])

    def no_API_key_window(self):
        self.API_dialog.exec()
        LOCAL_APP_DATA = Path(
            os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local")
        )
        APPCACHE_DIR = LOCAL_APP_DATA / "PIURando" / "appcache"

        token_path = Path(APPCACHE_DIR / "token.txt")

        if not token_path.exists():
            self.token_not_ok = QMessageBox.information(self,
                                                        "API Token",
                                                        "You haven't input a token. Cache download cannot proceed.")
            return None

        token = token_path.read_text(encoding="utf-8").strip()

        if not token:
            return None

        return token

    def reset_defaults(self):
        self.wg_mode.setCurrentIndex(0)
        self.wg_coop_players.setCurrentIndex(0)
        self.wg_level_from.clear()
        self.wg_level_to.clear()
        self.wg_numberofcards.setCurrentIndex(0)
        self.wg_arcade_checkbox.setChecked(False)
        self.wg_remix_checkbox.setChecked(False)
        self.wg_fullsong_checkbox.setChecked(False)
        self.wg_shortcut_checkbox.setChecked(False)
        self.wg_checkbox_intervals.setChecked(False)
        self.wg_cooptier_check.setChecked(False)
        self.wg_rise_check.setChecked(False)

    def deactivate_by_pred(self):
        self.wg_mode.setEnabled(False)
        self.wg_coop_players.setEnabled(False)
        self.wg_level_from.setEnabled(False)
        self.wg_level_to.setEnabled(False)
        self.wg_numberofcards.setEnabled(False)
        self.wg_arcade_checkbox.setEnabled(False)
        self.wg_remix_checkbox.setEnabled(False)
        self.wg_fullsong_checkbox.setEnabled(False)
        self.wg_shortcut_checkbox.setEnabled(False)
        self.wg_checkbox_intervals.setEnabled(False)
        self.wg_rise_check.setEnabled(False)

    def activate_by_pred(self):
        print("Activating shit")
        self.wg_mode.setEnabled(True)
        self.wg_coop_players.setEnabled(True)
        self.wg_level_from.setEnabled(True)
        self.wg_level_to.setEnabled(False)
        self.wg_numberofcards.setEnabled(True)
        self.wg_arcade_checkbox.setEnabled(True)
        self.wg_remix_checkbox.setEnabled(True)
        self.wg_fullsong_checkbox.setEnabled(True)
        self.wg_shortcut_checkbox.setEnabled(True)
        self.wg_checkbox_intervals.setEnabled(True)
        self.wg_rise_check.setEnabled(True)

        for row in self.predefined_rows:
            row["active"].setEnabled(False)
            row["active"].setChecked(False)
            row["steptype"].setEnabled(False)
            row["min"].setEnabled(False)
            row["max"].setEnabled(False)
            row["checkbox"].setEnabled(False)
            row["min"].setText("")
            row["max"].setText("")
            print("Desactivating row")

    def pred_menu_defaults(self):

        if not self.activate_predetermined_checkbox.isChecked():
            return

        checkflag = self.predetermined_settings_combobox.currentText()

        if checkflag == menuText["Settings1"]:
            for row in self.predefined_rows[2:]:
                row["active"].setEnabled(False)
                row["active"].setChecked(False)
                row["steptype"].setEnabled(False)
                row["min"].setEnabled(False)
                row["min"].setText("")
                row["max"].setEnabled(False)
                row["max"].setText("")
                row["checkbox"].setEnabled(False)
                row["checkbox"].setChecked(False)

            for row in self.predefined_rows[:2]:
                row["active"].setChecked(True)
                row["active"].setEnabled(False)

                row["steptype"].setEnabled(True)
                row["min"].setEnabled(True)
                row["checkbox"].setEnabled(True)

            self.predefined_rows[0]["steptype"].setCurrentIndex(0)
            self.predefined_rows[0]["min"].setText("17")

            self.predefined_rows[1]["steptype"].setCurrentIndex(1)
            self.predefined_rows[1]["min"].setText("17")

        if checkflag == menuText["Settings2"]:

            for row in self.predefined_rows[3:]:
                row["active"].setEnabled(False)
                row["active"].setChecked(False)
                row["steptype"].setEnabled(False)
                row["min"].setEnabled(False)
                row["min"].setText("")
                row["max"].setEnabled(False)
                row["max"].setText("")
                row["checkbox"].setEnabled(False)
                row["checkbox"].setChecked(False)

            for row in self.predefined_rows[:3]:
                row["active"].setChecked(True)
                row["active"].setEnabled(False)

                row["steptype"].setEnabled(True)
                row["min"].setEnabled(True)
                row["checkbox"].setEnabled(True)

            self.predefined_rows[0]["steptype"].setCurrentIndex(0)
            self.predefined_rows[0]["min"].setText("20")

            self.predefined_rows[1]["steptype"].setCurrentIndex(1)
            self.predefined_rows[1]["min"].setText("21")

            self.predefined_rows[2]["steptype"].setCurrentIndex(1)
            self.predefined_rows[2]["min"].setText("22")

        if checkflag == menuText["Settings3"]:
            for row in self.predefined_rows[5:]:
                row["active"].setEnabled(False)
                row["active"].setChecked(False)
                row["steptype"].setEnabled(False)
                row["min"].setEnabled(False)
                row["min"].setText("")
                row["max"].setEnabled(False)
                row["max"].setText("")
                row["checkbox"].setEnabled(False)
                row["checkbox"].setChecked(False)

            for row in self.predefined_rows[:5]:
                row["active"].setChecked(True)
                row["active"].setEnabled(False)

                row["steptype"].setEnabled(True)
                row["min"].setEnabled(True)
                row["checkbox"].setEnabled(True)

            self.predefined_rows[0]["steptype"].setCurrentIndex(0)
            self.predefined_rows[0]["min"].setText("22")

            self.predefined_rows[1]["steptype"].setCurrentIndex(1)
            self.predefined_rows[1]["min"].setText("22")

            self.predefined_rows[2]["steptype"].setCurrentIndex(0)
            self.predefined_rows[2]["min"].setText("23")

            self.predefined_rows[3]["steptype"].setCurrentIndex(1)
            self.predefined_rows[3]["min"].setText("24")

            self.predefined_rows[4]["steptype"].setCurrentIndex(1)
            self.predefined_rows[4]["min"].setText("25")

        if checkflag == menuText["Settings4"]:
            for row in self.predefined_rows[3:]:
                row["active"].setEnabled(False)
                row["active"].setChecked(False)
                row["steptype"].setEnabled(False)
                row["min"].setEnabled(False)
                row["min"].setText("")
                row["max"].setEnabled(False)
                row["max"].setText("")
                row["checkbox"].setEnabled(False)
                row["checkbox"].setChecked(False)

            for row in self.predefined_rows[:3]:
                row["active"].setChecked(True)
                row["active"].setEnabled(False)

                row["steptype"].setEnabled(True)
                row["min"].setEnabled(True)
                row["checkbox"].setEnabled(True)

            self.predefined_rows[0]["steptype"].setCurrentIndex(0)
            self.predefined_rows[0]["min"].setText("19")

            self.predefined_rows[1]["steptype"].setCurrentIndex(0)
            self.predefined_rows[1]["min"].setText("18")

            self.predefined_rows[2]["steptype"].setCurrentIndex(0)
            self.predefined_rows[2]["min"].setText("20")

        if checkflag == menuText["Settings5"]:
            for row in self.predefined_rows[5:]:
                row["active"].setEnabled(False)
                row["active"].setChecked(False)
                row["steptype"].setEnabled(False)
                row["min"].setEnabled(False)
                row["min"].setText("")
                row["max"].setEnabled(False)
                row["max"].setText("")
                row["checkbox"].setEnabled(False)
                row["checkbox"].setChecked(False)

            for row in self.predefined_rows[:5]:
                row["active"].setChecked(True)
                row["active"].setEnabled(False)

                row["steptype"].setEnabled(True)
                row["min"].setEnabled(True)
                row["checkbox"].setEnabled(True)

            self.predefined_rows[0]["steptype"].setCurrentIndex(0)
            self.predefined_rows[0]["min"].setText("17")

            self.predefined_rows[1]["steptype"].setCurrentIndex(1)
            self.predefined_rows[1]["min"].setText("18")

            self.predefined_rows[2]["steptype"].setCurrentIndex(0)
            self.predefined_rows[2]["min"].setText("19")

            self.predefined_rows[3]["steptype"].setCurrentIndex(1)
            self.predefined_rows[3]["min"].setText("19")

            self.predefined_rows[4]["steptype"].setCurrentIndex(1)
            self.predefined_rows[4]["min"].setText("20")

        if checkflag == menuText["Settings6"]:
            for row in self.predefined_rows:
                row["active"].setEnabled(True)
                row["active"].setChecked(True)
                row["steptype"].setEnabled(True)
                row["min"].setEnabled(True)
                row["max"].setEnabled(True)
                row["checkbox"].setEnabled(True)
                row["min"].setText("")
                row["max"].setText("")

    def activate_pred_settings(self):
        checkflag = self.activate_predetermined_checkbox.isChecked()
        if checkflag:
            self.predetermined_settings_combobox.setEnabled(True)
            self.deactivate_by_pred()
        else:
            self.predetermined_settings_combobox.setEnabled(False)
            self.activate_by_pred()

    def extract_current_pred_charts(self):
        mode_types = []

        for row in self.predefined_rows:

            if row["active"].isChecked():

                mode_types.append({
                    "steptype": row["steptype"].currentText(),
                    "min":      row["min"].text(),
                    "checkbox": row["checkbox"].isChecked(),
                    "max":      row["max"].text()}
                )
            else:
                print("Ignoring row...")

        print(mode_types)

        return mode_types

    def on_randomizer_event(self):

        if not self.activate_predetermined_checkbox.isChecked():
            self.randomizer.randomize_button(
                self.json_dump,
                self.wg_mode.currentText(),
                self.wg_level_from.text(),
                self.wg_level_to.text(),
                self.wg_numberofcards.currentText(
                ),
                {
                    "arcade": self.wg_arcade_checkbox.isChecked(),
                    "shortcut": self.wg_shortcut_checkbox.isChecked(),
                    "fullsong": self.wg_fullsong_checkbox.isChecked(),
                    "remix": self.wg_remix_checkbox.isChecked()
                },
                self.custom_song_selection,
                self.wg_coop_players.currentText(),
                self.wg_cooptier_list.currentText(),
                self.wg_cooptier_check.isChecked(),
                self.wg_checkbox_intervals.isChecked(),
                self.wg_rise_check.isChecked(),
                offlinemode=self.wg_offlinemode.isChecked(),

            )
            return

        else:

            info = self.extract_current_pred_charts()
            self.randomizer.randomize_button_predefined(
                self.json_dump,
                info,
                len(info),
                self.custom_song_selection,
                self.wg_rise_check.isChecked(),
                offlinemode=self.wg_offlinemode.isChecked()
            )

    def show_about(self):
        msg = QMessageBox(self)
        msg.setWindowTitle("About")
        msg.setTextFormat(Qt.TextFormat.RichText)
        msg.setText(aboutText)
        msg.setIconPixmap(QPixmap(str(asset_path("rhs.png"))).scaled(64, 64))
        msg.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextBrowserInteraction
        )
        msg.exec()

    def build_song_catalog(self, json_path):

        import json
        from pathlib import Path

        json_path = Path(json_path)

        with json_path.open("r", encoding="utf-8") as file:
            song_database = json.load(file)["data"]

        catalog = {}

        for chart in song_database:

            name = chart.get("songName")

            if not name:
                continue

            # Create song entry if it doesn't exist
            if name not in catalog:
                catalog[name] = {
                    "has_coop": False,
                    "coop_difficulties": set()
                }

            # Detect Co-Op charts
            if chart.get("type") == "CoOp":

                catalog[name]["has_coop"] = True

                difficulty = chart.get(
                    "difficulty", "").replace("CoOp", "Co-Op x ")

                if difficulty:
                    catalog[name]["coop_difficulties"].add(difficulty)

        # Convert difficulty sets into sorted lists
        for song in catalog.values():
            song["coop_difficulties"] = sorted(
                song["coop_difficulties"]
            )

        return dict(sorted(
            catalog.items(),
            key=lambda item: item[0].casefold()
        ))

    def open_filter_songs(self):

        dialog = SongSelector(
            catalog=self.catalog,
            selected_songs=self.custom_song_selection,
            parent=self
        )

        if dialog.exec() == QDialog.DialogCode.Accepted:

            self.custom_song_selection = dialog.get_selected_songs()

    def start_roulette(self, charts):

        if not self.wg_roulette_check.isChecked():
            self.update_song_cards(charts)
            return

        # Stop any previous animation
        if hasattr(self, "roulette_timer") and self.roulette_timer.isActive():
            self.roulette_timer.stop()

        self.roulette_charts = charts

        LOCAL_APP_DATA = Path(
            os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local")
        )

        SONGS_DIR = LOCAL_APP_DATA / "PIURando" / "appcache" / "songcards"

        # Collect available local images
        extensions = ("*.png", "*.jpg", "*.jpeg", "*.webp")

        self.roulette_pool = [
            path
            for ext in extensions
            for path in SONGS_DIR.glob(ext)
        ]

        # If there are no images, skip the animation
        if not self.roulette_pool:
            self.update_song_cards(charts)
            return

        # Check that there are enough image widgets
        if len(charts) > len(self.song_images):
            self.update_song_cards(charts)
            return

        self.roulette_steps = 50

        # Generate the animation intervals
        steps = self.roulette_steps

        # Higher values create a more dramatic slowdown
        weights = [
            (i / (steps - 1)) ** self.roulette_slowdown
            for i in range(steps)
        ]

        # Keep the first interval close to the user's chosen speed
        first_interval = min(
            self.roulette_start_interval,
            self.roulette_duration / (2 * steps)
        )

        remaining_time = self.roulette_duration - first_interval * steps
        total_weight = sum(weights)

        self.roulette_intervals = [
            round(first_interval + remaining_time * weight / total_weight)
            for weight in weights
        ]

        # Hide old information
        for image in self.song_images:
            image.hide()

        for level in self.song_levels:
            level.hide()

        for title in self.song_titles:
            title.hide()

        # Show the image slots that will participate
        if len(charts) == 1:
            self.layout_songart.setColumnStretch(0, 1)
            self.layout_songart.setColumnStretch(1, 0)
        else:
            self.layout_songart.setColumnStretch(0, 1)
            self.layout_songart.setColumnStretch(1, 1)

        self.roulette_images = self.song_images[:len(charts)]

        for image in self.roulette_images:
            image.show()

        # Start timer
        self.roulette_timer = QTimer(self)
        self.roulette_timer.timeout.connect(self.roulette_tick)
        self.roulette_timer.start(0)

    def roulette_tick(self):

        if not self.roulette_intervals:
            self.roulette_timer.stop()
            self.update_song_cards(self.roulette_charts)
            return

        # Change all visible image slots
        for image in self.roulette_images:
            random_image = random.choice(self.roulette_pool)
            image.set_image(random_image)

        # Get the next interval
        interval = self.roulette_intervals.pop(0)

        self.roulette_timer.start(interval)

    def open_roulette_settings(self):

        dialog = QDialog(self)
        dialog.setWindowTitle("Roulette Settings")
        dialog.setMinimumWidth(300)

        layout = QFormLayout(dialog)

        # Animation duration
        duration = QSpinBox()
        duration.setRange(500, 6000)
        duration.setSingleStep(200)
        duration.setSuffix(" ms")
        duration.setValue(self.roulette_duration)

        # Initial speed
        speed = QSpinBox()
        speed.setRange(20, 200)
        speed.setSingleStep(5)
        speed.setSuffix(" ms")
        speed.setValue(self.roulette_start_interval)

        # Slowdown multiplier
        slowdown = QSpinBox()
        slowdown.setRange(1, 10)
        slowdown.setValue(self.roulette_slowdown)

        layout.addRow("Duration:", duration)
        layout.addRow("Initial interval:", speed)
        layout.addRow("Slowdown ratio:", slowdown)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok |
            QDialogButtonBox.StandardButton.Cancel
        )

        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)

        layout.addRow(buttons)

        if dialog.exec() == QDialog.DialogCode.Accepted:

            self.roulette_duration = duration.value()
            self.roulette_start_interval = speed.value()
            self.roulette_slowdown = slowdown.value()

    def highlight_song_card(self, widget):
        effect = QGraphicsDropShadowEffect(widget)
        effect.setColor(QColor("#ffffff"))
        effect.setBlurRadius(65)
        effect.setOffset(0, 0)
        widget.setGraphicsEffect(effect)

        animation = QPropertyAnimation(effect, b"blurRadius", widget)
        animation.setDuration(1100)

        animation.setStartValue(0)
        animation.setKeyValueAt(0.20, 45)
        animation.setKeyValueAt(0.40, 65)
        animation.setKeyValueAt(0.65, 35)
        animation.setEndValue(0)

        animation.setEasingCurve(QEasingCurve.Type.OutCubic)

        self.card_highlight_animations.append(animation)
        animation.start()

# ==============================================================================================================================================
# ==============================================================================================================================================
# ==============================================================================================================================================
# ==============================================================================================================================================
# ==============================================================================================================================================


class APITokenWindow(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)

        LOCAL_APP_DATA = Path(
            os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
        APPCACHE_DIR = LOCAL_APP_DATA / "PIURando" / "appcache"

        main_layout_APIsettings = QVBoxLayout()

        layout_APIkey = QHBoxLayout()
        self.API_info = QLabel("API Key:")
        self.API_lineedit = QLineEdit()
        layout_APIkey.addWidget(self.API_info)
        layout_APIkey.addWidget(self.API_lineedit)

        API_info = QLabel("Please copy here the API token that you can find inside your user profile from PIU scores.\n"
                          "https://piuscores.arroweclip.se/Account -> API")

        self.token_path = Path(APPCACHE_DIR / "token.txt")

        layout_APIkey_buttons = QHBoxLayout()
        layout_APIkey_buttons.setAlignment(Qt.AlignRight)

        self.API_SaveButton = QPushButton("Save API key")
        self.API_Clear = QPushButton("Clear API key")
        self.API_Cancel = QPushButton("Close")

        layout_APIkey_buttons.addWidget(self.API_SaveButton)
        layout_APIkey_buttons.addWidget(self.API_Clear)
        layout_APIkey_buttons.addWidget(self.API_Cancel)

        main_layout_APIsettings.addLayout(layout_APIkey)
        main_layout_APIsettings.addWidget(API_info)
        main_layout_APIsettings.addLayout(layout_APIkey_buttons)

        self.setLayout(main_layout_APIsettings)

        self.setWindowTitle("API Settings")
        self.resize(500, 100)

        self.API_Cancel.clicked.connect(
            self.API_closewindow)

        self.API_Clear.clicked.connect(
            self.API_cleartext)

        self.API_SaveButton.clicked.connect(
            self.API_savetoken)

        self.update_token_state()

    def API_closewindow(self):
        self.close()

    def API_cleartext(self):
        self.token_path.unlink(missing_ok=True)
        self.API_lineedit.clear()
        self.update_token_state()

    def API_savetoken(self):
        token = self.API_lineedit.text()

        with open(self.token_path, "w", encoding="utf-8") as f:
            f.write(token)

        self.update_token_state()

        self.token_ok_message = QMessageBox.information(self,
                                                        "API Token",
                                                        "Token updated successfully")
        return self.token_path

    def update_token_state(self):
        if self.token_path.exists():
            token = self.token_path.read_text(encoding="utf-8").strip()

            if token:
                masked = f"{token[:4]}{'*' * (len(token) - 8)}{token[-4:]}"
                self.API_lineedit.setText(masked)
                self.API_lineedit.setEnabled(False)
                self.API_SaveButton.setEnabled(False)
                return

        self.API_lineedit.clear()
        self.API_lineedit.setEnabled(True)
        self.API_SaveButton.setEnabled(True)


class CacheDialog(QDialog):

    def __init__(self, parent=None):
        super().__init__(parent)

        self.setWindowTitle("Downloading Cache")
        self.label = QLabel("Downloading cache..")
        self.progress = QProgressBar()

        layout_cachedialog = QVBoxLayout(self)
        layout_cachedialog.addWidget(self.label)
        layout_cachedialog.addWidget(self.progress)


class ImageLabel(QLabel):

    def __init__(self, parent=None):
        super().__init__(parent)

        self.pixmap_original = QPixmap()

        self.setAlignment(Qt.AlignCenter)

        # Allow the layout to freely resize the label
        self.setMinimumSize(0, 0)
        self.setSizePolicy(
            QSizePolicy.Expanding,
            QSizePolicy.Expanding
        )

    def set_image(self, path):
        self.pixmap_original = QPixmap(str(path))
        self.update_image()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.update_image()

    def update_image(self):
        if self.pixmap_original.isNull():
            return

        scaled = self.pixmap_original.scaled(
            self.size(),
            Qt.KeepAspectRatio,
            Qt.SmoothTransformation
        )

        self.setPixmap(scaled)
        self.setAlignment(Qt.AlignCenter)

    def sizeHint(self):
        return QSize(0, 0)

    def minimumSizeHint(self):
        return QSize(0, 0)


class SongSelector(QDialog):

    def __init__(self, catalog, selected_songs=None, parent=None):

        super().__init__(parent)

        self.setWindowTitle("Custom Song Selection")
        self.resize(550, 650)

        self.catalog = catalog
        self.selected_songs = set(selected_songs or [])

        self.setup_ui()
        self.refresh_songs()

    def setup_ui(self):

        layout = QVBoxLayout(self)

        # Search
        layout.addWidget(QLabel("Manual Song Search"))

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText(
            "Type a song name (space/symbol sensitive)"
        )
        self.search_input.textChanged.connect(
            self.refresh_songs
        )
        layout.addWidget(self.search_input)

        # Co-Op filter
        self.coop_checkbox = QCheckBox(
            "Only show songs with Co-Op charts"
        )
        self.coop_checkbox.stateChanged.connect(
            self.refresh_songs
        )
        layout.addWidget(self.coop_checkbox)

        # Song list
        self.song_list = QListWidget()
        self.song_list.itemChanged.connect(
            self.update_counter
        )
        layout.addWidget(self.song_list)

        # Selection controls
        controls = QHBoxLayout()

        self.select_all_button = QPushButton("Select all")
        self.select_all_button.clicked.connect(
            self.select_all
        )

        self.clear_button = QPushButton("Clear selection")
        self.clear_button.clicked.connect(
            self.clear_visible
        )

        controls.addWidget(self.select_all_button)
        controls.addWidget(self.clear_button)

        layout.addLayout(controls)

        # Counter
        self.counter_label = QLabel()
        layout.addWidget(self.counter_label)

        # Dialog buttons
        buttons = QHBoxLayout()

        self.cancel_button = QPushButton("Cancel")
        self.cancel_button.clicked.connect(self.reject)

        self.apply_button = QPushButton("Apply")
        self.apply_button.clicked.connect(self.accept)

        buttons.addWidget(self.cancel_button)
        buttons.addWidget(self.apply_button)

        layout.addLayout(buttons)

    def refresh_songs(self):

        self.song_list.blockSignals(True)
        self.song_list.clear()

        search = self.search_input.text().strip().casefold()
        coop_only = self.coop_checkbox.isChecked()

        sorted_songs = sorted(
            self.catalog.items(),
            key=lambda item: item[0] not in self.selected_songs
        )

        for song_name, info in sorted_songs:

            # Search filter
            if search not in song_name.casefold():
                continue

            # Co-Op filter
            if coop_only and not info["has_coop"]:
                continue

            item = QListWidgetItem()

            # Display song name and Co-Op difficulties
            if coop_only and info["has_coop"]:
                difficulties = ", ".join(
                    info["coop_difficulties"]
                )
                item.setText(
                    f"[{difficulties}]\t{song_name}"
                )

            else:
                item.setText(song_name)

            # Store actual song name separately
            item.setData(
                Qt.ItemDataRole.UserRole,
                song_name
            )

            item.setFlags(
                item.flags()
                | Qt.ItemFlag.ItemIsUserCheckable
            )

            item.setCheckState(
                Qt.CheckState.Checked
                if song_name in self.selected_songs
                else Qt.CheckState.Unchecked
            )

            self.song_list.addItem(item)

        self.song_list.blockSignals(False)
        self.update_counter()

    def update_counter(self):

        for index in range(self.song_list.count()):

            item = self.song_list.item(index)

            song_name = item.data(
                Qt.ItemDataRole.UserRole
            )

            if item.checkState() == Qt.CheckState.Checked:
                self.selected_songs.add(song_name)
            else:
                self.selected_songs.discard(song_name)

        self.counter_label.setText(
            f"{len(self.selected_songs)} songs selected"
        )

    def select_all(self):

        for index in range(self.song_list.count()):

            self.song_list.item(index).setCheckState(
                Qt.CheckState.Checked
            )

    def clear_visible(self):

        for index in range(self.song_list.count()):

            self.song_list.item(index).setCheckState(
                Qt.CheckState.Unchecked
            )

    def get_selected_songs(self):

        return self.selected_songs.copy()
