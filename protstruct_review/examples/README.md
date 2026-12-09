# Owned informational examples

These complete small bundles are synthetic coordinates and fabricated jobs;
they are not depositions, real proteins, or PHENIX executions. The score 999
in the successful job is a fabricated claim, not a coordinate measurement.

The `pair/` files are byte-identical to the three input files in
`data/examples/assessment_2026-12-08/`. The two `owned-*` bundles preserve the
input bytes of `data/examples/retained_job_2026-12-08/owned-*/`. Previously
generated reports are deliberately omitted so each caller exercises the actual
installed reader. The package does not modify those canonical repository files.

Use `protstruct-review examples ./owned-examples` to copy these resources into
a new directory. The copy includes `SHA256SUMS.json`; keep every descriptor,
source, coordinate, data and evidence file together. The descriptors' local
`evidence_root: "."` needs no checkout or installation path.

The code license is BSD-3-Clause. These authored fixtures and this document are
CC-BY-4.0; cite the project's `CITATION.cff`.
