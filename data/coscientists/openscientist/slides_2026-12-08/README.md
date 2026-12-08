# Assessing protein refinement — current local presentation

This dated package presents a 30–40 minute research methods review for structural-biology
and agent-workflow researchers. It has **38 slides**, including **nine** introduction →
figure → results sequences. The available protein case is **1SAR**, with 2VXN and retained
control/geometry cohorts as contrasting examples. The distinct 1NAR question remains
recorded in [questions.md](questions.md).

The promise is to help listeners distinguish supported refinement claims from claims
requiring additional evidence. It incorporates the December R4 hydrogen disclosure and
the actual START T05 population diagnostic while retaining their scientific limits.
This package is a local presentation deliverable under
[#1925](https://github.com/CultureBotAI/protstruct_review/issues/1925).

| File | Role |
|---|---|
| [deck.json](deck.json) | Canonical `protstruct_presentation_v1` source: all slide fields, citations and ≤1,500-character notes. |
| [outline.md](outline.md) | Slide order, matching dual titles and editorial timing target. |
| [slides.md](slides.md) | Human-readable slide-by-slide narrative and evidence map. |
| [claims.json](claims.json) | Scientific claim-to-slide-to-source mapping, values, and qualifications. |
| [questions.md](questions.md) | Resolved Q1/Q4, Q2 editorial defaults, preserved Q3, separate 1NAR question, local destination. |
| `build_deck.py` | Local source/figure validator and PDF/PNG renderer. |
| `rendered/` | Intended fresh full-export destination; its manifest is the record of the actual run. |

The content is pinned to main
`638682d7ce0ffba622a2ebf2bf8f7639fa9d2178`. Figures `fig02`–`fig07` reuse the
November PNG bytes. All seven historical figures retain the scientific pin
`f3cfad326f28ddbf652dcdb0c5858443bee6e413`; the November figure manifest itself is
cited at `638682d7`, because the authored package postdates its scientific inputs.
The renderer records source/figure byte digests. A current source citation never
silently advances a historical figure's scientific revision. In particular, `GEOM`
cites the corrected bond-library interpretation at `638682d7`, while `fig05` retains
its unchanged historical bytes and `f3cfad3` scientific inputs.

Figure `fig01` is the **2026-12-08 label-layout derivative**
`fig01_cohort_resolution_labels_2026-12-08.png`. It executes the exact November
`build_fig01_cohort_resolution` builder source at `638682d7`, with scientific blob
reads restricted to the original `f3cfad3` source pins. Only the Panel A labels
`stratum=T` and `stratum=F` wrap onto separate `stratum` and `T`/`F` lines; their
`(n=20)` and `(n=2)` count lines stay intact. The renderer requires every scientific
manifest field, including dimensions, to match the historical record and checks
category-label separation using measured text bounds. The derivative receipt
records its date, builder pin, label changes, and new file/pixel digests alongside
the original manifest and PNG digest. It does not claim historical PNG byte identity.
The frozen November package and prior December exports remain unchanged.

| Figure | Slides | Evidence and scope |
|---|---|---|
| fig01 | S08–S10 | 2026-12-08 label-layout derivative of November `fig01_cohort_resolution.png`: same 22 controls, actual resolution, inherited stratum labels, and scientific source pin. |
| fig02 | S11–S13 | November `fig02_r9_null_delta_rfree.png`: Round-9 null distributions; n=22/22/21. |
| fig03 | S14–S16 | November `fig03_r9_isot_vs_anis_paired.png`: 21 paired REFMAC conventions, including 2VXN. |
| fig04 | S17–S19 | November `fig04_r10_recovery_delta_rfree.png`: retained recovery deltas relative to deposited baselines. |
| fig05 | S20–S22 | November `fig05_bond_rmsd_abc.png`: published-precision 17-model table, split 6/11 by restraint count. |
| fig06 | S23–S25 | November `fig06_round46_rotamer_outlier_pct.png`: 41 positive-denominator models; shared MolProbity lineage. |
| fig07 | S05–S07 | November `fig07_threshold_evidence_history.png`: historical documentary ledger and registered FIT-band history. |
| fig08 | S27–S29 | New plot of retained START `populations.json` and `comparison.json`; one-subject diagnostic only. |
| fig09 | S30–S32 | New plot of the December disclosure's retained R4 PDB/mmCIF counts; internal active-scatterer population unproven. |

Run from the repository root in the repository-selected Python 3.12 environment:

```bash
uv sync --locked --extra benchmark --extra slides
uv run --locked --extra benchmark --extra slides -- python data/coscientists/openscientist/slides_2026-12-08/build_deck.py --check-only
uv run --locked --extra benchmark --extra slides -- python data/coscientists/openscientist/slides_2026-12-08/build_deck.py --output data/coscientists/openscientist/slides_2026-12-08/rendered
```

The output directory must be fresh; the renderer refuses overwrites. A single-slide
canary uses `--slide S28` with a distinct fresh output directory; `--slide S09` checks
the dated cohort derivative. Full output contains
`presentation.pdf`, individual slide PNGs, `contact_sheet.png`, `notes.md`,
`figures_manifest.json`, and `render_manifest.json`. Slides use a 16:9 canvas; the
historical scientific figures retain their own aspect ratio. The visible source IDs
resolve to full paths, locations, revisions and byte pins in the notes/manifests.

Compare an existing export's receipt with `--compare <path-to-render_manifest.json>`;
the report distinguishes input/layout agreement from platform-specific pixel results.
Do not claim cross-platform byte identity from a successful render alone.

The export is accepted only after focused source/render checks, the required locked
benchmark+slides gate, independent review, and inspection of **every slide at intended
presentation size**. A contact sheet is useful for pacing and whitespace but cannot
substitute for checking full-size labels, clipping, overlap, captions and citations.
The authored source alone does not attest those execution checks; consult the actual
render/review receipts. A fresh export is local, with no hosted destination or external
publication implied.

The scientific interpretation stays bounded:

- R7 coordinates are absent from the retained archive; logged R7 points are not measured trajectory endpoints.
- The historical summaries retain raw-output and effective-selection limitations.
- New START native counts are 2,882/2,884 selected atoms, 2,884/2,884 score denominators, and 93/94 serious label pairs. Equal totals have different rules; inputs, masks and H coordinates differ.
- The R4 output census distinguishes an H-free PDB, H-bearing mmCIF, and unproven internal active-scatterer population. The two producer identities and scientific non-admission remain explicit.
- Reused 2VXN null-control convention evidence is separate from the recovery-leg stand-down and from unresolved 1SAR clashscore causality.
- Stage 3/4 counts, schedules and plot families are synthetic contract evidence. No real freeze, enrolled campaign, comparative outcome or agent-superiority claim is supplied.
- All historical deck packages, failed attempts, native artifacts, frozen records and threshold definitions remain unchanged.
