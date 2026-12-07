# Probe population observer v1

This repository-owned include is compiled only into a separate observer build.
The installed standalone and PHENIX Probe binaries are unchanged. The original
28-file source/build/license closure is retained under
`ref/research/data/probe_835c2c63_source/`, from upstream commit
`835c2c63dd14b8c30599900b07c2296925cc933c`. Its `SOURCE_SHA256SUMS` is pinned in
`scripts/onesar_probe_observer.py`. Upstream Apache-2.0 notices remain intact.

`patch_probe_source(bytes)` accepts the exact pinned `probe.c` only. It adds the
separate include and observation calls after source selection, after generated
hydrogen initialization, before command execution, after the native count loop,
and before normal cleanup. It changes no original expression, atom field,
selection, arithmetic, or raw contact/count output. The observer owns a separate
pointer-to-ID registry and a separate sidecar stream.

`build_observer(source_dir, output_dir, compiler)` requires a new output directory
under an existing parent without symlink components or parent traversal. The
caller exclusively owns this output namespace throughout the build. It retains
the original closure, patched translation unit, observer include, compiler
version output, exact compilation argv, stdout/stderr, known compiler-shaping
environment inputs, source/compiler hashes, executable hash and `build.json`.
It compiles the same twelve C translation units and links `-lm`, without adding
optimization flags. It never runs Probe or installs/replaces a binary. Failed
builds remain in their fresh directory with `success: false`.

The caller sets `PROTSTRUCT_PROBE_OBSERVER_TRACE` to an absolute, absent file
under its fresh owned run directory, and uses `LC_ALL=C`. The observer opens
that leaf exclusively without following a leaf symlink. A missing path, repeated
phase, missing parent, write failure or unsupported moving-atom route aborts the
observer. A complete sidecar alone does not establish successful native exit.

## Trace schema

The trace is strict ASCII TSV with a final newline. The first line is
`PROTSTRUCT_PROBE_OBSERVER<TAB>1`. Records occur in this order:

1. `B original`, original `N` rows, `E original visited`.
2. Zero or more `G id parent_id` creation records during hydrogen updating.
3. `B effective`, effective `N` rows, `E effective visited`.
4. For count invocations only: `B count`, count `N` rows, `E count visited`, then
   `C selection_flag native_count visited`.
5. `Z original_count generated_count total_node_rows count_events`.

Every token above is separated by a tab. Each `N` row has these columns:

| Position | Value |
| --- | --- |
| 1 | `N` |
| 2–9 | ID, parent ID, selection flags, property flags, native atom type, native model, native file number, native residue number |
| 10–16 | Hex bytes of native chain, SEGID, hybrid-36 residue token, residue name, atom name, insertion code, alternate location |
| 17–21 | X, Y, Z, occupancy, B factor as C `%a` hexadecimal floating-point strings |
| 22 | Generated marker, `0` or `1` |

Native string capacities are chain 4, SEGID 4, hybrid-36 residue token 4,
residue name 3 and atom name 4 bytes. Their encoding stops at the first NUL and
preserves preceding spaces; it never reads or invents uninitialized padding.
Insertion and alternate-location codes are exactly one native byte. These
fields are native in-memory representations. The separately retained prepared
PDB supplies the actual input fixed-column bytes. Native model/file identifiers
are not silently converted into PDB atom keys.

Original IDs follow the observed initial linked-list traversal. Generated IDs
follow native creation order, and their parent is the original water node
pointer observed at creation. Distinct generated nodes retain distinct IDs even
when all have the same native ` H? ` label. Coordinates remain distinct where
observed. The complete effective population includes original and generated
nodes, including selected atoms that produce no contact. Count cardinality is
checked against every flagged node in the count traversal, not against unique
labels or raw-contact endpoints.

`parse_observer_trace(raw)` rejects malformed/truncated/duplicate phases,
missing nodes or parents, changed parent relationships, invalid generated
constructor identity, count disagreement and missing or inconsistent footers.
It returns `phases`, `generated`, `counts`, the raw SHA-256 and
`complete: true`; it always leaves installed-binary attestation and scientific
comparison admission false. It deliberately does not assign a raw contact row
to one of several generated nodes sharing a label.

## Required external admission checks

The native adapter must additionally retain successful stock and observer
invocations with the same input and supported argv, and prove byte equality of
their raw contact or count output. It must bind the full source closure,
observer/compiler/executable identities, input bytes, argument vectors and
sidecars. This is an instrumented observer observation plus an output-equivalence
check, not evidence that installed-binary internals were directly observed and
not an independent scientific oracle.

The adapter separately checks producer-specific prepared source, target and
denominator keys; generated-node parent/type/selection constraints; and the
supported generated target hydrogen-bond labels. It must not invent prepared
atoms, drop hydrogen-bond rows, infer unique phantom assignments, replace
missing native observations with predictions, or relax the unchanged v1
population contract. All study readiness and execution holds remain in force.

Hermetic tests in `scripts/test_onesar_probe_observer.py` use committed source
bytes, synthetic traces and a mocked compiler transport. They do not execute
Probe, establish stock/observer equality, or replace the later bounded native
canary.
