# Ten protein refinement examples

This 14-slide presentation opens with ribonuclease Sa (1SAR). It follows the actual starting coordinates to the packaged Round 4 model, shows the historical fit trajectory, and examines reflection retention in a separate reporting pilot. Two recovery controls and a scoring-convention comparison come next. Six archived agent recoveries close the series.

[Presentation PDF](rendered/presentation.pdf) · [Speaker notes and exact source records](rendered/notes.md) · [Slide overview](rendered/contact_sheet.png)

| Example | Comparison |
| --- | --- |
| 1SAR | Actual START to packaged R4 coordinates, historical fit reports, and a separate PHENIX pilot |
| 7R2H and 6Q01 | Two Round 4 protocol controls with different outcomes under the recorded recovery rule |
| 2VXN | Sensitivity of R-free differences to the REFMAC displacement-parameter convention |
| 5KXV, 3ZOJ, 5XS6, 6F1O, 6ZWY and 7OYN | Historical Round 4 perturbed and Round 5 agent-final Cα positions, each compared to the deposit, plus final-minus-deposited R-free |

The six added controls were selected from an enrolled cohort of 22 structures at 0.79–1.00 Å. The selection illustrates different scoring outcomes. A success rate for refinement in general would require a different sampling design. The six endpoint PDB hashes match their Round 5 records. Their deposited protein identities were checked against the model hashes in the [Round 2 enrollment](../../../../ref/research/data/negative_control_round2_enrolled.json). The comparison design is described in the [Round 5 preregistration](../../../../ref/research/negative_control_round5_preregistration.md).

All six agent endpoints had smaller raw, unmasked Cα RMSD to the deposit than their perturbed counterparts. Four had lower R-free than the deposit under all three scoring methods. In 3ZOJ all three offsets were positive, and in 6F1O the methods disagreed on the sign. Each case slide shows the reference and atom counts beside the distances. The notes describe the estimators and identify the archive rows.

The exact perturbed models were unavailable in the project and cache locations searched. The available deposited coordinates matched all six enrollment hashes. Only the 5KXV cached reflection file matched its enrollment hash byte for byte. Re-exporting the slides reproduces the presentation from archived measurements. A new native refinement would require a separately identified starting model and reflection data.

## Reproduce the presentation

Use the checkout at this presentation's revision. The scientific source records and 1SAR panel originate at `1ff75b652301fb95b4640d76510737ac4c3a0eef`. Notes identify source files, JSON rows and SHA-256 digests. The export receipt records the slide order, authored inputs, renderer versions and delivered file hashes.

Run these commands from the repository root. Choose a new output directory for each export.

```bash
uv run --locked --extra benchmark --extra slides -- python scripts/adhoc/build_ten_case_deck_2026_12_14.py --check-only
uv run --locked --extra benchmark --extra slides -- python scripts/adhoc/build_ten_case_deck_2026_12_14.py --export .temp/ten-case-export
uv run --locked --extra benchmark -- python scripts/adhoc/build_ten_case_deck_2026_12_14.py --verify data/coscientists/openscientist/slides_2026-12-14_ten_cases/rendered
```

The same builder accepts `--pilot` with each action to export or verify 5KXV alone.

## Preparation time for the initial M1 edition

On 15 December 2026 UTC, the first recorded M1 work checkpoint was 05:36:19. The 5KXV page first passed independent agent review at 05:43:21, seven minutes later. That interval includes worktree and dependency setup, parallel authoring and review, and a second render after two findings about the slide wording. The first one-page export took 15.88 seconds and the revised export took 5.68 seconds.

Review of the integrated edition prompted a third 5KXV export to label the REFMAC convention. The reviewer accepted that pilot at 05:47:02 and the complete deck at 05:47:46, 11 minutes 27 seconds after the first checkpoint. That 14-page render took 12.92 seconds. A subsequent export with revised source citations and verifiable PNG receipts took 6.87 seconds and produced the same 14 slide images. The reviewer verified that delivery at 05:52:38, 16 minutes 19 seconds after the first checkpoint. The underlying archive search preceded this interval. Repository-wide checks and the subsequent M5 review and corrections took place afterward. These measurements describe parallel agent work on a prepared archive. Human review of an unfamiliar dataset and a new native refinement each need a separate time budget.

For a native-run comparison, transketolase (5XS6) has two measured wall times. Its first two sequential PHENIX invocations took 72 and 107 minutes, or 2 hours 59 minutes together. The historical agent completed five invocations in total. The six archives provide no complete per-protein wall-time series or analyst time sheets. [Run durations](../../../../data/agents/round5/5XS6/decisions.md) · [Run accounting](../../../../data/agents/round5/5XS6/transcript.md)
