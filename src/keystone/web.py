"""Local page over the committed Relate store. No API key."""

from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse

from keystone.networks import NETWORKS
from keystone.paths import store_dir
from keystone.queries import census, connect_read, exclusive_names, rank

_CENSUS = None


def get_census() -> dict:
    global _CENSUS
    if _CENSUS is None:
        conn = connect_read(store_dir())
        try:
            _CENSUS = census(conn)
        finally:
            conn.close()
    return _CENSUS

PAGE = Path(__file__).resolve().parents[2] / "web" / "index.html"


def study_summary(conn, network: str) -> dict:
    rows = rank(conn, network)
    by_visitors = max(rows, key=lambda row: (row["visitors"], row["plant"]))
    by_stranded = rows[0]
    meta = NETWORKS[network]
    return {
        "id": network,
        "place": meta["place"],
        "citation": meta["citation"],
        "mostVisitors": by_visitors,
        "mostStranded": by_stranded,
        "agree": by_visitors["plant"] == by_stranded["plant"],
        "plants": rows,
    }


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt: str, *args) -> None:
        return

    def _send(self, code: int, body: bytes, content_type: str) -> None:
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802
        path = unquote(urlparse(self.path).path)
        if path == "/":
            self._send(200, PAGE.read_bytes(), "text/html; charset=utf-8")
            return
        if path == "/api/census":
            self._send(200, json.dumps(get_census()).encode(), "application/json")
            return
        if path == "/api/studies":
            payload = [
                {"id": item["id"], "place": item["place"], "gap": item["gap"], "agree": item["agree"]}
                for item in get_census()["findings"]
            ]
            self._send(200, json.dumps(payload).encode(), "application/json")
            return
        prefix = "/api/studies/"
        if path.startswith(prefix):
            rest = path[len(prefix):]
            parts = rest.split("/")
            network = parts[0]
            if network not in NETWORKS:
                self._send(404, b'{"error":"unknown study"}', "application/json")
                return
            conn = connect_read(store_dir())
            try:
                if len(parts) == 1:
                    body = json.dumps(study_summary(conn, network)).encode()
                elif len(parts) == 3 and parts[1] == "plants":
                    plant = parts[2]
                    names = exclusive_names(conn, network, plant)
                    body = json.dumps({"plant": plant, "pollinators": names}).encode()
                else:
                    self._send(404, b'{"error":"not found"}', "application/json")
                    return
            finally:
                conn.close()
            self._send(200, body, "application/json")
            return
        self._send(404, b"not found", "text/plain; charset=utf-8")


def serve(port: int = 8765) -> None:
    if not (store_dir() / "graph.json").exists():
        raise SystemExit("Missing store. From the repo root run: keystone build")
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"Keystone is at http://127.0.0.1:{port}")
    server.serve_forever()
