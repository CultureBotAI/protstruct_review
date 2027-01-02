# What would establish Reduce build completion?

**Design only, 2026-12-26.** Resolve the native termination question before
considering a new standalone canary. The optional shared-H study has two more
prerequisites at the PHENIX helper boundaries. A diagnostic, a restarted campaign
and a shared-H study would each need prospective registration and approval.
[#876] · [#799] · [#872] · [#873] · [#790]

## Why the 24MR attempt stopped

One of 51 entries launched, zero were admitted and 50 were unlaunched. The
only scientific command was standalone Reduce 4.16.250520 in electron-cloud
mode with `-quiet -build -DB <dictionary> <input>`. Native, worker and parent
statuses were all 1. Stderr was empty, the worker group was verified absent and
the component sidecar refused the attempt. The version probe was the only Probe
call. The rejected stdout contains 8,373 explicit-element H records. Neither
those records nor the `USER  MOD` tally identifies a clique's final state.
[Canary report](standalone_dictionary_canary_execution_2026-09-28.md) ·
[command receipt](../../data/coscientists/openscientist/retained_799_24MR_attempt01/24MR/commands/01/result.json) ·
[campaign disposition](../../data/coscientists/openscientist/retained_799_campaign_2026-09-28/stopped-after-canary.json)

The report inspected source revision `d723303c`. A clique can return −1 on
initialization failure or abandoned optimization. The completed path returns
the number of non-default orientations, including zero. The caller sets
`ABANDONED_RC` (1) for a nonpositive clique return. Main can write coordinates
before returning the optimizer status. Quiet mode suppresses the abandonment
notice. The report pins the inspected files and executed binary separately.
The historical branch taken remains indeterminate.
[Clique exits and count][clique] · [aggregation][optimizer] · [output and return][main] ·
[tool identities](../../data/coscientists/openscientist/retained_799_24MR_attempt01/24MR/tool-identities.json)

## Evidence required for a prospective diagnostic

| Boundary | Required native evidence | Stop condition |
| --- | --- | --- |
| Executable and source | Bind the executed image to a reviewed source and exit-site map. Retain the exact binary, source closure with local changes, build recipe, toolchain, flags, linked objects and build log. Verify the binary digest against a reproducible build or equivalent build attestation. Bind the observer and decoder to that mapping. | A matching banner, clean checkout, adjacent build directory or two independently recorded hashes leave the mapping unverified. An instrumented build has its own identity. Its events describe its own launch. |
| Invocation | A unique attempt request binds the exact retained input, model, effective argv, options, environment, working directory, binary, dictionary and limits. Join the request to the actual native process, ordered trace, raw stdout, raw stderr and OS wait. Keep the trace on a separate channel. | A substituted file, mixed attempt, dropped event, unfinished stream, signal, timeout or unresolved group stops interpretation. |
| Dictionary | At the native reader, identify the opened file and bytes actually consumed. Observe successful parse/index initialization for that same digest and the table selected for use. Retain fallback, read, parse and lookup diagnostics. | A readable file, `-DB` argument, open event, quiet log or H count alone leaves load unproved. A fatal CTab error at status zero, fallback, partial load or conflicting witness stops the loaded arm. Component-wise chemical coverage requires separate evidence. |
| Clique population | Before search, emit the complete ordered model/clique/mover inventory with stable member identities. Join every entry to exactly one terminal event. Account for singleton processing, a skipped search and an explicitly empty inventory at their own source sites. | Missing or duplicated members, an empty event stream, an unknown site, a model change or an unfinished clique stops interpretation. A skipped or bypassed optimizer supplies no completed-search witness. |
| Clique return | Record initialization result, optimizer termination reason and abandonment flag, and the signed local return. On normal completion retain the final assignment of every mover against its default and independently count non-default choices. Preserve each source exit site even when several sites return the same integer. | Initialization failure and in-search abandonment each stop the build. Distinguish internal limit or resource exits from a supervisor timeout. Any other early exit, exception, unobserved cause or count/assignment disagreement stops the build. |
| Process return | Record the optimizer aggregate, output-write outcome, actual terminal site and value, and the native wait status independently. Require the normal post-output return and coherent values on the complete single-model route. Preserve every later I/O error, exceptional or fatal exit and partial stream. | A terminal failure stops even after a full PDB or completed cliques. A native nonzero stops the original build gate. A wrapper zero, coordinates, or a report of zero flips cannot overrule it. |

For a future source map, review every return and early termination reachable in
the selected dictionary, clique, optimizer and main paths, including delegated
search exits. Distinguish a pre-search size or time estimate from an elapsed
in-search limit wherever the pinned implementation uses them. Give each leaf a
source anchor, its emitted event and a control that reaches it. A collapsed
abandonment flag limits how precisely the cause can be identified. If the
stock binary cannot expose these events, an independently built diagnostic
executable in a fresh location needs review
and matched controls for stdout, stderr, native status and observer effects,
including changed timing near search limits. A verbose replay alone cannot
recover the cause of the quiet historical run.

## Executable contract and remaining tests

Run `.venv/bin/python -B scripts/test_reduce_restart_design.py`. The pure model
accepts synthetic normalized records for one quiet build with a nonempty
clique inventory. Every modeled clique must contain at least two movers.
Singleton processing requires its own witness in the proposed source map.
Ordinals and mover positions stand for identities already joined by a future
decoder. Reference digests stand for independently verified artifacts. The model
checks the supplied native wait against the trace and a digest of the emitted
bytes. Its most favorable finding is consistency with native zero.
It issues no admission decision. [Model](../../scripts/reduce_restart_design.py) ·
[synthetic tests](../../scripts/test_reduce_restart_design.py)

| Synthetic case exercised here | Required finding |
| --- | --- |
| Completed cliques return 2 and 1 with matching final assignments | The optimizer, main and OS must report 0. A positive count, or their sum, cannot be the native status. |
| One completed clique returns 0, another has changes, native status 1 | Diagnose the completed zero-change clique. Stop. |
| Failed initialization or abandoned search returns −1, with the same stdout and status 1 | Diagnose a failed clique. Stop. A zero-change neighbor cannot erase the failure. |
| Missing, duplicated or reordered exits, unknown cause, invalid count/type, missing assignments or unsupported empty inventory | Refuse explanation. |
| Open-only or failed load, swapped digest/request/output, diagnostic stderr, timeout, missing wait, signal or mismatched aggregate | Refuse explanation. |
| A terminal failure after output, even with a plausible status and complete clique list | Refuse explanation. |

**Before diagnostic registration**, test the actual capture/decoder interface
on owned fixtures. Exercise every mapped dictionary and clique exit, a normal
all-default search, a changed search, zero cliques, a mixed multi-clique run,
and fatal exits before and after output. Inject a wrong build attestation,
same-size mover substitution, duplicate or missing begin/end event, contradictory
load and fatal events, truncated output and swapped streams from a second
attempt. A positive replay must join the exact bytes, process and site records.
Reject each contradiction even if aggregate counts agree. Preserve failed
attempts. A prospective 24MR diagnostic would use only the retained input
with SHA-256 `07c2ccd02d074878d51eac543877e4f4ce2b4e87f88532ca4a6d811f537a0563`
and the original quiet build options. Freeze the source map, time/resource
bounds, comparison method and a fresh destination. Stop after that attempt for
review. The original campaign registered fresh downloads and has its own input
provenance requirements. These capture and provenance safeguards are future work.

### PR #2117 regression checks

All 14 synthetic tests passed in the first review. Under the original size rule,
only the singleton test failed. Removing each of the other three guards
individually caused only its corresponding test to fail.

| Issue | Control that must refuse an explanation | Result with the weaker guard |
| --- | --- | --- |
| [#2120] | One default mover, local return 0 and optimizer/main/wait of (1, 1, 1). A two-mover all-default clique with the same returns supplies the positive control. | The original minimum size of one produced `STOP_ZERO_CHANGE` for the singleton. |
| [#2121] | Completed cliques with positive returns, normal main exit and optimizer/main/wait of (0, 1, 1). | Removing the main-to-optimizer comparison produced `CONSISTENT_NATIVE_ZERO`. |
| [#2122] | A completed two-mover clique returns `True` with exactly one nondefault choice. | Removing the integer type check let `True` match the count of one. |
| [#2122] | Empty stdout with the matching SHA-256 of the empty byte string. | Removing the nonempty check let the digest match suffice. |

All 16 synthetic tests pass after the second review. Weakening each condition
individually affected only its new case.

- A trace and wait from the same foreign attempt must be refused against the
  original request pin. Comparing only the trace and wait accepted the pair. [#2136]
- Local returns of (2, 0) with optimizer/main/wait of (1, 1, 1) must yield
  `STOP_ZERO_CHANGE`. Checking only the first clique for zero rejected the trace. [#2137]
- Changing only the normal terminal site to `fatal_after_output` must
  invalidate a zero-change explanation with (1, 1, 1). Skipping the site check
  at status one accepted the fatal exit as `STOP_ZERO_CHANGE`. [#2138]

## Standalone restart boundary

Even a diagnosed completed zero-change clique at native status 1 stops [#799].
A distinct prospective standalone canary would need native build status zero
and all existing worker, parent, owned-group, byte-inventory and sidecar checks.
Keep Reduce's version-query status 2 and the PHENIX START trim-255 interpretation
scoped to their original roles. Exercise the proposed caller with a complete
zero-status fixture and a nonzero build that emitted coordinates. In clashscore
mode the registered Probe version check precedes the Reduce build. A failed
build must prevent all Probe scoring. [Worker call order](../../scripts/bench_dictionary_loaded_reduce.py#L443) · [#2139]
Feed the corresponding parent bundles to the unchanged
component sidecar and require it to admit only the complete fixture.
For each clashscore entry require admitted Probe evidence, H and pair/denominator
recounts and the component sidecar. Each flip entry requires the component
sidecar and registered flip recount.
Stop after the first failed entry. Count each registered entry exactly once as
admitted, launched but unadmitted, or unlaunched. Report total launched separately
as the sum of the first two counts. [#2140]
Any expansion needs an accepted canary and separate
review. The 10-entry and 41-entry reconciliation or an explicit scope decision
is still outstanding. [Original registration](standalone_dictionary_rerun_preregistration_2026-09-28.md) ·
[driver admission](../../scripts/bench_dictionary_loaded_reduce.py#L313) ·
[cleanup and component inventory](../../scripts/inventory_standalone_components.py#L85)

## PHENIX helper boundaries before the optional study

[#872] and [#873] apply to the intended study caller. PR #1923 supplies a
reference implementation for configured START capture. Its two Reduce roles
are trim and build. Its three Probe roles are primary contacts, printable
contacts and denominator count. Each proposed study route needs its own
reviewed call inventory, including shared-H scoring with preparation bypassed.
At the caller's imported `run_reduce_with_timeout` and `easy_run.fully_buffered`
seams, capture the native Reduce dispatcher's inner `subprocess.call` and the
direct Probe invocation respectively. The reference dispatcher discards the
integer returned by its native call.
[Reduce and Probe seams](../../scripts/onesar_t05_phenix_capture.py#L468) ·
[existing capture tests](../../scripts/test_onesar_t05_phenix_capture.py#L200) ·
[owned group supervisor](../../scripts/entry_sandbox.py#L84)

| Required test at the intended caller, before study registration | Observation required |
| --- | --- |
| Exercise the actual Reduce and Probe seams with shell-free argument lists and owned stand-ins. Include paths with spaces and selection expressions with spaces. | Have each stand-in report its observed PID, PGID and session. Match them to the launch owner. All helpers inherit that group or have a separately recorded owner and cleanup. Forbid legacy shell and detaching helper paths. A detached or unaccounted helper invalidates the attempt even when the outer group is absent. |
| Make a fake dispatcher return normally after native failure with coordinate output. Alter, omit, duplicate or reorder an injected option or a whole call. | Retain parent request, effective native argv including injected `-DB <path> -ALLALT`, exact executable/dictionary identities, role, native wait and caller disposition. Mark any unobserved dispatcher exit unavailable. Require refusal before scoring. Include native Probe failure with parseable contacts. |
| Send strings and line sequences with differing final newlines through the intended route. Change one byte on one role and exchange primary/printable/count streams. | Retain exact stdin or file operand bytes, raw separate stdout/stderr and hashes per call. Bind hierarchy serialization, trim output, build input and each Probe input at their actual consumption sites. Reject any unregistered transformation or stream substitution. |
| Time out Reduce and Probe separately. Exercise a lingering descendant after a zero/nonzero wrapper exit, TERM resistance and uncertain cleanup. | Retain the deadline, partial bytes, timeout/signal and original statuses. Bound TERM, KILL, reap and PGID-absence verification for each owner. Block parsing, publication and further calls on uncertainty. A group cleanup receipt alone cannot establish that a detached helper was owned. |

Label these transports as adaptations. Preserve installed software. Verify that
the intended vendor scientific options, inputs and score-producing roles survive
the substitution. The standalone-only #799 path has no PHENIX dispatcher.

## Shared-H controls for #790

1. Freeze one exact H-free input per subject and keep electron-cloud convention
   fixed. On the same builder and settings, cross flips enabled versus the pinned
   PHENIX penalty-suppressed policy (`do_flips=False`, effective `-pen9999`)
   with verified dictionary-loaded versus a
   separately supported, positively observed no-dictionary control. Record the
   actual flip decisions, component H inventories and keyed coordinates for each
   arm. A broken dictionary load invalidates a cell. If an ablation cannot be
   realized cleanly, leave that contrast unresolved. Keep any nuclear sensitivity
   arm separate. [Historical correction](tolerance_benchmark_clashscore_h.md#scope-limits)
2. On each admitted preparation feed both counters the **same immutable H-built
   bytes**. Capture the exact input consumed by every scoring role and verify no
   implicit rebuild, trim, reserialization or coordinate drift. Within one counter
   compare preparations at fixed scoring settings. Within one preparation compare
   counters. Preserve both sets of paired contrasts and any interaction.
3. Retain actual source/target atom memberships and denominator keys, altloc,
   water/hetero and occupancy selectors, radii, phantom/generated nodes, raw
   contacts and unrounded numerator/denominator. Replay the standalone unordered
   bo/wo min-gap rule and non-HOH denominator, and the PHENIX grouped gap/H-bond
   rule and native count. To isolate counting logic, apply both parsers to the
   same compatible raw contacts with matched populations and denominator. Else
   label the difference by the dimensions that still vary. Shared Probe lineage
   limits independence. [Pair rules](../../scripts/onesar_t05_population.py#L187) ·
   [START population evidence](1sar_t05_native_population_results_2026-12-06.md)
4. Give both counters an owned positive control with identical H bytes, matched
   selections, a single unambiguous serious pair and a known common denominator.
   Negative controls must catch an H-coordinate shift
   at fixed H count, an implicit rebuild, a swapped flip/dictionary cell, equal
   counts with different atom keys, and ambiguous generated-node labels. Exercise
   bo/wo, min-gap versus gap, H-bond subtraction and denominator-only changes
   on fixed contacts. Report unavailable controls and incomplete cells explicitly.
   Only a later reviewed paired study could decompose or bound the residual.

[#876]: https://github.com/CultureBotAI/protstruct_review/issues/876
[#799]: https://github.com/CultureBotAI/protstruct_review/issues/799
[#872]: https://github.com/CultureBotAI/protstruct_review/issues/872
[#873]: https://github.com/CultureBotAI/protstruct_review/issues/873
[#790]: https://github.com/CultureBotAI/protstruct_review/issues/790
[#2120]: https://github.com/CultureBotAI/protstruct_review/issues/2120
[#2121]: https://github.com/CultureBotAI/protstruct_review/issues/2121
[#2122]: https://github.com/CultureBotAI/protstruct_review/issues/2122
[#2136]: https://github.com/CultureBotAI/protstruct_review/issues/2136
[#2137]: https://github.com/CultureBotAI/protstruct_review/issues/2137
[#2138]: https://github.com/CultureBotAI/protstruct_review/issues/2138
[#2139]: https://github.com/CultureBotAI/protstruct_review/issues/2139
[#2140]: https://github.com/CultureBotAI/protstruct_review/issues/2140
[clique]: https://github.com/rlabduke/reduce/blob/d723303c0ae7a9991a4f723b74f9bfa268d33e87/reduce_src/AtomPositions.cpp#L875-L1238
[optimizer]: https://github.com/rlabduke/reduce/blob/d723303c0ae7a9991a4f723b74f9bfa268d33e87/reduce_src/reduce.cpp#L237-L241
[main]: https://github.com/rlabduke/reduce/blob/d723303c0ae7a9991a4f723b74f9bfa268d33e87/reduce_src/main.cpp#L785-L830
