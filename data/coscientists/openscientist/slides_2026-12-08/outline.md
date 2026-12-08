# Assessing protein refinement — 8 December 2026

The promise: listeners will be able to tell which refinement claims the retained
evidence supports, and what each stronger claim needs. The recurring phrase is
**A score needs its comparison context.**

The editorial default is a 30–40 minute research methods review for structural-biology
and agent-workflow researchers. Thirty-eight slides include nine introduction → figure
→ results sequences; figure slides are visual pauses rather than extra dense topics.
The current case is explicitly **1SAR**. The distinct 1NAR question remains unresolved
in [questions.md](questions.md), without blocking the available case.

| Part | Slides | Approximate time | Purpose |
|---|---|---:|---|
| 1. What an assessment can establish | S01–S04 | 4 min | State the promise and separate agreement, suitability, and improvement. |
| 2. Reading retained distributions | S05–S19 | 11 min | Show how evidence state, cohort, conventions, and unavailable results constrain inference. |
| 3. Geometry depends on the comparison | S20–S25 | 6 min | Explain restraint libraries, populations, and shared classifier lineage. |
| 4. What is retained for 1SAR | S26–S32 | 8 min | Bind the retained subjects, START diagnostic, and R4 output census to their actual scope. |
| 5. Reuse and next evidence | S33–S38 | 5 min | Distinguish synthetic machinery, usable reports, and the approved implementation/scientific paths. |

The timing is a rehearsal target, not a measured delivery duration. Use the remaining
time for pauses and questions. Keep the Contributions slide visible during discussion.

| ID | Kind / figure | General title | Technical subtitle |
|---|---|---|---|
| S01 | opening | Assessing protein refinement. | Retained 1SAR evidence, control distributions, and reusable reporting |
| S02 | concept | Ask three separate questions. | Measurement agreement · model suitability · change from the actual input |
| S03 | concept | Keep the evidence attached to the number. | Subject identity, selections, provenance, and independent coverage |
| S04 | concept | Different checks see different features. | Experimental fit, stereochemistry, displacement, and local sites |
| S05 | intro | A rule and its evidence have separate histories. | Historical threshold ledger and registered null-fit bands |
| S06 | figure / fig07 | The ledger preserves different kinds of support. | Historical §3/§4 inventory and §6 FIT threshold registrations |
| S07 | results | Preserving a result does not validate every use. | Retained evidence, conditional policy, and calibration limits |
| S08 | intro | Start with the population actually measured. | Enrolled extreme-resolution X-ray controls |
| S09 | figure / fig01 | These controls occupy a narrow resolution range. | 22 enrolled structures; actual d_min versus stored stratum |
| S10 | results | Coverage belongs in every generalization. | Extreme-resolution controls and prospective tier coverage |
| S11 | intro | Measure what happens to a good starting model. | Round-9 null refinement and ΔR-free |
| S12 | figure / fig02 | Small median shifts still have a distribution. | Round-9 null ΔR-free; PHENIX, Gemmi, REFMAC ANIS |
| S13 | results | Keep unavailable cases in the accounting. | Round-9 sample sizes and instrument-specific null behavior |
| S14 | intro | A model convention can reverse the apparent direction. | 2VXN null control: REFMAC ISOT versus ANIS |
| S15 | figure / fig03 | 2VXN changes sign when its ADP convention changes. | Paired Round-9 REFMAC null ΔR-free, n=21 |
| S16 | results | The comparison must name the model convention. | 2VXN null endpoints and the dated narrative correction |
| S17 | intro | Recovery needs its own reference comparison. | Round-10 ordered-solvent recovery: osol_h |
| S18 | figure / fig04 | Recovery leaves different residuals across targets. | Round-10 osol_h ΔR-free, n=22 / 22 / 21 |
| S19 | results | An unresolved discrepancy remains useful evidence. | Recovery conventions and the 2VXN candidate-leg stand-down |
| S20 | intro | The reference library changes a geometry score. | Bond-length RMSD across three A/B/C configurations |
| S21 | figure / fig05 | Library and population both affect the comparison. | 17-model bond RMSD; 6 equal-count and 11 unequal-count cases |
| S22 | results | A shared unit does not make two scores interchangeable. | Bond-library, engine, and restraint-population boundaries |
| S23 | intro | Compare classifications on the same residues. | Round-46 rotamer percentages and shared-key OUTLIER agreement |
| S24 | figure / fig06 | Aggregate offsets can coexist with shared-label agreement. | 41-model Round-46 comparison; 12CI excluded for zero shared denominator |
| S25 | results | Both the denominator and the producer matter. | Shared-residue agreement and shared implementation lineage |
| S26 | concept | The packaged final model is round four. | 1SAR ribonuclease Sa: START, R4, R5, R6, and log-only R7 |
| S27 | intro | Inspect the atoms that actually enter the score. | New START-only native T05 population diagnostic |
| S28 | figure / fig08 | Equal denominators can hide different selections. | 1SAR START: standalone Reduce/Probe versus PHENIX CLI-equivalent |
| S29 | results | This diagnostic exposes the comparison's limits. | START population identity, shared Probe lineage, and causal boundaries |
| S30 | intro | A written model is one view of the calculation. | R4 hydrogen disclosure: MAKE HYDR All / HOUT No |
| S31 | figure / fig09 | The two output formats contain different atom populations. | 1SAR R4 Attempt-03 and Attempt-04 file censuses |
| S32 | results | Output disclosure leaves an open question. | Written hydrogen counts and held REFMAC admission |
| S33 | concept | The 1SAR evidence has several distinct layers. | Historical summaries, current diagnostics, and unavailable observations |
| S34 | concept | Synthetic examples exercise the study machinery. | Stage 3/4 contracts, custody, failure accounting, statistics, and plots |
| S35 | concept | Retained examples support offline first use. | Fixed assessment report, START/control replay, and current EVAL→QDS contract |
| S36 | concept | The approved roadmap supports reuse. | Presentation → first-use resource → retained-job reporting interface |
| S37 | concept | Stronger claims need specific new evidence. | Complete trajectories and prospective agent-versus-baseline comparisons |
| S38 | contributions | Contributions. | A traceable assessment, explanatory examples, and a bounded route to reuse |

Figure IDs `fig01`–`fig07` retain the November scientific source pin
`f3cfad326f28ddbf652dcdb0c5858443bee6e413`. Figures `fig02`–`fig07` reuse unchanged
PNGs; `fig01` is the explicitly dated 2026-12-08 stratum-label layout derivative.
`fig08` and `fig09` present retained evidence available at
`638682d7ce0ffba622a2ebf2bf8f7639fa9d2178`.
Full content, citations, Terms, experiment/reading panels, and speaker notes are in
[deck.json](deck.json). [claims.json](claims.json) maps the scientific claims to sources.
