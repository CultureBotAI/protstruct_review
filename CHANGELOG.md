# Changelog

## 0.1.0b1 — informational reporting beta

- Installable wheel and source archive with a pinned Hatchling build backend.
- Public `protstruct_review.api` and `protstruct-review` CLI for supported PDB
  pairs, explicit retained-job descriptors, and hash-identified offline T05 replay.
- Complete owned synthetic pair and successful/failed job examples, copied to an
  explicit fresh destination without modifying installed resources.
- Optional `agent` extra and `protstruct-review-mcp` stdio launcher, with bytecode
  suppression before package/SDK imports and an explicit launch allowlist.
- Base Python 3.11/3.12 runtime includes NumPy; no development environment,
  Biotite, Gemmi, native tool installation or MCP SDK is required for base reports.
- Historical 1SAR archive import retains missing execution evidence, requested
  parameters and producer-reported header values without promoting them.
- Retained refinement-capture reports share the Python API, CLI and read-only
  MCP route. A registered one-cycle 1SAR pilot has native evidence, corrected
  offline replay and installed acceptance; its reflection-retention failure
  remains explicit.

Reports remain informational. Retained T05 native jobs are validation/preparation,
not completed refinements. The separate refinement pilot establishes a reporting
path, not independent refinement benefit or PHENIX agent-host compatibility.
EVAL→QDS emission/replay and exact Biotite numerical replays remain checkout
workflows. Frozen QDS contracts, historical evidence and scientific
criteria/readiness/outcomes are unchanged.

The initial distribution target is a scoped GitHub prerelease with versioned
artifacts and SHA-256 checksums. A changelog entry does not by itself establish
that an artifact was built, tested, tagged or published; release receipts and
the prerelease assets establish those states.
The publication date comes from the actual release record, not a development date.
