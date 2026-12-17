"""Dump snowballing objects from source experiment_N or json experiment_N out/SLR*.json."""
import json
import sys
import warnings
from collections import Counter
from pathlib import Path

_, mode, experiment, *args = sys.argv
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments" / experiment))
warnings.filterwarnings("ignore", module="snowballing")
import database  # noqa: F401  Configure snowballing before importing its models.
from snowballing import dbindex, models, operations

DRAWING = {"_x": 0, "_y": 0, "_i": -1, "_r": 20, "_year_index": -1, "_letters": 5}


def place_attrs(p):
    if not isinstance(p, models.Place):
        raise TypeError(type(p))
    return vars(p)


def js(obj):
    return json.dumps(obj, default=place_attrs, sort_keys=True, ensure_ascii=False, allow_nan=False)


def check(actual, expected):
    if js(actual) != js(expected):  # Python equality conflates True, 1 and 1.0.
        raise ValueError(f"Expected {js(expected)}, got {js(actual)}")


def fields(w):
    attrs = vars(w).copy()
    check({k: attrs.pop(k) for k in DRAWING}, DRAWING)
    return {"class": type(w).__name__, **attrs}


def dump(places, registered, works, files, citations):
    def out(kind, *cols):
        print(kind, *map(js, cols), sep="\t")

    def ref(w):
        if not hasattr(w, "metakey"):
            return fields(w)
        if works[w.metakey] is not w:
            raise ValueError(f"Conflicting citation endpoint {w.metakey}")
        return w.metakey

    names = unique((id(p), name) for name, p in places.items())
    for name, p in places.items():
        out("place", name, p)
    for i, p in enumerate(registered):
        out("registered_place", i, names.get(id(p), p))
    for key, w in works.items():
        attrs = fields(w)
        check(attrs.pop("metakey"), key)
        out("work", key, "work_files", files[key])
        for k, v in attrs.items():
            out("work", key, k, v)
    for c, pos, key in citations:
        attrs = dict(vars(c), work=ref(c.work), citation=ref(c.citation))
        out("citation", c._citations_file, pos, key, attrs)


def unique(pairs):
    result = {}
    for k, v in pairs:
        if k in result:
            raise ValueError(f"Duplicate key {k!r}")
        result[k] = v
    return result


def from_source():
    operations.reload()
    works = unique((w.metakey, w) for w in operations.load_work())
    files = {}
    # Inspect the loaded modules directly. load_work_map() would reassign metakey.
    for year, module in sorted(operations.WORK_CACHE.items()):
        for key, w in vars(module).items():
            if not isinstance(w, models.Work):
                continue
            if works[key] is not w:
                raise ValueError(f"Conflicting work {key} in {year}")
            files.setdefault(key, []).append("work/" + year)

    positions, keys = Counter(), Counter()
    citations = []
    for c in operations.load_citations():
        pair = (c.work.metakey, getattr(c.citation, "metakey", None))
        citations.append((c, positions[c._citations_file], keys[pair] if pair[1] is not None else None))
        positions[c._citations_file] += 1
        keys[pair] += 1
    return dict(operations.load_places_vars()), models.DB.places(), works, files, citations


def from_json(filename):
    path = Path(filename)
    data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)
    graph, nodes, edges = data.pop("graph"), data.pop("nodes"), data.pop("edges")
    check(data, {"directed": True, "multigraph": True})

    def place(attrs):
        p = models.Place(**attrs)
        check(p, attrs)  # Place can supply a missing name.
        return p

    def work(attrs):
        rest = attrs.copy()
        cls = getattr(models, rest.pop("class"))
        if not issubclass(cls, models.Work) or "metakey" in rest:
            raise ValueError(f"Invalid work {attrs}")
        if "place" in rest:
            rest["place"] = place(rest["place"])
        w = cls.__new__(cls)
        models.Work.__init__(w, **rest)
        check(fields(w), attrs)  # Work can supply a missing display.
        return w

    places = {name: place(p) for name, p in graph.pop("places").items()}
    registry = graph.pop("registered_places")
    unkeyed = graph.pop("unkeyed_citations")
    check(graph, {"slr": path.stem, "experiment": experiment})
    if not all(isinstance(a, list) for a in (registry, nodes, edges, unkeyed)):
        raise ValueError("Expected arrays for registered_places, nodes, edges and unkeyed_citations")
    registered = [places[p] if isinstance(p, str) else place(p) for p in registry]
    files, works = {}, {}
    for key, node in unique((n.pop("id"), n) for n in nodes).items():
        files[key] = node.pop("work_files")
        works[key] = work(node)
        works[key].metakey = key

    citations = []
    for keyed, records in ((True, edges), (False, unkeyed)):
        for edge in records:
            source = works[edge.pop("source" if keyed else "work")]
            target = works[edge.pop("target")] if keyed else work(edge.pop("citation"))
            key = edge.pop("key") if keyed else None
            pos = edge.pop("pos")
            dbindex.last_citation_file = edge.pop("_citations_file")
            c = models.Citation(source, target, **edge)
            check(sorted(vars(c)), sorted([*edge, "work", "citation", "_citations_file"]))
            citations.append((c, pos, key))
    return places, registered, works, files, citations


dump(*{"source": from_source, "json": from_json}[mode](*args))
