#!/usr/bin/env bash
# Task 8385: preserve selected official build/resource documentation and its
# acquisition metadata. No scientific input, credential, or email is transmitted.
# Usage: bash scripts/adhoc/2026_12_08_package_source_evidence.sh NEW_OUTPUT_DIR
set -euo pipefail
test "$#" -eq 1
out=$1
test ! -e "$out"
mkdir -p "$out"
while IFS='|' read -r key provider url; do
  acquired=$(date -u '+%Y-%m-%dT%H:%M:%SZ')
  curl --fail --silent --show-error --location "$url" -o "$out/$key.html"
  test -s "$out/$key.html"
  jq -n --arg provider "$provider" --arg dataset "$key" --arg acquired "$acquired" \
    '{provider:$provider,dataset:$dataset,dataset_version:"",retrieved_at:$acquired,
      source_modified_at:null,request:{method:"GET",parameters:{format:"html"},
      body_sha256:null,summary:"Official public build or Python resource documentation"}}' \
    > "$out/$key.provenance.json"
  printf '%s\t%s\n' "$key" "$url" >> "$out/sources.tsv"
done <<'SOURCES'
packaging-projects|Python Packaging Authority|https://packaging.python.org/en/latest/tutorials/packaging-projects/
hatch-build|Hatch|https://hatch.pypa.io/latest/config/build/
hatch-wheel|Hatch|https://hatch.pypa.io/latest/plugins/builder/wheel/
python311-resources|Python Software Foundation|https://docs.python.org/3.11/library/importlib.resources.html
SOURCES
(cd "$out" && shasum -a 256 ./*.html ./*.provenance.json sources.tsv > SHA256SUMS)
