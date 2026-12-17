# Mourão's SLR data as JSON

**What this is.** Mourão et al. (2017) replicated three systematic literature reviews (SLRs) with hybrid search strategies. They recorded every paper and every citation as Python code for Pimentel's [snowballing](https://github.com/JoaoFelipe/snowballing) tool. This folder turns that data into one plain JSON file per SLR, so that other programs (here: a Java adapter in JabRef) can read it, and proves that nothing was lost or changed on the way.

This is a fork of [gems-uff/hybrid-strategies](https://github.com/gems-uff/hybrid-strategies) (Copyright (c) 2018 UFF, no license file), used for a bachelor's thesis. Mourão's files stay untouched; our code lives only in `reproduction/`.

## Quick start

```sh
cd reproduction
./verify.sh          # rebuild out/SLR*.json and prove them correct
./verify.sh --check  # only prove the existing files
```

Success looks like this:

```text
SLR1_Vasconcellos2017: identical, 36855 lines
SLR2_Silva2017: identical, 27521 lines
SLR3_TarhanGiray2017: identical, 14742 lines
```

## How we know the JSON is right

Think of it as a photocopy check. We ask snowballing, the tool Mourão herself used, to read her data and describe it line by line (**path A**). Then we take our JSON, rebuild snowballing's objects from it, and let the *same* describer produce the same kind of list (**path B**). If the JSON had dropped, added or altered anything, the two lists would differ. A standard tool (`diff`) compares them; an empty result means identical.

```plantuml
@startuml
skinparam shadowing false
skinparam defaultFontName Arial
skinparam roundCorner 12
skinparam ArrowColor #555555
skinparam rectangle {
  BorderColor #888888
}

database "Mourão's data\n(Python files for snowballing)" as SRC #F5F5F5

rectangle "Path A: reference" as PA #DCEBFA {
  rectangle "snowballing loads\nMourão's files" as A1 #FFFFFF
  rectangle "snowballing objects A\n(papers, citations, places)" as A2 #FFFFFF
}

rectangle "Path B: our JSON" as PB #FCE8D2 {
  rectangle "export.py\nwrites the JSON" as B1 #FFFFFF
  file "SLR JSON file\n(for the Java adapter)" as B2 #FFF8E1
  rectangle "dump.py json\nrebuilds snowballing objects\nand checks nothing was filled in" as B3 #FFFFFF
  rectangle "snowballing objects B" as B4 #FFFFFF
}

rectangle "Comparison" as PC #E3F4E1 {
  rectangle "dump(): one fact per line\n(same code for A and B)" as D #FFFFFF
  rectangle "diff\nempty = identical" as DIFF #FFFFFF
}

SRC --> A1
A1 --> A2
SRC --> B1
B1 --> B2
B2 --> B3
B3 --> B4
A2 --> D : A
B4 --> D : B
D --> DIFF : sorted lists A and B
@enduml
```

## Look at the data

`notebooks/` has one notebook per SLR. Each one reads only its JSON file and shows an overview, the table of selected papers, the citations among the selected papers by year, and the whole citation graph. They are saved with their output, so you can just open them; to re-run: `uv run jupyter lab notebooks/`.

## What is in the JSON

Each file is a [NetworkX node-link](https://networkx.org/documentation/stable/reference/readwrite/generated/networkx.readwrite.json_graph.node_link_data.html) graph: papers are nodes, citations are arrows.

| Part | Meaning | Example |
|---|---|---|
| node `id` | Mourão's name for the paper | `kabaale2016a` |
| node `class` | her decision: `WorkSnowball` = selected, `WorkUnrelated` = excluded | `WorkSnowball` |
| node attributes | everything she recorded, unchanged | `seed_set: "1"`, `scopus2016: "1"`, `place: {...}` |
| node `work_files` | the year files that define the paper | `["work/y2016.py"]` |
| edge `source` → `target` | `source` cites `target` | `cadavid2018a` → `gazel2012a` |
| edge `_citations_file`, `pos` | which seed file recorded the citation, and where in it | `soydan2012a`, `0` |
| `graph.places` | all journals and conferences by name | `JCP` |
| `graph.registered_places` | every place snowballing registered, in order (one `JCP` is assigned twice in `places.py`, so its first registration has no name) | |
| `graph.unkeyed_citations` | citations of things without a name (two web pages in SLR3) | |

| SLR | Experiment | Papers | Citations | Seeds (`seed_set`) | Selected (`WorkSnowball`) |
|---|---|---|---|---|---|
| SLR1 Vasconcellos 2017 | experiment_1 | 2386 | 2065 | 22 | 51 |
| SLR2 Silva 2017 | experiment_2 | 1813 | 938 | 16 | 20 |
| SLR3 Tarhan & Giray 2017 | experiment_3 | 1071 | 667 | 11 | 14 |

Values are kept raw: `seed_set` is the text `"1"`, not a number. `final_selected` (30/8/14) is a different set than `WorkSnowball` (51/20/14); see Mourão's comment in `database/__init__.py`.

## Try to break it

Change one node's `seed_set` from `"1"` to `1` in a file under `out/` and run `./verify.sh --check`. The diff shows exactly that one fact. Run `./verify.sh` to restore the files.

## Limits

The proof covers everything snowballing holds after loading. It does not cover what snowballing never reads: Python comments in Mourão's files, the order of papers inside a year file, and files outside `database/` (Excel, CSV, notebooks). JSON has no tuples, so Python tuples (`alias`, `aliases`) become arrays.

<details>
<summary>Technical details for reviewers</summary>

- **Path A** (`dump.py source`) reads works from `DB` and checks each year-module binding and citation endpoint by object identity. It counts positions per citation file and parallel edges per ordered pair in load order.
- **Path B** (`dump.py json`) imports the experiment configuration but never calls `reload()` or imports `export.py`. It builds `Place`, the recorded work class via `Work.__init__` (including inline `Site`), and `Citation` with `dbindex.last_citation_file`. It checks input fields against the constructed state, so constructor defaults cannot hide a missing `display` or `Place.name`. Duplicate JSON keys, repeated node IDs and unexpected graph metadata fail.
- **Comparison**: one TSV line per named place, registry entry, work attribute or citation; values as JSON with sorted keys, so `"1"`, `1` and `true` differ. Sorting keeps duplicates. Path B uses the stored `pos` and edge `key`, so gaps and offsets show up.
- **Excluded**: drawing fields `_x`, `_y`, `_i`, `_r`, `_year_index`, `_letters` (must equal constructor defaults), source text, empty modules, runtime caches, Python object sharing, work iteration order, JSON layout.
- **Environment**: uv with the committed lockfile; snowballing pinned to `ed13bf36` with `setuptools<81` and `bibtexparser<2` for its legacy APIs.

</details>
