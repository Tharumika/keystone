"""Locate the repo, the committed store, and the network snapshots."""

from __future__ import annotations

from pathlib import Path


def repo_root() -> Path:
    here = Path(__file__).resolve()
    for candidate in [here.parents[2], *here.parents]:
        if (candidate / "pyproject.toml").exists() and (candidate / "data").exists():
            return candidate
    raise FileNotFoundError("Could not find the Keystone repo root from " + str(here))


def store_dir() -> Path:
    return repo_root() / "store"


def network_dir() -> Path:
    return repo_root() / "data" / "networks"
