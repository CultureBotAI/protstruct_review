"""Construct synthetic Ollama clients from the witnessed PHENIX factory, offline."""

import argparse
from contextlib import redirect_stdout
from copy import deepcopy
import errno
from hashlib import sha256
from importlib import metadata
import json
import os
from pathlib import Path
import re
import socket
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
EXPLICIT_REASONING_V1 = "explicit-reasoning-v1"
# Bind this translation to the inputs of the retained negative canary.
V1_PINS = {
    "static_witness_sha256": "692a0b4e082ac5f56622ca6c61b457120efa00542545c12e1672f66c01c9ec0f",
    "factory_sha256": "dae8e47d81e3cb908daaecd43ef1df0a96a305e396bc29c91586c2677cef979d",
    "installed_sha256": "653eb05c7c756ad6ef4bf2db7b1f9541a46a70f67a031eb0bc7087f59447da98",
}
CHAT_FIELDS = ("model", "temperature", "num_ctx", "num_predict", "seed", "base_url")
EXPECTED = {
    "model": CHAT, "temperature": snapshot.REQUIRED_TEMPERATURE, "num_ctx": 8192,
    "num_predict": 4096, "seed": 42, "think": False, "base_url": ENDPOINT,
    "embedding_model": EMBED, "embedding_base_url": ENDPOINT,
}


def refuse(event, args=()):
    # Avoid formatting audit arguments, source lines, locals or exception messages.
    # A library can catch exceptions and the event can come from a background thread.
    try:
        trigger = event
        if event == "socket.__new__" and len(args) == 4:
            trigger += f" family={int(args[1])} type={int(args[2])} proto={int(args[3])}"
        lines = [f"Ollama smoke blocked {trigger}"]
        frame = sys._getframe(2)
        while frame is not None:
            code = frame.f_code
            lines.append(f"  {Path(code.co_filename).name}:{frame.f_lineno} {code.co_name}")
            frame = frame.f_back
        os.write(2, ("\n".join(lines) + "\n").encode())
    finally:
        os._exit(3)


def is_urllib3_ipv6_import_probe(constructor):
    """Recognize socket.socket called directly by urllib3's module-level ::1 check."""
    module = sys.modules.get("urllib3.util.connection")
    probe = getattr(module, "_has_ipv6", None)
    caller = constructor.f_back
    if (constructor.f_code is not socket.socket.__init__.__code__ or caller is None
            or caller.f_code is not getattr(probe, "__code__", None)):
        return False
    importer = caller.f_back
    return (caller.f_locals.get("host") == "::1" and importer is not None
            and importer.f_globals is vars(module) and importer.f_code.co_name == "<module>")


def deny_external_calls(event, args):
    if (event == "socket.__new__" and args[1:] == (socket.AF_INET6, socket.SOCK_STREAM, 0)
            and is_urllib3_ipv6_import_probe(sys._getframe(1))):
        # urllib3 handles this ordinary capability failure. No socket reaches the OS.
        os.write(2, b"Ollama smoke denied AF_INET6 creation in urllib3.util.connection._has_ipv6\n")
        raise OSError(errno.EAFNOSUPPORT, "IPv6 socket creation disabled in constructor smoke")
    if (event.startswith("socket.") and event != "socket.gethostname") or event in {
        "subprocess.Popen", "os.posix_spawn", "os.system", "os.exec", "os.fork", "os.forkpty",
    }:
        refuse(event, args)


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


def readback(chat, embedding, *, exact_types):
    # Ignored extras can retain 'think' even when the declared control is unset.
    fields = getattr(type(chat), "model_fields", {})
    think_field = next((key for key in ("reasoning", "think") if key in fields), None)
    observed = {key: getattr(chat, key, None) for key in CHAT_FIELDS}
    observed.update(
        think=getattr(chat, think_field, None) if think_field else None,
        embedding_model=getattr(embedding, "model", None),
        embedding_base_url=getattr(embedding, "base_url", None),
    )
    differences = []
    for key, value in EXPECTED.items():
        allowed_types = (int, float) if key == "temperature" and not exact_types else (type(value),)
        if type(observed[key]) not in allowed_types or observed[key] != value:
            differences.append(key)
    return {
        "chat_class": f"{type(chat).__module__}.{type(chat).__qualname__}",
        "embedding_class": f"{type(embedding).__module__}.{type(embedding).__qualname__}",
        "think_field": think_field, "observed": observed, "mismatched_fields": differences,
    }


def same_setting(before, after):
    """Preserve scalar types even inside a provider option such as client_kwargs."""
    if type(before) is not type(after):
        return False
    if isinstance(before, dict):
        before_keys = {(type(key), key) for key in before}
        after_keys = {(type(key), key) for key in after}
        return before_keys == after_keys and all(same_setting(value, after[key]) for key, value in before.items())
    if isinstance(before, (list, tuple)):
        return len(before) == len(after) and all(same_setting(a, b) for a, b in zip(before, after))
    return before == after


def chat_settings(chat):
    return {key: getattr(chat, key) for key in type(chat).model_fields} | (chat.model_extra or {})


def explicit_reasoning_v1(chat, embedding, original):
    result = {"factory_readback": original, "adapted_readback": None, "adapter_error": None}
    if (original["chat_class"] != "langchain_ollama.chat_models.ChatOllama"
            or original["embedding_class"] != "langchain_ollama.embeddings.OllamaEmbeddings"
            or original["think_field"] != "reasoning" or getattr(chat, "reasoning", ...) is not None
            or not set(CHAT_FIELDS).issubset(type(chat).model_fields)
            or not {"model", "base_url"}.issubset(getattr(type(embedding), "model_fields", {}))
            or (hasattr(chat, "think") and chat.think is not False)
            or original["mismatched_fields"] != ["think"]):
        result["adapter_error"] = "factory readback differs from the witnessed canary"
        return result

    # Start with the returned object's settings, including any other explicitly
    # supplied Pydantic fields. Reuse the factory's original embedding object.
    before_settings = chat_settings(chat)
    settings = {key: before_settings[key] for key in chat.model_fields_set.union(CHAT_FIELDS)}
    settings["reasoning"] = False
    with redirect_stdout(sys.stderr):
        try:
            adapted = type(chat)(**deepcopy(settings))
        except Exception as exc:
            result["adapter_error"] = f"chat constructor raised {type(exc).__name__}"
            return result
    after = readback(adapted, embedding, exact_types=True)
    result["adapted_readback"] = after
    if type(adapted) is not type(chat) or adapted is chat:
        result["adapter_error"] = "constructor did not return a fresh chat of the witnessed class"
        return result
    # Include declared settings outside the receipt's measured fields and any
    # retained extras. Report names only for these additional provider settings.
    after_settings = chat_settings(adapted)
    names = (before_settings.keys() | after_settings.keys()) - {"reasoning"}
    changed = sorted(
        key for key in names if not same_setting(before_settings.get(key, ...), after_settings.get(key, ...))
    )
    result["changed_other_chat_fields"] = changed
    if changed or after["mismatched_fields"] or after["think_field"] != "reasoning":
        result["adapter_error"] = "adapted readback differs from the requested translation"
    return result


def construct_slots(factory, slots, *, adapter=None, pins=None):
    if adapter is not None:
        if adapter != EXPLICIT_REASONING_V1:
            raise ValueError(f"Unknown adapter {adapter}")
        if pins != V1_PINS:
            raise ValueError(f"{adapter} requires the witnessed factory, static witness and installed version pins")
    rows = []
    for arm, role in slots:
        with redirect_stdout(sys.stderr):
            chat, embedding = factory(
                provider="ollama", llm_model_name=CHAT, embedding_model_name=EMBED,
                temperature=snapshot.REQUIRED_TEMPERATURE, ollama_base_url=ENDPOINT,
                num_ctx=8192, seed=42, json_mode=False,
            )
        original = readback(chat, embedding, exact_types=adapter is not None)
        record = explicit_reasoning_v1(chat, embedding, original) if adapter else original
        rows.append({"arm": arm, "role": role, **record})
    return rows


def clean_environment(work):
    return {"HOME": str(work), "TMPDIR": str(work), "NO_PROXY": "*"}


def worker(environment, prefix, mode, adapter=None):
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
    pins = {"factory_sha256": source_sha, "installed_sha256": pins_sha,
            "static_witness_sha256": manifest.STATIC_LANGCHAIN_WITNESS_SHA256}
    rows = construct_slots(factory, slots, adapter=adapter, pins=pins)
    details = {}
    if adapter is None:
        passed = all(not row["mismatched_fields"] for row in rows)
    else:
        covered = tuple((row["arm"], row["role"]) for row in rows)
        count = 1 if mode == "canary" else 6
        passed = (covered == slots and len(set(covered)) == count
                  and all(row["adapter_error"] is None for row in rows))
        details = {"adapter": adapter, "all_six_constructor_fields_match": mode == "all-six" and passed}
    print(json.dumps({
        "scope": "isolated_synthetic_constructors_only", "mode": mode,
        "constructor_fields_match": passed, "roles": rows, "python": sys.version.split()[0],
        **pins, **details,
        "helper_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
        "selected_identifier": None, "availability": snapshot.AVAILABILITY_STATUS,
        "runtime_binding": snapshot.RUNTIME_BINDING_STATUS, "execution_authorized": False,
    }, indent=2))
    return 0 if passed else 1


def launch(environment, mode, adapter=None):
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
            "--env-root", str(environment), "--mode", mode, *(["--adapter", adapter] if adapter else []),
            "--worker-prefix",
            str(toolchain.PHENIX_BIN.parent.resolve(strict=True)),
        ], env=clean_environment(work), cwd=work, stdin=subprocess.DEVNULL, check=False).returncode


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--env-root", required=True, type=Path, help="directory containing .venv and installed.txt")
    parser.add_argument("--mode", required=True, choices=("canary", "all-six"))
    parser.add_argument("--adapter", choices=(EXPLICIT_REASONING_V1,),
                        help="opt in to a versioned translation of the witnessed factory readback")
    parser.add_argument("--worker-prefix", type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args()
    environment = args.env_root.resolve()
    try:
        if args.worker_prefix is not None:
            return worker(environment, args.worker_prefix, args.mode, args.adapter)
        return launch(environment, args.mode, args.adapter)
    except (OSError, ValueError, ImportError) as exc:
        parser.exit(1, f"Ollama constructor smoke failed. {exc}\n")


if __name__ == "__main__":
    sys.exit(main())
