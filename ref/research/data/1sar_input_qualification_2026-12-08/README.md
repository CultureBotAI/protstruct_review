# Retained original 1SAR input receipt — 2026-12-08

[`qualification.json`](qualification.json) records the actual fixed-input replay of
[the dated helper](../../../../scripts/adhoc/onesar_input_qualification_2026_12_08.py).
It is 13,717 bytes with SHA-256
`ad88fbae84d0a07288b64d98c8721a2d53ed7a3918adc290f1bd59127ee1dab2`.
The byte count is recorded in Report8337; the digest is retained in the execution
evidence's `qualification.sha256` and can be checked against this file. The
[research note](../../1sar_input_qualification_2026-12-08.md) explains the observed
populations, exact source roles, method and remaining scientific prerequisites.

## What the receipt establishes

The original 16-column MTZ and six-column retained projection remain distinct
(`original_observation.layout.ncols`, `projection_observation.layout.ncols`, and their
separate `mtz_sha256` fields). The receipt identifies the archive and both retained
original copies in `artifact_identities` and `archive_member`; the latter's
`both_original_copies_equal` is true. The historical ledger remains bound to the
projection through `historical_projected_ledger.mtz_sha256`.

`complete_raw_maps_equal` and
`historical_projected_ledger.complete_fresh_projected_ledger_equal` are true.
The matching map digests cover every raw HKL and selected F/SIGF/flag word and partition,
including padding; they do not cover all additional original columns. Complete-file
SHA-256 identities cover the MTZ byte boundary separately. Raw and eligible population
counts, partition membership digests, and source-order digests have their own fields
under each observation object. `serialization` specifies the full map and partition
digest encoding. The finite observed flag domain is `[0,1]`, while raw unassigned flags
remain separately reported (`observed_finite_flag_values`, `counts.raw_unassigned`).
`declared_encoding` supplies work 0 and free 1 from the existing source contract.

`retention_audit.audit_status` is `preserved`. This concerns retained selected input
observations only, as stated in `retention_audit.scope` and top-level `scope`.
No refinement, native compatibility, ligand-restraint binding, missing control-input
qualification, tier coverage, held-out enrollment, study readiness or comparative benefit
follows. The scientific flags, null provider, empty outcomes/criterion bindings and
REFMAC F3/Attempt05 holds described in the research note remain unchanged.

## Execution provenance

The execution was performed by PRIMARY with Python 3.12.11, using `uv.lock` SHA-256
`5b2c902800e9e17bce09b78001e7f908a7b0ed53f4c9306599ad650bc9d4cc80`.
It started at `2026-12-08T11:34:49Z` and finished at `2026-12-08T11:34:50Z`.
These are operational receipt timestamps, not cryptographic chronology. The process
exited 0 with empty stdout/stderr, and PRIMARY's saved field checks returned true.
No native structural tools, projection writer, provider or network call was used.

Exact local operational evidence is retained under the repository's gitignored
`.orchestration/evidence/8270-approved-roadmap-2026-12-08/dq01-8334/actual-8337-01/`:

| Evidence file | Supported operational statement |
|---|---|
| `invocation.txt` | Exact replay command below |
| `started.txt`, `finished.txt` | Start and finish instants above |
| `python-version.txt`, `uv-lock.sha256` | Interpreter version and locked environment identity |
| `base-head.txt` | Reader baseline `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178` |
| `exit.txt`, `stdout.log`, `stderr.log` | Exit 0 and empty output streams |
| `qualification.sha256` | Persisted result identity |
| `inspected-fields.json`, `field-check.txt` | PRIMARY's actual-field inspection and successful checks |
| `source-pins-before.txt`, `source-pins-after.txt` | Frozen candidate files matched their saved pins before/after replay |
| `protected-diff.txt` | Empty protected tracked diff at replay inspection |

The corresponding execution report is
`.orchestration/reports/8337-original-input-replay.md`. These operational records are
identified separately from the committed scientific-input receipt; they are not embedded
or presented as cryptographic execution attestation. The receipt itself records
`before_after_file_hashes_equal: true` for the helper's named file snapshots and explicitly
limits them in `source_identity_limit` to on-disk identities, without loaded-code,
dependency, process or runtime attestation.

Historical invocation, from the owning repository root; its destination now exists:

```bash
UV_OFFLINE=1 uv run --locked --extra benchmark --extra slides -- python -B scripts/adhoc/onesar_input_qualification_2026_12_08.py --output ref/research/data/1sar_input_qualification_2026-12-08/qualification.json
```

## Pinned sources

`reader_baseline_commit` is `638682d7ce0ffba622a2ebf2bf8f7639fa9d2178`.
Each following value is copied from `source_snapshots[repository_relative_path].sha256`
in the receipt. Exact input paths, sizes and SHA-256 values are in `artifact_identities`;
the archive member name and original identity are in `archive_member`. No raw input or
large historical ledger is duplicated here.

| Repository-relative source path | SHA-256 |
|---|---|
| `scripts/adhoc/onesar_input_qualification_2026_12_08.py` | `a87dc2ef57959db6b7273c003f3505930309296f7a5a22fef62cbdb734cc84c5` |
| `scripts/audit_1sar_retained_evidence.py` | `8ed22c08212174057c3dea1d1ece57fb525c211fc9c4507add055f39f10fb7b5` |
| `scripts/t03_reflection_retention.py` | `fdf2b3650f844d6dd602b0b695586bff2b25a5b9202748b1f1c07b79ff353d4a` |
| `scripts/onesar_rerun.py` | `d2361e6a4f8a6ab94eb6d73e82c41a9ff9be3cb185fcaadd119578aef3b5a03a` |
| `ref/research/1sar_rerun_2026_11_06_preregistration.md` | `b1e6a85c97153748cd78c087e4a1faa7156dd3af13563cca0af33ecc9aa03bc7` |

## Reproduction into a fresh owned path

Use the pinned files and locked environment above from the repository root. Preserve the
retained result and choose a fresh owned output. The following commands create a new
directory under repository `.temp`, run the same fixed-input helper, and compare the
whole result bytes. The helper itself exclusively creates its output file and refuses an
existing path; a failed partial output is left for inspection. These are reproduction
instructions, not an additional execution recorded by this README.

```bash
mkdir -p .temp
dq01_replay_dir="$(mktemp -d .temp/onesar-input-qualification-replay-XXXXXXXX)" || exit 1
UV_OFFLINE=1 uv run --locked --extra benchmark --extra slides -- python -B scripts/adhoc/onesar_input_qualification_2026_12_08.py --output "$dq01_replay_dir/qualification.json"
cmp ref/research/data/1sar_input_qualification_2026-12-08/qualification.json "$dq01_replay_dir/qualification.json"
shasum -a 256 "$dq01_replay_dir/qualification.json"
```

The helper's `write_receipt` serializes the result using sorted keys, two-space indentation,
ASCII JSON and a trailing newline; it adds no wall-clock timestamp or output-directory
identity. With the same pinned inputs and helper source, `cmp` checks deterministic
whole-file equality against the retained result. The compact map-digest encoding remains
separately defined by `serialization.json` inside that result.

The focused synthetic tests can be rerun with:

```bash
UV_OFFLINE=1 uv run --locked --extra benchmark --extra slides -- python -B scripts/test_onesar_input_qualification.py
```

PRIMARY's recorded focused run passed 11 tests (`focused-8335.log`, exit 0 in
`focused-8335.exit`); Ruff passed (`ruff-8335.log`, exit 0 in `ruff-8335.exit`). These files
are under the same `dq01-8334/` evidence parent. The frozen test file SHA-256 is
`847157652343326f6bd089f1665e5691f9f8ff247ef4d4ad781cd305b14210fe`, recorded in
`source-8335/candidate.sha256`. The source review in
`.orchestration/reports/8336-original-input-source-review.md` found no confirmed findings.
Independent actual-result review, the full required repository gate and published CI
remain pending at this documentation update; focused checks and replay do not assert
those outcomes.
