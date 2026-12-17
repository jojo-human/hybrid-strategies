#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export LC_ALL=C PYTHONDONTWRITEBYTECODE=1
case "$*" in
  "") uv run --locked python export.py ;;
  --check) ;;
  *) echo "Usage: $0 [--check]" >&2; exit 2 ;;
esac
mkdir -p out/verify
for slr in SLR1_Vasconcellos2017 SLR2_Silva2017 SLR3_TarhanGiray2017; do
  exp=experiment_${slr:3:1}
  base=out/verify/$slr
  uv run --locked python dump.py source "$exp" | sort > "$base.source.tsv"
  uv run --locked python dump.py json "$exp" "out/$slr.json" | sort > "$base.json.tsv"
  diff -u "$base.source.tsv" "$base.json.tsv"
  echo "$slr: identical, $(wc -l < "$base.json.tsv") lines"
done
