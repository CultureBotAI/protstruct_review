#!/usr/bin/env python3
"""Early independent portability replay and bounded failure diagnostics for committed Stage 3 T001 artifacts (#1682)."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import struct
import subprocess
import sys
import tempfile
import types
from typing import Any
import unittest

_SCRIPTS_DIR = Path(__file__).resolve().parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

REPO_ROOT = _SCRIPTS_DIR.parent
DEFAULT_BUNDLE_RELPATH = "ref/research/data/phenix_stage3_2026-11-17"
_MAX_LEAF_DIFFS = 16
_MAX_PREVIEW_CHARS = 96
_MAX_KEY_PREVIEW_CHARS = 32
_MAX_PATH_CHARS = 160
_MAX_SURROUNDING_BYTES = 32
_REPRESENTATIVE_SESSION_IDS: tuple[str, ...] = (
    "S001",
    "S002",
    "S006",
    "S049",
    "S073",
)
_T001_DIGEST_PROJECTION_KEYS: tuple[str, ...] = (
    "target_id",
    "tier_id",
    "d_min",
    "d_max",
    "expected_unique_asu_count",
    "observed_unique_asu_count",
    "missing_unique_asu_count",
    "overall_completeness_percent",
    "is_holo_or_metalloprotein",
    "holo_category",
    "parent_model_sha256",
    "parent_mtz_sha256",
    "metadata_sha256",
    "allowed_restraints_digest_sha256",
    "target_source_summary_sha256",
    "polymer_chain_ids",
    "polymer_chain_lengths",
)
_REPO_SOURCE_DIR_NAMES: tuple[str, ...] = (
    "scripts",
    "protstruct_review",
)
_EXCLUDED_ENV_OR_CACHE_SEGMENTS: frozenset[str] = frozenset(
    {
        ".venv",
        "venv",
        "site-packages",
        "dist-packages",
        "__pycache__",
        ".pytest_cache",
        ".ruff_cache",
        ".mypy_cache",
        ".git",
        ".temp",
    }
)
_RELEVANT_REPO_MODULE_NAMES: frozenset[str] = frozenset(
    {
        "audit_1sar_retained_evidence",
        "build_phenix_stage3_bundle",
        "phenix_stage2_From_cif",
        "phenix_stage2_mtz_hygiene",
        "phenix_stage2_profiles",
        "phenix_stage2_runtime",
        "phenix_stage2_selector",
        "phenix_stage3_active_site",
        "phenix_stage3_contracts",
        "phenix_stage3_dedup",
        "phenix_stage3_evaluators",
        "phenix_stage3_human_packets",
        "phenix_stage3_intake",
        "phenix_stage3_rsleep",
        "phenix_stage3_synthetic",
        "protstruct_review",
        "t03_reflection_retention",
        "t05_molprobity_probe",
        "t16_multimer_metrics",
        "toolchain",
    }
)
_RELEVANT_REPO_MODULE_PREFIXES: tuple[str, ...] = (
    "phenix_stage",
    "build_phenix_stage",
    "test_phenix_stage",
    "t03_",
    "t05_",
    "t16_",
    "audit_1sar",
    "protstruct_review.",
)


def _sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _assert_exact_t001_digest_projection_keys(
    row: Any, *, label: str = "target_digests[T001]"
) -> None:
    """Verify exact 17-field key membership and cardinality independent of dictionary insertion order."""
    if not isinstance(row, Mapping):
        raise AssertionError(
            f"{label} must be a mapping, got {type(row).__name__}"
        )
    observed_keys = list(row.keys())
    if len(observed_keys) != len(_T001_DIGEST_PROJECTION_KEYS) or sorted(
        observed_keys, key=str
    ) != sorted(_T001_DIGEST_PROJECTION_KEYS):
        missing = sorted(
            set(_T001_DIGEST_PROJECTION_KEYS) - set(observed_keys), key=str
        )
        extra = sorted(
            set(observed_keys) - set(_T001_DIGEST_PROJECTION_KEYS), key=str
        )
        raise AssertionError(
            f"{label} key membership/cardinality mismatch: "
            f"expected {len(_T001_DIGEST_PROJECTION_KEYS)} keys, got {len(observed_keys)} "
            f"(missing={missing!r}, extra={extra!r})"
        )


def _strict_json_equal(expected: Any, actual: Any) -> bool:
    """Recursively verify value and exact runtime type equality, including float signbit."""
    if type(expected) is not type(actual):
        return False
    if isinstance(expected, Mapping):
        if set(expected.keys()) != set(actual.keys()):
            return False
        return all(_strict_json_equal(expected[k], actual[k]) for k in expected)
    if isinstance(expected, (list, tuple)):
        if len(expected) != len(actual):
            return False
        return all(
            _strict_json_equal(e_item, a_item)
            for e_item, a_item in zip(expected, actual, strict=True)
        )
    if isinstance(expected, float):
        if not math.isfinite(expected) or not math.isfinite(actual):
            return False
        return bool(
            expected == actual
            and math.copysign(1.0, expected) == math.copysign(1.0, actual)
        )
    return bool(expected == actual)


def _format_bounded_key_repr(
    key: Any, *, max_chars: int = _MAX_KEY_PREVIEW_CHARS
) -> str:
    """Format a mapping key representation without constructing an unbounded string repr."""
    if isinstance(key, str):
        if len(key) > max_chars:
            return f"{key[:max_chars]!r}...(len={len(key)})"
        return repr(key)
    rep = repr(key)
    if len(rep) > max_chars:
        return f"{rep[:max_chars]}...(len={len(rep)})"
    return rep


def _format_path_key_segment(
    key: Any, *, max_chars: int = _MAX_KEY_PREVIEW_CHARS
) -> str:
    """Format a bounded JSON path segment for a mapping key."""
    if isinstance(key, str):
        if len(key) > max_chars:
            return f"{key[:max_chars]}...(len={len(key)})"
        return key
    return _format_bounded_key_repr(key, max_chars=max_chars)


def _cap_leaf_path(
    path: str, *, max_chars: int = _MAX_PATH_CHARS
) -> str:
    if len(path) <= max_chars:
        return path
    head_len = max(24, (max_chars - 24) // 2)
    tail_len = max(24, max_chars - head_len - 20)
    return f"{path[:head_len]}...<{len(path)} chars>...{path[-tail_len:]}"


def _preview_scalar_or_container(
    value: Any, *, max_chars: int = _MAX_PREVIEW_CHARS
) -> str:
    """Format a bounded type-and-value preview with float.hex() and signbit for floats."""
    type_name = type(value).__name__
    if isinstance(value, float):
        if math.isfinite(value):
            sign_char = "-" if math.copysign(1.0, value) < 0.0 else "+"
            return (
                f"{type_name}:{value!r} "
                f"(hex={value.hex()}, sign={sign_char})"
            )
        return f"{type_name}:{value!r} (non-finite)"
    if isinstance(value, (bytes, bytearray)):
        head_hex = bytes(value[:16]).hex()
        suffix = "..." if len(value) > 16 else ""
        return f"{type_name}(len={len(value)}, hex={head_hex}{suffix})"
    if isinstance(value, str):
        if len(value) > max_chars:
            return (
                f"{type_name}:{value[:max_chars]!r}... "
                f"(len={len(value)})"
            )
        return f"{type_name}:{value!r}"
    if isinstance(value, Mapping):
        key_previews: list[str] = []
        for idx, k in enumerate(value.keys()):
            if idx >= 6:
                break
            key_previews.append(_format_bounded_key_repr(k, max_chars=24))
        more_suffix = ", ..." if len(value) > 6 else ""
        keys_joined = ", ".join(key_previews) + more_suffix
        if len(keys_joined) > max_chars:
            keys_joined = f"{keys_joined[:max_chars]}..."
        return f"{type_name}(len={len(value)}, keys=[{keys_joined}])"
    if isinstance(value, (list, tuple)):
        item_previews = [
            _preview_scalar_or_container(item, max_chars=24)
            for item in value[:4]
        ]
        more_suffix = ", ..." if len(value) > 4 else ""
        items_joined = ", ".join(item_previews) + more_suffix
        if len(items_joined) > max_chars:
            items_joined = f"{items_joined[:max_chars]}..."
        return f"{type_name}(len={len(value)}, head=[{items_joined}])"
    rep = repr(value)
    if len(rep) > max_chars:
        rep = f"{rep[:max_chars - 3]}..."
    return f"{type_name}:{rep}"


def _is_hkl_triplet(value: Any) -> bool:
    return (
        isinstance(value, list)
        and len(value) == 3
        and all(type(x) is int for x in value)
    )


def _scalar_wrapped_canonical_equal(expected: Any, actual: Any) -> bool | None:
    """Compare JSON scalars via canonical_json_bytes({'value': scalar}) when contracts helper is loaded."""
    if not (
        expected is None
        or isinstance(expected, (bool, int, float, str))
    ) or not (
        actual is None
        or isinstance(actual, (bool, int, float, str))
    ):
        return None
    contracts_mod = sys.modules.get("phenix_stage3_contracts")
    canonical_fn = getattr(contracts_mod, "canonical_json_bytes", None)
    if not callable(canonical_fn):
        return None
    try:
        return bool(
            canonical_fn({"value": expected})
            == canonical_fn({"value": actual})
        )
    except Exception:
        return None


def _collect_json_leaf_diffs(
    expected: Any,
    actual: Any,
    *,
    path: str = "$",
    max_leaves: int = _MAX_LEAF_DIFFS,
) -> tuple[list[str], int]:
    """Return up to max_leaves formatted leaf differences and the total difference count."""
    diffs: list[str] = []
    total_count = 0

    def _record(
        leaf_path: str, exp_val: Any, act_val: Any, note: str = ""
    ) -> None:
        nonlocal total_count
        total_count += 1
        if len(diffs) >= max_leaves:
            return
        bounded_path = _cap_leaf_path(leaf_path)
        canon_eq = _scalar_wrapped_canonical_equal(exp_val, act_val)
        canon_note = (
            f", wrapped_canonical_equal={canon_eq}"
            if canon_eq is not None
            else ""
        )
        extra_note = f" [{note}]" if note else ""
        exp_str = (
            "<MISSING>"
            if note == "extra_key"
            else _preview_scalar_or_container(exp_val)
        )
        act_str = (
            "<MISSING>"
            if note == "missing_key"
            else _preview_scalar_or_container(act_val)
        )
        diffs.append(
            f"  - {bounded_path}{extra_note}: "
            f"expected={exp_str} != actual={act_str}{canon_note}"
        )

    def _walk(exp_node: Any, act_node: Any, curr_path: str) -> None:
        if _strict_json_equal(exp_node, act_node):
            return
        if type(exp_node) is not type(act_node):
            _record(curr_path, exp_node, act_node, note="type_mismatch")
            return
        if isinstance(exp_node, Mapping):
            exp_keys = set(exp_node.keys())
            act_keys = set(act_node.keys())
            for missing_k in sorted(exp_keys - act_keys, key=str):
                seg = _format_path_key_segment(missing_k)
                _record(
                    f"{curr_path}.{seg}",
                    exp_node[missing_k],
                    None,
                    note="missing_key",
                )
            for extra_k in sorted(act_keys - exp_keys, key=str):
                seg = _format_path_key_segment(extra_k)
                _record(
                    f"{curr_path}.{seg}",
                    None,
                    act_node[extra_k],
                    note="extra_key",
                )
            for k in exp_node:
                if k in act_node:
                    seg = _format_path_key_segment(k)
                    _walk(exp_node[k], act_node[k], f"{curr_path}.{seg}")
            return
        if isinstance(exp_node, (list, tuple)):
            if _is_hkl_triplet(exp_node) and _is_hkl_triplet(act_node):
                _record(curr_path, exp_node, act_node, note="hkl_triplet")
                return
            if len(exp_node) != len(act_node):
                _record(
                    f"{curr_path}.__len__",
                    len(exp_node),
                    len(act_node),
                    note="sequence_length",
                )
            is_hkl_seq = len(exp_node) > 0 and _is_hkl_triplet(exp_node[0])
            shown_in_hkl_seq = 0
            for idx, (e_item, a_item) in enumerate(
                zip(exp_node, act_node, strict=False)
            ):
                if _strict_json_equal(e_item, a_item):
                    continue
                if is_hkl_seq:
                    if shown_in_hkl_seq < 4:
                        _record(
                            f"{curr_path}[{idx}]",
                            e_item,
                            a_item,
                            note="hkl_list_item",
                        )
                        shown_in_hkl_seq += 1
                    else:
                        nonlocal total_count
                        total_count += 1
                else:
                    _walk(e_item, a_item, f"{curr_path}[{idx}]")
            return
        _record(curr_path, exp_node, act_node)

    _walk(expected, actual, path)
    return diffs, total_count


def _is_relevant_repo_module_name(mod_name: str) -> bool:
    return (
        mod_name in _RELEVANT_REPO_MODULE_NAMES
        or mod_name.startswith(_RELEVANT_REPO_MODULE_PREFIXES)
    )


def _classify_repo_source_module_path(
    resolved_path: Path, canonical_root: Path
) -> tuple[bool, str | None]:
    """Return (is_in_repo_source_roots, repo_relpath_if_under_root) excluding .venv/site-packages/caches."""
    try:
        rel = resolved_path.relative_to(canonical_root)
    except ValueError:
        return False, None
    rel_parts = rel.parts
    if not rel_parts:
        return False, None
    if any(part in _EXCLUDED_ENV_OR_CACHE_SEGMENTS for part in rel_parts):
        return False, rel.as_posix()
    if rel_parts[0] in _REPO_SOURCE_DIR_NAMES:
        return True, rel.as_posix()
    return False, rel.as_posix()


def format_runtime_and_loaded_module_diagnostics(
    repo_root: Path = REPO_ROOT,
) -> str:
    """Format runtime platform, library versions, PYTHONHASHSEED, and hashes of actual loaded repository source modules (plus any unexpected external origin of relevant modules)."""
    gemmi_ver = "<not_loaded>"
    numpy_ver = "<not_loaded>"
    try:
        import gemmi as _gemmi  # noqa: PLC0415

        gemmi_ver = getattr(_gemmi, "__version__", "<unknown>")
    except Exception as exc:
        gemmi_ver = f"<error:{type(exc).__name__}>"
    try:
        import numpy as _np  # noqa: PLC0415

        numpy_ver = getattr(_np, "__version__", "<unknown>")
    except Exception as exc:
        numpy_ver = f"<error:{type(exc).__name__}>"

    canonical_root = repo_root.resolve()
    loaded_repo_modules: list[str] = []
    for mod_name in sorted(sys.modules.keys()):
        mod_obj = sys.modules.get(mod_name)
        if mod_obj is None:
            continue
        mod_file = getattr(mod_obj, "__file__", None)
        spec_obj = getattr(mod_obj, "__spec__", None)
        spec_origin = (
            getattr(spec_obj, "origin", None) if spec_obj is not None else None
        )
        candidate_path_str = (
            mod_file
            if isinstance(mod_file, str) and mod_file.strip()
            else (
                spec_origin
                if isinstance(spec_origin, str) and spec_origin.strip()
                else None
            )
        )
        if candidate_path_str is None:
            continue
        try:
            resolved_path = Path(candidate_path_str).resolve()
        except OSError:
            continue
        if not resolved_path.is_file():
            continue
        is_in_source_roots, rel_under_root = _classify_repo_source_module_path(
            resolved_path, canonical_root
        )
        is_relevant_name = _is_relevant_repo_module_name(mod_name)
        if not is_in_source_roots and not is_relevant_name:
            continue
        try:
            raw_bytes = resolved_path.read_bytes()
            file_sha = _sha256_hex(raw_bytes)
            file_len = len(raw_bytes)
        except OSError as exc:
            file_sha = f"<read_error:{type(exc).__name__}>"
            file_len = -1
        rel_display = (
            rel_under_root if rel_under_root is not None else str(resolved_path)
        )
        origin_flag = (
            ""
            if is_in_source_roots
            else " [EXTERNAL_OR_NON_SOURCE_ORIGIN]"
        )
        origin_note = (
            f", spec_origin={spec_origin}"
            if isinstance(spec_origin, str)
            and spec_origin != candidate_path_str
            else ""
        )
        loaded_repo_modules.append(
            f"  - {mod_name}{origin_flag}: file={resolved_path} "
            f"(rel={rel_display}{origin_note}) sha256={file_sha} size={file_len}"
        )

    lines = [
        "Runtime & Loaded-Module Provenance:",
        f"  platform={platform.platform()!r} system={platform.system()!r} "
        f"release={platform.release()!r} machine={platform.machine()!r}",
        f"  python={sys.version.splitlines()[0]!r} "
        f"implementation={sys.implementation.name!r} byteorder={sys.byteorder!r}",
        f"  PYTHONHASHSEED={os.environ.get('PYTHONHASHSEED', '<unset>')!r} "
        f"gemmi={gemmi_ver!r} numpy={numpy_ver!r}",
        f"  loaded_repo_modules ({len(loaded_repo_modules)}):",
        *(loaded_repo_modules or ["  - <none>"]),
    ]
    return "\n".join(lines)


def _classify_mtz_byte_offset(
    blob: bytes, offset: int, *, role: str
) -> str:
    """Classify a byte offset in an MTZ blob using its own validated little-endian header pointer."""
    blob_len = len(blob)
    if offset < 0 or offset >= blob_len:
        return (
            f"{role}: offset {offset} is at/beyond EOF (byte_length={blob_len})"
        )
    if blob_len < 80:
        return (
            f"{role}: truncated MTZ (<80 bytes, byte_length={blob_len}) at offset {offset}"
        )
    magic = blob[:4]
    header_word = struct.unpack("<i", blob[4:8])[0]
    header_offset = (header_word - 1) * 4
    if magic != b"MTZ " or header_offset < 80 or header_offset > blob_len:
        return (
            f"{role}: invalid MTZ header pointer (magic={magic!r}, "
            f"header_word={header_word}, header_offset={header_offset}, byte_length={blob_len})"
        )
    cards: list[str] = []
    if (blob_len - header_offset) % 80 == 0:
        for pos in range(header_offset, blob_len, 80):
            cards.append(
                blob[pos : pos + 80].decode("ascii", errors="replace").rstrip()
            )
    if offset < 80:
        return (
            f"{role}: preamble[0:80] byte={offset} word={offset // 4} "
            f"(header_offset={header_offset})"
        )
    if offset < header_offset:
        rel_table = offset - 80
        word_idx = rel_table // 4
        ncols = None
        col_labels: list[str] = []
        for card in cards:
            if card.startswith("NCOL "):
                parts = card.split()
                if len(parts) >= 2 and parts[1].isdigit():
                    ncols = int(parts[1])
            elif card.startswith("COLUMN "):
                parts = card.split()
                if len(parts) >= 2:
                    col_labels.append(parts[1])
        if ncols is not None and ncols > 0:
            row_idx = word_idx // ncols
            col_idx = word_idx % ncols
            col_name = (
                col_labels[col_idx]
                if col_idx < len(col_labels)
                else f"col_{col_idx}"
            )
            word_start = 80 + word_idx * 4
            val_preview = ""
            if word_start + 4 <= header_offset:
                f_val = struct.unpack("<f", blob[word_start : word_start + 4])[
                    0
                ]
                i_val = struct.unpack("<i", blob[word_start : word_start + 4])[
                    0
                ]
                f_hex = f_val.hex() if math.isfinite(f_val) else repr(f_val)
                val_preview = f" float32={f_val!r}({f_hex}) int32={i_val}"
            return (
                f"{role}: reflection_table[80:{header_offset}] table_byte={rel_table} "
                f"word={word_idx} row={row_idx} col={col_idx}({col_name}){val_preview}"
            )
        return (
            f"{role}: reflection_table[80:{header_offset}] table_byte={rel_table} "
            f"word={word_idx}"
        )
    rel_header = offset - header_offset
    card_idx = rel_header // 80
    card_col = rel_header % 80
    card_start = header_offset + card_idx * 80
    card_text = (
        blob[card_start : min(blob_len, card_start + 80)]
        .decode("ascii", errors="replace")
        .rstrip()
    )
    return (
        f"{role}: header_cards[{header_offset}:{blob_len}] "
        f"card_index={card_idx} card_byte={card_col} card={card_text!r}"
    )


def format_bytes_diff_diagnostics(
    expected_bytes: bytes,
    actual_bytes: bytes,
    *,
    label: str,
    is_mtz: bool = False,
    is_json: bool = False,
) -> str:
    """Format bounded byte-level mismatch diagnostics (lengths, SHA-256, first offset, <=32 surrounding bytes)."""
    exp_len = len(expected_bytes)
    act_len = len(actual_bytes)
    exp_sha = _sha256_hex(expected_bytes)
    act_sha = _sha256_hex(actual_bytes)
    min_len = min(exp_len, act_len)
    first_diff = next(
        (i for i in range(min_len) if expected_bytes[i] != actual_bytes[i]),
        min_len if exp_len != act_len else -1,
    )
    lines = [
        f"Byte Artifact Mismatch [{label}]:",
        f"  expected: len={exp_len} sha256={exp_sha}",
        f"  actual:   len={act_len} sha256={act_sha}",
        f"  first_differing_offset={first_diff}",
    ]
    if first_diff >= 0:
        exp_lo = max(0, first_diff - _MAX_SURROUNDING_BYTES)
        exp_hi = min(exp_len, first_diff + _MAX_SURROUNDING_BYTES)
        act_lo = max(0, first_diff - _MAX_SURROUNDING_BYTES)
        act_hi = min(act_len, first_diff + _MAX_SURROUNDING_BYTES)
        exp_slice = expected_bytes[exp_lo:exp_hi]
        act_slice = actual_bytes[act_lo:act_hi]
        lines.append(
            f"  expected_window[{exp_lo}:{exp_hi}] hex={exp_slice.hex()} "
            f"ascii={exp_slice.decode('ascii', errors='replace')!r}"
        )
        lines.append(
            f"  actual_window[{act_lo}:{act_hi}]   hex={act_slice.hex()} "
            f"ascii={act_slice.decode('ascii', errors='replace')!r}"
        )
        if is_mtz:
            lines.append(
                f"  {_classify_mtz_byte_offset(expected_bytes, first_diff, role='expected_mtz')}"
            )
            lines.append(
                f"  {_classify_mtz_byte_offset(actual_bytes, first_diff, role='actual_mtz')}"
            )
    if is_json:
        try:
            exp_doc = json.loads(expected_bytes.decode("utf-8"))
            act_doc = json.loads(actual_bytes.decode("utf-8"))
            leaf_diffs, total_diffs = _collect_json_leaf_diffs(
                exp_doc, act_doc, path=f"${label}"
            )
            lines.append(
                f"  json_leaf_diffs (showing {len(leaf_diffs)} of {total_diffs}):"
            )
            lines.extend(leaf_diffs)
        except Exception as exc:
            lines.append(
                f"  json_leaf_diffs unavailable ({type(exc).__name__}: {exc})"
            )
    return "\n".join(lines)


def _format_hkl_list_delta(
    expected_hkls: Any, actual_hkls: Any, *, max_items: int = 6
) -> str:
    if not isinstance(expected_hkls, list) or not isinstance(actual_hkls, list):
        return "non-list HKL collection"
    exp_tuples = [
        tuple(item) for item in expected_hkls if _is_hkl_triplet(item)
    ]
    act_tuples = [
        tuple(item) for item in actual_hkls if _is_hkl_triplet(item)
    ]
    exp_set = set(exp_tuples)
    act_set = set(act_tuples)
    only_exp = sorted(exp_set - act_set)
    only_act = sorted(act_set - exp_set)
    first_order_mismatch = next(
        (
            (idx, e_hkl, a_hkl)
            for idx, (e_hkl, a_hkl) in enumerate(
                zip(exp_tuples, act_tuples, strict=False)
            )
            if e_hkl != a_hkl
        ),
        None,
    )
    return (
        f"exp_count={len(exp_tuples)} act_count={len(act_tuples)} "
        f"only_in_expected({len(only_exp)})={only_exp[:max_items]!r} "
        f"only_in_actual({len(only_act)})={only_act[:max_items]!r} "
        f"first_order_diff={first_order_mismatch!r}"
    )


def format_rsleep_plan_diagnostics(
    expected_plan: Mapping[str, Any],
    actual_plan: Mapping[str, Any],
    *,
    repo_root: Path = REPO_ROOT,
) -> str:
    """Format bounded R_sleep partition plan replay diagnostics without dumping full reflection tables."""
    lines = [
        format_runtime_and_loaded_module_diagnostics(repo_root),
        "R_sleep Partition Plan Summary Comparison:",
        f"  parent_mtz_sha256: expected={expected_plan.get('parent_mtz_sha256')!r} "
        f"actual={actual_plan.get('parent_mtz_sha256')!r}",
        f"  plan_receipt_sha256: expected={expected_plan.get('plan_receipt_sha256')!r} "
        f"actual={actual_plan.get('plan_receipt_sha256')!r}",
        f"  seed_hex: expected={expected_plan.get('seed_hex')!r} "
        f"actual={actual_plan.get('seed_hex')!r}",
    ]
    exp_digests = expected_plan.get("hkl_set_digests")
    act_digests = actual_plan.get("hkl_set_digests")
    if isinstance(exp_digests, Mapping) and isinstance(act_digests, Mapping):
        lines.append("  hkl_set_digests:")
        for d_key in (
            "parent_all_hkls_sha256",
            "work_hkls_sha256",
            "retained_work_hkls_sha256",
            "free_hkls_sha256",
            "sleep_hkls_sha256",
            "excluded_or_padding_hkls_sha256",
        ):
            e_val = exp_digests.get(d_key)
            a_val = act_digests.get(d_key)
            status = "MATCH" if e_val == a_val else "DIFF"
            lines.append(
                f"    {d_key} [{status}]: expected={e_val!r} actual={a_val!r}"
            )
    for top_hkl_key in (
        "work_hkls",
        "retained_work_hkls",
        "free_hkls",
        "sleep_hkls",
        "excluded_or_padding_hkls",
    ):
        if not _strict_json_equal(
            expected_plan.get(top_hkl_key), actual_plan.get(top_hkl_key)
        ):
            lines.append(
                f"  top_level_{top_hkl_key}: "
                f"{_format_hkl_list_delta(expected_plan.get(top_hkl_key), actual_plan.get(top_hkl_key))}"
            )

    exp_shells = expected_plan.get("shells")
    act_shells = actual_plan.get("shells")
    if isinstance(exp_shells, list) and isinstance(act_shells, list):
        differing_shells: list[str] = []
        for idx, (e_sh, a_sh) in enumerate(
            zip(exp_shells, act_shells, strict=False)
        ):
            if _strict_json_equal(e_sh, a_sh):
                continue
            if not isinstance(e_sh, Mapping) or not isinstance(a_sh, Mapping):
                differing_shells.append(f"    shell[{idx}]: non-mapping shell")
                continue
            sh_id = e_sh.get("shell_id", idx + 1)
            differing_shells.append(
                f"    shell_id={sh_id}: "
                f"work_count=({e_sh.get('work_count')} vs {a_sh.get('work_count')}) "
                f"sleep_quota=({e_sh.get('sleep_quota')} vs {a_sh.get('sleep_quota')}) "
                f"inv_d2_min=({_preview_scalar_or_container(e_sh.get('inv_d2_min'))} vs {_preview_scalar_or_container(a_sh.get('inv_d2_min'))}) "
                f"inv_d2_max=({_preview_scalar_or_container(e_sh.get('inv_d2_max'))} vs {_preview_scalar_or_container(a_sh.get('inv_d2_max'))}) "
                f"d_max_A=({_preview_scalar_or_container(e_sh.get('d_max_angstrom'))} vs {_preview_scalar_or_container(a_sh.get('d_max_angstrom'))}) "
                f"d_min_A=({_preview_scalar_or_container(e_sh.get('d_min_angstrom'))} vs {_preview_scalar_or_container(a_sh.get('d_min_angstrom'))}) "
                f"first_hkl=({e_sh.get('first_ordered_work_hkl')} vs {a_sh.get('first_ordered_work_hkl')}) "
                f"last_hkl=({e_sh.get('last_ordered_work_hkl')} vs {a_sh.get('last_ordered_work_hkl')}) "
                f"sleep_delta=[{_format_hkl_list_delta(e_sh.get('sleep_hkls'), a_sh.get('sleep_hkls'), max_items=4)}] "
                f"rank_delta=[{_format_hkl_list_delta(e_sh.get('selected_by_rank_order_hkls'), a_sh.get('selected_by_rank_order_hkls'), max_items=4)}]"
            )
        lines.append(
            f"  differing_shells ({len(differing_shells)} of {max(len(exp_shells), len(act_shells))}):"
        )
        lines.extend(differing_shells[:8])

    leaf_diffs, total_diffs = _collect_json_leaf_diffs(
        expected_plan, actual_plan, path="$plan", max_leaves=_MAX_LEAF_DIFFS
    )
    lines.append(
        f"  json_leaf_diffs (showing {len(leaf_diffs)} of {total_diffs}):"
    )
    lines.extend(leaf_diffs)
    return "\n".join(lines)


def format_bundle_inventory_and_carrier_diagnostics(
    default_dir: Path,
    payloads: Mapping[str, bytes],
    *,
    on_disk_file_relpaths: Sequence[str],
    repo_root: Path = REPO_ROOT,
) -> str:
    """Format bounded private-carrier and session-joined alias diagnostics when committed bundle paths differ from in-memory payloads."""
    disk_set = set(on_disk_file_relpaths)
    mem_set = set(payloads.keys())
    missing_on_disk = sorted(mem_set - disk_set)
    extra_on_disk = sorted(disk_set - mem_set)

    lines = [
        format_runtime_and_loaded_module_diagnostics(repo_root),
        "Committed Bundle Inventory vs In-Memory Payloads Diagnostic:",
        f"  on_disk_file_count={len(on_disk_file_relpaths)} "
        f"in_memory_file_count={len(payloads)}",
        f"  missing_on_disk_paths ({len(missing_on_disk)}, first 16): "
        f"{missing_on_disk[:16]!r}",
        f"  extra_on_disk_paths ({len(extra_on_disk)}, first 16): "
        f"{extra_on_disk[:16]!r}",
        "  Stable Private Carrier Comparisons (on-disk expected vs in-memory actual):",
    ]

    def _read_disk_bytes(relpath: str) -> bytes | None:
        p = default_dir / relpath
        try:
            if p.is_file() and not p.is_symlink():
                return p.read_bytes()
        except OSError:
            return None
        return None

    for t1_rel, is_mtz, is_json in (
        ("private/targets/T001/starting_model.pdb", False, False),
        ("private/targets/T001/parent_reflections.mtz", True, False),
        ("private/targets/T001/intake_metadata.json", False, True),
        ("private/targets/T001/restraints/lg1.cif", False, False),
    ):
        disk_b = _read_disk_bytes(t1_rel)
        mem_b = payloads.get(t1_rel)
        if disk_b is None or mem_b is None:
            lines.append(
                f"    {t1_rel}: missing (disk={disk_b is not None}, mem={mem_b is not None})"
            )
        elif disk_b == mem_b:
            lines.append(
                f"    {t1_rel}: MATCH sha256={_sha256_hex(disk_b)} len={len(disk_b)}"
            )
        else:
            lines.append(
                format_bytes_diff_diagnostics(
                    disk_b,
                    mem_b,
                    label=t1_rel,
                    is_mtz=is_mtz,
                    is_json=is_json,
                )
            )

    private_json_carriers: tuple[tuple[str, str | None], ...] = (
        ("private/source_pool/source_pool_summary.json", "target_digests"),
        (
            "private/rsleep/rsleep_partition_plans_by_target.json",
            "plans_by_target_id",
        ),
        (
            "private/rsleep/rsleep_transformation_manifests_by_target.json",
            "transformation_manifests_by_target_id",
        ),
        (
            "private/rsleep/rsleep_byte_audit_receipts_by_target.json",
            "byte_audit_receipts_by_target_id",
        ),
        (
            "private/human/private_human_allocation_and_schedule_contract.json",
            "schedules_by_target_id",
        ),
        ("private/human/independent_identity_authority.json", None),
        ("private/human/derived_identity_authority_audit.json", None),
        (
            "private/human/custodian_seals_by_target.json",
            "custodian_seals_by_target_id",
        ),
    )

    for relpath, collection_key in private_json_carriers:
        disk_b = _read_disk_bytes(relpath)
        mem_b = payloads.get(relpath)
        if disk_b is None or mem_b is None:
            lines.append(
                f"    {relpath}: missing (disk={disk_b is not None}, mem={mem_b is not None})"
            )
            continue
        disk_sha = _sha256_hex(disk_b)
        mem_sha = _sha256_hex(mem_b)
        if disk_b == mem_b:
            lines.append(f"    {relpath}: MATCH sha256={disk_sha}")
            continue
        lines.append(
            f"    {relpath}: DIFF disk_sha256={disk_sha} mem_sha256={mem_sha}"
        )
        try:
            disk_doc = json.loads(disk_b.decode("utf-8"))
            mem_doc = json.loads(mem_b.decode("utf-8"))
            if (
                collection_key == "target_digests"
                and isinstance(disk_doc.get("target_digests"), list)
                and isinstance(mem_doc.get("target_digests"), list)
            ):
                disk_by_tid = {
                    str(r.get("target_id")): r
                    for r in disk_doc["target_digests"]
                    if isinstance(r, Mapping)
                }
                mem_by_tid = {
                    str(r.get("target_id")): r
                    for r in mem_doc["target_digests"]
                    if isinstance(r, Mapping)
                }
                diff_tids = [
                    tid
                    for tid in sorted(set(disk_by_tid) | set(mem_by_tid))
                    if not _strict_json_equal(
                        disk_by_tid.get(tid), mem_by_tid.get(tid)
                    )
                ]
                lines.append(
                    f"      differing_target_digests ({len(diff_tids)}): {diff_tids[:12]!r}"
                )
            elif (
                collection_key is not None
                and isinstance(disk_doc.get(collection_key), Mapping)
                and isinstance(mem_doc.get(collection_key), Mapping)
            ):
                d_map = disk_doc[collection_key]
                m_map = mem_doc[collection_key]
                diff_tids = [
                    tid
                    for tid in sorted(set(d_map.keys()) | set(m_map.keys()))
                    if not _strict_json_equal(d_map.get(tid), m_map.get(tid))
                ]
                lines.append(
                    f"      differing_{collection_key} ({len(diff_tids)}): {diff_tids[:12]!r}"
                )
            leaf_diffs, total_diffs = _collect_json_leaf_diffs(
                disk_doc,
                mem_doc,
                path=f"${relpath}",
                max_leaves=8,
            )
            lines.append(
                f"      leaf_diffs (showing {len(leaf_diffs)} of {total_diffs}):"
            )
            lines.extend(leaf_diffs)
        except Exception as exc:
            lines.append(
                f"      failed to parse JSON carrier ({type(exc).__name__}: {exc})"
            )

    lines.append(
        "  Session-Joined Public Alias & Private Session Audit Comparisons:"
    )
    for sid in _REPRESENTATIVE_SESSION_IDS:
        audit_rel = (
            f"private/human/session_audits/{sid}_private_session_audit.json"
        )
        disk_b = _read_disk_bytes(audit_rel)
        mem_b = payloads.get(audit_rel)
        if disk_b is None or mem_b is None:
            lines.append(
                f"    {sid} ({audit_rel}): missing (disk={disk_b is not None}, mem={mem_b is not None})"
            )
            continue
        disk_sha = _sha256_hex(disk_b)
        mem_sha = _sha256_hex(mem_b)
        status = "MATCH" if disk_b == mem_b else "DIFF"
        try:
            disk_audit = json.loads(disk_b.decode("utf-8"))
            mem_audit = json.loads(mem_b.decode("utf-8"))
            disk_exec_id = disk_audit.get("executor_packet_id")
            mem_exec_id = mem_audit.get("executor_packet_id")
            disk_ass_id = disk_audit.get("assessor_packet_id")
            mem_ass_id = mem_audit.get("assessor_packet_id")
            disk_exec_pub_tid = disk_audit.get("executor_public_target_id")
            mem_exec_pub_tid = mem_audit.get("executor_public_target_id")
            disk_ass_pub_tid = disk_audit.get("assessor_public_target_id")
            mem_ass_pub_tid = mem_audit.get("assessor_public_target_id")
            lines.append(
                f"    {sid} [{status}] target={disk_audit.get('target_id')!r}: "
                f"audit_sha=({disk_sha[:12]} vs {mem_sha[:12]}) "
                f"executor_public_target_id=({disk_exec_pub_tid!r} vs {mem_exec_pub_tid!r}) "
                f"assessor_public_target_id=({disk_ass_pub_tid!r} vs {mem_ass_pub_tid!r}) "
                f"executor_packet_id=({disk_exec_id!r} vs {mem_exec_id!r}) "
                f"assessor_packet_id=({disk_ass_id!r} vs {mem_ass_id!r})"
            )
            if disk_b != mem_b:
                leaf_diffs, total_diffs = _collect_json_leaf_diffs(
                    disk_audit,
                    mem_audit,
                    path=f"${sid}_audit",
                    max_leaves=8,
                )
                lines.append(
                    f"      {sid} private_audit leaf_diffs (showing {len(leaf_diffs)} of {total_diffs}):"
                )
                lines.extend(leaf_diffs)
            for pkt_kind, d_id, m_id, pkt_fname in (
                (
                    "executor",
                    disk_exec_id,
                    mem_exec_id,
                    "executor_packet.json",
                ),
                (
                    "assessor",
                    disk_ass_id,
                    mem_ass_id,
                    "assessor_packet.json",
                ),
            ):
                if isinstance(d_id, str) and isinstance(m_id, str):
                    d_pkt_rel = f"public_packets/{pkt_kind}/{d_id}/{pkt_fname}"
                    m_pkt_rel = f"public_packets/{pkt_kind}/{m_id}/{pkt_fname}"
                    d_pkt_b = _read_disk_bytes(d_pkt_rel)
                    m_pkt_b = payloads.get(m_pkt_rel)
                    if (
                        d_pkt_b is not None
                        and m_pkt_b is not None
                        and d_pkt_b != m_pkt_b
                    ):
                        d_pkt_doc = json.loads(d_pkt_b.decode("utf-8"))
                        m_pkt_doc = json.loads(m_pkt_b.decode("utf-8"))
                        p_diffs, p_total = _collect_json_leaf_diffs(
                            d_pkt_doc,
                            m_pkt_doc,
                            path=f"${sid}_{pkt_kind}_packet",
                            max_leaves=6,
                        )
                        lines.append(
                            f"      {sid} {pkt_kind}_packet ({d_pkt_rel} vs {m_pkt_rel}) "
                            f"leaf_diffs (showing {len(p_diffs)} of {p_total}):"
                        )
                        lines.extend(p_diffs)
        except Exception as exc:
            lines.append(
                f"    {sid} ({audit_rel}): diagnostic parse error ({type(exc).__name__}: {exc})"
            )

    return "\n".join(lines)


_PRODUCTION_MANIFEST_REPLAY_FLAG = "--production-manifest-replay"


def format_manifest_and_carrier_mismatch_diagnostics(
    *,
    expected_generated_manifest_bytes: bytes,
    actual_committed_manifest_bytes: bytes,
    default_dir: Path,
    payloads: Mapping[str, bytes],
    on_disk_file_relpaths: Sequence[str],
    repo_root: Path = REPO_ROOT,
) -> str:
    """Format bundle_manifest.json (expected=generated_in_memory vs actual=committed_on_disk) plus explicitly labeled carrier diagnostics."""
    manifest_section = format_bytes_diff_diagnostics(
        expected_generated_manifest_bytes,
        actual_committed_manifest_bytes,
        label="bundle_manifest.json",
        is_mtz=False,
        is_json=True,
    )
    carrier_section = format_bundle_inventory_and_carrier_diagnostics(
        default_dir,
        payloads,
        on_disk_file_relpaths=on_disk_file_relpaths,
        repo_root=repo_root,
    )
    return (
        "Manifest Byte Comparison Orientation: "
        "expected=generated_in_memory_payload vs actual=committed_on_disk_file\n"
        f"{manifest_section}\n"
        "Note on Carrier Diagnostic Orientation Below: "
        "format_bundle_inventory_and_carrier_diagnostics reports committed on-disk "
        "files as 'expected/disk' and generated in-memory payloads as 'actual/mem' "
        "(reverse of the bundle_manifest.json expected=generated vs actual=committed "
        "orientation above).\n"
        f"{carrier_section}"
    )


def attach_bundle_verification_failure_note(
    exc: ValueError,
    *,
    default_dir: Path,
    payloads: Mapping[str, bytes],
    on_disk_file_relpaths: Sequence[str],
    manifest_filename: str = "bundle_manifest.json",
    repo_root: Path = REPO_ROOT,
    diagnostics_builder: Any = format_manifest_and_carrier_mismatch_diagnostics,
) -> ValueError:
    """Attach bounded manifest (expected=generated, actual=on_disk) and carrier diagnostics to exc without hiding exc if diagnostics fail."""
    try:
        expected_manifest_bytes = payloads[manifest_filename]
        actual_manifest_bytes = (default_dir / manifest_filename).read_bytes()
        note_text = diagnostics_builder(
            expected_generated_manifest_bytes=expected_manifest_bytes,
            actual_committed_manifest_bytes=actual_manifest_bytes,
            default_dir=default_dir,
            payloads=payloads,
            on_disk_file_relpaths=on_disk_file_relpaths,
            repo_root=repo_root,
        )
        exc.add_note(note_text)
    except Exception as diag_exc:
        exc.add_note(
            f"Bundle verification diagnostic construction failed "
            f"({type(diag_exc).__name__}: {diag_exc})"
        )
    return exc


def invoke_bundle_verifier_with_diagnostics(
    verifier_fn: Any,
    default_dir: Path,
    *,
    payloads: Mapping[str, bytes],
    on_disk_file_relpaths: Sequence[str],
    manifest_filename: str = "bundle_manifest.json",
    repo_root: Path = REPO_ROOT,
    diagnostics_builder: Any = format_manifest_and_carrier_mismatch_diagnostics,
) -> dict[str, Any]:
    """Call verifier_fn(default_dir, repo_root=repo_root); on ValueError attach bounded manifest/carrier diagnostics and re-raise the exact ValueError."""
    try:
        return verifier_fn(default_dir, repo_root=repo_root)
    except ValueError as exc:
        attach_bundle_verification_failure_note(
            exc,
            default_dir=default_dir,
            payloads=payloads,
            on_disk_file_relpaths=on_disk_file_relpaths,
            manifest_filename=manifest_filename,
            repo_root=repo_root,
            diagnostics_builder=diagnostics_builder,
        )
        raise


def _assert_production_manifest_replay_subprocess_result(
    proc: subprocess.CompletedProcess[str],
    *,
    cmd: Sequence[str],
) -> None:
    """Assert returncode == 0 for the cold-process production manifest replay, including captured stdout/stderr on failure."""
    if proc.returncode != 0:
        raise AssertionError(
            "Cold-process production manifest replay failed "
            f"(returncode={proc.returncode}, cmd={list(cmd)!r}):\n"
            f"--- child stdout ---\n{proc.stdout}\n"
            f"--- child stderr ---\n{proc.stderr}"
        )


def _run_production_manifest_replay_in_cold_process(
    repo_root: Path = REPO_ROOT,
) -> None:
    """Import build_phenix_stage3_bundle cold in a fresh Python process, build production payloads once, and verify exact committed bundle_manifest.json bytes."""
    from build_phenix_stage3_bundle import (  # noqa: PLC0415
        BUNDLE_MANIFEST_FILENAME,
        DEFAULT_OUTPUT_RELPATH,
        build_stage3_bundle_payloads,
    )

    default_dir = repo_root / DEFAULT_OUTPUT_RELPATH
    manifest_path = default_dir / BUNDLE_MANIFEST_FILENAME
    actual_committed_bytes = manifest_path.read_bytes()
    payloads = build_stage3_bundle_payloads(repo_root=repo_root)
    expected_generated_bytes = payloads[BUNDLE_MANIFEST_FILENAME]
    on_disk_file_relpaths = sorted(
        p.relative_to(default_dir).as_posix()
        for p in default_dir.rglob("*")
        if not p.is_symlink() and p.is_file()
    )
    if (
        expected_generated_bytes != actual_committed_bytes
        or on_disk_file_relpaths != sorted(payloads.keys())
    ):
        diag = format_manifest_and_carrier_mismatch_diagnostics(
            expected_generated_manifest_bytes=expected_generated_bytes,
            actual_committed_manifest_bytes=actual_committed_bytes,
            default_dir=default_dir,
            payloads=payloads,
            on_disk_file_relpaths=on_disk_file_relpaths,
            repo_root=repo_root,
        )
        raise AssertionError(
            "Committed Stage 3 bundle_manifest.json disagreed with cold-process "
            f"build_stage3_bundle_payloads() replay:\n{diag}"
        )


class TestStage3RetainedPortabilityDiagnostics(unittest.TestCase):
    """Independent early T001 retained-artifact portability replay and bounded failure diagnostics (#1682)."""

    def test_01_committed_t001_rsleep_partition_plan_portability_replay(
        self,
    ) -> None:
        """Replay plan_rsleep_partition on committed T001 parent MTZ and compare complete canonical JSON bytes against retained T001 plan."""
        from phenix_stage3_contracts import (  # noqa: PLC0415
            canonical_json_bytes,
            parse_strict_json_bytes,
        )
        from phenix_stage3_rsleep import (  # noqa: PLC0415
            plan_rsleep_partition,
        )

        bundle_dir = REPO_ROOT / DEFAULT_BUNDLE_RELPATH
        parent_mtz_path = (
            bundle_dir / "private/targets/T001/parent_reflections.mtz"
        )
        plans_json_path = (
            bundle_dir / "private/rsleep/rsleep_partition_plans_by_target.json"
        )
        parent_bytes = parent_mtz_path.read_bytes()
        plans_raw_bytes = plans_json_path.read_bytes()
        plans_doc = parse_strict_json_bytes(
            plans_raw_bytes,
            field_name="private/rsleep/rsleep_partition_plans_by_target.json",
        )
        retained = plans_doc["plans_by_target_id"]["T001"]
        selectors = retained["input_selectors"]

        try:
            actual = plan_rsleep_partition(
                parent_bytes,
                expected_parent_mtz_sha256=retained["parent_mtz_sha256"],
                input_labels=selectors["input_labels"],
                flag_values=selectors["flag_values"],
                free_value=selectors["free_value"],
                synthetic_fixture=retained["synthetic_fixture"],
            )
        except Exception as exc:
            exc.add_note(
                format_runtime_and_loaded_module_diagnostics(REPO_ROOT)
                + f"\nT001 parent_reflections.mtz len={len(parent_bytes)} "
                f"sha256={_sha256_hex(parent_bytes)} "
                f"expected_parent_mtz_sha256={retained.get('parent_mtz_sha256')!r}"
            )
            raise

        actual_canonical = canonical_json_bytes(actual)
        retained_canonical = canonical_json_bytes(retained)
        if actual_canonical != retained_canonical or not _strict_json_equal(
            retained, actual
        ):
            diag = format_rsleep_plan_diagnostics(
                retained, actual, repo_root=REPO_ROOT
            )
            self.fail(
                "Committed T001 R_sleep partition plan replay disagreed with "
                "retained private/rsleep/rsleep_partition_plans_by_target.json[T001]:\n"
                f"{diag}"
            )
        self.assertEqual(actual_canonical, retained_canonical)
        self.assertTrue(_strict_json_equal(retained, actual))

    def test_02_committed_t001_target_source_tuple_and_digest_projection_portability(
        self,
    ) -> None:
        """Replay build_synthetic_stage3_target_source_tuple(1) and compare T001 raw artifacts and 17-field source_pool_summary.json row."""
        from phenix_stage3_contracts import (  # noqa: PLC0415
            canonical_json_bytes,
            parse_strict_json_bytes,
        )
        from phenix_stage3_synthetic import (  # noqa: PLC0415
            build_synthetic_stage3_target_source_tuple,
        )

        bundle_dir = REPO_ROOT / DEFAULT_BUNDLE_RELPATH
        retained_model_bytes = (
            bundle_dir / "private/targets/T001/starting_model.pdb"
        ).read_bytes()
        retained_mtz_bytes = (
            bundle_dir / "private/targets/T001/parent_reflections.mtz"
        ).read_bytes()
        retained_metadata_bytes = (
            bundle_dir / "private/targets/T001/intake_metadata.json"
        ).read_bytes()
        retained_lg1_cif_bytes = (
            bundle_dir / "private/targets/T001/restraints/lg1.cif"
        ).read_bytes()
        pool_summary_raw = (
            bundle_dir / "private/source_pool/source_pool_summary.json"
        ).read_bytes()
        pool_summary_doc = parse_strict_json_bytes(
            pool_summary_raw,
            field_name="private/source_pool/source_pool_summary.json",
        )
        t001_rows = [
            row
            for row in pool_summary_doc["target_digests"]
            if isinstance(row, Mapping) and row.get("target_id") == "T001"
        ]
        self.assertEqual(
            len(t001_rows),
            1,
            msg=f"Expected unique T001 row in source_pool_summary.json target_digests, found {len(t001_rows)}",
        )
        retained_t001_digest_row = t001_rows[0]
        _assert_exact_t001_digest_projection_keys(
            retained_t001_digest_row,
            label="retained source_pool_summary.json target_digests[T001]",
        )

        try:
            tup = build_synthetic_stage3_target_source_tuple(1)
        except Exception as exc:
            exc.add_note(
                format_runtime_and_loaded_module_diagnostics(REPO_ROOT)
                + "\nFailed during build_synthetic_stage3_target_source_tuple(1)."
            )
            raise

        actual_model_bytes = tup["model_bytes"]
        actual_mtz_bytes = tup["mtz_bytes"]
        actual_metadata_bytes = tup["metadata_bytes"]
        actual_lg1_cif_bytes = tup["allowed_restraint_bytes_by_id"][
            "restraint_lg1"
        ]
        actual_t001_digest_row = {
            "target_id": tup["target_id"],
            "tier_id": tup["tier_id"],
            "d_min": tup["d_min"],
            "d_max": tup["d_max"],
            "expected_unique_asu_count": tup["expected_unique_asu_count"],
            "observed_unique_asu_count": tup["observed_unique_asu_count"],
            "missing_unique_asu_count": tup["missing_unique_asu_count"],
            "overall_completeness_percent": tup[
                "overall_completeness_percent"
            ],
            "is_holo_or_metalloprotein": tup["holo_metal_spec"][
                "is_holo_or_metalloprotein"
            ],
            "holo_category": tup["holo_metal_spec"]["category"],
            "parent_model_sha256": tup["parent_model_sha256"],
            "parent_mtz_sha256": tup["parent_mtz_sha256"],
            "metadata_sha256": tup["metadata_sha256"],
            "allowed_restraints_digest_sha256": tup[
                "allowed_restraints_digest_sha256"
            ],
            "target_source_summary_sha256": tup[
                "target_source_summary_sha256"
            ],
            "polymer_chain_ids": tup["polymer_chain_ids"],
            "polymer_chain_lengths": {
                ch["chain_id"]: ch["sequence_length"]
                for ch in tup["polymer_chains"]
            },
        }
        _assert_exact_t001_digest_projection_keys(
            actual_t001_digest_row,
            label="actual T001 target_digests projection",
        )

        failure_sections: list[str] = []
        for label, exp_b, act_b, is_mtz, is_json in (
            (
                "private/targets/T001/starting_model.pdb",
                retained_model_bytes,
                actual_model_bytes,
                False,
                False,
            ),
            (
                "private/targets/T001/parent_reflections.mtz",
                retained_mtz_bytes,
                actual_mtz_bytes,
                True,
                False,
            ),
            (
                "private/targets/T001/intake_metadata.json",
                retained_metadata_bytes,
                actual_metadata_bytes,
                False,
                True,
            ),
            (
                "private/targets/T001/restraints/lg1.cif",
                retained_lg1_cif_bytes,
                actual_lg1_cif_bytes,
                False,
                False,
            ),
        ):
            if exp_b != act_b:
                failure_sections.append(
                    format_bytes_diff_diagnostics(
                        exp_b,
                        act_b,
                        label=label,
                        is_mtz=is_mtz,
                        is_json=is_json,
                    )
                )

        actual_digest_canonical = canonical_json_bytes(actual_t001_digest_row)
        retained_digest_canonical = canonical_json_bytes(
            retained_t001_digest_row
        )
        if (
            actual_digest_canonical != retained_digest_canonical
            or not _strict_json_equal(
                retained_t001_digest_row, actual_t001_digest_row
            )
        ):
            leaf_diffs, total_diffs = _collect_json_leaf_diffs(
                retained_t001_digest_row,
                actual_t001_digest_row,
                path="$source_pool_summary.target_digests[T001]",
                max_leaves=_MAX_LEAF_DIFFS,
            )
            failure_sections.append(
                "T001 target_digests Projection Mismatch:\n"
                f"  expected_sha256={_sha256_hex(retained_digest_canonical)}\n"
                f"  actual_sha256={_sha256_hex(actual_digest_canonical)}\n"
                f"  json_leaf_diffs (showing {len(leaf_diffs)} of {total_diffs}):\n"
                + "\n".join(leaf_diffs)
            )

        if failure_sections:
            header = format_runtime_and_loaded_module_diagnostics(REPO_ROOT)
            self.fail(
                "Committed T001 synthetic target source tuple / digest projection replay disagreed with retained bundle artifacts:\n"
                + header
                + "\n"
                + "\n".join(failure_sections)
            )

        self.assertEqual(actual_model_bytes, retained_model_bytes)
        self.assertEqual(actual_mtz_bytes, retained_mtz_bytes)
        self.assertEqual(actual_metadata_bytes, retained_metadata_bytes)
        self.assertEqual(actual_lg1_cif_bytes, retained_lg1_cif_bytes)
        self.assertEqual(actual_digest_canonical, retained_digest_canonical)
        self.assertTrue(
            _strict_json_equal(
                retained_t001_digest_row, actual_t001_digest_row
            )
        )

    def test_03_diagnostic_helper_regressions_and_bounds(self) -> None:
        """Verify order-independent 17-key membership, bounded key/path/value previews, repo vs .venv provenance filtering, and separate audience target aliases."""
        # 1. Order-independent exact 17-key membership check
        authoring_order_row = {
            k: idx for idx, k in enumerate(_T001_DIGEST_PROJECTION_KEYS)
        }
        canonical_sorted_row = {
            k: authoring_order_row[k]
            for k in sorted(_T001_DIGEST_PROJECTION_KEYS)
        }
        self.assertNotEqual(
            tuple(authoring_order_row.keys()),
            tuple(canonical_sorted_row.keys()),
        )
        _assert_exact_t001_digest_projection_keys(authoring_order_row)
        _assert_exact_t001_digest_projection_keys(canonical_sorted_row)

        missing_one_row = dict(canonical_sorted_row)
        missing_one_row.pop("d_min")
        with self.assertRaisesRegex(
            AssertionError, r"missing=\['d_min'\]"
        ):
            _assert_exact_t001_digest_projection_keys(missing_one_row)

        extra_one_row = {**canonical_sorted_row, "extra_field": 1}
        with self.assertRaisesRegex(
            AssertionError, r"extra=\['extra_field'\]"
        ):
            _assert_exact_t001_digest_projection_keys(extra_one_row)

        # 2. Bounded mapping-key previews and JSON leaf paths on 10,000-char keys
        huge_key = "K" * 10000
        huge_subkey = "S" * 5000
        preview_map = _preview_scalar_or_container({huge_key: "val"})
        self.assertLessEqual(len(preview_map), 180)
        self.assertNotIn(huge_key, preview_map)
        self.assertIn("len=10000", preview_map)

        exp_huge = {huge_key: {huge_subkey: "alpha"}}
        act_huge = {huge_key: {huge_subkey: "beta"}}
        huge_diffs, huge_total = _collect_json_leaf_diffs(exp_huge, act_huge)
        self.assertEqual(huge_total, 1)
        self.assertEqual(len(huge_diffs), 1)
        self.assertLessEqual(len(huge_diffs[0]), 320)
        self.assertNotIn(huge_key, huge_diffs[0])
        self.assertNotIn(huge_subkey, huge_diffs[0])

        # 3. Typed, signed-zero, missing-vs-None, extra-key, sequence-length, and >16 leaf cap
        many_exp: dict[str, Any] = {
            "bool_vs_int": True,
            "pos_vs_neg_zero": 0.0,
            "missing_in_actual": None,
            "explicit_none_vs_int": None,
            "seq_field": [1, 2, 3],
            **{f"extra_diff_{i:02d}": i for i in range(20)},
        }
        many_act: dict[str, Any] = {
            "bool_vs_int": 1,
            "pos_vs_neg_zero": -0.0,
            "added_in_actual": "new",
            "explicit_none_vs_int": 0,
            "seq_field": [1, 2],
            **{f"extra_diff_{i:02d}": i + 100 for i in range(20)},
        }
        leaf_lines, leaf_total = _collect_json_leaf_diffs(
            many_exp, many_act, max_leaves=16
        )
        self.assertEqual(len(leaf_lines), 16)
        self.assertEqual(leaf_total, 26)
        joined_diffs = "\n".join(leaf_lines)
        self.assertIn(
            "$.missing_in_actual [missing_key]: expected=NoneType:None != actual=<MISSING>",
            joined_diffs,
        )
        self.assertIn(
            "$.added_in_actual [extra_key]: expected=<MISSING> != actual=str:'new'",
            joined_diffs,
        )
        self.assertIn(
            "$.bool_vs_int [type_mismatch]: expected=bool:True != actual=int:1",
            joined_diffs,
        )
        self.assertIn("sign=+", joined_diffs)
        self.assertIn("sign=-", joined_diffs)
        self.assertIn(
            "$.seq_field.__len__ [sequence_length]: expected=int:3 != actual=int:2",
            joined_diffs,
        )

        # 4. Repository-source vs .venv / external module provenance with cleanup
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_root = Path(tmpdir)
            fake_repo = tmp_root / "repo"
            (fake_repo / "scripts").mkdir(parents=True)
            (fake_repo / "protstruct_review").mkdir(parents=True)
            (
                fake_repo / ".venv" / "lib" / "python3.12" / "site-packages"
            ).mkdir(parents=True)
            ext_dir = tmp_root / "external_override"
            ext_dir.mkdir(parents=True)

            script_file = fake_repo / "scripts" / "fake_stage3_helper.py"
            script_file.write_bytes(b"# repo script\n")
            pkg_file = fake_repo / "protstruct_review" / "fake_models.py"
            pkg_file.write_bytes(b"# repo package\n")
            venv_file = (
                fake_repo
                / ".venv"
                / "lib"
                / "python3.12"
                / "site-packages"
                / "third_party_dep.py"
            )
            venv_file.write_bytes(b"# third party venv dep\n")
            ext_file = ext_dir / "phenix_stage3_external_probe.py"
            ext_file.write_bytes(b"# external stage3 module\n")

            fake_mods: dict[str, types.ModuleType] = {}
            for m_name, m_path in (
                ("_unit_repo_script_mod", script_file),
                ("protstruct_review._unit_pkg_mod", pkg_file),
                ("_unit_venv_third_party_mod", venv_file),
                ("phenix_stage3_external_probe", ext_file),
            ):
                m_obj = types.ModuleType(m_name)
                m_obj.__file__ = str(m_path)
                fake_mods[m_name] = m_obj

            saved_mods = {
                k: sys.modules.get(k) for k in fake_mods
            }
            try:
                sys.modules.update(fake_mods)
                prov_text = format_runtime_and_loaded_module_diagnostics(
                    fake_repo
                )
            finally:
                for k, old_v in saved_mods.items():
                    if old_v is None:
                        sys.modules.pop(k, None)
                    else:
                        sys.modules[k] = old_v

            self.assertIn(
                "_unit_repo_script_mod: file=",
                prov_text,
            )
            self.assertIn("rel=scripts/fake_stage3_helper.py", prov_text)
            self.assertIn(
                "protstruct_review._unit_pkg_mod: file=",
                prov_text,
            )
            self.assertIn("rel=protstruct_review/fake_models.py", prov_text)
            self.assertNotIn("_unit_venv_third_party_mod", prov_text)
            self.assertNotIn("third_party_dep.py", prov_text)
            self.assertIn(
                "phenix_stage3_external_probe [EXTERNAL_OR_NON_SOURCE_ORIGIN]: file=",
                prov_text,
            )

        # 5. Separate audience target-alias summary (executor_public_target_id and assessor_public_target_id)
        with tempfile.TemporaryDirectory() as tmpdir:
            fake_bundle_dir = Path(tmpdir)
            audit_rel = (
                "private/human/session_audits/S073_private_session_audit.json"
            )
            audit_disk_path = fake_bundle_dir / audit_rel
            audit_disk_path.parent.mkdir(parents=True, exist_ok=True)
            disk_s073 = {
                "session_id": "S073",
                "target_id": "T001",
                "executor_public_target_id": "target_exec_disk_073",
                "assessor_public_target_id": "target_ass_disk_073",
                "executor_packet_id": "pkt_exec_disk_073",
                "assessor_packet_id": "pkt_ass_disk_073",
            }
            mem_s073 = {
                "session_id": "S073",
                "target_id": "T001",
                "executor_public_target_id": "target_exec_mem_073",
                "assessor_public_target_id": "target_ass_mem_073",
                "executor_packet_id": "pkt_exec_mem_073",
                "assessor_packet_id": "pkt_ass_mem_073",
            }
            audit_disk_path.write_bytes(
                json.dumps(disk_s073, sort_keys=True).encode("utf-8")
            )
            mem_payloads = {
                audit_rel: json.dumps(mem_s073, sort_keys=True).encode(
                    "utf-8"
                )
            }
            inv_diag = format_bundle_inventory_and_carrier_diagnostics(
                fake_bundle_dir,
                mem_payloads,
                on_disk_file_relpaths=[audit_rel],
                repo_root=REPO_ROOT,
            )
            self.assertIn(
                "executor_public_target_id=('target_exec_disk_073' vs 'target_exec_mem_073')",
                inv_diag,
            )
            self.assertIn(
                "assessor_public_target_id=('target_ass_disk_073' vs 'target_ass_mem_073')",
                inv_diag,
            )
            self.assertNotIn("public_target_id=(None", inv_diag)

        # Single-leaf manifest mismatch diagnostic + failure-note helper regression (#1682).
        with tempfile.TemporaryDirectory() as tmpdir_manifest:
            manifest_bundle_dir = Path(tmpdir_manifest)
            manifest_rel = "bundle_manifest.json"
            source_pool_rel = "private/source_pool/source_pool_summary.json"
            (manifest_bundle_dir / "private" / "source_pool").mkdir(
                parents=True, exist_ok=True
            )
            expected_manifest_bytes = json.dumps(
                {
                    "component_summary_digests": {
                        "source_pool_manifest_sha256": "a" * 64,
                    },
                    "manifest_sha256": "1" * 64,
                },
                sort_keys=True,
                indent=2,
            ).encode("utf-8")
            actual_disk_manifest_bytes = json.dumps(
                {
                    "component_summary_digests": {
                        "source_pool_manifest_sha256": "b" * 64,
                    },
                    "manifest_sha256": "1" * 64,
                },
                sort_keys=True,
                indent=2,
            ).encode("utf-8")
            expected_pool_bytes = json.dumps(
                {
                    "source_pool_manifest_sha256": "a" * 64,
                    "target_digests": [
                        {"target_id": "T009", "d_min": 0.9999994}
                    ],
                },
                sort_keys=True,
                indent=2,
            ).encode("utf-8")
            actual_disk_pool_bytes = json.dumps(
                {
                    "source_pool_manifest_sha256": "b" * 64,
                    "target_digests": [
                        {"target_id": "T009", "d_min": 0.9999995}
                    ],
                },
                sort_keys=True,
                indent=2,
            ).encode("utf-8")
            (manifest_bundle_dir / manifest_rel).write_bytes(
                actual_disk_manifest_bytes
            )
            (manifest_bundle_dir / source_pool_rel).write_bytes(
                actual_disk_pool_bytes
            )
            manifest_payloads = {
                manifest_rel: expected_manifest_bytes,
                source_pool_rel: expected_pool_bytes,
            }
            manifest_relpaths = sorted(manifest_payloads.keys())
            original_manifest_err = ValueError(
                "bundle_manifest.json byte mismatch against regenerated payload"
            )

            def _failing_manifest_verifier(
                target_dir: Path, *, repo_root: Path
            ) -> dict[str, Any]:
                self.assertEqual(target_dir, manifest_bundle_dir)
                self.assertEqual(repo_root, REPO_ROOT)
                raise original_manifest_err

            with self.assertRaises(ValueError) as manifest_err_ctx:
                invoke_bundle_verifier_with_diagnostics(
                    _failing_manifest_verifier,
                    manifest_bundle_dir,
                    payloads=manifest_payloads,
                    on_disk_file_relpaths=manifest_relpaths,
                    manifest_filename=manifest_rel,
                    repo_root=REPO_ROOT,
                )
            self.assertIs(manifest_err_ctx.exception, original_manifest_err)
            manifest_notes = "\n".join(
                getattr(original_manifest_err, "__notes__", [])
            )
            self.assertIn(
                "Manifest Byte Comparison Orientation: expected=generated_in_memory_payload vs actual=committed_on_disk_file",
                manifest_notes,
            )
            self.assertIn(
                "Note on Carrier Diagnostic Orientation Below:",
                manifest_notes,
            )
            self.assertIn(
                "$bundle_manifest.json.component_summary_digests.source_pool_manifest_sha256",
                manifest_notes,
            )
            self.assertIn(
                _sha256_hex(expected_manifest_bytes),
                manifest_notes,
            )
            self.assertIn(
                _sha256_hex(actual_disk_manifest_bytes),
                manifest_notes,
            )
            self.assertIn(
                "differing_target_digests (1): ['T009']",
                manifest_notes,
            )

            original_manifest_err_2 = ValueError(
                "verifier rejection preserved when diagnostic builder raises"
            )

            def _failing_manifest_verifier_2(
                target_dir: Path, *, repo_root: Path
            ) -> dict[str, Any]:
                raise original_manifest_err_2

            def _raising_manifest_diag_builder(**_kwargs: Any) -> str:
                raise RuntimeError("simulated_diagnostic_builder_failure")

            with self.assertRaises(ValueError) as manifest_err_ctx_2:
                invoke_bundle_verifier_with_diagnostics(
                    _failing_manifest_verifier_2,
                    manifest_bundle_dir,
                    payloads=manifest_payloads,
                    on_disk_file_relpaths=manifest_relpaths,
                    manifest_filename=manifest_rel,
                    repo_root=REPO_ROOT,
                    diagnostics_builder=_raising_manifest_diag_builder,
                )
            self.assertIs(
                manifest_err_ctx_2.exception, original_manifest_err_2
            )
            manifest_notes_2 = "\n".join(
                getattr(original_manifest_err_2, "__notes__", [])
            )
            self.assertIn(
                "Bundle verification diagnostic construction failed (RuntimeError: simulated_diagnostic_builder_failure)",
                manifest_notes_2,
            )

    def test_04_owned_orthogonal_resolution_arithmetic_and_product_sum_controls(
        self,
    ) -> None:
        """Verify literal T001 and cubic resolution metric hex vectors and _binary64_product_sum rounding/underflow controls (#1682)."""
        import gemmi  # noqa: PLC0415
        from phenix_stage3_rsleep import (  # noqa: PLC0415
            _binary64_product_sum,
            _retained_resolution_metrics,
        )

        t001_cell = gemmi.UnitCell(9.0574, 10.3053, 11.6904, 90.0, 90.0, 90.0)
        t001_literal_vectors: tuple[tuple[tuple[int, int, int], str, str, str, str], ...] = (
            (
                (1, 2, 7),
                "0x1.a2322d2723ac7p-2",
                "0x1.a2322d2723ac6p-2",
                "0x1.9097044f0a6c9p+0",
                "0x1.9097044f0a6c9p+0",
            ),
            (
                (1, 2, 10),
                "0x1.9029c1cb0d2a5p-1",
                "0x1.9029c1cb0d2a6p-1",
                "0x1.2192683086853p+0",
                "0x1.2192683086853p+0",
            ),
            (
                (1, 7, 7),
                "0x1.aa0c7c423328bp-1",
                "0x1.aa0c7c423328ap-1",
                "0x1.18a3219a51c29p+0",
                "0x1.18a3219a51c29p+0",
            ),
            (
                (2, 6, 5),
                "0x1.242f3a5c0243dp-1",
                "0x1.242f3a5c0243ep-1",
                "0x1.52e15dca184c0p+0",
                "0x1.52e15dca184c0p+0",
            ),
            (
                (5, 3, 10),
                "0x1.1f0722c91ce17p+0",
                "0x1.1f0722c91ce16p+0",
                "0x1.e388f5161de8fp-1",
                "0x1.e388f5161de91p-1",
            ),
            (
                (7, 5, 0),
                "0x1.aa57e3cdadb4bp-1",
                "0x1.aa57e3cdadb4ap-1",
                "0x1.188a4f4cb8dacp+0",
                "0x1.188a4f4cb8dacp+0",
            ),
            (
                (7, 5, 5),
                "0x1.0400581a15b54p+0",
                "0x1.0400581a15b53p+0",
                "0x1.fc0b827688154p-1",
                "0x1.fc0b827688156p-1",
            ),
            (
                (9, 1, 5),
                "0x1.2e017c3d7024bp+0",
                "0x1.2e017c3d7024cp+0",
                "0x1.d76460b1e9740p-1",
                "0x1.d76460b1e973ep-1",
            ),
        )
        for (
            hkl,
            exp_inv_d2_hex,
            unfused_inv_d2_hex,
            exp_d_hex,
            unfused_d_hex,
        ) in t001_literal_vectors:
            with self.subTest(t001_hkl=hkl):
                inv_d2, d_spacing = _retained_resolution_metrics(
                    t001_cell, hkl
                )
                self.assertEqual(inv_d2.hex(), exp_inv_d2_hex)
                self.assertNotEqual(inv_d2.hex(), unfused_inv_d2_hex)
                self.assertEqual(d_spacing.hex(), exp_d_hex)
                if exp_d_hex != unfused_d_hex:
                    self.assertNotEqual(d_spacing.hex(), unfused_d_hex)

        # Sign-reflected HKL (-1, 2, -7) must produce identical binary64 metrics to (1, 2, 7).
        neg_inv_d2, neg_d_spacing = _retained_resolution_metrics(
            t001_cell, (-1, 2, -7)
        )
        self.assertEqual(neg_inv_d2.hex(), "0x1.a2322d2723ac7p-2")
        self.assertEqual(neg_d_spacing.hex(), "0x1.9097044f0a6c9p+0")

        # Eight cubic controls (two axial ties + six permutations of (1, 2, 3)).
        cubic_cell = gemmi.UnitCell(50.0, 50.0, 50.0, 90.0, 90.0, 90.0)
        cubic_literal_vectors: tuple[tuple[tuple[int, int, int], str, str], ...] = (
            ((0, 1, 0), "0x1.a36e2eb1c432dp-12", "0x1.9000000000000p+5"),
            ((1, 0, 0), "0x1.a36e2eb1c432dp-12", "0x1.9000000000000p+5"),
            ((1, 2, 3), "0x1.6f0068db8bac7p-8", "0x1.ab9e346663881p+3"),
            ((1, 3, 2), "0x1.6f0068db8bac7p-8", "0x1.ab9e346663881p+3"),
            ((2, 1, 3), "0x1.6f0068db8bac7p-8", "0x1.ab9e346663881p+3"),
            ((2, 3, 1), "0x1.6f0068db8bac7p-8", "0x1.ab9e346663881p+3"),
            ((3, 1, 2), "0x1.6f0068db8bac7p-8", "0x1.ab9e346663881p+3"),
            ((3, 2, 1), "0x1.6f0068db8bac7p-8", "0x1.ab9e346663881p+3"),
        )
        unsorted_cubic_hkls = [
            (3, 2, 1),
            (1, 0, 0),
            (2, 3, 1),
            (0, 1, 0),
            (3, 1, 2),
            (1, 3, 2),
            (2, 1, 3),
            (1, 2, 3),
        ]
        cubic_metrics_by_hkl: dict[tuple[int, int, int], tuple[float, float]] = {}
        for hkl, exp_inv_d2_hex, exp_d_hex in cubic_literal_vectors:
            with self.subTest(cubic_hkl=hkl):
                c_inv_d2, c_d = _retained_resolution_metrics(cubic_cell, hkl)
                self.assertEqual(c_inv_d2.hex(), exp_inv_d2_hex)
                self.assertEqual(c_d.hex(), exp_d_hex)
                cubic_metrics_by_hkl[hkl] = (c_inv_d2, c_d)

        sorted_cubic = sorted(
            unsorted_cubic_hkls,
            key=lambda item: (
                cubic_metrics_by_hkl[item][0],
                item[0],
                item[1],
                item[2],
            ),
        )
        self.assertEqual(
            sorted_cubic,
            [hkl for hkl, _, _ in cubic_literal_vectors],
        )

        # Three literal equal-multiplicand, nonnegative-accumulator FMA rounding controls.
        fma_literal_cases: tuple[tuple[str, str, str, str, str], ...] = (
            (
                "0x1.0000000000000p-27",
                "0x1.0000000000000p-27",
                "0x1.0000000000000p-1",
                "0x1.0000000000000p-1",
                "0x1.0000000000000p-1",
            ),
            (
                "0x1.0000000000000p-27",
                "0x1.0000000000000p-27",
                "0x1.0000000000001p-1",
                "0x1.0000000000002p-1",
                "0x1.0000000000002p-1",
            ),
            (
                "0x1.0000002000000p+0",
                "0x1.0000002000000p+0",
                "0x1.0000000000000p-53",
                "0x1.0000004000001p+0",
                "0x1.0000004000000p+0",
            ),
        )
        for lhs_hex, rhs_hex, add_hex, expected_hex, separate_hex in fma_literal_cases:
            res = _binary64_product_sum(
                float.fromhex(lhs_hex),
                float.fromhex(rhs_hex),
                float.fromhex(add_hex),
            )
            self.assertEqual(res.hex(), expected_hex)
            if expected_hex != separate_hex:
                self.assertNotEqual(res.hex(), separate_hex)

        # Bounded square-underflow arithmetic-helper controls (equal multiplicands, +0.0 accumulator).
        underflow_zero = _binary64_product_sum(
            float.fromhex("0x1.0000000000000p-538"),
            float.fromhex("0x1.0000000000000p-538"),
            0.0,
        )
        self.assertEqual(underflow_zero.hex(), "0x0.0p+0")
        self.assertEqual(math.copysign(1.0, underflow_zero), 1.0)

        underflow_min_subnormal = _binary64_product_sum(
            float.fromhex("0x1.0000000000000p-537"),
            float.fromhex("0x1.0000000000000p-537"),
            0.0,
        )
        self.assertEqual(
            underflow_min_subnormal.hex(),
            "0x0.0000000000001p-1022",
        )

        underflow_two_min_subnormal = _binary64_product_sum(
            float.fromhex("0x1.4000000000000p-537"),
            float.fromhex("0x1.4000000000000p-537"),
            0.0,
        )
        self.assertEqual(
            underflow_two_min_subnormal.hex(),
            "0x0.0000000000002p-1022",
        )

        # Explicit fail-closed invalid-input and overflow checks.
        for bad_args in (
            (True, 1.0, 0.0),
            (1, 1.0, 0.0),
            (float("nan"), 1.0, 0.0),
            (1.0, float("inf"), 0.0),
            (1.0, 1.0, float("-inf")),
            (
                float.fromhex("0x1.fffffffffffffp+1023"),
                float.fromhex("0x1.fffffffffffffp+1023"),
                0.0,
            ),
        ):
            with self.assertRaises(ValueError):
                _binary64_product_sum(*bad_args)  # type: ignore[arg-type]

        with self.assertRaisesRegex(
            ValueError,
            r"_binary64_product_sum overflowed",
        ) as prod_overflow_ctx:
            _binary64_product_sum(1e160, 1e160, 0.0)
        self.assertIsInstance(prod_overflow_ctx.exception.__cause__, OverflowError)

        overflow_ortho_cell = gemmi.UnitCell(
            1e-160, 1e80, 1e80, 90.0, 90.0, 90.0
        )
        with self.assertRaisesRegex(
            ValueError,
            r"Reflection \(1, 0, 0\) produced non-positive or non-finite resolution metrics.*_binary64_product_sum overflowed",
        ) as metrics_overflow_ctx:
            _retained_resolution_metrics(overflow_ortho_cell, (1, 0, 0))
        self.assertIsInstance(metrics_overflow_ctx.exception.__cause__, ValueError)

        with self.assertRaises(ValueError):
            _retained_resolution_metrics(t001_cell, (0, 0, 0))

    def test_05_exact_right_angle_domain_dispatch_and_nonorthogonal_native_routing(
        self,
    ) -> None:
        """Verify exact binary64 right-angle dispatch vs 1-ULP nextafter(90.0, +/-inf) and monoclinic native Gemmi routing (#1682)."""
        from unittest import mock  # noqa: PLC0415

        import gemmi  # noqa: PLC0415
        import phenix_stage3_rsleep as rsleep_mod  # noqa: PLC0415
        from phenix_stage3_rsleep import (  # noqa: PLC0415
            _retained_resolution_metrics,
        )

        exact_ortho_cell = gemmi.UnitCell(
            9.0574, 10.3053, 11.6904, 90.0, 90.0, 90.0
        )
        with mock.patch.object(
            rsleep_mod,
            "_binary64_product_sum",
            side_effect=RuntimeError("entered_owned_orthogonal_fma"),
        ):
            with self.assertRaisesRegex(
                RuntimeError, "entered_owned_orthogonal_fma"
            ):
                _retained_resolution_metrics(exact_ortho_cell, (1, 2, 7))

        angle_plus = math.nextafter(90.0, math.inf)
        angle_minus = math.nextafter(90.0, -math.inf)
        self.assertNotEqual(angle_plus, 90.0)
        self.assertNotEqual(angle_minus, 90.0)

        nonorthogonal_cells: tuple[tuple[str, gemmi.UnitCell], ...] = (
            (
                "alpha_nextafter_plus_inf",
                gemmi.UnitCell(40.0, 50.0, 60.0, angle_plus, 90.0, 90.0),
            ),
            (
                "alpha_nextafter_minus_inf",
                gemmi.UnitCell(40.0, 50.0, 60.0, angle_minus, 90.0, 90.0),
            ),
            (
                "beta_nextafter_plus_inf",
                gemmi.UnitCell(40.0, 50.0, 60.0, 90.0, angle_plus, 90.0),
            ),
            (
                "beta_nextafter_minus_inf",
                gemmi.UnitCell(40.0, 50.0, 60.0, 90.0, angle_minus, 90.0),
            ),
            (
                "gamma_nextafter_plus_inf",
                gemmi.UnitCell(40.0, 50.0, 60.0, 90.0, 90.0, angle_plus),
            ),
            (
                "gamma_nextafter_minus_inf",
                gemmi.UnitCell(40.0, 50.0, 60.0, 90.0, 90.0, angle_minus),
            ),
            (
                "monoclinic_beta_101_5",
                gemmi.UnitCell(40.0, 50.0, 60.0, 90.0, 101.5, 90.0),
            ),
        )
        sample_hkls: tuple[tuple[int, int, int], ...] = (
            (1, 2, 7),
            (5, 3, 10),
            (-2, 6, 5),
        )
        with mock.patch.object(
            rsleep_mod,
            "_binary64_product_sum",
            side_effect=AssertionError(
                "Nonorthogonal cell must not enter _binary64_product_sum"
            ),
        ):
            for label, cell in nonorthogonal_cells:
                self.assertFalse(
                    float(cell.alpha) == 90.0
                    and float(cell.beta) == 90.0
                    and float(cell.gamma) == 90.0,
                    msg=f"{label} unexpectedly preserved exact 90.0 angles",
                )
                for hkl in sample_hkls:
                    with self.subTest(cell_case=label, hkl=hkl):
                        inv_d2, d_spacing = _retained_resolution_metrics(
                            cell, hkl
                        )
                        native_inv_d2 = float(
                            cell.calculate_1_d2([hkl[0], hkl[1], hkl[2]])
                        )
                        native_d = float(
                            cell.calculate_d([hkl[0], hkl[1], hkl[2]])
                        )
                        self.assertEqual(inv_d2.hex(), native_inv_d2.hex())
                        self.assertEqual(d_spacing.hex(), native_d.hex())

    def test_06_committed_t001_plan_one_ulp_shell_bound_tamper_rejected_with_recomputed_digest(
        self,
    ) -> None:
        """Verify verify_rsleep_partition_plan rejects 1-ULP shell bound tampering even when plan_receipt_sha256 is recomputed (#1682)."""
        import copy  # noqa: PLC0415

        from phenix_stage3_contracts import (  # noqa: PLC0415
            canonical_json_bytes,
            canonical_json_sha256,
            parse_strict_json_bytes,
        )
        from phenix_stage3_rsleep import (  # noqa: PLC0415
            verify_rsleep_partition_plan,
        )

        bundle_dir = REPO_ROOT / DEFAULT_BUNDLE_RELPATH
        parent_bytes = (
            bundle_dir / "private/targets/T001/parent_reflections.mtz"
        ).read_bytes()
        plans_doc = parse_strict_json_bytes(
            (
                bundle_dir
                / "private/rsleep/rsleep_partition_plans_by_target.json"
            ).read_bytes(),
            field_name="private/rsleep/rsleep_partition_plans_by_target.json",
        )
        retained = plans_doc["plans_by_target_id"]["T001"]
        expected_parent_sha = retained["parent_mtz_sha256"]

        verified = verify_rsleep_partition_plan(
            retained,
            parent_mtz_bytes=parent_bytes,
            expected_parent_mtz_sha256=expected_parent_sha,
        )
        self.assertEqual(
            canonical_json_bytes(verified),
            canonical_json_bytes(retained),
        )
        self.assertTrue(_strict_json_equal(retained, verified))

        for bound_field in ("inv_d2_min", "d_max_angstrom"):
            with self.subTest(bound_field=bound_field):
                tampered = copy.deepcopy(retained)
                orig_val = float(tampered["shells"][1][bound_field])
                shifted_val = math.nextafter(orig_val, math.inf)
                self.assertNotEqual(orig_val.hex(), shifted_val.hex())
                tampered["shells"][1][bound_field] = shifted_val
                without_self_sha = {
                    k: v
                    for k, v in tampered.items()
                    if k != "plan_receipt_sha256"
                }
                tampered["plan_receipt_sha256"] = canonical_json_sha256(
                    without_self_sha
                )
                self.assertNotEqual(
                    tampered["plan_receipt_sha256"],
                    retained["plan_receipt_sha256"],
                )

                with self.assertRaisesRegex(
                    ValueError,
                    r"plan_receipt\.shells does not match deterministic replanning from parent_mtz_bytes",
                ):
                    verify_rsleep_partition_plan(
                        tampered,
                        parent_mtz_bytes=parent_bytes,
                        expected_parent_mtz_sha256=expected_parent_sha,
                    )

                with self.assertRaisesRegex(
                    ValueError,
                    r"plan_receipt\.shells does not match deterministic replanning from parent_mtz_bytes",
                ):
                    verify_rsleep_partition_plan(
                        canonical_json_bytes(tampered),
                        parent_mtz_bytes=parent_bytes,
                        expected_parent_mtz_sha256=expected_parent_sha,
                    )

    def test_07_committed_sensitive_source_extrema_and_hash_witness_replay(
        self,
    ) -> None:
        """Verify the 8 fusion-sensitive synthetic source targets against literal d_min/d_max hex vectors and committed source_pool_summary.json hash witnesses (#1682)."""
        from phenix_stage3_contracts import (  # noqa: PLC0415
            parse_strict_json_bytes,
        )
        from phenix_stage3_synthetic import (  # noqa: PLC0415
            build_synthetic_stage3_target_source_tuple,
            extract_serialized_mtz_resolution_summary,
        )

        # Grounded in committed ref/research/data/phenix_stage3_2026-11-17/private/source_pool/source_pool_summary.json
        # (SHA-256 71478ad8653c3281e81bdcffa2b70227142eb37140d02f9521f3fac609c4e2bf).
        sensitive_target_vectors: tuple[
            tuple[int, str, str, str, str], ...
        ] = (
            (
                9,
                "T009",
                "0x1.ffffecaf96b14p-1",
                "0x1.2fba4004f0620p+3",
                "90869cb6de51970ec7b84a73f5c57350f90576bdf3f4d08c6f9ba29f2be2a17d",
            ),
            (
                10,
                "T010",
                "0x1.051ed66c6bb51p+0",
                "0x1.36ca99a6f9197p+3",
                "5b1aff0a98004914e0a65135a8465105188e4b64ec1c070717b05ef73e7a7988",
            ),
            (
                14,
                "T014",
                "0x1.266673e9e17bap+0",
                "0x1.566c61a7ba0f7p+3",
                "f73dd3ba15b981d1fcc4180cbccc1cb675034f256e0389d7e7181487884b36aa",
            ),
            (
                21,
                "T021",
                "0x1.5c28d79d5c374p+0",
                "0x1.9ca4322f3bfb5p+3",
                "38046ce4f089eee7b8e61093261a409ac67e3b0fb18f69f8e17f4324d756f5a5",
            ),
            (
                33,
                "T033",
                "0x1.2cccd58817d01p+1",
                "0x1.68175ce46f191p+4",
                "f07fd8e349a91fab6335acbe986d6283e5992d43cd563a22a89fbfa003eae422",
            ),
            (
                41,
                "T041",
                "0x1.86665751a79ebp+1",
                "0x1.c8c50969e32c2p+4",
                "6aba071affe5ef2c398967199bb57d6fcc351c171052cfcc76fa179bcac3308c",
            ),
            (
                42,
                "T042",
                "0x1.8ccce12afbcbap+1",
                "0x1.d061ee3ea1832p+4",
                "5d2912ddcb494db4de8b24ea3715c8774e9016d85436a6535b37258357976d1d",
            ),
            (
                43,
                "T043",
                "0x1.933331ea4afbbp+1",
                "0x1.d9b53033c5400p+4",
                "c4bc4ce6a1f891a78452b5ac48267c318bd0d696942fe0014948c2c04afccd7a",
            ),
        )

        bundle_dir = REPO_ROOT / DEFAULT_BUNDLE_RELPATH
        pool_summary_raw = (
            bundle_dir / "private/source_pool/source_pool_summary.json"
        ).read_bytes()
        pool_summary_doc = parse_strict_json_bytes(
            pool_summary_raw,
            field_name="private/source_pool/source_pool_summary.json",
        )
        committed_rows_by_tid = {
            str(row["target_id"]): row
            for row in pool_summary_doc["target_digests"]
            if isinstance(row, Mapping) and "target_id" in row
        }

        for (
            target_idx,
            target_id,
            exp_d_min_hex,
            exp_d_max_hex,
            exp_parent_mtz_sha256,
        ) in sensitive_target_vectors:
            with self.subTest(target_id=target_id):
                committed_row = committed_rows_by_tid[target_id]
                tup = build_synthetic_stage3_target_source_tuple(target_idx)
                self.assertEqual(tup["target_id"], target_id)
                self.assertIsInstance(tup["d_min"], float)
                self.assertIsInstance(tup["d_max"], float)
                self.assertEqual(tup["d_min"].hex(), exp_d_min_hex)
                self.assertEqual(tup["d_max"].hex(), exp_d_max_hex)
                self.assertEqual(
                    float(committed_row["d_min"]).hex(),
                    exp_d_min_hex,
                )
                self.assertEqual(
                    float(committed_row["d_max"]).hex(),
                    exp_d_max_hex,
                )

                parent_sha = _sha256_hex(tup["mtz_bytes"])
                meta_sha = _sha256_hex(tup["metadata_bytes"])
                self.assertEqual(parent_sha, exp_parent_mtz_sha256)
                self.assertEqual(parent_sha, tup["parent_mtz_sha256"])
                self.assertEqual(
                    parent_sha,
                    committed_row["parent_mtz_sha256"],
                )
                self.assertEqual(meta_sha, tup["metadata_sha256"])
                self.assertEqual(
                    meta_sha,
                    committed_row["metadata_sha256"],
                )
                self.assertEqual(
                    tup["target_source_summary_sha256"],
                    committed_row["target_source_summary_sha256"],
                )

                reso_summary = extract_serialized_mtz_resolution_summary(
                    tup["mtz_bytes"]
                )
                self.assertEqual(
                    float(reso_summary["d_min"]).hex(),
                    exp_d_min_hex,
                )
                self.assertEqual(
                    float(reso_summary["d_max"]).hex(),
                    exp_d_max_hex,
                )

    def test_08_cold_process_production_manifest_portability_replay(
        self,
    ) -> None:
        """Verify subprocess output propagation on child failure and run cold-import build_stage3_bundle_payloads() manifest replay (#1682)."""
        failing_child = subprocess.CompletedProcess(
            args=[
                sys.executable,
                "-B",
                str(Path(__file__).resolve()),
                _PRODUCTION_MANIFEST_REPLAY_FLAG,
            ],
            returncode=1,
            stdout="child_stdout_diagnostic_line\n",
            stderr="AssertionError: child_stderr_manifest_leaf_mismatch\n",
        )
        with self.assertRaises(AssertionError) as fail_ctx:
            _assert_production_manifest_replay_subprocess_result(
                failing_child,
                cmd=failing_child.args,
            )
        fail_msg = str(fail_ctx.exception)
        self.assertIn("child_stdout_diagnostic_line", fail_msg)
        self.assertIn("child_stderr_manifest_leaf_mismatch", fail_msg)

        resolved_this_test_file = str(Path(__file__).resolve())
        cmd = [
            sys.executable,
            "-B",
            resolved_this_test_file,
            _PRODUCTION_MANIFEST_REPLAY_FLAG,
        ]
        proc = subprocess.run(
            cmd,
            shell=False,
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        _assert_production_manifest_replay_subprocess_result(proc, cmd=cmd)


if __name__ == "__main__":
    if sys.argv[1:] == [_PRODUCTION_MANIFEST_REPLAY_FLAG]:
        _run_production_manifest_replay_in_cold_process(REPO_ROOT)
    else:
        unittest.main()
