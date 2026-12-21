# Refinement assessment

## Slide 1

These ten historical examples illustrate three different comparisons. The deposited structure serves as a reference and can itself contain errors. The sample was selected for contrast.

## Slide 2

The comparison uses data/1sar.pdb and data/1sar_final.pdb from the original archive. Chains A and B contribute 96 and 96 matched Cα atoms, respectively. The first RMSD uses the coordinates as written. The second applies one global Kabsch alignment. Water counts are an inventory. Establishing support for each modeled water would require local density evidence.

ref/research/data/retained_case_evaluator_qualification_2026-12-12.json  /rows/1  4490ef88afcf08d37e60c51f02a78e27f00586be85059f166f02f7f9e50393dd

## Slide 3

The archived phenix.model_vs_data R-free fractions are START 0.3956, R4 0.2116, R5 0.2104, R6 0.2068. The packaged final model is R4. R5 and R6 are subsequent saved stages. The reports do not identify every reflection used at each stage or establish equivalent scaling. An independent trajectory would require rescoring the coordinates with the same data and free-reflection set. The log and final report describe a Round 7 model whose coordinates are missing from the archive.

ref/research/data/retained_case_evaluator_qualification_2026-12-12.json  /rows/2  4490ef88afcf08d37e60c51f02a78e27f00586be85059f166f02f7f9e50393dd

## Slide 4

This is the December reporting pilot, separate from the historical refinement stages. Eligibility requires a finite amplitude, a positive finite uncertainty and a valid integer free flag. The audit compared F-obs, SIGF-obs, R-free-flags. It also found 14 added rows with missing values in those three columns. A paired fit assessment would need to account for the change in the original reflection population.

ref/research/data/retained_case_evaluator_qualification_2026-12-12.json  /rows/0  4490ef88afcf08d37e60c51f02a78e27f00586be85059f166f02f7f9e50393dd

## Slide 5

This Round 4 protocol control follows an intentional perturbation and recovery. The RMSDs use unmasked shared Cα positions without superposition. Each R-free difference is recovered minus deposited, in fractions. The scores use PHENIX model_vs_data, Gemmi with bin rescaling and REFMAC with isotropic displacement parameters. The historical rule required all three differences to exceed their respective thresholds of 0.0122, 0.0109 and 0.0054 to call the fit degraded. The recorded endpoint verdict was not-degraded. Its data diagnostic remained flagged. The summary does not retain per-evaluator free-reflection counts or membership.

This Round 4 protocol control follows an intentional perturbation and recovery. The RMSDs use unmasked shared Cα positions without superposition. Each R-free difference is recovered minus deposited, in fractions. The scores use PHENIX model_vs_data, Gemmi with bin rescaling and REFMAC with isotropic displacement parameters. The historical rule required all three differences to exceed their respective thresholds of 0.0122, 0.0109 and 0.0054 to call the fit degraded. The recorded endpoint verdict was FIT-DEGRADED. Its data diagnostic remained flagged. The summary does not retain per-evaluator free-reflection counts or membership.

ref/research/data/retained_case_evaluator_qualification_2026-12-12.json  /rows/4  4490ef88afcf08d37e60c51f02a78e27f00586be85059f166f02f7f9e50393dd
ref/research/data/retained_case_evaluator_qualification_2026-12-12.json  /rows/5  4490ef88afcf08d37e60c51f02a78e27f00586be85059f166f02f7f9e50393dd

## Slide 6

Each row compares the deposited and null-refined model within one scoring convention. The two REFMAC rows use its zero-cycle scoring mode. PHENIX uses model_vs_data. Gemmi applies bin rescaling. The summaries lack complete free-reflection membership and equivalent scaling across methods. This case illustrates estimator sensitivity. The historical record supplies no independent overall refinement verdict for this structure.

ref/research/data/retained_case_evaluator_qualification_2026-12-12.json  /rows/6  4490ef88afcf08d37e60c51f02a78e27f00586be85059f166f02f7f9e50393dd

## Slide 7

The six were selected from 22 development controls to illustrate different outcomes. Negative offsets favor the final model. Comparisons use separate atom sets. See the individual case slides for counts and the evidence table for source records.

## Slide 8

Each distance is a raw, unsuperposed RMSD of paired unmasked Cα atoms against the deposited model in its original coordinate frame. The two pair counts describe separate comparisons. The perturbed value comes from the historical Round 4 record and the agent endpoint from Round 5. Each R-free offset is final minus deposited within the named scoring method, in fractional units. Negative values favor the final model on that score. The methods share inputs. Gemmi uses bin rescaling. The zero-cycle REFMAC score uses isotropic displacement parameters (ISOT). The final PDB matches its archived SHA-256. The original perturbed coordinate file remains unlocated in the searched caches, so these values describe the archived run. The three fit offsets cannot locate or validate individual solvent sites.

ref/research/data/negative_control_round4_recover.json  /rows/19  dee4b3994c81ec2e5aecfe86569c36b720f8fd0a9c04581dc96585edb275afdf
ref/research/data/negative_control_round5_recover.json  /rows/41  f97b36c3daf6bf5f4a62b97995a7e0089a056b9982b593a274fde431d9d484dd
data/agents/round5/5KXV/final.pdb  whole PDB file  d8938c1bf628f2b009d9907cf41c8591a31b74a74359326d8c4816335e25d732
ref/research/data/negative_control_round2_enrolled.json  /entries  02fc974da9d1f8a2d8fb3c496c13196c200b31d182f1b7323cb25dcc59cbe7da
ref/research/negative_control_round3_preregistration.md  B2, REFMAC5 NCYC 0  f49d3c224d2a501929f7bd0c94fcea8c9f1eefb4574c64ced6d47293c864c20b
ref/research/negative_control_round9.md  J3, rounds 3–8 ISOT default  0a4778bc67c24593c787d4cde7db673de25348f79d89a0c69494382fbf35573b

## Slide 9

Each distance is a raw, unsuperposed RMSD of paired unmasked Cα atoms against the deposited model in its original coordinate frame. The two pair counts describe separate comparisons. The perturbed value comes from the historical Round 4 record and the agent endpoint from Round 5. Each R-free offset is final minus deposited within the named scoring method, in fractional units. Negative values favor the final model on that score. The methods share inputs. Gemmi uses bin rescaling. The zero-cycle REFMAC score uses isotropic displacement parameters (ISOT). The final PDB matches its archived SHA-256. The original perturbed coordinate file remains unlocated in the searched caches, so these values describe the archived run. A small coordinate difference can coexist with less agreement on held-out reflections.

ref/research/data/negative_control_round4_recover.json  /rows/8  dee4b3994c81ec2e5aecfe86569c36b720f8fd0a9c04581dc96585edb275afdf
ref/research/data/negative_control_round5_recover.json  /rows/30  f97b36c3daf6bf5f4a62b97995a7e0089a056b9982b593a274fde431d9d484dd
data/agents/round5/3ZOJ/final.pdb  whole PDB file  9034434c60a5e8e1fbdd4623a5395baa415c1a6b3e744d8d8a8a488a43c5ee33
ref/research/data/negative_control_round2_enrolled.json  /entries  02fc974da9d1f8a2d8fb3c496c13196c200b31d182f1b7323cb25dcc59cbe7da
ref/research/negative_control_round3_preregistration.md  B2, REFMAC5 NCYC 0  f49d3c224d2a501929f7bd0c94fcea8c9f1eefb4574c64ced6d47293c864c20b
ref/research/negative_control_round9.md  J3, rounds 3–8 ISOT default  0a4778bc67c24593c787d4cde7db673de25348f79d89a0c69494382fbf35573b

## Slide 10

Each distance is a raw, unsuperposed RMSD of paired unmasked Cα atoms against the deposited model in its original coordinate frame. The two pair counts describe separate comparisons. The perturbed value comes from the historical Round 4 record and the agent endpoint from Round 5. Each R-free offset is final minus deposited within the named scoring method, in fractional units. Negative values favor the final model on that score. The methods share inputs. Gemmi uses bin rescaling. The zero-cycle REFMAC score uses isotropic displacement parameters (ISOT). The final PDB matches its archived SHA-256. The original perturbed coordinate file remains unlocated in the searched caches, so these values describe the archived run. The enrollment record lists 0.87 Å. The agent measured the input data to 0.902 Å. The final PDB reports a high-resolution limit of 0.90 Å for refinement (REMARK 3). The cached input MTZ was lost during the run. Later steps used amplitudes and flags carried through an earlier PHENIX output.

ref/research/data/negative_control_round4_recover.json  /rows/6  dee4b3994c81ec2e5aecfe86569c36b720f8fd0a9c04581dc96585edb275afdf
ref/research/data/negative_control_round5_recover.json  /rows/28  f97b36c3daf6bf5f4a62b97995a7e0089a056b9982b593a274fde431d9d484dd
data/agents/round5/5XS6/final.pdb  whole PDB file  9a28e57a8ca20566a1252a36300490c0d323b850565a1eed4dca671ad0c5193b
ref/research/data/negative_control_round2_enrolled.json  /entries  02fc974da9d1f8a2d8fb3c496c13196c200b31d182f1b7323cb25dcc59cbe7da
ref/research/negative_control_round3_preregistration.md  B2, REFMAC5 NCYC 0  f49d3c224d2a501929f7bd0c94fcea8c9f1eefb4574c64ced6d47293c864c20b
ref/research/negative_control_round9.md  J3, rounds 3–8 ISOT default  0a4778bc67c24593c787d4cde7db673de25348f79d89a0c69494382fbf35573b
data/agents/round5/5XS6/decisions.md  Line 52 and Step 6  bdc7df46c87d0d655b3d8b658f95bff3cca36ef97297943a4072f4dd6fe2a95b

## Slide 11

Each distance is a raw, unsuperposed RMSD of paired unmasked Cα atoms against the deposited model in its original coordinate frame. The two pair counts describe separate comparisons. The perturbed value comes from the historical Round 4 record and the agent endpoint from Round 5. Each R-free offset is final minus deposited within the named scoring method, in fractional units. Negative values favor the final model on that score. The methods share inputs. Gemmi uses bin rescaling. The zero-cycle REFMAC score uses isotropic displacement parameters (ISOT). The final PDB matches its archived SHA-256. The original perturbed coordinate file remains unlocated in the searched caches, so these values describe the archived run. These signed offsets do not establish significance. The three scoring conventions can disagree even when the measured coordinates are close.

ref/research/data/negative_control_round4_recover.json  /rows/14  dee4b3994c81ec2e5aecfe86569c36b720f8fd0a9c04581dc96585edb275afdf
ref/research/data/negative_control_round5_recover.json  /rows/36  f97b36c3daf6bf5f4a62b97995a7e0089a056b9982b593a274fde431d9d484dd
data/agents/round5/6F1O/final.pdb  whole PDB file  0a2feb7fa540827658de92b0e260f1cd858a71223c091de733be25adec143375
ref/research/data/negative_control_round2_enrolled.json  /entries  02fc974da9d1f8a2d8fb3c496c13196c200b31d182f1b7323cb25dcc59cbe7da
ref/research/negative_control_round3_preregistration.md  B2, REFMAC5 NCYC 0  f49d3c224d2a501929f7bd0c94fcea8c9f1eefb4574c64ced6d47293c864c20b
ref/research/negative_control_round9.md  J3, rounds 3–8 ISOT default  0a4778bc67c24593c787d4cde7db673de25348f79d89a0c69494382fbf35573b

## Slide 12

Each distance is a raw, unsuperposed RMSD of paired unmasked Cα atoms against the deposited model in its original coordinate frame. The two pair counts describe separate comparisons. The perturbed value comes from the historical Round 4 record and the agent endpoint from Round 5. Each R-free offset is final minus deposited within the named scoring method, in fractional units. Negative values favor the final model on that score. The methods share inputs. Gemmi uses bin rescaling. The zero-cycle REFMAC score uses isotropic displacement parameters (ISOT). The final PDB matches its archived SHA-256. The original perturbed coordinate file remains unlocated in the searched caches, so these values describe the archived run. This crystal model covers the OMP decarboxylase domain of human UMP synthase. The scoring methods use different scaling and displacement-parameter conventions.

ref/research/data/negative_control_round4_recover.json  /rows/5  dee4b3994c81ec2e5aecfe86569c36b720f8fd0a9c04581dc96585edb275afdf
ref/research/data/negative_control_round5_recover.json  /rows/27  f97b36c3daf6bf5f4a62b97995a7e0089a056b9982b593a274fde431d9d484dd
data/agents/round5/6ZWY/final.pdb  whole PDB file  f869ff805a1f648cef58bbadbf2f40755cb8dff54116a9ff576d16e17fc3004e
ref/research/data/negative_control_round2_enrolled.json  /entries  02fc974da9d1f8a2d8fb3c496c13196c200b31d182f1b7323cb25dcc59cbe7da
ref/research/negative_control_round3_preregistration.md  B2, REFMAC5 NCYC 0  f49d3c224d2a501929f7bd0c94fcea8c9f1eefb4574c64ced6d47293c864c20b
ref/research/negative_control_round9.md  J3, rounds 3–8 ISOT default  0a4778bc67c24593c787d4cde7db673de25348f79d89a0c69494382fbf35573b

## Slide 13

Each distance is a raw, unsuperposed RMSD of paired unmasked Cα atoms against the deposited model in its original coordinate frame. The two pair counts describe separate comparisons. The perturbed value comes from the historical Round 4 record and the agent endpoint from Round 5. Each R-free offset is final minus deposited within the named scoring method, in fractional units. Negative values favor the final model on that score. The methods share inputs. Gemmi uses bin rescaling. The zero-cycle REFMAC score uses isotropic displacement parameters (ISOT). The final PDB matches its archived SHA-256. The original perturbed coordinate file remains unlocated in the searched caches, so these values describe the archived run. The coordinate comparisons only cover positions paired to the deposit in each state. A low RMSD does not describe local ligand or solvent density.

ref/research/data/negative_control_round4_recover.json  /rows/20  dee4b3994c81ec2e5aecfe86569c36b720f8fd0a9c04581dc96585edb275afdf
ref/research/data/negative_control_round5_recover.json  /rows/42  f97b36c3daf6bf5f4a62b97995a7e0089a056b9982b593a274fde431d9d484dd
data/agents/round5/7OYN/final.pdb  whole PDB file  af381f2a235723f0fda935fb57e9da95b30dd5c6b31a213d2ef58d52d6622a0f
ref/research/data/negative_control_round2_enrolled.json  /entries  02fc974da9d1f8a2d8fb3c496c13196c200b31d182f1b7323cb25dcc59cbe7da
ref/research/negative_control_round3_preregistration.md  B2, REFMAC5 NCYC 0  f49d3c224d2a501929f7bd0c94fcea8c9f1eefb4574c64ced6d47293c864c20b
ref/research/negative_control_round9.md  J3, rounds 3–8 ISOT default  0a4778bc67c24593c787d4cde7db673de25348f79d89a0c69494382fbf35573b

## Slide 14

Use 3ZOJ as the counterexample and 2VXN for scoring sensitivity. The companion claim table links slide numbers to evidence, denominators and limitations.
