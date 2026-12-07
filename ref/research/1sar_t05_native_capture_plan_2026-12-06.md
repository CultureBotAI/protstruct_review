# Retained 1SAR T05 population diagnostic plan — 2026-12-06

This is a result-free plan for the one-subject diagnostic authorized under
issue #1006. It tests whether actual producer populations, commands and raw
outputs can be retained and replayed. It does not predict a clashscore or
attribute a difference between pipelines to hydrogen placement, selection or
counting alone.

## Scope and fixed subject

Use only archived START, `data/1sar.pdb`, from
`data/coscientists/openscientist/cdba2c07-daff-4f60-ae96-12452b3a5fbb_artifacts.zip`.
The archive SHA-256 is
`9fc5352284b7ffa7763c633a3eb4d3d0db96b8c25a1be9bcea361722d2c53054`;
the member SHA-256 is
`6b34c5d0dec6647df20eae9021ff7d511d6dedc03b4349c0b634d8e5b1f869e4`.
Verify both before use and retain the extracted input without modifying the
archive. No later 1SAR round or additional subject is enrolled by this plan.

After the START canary succeeds, a separately authorized owned observer control
uses only three synthetic atoms: water oxygen `HETATM HOH O W 1` at `(0, 0, 0)`,
and `ATOM ALA O A 1` at `(3, 0, 0)` and `ATOM ALA O B 1` at `(0, 3, 0)` Å. Each
has occupancy 1, B factor 20 Å², element O, and blank altloc, insertion code and
SEGID; no hydrogen is supplied. Use the same collector's contact and count
paths. The source-derived predictions are two target-only generated hydrogens
with one parent and duplicate raw labels but distinct observer IDs, two prepared
source/denominator atoms, raw generated hydrogen-bond target endpoints, and
stock/observer raw-output equality. These predictions are unverified before
execution. This control tests observation coverage, provides no scientific
score claim, and is not an additional trajectory subject or batch.

The original November 6 trajectory preregistration and its section 5 R4
PHENIX/REFMAC gate remain unchanged. This separately identified T05 diagnostic
does not authorize its multi-subject or multi-family batch. It also does not
authorize refinement, REFMAC, provider calls, downloads or any study-readiness
promotion. A completed diagnostic is not an admitted independent scientific
result.

## Producer routes and comparison limits

Run the standalone Reduce/Probe route and a fresh PHENIX CLI-equivalent route
sequentially. Resolve tools through `scripts/toolchain.py`; record the configured
PHENIX prefix using the portable label `PHENIX_PREFIX`. Preserve each route's
actual preparation options, occupancy masks, water and altloc handling, contact
definition, numerator and denominator. Do not substitute one route's Probe
binary for the other. Matching upstream source files do not establish binary
identity or independent-oracle status.

For PHENIX, capture the actual Reduce trim and build calls, including the Reduce
dispatcher's injected dictionary and `-ALLALT` arguments. Retain all three Probe
invocations separately: primary `-NOVDWOUT` contacts, printable contacts and
`-dumpatominfo` count. The printable stream is not a substitute for the primary
stream. Capture original hierarchy maximum occupancy and the exact prepared
`h_pdb_string`, with each invocation's stdin and raw stdout/stderr. CLI-equivalent
options are explicit in the capture wrapper, including `keep_hydrogens=False`
and `do_flips=False`; direct API defaults must not silently select a different
preparation route. No cached clashscore log establishes fresh evidence.

The existing supplied-byte v1 contract in `scripts/onesar_t05_population.py`
remains unchanged. Its prepared atom keys and foreign-key refusals do not
represent Probe-generated nodes. The native record supplements that contract;
it must not turn predictions of selector membership into observations.

## Complete native populations

Stock Probe `-dumpatominfo` reports a count, while `-DUMPATOMS` does not provide
the required complete selection and identity record. Contact endpoints are also
insufficient: a selected atom need not contact another atom. These interfaces
alone cannot prove the requested population membership.

Build a separately identified observer from the complete pinned Probe source
closure documented in
`ref/research/data/probe_835c2c63_source/PROVENANCE.md`. Leave both installed Probe
binaries and all vendor files untouched. The observer uses additive, output-only
hooks after selection, at generated-node creation, after hydrogen processing
and before contact calculation, at `countSelected`, and at normal completion.
It writes an exclusive sidecar separately from the unmodified raw output.

Probe can generate phantom water hydrogens after selecting the prepared input.
These nodes inherit flags from their parent and can appear as hydrogen-bond
target endpoints; distinct nodes can share an `H?` label. Retain prepared atom
keys separately from generated observer-local node IDs, including the observed
parent-water identity, raw fixed-width labels, coordinates, native atom type and
selection flags. Retain complete phase inventories, visited-node totals and a
completion footer. Do not remove hydrogen-bond rows or invent prepared atoms.

The effective target population is the observed prepared target plus observed
generated target nodes. A duplicate label preserves a label-pair grouping; it
does not establish a unique contact-row-to-generated-node mapping. Under the
supported routes, generated targets may occur in hydrogen-bond rows only.
Unknown generated labels, generated sources, generated serious-clash endpoints
or generated denominator members cause refusal. Independently retain count-call
selection and require its source membership and cardinality to match the
applicable contact-source population. Preserve the standalone route's legacy
unfiltered denominator as its own population instead of relabelling it as a
matched Probe count.

These are instrumented-native observations, not runtime attestation of the
installed binaries. For each supported contact or count invocation, acceptance
requires identical argv and input, successful stock and observer exits, complete
sidecars, and byte equality of stock versus observer raw output. A mismatch is a
retained blocked result; no tolerance is fitted to make it pass.

## Execution and artifact contract

The unchanged T05 measurement, selections, membership requirements and causal
limits have an existing result-free registration in
`ref/research/1sar_rerun_2026_11_06_preregistration.md` at commit
`7caa04e49caca4bc99e5be4ff2481b52a24d6e5d` (file SHA-256
`b1e6a85c97153748cd78c087e4a1faa7156dd3af13563cca0af33ecc9aa03bc7`),
accepted in the canonical coordination record
`.orchestration/reports/081-preregistration-accepted.md`.
Stock/observer equality and the owned observer fixture check operational evidence
retention; they do not introduce a scientific hypothesis, population or policy.
New scientific predictions or changed measurement policy are outside this plan.

The coordinator's implementation sequencing interpretation under that existing
registration is to complete hermetic integration tests and source review, then
retain a durable pre-execution
snapshot of this result-free plan, exact helper and source/build bytes, input and
tool identities, HEAD, working diff and coordination timestamp. That snapshot
and the prior registration preserve the execution sequence; a hash alone is not
proof of chronology. This interpretation is not a user waiver of repository
policy. It does not introduce a new pre-native commit or full gate; the mandatory
locked full gate still applies to the final
code and retained evidence before any commit in this implementation project.

Use the same launcher, environment and output contract for the diagnostic that
any separately authorized later run would use. The proposed first root is
`data/coscientists/openscientist/retained_1sar_t05_population_2026_12_06_attempt01`.
It must be fresh; preserve every failure and use a new identified attempt rather
than overwriting artifacts.

Before standalone Probe runs, retain the cached Reduce output and its receipt,
then write an exact-byte copy at the attempt's `standalone/prepared.pdb`. Verify
the copy against the cached output and retained Reduce stdout. Use that same
short file operand for stock and observer contact/count calls; record its actual
path and identities without changing preparation, selection or scoring policy.
The pinned Probe source declares `inputfilename[256]` and copies its file operand
with `strcpy` (`probe.c`, commit `835c2c63`, `processCommandline`). Require every
file-mode Probe operand to be at most 255 filesystem-encoded bytes, reserving
the terminating NUL, before launching stock or observer. A still-long attempt
root must fail this preflight. The existing `-` stdin route is unchanged. New
attempts require a new identified root; the first proposed root above remains a
historical planning example and must never be reused or overwritten.

Retain input, source-closure, observer-patch, helper, compiler, executable,
dictionary and measured-build identities, exact effective argv, stdin, raw
stdout/stderr, return codes and timings. Verify relevant input and source hashes
before and after execution. Record per-invocation contact and count phase
inventories and all artifact hashes. Missing native evidence remains explicitly
unavailable; it is never replaced by inferred selected keys or a count-only
assurance.

Use shell-free child execution within the existing parent-owned process group.
The fresh PHENIX wrapper must intercept both its already imported Reduce
transport and Probe transport so the old detached-shell path tracked by #872 is
not entered. Preserve PHENIX's small-input Reduce timeout and native optimization
limit. Nonzero Reduce status, including status 1 tracked by #876, remains a
failure except for the narrowly source-bound, zero-H/D trim completion defined
in [the prospective operational amendment](1sar_t05_trim_completion_amendment_2026-12-06.md).
That adapter interpretation retains native status 255 separately from derived
caller completion; it does not rewrite earlier failed attempts or infer an
observed dispatcher exit status. Retain dictionary and tool errors even when a
process returns zero.
No installed source or bytecode file may be written.

## Acceptance and reporting

Acceptance covers capture completeness and reproducible replay, not the study's
scientific admission gates. Test complete positives and refusal cases using
owned synthetic inputs first: selected non-contact atoms, generated hydrogen-bond
targets, duplicate generated labels, forbidden generated endpoint roles,
independent count membership/cardinality, the legacy denominator, truncated
sidecars and stock/observer disagreement. Preserve existing v1 foreign-generated
key refusals. Replay the retained canary through the same validators without
native re-execution.

Report each producer's preparation, selection, contact and denominator populations
individually. Any comparison must state which populations and conventions match,
which differ, and which remain unavailable. Identical hydrogen coordinates alone
do not isolate a counting effect. Keep causal decomposition under its existing
scientific scope, including #790.

After the diagnostic, run required QC and independent review, retain all findings
and failures, pass the locked full gate before committing, and open a non-draft
PR with exact-head Linux/macOS checks. This
plan does not authorize merging that PR. The 105 historical raw files, 830
historical data files, Attempt 04, frozen November deck and original handoff stay
unchanged. Provider selection remains null; study enrollment, development,
freeze, execution and outcomes flags remain false; outcomes and criterion
bindings remain empty. REFMAC F3 and Attempt 05 remain held.
