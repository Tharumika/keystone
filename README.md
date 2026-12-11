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

Across 174 pollination networks, 5,806 of 11,568 insects visit only one plant in their study. That is the graph fact a flower's visitor count never shows. In 47 of those 174 studies, the plant with the most visitors is not the plant that strands the most of those insects. The largest gap is at Isenbjerg, Denmark, 2009: Potentilla erecta has 75 visitors and strands 16 insects. Salix repens has 74 visitors and strands 31.

Sweden, 1999, is the same kind of split with fewer insects. Dryas octopetala has 28 visitors and strands 9. Saxifraga aizoides has 25 visitors and strands 13.

Norfolk, 2002, is a study where the answers agree. The oxeye daisy has 49 visitors and strands 19, and it leads both lists.

## Relate, other tools, and AI

Relate 1.6.0, embedded in Python, JSON directory store, Cypher, and one explicit transaction.

Data: Web of Life edge lists for the four studies in `data/SOURCES.md`. No paid model and no API key.

An AI coding assistant wrote the loader, the queries, and this README. `keystone selftest` checks the counts against the committed store.

## Limit

A result is about one published web. It is not the full diet of an insect, and it is not advice to remove a plant from a real site.
