#!/usr/bin/env python3
"""Inspect only the fixed 1SAR reporting-pilot inputs and installed source bytes.

This is not a PHENIX parameter parser or a restraint-assignment calculation.
No vendor module, dispatcher, provider or structural program is imported or run.
The receipt reuses the exact previously admitted MTZ qualification and records
raw GeoStd atom-name coverage; neither observation proves runtime application.
"""

from __future__ import annotations

import argparse
from decimal import Decimal, InvalidOperation
import hashlib
import io
import json
import math
from pathlib import Path
import stat
import sys
import zipfile


REPO_ROOT = Path(__file__).resolve().parents[2]
ARCHIVE = Path(
    "data/coscientists/openscientist/"
    "cdba2c07-daff-4f60-ae96-12452b3a5fbb_artifacts.zip"
)
ARCHIVE_SHA256 = "9fc5352284b7ffa7763c633a3eb4d3d0db96b8c25a1be9bcea361722d2c53054"
INPUTS = {
    "starting_model": {
        "member": "data/1sar.pdb", "bytes": 118588,
        "sha256": "6b34c5d0dec6647df20eae9021ff7d511d6dedc03b4349c0b634d8e5b1f869e4",
    },
    "original_data": {
        "member": "data/1sar.mtz", "bytes": 469312,
        "sha256": "f36d5fe685a3e524e8809d17d19ce12073acdf339eba2cfd3b0347a818850ab2",
    },
}
QUALIFICATION = Path(
    "ref/research/data/1sar_input_qualification_2026-12-08/qualification.json"
)
QUALIFICATION_SHA256 = "ad88fbae84d0a07288b64d98c8721a2d53ed7a3918adc290f1bd59127ee1dab2"
SITE_PACKAGES = Path("lib/python3.9/site-packages")
SOURCE_ANCHORS = {
    "phenix/refinement/__init__.params":
        "d13f3e21da067657cdd5440926212729656afcda8abf70dce96cbe2e2a05a95b",
    "phenix/programs/phenix_refine.py":
        "b2d0eccacdb393929fe5706225307e28c253f7bfe69e6adbc3861e77b91a69fa",
    "phenix/refinement/driver.py":
        "10782c18028f56bff8e1faee0085599ec7c5c7497953a2ca3e971453b72f4510",
    "phenix/command_line/phenix_refine.py":
        "b76e16af89dfa745c01f1b5000d7a7fc2b2369bbc3a26e2f0f706b3584c0120c",
    "mmtbx/refinement/weights.py":
        "76de3f19482b233ac58bec449959eb608c3954955eb271b5d143700e0d1a5089",
    "mmtbx/monomer_library/server.py":
        "ee7c6d95d5d8ebf7fa055274935424914b53f18d92843045dd7a13ac0d029aaa",
    "iotbx/data_manager/miller_array.py":
        "7c240926ec5f504bcdf5de0dc4c0c9317ba67d954769359f1a73ef9b38dbde39",
    "iotbx/extract_xtal_data.py":
        "ae19ae6c380fcf4a080897a6820aac9e2b8a49eeabac973c5126b7d793980d5c",
}
EXPECTED_RESIDUES = frozenset(
    "ALA ARG ASN ASP CYS GLN GLU GLY HIS ILE LEU PHE PRO SER SO4 THR TYR VAL".split()
)
REQUESTED_PARAMETERS = [
    "miller_array.labels.name=F-obs,SIGF-obs",
    "miller_array.labels.name=R-free-flags",
    "data_manager.fmodel.xray_data.r_free_flags.generate=False",
    "data_manager.fmodel.xray_data.r_free_flags.test_flag_value=1",
    "output.prefix=reporting_pilot",
    "refinement.refine.strategy=individual_sites",
    "refinement.main.number_of_macro_cycles=1",
    "refinement.main.ordered_solvent=False",
    "refinement.main.nqh_flips=False",
    "refinement.target_weights.optimize_xyz_weight=False",
    "refinement.target_weights.optimize_adp_weight=False",
]


class QualificationError(ValueError):
    """A required static identity or inventory could not be established."""


def _sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _identity(raw: bytes) -> dict:
    return {"sha256": _sha(raw), "bytes": len(raw)}


def _read_file(path: Path, root: Path) -> tuple[bytes, dict]:
    try:
        resolved = path.resolve(strict=True)
        resolved.relative_to(root)
        before = resolved.stat()
        if not stat.S_ISREG(before.st_mode):
            raise QualificationError(f"Not a regular source file: {path.name}")
        raw = resolved.read_bytes()
        after = resolved.stat()
    except (OSError, ValueError) as exc:
        raise QualificationError(f"Source unavailable or outside its root: {path.name}") from exc
    observed_before = (before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns)
    observed_after = (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns)
    if observed_before != observed_after or len(raw) != before.st_size:
        raise QualificationError(f"Source changed while reading: {path.name}")
    return raw, {"path": path.relative_to(root).as_posix(),
                 "resolved_path": resolved.relative_to(root).as_posix(), **_identity(raw)}


def _json_object(pairs: list[tuple[str, object]]) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise QualificationError(f"Duplicate JSON field: {key}")
        result[key] = value
    return result


def _prior_qualification(raw: bytes) -> dict:
    if _sha(raw) != QUALIFICATION_SHA256:
        raise QualificationError("Prior input qualification hash mismatch")
    try:
        data = json.loads(raw, object_pairs_hook=_json_object)
        artifacts = data["artifact_identities"]
        if data["schema_version"] != 1:
            raise QualificationError("Unsupported prior input qualification")
        for role in ("original", "retained_original_copy"):
            if artifacts[role]["sha256"] != INPUTS["original_data"]["sha256"]:
                raise QualificationError(f"Prior original-data role mismatch: {role}")
            if artifacts[role]["bytes"] != INPUTS["original_data"]["bytes"]:
                raise QualificationError(f"Prior original-data size mismatch: {role}")
        if artifacts["archive"]["sha256"] != ARCHIVE_SHA256:
            raise QualificationError("Prior archive role mismatch")
        observation = data["original_observation"]
        if observation["mtz_sha256"] != INPUTS["original_data"]["sha256"]:
            raise QualificationError("Prior MTZ observation identity mismatch")
        if data["complete_raw_maps_equal"] is not True:
            raise QualificationError("Prior original raw-map equality is unavailable")
        if data["historical_projected_ledger"]["complete_fresh_projected_ledger_equal"] is not True:
            raise QualificationError("Prior projected-ledger equality is unavailable")
        for name in ("counts", "layout", "crystallographic_context", "observed_finite_flag_values", "partitions",
                     "canonical_raw_map_sha256", "source_order_raw_rows_sha256"):
            if name not in observation:
                raise QualificationError(f"Prior observation field missing: {name}")
    except (KeyError, TypeError, json.JSONDecodeError) as exc:
        raise QualificationError("Malformed prior input qualification") from exc
    return {
        "path": QUALIFICATION.as_posix(), **_identity(raw),
        "reuse": "exact_retained_receipt_not_a_new_MTZ_audit",
        "work_flag_value": 0, "free_flag_value": 1,
        "original_observation": observation,
        "complete_raw_maps_equal": True,
        "complete_fresh_projected_ledger_equal": True,
    }


def _members(raw: bytes) -> dict[str, bytes]:
    if _sha(raw) != ARCHIVE_SHA256:
        raise QualificationError("Archive hash mismatch")
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            entries = archive.infolist()
            names = [entry.filename for entry in entries]
            if len(names) != len(set(names)):
                raise QualificationError("Duplicate archive member")
            result = {}
            for role, pin in INPUTS.items():
                entry = archive.getinfo(pin["member"])
                mode = stat.S_IFMT(entry.external_attr >> 16)
                if mode not in (0, stat.S_IFREG) or entry.flag_bits & 1:
                    raise QualificationError(f"Nonregular or encrypted input: {role}")
                payload = archive.read(entry)
                if _identity(payload) != {"sha256": pin["sha256"], "bytes": pin["bytes"]}:
                    raise QualificationError(f"Archive input identity mismatch: {role}")
                result[role] = payload
            return result
    except (KeyError, OSError, zipfile.BadZipFile, RuntimeError) as exc:
        raise QualificationError("Required archive member unavailable") from exc


def _atoms(raw: bytes) -> list[dict]:
    """Inventory exact fixed-width input records, without selecting native atoms."""
    try:
        lines = raw.decode("ascii").splitlines()
    except UnicodeDecodeError as exc:
        raise QualificationError("START PDB is not ASCII") from exc
    model = "implicit"
    atoms = []
    seen = set()
    for line_number, line in enumerate(lines, 1):
        if line.startswith("MODEL "):
            model = line[10:14]
        if not line.startswith(("ATOM  ", "HETATM")):
            continue
        if len(line) < 78:
            raise QualificationError("Short START coordinate record")
        key = [model, line[21:22], line[22:26], line[26:27],
               line[17:20], line[12:16], line[16:17], line[72:76]]
        if tuple(key) in seen:
            raise QualificationError("Duplicate START atom key")
        seen.add(tuple(key))
        try:
            occupancy = float(line[54:60])
            xyz = [float(line[start:start + 8]) for start in (30, 38, 46)]
        except ValueError as exc:
            raise QualificationError("Malformed START coordinate or occupancy") from exc
        if not all(math.isfinite(value) for value in [occupancy, *xyz]):
            raise QualificationError("Nonfinite START coordinate or occupancy")
        atoms.append({"ordinal": len(atoms) + 1, "line": line_number,
                      "key": key, "record_type": line[:6].strip(),
                      "atom_name": line[12:16].strip(), "residue_name": line[17:20],
                      "element": line[76:78].strip(), "occupancy": occupancy,
                      "occupancy_raw": line[54:60], "coordinates": xyz})
    if not atoms:
        raise QualificationError("START has no coordinate atoms")
    if {atom["residue_name"] for atom in atoms} != EXPECTED_RESIDUES:
        raise QualificationError("Unexpected START residue inventory")
    return atoms


def _model_data_context(model_raw: bytes, prior: dict) -> dict:
    """Join the fixed 1SAR CRYST1 and pinned MTZ context without tolerance.

    Decimal representation differences are allowed only through exact numeric
    equality. The space-group comparison is the explicit observed P 21 21 21
    to P212121/19 correspondence, not a general setting/operator equivalence.
    """
    records = [(index, line) for index, line in enumerate(model_raw.decode("ascii").splitlines(), 1)
               if line[:6] == "CRYST1"]
    if len(records) != 1:
        raise QualificationError("START requires exactly one CRYST1 context")
    line_number, line = records[0]
    if len(line) < 65:
        raise QualificationError("START CRYST1 context is incomplete")
    cell_fields = [line[start:stop] for start, stop in
                   ((6, 15), (15, 24), (24, 33), (33, 40), (40, 47), (47, 54))]
    symbol_field = line[55:66]
    try:
        context = prior["original_observation"]["crystallographic_context"]
        mtz_cell = context["cell_a_b_c_alpha_beta_gamma"]
        symmetry = context["symmetry"]
        if (not isinstance(context, dict) or not isinstance(mtz_cell, list)
                or len(mtz_cell) != 6 or not all(isinstance(value, str) for value in mtz_cell)
                or not isinstance(symmetry, dict)):
            raise QualificationError("Pinned MTZ crystallographic context is malformed")
        pdb_values = [Decimal(value.strip(" ")) for value in cell_fields]
        mtz_values = [Decimal(value) for value in mtz_cell]
    except (KeyError, TypeError, InvalidOperation) as exc:
        raise QualificationError("Model/data crystallographic context is unavailable or malformed") from exc
    if not all(value.is_finite() for value in [*pdb_values, *mtz_values]):
        raise QualificationError("Model/data crystallographic cell is nonfinite")
    if pdb_values != mtz_values:
        raise QualificationError("Model/data crystallographic cell mismatch")
    if (symbol_field.strip(" ") != "P 21 21 21"
            or symmetry.get("space_group_symbol") != "P212121"
            or type(symmetry.get("space_group_number")) is not int
            or symmetry["space_group_number"] != 19):
        raise QualificationError("Model/data fixed space-group correspondence mismatch")
    return {
        "status": "exact_fixed_input_context_match",
        "matched": True,
        "model_input": dict(INPUTS["starting_model"]),
        "data_input": dict(INPUTS["original_data"]),
        "prior_qualification": {name: prior[name] for name in ("path", "sha256", "bytes")},
        "pdb_cryst1": {"line_number": line_number, "raw_line": line,
                       "cell_fields_raw": cell_fields, "space_group_field_raw": symbol_field,
                       "cell_decimal_values": [str(value) for value in pdb_values]},
        "mtz_crystallographic_context": context,
        "cell_comparison": "exact_Decimal_numeric_equality_no_tolerance",
        "cell_values_equal": [left == right for left, right in zip(pdb_values, mtz_values, strict=True)],
        "symbol_correspondence": {"pdb": "P 21 21 21", "mtz": "P212121", "number": 19},
        "general_setting_or_operator_equivalence_evaluated": False,
    }


def _library_atoms(raw: bytes, residue: str) -> dict[str, str]:
    # Official Gemmi CIF API: find_values returns a Column; str(i) unquotes.
    # https://gemmi.readthedocs.io/en/latest/cif.html
    try:
        from gemmi import cif
        document = cif.read_string(raw.decode("ascii"))
        block = document.find_block(f"comp_{residue}")
        if block is None:
            raise QualificationError(f"GeoStd component missing: {residue}")
        names = block.find_values("_chem_comp_atom.atom_id")
        elements = block.find_values("_chem_comp_atom.type_symbol")
        if len(names) == 0 or len(names) != len(elements):
            raise QualificationError(f"GeoStd atom loop incomplete: {residue}")
        result = {names.str(index): elements.str(index) for index in range(len(names))}
        if len(result) != len(names):
            raise QualificationError(f"GeoStd atom names are ambiguous: {residue}")
        return result
    except (UnicodeDecodeError, RuntimeError, ImportError) as exc:
        raise QualificationError(f"GeoStd parsing unavailable: {residue}") from exc


def qualify(phenix_prefix: Path, repo_root: Path = REPO_ROOT) -> dict:
    """Return a static receipt; no native launch or readiness promotion occurs."""
    helper_path = Path(__file__).resolve()
    helper_identity = _identity(helper_path.read_bytes())
    try:
        prefix = phenix_prefix.resolve(strict=True)
        repo = repo_root.resolve(strict=True)
    except OSError as exc:
        raise QualificationError("Input root is unavailable") from exc
    if not prefix.is_dir() or not repo.is_dir():
        raise QualificationError("Input root must be a directory")
    watched: list[tuple[Path, Path, dict]] = []

    def read(path: Path, root: Path, expected: str | None = None) -> tuple[bytes, dict]:
        raw, identity = _read_file(path, root)
        if expected is not None and identity["sha256"] != expected:
            raise QualificationError(f"Pinned source hash mismatch: {identity['path']}")
        watched.append((path, root, identity))
        return raw, identity

    archive_bytes, archive_identity = read(repo / ARCHIVE, repo, ARCHIVE_SHA256)
    inputs = _members(archive_bytes)
    qualification_bytes, qualification_identity = read(
        repo / QUALIFICATION, repo, QUALIFICATION_SHA256
    )
    qualification = _prior_qualification(qualification_bytes)
    atoms = _atoms(inputs["starting_model"])
    model_data_context = _model_data_context(inputs["starting_model"], qualification)
    sources = {}
    for relative, digest in SOURCE_ANCHORS.items():
        _, identity = read(prefix / SITE_PACKAGES / relative, prefix, digest)
        sources[relative] = {**identity, "admission": "exact_pinned_source"}

    chemistry = []
    for residue in sorted(EXPECTED_RESIDUES):
        relative = SITE_PACKAGES / "chem_data/geostd" / residue[0].lower() / f"data_{residue}.cif"
        raw, identity = read(prefix / relative, prefix)
        library = _library_atoms(raw, residue)
        present = sorted({atom["atom_name"] for atom in atoms if atom["residue_name"] == residue})
        missing = sorted(set(present) - set(library))
        if residue == "SO4" and missing:
            raise QualificationError("SO4 input atom names are absent from GeoStd")
        chemistry.append({
            "residue_name": residue, "source": identity,
            "input_atom_names": present, "library_atom_names": sorted(library),
            "input_names_absent_from_component": missing,
            "coverage": "raw_component_atom_names_only",
            "terminal_modifications_and_links_applied": None,
            "runtime_restraint_assignment": "unavailable_not_executed",
        })

    for path, root, before in watched:
        _, after = _read_file(path, root)
        if after != before:
            raise QualificationError(f"Observed source changed during qualification: {before['path']}")
    if _identity(helper_path.read_bytes()) != helper_identity:
        raise QualificationError("Qualification helper changed during inspection")

    return {
        "schema_version": 1, "kind": "phenix_reporting_static_qualification",
        "subject": "1SAR", "stage": "archived_START",
        "archive": archive_identity, "inputs": INPUTS,
        "prior_qualification_file": qualification_identity,
        "prior_qualification": qualification,
        "model_data_context": model_data_context,
        "source_root": "PHENIX_PREFIX", "installed_source": sources,
        "helper": {"path": "scripts/adhoc/qualify_phenix_reporting_pilot_2026_12_08.py", **helper_identity},
        "atom_key_fields": ["model", "chain", "residue_number_raw", "insertion_code",
                            "residue_name", "atom_name_raw", "altloc", "segid_raw"],
        "atoms": atoms,
        "inventory": {
            "coordinate_records": len(atoms),
            "residue_names": sorted(EXPECTED_RESIDUES),
            "hydrogen_deuterium_keys": [a["key"] for a in atoms if a["element"] in ("H", "D")],
            "missing_element_keys": [a["key"] for a in atoms if not a["element"]],
            "nonblank_altloc_keys": [a["key"] for a in atoms if a["key"][6] != " "],
            "water_keys": [a["key"] for a in atoms if a["residue_name"] in ("HOH", "WAT", "DOD")],
        },
        "chemistry": chemistry,
        "requested_parameters": REQUESTED_PARAMETERS,
        "requested_parameter_status": "source_inspected_not_parsed_by_PHENIX",
        "vendor_initial_effective_export": "planned_pre_run_eff_not_final_runtime_attestation",
        "vendor_def_file": "subsequent_refinement_parameters_not_current_effective_settings",
        "operational_timeout_seconds": 1800, "expected_runtime_seconds": None,
        "measured_build": None, "native_execution_performed": False,
        "native_launch_allowed": False,
        "remaining": ["isolated_measured_build", "reviewed_collector_and_parameter_admission",
                      "result_free_registration_commit"],
        "before_after_identities_equal": True,
        "selected_identifier": None, "development_frozen": False,
        "held_out_enrolled": False, "frozen_result_free": False,
        "execution_authorized": False, "outcomes_included": False,
        "actual_outcomes": [], "pass_criterion_bindings": [],
        "refmac_followup": "held",
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--phenix-prefix", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        output = args.output.absolute()
        if output.exists() or output.is_symlink():
            raise QualificationError("Output already exists")
        if output.parent.resolve(strict=True) != output.parent:
            raise QualificationError("Output parent must be an existing physical directory")
        report = qualify(args.phenix_prefix)
        with output.open("x", encoding="utf-8") as stream:
            json.dump(report, stream, indent=2, sort_keys=True, allow_nan=False)
            stream.write("\n")
    except (OSError, QualificationError) as exc:
        print(f"qualification refused: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
