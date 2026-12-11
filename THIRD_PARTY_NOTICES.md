# Third-party notices

This file records provenance and upstream reuse constraints; it is not a repository-wide license
and grants no additional rights. The root `LICENSE` (BSD-3-Clause, code) and `LICENSE-DOCS.md`
(CC-BY-4.0, documentation/schema/authored records) cover repository-owned content only; nothing
listed in this file is licensed by them.

## Informational beta distribution

The beta wheel and source archive ship repository-owned Python code and the
complete owned synthetic pair and job fixtures under `protstruct_review/examples/`.
They do not ship deposited coordinate/reflection data, upstream agent archives,
PHENIX/CCP4 binaries or licensed sources, restraint dictionaries, Probe source,
the local documentation mirror, or retained native scientific evidence.
Optional replay requires the user to supply a complete supported evidence bundle
whose manifest digest is checked; the supplied files retain their original
provenance and terms. Dependencies such as NumPy, Pydantic, PyYAML and the optional
MCP SDK retain their respective licenses and are installed separately.

## PHENIX documentation

No PHENIX documentation mirror is included in the repository. `ref/download_phenix_docs.sh` can
create an ignored local cache from <https://phenix-online.org/documentation/> for users who are
authorized to do so. The cache is deliberately excluded from version control and release contents.

PHENIX publishes license terms at <https://phenix-online.org/license>. Those terms treat associated
online or electronic documentation as part of the licensed software and restrict distribution.
Consequently, a locally created cache must not be assumed to be covered by the repository's
licenses and must not be published or redistributed without appropriate authorization.
Preserve all upstream copyright and proprietary notices.

## wwPDB archive materials

The wwPDB usage policy at <https://www.wwpdb.org/about/usage-policies> makes data files in the PDB
archive available under the CC0 1.0 Universal Public Domain Dedication and encourages attribution
to the original structure authors. RCSB PDB gives entry-level citation guidance at
<https://www.rcsb.org/pages/policies>.

CC0 applies only when a committed artifact can be traced to the PDB archive. It must not be used as
a blanket conclusion for transformed agent outputs or third-party examples bundled with software.
See `data/README.md` and the machine-checked `data/pdb_mtz/fixture_provenance.yaml` for the current
file-level record. Rights-unknown legacy fixtures were removed rather than being assigned an
inferred license.

## Tool outputs and publications

Evaluation records, logs, figures, and reports may quote or derive measurements from PHENIX, CCP4,
wwPDB, journal articles, and other tools. Their inclusion does not relicense the underlying tools,
documentation, publications, or deposited data. Retain source identifiers and citations when
reusing those records.

## Probe source for the T05 observation build

`ref/research/data/probe_835c2c63_source/` contains the unchanged, bounded
build-source closure from `rlabduke/probe` commit
`835c2c63dd14b8c30599900b07c2296925cc933c`, under Apache License 2.0. Its upstream
`LICENSE.txt`, `README.probe.txt` and source notices are retained. See the
directory's `PROVENANCE.md` and `SOURCE_SHA256SUMS` for scope and exact file
identities. The repository-owned observer include and transformation are kept
separately; generated modified sources carry a modification notice. No installed
vendor binary or licensed PHENIX installation files are distributed here.
