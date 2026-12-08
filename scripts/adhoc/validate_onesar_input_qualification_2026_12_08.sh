#!/bin/bash
# Task 8339 retained-input qualification validation recipe, authored before execution.
# Derived from Task 8289's reviewed recipe in PR1939 at 51dd7a1e17deb8f6603b5148adf3d8da1ac64636:
# scripts/adhoc/validate_approved_roadmap_2026_12_08.sh
# Source SHA-256: 0c258aee1b66ad5a53671f4d4960e46759a580ac80856c18b43b9bd031fd7800
# Invoke from an allowlisted reviewed worktree root with a fresh canonical evidence directory.
# Existing locked dependencies only; no native structural tool or scientific run.
set -euo pipefail
REPO_ROOT=$(CDPATH= cd -P -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd -P)
if test "$(pwd -P)" != "$REPO_ROOT"; then
    printf '%s\n' 'Refusing validation outside the physical owning worktree root.' >&2
    exit 2
fi
evidence="$1"
test -d "$evidence"
test ! -e "$evidence/full-validation.log"
test ! -e "$evidence/timings"
test ! -e .orchestration
case "$(git branch --show-current)" in
    feat/onesar-retained-input-qualification-2026-12-08)
        ;;
    *)
        printf '%s\n' 'Refusing validation outside the approved 1SAR input qualification branch.' >&2
        exit 2
        ;;
esac
date -u > "$evidence/start.txt"
if PROTSTRUCT_STAGE4_RENDER_REQUIRED=1 \
   PROTSTRUCT_CI_TIMINGS_DIR="$evidence/timings" \
   SLIDES_DIAGNOSTICS_DIR="$evidence/gate-slides-diagnostics" \
   UV_OFFLINE=1 uv run --locked --extra benchmark --extra slides -- \
   bash scripts/validate.sh > "$evidence/full-validation.log" 2>&1; then
    gate_status=0
else
    gate_status=$?
fi
printf '%s\n' "$gate_status" > "$evidence/full-validation.exit"
date -u > "$evidence/full-validation-finished.txt"
test "$gate_status" = 0
if SLIDES_DIAGNOSTICS_DIR="$evidence/explicit-slides-diagnostics" \
   UV_OFFLINE=1 uv run --locked --extra benchmark --extra slides -- \
   python scripts/test_slides_2026_11_06.py > "$evidence/explicit-slides.log" 2>&1; then
    slides_status=0
else
    slides_status=$?
fi
printf '%s\n' "$slides_status" > "$evidence/explicit-slides.exit"
date -u > "$evidence/explicit-slides-finished.txt"
test "$slides_status" = 0
date -u > "$evidence/complete.txt"
