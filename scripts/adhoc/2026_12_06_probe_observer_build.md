# Observer build 8189 helper provenance

This package was added retrospectively for issue #1907. The accepted build used
the exact Python source preserved in
`source_history/2026_12_06_probe_observer_build.py.source`, with the invocation
preserved in `source_history/2026_12_06_probe_observer_build.invocation.txt`.
These nonexecuted archives retain historical paths as data. They must not be
executed against, or used to overwrite, the accepted evidence root.

The portable `2026_12_06_probe_observer_build.py` wrapper was **not** used for
build 8189. Its future CLI delegates to the existing product build helper with a
repository-derived source closure and explicit `--output-dir` and `--compiler`
arguments. It does not install a compiler, run a scientific measurement or build
on import. Existing helper checks require a fresh destination and bind build
inputs and outputs. Use `--help` to inspect the interface without building.

The accepted historical binary SHA-256 is
`56667ad866d2d0b270ab407229b199a7e1d1899e4b49c551b2669fd73ad2eabe`,
the product helper SHA-256 is
`070003e008a24d825326006ff6adaec14116bbeb9f336a4949612fd6bfb0c4a6`,
and the observer include SHA-256 is
`857a8e2435a5551b02b032b9c6c7c84c52157a0238a0709db8a11310c80ed732`.
The original invocation log, build receipt, sources and outputs remain under the
canonical root's `.orchestration/evidence/8189-observer-build-attempt01/` and
`.orchestration/evidence/8167-1006-native-population-integration/`.
Later archival copies and hashes do not prove pre-execution chronology, and no
claim is made that a future build will reproduce the same executable hash.
