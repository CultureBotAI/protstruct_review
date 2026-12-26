# REFMAC retention checks, 2026-12-26

## #1154 independent checker findings

Review652 reported false positives in `check-profile-independent.py` (`2fdfb2f0aee`,
fixture `9b110ead543c`) for PR #1007. These checks exercise maintained code on
synthetic files. Historical checker acceptance is outside their scope.

| Reported case | What the maintained test asserts |
| --- | --- |
| Setup failure counted as a rejection | Fixture construction and mutation occur before the expected-exception block. Setting `setup_script.within_prefix` to integer `1` must produce the strict-boolean error at `installed_record`. [Mutation boundary](../../scripts/test_refmac_diagnostic_profile.py#L1448) · [Stage assertion](../../scripts/test_refmac_diagnostic_profile.py#L3187) |
| `None` baseline | A healthy recheck succeeds on the admitted `ValidatedProfile` before fault injection. Passing `None` to `recheck_profile` must raise the baseline-type error. [Positive control](../../scripts/test_refmac_diagnostic_profile.py#L7628) · [Negative control](../../scripts/test_refmac_diagnostic_profile.py#L7159) |
| Dropped postflight observations | One recheck retains the missing `preparer` path and `ENOENT`, the changed `launcher` digest, and the injected `build/subdir` scan error. Every unaffected file, both healthy roots and the manifest match the original baseline. The build inventory retains its top-level members and infers no removals. [Three-failure fixture](../../scripts/test_refmac_diagnostic_profile.py#L7628) |
| Replacement identity | A same-byte replacement reports the measured device and inode of each file with the same digest. Rewriting both file and manifest in place reports both original and both replacement digests and names both mutations. [Inode assertions](../../scripts/test_refmac_diagnostic_profile.py#L7395) · [Paired digest assertions](../../scripts/test_refmac_diagnostic_profile.py#L7605) |
| Nested mapping | Mutating the caller's launcher row preserves the validated digest. Assignment through the validated nested row raises `TypeError`. An installed record with nested JSON data passes through an outer `MappingProxyType`. Wrapping the nested value itself in a proxy fails at `installed_record`. [Nested mutation](../../scripts/test_refmac_diagnostic_profile.py#L1358) · [Serialization boundary](../../scripts/test_refmac_diagnostic_profile.py#L3386) |

## Observation and ownership guarantees

- **#1168.** Replacing the launcher with a same-byte inode at `open` retains the original expected row and the descriptor identity error. The public observed row is null. Initial lookup, incomplete traversal and initial descriptor mismatch remain outside partial-read retention. A partial read cannot authorize a pin. [Public recheck](../../scripts/test_refmac_diagnostic_profile.py#L8148) · [Lifecycle boundaries](bounded_retention_followups_2026-11-11.md)
- **#1045.** Rebinding the direct keyword pathname after a short write leaves the remaining writes on the original inode. Readback refuses the digest mismatch. Both the completed original and the foreign marker survive. This covers a single rebind during direct writing. JSON publication, swap-back and arbitrary concurrent pathname changes are excluded. [Short-write fixture](../../scripts/test_onesar_refmac.py#L36079)
- **#1050.** When a child name exceeds the filesystem limit, the scan without a baseline retains the measured parent identity and the original `ENAMETOOLONG`. It records an attempted lookup and leaves child existence, kind and identity unknown. The parent measurement applies only at lookup time. [Overlong-child fixture](../../scripts/test_onesar_refmac.py#L31598)

**#1050 embedded NUL in the child leaf.** With a real fixture directory as
`parent`, `_scan_refmac_directory_entries(parent / "bad\x00leaf", known_paths={})`
previously raised `ValueError` at the child `lstat` before returning the measured
parent identity. The helper now returns a `refmac_dir_lstat` refusal with that
parent's resolved path, device, inode and mode. Both cause lists retain the same
`ValueError` object. The refusal records its type and message, a null errno and
an attempted, failed lookup. Child existence, kind and identity remain unknown.
This case exercises direct helper reuse. The collector supplies its fixed
`refmac` leaf and admitted baseline. [Real-NUL fixture](../../scripts/test_onesar_refmac.py#L31634) · [Child lookup](../../scripts/onesar_refmac.py#L12625) · [Collector call](../../scripts/onesar_refmac.py#L18437) · [Earlier scope](bounded_engineering_followups_2026-11-12.md)

The earlier QC run passed 13 profile methods and three collector methods under
locked Python 3.12.11. The focused #1050 rerun passed five collector methods
on the same interpreter. Controls covered confirmed absence (`ENOENT`), other
lookup errors, a healthy scan and propagation of `RuntimeError` and
`KeyboardInterrupt`. Ruff and `git diff --check` passed. [Scan controls](../../scripts/test_onesar_refmac.py#L31701) · [Exception propagation](../../scripts/test_onesar_refmac.py#L31674)

## Scientific hold

For **#1112**, element reporting preserves `Ca`/`CA` and `Na`/`NA`. Applying the
selected sulfate order, sulfate record-type and ion-case equivalence rules is
prospective. Attempt 04 Gate 6 is false. **#1102** dataset roles, **#1109**
residual reconstruction, **#1110** input membership and **#1111** native bins
remain held. All scientific follow-up, including offline F3, raw-artifact audits,
model equivalence and Attempt 05, requires a real PHENIX Stage 4 `frozen_result_free`
on `main` and separate owner approval. [Case-preserving diagnostics, §5](1sar_rerun_2026_11_09_attempt04_readiness.md) · [Selected policy and hold](1sar_prospective_policy_selections_2026-11-15.md)
