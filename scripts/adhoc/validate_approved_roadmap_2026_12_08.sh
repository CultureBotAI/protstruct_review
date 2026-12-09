#!/bin/bash
# Task 8289 final validation recipe, authored 2026-12-08 before execution.
# Adapted from Task 8227's retained recipe:
# scripts/adhoc/source_history/2026_12_06_t05_final_validation.sh.source
# Source SHA-256: 2e3a0b0ba567c4b5569d8cc5cc64e19a37c609f790745c0b6a9b94f20155cf55
# Invoke from an allowlisted reviewed worktree root with a fresh canonical evidence directory.
# Existing locked dependencies only; no native structural tool or scientific run.
# Task 8321: integration uses an exact reviewed W2 precommit dependency overlay.
# The overlay does not establish a committed or merged resource delivery.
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
    docs/current-presentation-2026-12-08|feat/assessment-first-use-2026-12-08|docs/development-qualification-2026-12-08|feat/retained-job-agent-interface-2026-12-08)
        ;;
    *)
        printf '%s\n' 'Refusing validation outside the four approved roadmap branches.' >&2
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
