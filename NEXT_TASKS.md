# Next tasks

A curated working view of substantive work not yet done. **GitHub Issues are the source of truth**
for what is open; this file carries execution detail and context, and names every open item that has
**no** issue as such, so an empty queue is never mistaken for an empty backlog.

**Last reconciled: 2026-12-08**, against `main` at
[`638682d7`](https://github.com/CultureBotAI/protstruct_review/commit/638682d7ce0ffba622a2ebf2bf8f7639fa9d2178)
(PR [#1923](https://github.com/CultureBotAI/protstruct_review/pull/1923)): **50 open issues, 0 open PRs**
in the complete saved issue/PR lists at `2026-12-08T09:00:28Z`
(2026-12-08 America/Los_Angeles), with a separate independent GitHub total receipt
confirming 50 issues, 0 PRs, and the unchanged main SHA. The preceding complete review covered
37 issues and all 345 comments; their histories and relevant source continuity were checked against
the prior complete review. The earlier independently checked refresh at `2026-12-08T07:49:44Z`
confirmed those 37 issues unchanged and added the three owner-approved implementation leaves
#1925–#1927 (40 issues, 0 PRs). The next refresh added development-input leaf #1931 and
review findings #1928/#1929/#1930/#1932 (45 issues, 0 PRs). This bounded refresh adds
review findings #1933/#1934/#1935, first-use gate finding #1936, and operational-recipe
root-guard finding #1937; their exact saved bodies were read. All 49 issues from the
preceding `-04` refresh retain identical body/title/labels/update/URL fields, so the
unchanged historical audit was not repeated. The current counts are from
`current-open-issues-05.json` and `current-open-prs-05.json`, with collection time in
`current-collection-time-05.txt`; the separate independent count and main-SHA receipt
is `current-totals-05.json`.
Collection receipts are retained locally under
`.orchestration/evidence/8266-three-goal-readiness-2026-12-07/` and
`.orchestration/evidence/8270-approved-roadmap-2026-12-08/`.
This document/source update is local on `docs/current-presentation-2026-12-08`, based on that main SHA;
the approved presentation, resource, and integration work is not yet delivered on main.
No new scientific benchmark or installation inventory was performed for reconciliation.
The live ledger and approved next directions are under [Open](#open). **Check GitHub before execution;
this file does not mirror it in real time.**

**Previous reconciliation history:** the 2026-12-08 `-04` receipts checked the same main SHA
with 49 open issues and 0 open PRs at `2026-12-08T08:45:37Z`.
The intervening 2026-12-08 `-03` receipts checked the same
main SHA with 48 open issues and 0 open PRs, without a separate collection-time receipt.
The earlier 2026-12-08 refresh checked 45 open issues and 0 open PRs at
`2026-12-08T08:17:18Z`, recorded in the `-02` issue/PR,
collection-time, and independent-total receipts. The 2026-12-07 refresh checked `main` at `638682d7` (PR #1923),
with 40 open issues and 0 open PRs, verified against independent API totals at `2026-12-08T07:49:44Z`.
The 2026-11-05 review checked `main` at `0320d1a2` (PR #916),
with 7 open issues and 0 open PRs, verified against independent API totals.
The 2026-10-18 review checked `main` at `922fae2` (PR #912),
with 8 open issues and 0 open PRs; merging PR [#916](https://github.com/CultureBotAI/protstruct_review/pull/916)
([`0320d1a2`](https://github.com/CultureBotAI/protstruct_review/commit/0320d1a2b95301076e59056d2ab390a5a844a305))
subsequently closed #911 and its 32 accepted review-finding issues (#917–#922 and #926–#951;
#923–#925 were rejected and closed as not planned), leaving the seven scientific issues open (7 total).
The 2026-10-17 review checked `main` at `d06475e` (PR #905),
with 13 open issues and 1 open PR (#912); merging PR #912 (`922fae2`) closed #907–#910 and #913,
leaving #911 and the seven preceding scientific issues open at that time (8 total). The 2026-10-15 review checked
`main` at `8aef21c` (PR #878), with seven open issues and no open PRs; PR #905 delivered that
reconciliation, the project goals, and the backlog-update skill.
The 2026-09-26 review checked `main` at `121d088` (PR #754).
The queue was empty then; that reconciliation filed #760–#767, and its reviews filed #769–#780
(#769–#773 and #778–#780 fixed in PR #768). Its coverage since 2026-08-29 included the
gate-consolidation close-out (#293), the toolchain/CI hardening after the transfer, and the September
[QDS integrity and 1SAR evidence correction](#qds-integrity-and-the-1sar-evidence-correction-2026-09-09--2026-09-23)
track.

The repository lives at `CultureBotAI/protstruct_review` since 2026-08-29 (transferred from
`realmarcin` to escape a personal-account Actions billing lock, [#410](https://github.com/CultureBotAI/protstruct_review/issues/410)).
Separate GitHub Actions workflows aggregate the complete hermetic gate on Linux and macOS on every PR and `main` push;
each platform requires its four Stage 3 matrix groups, remainder job and verified receipts
(first green on `main`: run 33283623725, after [#492](https://github.com/CultureBotAI/protstruct_review/issues/492)/PR #494
removed the gate's dependency on a Homebrew `gemmi` CLI; historical green `main` at `121d088` in run 35915199044).
Licensing and citation landed in #479 (2026-08-26). The required local gate is
`uv run --locked --extra benchmark -- bash scripts/validate.sh` using the repository-selected
Python 3.12; bootstrap with `uv sync --locked --extra benchmark`. It must exit 0 before a merge,
and Linux/macOS CI must be green on the reviewed PR head. Python 3.11 remains supported, but its
locked Biotite version skips the exact retained T15/T16 numerical replays; a clean no-extra
environment also skips them. Neither substitutes for the CI-equivalent gate. External-tool and
online benchmarks remain manual.

**Date conventions differ by section, so two dates for one PR can differ by a day.** The negative-control
table and its close-out notes use GitHub (UTC) merge dates — only the table **rows** are checked, against
the squash commits within ±1 day, by `scripts/check_next_tasks_dates.py`; the close-out prose is not; the
tolerance table uses round dates (also unchecked); the gate-consolidation and QDS-track prose use squash-commit dates; issue closures are GitHub
UTC close dates.

## The negative-control track (2026-08-08 → 2026-08-26)

A second benchmark series, planned from a deep-research run and executed in eleven preregistered
rounds: gold-standard sub-Å structures as **negative tests** for refinement. Full plan:
`ref/research/negative_control_benchmark_plan.md`; tracking issue
[#295](https://github.com/CultureBotAI/protstruct_review/issues/295) (closed 2026-08-26); round docs
`ref/research/negative_control_round<N>.md`; records under `ref/research/data/`.

| Milestone | PR | Outcome |
|---|---|---|
| Plan (from deep research) | [#294](https://github.com/CultureBotAI/protstruct_review/pull/294) (2026-08-08) | curation, prior art, confound handling, metric families registered as a phased plan |
| Phase 0 feasibility + phase 1 masks | #299, #305 | every window viable (≤1.0 Å strict: 254 entries/116 clusters); residue-level masks with post-mask outlier protection |
| gemmi R path promoted + hardened | #300, #326 | non-cctbx R oracle in `scripts/`; work-only scale fit (free-set leakage removed, offset ≤1e-5) |
| Codex external review remediation | #313, #326, #328, #330, #332 | all 10 findings resolved: trust invariant ENFORCED with waivers (validate 3c), record-reconciliation guard (3b), unified array selection, null-centered statistics, provenance + hash-verified caches |
| Rounds NC-1/NC-2: enrollment | #307/#310, #313/#334 | NC-1 stopped at its registered finding (the preregistration working); NC-2 enrolled **22 gold standards** |
| Round NC-3: the bench | #336/#339 | Q1: **0/22 false verdicts on nulls**; SA's sub-Å signature measured (fit destruction, geometry preserved) |
| Round NC-4: perturb-recover | #340/#343 | the anti-gaming arch closes: do-nothing fails NC-4 (22/22 flagged), damage fails NC-3; plain recovery = coordinates yes, fit no (3/22) |
| Round NC-5: **first agent subjects** | #346/#352 (merged 2026-08-15→17) | ladder measured: protocol 3/22 → solvent 11/22 → **blinded agents 21/21 certified, 14 better than the depositions**; 22/22 transcripts audit-compliant; an agent subject discovered a benchmark flaw (MLHL, #350) |
| Round NC-6: data hygiene | #357/#359 (2026-08-17) | durable store + universal row hashes + fetch-time strip (12 entries carried derived columns, not 1 — prereg census corrected); 8R5K re-screened clean (**#349 closed at merge; #350's deliverables shipped here, closed at the 2026-08-17 reconciliation**); **U3 falsified** — the C1 table moved, adoption refused pending re-registration (done in NC-7's H1); 2VXN deepened into a four-tool spread with the deposition tiebreaker siding against both Murshudov tools |
| Round NC-7: attribution | #363/#367/#370 (2026-08-17) | **2VXN attributed (#355 closed): the Murshudov family never applied the deposited aniso ADPs** — iso-only model moves both R paths +0.051, REFMAC/Servalcat 0.000; closing invocation `REFI BREF ANIS` (0.1712→0.1371) registered as the third-opinion amendment. H1 flip sweep: 66 rows, zero verdict flips. **V3 falsified** (9YGW's aniso block is internally consistent — CYS-altA/CSO-altB microheterogeneity; stays named-unmeasurable, census 21/22). **V4 falsified with mechanism** (the converter rolls random free flags on unmeasured reflections — refetch is provably non-reproducible for 11/12); 8R5K remediated end-to-end on the user's explicit go-ahead (#370) |
| Round NC-8: closeout | #373/#376/#378 (merged 2026-08-17→19) | **the aniso tax is set-wide: 21/21 entries drop under `REFI BREF ANIS`** (median −0.033, all ~6× beyond `d_refmac` — the no-mixing rule proved structural). **W4 falsified terminally**: 9YGW's PDB form fails at the same CYS/CSO position — **stood down to permanent two-path status**. All 11 wavelength patches proof-verified, then written on the user's named go-ahead (#378, deposition values incl. two converter-placeholder corrections); the store is complete, 22/22 nonzero-wavelength and sidecar-consistent (**#361 closed**) |
| Round NC-9: **the ANIS adoption** | #379/#383 (merged 2026-08-19→20 UTC) | first falsification-free round — **X1/X2/X3 all hold**: 22 nulls regenerated, reproducing committed deltas at worst gap 0.0006 (8R5K's match also quantifies the MLHL contamination's delta impact as negligible); **`d_refmac_anis` = 0.01150** registered with record cross-check; direction agreement 20/21 vs 17/21 — 2VXN's null flips −0.0122 → +0.0130, so **the #355 sign conflict was manufactured by iso-collapse**. From round 10, the third opinion grades gold standards with their anisotropy applied; ISOT retained as history |
| Round NC-10: **`osol_h` + per-entry sandboxes** | [#415](https://github.com/CultureBotAI/protstruct_review/pull/415) | **Y1 holds: 15/22 recoveries**, four above `osol` with no old success lost. **Y3 holds exactly:** 22 distinct sandboxes/PGIDs, zero signal-terminated refinements or store mutations; #356's remaining half ships. ANIS is measurable 21/21 with zero convention mixing, but **Y2 is falsified** by 2VXN's one W4 contradiction; the driver preserves all 22 rows then exits nonzero. Perturbations regenerated with maximum round-4 reproduction gaps 0.0214 Å unmasked / 0.0181 Å all-residue. |
| Round NC-11: **the 2VXN echo** | [#421](https://github.com/CultureBotAI/protstruct_review/pull/421)/[#423](https://github.com/CultureBotAI/protstruct_review/pull/423) (merged 2026-08-22) | **Z1/Z2 hold, Z3 falsified — and the falsification is the finding.** The candidate-leg pre-gap decomposes almost exactly (0.0328 = solvent 0.0410 − riding-H 0.0111 + 0.0029, sandboxed zero-cycle REFMAC), while posts agree within 0.0012. The post-agreement amendment **refused itself** by its registered L3 safety sweep (54/78 rule flips), so the else-branch stand-down is enacted: `CANDIDATE_LEG_THIRD_OPINION_STANDDOWN = {"2VXN"}` — 2VXN contributes no REFMAC third opinion on candidate legs; its rows are two-path and say so. |

Also landed alongside NC-8/9: the record-reconciliation guard now covers **bench and
recover records** with verdicts recomputed from their own evidence (**#338 closed**, #381).

**Gate consolidation (#293, closed 2026-08-30):** the design pass the issue requires before any gate is touched
landed as `ref/research/gate_consolidation_inventory.md` (PR #454) — 11 guards classified, nine multiply-stated
facts (eight with a machine-readable source), three ranked consolidation steps (in-record NC headline
block → thresholds YAML sidecar → round-count check extended to `lessons.md`). Implementation is one PR per step,
each with its regression test before the swap. **Step (a) landed** (`scripts/nc_headlines.py`, PR #511,
2026-08-29): the three per-family prose checks are one generic rule over a top-level `headlines` block the
drivers write; records without the block are rendered by legacy-equivalent renderers, so no committed
record was rewritten. **Step (b)** (`ref/thresholds_and_standards.yaml` + validating loader in
`check_driver_thresholds.py`, keyed lookups replace `CHECKS[0]`; PR #524, 2026-08-29). **Step (c)** (PR #532,
2026-08-30): the rendered round-count comparison now runs on `lessons.md` as well as this file
(`check_summary_coverage`, the #467 class). All three steps are done and **#293 is closed**. Two things it
did not do: the `headlines` block governs **no committed record yet** (0 of the 14 NC records carry it, so
every NC headline check still runs through the legacy renderers until the next NC round writes one), and
the partial-record ledger sidecar — the example that motivated #293 — was deferred by the inventory as a
separate design question. **2026-10-15 qualification:** PR #842 subsequently delivered the scoped
§3/§4 descriptive evidence ledger at `ref/threshold_evidence_status.yaml`; whether broader coverage is
useful remains optional under [Open](#open), with no issue. The inventory's guard tables describe the
state before consolidation and predate the September guards (`check_pass_status.py`, `strict_yaml.py`).

**NC-11 closeout and the registry:** the stopping/consolidation checklist promised by #292 landed as
`ref/research/stopping_criteria.md` ([#427](https://github.com/CultureBotAI/protstruct_review/pull/427), merged 2026-08-26; #292 closed at merge). Phase 5 of #295 — the promised
registry treatment — is `ref/thresholds_and_standards.md` §6 (negative-control verdict rules, guarded
against `bench_recover_leg`'s record-derived constants in validate 3b; #433), with 3b now opening every
committed record family (#434) and this table reconciled (#435).

**NC-10 closeout:** the first verdict-bearing ANIS round and #356's remaining sandbox half are
complete. The mask-constrained D6 criterion from #321 landed before this round and remains bound to
the next screen registration; it was correctly outside NC-10's recover-leg scope.

## QDS integrity and the 1SAR evidence correction (2026-09-09 → 2026-09-23)

A September track that re-audited the one real co-scientist record — the OpenScientist 1SAR (RNase Sa)
refinement — and rebuilt QualityDataSheet (QDS) emission so an issued sheet can be replayed and corrected
without rewriting history. That implementation and correction track is complete within its dated
scope; the later scientific follow-ups in [Open](#open) remain separate. Detail lives in the records
and review trails named below, not here. Dates are squash-commit dates.

**The current 1SAR account is
[`QDS_1sar_cdba2c07_2026-09-23.yaml`](data/coscientists/openscientist/QDS_1sar_cdba2c07_2026-09-23.yaml)
with its narrative
[`EVAL_1sar_cdba2c07_2026-09-23.md`](data/coscientists/openscientist/EVAL_1sar_cdba2c07_2026-09-23.md).**
Cite it, never an earlier 1SAR sheet: the frozen April–September sheets keep their withdrawn
interpretations by design and are listed in that sheet's `corrected_qds_refs` (9).

- **What the artefact actually contains** (#536, 2026-09-09). The packaged `1sar_final.pdb` is the
  round-4 output; the round-7 model the agent's report describes was never packaged, and its reported
  R-factors are attested only by the agent's own log. The earlier "R-free matches no model" accusation was
  withdrawn, the wrong-protein identity was re-attributed to the harness prompt, and the May ion, SO4 and
  "T03 settled" conclusions were withdrawn. The April and May records were left byte-identical. #602
  (2026-09-10) reworded the gemmi recommendations to stop asserting the withdrawn finding; #689 later
  superseded those entries.
- **Verdict integrity** (#587 2026-09-09, #690 and #705 2026-09-22). `pass_status` semantics are gated
  (validate step 3c-bis, CODING_STANDARDS 13c); evaluation records are accepted only in canonical
  `EVAL_*.yaml` carriers; YAML loaders reject duplicate keys. A new verdict now requires a registry-grounded
  `PassCriterionBinding` with evidence-backed preconditions, and **none has been admitted**
  (`ref/structural_criteria.yaml`: `pass_criterion_bindings: []`), so no new pass/fail verdict can land
  unless the same change admits a binding for it. All verdict-bearing rows sit in two content-pinned
  legacy files.
- **Rubric reconciliation** (#689, 2026-09-22). Consumers of the §3 R-work agreement row (the T03/T06
  drivers, the skill, `gemmi_rfactor.py`) were aligned with the registry's existing |ΔR| ≤ 0.02 envelope,
  now scoped to directly summed R-work: R-free offsets and the bin-rescaled estimator stay informational.
  T14 flip-set agreement was split, with the ≤ 10 % confident-conflict band applying to preregistered
  cohorts only. The 2026-09-07 1SAR record was re-scoped to informational. QDS emitter contract 2.
  **Later policy:** #809 / PR #835 suspended the unsupported flip grading rule; the September 22
  description here is historical, not current grading authority.
- **Replayable partial sheets** (#613 and #719, 2026-09-22). Emitter contract 1 frozen with replay pins
  and subject isolation; contract 3 adds a typed, source-owned emission context for partial sheets.
  Partial 1SAR sheets for T16 (2026-09-21) and T15+T16 (2026-09-22) were published with retained
  evidence. #613 re-tagged the T15 secondary-structure row `[benchmark — historical denominator unproven]`
  (see #765, #766) and moved CI to `--extra benchmark`.
- **T13 and density guidance** (#726, 2026-09-22). The T13 wrapper emits informational single-oracle
  diagnostics with the input MTZ identified by SHA-256; live RSCC/RSR, water and ligand-pose guidance
  now matches the registry. Its tests mock CCP4 execution; PR #831 separately
  retains a real installed-CCP4 operational canary (#767).
- **Synthetic active-site correction** (#731, 2026-09-23). A new, explicitly fictional contract-3
  example pair with corrected tool provenance; dated registry successors stop attributing the historical
  1SAR clashscore gap to hydrogen building (cause unresolved) and stop treating Allowed rotamers as
  outliers. The drivers had not been updated to match; #761 and #775 fixed them and put those rows under
  the driver-threshold guard, and #763, #774 and #776 withdrew the remaining "identical H coordinates"
  basis from the registry, T05, T14 and the two benchmark records, settling one clashscore
  precondition (matched convention, same `reduce` binary and version). Decomposing the residual is
  optional work (#790).
- **Correction-aware contract 4 and the dated 1SAR correction** (#754, 2026-09-23). Typed, hash-pinned
  corrections withdraw or replace exact historical targets before every builder; a typed model-to-dataset
  association admits retained T13 diagnostics; a `measurement_evidence_origins` ledger keeps a correction's
  date from making an old observation look new (CODING_STANDARDS 13h/13i). Applied to 1SAR: all 83 April
  scalar rows carry an explicit disposition (60 replaced, 23 withdrawn), every active row is informational,
  and the 11 cctbx-only gaps carry named waivers, not passes. **Scope:** a retained-evidence correction of the
  packaged round-4 model — not a quality-assessment rerun and not a quality pass. No PHENIX, CCP4, gemmi or
  canonical CheckMyMetal run was made; the only new observations are 3 coordinate recounts, which are
  arithmetic on retained coordinates, not geometry validation. Review trail:
  `ref/research/qds_correction_contract_review_2026-09-23.md` (three needs-attention passes, then approval
  of the emitter at `5bcf2cb6`).

What this track left open is in the [Open](#open) ledger; its disclosed external limits are under
[Not actionable](#not-actionable-in-this-repo-listed-so-the-gaps-are-explained-not-recommended).

## Where the tolerance work stands

Forty-eight rounds of benchmarking have replaced inferred magnitudes with measured ones. Round 6 found
that **two of three "blockers" were wrong** — both mis-invocations rather than limits of a tool.
Round 7 then found that **two bands set in rounds 5 and 6 were themselves wrong**, fitted to a narrow
resolution range and breached by null re-refinement once low-resolution entries were included.

<!-- threshold-status-summary:start -->
**Current descriptive inventory (§3/§4; not grading authorization).**

21 rows; 20 benchmark-family rows (including qualified tags); 41 scoped components.
Historical through-round48 labels: 18 reported-backed / 2 reported-partial / 1 excluded-literature rows. These are historical claims, not current scientific certification.

Component policy counts: active_conditional=29; informational=6; not_evaluable=1; policy_unresolved=1; provisional_conditional=1; provisional_informational=2; suspended=1.

Component evidence counts: denominator_unproven=1; external_standard_cited=1; limited_controls=1; partial_record=4; producer_mismatch=1; retained_record=23; unmeasured=9; unverified_ancillary=1.

Scoped row flags (overlapping, not additive): suspended: h_placement; not_evaluable: clashscore; policy_unresolved: favored_percent; provisional_informational: secondary_structure; provisional_conditional: geometry_delta.

The ledger separates active rules from retained evidence, provisional interpretation, suspension and unavailable calibration. Retained records do not by themselves establish independent calibration or complete execution provenance. Counts of components are not counts of rows or distinct benchmarks. See `ref/threshold_evidence_status.yaml`; scientific grading still requires the applicable registry criterion and evidence.
<!-- threshold-status-summary:end -->

**Historical registry narrative (through round48; not current policy).** Round 17 audited every `[benchmark]` row and found **7 quote a figure
from a set that can no longer be reconstructed**; they are marked `⚠ partial record`. Round 18 fixed
the cause — **every `bench_*.py` now commits the set it ran on**, and `scripts/validate.sh` fails if
one does not. **The historical inventory reported 18 fully backed rows** (rounds 42 and 44 re-based every §4 `d_min ≥ 2.5 Å` X-ray figure — both band widths and the geometry row's clashscore null ratio / starting ceiling — off their lost sets onto the 44 named entries, fully backing the ΔRMSD and geometry rows; rounds 45–46 backed both vs-deposited geometry-% rows on the 42 named entries — **favored %** on named data, and **outlier %** by making the check per-shared-residue classification agreement rather than the denominator-sensitive raw % (#284); rounds 47–48 backed the **H-placement flip-set** row on the named set with the check made the confident-conflict rate rather than the raw disagreement rate inflated by one builder's uncertainty (#287) — the two remaining marks are both RETAIN, so every *resolvable* partial record is resolved). **That reported inventory is not current independent calibration:** #809 suspends T14 flip grading because the retained benchmark used PHENIX-distributed Reduce, not the claimed standalone producer; #613 (2026-09-22) requalified one of the 18, the §3 secondary-structure agreement row, as `[benchmark — historical denominator unproven]` — its 0.65 expectation is non-gradeable until the benchmark is rerun with exact per-assigner denominators ([#765](https://github.com/CultureBotAI/protstruct_review/issues/765)). The descriptive ledger now recounts scoped policy and evidence states (#766); it does not retire the scientific limits behind #765 or #809.

**2026-10-15 T15 status:** the original exact-domain rerun is stopped; the current next step is
input-based comparison-population design under #765 in [Open](#open). Neither the retained diagnostic
nor that design proposal recalibrates the historical expectation.

**Historical count convention (round 18) — two different counting units.** §3 and §4
hold **21 rows**, of which **20 carry `[benchmark]`**; the exception is §4's *absolute geometry
floors*, which is `[literature]` and was never measured here. Those 20 rows carry **21 benchmarked
tolerances**, because the map-model row holds two, CC_mask and `d_FSC_model`. So "21 rows" and "lost
21 times out of 21" are both correct and count different things — and round 17's "20 rows, not 21"
was itself a miscount, blaming the shared map-model row when the real exception is the `[literature]`
floors row.

| Round | PR | Settled |
|---|---|---|
| 1 | [#24](https://github.com/CultureBotAI/protstruct_review/pull/24) (2026-07-25) | interface BSA, Wilson B — the two marked *provisional* |
| 2 | [#28](https://github.com/CultureBotAI/protstruct_review/pull/28) (2026-07-26) | R offset, clashscore, H-placement, CA RMSD, aligned-residue count, bond-length RMSD |
| 3 | [#32](https://github.com/CultureBotAI/protstruct_review/pull/32) (2026-07-26) | restraint-library decomposition, Asn/Gln/His flip sets, L-test |
| 4 | [#36](https://github.com/CultureBotAI/protstruct_review/pull/36) (2026-07-26) | Ramachandran/rotamer outlier %, R-free, completeness, SS agreement, DockQ mapping, NMR ordered core |
| 5 | [#39](https://github.com/CultureBotAI/protstruct_review/pull/39) (2026-07-26) | the §4 refinement Δ-tolerances (X-ray + cryo-EM), Ramachandran favored % |
| 6 | [#42](https://github.com/CultureBotAI/protstruct_review/pull/42) (2026-07-26) | flip sets vs reduce2, rotamer assignment agreement, §4 detection floor |
| 7 | [#44](https://github.com/CultureBotAI/protstruct_review/pull/44) (2026-07-26) | §4 bands made resolution-conditional; rotamer boundary bounded |
| 8 | [#46](https://github.com/CultureBotAI/protstruct_review/pull/46) (2026-07-26) | 2.5 Å split validated; restraint effect measured; round-7 `d_FSC_model` diagnosis withdrawn |
| 9 | [#48](https://github.com/CultureBotAI/protstruct_review/pull/48) (2026-07-27) | `d_FSC_model` mechanism found; the clause is gateable after all |
| 10 | [#50](https://github.com/CultureBotAI/protstruct_review/pull/50) (2026-07-27) | EM set completed (CC_mask band breached and widened); §4 high-res end filled; rotamer chi geometry verified |
| 11 | [#52](https://github.com/CultureBotAI/protstruct_review/pull/52) (2026-07-27) | both "edge" bands breached; CC_mask made resolution-conditional; rotamer library corroborated |
| 12 | [#54](https://github.com/CultureBotAI/protstruct_review/pull/54) (2026-07-27) | CC_mask holds at 22 entries and its split is located; `d_FSC_model` band made relative |
| 13 | [#56](https://github.com/CultureBotAI/protstruct_review/pull/56) (2026-07-27) | CC_mask `< 3.0 Å` breached and widened; `d_FSC_model` band corrected to one-sided |
| 14 | [#60](https://github.com/CultureBotAI/protstruct_review/pull/60) (2026-07-27) | EM benchmark made reproducible; entry count shown not to be evidence; split kept |
| 15 | [#62](https://github.com/CultureBotAI/protstruct_review/pull/62) (2026-07-28) | pre-registered low-resolution widening: P1–P4 confirmed, P5/P6 falsified, clustering withdrawn |
| 16 | [#66](https://github.com/CultureBotAI/protstruct_review/pull/66) (2026-07-30) | per-entry record made durable; all 5 predictions held; `d_FSC_model` tail shown to be sampled thinly, not thin |
| 17 | [#69](https://github.com/CultureBotAI/protstruct_review/pull/69) (2026-07-30) | rate question closed as underpowered; 10BU verified byte-identical; registry audited (7 rows marked partial); ligand screen moved to fetch time |
| 18 | [#69](https://github.com/CultureBotAI/protstruct_review/pull/69) (2026-07-31) | every benchmark commits its set + gate; bond-angle recovered and DockQ mark withdrawn; fetch attrition made durable; §4 staleness diagnosed as two untested clauses |
| 19 | [#82](https://github.com/CultureBotAI/protstruct_review/pull/82) (2026-08-01) | EM set 59→69 named entries; all bands held; P4 falsified and round 16's tail reading corrected; 10BU located at 3.24× the next-largest; zero refinement-stage attrition |
| 20 | [#86](https://github.com/CultureBotAI/protstruct_review/pull/86) (2026-08-02) | the two §4 clauses untested since round 7 re-measured: both hold, both worst cases reproduce exactly; the clashscore ratio gate found undefined at `pre = 0` and given a low-end guard; `phenix.refine` shown deterministic 8/8 |
| 21 | [#92](https://github.com/CultureBotAI/protstruct_review/pull/92) (2026-08-03) | L-test made re-derivable on a committed 24-dataset set instead of being retired — a subset re-run, so reproducible rather than corroborating; EM benchmark now writes per-entry results as it goes |
| 22 | (2026-08-03) | 10BU shown to be a genuine statistical outlier; a candidate mechanism supported but not established (n = 2), with the successor test specified; flip-set row shown **not** to be fixable by round 21's route |
| 23 | (2026-08-03) | crossing-quality test **could not be run at the 1.3 cut** — 0 of 24 screened; at the data-driven 1.074 fence one already-refined near-miss (10EU) leans against it; estimator characterised over 60 crossings; the fetcher's all-or-nothing write fixed |
| 24 | (2026-08-04) | staleness audit: the registry's `named entries` definition had drifted to yield 93 not 69; a gate now recomputes 8 dataset-dependent figures and fails on a stale value **or** a rewrite |
| 25 | [#129](https://github.com/CultureBotAI/protstruct_review/pull/129) (2026-08-04) | first systematic audit of `scripts/` itself — **12 defects** (#116–#127), 4 high, including a guard that **could not fail** (it compared four counts it derived itself and never read the registry) and a wwPDB parser fabricating `0.0` violations where the real value is 17.4. No tolerance changed |
| 26 | [#141](https://github.com/CultureBotAI/protstruct_review/pull/141) (2026-08-04) | tested round 25's three parting claims: **P1 and P3 confirmed, P2 falsified, P4 indeterminate**. Declared the EM `status` vocabulary once beside its writer; gated a round document's claims about its own findings. Six review passes found **14 defects** (#139–#153), several inside the round's own fixes. No tolerance changed |
| 27 | (2026-08-04) | gated the counts the summary files quote, after **9 miscounts** shipped across rounds 24–26; found the round-coverage gate merged one PR earlier had **two false passes** (an unrelated table, and a fenced example row) because it lived in shell and could not be tested |
| 28 | (2026-08-04) | **measured** the miscount class instead of gating it again: ~326 numeric claims swept by hand, ~307 verifiable, **7 wrong** (~2.3 %) + 3 contested. Two of four predictions falsified — self-contradiction does *not* dominate (2 of 7), and the gate-covered files are *not* where the errors are. The registry is **~5.7× cleaner** than the round trails, which have no gate at all |
| 29 | (2026-08-04) | set out to gate the registry's **per-entry** figures (12 aggregate, 0 per-entry, and both of round 28's registry errors were per-entry) and **did not**: P1 falsified — every derivable per-entry figure already matched — and **P2 indeterminate**, the derivable/underivable split flipping with the counting method (#182). Five checks ship, on P1 alone; the gate now states its own coverage |
| 30 | (2026-08-04) | classified every figure found wrong in rounds 24–29: **27 wrong-at-write, 6 stale, 0 undecidable** (corrected in #187 — P3 was reported confirmed and is falsified). Round 28's proposed snapshot convention addresses **1 in 5**, so it was **not written**. 56 % of the rest are counts restated from memory, against a rule the repo already has — **the gap is adherence, not invention** |
| 31 | (2026-08-05) | asked whether **corrections are more defective than the text they correct**. **Indeterminate — underpowered**: 0 of 35 verified claims wrong across 33 `Fix #` commits, but P(0) = 0.446 at round 28's 2.3 % base rate, and 130 verified claims are needed before zero is surprising. Three stale-by-nature counts, no wrong-at-write. Three copies of one pre-#187 figure outlived the correction that fixed the fourth — two live on `main` (#210), one in the tool built to prevent it (#209): **review is not a sweep** |
| 32 | (2026-08-05) | exhausted round 31's inventory under a stopping rule fixed in advance: **58 verifiable claims, 2 wrong (3.45 %)** against round 28's 2.28 % — the predicted direction, and `P(≥2) = 0.382`, indistinguishable from chance. **P5 confirmed**: the inventory yields 58, the test needs 130, so **this population cannot answer the question**. Both wrong claims were introduced by `Fix #` commits and both involve **scope**, which `round_figures.py` would not have caught |
| 33 | (2026-08-05) | exhausted the ungated arm — PR and issue prose, 109 bodies, 493 lines, **101 claims, 3 wrong (2.97 %)**. **P6 falsified in direction**: the ungated channel is *cleaner* than the gated one (3.45 %), so **the gating apparatus is not visible in the error rate**. P7 falsified (101 < 130), P2 falsified on pooled evidence (memory 3, scope 2). Pooled 5 of 159 = 3.14 % vs a 2.28 % base rate — a **0.86 pp** difference needing **~5,542 claims per arm**. **The question is closed as unanswerable here** |
| 34 | (2026-08-05) | ran the crossing-quality screen at the **1.074 fence** round 23 established: **0 of 13** above it, `P(0) = 0.408` at the prior rate — an underpowered draw, **not a refutation**. The blocker is the **query**, not cost: `--per-stratum 6 × 8 strata` offers only 48 candidates, so 2.5 GB bought 14 entries. Six tooling defects found by the canary and the batch (#226–#228, #230–#232), including `entries.json` **overwriting** itself and dropping a paid-for entry from the screen's denominator |
| 35 | (2026-08-05) | widened the query as round 34 said to — 160 candidates, **50 entries fetched** against round 34's 14 — and screened up the **first candidate** the project has ever produced, 7DZX at ratio 1.210. It does not survive inspection: `cc_mask_pre` **0.2083**, worse than every entry on record. **The fence is confounded with model-map fit** (#234) — 2 of the 5 entries ever above it barely fit their maps. Base rate revised **6.7 % → 4.5 %**, or **2.7 %** counting genuine candidates only |
| 36 | (2026-08-05) | pre-registration only — fixed the fit-quality exclusion (`cc_mask_pre ≥ 0.6038`, the Tukey fence over the record) **before** it could be fitted to 7DZX. What it leaves is the finding: the eligible, **non-circular** candidate pool for #224 has **one** member, 10EU, which already fails the 10× bar. Three such candidates needs **~330 screened, ~220 more** |
| 37 | (2026-08-05) | first **named** low-resolution X-ray set — 21 selected by query, **10 usable**. Bands hold; fresh maxima **0.1828 Å** and **2.61 pp** fall short of the lost 0.285 Å / 5.26 pp, which the registration said in advance is weak evidence. **P5 falsified**: the "not reproducible" clashscore 17.2 is ordinary — a fresh sample reaches **38.70**. 11 of 21 lost to three filed defects (#241–#243) |
| 38 | (2026-08-05) | round 37 with the selector fixed. The fix removed the selector-caused **excess attrition** — R-free refinement failures fell **7/18 → 1/17**, **14 of 17** refinement attempts usable against round 37's 10 of 18, 0 lost to nucleic acid — though ~30 % baseline loss (fetch rejects, non-R-free refine failures) remains, untouched by any selector. But an era-spread sample **breached the −6 pp favored band** for the first time: **6LE5 drops 6.28 pp** under a well-behaved null re-refinement, past the lost 5.26 pp. **P3 falsified** (the strong direction); P2 holds weakly (Cα max 0.2004 < 0.285, up from 0.1828); P5 falsified again (max 27.71). Band **not re-fitted** — widening deferred to a registered decision |
| 39 | (2026-08-06) | **arm 1 only.** Settled #253: the favored-band breach is an **unrestrained artefact**. Re-refined the round-38 set **with restraints** (no downloads): **6LE5's drop fell 6.28 → 2.21 pp** (P1), 11 of 14 entries improved and **no restrained entry breached** −6 pp (P2), median favored Δ +0.035 → +1.505. **Band kept at −6 pp** — the breach is specific to unrestrained refinement, not the low-resolution restrained protocol; §4 caveat strengthened. Arm 2 (fresh unrestrained set, P3) left registered and unrun; subsumed by #225 |
| 40 | (2026-08-06) | **answered #224** — the redesign. The crossing-quality mechanism is real, but the *ratio* was the wrong measure: over 19 entries its Spearman ρ with \|excursion\| collapses +0.319 → **+0.049** without the two extremes (2-point leverage), while **crossing determinacy (perturbation-recross) predicts robustly** — ρ **+0.792** extremes-removed (LOO 0.75–0.85), partial **+0.773** controlling for fit (P1, P3 confirmed, so not the #234 confound). **P2 falsified**: the excursion is real movement, 2–2900× the perturbation shift, not jitter. §4 caveat retired the n=2 ratio hypothesis; band unchanged. Resolved on existing labels, ~5 GB, no 50 GB screen. #224 closed, #234/#258 superseded |
| 41 | (2026-08-06) | **#225** — largest fresh X-ray set (round 39 arm 2): **20 usable of 25**, era-spread, excluding all 37 round-37/38 ids. **P3 falsified** (weak direction): worst favored drop **−1.85 pp**, nowhere near round 38's 6.28 — so **6LE5 is an isolated outlier**, 1 of **44** pooled fresh entries to breach −6 pp, and the one arm 1 showed restraints tame. Cα max **0.1849 Å** (< 0.2004 < lost 0.285). Both §4 X-ray bands hold; nothing re-fitted. Lost maxima still unreproduced — the *widths* rest on them, but the bands now have 44 fresh entries under them |
| 42 | (2026-08-06) | **#269** — re-based the §4 `d_min ≥ 2.5 Å` X-ray band *widths* off their lost maxima onto **coverage bounds over the 44 named entries** (research from #225: a lone observed max is a biased, least-robust, low-confidence basis; structural biology uses percentiles). **Cα band 0.35 → 0.25 Å** (99/95 lognormal UTL 0.2514, flags 0 of 44, better detection power); **favored kept at −6 pp** (round 39), re-justified as ~98% coverage. **Resolved the "most expensive partial record"** — 13→**14 backed rows**; the geometry row stays marked only for its clashscore figures. Re-runnable via `analyze_xray_band_coverage.py` |
| 44 | (2026-08-07) | **P3b triage item #1** — re-based the geometry row's last partial figures (clashscore 4.26× null ratio, 17.2 starting) onto the **44 fresh named entries**: max null ratio **4.25×** (37 gate-valid, none ≥ 5×; the figure that set the gate reproduces on named data) and starting clashscore reaches **38.70** (the lost "not reproducible 17.2" exceeded). **No band value changed**; the geometry row **resolves** — 14→**15 backed**, 6→**5 marked**. Five partial rows remain (triage: 3 remeasure, 1 cite round 21, 1 retain) |
| 45 | (2026-08-07) | **P3b items #3 + #4** — re-based the vs-deposited geometry-% rows on the **42 named entries** (`round45_ids.json`). The run first uncovered an **oracle bug** (#281/#282: rotamer outlier % was read from `key_validation_stats`' `protein_sidechains`, a broader metric inconsistent with the report's per-residue `rota=OUTLIER` verdicts — fixed, tested). On the corrected instrument: **#3 favored resolves** (median \|Δ\| **0.000**, band holds — 15→**16 backed**), **#4 outlier half-resolves** — Ramachandran ≤ 0.11 pp, rotamer exact on **39/41**, but **14ZZ (1.52 pp)** and 2YOL (0.57) breach ±0.5 for an **altloc denominator** reason (rotamer names agree exactly). Per the decision rule a breached band is a finding, not a widen — #4's mark **stays** (#284); historical rotamer "0.34 pp" superseded. **5→4 marked** |
| 46 | (2026-08-07) | **#284 closed** — settled the vs-deposited band question round 45 opened. The raw favored-/rotamer-% bands are denominator-sensitive under altloc/completeness, so the **load-bearing check is now per-shared-residue classification agreement** (do the pipelines assign the same verdict to residues they both evaluate?), robust to the denominator difference; raw-% `\|Δ\|` demoted to reported diagnostics. Rotamer OUTLIER-verdict agreement **1.0000 on all 41** and Ramachandran verdict agreement (new `ramachandran_agreement`, tested, keyed with insertion code) **1.0000 on all 41**; the stricter rotamer-*name* agreement is 0.9919 on 15C8 (three insertion-code residues, different names, all Favored — named). **#4 outlier row resolves** — 16→**17 backed**, 4→**3 marked** |
| 47 | (2026-08-07) | **P3b item #5** — re-based the H-placement flip-set figure (`reduce` vs `mmtbx.reduce2`) on the fresh named 42-set (`round45_ids.json`), **not** the lost 17 (round 22: a subset re-run would mislead). Record committed. **P1 falsified**: the raw flip-disagreement rate is **10.95 %** (340/3105), above the ≤ 10 % band (worst 1TIJ 40 %, 25/41 models over 10 %). But **P3 confirmed** — **82 %** of disagreements (279/340) are residues `reduce` itself flagged **uncertain (X)**; the **genuine confident-conflict rate is 1.80 %**. Per the decision rule a breached band is a finding, not a widen — **mark stays**; the check is being switched to the confident-conflict rate (**#287**, approved), which round 48 applies. **No count change** (17 backed / 3 marked) |
| 48 | (2026-08-07) | **#287 closed** — made the flip-set check the **confident-conflict rate** (`reduce` confident F/K but `reduce2` disagrees; category X/C is one builder hedging, not conflict), raw rate demoted to diagnostic. **56/3105 = 1.80 %** on the named set, well under ≤ 10 % (band unchanged); four small-n models named over 10 % (1TIJ 20 %, …). Same shape as 45→46. **#5 H-placement resolves** — 17→**18 backed**, 3→**2 marked**; the two remaining marks (L-test, EM map-model) are both **RETAIN**, so **every resolvable partial record is now resolved**. `confident_conflicts()` tested |

Per-tolerance detail lives in the audit trails under `ref/research/tolerance_benchmark_*.md` and in
the re-runnable `scripts/bench_*.py`. It is deliberately **not** duplicated here — a backlog that
accumulates a changelog stops being readable as a backlog.

**Lessons live in [`ref/research/lessons.md`](ref/research/lessons.md)** — forty-eight rounds of
rules about how these tolerances fail, extracted so this file stays readable as a backlog (#65).
Record new ones there. The operative few, for anyone about to add a tolerance or widen a band:

- **A tolerance that has never been run is a hypothesis** — it lost 21 times out of 21 here. So is a
  "blocked" item, a measured band outside its measured regime, and a mechanism from two data points.
- **Register the prediction before the data.** It changed the outcome twice in round 15 alone.
- **Count what the clause can actually be broken by.** A one-sided band gains nothing from an
  improvement, so a round can raise every count in the tolerance row while strengthening nothing.
- **Check the clause's direction and shape before sizing it.** Two rounds were spent widening a band
  that was the wrong shape, and one reported improvements as breaches.
- **Record every entry, not the interesting ones.** A partial history does not just lose evidence, it
  biases the priors built on what survives — and four entries counted in the published totals are now
  unidentifiable. `scripts/validate.sh` gates that each round leaves its lesson here.
- **Check the power before hunting the mechanism.** Mechanism hunts are 0 for 3 here. Round 17's
  gate showed the phenomenon it was asked to explain (4/8 vs 1/9) is p = 0.131 — the question needed
  ~20 entries per arm and the rounds build 8.
- **Registering a prediction does not protect you from registering a bad test.** Round 17's P2 held
  as registered and was still wrong, because correlating a change against its own baseline is
  negatively biased by construction. Name the test's artefacts *in* the registration.
- **Confirm a suspected gap by running, not by reading.** Round 17 marked the DockQ row partial from
  a `limit=8` in the code; re-running showed the cap was never reached and the record was complete.
- **When the set grows, re-test every clause it backs.** Rounds 8/10/11 grew the §4 X-ray set
  19 → 37 while re-testing only two of its four clauses; the other two went untested from round 7
  until round 20 re-measured them (both held, both worst cases reproduced exactly).
- **A reproduced extreme is binding, not disposable.** 10BU sits 3.24× above every other
  `d_FSC_model` degradation, and round 17 proved it reproduces byte-identically — so the band stays
  where it is, precisely located rather than defended.
- **A prediction confirmed once describes the round that confirmed it.** Round 16 confirmed
  "largest degradation > 1.1 %"; round 19 registered the same threshold and falsified it.
- **Catching a class three times by luck is not a process.** Three aged figures (#72, #107, #113)
  were all found while reviewing something else. The signal to build the guard is the second
  recurrence, not the third.
- **Price the sampling before promising the test.** Round 22 called its successor test cheap because
  the selector was measurable before refinement. The candidates occur at 3.3 %, so screening 24 found
  none; three candidates need ~60–90 screened entries. A cheap selector is not a cheap experiment.
- **Whether a subset re-run helps depends on which members were lost.** The L-test's missing
  datasets were unremarkable; the flip-set row's are the zero-disagreement models, i.e. the
  denominator — re-running there manufactures a contradiction rather than resolving one.
- **A lost set can sometimes be replaced instead of recovered.** Round 18 proposed retiring the
  L-test's unverifiable half; round 21 re-measured it on a committed set instead, because a fix made
  three rounds earlier for an unrelated reason had made the inputs reproducible.
- **A relative gate needs bounds at both ends.** The 5× clashscore ratio was guarded above
  `pre ≈ 20` and not below; at `pre = 0` it is undefined and fires on a model well inside the
  absolute quality bar.
- **A gate that only compares numbers is defeated by a rewrite.** The staleness gate therefore fails
  in two ways: when the recomputed value differs, and when the quoted literal has *disappeared*. A
  reworded claim cannot be silently correct, because nothing verified it.
- **Review the code that makes the number, not only the number.** Twenty-four rounds re-read the
  registry adversarially; the scripts computing it had been read once each, when written. The first
  systematic pass found twelve defects, four high.
- **A guard must assert against the artefact it polices.** Round 24's nesting check compared four
  counts it derived *itself* from one file, and those inclusions hold by construction of the writer —
  so no run of the pipeline could fail it. If a check's inputs and expectations come from the same
  place, it is a tautology with a status field.
- **A default bucket makes "unrecognised" and "miscounted" independent.** 28 of 97 status values
  matched no declared predicate, and every denominator was still correct, because `attempted` is
  defined by subtraction. Right by luck of the default, and only until a status arrives that does not
  belong there.
- **Register the consequence you will check, not one you assume follows** — and a prediction
  resolvable only by a rule you invent afterwards was not a well-formed prediction. Round 26 wrote
  "0 rows outside the vocabulary, and if violated a denominator is wrong today" as one claim; they
  are two, and the second did not follow.

## Open

The live ledger, reconciled **2026-12-08** against `main` at
[`638682d7`](https://github.com/CultureBotAI/protstruct_review/commit/638682d7ce0ffba622a2ebf2bf8f7639fa9d2178)
(PR [#1923](https://github.com/CultureBotAI/protstruct_review/pull/1923)):
**50 open issues, 0 open PRs**, from the complete saved `-05` lists at
`2026-12-08T09:00:28Z` (2026-12-08 America/Los_Angeles), confirmed by the separate
`current-totals-05.json` receipt.
Every open issue is visible below: the 37 unchanged issues reviewed with their complete histories,
plus thirteen current implementation/review leaves #1925–#1937. The current list and independent-total
receipts are identified at the top of this document.
GitHub is authoritative for tracker state. The approved roadmap
is active engineering work; each PR still requires its own merge approval. Items marked
**proposed / no issue** remain recommendations. Engineering and policy delivery do not complete a
scientific measurement, release a held run, or authorize grading.

### Tracked on GitHub

**Approved delivery leaves.** These are current work, not completed features on main. The presentation
and first-use resource can proceed in parallel; retained-job integration follows the frozen resource API.

| Issue | Status / priority | Remaining work and bounded acceptance |
|---|---|---|
| [#1925](https://github.com/CultureBotAI/protstruct_review/issues/1925) | Active presentation; P1 | Dated 1SAR/2VXN/control source package, START population and R4 hydrogen figures, local PDF/PNG export, claim/source manifest, and visual inspection of every slide. Preserve historical packages, R7 absence and all scientific holds. Local branch: `docs/current-presentation-2026-12-08`; this reconciliation is part of that delivery. |
| [#1926](https://github.com/CultureBotAI/protstruct_review/issues/1926) | Active reusable resource; P1 | Copyable retained-assessment/T05 replay guide, current informational EVAL→contract-4 QDS example, and bounded own-input before/after interface. Acceptance uses a clean locked Python 3.12 environment, native tools unavailable, nonempty persisted outputs, complete control/START replay, and coherent wrong-subject/context refusals. Local branch: `feat/assessment-first-use-2026-12-08`. |
| [#1927](https://github.com/CultureBotAI/protstruct_review/issues/1927) | Approved integration; P1 after #1926 API | Retained-PHENIX-job report adapter and transport-independent read-only agent interface; pin the applicable external interface before CLI/MCP compatibility claims. Retain exact model/data/job/command identities, failures and unavailable evidence; program-reported claims remain distinct from independent observations. Complete/incomplete retained examples and relocation/refusal checks precede a separate PR. |
| [#1931](https://github.com/CultureBotAI/protstruct_review/issues/1931) | Approved local input inventory; P1 within #1047/#1048 | Inventory the 23 development exclusions using existing records, retained archive and explicitly supplied local cache roots. Keep all 22 source-attested controls and distinct 1SAR roles visible; record found/missing/unsearched bytes and hash agreement. A structural mmCIF is not a ligand-restraint dictionary; column names are not observed free-value encoding. Retain the helper/result and missing/mismatch fixtures, with no download, enrollment or readiness promotion. |

**Current implementation review findings.** All remain open in the saved queue. Local fixes and
their accepted reviews/checks are recorded separately from remaining frozen-candidate acceptance.
The #1933/#1934 source fixes and focused checks pass; all 38 slides are visually accepted.
The #1935 fresh Python 3.12 bootstrap and offline first-use canary pass. These are local,
unmerged results pending PRs, required full validation, and reviewed-head CI; they are not
main-branch deliveries or automatic tracker closure. The earlier resource full gate failed
at referential integrity on noncanonical scratch EVAL/QDS carriers; #1936 now has an accepted
local fix, 12 passing focused tests, passing reference checks, and a passing fresh canary.
All three subsequent gates were cleanly interrupted for the filed #1937 recipe root-guard
correction, with owned-process cleanup verified; that interruption is not a product failure.
Full-gate completion remains pending. A successful first-use canary does not establish it.
Local evidence: canonical reports
`8291-deck-label-derivative-review.md`, `8287-bootstrap-fix-independent-review.md`, and
`8290-primary-canary-and-visual-acceptance.md`, `8303-first-use-archive-fix-review.md`, and
`8305-operational-recipe-root-policy-note.md` under `.orchestration/reports/`, supplemented
by PRIMARY's final visual, focused-check, canary, and interruption checkpoint, with the
retained run receipts under the collection roots named above.

| Issue | Scope / disposition | Next bounded action and acceptance |
|---|---|---|
| [#1928](https://github.com/CultureBotAI/protstruct_review/issues/1928) | #1926 source-owner correctness; P2 | The first-use QDS generator's T17 selector lacked a corresponding ensemble owner and actual emission refused. Bind the source through the existing typed contract, preserve the failed unissued candidate, and verify the informational 1D3Z observation plus coherent wrong-context refusal. Do not weaken projection or invent a quality claim. |
| [#1929](https://github.com/CultureBotAI/protstruct_review/issues/1929) | #1925 rendered-layout correctness; P2 | Preserve fixed readable type and full-size historical figures while fitting measured text extents. The earlier layout check passed 34 slides and identified four wrapping titles; those four titles are shortened locally. Export06 remains preserved, and all 38 slides in the corrected candidate are now visually accepted, including #1933/#1934. Local export acceptance remains separate from main delivery. Keep overflow refusal and failed-export evidence. |
| [#1930](https://github.com/CultureBotAI/protstruct_review/issues/1930) | #1926 optional numerical dependency boundary; P2 | Keep pure pair/QDS checks active on supported configurations; run the exact NMR numerical canary only with its evidence-producing optional Biotite version. Required locked Python 3.12 benchmark CI must execute it. Distinguish absent/wrong optional versions from broken installed imports, with truthful skips/refusals and no producer-identity weakening. |
| [#1932](https://github.com/CultureBotAI/protstruct_review/issues/1932) | #1925 interpretation-source provenance; P2 | The new deck's corrected geometry caveat cited the older superseded interpretation. Local GEOM citations now pin current `638682d7`, with consistent claims/notes, while fig05 bytes and historical `f3cfad3` scientific inputs remain unchanged. Source validation and separate fix review must verify both roles. |
| [#1933](https://github.com/CultureBotAI/protstruct_review/issues/1933) | #1925 three-panel wording; P3; local fix/review accepted, pending PR | S06 now names evidence, policy, and FIT-registration history as three panels; S05's reading cue, notes, narrative, and C03 agree. Source review, focused checks, and corrected-slide inspection pass; all 38 slides are visually accepted. Required full validation and PR/CI closeout remain; historical fig07 and all scientific values remain unchanged. |
| [#1934](https://github.com/CultureBotAI/protstruct_review/issues/1934) | #1925 cohort-label spacing; P3; local fix/review accepted, pending PR | The dated 2026-12-08 fig01 derivative wraps the two stratum labels with their unchanged counts. It reuses the builder at `638682d7`, retains scientific inputs at `f3cfad3`, and records its own output identity without rewriting November files. Source review, focused render checks, and presentation-size inspection pass; all 38 slides are visually accepted. Full validation and PR/CI remain; local success is not main delivery. |
| [#1935](https://github.com/CultureBotAI/protstruct_review/issues/1935) | #1926 Python selection; P2; local fix/review accepted, pending PR | Explicit `uv sync --python 3.12` retains the interpreter/prefix postchecks. The fresh Python 3.12.11/Biotite 1.7.1 benchmark+slides bootstrap and all three offline first-use paths pass in a new detached checkout with an inventoried precommit overlay; source/checkout manifests agree. Preserve the failed Python 3.11 checkout and receipts. Required full validation, PR, and reviewed-head CI remain; no native scientific tool was run. |
| [#1936](https://github.com/CultureBotAI/protstruct_review/issues/1936) | #1926 noncanonical replay carriers; P2; local fix/review accepted, pending PR | The resource full gate (Task8296) failed early at referential integrity on replayed QDS and rejected EVAL scratch `.yaml` carriers. The local fix retains those non-issued artifacts as `.yaml.source` archives with path/hash receipts and a specific wrong-context refusal; the issued example and carrier guard remain unchanged. Independent source review, 12 focused tests, reference checks, and a fresh persisted-output canary pass. Preserve the earlier failed evidence. Full-gate completion and PR/CI remain pending; the later gate was cleanly interrupted for #1937. |
| [#1937](https://github.com/CultureBotAI/protstruct_review/issues/1937) | Operational recipe root guard; P2; local fix pending, unmerged | Derive each recipe's owning worktree root from `BASH_SOURCE` and refuse a different physical cwd before any output or enumeration. The snapshot recipe can otherwise certify only a subtree. Cover wrong-subdirectory/wrong-worktree refusal and normal root use without adding a runner framework. All actual snapshots/gates used the correct roots; all three gates were cleanly interrupted with owned cleanup verified before recipe edits. Preserve their exact bytes and interrupted-run receipts, then complete validation on frozen corrected candidates. No product failure or scientific change is implied by those interruptions. |

**Scientific and route-specific engineering queue.** P1 is a prerequisite within the named route,
not a universal blocker to the scoped presentation or offline reporting. P2 is supporting/optional.
The seven earlier scientific registrations keep their detailed dispositions below; the additional
current issues are accounted for here without silently collapsing trackers and children.

| Issue | Current disposition | Next bounded action, dependency, and evidence |
|---|---|---|
| [#1014](https://github.com/CultureBotAI/protstruct_review/issues/1014) | Partial engineering; P1 before affected legacy PHENIX worker route | Independently attempt partial and diagnostic artifact writes, retain primary/secondary causes and test owned failures. `scripts/onesar_phenix_measure.py` still places the two writes in one try. No native run is needed; the separate T05 replay is not blocked. |
| [#1017](https://github.com/CultureBotAI/protstruct_review/issues/1017) | Still open; likely closeout candidate, P2 | Map the exact issue scope to landed #1007 cache success/failure and regression coverage in `scripts/test_onesar_rerun.py`. No concrete new implementation or admission prerequisite is established; closure is a separate GitHub action. |
| [#1044](https://github.com/CultureBotAI/protstruct_review/issues/1044) | Still open; likely closeout candidate, P2 | Structured readback/terminal failures and saved-receipt assertions are delivered in `onesar_refmac.py` and `test_onesar_refmac.py`. Complete exact-scope accounting and identify a concrete residual before scheduling a new fix. |
| [#1045](https://github.com/CultureBotAI/protstruct_review/issues/1045) | Partial ownership contract; P2 | Direct text/JSON retention fixes landed; broad concurrent pathname guarantees remain scoped. Select one additional ownership guarantee only if needed. Do not reopen the fixed sequential-deletion issue or promise arbitrary concurrent atomicity. |
| [#1047](https://github.com/CultureBotAI/protstruct_review/issues/1047) | Prospective-study umbrella; P1 for real qualification | Approved next packet: development-tier/input/tool prerequisites, selected profile bindings, and finite outstanding choices. Existing development material (22 Tier-1 plus one Tier-3 subjects) does not establish four-tier evidence or runnable inputs. Source: `ref/research/phenix_stage2_profiles_guards_2026-11-16.md`. |
| [#1048](https://github.com/CultureBotAI/protstruct_review/issues/1048) | Prospective-study umbrella; P1 for real study | Approved result-free packet must distinguish implementable bindings from live choices and Gate A from staged Gate B. Real controller/evaluator compatibility, intake/custody/freeze and outcomes remain absent. `ref/research/phenix_stage4_contracts_readiness_2026-11-28.md` records synthetic scope and false/null/empty readiness. No provider/trial execution is released. |
| [#1050](https://github.com/CultureBotAI/protstruct_review/issues/1050) | Partial retention; P2 | Descriptor/checkpoint/nullable-observation fixes landed. Select one remaining malformed-path or ownership refusal guarantee if the route is reused. `ref/research/bounded_engineering_followups_2026-11-12.md` preserves the limits; no universal atomic snapshot claim. |
| [#1102](https://github.com/CultureBotAI/protstruct_review/issues/1102) | Held independent-REFMAC admission; P1 when released | Role-aware dataset policy is selected; apply it prospectively to a validated receipt without changing historical gates. F3/Attempt 05 stays held until a real Stage 4 freeze and applicable approval. `ref/research/1sar_rerun_2026_11_09_contract_assessment.md`. |
| [#1109](https://github.com/CultureBotAI/protstruct_review/issues/1109) | Partial proof, held REFMAC; P1 when released | LSQ/export/print lineage and replay advanced; F1/F2–F4/runtime witnesses remain and Gate 5 is false. Scope finite source-pinned witness work under the existing hold; no scale fitting or tolerance adjustment. Contract assessment §6.3 and retained Attempt-04 result. |
| [#1110](https://github.com/CultureBotAI/protstruct_review/issues/1110) | Native membership captured; admission held | Work/free/excluded membership is retained, but Gate 3 remains false. Implement the selected input-eligibility policy with excluded/padding rows preserved; never replace the domain with positive-only observations. Retained Attempt-04 membership ledgers and current result. |
| [#1111](https://github.com/CultureBotAI/protstruct_review/issues/1111) | Native bins captured; admission held | J=1..20 and exact binary32 bounds are retained; Gate 4 remains false. Reconcile namespaces/reporting under selected policy. No midpoint tuning or retrospective admission from capture alone. Retained `native_bin_bounds.json` and residual/completeness replay. |
| [#1112](https://github.com/CultureBotAI/protstruct_review/issues/1112) | Reporting fixed; held prospective model-policy work, P2 | SAR equivalence clauses are selected for sulfate order/record type and ion element case. Implement prospectively with examples; historical Gate 6 stays false. Do not re-ask settled SAR selections. Contract assessment and XYZOUT audit. |
| [#1154](https://github.com/CultureBotAI/protstruct_review/issues/1154) | Partial QC accounting; P2 | Map each requested continued-observation witness to permanent/owned checks in `test_refmac_diagnostic_profile.py`, and name any residual. An old checker failure alone does not establish current product evidence loss. |
| [#1157](https://github.com/CultureBotAI/protstruct_review/issues/1157) | Bounded regression gap; P2 | Three owned-fault cases in `test_onesar_refmac.py` need both saved D0/M0 artifacts reopened with content/hash/size/reference assertions. Separate F2 reopen work is delivered. No native rerun. |
| [#1168](https://github.com/CultureBotAI/protstruct_review/issues/1168) | Partial lifecycle contract; P2 | Pre-open lookup/traversal/initial-descriptor boundaries remain explicit exclusions in `bounded_retention_followups_2026-11-11.md`. Specify one additional observation guarantee before implementation; observed partial state is not a trusted pin. |
| [#1273](https://github.com/CultureBotAI/protstruct_review/issues/1273) | Original ordering fixed; broader scope remains, P2 | Cause/receipt metadata precede finalization in `onesar_refmac.py`, with regression coverage. Reconcile any broader durable-after-interruption promise only if needed; the original ordering is not still broken. |
| [#1708](https://github.com/CultureBotAI/protstruct_review/issues/1708) | Locally corrected archival helper; optional P2 | Preserve original optimization-mode assertion failure and corrected local source. Reconcile if reused; the archival helper is not a new product API. |
| [#1709](https://github.com/CultureBotAI/protstruct_review/issues/1709) | Locally corrected archival runtime pin; optional P2 | Corrected helper checks Python 3.12; retain candidate-bound runtime proof if reused. No wrong-Python scientific outcome is established. |
| [#1763](https://github.com/CultureBotAI/protstruct_review/issues/1763) | Bounded T16 selector gap; P2 before affected route exposure | Enforce a positive selector in the affected Stage-3 builder/verifier with zero/negative/bool refusals and valid positives. Source: `scripts/phenix_stage3_evaluators.py`; this is not a finding against all native T16 parsers. |
| [#1814](https://github.com/CultureBotAI/protstruct_review/issues/1814) | Locally corrected archival arithmetic oracle; optional P2 | Helper 7176 separates binary64 arithmetic from displayed formatting. Preserve original failure/correction; no product tolerance change. |
| [#1815](https://github.com/CultureBotAI/protstruct_review/issues/1815) | Locally corrected archival identity check; optional P2 | Helper 7176 includes independent model and dataset identities. Preserve both controls; no demonstrated product identity corruption. |
| [#1818](https://github.com/CultureBotAI/protstruct_review/issues/1818) | Locally corrected archival runtime check; optional P2 | Preserve failed original and corrected Python-3.12-bound AST-preview helper 7225 if reused. |
| [#1819](https://github.com/CultureBotAI/protstruct_review/issues/1819) | Partial archival plan wording; P2 | Helper/comment correction is local; reconcile the prospective verification-plan scope separately. Neither a renderer failure nor whole-scope closure follows from the comment fix. |
| [#1821](https://github.com/CultureBotAI/protstruct_review/issues/1821) | Locally corrected archival serialization; optional P2 | Helper 7240 applies narrow NumPy-bool output conversion. Retain original partial JSON and corrected complete result; no broad coercion framework. |
| [#1823](https://github.com/CultureBotAI/protstruct_review/issues/1823) | Locally corrected archival lineage oracle; optional P2 | Helper 7246 rederives the changed unit-bound digest while preserving other identities. Do not ignore arbitrary hash differences. |
| [#1826](https://github.com/CultureBotAI/protstruct_review/issues/1826) | Locally corrected archival layout oracle; optional P2 | Helper 7344 uses the real gutter/ownership boundary. Keep clipping/collision controls; the prior artificial boundary did not establish product clipping. |
| [#1828](https://github.com/CultureBotAI/protstruct_review/issues/1828) | Locally corrected archival render binding; optional P2 | Helper 7335 binds the same Figure/SVG and paint/clip/substitution controls. Use candidate-bound serialization before reuse; no current product corruption is established. |
| [#1829](https://github.com/CultureBotAI/protstruct_review/issues/1829) | Locally corrected archival allocation oracle; optional P2 | Helper 7335 separates unpublished object allocation from actual raster/publication limits. Preserve no-write/refusal checks and real render bounds. |
| [#1830](https://github.com/CultureBotAI/protstruct_review/issues/1830) | Locally corrected archival formatting oracle; optional P2 | Helper 7335 separates decimal/half-even display from raw values; retain signed-zero/extreme cases and the original failure. No scientific arithmetic change. |
| [#1831](https://github.com/CultureBotAI/protstruct_review/issues/1831) | Locally corrected archival dense-fixture selector; optional P2 | Helper 7358 selects exact pair IDs/endpoints while retaining dense stress rows. Preserve source-bound selection checks; no product defect is demonstrated. |

Archival helper numbers above refer to retained local evidence, primarily
`.orchestration/evidence/5177-merge1678-stage4/`; they are not new operational APIs.
`scripts/adhoc/pr1843_review/README.md` distinguishes historical non-operational sources from product
commands. Corrected local evidence does not silently close an open GitHub issue. These supporting
items remain visible without outranking the approved owner-facing deliveries.

- **Standalone dictionary benchmark — incomplete and intentionally stopped**
  ([#799](https://github.com/CultureBotAI/protstruct_review/issues/799), P1). PR #811 delivered explicit
  dictionary loading and error retention; later evidence/admission work culminated in PR #875's
  preserved 24MR canary. Native Reduce returned a nonzero status and the attempt was rejected before
  Probe scoring. Its coordinate output is failed-attempt evidence, not an admitted hydrogen build.
  The [2026-09-28 disposition](https://github.com/CultureBotAI/protstruct_review/issues/799#issuecomment-5875777839)
  keeps #799 and #876 open and hands off the failure: **no retry, diagnostic execution, installed-tool
  modification, or cohort expansion is queued**. What remains is admitted standalone-leg evidence
  and scientific reconciliation, or an explicit scope disposition. A future restart first needs the
  separately reviewed protocol below. See the
  [execution report](ref/research/standalone_dictionary_canary_execution_2026-09-28.md) and
  [stopped campaign record](data/coscientists/openscientist/retained_799_campaign_2026-09-28/stopped-after-canary.json).
- **Resolve native Reduce status ambiguity before any #799 restart**
  ([#876](https://github.com/CultureBotAI/protstruct_review/issues/876), P2; prerequisite to #799).
  Installed-source inspection found a status path shared by successful zero-change optimization and
  failed/abandoned optimization; the quiet canary does not establish which occurred. Do not accept
  status 1 merely because coordinates exist, or claim that it proves abandonment. The next possible
  step is a bounded diagnostic/adapter **design** retaining discriminating native evidence, followed
  by separate review and prospective registration before execution into a fresh destination.
  Keep the original failed bundle and zero-status admission rule unchanged. The
  [latest disposition](https://github.com/CultureBotAI/protstruct_review/issues/876#issuecomment-5875778892)
  explicitly preserves the stop; designing a restart is not permission to run it.
- **T15 — define an input-based comparison population**
  ([#765](https://github.com/CultureBotAI/protstruct_review/issues/765), P2; calibration remains
  non-gradeable). PR #831 retained stopped attempts; PR #871 delivered failed-pair evidence and a
  [bounded 1BNI diagnostic](ref/research/t15_failed_attempt_diagnostic_execution_2026-09-28.md), closing
  #829. It did not recover discarded earlier streams, complete the cohort, or authorize resumption.
  The [2026-09-28 design disposition](https://github.com/CultureBotAI/protstruct_review/issues/765#issuecomment-5875812783)
  keeps the original exact-domain registration stopped. Next: freeze eligibility from input coordinates
  before assignment, first-model extraction, whole-context alternate-conformer handling, modified
  residues, chain/TER/gap identity, exact inputs/versions, retention, and stop rules. Preserve supported
  structural context and require both tools to assign every eligible residue; do not score an output
  intersection, convert missing states to coil, or pool successful prefixes. Review the design and
  hermetic negative tests before a new result-free protocol and fresh-destination canary. The current
  public wrapper's exact-full-domain contract stays intact. The prospective #874 / PR #877 native-state
  admission fix and descriptive #766 ledger do not supply a calibration. No execution is queued.
- **Decompose the matched-convention clashscore residual**
  ([#790](https://github.com/CultureBotAI/protstruct_review/issues/790), P2 — optional, unperformed,
  licensed PHENIX). Separate flip policy and dictionary loading before comparing counters on the same
  hydrogen-built coordinates. This needs the two execution prerequisites below and valid native-status
  admission for the selected builder path; #799's rejected output cannot substitute. Next: a bounded
  design and reviewed adapters before registration/execution. Completion means the residual is
  decomposed or bounded with retained evidence and dated scientific reconciliation. This optional
  causal study need not block the general refinement-assessment workflow.
- **Bound nested PHENIX helper processes for #790**
  ([#872](https://github.com/CultureBotAI/protstruct_review/issues/872), P2 execution prerequisite).
  The proposed outer process-group bound does not cover PHENIX helpers that detach into their own
  groups. Before that study, use explicit shell-free recording at both Reduce and Probe boundaries,
  preserving the owned group, actual arguments, statuses, and streams. Verify timeout cleanup and
  exact payload behavior hermetically; retain scientific scoring semantics and label the transport
  adaptation. The delivered generic EntrySandbox cleanup does not resolve detached helper groups.
  PR #1923 supplies bounded ownership for its configured T05 capture calls; audit intended study
  caller reuse before treating that specific delivery as satisfying this broader registration.
- **Retain native Reduce status through the PHENIX dispatcher for #790**
  ([#873](https://github.com/CultureBotAI/protstruct_review/issues/873), P2 execution prerequisite).
  Dispatcher success can mask native failure. PR #1923 now retains native statuses and the actual
  configured START calls in `onesar_t05_phenix_capture.py`; this advances the specific T05 path.
  Broader intended caller reuse still needs exact arguments/status/stream bindings and owned refusal
  checks before the shared-H study. Do not infer blanket closure from the new caller. Label the
  adaptation and preserve installed tools; the standalone-only #799 path does not use that dispatcher.
- **P3a — cross-version PHENIX reproducibility (round 43)**
  ([#760](https://github.com/CultureBotAI/protstruct_review/issues/760), P2, access-blocked).
  The remaining item of the [Codex action plan](ref/research/codex_review_action_plan.md), registered in
  [round 43](ref/research/tolerance_benchmark_round43_preregistration.md) (PR #273). The recorded unblock
  condition is a second, newer licensed and installed PHENIX build; availability was not re-inventoried
  in this reconciliation. **#777 and #816 are delivered**, through PRs #818/#823, per the
  [engineering checkpoint](https://github.com/CultureBotAI/protstruct_review/issues/760#issuecomment-5863595057).
  Once access is available, preserve the registered design and its baseline/fetch amendments; canary
  one entry using the content/build-bound runners and isolated version probing in
  [oracle guidance](ref/oracle_tools.md). Verify invocation, measured build, input hashes, return status,
  and product hashes before expansion. A path-version hint alone cannot authenticate a run; unversioned
  in-place library changes still require a fresh cache. Lack of access does not retire this registration
  under [stopping criteria](ref/research/stopping_criteria.md), and no cross-version result is claimed.

### Delivered prerequisites (not open reruns)

- **#1006 actual START T05/native population evidence:** merged PR
  [#1923](https://github.com/CultureBotAI/protstruct_review/pull/1923) at `638682d7` closed #1006 and its
  39 review findings. The retained START and owned three-oxygen control have portable offline replay,
  actual preparation/contact/count capture, and explicit native population/denominator semantics.
  Source: [`1sar_t05_native_population_results_2026-12-06.md`](ref/research/1sar_t05_native_population_results_2026-12-06.md).
  It is START-only diagnostic evidence, with shared Probe lineage, unequal H coordinates and no causal
  decomposition or independent scientific admission. It does not complete a trajectory, restart #799,
  resolve caller adoption under #872/#873, or release REFMAC follow-up. Failed Attempts 01–03 remain.
- **#1104 hydrogen disclosure and #1478 trajectory custody replay:** merged PR
  [#1878](https://github.com/CultureBotAI/protstruct_review/pull/1878) closed both delivered scopes.
  The [December S20h amendment](data/coscientists/openscientist/slides_2026-12-05_1sar_hydrogen_disclosure/README.md)
  retains **Keep defaults, disclose**, the H-free PDB/H-bearing mmCIF distinction, separate producer
  identities and unproven internal active-scatterer population. Actual-byte trajectory custody replay
  is implemented. These engineering/documentation deliveries do not establish an external deck
  destination, general caller adoption, real study enrollment, or independent REFMAC admission.
- **Stage 3/4 and selected-policy prerequisites:** retained implementation and selected D/P and U/SAR
  decisions have landed; [Stage 4 readiness](ref/research/phenix_stage4_contracts_readiness_2026-11-28.md)
  explicitly identifies synthetic targets, schedules and seven plot families. Technical freezes remain
  false, provider selection null and actual outcomes empty. #1047/#1048 and held REFMAC admission remain
  live; a successful software gate or synthetic fixture is not comparative performance evidence.

- **#911 ProSMART Ramachandran-Z capability correction, X-ray refinement assessment, and T01–T17 tools guide:**
  PR [#916](https://github.com/CultureBotAI/protstruct_review/pull/916)
  ([`0320d1a2`](https://github.com/CultureBotAI/protstruct_review/commit/0320d1a2b95301076e59056d2ab390a5a844a305))
  closed [#911](https://github.com/CultureBotAI/protstruct_review/issues/911) and its 32 accepted
  review-finding issues ([#917](https://github.com/CultureBotAI/protstruct_review/issues/917)–[#922](https://github.com/CultureBotAI/protstruct_review/issues/922)
  and [#926](https://github.com/CultureBotAI/protstruct_review/issues/926)–[#951](https://github.com/CultureBotAI/protstruct_review/issues/951);
  `#923`–`#925` were rejected and closed as not planned).
  `REC_T05_rama_z_score_top_performing` and two historical assumptions (`ASSUM_prosmart_reference_dependent`,
  `ASSUM_prosmart_no_top8000_default`) described a ProSMART `T05_rama_z_score` capability that the
  primary source (`Nicholls2014`) and retained 1SAR correction (`EVAL_1sar_cdba2c07_2026-09-23_CORR_SCALAR_062` / `063`)
  do not establish: ProSMART is a reference-dependent Procrustes/hinge structural-comparison and
  external-restraint tool (`T02`), whereas Ramachandran Z-score validation is performed by Tortoize
  (`T05_rama_z_score`, `Sobolev2020`). Append-only dated entries
  (`REC_T05_rama_z_score_top_performing_2026_10_18_capability_correction`,
  `ASSUM_prosmart_reference_dependent_2026_10_18`, and `ASSUM_prosmart_no_top8000_default_2026_10_18`,
  effective `2026-10-18T00:00:00+00:00`) supersede those descriptions while preserving historical
  rows and frozen `EVAL_*`/`QDS_*` snapshots byte-identically
  ([#911](https://github.com/CultureBotAI/protstruct_review/issues/911),
  [#949](https://github.com/CultureBotAI/protstruct_review/issues/949); see the
  [audit note](ref/research/prosmart_rama_z_correction_2026-10-18.md) and
  [cutoff tests](scripts/test_prosmart_capability_recommendations.py)). The same PR delivered the
  byte-verified X-ray before/after refinement assessment workflow and `1SAR`/control-cohort case study
  ([`scripts/assess_refinement.py`](scripts/assess_refinement.py),
  [`ref/research/refinement_assessment_case_study_2026-10-18.md`](ref/research/refinement_assessment_case_study_2026-10-18.md),
  [#920](https://github.com/CultureBotAI/protstruct_review/issues/920),
  [#951](https://github.com/CultureBotAI/protstruct_review/issues/951)) and the question-based
  `T01`–`T17` tools-and-measurements guide
  ([`ref/tools_and_measurements_guide.md`](ref/tools_and_measurements_guide.md),
  [#921](https://github.com/CultureBotAI/protstruct_review/issues/921),
  [#950](https://github.com/CultureBotAI/protstruct_review/issues/950);
  [review audit trail](ref/research/pr916_review_audit_trail_2026-10-18.md)).
- **#907–#910 and #913 scientific quality-reporting guide correction:** PR #912 (`922fae2`) corrected
  [`quality_reporting.md`](ref/quality_reporting.md) and directly repeated skill, oracle, schema, and
  generated-model descriptions ([dated audit](ref/research/quality_reporting_review_2026-10-17.md)).
  It distinguishes measurement agreement, final-model quality, and benefit over the actual starting
  model; corrects the pLDDT conversion (#907), unsupported universal verdicts (#908), tool-independence
  claims and retained 1SAR coverage (#909), schema/emitter instructions (#910), and residual
  summary-routing / T07 vs T17 ensemble instructions (#913). These documentation and contract-alignment
  fixes required no scientific rerun and left runtime behavior, adopted thresholds, and frozen
  `EVAL_*`/`QDS_*` snapshots unchanged.
- **Project goals and backlog updates:** PR #905 (`d06475e`) delivered the two goals in
  `CLAUDE.md`, `.claude/skills/reconcile-next-tasks/SKILL.md`, and the preceding complete issue
  reconciliation. Use that existing skill to update this file; no duplicate update skill is needed.
  The same PR resolved #906 by suppressing automatic maintenance during disposable Git-fixture
  construction and adding a Trace2 regression; this is a test-fixture fix, not scientific evidence.
- **#762 workflow safeguards:** PR #820 (`849535c`) delivered the locked Python 3.12
  benchmark-extra gate, complete-queue checks, read-only review and reviewed-head
  CI/closure safeguards.
- **#777 cache integrity / #816 version identity:** PR #818 (`15edb68`) and runtime follow-up
  PR #823 (`fbacb66`) delivered content/build-bound caches and isolation from inherited PHENIX version
  overrides. Cross-version science and the installation-access blocker remain #760.
- **#785 Gemmi capability correction:** PR #832 (`f6e8722`) delivered the catalog
  and dated successor recommendations with scoped capability claims.
- **#798 version policy / #809 flips:** PR #835 (`fec9334`) pins both clashscore
  rows to benchmarked versions and suspends the unsupported T14 flip grading rule.
  Correctly attributed historical flip numbers remain informational.
- **#764 and #786 scientific policy:** PR #837 (`5ef268c`) keeps missing deposited
  R-free unevaluable, rejects unexplained usable-input observation loss, and adopts
  ≥0.99 only for the benchmarked PHENIX 2.0-5936/wwPDB shared-residue comparison
  with insertion-code keys. It does not authorize standalone MolProbity grading.
- **#799 engineering and failure handoff:** PR #811 (`df011cc`) delivered dictionary-loading/error
  checks; PRs #849 (`2626fc8`), #866 (`9f25a7b`), #867 (`c2d9e08`), and #875 (`f6f8b39`) delivered
  the standalone evidence driver, flip recount admission, owned-process cleanup, component inventories,
  and retained stopped canary. These are execution/provenance deliveries; #799 remains scientifically
  incomplete and #876 blocks any restart.
- **#767 T13 operational acceptance:** PR #831 retains the installed-CCP4
  invocation, real logs, output hashes and independent replay checks for one
  merged-input canary. This does not validate unmerged-data handling, supply a
  paired xtriage comparison, or establish a model-quality verdict. Its stopped
  T15 rerun remains separately tracked above.
- **#829 T15 failure retention / #874 native-state admission:** PR #871 (`79858e2`) retained the
  rejected 1BNI pair and diagnostic; PR #877 (`6dc9b94`) rejects unavailable/unknown Biotite states
  instead of fabricating coil. Both issues are closed. Neither completes or recalibrates #765.
- **#766 descriptive evidence ledger:** PR #842 (`246eb8c`) delivered
  `ref/threshold_evidence_status.yaml`, its generated summaries and guard. It separates scoped policy
  and evidence states in registry §3/§4; it does not independently validate thresholds or authorize grading.
- **Storage inventory and retention review:** PR #878 (`8aef21c`) delivered
  `scripts/inventory_storage.py` and `.claude/skills/review-data-retention/SKILL.md`. This is a bounded
  inventory/review capability, not completed cleanup or permission to remove scientific evidence.
- **Earlier reconciliation:** PR #768 fixed wording issues #769–#773 and #778–#780.

### Recommended next directions

**Active owner-approved roadmap (2026-12-08).** This supersedes the assessment-only stop and the
older proposed ordering. Use both [project goals](CLAUDE.md#project-goals): assess actual refinement
results and explain what the tools/measurements establish. Implementation approval is in hand;
merges remain separate decisions for each reviewed PR.

1. **Deliver the current presentation and local export (#1925).** Present the retained 1SAR case,
   2VXN and control/geometry distributions in a dated package with sources, claim table, the R4
   hydrogen disclosure, and the new START-only native population evidence. The default is a
   30–40 minute research methods review for structural-biology and agent-workflow researchers.
   Preserve the November scientific pins and old decks. Acceptance requires an inspected PDF/PNG
   export, with Terms and experiment/reading definitions, accurate populations/denominators, explicit
   synthetic/unadmitted limits, and no superiority claim. The distinct 1NAR request remains an open
   question; it does not block an explicitly labeled 1SAR presentation.
2. **Make the checkout useful on first use (#1926), in parallel.** Document retained report generation
   and offline T05 control/START replay, supply a complete informational current-contract EVAL→QDS
   example, and add a bounded own-input manifest/interface. A clean Python 3.12 benchmark+slides
   environment with native binaries unavailable must follow the guide verbatim and persist nonempty,
   truthful fields/dates/source identities. Include coherent wrong-subject/context refusal and
   supported-coordinate positives/refusals. This is a bounded resource, not a universal scorer.
3. **Integrate retained PHENIX jobs after the resource API is frozen (#1927).** Deliver a versioned
   artifact-to-report adapter and transport-independent read-only interface, then the appropriate
   CLI/MCP adapter against independently pinned external documentation. Separate current conversational
   `phenix.agent`/MCP, plan-driven `phenix.ai_agent`, and the frozen installed U12 witness. Record
   program claims, independent observations, unavailable evidence, and failures separately. A profile
   or adapter does not prove mandatory runtime enforcement or scientific benefit.
4. **Prepare a parallel result-free qualification packet (#1047/#1048; local input leaf #1931).** Bind already selected
   implementable policy clauses, enumerate finite live scientific choices, and state development-tier,
   input/tool prerequisites and Gate A versus staged Gate B. Do not fabricate real-freeze authority.
   Keep the REFMAC F3/Attempt-05 hold and all false/null/empty readiness fields. Real enrollment,
   provider calls, canaries and campaigns require their own applicable prerequisites and authorization.

Each implementation PR needs focused checks, a separate adversarial source/output review with finding
accounting and in-scope fixes, the required locked Python 3.12 benchmark+slides gate on the frozen
candidate, and green Linux/macOS CI on the reviewed head. Continue independent approved work while
another PR waits for its merge decision. No new native refinement campaign, paid/provider call,
held-out download/enrollment, vendor edit, external publication, or scientific-state promotion is
included. #1014 and #1763 are conditional prerequisites only for their affected routes; #1157 is a
bounded later REFMAC regression task. Optional #790 causality and #765 calibration do not delay the
scoped presentation/resource.

**Historical direction closeout (2026-11-05).** The following delivery account preserves the prior
roadmap and its linked issue history. Its completed items are not pending work; the cryo-EM extension
remains **proposed / no issue** as listed under open questions below.

Use the two [project goals](CLAUDE.md#project-goals) together: assess refinement results and explain
the landscape of tools and measurements. The scientific-guide correction (PR #912, `922fae2`), the
ProSMART Ramachandran-Z capability correction (#911/#949), the X-ray before/after refinement assessment
(#920/#951), and the question-based `T01`–`T17` tools guide (#921/#950) are now delivered on `main`
(PR [#916](https://github.com/CultureBotAI/protstruct_review/pull/916),
[`0320d1a2`](https://github.com/CultureBotAI/protstruct_review/commit/0320d1a2b95301076e59056d2ab390a5a844a305))
and recorded above; only the cryo-EM real-space extension under direction 2 remains
**proposed / no issue** on GitHub and does not schedule benchmark campaigns:

1. **ProSMART Ramachandran-Z recommendation audit** (delivered on `main` in PR
   [#916](https://github.com/CultureBotAI/protstruct_review/pull/916),
   [`0320d1a2`](https://github.com/CultureBotAI/protstruct_review/commit/0320d1a2b95301076e59056d2ab390a5a844a305);
   closed [#911](https://github.com/CultureBotAI/protstruct_review/issues/911) and
   [#949](https://github.com/CultureBotAI/protstruct_review/issues/949)). Verified the exact
   documented producer and output identity (`Nicholls2014`, `Sobolev2020`), and superseded unsupported
   registry descriptions through append-only dated recommendations and assumptions
   (`REC_T05_rama_z_score_top_performing_2026_10_18_capability_correction`,
   `ASSUM_prosmart_reference_dependent_2026_10_18`, `ASSUM_prosmart_no_top8000_default_2026_10_18`)
   without mutating historical rows or frozen `EVAL_*`/`QDS_*` snapshots, alongside the
   [oracle-table clarification](ref/oracle_tools.md),
   [audit note](ref/research/prosmart_rama_z_correction_2026-10-18.md), and
   [hermetic cutoff tests](scripts/test_prosmart_capability_recommendations.py).
2. **Reusable before/after refinement assessment** (X-ray workflow delivered on `main` in PR
   [#916](https://github.com/CultureBotAI/protstruct_review/pull/916),
   [`0320d1a2`](https://github.com/CultureBotAI/protstruct_review/commit/0320d1a2b95301076e59056d2ab390a5a844a305),
   closing [#918](https://github.com/CultureBotAI/protstruct_review/issues/918)–[#920](https://github.com/CultureBotAI/protstruct_review/issues/920),
   [#922](https://github.com/CultureBotAI/protstruct_review/issues/922),
   [#932](https://github.com/CultureBotAI/protstruct_review/issues/932)–[#936](https://github.com/CultureBotAI/protstruct_review/issues/936),
   [#945](https://github.com/CultureBotAI/protstruct_review/issues/945),
   [#948](https://github.com/CultureBotAI/protstruct_review/issues/948), and
   [#951](https://github.com/CultureBotAI/protstruct_review/issues/951); cryo-EM extension remains
   **proposed / no issue**). Assesses the available retained `1SAR` measurements and the 5 retained
   22-structure sub-Å X-ray control cohorts across experimental-fit, geometry, structural-change, and
   important-site evidence, verifying `1SAR` retained archive/model/MTZ input bytes and binding the three
   retained control JSON summary sources by exact byte digest while preserving historical provenance,
   effective-reflection/free-flag selection, missing-raw-log, and independent-coverage limits. **Delivered on
   `main`:** [`scripts/assess_refinement.py`](scripts/assess_refinement.py),
   [`ref/research/data/refinement_assessment_1sar_and_controls_2026-10-18.json`](ref/research/data/refinement_assessment_1sar_and_controls_2026-10-18.json),
   [`ref/research/refinement_assessment_case_study_2026-10-18.md`](ref/research/refinement_assessment_case_study_2026-10-18.md),
   and [`scripts/test_assess_refinement.py`](scripts/test_assess_refinement.py) separately evaluate
   measurement agreement, final-model quality, and benefit over the actual input across `1SAR` (round-4
   packaged vs round-7 missing-artifact boundary) and the 5 22-structure control cohorts (`unchanged_null`,
   `damaged_sa`, `damaged_dynamics`, `recovered_unprotonated_solvent`, and
   `recovered_protonated_ordered_solvent`) while keeping `pass_criterion_bindings: []`
   informational. **Remaining proposed future work (no issue):** extend the reusable assessment harness
   to cryo-EM real-space refinement (`T04`/`T08`/`T12`).
3. **Question-based tools-and-measurements guide** (delivered on `main` in PR
   [#916](https://github.com/CultureBotAI/protstruct_review/pull/916),
   [`0320d1a2`](https://github.com/CultureBotAI/protstruct_review/commit/0320d1a2b95301076e59056d2ab390a5a844a305);
   closed [#921](https://github.com/CultureBotAI/protstruct_review/issues/921),
   [#927](https://github.com/CultureBotAI/protstruct_review/issues/927)–[#931](https://github.com/CultureBotAI/protstruct_review/issues/931),
   [#937](https://github.com/CultureBotAI/protstruct_review/issues/937)–[#944](https://github.com/CultureBotAI/protstruct_review/issues/944),
   [#946](https://github.com/CultureBotAI/protstruct_review/issues/946)–[#947](https://github.com/CultureBotAI/protstruct_review/issues/947),
   and [#950](https://github.com/CultureBotAI/protstruct_review/issues/950)). Reuses `ref/catalog.yaml`,
   `ref/tool_recommendations.yaml`, `ref/tool_assumptions.yaml`, and the scoped evidence ledger,
   organizing experimental fit, geometry, structural change, sites/interfaces, prediction confidence,
   and classification by the question each answers. **Delivered on `main`:**
   [`ref/tools_and_measurements_guide.md`](ref/tools_and_measurements_guide.md) (cross-linked from
   [`ref/README.md`](ref/README.md), [`ref/oracle_tools.md`](ref/oracle_tools.md), and
   [`ref/quality_reporting.md`](ref/quality_reporting.md), with hermetic regression suite
   [`scripts/test_tools_and_measurements_guide.py`](scripts/test_tools_and_measurements_guide.py))
   covers all 17 catalog tasks (`T01`–`T17`) across the six scientific question categories and four
   epistemic layers (documented capability, runnable local integration, retained independent evidence,
   and calibrated interpretation vs informational reporting).

The earlier conditional benchmark recommendation remains: prioritize #876's diagnostic **design**
and #765's input-population design when their measurements are needed. Resolve #872/#873 before scheduling optional #790; retain
#760 as access-blocked. These benchmark dependencies are independent of the delivered X-ray assessment
and tools guide and of the optional cryo-EM assessment extension.
Apply the existing [stopping criteria](ref/research/stopping_criteria.md) when choosing another
benchmark or assurance pass; a further audit is a deliberate scoped investment, not the default task.

### Open questions and optional work (no issue)

- **The distinct requested 1NAR example.** The retained current deck/case study concern **1SAR**
  (ribonuclease Sa). **1NAR** (narbonin) is a different entry and remains an unresolved owner identifier
  question. The bounded ignored-inclusive search in the complete assessment found no pre-existing
  1NAR case in the inspected source/evidence/deck material; it did not establish global absence.
  A deliberate 1NAR request needs its actual start/final coordinates, experimental inputs and retained
  assessment. Keep this visible without relabeling 1SAR or blocking the approved 1SAR methods deck.
- **44-row/41-accession calibration independence audit.** The complete assessment identifies this
  remaining untracked evidence question. Before using pooled calibration rows as independent samples,
  reconcile repeated accessions, source provenance and the intended sampling/analysis unit. This is
  an evidence/design task, not permission to rerun, regrade, or revise a threshold.
- **Cryo-EM real-space assessment extension (T04/T08/T12).** Still proposed and untracked, distinct
  from the delivered retained X-ray workflow and approved bounded own-input resource. Define the
  map/half-map, masking, reference-frame and measurement subset before claiming supported own-input
  cryo-EM assessment. No new map downloads or native runs are scheduled here.
- **Is an R-free cross-tool offset band wanted?** Undecided as of 2026-09-26. #576 and #669 closed with
  only the scoping half done: the §3 agreement row governs directly summed R-work, while R-free offsets
  and `gemmi_rfactor.py`'s bin-rescaled estimator stay informational "pending matched benchmarks", so T03
  has no gradeable same-model cross-tool R-free offset band. (Rule 1's ±0.02 comparison against the
  deposited value and a REFMAC5 re-refinement is a separate, graded check.) If wanted, it is a preregistered PHENIX benchmark on the
  r_offset set; if not, record it as intentional scope.
- **Broader partial-record ledger coverage** — #293 deferred the original design question, but PR #842
  has since delivered the machine-readable §3/§4 descriptive ledger and generated summary above.
  Reuse that source. Decide whether coverage outside those registry sections is needed for a concrete
  assessment; any broader ledger remains an optional design task, not a missing implementation of the
  existing scoped inventory.
- **A same-subject 1SAR reassessment** — optional and partly blocked. Two different gaps: a same-model
  rerun with retained raw output would close the missing raw-output gap (M_001–M_003) but stays
  cctbx-only and informational, so it closes **no** waiver. Closing the 11 cctbx-only waivers needs
  retained **independent** outputs, per the sheet's `cross_tool_waivers`: a non-cctbx starting-to-packaged
  R-free delta with matched reflections, free flags and estimator (WAIVER_001); standalone MolProbity
  classifiers and composite on the packaged model (002–006); an independent completeness calculation on the
  pinned MTZ (008); and CCP4 EDSTATS RSZD/RSZO plus a matched limiting-radius RSCC comparison for the three
  ligand sites (009–011). No retained independent implementation of the Holton energy ratio exists, so
  nothing currently closes WAIVER_007. Adjudicating the reported round-7 model needs coordinates that were never retained (see
  [Not actionable](#not-actionable-in-this-repo-listed-so-the-gaps-are-explained-not-recommended)).
  **2026-12-08 qualification:** the new START T05 diagnostic (#1006/PR #1923) and R4 hydrogen/custody
  deliveries (#1104/#1478/PR #1878) advance their named evidence scopes; they do not supply the missing
  independent endpoint measurements or close these waivers. The methods presentation can report
  those limits now. A complete measured START/R4/R5/R6 trajectory remains a separate choice, and
  the held REFMAC channel remains governed by #1102/#1109–#1112.
- **T10 ligand assessment** — no registered ligand-specific pose criterion (pose RMSD stays informational,
  #723), and no script runs EDSTATS although the CCP4 install ships it and the catalog registers it for
  T05/T06/T10. Low priority unless T10 becomes a regression target.

### History: round 21 closed both remaining items

The **L-test** was re-measured rather than retired. Round 18 had proposed dropping its unverifiable
figures; round 19 spotted that the inputs were already committed, and round 21 ran it: Wilson B's
committed 24-dataset set regenerates L-test inputs, giving a measurement anyone can reproduce from a
clean checkout. It returns the historical figures — median |Δ| 0.0065 vs 0.006, 22/24 vs 25/27
inside ±0.02, max 0.047 vs 0.047, twin call unanimous both times — but that is **reproducibility, not
corroboration**: the 24 is almost certainly a *subset* of the 27, so the same structures went through
the same deterministic programs. Both breaching datasets were already named in the old trail, which
turns out to be structural rather than lucky — a worst-N table contains every breach whenever
breaches ≤ N. The original 27 remain unreconstructable; what changed is that anyone can now
regenerate the numbers the row quotes.

The **EM benchmark** now appends each entry's result as it completes, on all five exit paths. The
last all-or-nothing step in the pipeline is gone — a crash nine hours into a batch no longer takes
the completed entries with it. Tested by simulating a crash at entry 3 of 5.

### Tolerance-series status

**The two bounded measurement projects that dominated this section since round 22 are now done.** What
was "state as of round 27" — a menu of three candidates — has resolved into rounds 40–42:

- **Crossing-quality hypothesis (#224)** — **answered by round 40's determinacy redesign.** The ratio
  screen was 2-point leverage (Spearman ρ with |excursion| collapses to **+0.049** without the two
  extremes); a perturbation-recross *determinacy* measure predicts the excursion robustly (ρ **+0.792**
  extremes-removed, LOO 0.75–0.85) and independent of fit (partial **+0.773**). Resolved on 19 existing
  labels — no 50 GB screen. **#224 closed**, #234/#258 superseded, the §4 caveat re-based.
- **Fresh low-resolution X-ray measurement (#225)** — **done across rounds 37/38/41/42.** Rounds
  37/38/41 built **44 fresh named entries**; round 42 (#269) re-based the §4 `d_min ≥ 2.5 Å` X-ray band
  widths off their lost maxima onto **coverage bounds** over those 44 (Cα **0.35 → 0.25 Å**; favored kept
  at −6 pp, re-justified as ~98 % coverage), resolving the "most expensive partial record." **#225/#269
  closed.**

**The tail of the Codex conceptual-review action plan** (reconciled 2026-09-26;
[`ref/research/codex_review_action_plan.md`](ref/research/codex_review_action_plan.md)): **P1**
shipped (#271); **P2** done (#272); **P3b** done through round 48 (every resolvable partial record
resolved at the time — see the T15 requalification above); **P3c** done (#291 — the round-42 lognormal
is guarded, not assumed); **P4 done** — [#292](https://github.com/CultureBotAI/protstruct_review/issues/292)
(stopping/consolidation criteria, `ref/research/stopping_criteria.md`, closed 2026-08-26) and
[#293](https://github.com/CultureBotAI/protstruct_review/issues/293) (gate consolidation, PRs #454, #511,
#524 and #532, closed 2026-08-30). **Only P3a remains**, blocked on a second PHENIX build
([#760](https://github.com/CultureBotAI/protstruct_review/issues/760), in the ledger above). A **second, code-level Codex review
(2026-08-12) was fully remediated** in the negative-control track above (PRs #313–#332), including
two invariants the whole repo now enforces: the trust model as a gate (validate 3c) and
negative-control record reconciliation (3b).

**2026-10-15 scope note:** the dated action-plan completion above does not settle the subsequently
requalified T15 calibration or T14 independent flip-grading evidence. Their current limits and
related #765/#799 work remain in [Open](#open).

The one **unbounded** option that persists from the old menu: **another `scripts/` audit pass with a
new lens** — it has found defects every time (12, then 2, then 5), the lens must differ each pass, and
there is no defined endpoint. Cheap per pass, unbounded in total; picking it is a deliberate choice to
spend a round on assurance rather than on measurement.

#### [x] Crossing-quality hypothesis — answered (round 40, #224)

Rounds 23–36 priced and screened this at the 1.074 fence and could not power it (0–1 candidate per
batch, ~50 GB for three). Round 40 stopped screening for the rare event and **measured the mechanism
directly** instead: crossing determinacy (perturbation-recross) predicts the excursion where the ratio
was 2-point leverage, so the §4 caveat is re-based and #224 is closed without the expensive screen. The
detail lives in `ref/research/tolerance_benchmark_round40.md` and the memo #258.

### Standing risk, not tasks

Current policy/evidence states are in the [generated inventory above](#where-the-tolerance-work-stands)
and `ref/threshold_evidence_status.yaml`. The following round-by-round account is historical, not
an independent-calibration certificate.

- **The historical inventory reported two `⚠ partial record` rows, both RETAIN** (rounds 42/44 resolved the ΔRMSD and
  geometry rows; rounds 45–46 resolved both vs-deposited geometry-% rows, #284; rounds 47–48 resolved the
  H-placement flip-set row, #287). The two that remain — #2 L-test and #6 EM map-model — are RETAIN
  (honest disclosed limits, not resolvable by re-measurement). That inventory is not current grading
  authority: #613 requalified T15 (#765/#766), and #809 suspends flip grading because the retained
  producer pair does not establish the claimed independent benchmark. Round 21
  showed one route
  out (re-measure on a committed subset) and round 22 showed its limit: **it works only when the lost
  members were unremarkable.** For the flip-set row it is established *not* to work — the five missing
  models are the zero-disagreement ones, so a 12-model re-run would report a higher rate than the
  published 7.5 % purely because the denominator shrank. Round 42 showed a *third* route for a band
  width: retire the lost maximum as the wrong estimator and re-base on a coverage bound over named data.
  Round 45 showed a *fourth* outcome: re-measuring can resolve the **record** (name the set, commit
  per-entry values) yet surface that the **band itself** fails on named data — the rotamer ±0.5 pp check
  is denominator-sensitive under altlocs. Round 46 then showed the *fifth*: when the raw band is the
  wrong instrument, **change what the check measures** — per-shared-residue classification agreement is
  robust to the denominator and resolved #4 (#284 closed). Round 47 hit that same shape on #5: the
  flip-set re-measure committed the record but the **raw** ≤ 10 % band breached at 10.95 % — 82 % of it
  one builder's own uncertain (X) calls, genuine confident-conflict only 1.80 % — so round 48 switched
  the check to the confident-conflict rate (#287), resolving #5. The two remaining marks, #2 L-test and
  #6 EM map-model, are RETAIN. The former resolved-all claim is superseded by T15's denominator gap
  (#765/#766) and the T14 producer-attribution/grading correction (#809).
  Ask what the lost members contributed before trying to re-measure.
- **The §4 X-ray band widths no longer rest on lost entries** (was a standing risk through round 41).
  Round 42 re-based both `d_min ≥ 2.5 Å` widths onto coverage bounds over the 44 fresh named entries
  (rounds 37/38/41), so the widths are now fully-backed, re-runnable figures. The two lost maxima
  (0.285 Å, 5.26 pp) are retired as the wrong target, not mourned as lost data.
- **The audit of `scripts/` is a lower bound, not a total.** Round 25 found 12 defects in the first
  systematic pass; round 26 found 2 more with a *different lens*, and a sixth pass — enumerating each
  guard's input space rather than reading — found 5 more in code the earlier passes had just
  reviewed. Reading finds the defect you can imagine. Nothing establishes where the bottom is, and
  the same argument applies to every further pass.
- **Two of round 26's guards are heuristics with stated residual risk.** `check_round_figures.py`
  decides "is this markdown a quotation" by inspecting a match's immediate context; it handles every
  construct these documents currently use and may be wrong on one nobody has written yet. And its
  findings record is a *snapshot* — any round that files an issue after refreshing it goes stale, as
  round 26 did three times. Both are recorded in that round's scope limits rather than implied closed.
- **`d_FSC_model` still rests on one verified extreme.** 10BU is an outlier by every criterion tried — **3.24×
  the next-largest degradation**, which needs no distributional assumption, and above the 1.5 × IQR
  fence under all three quartile conventions (3.017 / 2.370 / 1.724, on n = 8). It also reproduces
  byte-identically. Round 40 answered whether it is explicable: the excursion is **real model
  movement, not estimator jitter** (a controlled perturbation moves the crossing 2–2900× less than
  refinement did), and crossing determinacy predicts excursion magnitude — so 10BU's outlier status is
  genuine, and the band stays where it is.
- **Contract-4 assurance is pinned to one emitter hash.** Every internal review round and the first three
  external passes on #754 found new defects (#732–#759) before the fourth approved
  `scripts/qds_emit_contract_v4.py` at `5bcf2cb6`. That approval does not cover later edits to the emitter
  or to `scripts/qds_correction_projection.py`, which it imports; treat any change to either as needing a
  fresh adversarial review.
- **Some September guards are lexical.** The density-guidance drift guard (#726) catches the exact retired
  RSCC/RSR, water and ligand-pose wording, not paraphrases of it. Model subjects are path labels
  (`artifact:<run>#data/1sar_final.pdb`) that the gates check for consistency across rows; only T13
  datasets are bound to a content digest (`mtz:sha256:…`). So "the measured model is the claimed model" —
  the question the 1SAR packaging error raised — rests on the skill and the records, not on a gate that
  hashes coordinates. Review for both by reading.

**2026-12-08 qualification of the September guard account:** PR #1878's actual-byte per-trajectory
custody replay and PR #1923's source/model/native-capture pins now provide additional bounded evidence.
The paragraph above preserves the earlier guards' scope; it is not a claim that no coordinate-byte
checks exist today. These new routes still do not imply universal caller adoption or retroactively
repair missing raw provenance in historical measurements.

## Not actionable in this repo (listed so the gaps are explained, not recommended)

- **ctruncate Wilson-plot fit range** (residual confound from #19): the fit ranges were not matched
  because ctruncate does not report the range it used, so the measured 13.7 % is an upper bound on
  estimator divergence. Needs a ctruncate that reports or accepts an explicit range. *Partial local
  probe:* re-run `phenix.xtriage` with a restricted low-resolution cutoff to bound how much of the
  gap is range choice — worth doing only if the Wilson-B tolerance becomes load-bearing.
- **L-test matched resolution range**: the same shape, and confirmed unachievable — ctruncate
  restricts the L-test by a median 0.46 Å and its usage line exposes no resolution flag. Recorded as
  a caveat on the tolerance rather than a gate.
- **Fragment guard is `SSBOND`-only** (from #25): a cleaved molecule held together by something other
  than a disulfide, or an entry omitting `SSBOND` records, would not be caught. Extending it needs
  RCSB entity annotations rather than the coordinate file alone.
- **T16 BSA covers protein–protein only**: nucleic-acid and protein–ligand interfaces are out of
  scope for the tolerance as written (protein-only atom selection).
- **T17 independent NMR oracle**: no local wwPDB NMR validation / PROCHECK-NMR / RPF install;
  deposited validation reports are fetched per entry. A deliberate gap in `ref/oracle_tools.md`.
- **ChimeraX (T01, T08), MoRDa (T09), STRIDE (T15)**: recorded deliberate gaps; install only if those
  tasks become regression targets. **STRIDE is worth more now than before**: it is a third SS
  assigner, and round 4 could not tell whether DSSP or P-SEA is the outlier when they disagree.
- **The reported 1SAR round-7 model is not retained.** The co-scientist archive holds the round-4 output
  as `data/1sar_final.pdb`; the round-7 coordinates and their R-factors exist only in the agent's log, so
  the report's final model cannot be adjudicated here. Recovery needs the upstream artefact store.
- **The OpenScientist harness prompt mislabels 1SAR** as staphylococcal nuclease and primes a Ca²⁺ site
  (archive `claude_iterations.log`). The fix belongs to the external harness; do not reuse this artefact as
  a benchmark until it is fixed there.
- **1SAR T03 against its deposition**: the 1990 entry has no free R (`FREE R VALUE : NULL`), and no
  unmerged intensities were retained, so the deposition-relative T03 clause and the aimless merging
  diagnostics cannot be evaluated from retained data (#764 covers the rubric's general definition).
- **PHENIX 2.0-5936's `phenix.structure_comparison` is GUI/project-bound**: a headless run exits 1 with no
  report, so the PHENIX side of T02 cannot be automated and unattended runs record it as unmeasured
  (`ref/driving_example_T02.md`).

## Other tracked work

- **GitHub #2** *(closed — informational)*: driving examples complete (17/17).
- **GitHub #3** *(closed — historical implementation milestone)*: T15/T16/T17 wrappers delivered.
  Current T15 population/calibration limits and stopped execution are tracked under #765 in [Open](#open);
  the historical milestone does not settle them.
- **GitHub #18, #19** *(closed 2026-07-25, PR #24)*: the two provisional tolerances.
- **GitHub #25, #26, #27** *(closed 2026-07-25, PR #24)*: intramolecular fragment pairs counted as
  interfaces, cache written into the working tree, multi-block sf-cifs.
- **GitHub #29, #30, #31** *(closed 2026-07-26, PR #28)*: two-block `model_vs_data` logs and outlier
  asymmetry, the near-identical-pairs weakness in the CA RMSD floor, dead code.
- **GitHub #33, #34, #35** *(closed 2026-07-26, PR #32)*: subset-dependent library share,
  unknown-vs-mismatched L-test ranges, and the het-dictionary difference that exposed a wrong
  H-count tolerance.
- **GitHub #37, #38** *(closed 2026-07-26, PR #36)*: the Ramachandran 0.00-vs-0.00 evidence base, and
  the SS-agreement metric being degenerate at the bad end.
- **GitHub #57** *(closed 2026-07-28, PR #56)*: a self-review finding — the round-13 write-up claimed
  a "fifth consecutive round" of thinnest-band failures when the record is 3 breaks in 4 widenings,
  round 12 having held. Logged because the correction changed a stated rule of thumb, not just a
  number: the heuristic is 3 for 4, and its one miss was a band of the wrong *shape* rather than the
  wrong size — a failure mode headroom does not track.
- **GitHub #59** *(closed 2026-07-28, PR #58)*: the round-11 "below 1.2× headroom, treat as already
  broken" rule, back-tested and found not to hold — breaks at 1.15×, 1.44× and 1.55× while the one
  band that survived two rounds of set growth sat at 1.26×. Logged because it retired a *lesson*, not
  a tolerance: the rule was generalised from one observation and never re-tested.
- **GitHub #61** *(closed 2026-07-28, PR #60)*: degradation frequency and magnitude conflated, which
  had inverted a widening recommendation. Degradation is more frequent below 3.0 Å (4/8 vs 5/14) but
  3–7× larger above it; only magnitude re-fits a band. Round 15 then confirmed the corrected version.
- **GitHub #63** *(closed 2026-07-29, PR #62)*: "14 CC_mask degradations" stated as a count when it is
  a lower bound (14–19) — round 13 published only its branch minimum. Logged because the degradation
  count is now the headline evidence measure, so an unverifiable figure there is not an improvement on
  an inflated one.
- **Rounds 17–18 self-corrections** *(no issue raised; recorded in the round trails and PR #69)*.
  Three, all of the same family as #57/#59/#61/#63 — a published figure that did not survive being
  checked:
  - **`d_FSC_model`'s worst degradation is +4.786 %, not +4.787 %.** The old value came from
    recomputing the ratio out of intermediates already rounded to 4 dp during round 16's backfill.
    Logged because it is *the* number setting the thinnest band in the file, and it was not the
    number the pipeline produces. Headroom 1.0445× → 1.0448×; no verdict changed.
  - **Round 17's DockQ "partial record" mark was wrong**, and round 18 withdrew it. The audit
    inferred unpublished mappings from a `limit=8` in the code; re-running showed the cap was never
    reached. Logged because it retired an *audit finding* rather than a tolerance — the first time
    this series over-reported a gap rather than under-reporting one.
  - **Round 17's row-count correction was itself a miscount.** It reported "20 rows, not 21" and
    blamed the shared map-model row; §3+§4 really do hold 21 rows, and the exception is the
    `[literature]` absolute-floors row. Reconciled in round 18: **21 rows, 20 `[benchmark]`, 21
    benchmarked tolerances.** Logged because the wrong explanation had already propagated into four
    files before it was caught.
