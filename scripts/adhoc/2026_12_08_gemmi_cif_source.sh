#!/usr/bin/env bash
# Task 8393: retain the selected public Gemmi CIF API documentation after the
# shared catalog returned no entry. Input: NEW durable output directory.
# Output: exact HTML, acquisition metadata, URL and checksums; no scientific run.
set -euo pipefail
test "$#" -eq 1
out=$1
test ! -e "$out"
mkdir -p "$out"
url=https://gemmi.readthedocs.io/en/latest/cif.html
acquired=$(date -u '+%Y-%m-%dT%H:%M:%SZ')
curl --fail --silent --show-error --location "$url" -o "$out/gemmi-cif.html"
test -s "$out/gemmi-cif.html"
jq -n --arg acquired "$acquired" \
  '{provider:"Gemmi",dataset:"CIF parser documentation",dataset_version:"0.7.6-dev documentation",retrieved_at:$acquired,source_modified_at:null,request:{method:"GET",parameters:{format:"html"},body_sha256:null,summary:"Official CIF read_string and column access API; installed locked version checked separately"}}' \
  > "$out/provenance.json"
printf '%s\n' "$url" > "$out/source-url.txt"
(cd "$out" && shasum -a 256 gemmi-cif.html provenance.json source-url.txt > SHA256SUMS)
