# Reproduction: Mourão's SLR data as JSON

This fork of [gems-uff/hybrid-strategies](https://github.com/gems-uff/hybrid-strategies) (Copyright (c) 2018 UFF, no license file) supports a bachelor's thesis replicating Mourão et al. (2017). Mourão's files stay unchanged. Our code lives in `reproduction/`.

```sh
cd reproduction
./verify.sh          # regenerate out/SLR*.json, then compare all three experiments
./verify.sh --check  # compare existing files without overwriting them
```

The scripts use uv and the committed lockfile. Snowballing is pinned to `ed13bf36` with `setuptools<81` and `bibtexparser<2` for its legacy APIs.

## What a successful comparison proves

For these experiments, the JSON carries the same place, work and citation facts that snowballing loads. Both paths end in snowballing objects. A failed validation, a failed command or a nonempty diff fails verification.

```plantuml
@startuml
skinparam componentStyle rectangle
database "Mourão's Python modules" as SRC
component "dump.py source\ndatabase + reload()" as A
component "export.py\ndatabase + reload()" as EXP
file "NetworkX node-link JSON" as JSON
component "dump.py json\nconstruct and validate" as B
collections "Place, Work, Citation (A)" as OA
collections "Place, Work, Citation (B)" as OB
component "dump() in dump.py" as D
file "*.source.tsv" as T1
file "*.json.tsv" as T2
component "diff -u" as DIFF
SRC --> A
A --> OA
SRC --> EXP
EXP --> JSON
JSON --> B
B --> OB
OA --> D
OB --> D
D --> T1 : sort A
D --> T2 : sort B
T1 --> DIFF
T2 --> DIFF
@enduml
```

- **Path A** reads works from `DB` and checks each year module binding and citation endpoint by object identity. It counts positions per citation file and parallel edges per ordered pair in load order.
- **Path B** imports the experiment configuration and never calls `reload()` or imports `export.py`. It builds `Place`, the recorded work class via `Work.__init__` (including inline `Site`), and `Citation` with `dbindex.last_citation_file`. It checks input fields against the constructed state so defaults cannot hide a missing `display` or `Place.name`. Duplicate JSON keys, repeated node IDs and unexpected graph metadata fail validation.
- **Comparison** uses one TSV line per named place, registry entry, work attribute or citation. Fact values are JSON with sorted object keys. For example, `"1"`, `1` and `true` differ. Sorting lines preserves duplicates. Path B uses the supplied `pos` and edge `key` directly, so gaps and offsets remain visible.
- **Scope** is loaded data. Python tuples (including `alias` and entries in `aliases`) become arrays. Inline places compare by value. Work drawing fields (`_x`, `_y`, `_i`, `_r`, `_year_index`, `_letters`) must match constructor defaults. The proof excludes source text, empty modules, runtime caches, Python object sharing, iteration order of works and JSON layout. Citation order is defined within each seed file.

## JSON for the adapter

- `directed` and `multigraph` are true. `graph.slr` matches the filename stem and `graph.experiment` identifies the source.
- `nodes` carry the work's `id` (variable name and `metakey`), `class`, sorted `work_files` (including alias bindings) and raw attributes such as `seed_set: "1"` and the inline `place` object.
- Each edge means `source` cites `target`. It carries the parallel edge `key`, `_citations_file`, zero-based `pos` and raw attributes including `ref` and `contexts`. `graph.unkeyed_citations` uses `work` and an inline `citation` for two sites in SLR3. These share the same position sequence as edges.
- `graph.places` holds 100 named places per experiment. `graph.registered_places` records all 93 entries in `DB.places()` in order. A string references a named place. An object stores a registration with no surviving name. Each `places.py` assigns `JCP` twice (lines 48 and 57), leaving the first registration unnamed. Eight imported common places have names but no registration after reload.

| SLR | Experiment | Works | Citations | Seeds (`seed_set`) | `WorkSnowball` |
|---|---|---|---|---|---|
| SLR1 Vasconcellos 2017 | experiment_1 | 2386 | 2065 | 22 | 51 |
| SLR2 Silva 2017 | experiment_2 | 1813 | 938 | 16 | 20 |
| SLR3 Tarhan & Giray 2017 | experiment_3 | 1071 | 667 | 11 | 14 |

To test a failure, change a node's `seed_set` from `"1"` to `1` in an exported file and run `./verify.sh --check`. The diff should show that single fact. Run `./verify.sh` to regenerate the files.
