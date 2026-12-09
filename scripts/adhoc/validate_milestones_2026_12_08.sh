#!/bin/bash
# Task 8385: bounded continuation of validate_approved_roadmap_2026_12_08.sh.
# Locked benchmark + required Stage4 rendering once; explicit historical slides.
# No scientific/native tool invocation. Outputs are never overwritten.
set -euo pipefail
test "$#" -eq 1
REPO_ROOT=$(CDPATH= cd -P -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd -P)
test "$(pwd -P)" = "$REPO_ROOT"
case "$(git branch --show-current)" in
  docs/refinement-case-deck-2026-12-08|feat/informational-beta-package-2026-12-08|feat/refinement-job-pilot-2026-12-08) ;;
  *) printf '%s\n' 'Refusing an unassigned branch.' >&2; exit 2 ;;
esac
evidence=$1
test -d "$evidence"
test ! -L "$evidence"
test -f "$evidence/complete.txt"
test ! -e "$evidence/full-validation.log"
test ! -e "$evidence/timings"
test ! -e .orchestration
shasum -a 256 -c "$evidence/candidate.sha256" > "$evidence/pre-gate-source-check.log"
date -u > "$evidence/validation-start.txt"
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
shasum -a 256 -c "$evidence/candidate.sha256" > "$evidence/post-gate-source-check.log"
date -u > "$evidence/validation-complete.txt"
