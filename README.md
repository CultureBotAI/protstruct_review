# protstruct_review

Quality-assessment harness for agent-refined or generated protein structures. It records
cross-tool measurements, applies independent-oracle checks, and emits LinkML-validated evaluation
and Quality Data Sheet records.

The [installable informational beta](ref/installable_beta.md) provides PDB-pair
reports, explicit retained-job reports, offline replay of supported external T05
evidence, and optional read-only MCP on Python 3.11–3.12. Install a versioned
wheel or source archive from the scoped GitHub prerelease; no PyPI publication
is claimed. The beta ships complete owned synthetic examples. EVAL/QDS authoring
and the full scientific validation harness remain checkout workflows.

Start with [the first-use guide](ref/first_use.md) to reproduce the retained 1SAR assessment,
replay the START T05 diagnostic offline, follow a complete current EVAL → QDS example, or
compare your own supported PDB pair. These routes produce informational evidence without
requiring PHENIX or CCP4; each report states its measurement coverage and unavailable evidence.

The [ten-protein presentation](data/coscientists/openscientist/slides_2026-12-20_ten_proteins/README.md)
follows 1SAR and compares nine other examples. Download the
[PowerPoint](data/coscientists/openscientist/slides_2026-12-20_ten_proteins/presentation.pptx),
[PDF](data/coscientists/openscientist/slides_2026-12-20_ten_proteins/presentation.pdf) or
[claim-by-claim evidence table](data/coscientists/openscientist/slides_2026-12-20_ten_proteins/claims.csv).

## Setup

Install [uv](https://docs.astral.sh/uv/), then bootstrap a clean checkout with the same locked
development and benchmark dependencies as CI:

```bash
uv sync --locked --extra benchmark
```

The checked-in `.python-version` selects Python 3.12 (the supported range is Python 3.11–3.12).
Use this repository-selected version for CI-equivalent validation. `uv.lock` fixes the environment
used for validation, tests, linting, LinkML model generation, and retained numerical replays.
Python 3.11 remains supported, but its lock selects Biotite 1.6.0 rather than the retained T15/T16
evidence's 1.7.1, so those exact replays skip. A clean no-extra environment also skips them; neither
is a substitute for the required Python 3.12 benchmark-extra gate.

PHENIX and CCP4 are separate licensed installations and are not installed by `uv`; see
[`ref/oracle_tools.md`](ref/oracle_tools.md) for pinned versions and activation rules.

External-tool discovery is centralized in `scripts/toolchain.py`. Its defaults preserve the pinned
macOS toolchain; override them without editing runners:

| Variable | Meaning |
|---|---|
| `PROTSTRUCT_PHENIX_BIN` | directory containing the PHENIX entry points |
| `PROTSTRUCT_CCP4_SETUP` | CCP4 `ccp4.setup-sh` file |
| `PROTSTRUCT_TMALIGN` | TM-align executable |
| `PROTSTRUCT_DSSP` | `mkdssp` executable |
| `PROTSTRUCT_GEMMI` | `gemmi` CLI executable (optional; the locked wheel provides only the Python module). Like the other overrides, a value that does not resolve falls back to PATH — check `benchmark_environment`'s `configured_path` vs `discovered_executable` |
| `PROTSTRUCT_PROBE` | Richardson-lab `probe` executable |
| `PROTSTRUCT_REDUCE` | Richardson-lab `reduce` executable |

Benchmark runners emit the resolved paths and version evidence as their first stderr JSON record.
Measured version output, weaker configured-path hints, and any `version_divergence` are separate
fields; an override never masquerades as measured version evidence.
Only the fixed CCP4 environment adapter sources a vendor shell file; model/data paths and all tool
arguments are passed directly as subprocess argument vectors.

## Validation

After the locked dependencies are installed, the hermetic gate itself needs no network, PHENIX,
or CCP4. The `uv` wrapper may download missing dependencies before starting it:

```bash
uv run --locked --extra benchmark -- bash scripts/validate.sh
```

For focused checks while iterating, use
`uv run --locked --extra benchmark -- python scripts/test_<area>.py`.

External-tool and online benchmarks are opt-in. Each benchmark's module documentation identifies
its required binaries, data downloads, and command line.

## Sources of truth

- `ref/catalog.yaml` generates `ref/tasks_and_evaluations.tsv`; never hand-edit the TSV.
- `schemas/protstruct_review.yaml` generates `protstruct_review/models.py`; never hand-edit the
  generated model.
- `CODING_STANDARDS.md` defines enforceable repository invariants.
- `.claude/skills/protstruct-eval/SKILL.md` explains the scientific workflow and trust rationale.

See [`ref/README.md`](ref/README.md) for the reference-material map and [`schemas/README.md`](schemas/README.md)
for schema authoring and regeneration details.

## Current 1SAR evidence correction

The [September 23 correction](data/coscientists/openscientist/EVAL_1sar_cdba2c07_2026-09-23.md)
and its [cumulative QDS](data/coscientists/openscientist/QDS_1sar_cdba2c07_2026-09-23.yaml)
correct earlier 1SAR interpretations without rewriting frozen records. They concern the packaged
round-4 ribonuclease Sa model, not the missing reported round-7 coordinates. This is a retained-evidence
correction with fresh coordinate recounts and saved-log parsing, not a full scientific rerun or
an overall model-quality pass. Historical numbers with unavailable raw output are identified explicitly.

## Reuse, provenance, and citation

Code is licensed under BSD-3-Clause ([`LICENSE`](LICENSE)); documentation, the LinkML schema and
catalog, and the authored scientific records under `ref/research/` and `data/` are CC-BY-4.0
([`LICENSE-DOCS.md`](LICENSE-DOCS.md), which lists the scope per content class). Cite the repository
as given in [`CITATION.cff`](CITATION.cff).
Third-party materials retain their upstream terms. See [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md)
and [`data/README.md`](data/README.md) before redistributing data fixtures. The repository does not
ship a PHENIX documentation mirror; `ref/download_phenix_docs.sh` creates an ignored, opt-in local
cache after the user reviews the upstream terms. Retained deposited fixtures are source- and
checksum-pinned in `data/pdb_mtz/fixture_provenance.yaml`, and the hermetic gate rejects inventory
or checksum drift. Citation metadata lives in [`CITATION.cff`](CITATION.cff) (#402, closed).

Separate GitHub Actions workflows for Linux (`.github/workflows/validate.yml`) and macOS
(`.github/workflows/validate-macos.yml`) run on every pull request and push to `main`, and can be
retried independently. Each platform runs Stage 3 as four actual matrix jobs (A–D), alongside a
remainder job. The remainder first checks the two Stage 4 dependency-absence paths in the locked
`benchmark` environment, then installs the `slides` extra and runs the remaining complete gate
with required rendering, followed by the slide-package check. Full Stage 4 suites run once in
that remainder. These jobs use the repository-selected Python 3.12 and preserve retained Biotite
replays; they do not invoke DockQ, PHENIX, CCP4, or online benchmarks.

The required `validate (ubuntu-latest)` and `validate (macos-latest)` checks aggregate their own
platform's receipts. Both producer jobs must succeed, and all four Stage 3 groups, the remainder,
dependency probes, and slide-package result must verify against the same run, checkout and source
identities. Failed-job retries may retain successful lanes from an earlier attempt of that run;
a newer failed lane cannot fall back to an older success. Artifacts retain producer directories,
attempt identities, timings and failure diagnostics. This layout makes no measured hosted-CI
performance claim.

The full local gate and the CI remainder run seven long suites in two slots on the same
machine. Each suite keeps its own process, log and primary receipt. The local Stage 3 bundle
can also use two class workers inside its slot. Hosted CI delegates Stage 3 to jobs A–D.
Job A takes two source-contract binding tests from B and builds its own fixture. Other methods
stay with their class. The aggregate checks the assignments against fresh discovery.
To compare with serial suite scheduling, prefix the validation command with
`PROTSTRUCT_SUITE_WORKERS=1`. Both schedules require the same tests.

The timing directory contains `overlap/timing.json` with elapsed time for the group and each
launcher. The suite times overlap, so adding them overstates elapsed time. If a launcher fails,
the scheduler stops its peers and records interrupted and unstarted suites separately.
Inspect `overlap/<suite>/output.log` and the corresponding `primary-<suite>/` directory.

For a first-use CLI failure, open `gate/primary-test_assess_pair/output.log` in the platform's
remainder artifact. The exception gives the failed command, its return code and a recognized
replay refusal, system error or exception category. Unknown messages stay private. Lines
marked `Expected refusal in regression test` exercise this reporting path on successful runs.

NMR replay ignores only `generated_at` and compares all numbers exactly. For example, `1` and
`1.0` compare equal, while `true` differs from both. Invalid UTF-8 or malformed JSON produces
an observation structure refusal. For differences in parsed observations, the log reports
the first recognized category in this order — observation structure, input
identity, method identity, Biotite version, result structure, counts, rounded RMSF summaries
or the type, length or entries of `rmsf_values`. A difference outside these categories still
fails with a generic NMR refusal. The diagnostic omits values and unrecognized field names.

Local test runs save stderr and `canary-receipt.json` under `.temp/first-use-canary-*/outputs/`.
If the child fails and the receipt cannot be saved, the exception reports both failures.

The standalone `scripts/validate.sh` default and `--quiet` modes remain complete. Its explicit
`--ci-stage3-delegate` mode is partial, restricted to the identified CI remainder job, and requires
the platform aggregate before it can establish equivalent coverage. Both green platform checks
on the reviewed PR head and a complete CI-equivalent local exit 0 remain required before merging.
PHENIX/CCP4 and online benchmarks remain deliberate, manual workflows.
