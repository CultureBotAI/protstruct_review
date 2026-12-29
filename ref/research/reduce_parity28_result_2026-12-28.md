# Stock and instrumented Reduce agreed on the single-group control

On M5, both executables returned zero and produced identical stdout on the [three-atom ethanol fixture](data/reduce_parity28/canary.pdb). The [result](data/reduce_parity28/result.json) meets the [preregistered rule](reduce_parity28_preregistration_2026-12-27.md) for this one input and binary pair. The different compiler and SDK versions limit any inference about the effect of instrumentation elsewhere.

The run began at 09:54:41 UTC on 2026-12-28, after the corrections for #2163 and #2164 at commit `3a0526b49cac0c4a5dba026cae46cb4a058e3a20`. The plan and static preflight produced SHA-256 `48becd5783ed31fc322bad1dd2de69cf88ca18c2f8f7abd18a261400c4931ea9`. The [driver](../../scripts/adhoc/reduce_parity28.py) used that digest to admit one paired execution.

| Check | Observed evidence |
| --- | --- |
| Invocation | Same argument tail, explicit dictionary and file operand. Both stdin streams empty. |
| Native processes | Both waits returned 0. Both process groups cleared without a signal. |
| Output | Each stdout was 1,319 bytes. Direct byte comparison matched. Both stderr streams were empty. |
| Dictionary and optimization | The instrumented trace reported one eligible mover, one singleton and zero cliques. Both output summaries reported six added hydrogens and one adjustment. |
| Closure | The observer recorded flushed output, the normal return site and return after teardown. Its output hash and return value matched the captured bytes and wait. |

The output digest was `9af6faac1d8e1d50c631eff3ddbfa4dbe4ca7c33bf45b3ed56ed68108361d8b2`. The copied receipt has SHA-256 `8d39d8b99e3578d79fe2adaf94a13047d495f40712673dd00ef967760ee081ef`. It lists the private M5 artifacts under `../observer-evidence/parity28/` relative to the worktree, including the two waits and the instrumented TSV. Preserve this directory. The driver refuses to reuse it.

Only the observer exposes internal events. A stock output match does not establish the stock program’s internal path. Cliques, long searches, fallback, nonzero termination and scientific coverage remain untested by this control. The [archived PHENIX trim and payload check](1sar_attempt04_trim_payload_replay_2026-12-28.md) is a separate offline replay. The 24MR rejection stands. Neither #799 nor #790 restarted.
