"""Run with uv run python export.py to export all three SLRs as NetworkX node-link JSON."""
import json
import subprocess
import sys
import warnings
from collections import Counter
from pathlib import Path

import networkx as nx

HERE = Path(__file__).resolve().parent
SLRS = ("SLR1_Vasconcellos2017", "SLR2_Silva2017", "SLR3_TarhanGiray2017")
RUNTIME = {"_x", "_y", "_i", "_r", "_year_index", "_letters", "metakey"}


def work(w, **metadata):
    attrs = {k: v for k, v in vars(w).items() if k not in RUNTIME}
    return {"class": type(w).__name__, **metadata, **attrs}


def export(slr, experiment):
    sys.path.insert(0, str(HERE.parent / "experiments" / experiment))
    warnings.filterwarnings("ignore", module="snowballing")
    import database  # noqa: F401  Configure snowballing before importing its models.
    from snowballing import models, operations

    operations.reload()
    places = dict(operations.load_places_vars())
    names = {id(p): name for name, p in places.items()}
    # A reassignment in places.py leaves the earlier object in DB without a name.
    registered = [names.get(id(p), p) for p in models.DB.places()]
    unkeyed = []
    g = nx.MultiDiGraph(slr=slr, experiment=experiment, places=places,
                        registered_places=registered, unkeyed_citations=unkeyed)

    files = {}
    for year in sorted(operations.WORK_CACHE):
        for key, _ in operations.load_work_map(year):
            files.setdefault(key, []).append("work/" + year)
    for key, w in operations.load_work_map_all_years():
        g.add_node(key, **work(w, work_files=files[key]))

    positions = Counter()
    for c in operations.load_citations():
        attrs = vars(c).copy()
        source = attrs.pop("work").metakey
        target = attrs.pop("citation")
        pos = positions[c._citations_file]
        positions[c._citations_file] += 1
        if hasattr(target, "metakey"):
            g.add_edge(source, target.metakey, **attrs, pos=pos)
        else:
            unkeyed.append(dict(work=source, citation=work(target), **attrs, pos=pos))

    data = nx.node_link_data(g, edges="edges")
    path = HERE / "out" / f"{slr}.json"
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(data, default=vars, ensure_ascii=False, allow_nan=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    if len(sys.argv) == 1:  # Each experiment needs fresh snowballing globals and database modules.
        for i, slr in enumerate(SLRS, 1):
            subprocess.run([sys.executable, "-B", __file__, slr, f"experiment_{i}"], check=True)
    else:
        export(*sys.argv[1:])
