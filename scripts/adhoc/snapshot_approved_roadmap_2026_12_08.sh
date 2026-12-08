#!/bin/bash
# Task 8292 post-review candidate snapshot, authored 2026-12-08 before execution.
# Adapted from Task 8241's retained recipe:
# scripts/adhoc/source_history/2026_12_07_t05_pr1923_candidate.sh.source
# Source SHA-256: 3c493e23d7f76c8d4a5e78e2def11db7cc4b29743cdf30c03fdb5aa37fbdad9f
# Invoke from an allowlisted reviewed worktree root with a fresh, empty evidence directory.
# Task 8321: the integration snapshot at 638682d7 used the reviewed W2 precommit overlay.
# That overlay did not establish a committed or merged resource delivery.
# Task 8353: the #1945 correction also accepts the exact published integration head 11296ca3.
# Its resource dependency is committed; this does not imply a resource or integration merge.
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
snapshot_branch=$(git branch --show-current)
case "$snapshot_branch" in
    docs/current-presentation-2026-12-08|feat/assessment-first-use-2026-12-08|docs/development-qualification-2026-12-08|feat/retained-job-agent-interface-2026-12-08)
        ;;
    *)
        printf '%s\n' 'Refusing snapshot outside the four approved roadmap branches.' >&2
        exit 2
        ;;
esac
snapshot_head=$(git rev-parse HEAD)
if test "$snapshot_head" != 638682d7ce0ffba622a2ebf2bf8f7639fa9d2178; then
    test "$snapshot_branch" = feat/retained-job-agent-interface-2026-12-08
    test "$snapshot_head" = 11296ca3bf542cc651b374e9e26be2e5aee3ab20
fi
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
