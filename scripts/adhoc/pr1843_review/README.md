# PR #1843 review helper provenance

Issue #1847 tracks retention of the historical review helpers and their source
manifest. The current entry points are the existing product builder and
regression tests documented below. This directory records provenance and
commands; it adds no new helper interface and is not a fresh QC receipt.

## Historical sources

[`source_history.json`](source_history.json) maps each of the 12 files in
[`sources/`](sources/) to its original repository-relative orchestration path,
complete SHA-256, byte count, purpose, and known result or supporting receipt
paths. The `.source` files retain the original bytes, including historical
formatting and context assumptions. They are non-operational historical source,
not portable entry points. In particular, they depend on the original evidence
location, sibling worktree, installed environment, or coordination state and
cannot run unchanged from an arbitrary location.

The originals and all results remain in the canonical root's
`.orchestration/evidence/7624-pr1843-final-review-merge/`. The reused QC helpers
also cite earlier receipts under
`.orchestration/evidence/5177-merge1678-stage4/`. Those paths describe retained
local evidence; a checkout need not contain that evidence to inspect the source
archive. The manifest's receipt list identifies history, not a claim that a
receipt validates the current checkout. `7645-reused-qc-helper-pins.json`
records copying the QC helpers, not a fresh QC run.

Preserve the pre-fix runtime receipt with its wrong failure-code vocabulary,
the writer reproduction, the original overlapping-glyph proof, the failed
`7646-focused` fixture check, and the later regenerated-glyph proof unchanged.
Corrections and new checks get new receipts. Do not replace old evidence with
current successful observations. The archive contains helper source only; it
does not copy environments, credentials, configuration snapshots, scientific
data, or result receipts.

The extra-scope drafts associated with #1848, #1849 and #1850 were withdrawn,
not repaired. Their exact sources and review/failure evidence remain under the
canonical orchestration evidence root above. `7674-withdrawal-receipt.json`
pins the three drafts retained in `7674-withdrawn-wrappers/`.

## Existing product builder

Use the repository-selected, non-optimized Python 3.12 with the locked
`benchmark` and `slides` extras already installed. Run commands from the
repository root. The existing
[`scripts/build_phenix_stage4_bundle.py`](../../build_phenix_stage4_bundle.py)
provides the write and `--check` entry points.

Choose a fresh output path below the checkout's `.temp/`; the example bundle
path below must not already exist. The caller must exclusively own that
destination namespace throughout writing and checking. The builder creates
missing parent directories. Keep `--bundle-dir` explicit, since omitting it
selects the committed bundle.

```bash
uv run --locked --offline --python 3.12 --extra benchmark --extra slides -- python -B scripts/build_phenix_stage4_bundle.py --bundle-dir .temp/pr1843-review/regen-owned-001/bundle
uv run --locked --offline --python 3.12 --extra benchmark --extra slides -- python -B scripts/build_phenix_stage4_bundle.py --check --bundle-dir .temp/pr1843-review/regen-owned-001/bundle
```

`--check` rebuilds the expected sources and figures and compares exact output
bytes and file/directory inventories. These are synthetic bundle operations;
they do not authorize scientific, native-tool, provider, or model execution.
Keep session outputs under `.temp/`, never a temporary system folder.

## Existing regression tests and validation

The archived `run-qc.py`, `run-qc-guarded.py`, and `check-preservation.py` retain
local orchestration history. Use the canonical validation entry points for a
new checkout. With the locked environment already installed, run:

```bash
uv run --locked --offline --python 3.12 --extra benchmark -- bash scripts/validate.sh
uv run --locked --offline --python 3.12 --extra benchmark --extra slides -- python -B scripts/test_slides_2026_11_06.py
PROTSTRUCT_STAGE4_RENDER_REQUIRED=1 uv run --locked --offline --python 3.12 --extra benchmark --extra slides -- python -B scripts/test_phenix_stage4_plots.py
PROTSTRUCT_STAGE4_RENDER_REQUIRED=1 uv run --locked --offline --python 3.12 --extra benchmark --extra slides -- python -B scripts/test_phenix_stage4_bundle.py
```

The existing focused selections cover the writer/runtime generation boundaries
(#1835 / #1845), annotation layout and drawable-tick fixture (#1844 / #1846),
and the broader multi-label renderer checks:

```bash
.venv/bin/python -B scripts/test_phenix_stage4_bundle.py Stage4GenerationBoundaryTests
PROTSTRUCT_STAGE4_RENDER_REQUIRED=1 .venv/bin/python -B scripts/test_phenix_stage4_plots.py TestPhenixStage4PlotsSlice1.test_14_d5b3_s1_annotation_neighbor_layout
PROTSTRUCT_STAGE4_RENDER_REQUIRED=1 .venv/bin/python -B scripts/test_phenix_stage4_plots.py TestPhenixStage4PlotsSlice1.test_12_d5b1_d5b2_d5b3_d5b4_matplotlib_svg_renderers_and_artists
```

The generation-boundary tests use owned guard/I/O fixtures with mocked payload
generation; they do not replace the full bundle suite's integration replay.
The full repository gate and required Linux/macOS CI remain separate acceptance
requirements. None of the commands above are execution receipts, and this README
does not record a new validation or scientific result.
