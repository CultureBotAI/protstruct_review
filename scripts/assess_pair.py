#!/usr/bin/env python3
"""Read-only, informational comparison of a declared pair of local PDB files.

Public API: assess_pair(manifest, base_dir=...) and assess_manifest(path).
The CLI writes only a fresh output directory, retaining failures there. This
JSON interface is separate from EvaluationRun / QualityDataSheet authoring.
See ref/first_use.md for the deliberately narrow input and measurement boundary.
"""
from __future__ import annotations

import argparse
import copy
import datetime as dt
import hashlib
import json
import math
from pathlib import Path
import re
import sys
from typing import Any

import numpy as np

from assess_refinement import (
    STANDARD_AMINO_ACIDS,
    compare_pdb_pair,
    summarize_pdb_inventory,
)
from audit_1sar_retained_evidence import pdb_atoms

REPO_ROOT = Path(__file__).resolve().parent.parent
SELECTION = "all_supported_heavy_atoms"
VERSION = "1"


def _fields(value: Any, required: set[str], optional: set[str], label: str) -> dict:
    if not isinstance(value, dict) or required - value.keys() or value.keys() - required - optional:
        raise ValueError(f"{label}: expected fields {sorted(required)}; optional {sorted(optional)}")
    return value


def _text(value: Any, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label}: expected a nonempty string")
    return value


def _rows(value: Any, label: str) -> list:
    if not isinstance(value, list):
        raise ValueError(f"{label}: expected a list")
    return value


def _strict_object(pairs: list[tuple[str, Any]]) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def _bad_constant(value: str) -> None:
    raise ValueError(f"nonfinite JSON constant {value!r}")


def load_manifest_bytes(raw: bytes) -> dict:
    """Decode strict UTF-8 JSON, rejecting duplicate keys and nonfinite constants."""
    result = json.loads(raw.decode("utf-8"), object_pairs_hook=_strict_object,
                        parse_constant=_bad_constant)
    if not isinstance(result, dict):
        raise ValueError("manifest must be a JSON object")
    return result


def _sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _json(value: Any) -> str:
    return json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n"


def _read_bound_file(row: Any, base_dir: Path, label: str, *, kind: str | None) -> tuple[dict, bytes]:
    optional = {"description"} if kind == "pdb" else set()
    required = {"path", "sha256", "subject_ref"} | (set() if kind == "pdb" else {"description"})
    row = _fields(row, required, optional, label)
    path = Path(_text(row["path"], f"{label}.path"))
    digest = _text(row["sha256"], f"{label}.sha256")
    if re.fullmatch(r"[0-9a-f]{64}", digest) is None:
        raise ValueError(f"{label}: sha256 must be 64 lowercase hexadecimal characters")
    subject = _text(row["subject_ref"], f"{label}.subject_ref")
    if kind and subject != f"{kind}:sha256:{digest}":
        raise ValueError(f"{label}: subject_ref must bind the declared {kind} sha256")
    if "description" in row:
        _text(row["description"], f"{label}.description")
    raw = (path if path.is_absolute() else base_dir / path).read_bytes()
    if _sha(raw) != digest:
        raise ValueError(f"{label}: file bytes differ from declared sha256: {row['path']}")
    return {**copy.deepcopy(row), "size_bytes": len(raw)}, raw


def _parse_supported(raw: bytes, label: str) -> tuple[str, list[dict]]:
    text = raw.decode("ascii")
    for line in text.splitlines():
        record = line[:6].strip()
        if record in {"MODEL", "ENDMDL"}:
            raise ValueError(f"{label}: explicit or multiple MODEL records are unsupported")
        if record not in {"ATOM", "HETATM"}:
            continue
        if not line.startswith(("ATOM  ", "HETATM")) or len(line) < 78 or line[16:17] != " ":
            raise ValueError(f"{label}: complete fixed columns and blank altloc are required")
        if re.fullmatch(r"[A-Z]{1,2}", line[76:78].strip()) is None:
            raise ValueError(f"{label}: an explicit uppercase element is required")
        if not line[12:16].strip() or not line[17:20].strip():
            raise ValueError(f"{label}: atom and residue names are required")
        int(line[22:26])
        values = [float(line[a:b]) for a, b in ((30, 38), (38, 46), (46, 54), (54, 60), (60, 66))]
        if not all(math.isfinite(value) for value in values):
            raise ValueError(f"{label}: nonfinite coordinate, occupancy or B factor")
    atoms = pdb_atoms(text)
    keys = [_key(atom) for atom in atoms]
    if len(set(keys)) != len(keys):
        raise ValueError(f"{label}: atom identities collide after integer residue-number normalization")
    return text, atoms


def _key(atom: dict) -> tuple:
    chain, number, insertion, residue, name = atom["key"]
    return chain, int(number), insertion, residue, name


def _noncollinear(atoms: dict, keys: list[tuple]) -> bool:
    if len(keys) < 3:
        return False
    origin = atoms[keys[0]]["xyz"]
    vectors = [[x - y for x, y in zip(atoms[key]["xyz"], origin)] for key in keys[1:]]
    axis = next((v for v in vectors if any(v)), None)
    return axis is not None and any(
        any(axis[i] * v[j] != axis[j] * v[i] for i, j in ((0, 1), (0, 2), (1, 2)))
        for v in vectors
    )


def assess_pair(manifest: dict, *, base_dir: Path) -> dict:
    """Verify declared bytes and compare their supported selections without writes.

    Supplied evidence is hash-checked context; claims are preserved as unverified
    text. Neither supplies any independently measured metric or quality verdict.
    """
    manifest = _fields(manifest, {"schema_version", "assessment_id", "selection", "start", "final"},
                       {"datasets", "supplied_evidence", "reported_claims"}, "manifest")
    if manifest["schema_version"] != VERSION or manifest["selection"] != SELECTION:
        raise ValueError(f"manifest requires schema_version={VERSION!r} and selection={SELECTION!r}")
    _text(manifest["assessment_id"], "assessment_id")
    _json(manifest)  # Public dict callers must also supply finite JSON-compatible data.
    inputs, texts, atom_maps = {}, {}, {}
    for role in ("start", "final"):
        inputs[role], raw = _read_bound_file(manifest[role], Path(base_dir), role, kind="pdb")
        texts[role], atoms = _parse_supported(raw, role)
        atom_maps[role] = {_key(atom): atom for atom in atoms}
    datasets = [_read_bound_file(row, Path(base_dir), f"datasets[{i}]", kind="data")[0]
                for i, row in enumerate(_rows(manifest.get("datasets", []), "datasets"))]
    subjects = {row["subject_ref"] for row in [*inputs.values(), *datasets]}
    evidence = []
    for i, row in enumerate(_rows(manifest.get("supplied_evidence", []), "supplied_evidence")):
        retained, _ = _read_bound_file(row, Path(base_dir), f"supplied_evidence[{i}]", kind=None)
        if retained["subject_ref"] not in subjects:
            raise ValueError("supplied_evidence subject_ref does not identify a declared input or dataset")
        evidence.append(retained)
    evidence_by_path = {row["path"]: row for row in evidence}
    if len(evidence_by_path) != len(evidence):
        raise ValueError("supplied_evidence paths must be unique")
    claims = copy.deepcopy(_rows(manifest.get("reported_claims", []), "reported_claims"))
    for claim in claims:
        _fields(claim, {"subject_ref", "text", "evidence_refs"}, set(), "reported_claim")
        _text(claim["text"], "reported_claim.text")
        if _text(claim["subject_ref"], "reported_claim.subject_ref") not in subjects:
            raise ValueError("reported_claim subject_ref does not identify a declared input or dataset")
        for ref in _rows(claim["evidence_refs"], "reported_claim.evidence_refs"):
            if (_text(ref, "reported_claim evidence ref") not in evidence_by_path
                    or evidence_by_path[ref]["subject_ref"] != claim["subject_ref"]):
                raise ValueError("reported_claim evidence reference has missing or conflicting subject context")
    start, final = atom_maps["start"], atom_maps["final"]
    matched = sorted(start.keys() & final.keys())
    for key in matched:
        if start[key]["element"] != final[key]["element"]:
            raise ValueError(f"matched atom changes element; unsupported identity comparison: {key!r}")
    comparison = compare_pdb_pair(texts["start"], texts["final"])
    ca_keys = [key for key in matched if key[3] in STANDARD_AMINO_ACIDS and key[4] == "CA"]
    alignment_available = _noncollinear(start, ca_keys) and _noncollinear(final, ca_keys)
    ca = comparison["shared_ca_atoms"]
    ca["alignment_status"] = "available" if alignment_available else "unavailable_insufficient_noncollinear_ca"
    if not alignment_available:
        ca["kabsch_superposed_ca_rmsd_angstrom"] = None
    for chain, row in ca["by_chain"].items():
        keys = [key for key in ca_keys if key[0] == chain]
        available = _noncollinear(start, keys) and _noncollinear(final, keys)
        row["alignment_status"] = "available" if available else "unavailable_insufficient_noncollinear_ca"
        if not available:
            row["kabsch_superposed_ca_rmsd_angstrom"] = None
    return {
        "schema_version": VERSION,
        "assessment_id": manifest["assessment_id"],
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "assessment_verdict_status": "informational",
        "pass_criterion_bindings": [],
        "manifest": copy.deepcopy(manifest),
        "inputs": inputs,
        "datasets": datasets,
        "method": {
            "implementation": "scripts/assess_refinement.py::compare_pdb_pair",
            "numpy_version": np.__version__,
            "source_sha256": {name: _sha((REPO_ROOT / "scripts" / name).read_bytes()) for name in (
                "assess_pair.py", "assess_refinement.py", "audit_1sar_retained_evidence.py")},
            "selection": SELECTION,
            "atom_key_fields": ["chain_id", "integer_residue_number", "insertion_code", "residue_name", "atom_name"],
            "coordinate_frame": "Unsuperposed distances use the supplied Cartesian frames; no symmetry or periodic imaging.",
            "alignment": "Right-handed least-squares Kabsch fit over every matched standard-amino-acid CA, globally and per chain; no sequence mapping or outlier rejection.",
            "limitations": "Heavy atoms exclude explicit H/D. No occupancy weighting, bond/angle validation, biological assembly inference, experimental fit, or accuracy/improvement criterion.",
        },
        "selection_identity": {
            "start_keys": [list(k) for k in sorted(start)],
            "final_keys": [list(k) for k in sorted(final)],
            "matched_keys": [list(k) for k in matched],
            "removed_keys": [list(k) for k in sorted(start.keys() - final.keys())],
            "added_keys": [list(k) for k in sorted(final.keys() - start.keys())],
            "matched_ca_keys": [list(k) for k in ca_keys],
        },
        "observations": {
            "start_inventory": summarize_pdb_inventory(texts["start"]),
            "final_inventory": summarize_pdb_inventory(texts["final"]),
            "change_relative_to_input": comparison,
        },
        "coverage": {
            "coordinate_displacement": "available" if matched else "unavailable_no_matching_atom_keys",
            "ca_superposition": ca["alignment_status"],
            "inventory": "available",
            "experimental_fit": "unavailable_not_measured" if datasets else "unavailable_no_experimental_data",
            "geometry_validation": "unavailable_not_measured",
            "independent_cross_tool_agreement": "unavailable_no_second_implementation",
            "quality_or_improvement_verdict": "unavailable_no_criterion_evaluated",
        },
        "supplied_context": {
            "status": "unaudited_context_only",
            "evidence": evidence,
            "reported_claims": claims,
            "interpretation": "File hashes verify bytes only. Evidence contents and reported claims are not validated or promoted to observations.",
        },
    }


def assess_manifest(manifest_path: Path) -> dict:
    """Read one manifest snapshot and return an informational report; write nothing."""
    path = Path(manifest_path)
    raw = path.read_bytes()
    report = assess_pair(load_manifest_bytes(raw), base_dir=path.resolve().parent)
    report["manifest_sha256"] = _sha(raw)
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--output-dir", required=True, type=Path, help="New directory; existing paths are refused.")
    args = parser.parse_args(argv)
    try:
        args.output_dir.mkdir(parents=True, exist_ok=False)
    except OSError as exc:
        print(f"assess_pair refused output: {exc}", file=sys.stderr)
        return 2
    try:
        raw = args.manifest.read_bytes()
        (args.output_dir / "manifest.input.json").write_bytes(raw)
        report = assess_pair(load_manifest_bytes(raw), base_dir=args.manifest.resolve().parent)
        report["manifest_sha256"] = _sha(raw)
        (args.output_dir / "assessment.json").write_text(_json(report), encoding="utf-8")
    except (OSError, ValueError, TypeError, UnicodeError, np.linalg.LinAlgError) as exc:
        failure = {"status": "refused", "manifest_path": str(args.manifest),
                   "error_type": type(exc).__name__, "reason": str(exc)}
        (args.output_dir / "failure.json").write_text(_json(failure), encoding="utf-8")
        print(f"assess_pair refused: {exc}", file=sys.stderr)
        return 2
    print(args.output_dir / "assessment.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
