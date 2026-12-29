# DQ06 controller preflight · 2026-12-27

DC5 remains open. The offline checker compares the saved U12 witness with the configured PHENIX 2.0-5936 installation and inspects provider package metadata. `selected_identifier` remains null. The Stage 2 binder refuses the incomplete role configuration. The checker has no launch operation. [Approved U12](phenix_step1_user_selections_2026-11-15.md#u12--static-libtbxlangchain-source-witness-shared-dated-llm-snapshot-policy-execution-budgets-and-fail-closed-flag-generation-guard) · [DQ06 and DC5](phenix_development_qualification_2026-12-08.md#dc5--actual-shared-model-and-controller-compatibility)

## Proposed role configuration

The owner chose isolated Ollama preparation. All six proposed roles use `http://localhost:11434` and temperature zero. The shared dated model remains unselected and the embedding identity stays open. Each role has a canonical SHA-256 over its proposed settings, including the prompt inventory and U12 budgets. The four effective binding digests stay null pending evidence from the configured controller.

| Role | Arm 1a external prompt proposal | Arm 1b witnessed template sources |
|---|---|---|
| `llm` | Plan the next permitted move from the work-only view | Strategic plan in `knowledge/prompts.py` and conditional documentation lookup in `validation/core_validator.py` |
| `cheap_llm` | Summarize the redacted move history | Both lesson extraction and consolidation in `agent/memory.py` |
| `command_llm` | Render the proposed move as an argument vector | `knowledge/prompts.py` command writer |

Review #2166 traced the two calls in Arm 1b. At `agent/planner.py` line 1311 the planner passes `llm` as `rag_chain` for documentation lookup at validator line 316. Lines 374–376 direct the repair prompt to `libtbx.langchain.model_setup.get_model(expensive=False)`. That module is absent from the witnessed Python sources, including ignored files. On the import exception the handler returns the original command at line 400. The report records the repair template separately from the six injected roles.

The detailed report gives the native source locations and file hashes, the literal UTF-8 template hashes and the three proposed external texts. Runtime prompts also depend on inputs such as history, memory, advice and keyword help. Both arms still need reviewed prompt inputs, rendered bytes, an adapter and dependency lock, effective settings and separate runtime availability evidence.

## Launch evidence

The existing budget guard accepts a first-move boundary fixture with five macro-cycles, eight threads, 150,000 tokens and 7,200 seconds. The flag guard rejects the generation token from the mechanical backup at `agent/planner.py` line 99 and from the MTZ helper at `validation/mtz_utils.py` line 104. Both checks use isolated argument vectors. Actual primary, backup, dispatch and effective PHIL receipts are unavailable for both arms. A later authorized move must join those bytes and referenced files to its token, cycle, time and thread ledger, flag membership and holdout-redacted views. The existing refusal after a failed or aborted move still applies.

## Local replay

The first M5 replay used Python 3.12.11 and repository baseline `39bebc4a13376f735d53c704c2f33d7d2a35eeee`. The #2166 correction uses baseline `5aaa3afc94b5daa5068a71ee70d6ebba7f0b4bbe`. The literal setup version and all 44 witnessed Python file hashes under `~/phenix-2.0-5936` matched the registered target. The metadata scan included hidden and ignored files in `lib/python3.9/site-packages` and reproduced the saved provider witness digest. Among 173 metadata records it found zero matching distributions. All three queried top-level adapter modules were absent there. This static replay leaves the external controller environment and endpoint availability unassessed. [Vendor witness](data/phenix_langchain_static_witness_2026-11-15.json) · [Saved provider witness](data/phenix_stage2_provider_metadata_2026-11-16.json)

The corrected checker SHA-256 is `f0b966ccde87c764dafd0f33c9a1c1f5d33f1c7d05e15c7da90f9272ea74b78a`. The following command verifies the canonical report digest and prints the six proposals, their source bindings and the missing evidence. [Checker](../../scripts/adhoc/controller_preflight_2026_12_27.py) · [Focused tests](../../scripts/test_controller_preflight.py)

```bash
PROTSTRUCT_PHENIX_BIN="$HOME/phenix-2.0-5936/phenix_bin" \
  .venv/bin/python -B scripts/adhoc/controller_preflight_2026_12_27.py --details \
  --expect-sha256 9c5621d9faabe01a58b0f4b988ef6f3c53ad7c14855310cc93a5664e3a51451a
```
