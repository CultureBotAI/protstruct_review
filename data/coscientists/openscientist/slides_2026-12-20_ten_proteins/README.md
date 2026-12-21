# What changed during refinement?

[Editable PowerPoint](presentation.pptx) · [PDF](presentation.pdf) · [Speaker notes](notes.md) · [Slide overview](overview.png) · [Publication evidence table](claims.csv)

The talk follows the starting model of ribonuclease Sa (1SAR) to its
packaged Round 4 coordinates. A separate reporting pilot shows why the
reflection counts matter. The remaining examples ask how well a model
returns to a deposited structure and how the choice of scoring method
affects the answer.

| Slides | Proteins | Comparison |
| --- | --- | --- |
| 2–4 | 1SAR | Paired coordinate movement, historical reports and a separate reflection audit |
| 5 | 7R2H and 6Q01 | Two Round 4 protocol controls and the historical recovery criterion |
| 6 | 2VXN | The same pair of models scored under different conventions |
| 7–13 | 5KXV, 3ZOJ, 5XS6, 6F1O, 6ZWY and 7OYN | Raw distances to the deposit for the perturbed and final models, then final minus deposited R-free |

All six selected agent endpoints were closer to the deposited Cα positions.
All three methods gave a lower R-free than the deposit for four of the six.
They gave a higher value for 3ZOJ and disagreed for 6F1O. The examples
illustrate contrasting outcomes among 22 development controls. Estimating
a success rate requires prospective sampling.

## Reading the claim table

Each of the 67 rows gives the claim, slide, subject, comparison, available
population, interpretation limit and source locators. Where several sources
support one claim, their SHA-256 values appear in the same order, separated
by vertical bars. The table distinguishes historical reports, operational
checks and paired coordinate measurements. It identifies missing denominators
and limits the scope of comparisons between methods.

The two raw distances use separate sets of unmasked Cα pairs against the
deposit. The available summaries cannot substitute for the original
perturbed files in a fresh replay. A negative R-free offset favors the final
model on the named score. The historical methods share inputs and differ in
scaling or displacement-parameter treatment. The 1SAR R7 coordinates remain
unavailable. The [December 14 presentation](../slides_2026-12-14_ten_cases/README.md)
preserves the earlier selection and its provenance.

## Reproduce the edition

From the repository root use Python 3.12, LibreOffice with `soffice` on PATH,
Arial and Poppler's `pdftoppm`. The presentation dependency goes in a separate
directory. Choose new output paths for each build.

```bash
uv sync --locked --extra benchmark --extra slides
mkdir -p .temp
uv pip install --python .venv/bin/python --target .temp/talk-tools --only-binary :all: python-pptx==1.0.2
builder=scripts/adhoc/final_ten_protein_deck_2026_12_20.py
env PYTHONPATH="$PWD/.temp/talk-tools" .venv/bin/python "$builder"
env PYTHONPATH="$PWD/.temp/talk-tools" .venv/bin/python "$builder" --pilot --output .temp/talk-pilot
env PYTHONPATH="$PWD/.temp/talk-tools" .venv/bin/python "$builder" --output .temp/talk-final
cmp .temp/talk-final/claims.csv data/coscientists/openscientist/slides_2026-12-20_ten_proteins/claims.csv
.venv/bin/python scripts/test_final_ten_proteins.py
```

The 5KXV pilot produced one slide and six claims through the full export path.
The complete export contains 14 slides with editable text, bars and speaker
notes. The [claim builder](../../../../scripts/adhoc/ten_protein_claims_2026_12_20.py) rechecks
archived source digests. The tests verify this edition's file digests and
inspect the presentation XML without launching a renderer. Regenerated
office files can differ in metadata and font rendering. Compare the
claim table and inspect the rendered pages before using a new build.
