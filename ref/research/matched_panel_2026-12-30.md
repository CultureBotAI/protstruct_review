# Ten protein sequence matches for refinement review

Each protein has two X-ray structures with the same deposited amino acid sequence. The higher-resolution model gives a structural comparison. The other model has a local validation flag worth investigating against its **own** diffraction data. Start with pancreatic RNase A or trypsin for a large resolution difference and a specific backbone question. In both cases a binding partner could explain a real conformational difference.

Eight pairs passed the stricter single-chain screen. Two supplemental examples cover a processed protein and a smaller resolution difference. These ten examples are a development proposal for #2187. No refinement has run on the basis of this panel. Whether any change improves a model remains an open question.

[Download the table](data/matched_2026-12-30/matched_panel.tsv) · [Inspect the evidence and exclusions](data/matched_2026-12-30/matched_evidence.jsonl)

## Which regions deserve inspection?

Each entry links to its PDB record. Limits and Cα RMSD are in Å. The counts give aligned observed positions over the complete deposited sequence of the scored chain. Every aligned pair has the same amino acid. All scored author chains are A except X for proteinase K and C for chymotrypsin. The percentile is the partner's lowest available value among the prespecified resolution-relative wwPDB metrics. The last column is a separate observation on the matched chain.

| Protein | Reference | Partner | Aligned / sequence | RMSD | Entry percentile | Local question |
| --- | --- | --- | ---: | ---: | --- | --- |
| RNase A | [6ETL](https://www.rcsb.org/structure/6ETL) 0.85 | [1BZQ](https://www.rcsb.org/structure/1BZQ) 2.80 | 124 / 124 | 0.399 | Rotamers 3.8 | Ser16 Ramachandran outlier |
| Bovine trypsin | [4I8H](https://www.rcsb.org/structure/4I8H) 0.75 | [3I29](https://www.rcsb.org/structure/3I29) 2.40 | 223 / 223 | 0.392 | Ramachandran 4.6 | Ser146 Ramachandran outlier |
| Aldose reductase | [1US0](https://www.rcsb.org/structure/1US0) 0.66 | [2NVC](https://www.rcsb.org/structure/2NVC) 1.65 | 312 / 316 | 0.537 | Ramachandran 2.4 | Gly128 RSRZ 3.775 |
| SOD1 I113T | [4A7U](https://www.rcsb.org/structure/4A7U) 0.98 | [3ECV](https://www.rcsb.org/structure/3ECV) 1.90 | 153 / 153 | 0.425 | Rotamers 4.5 | Ala1 RSRZ 3.58 |
| Sperm whale myoglobin | [5YCE](https://www.rcsb.org/structure/5YCE) 0.77 | [4NXA](https://www.rcsb.org/structure/4NXA) 1.60 | 151 / 154 | 0.493 | Ramachandran 5.7 | Asp122 RSRZ 3.475 |
| Proteinase K | [3DWE](https://www.rcsb.org/structure/3DWE) 0.99 | [4DJ5](https://www.rcsb.org/structure/4DJ5) 1.80 | 279 / 279 | 0.062 | Clashes 2.7 | Tyr61 RSRZ 7.595 |
| Carbonic anhydrase II | [7OYN](https://www.rcsb.org/structure/7OYN) 0.98 | [3KOI](https://www.rcsb.org/structure/3KOI) 1.64 | 256 / 260 | 0.277 | Rotamers 0.3 | Pro42 RSRZ 5.06 |
| Hen egg-white lysozyme | [6F1O](https://www.rcsb.org/structure/6F1O) 0.96 | [9P67](https://www.rcsb.org/structure/9P67) 1.50 | 127 / 129 | 0.503 | Clashes 0.1 | Gly102 RSRZ 2.77 |

### Supplemental matches

| Protein | Reference | Partner | Aligned / sequence | RMSD | Entry percentile | Local question |
| --- | --- | --- | ---: | ---: | --- | --- |
| Chymotrypsin | [5R43](https://www.rcsb.org/structure/5R43) 1.00 | [1CBW](https://www.rcsb.org/structure/1CBW) 2.60 | 97 / 97 | 0.619 | Ramachandran 23.2 | Pro198 Ramachandran outlier |
| Transketolase | [5XS6](https://www.rcsb.org/structure/5XS6) 0.972 | [5HJE](https://www.rcsb.org/structure/5HJE) 1.40 | 675 / 697 | 0.116 | Ramachandran 20.7 | Gln132 RSRZ 4.45 |

For chymotrypsin the screen scored chain C of a processed protein. A subsequent comparison verified sequence equality separately for chains A, B and C (13, 131 and 97 residues). The short A peptide in 1CBW maps to P00767, whereas 5R43 chain A maps to P00766. Its thirteen letters agree directly. Chains B and C map to P00766 in both structures. The two extra chains contribute no positions to the reported fit. The reference is deuterated and the partner binds a protein inhibitor. For transketolase the first screen found a sequence match with a 0.428 Å separation. It falls outside the later 0.50 Å minimum and 1.50 Å partner limit. The two rows remain outside the eight-pair primary set.

### How to interpret a flag

The [wwPDB validation reports](https://www.wwpdb.org/validation/validation-reports) compare a model with peers at similar resolution. Lower percentiles indicate poorer relative performance. RSRZ is the standardized real-space residual for a residue. Values above two warrant checking how well local density supports the model. For a backbone outlier, inspect the peptide and its neighbors. The entry-wide metric can reflect other chains. A local flag alone cannot distinguish a modeling problem from disorder, crystal contacts or genuine strain.

Check ligand and crystal context before interpreting differences. 1BZQ binds an antibody fragment and 3I29 binds a mutant inhibitor. The aldose reductase ligands differ. 3ECV is apo, whereas 4A7U contains metals and adrenaline. 4NXA was measured under xenon pressure. 3DWE is a high-dose structure with a reported free R of 0.222, higher than 4DJ5's 0.202. 3KOI contains cobalt in place of zinc. The lysozyme crystals have different experimental environments and the transketolase entries differ in substrate binding. Reference quality needs its own assessment. Never transfer reference coordinates, phases, restraints or free flags into the partner.

**Hold before calculation.** All ten partners have finite observed amplitudes with positive uncertainties and separate work and free status codes. 3KOI has 1,390 usable free rows against 1,500 reported. 1CBW has 3,221 usable free rows and no numeric header count. The remaining eight counts agree. Equal counts cannot prove identical membership. Resolve provenance and index membership for each dataset, including the 110-row discrepancy, before any run. Do not regenerate flags to force agreement. The panel does not establish independent data collection. It changes neither U06 nor the study population for #1047 and #1048.

## How the examples were selected

| Search | Attempts | Passing pairs | Disposition |
| --- | ---: | ---: | --- |
| [Initial close matches](matched_panel_plan_2026-12-29.md) | 32 | 7 | Full-sequence audit retained transketolase here. The remaining examples stay in the ledger. |
| [Exact constructs](matched_exact_plan_2026-12-29.md) | 53 | 8 | Seven primary pairs and processed chymotrypsin |
| [Reserve ranks](matched_reserve_plan_2026-12-30.md) | 60 | 1 | Proteinase K |

The second screen followed an owner request to prioritize exact sequences. The reserve search followed a shortfall. Each plan was committed before its own screen. Both expansions used the same rules for molecular alignment, local validation and diffraction checks. An attempt is a candidate pairing. The screens overlap and the totals do not count unique proteins. Keep all attempted accessions out of independent evaluation until the owner reconciles the development exclusions. The panel is deliberately enriched for outliers. It cannot estimate prevalence, effect size or success rates.

PDBe provided ranked candidates. The first screen sorted raw numeric model quality, including negative values. Later screens excluded negative values. All ten rows rely on separate checks of the deposited mmCIF and validation XML. We conservatively excluded any cross-linked PDB pair from the exact screen, even an unspecified relationship. We required released structure factors, one unambiguous reflection block, compatible cell and space group, and distinct nonzero indices among counted rows.

For each displayed chain we compared complete ordered standard monomers in the two mmCIF files, including unmodeled positions, with the canonical sequence in each file. The exact search also checked the PDBe sequence digest. This establishes sequence identity for the deposited construct. It leaves modifications outside the compared polymer, binding partners, isotope content and missing coordinates as possible differences. For the fit, choose the highest-occupancy Cα at each modeled position, align globally and use one proper rigid superposition without trimming. An independent fit pairs only equal deposited sequence positions, verifies each observed residue against the full construct and rejects duplicate indices. It reproduced all ten aligned counts and RMSDs to five decimal places. The ledger hashes each ordered common-position list. We checked the sequences of other mapped target copies in each displayed entry. For processed chymotrypsin this includes the equivalent F, G and H chains of 1CBW. See the linked plans for tie breaks and cutoffs.

## Reproduce the checks

Use Python 3.12 from the repository root. The public records support a consistency check without downloading structural data.

```sh
uv sync --locked --extra benchmark
.venv/bin/python scripts/adhoc/matched_verify_2026_12_30.py
```

For a source replay set `C` to the existing [Round 2](data/negative_control_round2_enrolled.json) control directory and `D` to a private evidence directory. Use lowercase `xxxx.cif` and uncompressed `xxxx_validation.xml` in `C` for 6F1O, 7OYN and 5XS6 in the ten-pair replay. For all other models in the panel use uppercase `XXXX.cif` and lowercase `xxxx_validation.xml.gz` in `$D/sources`. Put each partner's `XXXX-sf.cif` there too. The TSV links the partner inputs. Reference files use the same [archive conventions](https://www.rcsb.org/docs/programmatic-access/file-download-services). Check the hashes first. Public files and validation reports can change.

```sh
.venv/bin/python scripts/adhoc/matched_verify_2026_12_30.py --controls "$C" --cache "$D/sources"
```

For the entire historical search use the complete original controls and archived inputs, including the two PDBe responses `discovery.json` and `exact.json`. The JSONL records search URLs and hashes, ranked shortlists, attempts, source digests, validation and reflection evidence, and complete sequence digests. Control digests are in the Round 2 file. Deposited mutation fields and nonpolymer lists describe the entry as a whole. The first-screen audit also records the other close matches. Original source bytes remain in private storage. These commands read the archive offline and refuse to overwrite different outputs.

```sh
P=.venv/bin/python
S=scripts/adhoc
"$P" "$S/matched_panel_2026_12_29.py" "$D/sources" "$C" "$D/screen.json"
"$P" "$S/matched_exact_2026_12_29.py" "$D/sources" "$C" "$D/exact.json"
"$P" "$S/matched_exact_2026_12_29.py" "$D/sources" "$C" "$D/reserve.json" --reserve
"$P" "$S/matched_audit_2026_12_29.py" --controls "$C" --cache "$D/sources" --screen "$D/screen.json" --output "$D/audit.json"
"$P" "$S/matched_report_2026_12_30.py" "$D" "$C" "$D"
cmp "$D/matched_panel.tsv" ref/research/data/matched_2026-12-30/matched_panel.tsv
cmp "$D/matched_evidence.jsonl" ref/research/data/matched_2026-12-30/matched_evidence.jsonl
```

The acquisition helper `matched_sources_2026_12_29.py` uses the configured literature catalog and anonymous public requests. Its default is offline. Inspect `--plan` and `--plan --exact` before considering a new snapshot. A fresh search with different source versions would constitute a new screen.
