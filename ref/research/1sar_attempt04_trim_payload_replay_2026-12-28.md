# 1SAR attempt04 trim status and Probe input replay

For #2150, #872 and #873, the offline policy `1sar-attempt04-phenix-2.0-5936-trim-payload/v1`
checks the stock PHENIX calls and the three observer calls that reused their prepared PDB.
Run it from the checkout root with the locked interpreter. It reads the archive and prints a
JSON receipt to stdout. [Replay checker](../../scripts/adhoc/replay_1sar_phenix_2_0_5936.py) ·
[Focused tests](../../scripts/test_replay_1sar_phenix_2_0_5936.py)

```sh
.venv/bin/python -B scripts/adhoc/replay_1sar_phenix_2_0_5936.py --policy 1sar-attempt04-phenix-2.0-5936-trim-payload/v1
```

The checker pins the attempt04 manifest SHA-256
`ef54a865cc9671ca21c64189111a9b4e05ed2a4e6814c2210e40ea37c8251979`.
It uses the manifest's file pins for the original PDB, version, requests, results and raw streams.
For #2170, the checker verifies the **recorded** native status **255**. It calls
`interpret_trim_completion` to recompute caller status **0** from the archived trim argv,
image, dictionary and source identities. It verifies 1,498 matching
atoms free of H and D, empty stderr and the complete zero-hydrogen report followed by the
serialized input. The dispatcher exit status is unknown. Build and every Probe call require native
status zero. [Archive manifest](../../data/coscientists/openscientist/retained_1sar_t05_population_2026_12_06_attempt04/manifest.json) ·
[Trim rule](1sar_t05_trim_completion_amendment_2026-12-06.md)

Build stdin equals raw trim stdout. Removing exactly one terminal LF from raw build stdout
reproduces the prepared PDB and all six primary, printable and count inputs byte for byte.
The checker verifies the observer's predecessor path and digest against the completed stock
capture and checks the paired role and argv. [Stock capture](../../data/coscientists/openscientist/retained_1sar_t05_population_2026_12_06_attempt04/phenix-stock/capture.json) ·
[Shared-H call pairs](../../data/coscientists/openscientist/retained_1sar_t05_population_2026_12_06_attempt04/phenix-observer/worker-result.json)

| Archived bytes | Length | SHA-256 |
| --- | ---: | --- |
| Raw build stdout | 241,520 | `1fa13de8619866b6d4dbff189cd8306d99c8e031003172c683080b4c5bf4fa28` |
| Each Probe stdin | 241,519 | `4202c445135d8b5e0e92c4412f5f56b8cfbcc4ac5011a6be73ce8d3abf1bf287` |

The live native request pins serialized trim stdin and binds Probe to raw build stdout.
Applying the archived interpretation at launch would also require an explicit binding to the
original PDB, vendor sources and serialized predecessor in that request. This replay checks
historical transport evidence only. The standalone parity plan uses its own file operand and
zero-status build rule. [Live capture contract](reduce_native_capture_2026-12-26.md) ·
[Parity plan](reduce_parity28_preregistration_2026-12-27.md)
