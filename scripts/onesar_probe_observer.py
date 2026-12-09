#!/usr/bin/env python3
"""Build and decode the separately identified, output-only T05 Probe observer.

This observer records native selection and generated-node populations. It does
not attest to the internals of either installed Probe binary. Admission also
requires the caller to retain successful stock and observer invocations with
identical input/arguments and byte-identical raw contacts or count output.
Generated water hydrogens retain observer-local identities, never invented PDB
atom keys. The existing ``onesar_t05_population`` v1 contract is unchanged.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
import stat
from pathlib import Path
from typing import Any

if __package__:
    from . import toolchain
else:
    import toolchain


TRACE_HEADER = "PROTSTRUCT_PROBE_OBSERVER\t1"
REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE_DIR = REPO_ROOT / "ref/research/data/probe_835c2c63_source"
OBSERVER_INCLUDE = Path(__file__).resolve().parent / "adhoc/onesar_probe_observer_v1.c"
UPSTREAM_COMMIT = "835c2c63dd14b8c30599900b07c2296925cc933c"
SOURCE_MANIFEST_SHA256 = "75a20e48eefb2bc5334dab54f47ccdb5381504391f7c63a1ee41a93c039d105c"
PROBE_SOURCE_SHA256 = "581ad911b362af3910a92714f1d8a65098ecee42436c0f301514f3fa070017df"
_SOURCE_STEMS = (
    "abin", "atomprops", "autobondrot", "dots", "geom3d", "hybrid_36_c",
    "parse", "probe", "readPDBrecs", "select", "stdconntable", "utility",
)
_SOURCE_NAMES = {stem + suffix for stem in _SOURCE_STEMS for suffix in (".c", ".h")} | {
    "CMakeLists.txt", "LICENSE.txt", "Makefile", "README.probe.txt",
}
_INTEGER = re.compile(r"(?:0|[1-9][0-9]*|-[1-9][0-9]*)\Z")
_HEX_FLOAT = re.compile(r"-?0x[0-9a-f]+(?:\.[0-9a-f]+)?p[+-][0-9]+\Z")
_RAW_FIELDS = (
    ("chain_hex", 4),
    ("segid_hex", 4),
    ("hy36_residue_hex", 4),
    ("resname_hex", 3),
    ("atomname_hex", 4),
    ("icode_hex", 1),
    ("altloc_hex", 1),
)


def _sha256(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _plain_path(path: Path) -> Path:
    """Reject symlink components without silently canonicalizing their targets."""
    if ".." in path.parts:
        raise ValueError("parent traversal is not supported for observer-owned paths")
    absolute = path if path.is_absolute() else Path.cwd() / path
    for component in (*reversed(absolute.parents), absolute):
        if component.is_symlink():
            raise ValueError(f"symlink path component: {component}")
    return absolute


def _read_regular(path: Path) -> bytes:
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(descriptor, "rb") as handle:
        before = os.fstat(handle.fileno())
        if not stat.S_ISREG(before.st_mode):
            raise ValueError(f"not a regular file: {path}")
        raw = handle.read()
        after = os.fstat(handle.fileno())
        fields = ("st_dev", "st_ino", "st_size", "st_mtime_ns", "st_ctime_ns")
        if any(getattr(before, name) != getattr(after, name) for name in fields):
            raise ValueError(f"file changed during observation: {path}")
    return raw


def _source_closure(source_dir: Path) -> dict[str, bytes]:
    source_dir = _plain_path(source_dir)
    manifest = _read_regular(source_dir / "SOURCE_SHA256SUMS")
    if _sha256(manifest) != SOURCE_MANIFEST_SHA256:
        raise ValueError("Probe source manifest does not match the pinned upstream closure")
    entries: dict[str, str] = {}
    for line in manifest.decode("ascii").splitlines():
        match = re.fullmatch(r"([0-9a-f]{64})  ([A-Za-z0-9_.]+)", line)
        if match is None or match[2] in entries:
            raise ValueError("invalid or duplicate source manifest entry")
        entries[match[2]] = match[1]
    if set(entries) != _SOURCE_NAMES:
        raise ValueError("source manifest is not the exact 28-file build closure")
    result = {}
    for name, expected in entries.items():
        raw = _read_regular(source_dir / name)
        if _sha256(raw) != expected:
            raise ValueError(f"Probe source closure mismatch: {name}")
        result[name] = raw
    return result


def patch_probe_source(source_bytes: bytes) -> bytes:
    """Insert only observation calls into the exact pinned upstream probe.c.

    The six edits preserve the original expressions and their order. An
    unsupported source revision is refused instead of fuzzily patched.
    """
    if _sha256(source_bytes) != PROBE_SOURCE_SHA256:
        raise ValueError("observer patch requires the pinned upstream probe.c")
    patches = (
        (
            b'#include "probe.h"\n\n#define INLINE_FOR_SPEED 1',
            b'#include "probe.h"\n/* Modified for separately identified ProtStruct output-only observation. */\n#include "onesar_probe_observer_v1.c"\n\n#define INLINE_FOR_SPEED 1',
        ),
        (
            b"         selectSource(allMainAtoms, srcPat, SET1, targPat, SET2, ignorePat);",
            b"         selectSource(allMainAtoms, srcPat, SET1, targPat, SET2, ignorePat);\n         t05_observer_begin(allMainAtoms);",
        ),
        (
            b"    /* Dump the atom information if we've been asked to. */",
            b"    t05_observer_phase(\"effective\", allMainAtoms);\n    /* Dump the atom information if we've been asked to. */",
        ),
        (
            b"                       addNeighbor(newH, (usesMovingAtoms ? bbins : abins));",
            b"                       addNeighbor(newH, (usesMovingAtoms ? bbins : abins));\n                       t05_observer_generated(newH, orig, usesMovingAtoms);",
        ),
        (
            b"int countSelected(atom *theAtoms, int srcFlag)\n{\n   atom *a = NULL;\n   int ns = 0;\n   for(a = theAtoms; a; a = a->next) {\n      if (a->flags & srcFlag) { ns++; }\n   }\n   return ns;\n}",
            b"int countSelected(atom *theAtoms, int srcFlag)\n{\n   atom *a = NULL;\n   int ns = 0;\n   for(a = theAtoms; a; a = a->next) {\n      if (a->flags & srcFlag) { ns++; }\n   }\n   t05_observer_count(theAtoms, srcFlag, ns);\n   return ns;\n}",
        ),
        (
            b"   disposeListOfResidues(resLst);          resLst = NULL;\n   disposeListOfAtoms(allMainAtoms); allMainAtoms = NULL;\n\n   return 0; /*to probe.c/main() */",
            b"   t05_observer_finish();\n   disposeListOfResidues(resLst);          resLst = NULL;\n   disposeListOfAtoms(allMainAtoms); allMainAtoms = NULL;\n\n   return 0; /*to probe.c/main() */",
        ),
    )
    patched = source_bytes
    for before, after in patches:
        if patched.count(before) != 1:
            raise ValueError("observer patch anchor is missing or non-unique")
        patched = patched.replace(before, after, 1)
    return patched


def _write_new(path: Path, raw: bytes) -> None:
    with path.open("xb") as handle:
        handle.write(raw)


def build_observer(source_dir: Path, output_dir: Path, compiler: Path) -> dict[str, Any]:
    """Build in one fresh owned directory, retaining every command and failure.

    The caller owns the output namespace throughout this operation; it must not
    admit competing writers. Source/observer/compiler bytes are pinned before
    invocation and rechecked afterward. This function performs no installation
    and never executes Probe. Compiler version and compilation are shell-free.
    """
    sources = _source_closure(source_dir)
    include_bytes = _read_regular(_plain_path(OBSERVER_INCLUDE))
    helper_bytes = _read_regular(_plain_path(Path(__file__)))
    patched = patch_probe_source(sources["probe.c"])
    output_dir = _plain_path(output_dir)
    if not output_dir.parent.is_dir():
        raise ValueError("observer output parent must already exist")
    output_dir.mkdir(mode=0o700)
    compiler_environment = {"LC_ALL": "C"}
    record: dict[str, Any] = {
        "schema": "protstruct_probe_observer_build_v1", "success": False,
        "upstream_commit": UPSTREAM_COMMIT,
        "source_manifest_sha256": SOURCE_MANIFEST_SHA256,
        "source_sha256": {name: _sha256(raw) for name, raw in sorted(sources.items())},
        "observer_include_sha256": _sha256(include_bytes),
        "build_helper_sha256": _sha256(helper_bytes),
        "patched_probe_sha256": _sha256(patched),
        "output_directory": str(output_dir), "commands": [],
        "installed_binary_internals_attested": False,
        "compiler_environment": compiler_environment,
    }
    try:
        resolved_compiler = compiler.resolve(strict=True)
        compiler_bytes = _read_regular(resolved_compiler)
        record["compiler"] = {"requested_path": str(compiler), "resolved_path": str(resolved_compiler), "sha256": _sha256(compiler_bytes)}
        original_dir = output_dir / "upstream"
        original_dir.mkdir()
        for name, raw in sources.items():
            _write_new(original_dir / name, raw)
        _write_new(output_dir / "probe-observed.c", patched)
        _write_new(output_dir / "onesar_probe_observer_v1.c", include_bytes)
        binary = output_dir / "probe-observer"
        commands = [
            ("compiler-version", [str(resolved_compiler), "--version"]),
            ("compile", [str(resolved_compiler), "-I", str(original_dir), "-o", str(binary), str(output_dir / "probe-observed.c"), *[str(original_dir / (stem + ".c")) for stem in _SOURCE_STEMS if stem != "probe"], "-lm"]),
        ]
        for label, argv in commands:
            stdout_path = output_dir / (label + ".stdout")
            stderr_path = output_dir / (label + ".stderr")
            command: dict[str, Any] = {"label": label, "argv": argv, "stdout_path": stdout_path.name, "stderr_path": stderr_path.name, "returncode": None}
            record["commands"].append(command)
            try:
                with stderr_path.open("xb") as stderr:
                    completed = toolchain.run_to_file(argv, stdout_path, cwd=output_dir, timeout=120, env=compiler_environment, stderr=stderr)
                command["returncode"] = completed.returncode
            finally:
                for kind, path in (("stdout", stdout_path), ("stderr", stderr_path)):
                    if path.exists():
                        command[kind + "_sha256"] = _sha256(_read_regular(path))
            if command["returncode"] != 0:
                raise ValueError(f"observer {label} command failed")
        if compiler.resolve(strict=True) != resolved_compiler or _read_regular(resolved_compiler) != compiler_bytes:
            raise ValueError("compiler identity changed during build")
        if _source_closure(source_dir) != sources or _read_regular(OBSERVER_INCLUDE) != include_bytes or _read_regular(Path(__file__)) != helper_bytes:
            raise ValueError("source identity changed during build")
        for name, raw in sources.items():
            if _read_regular(original_dir / name) != raw:
                raise ValueError("retained upstream build input changed")
        if _read_regular(output_dir / "probe-observed.c") != patched or _read_regular(output_dir / "onesar_probe_observer_v1.c") != include_bytes:
            raise ValueError("retained patched build input changed")
        record["executable"] = {"path": str(binary), "sha256": _sha256(_read_regular(binary))}
        record["success"] = True
    except Exception as exc:
        record["error"] = {"type": type(exc).__name__, "message": str(exc)}
    finally:
        _write_new(output_dir / "build.json", (json.dumps(record, indent=2, sort_keys=True) + "\n").encode("utf-8"))
    return record


def _integer(value: str, label: str, *, minimum: int | None = None) -> int:
    if not _INTEGER.fullmatch(value):
        raise ValueError(f"noncanonical {label}")
    result = int(value)
    if minimum is not None and result < minimum:
        raise ValueError(f"out-of-range {label}")
    return result


def _hex_float(value: str) -> float:
    if not _HEX_FLOAT.fullmatch(value):
        raise ValueError("invalid native hexadecimal floating-point value")
    result = float.fromhex(value)
    if not math.isfinite(result):
        raise ValueError("nonfinite native floating-point value")
    return result


def _node(fields: list[str]) -> dict[str, Any]:
    if len(fields) != 22 or fields[0] != "N":
        raise ValueError("invalid observer node record")
    names = ("id", "parent_id", "flags", "properties", "atom_type", "model", "file_number", "residue_number")
    node = {name: _integer(value, name) for name, value in zip(names, fields[1:9], strict=True)}
    if node["id"] <= 0 or node["parent_id"] < 0 or node["flags"] < 0:
        raise ValueError("invalid node identity or flags")
    for (name, width), value in zip(_RAW_FIELDS, fields[9:16], strict=True):
        pattern = r"(?:[0-9a-f]{2}){0," + str(width) + r"}"
        if not re.fullmatch(pattern, value) or (width == 1 and len(value) != 2):
            raise ValueError(f"invalid fixed-width {name}")
        if width > 1 and b"\x00" in bytes.fromhex(value):
            raise ValueError(f"embedded NUL in bounded native {name}")
        node[name] = value
    node["coordinates_hex"] = fields[16:19]
    node["coordinates"] = [_hex_float(value) for value in fields[16:19]]
    node["occupancy_hex"] = fields[19]
    node["occupancy"] = _hex_float(fields[19])
    node["b_factor_hex"] = fields[20]
    node["b_factor"] = _hex_float(fields[20])
    if fields[21] not in {"0", "1"}:
        raise ValueError("invalid generated-node marker")
    node["generated"] = fields[21] == "1"
    if node["generated"] != (node["parent_id"] > 0):
        raise ValueError("generated-node parent mismatch")
    if node["generated"] and (node["atom_type"] != 5 or node["atomname_hex"] != b" H? ".hex()):
        raise ValueError("generated node disagrees with the pinned phantom constructor")
    return node


def parse_observer_trace(raw: bytes) -> dict[str, Any]:
    """Validate a complete v1 trace without upgrading its scientific admission.

    The footer, phase cardinalities and stable node/parent IDs are consistency
    evidence for the separately identified observer. They are not a runtime
    attestation. The caller must additionally check native exit status, argv,
    prepared-input/source/binary identities and stock/observer output equality.
    """
    try:
        text = raw.decode("ascii")
    except UnicodeDecodeError as exc:
        raise ValueError("observer trace must be ASCII") from exc
    if not text.endswith("\n") or any((ord(character) < 32 and character not in "\t\n") or ord(character) == 127 for character in text):
        raise ValueError("observer trace is truncated or noncanonical")
    lines = text[:-1].split("\n")
    if not lines or lines[0] != TRACE_HEADER:
        raise ValueError("unknown observer trace header")
    phases: dict[str, list[dict[str, Any]]] = {}
    generated: list[dict[str, int]] = []
    counts: list[dict[str, int]] = []
    active: str | None = None
    completed: list[str] = []
    footer: list[int] | None = None
    for index, line in enumerate(lines[1:], start=1):
        fields = line.split("\t")
        tag = fields[0]
        if footer is not None:
            raise ValueError("bytes follow complete observer footer")
        if tag == "B":
            expected = ("original", "effective", "count")
            if len(fields) != 2 or active is not None or len(completed) >= len(expected):
                raise ValueError("invalid phase start")
            if fields[1] != expected[len(completed)] or fields[1] in phases:
                raise ValueError("missing, duplicate or unordered observer phase")
            active = fields[1]
            phases[active] = []
        elif tag == "N":
            if active is None:
                raise ValueError("node outside observer phase")
            phases[active].append(_node(fields))
        elif tag == "E":
            if len(fields) != 3 or active is None or fields[1] != active:
                raise ValueError("invalid phase end")
            count = _integer(fields[2], "phase count", minimum=0)
            if count != len(phases[active]):
                raise ValueError("observer phase count mismatch")
            ids = [node["id"] for node in phases[active]]
            if len(set(ids)) != len(ids):
                raise ValueError("duplicate node ID in observer phase")
            completed.append(active)
            active = None
        elif tag == "G":
            if len(fields) != 3 or active is not None or completed != ["original"]:
                raise ValueError("generated node outside hydrogen-update interval")
            generated.append({
                "id": _integer(fields[1], "generated ID", minimum=1),
                "parent_id": _integer(fields[2], "parent ID", minimum=1),
            })
        elif tag == "C":
            if len(fields) != 4 or active is not None or completed != ["original", "effective", "count"] or counts:
                raise ValueError("invalid native count event")
            counts.append({
                "flag": _integer(fields[1], "count flag", minimum=1),
                "cardinality": _integer(fields[2], "native count", minimum=0),
                "visited": _integer(fields[3], "count visits", minimum=0),
            })
        elif tag == "Z":
            if len(fields) != 5 or active is not None or completed not in (["original", "effective"], ["original", "effective", "count"]):
                raise ValueError("incomplete observer footer")
            if index != len(lines) - 1:
                raise ValueError("observer footer is not last")
            footer = [_integer(value, "footer total", minimum=0) for value in fields[1:]]
        else:
            raise ValueError("unknown observer trace record")
    if footer is None:
        raise ValueError("observer trace has no complete footer")
    original = phases["original"]
    original_ids = {node["id"] for node in original}
    if [node["id"] for node in original] != list(range(1, len(original) + 1)):
        raise ValueError("original IDs do not follow observed traversal")
    if any(node["generated"] or node["parent_id"] for node in original):
        raise ValueError("original phase contains generated nodes")
    generated_ids = [node["id"] for node in generated]
    if generated_ids != list(range(len(original) + 1, len(original) + len(generated) + 1)):
        raise ValueError("generated IDs do not follow observed creation")
    if any(node["parent_id"] not in original_ids for node in generated):
        raise ValueError("generated parent is not an original input node")
    parents = {node["id"]: node["parent_id"] for node in generated}
    all_ids = original_ids | set(generated_ids)
    for name in completed[1:]:
        if {node["id"] for node in phases[name]} != all_ids:
            raise ValueError("observer phase omits or invents native nodes")
        for node in phases[name]:
            if node["parent_id"] != parents.get(node["id"], 0):
                raise ValueError("observer node parent changed between phases")
    if "count" in phases:
        if len(counts) != 1:
            raise ValueError("count phase has no native count result")
        count = counts[0]
        expected = sum(bool(node["flags"] & count["flag"]) for node in phases["count"])
        if count["visited"] != len(phases["count"]) or count["cardinality"] != expected:
            raise ValueError("native count disagrees with full flagged population")
    if footer != [len(original), len(generated), sum(len(nodes) for nodes in phases.values()), len(counts)]:
        raise ValueError("observer footer totals disagree")
    return {
        "schema": "protstruct_probe_observer_v1",
        "trace_sha256": hashlib.sha256(raw).hexdigest(),
        "phases": phases,
        "generated": generated,
        "counts": counts,
        "native_string_capacities": {name: width for name, width in _RAW_FIELDS if width > 1},
        "complete": True,
        "installed_binary_internals_attested": False,
        "scientific_comparison_admitted": False,
    }
