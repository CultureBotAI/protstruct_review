# REFMAC retention checks, 2026-12-26

## #1154 independent checker findings

Review652 reported false positives in `check-profile-independent.py` (`2fdfb2f0aee`,
fixture `9b110ead543c`) for PR #1007. These checks exercise maintained code on
synthetic files. Historical checker acceptance is outside their scope.

| Reported case | What the maintained test asserts |
| --- | --- |
| Setup failure counted as a rejection | Fixture construction and mutation occur before the expected-exception block. Setting `setup_script.within_prefix` to integer `1` must produce the strict-boolean error at `installed_record`. [Mutation boundary](../../scripts/test_refmac_diagnostic_profile.py#L1448) · [Stage assertion](../../scripts/test_refmac_diagnostic_profile.py#L3187) |
| `None` baseline | A healthy recheck succeeds on the admitted `ValidatedProfile` before fault injection. Passing `None` to `recheck_profile` must raise the baseline-type error. [Positive control](../../scripts/test_refmac_diagnostic_profile.py#L7643) · [Negative control](../../scripts/test_refmac_diagnostic_profile.py#L7159) |
| Dropped postflight observations (#2124) | The fixture changes the `launcher` bytes only when the missing `preparer` lookup raises `ENOENT`. With the original ID order, the recheck had already read the launcher and the digest assertion failed. With the preparer ordered first, the report retains the changed digest, the missing path and the injected `build/subdir` scan error. All unaffected files, both healthy roots and the manifest match the baseline. The build inventory retains its top-level members and infers no removals. [File order](../../scripts/test_refmac_diagnostic_profile.py#L7646) · [Write after ENOENT](../../scripts/test_refmac_diagnostic_profile.py#L7668) · [Observed digest assertion](../../scripts/test_refmac_diagnostic_profile.py#L7685) |
| Replacement identity | A same-byte replacement reports the measured device and inode of each file with the same digest. Rewriting both file and manifest in place reports both original and both replacement digests and names both mutations. [Inode assertions](../../scripts/test_refmac_diagnostic_profile.py#L7395) · [Paired digest assertions](../../scripts/test_refmac_diagnostic_profile.py#L7605) |
| Nested mapping | Mutating the caller's launcher row preserves the validated digest. Assignment through the validated nested row raises `TypeError`. An installed record with nested JSON data passes through an outer `MappingProxyType`. Wrapping the nested value itself in a proxy fails at `installed_record`. [Nested mutation](../../scripts/test_refmac_diagnostic_profile.py#L1358) · [Serialization boundary](../../scripts/test_refmac_diagnostic_profile.py#L3386) |

## Observation and ownership guarantees

- **#1168.** Replacing the launcher with a same-byte inode at `open` retains the original expected row and the descriptor identity error. The public observed row is null. Initial lookup, incomplete traversal and initial descriptor mismatch remain outside partial-read retention. A partial read cannot authorize a pin. [Public recheck](../../scripts/test_refmac_diagnostic_profile.py#L8170) · [Lifecycle boundaries](bounded_retention_followups_2026-11-11.md)
- **#1045.** Rebinding the direct keyword pathname after a short write leaves the remaining writes on the original inode. Readback refuses the digest mismatch. Both the completed original and the foreign marker survive. This covers a single rebind during direct writing. JSON publication, swap-back and arbitrary concurrent pathname changes are excluded. [Short-write fixture](../../scripts/test_onesar_refmac.py#L36102)
- **#1050.** When a child name exceeds the filesystem limit, the scan without a baseline retains the measured parent identity and the original `ENAMETOOLONG`. It records an attempted lookup and leaves child existence, kind and identity unknown. The parent measurement applies only at lookup time. [Overlong-child fixture](../../scripts/test_onesar_refmac.py#L31598)

**#1050 embedded NUL, parent identity (#2123).** The temporary fixture points
`link` at `target/nested` and passes `link/../bad\x00leaf` to the helper without
a baseline. The previous `abspath` lookup reported the fixture root's inode.
Preserving component order yields a `refmac_dir_lstat` refusal whose parent
matches `target` by resolved path, device, inode and mode. The collector supplies
a fixed `refmac` leaf and an admitted baseline. [Fixture](../../scripts/test_onesar_refmac.py#L31634) · [Parent lookup](../../scripts/onesar_refmac.py#L12412) · [Identity assertions](../../scripts/test_onesar_refmac.py#L31691) · [Collector call](../../scripts/onesar_refmac.py#L18439)

**#1050 child exception (#2125).** Before PR #2118 the child `ValueError` escaped
the helper. The fixture now captures and re-raises the exception from the real
child `lstat`. Each cause list must hold that exact
object. Substituting one same-message exception in both lists failed the identity
check. The refusal records the original type and message, a null errno and an
attempted, failed lookup. Child existence, kind and identity remain unknown.
[Exception identity assertions](../../scripts/test_onesar_refmac.py#L31669) · [Child lookup](../../scripts/onesar_refmac.py#L12627) · [Earlier scope](bounded_engineering_followups_2026-11-12.md)

The earlier QC run passed 13 profile methods and three collector methods under
locked Python 3.12.11. The focused #1050 rerun passed five collector methods
on the same interpreter. Controls covered confirmed absence (`ENOENT`), other
lookup errors, a healthy scan and propagation of `RuntimeError` and
`KeyboardInterrupt`. The PR #2118 review rerun passed 11 profile methods and
six collector methods under the same lock. Ruff and `git diff --check` passed.
[Scan controls](../../scripts/test_onesar_refmac.py#L31724) · [Exception propagation](../../scripts/test_onesar_refmac.py#L31697)

## Scientific hold

For **#1112**, element reporting preserves `Ca`/`CA` and `Na`/`NA`. Applying the
selected sulfate order, sulfate record-type and ion-case equivalence rules is
prospective. Attempt 04 Gate 6 is false. **#1102** dataset roles, **#1109**
residual reconstruction, **#1110** input membership and **#1111** native bins
remain held. All REFMAC scientific follow-up, including offline F3, raw-artifact
audits, model equivalence and Attempt 05, remains on hold until after a real PHENIX
Stage 4 `frozen_result_free` lands on `main`. Executing Attempt 05 also requires
separate explicit user approval (#2126). [Case-preserving diagnostics, §5](1sar_rerun_2026_11_09_attempt04_readiness.md) · [Stage 4 hold and Attempt 05 approval, §1](1sar_prospective_policy_selections_2026-11-15.md)
