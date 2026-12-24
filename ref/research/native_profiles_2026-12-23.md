# Which development profiles does PHENIX accept?

PHENIX 2.0-5936 processed one starting model in each of the four resolution
tiers. The initial parameter files matched the requested settings in all
seven dry runs. Gemmi and the PHENIX selection parser agreed on the input
atoms in every selection. These checks answer an input compatibility
question for [#1047](https://github.com/CultureBotAI/protstruct_review/issues/1047)
and [#1048](https://github.com/CultureBotAI/protstruct_review/issues/1048).
They leave the effect on refinement quality unmeasured.

## What was selected

The [U04 policy](phenix_step1_user_selections_2026-11-15.md) specifies five
macrocycles for the fixed profiles. Each run kept that parameter and set
`refinement.dry_run=True`. PHENIX processed the inputs and wrote its
initial `.eff` and geometry files. It ran zero refinement cycles. The
following counts come from the active flags in the native log and the
independent checks of the selectors on the input coordinates. TLS refers
to translation, libration and screw motion. A TLS group can overlap the
atomic displacement parameter (ADP) selection.

| Input and resolution used for routing | Isotropic atoms | Anisotropic atoms | Group ADP atoms | TLS atoms (groups) | Ordered solvent |
| --- | ---: | ---: | ---: | ---: | --- |
| [9TEU](data/native_profiles_2026-12-23/9TEU-fixed.json), Tier 1, 0.90 Å | 226 | 1,115 | 0 | 0 | On |
| [6QX0](data/native_profiles_2026-12-23/6QX0-fixed.json), Tier 2, 1.35 Å | 145 | 1,022 | 0 | 0 | On |
| [1SAR](data/native_profiles_2026-12-23/1SAR-fixed.json), Tier 3, 2.50 Å | 1,498 | 0 | 0 | 1,488 (2) | On |
| 6LE5, Tier 4, 3.10 Å, [isotropic](data/native_profiles_2026-12-23/6LE5-iso-off.json) | 17,392 | 0 | 0 | 17,392 (8) | Off |
| 6LE5, Tier 4, 3.10 Å, [group](data/native_profiles_2026-12-23/6LE5-group-off.json) | 0 | 0 | 17,392 | 17,392 (8) | Off |

The Tier 4 table links to the runs with weight optimization disabled.
We repeated [isotropic](data/native_profiles_2026-12-23/6LE5-iso-on.json)
and [group](data/native_profiles_2026-12-23/6LE5-group-on.json) with
both weight optimizations and the force switch enabled. These two
settings test the endpoints of the choice. The selections stayed the
same. No optimization ran. One whole-model ADP group and one TLS group
per protein chain were diagnostic choices. The study still needs a
justified grouping and weight policy.

We chose 9TEU from the [22 controls](control_crosscheck_2026-12-22.md)
because it has a complete primary selection, no other non-water
components and no water-boundary disagreement. Its retained minimum
spacing is about 0.900013 Å. This check leaves the sub-0.90 Å water
decision open. The [Round 5 record](../../data/agents/round5/9TEU/decisions.md)
specifies free code 0 for the diagnostic convention. We used the
enrollment-identical MTZ. For [1SAR](1sar_input_qualification_2026-12-08.md)
we used the retained start and the six-column projection of the actual
2.50 Å data. Its two 744-atom protein chains enter TLS. Ten sulfate
atoms remain in the isotropic selection only.

We rebuilt the [Tier 2 and Tier 4 projections](tier_controls_2026-12-23.md)
from their pinned deposits. These two projections and the 1SAR projection
use free code 1. All seven runs disabled flag generation and required
existing flags. The initial files confirmed the model, MTZ, selected
column labels and free-value setting. The historical indices actually
used for scoring and the post-filter evaluator populations still require
separate evidence.

## What needs attention

* **6QX0 water sites.** The isotropic selection includes 142 water oxygens
  and three chlorides. PHENIX warned of short nonbonded distances. Its
  first reported pair is chain A waters 395 and 408. Applying
  `y+1/2,-x-1/2,z+1/4` to the second oxygen in fractional coordinates
  gives 0.39115 Å in Gemmi, consistent with the native 0.391 Å. Each
  site has occupancy 0.50. Check density and whether the sites represent
  mutually exclusive alternatives before drawing a clash conclusion.
  We left both sites in place.
* **Occupancy and hydrogen handling.** Occupancy refinement was active
  for 421 atoms in 9TEU and 186 in 6QX0 and disabled in 1SAR and 6LE5.
  PHENIX supplied its default strategy for the first two models. It
  includes real-space site refinement and occupancy refinement. The
  records distinguish those defaults in `initial_eff` from the explicit
  settings in `requested`. The 1SAR and 6LE5 requests set the strategy
  explicitly and omit both options.
  All four starts lack H/D atoms. The riding setting alone therefore
  cannot show that hydrogens participate. We checked the separate
  ReadySet parameter file with its native parser. Running ReadySet and
  verifying the resulting hydrogen and ligand populations remain open.
* **Restraints.** The 9TEU and 6LE5 logs contain messages about unresolved
  non-hydrogen restraints. Counts of messages in the receipts do not
  measure missing atoms. Examine the residue and alternate-conformer
  contexts before qualifying the inputs. The 6LE5 selections include
  polymer selenomethionines. The geometry file lists 8,924 torsion NCS
  restraints, matching the log, and 2,604 secondary-structure bond-angle
  restraints. We verified the requested rotamer switch only. Native
  restraint counts describe processing and carry no independent quality
  grade.

## Reproduction and evidence

The [driver](../../scripts/adhoc/native_profiles_2026_12_23.py) checks
the starting bytes, registered PHENIX build and installed source pins
from the [pilot](../../scripts/adhoc/qualify_phenix_reporting_pilot_2026_12_08.py).
It uses the [Stage 2 renderer](../../scripts/phenix_stage2_profiles.py)
and a [native parser](../../scripts/adhoc/read_profile_phil_2026_12_23.py).
The first 6QX0 readback with a reduced PHIL scope omitted three torsion
NCS fields. The full parser reads them without discarding unused fields.
We repeated 6QX0 before extending the check to other inputs. The first two
completed passes agreed byte for byte on the extracted native selections
and initial parameter values for each of the seven requests.

The [occupancy check](https://github.com/CultureBotAI/protstruct_review/issues/2110)
now verifies the active flag and the count together. The
[site check](https://github.com/CultureBotAI/protstruct_review/issues/2111)
requires the full input atom count for individual sites and checks all
eight rows of the native flag block. Torsion-angle, rigid-body and group
anomalous refinement were inactive throughout. The saved records come
from a third pass with these checks and the extra strategy readback for
9TEU and 6QX0. We verified 6QX0 first. The atom selections, previously
read parameters and diagnostic counts matched the earlier records.

Each selection digest covers the sorted list of author chain, residue
number, insertion code, residue name, atom name, alternate ID and element
tuples encoded as compact ASCII JSON. Input identity is checked before
launch. Native log counts provide a separate check on active modes.
The initial file records the requested parameters before the first cycle.
Settings and atom populations can change during processing or refinement.

Use Python 3.12 with the locked benchmark extra and the configured licensed
installation. Keep inputs and outputs outside Git. Set `tier` to the
directory of pinned 6QX0 and 6LE5 mmCIF pairs and `prior` to the December
19 control cache with `9teu.pdb` and `9teu.mtz`. The 1SAR files are in
the repository. The commands below assume a fresh private output path.
Omit `--output` for planning. Check 6QX0 first.

```bash
out="$HOME/agent-work/protstruct_review/profile-replay"
mkdir -p "$out"
driver=scripts/adhoc/native_profiles_2026_12_23.py
uv run --locked --extra benchmark -- python "$driver" --case 6QX0 --cache "$tier" --output "$out/6QX0"
```

Confirm that `receipt.json`, `profile_001.eff` and `profile_001.geo`
exist and that the receipt shows 1,167 atoms, dry run enabled, and
the checked A395/A408 contact. Then repeat with a fresh directory per
request.

```bash
uv run --locked --extra benchmark -- python "$driver" --case 9TEU --cache "$prior" --output "$out/9TEU"
uv run --locked --extra benchmark -- python "$driver" --case 1SAR --cache . --output "$out/1SAR"
for variant in iso-off group-off iso-on group-on
do
    uv run --locked --extra benchmark -- python "$driver" --case 6LE5 --variant "$variant" --cache "$tier" --output "$out/6LE5-$variant" || exit 1
done
uv run --locked --extra benchmark -- python scripts/test_native_profiles.py
```

Compare the receipt fields and extracted selections across runs. The
private logs, version output and generated files can contain dates,
timings or local paths, so their hashes identify individual runs.
The [offline tests](../../scripts/test_native_profiles.py) verify the
committed summaries and rerender the requests without an installation.
The [qualification plan](phenix_development_qualification_2026-12-08.md)
still requires shared restraints, matched evaluator populations, native
development comparisons and separate approval before a prospective study.
