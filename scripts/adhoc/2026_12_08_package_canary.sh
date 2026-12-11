#!/usr/bin/env bash
# Task 8387: one installed-wheel acceptance canary before the platform matrix.
# Inputs: source checkout, built wheel, exact interpreter, NEW durable root.
# Copies the already retained owned control; no native measurement is repeated.
set -euo pipefail
test "$#" -eq 4
source_root=$1
wheel=$2
interpreter=$3
canary_root=$4
test ! -e "$canary_root"
mkdir -p "$canary_root"
uv venv --python "$interpreter" "$canary_root/environment" > "$canary_root/venv.log" 2>&1
uv pip install --python "$canary_root/environment/bin/python" "$wheel" > "$canary_root/install.log" 2>&1
cp "$source_root/scripts/adhoc/package_smoke_2026_12_08.py" "$canary_root/acceptance.py"
cp -R "$source_root/data/coscientists/openscientist/retained_1sar_t05_population_2026_12_06_phantom_control01" "$canary_root/retained-control"
shasum -a 256 "$wheel" "$canary_root/acceptance.py" > "$canary_root/inputs.sha256"
cd "$canary_root"
env -u PYTHONPATH "$canary_root/environment/bin/python" -I "$canary_root/acceptance.py" \
  --source-root "$source_root" --output-dir "$canary_root/base-results" \
  --t05-evidence "$canary_root/retained-control" \
  --manifest-sha256 769d1e2891b67fcb264c12f990dae523fccfe21d727ddcf067ab41d6d31cfad3 \
  > "$canary_root/smoke.stdout" 2> "$canary_root/smoke.stderr"
test -s "$canary_root/base-results/acceptance.json"
