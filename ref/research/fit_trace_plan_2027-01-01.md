# Where does the first repeat difference appear?

Register this comparison before collecting traces for #2208. The [earlier checks](fixed_fixture_2026-12-31.md) found identical work arrays and different saved attempts in a hosted macOS job. I predict that a trace on that platform will first differ inside a forward evaluation with identical incoming parameters, more often than at the incoming parameter vector. The prediction concerns the first observed difference. Establishing a library or hardware cause would require a separate intervention.

## One paired observation

Use the locked Python 3.12 benchmark environment and request one thread for OpenBLAS, OpenMP, Accelerate and MKL before starting Python. Run the existing synthetic replay test once normally and once with tracing. Keep both outcomes, including failures. Compare the original 20 work fits with their 20 counterparts after changing only free amplitudes. Use the registered order and require all slots. Also compare slots 0–9 with 10–19 within each run. A difference in these unchanged repeats can occur without any perturbation of the free amplitudes.

Compare the work arrays and starting state before tracing the actual sequence of forward calls. Compare ordered parameter bytes, arguments and results of the two exponentials, the complex input and result of the absolute value, and the prediction. Keep the first differing call and boundary, even if later steps agree. Separate different inputs, call counts and differences seen only in the final attempt record. Record array layout separately. Equality of data never implies equality of memory addresses.

As supporting checks, pair the original synthetic fit with its unchanged and withheld variants (#2206) and compare the synthetic receipt fit with the validation replay (#2213). Preserve the existing tests. The earlier #2188 exits lack the required traces and may have a different cause. Do not rescore any deposited model, change fit settings, loosen an assertion or assign a cause to an old job.

## Cost and stopping rule

One observation repeats three short synthetic tests, with and without instrumentation. Budget up to 20 observations each on M5 and a hosted macOS worker, including the first verified observation. Use a fresh output file for the first observation. Verify it is complete before running the remaining 19 on each platform. Allow up to 15 minutes per host for the diagnostic. A failed setup or missing pair is incomplete. Preserve the evidence and investigate before continuing. Use no extra standing CI jobs.

At a hypothetical independent per-observation recurrence rate of 10%, the chance of seeing at least one event in 20 observations is 1 − 0.9²⁰, about 88%. At 1% it is about 18%. Iterations and solver starts on one worker may be correlated. Count the first boundary of each of the 20 paired fits per observation separately from the within-run and supporting checks. Do not estimate fleet rates or treat the fits as independent trials. A tie, absent traces, or differences appearing only in ordinary runs would leave the prediction unresolved. Instrumentation can change allocation and timing.
