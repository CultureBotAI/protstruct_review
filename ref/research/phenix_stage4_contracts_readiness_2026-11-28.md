# PHENIX Stage 4 result-free contracts and readiness

## Status and scope

Stage 4 supplies executable statistical contracts, seven synthetic figure
families, and a replayable manifest joining the retained Stage 1–3 inputs. It
does not freeze a real study, enroll held-out targets, select a provider, or
authorize execution. Its generated examples are owned synthetic fixtures, not
measurements of refinement performance.

The governing selections remain in
[the Stage 1 decision record](phenix_step1_user_selections_2026-11-15.md).
[Stage 2](phenix_stage2_profiles_guards_2026-11-16.md) and
[Stage 3](phenix_stage3_contracts_readiness_2026-11-17.md) retain their own
contracts and unresolved boundaries. The implementation is in
[the statistics module](../../scripts/phenix_stage4_stats.py),
[the plots module](../../scripts/phenix_stage4_plots.py),
[the manifest module](../../scripts/phenix_stage4_manifest.py), and
[the bundle builder](../../scripts/build_phenix_stage4_bundle.py).

The [bundle manifest](data/phenix_stage4_2026-11-28/bundle_manifest.json) and
[freeze refusal](data/phenix_stage4_2026-11-28/freeze_refusal.json) retain
selected_identifier: null and false development_frozen, held_out_enrolled,
frozen_result_free, execution_authorized and outcomes_included states.
Actual outcomes remain empty. The separate repository
[structural criteria](../structural_criteria.yaml) retain
pass_criterion_bindings: []. None of the synthetic records supplies an
alternative authorization route.

## What the retained fixture counts mean

The manifest's retained_counts field is the source for the following accounting.
These are joined fixture records, not evidence that real targets or humans have
been enrolled. Matching the planned target count does not establish enrollment
approval, completeness of scientific coverage, or permission to run an arm.

| Retained synthetic accounting | Count | Manifest field |
|---|---:|---|
| Targets | 48, with 12 in each tier | targets; tier_counts |
| Comparative schedule entries | 324 | comparative_entries |
| Computational schedule entries | 240 | computational_entries |
| Pending human sessions | 84 | pending_human_sessions |
| Holo or metal targets | 20, with 5 in each tier | holo_or_metal_targets; holo_or_metal_by_tier |
| Materialized / unmaterialized holo or metal targets | 6 / 14 | materialized_holo_or_metal_targets; unmaterialized_holo_or_metal_targets |
| Materialized / unmaterialized apo targets | 1 / 27 | materialized_apo_targets; unmaterialized_apo_targets |
| Targets with materialized U11 records | 7 | u11_materialized_targets |
| Targets with reciprocal-space source records | 5 | reciprocal_targets |

[retained_joins.json](data/phenix_stage4_2026-11-28/retained_joins.json)
preserves the admitted source carriers and their joins. In particular,
unmaterialized site records and pending human sessions must not be represented
as completed evaluations. Stage 2 boundary schedules, source-pool records,
cohort receipts, human allocations and reciprocal contracts remain separately
identified rather than being replaced by the aggregate table.

## Statistical contracts and remaining choices

The statistics module's stats_contract() and UNRESOLVED_LIVE_STUDY_CONVENTIONS
describe the distinction between implemented synthetic numerical kernels and
unselected live-study conventions. The
[contract receipt](data/phenix_stage4_2026-11-28/contracts.json),
[panel and completion ledger](data/phenix_stage4_2026-11-28/panel_and_completion.json),
and [numerical receipts](data/phenix_stage4_2026-11-28/numerical_receipts.json)
must be read together.

Gate A uses the five computational arms while human sessions remain pending.
Gate B is staged separately over three arms per human session. A six-arm
ranking domain is a synthetic exercise, not permission to pool pending human
and computational results. Completion accounting retains the scheduled
denominator and the eight-code status vocabulary. Ordinal ranks are never
substituted for numerical changes in R-free.

The numerical contracts include:

- Hodges–Lehmann pseudomedians from upper-triangular Walsh averages, including
  the diagonal, for admitted numerical differences.
- Holm adjustment over explicitly declared complete families, with alpha 0.05
  and 0.025 represented separately.
- The declared synthetic Wilcoxon convention
  zsplit_exact_conditional_sign_dp_v1 and Friedman convention
  tie_corrected_chi_square_asymptotic_v1. These rank statistics do not become
  physical noninferiority or equivalence margins.
- A 10,000-resample, within-tier clustered BCa contract: target clusters for
  Gate A and target-by-refiner clusters for Gate B, with the declared
  within-tier acceleration and half-tie bias conventions. Missing any
  scheduled numerical contrast leaves the numerical estimate unavailable;
  there is no silent complete-case or ordinal replacement.
- The explicit synthetic natural_cubic_cardinal_basis_6knot_linear_tails_v1
  basis at 0.9, 1.5, 1.7, 2.8, 3.0 and 3.5 Å, with natural boundaries at
  0.9 and 3.5 Å and linear tails. The bundle's basis-only receipt has no fitted
  response. An owned projection example elsewhere in the public contract is
  not a selected live response model.

These numerical definitions are sourced to stats_contract(), its named
conventions and the corresponding fields in numerical_receipts.json. They do
not resolve the remaining multiplicity partition, missing-outcome estimand,
human overlap/repeat weighting, nontransitive near-tie grouping, live spline
response/boundary specification or T05 superiority-guardrail choices.
live_rank_test_calibration_selected remains false, and
all_numerical_inferential_kernels_implemented remains false. Explicit
complete-linkage versus single-linkage synthetic near-tie conventions and
synthetic repeat aggregation examples do not select a live policy.

## Figure families and retained lineage

Each family in
[plot_records.json](data/phenix_stage4_2026-11-28/plot_records.json)::families
retains its context, input, draw_spec and output_receipt. The builder calls
the public context, input, drawing and rendering contracts; an SVG alone is
not a source-admission receipt. Tool colours and non-colour marks are carried
by the shared plotting contracts. Every example is synthetic.

| Family and artifact | Recorded content and scope |
|---|---|
| D5b-1 — figures/d5b-1.svg | contrast_panels for separately identified arm contrasts |
| D5b-2 — figures/d5b-2.svg | clean_null_panel and perturbation_recovery_panel, kept separate |
| D5b-3 — figures/d5b-3.svg | crossed_factorial_tier_panels and separate one_factor_sensitivity_panels |
| D5b-4 — figures/d5b-4.svg | channel_comparison_panels with fixture_u11_coverage_accounting and retained_stage3_u11_reference_counts |
| P6-1 — figures/p6-1.svg | mechanism_window_counts, native_mechanism_annotations, overlapping_cutoff_positions_angstrom and spline_basis_binding |
| P6-2 — figures/p6-2.svg | metric_channel_panels, profile_endpoint_accounting and required_task_families |
| P6-3 — figures/p6-3.svg | separate crossed-factorial interaction/main-effect contrasts and sensitivity panels |

The original upstream inputs remain distinct from
[owned_panel_sources.json](data/phenix_stage4_2026-11-28/owned_panel_sources.json).
Repeated synthetic readouts are not independent measurements or native tool
evidence. The T16 renderer scenario has its own
[chain-A coordinate carrier](data/phenix_stage4_2026-11-28/owned_sources/t16-monomeric-chain-a.pdb),
selection recipe and hashes. Its monomeric fixture declaration does not
classify the parent cohort structure's biological assembly.

## Replay, source generation and output ownership

Every public build and verification invokes the Stage 2 and Stage 3 public
bundle verifiers once each, then works from one byte-verified snapshot.
[source_snapshot.json](data/phenix_stage4_2026-11-28/source_snapshot.json)
retains file_pins, upstream_file_pins, complete boundary schedules,
the development-exclusion manifest and executed_stage4_generation.
Original nested source pins are preserved. File SHA-256 values and internal
canonical-record digests have distinct fields and are not interchangeable.

The Stage 3 builder remains the first product import, before its declared
dependencies. Before that import, the Stage 4 builder captures its own source,
the manifest, statistics and plots sources, and `phenix_stage2_runtime.py`.
It compares its executing module code with compilation of its captured
source and installs the shared captured-source loader before Stage 3's first
transitive runtime import. The runtime and the three Stage 4 dependencies
therefore execute captured bytes without accepting timestamp bytecode caches.
Public build, write and verify entries reject changed source, preloaded
declared modules or aliases (including a normally imported older runtime whose
source was subsequently restored), changed origins and ordinary partial
reloads. The generation receipt includes all five source bindings, consistent
with the snapshot and manifest file pins. This bounded CPython contract is
not a hostile-interpreter sandbox and does not guarantee safety under
concurrent declared imports or source changes during bootstrap.

The complete expected output inventory is 16 artifacts plus the root
bundle_manifest.json: seven SVGs, one owned coordinate file and eight JSON
records. The manifest's artifacts collection, rather than this prose, binds
their exact bytes. Verification reconstructs the payloads and checks exact
file and directory inventories. Missing, extra, altered, symlinked and
nonregular entries are refused.

Before creating any output directories or writing any payload, the public
writer inventories every existing output leaf. Every enumeration, traversal
or stat error aborts that preflight; unreadable subdirectories cannot silently
hide existing entries. Regular files with a link count other than one are
rejected. The caller must exclusively own the destination namespace for the
whole operation. This preflight prevents an already shared inode from being
overwritten; it is not an atomic defense against another process replacing a
leaf between observation and writing. The owned permission-denial regression
checks unchanged earlier output and external sentinel bytes; where elevated
privileges bypass directory permissions, it explicitly substitutes only the
owned directory's enumeration error.

## Freeze refusal and execution boundary

The manifest module's FREEZE_BLOCKERS and freeze_refusal.json retain all of
the following blocker identifiers:

- selected_provider_snapshot_unselected
- development_not_frozen
- held_out_cohort_not_enrolled
- 1478_per_trajectory_packet_replay_unresolved
- live_statistical_synthesis_conventions_unselected
- tier_adp_tls_levels_unselected
- perturbation_execution_conventions_unselected
- reciprocal_bin_domain_declaration_unselected
- t16_stage2_readout_contract_unselected
- full_site_and_sequence_fold_coverage_unverified
- human_accounting_and_live_allocation_unapproved

The result-free builder unconditionally refuses a real freeze request.
Changing a caller-supplied boolean cannot satisfy the missing selections,
source evidence or authorization. In particular, issue 1478's per-trajectory
packet replay remains unresolved.

No held-out download, provider ping, paid call, trial, canary or native
scientific tool execution is part of this bundle. The retained Attempt 04
truth states and historical records remain unchanged. REFMAC F3 and Attempt
05 stay held until a real frozen_result_free Stage 4 lands on main and
separate execution approval is given; landing these synthetic contracts does
not meet that condition.

## Validation and acceptance evidence

The durable local check commands are:

    uv run --locked --extra benchmark -- bash scripts/validate.sh
    uv run --locked --extra benchmark --extra slides -- python scripts/test_slides_2026_11_06.py
    PROTSTRUCT_STAGE4_RENDER_REQUIRED=1 uv run --locked --extra benchmark --extra slides -- python scripts/test_phenix_stage4_plots.py
    PROTSTRUCT_STAGE4_RENDER_REQUIRED=1 uv run --locked --extra benchmark --extra slides -- python scripts/test_phenix_stage4_bundle.py

The required-render flag is local to the two Stage 4 render commands. It must
not leak into the benchmark-only hermetic gate, a workflow-wide environment
or a job-wide environment. The bundle tests distinguish owned guard/I/O
fixtures with an explicitly mocked payload builder from the real full
upstream and figure replay; the former cannot stand in for the latter.

This note is not a final validation receipt. Exact-head local QC,
preservation, independent review and Ubuntu/macOS CI evidence belong to the
reviewed PR. No provisional artifact hash or pre-correction test run in this
note substitutes for those checks.

### 2026-11-30 review findings and corrections

Fresh review of PR #1843 identified three production defects; correction
review then identified a separate regression-fixture error. The original
reproductions and failed-check evidence are retained in the review record.

- **#1844 — neighboring annotation overlap.** In
  [phenix_stage4_plots.py](../../scripts/phenix_stage4_plots.py),
  `_build_d5b3_figure()` allowed the S1 provenance text to overlap the S2
  axis label. Wrapping the complete source qualifiers, right-aligning at
  the unchanged data anchor and increasing annotation lane spacing address
  that collision. In
  [test_phenix_stage4_plots.py](../../scripts/test_phenix_stage4_plots.py),
  `test_14_d5b3_s1_annotation_neighbor_layout` checks neighboring text in
  native SVG and Agg for the retained fixture and an owned alternate;
  the existing `test_12` artist checks cover additional owned variants.
- **#1835 — residual incomplete pre-write inventory.** An unreadable
  expected output directory was silently omitted, allowing earlier output
  and an external hardlinked sentinel to change before final verification
  failed. In [build_phenix_stage4_bundle.py](../../scripts/build_phenix_stage4_bundle.py),
  `_disk_inventory()` now propagates enumeration and stat errors before
  `write_stage4_bundle()` mutates output. The unreadable-directory test in
  [test_phenix_stage4_bundle.py](../../scripts/test_phenix_stage4_bundle.py)
  checks unchanged bytes and inventory, alongside the existing hardlink
  test; its privileged-environment substitute is explicitly bounded above.
- **#1845 — unbound transitive runtime generation.** A normally preloaded
  older runtime could supply values after its current source was restored.
  The bundle builder now installs `_Stage4CapturedSourceFinder` before
  Stage 3's first transitive runtime import, including that runtime in
  `_verify_stage4_generation()` and the execution receipt. Bundle tests
  cover preload/source restoration, a demonstrably stale timestamp cache,
  fresh capture, source drift, reload refusal and consistent receipt pins.
- **#1846 — off-view tick expectation in the new layout fixture.** Visible
  tick artists outside the view were incorrectly expected in SVG draw
  observations. The test-only `_drawable_tick_labels()` follows the locked
  Matplotlib axis draw path. Exact SVG coverage of drawable neighbors and
  the SVG/Agg overlap checks remain required; this correction changes no
  production layout or scientific value.

These are owned synthetic contract and rendering checks. This audit does
not certify full validation, CI or merge acceptance, select a live policy
or authorize scientific execution. The bounded interpreter and exclusive
output-namespace requirements above continue to apply.

For #1847, the [review helper provenance](../../scripts/adhoc/pr1843_review/README.md)
retains the 12 exact historical helper sources and their hash manifest, with
commands for the existing product builder and regression tests. The extra-scope
draft interfaces associated with #1848, #1849 and #1850 were withdrawn, not
repaired; their sources and review/failure evidence remain in canonical
orchestration alongside the intact original evidence. This source retention
does not record fresh QC or establish validation, CI or merge acceptance.
