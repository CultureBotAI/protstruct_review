# Assessing protein refinement — slide narrative

This is the human-readable review companion to [deck.json](deck.json), the canonical
38-slide source. The JSON contains the exact visible message, body, Terms, experiment
and reading panels, source rows and speaker notes; the renderer exports that material
to `notes.md`. Short citation IDs below resolve to the complete repository path,
locator and revision in the slide's `sources` array. [claims.json](claims.json) binds
all scientific slides to their evidence. The current scientific pin is
`638682d7ce0ffba622a2ebf2bf8f7639fa9d2178`; reused figure inputs retain
`f3cfad326f28ddbf652dcdb0c5858443bee6e413`.

## 1. What an assessment can establish

### Slide S01 — Assessing protein refinement.

**Technical subtitle:** Retained 1SAR evidence, control distributions, and reusable reporting

**Promise:** You will be able to tell which refinement claims the retained evidence
supports, and what each stronger claim needs. The phrase to remember is **A score
needs its comparison context.** Follow the subject, the population, and the measurement.
This talk presents the available 1SAR case; it does not relabel it as the distinct 1NAR.

Sources: `GUIDE`. Claim: `C01`. Editorial framing: [questions.md](questions.md).

### Slide S02 — Ask three separate questions.

**Technical subtitle:** Measurement agreement · model suitability · change from the actual input

Do implementations measure the same thing? What supports this model's intended use?
What improved or regressed from its actual input? Each needs different evidence.
Coordinate movement alone is insufficient, and a deposited reference is the baseline
only when it actually served as the input.

Sources: `GUIDE`. Claim: `C01`.

### Slide S03 — Keep the evidence attached to the number.

**Technical subtitle:** Subject identity, selections, provenance, and independent coverage

Retain exact models/data, producers/settings, eligible populations, raw output, failures,
and unavailable observations. Independent coverage is specific to the same claim;
shared implementations or reference libraries remain relevant across tool names.

Sources: `GUIDE`, `RULES`. Claim: `C01`.

### Slide S04 — Different checks see different features.

**Technical subtitle:** Experimental fit, stereochemistry, displacement, and local sites

Terms: **R-free** is a held-out reflection residual; **RMSD** is a root-mean-square
deviation in the stated units; **RMSZ** scales deviations by restraint uncertainties.
Fit, contacts, conformations, restraints and coordinate comparisons answer different
questions. A/B/C later identify only the retained bond-geometry configurations.

Sources: `TOOLS`, `GEOM`. Claim: `C02`.

## 2. Reading retained distributions

### Slide S05 — A rule and its evidence have separate histories.

**Technical subtitle:** Historical threshold ledger and registered null-fit bands

Terms: a **component** is a scoped claim within a registry row; **policy state** says
how a rule may be used; **evidence state** says what retained support exists.
The experiment counts pinned ledger components and traces registered fit-band changes.
Read the left and middle panels as documentary counts and the right as registration history.

Sources: `F07`, `LEDGER`. Claim: `C03`.

### Slide S06 — The ledger preserves different kinds of support.

**Technical subtitle:** Historical §3/§4 inventory and §6 FIT threshold registrations

**Figure:** `fig07` — unchanged November threshold-evidence/history PNG.

The three panels show evidence state, policy state, and FIT-registration history.
The historical pin has 41 components in 21 rows. Its evidence and policy counts
classify the same components along separate axes. The registration history is separate
from protein outcomes; retained support alone does not establish independent calibration.

Sources: `F07`. Claim: `C03`.

### Slide S07 — Preserving a result does not validate every use.

**Technical subtitle:** Retained evidence, conditional policy, and calibration limits

Report both the observation and its applicable scope. The 41 components describe
21 rows, not 41 independently validated benchmarks. T15 historical denominator limits
and T14 flip-grading suspension remain explicit in the current ledger.

Sources: `F07`, `STATUS`. Claim: `C03`.

### Slide S08 — Start with the population actually measured.

**Technical subtitle:** Enrolled extreme-resolution X-ray controls

Terms: **d_min** is the high-resolution diffraction limit in Å; the **enrolled set**
is the retained admitted control population; **stratum** is an inherited sampling label.
Inspect the 22 structures and compare actual d_min with stored labels. Each point
in the next figure represents one enrolled structure.

Sources: `F01`, `COHORT`. Claim: `C04`.

### Slide S09 — These controls occupy a narrow resolution range.

**Technical subtitle:** 22 enrolled structures; actual d_min versus stored stratum

**Figure:** `fig01` — explicitly dated 2026-12-08 label-layout derivative of the November cohort figure.

The pinned November builder wraps the two Panel A labels as `stratum` / `T` / `(n=20)`
and `stratum` / `F` / `(n=2)`. Its builder source is retained at `638682d7`; scientific
inputs remain at `f3cfad3`. All scientific manifest fields must equal the original
record. The new derivative has its own image digest; the November PNG stays unchanged.

The actual range is 0.79–1.00 Å. The actual 0.90 Å split is 15/7; the stored label
split is 20 true/2 false. These count different properties and must not be exchanged.

Sources: `F01`, `COHORT`, `F01BUILD`. Claim: `C04`.

### Slide S10 — Coverage belongs in every generalization.

**Technical subtitle:** Extreme-resolution controls and prospective tier coverage

The 22 controls are useful within their observed domain, with actual resolution split
15/7 at 0.90 Å. This set does not establish four-tier prospective development coverage.
Pause on the audience question: what claim about a lower-resolution refinement can
these points support? Give the room time to consider the coverage boundary.

Sources: `F01`, `PROFILE`. Claim: `C04`.

### Slide S11 — Measure what happens to a good starting model.

**Technical subtitle:** Round-9 null refinement and ΔR-free

Terms: **null refinement** starts from an already refined reference; **ΔR-free** here
is post minus deposited-baseline R-free, in fractional units; **ANIS** identifies the
REFMAC displacement-parameter convention. Compare full per-structure distributions
from the three evaluation paths, preserving each path's denominator.

Sources: `F02`, `R9`. Claim: `C05`.

### Slide S12 — Small median shifts still have a distribution.

**Technical subtitle:** Round-9 null ΔR-free; PHENIX, Gemmi, REFMAC ANIS

**Figure:** `fig02` — unchanged November Round-9 null PNG.

Median ΔR-free is +0.00330/+0.00365/+0.00370 for PHENIX/Gemmi/REFMAC ANIS,
with n=22/22/21. Read tails and named exceptions alongside the center.

Sources: `F02`. Claim: `C05`.

### Slide S13 — Keep unavailable cases in the accounting.

**Technical subtitle:** Round-9 sample sizes and instrument-specific null behavior

PHENIX and Gemmi have 22 targets; REFMAC has 21 and keeps 9YGW unavailable.
A missing tool result changes coverage, not the target list. Agreement among the
available paths does not replace a model-quality assessment.

Sources: `F02`, `GUIDE`. Claims: `C05`, `C01`.

### Slide S14 — A model convention can reverse the apparent direction.

**Technical subtitle:** 2VXN null control: REFMAC ISOT versus ANIS

Terms: **ADP** describes atomic positional spread; **ISOT** is an isotropic convention;
a **paired line** connects the same subject across conventions. Compare the 21 evaluable
REFMAC null subjects and locate 2VXN crossing the zero-change line.

Sources: `F03`, `R9`. Claim: `C06`.

### Slide S15 — 2VXN changes sign when its ADP convention changes.

**Technical subtitle:** Paired Round-9 REFMAC null ΔR-free, n=21

**Figure:** `fig03` — unchanged November ISOT/ANIS paired PNG.

2VXN moves from −0.0122 under ISOT to +0.0130 under ANIS. Across the shared-sign
21-subject population, agreement with PHENIX/Gemmi rises from 17/21 to 20/21.
9YGW remains absent from this paired REFMAC comparison.

Sources: `F03`. Claim: `C06`.

### Slide S16 — The comparison must name the model convention.

**Technical subtitle:** 2VXN null endpoints and the dated narrative correction

The corrected 2VXN PHENIX/Gemmi null deltas are +0.0214/+0.0220. REFMAC is
−0.0122 under ISOT and +0.0130 under ANIS. Preserve the older record and cite the
dated correction. The real convention effect and the old transcription error are
distinct findings. **A score needs its comparison context.**

Sources: `CORR`, `R9`. Claims: `C06`, `C07`.

### Slide S17 — Recovery needs its own reference comparison.

**Technical subtitle:** Round-10 ordered-solvent recovery: osol_h

Terms: **osol_h** names the retained protonated ordered-solvent recovery protocol;
**recovery ΔR-free** is recovered minus deposited-baseline residual; a **two-path
result** has one unavailable evaluator. Read the distributions and locate 2VXN's
disagreement. Multiple protocol factors changed, so no isolated hydrogen effect follows.

Sources: `F04`, `R10`. Claim: `C08`.

### Slide S18 — Recovery leaves different residuals across targets.

**Technical subtitle:** Round-10 osol_h ΔR-free, n=22 / 22 / 21

**Figure:** `fig04` — unchanged November recovery PNG.

The PHENIX/Gemmi/REFMAC ANIS medians are +0.00630/+0.00800/+0.00730;
2VXN has +0.0221/+0.0211/−0.0095. These are deltas against the deposited baseline,
not newly measured agent trajectories or missing absolute endpoint values.

Sources: `F04`. Claim: `C08`.

### Slide S19 — An unresolved discrepancy remains useful evidence.

**Technical subtitle:** Recovery conventions and the 2VXN candidate-leg stand-down

The retained deltas support the distribution, while matching absolute endpoints are
unavailable in the Round-10 JSON. Round 11 rejected the proposed post-agreement
amendment under its registered safety sweep and stood down 2VXN's candidate-leg
third opinion. Preserve that disposition.

Sources: `R10`, `R11`. Claim: `C08`.

## 3. Geometry depends on the comparison

### Slide S20 — The reference library changes a geometry score.

**Technical subtitle:** Bond-length RMSD across three A/B/C configurations

Terms: **bond RMSD** is deviation from bond-length targets in Å; **CDL** is the
conformation-dependent library; **E&H** identifies Engh–Huber targets. Compare
A: PHENIX CDL, B: PHENIX E&H, C: Gemmi 0.7.4. Separate equal and unequal restraint
counts. The figure reconstructs the retained published table at its historical pin and
precision; `GEOM` separately cites the current interpretation at `638682d7`.

Sources: `F05`, `GEOM`. Claims: `C02`, `C09`.

### Slide S21 — Library and population both affect the comparison.

**Technical subtitle:** 17-model bond RMSD; 6 equal-count and 11 unequal-count cases

**Figure:** `fig05` — unchanged November A/B/C bond-RMSD PNG.

A–B changes the library. B–C also changes the implementation and potentially the
restraint population. The values are RMSD in Å, not RMSZ; no universal threshold
is drawn across the different contrasts.

Sources: `F05`. Claims: `C02`, `C09`.

### Slide S22 — A shared unit does not make two scores interchangeable.

**Technical subtitle:** Bond-library, engine, and restraint-population boundaries

The 17 cases split 6 equal-count/11 unequal-count. Equal counts do not prove identical
restraint identities. A–B and B–C answer different questions, and a matched-library
cross-engine floor is unmeasured in this retained comparison. That corrected interpretation
uses the current `GEOM` source; the unchanged `F05` figure retains its historical scientific pin.

Sources: `F05`, `GEOM`. Claims: `C02`, `C09`.

### Slide S23 — Compare classifications on the same residues.

**Technical subtitle:** Round-46 rotamer percentages and shared-key OUTLIER agreement

Terms: a **rotamer** is a library-classified side-chain conformation; **percentage point**
means an absolute percentage difference; **shared key** identifies a residue in both
comparison populations. Compare reported percentages on the left with binary OUTLIER
agreement over shared keys on the right. Allowed is not OUTLIER.

Sources: `F06`, `ROTA`. Claim: `C10`.

### Slide S24 — Aggregate offsets can coexist with shared-label agreement.

**Technical subtitle:** 41-model Round-46 comparison; 12CI excluded for zero shared denominator

**Figure:** `fig06` — unchanged November rotamer-percentage PNG.

Shared-key OUTLIER agreement is 38,744/38,744. Aggregate offsets include −1.52 pp
for 14ZZ and +0.57 pp for 2YOL. The retained 42 rows yield 41 positive-denominator
models after 12CI is excluded. Shared MolProbity lineage limits independence.

Sources: `F06`. Claim: `C10`.

### Slide S25 — Both the denominator and the producer matter.

**Technical subtitle:** Shared-residue agreement and shared implementation lineage

Report numerator, denominator, and residue identities. Keep Allowed distinct from
OUTLIER. The comparison uses summarized producer outputs sharing MolProbity lineage;
it is not independent classifier validation. **A score needs its comparison context.**

Sources: `ROTA`, `GUIDE`. Claim: `C10`.

## 4. What is retained for 1SAR

### Slide S26 — The packaged final model is round four.

**Technical subtitle:** 1SAR ribonuclease Sa: START, R4, R5, R6, and log-only R7

START, packaged R4, and separate R5/R6 coordinates are retained. R7 coordinates are
absent from the retained archive; its logged values are not measured endpoints.
The archive experiment uses 2.50 Å data, distinct from the 1.80 Å deposition reference.
Keep each model and dataset identity attached to its observations.

Sources: `CASE`, `OLD1SAR`. Claim: `C11`.

### Slide S27 — Inspect the atoms that actually enter the score.

**Technical subtitle:** New START-only native T05 population diagnostic

Terms: the **prepared population** follows hydrogen preparation; the **selected
population** contains prepared source/target keys admitted by native masks;
**clashscore** is serious label pairs per 1,000 denominator atoms. Retain the two
configured START pipelines' populations, counts, flags and raw outputs. Read selected
counts separately from score denominators.

Sources: `POP`. Claim: `C12`.

### Slide S28 — Equal denominators can hide different selections.

**Technical subtitle:** 1SAR START: standalone Reduce/Probe versus PHENIX CLI-equivalent

**Figure:** `fig08` — new figure from retained START population/comparison JSON.

Standalone/PHENIX selected source and target counts are 2,882/2,884; score denominators
are 2,884/2,884; serious label pairs are 93/94; displayed clashscores are
32.246879/32.593620. Standalone native counting is supplemental membership evidence,
while PHENIX native counting supplies its scoring denominator. Different inputs,
masks and H coordinates prevent causal attribution of the score difference.

Sources: `POPRAW`, `POPCMP`. Claims: `C12`, `C13`.

### Slide S29 — This diagnostic exposes the comparison's limits.

**Technical subtitle:** START population identity, shared Probe lineage, and causal boundaries

Equal totals do not prove equal denominator rules. Inputs, contact definitions, and H
coordinates differ. Both paths retain `independent_oracle=false`, and the comparison
is neither causally decomposed nor scientifically admitted. The owned three-oxygen
control is an implementation check, not another protein. No R4/R5/R6 trajectory follows.

Sources: `POP`, `POPCMP`. Claims: `C12`, `C13`, `C16`.

### Slide S30 — A written model is one view of the calculation.

**Technical subtitle:** R4 hydrogen disclosure: MAKE HYDR All / HOUT No

Terms: a **riding hydrogen** follows parent-atom geometry; an **output census** counts
written atoms; an **active scatterer** contributes to the internal structure-factor
calculation. Compare retained R4 Attempt-03 and Attempt-04 PDB/mmCIF files and preserve
their distinct producer identities. The selected policy remains Keep defaults, disclose.

Sources: `HOUT`, `HPOL`. Claims: `C14`, `C15`.

### Slide S31 — The two output formats contain different atom populations.

**Technical subtitle:** 1SAR R4 Attempt-03 and Attempt-04 file censuses

**Figure:** `fig09` — new figure from the retained December disclosure census.

Each PDB has 1,641 heavy atoms and 0 H/D. Each mmCIF has 3,035 atom-site rows:
1,641 heavy atoms plus 1,394 H and no D. Written atom counts do not prove the
internal active-scatterer population.

Sources: `HOUT`. Claim: `C14`.

### Slide S32 — Output disclosure leaves an open question.

**Technical subtitle:** Written hydrogen counts and held REFMAC admission

Keep file populations, internal calculation, and scientific admission separate.
MAKE HYDR All / HOUT No permits riding hydrogens in structure factors while the
written PDB is H-free. The internal active-scatterer population remains unproven,
and both retained diagnostics remain scientifically unadmitted.

Sources: `HOUT`, `HPOL`. Claims: `C14`, `C15`.

## 5. Reuse and next evidence

### Slide S33 — The 1SAR evidence has several distinct layers.

**Technical subtitle:** Historical summaries, current diagnostics, and unavailable observations

Historical summaries retain raw-output limits. Current START evidence records native
populations and replay. R4 REFMAC has diagnostic output disclosure with admission held.
R7 remains log claims without retained coordinates. New captures do not supply missing
provenance retrospectively for old measurements.

Sources: `CASE`, `POP`, `HOUT`. Claims: `C11`, `C12`, `C14`.

### Slide S34 — Synthetic examples exercise the study machinery.

**Technical subtitle:** Stage 3/4 contracts, custody, failure accounting, statistics, and plots

Terms: a **synthetic fixture** is a constructed implementation example; a **result-free
freeze** binds prospective study configuration before outcomes. Synthetic schedules and
seven plot families exercise contracts and retain lineage. Real freeze, enrollment,
execution and outcomes remain absent; software success is not refinement-benefit evidence.

Sources: `STAGE4`. Claim: `C17`.

### Slide S35 — Retained examples support offline first use.

**Technical subtitle:** Fixed assessment report, START/control replay, and current EVAL→QDS contract

Terms: **EVAL** is a structured source evaluation; **QDS** is a QualityDataSheet derived
from pinned sources. The current source supports fixed retained assessment generation,
offline START/control replay, and current record machinery. At this pin, the assessment
CLI is not an arbitrary-input scorer; the approved resource work will bound that interface.

Sources: `ASSESS`, `POP`, `QDS`. Claims: `C16`, `C18`.

### Slide S36 — The approved roadmap supports reuse.

**Technical subtitle:** Presentation → first-use resource → retained-job reporting interface

Deliver the current local presentation, the offline/current-record/own-input resource,
then retained-PHENIX-job reporting with a read-only agent interface. In parallel, prepare
a result-free qualification packet under #1047/#1048. This is active owner-approved
engineering work under #1925/#1926/#1927, not a statement of delivery at the scientific
source commit. Per-PR review and merge approval remain separate.

Editorial record: [questions.md](questions.md) and [NEXT_TASKS.md](../../../../NEXT_TASKS.md).
No scientific source citation is assigned to the owner's implementation decision.

### Slide S37 — Stronger claims need specific new evidence.

**Technical subtitle:** Complete trajectories and prospective agent-versus-baseline comparisons

A trajectory needs matched endpoints and independent measurements. Causality needs a
design separating competing factors. A benefit study needs qualified inputs, a real
freeze and paired outcomes. Independent REFMAC admission needs the held producer and
population witnesses. These requirements are specific to each claim; optional causal
work does not block the methods review or offline reporting.

Sources: `GUIDE`, `STAGE4`, `REFMAC`. Claims: `C11`, `C17`, `C19`.

### Slide S38 — Contributions.

**Technical subtitle:** A traceable assessment, explanatory examples, and a bounded route to reuse

We separated agreement, suitability and improvement; made populations and conventions
visible in retained examples; incorporated START diagnostics and R4 output disclosure
with their limits; and identified the next reporting deliverables and scientific
prerequisites. **A score needs its comparison context.** Keep this slide visible
during discussion.

Sources: `GUIDE`, `POP`, `HOUT`. Claims: `C01`, `C12`, `C14`.
