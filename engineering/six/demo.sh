#!/usr/bin/env bash
# Check the full study with public controls, a fresh seed and a byte-for-byte replay.
set -eu
cd "$(dirname "$0")/.."
out=$(mktemp -d)
echo "Demo files in $out"
node six/pinned.mjs cli lock "$out/plan.json" 1 "${1:-2}" control
node six/controls.mjs "$out/entries"
node six/pinned.mjs cli seal "$out/plan.json" "$out/entries" "$out/archive.json"
node six/pinned.mjs cli grade "$out/archive.json" "$out/report.json"
node six/pinned.mjs cli grade "$out/archive.json" "$out/replay.json"
cmp "$out/report.json" "$out/replay.json"
python3 six/check.py "$out/report.json"
