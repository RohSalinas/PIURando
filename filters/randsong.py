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

import random
from pathlib import Path

from filters.filtering import filter_bycategory, filter_bytype, filter_bylevel, filter_coop, filter_byrisemix, filter_bycustomsongs
from api.api_maincall import load_json


def randomize_chart(json_data, main_filters, sub_filters):
    """
    Main randomizer tool. Uses filter helpers to generate a final list from which a random song is then selected.

    Parameters
        json_data: Path
            Path to the current dump of the API with all chart information
        main_filters: dict
            Dictionary with the main filters selected from the user (Type of chart and levels)
        sub_filters: dict
            Dictionary with sub-filters selected from the user (Category of the chart)
    """

    json_file = load_json(json_data)

    if main_filters["type"] == "CoOp":
        filterC = filter_coop(
            json_file, main_filters["type"], main_filters["persons"], main_filters["tier"], main_filters["excluderise"], main_filters["custom_songs"], main_filters["tiercheck"],)

        if not filterC:
            return None, None

        filter_len = len(filterC)

        random_chart = random.choice(filterC)

        print(
            f"Song Selected: {random_chart["songName"]} || Level: {random_chart["difficulty"]} ")
        return random_chart, filter_len

    filter1 = filter_bytype(json_file, main_filters["type"])

    filter2 = filter_bylevel(
        filter1, main_filters["level"], main_filters["maxlevel"], main_filters["maxlevelflag"])

    filter3 = filter_bycategory(filter2, sub_filters)

    filter4 = filter_byrisemix(filter3, main_filters["excluderise"])

    filter5 = filter_bycustomsongs(filter4, main_filters["custom_songs"])

    filter_len = len(filter5)

    if not filter5:
        return None, None

    random_chart = random.choice(filter5)

    print(
        f"Song Selected: {random_chart["songName"]} || Level: {random_chart["difficulty"]} ")

    return random_chart, filter_len
