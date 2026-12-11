# Keystone

The flower with the most visitors is not always the flower insects depend on.

## Use case

Someone reading a plant-pollinator study, or an agent doing it for them, has to decide which plant matters if one species is lost. Counting visitors picks the busiest flower. That count misses insects that have no other plant in the study.

## How it uses Relate

- Mode: directory
- Why this mode: `store/graph.json` is the graph a judge can open. The removal check deletes the plant inside a transaction on a copy and rolls back, so this file does not change.
- What the graph models: each study's plants, pollinators, and recorded visits. The same species name in two studies is two nodes. `VISITS.records` keeps the study's visit count. "No other plant" uses presence, because one recorded visit on a second plant is still a second plant.

The query walks from a plant to each visitor, then to every plant that visitor uses. One plant means the insect is stranded. A second plant means it is not.

## Setup and run

Python 3.9 or newer. No API key.

```bash
python3 -m venv .venv
.venv/bin/pip install -e .
.venv/bin/keystone compare
.venv/bin/keystone selftest
```

```bash
.venv/bin/keystone web
```

Open http://127.0.0.1:8765. The page reads the same store. Sweden is selected first.

```bash
.venv/bin/keystone remove M_PL_009 "Saxifraga aizoides"
.venv/bin/keystone rank M_PL_047
```

`keystone build` reloads `data/networks/` into `store/`. The store is already committed.

## Where the data lives

- Snapshots: `data/networks/`
- Citations: `data/SOURCES.md`
- Relate store: `store/`

This work has used the Web of Life database (www.web-of-life.es).

## What the studies show

Latnjajaure, Sweden, 1999. Dryas octopetala has 28 visitors and 9 insects with no other plant. Saxifraga aizoides has 25 visitors and 13 with no other plant. The counts disagree.

Hazen Camp, Ellesmere Island, 1968. The Dryas in that study has 40 visitors and strands 8 insects. Saxifraga oppositifolia has 24 visitors and strands 12. The counts disagree.

Hickling, Norfolk, 2002. Oxeye daisy has 49 visitors and strands 19, and it leads both lists. The counts agree.

Isenbjerg, Denmark, 2009. Salix repens has 75 visitors and strands 31, and it leads both lists. The counts agree. This is network M_PL_047.

## Relate, other tools, and AI

Relate 1.6.0, embedded in Python, JSON directory store, Cypher, and one explicit transaction.

Data: Web of Life edge lists for the four studies in `data/SOURCES.md`. No paid model and no API key.

An AI coding assistant wrote the loader, the queries, and this README. `keystone selftest` checks the counts against the committed store.

## Limit

A result is about one published web. It is not the full diet of an insect, and it is not advice to remove a plant from a real site.
