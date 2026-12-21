# Installable informational beta

`protstruct-review` 0.1.0b1 installs a bounded reporting interface on Python 3.11
and 3.12. It measures a declared supported PDB pair, reports an explicitly
declared retained job, and replays three hash-identified T05 evidence bundles.
All results remain informational: no quality criterion, refinement benefit,
independent scientific validation, or study readiness is inferred.

The distribution target is the repository's scoped **GitHub prerelease**, with
a wheel, source archive and `SHA256SUMS`. This guide does not claim publication
to PyPI. Before publication, use the exact locally built artifact paths below.
After publication, the corresponding GitHub release asset URLs are installable.
The release page and its retained receipts establish which artifacts were
actually published and validated.

## Install and run the owned examples

Use an explicit Python 3.11 or 3.12 interpreter and a fresh environment. From a
directory outside the source checkout, install the wheel you downloaded/built:

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install /path/to/protstruct_review-0.1.0b1-py3-none-any.whl
.venv/bin/protstruct-review --version
.venv/bin/protstruct-review examples ./owned-examples
.venv/bin/protstruct-review pair ./owned-examples/pair/pair-manifest.json --output-dir ./pair-report
.venv/bin/protstruct-review job ./owned-examples/owned-success/descriptor.json --output-file ./job-report.json
.venv/bin/protstruct-review job ./owned-examples/owned-failed/descriptor.json --output-file ./failed-job-report.json
```

Dependency installation may require network access. The installed report
commands use local files only. Do not set `PYTHONPATH` to the checkout.
`python -m protstruct_review` exposes the same report CLI.

The explicit GitHub asset URL, once published, is:

```bash
.venv/bin/python -m pip install https://github.com/CultureBotAI/protstruct_review/releases/download/v0.1.0b1/protstruct_review-0.1.0b1-py3-none-any.whl
```

The source-install route uses the separate
`protstruct_review-0.1.0b1.tar.gz` asset and builds with the exact declared
`hatchling==1.33.0` backend. Verify the downloaded files against the release's
`SHA256SUMS` before installation. The base dependencies are NumPy, Pydantic and
PyYAML; installing the base artifact does not install the development group or
the optional agent/benchmark/rendering extras.

The examples are owned synthetic coordinates and fabricated jobs. They are not
depositions or PHENIX execution results. The pair has five matched heavy atoms,
four matched Cα atoms, one added water oxygen and no removed keys. Its direct
heavy-atom RMSD is 0.2236 Å and direct Cα RMSD is 0.25 Å; these are arithmetic
checks for a tiny fixture, not scientific thresholds. The job's score 999 is
preserved as `fabricated_owned_fixture_claim` and never replaces a measured
coordinate value. The failed job preserves its failure and has no final pair.

Examples copy into a new directory, including a digest inventory. Pair output
directories and `--output-file` destinations must be new. Pair refusals retain
`failure.json`; job/replay refusals return JSON on stdout, diagnostics on stderr,
and exit 2. Existing destinations are refused. Keep input/evidence bytes and
reports together for replay. `generated_at` records report assembly time, not
native execution time.

### If a retained pair is refused

Check the element field in PDB columns 77–78. Version 0.1.0b1 requires
uppercase symbols. A mixed-case ion such as `Ca` can stop the entire
assessment. Keep the input bytes, manifest and `failure.json` together.
A refusal leaves displacement unknown. Zero would imply a measurement.
The [1SAR walkthrough](https://github.com/CultureBotAI/protstruct_review/blob/af215db15731378cebb791e3eef28cd88b9d4bc2/ref/research/reporting_trial_2026-12-20.md) shows both
a supported pair and a refusal. For a supported pair, report the shared
atom count and list additions and removals separately.

## Public Python API

```python
from pathlib import Path
from protstruct_review.api import (
    JobEvidenceError, assess_manifest, assess_pair,
    copy_examples, report_retained_job, replay_t05,
)

paths = copy_examples(Path("owned-api-examples"))
pair = assess_manifest(Path(paths["pair"]))
job = report_retained_job(Path(paths["owned_success"]))
```

`assess_pair(manifest_dict, base_dir=Path(...))` accepts the same schema-1 pair
manifest directly. `assess_manifest` additionally retains its raw manifest
digest. Both return dictionaries without writes. `report_retained_job` raises
`JobEvidenceError(ValueError)` for rejected evidence; ordinary file failures
may raise `OSError`. No public report/replay API runs a native executable or
provider. Only `copy_examples` writes, to the explicit new destination.

`protstruct_review.api` and the two installed executables are the supported
beta interface. `_internal` modules are private compatibility implementations;
their native/benchmark helpers are not supported installed operations. The
package does not install a global `scripts` package or mutate `sys.path`.
The public package API requires a built installation; editable installs and
importing that API directly from a source checkout are unsupported in this beta.
Checkout users keep the established direct `scripts/` APIs and locked environment.
The six historically pinned reader, capture and pair modules remain byte-identical
in the checkout. A small deterministic build hook makes exact package-relative
import, sibling source-location and regular-file admission adjustments in private
installed copies, removes the checkout-only import-path insertion, and refuses
changed canonical inputs. Their canonical bytes and historical pins remain unchanged.
The installed pair reader opens input files without blocking and checks that the
opened file is regular before reading its bytes. This covers the pair manifest,
starting/final models, datasets and supplied context. The public T05 replay API
uses the same admission rule for both reads of its manifest. These checks refuse
FIFOs and other nonregular inputs; they do not change coordinate calculations or
claim general concurrent-filesystem attestation.
Source hashes in newly assembled reports identify the
actual packaged implementation bytes. Historical reports and receipts retain
their original implementation pins.

The pair input subset is ASCII fixed-column PDB with one implicit model,
blank alternate-location fields, explicit uppercase elements, integer residue
numbers and finite coordinates, occupancy and isotropic B factors. Explicit
`MODEL`/`ENDMDL`, mmCIF, alternate conformers, malformed/duplicate identities
and empty selections are refused. H/D atoms are excluded. Matching uses chain,
integer residue number, insertion code, residue name and atom name. Kabsch
fitting uses every matched standard-amino-acid Cα without trimming, globally
and by chain. Insufficient noncollinear Cα positions make alignment explicitly
unavailable. The result retains matched/added/removed populations and source
hashes. No symmetry, sequence mapping, occupancy weighting, geometry-quality
score or experimental fit is inferred. See [the reviewed pair contract](https://github.com/CultureBotAI/protstruct_review/blob/f712398303dd4de02c00382bb55789d6c57a9361/ref/first_use.md#4-assess-your-own-starting-and-final-pdb-files).

The [reviewed retained-job descriptor contract](https://github.com/CultureBotAI/protstruct_review/blob/f712398303dd4de02c00382bb55789d6c57a9361/ref/retained_phenix_job.md) accepts the owned
fixture format and the exact retained START attempt04/attempt01 diagnostic
manifests. Those real retained jobs are PHENIX validation/preparation, with a
prepared intermediate or a parent diagnostic that stopped before PHENIX.
They are not completed refinements. A supplied log's hash proves byte
identity, not its scientific claim. Native values remain
`native_reported_not_independent_measurement`.

## Retained refinement reports

Two additional descriptor kinds use the same `report_retained_job` Python API,
`protstruct-review job` CLI, and read-only MCP interface bound to the retained
inputs selected at launch. They require externally supplied evidence; the
package does not include large native bundles or launch PHENIX or an agent
controller.

- `onesar_iter1_archive_v1` verifies the pinned historical 1SAR archive, its five
  specified members, and the retained parameter request. Its execution state
  remains `unknown_no_execution_receipt`, with `completed_execution: null`.
  Requested parameters are not an observed command or effective PHIL file.
  Output coordinates can support an informational pair assessment when the
  exact materialized inputs are supplied, but output presence does not prove
  successful execution. Header values remain
  `producer_reported_not_independent_measurement`.
- `phenix_refine_capture_v1` replays a capture manifest and its retained inputs,
  outputs, command, parameters, and returned status. A complete capture retains
  `capture_report.status: operational_capture_complete` and
  `capture_report.scientific_status: informational_only`. It supports an
  operational execution report, not an independent measurement of refinement
  benefit. An incomplete capture remains a valid report of missing or failed
  execution evidence; it must not acquire a final pair assessment.

Owned complete and incomplete capture controls retain
`evidence_origin: owned_synthetic_fixture`. They exercise installed routing and
refusal behavior but are not real refinement jobs. The registered one-cycle
1SAR pilot now has retained native execution and corrected offline replay,
with installed Python, CLI and read-only MCP acceptance. The original outer
collector return 2 remains recorded separately from native/worker return 0;
the offline correction did not rerun refinement. Reflection retention is
`not_preserved`, so this is reporting interoperability evidence, not a successful
scientific comparison or proof of refinement benefit.

The report is at repository path
`ref/research/phenix_installed_reporting_pilot_2026_12_09_results.md`; its external
source/evidence bundle is under
`data/coscientists/openscientist/phenix_reporting_pilot_2026_12_09/`.
Those repository materials are not embedded in the installed distribution.
The local stdio MCP exchange does not establish PHENIX agent-host compatibility,
and no agent controller ran. These reports remain informational with empty
pass-criterion bindings and do not release study or execution holds.

## External T05 evidence

Large scientific evidence is deliberately outside the core distribution. Supply
a complete retained directory (a portable copy is acceptable) and its original
manifest digest. No downloader or directory scan chooses evidence for you.
These exact historical bundles are supported:

| Bundle | Manifest SHA-256 | Retained result |
|---|---|---|
| START attempt04 | `ef54a865cc9671ca21c64189111a9b4e05ed2a4e6814c2210e40ea37c8251979` | Complete START diagnostic; 106 artifacts |
| START attempt01 | `221c3e0249b8b2fa14c04f7a83eccea69a1916006e699b54d2f6b06d95f3afd2` | Retained failure before PHENIX; 32 artifacts |
| Owned water control01 | `769d1e2891b67fcb264c12f990dae523fccfe21d727ddcf067ab41d6d31cfad3` | Complete control plus portable START parent; 147 artifacts |

The directories are respectively
`data/coscientists/openscientist/retained_1sar_t05_population_2026_12_06_attempt04`,
`..._attempt01`, and `..._phantom_control01` in the repository. Retain the whole
selected directory; adding, dropping or changing inventory files refuses replay.
Historical absolute native receipt paths are descriptive and are not opened on
the new machine. Do not rewrite original receipts to relocate them.

```bash
.venv/bin/protstruct-review replay-t05 /local/evidence/control01 \
  --manifest-sha256 769d1e2891b67fcb264c12f990dae523fccfe21d727ddcf067ab41d6d31cfad3 \
  --output-file ./t05-replay.json
```

The Python equivalent is `replay_t05(Path("/local/evidence/control01"),
manifest_sha256="769d1e2891b67fcb264c12f990dae523fccfe21d727ddcf067ab41d6d31cfad3")`.
Replay checks both the original manifest hash and the complete evidence
inventory, then recomputes retained populations/joins with the existing reader.
It preserves scientific holds, including false execution authorization, empty
outcomes/criterion bindings and held REFMAC follow-up. The small packaged Probe
`SOURCE_SHA256SUMS` resource preserves its original
`75a20e48eefb2bc5334dab54f47ccdb5381504391f7c63a1ee41a93c039d105c`
digest; it is a hash catalog, not Probe source or a binary.

## Optional read-only MCP

Install the same exact wheel with the agent extra:

```bash
.venv/bin/python -m pip install '/path/to/protstruct_review-0.1.0b1-py3-none-any.whl[agent]'
.venv/bin/protstruct-review-mcp --job example ./owned-examples/owned-success/descriptor.json
```

The extra requires `mcp==2.3.0`. Connect through MCP stdio and request the
`retained_job_report` tool with `{"job_id": "example"}`. Each `--job ID PATH`
binds one descriptor at launch; unknown IDs and request-supplied paths cannot
select another job. The server offers one read-only tool, no HTTP transport and
no provider/native execution. Missing SDK/metadata or an incompatible SDK
version refuses launch explicitly; a broken installed SDK remains an error.

The installed launcher is a wheel script, not a console import wrapper. It
sets `sys.dont_write_bytecode = True` immediately after importing built-in
`sys`, before importing the package or SDK. Acceptance compares cold installed
launch writes with a separate interpreter-startup baseline; it does not hide
application writes using an externally set `-B` flag. Python startup itself may
write caches before application code begins.

## Support and resource boundary

| Operation | Python 3.11 | Python 3.12 | Additional requirement |
|---|---|---|---|
| Owned examples; supported pair/job API and CLI | Supported | Supported | Base runtime only |
| Supported offline T05 replay | Supported | Supported | Complete explicit external evidence, matching manifest hash |
| Read-only MCP over the installed launcher | Optional | Optional | Exact `agent` extra |
| Full harness, EVAL→QDS authoring/replay | Checkout workflow | Checkout workflow | Canonical schema/catalog/registries and frozen contracts |
| Exact retained Biotite 1.7.1 T15/T16 replay | Not supported by the 3.11 lock | Optional checkout workflow | Python 3.12 plus locked benchmark extra and retained evidence |
| New PHENIX/CCP4/native execution | Outside this installed beta | Outside this installed beta | Separate licensed installations and explicit research workflow |

EVAL→QDS is excluded because correct emission/replay needs the complete
registry, source-owned snapshots, current authoring admission and immutable
contract dispatch. The beta does not ship an incomplete substitute or alter
frozen implementation bytes/pins. The full required Python 3.12 benchmark gate
and reviewed-head Linux/macOS CI remain necessary for repository changes;
package smoke coverage does not replace them.

The wheel/source archive contain owned code, generated models unchanged,
owned synthetic examples, the small hash catalog and release documentation.
They contain no retained large scientific evidence, deposited structures,
licensed installations/source/dictionaries, native executables, source history,
credential material, or ignored work directories. Read installed resources
through `importlib.resources`; no repository cwd or writable installation is
required. Code is BSD-3-Clause; authored documentation/fixtures are CC-BY-4.0.
See `LICENSE`, `LICENSE-DOCS.md`, `THIRD_PARTY_NOTICES.md` and `CITATION.cff` in
the source archive (license metadata and citation also ship in the wheel).

## Release preparation

Build from the reviewed source with the pinned PEP 517 backend. `uv build`
produces the wheel and source archive. Keep build logs and compute SHA-256s of
both final files into `SHA256SUMS`; inspect archive contents before publishing.
Install the wheel in fresh base Python 3.11/3.12 environments on Linux/macOS
outside the checkout. Rebuild/install the source archive separately. Use
`scripts/adhoc/package_smoke_2026_12_08.py` with the installed interpreter's
`-I` flag to retain actual CLI/API content, failure, resource, portable T05 and
optional installed-MCP protocol/cache checks. Its inputs/outputs are documented
in the helper; successful invocation produces `acceptance.json`.

The complete external replay option also checks unsupported digests and changed
manifest bytes through the installed API and CLI, preserving the original
evidence and requiring no accepted result file. For the separate local native
job checks, additionally supply `--t05-start-evidence /local/evidence/attempt04`
and `--t05-failed-evidence /local/evidence/attempt01`. These check the real
validation/preparation job reports and the successful return of the retained
failed diagnostic, including source identities, absent refinement pairs and
scientific holds. Acceptance receipts identify these optional checks separately;
the default CI matrix does not claim to exercise the local native-job checks.
Artifact inspection verifies this guide's contract links in both wheel and
source archive against the explicit reviewed commit URLs above.

The packaging workflow covers this small installation matrix separately from
the existing Stage 3/4 scientific gates. Before tagging, require both the
package checks and the required reviewed-head scientific CI, verify the
`CITATION.cff` version and changelog, and review artifact inventories and
checksums. This prerelease omits the optional `date-released` field under
`LICENSE-DOCS.md`; upon publication, verify the actual publication timestamp
in the retained release receipt. Merge approval is a distinct repository workflow requirement.
Publish the approved version as a GitHub prerelease with the exact reviewed
wheel/source/checksum assets and bounded release notes. Do not reuse an existing
tag or silently replace published assets. Do not describe preparation or a
successful build as an already published release.

Build configuration follows the official
[PyPA packaging guide](https://packaging.python.org/en/latest/tutorials/packaging-projects/),
[Hatch build configuration](https://hatch.pypa.io/latest/config/build/), and
[Hatch wheel shared-script configuration](https://hatch.pypa.io/latest/plugins/builder/wheel/).
