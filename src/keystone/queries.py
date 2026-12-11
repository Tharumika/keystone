"""Cypher that separates a busy flower from a flower insects depend on."""

from __future__ import annotations

import shutil
import tempfile
from pathlib import Path

import relate

from keystone.networks import NETWORKS

RANK = """
MATCH (p:Plant {network: $network})<-[:VISITS]-(a:Pollinator)
MATCH (a)-[:VISITS]->(other:Plant {network: $network})
WITH p, a, count(other) AS plants
WITH p, count(a) AS visitors, sum(CASE WHEN plants = 1 THEN 1 ELSE 0 END) AS stranded
RETURN p.name AS plant, visitors, stranded
ORDER BY stranded DESC, visitors DESC, plant
"""

EXCLUSIVE = """
MATCH (p:Plant {network: $network, name: $plant})<-[:VISITS]-(a:Pollinator)
MATCH (a)-[:VISITS]->(other:Plant {network: $network})
WITH a, count(other) AS plants
WHERE plants = 1
RETURN a.name AS pollinator
ORDER BY pollinator
"""

VISITORS = """
MATCH (:Plant {network: $network, name: $plant})<-[:VISITS]-(a:Pollinator)
RETURN count(a) AS visitors
"""


def connect_read(store: Path):
    return relate.connect(str(store), read_only=True)


def rank(conn, network: str) -> list[dict]:
    return [dict(row) for row in conn.execute(RANK, {"network": network})]


def exclusive_names(conn, network: str, plant: str) -> list[str]:
    return [
        row["pollinator"]
        for row in conn.execute(EXCLUSIVE, {"network": network, "plant": plant})
    ]


LINKS = """
MATCH (p:Plant {network: $network, name: $plant})<-[:VISITS]-(a:Pollinator)
MATCH (a)-[:VISITS]->(other:Plant {network: $network})
WITH a, collect(DISTINCT other.name) AS plants
RETURN a.name AS insect, plants
ORDER BY size(plants), a.name
"""


def plant_links(conn, network: str, plant: str) -> dict:
    stranded = []
    kept = []
    for row in conn.execute(LINKS, {"network": network, "plant": plant}):
        others = [name for name in row["plants"] if name != plant]
        if not others:
            stranded.append(row["insect"])
        else:
            kept.append({"insect": row["insect"], "also": others})
    return {"plant": plant, "stranded": stranded, "kept": kept}


def visitor_count(conn, network: str, plant: str) -> int | None:
    row = conn.execute(VISITORS, {"network": network, "plant": plant}).single()
    if row is None:
        return None
    return row["visitors"]



def busiest(rows: list[dict]) -> dict:
    return min(rows, key=lambda row: (-row["visitors"], row["plant"]))


def census(conn) -> dict:
    findings = []
    for network, meta in NETWORKS.items():
        rows = rank(conn, network)
        if not rows:
            continue
        visitor_leader = busiest(rows)
        stranded_leader = rows[0]
        findings.append({
            "id": network,
            "place": meta["place"],
            "citation": meta["citation"],
            "agree": visitor_leader["plant"] == stranded_leader["plant"],
            "mostVisitors": visitor_leader,
            "mostStranded": stranded_leader,
            "gap": stranded_leader["stranded"] - visitor_leader["stranded"],
        })
    findings.sort(key=lambda item: (-item["gap"], item["id"]))
    totals = conn.execute(
        """
        MATCH (a:Pollinator)-[:VISITS]->(p:Plant)
        WITH a, count(p) AS plants
        RETURN count(a) AS pollinators,
               sum(CASE WHEN plants = 1 THEN 1 ELSE 0 END) AS onePlant
        """
    ).single()
    return {
        "studies": len(findings),
        "disagree": sum(1 for item in findings if not item["agree"]),
        "pollinators": totals["pollinators"],
        "onePlant": totals["onePlant"],
        "findings": findings,
    }


def removal_matches_delete(store: Path, network: str, plant: str) -> int:
    """Delete the plant in a transaction on a copy, then roll the copy back.

    The committed store is not opened for writing.
    """
    with tempfile.TemporaryDirectory() as tmp:
        copy = Path(tmp) / "store"
        shutil.copytree(store, copy)
        conn = relate.connect(str(copy))
        try:
            expected = len(exclusive_names(conn, network, plant))
            conn.autocommit = False
            conn.execute(
                "MATCH (p:Plant {network: $network, name: $plant}) DETACH DELETE p",
                {"network": network, "plant": plant},
            )
            stranded = conn.execute(
                """
                MATCH (a:Pollinator {network: $network})
                WHERE NOT (a)-[:VISITS]->(:Plant)
                RETURN count(a) AS n
                """,
                {"network": network},
            ).single()["n"]
            conn.rollback()
            still_there = conn.execute(
                """
                MATCH (p:Plant {network: $network, name: $plant})
                RETURN count(p) AS n
                """,
                {"network": network, "plant": plant},
            ).single()["n"]
        finally:
            conn.close()
    if stranded != expected:
        raise RuntimeError(
            f"Delete counted {stranded} stranded pollinators, the visit query counted {expected}"
        )
    if still_there != 1:
        raise RuntimeError("Rollback did not restore the plant")
    return stranded
