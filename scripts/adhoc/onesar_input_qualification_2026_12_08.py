#!/usr/bin/env python3
"""Bind the retained original 1SAR input to its historical projection, without execution."""

import sys

if __name__ == "__main__":
    sys.dont_write_bytecode = True

import argparse
import hashlib
import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import onesar_rerun  # noqa: E402
from t03_reflection_retention import audit_mtz_retention  # noqa: E402

INPUTS = (
    "data/coscientists/openscientist/"
    "retained_1sar_pr1007_R4_rfactors_attempt04/inputs/"
)
ARTIFACTS = {
    "archive": (str(onesar_rerun.ARCHIVE_REL_PATH), onesar_rerun.ARCHIVE_SHA256),
    "original": (INPUTS + "original_data.mtz", onesar_rerun.MTZ_SHA256),
    "retained_original_copy": (
        "data/coscientists/openscientist/retained_evidence_2026-09-23/data/1sar.mtz",
        onesar_rerun.MTZ_SHA256,
    ),
    "projection": (
        INPUTS + "projected_observations.mtz",
        "6edbe54b2ec7b815f30b6bd20a7264a7c978721189670e39e20d876d9b4fece7",
    ),
    "admission": (
        INPUTS + "input_admission.json",
        "ae4e00feac09a2f2aece9c9789f78cca1ce508e7bffd2f255c7bf4efb9bb06a6",
    ),
    "projected_ledger": (
        INPUTS + "input_hkl_ledger.json",
        "35543c5821665de8f65b5fbd153669556dfef766ac8b156dc001a0c5b667a51e",
    ),
}
SOURCE_PINS = {
    "scripts/audit_1sar_retained_evidence.py":
        "8ed22c08212174057c3dea1d1ece57fb525c211fc9c4507add055f39f10fb7b5",
    "scripts/t03_reflection_retention.py":
        "fdf2b3650f844d6dd602b0b695586bff2b25a5b9202748b1f1c07b79ff353d4a",
    "scripts/onesar_rerun.py":
        "d2361e6a4f8a6ab94eb6d73e82c41a9ff9be3cb185fcaadd119578aef3b5a03a",
    "ref/research/1sar_rerun_2026_11_06_preregistration.md":
        "b1e6a85c97153748cd78c087e4a1faa7156dd3af13563cca0af33ecc9aa03bc7",
}
LABELS = onesar_rerun.OBSERVATION_LABELS
SERIALIZATION = {
    "json": "Python json.dumps(sort_keys=True, separators=(',', ':'), "
            "ensure_ascii=True, allow_nan=False), ASCII bytes, no trailing newline",
    "digest": "SHA-256, lowercase hexadecimal",
    "canonical_raw_map": "Complete ledger raw_rows sorted numerically by (h,k,l); "
                         "remove row_index only; retain every other field",
    "source_order_raw_rows": "Complete ledger raw_rows in source order, including row_index",
    "partition_hkls": "Complete list of [h,k,l] triples sorted numerically by (h,k,l)",
    "word_hex": "Eight lowercase hexadecimal digits of the little-endian uint32 "
                "interpretation of each selected binary32 word; NaN payloads retained",
}


def _sha(blob: bytes) -> str:
    return hashlib.sha256(blob).hexdigest()


def _json_bytes(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True, allow_nan=False).encode("ascii")


def _equal(actual: object, expected: object, description: str) -> None:
    if _json_bytes(actual) != _json_bytes(expected):
        raise ValueError(f"{description} mismatch")


def _unique_object(pairs: list[tuple[str, object]]) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def _raw_map(ledger: dict) -> list[dict]:
    return [
        {key: value for key, value in row.items() if key != "row_index"}
        for row in sorted(ledger["raw_rows"], key=lambda row: tuple(row["hkl"]))
    ]


def _observed(layout: dict, ledger: dict) -> dict:
    rows = _raw_map(ledger)
    groups = {
        **{f"raw_{part}": [r["hkl"] for r in rows if r["partition"] == part]
           for part in ("work", "free", "unassigned")},
        **{f"eligible_{part}": [r["hkl"] for r in rows
                               if r["eligible"] and r["partition"] == part]
           for part in ("work", "free")},
        **{reason: [r["hkl"] for r in rows if r["eligibility_status"] == reason]
           for reason in ("excluded_nonfinite_f", "excluded_nonpositive_or_nonfinite_sigf")},
        "eligible_zero_f": [r["hkl"] for r in rows if r["eligible"] and r["f_obs"] == 0],
        "eligible_negative_f": [r["hkl"] for r in rows if r["eligible"] and r["f_obs"] < 0],
    }
    return {
        "mtz_sha256": ledger["mtz_sha256"],
        "layout": {
            "ncols": layout["ncols"], "nrows": layout["nrows"],
            "header_byte_offset": layout["header_byte_offset"],
            "columns": layout["columns"], "selected_bindings": layout["bindings"],
            "byte_order": "little-endian IEEE", "batches": 0, "missing_value": "VALM NAN",
        },
        "crystallographic_context": layout["context"],
        "counts": ledger["counts"],
        "observed_finite_flag_values": sorted({r["r_free_flag"] for r in rows
                                                if r["r_free_flag"] is not None}),
        "canonical_raw_map_sha256": _sha(_json_bytes(rows)),
        "source_order_raw_rows_sha256": _sha(_json_bytes(ledger["raw_rows"])),
        "partitions": {name: {"count": len(hkls), "hkl_sha256": _sha(_json_bytes(hkls))}
                       for name, hkls in groups.items()},
    }


def qualify_pair(
    original: bytes, projection: bytes, admission: bytes, projected_ledger: bytes,
    *, expected_sha256: dict[str, str],
) -> dict:
    """Pure fixed-contract join; callers supply independently retained identity pins.

    The CLI uses ARTIFACTS. Tests supply owned synthetic pins. This function does
    not read the archive/filesystem, write output, or launch tools.
    """
    blobs = {"original": original, "projection": projection,
             "admission": admission, "projected_ledger": projected_ledger}
    for name, blob in blobs.items():
        _equal(_sha(blob), expected_sha256[name], f"{name} SHA-256")
    if _sha(original) == _sha(projection):
        raise ValueError("Original and projection require distinct byte identities")
    historic = json.loads(admission, object_pairs_hook=_unique_object)
    historic_ledger = json.loads(projected_ledger, object_pairs_hook=_unique_object)
    layouts = [onesar_rerun._inspect_mtz_layout(blob, LABELS)
               for blob in (original, projection)]
    _equal([layout["ncols"] for layout in layouts], [16, 6], "original/projection column counts")
    _equal(layouts[1]["columns"], ["H", "K", "L", *LABELS], "projected columns")
    for layout in layouts:
        _equal(layout["bindings"], [
            {"label": label, "type": kind, "dataset_id": 1}
            for label, kind in zip(LABELS, ("F", "Q", "I"))
        ], "source-declared selected column bindings")
    audit = audit_mtz_retention(
        original, projection, input_labels=LABELS, output_labels=LABELS,
        flag_values={0, 1}, free_value=1,
    )
    _equal(audit["audit_status"], "preserved", "eligible observation retention")
    ledgers = [onesar_rerun.build_input_hkl_ledger(
        blob, labels=LABELS, flag_values={0, 1}, free_value=1,
    ) for blob in (original, projection)]
    _equal(_raw_map(ledgers[0]), _raw_map(ledgers[1]), "complete raw HKL/word/partition map")
    _equal(historic_ledger, ledgers[1], "complete historical projected ledger")
    _equal(historic["schema_version"], 1, "admission schema")
    _equal(historic["archive"]["archive_id"], onesar_rerun.ARCHIVE_ID, "admission archive id")
    _equal(historic["archive"]["archive_sha256"], onesar_rerun.ARCHIVE_SHA256,
           "admission archive SHA-256")
    _equal(historic["mtz"], {
        "member": onesar_rerun.MTZ_MEMBER, "sha256": _sha(original),
        "subject_ref": f"mtz:sha256:{_sha(original)}",
    }, "admission original MTZ identity")
    _equal(historic["projection"], {
        "input_sha256": _sha(original), "projected_sha256": _sha(projection),
        "input_ncols": 16, "projected_ncols": 6, "nrows": layouts[0]["nrows"],
        "projected_columns": layouts[1]["columns"], "retained_dataset_ids": ["1"],
        "crystallographic_context": layouts[0]["context"], "retention_audit": audit,
    }, "historical original-to-projection relationship")
    for key, name in (("original_data_mtz_sha256", "original"),
                      ("projected_observations_mtz_sha256", "projection"),
                      ("input_hkl_ledger_json_sha256", "projected_ledger")):
        _equal(historic["staged_files"][key], _sha(blobs[name]), f"admission {key}")
    _equal(historic["input_ledger_counts"], ledgers[1]["counts"], "historical ledger counts")
    return {
        "schema_version": 1,
        "scope": "Retained original-input binding only; no refinement, grading, or study readiness",
        "declared_encoding": {"labels": list(LABELS), "flag_values": [0, 1],
                              "work_value": 0, "free_value": 1},
        "serialization": SERIALIZATION,
        "original_observation": _observed(layouts[0], ledgers[0]),
        "projection_observation": _observed(layouts[1], ledgers[1]),
        "historical_projected_ledger": {
            "sha256": _sha(projected_ledger), "mtz_sha256": historic_ledger["mtz_sha256"],
            "complete_fresh_projected_ledger_equal": True,
        },
        "historical_admission_sha256": _sha(admission),
        "historical_admission_subject": historic["subject"],
        "complete_raw_maps_equal": True,
        "retention_audit": audit,
    }


def _read_regular(path: Path) -> bytes:
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"Expected a regular, non-symlink file: {path}")
    return path.read_bytes()


def build_receipt() -> dict:
    """Read only the committed supported artifacts; no discovery or native calls."""
    paths = {path: pin for path, pin in ARTIFACTS.values()} | SOURCE_PINS
    helper_path = Path(__file__).relative_to(REPO_ROOT).as_posix()
    paths[helper_path] = None
    before = {path: _read_regular(REPO_ROOT / path) for path in paths}
    for path, pin in paths.items():
        if pin is not None:
            _equal(_sha(before[path]), pin, f"fixed artifact/source {path}")
    blobs = {name: before[path] for name, (path, _) in ARTIFACTS.items()}
    member = onesar_rerun.read_verified_archive_member(
        REPO_ROOT / ARTIFACTS["archive"][0], onesar_rerun.MTZ_MEMBER,
        expected_archive_sha256=onesar_rerun.ARCHIVE_SHA256,
        expected_member_sha256=onesar_rerun.MTZ_SHA256,
    )
    if member != blobs["original"] or member != blobs["retained_original_copy"]:
        raise ValueError("Archive member and both retained original copies differ")
    receipt = qualify_pair(
        *(blobs[name] for name in ("original", "projection", "admission", "projected_ledger")),
        expected_sha256={name: pin for name, (_, pin) in ARTIFACTS.items()},
    )
    for path, blob in before.items():
        _equal(_sha(_read_regular(REPO_ROOT / path)), _sha(blob), f"before/after file {path}")
    receipt.update({
        "artifact_identities": {name: {"path": path, "sha256": pin, "bytes": len(blobs[name])}
                                for name, (path, pin) in ARTIFACTS.items()},
        "archive_member": {"name": onesar_rerun.MTZ_MEMBER, "sha256": _sha(member),
                           "bytes": len(member), "both_original_copies_equal": True},
        "reader_baseline_commit": "638682d7ce0ffba622a2ebf2bf8f7639fa9d2178",
        "source_snapshots": {path: {"sha256": _sha(before[path]), "bytes": len(before[path])}
                             for path in (*SOURCE_PINS, helper_path)},
        "before_after_file_hashes_equal": True,
        "source_identity_limit": "Named on-disk snapshots only; no loaded-code, dependency, "
                                 "process, or runtime attestation",
    })
    return receipt


def write_receipt(receipt: dict, output: Path) -> None:
    """Create one new result exclusively; never overwrite or remove a partial file."""
    encoded = json.dumps(receipt, indent=2, sort_keys=True, ensure_ascii=True,
                         allow_nan=False) + "\n"
    with output.open("x", encoding="ascii", newline="\n") as stream:
        stream.write(encoded)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path,
                        help="Fresh JSON file in an existing owned directory; overwrite refused")
    args = parser.parse_args()
    write_receipt(build_receipt(), args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
