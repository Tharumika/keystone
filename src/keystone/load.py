"""Load Web of Life edge lists into a Relate directory store."""

from __future__ import annotations

import csv
import os
import shutil
from collections import defaultdict
from pathlib import Path

import relate

from keystone.networks import NETWORKS
from keystone.paths import network_dir, store_dir


def read_edges(path: Path) -> list[tuple[str, str, int]]:
    totals: dict[tuple[str, str], int] = defaultdict(int)
    with path.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            plant_raw = row.get("row_species") or ""
            animal_raw = row.get("column_species") or ""
            if not plant_raw.strip() or not animal_raw.strip():
                continue
            plant, pollinator = plant_raw.strip(), animal_raw.strip()
            if row.get("row_role") == "Pollinator":
                plant, pollinator = pollinator, plant
            raw_strength = row.get("strength") or row.get("connection_strength") or "1"
            totals[(plant, pollinator)] += int(float(raw_strength))
    return [(plant, pollinator, strength) for (plant, pollinator), strength in sorted(totals.items())]


def build_store(destination: Path | None = None) -> dict[str, int]:
    target = destination or store_dir()
    if target.exists():
        shutil.rmtree(target)
    os.environ["RELATE_SNAPSHOT_FORMAT"] = "json"
    visits = 0
    with relate.connect(str(target)) as conn:
        conn.execute(
            "CREATE CONSTRAINT plant_key IF NOT EXISTS "
            "FOR (p:Plant) REQUIRE (p.network, p.name) IS UNIQUE"
        )
        conn.execute(
            "CREATE CONSTRAINT pollinator_key IF NOT EXISTS "
            "FOR (a:Pollinator) REQUIRE (a.network, a.name) IS UNIQUE"
        )
        conn.autocommit = False
        study_rows = []
        visit_rows = []
        for network, meta in NETWORKS.items():
            study_rows.append({"id": network, "place": meta["place"], "citation": meta["citation"]})
            for plant, pollinator, strength in read_edges(network_dir() / meta["file"]):
                visit_rows.append({
                    "network": network,
                    "plant": plant,
                    "pollinator": pollinator,
                    "strength": strength,
                })
                visits += 1
        conn.executemany(
            "MERGE (s:Study {id: $id}) SET s.place = $place, s.citation = $citation",
            study_rows,
        )
        conn.executemany(
            """
            MERGE (p:Plant {network: $network, name: $plant})
            MERGE (a:Pollinator {network: $network, name: $pollinator})
            MERGE (a)-[v:VISITS]->(p)
            SET v.records = $strength
            MERGE (s:Study {id: $network})
            MERGE (p)-[:IN_STUDY]->(s)
            MERGE (a)-[:IN_STUDY]->(s)
            """,
            visit_rows,
        )
        conn.commit()
        plants = conn.execute("MATCH (p:Plant) RETURN count(p) AS n").single()["n"]
        pollinators = conn.execute("MATCH (a:Pollinator) RETURN count(a) AS n").single()["n"]
    return {"plants": plants, "pollinators": pollinators, "visits": visits}
