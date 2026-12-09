#!/usr/bin/env bash
# Task 8389. Retrospective relocation of exact, already retained helper bytes;
# this is not evidence that a new snapshot preceded the historical executions.
# Usage: bash .../2026_12_08_preserve_t05_package_sources.sh BASELINE_ROOT CANDIDATE_ROOT
set -euo pipefail
test "$#" -eq 2
baseline=$1
candidate=$2
destination="$candidate/scripts/adhoc/source_history/t05_common_2026_12_06/scripts"
test ! -e "$destination"
printf '%s  %s\n' \
  '070003e008a24d825326006ff6adaec14116bbeb9f336a4949612fd6bfb0c4a6' "$baseline/scripts/onesar_probe_observer.py" \
  '5605a1294a769114cb87b0c4abf7ce62bce5849cd0ea0a0b3d3c128570313d54' "$baseline/scripts/onesar_t05_native_population.py" | shasum -a 256 -c -
mkdir -p "$destination"
cp -p "$baseline/scripts/onesar_probe_observer.py" "$destination/onesar_probe_observer.py.source"
cp -p "$baseline/scripts/onesar_t05_native_population.py" "$destination/onesar_t05_native_population.py.source"
cmp "$baseline/scripts/onesar_probe_observer.py" "$destination/onesar_probe_observer.py.source"
cmp "$baseline/scripts/onesar_t05_native_population.py" "$destination/onesar_t05_native_population.py.source"
shasum -a 256 "$destination"/*.source
