"""Construct synthetic Ollama clients from the witnessed PHENIX factory, offline."""

import argparse
from contextlib import redirect_stdout
from hashlib import sha256
from importlib import metadata
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))
import phenix_stage2_manifest as manifest  # noqa: E402
import phenix_stage2_snapshot as snapshot  # noqa: E402

FACTORY = Path(manifest.SITE_PACKAGES_REL_PATH) / "libtbx/langchain/core/llm.py"
PINS = manifest.REPO_ROOT / "ref/research/data/ollama_factory_2026-12-28_pins.txt"
CHAT = "synthetic-constructor-only-no-such-chat-model"
EMBED = "synthetic-constructor-only-no-such-embedding-model"
ENDPOINT = "http://localhost:11434"
CANARY = (("1b", "llm"),)


def deny_external_calls(event, args):
    # gethostname reads the local host name. All socket creation and resolution are forbidden.
    if (event.startswith("socket.") and event != "socket.gethostname") or event in {
        "subprocess.Popen", "os.posix_spawn", "os.system", "os.exec", "os.fork", "os.forkpty",
    }:
        # A library may catch an exception during import or in a background thread.
        os.write(2, f"Ollama smoke blocked {event}\n".encode())
        os._exit(3)


def load_factory(prefix):
    witness = json.loads(manifest._read_verified_repo_bytes(
        manifest.REPO_ROOT, manifest.STATIC_LANGCHAIN_WITNESS_PATH, manifest.STATIC_LANGCHAIN_WITNESS_SHA256,
    ))
    relative = FACTORY.as_posix()
    path_id = f"{manifest.PORTABLE_PHENIX_PREFIX}/{relative}"
    pin, = (row["sha256"] for row in witness["files"] if row["path"] == path_id)
    source = manifest._resolve_within_prefix(prefix / FACTORY, prefix)
    raw = manifest._read_verified_repo_bytes(prefix, source.relative_to(prefix).as_posix(), pin)
    module = {"__name__": "_witnessed_ollama_factory", "__file__": path_id}
    exec(compile(raw, path_id, "exec"), module)
    return module["get_llm_and_embeddings"], pin


def check_distributions(installed, site):
    pins = PINS.read_bytes()
    if installed.read_bytes() != pins:
        raise ValueError("installed.txt differs from the retained version pins")
    expected = dict(line.split("==") for line in pins.decode("ascii").splitlines())
    actual = {}
    for dist in metadata.distributions(path=[str(site)]):
        name = re.sub(r"[-_.]+", "-", dist.metadata["Name"]).lower()
        if name in actual:
            raise ValueError(f"Duplicate distribution {name}")
        actual[name] = dist.version
    if expected != actual:
        changed = sorted(name for name in expected.keys() | actual.keys() if expected.get(name) != actual.get(name))
        raise ValueError(f"Isolated distribution versions differ for {', '.join(changed)}")
    return sha256(pins).hexdigest()


def construct_slots(factory, slots):
    rows = []
    for arm, role in slots:
        with redirect_stdout(sys.stderr):
            chat, embedding = factory(
                provider="ollama", llm_model_name=CHAT, embedding_model_name=EMBED,
                temperature=snapshot.REQUIRED_TEMPERATURE, ollama_base_url=ENDPOINT,
                num_ctx=8192, seed=42, json_mode=False,
            )
        # Read the adapter's declared reasoning control. Ignored extras can retain a raw
        # 'think' kwarg even when the effective 'reasoning' control is still unset.
        fields = getattr(type(chat), "model_fields", {})
        think_field = next((key for key in ("reasoning", "think") if key in fields), None)
        expected = {
            "model": CHAT, "temperature": snapshot.REQUIRED_TEMPERATURE, "num_ctx": 8192,
            "num_predict": 4096, "seed": 42, "think": False, "base_url": ENDPOINT,
            "embedding_model": EMBED, "embedding_base_url": ENDPOINT,
        }
        observed = {key: getattr(chat, key, None) for key in
                    ("model", "temperature", "num_ctx", "num_predict", "seed", "base_url")}
        observed.update(
            think=getattr(chat, think_field, None) if think_field else None,
            embedding_model=getattr(embedding, "model", None),
            embedding_base_url=getattr(embedding, "base_url", None),
        )
        differences = []
        for key, value in expected.items():
            allowed_types = (int, float) if key == "temperature" else (type(value),)
            if type(observed[key]) not in allowed_types or observed[key] != value:
                differences.append(key)
        rows.append({
            "arm": arm, "role": role, "chat_class": f"{type(chat).__module__}.{type(chat).__qualname__}",
            "embedding_class": f"{type(embedding).__module__}.{type(embedding).__qualname__}",
            "think_field": think_field,
            "observed": observed, "mismatched_fields": differences,
        })
    return rows


def clean_environment(work):
    return {"HOME": str(work), "TMPDIR": str(work), "NO_PROXY": "*"}


def worker(environment, prefix, mode):
    sys.addaudithook(deny_external_calls)
    if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
        raise ValueError("Worker requires -I -S -B")
    work = Path.cwd()
    env = clean_environment(work)
    if any(os.environ.get(k) != v for k, v in env.items()) or any(work.iterdir()):
        raise ValueError("Worker requires an empty temporary home, working directory and proxy bypass")
    # Drop interpreter/platform additions to the launcher's exact allowlist.
    for key in os.environ.keys() - env.keys():
        del os.environ[key]
    venv = environment / ".venv"
    if sys.version_info[:2] != (3, 12) or Path(sys.executable).parent.parent != venv:
        raise ValueError("Worker requires the designated isolated Python 3.12 interpreter")
    # Python 3.12 -S skips both site initialization and venv prefix adjustment.
    # Append only verified site-packages. Executable .pth files never run.
    site = venv / "lib/python3.12/site-packages"
    pins_sha = check_distributions(environment / "installed.txt", site)
    sys.path.append(str(site))
    factory, source_sha = load_factory(prefix)
    slots = CANARY if mode == "canary" else snapshot.CANONICAL_ARM_ROLE_SLOTS
    rows = construct_slots(factory, slots)
    passed = all(not row["mismatched_fields"] for row in rows)
    print(json.dumps({
        "scope": "isolated_synthetic_constructors_only", "mode": mode,
        "constructor_fields_match": passed, "roles": rows, "python": sys.version.split()[0],
        "factory_sha256": source_sha, "installed_sha256": pins_sha,
        "static_witness_sha256": manifest.STATIC_LANGCHAIN_WITNESS_SHA256,
        "helper_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
        "selected_identifier": None, "availability": snapshot.AVAILABILITY_STATUS,
        "runtime_binding": snapshot.RUNTIME_BINDING_STATUS, "execution_authorized": False,
    }, indent=2))
    return 0 if passed else 1


def launch(environment, mode):
    import toolchain

    venv = environment / ".venv"
    if not (venv / "pyvenv.cfg").is_file() or venv.resolve() == (manifest.REPO_ROOT / ".venv").resolve():
        raise ValueError("Supply the separate adapter environment with its own .venv")
    scratch = manifest.REPO_ROOT / ".temp"
    scratch.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="ollama-smoke-", dir=scratch) as directory:
        work = Path(directory).resolve()
        return subprocess.run([
            str(venv / "bin/python"), "-I", "-B", "-S", str(Path(__file__).resolve()),
            "--env-root", str(environment), "--mode", mode, "--worker-prefix",
            str(toolchain.PHENIX_BIN.parent.resolve(strict=True)),
        ], env=clean_environment(work), cwd=work, stdin=subprocess.DEVNULL, check=False).returncode


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--env-root", required=True, type=Path, help="directory containing .venv and installed.txt")
    parser.add_argument("--mode", required=True, choices=("canary", "all-six"))
    parser.add_argument("--worker-prefix", type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args()
    environment = args.env_root.resolve()
    try:
        if args.worker_prefix is not None:
            return worker(environment, args.worker_prefix, args.mode)
        return launch(environment, args.mode)
    except (OSError, ValueError, ImportError) as exc:
        parser.exit(1, f"Ollama constructor smoke failed. {exc}\n")


if __name__ == "__main__":
    sys.exit(main())
