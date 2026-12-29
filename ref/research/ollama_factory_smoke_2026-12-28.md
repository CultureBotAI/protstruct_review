# DQ06 isolated Ollama constructor check · 2026-12-28

The unmodified factory's `1b/llm` constructor canary reached both adapters and exited 1. The factory supplied `think=False`. The chat adapter's declared `reasoning` field read back as `None`, the sole mismatch. The owner chose isolated Ollama preparation only. The dated chat and embedding identities are unselected. Endpoint availability, controller wiring and runtime compatibility remain unassessed. Study execution is unauthorized. [U12 source witness](data/phenix_langchain_static_witness_2026-11-15.json) · [Controller preflight](controller_preflight_2026-12-27.md)

All fixed and factorial development profiles for 9TEU, 6QX0, 1SAR and 6LE5, and both 7TVL water profiles, remain unselected for scientific review. The proposed Holm family and the treatment of incomplete continuous pairs and unavailable tests await scientific review. U08 already fixes the worst mid-rank for failed arms. Two failures among five arms each receive rank 4.5 (#2175). No calibration was run or authorized. [Profile alternatives](development_restraint_qualification_2026-12-27.md) · [Gate A candidate](gate_a_conventions_2026-12-27.md)

## What the check measures

The adapter verifies the saved PHENIX 2.0-5936 witness, hashes the configured installation’s `core/llm.py` and compiles those same bytes in memory. Each slot calls its `get_llm_and_embeddings` factory with the same two undated synthetic identifiers. Canary covers `1b/llm`. All-six constructs a fresh chat and embedding pair for each of `llm`, `cheap_llm` and `command_llm` in arms 1a and 1b. The slot labels describe proposed injections. Neither controller nor planner runs. [Checker](../../scripts/adhoc/ollama_factory_smoke_2026_12_28.py) · [Hermetic fixtures](../../scripts/test_ollama_factory_smoke.py)

The Python 3.12 child starts in an empty directory with site startup disabled. Its environment contains only `HOME`, `TMPDIR` and `NO_PROXY=*`. Before loading provider code it installs the audit hook and checks the entire distribution inventory against the 35 retained pins. Both synthetic identifiers fail the U12 dated-model check. JSON reports constructor fields and mismatches. Exit 0 means every requested field matched. A completed readback with a mismatch exits 1. [Portable version pins](data/ollama_factory_2026-12-28_pins.txt)

## First canary and guard correction (#2173)

| Recorded `1b/llm` run | Exit | Observation |
| --- | ---: | --- |
| Parent at `cadb2c0` | 3 | `socket.__new__` triggered the guard before either object could be inspected. Stdout was empty. |
| Same guard with local stack diagnostics | 3 | The factory imported `ChatOllama`. During that import, urllib3 2.8.1 called `_has_ipv6("::1")` at `util/connection.py:137`. Line 126 requested an IPv6 stream socket (Darwin family 30, type 1, protocol 0). The guard stopped creation before urllib3 could bind. Stdout was empty. |
| Corrected checker, Python 3.12.11 | 1 | The probe caught `EAFNOSUPPORT`. The factory returned `ChatOllama` and `OllamaEmbeddings`. Both synthetic names and both base URLs matched, as did temperature 0.0, context 8192, prediction limit 4096 and seed 42. The only entry in `mismatched_fields` was `think`. |

Only the IPv6 stream socket request from urllib3's module-level `_has_ipv6("::1")` probe receives a catchable `OSError`. The checker verifies the family, socket type, protocol, constructor and probe code objects, and the importing module's frame. The probe reports IPv6 unavailable without creating a socket or attempting a bind.

The hook permits the local hostname read. Every other `socket.*` audit event terminates the worker with exit 3, apart from the catchable denial above. This covers DNS, Unix and Internet socket creation, connects, binds and audited sends. The recorded worker inherited no socket and the guard granted no socketpair exception. Plain `send` and `sendall` require a socket and have no separate CPython audit event. The hook also terminates on `subprocess.Popen`, `os.posix_spawn`, `os.system`, `os.exec`, `os.fork` and `os.forkpty`. These limits describe the CPython audit events in the pinned constructor process. Refusal diagnostics contain the event, numeric socket parameters for creation, and local stack locations.

The `reasoning=None` readback is a separate adapter compatibility finding. The worker used the witnessed factory parameters throughout. The real replay covered one slot and ended at constructor readback. The ten hermetic tests for that checker covered the import probe, ordinary IPv4, IPv6 and Unix socket refusals, and process and socket audit events.

## Opt-in reasoning adapter candidate (#2174)

Omitting `--adapter` runs the original observation. Passing `--adapter explicit-reasoning-v1` adds a constructor step inside the guarded worker. Before calling the factory for any slot, version 1 requires the recorded SHA-256 values for the static U12 witness, PHENIX factory source and 35-version inventory. The worker verifies the factory bytes against the retained witness and compares live distribution metadata with the inventory. [Digest pins](#digest-pins)

Each factory pair must reproduce the negative canary. The returned classes must be `langchain_ollama.chat_models.ChatOllama` and `langchain_ollama.embeddings.OllamaEmbeddings`. Their declared fields must hold the exact synthetic model names, both base URLs, float temperature 0.0 and integer context 8192, prediction limit 4096 and seed 42. The declared `reasoning` must read back as `None`. Any retained `think` must be boolean false.

The worker constructs a fresh chat of the returned class from the chat's actual settings, including its other explicitly supplied fields, with `reasoning=False`. It keeps the factory embedding. Each slot records `factory_readback` and `adapted_readback`, with the declared control named in `think_field` and its measured value in `observed.think`. The candidate must read back boolean false and match the other measured fields exactly. The checker also compares the chat's other declared settings and retained extras. A rejected factory readback or failed chat constructor leaves `adapted_readback` null. A post-construction mismatch retains both readbacks. Both cases record an `adapter_error` and exit 1. A source pin mismatch stops the worker before slot readback.

The [original readback](data/ollama_factory_2026-12-28/probe-canary.json) records the mismatch. The [adapted canary](data/ollama_factory_2026-12-28/canary.json) exited 0 and contained exactly one verified `1b/llm` translation. After checking its fields and pins, we ran [all six slots](data/ollama_factory_2026-12-28/all-six.json) through the same guarded launcher on M5. It exited 0. Each slot retained the original null and the adapted false for `reasoning`, with no other observed chat field changes. These checks cover object construction. No inference, network request, embedding lookup or controller move ran.

Sixteen focused tests cover both modes, including source pin drift, type coercions before and after translation, and incomplete or duplicated coverage. Dated identities, endpoint availability, inference, controller binding and study admission remain open.

## Reproduction

Run these blocks in order in one Bash shell from the worktree root. For #2176 the portable route uses the 35 version pins in this repository. It requires the matching PHENIX installation for the witnessed source file. The private environment is optional. If it is already prepared, set `env_root="$PWD/../qualification-evidence/ollama28"` and skip the environment creation block. The original private installation used wheel hashes from the lock identified below.

```bash
set -euo pipefail
umask 077
.venv/bin/python -B scripts/test_ollama_factory_smoke.py
checker=scripts/adhoc/ollama_factory_smoke_2026_12_28.py
pins="$PWD/ref/research/data/ollama_factory_2026-12-28_pins.txt"
mkdir -p .temp
```

Create the portable environment in a fresh directory.

```bash
env_root=$(mktemp -d "$PWD/.temp/ollama28-replay.XXXXXXXX")
uv venv --python "$PWD/.venv/bin/python" "$env_root/.venv"
uv pip sync --python "$env_root/.venv/bin/python" --only-binary :all: "$pins"
uv pip freeze --python "$env_root/.venv/bin/python" > "$env_root/installed.txt"
cmp "$env_root/installed.txt" "$pins"
uv pip check --python "$env_root/.venv/bin/python"
```

Check the unmodified factory. Require exit 1 with the sole mismatch `think` and a null reading for `reasoning`. A missing report, different mismatch or guard refusal stops this replay.

```bash
receipts=$(mktemp -d "$PWD/.temp/ollama-readback.XXXXXXXX")
status=0
env -i PROTSTRUCT_PHENIX_BIN="$HOME/phenix-2.0-5936/phenix_bin" \
  .venv/bin/python -I -B -S "$checker" --env-root "$env_root" --mode canary \
  > "$receipts/factory.json" 2> "$receipts/factory.stderr" || status=$?
printf '%s\n' "$status" > "$receipts/factory.exit"
test "$status" -eq 1
cat "$receipts/factory.json"
```

After checking the mismatch, run the adapted canary with the same environment.

```bash
status=0
env -i PROTSTRUCT_PHENIX_BIN="$HOME/phenix-2.0-5936/phenix_bin" \
  .venv/bin/python -I -B -S "$checker" --env-root "$env_root" \
  --mode canary --adapter explicit-reasoning-v1 \
  > "$receipts/canary.json" 2> "$receipts/canary.stderr" || status=$?
printf '%s\n' "$status" > "$receipts/canary.exit"
test "$status" -eq 0
cat "$receipts/canary.json"
```

Before proceeding, verify exit 0, the v1 adapter name, the three input pins and the candidate helper digest. In the sole `1b/llm` row, verify the original null and adapted false for `reasoning`, an empty adapted mismatch list, an empty `changed_other_chat_fields` list and a null `adapter_error`. The canary's `constructor_fields_match` must be true and its `all_six_constructor_fields_match` false. After verification, use the same shell and receipt directory.

```bash
status=0
env -i PROTSTRUCT_PHENIX_BIN="$HOME/phenix-2.0-5936/phenix_bin" \
  .venv/bin/python -I -B -S "$checker" --env-root "$env_root" \
  --mode all-six --adapter explicit-reasoning-v1 \
  > "$receipts/all-six.json" 2> "$receipts/all-six.stderr" || status=$?
printf '%s\n' "$status" > "$receipts/all-six.exit"
test "$status" -eq 0
cat "$receipts/all-six.json"
```

An all-six confirmation requires exit 0, the same adapter and digests, both match flags true, and both readbacks for every role. Both modes retain `selected_identifier=null`, `availability=not_assessed`, `runtime_binding=not_assessed` and `execution_authorized=false`.

On M5 the fresh installation passed `uv pip check`. The unmodified factory again returned the sole mismatch. The adapted canary and all-six reports matched the saved JSON byte for byte. The earlier negative receipt used the #2173 helper and retains its original hash.

## Digest pins

The parent's original `run1-canary.*` files are in `../qualification-evidence/ollama28/`. The worktree's private `.temp/ollama2173/` holds byte-for-byte copies, both replays' raw streams and exit statuses, and the checker patches against `cadb2c0`.

| Source or receipt | SHA-256 |
| --- | --- |
| U12 source witness | `692a0b4e082ac5f56622ca6c61b457120efa00542545c12e1672f66c01c9ec0f` |
| PHENIX factory bytes from the U12 witness | `dae8e47d81e3cb908daaecd43ef1df0a96a305e396bc29c91586c2677cef979d` |
| Private `requirements.in` | `dc11ac2071282de2cf7a720d7b6f7bd377a6e369ed276d65c184629594fe9fb5` |
| Private `requirements.lock` | `85e1761c6dc655a3f36b3d6b285b954e0d2489611c26f9de76ada68e0e751d1d` |
| Private `installed.txt` and its portable copy | `653eb05c7c756ad6ef4bf2db7b1f9541a46a70f67a031eb0bc7087f59447da98` |
| Installed urllib3 `util/connection.py` | `2633bbdb69731e5ccb5cf4e4afd65605d86c7979cc5633126f50c92d5ad74a74` |
| Adapter and launcher at `cadb2c0` | `4c4a4090efa5c7df182e0502a00e613e4e8e6c2d6e3ca5d8456ac47044315b76` |
| Hermetic tests at `cadb2c0` | `fa78082e0e44aa2ee21ff27d16d96fda781b7219051f151e757292783091a182` |
| Trace-only checker | `3d83b7452c55740130586af667f6236020403a4e583cb2944f03b9d77b7e48ee` |
| #2173 corrected checker used for the real negative canary | `93f34de9a66f544380bfce21a88b5aa5d2ff7846730bc8a46df84a5e1a167929` |
| #2173 corrected checker tests | `172152501543c7ef844313b9abf34432adb1ab56e3902cd4463db250f985ec7d` |
| #2174 checker with opt-in `explicit-reasoning-v1` | `5a202bd84b7c5653a0c5147f8c6f95d2b362a081b58c2314c22dc0938f29e020` |
| #2174 hermetic tests | `2fdba2ae4b2dd0e98a5e2390e31c563d42d5565113faedb626673f921653f5c3` |
| `run1-canary.json` and `trace-canary.json` (empty) | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `run1-canary.stderr` | `ec405f516235cf7f588f493a6860941fd584310c3b3aec6764de48ae6de5638c` |
| `trace-canary.stderr` | `52bf5d8f2155f09c496dd1dfb8081421f37a435755131595cea39b3e66837941` |
| `probe-canary.json` | `a9a0b0b027cbde141fc9af1a3634a16a74733cfda6bf2de3cf3291813fca2194` |
| `probe-canary.stderr` | `474459ca70ea7e0100478ceee0ffdabfd010d88a296d4ff77ccdeaaab1d5d40f` |
| #2174 adapted canary | `b374291a5bd82b0db1b64b01f6e51669cfca03464018990220421f497bfa5cd9` |
| #2174 all six | `0a1ac4f9b4b6da1f395c6a6e350b2d41c01d531a0c8e39de21f676ba9a7850e6` |
