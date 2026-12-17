"""Export Mourão's SLR data losslessly as NetworkX node-link JSON.

Reads with Pimentel's snowballing through Mourão's own database module, as his notebooks do.
Every attribute is kept as its raw value; only the drawing coordinates that snowballing sets in
Work.__init__ (RUNTIME) and "metakey" (= node id) are left out. Also taken from snowballing:
year files per work (work_files), position of each citation in its file (pos), and all places
from places.py (graph.places).

Usage: uv run python export.py   (writes out/SLR{1,2,3}_*.json)
"""
import json
import sys
import warnings
from pathlib import Path

import networkx as nx

warnings.filterwarnings("ignore")  # deprecation warnings from snowballing

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(__file__).resolve().parent / "out"
SLRS = {"SLR1_Vasconcellos2017": "experiment_1", "SLR2_Silva2017": "experiment_2", "SLR3_TarhanGiray2017": "experiment_3"}


def load(experiment):
    """Load one experiment with snowballing: (dict varname -> Work, list of Citation)."""
    from snowballing import operations

    for name in [m for m in sys.modules if m == "database" or m.startswith("database.")]:
        del sys.modules[name]  # snowballing keeps global state: drop the previous experiment
    operations.WORK_CACHE.clear()
    sys.path[:] = [p for p in sys.path if not p.startswith(str(ROOT / "experiments"))]
    sys.path.insert(0, str(ROOT / "experiments" / experiment))
    import database  # noqa: F401  Mourão's configuration, points snowballing at his files

    operations.reload()
    return {w.metakey: w for _, w in operations.load_work_map_all_years()}, operations.load_citations()


RUNTIME = {"_x", "_y", "_i", "_r", "_year_index", "_letters", "metakey"}


def attrs(obj):
    from snowballing.models import Place, Work

    def raw(v):
        if isinstance(v, Place):
            return vars(v)
        if isinstance(v, Work):  # reference to a work: its key; without a key (Site): the object itself
            return getattr(v, "metakey", None) or {"class": type(v).__name__, **attrs(v)}
        return v

    return {k: raw(v) for k, v in vars(obj).items() if k not in RUNTIME}


def to_graph(slr, experiment, works, citations):
    from snowballing import operations

    places = {name: vars(p) for name, p in operations.load_places_vars()}
    g = nx.MultiDiGraph(slr=slr, experiment=experiment, places=places, unkeyed_citations=[])
    files = {}
    for fname in sorted(operations.WORK_CACHE):
        for key, _ in operations.load_work_map(fname):
            files.setdefault(key, []).append("work/" + fname)
    for key, w in works.items():
        g.add_node(key, **{"class": type(w).__name__, "work_files": files[key]}, **attrs(w))
    pos = {}
    for c in citations:  # Citation(work, citation): work cites citation; order = load order
        a = attrs(c)
        a["pos"] = pos[c._citations_file] = pos.get(c._citations_file, -1) + 1
        source, target = a.pop("work"), a.pop("citation")
        if isinstance(target, str):
            g.add_edge(source, target, **a)
        else:
            g.graph["unkeyed_citations"].append({"work": source, "citation": target, **a})
    return g


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for slr, experiment in SLRS.items():
        g = to_graph(slr, experiment, *load(experiment))
        data = nx.node_link_data(g, edges="edges")
        (OUT / f"{slr}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        print(slr, g.number_of_nodes(), "nodes,", g.number_of_edges(), "edges,", len(g.graph["unkeyed_citations"]), "unkeyed")
