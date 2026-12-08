#!/usr/bin/env python3
"""One dated precommit first-user check; PRIMARY executes this operational recipe.

From resource-wt-8272:
  .venv/bin/python scripts/adhoc/first_use_clean_checkout_2026_12_08.py \
      --output-root ../first-use-clean-checkout-8279-01

Locally clone the exact source HEAD without hardlinks, overlay the explicit
uncommitted candidate, bootstrap a new locked Python 3.12 environment, then run
the existing first-use canary. Retain every destination and failure. This is
neither a full-gate run nor a claim that the candidate overlay is committed.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import stat
import subprocess
import sys

SOURCE = Path(__file__).resolve().parents[2]
FORBIDDEN_PARTS = {
    ".git", ".venv", "__pycache__", ".pytest_cache", ".ruff_cache", ".mypy_cache",
    ".temp", ".orchestration", ".aws", ".ssh", ".gnupg", ".cache",
    ".bench_cache_t13", ".bench_cache_t16", "bench_cache_t13", "bench_cache_t16",
}
FORBIDDEN_NAMES = {".netrc", ".npmrc", ".pypirc", ".git-credentials", ".gitconfig"}


def write_json(path: Path, value: dict) -> None:
    path.write_text(json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")


def digest(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            value.update(block)
    return value.hexdigest()


def environment() -> dict[str, str]:
    # Do not propagate active virtualenvs, Python paths, UV/PIP credentials,
    # cloud tokens, Git overrides or private index settings into the clone.
    result = {key: os.environ[key] for key in ("HOME", "PATH", "USER", "LOGNAME", "TMPDIR", "LANG", "LC_ALL")
              if key in os.environ}
    result.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
                  GIT_OPTIONAL_LOCKS="0", GIT_TERMINAL_PROMPT="0",
                  PYTHONNOUSERSITE="1", PYTHONDONTWRITEBYTECODE="1",
                  UV_NO_CONFIG="1", UV_NO_PROGRESS="1")
    return result


def safe_relative(name: str) -> Path:
    path = PurePosixPath(name)
    if path.is_absolute() or not path.parts or any(part in {".", ".."} for part in path.parts):
        raise ValueError(f"unsafe candidate path: {name!r}")
    if (any(part.casefold() in FORBIDDEN_PARTS for part in path.parts)
            or path.name.casefold() in FORBIDDEN_NAMES
            or path.name.casefold() == ".env" or path.name.casefold().startswith(".env.")
            or path.suffix.casefold() in {".pyc", ".pyo"}):
        raise ValueError(f"candidate includes cache, coordination or credential path: {name!r}")
    return Path(*path.parts)


def plain_parents(root: Path, relative: Path, *, create: bool = False) -> None:
    cursor = root
    for part in relative.parts[:-1]:
        cursor = cursor / part
        try:
            mode = cursor.lstat().st_mode
        except FileNotFoundError:
            if not create:
                raise ValueError(f"candidate parent is absent: {cursor}") from None
            cursor.mkdir()
        else:
            if not stat.S_ISDIR(mode):
                raise ValueError(f"candidate parent is not a literal directory: {cursor}")


def file_inventory(root: Path, names: list[str]) -> dict:
    entries = {}
    for name in names:
        relative = safe_relative(name)
        plain_parents(root, relative)
        path = root / relative
        before = path.lstat()
        if stat.S_ISLNK(before.st_mode):
            target = os.readlink(path)
            entries[name] = {"kind": "symlink", "literal_target": target,
                             "target_sha256": hashlib.sha256(os.fsencode(target)).hexdigest()}
        elif stat.S_ISREG(before.st_mode):
            entries[name] = {"kind": "regular_file", "sha256": digest(path),
                             "size_bytes": before.st_size, "mode": stat.S_IMODE(before.st_mode)}
        else:
            raise ValueError(f"candidate is not a regular file or literal symlink: {name!r}")
        after = path.lstat()
        if (before.st_dev, before.st_ino, before.st_mode, before.st_size, before.st_mtime_ns) != (
                after.st_dev, after.st_ino, after.st_mode, after.st_size, after.st_mtime_ns):
            raise ValueError(f"candidate changed during inventory: {name!r}")
    return {"files": entries}


def overlay(source: Path, checkout: Path, staging: Path, inventory: dict) -> None:
    staging.mkdir(mode=0o700)
    for index, (name, entry) in enumerate(inventory["files"].items()):
        relative = safe_relative(name)
        plain_parents(source, relative)
        plain_parents(checkout, relative, create=True)
        staged = staging / f"{index:08d}"
        if entry["kind"] == "symlink":
            os.symlink(entry["literal_target"], staged)
        else:
            with (source / relative).open("rb") as incoming, staged.open("xb") as outgoing:
                shutil.copyfileobj(incoming, outgoing, length=1024 * 1024)
            staged.chmod(entry["mode"])
        # Replace only a named clone file/link; never follow a destination link.
        os.replace(staged, checkout / relative)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-root", type=Path, required=True,
                        help="New directory outside this source worktree, inside canonical .temp")
    parser.add_argument("--uv", type=Path, help="Optional explicit uv executable")
    args = parser.parse_args()
    git = shutil.which("git")
    uv = str(args.uv.resolve()) if args.uv is not None else shutil.which("uv")
    if not git or not uv:
        parser.error("git and uv must already be installed")
    env = environment()
    commands = []
    pending_logs = []
    logs = None
    output = None
    checkout = None
    source_before = None
    source_index = None
    head = None
    execution_started = False
    post_checked = False
    receipt = {"status": "preflight", "source": str(SOURCE),
               "started_at": dt.datetime.now(dt.timezone.utc).isoformat(),
               "candidate_kind": "detached base HEAD plus explicit uncommitted source overlay",
               "full_gate_run": False, "commands": commands}

    def run(label: str, argv: list[str], cwd: Path, *, offline: bool = False) -> bytes:
        command_env = {**env, **({"UV_OFFLINE": "1"} if offline else {})}
        record = {"label": label, "argv": argv, "cwd": str(cwd), "returncode": None,
                  "stdout": f"logs/{label}.stdout", "stderr": f"logs/{label}.stderr"}
        try:
            result = subprocess.run(argv, cwd=cwd, env=command_env, capture_output=True, check=False)
            stdout, stderr = result.stdout, result.stderr
            record["returncode"] = result.returncode
        except OSError as exc:
            stdout, stderr = b"", str(exc).encode("utf-8")
            record["spawn_error"] = str(exc)
        commands.append(record)
        if logs is None:
            pending_logs.append((label, stdout, stderr))
        else:
            (logs / f"{label}.stdout").write_bytes(stdout)
            (logs / f"{label}.stderr").write_bytes(stderr)
            write_json(output / "recipe-receipt.json", receipt)
        if record["returncode"] != 0:
            raise ValueError(f"{label} exit status {record['returncode']}; inspect its retained command logs")
        return stdout

    def git_run(label: str, root: Path, *arguments: str) -> bytes:
        return run(label, [git, "-c", f"core.hooksPath={os.devnull}", "-c", "init.templateDir=",
                           "-C", str(root), *arguments], root)

    def candidate_paths(root: Path, label: str) -> tuple[list[str], str]:
        deleted = git_run(label + "-deletions", root, "diff", "--no-ext-diff", "--name-only",
                          "--diff-filter=D", "-z", "HEAD", "--")
        if deleted:
            raise ValueError("this bounded recipe refuses tracked deletions")
        index = git_run(label + "-index", root, "ls-files", "--stage", "-z")
        names = []
        for entry in index.split(b"\0"):
            if not entry:
                continue
            header, name = entry.split(b"\t", 1)
            mode, _, stage = header.split()
            if stage != b"0" or mode not in {b"100644", b"100755", b"120000"}:
                raise ValueError("unmerged index entries or submodules are outside this recipe")
            names.append(name.decode("utf-8"))
        untracked = git_run(label + "-untracked", root, "ls-files", "--others", "--exclude-standard", "-z")
        names.extend(name.decode("utf-8") for name in untracked.split(b"\0") if name)
        return sorted(set(names)), hashlib.sha256(index).hexdigest()

    def check_after_execution() -> None:
        source_paths_after, source_index_after = candidate_paths(SOURCE, "source-after")
        checkout_paths_after, _ = candidate_paths(checkout, "checkout-after")
        source_after = file_inventory(SOURCE, source_paths_after)
        checkout_after = file_inventory(checkout, checkout_paths_after)
        write_json(output / "source-after.json", source_after)
        write_json(output / "checkout-after.json", checkout_after)
        source_head_after = git_run("source-head-after", SOURCE, "rev-parse", "HEAD").decode().strip()
        checkout_head_after = git_run("checkout-head-after", checkout, "rev-parse", "HEAD").decode().strip()
        unchanged = (source_after == source_before and checkout_after == source_before
                     and source_index_after == source_index and source_head_after == head
                     and checkout_head_after == head)
        receipt["source_checkout_match_after"] = unchanged
        if not unchanged:
            raise ValueError("source or checkout identity changed during bootstrap/canary execution")

    try:
        top = Path(git_run("source-root", SOURCE, "rev-parse", "--show-toplevel").decode().strip()).resolve()
        if top != SOURCE:
            raise ValueError("recipe source is not the owning worktree root")
        common_raw = git_run("common-git-directory", SOURCE, "rev-parse", "--git-common-dir").decode().strip()
        common = (SOURCE / common_raw).resolve()
        if common.name != ".git":
            raise ValueError("this recipe requires the canonical repository's ordinary .git directory")
        canonical_temp = common.parent / ".temp"
        requested = Path(os.path.abspath(args.output_root))
        resolved = requested.resolve()
        if (resolved != requested or canonical_temp.is_symlink()
                or canonical_temp not in resolved.parents
                or resolved == SOURCE or SOURCE in resolved.parents or resolved in SOURCE.parents):
            raise ValueError("output must be a literal new canonical .temp path outside the source worktree")
        resolved.mkdir(mode=0o700, parents=True, exist_ok=False)
        output = resolved
        logs = output / "logs"
        logs.mkdir()
        for label, stdout, stderr in pending_logs:
            (logs / f"{label}.stdout").write_bytes(stdout)
            (logs / f"{label}.stderr").write_bytes(stderr)
        receipt["output_root"] = str(output)
        head = git_run("source-head-before", SOURCE, "rev-parse", "--verify", "HEAD").decode().strip()
        source_paths, source_index = candidate_paths(SOURCE, "source-before")
        head_paths = {name.decode("utf-8") for name in git_run(
            "base-tree-paths", SOURCE, "ls-tree", "-r", "--name-only", "-z", head,
        ).split(b"\0") if name}
        if head_paths - set(source_paths):
            raise ValueError("base-tree paths are missing from the candidate; deletions are not supported")
        source_before = file_inventory(SOURCE, source_paths)
        if (SOURCE / ".python-version").read_text().strip() != "3.12":
            raise ValueError("the frozen repository-selected Python must be 3.12")
        write_json(output / "source-before.json", source_before)
        receipt.update(status="copying_candidate", base_head=head, source_index_sha256=source_index,
                       source_file_count=len(source_paths), source_manifest_sha256=digest(output / "source-before.json"))
        write_json(output / "recipe-receipt.json", receipt)
        print("Cloning the local base and overlaying the explicit source candidate", flush=True)
        checkout = output / "checkout"
        git_run("local-clone", SOURCE, "clone", "--local", "--no-hardlinks", "--no-checkout",
                "--no-recurse-submodules", "--", str(SOURCE), str(checkout))
        git_run("detach-base", checkout, "checkout", "--detach", head)
        if git_run("checkout-head-before", checkout, "rev-parse", "HEAD").decode().strip() != head:
            raise ValueError("local clone does not identify the exact captured source HEAD")
        overlay(SOURCE, checkout, output / "overlay-staging", source_before)
        checkout_paths, _ = candidate_paths(checkout, "checkout-before")
        checkout_before = file_inventory(checkout, checkout_paths)
        write_json(output / "checkout-before.json", checkout_before)
        source_paths_preexec, source_index_preexec = candidate_paths(SOURCE, "source-preexec")
        source_preexec = file_inventory(SOURCE, source_paths_preexec)
        write_json(output / "source-preexec.json", source_preexec)
        if source_preexec != source_before or source_index_preexec != source_index or checkout_before != source_before:
            raise ValueError("source or overlay differs from the captured candidate before execution")
        if git_run("source-head-preexec", SOURCE, "rev-parse", "HEAD").decode().strip() != head:
            raise ValueError("source HEAD changed before execution")
        if (checkout / ".venv").exists() or (checkout / ".venv").is_symlink():
            raise ValueError("fresh checkout already contains a virtual environment")
        receipt.update(status="bootstrapping_fresh_environment", source_checkout_match_before=True,
                       virtual_environment_absent_before=True)
        execution_started = True
        run("uv-version", [uv, "--version"], checkout)
        print("Bootstrapping the new locked Python 3.12 benchmark+slides environment", flush=True)
        run("uv-sync", [uv, "sync", "--python", "3.12", "--locked", "--extra", "benchmark", "--extra", "slides"], checkout)
        python = checkout / ".venv/bin/python"
        if (checkout / ".venv").is_symlink() or not python.is_file():
            raise ValueError("bootstrap did not create the new checkout-local virtual environment")
        inventory_code = (
            "import importlib.metadata,json,platform,sys; "
            "print(json.dumps({'executable':sys.executable,'version':sys.version,"
            "'version_info':list(sys.version_info[:3]),'prefix':sys.prefix,'base_prefix':sys.base_prefix,"
            "'platform':platform.platform(),'packages':sorted("
            "[{'name':d.metadata['Name'],'version':d.version} for d in importlib.metadata.distributions()],"
            "key=lambda d:(d['name'].lower(),d['version']))},indent=2))"
        )
        interpreter = json.loads(run("fresh-python-inventory", [str(python), "-c", inventory_code], checkout, offline=True))
        write_json(output / "environment-inventory.json", interpreter)
        if interpreter["version_info"][:2] != [3, 12] or Path(interpreter["prefix"]).resolve() != checkout / ".venv":
            raise ValueError("bootstrap did not select a fresh checkout-local Python 3.12 environment")
        receipt["fresh_interpreter"] = interpreter["executable"]
        receipt["status"] = "running_existing_first_use_canary"
        print("Running the existing offline first-use canary with native configuration unavailable", flush=True)
        canary_output = checkout / ".temp/clean-checkout-first-use"
        run("first-use-canary", [str(python), "scripts/adhoc/assessment_first_use_2026_12_08.py",
                                  "--canary", "--output-dir", str(canary_output)], checkout, offline=True)
        canary_receipt = canary_output / "canary-receipt.json"
        shutil.copyfile(canary_receipt, output / "canary-receipt.json")
        if json.loads(canary_receipt.read_text())["status"] != "verified":
            raise ValueError("the existing canary did not return its verified receipt")
        receipt["canary_receipt_sha256"] = digest(canary_receipt)
        post_checked = True
        check_after_execution()
        receipt.update(status="verified_precommit_overlay", source_checkout_match_after=True,
                       completed_at=dt.datetime.now(dt.timezone.utc).isoformat())
        write_json(output / "recipe-receipt.json", receipt)
        print(output / "recipe-receipt.json")
        return 0
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
        receipt.update(status="failed", error_type=type(exc).__name__, reason=str(exc))
        if execution_started and not post_checked:
            try:
                check_after_execution()
            except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as post_exc:
                receipt["post_execution_inventory_error"] = str(post_exc)
        if output is not None:
            write_json(output / "recipe-receipt.json", receipt)
        print(f"clean-checkout recipe refused: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
