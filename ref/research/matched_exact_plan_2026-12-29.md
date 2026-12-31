# Prioritize identical protein sequences

Addendum to the [first search](matched_panel_plan_2026-12-29.md) for #2187. The owner requested identical sequences after the first screen had begun. Preserve the original screen as a secondary comparison. Its first positive was a lysozyme variant bound to an antibody. The primary display will use exact pairs first. Report fewer than ten exact matches if necessary and label any close matches separately. Do not count any accession twice in the primary display.

## What counts as identical?

Use the full deposited polymer on the two matched author chains. Require the same UniProt accession and exactly the same ordered sequence of standard monomers from mmCIF `_entity_poly_seq`, including unmodeled residues and tags. Reject unknown, alternative or modified monomers. Verify unique consecutive positions from one, compare the translated sequence to the canonical mmCIF sequence and the PDBe string, and save its length and SHA-256. Require all aligned observed amino acids to agree. Retain the original coverage, superposition, validation, diffraction and exclusion rules. A different PDB entry with at least 0.50 Å resolution separation is required. Exclude entries flagged as alternative models of one another. Distinct depositions and resolution limits alone cannot establish independent data collection. Check provenance before any experimental comparison.

## Search and stopping rule

1. Search PDBe for X-ray protein entries at ≤1.00 Å and 1.50–3.50 Å in the families below. Match whole entity sequences within each UniProt accession. Require reported free R for both at discovery. Use the first plan's UniProt order, then these additional accessions in order if needed.

   `P00760 P61823 P02185 P15121 P00441 P00921 P0ACJ8 P00644 P0A9Q7 P0A7Y4 P0A6F5 P02769 P68082 P00651 P00766 P00711 P00800 P0ABQ4 P00974 P61626 P62988 P00648 P0A7E1 P0A7V0 P0A9M8 P0ABK5 P0ABT2 P0AEX9 P0A6T1 P0A6Y8`

2. For each candidate partner use the highest-resolution matching reference, breaking ties by lower reported free R and then accession. Prefer an eligible original reference for that family if it has the exact sequence. Keep all 27 reserved IDs out of the partner pool. Only a planned original reference may reuse a reserved ID. Require a nonnegative PDBe model quality for ranking partners. Use the original low-quality, high-free-R, accession ordering. Retain the first five distinct candidates per family. Limit the extension to 60 attempted pairs. Stop at ten passing families. Record unresolved shortfalls.
3. Check coordinates, reports and reflection evidence on disk. For new references require the model and validation report to agree on accession and resolution. Record hashes as for partners. Run a single new exact pair through the whole process and verify persisted evidence before expanding. No live treatment, refinement, held-out admission, outcome analysis, change to U06 or replacement of the original study controls. Treat attempted accessions in **both** searches as development exposures.

The first search sorts the raw numeric PDBe field, which included negative values. A negative value has no established quality interpretation here. It supplied no evidence of a need for refinement. The additional search removes these values before ranking. Both require independent verification of the wwPDB percentile and a local flag.
