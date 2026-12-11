"""Write a static site that GitHub Pages can host."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from keystone.networks import NETWORKS
from keystone.paths import repo_root, store_dir
from keystone.queries import census, connect_read, plant_links
from keystone.web import study_summary


def export_site() -> Path:
    docs = repo_root() / "docs"
    studies = docs / "data" / "studies"
    if docs.exists():
        shutil.rmtree(docs)
    studies.mkdir(parents=True)
    conn = connect_read(store_dir())
    try:
        report = census(conn)
        (docs / "data" / "census.json").write_text(json.dumps(report))
        for network in NETWORKS:
            summary = study_summary(conn, network)
            summary["links"] = {
                row["plant"]: plant_links(conn, network, row["plant"])
                for row in summary["plants"]
            }
            (studies / f"{network}.json").write_text(json.dumps(summary))
    finally:
        conn.close()
    shutil.copy(repo_root() / "web" / "index.html", docs / "index.html")
    (docs / ".nojekyll").write_text("")
    return docs
