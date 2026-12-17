"""Fetch the institutions of the matched papers, with country and coordinates, from the public OpenAlex API.

Input: data/matches.json, one entry per paper in the citation graph (without leaves): which OpenAlex work it is
and how sure the match is. The matches were made by Claude Haiku agents with the OpenAlex MCP tool
resolve_references (DOI where Mourão recorded one, else title, authors and year); see README.md.
Output: data/places.json, the same entries with the institutions of all authors of the work.
"""
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

DATA = Path(__file__).parent / "data"


def get(path, ids, select):
    out = []
    for i in range(0, len(ids), 50):  # the API takes up to 50 ids OR-ed in one filter
        query = urllib.parse.urlencode({"filter": "openalex_id:" + "|".join(ids[i:i + 50]), "select": select, "per-page": 50})
        request = urllib.request.Request(f"https://api.openalex.org/{path}?{query}", headers={"User-Agent": "slr-reproduction-script"})
        with urllib.request.urlopen(request, timeout=60) as f:
            out += json.load(f)["results"]
        time.sleep(0.2)
    return out


def short(url):
    return url.rsplit("/", 1)[-1]


def main():
    matches = json.loads((DATA / "matches.json").read_text())
    works = {short(w["id"]): w for w in get("works", sorted({m["openalex_id"] for m in matches if m["openalex_id"]}), "id,authorships")}
    ids = sorted({short(i["id"]) for w in works.values() for a in w["authorships"] for i in a["institutions"] if i.get("id")})
    institutions = {short(i["id"]): i for i in get("institutions", ids, "id,display_name,country_code,geo")}
    places = []
    for m in matches:
        found, seen = [], set()
        for a in works.get(m["openalex_id"] or "", {}).get("authorships", []):
            for i in a["institutions"]:
                key = short(i["id"]) if i.get("id") else None
                if key and key not in seen:
                    seen.add(key)
                    inst = institutions.get(key, {})
                    geo = inst.get("geo") or {}
                    found.append({"openalex_id": key, "name": inst.get("display_name", i.get("display_name")),
                                  "country_code": inst.get("country_code"), "city": geo.get("city"),
                                  "lat": geo.get("latitude"), "lon": geo.get("longitude"),
                                  "first_author": a.get("author_position") == "first"})
        places.append({**m, "institutions": found})
    (DATA / "places.json").write_text(json.dumps(places, indent=1, ensure_ascii=False) + "\n")
    print(f"{len(works)} works, {len(institutions)} institutions, "
          f"{sum(1 for p in places if any(i['lat'] is not None for i in p['institutions']))} of {len(places)} papers placed")


if __name__ == "__main__":
    main()
