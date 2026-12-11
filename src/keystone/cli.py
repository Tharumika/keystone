"""Commands a judge can run against the committed store."""

from __future__ import annotations

import argparse
import sys

from keystone.networks import NETWORKS
from keystone.paths import store_dir
from keystone.queries import (
    census,
    connect_read,
    exclusive_names,
    rank,
    removal_matches_delete,
    visitor_count,
)


def _require_store():
    store = store_dir()
    if not (store / "graph.json").exists():
        print("Missing store. From the repo root run: keystone build", file=sys.stderr)
        raise SystemExit(1)
    return store


def _known(network: str) -> None:
    if network not in NETWORKS:
        print(
            f"Unknown study {network}. Choose one of: {', '.join(NETWORKS)}",
            file=sys.stderr,
        )
        raise SystemExit(1)


def cmd_build(_args: argparse.Namespace) -> int:
    from keystone.load import build_store

    counts = build_store()
    print(
        f"Wrote {store_dir()} with {counts['plants']} plants, "
        f"{counts['pollinators']} pollinators, {counts['visits']} visits."
    )
    return 0


def cmd_rank(args: argparse.Namespace) -> int:
    _known(args.network)
    conn = connect_read(_require_store())
    try:
        rows = rank(conn, args.network)
    finally:
        conn.close()
    print(f"{args.network}  {NETWORKS[args.network]['place']}")
    print(f"{'stranded':>9}  {'visitors':>8}  plant")
    for row in rows:
        print(f"{row['stranded']:9}  {row['visitors']:8}  {row['plant']}")
    return 0


def cmd_remove(args: argparse.Namespace) -> int:
    _known(args.network)
    conn = connect_read(_require_store())
    try:
        visitors = visitor_count(conn, args.network, args.plant)
        names = exclusive_names(conn, args.network, args.plant)
    finally:
        conn.close()
    if visitors is None:
        print(f"No plant named {args.plant!r} in {args.network}.", file=sys.stderr)
        return 1
    print(f"{args.plant} in {args.network}")
    print(f"{visitors} recorded visitors.")
    print(f"{len(names)} of them have no other plant in this study.")
    for name in names:
        print(f"  {name}")
    return 0


def cmd_compare(_args: argparse.Namespace) -> int:
    conn = connect_read(_require_store())
    try:
        report = census(conn)
    finally:
        conn.close()
    print(
        f"{report['onePlant']} of {report['pollinators']} insects visit only one plant in their study."
    )
    print(
        f"{report['disagree']} of {report['studies']} pollination networks: "
        "the plant with the most visitors is not the plant that strands the most insects."
    )
    print("Largest gaps:")
    for item in report["findings"]:
        if item["agree"]:
            continue
        busy = item["mostVisitors"]
        key = item["mostStranded"]
        print(
            f"  {item['place']} ({item['id']}): "
            f"{busy['plant']} {busy['visitors']} visitors/{busy['stranded']} stranded, "
            f"{key['plant']} {key['visitors']} visitors/{key['stranded']} stranded"
        )
        if item["gap"] < 4:
            break
    return 0


def cmd_selftest(_args: argparse.Namespace) -> int:
    store = _require_store()
    fingerprint = (store / "graph.json").read_bytes()
    conn = connect_read(store)
    try:
        sweden = {row["plant"]: row for row in rank(conn, "M_PL_009")}
        arctic = {row["plant"]: row for row in rank(conn, "M_PL_014")}
        norfolk = rank(conn, "M_PL_006")
        denmark = {row["plant"]: row for row in rank(conn, "M_PL_047")}
        heath = {row["plant"]: row for row in rank(conn, "M_PL_048")}
        report = census(conn)
    finally:
        conn.close()

    def expect(row: dict, visitors: int, stranded: int, label: str) -> None:
        if (row["visitors"], row["stranded"]) != (visitors, stranded):
            raise SystemExit(f"{label} changed: {row}")

    expect(sweden["Saxifraga aizoides"], 25, 13, "Saxifraga aizoides")
    expect(sweden["Dryas octopetala"], 28, 9, "Dryas octopetala")
    expect(arctic["Saxifraga oppositifolia"], 24, 12, "Saxifraga oppositifolia")
    expect(arctic["Dryas sp1 M_PL_014"], 40, 8, "Ellesmere Dryas")
    expect(denmark["Salix repens"], 75, 31, "Salix repens")
    expect(heath["Potentilla erecta"], 75, 16, "Potentilla erecta")
    expect(heath["Salix repens"], 74, 31, "Isenbjerg Salix")
    if (report["studies"], report["disagree"], report["pollinators"], report["onePlant"]) != (174, 47, 11568, 5806):
        raise SystemExit(
            f"Census changed: {report['studies']} studies, {report['disagree']} disagree, "
            f"{report['onePlant']} of {report['pollinators']} insects on one plant"
        )
    if norfolk[0]["plant"] != "Leucanthemum vulgare":
        raise SystemExit("Hickling keystone is no longer the oxeye daisy")
    if max(norfolk, key=lambda row: row["visitors"])["plant"] != "Leucanthemum vulgare":
        raise SystemExit("Hickling visitor leader changed")
    if removal_matches_delete(store, "M_PL_009", "Saxifraga aizoides") != 13:
        raise SystemExit("Removal simulation did not return 13")
    if (store / "graph.json").read_bytes() != fingerprint:
        raise SystemExit("The committed store changed during the removal simulation")
    print("selftest ok")
    return 0



def cmd_web(args: argparse.Namespace) -> int:
    from keystone.web import serve

    serve(args.port)
    return 0


def cmd_export(_args: argparse.Namespace) -> int:
    from keystone.export_site import export_site

    docs = export_site()
    print(f"Wrote {docs}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="keystone")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("build").set_defaults(func=cmd_build)
    rank_parser = sub.add_parser("rank")
    rank_parser.add_argument("network")
    rank_parser.set_defaults(func=cmd_rank)
    remove_parser = sub.add_parser("remove")
    remove_parser.add_argument("network")
    remove_parser.add_argument("plant")
    remove_parser.set_defaults(func=cmd_remove)
    sub.add_parser("compare").set_defaults(func=cmd_compare)
    sub.add_parser("selftest").set_defaults(func=cmd_selftest)
    web_parser = sub.add_parser("web")
    web_parser.add_argument("--port", type=int, default=8765)
    web_parser.set_defaults(func=cmd_web)
    sub.add_parser("export").set_defaults(func=cmd_export)
    args = parser.parse_args(argv)
    return args.func(args)
