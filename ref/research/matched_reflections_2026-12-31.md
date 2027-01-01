# Which free reflections can we account for?

[3KOI](data/matched_reflections_2026-12-31/3KOI.json) has a shortfall of 110 usable free rows relative to the model header. **109 of those rows are already absent from the count marked free in the structure-factor file.** The model reports 1,500. The file has 1,391 marked free. Its last row, number 27,780, is the origin (0, 0, 0), with zero amplitude and zero uncertainty. The positive-uncertainty rule removes that row, leaving 1,390. The model also reports 29,472 observed reflections, more than the entire deposited table. The files do not identify the historical test set or explain the difference in reported counts.

[1CBW](data/matched_reflections_2026-12-31/1CBW.json) has 3,221 usable free rows. The model gives an overall percentage of 10.0 and leaves the overall count unknown. The count of 261 applies only to the 2.60–2.69 Å shell. Neither field supplies an exact overall count. Keep the difference unknown.

## Ten partner inventories

This offline audit for #2194 follows the [registered plan](matched_reflection_plan_2026-12-31.md) and the [matched panel](matched_panel_2026-12-30.md). The links below give the per-entry records. SF rows count all records in the structure-factor table. Work and free use the deposited status tokens `o` and `f`. Other counts every remaining status. Usable requires a finite measured amplitude and a finite, strictly positive uncertainty. The sign of a finite amplitude does not exclude it. Header gives the overall free count from the coordinate model.

| Partner | SF rows | Raw work | Usable work | Raw free | Usable free | Header | Other |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [9P67](data/matched_reflections_2026-12-31/9P67.json) | 20004 | 18919 | 18919 | 969 | 969 | 969 | 116 |
| [3KOI](data/matched_reflections_2026-12-31/3KOI.json) | 27780 | 26389 | 26389 | 1391 | 1390 | 1500 | 0 |
| [3I29](data/matched_reflections_2026-12-31/3I29.json) | 11886 | 11305 | 11305 | 581 | 581 | 581 | 0 |
| [1BZQ](data/matched_reflections_2026-12-31/1BZQ.json) | 25796 | 24482 | 24115 | 1314 | 1298 | 1298 | 0 |
| [4NXA](data/matched_reflections_2026-12-31/4NXA.json) | 17750 | 16461 | 16461 | 889 | 889 | 889 | 400 |
| [2NVC](data/matched_reflections_2026-12-31/2NVC.json) | 32227 | 30631 | 30631 | 1596 | 1596 | 1596 | 0 |
| [3ECV](data/matched_reflections_2026-12-31/3ECV.json) | 44670 | 40617 | 40617 | 4053 | 4053 | 4053 | 0 |
| [4DJ5](data/matched_reflections_2026-12-31/4DJ5.json) | 22738 | 21572 | 21572 | 1166 | 1166 | 1166 | 0 |
| [1CBW](data/matched_reflections_2026-12-31/1CBW.json) | 32244 | 29023 | 29023 | 3221 | 3221 | unknown | 0 |
| [5HJE](data/matched_reflections_2026-12-31/5HJE.json) | 179566 | 147356 | 147356 | 7810 | 7810 | 7810 | 24400 |

Eight usable free counts agree with the model headers. Three checks show why this does not establish membership.

- For 1BZQ, 16 free rows and 367 work rows lack usable amplitude and uncertainty values. Only the usable free count agrees with the header.
- In 9P67 the explicit flag column assigns code zero to 969 free rows and nine rows with status `x`. Using that code alone changes the raw population. The audit preserves both columns.
- For 2NVC and 5HJE, respectively two and fourteen usable free rows have computed spacings below the reported high-resolution limit. These strict comparisons use the deposited SF cell and the literal model limits. Rounding can matter. No resolution filter was added.

## Reproduce and interpret

The [panel table](data/matched_2026-12-30/matched_panel.tsv) links the original inputs. For each partner, verify both model and diffraction file digests against the [frozen evidence](data/matched_2026-12-30/matched_evidence.jsonl). Gemmi repeats the original inventory and calculates spacings. A separate BioPython parser checks the multiset of signed indices for every raw status, then the usable work and free memberships. Both read the same archive bytes. All ten agreed. No exact repeated indices or raw work/free overlaps occurred. Membership digests are SHA-256 over numerically sorted signed Miller triples, one ASCII `h,k,l` line per row including the final newline. Retain multiplicity and signs.

Use the locked Python 3.12 benchmark environment. The first command checks the published arithmetic and prints the table. The second regenerates every JSON record in memory from the local uppercase `XXXX.cif` and `XXXX-sf.cif` files and compares it byte for byte. The audit script accepts `--case 3KOI` for a single case or defaults to the panel. Supply an existing private output directory for a fresh run.

```sh
P=.venv/bin/python
V=scripts/adhoc/verify_matched_reflections_2026_12_31.py
"$P" "$V"
"$P" "$V" --cache "$S"
"$P" scripts/adhoc/matched_reflections_2026_12_31.py --cache "$S" --out "$D" --case 3KOI
```

A future comparison needs a trustworthy historical index list and documented conventions for symmetry, Friedel mates, status and resolution boundaries. Keep all ten on hold for that check. This inventory provides no basis to regenerate flags, infer historical assignments, change U06 or enroll a case. No PHENIX job ran. These counts describe archive files and the panel filter.
