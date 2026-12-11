#!/bin/bash
# Task 8385: bounded continuation of snapshot_approved_roadmap_2026_12_08.sh.
# New approved branches/base only; preserve literal links and all candidate files.
# Run from the physical owning worktree; supply a NEW canonical evidence directory.
set -euo pipefail
test "$#" -eq 1
REPO_ROOT=$(CDPATH= cd -P -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd -P)
test "$(pwd -P)" = "$REPO_ROOT"
case "$(git branch --show-current)" in
  docs/refinement-case-deck-2026-12-08|feat/informational-beta-package-2026-12-08|feat/refinement-job-pilot-2026-12-08) ;;
  *) printf '%s\n' 'Refusing an unassigned branch.' >&2; exit 2 ;;
esac
git merge-base --is-ancestor f712398303dd4de02c00382bb55789d6c57a9361 HEAD
evidence=$1
test ! -e "$evidence"
mkdir -p "$evidence"
date -u > "$evidence/start.txt"
git rev-parse HEAD > "$evidence/head.txt"
git branch --show-current > "$evidence/branch.txt"
git status --short --untracked-files=all > "$evidence/status.txt"
git diff --binary > "$evidence/tracked.diff"
git diff --check
git ls-files --cached --others --exclude-standard -z > "$evidence/candidate.paths0"
LC_ALL=C sort -zu "$evidence/candidate.paths0" > "$evidence/candidate.sorted.paths0"
: > "$evidence/candidate.sha256"
: > "$evidence/symlinks.tsv"
while IFS= read -r -d '' path; do
  if test -L "$path"; then
    printf '%s\t%s\n' "$path" "$(readlink "$path")" >> "$evidence/symlinks.tsv"
  elif test -f "$path"; then
    shasum -a 256 "$path" >> "$evidence/candidate.sha256"
  else
    printf 'Unsupported candidate path: %s\n' "$path" >&2
    exit 1
  fi
done < "$evidence/candidate.sorted.paths0"
shasum -a 256 "$evidence/tracked.diff" "$evidence/candidate.sha256" "$evidence/symlinks.tsv" > "$evidence/receipt.sha256"
date -u > "$evidence/complete.txt"
