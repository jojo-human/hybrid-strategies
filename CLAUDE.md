# mourao-2017-reproduction

Fork `jojo-human/hybrid-strategies` mit Export von Mourãos SLR-Daten (Aufgabe Code-05 im Vault). Teil von `literature-review` (siehe `../README.md`).

@reproduction/README.md

## Git

- **Direkt auf `master` committen und pushen** (`sidekick git push origin master`). Ausdrückliche Ausnahme von der globalen Regel, nur für dieses Repo.
- `upstream` = gems-uff/hybrid-strategies. Mourãos Dateien nicht ändern; `git diff upstream/master -- experiments` muss leer bleiben.

## Regeln

- Kein Rückweg JSON → Mourãos Python-Format.
- Nach jeder Änderung `reproduction/verify.sh` laufen lassen; der `diff` muss leer sein. `dump.py` darf nichts aus `export.py` importieren.
- Ergebnisse an die Session `notes`; Abnehmer des JSON ist `jabref-slr` (Java-Importer, Kalibrier-Adapter Code-07).
