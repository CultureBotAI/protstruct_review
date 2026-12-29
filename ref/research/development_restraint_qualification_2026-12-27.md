# Restraint qualification on four development starts

Missing atom names account for all 12 non-hydrogen monomer warning summaries in 9TEU and all 40 in 6LE5. The retained inputs use diagnostic free code 0 for 9TEU and 1 for the three projections. Historical free-set membership (DQ01) and scientific profile selection (DQ03) remain open. DQ02 retains 6QX0 and 6LE5 for T2/T4 input checks and all 27 development exclusions. [December 26 evidence](development_evidence_2026-12-26.md) · [Qualification plan](phenix_development_qualification_2026-12-08.md) · [Coverage decision](tier_controls_2026-12-23.md)

## What the saved restraints establish

The checker verifies the published receipt and all 12 artifact digests per `r3` run, then compares native selections to input atom keys. Each explicit peptide alt ID defines a conformer within its chain. Blank-alt atoms are shared across those conformers. A chain with only blank-alt peptide atoms has one conformer. The checker counts GeoStd heavy-atom bond, angle, torsion, chirality and plane-member rows with missing endpoints and verifies the affected conformers and counts against the log. It compares realizable bonds from the unmodified templates with all covalent bonds within individual peptide residues in the saved `.geo`. PHENIX counts absent plane members individually. The per-site attribution comes from the dictionary reconstruction. [Checker](../../scripts/adhoc/restraint_qualification_2026_12_27.py)

**9TEU, T1.** Conformer A lacks Lys A25 CE and NZ. CD–CE, CE–NZ, two angles and two torsions require those atoms. B also lacks Lys A112 N, C and O, giving totals of 5 bonds, 6 angles, 3 torsions and 1 chirality. C contains a complete Lys112. It has 11 partial residues including Lys25, and omits Ile3, His28 and Glu111. Its five category totals are 67/87/31/13/19 in the order above. Across Glu111–Lys112 only the A-to-A peptide bond occurs. Lys112 A and C each link to blank-alt Tyr113. Use the start for selector and matched-bond checks. Hold local geometry claims across A111–113 until the backbone states can be mapped. [9TEU receipt](data/native_profiles_2026-12-23/9TEU-fixed.json)

Review #2168 found **1,021 same-residue bonds** in the saved 9TEU geometry. The unmodified GeoStd templates account for 1,020. The remaining bond is blank-alt Arg A132 C–OXT at `t1-r3/profile_001.geo` line 1064. Its ideal of 1.231 Å and sigma of 0.020 Å match the bond added by the COO modification in `mon_lib/list/mon_lib_list.cif` line 5143. [Geometry and log hashes](data/native_profiles_2026-12-23/9TEU-fixed.json)

**6LE5, T4.** The reconstructed missing atom keys equal all 938 deposited annotations across 251 residues. Each affected residue contains N, CA, C, O and CB under its original residue name. The projection matches all five warning categories in each of eight chains. All four `.geo` files are byte-identical and contain all 15,556 realizable intramonomer bonds. Of 52 modeled selenomethionines, C91, F91 and F118 lack CG, SE and CE. Retain the modeled-atom and shared-bond populations. Mark the incomplete side chains unavailable for full-side-chain and rotamer comparisons. The inter-residue chain-break messages still require separate review. [6LE5 annotations](data/development_evidence_2026-12-26/6LE5.json) · [Geometry pin](data/native_profiles_2026-12-23/6LE5-iso-off.json)

**6QX0, T2.** HOH A395/O and A408/O have blank altlocs and occupancies of 0.50 each. The log and `.geo` place A408 under `y+1/2,-x-1/2,z+1/4` at 0.391 Å from A395, with a van der Waals distance of 3.040 Å. The saved independent check gives 0.39115286 Å. Retain both records in the 142-water selector and flag the short symmetry contact. Mutual exclusion is plausible. A physical clash, deletion or occupancy constraint requires density at both symmetry-related sites and an explicit disorder model. [6QX0 receipt](data/native_profiles_2026-12-23/6QX0-fixed.json)

**1SAR, T3.** On START with its 2.50 Å projection, the four S–O bonds and six O–S–O angles at each of SO4 A97 and B97 match the atom names, ideals and sigmas in `geostd/s/data_SO4.cif`. The log lists both Cys96/SO4 pairs as unlinked. The saved profile places both isotropic ions outside TLS. The installed CIF is a candidate for shared restraints. The effective file records `data_manager.restraint_files = None`. A shared-input claim requires explicit loading of the same bytes on both branches. [1SAR receipt](data/native_profiles_2026-12-23/1SAR-fixed.json)

## Unselected development profiles for scientific review

Every fixed and factorial profile below is an unselected alternative for scientific review. Both fixed arms specify five macrocycles, CDL and riding H. Counts include all alternate records. Occupancy refinement selected 421 atoms in 9TEU and 186 in 6QX0. The factorial cells keep each target's non-ADP strategy constant. [U04](phenix_step1_user_selections_2026-11-15.md) · [Stage 2 profiles](phenix_stage2_profiles_guards_2026-11-16.md) · [Proposal renderer](../../scripts/adhoc/development_profile_choices_2026_12_27.py)

| Start | Fixed-arm alternatives | Factorial ADP/TLS alternatives A and B |
| --- | --- | --- |
| 9TEU / 6QX0 | Anisotropic protein (1,115 / 1,022). Isotropic water oxygens (226 / 142) and the three 6QX0 chlorides. Ordered solvent on. 9TEU's retained 0.900013 Å limit is on the isotropic-water side. | A selects `all` isotropic. B selects `water or element Cl or element H or element D` isotropic and its complement anisotropic. Both omit TLS. The H/D clause also covers prepared inputs. |
| 1SAR | `all` 1,498 isotropic with two TLS groups of 744 protein atoms. Ordered solvent on. | A uses individual isotropic alone. B adds the two chain TLS selections, excluding SO4, water and H/D. |
| 6LE5 | `iso-off` and `group-off` vary the residual ADP model with eight chain TLS groups at 3.10 Å. Each has a forced-on weight counterpart. All 17,392 heavy atoms are covered. Ordered solvent off, torsion NCS, secondary structure and rotamer switches on. | A uses individual isotropic plus TLS. B uses one explicit heavy-atom ADP group plus the same eight TLS groups. The single group requests a common ADP shift. Each chain is a distinct TLS group including its modeled MSE. |

**Water below 0.90 Å.** Review #2167 binds both 7TVL alternatives to `3b-refine-only`. The audited H/D-free model goes directly to refinement. A ReadySet alternative would require the prepared model digest and a census of those bytes. The MTZ matches enrollment, with enrollment and retained limits of 0.89 and 0.890029 Å. Assigning the 398 water records isotropic or anisotropic ADPs gives iso/aniso counts of 427/1,811 or 29/2,209. Both alternatives keep the 1,811 polymer atoms anisotropic and the 29 GOL/SO4 atoms isotropic. Each sets `refinement.ordered_solvent.new_solvent` to its corresponding mode. A later comparison needs effective resolution and selector readback, positive-definite water tensors and density support on matched sites. Report added or removed waters separately. For 5XS6 and 5R32, enrollment and retained spacing fall on opposite sides of the boundary. [Water census](control_crosscheck_2026-12-22.md) · [7TVL population hashes](data/control_crosscheck_2026-12-22.json)

**Weights.** In XYZ/ADP/force order, the T1–T3 fixed readback is `True/True/False`. T4 `-off` uses `False/False/False` and `-on` uses `True/True/True`. The saved `fix_wxc` and `fix_wxu` are `None`, with scales 0.5 and 1. Disabling the optimization grid leaves native weight calculation active. The factorial uses the off and forced-on triples in every tier, giving 16/16/16/8 feasible cells. Native optimization can consult its internal work/free statistics. The individual ADP optimizer is conditional on the individual ADP strategy, so a forced-on group cell cannot establish that this optimizer ran. Limit profile choice to development inputs and verify active strategies, populations and realized weights before interpreting a comparison. [Native controls](native_profiles_2026-12-23.md) · [Weight implementation](phenix_resolution_profile_decisions_2026-11-09.md)

**Preparation.** All four starts are H/D-free. Fixed `3b-refine-only` skips ReadySet and `3b-plus-readyset` enables hydrogen and ligand actions. Factorial `H_off` skips preparation. `H_riding` sets `hydrogens=True, ligands=False`. The shared-CIF candidates are CL for 6QX0, SO4 for 1SAR and modified-polymer MSE for 6LE5. 9TEU contains standard protein and water. Future readback must verify CIF bytes across branches, heavy-atom keys and coordinates, restraint targets, H/D routing and TLS membership after preparation.

The Stage 2 renderer emits `refinement.input.monomers.file_name`. In the 2.0-5936 effective file that spelling is nested under GUI migration. The proposal uses the active `data_manager.restraint_files` field and the separate `ready_set.input.cif_file_name`. Native readback of this binding remains open. Installed source anchors are `iotbx/data_manager/model.py` lines 155–160 (restraint objects), `mmtbx/solvent/ordered_solvent.py` lines 632–657 (new waters) and `mmtbx/monomer_library/pdb_interpretation.py` lines 1492–1510, 2483–2502 and 2960–3030 (missing atoms and counters).

## Reproduction

For #2149, #1047 and #1048, the first M5 replay used baseline `39bebc4a13376f735d53c704c2f33d7d2a35eeee`, locked Python 3.12.11 and Gemmi 0.7.5 for file decoding. The #2167 and #2168 corrections use baseline `5aaa3afc94b5daa5068a71ee70d6ebba7f0b4bbe`. The checker pins the 24 component dictionaries and the modification dictionary by SHA-256. `--details` prints per-residue missing terms, fixed-arm assignments and selector counts and hashes. The proposal renderer uses the committed receipts. Both write to standard output. [Focused tests](../../scripts/test_restraint_qualification.py)

```bash
set -e
py=.venv/bin/python
checker=scripts/adhoc/restraint_qualification_2026_12_27.py
design=scripts/adhoc/development_profile_choices_2026_12_27.py
runs="$HOME/agent-work/protstruct_review/native-profiles-20261223-evidence"
bin_dir="${PROTSTRUCT_PHENIX_BIN:-$HOME/phenix-2.0-5936/phenix_bin}"
chem="${bin_dir%/*}/lib/python3.9/site-packages/chem_data"
for id in 9TEU 6LE5 6QX0 1SAR
do
    "$py" "$checker" --case "$id" --profiles "$runs" --chem-data "$chem"
    "$py" "$design" --case "$id"
done
"$py" "$design" --case 7TVL
"$py" scripts/test_restraint_qualification.py
shasum -a 256 "$checker" "$design"
```

At commit `cadb2c0312982c20548a8ce6b69a39995668ccdc`, the checker and proposal renderer had SHA-256 values `ff52911758df6567a606450e405e89359bf66b0530a8f7154d3ac296ae7d582c` and `2569cf4ec6f8d2349d5971347be353bb42cc665da942fbc42e3b71b4f3304f28` respectively.

For #2186 the revised checker has SHA-256 `19ad579c23619fb06dbf601c8e4539e1c69f67056bce284ed8e4ae456dc54d07`. Offline replay verified 913 distinct template bonds across 6QX0 conformers A and B and 1,334 across the two 1SAR chains. Both controls had zero peptide warnings. The 1SAR sulfate check separately matched eight bonds and twelve angles. Replay also recovered the 9TEU terminal C–OXT bond and all 15,556 modeled template bonds in 6LE5.
