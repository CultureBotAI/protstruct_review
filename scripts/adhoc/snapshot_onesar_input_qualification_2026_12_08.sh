#!/bin/bash
# Task 8339 retained-input qualification candidate snapshot, authored before execution.
# Derived from Task 8292's reviewed recipe in PR1939 at 51dd7a1e17deb8f6603b5148adf3d8da1ac64636:
# scripts/adhoc/snapshot_approved_roadmap_2026_12_08.sh
# Source SHA-256: d9e79443a3927185d33d685dd18cd85402b238615a8ec9ad4bd821fc381c4418
# Invoke from an allowlisted reviewed worktree root with a fresh, empty evidence directory.
set -euo pipefail
REPO_ROOT=$(CDPATH= cd -P -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd -P)
if test "$(pwd -P)" != "$REPO_ROOT"; then
    printf '%s\n' 'Refusing snapshot outside the physical owning worktree root.' >&2
    exit 2
fi
evidence="$1"
test -d "$evidence"
test ! -L "$evidence"
evidence_entry_marker=$(find "$evidence" -mindepth 1 -maxdepth 1 -exec printf '%s' occupied \; -quit)
if test -n "$evidence_entry_marker"; then
    printf '%s\n' 'Refusing snapshot output into a nonempty evidence directory.' >&2
    exit 2
fi
case "$(git branch --show-current)" in
    feat/onesar-retained-input-qualification-2026-12-08)
        ;;
    *)
        printf '%s\n' 'Refusing snapshot outside the approved 1SAR input qualification branch.' >&2
        exit 2
        ;;
esac
test "$(git rev-parse HEAD)" = 638682d7ce0ffba622a2ebf2bf8f7639fa9d2178
date -u > "$evidence/start.txt"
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
