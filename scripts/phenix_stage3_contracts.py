#!/usr/bin/env python3
"""Shared strict type, JSON, digest, path, and result-free receipt helpers for Stage 3 PHENIX modules.

Scope and epistemic boundary:
- Registration status remains ``selected_decisions_recorded`` (never ``frozen_result_free``).
- Every public Stage 3 receipt stamps:
  ``held_out_enrolled: False``,
  ``frozen_result_free: False``,
  ``execution_authorized: False``,
  ``outcomes_included: False``,
  ``selected_identifier: None``.
- All numeric validators reject ``bool`` as a number and reject ``NaN`` / ``Inf``.
- JSON parsing rejects duplicate object keys at every nesting level and rejects
  ``NaN``, ``Infinity``, and ``-Infinity`` constants.
- Digests are recomputed from raw bytes and validated as 64-character lowercase
  hexadecimal SHA-256 strings.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
import copy
import hashlib
import json
import math
from pathlib import Path
import re
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent

REGISTRATION_STATUS = "selected_decisions_recorded"

COMMITTED_DEV_EXCLUSIONS_RELPATH = (
    "ref/research/data/phenix_stage2_2026-11-16/dev_exclusions.json"
)
COMMITTED_DEV_EXCLUSIONS_SCHEMA = "phenix_stage2_development_exclusions_v1"
COMMITTED_DEV_EXCLUSIONS_MANIFEST_SHA256 = (
    "6ea84ce6e23129ea2656193b58027051d15260301abbe5e57e389be0b10c7a40"
)

RESULT_FREE_RECEIPT_FIELDS: dict[str, Any] = {
    "registration_status": REGISTRATION_STATUS,
    "held_out_enrolled": False,
    "frozen_result_free": False,
    "execution_authorized": False,
    "outcomes_included": False,
    "selected_identifier": None,
}

_SHA256_RE = re.compile(r"^[0-9a-f]{64}\Z")
_PDB_ACCESSION_RE = re.compile(r"^[1-9][A-Za-z0-9]{3}\Z", re.ASCII)
_WINDOWS_DRIVE_RE = re.compile(r"^[A-Za-z]:")


def validate_strict_bool(value: Any, *, field_name: str) -> bool:
    """Require a strict Python ``bool``."""
    if not isinstance(value, bool):
        raise ValueError(
            f"{field_name} must be a strict bool, got {value!r} ({type(value).__name__})."
        )
    return value


def validate_strict_int(
    value: Any,
    *,
    field_name: str,
    min_value: int | None = None,
    max_value: int | None = None,
) -> int:
    """Require a strict Python ``int`` (explicitly rejecting ``bool``)."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(
            f"{field_name} must be a strict int (not bool), got {value!r} "
            f"({type(value).__name__})."
        )
    if min_value is not None and value < min_value:
        raise ValueError(
            f"{field_name} must be >= {min_value}, got {value}."
        )
    if max_value is not None and value > max_value:
        raise ValueError(
            f"{field_name} must be <= {max_value}, got {value}."
        )
    return int(value)


def validate_finite_number(
    value: Any,
    *,
    field_name: str,
    min_value: float | None = None,
    max_value: float | None = None,
    strictly_positive: bool = False,
) -> float:
    """Require a finite ``int`` or ``float`` (explicitly rejecting ``bool``, ``NaN``, ``Inf``)."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(
            f"{field_name} must be a finite int or float (not bool), got {value!r} "
            f"({type(value).__name__})."
        )
    numeric = float(value)
    if not math.isfinite(numeric):
        raise ValueError(
            f"{field_name} must be finite (not NaN or Inf), got {value!r}."
        )
    if strictly_positive and numeric <= 0.0:
        raise ValueError(
            f"{field_name} must be strictly positive (> 0), got {value!r}."
        )
    if min_value is not None and numeric < min_value:
        raise ValueError(
            f"{field_name} must be >= {min_value}, got {value!r}."
        )
    if max_value is not None and numeric > max_value:
        raise ValueError(
            f"{field_name} must be <= {max_value}, got {value!r}."
        )
    return numeric


def validate_non_empty_str(value: Any, *, field_name: str) -> str:
    """Require a non-empty string with no leading or trailing whitespace."""
    if not isinstance(value, str) or not value or value != value.strip():
        raise ValueError(
            f"{field_name} must be a non-empty string without leading/trailing "
            f"whitespace, got {value!r}."
        )
    if "\x00" in value:
        raise ValueError(f"{field_name} must not contain NUL bytes.")
    return value


def validate_pdb_accession(value: Any, *, field_name: str = "accession") -> str:
    """Validate a 4-character PDB accession and normalize to uppercase."""
    raw = validate_non_empty_str(value, field_name=field_name)
    if _PDB_ACCESSION_RE.fullmatch(raw) is None:
        raise ValueError(
            f"{field_name} must be a 4-character PDB accession matching "
            f"[1-9][A-Za-z0-9]{{3}}, got {value!r}."
        )
    return raw.upper()


def validate_sha256(value: Any, *, field_name: str) -> str:
    """Require a 64-character lowercase hexadecimal SHA-256 digest."""
    if (
        not isinstance(value, str)
        or len(value) != 64
        or _SHA256_RE.fullmatch(value) is None
    ):
        raise ValueError(
            f"{field_name} must be a 64-character lowercase hex SHA-256 digest, "
            f"got {value!r}."
        )
    return value


def sha256_bytes(
    raw_bytes: Any,
    *,
    field_name: str = "raw_bytes",
    allow_empty: bool = False,
) -> str:
    """Recompute the lowercase 64-hex SHA-256 digest of raw ``bytes``."""
    if not isinstance(raw_bytes, bytes):
        raise ValueError(
            f"{field_name} must be raw bytes, got {type(raw_bytes).__name__}."
        )
    if not allow_empty and len(raw_bytes) == 0:
        raise ValueError(f"{field_name} must be non-empty bytes.")
    return hashlib.sha256(raw_bytes).hexdigest()


def verify_optional_expected_sha256(
    actual_sha256: str,
    expected_sha256: Any,
    *,
    field_name: str,
) -> None:
    """Verify an optional caller-supplied expected SHA-256 against the recomputed digest."""
    if expected_sha256 is None:
        return
    checked_expected = validate_sha256(expected_sha256, field_name=field_name)
    if checked_expected != actual_sha256:
        raise ValueError(
            f"{field_name} mismatch: expected {checked_expected}, "
            f"recomputed {actual_sha256} from supplied bytes."
        )


def validate_portable_relpath(
    value: Any,
    *,
    field_name: str,
    required_suffix: str | None = None,
) -> str:
    """Validate a portable POSIX-style relative path without traversal or root prefixes."""
    raw = validate_non_empty_str(value, field_name=field_name)
    if "\\" in raw:
        raise ValueError(
            f"{field_name} must use forward slashes only (no backslashes), got {value!r}."
        )
    if raw.startswith("/") or raw.startswith("~") or _WINDOWS_DRIVE_RE.match(raw):
        raise ValueError(
            f"{field_name} must be a portable relative path (not absolute or drive-prefixed), "
            f"got {value!r}."
        )
    segments = raw.split("/")
    if any(seg in ("", ".", "..") for seg in segments):
        raise ValueError(
            f"{field_name} must not contain empty, '.' or '..' path segments, got {value!r}."
        )
    if any(":" in seg for seg in segments):
        raise ValueError(
            f"{field_name} must not contain drive or scheme colons, got {value!r}."
        )
    if required_suffix is not None and not raw.lower().endswith(required_suffix.lower()):
        raise ValueError(
            f"{field_name} must end with {required_suffix!r}, got {value!r}."
        )
    return raw


def _reject_duplicate_json_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key, val in pairs:
        if not isinstance(key, str) or not key or key != key.strip():
            raise ValueError(
                f"JSON object keys must be non-empty stripped strings, got {key!r}."
            )
        if key in out:
            raise ValueError(f"Duplicate JSON object key {key!r}.")
        out[key] = val
    return out


def _reject_json_constant(token: str) -> Any:
    raise ValueError(f"Non-finite JSON numeric constant {token!r} is forbidden.")


def parse_strict_json_bytes(
    raw_bytes: Any,
    *,
    field_name: str = "json_bytes",
) -> dict[str, Any]:
    """Parse raw UTF-8 JSON bytes into a top-level dict, rejecting duplicate keys and NaN/Inf."""
    if not isinstance(raw_bytes, bytes):
        raise ValueError(
            f"{field_name} must be raw bytes, got {type(raw_bytes).__name__}."
        )
    if len(raw_bytes) == 0:
        raise ValueError(f"{field_name} must be non-empty UTF-8 JSON bytes.")
    if raw_bytes.startswith(b"\xef\xbb\xbf"):
        raise ValueError(f"{field_name} must not start with a UTF-8 BOM.")
    try:
        text = raw_bytes.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError(f"{field_name} is not valid UTF-8: {exc}.") from exc

    try:
        parsed = json.loads(
            text,
            object_pairs_hook=_reject_duplicate_json_keys,
            parse_constant=_reject_json_constant,
        )
    except ValueError as exc:
        raise ValueError(f"Invalid strict JSON in {field_name}: {exc}") from exc

    if not isinstance(parsed, dict):
        raise ValueError(
            f"{field_name} must decode to a top-level JSON object, "
            f"got {type(parsed).__name__}."
        )
    _normalize_strict_json_value(parsed, field_name=field_name)
    return parsed


def _normalize_strict_json_value(value: Any, *, field_name: str) -> Any:
    if value is None or isinstance(value, (bool, str)):
        return value
    if isinstance(value, int):
        return int(value)
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError(f"{field_name} contains non-finite float {value!r}.")
        return value
    if isinstance(value, Mapping):
        out: dict[str, Any] = {}
        for k, v in value.items():
            if not isinstance(k, str) or not k or k != k.strip():
                raise ValueError(
                    f"{field_name} mapping keys must be non-empty stripped strings, got {k!r}."
                )
            out[k] = _normalize_strict_json_value(v, field_name=f"{field_name}.{k}")
        return out
    if isinstance(value, (list, tuple)):
        return [
            _normalize_strict_json_value(item, field_name=f"{field_name}[{idx}]")
            for idx, item in enumerate(value)
        ]
    raise ValueError(
        f"{field_name} contains unsupported non-JSON value {value!r} "
        f"({type(value).__name__})."
    )


def canonical_json_bytes(record: Mapping[str, Any]) -> bytes:
    """Serialize a strict JSON mapping deterministically to canonical UTF-8 bytes."""
    if not isinstance(record, Mapping):
        raise ValueError(
            f"canonical_json_bytes requires a mapping, got {type(record).__name__}."
        )
    normalized = _normalize_strict_json_value(record, field_name="record")
    return json.dumps(
        normalized,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


def canonical_json_sha256(record: Mapping[str, Any]) -> str:
    """Return the lowercase 64-hex SHA-256 digest of :func:`canonical_json_bytes`."""
    return hashlib.sha256(canonical_json_bytes(record)).hexdigest()


_RESERVED_FALSE_STATUS_FLAGS: tuple[str, ...] = (
    "development_frozen",
    "held_out_enrolled",
    "frozen_result_free",
    "execution_authorized",
    "outcomes_included",
    "sequence_fold_dedup_verified",
)
_RESERVED_NULL_SELECTION_KEYS: tuple[str, ...] = (
    "selected_identifier",
    "selected_provider",
    "selected_model",
)
_MAX_STATUS_CLAIM_NESTING_DEPTH = 32


def _assert_no_forged_status_claims_node(
    node: Any,
    *,
    context: str,
    depth: int,
    active_ids: set[int],
) -> None:
    if depth > _MAX_STATUS_CLAIM_NESTING_DEPTH:
        raise ValueError(
            f"{context} exceeds maximum supported nesting depth "
            f"({_MAX_STATUS_CLAIM_NESTING_DEPTH})."
        )

    if node is None or isinstance(node, (bool, int, float, str, bytes, bytearray)):
        return

    node_id = id(node)
    if node_id in active_ids:
        raise ValueError(f"{context} contains a cyclic container reference.")

    if isinstance(node, Mapping):
        active_ids.add(node_id)
        try:
            for flag_key in _RESERVED_FALSE_STATUS_FLAGS:
                if flag_key in node:
                    val = node[flag_key]
                    if not isinstance(val, bool) or val is not False:
                        raise ValueError(
                            f"{context} cannot assert {flag_key}={val!r}; Stage 3 intake is a "
                            f"result-free local contract only and must have {flag_key}=False."
                        )

            if "registration_status" in node:
                reg = node["registration_status"]
                if not isinstance(reg, str) or reg != REGISTRATION_STATUS:
                    raise ValueError(
                        f"{context} cannot set registration_status={reg!r}; must be "
                        f"{REGISTRATION_STATUS!r}."
                    )

            for id_key in _RESERVED_NULL_SELECTION_KEYS:
                if id_key in node and node[id_key] is not None:
                    raise ValueError(
                        f"{context} cannot set {id_key}={node[id_key]!r}; provider/model "
                        f"selection is not performed or authorized in Stage 3 intake."
                    )

            for k, v in node.items():
                child_context = (
                    f"{context}.{k}" if isinstance(k, str) else f"{context}[{k!r}]"
                )
                _assert_no_forged_status_claims_node(
                    v,
                    context=child_context,
                    depth=depth + 1,
                    active_ids=active_ids,
                )
        finally:
            active_ids.remove(node_id)
        return

    if isinstance(node, Sequence) and not isinstance(
        node, (str, bytes, bytearray, memoryview)
    ):
        active_ids.add(node_id)
        try:
            for idx, item in enumerate(node):
                _assert_no_forged_status_claims_node(
                    item,
                    context=f"{context}[{idx}]",
                    depth=depth + 1,
                    active_ids=active_ids,
                )
        finally:
            active_ids.remove(node_id)
        return

    if isinstance(node, (set, frozenset)):
        active_ids.add(node_id)
        try:
            for idx, item in enumerate(node):
                _assert_no_forged_status_claims_node(
                    item,
                    context=f"{context}[{idx}]",
                    depth=depth + 1,
                    active_ids=active_ids,
                )
        finally:
            active_ids.remove(node_id)
        return

    raise ValueError(
        f"{context} contains unsupported container or value type "
        f"{type(node).__name__}."
    )


def assert_no_forged_status_claims(
    mapping: Mapping[str, Any],
    *,
    context: str,
) -> None:
    """Recursively reject any attempt to assert enrollment, freeze, execution, outcomes, or provider selection."""
    if not isinstance(mapping, Mapping):
        raise ValueError(f"{context} must be a mapping, got {type(mapping).__name__}.")
    _assert_no_forged_status_claims_node(
        mapping,
        context=context,
        depth=0,
        active_ids=set(),
    )


def stamp_result_free_receipt(payload: Mapping[str, Any]) -> dict[str, Any]:
    """Return a deep-copied receipt dictionary stamped with fixed result-free status invariants."""
    assert_no_forged_status_claims(payload, context="receipt_payload")
    normalized = _normalize_strict_json_value(payload, field_name="receipt_payload")
    out = copy.deepcopy(normalized)
    out.update(RESULT_FREE_RECEIPT_FIELDS)
    return out
