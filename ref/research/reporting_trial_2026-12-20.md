# One installed reporter and two ways to read it

On December 20, 2026, an automated walkthrough on M5 reproduced the intended
outcomes for both supplied pairs. A separate experiment passed an existing
PHENIX job through the installed session API. The
[receipt](data/reporting_trial_2026-12-20.json) records the two checks separately.

## What a reader sees

The published [0.1.0b1 wheel](https://github.com/CultureBotAI/protstruct_review/releases/tag/v0.1.0b1)
matched the release checksum. A fresh Python 3.12.11 environment outside the
checkout installed the local wheel with PYTHONHOME and PYTHONPATH unset.
The inputs came from the retained [1SAR archive](../../data/coscientists/openscientist/cdba2c07-daff-4f60-ae96-12452b3a5fbb_artifacts.zip).
The walkthrough used a separately prepared manifest for A, then the two
supplied manifests from the December 11 packet. It included two extra pairs.

| Files in start and final order | Result | Interpretation |
| --- | --- | --- |
| A, `1sar_refined.pdb` and `1sar_round2.pdb` | Both manifests returned the same measurements, coverage and atom identities. The 192 Cα atoms moved 0.0534 Å RMSD before fitting and 0.0529 Å after fitting. | The 1,597 shared heavy atoms gave 0.2980 Å before fitting. There were 23 added keys and 3 removed keys. |
| B, `1sar_round6_input.pdb` and `1sar_round6.pdb` | Expected refusal at the start file. The element field includes mixed-case Ca. | The CLI retained the submitted manifest and failure record. Neither a displacement nor an assessment was available. |
| Round 5 input and output | Same uppercase-element refusal | Retain the raw files. A parsing failure says nothing about model quality. |
| `1sar.pdb` and `1sar_refined.pdb` | 1,498 shared heavy atoms, 0.7516 Å before fitting | This earlier comparison has its own denominator. |

A reader can mistake the size of a coordinate change for a quality score.
The reports have no experimental dataset, geometry assessment, independent
comparison or pass criterion. The [guide](../installable_beta.md) now explains
the element-field error and the difference between missing and zero results.

These are automated checks. A new reader still needs to prepare a manifest
without the answer key, run both supplied cases and explain the denominators,
the refusal and the unavailable verdict. Record elapsed time, help requested
and incomplete attempts separately. This run provides no human completion rate.

## A PHENIX session can retain a reporting result

The test used the installed PHENIX 2.0-5936 `libtbx.langchain.agent.AgentSession`
with its native Python. Stock import failed because `langchain_core` was missing.
A private target directory supplied langchain-core 0.3.86. The PHENIX
installation and the separate reporting environment stayed unchanged.

The [bridge](../../scripts/adhoc/phenix_session_probe_2026_12_20.py) created a fresh reporting
cycle and invoked the installed CLI on the
[retained job](../../data/coscientists/openscientist/phenix_reporting_pilot_2026_12_09/descriptor.json).
It compared the entire JSON result with a direct call, excluding only the
report and nested assessment generation timestamps. It saved a compact
result, reopened the vendor session and recovered the same facts through
both `get_cycle` and `get_history_for_agent`. The failed synthetic job took
the same route and retained `failed_job_no_admitted_final` with no pair.
The CLI's own client-coverage field stays unchanged. This test exercised
persistence and history retrieval. It did not exercise the PHENIX planner,
an MCP client, a model provider or a new refinement.

### Repeat the exchange

Use a clean directory with the above wheel installed in `beta/.venv`, the
private dependencies in `host/session-deps`, and a configured PHENIX toolchain.
Set `repo` to the absolute checkout path with the locked benchmark environment.
The output directories must be fresh. Keep raw session files local because
they contain machine paths.

```bash
cli="$PWD/beta/.venv/bin/protstruct-review"
job="$repo/data/coscientists/openscientist/phenix_reporting_pilot_2026_12_09/descriptor.json"
bridge="$repo/scripts/adhoc/phenix_session_probe_2026_12_20.py"
"$cli" examples beta/examples
failed="$PWD/beta/examples/owned-failed/descriptor.json"
"$cli" job "$job" --output-file host/cli-job.json
"$repo/.venv/bin/python" "$bridge" --dependencies host/session-deps --output host/retained \
  --exchange "$cli" "$job" host/cli-job.json
"$cli" job "$failed" --output-file host/cli-failure.json
"$repo/.venv/bin/python" "$bridge" --dependencies host/session-deps --output host/failure \
  --exchange "$cli" "$failed" host/cli-failure.json
```

The [receipt builder](../../scripts/adhoc/reporting_trial_2026_12_20.py) also requires the original
walkthrough directory. It verifies both sessions, every submitted manifest
and the input hashes before projecting the public fields. New manifests
with different identifiers or paths have different hashes.
