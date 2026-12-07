# Prospective source-bound completion for the PHENIX Reduce trim call

This observation-informed operational amendment addresses issue #1911 for the
bounded START T05 diagnostic. It changes the adapter's treatment of one proven
trim result; it changes no native option, structural policy, selection,
denominator, threshold, or scientific admission criterion. Attempts 01 and 02
and their original helpers, plans, raw statuses, and failure records remain
immutable. This rule applies only to a future capture that observes all required
sources before execution; it does not retroactively supply missing provenance.

The supported original input is archived START `data/1sar.pdb`, SHA-256
`6b34c5d0dec6647df20eae9021ff7d511d6dedc03b4349c0b634d8e5b1f869e4`.
The configured installation's native Reduce executable must have SHA-256
`3944b4d0c8b9bdcbc3ccbe89bb00822c0b32137c2700c003f2833b0d76376200`
and size 779824 bytes. The effective argument vector must be exactly that
executable, `-DB`, its retained dictionary path, `-ALLALT`, `-quiet`, `-trim`,
and `-`. Paths and dictionary identity remain bound to the actual captured call.

The source witness is installation-relative to `PHENIX_PREFIX`:

- `lib/python3.9/site-packages/reduce/reduce_src/main.cpp`, SHA-256
  `9dcd81951ebd1b2811c5e5a174a4a2e90677d30899524ee510f948dfc27b523b`.
  The trim branch at line 505 disables additions and stops before optimization.
  The return variable begins at -1 at line 684; the optimization branch at line
  784 is skipped; output is written at line 822 and the unchanged value is
  returned at line 830.
- `lib/python3.9/site-packages/reduce/command_line/reduce.py`, SHA-256
  `2dfc35322cb70d0991943268070b4cc690a4e654cfaad5c66e552ac73f2f1968`.
  Its call at line 22 discards the native subprocess return value. The adapter
  does not claim to have observed a separate dispatcher exit status.

The shared capture/replay predicate in
`scripts/onesar_t05_phenix_capture.py::interpret_trim_completion` requires native
status 255, empty stderr, and exact complete stdout bytes equal to
`USER  MOD reduce.4.16.250520 removed 0 hydrogens (0 hets)\n` followed by the
entire serialized stdin. The original and serialized input must each contain a
nonempty, unique atom-key inventory with no H or D elements. Their complete
typed inventories must agree on atom key, record type, element, coordinates,
occupancy, and B factor. Serial numbers and header/SEGID formatting may differ
because the vendor serializes a detached hierarchy. An expected stdin digest
alone does not establish completeness.

For this one case the adapter retains `return_code: 255` and derives
`caller_return_code: 0`, with an explicitly labeled source-bound interpretation
receipt. The receipt binds source and executable identities, exact argv, all
input/output hashes, and the complete atom count. Offline replay recomputes it
from retained bytes. It is not a native exit-code replacement, generic nonzero
success policy, or attestation of installed-binary internals. Ordinary native
status zero is unchanged. Status 1, non-trim calls, source/binary mismatches,
changed inventories, unexpected report/output, or nonempty stderr still fail.

The five PHENIX calls remain trim, build, primary Probe, printable Probe, and
count Probe. Build input and prepared Probe input retain their exact existing
source-defined byte transformations. No historical result is reclassified, no
gate is promoted, and this amendment authorizes no batch, refinement, or study
execution.
