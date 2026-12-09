# Assessing protein refinement through named cases

This separate **38-slide, 8 December 2026 case-series edition** explains retained
evidence through **1SAR**, **7R2H**, and **6Q01**, with **2VXN** and the actual
**22-protein native-control cohort** as comparison context. It preserves the
original [December package](../slides_2026-12-08/README.md) and all historical data
and figure bytes.

Implementation scope is tracked by [#1946](https://github.com/CultureBotAI/protstruct_review/issues/1946).

The promise is to help listeners distinguish supported refinement claims from
claims requiring further evidence. The audience remains structural-biology and
agent-workflow researchers; 30–40 minutes is an editorial pacing target. Nine
introduction → figure → results sequences define terms before showing evidence.
The last slide is Contributions and remains visible during discussion.

| Files | Role |
|---|---|
| `build_deck.py` | Deterministic source/manifest generator and local PDF/PNG exporter; no scientific execution. |
| `deck.json`, `slides.md`, `outline.md` | Generated slide source, readable narrative, and matching dual-title outline. |
| `claims.json` | Claim → slide → source mapping, with numerical context and explicit qualifications. |
| `sources.json` | Exact source paths, selectors, commits and SHA-256 pins. |
| `figures.json` | Figure inputs, numerical summaries, selectors and fixed tool colors/markers. |
| `questions.md` | Editorial choices and scientific scope boundaries. |
| `rendered/` | Fresh full-export destination; only an actual render receipt attests execution. |

The case-source baseline is `f712398303dd4de02c00382bb55789d6c57a9361`.
Inherited December scientific sources keep
`638682d7ce0ffba622a2ebf2bf8f7639fa9d2178`; original November figure scientific
inputs keep `f3cfad326f28ddbf652dcdb0c5858443bee6e413`. Reading an older figure
through the newer package does not advance that figure's scientific pin.

| Figure | Slides | Evidence |
|---|---|---|
| fig07 | S05–S07 | 1SAR retained START/R4/R5/R6 identity, historical PHENIX fit rows, direct coordinate inventory and displacement. R7 has no plotted point. |
| fig01 | S08–S10 | Original 22-control population and December label-layout derivative; inherited scientific pin. |
| fig02 | S11–S13 | Original Round-9 null distributions, n=22/22/21. |
| fig03 | S14–S16 | Original 21-pair REFMAC ISOT/ANIS contrast, including 2VXN. |
| fig04 | S17–S19 | Round-4 7R2H: historical registered recovery success with residual fit offset. |
| fig05 | S20–S22 | Round-4 6Q01: partial recovery, historical FIT-DEGRADED. |
| fig06 | S23–S25 | Recovered 7R2H and 6Q01: separate panels for fit fractions and raw coordinate RMSD in Å. |
| fig08 | S27–S29 | Unchanged START-only native T05 population diagnostic and scientific limits. |
| fig09 | S30–S32 | Unchanged R4 PDB/mmCIF census, separate producers, unproven internal scatterer population. |

Run from the repository root with the selected Python 3.12 environment:

```bash
uv sync --locked --extra benchmark --extra slides
uv run --locked --extra benchmark --extra slides -- python data/coscientists/openscientist/slides_2026-12-08_case_series/build_deck.py --write-sources
uv run --locked --extra benchmark --extra slides -- python data/coscientists/openscientist/slides_2026-12-08_case_series/build_deck.py --check-only
uv run --locked --extra benchmark --extra slides -- python scripts/test_slides_2026_12_08_case_series.py
uv run --locked --extra benchmark --extra slides -- python data/coscientists/openscientist/slides_2026-12-08_case_series/build_deck.py --output data/coscientists/openscientist/slides_2026-12-08_case_series/rendered
uv run --locked --extra benchmark --extra slides -- bash scripts/validate.sh
```

`--write-sources` writes only the six generated files in this new package.
`--check-only` compares them byte-for-byte with fresh generation from pinned
committed evidence. The exporter reuses the original `Canvas`, `render_slide`,
historical figure derivation and diagnostic-figure functions, without modifying
their source. It refuses an existing output directory. Use `--slide S18` and a
fresh `.temp/` destination for a canary. `--compare` accepts a prior render
manifest; runtime equality governs whether pixel identity is expected.

The scientific limits are part of the presentation:

- **7R2H:** recovered `not-degraded`, `recovery_success=true`, all three R-free
  channels present and no conflicts. Recovered `F-data=true` remains visible.
  C1 requires all three channels above their own historical thresholds; this is
  a marginal registered success with residual offset, not perfect restoration
  or unanimous threshold success.
- **6Q01:** recovered `FIT-DEGRADED`, `recovery_success=false`. Every plotted fit
  value is state minus deposited baseline, in fractions. Both cases use Round 4
  only, including historical REFMAC ISOT; later regenerated perturbations are
  not spliced into their trajectories.
- **Control coordinate RMSD:** all shared Cα atoms, no superposition, state
  versus deposition. That all-shared denominator was not retained by the helper
  return. The unmasked subset counts 114/98 do not label the all-shared values.
- **1SAR:** actual START versus packaged R4 has 192 matched Cα, Kabsch RMSD
  0.4191 Å and raw RMSD 0.4229 Å. Waters 0→146 is retained coordinate inventory.
  R-free 0.3956→0.2116 is a historical PHENIX report, without complete original
  raw-output/effective-selection provenance; it is not an independent fit grade.
  START/R4/R5/R6 coordinates are retained; R7 coordinates are absent from the
  retained archive. Known erroneous frozen narrative strings are excluded.
- **Diagnostic scope:** START T05 is one subject, with shared Probe lineage and
  no admitted causal decomposition. R4 output hydrogen counts do not prove the
  internal active-scatterer population or release REFMAC admission.
- **Study scope:** these are retained native controls and a case audit. No agent
  superiority, new criterion binding, new experiment, native/provider execution,
  real study freeze or scientific hold release is asserted.

Acceptance requires focused checks, the hermetic gate, independent source review
and inspection of **every slide at intended presentation size**. A contact sheet
and automatic bounds checks alone are insufficient. The source author did not
run those checks; the actual render/review receipts must record them. This is a
local deliverable; no hosted publication or merge approval is implied.
