# Failed T05 attempts 01 and 02: helper and plan provenance

`2026_12_06_t05_failed_attempts01_02.index.json` maps each execution-time helper
and plan path to its exact retained bytes. For each attempt, combine the eight
`common_sources` entries with its three `attempt_sources` entries. Identical
repository files are referenced directly; changed helpers and plans use the
existing nonexecuted `.source` archives. The shared old PHENIX capture source is
stored once for both attempts. No unchanged bytes or licensed vendor sources are
duplicated by this index.

The 2026-12-08 package import adaptations changed the current observer and
native-population helpers. Their common-source mappings now resolve to exact
archives under `t05_common_2026_12_06/scripts/`, preserving the original logical
paths and execution-time hashes for every attempt that uses these sources.

The index binds both failed manifests, their execution base commit and `uv.lock`,
and the source-manifest hashes of the original canonical pre-execution snapshots
8198 and 8201. Those coordination directories are local retained evidence, not
files supplied by a fresh clone. Their original snapshot and tool receipts
record the execution sequence; this later publication and its hashes do not
independently prove pre-execution chronology.

Both attempts remain **failed**. Applying a later corrected helper to old bytes
does not promote either original receipt or rewrite its outcome. This is a
helper/plan map, not a replacement for attempt manifests, raw outputs, source
closure, compiler, build or tool-identity receipts. Native re-execution requires
the corresponding licensed/local tools and a fresh separately identified output
root; archival sources must not be executed against an accepted or failed root.

The retained snapshot recipes and command notes are also preserved here,
with their exact byte hashes in the index:

- `2026_12_06_t05_preexecution_snapshot.sh.source`
- `2026_12_06_t05_attempt02_snapshot.sh.source`
- `2026_12_06_t05_start_attempt01.invocation.txt`
- `2026_12_06_t05_start_attempt02.invocation.txt`

The attempt02 command note contains a transcription error in `--observer-build`:
it names build attempt02, although the retained request, invocation results and
build receipt bind the single accepted observer build attempt01. The original
note and hash remain unchanged. See
`2026_12_06_t05_attempt02_invocation_correction.md` for the source-backed correction.
The note is a retained command transcription, not exact process attestation;
correcting its description does not add a build, rerun or chronology proof.

Future attempts require their own source mapping and identities. If a currently
identical repository helper later changes, preserve these execution-time bytes
in a separate archive and update the retained-path mapping without changing the
historical hash. Do not rename, delete or silently repoint the existing archives.
This static index authorizes no native execution.
