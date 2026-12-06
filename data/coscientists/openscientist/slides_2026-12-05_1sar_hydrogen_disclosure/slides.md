# Dated results-slide amendment — 2026-12-05

This content-only slide follows historical `S20` in `slides_2026-11-06`.
Sources below are retained at `d6fe2440d434747276eb7b328235d2605ecb637c`;
the original deck and its historical figures are not rewritten.

### Slide S20h (`S20h-written-hydrogens-are-not-internal-scatterers`)
- **Slide ID**: `S20h`
- **Section**: Empirical results and case-study audits — dated diagnostic disclosure
- **title_general**: A hydrogen-free file can come from a calculation with hydrogens.
- **subtitle_technical**: 1SAR Round-4 diagnostics, Attempts 03/04: REFMAC5 MAKE HYDR All / HOUT No
- **One-line message**: The retained output formats show different hydrogen populations; neither is a census of the atoms active in the calculation.
- **Terms**:
  - **H and D**: H denotes hydrogen and D denotes its isotope deuterium.
  - **PDB and mmCIF**: These are different file formats for recording a structural model's coordinates and metadata.
  - **Riding hydrogen**: Its position follows the bonded atom's position under the program's hydrogen model.
  - **Structure factor**: This is the model's calculated diffraction amplitude and phase for a reflection.
  - **Round versus attempt**: Round 4 identifies the archived model; Attempts 03 and 04 are separate later diagnostic evaluations of that model.
- **Slide body**:
  - Keep the selected native defaults: `MAKE HYDR All / HOUT No`; riding H contribute to structure factors. [P]
  - In each retained attempt, the output PDB has **1,641 heavy atoms and 0 H / 0 D**; its companion mmCIF has **1,641 heavy atoms, 1,394 H and 0 D**. [A03, A04]
  - These written populations do **not** establish the exact internal active scatterers or their equality across tools. [P, A03, A04]
  - Both attempts remain **diagnostic and scientifically unadmitted**; this observation does not establish an independently validated refinement improvement. [A03-status, A04-status]
- **Figure**: `None`
- **Sources**:
  - **P** — `ref/research/1sar_rerun_2026_11_07_hydrogen_policy.json#/native_hydrogen_premise` and `#/source_provenance/ccp4_vendor_documentation` (settled defaults and vendor semantics); `ref/research/1sar_rerun_2026_11_15_integration_review.md:69-74` (format-specific interpretation and active-scatterer limitation).
  - **A03** — `data/coscientists/openscientist/retained_1sar_pr1007_R4_rfactors_attempt03/refmac/refmac/refmac_xyzout.pdb` and sibling `refmac_xyzout.mmcif`; `data/coscientists/openscientist/retained_1sar_pr1007_R4_rfactors_attempt03_reparse/diagnostic_reparse.json#/pdb`, `#/companion_mmcif` (direct written-record recount). Exact output identities appear in `evidence.json#/attempts/0`.
  - **A04** — `data/coscientists/openscientist/retained_1sar_pr1007_R4_rfactors_attempt04/refmac/refmac_xyzout.pdb` and sibling `refmac_xyzout.mmcif`; `ref/research/1sar_rerun_2026_11_15_integration_review.md:69-74`. Exact output identities appear in `evidence.json#/attempts/1`.
  - **A03-status** — `data/coscientists/openscientist/retained_1sar_pr1007_R4_rfactors_attempt03_reparse/diagnostic_reparse.json#/boundary` (scientific acceptance and internal active-scattering population unproven).
  - **A04-status** — `data/coscientists/openscientist/retained_1sar_pr1007_R4_rfactors_attempt04_analysis/current/result.json#/scientific_admission`, `#/batch_eligible`; `ref/research/1sar_rerun_2026_11_09_attempt04_readiness.md:9-25` (instrumented diagnostic producer and admission boundary).
- **Speaker notes**:
  These are later diagnostics of the packaged Round-4 model, not additional refinement rounds and not the missing Round-7 structure. Attempt 03 used the installed REFMAC5; Attempt 04 used the separately identified instrumented diagnostic producer. Keep defaults, disclose is settled policy, not a new choice. The input model was already H-free; that input observation was not caused by HOUT. Each companion mmCIF contains 3,035 atom-site rows, including 1,394 explicit H rows; the PDB contains 1,641 heavy-atom records and no H/D. Counts describe written output, not exact internal active scatterers. Do not infer the H count from a log's rebuilt-atom total. Neither these output counts, native process success nor diagnostic replay admits an independent scientific R-factor result. The recorded Attempts 03/04 admission boundaries remain unchanged. This amendment updates repository slide content only; a rendered or hosted destination remains unverified.
