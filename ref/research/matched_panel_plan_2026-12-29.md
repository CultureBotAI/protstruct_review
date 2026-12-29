# How will we choose ten matched examples?

Prospective selection plan for #2187, related to #1047 and #1048. This is a descriptive panel for development and teaching. The unit is one reference and one distinct X-ray deposition of the same protein or domain. We expect at least ten of the families below to supply a close match with local evidence worth reviewing. We will report the eligible count and shortfall if fewer qualify. Ten deliberately selected pairs cannot estimate population prevalence, establish power for a treatment comparison or demonstrate a refinement benefit.

## Fixed search order

Start with the [Round 2 controls](data/negative_control_round2_enrolled.json). Require a reported high-resolution limit of at most 1.00 Å in the reference coordinate file. Check its deposited model and validation report against the recorded digests. The fixed shortlist favors tractable proteins with a UniProt mapping. It samples neither all controls nor all folds.

| Reference | UniProt | Protein or domain |
| --- | --- | --- |
| 6F1O | P00698 | Hen egg-white lysozyme |
| 5KXV | P06873 | Proteinase K |
| 7OYN | P00918 | Carbonic anhydrase II |
| 5R32 | P11838 | Endothiapepsin |
| 7R2H | P30405 | Cyclophilin D |
| 7ATV | P19784 | CK2 catalytic subunit alpha prime |
| 8R5K | Q13451 | FKBP51 FK1 domain |
| 6ZWY | P11172 | UMPS decarboxylase domain |
| 6XVM | P00523 | Src SH3 domain |
| 5XS6 | P34736 | Transketolase |
| 9TXE | P00221 | Ferredoxin I |
| 3ZOJ | F2QVG4 | Aquaporin Aqy1 |
| 4M7G | Q54137 | Streptomyces erythraeus trypsin |
| 9YGW | W8T6D9 | YajL |

Search PDBe by UniProt accession for X-ray models at 1.10–3.50 Å. Require a reported free R factor, no overlap with the 27 reserved accessions for the partner and a different accession for each of the 20 structures. Prioritize low PDBe model quality, then high reported free R factor and accession. Use the first passing partner per family in order. Screen at most five distinct partners per family before moving on. Record attempted accessions, evidence and exclusions. If needed, register any expanded search before inspecting additional pairs.

## Evidence required

1. **Molecular match.** Cross-check UniProt on the actual author chains in the deposited mmCIF. Align observed amino acids globally, counting a single Cα per modeled residue. Require at least 90% identity over aligned residue pairs, at least 80% coverage of each observed chain, at least 40 positions and at most 3.0 Å Cα RMSD after one proper rigid superposition of all aligned positions. If multiple chain pairs qualify, use greatest aligned length, then identity, lowest RMSD and lexical chain IDs. Show ligand, mutation and other context differences. The reference supplies a comparison, never starting phases, coordinates, flags or restraints.
2. **Reason for re-refinement.** Require at least one low wwPDB percentile (≤25 relative to structures of similar resolution) for clashes, Ramachandran or side-chain outliers, RSRZ outliers or DCC free R. Require a concrete problem on the matched chain as well, such as a residue with RSRZ >2, a Ramachandran outlier or a steric clash. Record the actual metric, percentile and residue. The percentile is a panel selection rule. It does not imply an error in every flagged residue. Inspect density, disorder, ligands and crystal contacts before making any change.
3. **Diffraction evidence.** Check the partner structure-factor file identity and model compatibility. Require observations with a positive uncertainty and separately marked work and free rows. Record the retained counts and any discrepancy with the header. This inventory does not validate the historical free partition or authorize a calculation. Require a separate review of all membership differences before execution.

## Cost, provenance and boundary

Retrieve a metadata index and screen at most 70 partner accessions, with at most three source files per partner. Start with a single complete lysozyme candidate before expanding. If it fails, preserve the reason and test the next eligible unit individually. Verify persisted outputs. Use the same bounded anonymous download and verification path throughout. Retain the original public files and acquisition records privately. Publish identifiers, measurements, hashes, selection code and links.

This enriched panel deliberately pairs close relatives. Keep every screened accession out of a future independent evaluation until the study owner reconciles it against the development exclusions and applies U02. No held-out inputs, study admission, native refinement, model selection, calibration, comparison of improvement or alteration to U06 forms part of this work. The [study qualification requirements](phenix_development_qualification_2026-12-08.md) remain in force.
