# What did protein refinement change?

This separate **38-slide rehearsal edition, dated 12 December 2026**, leads with
measured 1SAR change, compares recovered 7R2H and 6Q01 side by side, and then
explains the existing within-REFMAC 2VXN sign change. It preserves the
[released case-series package](../slides_2026-12-08_case_series/README.md).
The audience is structural-biology and scientific-workflow researchers;
about 30 minutes is an editorial pacing target.

The new evidence is the merged December 12 baseline-identity record:
**2VXN 4/4, 7R2H 3/4 and 6Q01 3/4** files match their historical references.
The two unmatched MTZs match later Round 8 versions. Pre-strip lineage to
Round 4 and historical refined endpoints remain unresolved. Hash identity
adds no refinement-benefit, independent-oracle or population qualification.
The control outcomes and 2VXN convention effect were already in the released deck.

| Material | Purpose |
|---|---|
| [Builder](../../../../scripts/adhoc/build_rehearsal_deck_2026_12_12.py) | Reuses the released numerical readers, Canvas and slide renderer. No scientific tool execution. |
| `deck.json`, `slides.md`, `outline.md` | Generated slide source, complete speaker notes and ordered outline. |
| `claims.json` | Historical claims remapped to this sequence, plus every authored slide bound to its text hash and exact cited sources. |
| `sources.json`, `figures.json` | Exact source identities, selectors, numerical summaries and unchanged scientific provenance. |
| `sources/` | Exact manuscript/qualification snapshots, including review status at authoring, origin paths, commits, hashes and byte lengths. |
| `rendered/` | Full PDF, slide PNGs, notes, contact sheet and render/source manifests after actual export. |

The source baseline is `cda0316f46b0cd492cd558d9a8eb7d6a84c92f00`.
The nine released figure PNGs are copied exactly; their original generators,
scientific source revisions, summaries and historical image provenance remain
in the figure manifest. The new `fig10` is a 3 × 4 file-identity matrix derived
from the retained JSON, without parsing coordinates or reflections. New layout
does not change measurement dates.

Qualification reference amendment (2026-12-13): the archived
`QUAL`/`QUALDATA` files preserve the earlier `70b30e21` snapshot. Use the
[corrected qualification report](https://github.com/CultureBotAI/protstruct_review/blob/519a6a9f09e307dcf54433aee240a18efa7e51fb/ref/research/retained_case_evaluator_qualification_2026-12-12.md)
and [matrix JSON](https://github.com/CultureBotAI/protstruct_review/blob/519a6a9f09e307dcf54433aee240a18efa7e51fb/ref/research/data/retained_case_evaluator_qualification_2026-12-12.json)
for current method and provenance qualification. These identify
`phenix.model_vs_data`, the documented R4 model/data pairing, the Round 9
`regen_null` to Round 8 `refmac_conv` source route, the applicable R-work
criterion context and the retained distribution summaries. They do not add
measurements, change the reported values or release any scientific hold.
The R-work criterion does not apply to the historical bin-rescaled R-free
estimator. S19 keeps the earlier bounded-search context; S36/S37 cite the
corrected source. The landed revision is `519a6a9f09e307dcf54433aee240a18efa7e51fb`, with
Markdown SHA-256 `7fac50567883c2b581d7e3987cfdbf7996a4b6221bbab296285bc856dd7551de` and JSON SHA-256
`4490ef88afcf08d37e60c51f02a78e27f00586be85059f166f02f7f9e50393dd`. Their separate citation IDs are
`QUAL_CURRENT` and `QUALDATA_CURRENT`.

| Slides | Evidence and speaking purpose |
|---|---|
| S01–S04 | Opening promise; actual 1SAR START and packaged R4, retained R5/R6, log-only R7. |
| S05–S07 | Existing paired recovered-control panel: 7R2H marginal registered success versus 6Q01 FIT-DEGRADED. |
| S08–S13 | Existing individual control panels and their historical-rule context. |
| S14–S16 | Existing same-case 2VXN ISOT/ANIS sign change, with each convention's baseline and endpoint. |
| S17–S19 | New file-identity evidence and the remaining historical-lineage gaps. **S18 is the canary.** |
| S20–S25 | Original 22-control population and Round-9 null distributions. |
| S26–S32 | Original START contact populations and R4 written hydrogen inventories. |
| S33–S34 | Actual one-cycle pilot: reporting recovery and failed reflection retention. |
| S35–S38 | Comparison context, missing evidence, reusable reporting, Contributions. |

Run from the repository root with the locked Python 3.12 benchmark and slides
environment. Generate sources, check them, and render **one revised slide first**:

```bash
uv run --locked --extra benchmark --extra slides -- python scripts/adhoc/build_rehearsal_deck_2026_12_12.py --write-sources
uv run --locked --extra benchmark --extra slides -- python scripts/adhoc/build_rehearsal_deck_2026_12_12.py --check-only
uv run --locked --extra benchmark --extra slides -- python scripts/test_slides_2026_12_12_rehearsal.py
uv run --locked --extra benchmark --extra slides -- python scripts/adhoc/build_rehearsal_deck_2026_12_12.py --slide S18 --output .temp/rehearsal-20261212-canary-01
```

Inspect the actual S18 PNG at presentation size before the full export. After
any correction, retain the failed output and use a fresh canary directory.
After the canary passes, freeze the source and export the full edition:

```bash
uv run --locked --extra benchmark --extra slides -- python scripts/adhoc/build_rehearsal_deck_2026_12_12.py --output .temp/rehearsal-20261212-full-01
uv run --locked --extra benchmark -- bash scripts/validate.sh
```

Choose an unused output path for each run. Keep the committed `rendered/`
package and any earlier canary/export intact when reproducing the edition.

`--write-sources` writes only the six generated files in this package.
`--check-only` performs exact source replay and verifies the nine rehearsal
panel copies against their released source pins without rendering. Export
refuses an existing directory. The helper has no native-tool, controller, acquisition
or publication route. The script test is focused on claim and identity
boundaries; the required hermetic gate remains separate.

Scientific limits remain visible:

- **1SAR:** 192 matched Cα, Kabsch RMSD 0.4191 Å and raw RMSD 0.4229 Å;
  waters 0→146 are coordinate inventory. The historical PHENIX R-free sequence
  has separate provenance and incomplete original raw-output/effective-selection
  evidence. It is not an independently remeasured fit trajectory. R7 coordinates
  are absent from the retained archive. 1NAR is a distinct unresolved case.
- **Controls:** raw all-shared-Cα RMSD is 0.0156 Å / 0.0462 Å, with no
  superposition and no retained all-shared count. 114/98 are unmasked-subset
  counts only. Round-4 REFMAC remains ISOT. Historical rules and verdicts are
  unchanged; selected cases provide no success-rate or agent-superiority claim.
- **2VXN:** REFMAC ISOT 0.1712→0.1590 (−0.0122) and ANIS
  0.1371→0.1501 (+0.0130) are separate convention-matched comparisons. The
  directional-agreement count is not a win rate. The recovery-leg hold remains.
- **Baseline files:** matches concern whole-file bytes. The later MTZ chain
  does not bridge back to Round 4; no independent reflection-membership audit
  or complete historical endpoint recovery follows.
- **Pilot:** eligible observations 7,228→7,217, free 723→723, 11 invalidated
  work HKLs and 14 new rows empty only in the selected F/SIGF/flag triplet.
  Status stays `not_preserved`. Native return 0, original collector return 2,
  and corrected offline replay return 0 are distinct outcomes. No benefit claim
  or native retry is implied.
- **Diagnostics:** START has shared Probe lineage and unadmitted independent
  comparison; R4 written inventories do not establish internal scatterers.
  Actual producer identities and distinct attempts remain visible.

The snapshots in `sources/` retain original bytes, including relative links
that refer to their original source tree. Their origin permalinks are in
`source-index.json`. The pending-review label records their status when
copied, not the current status of those PRs. Runtime archive checks use their
hashes, so the archived commits need not be present in a future checkout's
Git object store. The corrected qualification files are read independently
from the landed revision above, which must be available in that object store.

Acceptance requires independent source/diff review and visual inspection of
**every exported slide at presentation size**. Measured layout bounds and a
contact sheet cannot establish room legibility, scientific correctness or
human visual review. The renderer records those limits truthfully; actual
review receipts must be retained separately. No external publication or merge
approval is implied by this local package.
