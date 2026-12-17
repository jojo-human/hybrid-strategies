#!/usr/bin/env bash
# Export, then prove: path A (Mourão's files -> snowballing) and path B (-> JSON -> snowballing)
# must be byte-identical (diff).
set -euo pipefail
cd "$(dirname "$0")"
export LC_ALL=C
uv run python export.py
mkdir -p out/verify
for pair in SLR1_Vasconcellos2017:experiment_1 SLR2_Silva2017:experiment_2 SLR3_TarhanGiray2017:experiment_3; do
  slr=${pair%%:*} exp=${pair##*:}
  uv run python dump.py source "$exp" | sort > "out/verify/$slr.source.tsv"
  uv run python dump.py json "$exp" "out/$slr.json" | sort > "out/verify/$slr.json.tsv"
  diff -u "out/verify/$slr.source.tsv" "out/verify/$slr.json.tsv"
  echo "$slr: identical, $(wc -l < "out/verify/$slr.json.tsv") lines"
done
