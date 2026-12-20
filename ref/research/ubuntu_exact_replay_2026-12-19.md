# Exact first-use replay on Ubuntu, December 19, 2026

The numerical kernel selected by NumPy's OpenBLAS library can change the
unrounded RMSF entries in the retained 1D3Z example. The ordinary first-use
canary now requests the Haswell kernel for the contract-4 child on compatible
Linux x86-64 processors. The request precedes imports and appears as
`replay_openblas_core_requested` in the canary receipt. No other child or
parent setting changes. Direct verification, the retained observation, the
T17 method and exact comparison stay unchanged.

## What reproduced

[Issue #2063](https://github.com/CultureBotAI/protstruct_review/issues/2063)
recorded a refusal and a passing retry on the same checkout. Those jobs did
not log their selected kernels. The comparison below reproduces that failure
category independently without assigning a kernel to the original job.

The [diagnostic](../../scripts/adhoc/ubuntu_replay_2063.py) ran in fresh processes
on each Ubuntu worker at `ce6192c000bb3d06f6e76a611d51b64e65f128f7`.
Python 3.12.9, NumPy 1.26.4, Biotite 1.7.1 and SciPy 1.17.1 were identical.
Each worker first saved a baseline receipt and then compared controls.
Every ordinary observation agreed with its instrumented repeat on whether
it matched the retained record. A failure here means the exact comparator
refused the raw entries after the provenance, counts and summaries agreed.

| Worker | Default kernel | Default and repeat | One BLAS thread | Nehalem | Haswell | SkylakeX | Disable NumPy AVX dispatch |
| --- | --- | --- | --- | --- | --- | --- | --- |
| [1](https://github.com/CultureBotAI/protstruct_review/actions/runs/50580298101/attempts/1) | Cooperlake | Pass | Pass | Fail | Pass | Pass | Pass |
| [2](https://github.com/CultureBotAI/protstruct_review/actions/runs/50580298101/attempts/2) | Cooperlake | Pass | Pass | Fail | Pass | Pass | Pass |
| [3](https://github.com/CultureBotAI/protstruct_review/actions/runs/50580298101/attempts/3) | Prescott | Fail | Fail | Fail | Pass | Pass | Fail |

The probe compared bytes within each worker and emitted only equality
decisions and runtime metadata. The covariance and both singular-vector
arrays agreed. The first observed difference was the rotation matrix.
Fitted coordinates and RMSF then differed. No claim depends on an inferred
CPU model, an individual entry or a tolerance.

## End-to-end check

[The correction run](https://github.com/CultureBotAI/protstruct_review/actions/runs/50580757036)
at `434c4f4b65281fb7e56f2850954dafab934e9b6a` set the parent to Prescott
and confirmed that the ordinary and instrumented observations both failed
the exact entries check. All 32 first-use tests then passed under that same
parent, including the full CLI canary. Its receipt recorded the Haswell
request, successful verification and the expected wrong-context refusal.
The branch-only workflow used for these observations was removed after the
proof. This change adds no routine CI jobs.

To repeat the comparison in a fresh output directory on the locked Ubuntu
worker, run the following commands. The probe requires Biotite 1.7.1 and
prints no raw observations. The output path must be new.

```bash
uv run --locked --extra benchmark --extra slides -- python scripts/adhoc/ubuntu_replay_2063.py --compare --output controls.json
uv run --locked --extra benchmark --extra slides -- python scripts/test_assess_pair.py
```

Other platforms, unreadable CPU information and processors without the
required features retain their existing selection and exact refusal behavior.
The kernel request applies specifically to this replay in the tested stack.
Recheck numerical behavior when changing the dependency lock or runner image.
