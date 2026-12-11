# Result-free plan: one installed PHENIX refinement report

Date: 2026-12-08. Scope: implementation leaf [#1948](https://github.com/CultureBotAI/protstruct_review/issues/1948).
This is a draft operational registration, with no pilot result. The exact
installed-source qualifications below must be resolved, reviewed and committed
before native execution. A source snapshot does not replace that registration
commit. The plan does not change the prospective comparative study.

## Question and claim boundary

Can the installed informational reporting package read one retained local
`phenix.refine` job through the same Python, CLI and read-only MCP report core,
preserving the actual inputs, effective settings, execution result and outputs?
The expected comparison is equality of the three reports' evidence and missing
fields. It is not a prediction that refinement improves a structure.

One native job is the whole pilot, not a sample for a population estimate. It
cannot establish statistical power, general refinement benefit, independent
oracle agreement, agent performance or compatibility with an untested host.
Synthetic failure/mismatch fixtures test the reader; they are not extra native
jobs or scientific observations. No multi-target extension is authorized here.

## Fixed historical input and separate historical report

Use the retained archive
`data/coscientists/openscientist/cdba2c07-daff-4f60-ae96-12452b3a5fbb_artifacts.zip`,
SHA-256 `9fc5352284b7ffa7763c633a3eb4d3d0db96b8c25a1be9bcea361722d2c53054`.
Materialize only these original members in a new, owned pilot root:

| Role | Archive member | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| Starting model | `data/1sar.pdb` | 118588 | `6b34c5d0dec6647df20eae9021ff7d511d6dedc03b4349c0b634d8e5b1f869e4` |
| Original merged data | `data/1sar.mtz` | 469312 | `f36d5fe685a3e524e8809d17d19ce12073acdf339eba2cfd3b0347a818850ab2` |

Check the archive and member hashes before and after copying. Refuse duplicate
members, traversal, nonregular members, symlinks or differing bytes. Never use a
later model, reconstructed dataset or deposited structure as an unnoticed
substitute. The subject is **1SAR**, not 1NAR.

The separate historical iter1 adapter is described in
[`ref/retained_refinement_job.md`](../retained_refinement_job.md) and its pinned
[`onesar_iter1.json`](../../data/examples/retained_refinement_job/onesar_iter1.json).
Its requested five-cycle sites/ADP/occupancy/solvent settings are not evidence of
executed argv or effective PHIL. The archived output header identifies PHENIX
1.21.2_5419; it does not identify the installed 2.0-5936 producer. Historical
output presence remains `unknown_no_execution_receipt`. The new pilot gets its
own identities and must not fill those historical gaps retrospectively.

## Free qualifications before launch

PRIMARY must retain a source-pinned qualification receipt for each row. Failure
leaves the job unstarted; it does not authorize a replacement input or a policy
change. Read-only inspection is permitted, but no controller, refinement or
scientific provider is launched to discover these facts.

| Qualification | Required retained witness |
| --- | --- |
| Model identity and chemistry | Parse the exact START bytes; inventory model/chain/atom keys, nonstandard residues, ions, ligands, waters, H/D, altlocs and occupancies. Check the installed restraint library can identify the present chemistry. If a missing restraint needs a scientific selection, stop at that concrete gap; do not generate or substitute one silently. |
| Original data and free mask | Reuse and verify [`1sar_input_qualification_2026-12-08.md`](1sar_input_qualification_2026-12-08.md) and its machine-readable qualification receipt, landed by [#1944](https://github.com/CultureBotAI/protstruct_review/pull/1944), then bind this copied input. Pin actual dataset/column labels, merged-amplitude convention and work=0/free=1 identity. Apply the input-defined domain in `scripts/t03_reflection_retention.py`; keep finite zero/negative F with positive finite SIGF. Record every eligible HKL and flag, not just a count. |
| Model/data correspondence | Require exactly one START CRYST1 row and retain its raw line/fields. Compare all six cell values with the pinned prior receipt's `original_observation.crystallographic_context` by exact Decimal equality, allowing `90.00` and `9E+1` to express the same number. Require the explicit fixed-input `P 21 21 21` ↔ `P212121`/19 correspondence; retain the complete MTZ context, including its operators and resolution limits, without claiming a general setting/operator-equivalence calculation. Missing, duplicate or contradictory contexts refuse qualification. No tolerance, relabelling or overwritten data repairs a mismatch. |
| Installed producer | Resolve through `scripts/toolchain.py`, using portable `PHENIX_PREFIX` configuration. Bind the dispatcher's requested/resolved identities and the isolated measured 2.0-5936 build evidence. Retain installed source path/hash/size anchors needed for the selected route, without distributing licensed source or installation files. |
| Effective settings | Inspect the installed `phenix.refine` parameter and output paths. Verify the exact PHIL names, accepted values, reflection selectors, output naming and effective-parameter artifact before freezing the command. Requested options, parsed effective settings and actual argv are separate records. |
| Launcher and limits | Use the same reviewed shell-free `toolchain.run_to_file` capture path that any later authorized local job would use. Retain cwd, explicit environment policy, timeout, start/end observations and owned-process cleanup. No inherited provider credential is required. |
| Installed report | First install the reviewed beta wheel outside the checkout/PYTHONPATH and verify its retained historical and owned synthetic report routes. Record wheel/interpreter/dependency identities. The native pilot does not substitute for package acceptance. |

## Minimal native configuration to freeze

The proposed bound is one `phenix.refine` job with one refinement macrocycle and
coordinate refinement only, on the exact original model/data pair. Keep the
existing free mask; do not regenerate it. Do not add a separate hydrogen,
solvent, ligand-generation, ADP or occupancy-preparation step. This is an
operational interoperability choice, not a new study arm or a recommended
scientific refinement profile.

The following requested parameter strings are supported by the inspected source
anchors below. They remain unparsed by the native program; this draft is not an
execution receipt or a claim that the complete command has been admitted:

```text
miller_array.labels.name=F-obs,SIGF-obs
miller_array.labels.name=R-free-flags
data_manager.fmodel.xray_data.r_free_flags.generate=False
data_manager.fmodel.xray_data.r_free_flags.test_flag_value=1
output.prefix=reporting_pilot
refinement.refine.strategy=individual_sites
refinement.main.number_of_macro_cycles=1
refinement.main.ordered_solvent=False
refinement.main.nqh_flips=False
refinement.target_weights.optimize_xyz_weight=False
refinement.target_weights.optimize_adp_weight=False
```

Keep the repeated selector arguments in order. The final actual argv also binds
the resolved dispatcher and owned model/data paths; PRIMARY must complete that
collector contract before registration. The finite operational cutoff is
**1800 seconds**, not a runtime estimate; expected runtime is unmeasured. No
optimization, controller or extra preparation run is introduced. If qualification
requires a different route, document and review the concrete difference before
execution instead of silently borrowing the historical five-cycle settings.

The result-free commit must contain the complete command contract and collector
implementation/tests, with the required hermetic gate green. A fresh source,
input, tool and dependency snapshot immediately before execution binds that
committed contract to the attempt. No scientific result belongs in that commit.

## Capture and portable report contract

Use a fresh attempt directory and refuse existing destinations. Preserve every
failure and partial output in place. Inventory the whole owned output directory,
including unrecognized outputs, rather than retaining only the favorable files.
Capture:

- Original input files and hashes, selected columns and the exact input free-mask
  inventory; requested command/PHIL and the actual argv/cwd/environment policy.
- Producer/build/dispatcher/source identities before and after execution; raw
  stdout, stderr, native return status, timeout and cleanup observations.
- The vendor's initial `.eff` and logged effective refinement/data-manager
  parameters, each with its actual emission phase and role binding. The initial
  pre-run export is not attestation of all later runtime state. Preserve the
  final `.def` separately as parameters for a subsequent refinement, not as this
  run's effective settings. Missing exports remain unavailable; a requested
  input file cannot stand in for them.
- Every output artifact's path, role, size and SHA-256, including final model and
  MTZ, with explicit absent/ambiguous roles. Bind the model's producer-reported
  header separately from measured tool identity.
- Input/output reflection-retention assessment using the registered domain,
  preserving missing, changed, newly usable and excluded rows. This audit does
  not silently reduce to the surviving intersection or positive observations.
- An informational pair manifest bound to exact starting/final model and
  original/output MTZ bytes. Report only supported measurements; unavailable
  geometry or fit comparisons remain unavailable.

The reader works from retained bytes and declared source receipts; offline
replay never opens a historical installed path or reruns PHENIX. Path relocation
must preserve identity through recorded roots and relative artifact mappings.
Receipts provide reproducible evidence joins, not an enclave/runtime attestation.

## Acceptance and honest failure outcomes

The successful operational case requires a completed native process, retained
effective settings and required outputs, consistent input/output/producer
receipts, and matching Python/CLI/MCP reports from the installed wheel. The MCP
check is a local stdio client exchange with the reporting server, not a PHENIX
agent-host exchange. Report any reflection-retention failure distinctly; exit
zero or a written model is not sufficient for an admitted scientific comparison.

Owned fixtures must also cover an interrupted or incomplete job and coherently
bound wrong input/output/producer identities. Missing material yields an explicit
incomplete report where the contract permits it; contradictions refuse admission.
No accepted output may be produced after refusal. Verify persisted nonempty
fields and exact artifact identities, not only return codes.

If qualification or the single native job fails, publish the truthful historical
import and incomplete pilot receipt with the precise remaining prerequisite.
Do not repeat native execution merely to make the report look complete. A
separately justified repair/fresh attempt requires its own retained failure,
bounded review and authorization check under the existing pilot scope.

No independent scientific oracle is added by reading PHENIX output. The pilot
does not grade refinement quality, fill calibration gaps, enroll a cohort or
release any study gate. Keep `selected_identifier: null`, all development,
enrollment, freeze, execution and outcome study flags false, empty study outcomes
and `pass_criterion_bindings: []`; REFMAC F3/Attempt05 remains held. Preserve all
historical/native evidence and the 1SAR Round7 absence. No controller/provider,
paid API, vendor edit, study batch or external publishing occurs in this pilot.

## Source anchors and next bounded implementation

Authorities: `CODING_STANDARDS.md` rules 1–3, 13c, 19/19b and 20;
`.claude/skills/protstruct-eval/SKILL.md`; and
`prompts/backlog-loop-goal.md` result-free registration/canary requirements.
Existing interfaces: `scripts/toolchain.py`, `scripts/assess_pair.py`,
`scripts/retained_phenix_job.py`, `scripts/retained_refinement_job.py` and
`scripts/t03_reflection_retention.py`. Existing refinement launcher patterns are
`scripts/bench_negative_control.py:97–103` and
`scripts/bench_recover_leg.py:181–190`; these establish repository precedent for
the toolchain route, not proof of every proposed installed parameter.
The integration worktree can ordinarily
merge the reviewed package feature branch as a dependency before main landing;
that does not authorize either PR's merge to main.

## Static qualification implementation and inspected source

`scripts/adhoc/qualify_phenix_reporting_pilot_2026_12_08.py` requires an explicit
`--phenix-prefix` and new `--output`. It reads installed files without importing
vendor modules or calling any program. It verifies the fixed archive/member
pins, the exact prior input-qualification SHA-256
`ad88fbae84d0a07288b64d98c8721a2d53ed7a3918adc290f1bd59127ee1dab2`, and these eight
named source files relative to `PHENIX_PREFIX/lib/python3.9/site-packages`:

| File | SHA-256 | Inspected role |
| --- | --- | --- |
| `phenix/refinement/__init__.params` | `d13f3e21da067657cdd5440926212729656afcda8abf70dce96cbe2e2a05a95b` | Root `refinement`; output switches at 36–56; strategy at 111; flips at 315, solvent at 327, cycles at 355 and process count at 493. |
| `phenix/programs/phenix_refine.py` | `b2d0eccacdb393929fe5706225307e28c253f7bfe69e6adbc3861e77b91a69fa` | Data selector/free-flag scope at 406. |
| `phenix/refinement/driver.py` | `10782c18028f56bff8e1faee0085599ec7c5c7497953a2ca3e971453b72f4510` | Initial `.eff` at 421; logged effective parameters/data-manager PHIL at 588–598; `.def` after the run at 450–457 and subsequent-run rewrites at 610–647. |
| `phenix/command_line/phenix_refine.py` | `b76e16af89dfa745c01f1b5000d7a7fc2b2369bbc3a26e2f0f706b3584c0120c` | Dispatch to `run_phenix_refine`. |
| `mmtbx/refinement/weights.py` | `76de3f19482b233ac58bec449959eb608c3954955eb271b5d143700e0d1a5089` | Weight-optimization fields at 15/20. |
| `mmtbx/monomer_library/server.py` | `ee7c6d95d5d8ebf7fa055274935424914b53f18d92843045dd7a13ac0d029aaa` | GeoStd-first lookup with monomer-library fallback at 544–632. |
| `iotbx/data_manager/miller_array.py` | `7c240926ec5f504bcdf5de0dc4c0c9317ba67d954769359f1a73ef9b38dbde39` | F-model inclusion of the X-ray data scope at 515–521. |
| `iotbx/extract_xtal_data.py` | `ae19ae6c380fcf4a080897a6820aac9e2b8a49eeabac973c5126b7d793980d5c` | Test-flag value at 130 and generation switch at 179. |

These are explicit inspected source anchors, not a complete installed-runtime
closure. The helper records their hashes again after inspection. It inventories
all exact START coordinate records, occupancies, H/D, altlocs and water keys;
the fixed input contains the 18 residue names ALA, ARG, ASN, ASP, CYS, GLN, GLU,
GLY, HIS, ILE, LEU, PHE, PRO, SER, SO4, THR, TYR and VAL. No calcium, sodium or
water is attributed to this START model.

The static receipt's `model_data_context` records the exact model/data/prior
source identities, CRYST1 raw fields and full retained MTZ context. Its
`exact_fixed_input_context_match` status means only that these fixed input
representations agree under the explicit comparison above. It does not establish
runtime interpretation or native-launch readiness. This closes the previously
missing static model/data join identified by [#1956](https://github.com/CultureBotAI/protstruct_review/issues/1956).

GeoStd component files are read at `chem_data/geostd/<initial>/data_<RES>.cif`.
The helper uses Gemmi's documented CIF column API to compare raw atom names,
retaining each file's identity without copying licensed CIF/source content.
SO4 requires its input S/O1/O2/O3/O4 names to be present. Standard terminal names
such as OXT can be absent from a bare component and require modifications or
links: that gap is recorded without declaring a chemistry failure or claiming
complete interpretation. Static existence/atom coverage is not proof that
refinement applied those restraints.

Pending before collector execution: PRIMARY runs and verifies this static
qualification (including its model/data-context witness), measures the isolated producer build, completes the exact
collector/argv and effective-setting joins, performs source/hermetic acceptance
and makes the result-free registration commit. The file author has not run
qualification, native tools or tests. This plan does not claim pilot readiness.
