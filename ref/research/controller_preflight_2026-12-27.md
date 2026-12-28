# DQ06 controller preflight · 2026-12-27

DC5 remains open. The offline checker compares the saved U12 witness with the configured PHENIX 2.0-5936 installation and inspects provider package metadata. `selected_identifier` remains null. The Stage 2 binder refuses the incomplete role configuration. The checker has no launch operation. [Approved U12](phenix_step1_user_selections_2026-11-15.md#u12--static-libtbxlangchain-source-witness-shared-dated-llm-snapshot-policy-execution-budgets-and-fail-closed-flag-generation-guard) · [DQ06 and DC5](phenix_development_qualification_2026-12-08.md#dc5--actual-shared-model-and-controller-compatibility)

## Proposed role configuration

All six slots explicitly propose the native Ollama branch, endpoint `http://localhost:11434` and temperature zero. This branch exposes a direct endpoint argument. The shared dated model and embedding identity stay open. Each role has a canonical SHA-256 over its proposed settings, including the prompt inventory and U12 budgets. The four effective binding digests stay null pending evidence from the configured controller.

| Role | Arm 1a external prompt proposal | Arm 1b witnessed template sources |
|---|---|---|
| `llm` | Plan the next permitted move from the work-only view | `knowledge/prompts.py` strategic plan and `validation/core_validator.py` conditional syntax repair |
| `cheap_llm` | Summarize the redacted move history | Both lesson extraction and consolidation in `agent/memory.py` |
| `command_llm` | Render the proposed move as an argument vector | `knowledge/prompts.py` command writer |

The detailed report gives the native function, line, file hash and literal UTF-8 template hash, alongside the three proposed external texts. Runtime prompts also depend on inputs such as history, memory, advice and keyword help. Both arms still need reviewed prompt inputs, rendered bytes, an adapter and dependency lock, effective settings and separate runtime availability evidence.

## Launch evidence

The existing budget guard accepts a first-move boundary fixture with five macro-cycles, eight threads, 150,000 tokens and 7,200 seconds. The flag guard rejects the generation token from the mechanical backup at `agent/planner.py` line 99 and from the MTZ helper at `validation/mtz_utils.py` line 104. Both checks use isolated argument vectors. Actual primary, backup, dispatch and effective PHIL receipts are unavailable for both arms. A later authorized move must join those bytes and referenced files to its token, cycle, time and thread ledger, flag membership and holdout-redacted views. The existing refusal after a failed or aborted move still applies.

## Local replay

The M5 replay used Python 3.12.11 and repository baseline `39bebc4a13376f735d53c704c2f33d7d2a35eeee`. The literal setup version and all 44 Python file hashes under `~/phenix-2.0-5936` matched the registered target. The metadata scan included hidden and ignored files in `lib/python3.9/site-packages` and reproduced the saved provider witness digest. Among 173 metadata records it found zero matching distributions. All three queried top-level adapter modules were absent there. The external controller environment and endpoint availability remain unassessed. [Vendor witness](data/phenix_langchain_static_witness_2026-11-15.json) · [Saved provider witness](data/phenix_stage2_provider_metadata_2026-11-16.json)

The retained checker SHA-256 is `7238d5dc3667064256e5b9a0b53b8f3de16fecbc674aae366f697e110a830c6a`. The following command verifies the canonical report digest and prints the six proposals, their source bindings and the missing evidence. [Checker](../../scripts/adhoc/controller_preflight_2026_12_27.py) · [Focused tests](../../scripts/test_controller_preflight.py)

```bash
PROTSTRUCT_PHENIX_BIN="$HOME/phenix-2.0-5936/phenix_bin" \
  .venv/bin/python -B scripts/adhoc/controller_preflight_2026_12_27.py --details \
  --expect-sha256 f699f14d7b5f04287d507eb1c246d16357529a1986efdfd3f4f70c8703b2eaac
```
