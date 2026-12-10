# Import the retained 1SAR iter1 refinement request

[`scripts/retained_refinement_job.py`](../scripts/retained_refinement_job.py)
verifies one exact historical archive and its five named members, then returns
an informational JSON report. The reader keeps the assistant's requested
parameter map separate from retained output bytes and producer-reported PDB
header fields. It performs no native execution, extraction or report writes.

The archive contains a refinement request and matching named outputs, but no
execution receipt in this supported evidence. `job.state` therefore remains
`unknown_no_execution_receipt`, `completed_execution` remains null, and
`execution_provenance` remains `incomplete`. A successful import means that
the declared evidence was admitted; it does not mean that a completed run has
been established.

## First use

From a checkout with the locked Python 3.12 environment installed:

```bash
UV_OFFLINE=1 uv run --locked --extra benchmark -- python scripts/retained_refinement_job.py \
  data/examples/retained_refinement_job/onesar_iter1.json
```

The committed [descriptor](../data/examples/retained_refinement_job/onesar_iter1.json)
reads the retained ZIP directly and leaves pair coverage explicitly unavailable
because no materialized pair manifest is supplied. It does not copy the ZIP or
its members. The CLI prints one JSON report and exits 0. Admission failures
print a JSON object with `status: refused`, `error_type` and `reason` on stdout,
diagnostics on stderr, and exit 2. Callers choose whether and where to retain
stdout. Existing evidence should be preserved when creating new descriptors.

For checkout Python callers with `scripts/` on the module path:

```python
from pathlib import Path
from retained_refinement_job import JobEvidenceError, report_refinement_job

report = report_refinement_job(
    Path("data/examples/retained_refinement_job/onesar_iter1.json")
)
```

The single transport-independent function returns a dictionary or raises
`JobEvidenceError(ValueError)` / `OSError`. The installed `report_retained_job`
API, `protstruct-review job` CLI, and launch-bound read-only MCP interface route
this descriptor to that same reader. This does not establish upstream PHENIX
agent compatibility or supply the missing historical execution receipt. The
[existing retained-job reader](retained_phenix_job.md) and its two original
source formats remain supported.

## Evidence and descriptor contract

Every field in the example descriptor is required; unknown fields, duplicate
JSON keys and nonfinite numbers are refused. `schema_version` is string `"1"`
and `source_kind` is `onesar_iter1_archive_v1`. `import_id` is a local label.
`job_ref` binds the archive SHA-256, transcript member and exact tool-use ID;
it is not a verified upstream job ID. `subject_ref` binds the input model's
SHA-256. Neither can be changed to another request or another round.

`source_archive` contains `path`, `sha256` and `bytes`; the digest and size must
match the pinned historical ZIP. `artifacts` contains exactly these five roles,
each with `member`, `sha256` and integer `bytes` from the example:

| Role | Archive member | Bytes |
|---|---|---:|
| `input_model` | `data/1sar.pdb` | 118588 |
| `input_data` | `data/1sar.mtz` | 469312 |
| `output_model` | `data/1sar_refined.pdb` | 131997 |
| `output_data` | `data/1sar_refined.mtz` | 470208 |
| `request_transcript` | `provenance/iter1_transcript.json` | 22007 |

The full archive SHA-256 is
`9fc5352284b7ffa7763c633a3eb4d3d0db96b8c25a1be9bcea361722d2c53054`.
The report retains the archive identity, each role/member/digest/size, the
content-addressed subject and the separate `artifact:<archive-id>#<member>`
alias. A later-round file with a valid hash cannot substitute for iter1.

`evidence_root` is an explicit local directory, relative to the descriptor or
absolute. All artifact paths beneath it are canonical relative POSIX paths;
traversal, absolute paths, URIs, symlink components and nonregular files are
refused. ZIP members are read in memory with exact size/digest checks;
duplicates, encrypted entries and nonregular selected members are refused.
The reader rechecks filesystem snapshots before returning. These checks bind
retained bytes and do not attest to loaded code or an installed runtime.

## Requested and observed fields

`requested` is the exact input to
`toolu_01XtHYuju58eYjfYzKwcuGz3`, with a transcript JSON pointer and explicit
input-role bindings. It preserves the requested F-obs/SIGF-obs and R-free-flags
labels, individual sites/ADP/occupancies, isotropic ADP selection, five
macrocycles, ordered solvent and output prefix as original string values.
All 42 transcript records are assistant records; no matching tool-result
record exists in that transcript. The request is not actual argv or effective
PHIL (the settings actually used by PHENIX).

`observed.producer_header_fields` preserves the output PDB's program and
R-work/R-free/combined-R assertions, each with the exact output subject,
archive member, literal source line and one-based line number. The reported
version `1.21.2_5419` is a producer-header assertion. These values are not
independent measurements, and the header does not identify an executable.

`observed.execution` explicitly sets actual argv/cwd, effective PHIL, exit
status, stdout, stderr, executable identity, execution time and matching tool
result to null; `unavailable_fields` gives a scoped reason for each. Archive
timestamps and output presence cannot fill these gaps.

## Optional coordinate pair

The caller may materialize exact copies of the input/output model and MTZ
members into a separate local evidence directory. The import core itself
never extracts or writes files. Supply `pair_manifest` as a `path`/`sha256`/
`bytes` reference and set `pair_unavailable_reason` to null. Otherwise use a
null manifest and exact reason `no_materialized_pair_manifest`.

The pair manifest uses the existing [pair resource schema](first_use.md#4-assess-your-own-starting-and-final-pdb-files):
string `schema_version: "1"`, a nonempty `assessment_id`,
`selection: all_supported_heavy_atoms`, and `start`/`final` bound to the exact
`input_model`/`output_model` member digests. Each model row contains `path`,
`sha256`, `subject_ref: pdb:sha256:<digest>` and optional `description`.
`datasets` contains exactly two rows in input-data then output-data order;
each has `path`, `sha256`, `subject_ref: data:sha256:<digest>` and `description`.
Paths are relative to that manifest, beneath `evidence_root`. Optional
`supplied_evidence` and `reported_claims` must be empty: this import gets those
contexts from its pinned archive.

Before calling the unchanged pair API, the adapter checks each materialized
copy against its exact archive role, size, hash and subject. A requested pair
that fails admission is refused, rather than silently omitted. The returned
`pair_assessment` is the complete existing resource report, with its measured
coordinate/inventory observations and method limits. Computing that pair
does not establish completed execution, improvement, reflection retention or
free-mask correctness. MTZs are identity-bound context only here.

All reports remain `assessment_verdict_status: informational`, with empty
criterion bindings and unavailable experimental-fit, independent-agreement
and quality/improvement verdicts. Original-input qualification, shared ligand
restraints, scientific holds, development exclusion and the held REFMAC work
retain their existing status. This importer emits no EVAL/QDS records or new
scientific-readiness decision. Fresh collector/preregistration and native
pilot work are outside this historical format.

## Installed routing and retained captures

The public `report_retained_job(descriptor_path)` API, `protstruct-review job`
command and launch-bound `retained_job_report(job_id)` MCP tool use the same
reader. The `onesar_iter1_archive_v1` source kind selects the historical archive
contract above. The `phenix_refine_capture_v1` source kind selects the separate
retained-capture contract below. Neither route launches PHENIX. The optional MCP
transport does not establish compatibility with an untested PHENIX agent client.

The capture reader supports the exact registered 1SAR START pilot, including
valid failed captures. It replays the full retained inventory and source joins;
a supplied manifest digest alone is insufficient. `capture_report` preserves
the reconstructed process status, native status, requested and effective
parameter evidence, output roles, reflection-retention audit, producer claims
and scientific holds. Operational completion does not imply refinement benefit.

Keep the descriptor, optional pair manifest and any new report outside the
immutable capture directory. A portable layout is:

```text
retained-job/
  descriptor.json
  pair.json                 # optional
  capture/
    manifest.json
    original.pdb
    original.mtz
    ...                     # unchanged complete retained bundle
```

The descriptor has exactly these fields:

| Field | Capture value or binding |
| --- | --- |
| `schema_version` | String `"1"`. |
| `import_id` | Caller-assigned report identity. |
| `source_kind` | `phenix_refine_capture_v1`. |
| `evidence_root` | Local parent directory, for example `"."` in this layout. |
| `source_manifest` | `{path, sha256, bytes}` for `capture/manifest.json`; all three are verified. |
| `job_ref` | `retained:sha256:<exact manifest SHA-256>#phenix-refine`. |
| `subject_ref` | `pdb:sha256:<exact starting-model SHA-256>`. |
| `pair_manifest` | A verified `{path, sha256, bytes}` reference outside `capture/`, or `null`. |
| `pair_unavailable_reason` | `null` with an attached pair; otherwise `no_separately_verified_pair_manifest` for a complete capture or `capture_incomplete` for an incomplete one. |

A requested pair requires operational capture completion. Use the existing
schema-1 pair contract and preserve both dataset rows in order: the original
MTZ, then the combined original-observation/calculated-column export. Pair
model subjects use `pdb:sha256:<digest>`; dataset subjects use
`data:sha256:<digest>`. The capture reader binds each pair path to the exact
retained input/output role, as well as its bytes, size, hash and subject. This
preserves role identity even when two files have identical bytes. Unlike the
historical archive reader, this narrow capture route does not accept detached
materialized copies as pair inputs. It does not add claims from the pair
manifest: `reported_claims` and `supplied_evidence` must be absent or empty.

An attached `pair_assessment` is a separate informational coordinate comparison;
the nested replayed `capture_report` stays unchanged. Its dataset context does
not replace the separate reflection-retention audit. An unsupported or
contradictory requested pair is refused rather than silently omitted. An
incomplete capture with the correct absence reason returns an informational
report with `complete: false`; file presence cannot turn it into a completed
job. The CLI reports a valid incomplete record normally, while a refused record
exits 2 and does not write an accepted output file.

The small package contains the readers and their pure replay dependencies, not
the external archive, a licensed installation or captured job bundles. Replay
does not require Gemmi or an installed native producer; static qualification and
opt-in execution have separate dependencies and prerequisites. Installed source
snapshots identify direct report/pair implementations and are explicitly not
loaded-runtime attestation. Scientific readiness, enrollment, outcomes and
criterion bindings remain unchanged.
