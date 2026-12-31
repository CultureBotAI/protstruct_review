# Where did the missing free rows go?

Plan for #2194. The [ten-pair panel](matched_panel_2026-12-30.md) reports 110 fewer usable free rows than the model header for 3KOI. For 1CBW the header count is unknown. These are existing observations. This audit asks what the archived files can explain before any refinement.

## Predictions and stopping rules

I expect the number of raw rows marked free in 3KOI to fall short of the header even before checking amplitudes and uncertainties. The alternative is that the usability filter alone accounts for the gap, or that both stages contribute. Decompose the signed difference exactly into raw free minus header and usable free minus raw free. If the raw count disagrees, a filter alone cannot explain the result. If the raw count agrees, identify the excluded rows and their individual defects before attributing the numerical gap. An unavailable header yields no discrepancy estimate. For 1CBW I expect the inventory to establish only the deposited population. Report any other explicit count fields separately.

## Fixed inputs and accounting

Use only the coordinate and structure-factor files of the ten published partners, pinned by the panel evidence. Start with one full 3KOI run, check the saved counts and digests, then replay that case with the rest. No network requests, parameter fits, score comparisons or coordinate changes. Cost is a linear pass over ten small local datasets. This census answers an accounting question. It has no statistical power to estimate prevalence, performance or treatment effects.

- Reproduce the panel's chosen observation and uncertainty columns, the status-based work and free sets, the model header and the signed difference. Reject identity, digest, row-count or membership inconsistencies. Count every status including missing and unrecognized tokens.
- Split work and free separately by finite observation and finite positive uncertainty. Record mutually exclusive rejection reasons, preserving combinations. Keep zero and negative finite observations visible. Report exact repeated indices and overlaps. Do not merge symmetry or Friedel mates or collapse duplicate rows into unique counts.
- Inventory explicit independent free-flag columns if present. Compare their raw codes against status without assigning meaning to a code by frequency. Describe model resolution limits and work/free coverage in the original cell. Do not use resolution as a new exclusion. Hash the sorted signed Miller triples for each population so a later comparison can test membership.
- A second implementation must reproduce the work and free memberships from the original bytes. Any disagreement blocks interpretation. Full counts alone cannot identify the original refinement program's test set. Leave all ten entries on hold for historical membership and provenance review, with U06 and the prospective study unchanged.
