# Can the candidate drift with only work data present?

Register a separate follow-up to the [first trace](fit_trace_plan_2027-01-01.md) for #2206. Ordinary and instrumented tests can disagree. A call trace can alter memory allocation. This comparison removes all seven withheld or free rows before fitting, passes the real candidate four arrays and calls it without wrapping any arithmetic. I predict that the hosted macOS worker will produce distinct fitted vectors for byte-identical inputs even on the same array objects. A change in the holdout values could not explain such a result.

## Controlled repetitions

Build the 38 work observations of the existing holdout fixture once. Keep their order. Use the exact synthetic reference parameters (1.25, 4, 0.32, 24) for the separate forward check. Make 128 blocks. In each block run the unchanged holdout test once, recording the failed subtest fields, then compare the following calls with a fixed reference.

- Repeat the candidate fit and the prediction at fixed parameters using the same four array objects. No changed observations enter these calls.
- Copy those arrays to a second set of buffers at offsets 0, 16, …, 2032 bytes modulo 2048. Check shape, type and bytes before computing. Count any differences in the fit and the prediction separately from the same-object series.
- At the reference parameters, compare both exponentials and the complex magnitude with the same input bytes at each offset. Check the allocated result and a result written into a supplied output array separately. These small checks isolate a subset of the forward arithmetic. No intervention here controls every intermediate address inside the solver.

Use the same locked environment and four requested thread limits as the first trace. Record the first distinct outputs and group equal outputs by exact bytes. A single distinct output demonstrates variability in that call path on this worker. It does not identify a hardware cause or prove that the original incidents had the same mechanism. If differences occur only with relocated arrays, attribution to a specific offset requires independent replication.

## Limits

One initial block must produce a readable record and pass the identity checks before the remaining 127. On each host launch one process for the first block, verify its artifact separately and launch a fresh process for the remaining 127. Each process makes its own reference. Compare the same array objects only within one process. Keep both sets of reference hashes. Budget less than 15 minutes per worker for 256 short fits plus two references and holdout tests. At an independent 2% event rate the chance of observing at least one event in 128 blocks would be about 92%. Shared processes and address patterns may correlate the outcomes. This is a search for a reproducible counterexample. No difference leaves the question open. Keep both negative and positive observations. Retain all original scientific checks, data and tolerances.

## Amendment before data collection

The original single-process launch was refused by automatic approval review before it ran. The separate canary and continuation above supersede that launch. Offsets and the total number of blocks are unchanged.
