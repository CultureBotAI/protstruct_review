#!/usr/bin/env bash
# Manual, fixed controls for Task 8466 / #1988 / #1989. No native data is used.
# Usage: bash path/to/run_guard_controls.sh /absolute/fresh/output /absolute/locked/python
# Supply Python 3.12 from the already-synchronized locked benchmark environment.
# The output parent must exist in persistent storage; this recipe never cleans up.
# The archived candidate's known citation defect is retained. Its positive citation
# test is deliberately excluded; the citation-substitution refusal is exercised.
set -euo pipefail
umask 077

die() { printf 'REFUSED: %s\n' "$*" >&2; exit 1; }
[[ $# == 2 ]] || die 'expected a fresh absolute output directory and an explicit locked Python executable'
OUTPUT_ROOT=$1
LOCKED_PYTHON=$2
[[ $OUTPUT_ROOT == /* && $LOCKED_PYTHON == /* ]] || die 'both arguments must be absolute paths'
[[ -x $LOCKED_PYTHON && ! -d $LOCKED_PYTHON ]] || die 'the supplied Python is not executable'
case "$OUTPUT_ROOT" in
    */|*/.|*/..) die 'output must name a new directory, without a trailing slash or dot component' ;;
esac
OUTPUT_PARENT=$(cd -- "$(dirname -- "$OUTPUT_ROOT")" && pwd -P)
OUTPUT_ROOT="$OUTPUT_PARENT/$(basename -- "$OUTPUT_ROOT")"
case "$OUTPUT_ROOT" in
    /tmp/*|/private/tmp/*|/var/folders/*|/private/var/folders/*)
        die 'use persistent repository evidence or agent-work storage, not temporary storage' ;;
esac
ARCHIVE_DIR=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
REPO_ROOT=$(cd -- "$ARCHIVE_DIR/../../../.." && pwd -P)
HELPER_REL=scripts/adhoc/check_control_baseline_identities_2026_12_12.py
TEST_REL=scripts/test_control_baseline_identities.py
RECORD_REL=ref/research/data/control_baseline_identities_2026-12-12.json
HELPER_PIN=785bf8c2a7a308c72ef55df02dcbed90af9edccb787b4ce44542f1bf19999883
TEST_PIN=74c02c0c726eac2a7c748fe793284814582497551be77cf8bf222cbcc5f1f5ae
RECORD_PIN=824ebc10e47789f7d5601538f9e9f300cde0b02c7a9e042196b4776e1338e366

for tool in perl jq shasum diff grep cp mkdir date; do
    command -v "$tool" >/dev/null || die "required command unavailable: $tool"
done
# Plain mkdir refuses existing paths, including existing symlinks. No reuse.
mkdir -- "$OUTPUT_ROOT"
trap 'status=$?; printf "%s\n" "$status" > "$OUTPUT_ROOT/recipe-exit-status.txt"' EXIT
printf '%s\n' "$LOCKED_PYTHON" > "$OUTPUT_ROOT/python-path.txt"
date -u '+%Y-%m-%dT%H:%M:%SZ' > "$OUTPUT_ROOT/started-at.txt"
"$LOCKED_PYTHON" -I -B --version > "$OUTPUT_ROOT/python-version.txt" 2>&1
grep -Eq '^Python 3\.12\.[0-9]+$' "$OUTPUT_ROOT/python-version.txt" || die 'Python 3.12 is required'
cp -- "$ARCHIVE_DIR/run_guard_controls.sh" "$OUTPUT_ROOT/recipe.sh"
shasum -a 256 -- "$OUTPUT_ROOT/recipe.sh" > "$OUTPUT_ROOT/recipe.sha256"
shasum -a 256 -- "$REPO_ROOT/uv.lock" > "$OUTPUT_ROOT/checkout-lock.sha256"
export PYTHONDONTWRITEBYTECODE=1

pin() {
    local expected=$1 path=$2 measured
    [[ -f $path && ! -L $path ]] || die "regular nonsymlink input required: $path"
    measured=$(shasum -a 256 -- "$path") || die "could not hash: $path"
    [[ ${measured%% *} == "$expected" ]] || die "SHA-256 mismatch: $path"
}

# Check exact bytes before parsing the record or trusting its source paths.
pin "$HELPER_PIN" "$ARCHIVE_DIR/checker.py.source"
pin "$TEST_PIN" "$REPO_ROOT/$TEST_REL"
pin "$RECORD_PIN" "$ARCHIVE_DIR/record.json"
jq -e '(.sources | type == "object" and length == 7)' "$ARCHIVE_DIR/record.json" >/dev/null
jq -er '.sources | to_entries[] | [.value.sha256, .value.path] | @tsv' \
    "$ARCHIVE_DIR/record.json" > "$OUTPUT_ROOT/source-pins.tsv"

BASELINE="$OUTPUT_ROOT/baseline"
mkdir -p -- "$BASELINE/fixture/scripts/adhoc" "$BASELINE/fixture/ref/research/data"
cp -- "$ARCHIVE_DIR/checker.py.source" "$BASELINE/fixture/$HELPER_REL"
cp -- "$ARCHIVE_DIR/record.json" "$BASELINE/fixture/$RECORD_REL"
cp -- "$REPO_ROOT/$TEST_REL" "$BASELINE/fixture/$TEST_REL"
pin "$HELPER_PIN" "$BASELINE/fixture/$HELPER_REL"
pin "$RECORD_PIN" "$BASELINE/fixture/$RECORD_REL"
pin "$TEST_PIN" "$BASELINE/fixture/$TEST_REL"
while IFS=$'\t' read -r source_pin source_path; do
    [[ $source_pin =~ ^[0-9a-f]{64}$ && $source_path =~ ^[A-Za-z0-9_./-]+$ ]] || die 'unsafe source binding'
    case "/$source_path/" in
        *'/../'*|*'/./'*|*'//'*) die "unsafe source path: $source_path" ;;
    esac
    pin "$source_pin" "$REPO_ROOT/$source_path"
    mkdir -p -- "$BASELINE/fixture/$(dirname -- "$source_path")"
    cp -- "$REPO_ROOT/$source_path" "$BASELINE/fixture/$source_path"
    pin "$source_pin" "$BASELINE/fixture/$source_path"
done < "$OUTPUT_ROOT/source-pins.tsv"

# These are the seven distinct target methods. The first is reused by controls 1/2.
SCOPE_TEST=SyntheticCacheTests.test_complete_and_partial_owned_cache_through_check_record
COLLECT_TEST=SyntheticCacheTests.test_collect_record_requires_every_owned_file_and_exact_bytes
EMIT_TEST=SyntheticCacheTests.test_emit_refuses_case_even_with_complete_owned_cache
MATCH_BOOL_TEST=RetainedRecordTests.test_historical_match_boolean_is_not_integer_one
SIZE_BOOL_TEST=SyntheticCacheTests.test_one_byte_size_is_not_boolean_true
SYMLINK_TEST=SyntheticCacheTests.test_symlink_to_exact_valid_cache_bytes_refused
CONTEXT_TEST=RetainedRecordTests.test_historical_search_context_substitution_refused
controls_bad=0

# Receipt capture for the fixed calls below; no discovery or arbitrary test suite.
# Each failed control must be an assertion failure in every named target, with the
# exact failure count and no ERROR/setup failure or skipped/unexpected-success result.
run_selected() {
    local directory=$1 expected_status=$2 expected_failures=$3 status=0 verdict=accepted target method
    shift 3
    mkdir -- "$directory/tmp"
    printf '%s\n' "$@" > "$directory/tests.txt"
    {
        printf 'cd %q && ' "$directory/fixture"
        printf 'TMPDIR=%q PYTHONDONTWRITEBYTECODE=1 ' "$directory/tmp"
        printf '%q ' "$LOCKED_PYTHON" -I -B "$directory/fixture/$TEST_REL" -v "$@"
        printf '\n'
    } > "$directory/command.txt"
    if (cd -- "$directory/fixture" && TMPDIR="$directory/tmp" \
        "$LOCKED_PYTHON" -I -B "$directory/fixture/$TEST_REL" -v "$@") \
        > "$directory/stdout.txt" 2> "$directory/stderr.txt"; then
        status=0
    else
        status=$?
    fi
    printf '%s\n' "$status" > "$directory/exit-status.txt"
    [[ $status == "$expected_status" ]] || verdict=refused
    grep -Eq "^Ran $# tests? in [0-9.]+s$" "$directory/stderr.txt" || verdict=refused
    if grep -Eq '^(ERROR:|setUp(Class|Module) |tearDown(Class|Module) )|^FAILED \(.*errors=' "$directory/stderr.txt"; then
        verdict=refused
    fi
    if [[ $expected_status == 0 ]]; then
        grep -Fxq 'OK' "$directory/stderr.txt" || verdict=refused
        if grep -Eq '^(FAIL:|FAILED |ERROR:)' "$directory/stderr.txt"; then verdict=refused; fi
    else
        grep -Fxq "FAILED (failures=$expected_failures)" "$directory/stderr.txt" || verdict=refused
        for target in "$@"; do
            method=${target#*.}
            grep -Fq "FAIL: $method (__main__.$target)" "$directory/stderr.txt" || verdict=refused
        done
    fi
    printf '%s\n' "$verdict" > "$directory/verdict.txt"
    printf '%s: exit %s; %s\n' "${directory##*/}" "$status" "$verdict"
    if [[ $verdict != accepted ]]; then controls_bad=1; fi
}

run_selected "$BASELINE" 0 0 "$SCOPE_TEST" "$COLLECT_TEST" "$EMIT_TEST" \
    "$MATCH_BOOL_TEST" "$SIZE_BOOL_TEST" "$SYMLINK_TEST" "$CONTEXT_TEST"
[[ $controls_bad == 0 ]] || die 'unmodified archived candidate failed selected-test baseline; receipts retained'

# Each control starts from the same pinned baseline; none builds on a prior mutant.
for control in 01-cache-scope 02-subset-match-count 03-collect-verification \
    04-emit-case-guard 05-typed-equality 06-symlink-guard 07-complete-record; do
    mkdir -- "$OUTPUT_ROOT/$control"
    cp -R -- "$BASELINE/fixture" "$OUTPUT_ROOT/$control/fixture"
done

# 1: A nonempty four-file subset must not claim complete twelve-file coverage.
perl -0777 -pe '
    BEGIN { $n = 0 }
    $n += s/\Q"cache_scope_complete": len(observed) == 12,\E/"cache_scope_complete": bool(observed),/g;
    END { die "expected one cache-scope edit\n" unless $n == 1 }
' "$BASELINE/fixture/$HELPER_REL" > "$OUTPUT_ROOT/01-cache-scope/fixture/$HELPER_REL"

# 2: Count matches in the selected subset, not in all twelve record entries.
perl -0777 -pe '
    BEGIN { $n = 0 }
    $n += s/\Qsum(entry["historical_identity_match"] for entry in selected)\E/sum(entry["historical_identity_match"] for entry in document["entries"])/g;
    END { die "expected one subset-match edit\n" unless $n == 1 }
' "$BASELINE/fixture/$HELPER_REL" > "$OUTPUT_ROOT/02-subset-match-count/fixture/$HELPER_REL"

# 3: Remove only collect_record verification, leaving check_record verification.
perl -0777 -pe '
    BEGIN { $n = 0 }
    $n += s/^\Q    verify_cache(cache_dir, record["entries"])\E\n//mg;
    END { die "expected one collect verification edit\n" unless $n == 1 }
' "$BASELINE/fixture/$HELPER_REL" > "$OUTPUT_ROOT/03-collect-verification/fixture/$HELPER_REL"

# 4: Keep the cache-directory requirement but remove the emit/--case exclusion.
perl -0777 -pe '
    BEGIN { $n = 0 }
    $n += s/\Q or args.case is not None\E//g;
    END { die "expected one emit-case edit\n" unless $n == 1 }
' "$BASELINE/fixture/$HELPER_REL" > "$OUTPUT_ROOT/04-emit-case-guard/fixture/$HELPER_REL"

# 5: Plain Python equality conflates booleans with integer one in both guards.
perl -0777 -pe '
    BEGIN { $n = 0 }
    $n += s/\Qif json.dumps(actual, **options) != json.dumps(expected, **options):\E/if actual != expected:/g;
    END { die "expected one typed-equality edit\n" unless $n == 1 }
' "$BASELINE/fixture/$HELPER_REL" > "$OUTPUT_ROOT/05-typed-equality/fixture/$HELPER_REL"

# 6: Both initial lstat and O_NOFOLLOW must be weakened to admit a valid symlink.
perl -0777 -pe '
    BEGIN { $lstat = 0; $nofollow = 0 }
    $lstat += s/\Qif not stat.S_ISREG(path.lstat().st_mode):\E/if not stat.S_ISREG(path.stat().st_mode):/g;
    $nofollow += s/\Q | getattr(os, "O_NOFOLLOW", 0)\E//g;
    END { die "expected one lstat and one O_NOFOLLOW edit\n" unless $lstat == 1 && $nofollow == 1 }
' "$BASELINE/fixture/$HELPER_REL" > "$OUTPUT_ROOT/06-symlink-guard/fixture/$HELPER_REL"

# 7: Preserve the per-entry checks but omit the final whole-record comparison.
perl -0777 -pe '
    BEGIN { $n = 0 }
    $n += s/^\Q        _same(document, expected, "complete baseline record")\E\n//mg;
    END { die "expected one complete-record edit\n" unless $n == 1 }
' "$BASELINE/fixture/$HELPER_REL" > "$OUTPUT_ROOT/07-complete-record/fixture/$HELPER_REL"

# diff exit 1 is the required changed-source result; 0 or a tool error is refused.
for control in 01-cache-scope 02-subset-match-count 03-collect-verification \
    04-emit-case-guard 05-typed-equality 06-symlink-guard 07-complete-record; do
    diff_status=0
    if diff -u -- "$BASELINE/fixture/$HELPER_REL" "$OUTPUT_ROOT/$control/fixture/$HELPER_REL" \
        > "$OUTPUT_ROOT/$control/mutation.diff" 2> "$OUTPUT_ROOT/$control/diff-stderr.txt"; then
        diff_status=0
    else
        diff_status=$?
    fi
    printf '%s\n' "$diff_status" > "$OUTPUT_ROOT/$control/diff-exit-status.txt"
    [[ $diff_status == 1 ]] || die "expected a nonempty mutation diff: $control"
    shasum -a 256 -- "$OUTPUT_ROOT/$control/fixture/$HELPER_REL" > "$OUTPUT_ROOT/$control/mutant.sha256"
    pin "$TEST_PIN" "$OUTPUT_ROOT/$control/fixture/$TEST_REL"
    pin "$RECORD_PIN" "$OUTPUT_ROOT/$control/fixture/$RECORD_REL"
    while IFS=$'\t' read -r source_pin source_path; do
        pin "$source_pin" "$OUTPUT_ROOT/$control/fixture/$source_path"
    done < "$OUTPUT_ROOT/source-pins.tsv"
done

# Expected assertions include two case subtests for controls 1/2 and four context
# subtests for control 7. Control 5 must fail both distinct bool/int methods.
run_selected "$OUTPUT_ROOT/01-cache-scope" 1 2 "$SCOPE_TEST"
run_selected "$OUTPUT_ROOT/02-subset-match-count" 1 2 "$SCOPE_TEST"
run_selected "$OUTPUT_ROOT/03-collect-verification" 1 1 "$COLLECT_TEST"
run_selected "$OUTPUT_ROOT/04-emit-case-guard" 1 1 "$EMIT_TEST"
run_selected "$OUTPUT_ROOT/05-typed-equality" 1 2 "$MATCH_BOOL_TEST" "$SIZE_BOOL_TEST"
run_selected "$OUTPUT_ROOT/06-symlink-guard" 1 1 "$SYMLINK_TEST"
run_selected "$OUTPUT_ROOT/07-complete-record" 1 4 "$CONTEXT_TEST"

# Recheck the read-only source boundary and the unchanged baseline after execution.
pin "$HELPER_PIN" "$ARCHIVE_DIR/checker.py.source"
pin "$TEST_PIN" "$REPO_ROOT/$TEST_REL"
pin "$RECORD_PIN" "$ARCHIVE_DIR/record.json"
pin "$HELPER_PIN" "$BASELINE/fixture/$HELPER_REL"
pin "$TEST_PIN" "$BASELINE/fixture/$TEST_REL"
pin "$RECORD_PIN" "$BASELINE/fixture/$RECORD_REL"
while IFS=$'\t' read -r source_pin source_path; do
    pin "$source_pin" "$REPO_ROOT/$source_path"
    pin "$source_pin" "$BASELINE/fixture/$source_path"
done < "$OUTPUT_ROOT/source-pins.tsv"
printf 'verified exact pins before and after execution\n' > "$OUTPUT_ROOT/source-boundary.txt"
date -u '+%Y-%m-%dT%H:%M:%SZ' > "$OUTPUT_ROOT/finished-at.txt"
[[ $controls_bad == 0 ]] || die 'one or more controls had an unexpected result; all completed receipts retained'
printf 'Selected baseline passed; seven controls failed as specified. Receipts: %s\n' "$OUTPUT_ROOT"
