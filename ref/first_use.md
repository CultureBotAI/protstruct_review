# First use: retained evidence and your own coordinate pair

This is a checkout-based resource. The routes below read local evidence and
write reports without PHENIX, CCP4, network access, or a new refinement run.
They answer different questions:

| Route | Result | Boundary |
|---|---|---|
| Retained 1SAR assessment | Actual starting/package comparison and five control cohorts | Fixed retained archive; informational, with unavailable evidence preserved |
| START T05 diagnostic replay | Verified native evidence captured previously, including a portable START parent and an owned control | Implementation/population diagnostic; no new native execution or calibration |
| Current EVAL → QDS example | One informational NMR precision value from retained 1D3Z | Ensemble dispersion, separate from X-ray refinement or accuracy |
| Your own PDB pair | Coordinate displacement, B-factor changes, inventories, and explicit coverage | Supported fixed-column subset; no experimental-fit or quality grade |

## Bootstrap once

Run commands from the repository root. Install the repository-selected Python
3.12 environment, including the extras used by the offline diagnostic:

```bash
uv sync --python 3.12 --locked --extra benchmark --extra slides
mkdir -p .temp
mkdir .temp/first-use
```

Dependency installation may need network access. `UV_OFFLINE=1` below applies
after that installation. Choose a new output directory if `.temp/first-use`
already exists; retain earlier reports and failures. Native tool configuration
is unnecessary for these routes. See [the tool guide](tools_and_measurements_guide.md) for the
difference between documented capabilities, runnable producers, and retained
evidence, and [oracle setup](oracle_tools.md) for opt-in native measurements.

## 1. Reproduce the retained 1SAR assessment

```bash
UV_OFFLINE=1 uv run --locked --extra benchmark --extra slides -- python scripts/assess_refinement.py \
  --output-json .temp/first-use/retained-assessment.json
```

The nonempty report separates `implementation_agreement`,
`final_model_quality_support`, and `change_relative_to_input` under
`case_study_1sar`, plus five entries under
`control_cohorts_evaluation.cohorts`. Check the starting and packaged-final
model subjects and SHA-256s in `case_study_1sar.provenance`, the retained
reflection identities, and `missing_conflicting_and_inapplicable_evidence`.
`assessment_verdict_status` remains `informational`, with empty criterion
bindings. The top-level `generated_at: 2026-10-18` is retained study metadata;
it is **not the time you executed this reproduction**.

The package's `1sar_final.pdb` is round 4. The actual input, deposition, later
retained rounds, and missing reported round 7 remain distinct. This example is
**1SAR (ribonuclease Sa), not 1NAR**. Read the
[assessment case study](research/refinement_assessment_case_study_2026-10-18.md)
and [dated source corrections](research/refinement_assessment_source_corrections_2026-11-09.md)
before interpreting a change as improvement. The report does not accept an
arbitrary replacement archive or new structure pair.

## 2. Replay the actual START/control T05 evidence

```bash
UV_OFFLINE=1 uv run --locked --extra benchmark --extra slides -- python scripts/onesar_t05_diagnostic.py \
  --replay data/coscientists/openscientist/retained_1sar_t05_population_2026_12_06_phantom_control01 \
  > .temp/first-use/t05-control-replay.json
```

The persisted receipt must contain `complete: true` and
`status: retained_instrumented_diagnostic_replayed`. The control receipt has
`subject: owned_three_oxygen_water_control`, `artifacts_verified: 147`, and a
nonempty `populations.owned_control`. Its `comparison` is null by design; it
is an owned implementation control. The command also replays the complete
portable parent internally: `subject: archived_1sar_START`, 106 artifacts,
both `standalone` and `phenix` populations, and a nonempty comparison.
The retained parent populations/comparison remain inspectable in
`parent-start/populations.json` and `parent-start/comparison.json`.
The retained `parent-start/manifest.json` SHA-256 is
`ef54a865cc9671ca21c64189111a9b4e05ed2a4e6814c2210e40ea37c8251979`.

Replay verifies the control's `control-predictions.json`, including
`all_predictions_met: true`; it does not produce new native observations.
Check the receipts' `scientific_holds`: empty outcomes and criterion bindings,
false development/enrollment/freeze/execution/outcome flags, null selected
identifier, and held REFMAC follow-up. The
[diagnostic result record](research/1sar_t05_native_population_results_2026-12-06.md)
explains source/target populations and why equal scoring denominators do not
establish equal denominator rules. These diagnostics do not authorize a
trajectory, study outcome, or independent-oracle calibration.

## 3. Reproduce one complete current-contract EVAL → QDS

```bash
UV_OFFLINE=1 uv run --locked --extra benchmark --extra slides -- python scripts/adhoc/assessment_first_use_2026_12_08.py \
  --verify --output-dir .temp/first-use/contract4
```

The [dated example bundle](../data/examples/assessment_2026-12-08/) contains
`EVAL_1d3z_firstuse_2026-12-08.yaml` and
`QDS_1d3z_firstuse_2026-12-08.yaml`. The source EVAL owns the complete relevant
Structure, Tool, recommendation, and assumption snapshots, its typed emission
context, and the replay pin for raw runs, snapshots, context, implementation,
and canonical QDS bytes. All YAML is emitted with `yaml.safe_dump`.

The helper calls the existing
`scripts/t17_nmr_ensemble.py::run_precision(data/pdb_mtz/1d3z.pdb)` and
`render_yaml`, retaining the full result in `nmr-precision.json`. The input
PDB's digest and upstream provenance are in
[`fixture_provenance.yaml`](../data/pdb_mtz/fixture_provenance.yaml).
The measurement is the ordered-core mean Cα RMSF about the ensemble mean after
superposition onto model 1, with the existing wrapper's core selection. It
describes ensemble dispersion; it does not measure structural accuracy.
The source observation records actual execution time, input/method hashes,
Biotite version, model/residue counts, whole-chain context, and per-residue
RMSFs. The measurement's ensemble selector resolves to a source-owned
`NmrEnsembleQuality` row with the same exact subject, measured model count,
tool, precision value, and selection context. It is not a new calibration or
study outcome.

Inspect the replayed QDS's `emitter_contract_version: '4'`, `coverage_scope:
partial`, exact `subject_ref`, source/run/context references, and nonempty
`nmr_validation_summary.nmr_ensemble_precision_rmsd`. That scalar carries the
numeric value, unit, `pass_status: informational`, tool/family and source
measurement identity. The replay comparison is retained as
`QDS_1d3z_firstuse_2026-12-08.yaml.source`; `receipt.json` records its path and
canonical output hash. The rejected mutation is retained as
`wrong-context/EVAL_1d3z_firstuse_2026-12-08.yaml.source`, with its path/hash
also bound by `wrong-context/refusal.json`. These are non-issued archives;
the canonical issued `.yaml` files remain in the dated example bundle.
Changing the requested model in the context while retaining the true
measurement subject must refuse emission because no evidence remains for
the requested subject.

The self-contained authoring source is
[`assessment_first_use_2026_12_08.py`](../scripts/adhoc/assessment_first_use_2026_12_08.py).
Its original creation command was `python scripts/adhoc/assessment_first_use_2026_12_08.py
--create`, restricted to its observation date and a nonexistent destination.
Use `--verify` to reproduce issued evidence. For a new observation, use new
dated identities and source records, retaining the previous bundle.
The QDS emitter consumes prepared measurements; it does not infer missing
metrics, and this NMR example is separate from the synthetic pair below.

For one bounded acceptance command covering all three routes with native
configuration deliberately unavailable, use the already installed environment:

```bash
UV_OFFLINE=1 uv run --locked --extra benchmark --extra slides -- python scripts/adhoc/assessment_first_use_2026_12_08.py \
  --canary --output-dir .temp/first-use/canary
```

It records the actual CLI arguments, exit codes, stdout/stderr, and a
`canary-receipt.json` after checking persisted subjects, source dates, numeric
content, the 147-artifact control/106-artifact parent identities, the bound
archival paths/hashes, and the wrong-context refusal. It applies the existing
canonical-carrier guard to the persisted output directory and records a
passing `canonical_carrier_check`; these retained outputs can remain under
`.temp` during subsequent validation. It invokes the current Python directly after replacing
native paths and PATH with unavailable locations. The normal
`scripts/test_assess_pair.py` suite runs this same bounded command path in
Linux/macOS CI's locked Python 3.12 benchmark environment; it does not create
another environment. Exact numerical replay requires the retained Biotite
version (1.7.1). The test explicitly skips that canary when Biotite is absent
or a different version is installed, as in the supported Python 3.11 lock.
The pair-interface and source-owned QDS replay checks still run. A broken
installation of the exact version fails; it is not treated as absence.
Neither the optional skip nor a different Python environment substitutes for
the required Python 3.12 benchmark gate. Direct `--verify`/`--canary` commands
remain strict and require the evidence-producing version.

## 4. Assess your own starting and final PDB files

First exercise the small synthetic coordinate pair. It contains four Cα atoms
and oxygen-only waters, and is not a real protein or a deposition:

```bash
UV_OFFLINE=1 uv run --locked --extra benchmark --extra slides -- python scripts/assess_pair.py \
  data/examples/assessment_2026-12-08/pair-manifest.json \
  --output-dir .temp/first-use/own-pair
```

`assessment.json` contains five matched heavy-atom keys, four matched Cα keys,
one added water oxygen, and no removed keys. The direct shared-heavy-atom RMSD
is 0.2236 Å; the direct Cα RMSD is 0.25 Å. These are arithmetic fixture checks,
not accuracy or benefit thresholds. The report separately names the global
and per-chain Kabsch-fitted Cα RMSDs.

The supported input subset is **ASCII, fixed-column PDB with one implicit
model**, blank altloc fields, explicit uppercase elements, integer residue
numbers, nonempty atom/residue names, and finite coordinates, occupancy and
isotropic B factors. Explicit `MODEL`/`ENDMDL`, alternate conformers, mmCIF,
empty selections, malformed fields, and duplicate normalized heavy-atom keys
are refused. H/D atoms are excluded from measurements. The API does not
convert formats or choose an alternate conformation/model for you.

Atoms match by chain, integer residue number, insertion code, residue name,
and atom name; a matched key changing element is refused. No sequence or
symmetry mapping is inferred. Renumbering therefore creates unmatched atoms.
Every start/final/matched/added/removed key and the exact Cα fit population is
retained in `selection_identity`. Distances use the supplied Cartesian frames;
the Kabsch fit uses all matched standard-amino-acid Cα atoms without trimming.
Fewer than three noncollinear matched Cα positions in either model make that
global or per-chain fit explicitly unavailable. A pair with no shared keys
still has inventory information, with coordinate displacement unavailable.
There is no occupancy weighting, periodic imaging, biological assembly
inference, or bond/angle/geometry-quality assessment.

Use the committed `pair-manifest.json` as the schema example. Required fields:

| Field | Contract |
|---|---|
| `schema_version` | Exact string `"1"` |
| `assessment_id` | Nonempty caller-chosen label |
| `selection` | Exact string `"all_supported_heavy_atoms"` |
| `start`, `final` | `path`, lowercase `sha256`, and `subject_ref: pdb:sha256:<same digest>`; optional description |
| `datasets` (optional) | File identity plus description and `subject_ref: data:sha256:<same digest>`; bytes are checked but format/experimental interpretation is unaudited |
| `supplied_evidence` (optional) | File identity, description, and the exact subject of a declared model or dataset |
| `reported_claims` (optional) | Subject, text, and `evidence_refs` listing supplied-evidence paths for that same subject; an empty list means no supporting evidence was supplied |

Paths are local absolute paths or relative to the manifest directory. Duplicate
JSON keys, unknown fields, nonfinite constants, wrong subjects, missing files,
and changed bytes fail. To prepare a new manifest, calculate hashes from the
actual starting/final files, not a replacement deposition:

```python
import hashlib
import json
from pathlib import Path

manifest = {"schema_version": "1", "assessment_id": "my-pair",
            "selection": "all_supported_heavy_atoms"}
for role, filename in (("start", "my-data/start.pdb"), ("final", "my-data/final.pdb")):
    path = Path(filename).resolve()
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    manifest[role] = {"path": str(path), "sha256": digest,
                      "subject_ref": "pdb:sha256:" + digest}
with Path(".temp/my-pair-manifest.json").open("x", encoding="utf-8") as handle:
    json.dump(manifest, handle, indent=2, allow_nan=False)
```

Then run `scripts/assess_pair.py .temp/my-pair-manifest.json --output-dir
.temp/my-pair-report` in the locked environment. The CLI refuses existing
output directories, keeps `manifest.input.json`, and writes either
`assessment.json` or a nonzero-exit `failure.json`. Inputs are never rewritten.
Retain the declared source files alongside reports for later replay.

For a read-only Python caller, import `assess_pair` with `scripts/` on the
module path and call `assess_manifest(Path(...))`, or
`assess_pair(manifest_dict, base_dir=Path(...))`. Both return dictionaries and
perform no writes or external execution. The file API also records the raw
manifest digest. The report pins its source implementations and NumPy version.

`supplied_context` remains explicitly unaudited: hashing a log is not checking
its scientific claim. `coverage` marks experimental fit, geometry validation,
independent cross-tool agreement, and quality/improvement criteria unavailable.
Supplying a dataset does not compute an R factor. The JSON is an informational
pair report, not an automatic EVAL/QDS or scientific-state promotion. Existing
calibration, criterion, and REFMAC holds are unchanged.
