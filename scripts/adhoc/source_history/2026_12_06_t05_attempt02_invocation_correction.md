# Attempt02 command transcription correction — 2026-12-06

Issue #1913 records a factual error in the retained command note
`2026_12_06_t05_start_attempt02.invocation.txt`. Its `--observer-build` value ends
in `8189-observer-build-attempt02/build.json`. The retained execution material
instead binds the accepted `8189-observer-build-attempt01` observer build, reused
for this attempt. There was only one accepted build; this correction does not
describe another build or native rerun.

The original command note is preserved byte-for-byte, including the error, at
SHA-256 `78c868c0196f02134d47284158f2941ad6dc0b1bf1318c0eed26556b23f0b2d8`.
It is a transcribed command note, not an exact process-attestation record. The
static failed-attempt index annotates this limitation and links this correction
without replacing the historical note.

Within
`data/coscientists/openscientist/retained_1sar_t05_population_2026_12_06_attempt02/`,
the relevant retained sources are:

- `standalone-request.json`, field `observer.path`;
- `standalone/observer-contact/result.json`, field `argv[0]`;
- `standalone/observer-count/result.json`, field `argv[0]`;
- `observer-build/build.json`, the retained build receipt.

They bind the executable ending in
`8189-observer-build-attempt01/probe-observer`, with SHA-256
`56667ad866d2d0b270ab407229b199a7e1d1899e4b49c551b2669fd73ad2eabe`.
The original canonical snapshot `.orchestration/evidence/8201-t05-preexecution/`
also retains the build-attempt01 material. That coordination directory is local
evidence and is not supplied by a fresh clone.

This dated clarification reports the retained identities; it does not rewrite
the failed manifest, repair the failed attempt, create stronger process
attestation, or turn retrospective publication into pre-execution chronology
proof. Attempt02 remains failed, and all original records remain unchanged.
