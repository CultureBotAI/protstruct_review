# Report a retained PHENIX job

[`scripts/retained_phenix_job.py`](../scripts/retained_phenix_job.py) reads an
explicit local descriptor and returns an informational JSON report. It verifies
declared source bytes, preserves job metadata and reported claims, and calls
the [coordinate-pair resource API](first_use.md#4-assess-your-own-starting-and-final-pdb-files)
when a supported starting/final pair is declared. It performs no native tool
execution and writes no report files itself.

There are two supported source formats: an explicitly owned synthetic fixture
and two exact retained 1SAR START T05 diagnostics. The descriptor is a
repository-owned format. Compatibility with a current upstream PHENIX agent,
MCP server, or program-template result payload has not been established.
For the separate stdio transport, see
[retained-job reporting over MCP](agent_reporting_interface.md).

## First use

Run from the repository root with the repository-selected Python 3.12. The
coordinate-pair dependency is `scripts/assess_pair.py`; keep the checkout's
resource scripts and retained data together. Install the locked environment
once, then use offline commands:

```bash
uv sync --python 3.12 --locked --extra benchmark
mkdir -p .temp
UV_OFFLINE=1 uv run --locked --extra benchmark -- python scripts/adhoc/retained_phenix_job_example_2026_12_08.py \
  --output-dir .temp/retained-job-first-use
```

Dependency installation may need network access. The example helper requires
a nonexistent destination or an existing empty directory, with an existing
parent directory and no symlink components. Choose a fresh output name if the
one above has been used. Files are created exclusively. Once generation
starts, an exception retains partial evidence and `failure.json` before
returning failure. Retain that directory and use a new destination for another
attempt.

The helper writes four descriptors and their reports, plus `index.json` and a
README. Its stdout is a mapping of these output-relative paths:

| Mapping key | Descriptor below the output directory | Source and report meaning |
|---|---|---|
| `owned_success` | `owned-success/descriptor.json` | Fabricated complete job, supported coordinate pair, opaque synthetic dataset and fabricated score 999 |
| `owned_failed` | `owned-failed/descriptor.json` | Fabricated failed job, preserved input/failure and no final or pair |
| `native_start` | `native-start/descriptor.json` | Retained attempt04 PHENIX validation/preparation; prepared intermediate and no refinement pair |
| `native_not_started` | `native-not-started/descriptor.json` | Retained attempt01 parent diagnostic failure before PHENIX launch |

Each corresponding `report` path is `report.json` in the descriptor's directory.
The helper calls the actual report API for all four. Native descriptors point
to historical evidence in the checkout; the helper does not insert files into
those directories or duplicate their native data.

To read one descriptor again and print a fresh report to stdout:

```bash
UV_OFFLINE=1 uv run --locked --extra benchmark -- python scripts/retained_phenix_job.py \
  .temp/retained-job-first-use/owned-success/descriptor.json
```

The core CLI takes exactly one positional descriptor path. Exit 0 means a
valid informational report, including a reported historical failure or
unavailable pair. Evidence refusals produce exit 2, one JSON object with
`status: refused`, `error_type` and `reason` on stdout, and diagnostics on
stderr. Unexpected implementation errors remain errors. There is no core
output-directory or execution option; the caller decides whether to retain
stdout in a new file.

For Python callers, put `scripts/` on the module path and use:

```python
from pathlib import Path
from retained_phenix_job import JobEvidenceError, report_retained_job

report = report_retained_job(Path(".temp/retained-job-first-use/owned-success/descriptor.json"))
```

The function returns a dictionary. Admission errors raise
`JobEvidenceError(ValueError)`; ordinary local file errors may raise `OSError`.
The helper separately exposes `build_example(output: Path) -> dict` with the
mapping above and performs the explicit example writes.

## Descriptor and identity contract

All nine descriptor fields are required. Unknown fields, duplicate JSON keys,
nonfinite numbers and wrong primitive types are refused.

| Field | Required value |
|---|---|
| `schema_version` | Exact string `"1"` |
| `import_id` | Nonempty local label; not an upstream job ID |
| `source_kind` | `owned_synthetic_v1` or `onesar_t05_capture_v1` |
| `evidence_root` | Explicit local directory, absolute or relative to the descriptor directory; no URI or environment expansion |
| `source_manifest` | `ArtifactRef` for the actual source receipt or manifest |
| `job_ref` | Reader-derived identity: `fixture:<job_id>` or `retained:sha256:<manifest digest>#phenix-stock` |
| `subject_ref` | `pdb:sha256:<submitted model digest>`, matching the source's retained input |
| `pair_manifest` | `ArtifactRef` for a resource API schema-1 pair manifest, or null |
| `pair_unavailable_reason` | Null when a pair is declared; otherwise a source-consistent reason below |

An `ArtifactRef` contains exactly `path`, `sha256` and `bytes`. `path` is a
canonical relative POSIX file path beneath `evidence_root`, without absolute
prefix, traversal, backslashes, URI syntax or symlink components. `sha256` is
64 lowercase hexadecimal characters; `bytes` is a nonnegative integer, never
a boolean. Only regular files are read. Input files must remain stable during
report assembly.

Every model or dataset in an owned source is an `ArtifactRef` plus
`subject_ref` and `role`. Models use `pdb:sha256:<digest>`; datasets use
`data:sha256:<digest>`. The descriptor, source receipt and pair manifest must
agree on the exact model role, path, digest, byte count and subject. Every pair
dataset and supplied-evidence reference must also join the source's declared
context. A correct hash on a different model does not satisfy that join.

The underlying pair API permits some paths that this adapter deliberately
refuses. Through this adapter, pair file paths must be relative to the pair
manifest, remain beneath the evidence root, and contain no traversal or
symlink components. The helper's self-contained owned bundle is the concrete
schema example. For an arbitrary coordinate pair without a supported job
source, use the [pair resource directly](first_use.md#4-assess-your-own-starting-and-final-pdb-files).

## Supported sources and unavailable pairs

The owned source has exactly `schema_version`, `synthetic`, `job_id`,
`job_kind`, `program`, `state`, `input_models`, `output_models`, `datasets`,
`command`, `tool`, `reported_results` and `failure`. It requires string version
`"1"`, `synthetic: true`, and `program: owned.synthetic_job`.
`job_kind` is `refinement` or `validation_preparation`; `state` is `complete`,
`failed` or `incomplete`. One retained `input` model is required. Output roles
are `final` and `prepared_intermediate`, without duplicate roles; dataset roles
are `input_data`. Validation/preparation and noncompleted jobs cannot admit a
`final` model. Noncompleted jobs carry a nonempty `type`/`message` failure;
complete jobs carry null failure.

Its `command` contains only `recorded_argv` and `executed: false`. The exact
fixture argv is `owned_fixture_not_executed`, followed by the input path, all
output paths in source order, then all dataset paths in source order. Its
`tool` is exactly `reported_version: owned_fixture_v1` and
`identity_scope: owned_synthetic_no_execution`. Each reported result contains
`name`, finite numeric `value`, `unit`, `subject_ref` of a declared model/data
item, and an evidence `ArtifactRef`. This format describes fabricated context;
it does not represent execution by PHENIX.

The native reader accepts only `manifest.json` with these exact retained pins:

| Retained source | Manifest SHA-256 | PHENIX state and model roles |
|---|---|---|
| [START attempt04](../data/coscientists/openscientist/retained_1sar_t05_population_2026_12_06_attempt04/manifest.json) | `ef54a865cc9671ca21c64189111a9b4e05ed2a4e6814c2210e40ea37c8251979` | `complete`; submitted `input` and `prepared_intermediate` |
| [START attempt01](../data/coscientists/openscientist/retained_1sar_t05_population_2026_12_06_attempt01/manifest.json) | `221c3e0249b8b2fa14c04f7a83eccea69a1916006e699b54d2f6b06d95f3afd2` | `not_started`; submitted `input`, preserved parent diagnostic failure |

Both retain the original START model, with digest
`6b34c5d0dec6647df20eae9021ff7d511d6dedc03b4349c0b634d8e5b1f869e4`.
The report keeps the archive/member alias separately as `source_subject_ref`.
The native reader calls the existing offline T05 replay on the retained
106-artifact or 32-artifact inventory. It does not call a licensed installation.
The complete route preserves the recorded PHENIX 2.0-5936 version evidence,
owning-process argv, ordered trim/build/primary/printable/count call receipts,
CLI options and native-reported results. Trim's retained native status 255 has
a successful caller interpretation; completion is not inferred from a rule
that every native return code must be zero.

Attempt01 stopped at standalone Probe before the PHENIX branch launched.
`job.parent_diagnostic_state` is `failed`, `job.state` is `not_started`, and
`job.failure_scope` identifies the parent diagnostic. Missing PHENIX capture
fields are not evidence of a failed executed PHENIX job. Its version evidence
does not establish that the validation subjob ran.

Pair absence is explicit:

| Reason | Applicable source condition |
|---|---|
| `validation_only` | Complete validation/preparation source; no refinement final |
| `missing_final` | Complete owned refinement source without an admitted final |
| `failed_job_no_admitted_final` | Failed/incomplete owned job or the native pre-PHENIX failure; does not assert that PHENIX launched |
| `unsupported_pair_input` | Complete owned refinement source with declared final, deliberately imported without a pair assessment |
| `missing_start` | Reserved name; neither current reader admits a source without its retained submitted input |

A requested pair that fails admission or parsing is refused. The adapter does
not silently replace that request with unavailable coverage. Changing a
descriptor reason cannot make a validation intermediate into a refinement
final or promote an incomplete source to a complete job.

## Read the report

`job_reported_results` preserves source claims and their source-artifact/field
locators. Owned claims are marked `fabricated_owned_fixture_claim`; real T05
values are `native_reported_not_independent_measurement`. PHENIX `n_atoms` is
the scoring denominator, not the coordinate API's heavy-atom inventory. The
report retains prepared-input identity, native selection and options so these
different quantities can be interpreted in their actual contexts.

`pair_assessment`, when present, is the full resource API report. Its
`observations` are computed from the declared coordinate bytes; supplied logs,
datasets and reported claims remain `unaudited_context_only`. Hashing supplied
context verifies byte identity, not its scientific correctness. The owned
fixture has four noncollinear C-alpha atoms and oxygen-only waters; its score
999 is deliberately unrelated to its coordinate change. It is not a real
protein, deposition or PHENIX refinement result.

The requested-pair parser supports ASCII fixed-column PDB with one implicit
model, blank altloc fields, explicit uppercase elements, integer residue
numbers and finite coordinates, occupancy and B factors. Explicit
`MODEL`/`ENDMDL`, mmCIF, alternate conformers, malformed or duplicate normalized
heavy-atom identities are refused. H/D atoms are excluded. Matching uses chain,
integer residue number, insertion code, residue name and atom name. The report
preserves matched, added, removed and fitted populations; it does not infer
sequence correspondence, symmetry, a biological assembly or a preferred
conformer. See the [pair guide](first_use.md#4-assess-your-own-starting-and-final-pdb-files)
for the exact Cartesian/Kabsch conventions and alignment-unavailable cases.

`retained_evidence_verification` describes byte/replay consistency. It explicitly
sets `independent_scientific_validation: false`. Recorded argv and executable
identities are provenance, not commands to run or installed-runtime attestation.
`upstream_job_id` stays null; locally assigned import/job references do not
manufacture an upstream identifier. Missing proposals and effective PHIL
(PHENIX parameter settings) remain null with an explicit status.

All reports have `assessment_verdict_status: informational` and empty
`pass_criterion_bindings`. Coverage leaves experimental fit, independent
cross-tool agreement and a quality/improvement verdict unavailable. The
retained native `scientific_holds` preserve false development/enrollment/
freeze/execution/outcome flags, null selection, empty outcomes and criterion
bindings, and held REFMAC follow-up. A successful import establishes neither
refinement benefit nor scientific admission or readiness for a study.

## Dates and portability

Top-level `generated_at` is report assembly time; the nested pair report has
its own assembly time. `dates.recorded_execution_at` remains null with
`not_recorded_no_directory_date_inference`. Folder names and the helper's
authoring date are not execution timestamps. `index.json` records the helper's
actual generation time and source hash. Compare repeated reports with
`generated_at` removed recursively, while preserving source and method pins.

Keep the owned descriptor, source, models, data, evidence and pair manifest
together. Native descriptors depend on their explicit relative `evidence_root`
and the complete retained directory in the checkout. Moving only a report or
descriptor does not move its evidence. When relocating a bundle, preserve old
descriptors/reports and create a new descriptor with the correct local root;
its raw descriptor digest will change. Historical absolute paths inside native
receipts remain descriptive strings and are not opened on the new machine.
No native source file needs to be rewritten for a local import.
