# Reproduction: Mourão's SLR data as JSON

This fork of [gems-uff/hybrid-strategies](https://github.com/gems-uff/hybrid-strategies) (Copyright (c) 2018 UFF, no license file) serves the replication of Mourão et al. (2017) for a bachelor's thesis. Mourão's files stay unchanged; our own code lives only in `reproduction/`.

```sh
reproduction/verify.sh   # exports to out/ and proves equality
```

## Proof

Two paths lead from Mourão's data back into snowballing objects. The same function (`dump.py`) writes their state as one fact per line; `diff` must be empty.

```plantuml
@startuml
skinparam componentStyle rectangle

database "Mourão's data\nexperiments/experiment_n/database\n(Python modules)" as SRC
component "snowballing (Pimentel, ed13bf3)\nimport database + reload()" as SB
collections "snowballing objects A\nWork, Citation, Place" as OA

SRC --> SB
SB --> OA

package "Production path" {
  component "export.py\nall attributes raw" as EXP
  file "out/SLR_n.json\nNetworkX node-link\n(multigraph)" as JSON
  component "dump.py json\nbuilds objects with snowballing's\nconstructors (Place, Work, Citation)" as REB
  collections "snowballing objects B" as OB
}

component "dump.py (same function)\nall attributes except drawing coordinates" as DUMP
file "*.source.tsv" as T1
file "*.json.tsv" as T2
component "diff (third-party tool)" as DIFF

OA --> EXP
EXP --> JSON : json.dumps
JSON --> REB : json.load
REB --> OB
OA --> DUMP : path A
OB --> DUMP : path B
DUMP --> T1 : sort
DUMP --> T2 : sort
T1 --> DIFF
T2 --> DIFF
note bottom of DIFF : empty = the JSON carries exactly\nthe state snowballing loaded
@enduml
```

Comparison format (tab-separated, values as JSON with sorted keys):

```
place     <name>     <attrs>                    every place from places.py
work      <varname>  <attr>  <value>            every attribute, plus "class" and "work_files"
citation  <file>     <pos>   <all attrs>        every citation with its position in its seed file; duplicates on separate lines
```

- **Scope**: everything snowballing holds in objects after loading: places, works with all attributes and year files, citations with seed file and order. Left out only the drawing coordinates from `Work.__init__` (`_x`, `_y`, `_i`, `_r`, `_year_index`, `_letters`) and `metakey` (= variable name).
- **Equality** means equal content: JSON has no tuples, so tuples (Mourão's `aliases`) are arrays on both sides.
- **Path B uses nothing from `export.py`**; it builds the objects with snowballing's classes and sets the seed file through `dbindex.last_citation_file`, as Mourão's citation files do.
- **Negative check**: a tampered JSON file (one edge removed, two citations swapped, `seed_set` `"1"` → `1`) yields exactly these differences in `diff`.

## Format

NetworkX node-link (`node_link_data`, directed multigraph).

- **Nodes** = works. `id` = Mourão's variable name, `class` = his class (`WorkSnowball` = selected, `WorkUnrelated` = excluded), plus every attribute as raw value (e.g. `seed_set: "1"`, `final_selected`, `scopus2016`, `place` as object with `acronym`/`name`/`type`).
- **Edges** = citations, `source` cites `target`, with `ref` and `contexts`. Citations recorded twice stay twice.
- Nodes also carry `work_files` (year files that define the variable name); edges carry `_citations_file` (seed file) and `pos` (position in it).
- `graph.places`: all places from `places.py`, including unused ones. `graph.unkeyed_citations`: citations of objects without a variable name (two web pages in SLR3).

| SLR | Experiment | Works | Citations | Seeds (`seed_set`) | `WorkSnowball` |
|---|---|---|---|---|---|
| SLR1 Vasconcellos 2017 | experiment_1 | 2386 | 2065 | 22 | 51 |
| SLR2 Silva 2017 | experiment_2 | 1813 | 938 | 16 | 20 |
| SLR3 Tarhan & Giray 2017 | experiment_3 | 1071 | 667 | 11 | 14 |

snowballing needs two pins for old APIs: `setuptools<81` (`pkg_resources`) and `bibtexparser<2`.
