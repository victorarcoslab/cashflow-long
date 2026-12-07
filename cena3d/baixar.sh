#!/bin/bash
# baixa os artefatos de uma rodada do cena3d: baixar.sh <run_id> <destino>
set -e
R=$1; D=$2; mkdir -p "$D"
gh api "repos/victorarcoslab/cashflow-long/actions/runs/$R/artifacts?per_page=100" --jq '.artifacts[] | [.id,.name] | @tsv' | while IFS=$'\t' read -r id name; do
  [ -f "$D/$name.zip" ] && continue
  gh api "repos/victorarcoslab/cashflow-long/actions/artifacts/$id/zip" > "$D/$name.zip.part" && mv "$D/$name.zip.part" "$D/$name.zip"
  (cd "$D" && unzip -q -o "$name.zip")
done
