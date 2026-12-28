# Stock and observed Reduce agreed on the two-donor control

The [preregistered pair](reduce_pair28_plan_2026-12-28.md) produced identical 2,125-byte stdout files on M5. Both executables exited 0, added 12 hydrogens and reported two adjustments. Both stderr streams were empty. Direct byte comparison and the [retained result](data/reduce_pair28/result.json) agree.

The observer parsed the dictionary entry for the first ethanol and reused it for the second. It reported two eligible movers in one clique and zero singletons. Graph elimination solved the penalty problem. Both choices were high-resolution and nondefault. The clique returned 2. The overall optimizer and process each returned 0. The observer trace closed after teardown.

The [single-mover control](reduce_parity28_result_2026-12-28.md) and this test cover successful completion through two different paths. Only the observer exposes its internal decisions. Different compilers and SDKs limit attribution. Neither control produced status 1 or exercised a long timed search. The reason for the 24MR exit remains unknown under #876. The original rejection stands and #799 and #790 remain on hold.

## Evidence

Commit `4492c7913d9b2a114d1609333403d3229e378019` fixed the decision rule before execution. The plan and static preflight matched. The one attempt started at 14:04:18 UTC on 2026-12-28. Its private directory `../observer-evidence/pair28/` holds raw streams, the TSV, code, build and input evidence and process receipts. The [driver](../../scripts/adhoc/reduce_pair28.py) refuses to reuse this directory.

| Artifact | SHA-256 |
| --- | --- |
| Plan | `f89187baa4bcf81596febb7f08672c65d00e5f93b77330dde0988246e9d0c6ba` |
| Each stdout | `d329571b811dabd310bbffa80e95d3433843aa40398c4b53641e79230b66b550` |
| Observer TSV | `7e980089781614f33da9b8dbf8aee3d8440c6f45e93b68ede435b5a15b3916c4` |
| Result | `9029aea925eeba381ff6a1d9091541a9e045361493af0d59a2d476fb467786fe` |
