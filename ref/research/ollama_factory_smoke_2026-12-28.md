# DQ06 isolated Ollama constructor check · 2026-12-28

The owner chose isolated Ollama preparation only. The dated model and embedding identity are unselected. Endpoint availability, controller wiring and runtime compatibility remain unassessed. Study execution is unauthorized. This session verified the source and dependency manifests and ran eight hermetic tests. The real constructor canary and six-slot check await parent replay. [U12 source witness](data/phenix_langchain_static_witness_2026-11-15.json) · [Controller preflight](controller_preflight_2026-12-27.md)

All fixed and factorial development profiles for 9TEU, 6QX0, 1SAR and 6LE5, and both 7TVL water profiles, remain unselected for scientific review. The proposed 56-slot Gate A Holm family and the rules for incomplete continuous pairs, unavailable tests and failed-arm ranks also await scientific review. No calibration was run or authorized. [Profile alternatives](development_restraint_qualification_2026-12-27.md) · [Gate A candidate](gate_a_conventions_2026-12-27.md)

## What the check measures

The adapter verifies the saved PHENIX 2.0-5936 witness, hashes the configured installation’s `core/llm.py` and compiles those same bytes in memory. Each slot calls its `get_llm_and_embeddings` factory with the same two undated synthetic identifiers. Canary covers `1b/llm`. All-six constructs a fresh chat and embedding pair for each of `llm`, `cheap_llm` and `command_llm` in arms 1a and 1b. The slot labels describe proposed injections. Neither controller nor planner runs. [Checker](../../scripts/adhoc/ollama_factory_smoke_2026_12_28.py) · [Hermetic fixtures](../../scripts/test_ollama_factory_smoke.py)

The Python 3.12 child starts with an empty working directory and home, no inherited credentials or proxy settings, and site startup disabled. Before loading provider code it installs a socket and subprocess audit hook and checks the entire installed distribution inventory against the 35 retained pins. Both synthetic identifiers fail the U12 dated-model check. Constructor readback covers chat and embedding model names, both base URLs, temperature zero, context 8192, seed 42, prediction limit 4096 and thinking disabled. An ignored `think=False` with an unset reasoning control fails. JSON gives per-slot observations and mismatches. Exit 0 means all requested fields matched. An audit refusal exits 3 before the operation. [Portable version pins](data/ollama_factory_2026-12-28_pins.txt)

## Reproduction

From the worktree root, the first command runs only hermetic fixtures. The two opt-in commands use the prepared private environment. The factory writes its ordinary messages to stderr and the checker writes JSON to stdout.

```bash
.venv/bin/python -B scripts/test_ollama_factory_smoke.py

bundle="$PWD/../qualification-evidence/ollama28"
checker=scripts/adhoc/ollama_factory_smoke_2026_12_28.py
export PROTSTRUCT_PHENIX_BIN="$HOME/phenix-2.0-5936/phenix_bin"
.venv/bin/python -I -B -S "$checker" --env-root "$bundle" --mode canary &&
  .venv/bin/python -I -B -S "$checker" --env-root "$bundle" --mode all-six
```

For a fresh environment, run the following in Bash after setting `bundle` and `checker` above. With the private lock present, the install verifies the lock digest and wheel hashes. A portable rebuild uses the same 35 version pins. The direct requirement is `langchain-ollama==1.2.0`, with `langchain-core==1.9.7` and `ollama==0.6.5`.

```bash
(
  set -euo pipefail
  umask 077
  pins="$PWD/ref/research/data/ollama_factory_2026-12-28_pins.txt"
  requirements=("$pins")
  if test -f "$bundle/requirements.lock"
  then
    lock_sha=85e1761c6dc655a3f36b3d6b285b954e0d2489611c26f9de76ada68e0e751d1d
    printf '%s  %s\n' "$lock_sha" "$bundle/requirements.lock" | shasum -a 256 -c -
    requirements=(--require-hashes "$bundle/requirements.lock")
  fi
  replay="$PWD/.temp/ollama28-replay"
  mkdir -p .temp
  mkdir "$replay"
  uv venv --python "$PWD/.venv/bin/python" "$replay/.venv"
  uv pip sync --python "$replay/.venv/bin/python" --only-binary :all: "${requirements[@]}"
  uv pip freeze --python "$replay/.venv/bin/python" > "$replay/installed.txt"
  cmp "$replay/installed.txt" "$pins"
  .venv/bin/python -I -B -S "$checker" --env-root "$replay" --mode canary
  .venv/bin/python -I -B -S "$checker" --env-root "$replay" --mode all-six
)
```

| Source at baseline `5aaa3afc94b5daa5068a71ee70d6ebba7f0b4bbe` plus these additions | SHA-256 |
| --- | --- |
| PHENIX factory bytes from the U12 witness | `dae8e47d81e3cb908daaecd43ef1df0a96a305e396bc29c91586c2677cef979d` |
| Private `requirements.in` | `dc11ac2071282de2cf7a720d7b6f7bd377a6e369ed276d65c184629594fe9fb5` |
| Private `installed.txt` and its portable copy | `653eb05c7c756ad6ef4bf2db7b1f9541a46a70f67a031eb0bc7087f59447da98` |
| Adapter and launcher | `4c4a4090efa5c7df182e0502a00e613e4e8e6c2d6e3ca5d8456ac47044315b76` |
| Hermetic tests | `fa78082e0e44aa2ee21ff27d16d96fda781b7219051f151e757292783091a182` |
