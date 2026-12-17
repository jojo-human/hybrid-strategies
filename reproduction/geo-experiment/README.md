# Geo experiment

An experiment, separate from the proven export: does the selection in Mourão's SLRs show a bias along geographic lines, with a world map as a rough proxy for cultural or language borders? Nothing here is read by `verify.sh`, `export.py` or `dump.py`, and nothing here changes `../out/`.

`maps.ipynb` places each paper of the citation graph (without leaves) at its first author's institution, shows the selected share per continent, and draws one world map and one Europe map per SLR.

## How the data were made

1. **Matching** (`data/matches.json`, 2026-12-17): six Claude Haiku agents looked up the 503 papers of the three graphs with the OpenAlex MCP tool `resolve_references`, by DOI where Mourão recorded one, else by authors, year and title. `match` says how: `doi`, `exact`, `likely`, `uncertain` (the resolver's ratings), `web` (found by web search, no OpenAlex work) or `none`. Not checked by hand; `liao2005a` and `qu2005a` were matched to the same work, so one of them is wrong.
2. **Institutions** (`data/places.json`): `fetch_places.py` asks the public OpenAlex API for the authorships of the matched works and the country and coordinates of their institutions. Rerun with `python3 fetch_places.py`; OpenAlex data change over time.
3. **Country shapes**: `data/ne_110m_admin_0_countries.geojson` from [Natural Earth](https://www.naturalearthdata.com/) (public domain), 1:110m.

## Limits

- 324 of 503 papers have a place. The rest are mostly books, standards, reports and old papers, for which OpenAlex has no institution.
- An institution is where OpenAlex puts the author for this work, not necessarily the author's culture or language.
- The first author stands for the whole paper; co-authors elsewhere are not shown.
- The numbers per continent are small; a difference in the selected share is a hint, not a test.
