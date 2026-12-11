"""Pollination studies from the Web of Life catalog shipped with Keystone.

This work has used the Web of Life database (www.web-of-life.es).
"""

from __future__ import annotations

import csv
from pathlib import Path

CATALOG = Path(__file__).resolve().parents[2] / "data" / "catalog.csv"


def load_networks() -> dict[str, dict[str, str]]:
    networks = {}
    with CATALOG.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            networks[row["network"]] = {
                "place": row["location"],
                "citation": row["reference"],
                "file": row["network"] + ".csv",
            }
    return networks


NETWORKS = load_networks()
