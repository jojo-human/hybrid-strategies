"""Print the state of snowballing objects in the comparison format, one fact per line.

  uv run python dump.py source experiment_3                    path A: Mourão's files -> snowballing
  uv run python dump.py json experiment_3 out/SLR3_….json       path B: JSON -> snowballing objects

Both paths end in the same snowballing classes and the same output (dump). Path B builds the
objects with snowballing's constructors (Place, Work.__init__, Citation) and uses nothing from export.py.
Lines (tab-separated, values as JSON): place <name> <attrs> | work <varname> <attr> <value>
| citation <file> <pos> <attrs>. Left out: drawing coordinates from Work.__init__ and metakey.
"""
import json
import sys
import warnings

warnings.filterwarnings("ignore")
mode, experiment = sys.argv[1], sys.argv[2]
sys.path.insert(0, f"../experiments/{experiment}")
import database  # noqa: E402,F401  Mourão's configuration (classes such as WorkSnowball)
from snowballing import dbindex, models, operations  # noqa: E402

SKIP = {"_x", "_y", "_i", "_r", "_year_index", "_letters", "metakey"}


def dump(places, works, files, citations):
    def value(v):
        if isinstance(v, models.Place):
            return vars(v)
        if isinstance(v, (list, tuple)):  # JSON has no tuples: equal means equal content
            return [value(x) for x in v]
        if isinstance(v, models.Work):
            return getattr(v, "metakey", None) or {"class": type(v).__name__, **fields(v)}
        return v

    def fields(obj):
        return {k: value(v) for k, v in vars(obj).items() if k not in SKIP}

    out = lambda *cols: print(*cols, sep="\t")
    js = lambda v: json.dumps(v, ensure_ascii=False, sort_keys=True)
    for name, p in places:
        out("place", name, js(vars(p)))
    for key, w in works.items():
        out("work", key, "class", js(type(w).__name__))
        out("work", key, "work_files", js(sorted(files[key])))
        for k, v in fields(w).items():
            out("work", key, k, js(v))
    pos = {}
    for c in citations:
        pos[c._citations_file] = pos.get(c._citations_file, -1) + 1
        out("citation", c._citations_file, pos[c._citations_file], js(fields(c)))


def from_source():
    operations.reload()
    files = {}
    for year in operations.WORK_CACHE:
        for key, _ in operations.load_work_map(year):
            files.setdefault(key, []).append("work/" + year)
    works = dict(operations.load_work_map_all_years())
    return list(operations.load_places_vars()), works, files, operations.load_citations()


def from_json(path):
    data = json.load(open(path, encoding="utf-8"))

    def work(d, key=None):
        cls = getattr(models, d["class"])
        rest = {k: models.Place(**v) if k == "place" else v for k, v in d.items() if k not in ("id", "class", "work_files")}
        w = cls.__new__(cls)
        models.Work.__init__(w, rest.pop("year"), rest.pop("name"), **rest)
        if key:
            w.metakey = key
        return w

    works = {n["id"]: work(n, n["id"]) for n in data["nodes"]}
    files = {n["id"]: n["work_files"] for n in data["nodes"]}
    edges = [{"work": e["source"], "citation": e["target"], **e} for e in data["edges"]]
    raw = sorted(edges + data["graph"]["unkeyed_citations"], key=lambda c: (c["_citations_file"], c["pos"]))
    citations = []
    for c in raw:  # as in Mourão's citation files: set the file first, then Citation(...)
        dbindex.last_citation_file = c["_citations_file"]
        target = works[c["citation"]] if isinstance(c["citation"], str) else work(c["citation"])
        rest = {k: v for k, v in c.items() if k not in ("work", "citation", "source", "target", "key", "pos", "_citations_file")}
        citations.append(models.Citation(works[c["work"]], target, **rest))
    places = [(name, models.Place(**p)) for name, p in data["graph"]["places"].items()]
    return places, works, files, citations


dump(*(from_source() if mode == "source" else from_json(sys.argv[3])))
