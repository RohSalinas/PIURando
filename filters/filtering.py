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

import csv
from pathlib import Path

"""
Filters are applied from a mayor to a lower hierarchy.
Type -> Level -> Category
"""


def filter_bytype(json_data, type):
    filtered_results = []

    for chart in json_data["data"]:
        if type == chart["type"]:
            filtered_results.append(chart)
    return filtered_results  # List with dicts


def filter_bylevel(filtered_listwdict, min_level, max_level=None, max=False):
    filtered_results = []

    if not max:
        for chart in filtered_listwdict:
            if min_level == chart["level"]:
                filtered_results.append(chart)

    if max:
        for chart in filtered_listwdict:
            if min_level <= chart["level"] <= max_level:
                filtered_results.append(chart)

    return filtered_results  # List with dit


def filter_bycategory(filtered_listwdict, categoryfilterdict):
    true_filters = []
    filtered_results = []

    for category, filter in categoryfilterdict.items():
        if filter:
            true_filters.append(category)

    if not true_filters:
        return filtered_listwdict  # List with dict

    for chart in filtered_listwdict:
        # if chart["song"]["type"].lower() in true_filters:
        if chart["songType"].lower() in true_filters:
            filtered_results.append(chart)

    return filtered_results  # List with dict


def filter_byrisemix(filtered_listwdict, exclude_rise_flag):
    filtered_results = []

    if exclude_rise_flag:
        for chart in filtered_listwdict:
            if chart["originalMix"] != "Rise":
                filtered_results.append(chart)

        return filtered_results

    else:
        return filtered_listwdict


def filter_bycustomsongs(filtered_listwdict, customsonglist):
    filtered_results = []

    if customsonglist:
        for chart in filtered_listwdict:
            if chart["songName"] in customsonglist:
                filtered_results.append(chart)

        return filtered_results

    else:
        return filtered_listwdict


def filter_coop(json_data, type, n_persons, tier, exclude_rise, customsongs, tierflag=False):
    filtered_results = []
    true_filters = []

    for chart in json_data["data"]:
        if type == chart["type"]:
            filtered_results.append(chart)

    filter_a = filter_bycustomsongs(filtered_results, customsongs)
    filter_b = filter_byrisemix(filter_a, exclude_rise)

    if n_persons == "any":
        if tierflag:
            cooptiers = load_cooptiers()
            print(cooptiers)
            print("="*60)
            current_tier_list = [
                song for song in cooptiers if song["tier"] == tier]

            print(current_tier_list)

            for chart in filter_b:
                if any(song["songName"] == chart["songName"] for song in current_tier_list):
                    true_filters.append(chart)
            print(true_filters)
            return true_filters
        else:
            return filter_b  # List with dicts

    else:
        coop_n = f"{type}{n_persons}"

        if tierflag:
            cooptiers = load_cooptiers()
            current_tier_list = [
                song for song in cooptiers if song["tier"] == tier and song["difficulty"] == coop_n]
            for chart in filter_b:
                if any(song["songName"] == chart["songName"] for song in current_tier_list):
                    true_filters.append(chart)
            return true_filters
        else:

            for chart in filter_b:
                if chart["difficulty"] == coop_n:
                    true_filters.append(chart)

        return true_filters


def load_cooptiers():
    project_dir = Path(__file__).resolve().parent.parent
    CSV_PATH = Path(project_dir / "api" / "coop_songs.csv")

    with CSV_PATH.open("r", encoding="utf-8-sig", newline="") as f:
        coop_tiers = list(csv.DictReader(f))

    return coop_tiers
