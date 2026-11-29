#!/usr/bin/env python3
"""Result-free Stage 3 active-site parent-model atom inventory foundation (U11 / D5a).

Scope of this module (Task 1946 / Task 1961 / Task 1966 parent-inventory foundation):
- Consumes hash-pinned parent-model bytes through a bounded, strict PDB input path
  (using locked ``gemmi`` with ``merge_chain_parts=False`` cross-checked line-by-line
  against raw PDB ``ATOM  `` / ``HETATM`` coordinate cards) and derives a deterministic
  full asymmetric-unit atom inventory.
- Explicitly rejects ``mmCIF`` and all other non-PDB formats in this foundation path
  rather than silently guessing or claiming completeness over unsupported formats.
- Preserves exact 7-tuple atom identities
  ``(model_num, chain_id, resseq, icode, resname, atom_name, altloc)``, canonical
  element symbols, ``is_hydrogen`` / ``is_metal`` element flags, Cartesian coordinates,
  occupancy, isotropic B-factor, and raw PDB record-category facts
  (``record_type``, ``is_water``, ``pdb_record_category``).
- Separates raw PDB record markers (``ATOM`` vs ``HETATM``) from biological
  polymer/ligand classification: modified polymer residues such as ``MSE`` are often
  encoded as ``HETATM`` in PDB files, so ``ATOM``/``HETATM`` record markers are a
  syntactic record-category proxy only (``record_category_scope =
  "raw_pdb_record_marker_proxy_only"``). Biological polymer/ligand classification is
  explicitly left unassessed (``biological_classification_status = "unassessed"``,
  ``biological_polymer_membership = None``, ``biological_coverage_verified = False``,
  ``prefreeze_ready = False``) until a separately reviewed, pinned classification and
  selection contract is applied in Task 1578 follow-up.
- Enforces raw PDB ``MODEL`` / ``chain_id`` / ``TER`` lineage segmentation without
  treating ``HETATM`` inside an unterminated polymer chain (e.g. ``ALA -> HETATM MSE ->
  ALA -> TER``) as a chain termination boundary; a ``TER`` card terminates the polymer
  ``ATOM`` segment on that chain within the model while permitting contiguous post-``TER``
  ``HETATM`` continuations.
- Preserves all supported altlocs, all modeled metal sites, and all non-water
  ``HETATM`` records without first-match-by-resname lookup or silent chain-part merging.
- Supports explicit ``source_attested_unverified`` records when parent bytes are not
  parsed, preserving ``inventory_completeness_status = "source_attested_unassessed"``
  and prohibiting a byte-verified completeness claim from a caller-supplied list alone.
- Supports exact 1-to-1 replay verification of any caller-supplied atom inventory
  against the byte-derived parent PDB inventory (detecting whole-ligand deletion,
  whole-metal-site deletion, single-atom omission, extra atoms, or attribute mutation
  even when the supplied record's internal hash was recomputed).
- Keeps all result-free Stage 3 receipt invariants fixed:
  ``registration_status = "selected_decisions_recorded"``,
  ``held_out_enrolled = False``,
  ``frozen_result_free = False``,
  ``execution_authorized = False``,
  ``outcomes_included = False``,
  ``selected_identifier = None``.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
import copy
from fractions import Fraction
import math
from pathlib import Path
import re
import struct
import sys
from typing import Any

import gemmi

_SCRIPTS_DIR = Path(__file__).resolve().parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from checkmymetal_local import (  # noqa: E402
    CANONICAL as CHECKMYMETAL_CANONICAL,
    INNER_SPHERE_CUTOFF as CHECKMYMETAL_INNER_SPHERE_CUTOFF,
)
from phenix_stage3_contracts import (  # noqa: E402
    assert_no_forged_status_claims,
    canonical_json_bytes,
    canonical_json_sha256,
    parse_strict_json_bytes,
    sha256_bytes,
    stamp_result_free_receipt,
    validate_finite_number,
    validate_non_empty_str,
    validate_sha256,
    validate_strict_bool,
    validate_strict_int,
)

PARENT_ATOM_INVENTORY_SCHEMA = "phenix_stage3_parent_atom_inventory_v1"

SUPPORTED_PARENT_MODEL_FORMATS: tuple[str, ...] = ("pdb",)
UNSUPPORTED_KNOWN_MODEL_FORMATS: tuple[str, ...] = (
    "mmcif",
    "cif",
    "mmjson",
    "pdbml",
    "Xml",
    "mtz",
)

INVENTORY_SOURCE_MODE_VERIFIED_PDB = "parent_pdb_bytes_verified"
INVENTORY_SOURCE_MODE_SOURCE_ATTESTED = "source_attested_unverified"
INVENTORY_SOURCE_MODES: tuple[str, ...] = (
    INVENTORY_SOURCE_MODE_VERIFIED_PDB,
    INVENTORY_SOURCE_MODE_SOURCE_ATTESTED,
)

INVENTORY_COMPLETENESS_VERIFIED_PDB = "verified_from_parent_pdb_bytes"
INVENTORY_COMPLETENESS_UNASSESSED = "source_attested_unassessed"
INVENTORY_COMPLETENESS_STATUSES: tuple[str, ...] = (
    INVENTORY_COMPLETENESS_VERIFIED_PDB,
    INVENTORY_COMPLETENESS_UNASSESSED,
)

RECORD_TYPES: tuple[str, ...] = ("ATOM", "HETATM")

PDB_RECORD_CATEGORY_ATOM = "atom_record"
PDB_RECORD_CATEGORY_WATER_HETATM = "water_hetatm_record"
PDB_RECORD_CATEGORY_NONWATER_HETATM = "nonwater_hetatm_record"
PDB_RECORD_CATEGORIES: tuple[str, ...] = (
    PDB_RECORD_CATEGORY_ATOM,
    PDB_RECORD_CATEGORY_WATER_HETATM,
    PDB_RECORD_CATEGORY_NONWATER_HETATM,
)

RECORD_CATEGORY_SCOPE_PROXY = "raw_pdb_record_marker_proxy_only"
BIOLOGICAL_CLASSIFICATION_STATUS_UNASSESSED = "unassessed"
STANDALONE_LIGAND_STATUS_UNASSESSED = "unassessed"

WATER_RESNAMES: frozenset[str] = frozenset({"HOH", "DOD", "WAT"})

PARSER_CHAIN_PART_RULE = (
    "merge_chain_parts_false_contiguous_post_ter_hetatm_continuation_v2"
)
PARSER_CONVENTION_ID = "gemmi_pdb_strict_line_ieee754_record_proxy_v3"
PARSER_CONVENTION_CONTRACT: dict[str, Any] = {
    "convention_id": PARSER_CONVENTION_ID,
    "supported_formats": list(SUPPORTED_PARENT_MODEL_FORMATS),
    "gemmi_merge_chain_parts": False,
    "chain_part_identity_rule": PARSER_CHAIN_PART_RULE,
    "require_explicit_pdb_element_columns_77_78": True,
    "require_raw_pdb_line_bijection": True,
    "blank_token_normalization": "empty_string",
    "model_identity_source": "gemmi.Model.num",
    "seqid_num_required_non_null": True,
    "element_flags_source": "gemmi.Element.is_hydrogen_and_is_metal_properties",
    "xyz_parser_representation": "ieee754_binary64_exact",
    "occupancy_b_iso_gemmi_representation": "ieee754_binary32_exact",
    "authoritative_inventory_numeric_values": "raw_pdb_card_ieee754_binary64_unrounded",
    "redundant_coordinates_xyz_agreement": "ieee754_binary64_exact_equality",
    "raw_pdb_ter_chain_segmentation_enforced": True,
    "unterminated_in_chain_hetatm_allowed": True,
    "record_category_scope": RECORD_CATEGORY_SCOPE_PROXY,
    "biological_classification_status": BIOLOGICAL_CLASSIFICATION_STATUS_UNASSESSED,
}
PARSER_CONVENTION_SHA256 = canonical_json_sha256(PARSER_CONVENTION_CONTRACT)

U11_PARENT_INVENTORY_POLICY_ID = "U11_parent_inventory_foundation_v2"
U11_PARENT_INVENTORY_POLICY_CONTRACT: dict[str, Any] = {
    "policy_id": U11_PARENT_INVENTORY_POLICY_ID,
    "decision_ref": "U11",
    "scope": "parent_bound_atom_inventory_foundation_only",
    "record_category_scope": RECORD_CATEGORY_SCOPE_PROXY,
    "biological_classification_status": BIOLOGICAL_CLASSIFICATION_STATUS_UNASSESSED,
    "water_resnames": sorted(WATER_RESNAMES),
    "preserve_all_altlocs": True,
    "preserve_all_modeled_metals": True,
    "preserve_all_nonwater_hetatm_records": True,
    "prohibit_first_match_by_resname": True,
    "prohibit_completeness_claim_without_parent_bytes": True,
    "prohibit_biological_claim_from_record_type_alone": True,
    "deferred_to_task_1578_followup": [
        "reviewed_biological_polymer_and_ligand_classification_contract",
        "ligand_heavy_atom_threshold_and_buffer_cryo_catalytic_filtering",
        "checkmymetal_canonical_element_profile_binding",
        "site_geometry_and_radius_cutoffs",
        "receptor_kabsch_frame_and_matrix_rank_check",
        "symmetry_expansion_and_unit_cell_operators",
        "local_b_factor_neighbor_shell",
        "anomalous_evidence_and_d_min_resolution_contracts",
    ],
}
U11_PARENT_INVENTORY_POLICY_SHA256 = canonical_json_sha256(
    U11_PARENT_INVENTORY_POLICY_CONTRACT
)

_TOKEN_ASCII_RE = re.compile(r"^[\x21-\x7e]+\Z")
_FORBIDDEN_BIOLOGICAL_ASSERTION_KEYS: tuple[str, ...] = (
    "is_polymer",
    "residue_class",
    "is_ligand",
    "is_standalone_ligand",
    "biological_role",
)
_MAX_GUARD_NESTING_DEPTH = 32

AtomIdentityKey = tuple[int, str, int, str, str, str, str]
ResidueIdentityKey = tuple[int, str, int, str, str]


def _assert_no_forged_biological_claims_node(
    node: Any,
    *,
    context: str,
    depth: int,
    active_ids: set[int],
) -> None:
    if depth > _MAX_GUARD_NESTING_DEPTH:
        raise ValueError(
            f"{context} exceeds maximum supported nesting depth "
            f"({_MAX_GUARD_NESTING_DEPTH})."
        )
    if node is None or isinstance(node, (bool, int, float, str, bytes, bytearray)):
        return

    node_id = id(node)
    if node_id in active_ids:
        raise ValueError(f"{context} contains a cyclic container reference.")

    if isinstance(node, Mapping):
        active_ids.add(node_id)
        try:
            for forbidden_key in _FORBIDDEN_BIOLOGICAL_ASSERTION_KEYS:
                if forbidden_key in node:
                    raise ValueError(
                        f"{context} cannot assert {forbidden_key}="
                        f"{node[forbidden_key]!r}; raw PDB record inventory "
                        f"exposes syntactic record categories only and leaves "
                        f"biological polymer/ligand classification unassessed."
                    )

            if "biological_classification_status" in node:
                b_status = node["biological_classification_status"]
                if (
                    not isinstance(b_status, str)
                    or b_status != BIOLOGICAL_CLASSIFICATION_STATUS_UNASSESSED
                ):
                    raise ValueError(
                        f"{context} cannot set biological_classification_status="
                        f"{b_status!r}; must be "
                        f"{BIOLOGICAL_CLASSIFICATION_STATUS_UNASSESSED!r}."
                    )

            if "biological_polymer_membership" in node:
                b_poly = node["biological_polymer_membership"]
                if b_poly is not None:
                    raise ValueError(
                        f"{context} cannot set biological_polymer_membership="
                        f"{b_poly!r}; biological polymer membership is unassessed "
                        f"(None) in the parent-inventory foundation."
                    )

            if "standalone_ligand_status" in node:
                lig_status = node["standalone_ligand_status"]
                if (
                    not isinstance(lig_status, str)
                    or lig_status != STANDALONE_LIGAND_STATUS_UNASSESSED
                ):
                    raise ValueError(
                        f"{context} cannot set standalone_ligand_status="
                        f"{lig_status!r}; must be "
                        f"{STANDALONE_LIGAND_STATUS_UNASSESSED!r}."
                    )

            if "record_category_scope" in node:
                scope_val = node["record_category_scope"]
                if (
                    not isinstance(scope_val, str)
                    or scope_val != RECORD_CATEGORY_SCOPE_PROXY
                ):
                    raise ValueError(
                        f"{context} cannot set record_category_scope="
                        f"{scope_val!r}; must be {RECORD_CATEGORY_SCOPE_PROXY!r}."
                    )

            for false_key in ("biological_coverage_verified", "prefreeze_ready"):
                if false_key in node:
                    f_val = node[false_key]
                    if not isinstance(f_val, bool) or f_val is not False:
                        raise ValueError(
                            f"{context} cannot assert {false_key}={f_val!r}; "
                            f"unassessed biological classification cannot support a "
                            f"biological-coverage or prefreeze claim."
                        )

            for k, v in node.items():
                child_context = (
                    f"{context}.{k}" if isinstance(k, str) else f"{context}[{k!r}]"
                )
                _assert_no_forged_biological_claims_node(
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
                _assert_no_forged_biological_claims_node(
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
                _assert_no_forged_biological_claims_node(
                    item,
                    context=f"{context}[{idx}]",
                    depth=depth + 1,
                    active_ids=active_ids,
                )
        finally:
            active_ids.remove(node_id)
        return


def assert_no_forged_inventory_claims(
    mapping: Mapping[str, Any],
    *,
    context: str,
) -> None:
    """Reject forged Stage 3 readiness/provider claims and contrary biological-classification claims."""
    assert_no_forged_status_claims(mapping, context=context)
    _assert_no_forged_biological_claims_node(
        mapping,
        context=context,
        depth=0,
        active_ids=set(),
    )


def ieee754_binary64(value: Any, *, field_name: str = "numeric") -> float:
    """Convert a validated finite number to its exact IEEE-754 binary64 float value."""
    checked = validate_finite_number(value, field_name=field_name)
    try:
        unpacked = struct.unpack("<d", struct.pack("<d", checked))[0]
    except (OverflowError, struct.error) as exc:
        raise ValueError(
            f"{field_name} cannot be represented as a finite IEEE-754 binary64 float: "
            f"{value!r}."
        ) from exc
    if not math.isfinite(unpacked):
        raise ValueError(
            f"{field_name} overflowed to non-finite IEEE-754 binary64 value {unpacked!r}."
        )
    return 0.0 if unpacked == 0.0 else float(unpacked)


def ieee754_binary32_as_float(value: Any, *, field_name: str = "numeric") -> float:
    """Convert a validated finite number through IEEE-754 binary32 matching Gemmi float fields."""
    checked = validate_finite_number(value, field_name=field_name)
    try:
        unpacked = struct.unpack("<f", struct.pack("<f", checked))[0]
    except (OverflowError, struct.error) as exc:
        raise ValueError(
            f"{field_name} cannot be represented as a finite IEEE-754 binary32 float: "
            f"{value!r}."
        ) from exc
    if not math.isfinite(unpacked):
        raise ValueError(
            f"{field_name} overflowed to non-finite IEEE-754 binary32 value {unpacked!r}."
        )
    return 0.0 if unpacked == 0.0 else float(unpacked)


def _verify_required_expected_sha256(
    actual_sha256: str,
    expected_sha256: Any,
    *,
    field_name: str,
) -> None:
    """Verify an expected SHA-256 when provided, rejecting non-SHA strings."""
    if expected_sha256 is None:
        return
    checked = validate_sha256(expected_sha256, field_name=field_name)
    if checked != actual_sha256:
        raise ValueError(
            f"{field_name} mismatch: expected {checked}, actual {actual_sha256}."
        )


def normalize_pdb_blank_or_token(
    value: Any,
    *,
    field_name: str,
    max_length: int,
    allow_gemmi_nul_blank: bool = False,
) -> str:
    """Normalize a supported blank token (``''`` or ``' '``) to ``''`` or validate an ASCII token.

    ``validate_non_empty_str`` rejects blank strings by design; PDB ``chain_id``,
    ``icode``, and ``altloc`` legitimately allow a single-character blank column.
    When reading directly from ``gemmi.Atom.altloc`` or ``gemmi.Residue.seqid.icode``,
    ``allow_gemmi_nul_blank=True`` normalizes Gemmi's internal ``'\\x00'`` unset marker
    to ``''``; caller-supplied JSON/dict strings must never contain ``'\\x00'``.
    """
    if not isinstance(value, str):
        raise ValueError(
            f"{field_name} must be a str, got {value!r} ({type(value).__name__})."
        )
    if allow_gemmi_nul_blank and value == "\x00":
        return ""
    if "\x00" in value:
        raise ValueError(f"{field_name} must not contain NUL bytes.")
    if value in ("", " "):
        return ""
    checked = validate_non_empty_str(value, field_name=field_name)
    if len(checked) > max_length or _TOKEN_ASCII_RE.fullmatch(checked) is None:
        raise ValueError(
            f"{field_name} must be an ASCII non-whitespace token of length 1..{max_length} "
            f"(or blank ''/' '), got {value!r}."
        )
    return checked


def validate_element_symbol(
    value: Any,
    *,
    field_name: str = "element",
) -> tuple[str, bool, bool]:
    """Validate an atomic element symbol and return ``(canonical_symbol, is_hydrogen, is_metal)``.

    Preserves ``'D'`` distinctly from ``'H'`` while reporting ``is_hydrogen=True``
    and ``is_metal=False`` for both via ``gemmi.Element`` properties.
    """
    raw = validate_non_empty_str(value, field_name=field_name)
    if _TOKEN_ASCII_RE.fullmatch(raw) is None or len(raw) > 2:
        raise ValueError(f"{field_name} is not a valid element symbol: {value!r}.")
    upper = raw.upper()
    if upper == "D":
        el_d = gemmi.Element("D")
        return ("D", bool(el_d.is_hydrogen), bool(el_d.is_metal))
    el = gemmi.Element(raw)
    if el.atomic_number <= 0 or el.name == "X":
        raise ValueError(
            f"{field_name} must be a recognized chemical element (not unknown 'X'), "
            f"got {value!r}."
        )
    if raw != el.name:
        raise ValueError(
            f"{field_name} must use canonical IUPAC element casing {el.name!r}, "
            f"got {value!r}."
        )
    return (el.name, bool(el.is_hydrogen), bool(el.is_metal))


def validate_atom_identity_key(
    record: Mapping[str, Any],
    *,
    field_name: str = "atom",
) -> AtomIdentityKey:
    """Validate and return the canonical 7-tuple asymmetric-unit atom identity key."""
    if not isinstance(record, Mapping):
        raise ValueError(
            f"{field_name} must be a mapping, got {type(record).__name__}."
        )
    assert_no_forged_inventory_claims(record, context=field_name)
    model_num = validate_strict_int(
        record.get("model_num"),
        field_name=f"{field_name}.model_num",
        min_value=1,
    )
    chain_id = normalize_pdb_blank_or_token(
        record.get("chain_id"),
        field_name=f"{field_name}.chain_id",
        max_length=4,
    )
    resseq = validate_strict_int(
        record.get("resseq"),
        field_name=f"{field_name}.resseq",
    )
    icode = normalize_pdb_blank_or_token(
        record.get("icode"),
        field_name=f"{field_name}.icode",
        max_length=1,
    )
    resname = validate_non_empty_str(
        record.get("resname"),
        field_name=f"{field_name}.resname",
    )
    if len(resname) > 3 or _TOKEN_ASCII_RE.fullmatch(resname) is None:
        raise ValueError(
            f"{field_name}.resname must be a 1..3 character ASCII token, got {resname!r}."
        )
    atom_name = validate_non_empty_str(
        record.get("atom_name"),
        field_name=f"{field_name}.atom_name",
    )
    if len(atom_name) > 4 or _TOKEN_ASCII_RE.fullmatch(atom_name) is None:
        raise ValueError(
            f"{field_name}.atom_name must be a 1..4 character ASCII token, got {atom_name!r}."
        )
    altloc = normalize_pdb_blank_or_token(
        record.get("altloc"),
        field_name=f"{field_name}.altloc",
        max_length=1,
    )
    return (model_num, chain_id, resseq, icode, resname, atom_name, altloc)


def format_atom_identity_key(key: AtomIdentityKey) -> str:
    """Format a 7-tuple atom identity key into an unambiguous human-readable string."""
    model_num, chain_id, resseq, icode, resname, atom_name, altloc = key
    chain_disp = chain_id if chain_id else "_"
    icode_disp = icode if icode else "_"
    altloc_disp = altloc if altloc else "_"
    return (
        f"model={model_num}/chain={chain_disp}/resseq={resseq}/icode={icode_disp}/"
        f"resname={resname}/atom={atom_name}/altloc={altloc_disp}"
    )


def validate_inventory_atom_record(
    record: Mapping[str, Any],
    *,
    field_name: str = "atom",
) -> dict[str, Any]:
    """Validate a single atom inventory record and return its canonical dictionary form.

    Records raw PDB record-category facts (``record_type``, ``is_water``,
    ``pdb_record_category``) while keeping biological polymer/ligand classification
    explicitly unassessed (``biological_classification_status = "unassessed"``,
    ``biological_polymer_membership = None``).
    """
    if not isinstance(record, Mapping):
        raise ValueError(
            f"{field_name} must be a mapping, got {type(record).__name__}."
        )
    assert_no_forged_inventory_claims(record, context=field_name)
    model_num, chain_id, resseq, icode, resname, atom_name, altloc = (
        validate_atom_identity_key(record, field_name=field_name)
    )
    element, expected_is_h, expected_is_metal = validate_element_symbol(
        record.get("element"),
        field_name=f"{field_name}.element",
    )
    if "is_hydrogen" in record:
        is_h = validate_strict_bool(
            record.get("is_hydrogen"),
            field_name=f"{field_name}.is_hydrogen",
        )
        if is_h != expected_is_h:
            raise ValueError(
                f"{field_name}.is_hydrogen={is_h!r} contradicts element {element!r} "
                f"(expected {expected_is_h!r})."
            )
    if "is_metal" in record:
        is_m = validate_strict_bool(
            record.get("is_metal"),
            field_name=f"{field_name}.is_metal",
        )
        if is_m != expected_is_metal:
            raise ValueError(
                f"{field_name}.is_metal={is_m!r} contradicts element {element!r} "
                f"(expected {expected_is_metal!r})."
            )

    x_val = ieee754_binary64(record.get("x"), field_name=f"{field_name}.x")
    y_val = ieee754_binary64(record.get("y"), field_name=f"{field_name}.y")
    z_val = ieee754_binary64(record.get("z"), field_name=f"{field_name}.z")
    if "coordinates" in record:
        coords = record.get("coordinates")
        if not isinstance(coords, (list, tuple)) or len(coords) != 3:
            raise ValueError(
                f"{field_name}.coordinates must be a 3-element [x, y, z] list."
            )
        cx = ieee754_binary64(
            coords[0], field_name=f"{field_name}.coordinates[0]"
        )
        cy = ieee754_binary64(
            coords[1], field_name=f"{field_name}.coordinates[1]"
        )
        cz = ieee754_binary64(
            coords[2], field_name=f"{field_name}.coordinates[2]"
        )
        if (cx, cy, cz) != (x_val, y_val, z_val):
            raise ValueError(
                f"{field_name}.coordinates {[cx, cy, cz]} disagrees with "
                f"x/y/z {[x_val, y_val, z_val]} under exact IEEE-754 binary64 equality."
            )

    occupancy = ieee754_binary64(
        validate_finite_number(
            record.get("occupancy"),
            field_name=f"{field_name}.occupancy",
            min_value=0.0,
            max_value=1.0,
        ),
        field_name=f"{field_name}.occupancy",
    )
    b_iso = ieee754_binary64(
        validate_finite_number(
            record.get("b_iso"),
            field_name=f"{field_name}.b_iso",
            min_value=0.0,
        ),
        field_name=f"{field_name}.b_iso",
    )

    record_type = validate_non_empty_str(
        record.get("record_type"),
        field_name=f"{field_name}.record_type",
    )
    if record_type not in RECORD_TYPES:
        raise ValueError(
            f"{field_name}.record_type must be one of {RECORD_TYPES}, got {record_type!r}."
        )

    expected_is_water = resname in WATER_RESNAMES
    if expected_is_water and record_type != "HETATM":
        raise ValueError(
            f"{field_name} water residue {resname!r} must have record_type='HETATM', "
            f"got {record_type!r}."
        )
    if record_type == "ATOM" and expected_is_metal and resname == element.upper():
        raise ValueError(
            f"{field_name} metal ion {resname!r} ({element!r}) cannot have "
            f"record_type='ATOM'."
        )

    expected_record_category = (
        PDB_RECORD_CATEGORY_ATOM
        if record_type == "ATOM"
        else (
            PDB_RECORD_CATEGORY_WATER_HETATM
            if expected_is_water
            else PDB_RECORD_CATEGORY_NONWATER_HETATM
        )
    )

    if "is_water" in record:
        is_wat = validate_strict_bool(
            record.get("is_water"),
            field_name=f"{field_name}.is_water",
        )
        if is_wat != expected_is_water:
            raise ValueError(
                f"{field_name}.is_water={is_wat!r} contradicts resname={resname!r} "
                f"(expected {expected_is_water!r})."
            )
    if "pdb_record_category" in record:
        rec_cat = validate_non_empty_str(
            record.get("pdb_record_category"),
            field_name=f"{field_name}.pdb_record_category",
        )
        if rec_cat != expected_record_category:
            raise ValueError(
                f"{field_name}.pdb_record_category={rec_cat!r} contradicts derived "
                f"PDB record category {expected_record_category!r}."
            )

    return {
        "model_num": model_num,
        "chain_id": chain_id,
        "resseq": resseq,
        "icode": icode,
        "resname": resname,
        "atom_name": atom_name,
        "altloc": altloc,
        "element": element,
        "is_hydrogen": expected_is_h,
        "is_metal": expected_is_metal,
        "x": x_val,
        "y": y_val,
        "z": z_val,
        "coordinates": [x_val, y_val, z_val],
        "occupancy": occupancy,
        "b_iso": b_iso,
        "record_type": record_type,
        "is_water": expected_is_water,
        "pdb_record_category": expected_record_category,
        "biological_classification_status": BIOLOGICAL_CLASSIFICATION_STATUS_UNASSESSED,
        "biological_polymer_membership": None,
    }


def _validate_supported_pdb_format(model_format: Any) -> str:
    fmt = validate_non_empty_str(model_format, field_name="model_format").lower()
    if fmt != "pdb":
        raise ValueError(
            f"Unsupported parent model_format={model_format!r}: only 'pdb' is supported "
            f"in the Stage 3 parent-inventory foundation (mmCIF and other formats are "
            f"explicitly rejected)."
        )
    return fmt


def _parse_raw_pdb_coordinate_lines(parent_text: str) -> list[dict[str, Any]]:
    """Parse and validate raw PDB ``ATOM  `` / ``HETATM`` lines to cross-check Gemmi output."""
    lines = parent_text.splitlines()
    if not lines:
        raise ValueError("parent_model_bytes contains no text lines.")

    raw_atoms: list[dict[str, Any]] = []
    explicit_model_mode: bool | None = None
    active_model_num: int | None = None
    seen_model_nums: set[int] = set()
    model_chain_state: dict[str, dict[str, Any]] = {}
    current_raw_chain_id: str | None = None

    for line_no, line in enumerate(lines, start=1):
        stripped = line.strip()
        if not stripped:
            continue
        lower_stripped = stripped.lower()
        if (
            lower_stripped.startswith("data_")
            or lower_stripped.startswith("loop_")
            or stripped.startswith("_")
        ):
            raise ValueError(
                f"Line {line_no} appears to be mmCIF/CIF syntax ({stripped[:32]!r}); "
                f"mmCIF is rejected by the PDB-only parent-inventory parser."
            )

        rec6 = line[:6]
        if rec6.startswith("MODEL") and (len(rec6) == 5 or rec6 == "MODEL "):
            if explicit_model_mode is False:
                raise ValueError(
                    f"Line {line_no}: MODEL card encountered after unmodeled coordinate records."
                )
            if active_model_num is not None:
                raise ValueError(
                    f"Line {line_no}: nested MODEL card before ENDMDL."
                )
            explicit_model_mode = True
            model_token = line[6:].strip()
            if not model_token or not model_token.lstrip("+").isdigit():
                raise ValueError(
                    f"Line {line_no}: MODEL card must carry a positive integer serial, "
                    f"got {line!r}."
                )
            parsed_model_num = int(model_token)
            if parsed_model_num < 1:
                raise ValueError(
                    f"Line {line_no}: MODEL serial must be >= 1, got {parsed_model_num}."
                )
            if parsed_model_num in seen_model_nums:
                raise ValueError(
                    f"Line {line_no}: duplicate MODEL serial {parsed_model_num}."
                )
            seen_model_nums.add(parsed_model_num)
            active_model_num = parsed_model_num
            model_chain_state = {}
            current_raw_chain_id = None
            continue

        if rec6.startswith("ENDMDL"):
            if explicit_model_mode is not True or active_model_num is None:
                raise ValueError(
                    f"Line {line_no}: ENDMDL card without an active MODEL block."
                )
            active_model_num = None
            model_chain_state = {}
            current_raw_chain_id = None
            continue

        if rec6.startswith("TER") and (len(rec6) == 3 or rec6[3:].strip() == ""):
            if explicit_model_mode is True and active_model_num is None:
                raise ValueError(
                    f"Line {line_no}: TER record outside MODEL/ENDMDL block."
                )
            if current_raw_chain_id is None or current_raw_chain_id not in model_chain_state:
                raise ValueError(
                    f"Line {line_no}: TER card before any coordinate record in current model."
                )
            if len(line) >= 22:
                ter_chain_id = normalize_pdb_blank_or_token(
                    line[21:22],
                    field_name=f"line_{line_no}.ter_chain_id",
                    max_length=1,
                )
                if ter_chain_id != "" and ter_chain_id != current_raw_chain_id:
                    raise ValueError(
                        f"Line {line_no}: TER chain_id={ter_chain_id!r} disagrees with "
                        f"active chain_id={current_raw_chain_id!r}."
                    )
            model_chain_state[current_raw_chain_id]["terminated_by_ter"] = True
            model_chain_state[current_raw_chain_id]["active_res_span"] = None
            continue

        if rec6 in ("ATOM  ", "HETATM"):
            if explicit_model_mode is True and active_model_num is None:
                raise ValueError(
                    f"Line {line_no}: {rec6.strip()} record outside MODEL/ENDMDL block."
                )
            if explicit_model_mode is None:
                explicit_model_mode = False

            if len(line) < 78:
                raise ValueError(
                    f"Line {line_no}: PDB {rec6.strip()} record must be at least 78 columns "
                    f"to include explicit occupancy, B-factor, and element symbol columns "
                    f"(got {len(line)} columns)."
                )

            serial_str = line[6:11].strip()
            try:
                _ = int(serial_str)
            except ValueError as exc:
                raise ValueError(
                    f"Line {line_no}: invalid PDB atom serial {line[6:11]!r}."
                ) from exc

            atom_name = line[12:16].strip()
            if not atom_name:
                raise ValueError(f"Line {line_no}: blank PDB atom name in columns 13-16.")
            altloc = normalize_pdb_blank_or_token(
                line[16:17],
                field_name=f"line_{line_no}.altloc",
                max_length=1,
            )
            resname = line[17:20].strip()
            if not resname:
                raise ValueError(f"Line {line_no}: blank PDB resname in columns 18-20.")
            chain_id = normalize_pdb_blank_or_token(
                line[21:22],
                field_name=f"line_{line_no}.chain_id",
                max_length=1,
            )
            resseq_str = line[22:26].strip()
            try:
                resseq = int(resseq_str)
            except ValueError as exc:
                raise ValueError(
                    f"Line {line_no}: invalid integer resSeq {line[22:26]!r} in columns 23-26."
                ) from exc
            icode = normalize_pdb_blank_or_token(
                line[26:27],
                field_name=f"line_{line_no}.icode",
                max_length=1,
            )

            rec_type = rec6.strip()
            current_model_num = active_model_num if explicit_model_mode else 1
            if chain_id not in model_chain_state:
                if current_raw_chain_id is not None and current_raw_chain_id != chain_id:
                    model_chain_state[current_raw_chain_id]["closed_by_other_chain"] = True
                model_chain_state[chain_id] = {
                    "terminated_by_ter": False,
                    "closed_by_other_chain": False,
                    "seen_res_spans": set(),
                    "active_res_span": None,
                }
                current_raw_chain_id = chain_id
            else:
                cstate = model_chain_state[chain_id]
                if current_raw_chain_id != chain_id or cstate["closed_by_other_chain"]:
                    raise ValueError(
                        f"Line {line_no}: Discontinuous duplicate chain_id={chain_id!r} "
                        f"in model {current_model_num} (reappeared after chain "
                        f"{current_raw_chain_id!r} with merge_chain_parts=False)."
                    )
                if rec_type == "ATOM" and cstate["terminated_by_ter"]:
                    raise ValueError(
                        f"Line {line_no}: Duplicate polymer/ATOM chain part for "
                        f"chain_id={chain_id!r} in model {current_model_num} after TER card; "
                        f"only contiguous post-TER HETATM continuations are permitted."
                    )

            cstate = model_chain_state[chain_id]
            span_key = (resseq, icode, resname)
            if cstate["active_res_span"] != span_key:
                if span_key in cstate["seen_res_spans"]:
                    raise ValueError(
                        f"Line {line_no}: Duplicate or split residue span "
                        f"(resseq={resseq}, icode={icode!r}, resname={resname!r}) "
                        f"in model {current_model_num} chain {chain_id!r}."
                    )
                cstate["seen_res_spans"].add(span_key)
                cstate["active_res_span"] = span_key

            try:
                x_val = float(line[30:38].strip())
                y_val = float(line[38:46].strip())
                z_val = float(line[46:54].strip())
                occ_val = float(line[54:60].strip())
                b_val = float(line[60:66].strip())
            except ValueError as exc:
                raise ValueError(
                    f"Line {line_no}: malformed numeric coordinate/occupancy/B column: {exc}."
                ) from exc

            for num_name, num_val in (
                ("x", x_val),
                ("y", y_val),
                ("z", z_val),
                ("occupancy", occ_val),
                ("b_iso", b_val),
            ):
                if not math.isfinite(num_val):
                    raise ValueError(
                        f"Line {line_no}: non-finite PDB {num_name} value {num_val!r}."
                    )

            raw_elem = line[76:78].strip()
            if not raw_elem:
                raise ValueError(
                    f"Line {line_no}: missing explicit PDB element symbol in columns 77-78."
                )
            upper_elem = raw_elem.upper()
            if upper_elem == "D":
                canonical_elem = "D"
            else:
                gemmi_el = gemmi.Element(raw_elem)
                if gemmi_el.atomic_number <= 0 or gemmi_el.name == "X":
                    raise ValueError(
                        f"Line {line_no}: unrecognized PDB element symbol {raw_elem!r} "
                        f"in columns 77-78."
                    )
                canonical_elem = gemmi_el.name

            raw_atoms.append(
                {
                    "line_no": line_no,
                    "record_type": rec_type,
                    "model_num": current_model_num,
                    "chain_id": chain_id,
                    "resseq": resseq,
                    "icode": icode,
                    "resname": resname,
                    "atom_name": atom_name,
                    "altloc": altloc,
                    "element": canonical_elem,
                    "x": ieee754_binary64(
                        x_val, field_name=f"line_{line_no}.x"
                    ),
                    "y": ieee754_binary64(
                        y_val, field_name=f"line_{line_no}.y"
                    ),
                    "z": ieee754_binary64(
                        z_val, field_name=f"line_{line_no}.z"
                    ),
                    "occupancy": ieee754_binary64(
                        occ_val, field_name=f"line_{line_no}.occupancy"
                    ),
                    "b_iso": ieee754_binary64(
                        b_val, field_name=f"line_{line_no}.b_iso"
                    ),
                }
            )

    if explicit_model_mode is True and active_model_num is not None:
        raise ValueError(
            f"Unclosed MODEL {active_model_num} block (missing ENDMDL)."
        )
    if not raw_atoms:
        raise ValueError(
            "parent_model_bytes contains no PDB ATOM or HETATM coordinate records."
        )
    return raw_atoms


def _summarize_inventory_populations(
    sorted_atoms: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """Build deterministic PDB record-category, metal, and altloc summaries from sorted atoms."""
    seen_keys: set[AtomIdentityKey] = set()
    residue_record_types: dict[ResidueIdentityKey, str] = {}
    residue_atoms: dict[ResidueIdentityKey, list[Mapping[str, Any]]] = {}
    altloc_split_residues: set[ResidueIdentityKey] = set()
    observed_altlocs: set[str] = set()

    for idx, atom in enumerate(sorted_atoms):
        key = validate_atom_identity_key(atom, field_name=f"atoms[{idx}]")
        if key in seen_keys:
            raise ValueError(
                f"Duplicate/colliding atom identity {format_atom_identity_key(key)}."
            )
        seen_keys.add(key)

        res_key: ResidueIdentityKey = (key[0], key[1], key[2], key[3], key[4])
        rec_type = atom["record_type"]
        prior_rec_type = residue_record_types.get(res_key)
        if prior_rec_type is not None and prior_rec_type != rec_type:
            raise ValueError(
                f"Residue {res_key} mixes ATOM and HETATM records ({prior_rec_type!r} vs "
                f"{rec_type!r})."
            )
        residue_record_types[res_key] = rec_type
        residue_atoms.setdefault(res_key, []).append(atom)

        altloc = key[6]
        if altloc:
            observed_altlocs.add(altloc)
            altloc_split_residues.add(res_key)

    modeled_metal_atoms: list[dict[str, Any]] = []
    for atom in sorted_atoms:
        if atom["is_metal"]:
            key = (
                atom["model_num"],
                atom["chain_id"],
                atom["resseq"],
                atom["icode"],
                atom["resname"],
                atom["atom_name"],
                atom["altloc"],
            )
            modeled_metal_atoms.append(
                {
                    "atom_identity_key": list(key),
                    "atom_identity_label": format_atom_identity_key(key),
                    "model_num": atom["model_num"],
                    "chain_id": atom["chain_id"],
                    "resseq": atom["resseq"],
                    "icode": atom["icode"],
                    "resname": atom["resname"],
                    "atom_name": atom["atom_name"],
                    "altloc": atom["altloc"],
                    "element": atom["element"],
                    "x": atom["x"],
                    "y": atom["y"],
                    "z": atom["z"],
                    "occupancy": atom["occupancy"],
                    "b_iso": atom["b_iso"],
                    "record_type": atom["record_type"],
                    "pdb_record_category": atom["pdb_record_category"],
                }
            )

    nonwater_hetatm_residues: list[dict[str, Any]] = []
    atom_record_residue_count = 0
    water_hetatm_residue_count = 0

    for res_key in sorted(residue_atoms.keys()):
        r_atoms = residue_atoms[res_key]
        first = r_atoms[0]
        rec_category = first["pdb_record_category"]
        if rec_category == PDB_RECORD_CATEGORY_ATOM:
            atom_record_residue_count += 1
            continue
        if rec_category == PDB_RECORD_CATEGORY_WATER_HETATM:
            water_hetatm_residue_count += 1
            continue

        heavy_atom_names = sorted(
            {a["atom_name"] for a in r_atoms if not a["is_hydrogen"]}
        )
        heavy_elements = sorted(
            {a["element"] for a in r_atoms if not a["is_hydrogen"]}
        )
        metal_atom_names = sorted(
            {a["atom_name"] for a in r_atoms if a["is_metal"]}
        )
        altlocs = sorted({a["altloc"] for a in r_atoms})
        is_single_metal_hetatm = (
            len(heavy_atom_names) == 1 and len(metal_atom_names) == 1
        )
        nonwater_hetatm_residues.append(
            {
                "residue_identity_key": list(res_key),
                "model_num": res_key[0],
                "chain_id": res_key[1],
                "resseq": res_key[2],
                "icode": res_key[3],
                "resname": res_key[4],
                "pdb_record_category": PDB_RECORD_CATEGORY_NONWATER_HETATM,
                "biological_classification_status": BIOLOGICAL_CLASSIFICATION_STATUS_UNASSESSED,
                "biological_polymer_membership": None,
                "standalone_ligand_status": STANDALONE_LIGAND_STATUS_UNASSESSED,
                "atom_count": len(r_atoms),
                "unique_heavy_atom_count": len(heavy_atom_names),
                "unique_heavy_atom_names": heavy_atom_names,
                "heavy_elements": heavy_elements,
                "altlocs": altlocs,
                "contains_metal_atom": bool(metal_atom_names),
                "is_single_heavy_atom_metal_hetatm": is_single_metal_hetatm,
            }
        )

    return {
        "atom_count": len(sorted_atoms),
        "heavy_atom_count": sum(1 for a in sorted_atoms if not a["is_hydrogen"]),
        "hydrogen_or_deuterium_atom_count": sum(
            1 for a in sorted_atoms if a["is_hydrogen"]
        ),
        "atom_record_residue_count": atom_record_residue_count,
        "water_hetatm_residue_count": water_hetatm_residue_count,
        "nonwater_hetatm_residue_count": len(nonwater_hetatm_residues),
        "modeled_metal_atom_count": len(modeled_metal_atoms),
        "altloc_summary": {
            "has_alternate_conformers": bool(observed_altlocs),
            "observed_nonblank_altlocs": sorted(observed_altlocs),
            "altloc_residue_count": len(altloc_split_residues),
        },
        "nonwater_hetatm_residues": nonwater_hetatm_residues,
        "modeled_metal_atoms": modeled_metal_atoms,
    }


def _finalize_inventory_record(payload_without_digest: Mapping[str, Any]) -> dict[str, Any]:
    stamped_without_digest = stamp_result_free_receipt(payload_without_digest)
    inventory_sha256 = canonical_json_sha256(stamped_without_digest)
    final_payload = dict(stamped_without_digest)
    final_payload["inventory_sha256"] = inventory_sha256
    return stamp_result_free_receipt(final_payload)


def derive_parent_atom_inventory_from_pdb_bytes(
    parent_model_bytes: Any,
    *,
    model_format: Any = "pdb",
    expected_parent_model_sha256: Any = None,
    expected_policy_contract_sha256: Any = None,
    expected_parser_convention_sha256: Any = None,
) -> dict[str, Any]:
    """Derive a deterministic, byte-verified parent atom inventory from raw PDB bytes.

    Uses locked ``gemmi.read_structure_string(..., merge_chain_parts=False)`` and
    cross-checks every parsed atom 1-to-1 against the raw PDB ``ATOM  `` / ``HETATM``
    records. Exposes syntactic PDB record categories (``atom_record``,
    ``water_hetatm_record``, ``nonwater_hetatm_record``) while leaving biological
    polymer/ligand classification explicitly unassessed.
    """
    checked_format = _validate_supported_pdb_format(model_format)
    parent_model_sha256 = sha256_bytes(
        parent_model_bytes,
        field_name="parent_model_bytes",
        allow_empty=False,
    )
    _verify_required_expected_sha256(
        parent_model_sha256,
        expected_parent_model_sha256,
        field_name="expected_parent_model_sha256",
    )
    _verify_required_expected_sha256(
        U11_PARENT_INVENTORY_POLICY_SHA256,
        expected_policy_contract_sha256,
        field_name="expected_policy_contract_sha256",
    )
    _verify_required_expected_sha256(
        PARSER_CONVENTION_SHA256,
        expected_parser_convention_sha256,
        field_name="expected_parser_convention_sha256",
    )

    if b"\x00" in parent_model_bytes:
        raise ValueError("parent_model_bytes must not contain NUL bytes.")
    if parent_model_bytes.startswith(b"\xef\xbb\xbf"):
        raise ValueError("parent_model_bytes must not start with a UTF-8 BOM.")
    try:
        parent_text = parent_model_bytes.decode("ascii")
    except UnicodeDecodeError as exc:
        raise ValueError(
            f"parent_model_bytes must be valid ASCII PDB text: {exc}."
        ) from exc

    raw_pdb_atoms = _parse_raw_pdb_coordinate_lines(parent_text)

    try:
        structure = gemmi.read_structure_string(
            parent_model_bytes,
            merge_chain_parts=False,
        )
    except Exception as exc:
        raise ValueError(
            f"Gemmi failed to parse parent_model_bytes as PDB: {exc}"
        ) from exc

    if structure.input_format != gemmi.CoorFormat.Pdb:
        raise ValueError(
            f"Gemmi detected input_format={structure.input_format!r}, expected "
            f"gemmi.CoorFormat.Pdb."
        )
    if len(structure) == 0:
        raise ValueError("Gemmi parsed zero models from parent_model_bytes.")

    gemmi_atoms: list[dict[str, Any]] = []
    seen_model_nums: set[int] = set()

    for model in structure:
        model_num = validate_strict_int(
            model.num,
            field_name="gemmi.Model.num",
            min_value=1,
        )
        if model_num in seen_model_nums:
            raise ValueError(f"Duplicate Gemmi model.num={model_num}.")
        seen_model_nums.add(model_num)

        chain_state: dict[str, dict[str, Any]] = {}
        previous_chain_id: str | None = None

        for chain in model:
            chain_id = normalize_pdb_blank_or_token(
                chain.name,
                field_name=f"model[{model_num}].chain.name",
                max_length=4,
            )
            if len(chain) == 0:
                continue

            part_has_atom_record = any(res.het_flag != "H" for res in chain)
            if chain_id in chain_state:
                if previous_chain_id != chain_id:
                    raise ValueError(
                        f"Discontinuous duplicate chain_id={chain_id!r} in model {model_num} "
                        f"(reappeared after chain {previous_chain_id!r} with "
                        f"merge_chain_parts=False)."
                    )
                if part_has_atom_record:
                    raise ValueError(
                        f"Duplicate polymer/ATOM chain part for chain_id={chain_id!r} "
                        f"in model {model_num} with merge_chain_parts=False; only "
                        f"contiguous post-TER HETATM continuations are permitted."
                    )
            else:
                chain_state[chain_id] = {
                    "seen_res_spans": set(),
                }
            previous_chain_id = chain_id
            seen_res_spans: set[tuple[int, str, str]] = chain_state[chain_id][
                "seen_res_spans"
            ]

            for res in chain:
                if res.seqid.num is None:
                    raise ValueError(
                        f"Model {model_num} chain {chain_id!r} residue {res.name!r} has "
                        f"SeqId.num=None."
                    )
                resseq = validate_strict_int(
                    res.seqid.num,
                    field_name=f"model[{model_num}].chain[{chain_id!r}].seqid.num",
                )
                icode = normalize_pdb_blank_or_token(
                    res.seqid.icode,
                    field_name=f"model[{model_num}].chain[{chain_id!r}].seqid.icode",
                    max_length=1,
                    allow_gemmi_nul_blank=True,
                )
                resname = validate_non_empty_str(
                    res.name.strip(),
                    field_name=f"model[{model_num}].chain[{chain_id!r}].resname",
                )
                if res.het_flag == "A":
                    record_type = "ATOM"
                elif res.het_flag == "H":
                    record_type = "HETATM"
                else:
                    raise ValueError(
                        f"Residue {resname!r} ({resseq}{icode}) in model {model_num} "
                        f"chain {chain_id!r} has unset/ambiguous het_flag={res.het_flag!r}."
                    )

                span_key = (resseq, icode, resname)
                if span_key in seen_res_spans:
                    raise ValueError(
                        f"Duplicate or split residue span (resseq={resseq}, icode={icode!r}, "
                        f"resname={resname!r}) in model {model_num} chain {chain_id!r} across "
                        f"chain parts or non-contiguous residue blocks."
                    )
                seen_res_spans.add(span_key)

                for atom in res:
                    atom_name = validate_non_empty_str(
                        atom.name.strip(),
                        field_name=f"model[{model_num}].atom.name",
                    )
                    altloc = normalize_pdb_blank_or_token(
                        atom.altloc,
                        field_name=f"model[{model_num}].atom.altloc",
                        max_length=1,
                        allow_gemmi_nul_blank=True,
                    )
                    el_obj = atom.element
                    if el_obj.atomic_number <= 0 or el_obj.name == "X":
                        raise ValueError(
                            f"Gemmi parsed unknown element {el_obj.name!r} for atom "
                            f"{atom_name!r} in residue {resname!r} ({resseq}{icode})."
                        )
                    is_h_prop = bool(el_obj.is_hydrogen)
                    is_m_prop = bool(el_obj.is_metal)
                    if bool(atom.is_hydrogen()) != is_h_prop:
                        raise ValueError(
                            f"Gemmi Atom.is_hydrogen() disagrees with Element.is_hydrogen "
                            f"for atom {atom_name!r}."
                        )

                    gemmi_atoms.append(
                        {
                            "model_num": model_num,
                            "chain_id": chain_id,
                            "resseq": resseq,
                            "icode": icode,
                            "resname": resname,
                            "atom_name": atom_name,
                            "altloc": altloc,
                            "element": el_obj.name,
                            "is_hydrogen": is_h_prop,
                            "is_metal": is_m_prop,
                            "x": ieee754_binary64(
                                validate_finite_number(
                                    atom.pos.x, field_name="atom.pos.x"
                                ),
                                field_name="atom.pos.x",
                            ),
                            "y": ieee754_binary64(
                                validate_finite_number(
                                    atom.pos.y, field_name="atom.pos.y"
                                ),
                                field_name="atom.pos.y",
                            ),
                            "z": ieee754_binary64(
                                validate_finite_number(
                                    atom.pos.z, field_name="atom.pos.z"
                                ),
                                field_name="atom.pos.z",
                            ),
                            "occupancy": ieee754_binary32_as_float(
                                validate_finite_number(
                                    atom.occ,
                                    field_name="atom.occ",
                                    min_value=0.0,
                                    max_value=1.0,
                                ),
                                field_name="atom.occ",
                            ),
                            "b_iso": ieee754_binary32_as_float(
                                validate_finite_number(
                                    atom.b_iso,
                                    field_name="atom.b_iso",
                                    min_value=0.0,
                                ),
                                field_name="atom.b_iso",
                            ),
                            "record_type": record_type,
                        }
                    )

    if len(gemmi_atoms) != len(raw_pdb_atoms):
        raise ValueError(
            f"Gemmi parsed {len(gemmi_atoms)} atoms but raw PDB contains "
            f"{len(raw_pdb_atoms)} ATOM/HETATM lines."
        )

    validated_atoms: list[dict[str, Any]] = []
    for idx, (g_atom, r_atom) in enumerate(zip(gemmi_atoms, raw_pdb_atoms)):
        line_no = r_atom["line_no"]
        for id_field in (
            "model_num",
            "chain_id",
            "resseq",
            "icode",
            "resname",
            "atom_name",
            "altloc",
            "record_type",
        ):
            if g_atom[id_field] != r_atom[id_field]:
                raise ValueError(
                    f"PDB line {line_no} (atom index {idx}) {id_field} mismatch between "
                    f"Gemmi ({g_atom[id_field]!r}) and raw PDB card ({r_atom[id_field]!r}); "
                    f"possible non-contiguous residue reordering or ambiguous card."
                )
        if r_atom["element"] == "D":
            if not g_atom["is_hydrogen"] or g_atom["is_metal"]:
                raise ValueError(
                    f"PDB line {line_no}: deuterium element flags invalid in Gemmi."
                )
            canonical_element = "D"
        elif g_atom["element"] != r_atom["element"]:
            raise ValueError(
                f"PDB line {line_no}: Gemmi element {g_atom['element']!r} disagrees "
                f"with explicit columns 77-78 element {r_atom['element']!r}."
            )
        else:
            canonical_element = g_atom["element"]

        for coord_field in ("x", "y", "z"):
            expected_b64 = ieee754_binary64(
                r_atom[coord_field], field_name=f"line_{line_no}.{coord_field}"
            )
            if g_atom[coord_field] != expected_b64:
                raise ValueError(
                    f"PDB line {line_no}: Gemmi binary64 {coord_field}="
                    f"{g_atom[coord_field]!r} disagrees with raw PDB binary64 value "
                    f"{expected_b64!r}."
                )

        for f32_field in ("occupancy", "b_iso"):
            gemmi_b32 = ieee754_binary32_as_float(
                g_atom[f32_field], field_name=f"gemmi_{line_no}.{f32_field}"
            )
            raw_b32 = ieee754_binary32_as_float(
                r_atom[f32_field], field_name=f"line_{line_no}.{f32_field}"
            )
            if gemmi_b32 != raw_b32:
                raise ValueError(
                    f"PDB line {line_no}: Gemmi binary32 {f32_field}={gemmi_b32!r} "
                    f"disagrees with IEEE-754 binary32-converted raw PDB value "
                    f"{raw_b32!r} (raw={r_atom[f32_field]!r})."
                )

        authoritative_atom = {
            "model_num": g_atom["model_num"],
            "chain_id": g_atom["chain_id"],
            "resseq": g_atom["resseq"],
            "icode": g_atom["icode"],
            "resname": g_atom["resname"],
            "atom_name": g_atom["atom_name"],
            "altloc": g_atom["altloc"],
            "element": canonical_element,
            "is_hydrogen": g_atom["is_hydrogen"],
            "is_metal": g_atom["is_metal"],
            "x": r_atom["x"],
            "y": r_atom["y"],
            "z": r_atom["z"],
            "occupancy": r_atom["occupancy"],
            "b_iso": r_atom["b_iso"],
            "record_type": g_atom["record_type"],
        }
        validated_atoms.append(
            validate_inventory_atom_record(
                authoritative_atom, field_name=f"atoms[{idx}]"
            )
        )

    sorted_atoms = sorted(
        validated_atoms,
        key=lambda a: (
            a["model_num"],
            a["chain_id"],
            a["resseq"],
            a["icode"],
            a["resname"],
            a["atom_name"],
            a["altloc"],
        ),
    )
    summary = _summarize_inventory_populations(sorted_atoms)

    payload_without_digest: dict[str, Any] = {
        "schema": PARENT_ATOM_INVENTORY_SCHEMA,
        "parent_model_sha256": parent_model_sha256,
        "model_format": checked_format,
        "inventory_source_mode": INVENTORY_SOURCE_MODE_VERIFIED_PDB,
        "inventory_completeness_status": INVENTORY_COMPLETENESS_VERIFIED_PDB,
        "parent_bytes_verified": True,
        "completeness_claim_prohibited": False,
        "attestation_note": None,
        "record_category_scope": RECORD_CATEGORY_SCOPE_PROXY,
        "biological_classification_status": BIOLOGICAL_CLASSIFICATION_STATUS_UNASSESSED,
        "biological_coverage_verified": False,
        "prefreeze_ready": False,
        "parser_convention_id": PARSER_CONVENTION_ID,
        "parser_convention_sha256": PARSER_CONVENTION_SHA256,
        "policy_contract_id": U11_PARENT_INVENTORY_POLICY_ID,
        "policy_contract_sha256": U11_PARENT_INVENTORY_POLICY_SHA256,
        "model_numbers": sorted(seen_model_nums),
        **summary,
        "atoms": sorted_atoms,
    }
    return _finalize_inventory_record(payload_without_digest)


def build_source_attested_atom_inventory_record(
    supplied_atoms: Sequence[Mapping[str, Any]],
    *,
    parent_model_sha256: Any,
    model_format: Any = "pdb",
    attestation_note: Any,
    expected_policy_contract_sha256: Any = None,
) -> dict[str, Any]:
    """Build a source-attested (unverified) atom inventory when parent bytes cannot be parsed.

    Explicitly marks ``inventory_completeness_status = "source_attested_unassessed"``,
    ``parent_bytes_verified = False``, ``completeness_claim_prohibited = True``, and
    ``biological_classification_status = "unassessed"`` so a caller-supplied atom list
    can never masquerade as a byte-complete or biologically classified parent inventory.
    """
    checked_parent_sha = validate_sha256(
        parent_model_sha256,
        field_name="parent_model_sha256",
    )
    checked_format = validate_non_empty_str(
        model_format,
        field_name="model_format",
    ).lower()
    checked_note = validate_non_empty_str(
        attestation_note,
        field_name="attestation_note",
    )
    _verify_required_expected_sha256(
        U11_PARENT_INVENTORY_POLICY_SHA256,
        expected_policy_contract_sha256,
        field_name="expected_policy_contract_sha256",
    )

    if not isinstance(supplied_atoms, Sequence) or isinstance(
        supplied_atoms, (str, bytes, bytearray)
    ):
        raise ValueError("supplied_atoms must be a non-empty sequence of atom mappings.")
    if len(supplied_atoms) == 0:
        raise ValueError("supplied_atoms must contain at least one atom record.")

    assert_no_forged_inventory_claims(
        {"supplied_atoms": supplied_atoms},
        context="supplied_atoms",
    )

    validated_atoms: list[dict[str, Any]] = []
    model_nums: set[int] = set()
    for idx, raw_atom in enumerate(supplied_atoms):
        atom = validate_inventory_atom_record(
            raw_atom,
            field_name=f"supplied_atoms[{idx}]",
        )
        validated_atoms.append(atom)
        model_nums.add(atom["model_num"])

    sorted_atoms = sorted(
        validated_atoms,
        key=lambda a: (
            a["model_num"],
            a["chain_id"],
            a["resseq"],
            a["icode"],
            a["resname"],
            a["atom_name"],
            a["altloc"],
        ),
    )
    summary = _summarize_inventory_populations(sorted_atoms)

    payload_without_digest: dict[str, Any] = {
        "schema": PARENT_ATOM_INVENTORY_SCHEMA,
        "parent_model_sha256": checked_parent_sha,
        "model_format": checked_format,
        "inventory_source_mode": INVENTORY_SOURCE_MODE_SOURCE_ATTESTED,
        "inventory_completeness_status": INVENTORY_COMPLETENESS_UNASSESSED,
        "parent_bytes_verified": False,
        "completeness_claim_prohibited": True,
        "attestation_note": checked_note,
        "record_category_scope": RECORD_CATEGORY_SCOPE_PROXY,
        "biological_classification_status": BIOLOGICAL_CLASSIFICATION_STATUS_UNASSESSED,
        "biological_coverage_verified": False,
        "prefreeze_ready": False,
        "parser_convention_id": PARSER_CONVENTION_ID,
        "parser_convention_sha256": PARSER_CONVENTION_SHA256,
        "policy_contract_id": U11_PARENT_INVENTORY_POLICY_ID,
        "policy_contract_sha256": U11_PARENT_INVENTORY_POLICY_SHA256,
        "model_numbers": sorted(model_nums),
        **summary,
        "atoms": sorted_atoms,
    }
    return _finalize_inventory_record(payload_without_digest)


def verify_supplied_atom_inventory_against_parent_pdb(
    supplied_inventory: Mapping[str, Any] | Sequence[Mapping[str, Any]],
    *,
    parent_model_bytes: Any,
    expected_parent_model_sha256: Any = None,
) -> dict[str, Any]:
    """Verify an exact 1-to-1 bijection between a supplied inventory and ``parent_model_bytes``.

    Detects whole-ligand deletion, whole-metal-site deletion, single-atom deletion,
    extra atoms, or any coordinate/occupancy/B-factor/record-category mutation even if
    the supplied inventory record had its internal ``inventory_sha256`` recomputed.
    """
    derived = derive_parent_atom_inventory_from_pdb_bytes(
        parent_model_bytes,
        model_format="pdb",
        expected_parent_model_sha256=expected_parent_model_sha256,
    )

    if isinstance(supplied_inventory, Mapping):
        assert_no_forged_inventory_claims(
            supplied_inventory,
            context="supplied_inventory",
        )
        if "parent_model_sha256" in supplied_inventory:
            sup_parent_sha = validate_sha256(
                supplied_inventory.get("parent_model_sha256"),
                field_name="supplied_inventory.parent_model_sha256",
            )
            if sup_parent_sha != derived["parent_model_sha256"]:
                raise ValueError(
                    f"supplied_inventory.parent_model_sha256 ({sup_parent_sha}) "
                    f"does not match parent_model_bytes SHA-256 "
                    f"({derived['parent_model_sha256']})."
                )
        raw_atoms = supplied_inventory.get("atoms")
    elif isinstance(supplied_inventory, Sequence) and not isinstance(
        supplied_inventory, (str, bytes, bytearray)
    ):
        assert_no_forged_inventory_claims(
            {"supplied_inventory": supplied_inventory},
            context="supplied_inventory",
        )
        raw_atoms = supplied_inventory
    else:
        raise ValueError(
            "supplied_inventory must be an inventory mapping or a sequence of atom records."
        )

    if not isinstance(raw_atoms, Sequence) or isinstance(
        raw_atoms, (str, bytes, bytearray)
    ):
        raise ValueError("supplied_inventory.atoms must be a sequence of atom mappings.")

    supplied_by_key: dict[AtomIdentityKey, dict[str, Any]] = {}
    for idx, item in enumerate(raw_atoms):
        atom = validate_inventory_atom_record(
            item,
            field_name=f"supplied_inventory.atoms[{idx}]",
        )
        key = validate_atom_identity_key(atom, field_name=f"supplied_inventory.atoms[{idx}]")
        if key in supplied_by_key:
            raise ValueError(
                f"Duplicate atom identity in supplied_inventory: "
                f"{format_atom_identity_key(key)}."
            )
        supplied_by_key[key] = atom

    derived_by_key: dict[AtomIdentityKey, dict[str, Any]] = {
        validate_atom_identity_key(a, field_name="derived.atom"): a
        for a in derived["atoms"]
    }

    missing_keys = sorted(set(derived_by_key.keys()) - set(supplied_by_key.keys()))
    extra_keys = sorted(set(supplied_by_key.keys()) - set(derived_by_key.keys()))
    if missing_keys or extra_keys:
        missing_res = sorted({(k[0], k[1], k[2], k[3], k[4]) for k in missing_keys})
        extra_res = sorted({(k[0], k[1], k[2], k[3], k[4]) for k in extra_keys})
        raise ValueError(
            f"Supplied atom inventory does not match parent PDB bytes: "
            f"missing_atom_count={len(missing_keys)} (residues={missing_res[:5]}), "
            f"extra_atom_count={len(extra_keys)} (residues={extra_res[:5]})."
        )

    for key in sorted(derived_by_key.keys()):
        d_atom = derived_by_key[key]
        s_atom = supplied_by_key[key]
        if d_atom != s_atom:
            raise ValueError(
                f"Atom attribute mismatch at {format_atom_identity_key(key)}: "
                f"expected {d_atom}, got {s_atom}."
            )

    if isinstance(supplied_inventory, Mapping):
        verify_parent_atom_inventory_record(
            supplied_inventory,
            parent_model_bytes=parent_model_bytes,
            require_parent_bytes_verified=True,
        )

    return derived


def _strict_inventory_or_receipt_values_equal(a: Any, b: Any) -> bool:
    """Compare two JSON-compatible structures with strict Python type and IEEE-754 signbit equality."""
    if type(a) is not type(b):
        return False
    if isinstance(a, dict):
        if set(a.keys()) != set(b.keys()):
            return False
        return all(
            _strict_inventory_or_receipt_values_equal(a[k], b[k]) for k in a
        )
    if isinstance(a, list):
        if len(a) != len(b):
            return False
        return all(
            _strict_inventory_or_receipt_values_equal(x, y)
            for x, y in zip(a, b)
        )
    if isinstance(a, float):
        if math.isnan(a) or math.isnan(b):
            return False
        return bool(a == b and math.copysign(1.0, a) == math.copysign(1.0, b))
    return bool(a == b)


def verify_parent_atom_inventory_record(
    inventory_record: Mapping[str, Any],
    *,
    parent_model_bytes: bytes | None = None,
    require_parent_bytes_verified: bool = True,
) -> dict[str, Any]:
    """Verify the schema, contract pins, digest, and completeness authority of an inventory record."""
    if not isinstance(inventory_record, Mapping):
        raise ValueError(
            f"inventory_record must be a mapping, got {type(inventory_record).__name__}."
        )
    assert_no_forged_inventory_claims(inventory_record, context="inventory_record")

    schema = validate_non_empty_str(
        inventory_record.get("schema"),
        field_name="inventory_record.schema",
    )
    if schema != PARENT_ATOM_INVENTORY_SCHEMA:
        raise ValueError(
            f"inventory_record.schema must be {PARENT_ATOM_INVENTORY_SCHEMA!r}, got {schema!r}."
        )

    claimed_digest = validate_sha256(
        inventory_record.get("inventory_sha256"),
        field_name="inventory_record.inventory_sha256",
    )
    source_mode = validate_non_empty_str(
        inventory_record.get("inventory_source_mode"),
        field_name="inventory_record.inventory_source_mode",
    )
    if source_mode not in INVENTORY_SOURCE_MODES:
        raise ValueError(
            f"inventory_record.inventory_source_mode must be one of {INVENTORY_SOURCE_MODES}, "
            f"got {source_mode!r}."
        )

    completeness_status = validate_non_empty_str(
        inventory_record.get("inventory_completeness_status"),
        field_name="inventory_record.inventory_completeness_status",
    )
    if completeness_status not in INVENTORY_COMPLETENESS_STATUSES:
        raise ValueError(
            f"inventory_record.inventory_completeness_status must be one of "
            f"{INVENTORY_COMPLETENESS_STATUSES}, got {completeness_status!r}."
        )

    parent_bytes_verified = validate_strict_bool(
        inventory_record.get("parent_bytes_verified"),
        field_name="inventory_record.parent_bytes_verified",
    )
    completeness_prohibited = validate_strict_bool(
        inventory_record.get("completeness_claim_prohibited"),
        field_name="inventory_record.completeness_claim_prohibited",
    )

    if validate_non_empty_str(
        inventory_record.get("record_category_scope"),
        field_name="inventory_record.record_category_scope",
    ) != RECORD_CATEGORY_SCOPE_PROXY:
        raise ValueError("inventory_record.record_category_scope mismatch.")

    if validate_non_empty_str(
        inventory_record.get("biological_classification_status"),
        field_name="inventory_record.biological_classification_status",
    ) != BIOLOGICAL_CLASSIFICATION_STATUS_UNASSESSED:
        raise ValueError(
            "inventory_record.biological_classification_status must be 'unassessed'."
        )

    if validate_strict_bool(
        inventory_record.get("biological_coverage_verified"),
        field_name="inventory_record.biological_coverage_verified",
    ) is not False:
        raise ValueError("inventory_record.biological_coverage_verified must be False.")

    if validate_strict_bool(
        inventory_record.get("prefreeze_ready"),
        field_name="inventory_record.prefreeze_ready",
    ) is not False:
        raise ValueError("inventory_record.prefreeze_ready must be False.")

    if validate_non_empty_str(
        inventory_record.get("parser_convention_id"),
        field_name="inventory_record.parser_convention_id",
    ) != PARSER_CONVENTION_ID:
        raise ValueError("inventory_record.parser_convention_id mismatch.")
    _verify_required_expected_sha256(
        PARSER_CONVENTION_SHA256,
        inventory_record.get("parser_convention_sha256"),
        field_name="inventory_record.parser_convention_sha256",
    )

    if validate_non_empty_str(
        inventory_record.get("policy_contract_id"),
        field_name="inventory_record.policy_contract_id",
    ) != U11_PARENT_INVENTORY_POLICY_ID:
        raise ValueError("inventory_record.policy_contract_id mismatch.")
    _verify_required_expected_sha256(
        U11_PARENT_INVENTORY_POLICY_SHA256,
        inventory_record.get("policy_contract_sha256"),
        field_name="inventory_record.policy_contract_sha256",
    )

    without_digest = {
        k: v for k, v in inventory_record.items() if k != "inventory_sha256"
    }
    recomputed_payload_sha = canonical_json_sha256(
        stamp_result_free_receipt(without_digest)
    )
    if recomputed_payload_sha != claimed_digest:
        raise ValueError(
            f"inventory_record.inventory_sha256 mismatch against record payload: "
            f"claimed {claimed_digest}, recomputed {recomputed_payload_sha}."
        )

    if source_mode == INVENTORY_SOURCE_MODE_VERIFIED_PDB:
        if (
            completeness_status != INVENTORY_COMPLETENESS_VERIFIED_PDB
            or not parent_bytes_verified
            or completeness_prohibited
        ):
            raise ValueError(
                "Inconsistent completeness flags for parent_pdb_bytes_verified mode."
            )
        if parent_model_bytes is None:
            if require_parent_bytes_verified:
                raise ValueError(
                    "Cannot verify a 'verified_from_parent_pdb_bytes' claim without "
                    "supplying parent_model_bytes."
                )
            rebuilt = build_source_attested_atom_inventory_record(
                inventory_record.get("atoms", []),
                parent_model_sha256=inventory_record.get("parent_model_sha256"),
                model_format=inventory_record.get("model_format", "pdb"),
                attestation_note=(
                    "Downgraded during verification because parent_model_bytes were not supplied."
                ),
                expected_policy_contract_sha256=inventory_record.get(
                    "policy_contract_sha256"
                ),
            )
            raw_atoms_seq = inventory_record.get("atoms", [])
            if not isinstance(
                raw_atoms_seq, list
            ) or not _strict_inventory_or_receipt_values_equal(
                raw_atoms_seq, rebuilt["atoms"]
            ):
                raise ValueError(
                    "inventory_record.atoms fields do not match the canonical recomputed atom representations."
                )
            return rebuilt

        recomputed = derive_parent_atom_inventory_from_pdb_bytes(
            parent_model_bytes,
            model_format=inventory_record.get("model_format"),
            expected_parent_model_sha256=inventory_record.get("parent_model_sha256"),
            expected_policy_contract_sha256=inventory_record.get(
                "policy_contract_sha256"
            ),
            expected_parser_convention_sha256=inventory_record.get(
                "parser_convention_sha256"
            ),
        )
    else:
        if (
            completeness_status != INVENTORY_COMPLETENESS_UNASSESSED
            or parent_bytes_verified
            or not completeness_prohibited
        ):
            raise ValueError(
                "source_attested_unverified inventory cannot claim byte-verified "
                "completeness."
            )
        if require_parent_bytes_verified:
            raise ValueError(
                "inventory_record has inventory_completeness_status="
                "'source_attested_unassessed' and cannot satisfy "
                "require_parent_bytes_verified=True."
            )
        recomputed = build_source_attested_atom_inventory_record(
            inventory_record.get("atoms", []),
            parent_model_sha256=inventory_record.get("parent_model_sha256"),
            model_format=inventory_record.get("model_format"),
            attestation_note=inventory_record.get("attestation_note"),
            expected_policy_contract_sha256=inventory_record.get(
                "policy_contract_sha256"
            ),
        )

    if recomputed["inventory_sha256"] != claimed_digest:
        raise ValueError(
            f"inventory_record.inventory_sha256 mismatch: record claims {claimed_digest}, "
            f"recomputed {recomputed['inventory_sha256']}."
        )
    cand_inv_dict = dict(inventory_record)
    if (
        cand_inv_dict != recomputed
        or not _strict_inventory_or_receipt_values_equal(
            cand_inv_dict, recomputed
        )
        or canonical_json_bytes(cand_inv_dict)
        != canonical_json_bytes(recomputed)
    ):
        raise ValueError(
            "inventory_record fields do not match the canonical recomputed inventory record."
        )
    return recomputed


# ---------------------------------------------------------------------------
# Task 2002 — Active-site classification, selection, and target metadata
# ---------------------------------------------------------------------------

INVENTORY_CLASSIFICATION_ANNOTATION_SCHEMA = (
    "phenix_stage3_active_site_classification_annotations_v1"
)
INVENTORY_CLASSIFICATION_RECEIPT_SCHEMA = (
    "phenix_stage3_active_site_classification_contract_v1"
)
ACTIVE_SITE_SELECTION_DOCUMENT_SCHEMA = (
    "phenix_stage3_active_site_selection_document_v1"
)
ACTIVE_SITE_SELECTION_RECEIPT_SCHEMA = (
    "phenix_stage3_active_site_selection_contract_v1"
)
ACTIVE_SITE_TARGET_METADATA_SCHEMA = (
    "phenix_stage3_active_site_target_metadata_v1"
)
ACTIVE_SITE_TARGET_METADATA_RECEIPT_SCHEMA = (
    "phenix_stage3_active_site_target_metadata_contract_v1"
)
ACTIVE_SITE_LOCAL_GEOMETRY_RECEIPT_SCHEMA = (
    "phenix_stage3_active_site_local_geometry_contract_v1"
)

LOCAL_GEOMETRY_COORDINATE_SCOPE_ASU_ONLY = "asu_only_not_symmetry_expanded"
LOCAL_GEOMETRY_STATUS_DERIVED = "asu_local_geometry_derived"
LOCAL_GEOMETRY_STATUS_COVERAGE_GAP = (
    "coverage_gap_insufficient_receptor_frame"
)

DISTANCE_MEMBERSHIP_ARITHMETIC_MODEL = (
    "ieee754_binary64_subtract_square_sum_sqrt_vs_binary64_cutoff"
)
RANK_NUMERICAL_DOMAIN_EXACT_BINARY64_RATIONAL = (
    "exact_rational_over_ieee754_binary64_coordinates"
)
FRAME_USABILITY_SCOPE_COUNT_AND_EXACT_AFFINE_RANK_ONLY = (
    "count_at_least_3_and_exact_affine_rank_at_least_2_only_"
    "numerical_conditioning_and_kabsch_fit_not_assessed"
)

BINARY64_DISPLAY_STATUS_AVAILABLE = "available"
BINARY64_DISPLAY_STATUS_OVERFLOW = "unavailable_binary64_overflow"
BINARY64_DISPLAY_OVERFLOW_REASON = (
    "exact_rational_magnitude_exceeds_ieee754_binary64_finite_range"
)

RECEPTOR_FRAME_STATUS_USABLE = "usable_noncollinear_frame"
RECEPTOR_FRAME_STATUS_INSUFFICIENT_COUNT = "insufficient_atom_count_below_3"
RECEPTOR_FRAME_STATUS_COINCIDENT_RANK_0 = "insufficient_coincident_rank_0"
RECEPTOR_FRAME_STATUS_COLLINEAR_RANK_1 = "insufficient_collinear_rank_1"
RECEPTOR_FRAME_STATUS_NOT_APPLICABLE_NO_LIGAND = (
    "not_applicable_no_selected_ligand"
)

METAL_ANCHOR_CONFORMER_STATUS_ELIGIBLE = (
    "eligible_in_active_conformer_population"
)
METAL_ANCHOR_CONFORMER_STATUS_EXCLUDED_SECONDARY_U07 = (
    "excluded_secondary_altloc_by_u07_occ_max_tie_a"
)
METAL_SITE_GEOMETRY_STATUS_DERIVED = "active_geometry_derived"
METAL_SITE_GEOMETRY_STATUS_UNAVAILABLE_SECONDARY_ANCHOR = (
    "unavailable_excluded_secondary_altloc_anchor"
)

B_SHELL_STATUS_POPULATED = "populated_nonzero_occupancy_denominator"
B_SHELL_STATUS_EMPTY = "empty_shell_zero_members"
B_SHELL_STATUS_ZERO_DENOMINATOR = "zero_occupancy_denominator"

CLASSIFICATION_AUTHORITY_SCOPE_RETAINED_EVIDENCE = (
    "reviewed_annotation_evidence_retained_not_independent_biological_truth"
)
METADATA_ARCHIVE_VERIFICATION_STATUS_UNASSESSED = "source_attested_unassessed"

CLASSIFICATION_STATUS_RESOLVED = "resolved_reviewed_annotations"
CLASSIFICATION_STATUS_UNRESOLVED = "unresolved_blocked"
SELECTION_STATUS_RESOLVED = "resolved_contract_bound"
SELECTION_STATUS_UNRESOLVED = "unresolved_blocked"

MIN_LIGAND_UNIQUE_HEAVY_ATOMS = 6
INNER_SPHERE_CUTOFF_A = float(CHECKMYMETAL_INNER_SPHERE_CUTOFF)
BINDING_POCKET_CUTOFF_A = 4.0
RECEPTOR_FRAME_CUTOFF_A = 10.0
RECEPTOR_KABSCH_BACKBONE_ATOM_NAMES: tuple[str, str, str] = ("N", "CA", "C")
SYMMETRY_EXPANSION_CUTOFF_A = 5.0
LOCAL_B_SHELL_CUTOFF_A = 4.0
MAP_RADIUS_D_MIN_SWITCH_A = 2.0
MAP_RADIUS_FIXED_BELOW_2A = 1.5
MAP_RADIUS_SCALE_AT_OR_ABOVE_2A = 0.75
REQUIRED_MAP_TYPES: tuple[str, str] = ("2mFo-DFc", "mFo-DFc")

MAP_RADIUS_BRANCH_BELOW_2A = "d_min_lt_2.0_fixed_1.5A"
MAP_RADIUS_BRANCH_AT_OR_ABOVE_2A = "d_min_ge_2.0_scaled_0.75_d_min"

CANONICAL_METAL_ELEMENTS: tuple[str, ...] = tuple(
    sorted(CHECKMYMETAL_CANONICAL.keys())
)
METAL_PROFILE_STATUS_CANONICAL = "canonical_checkmymetal_profile_bound"
METAL_PROFILE_STATUS_UNSUPPORTED = "unsupported_element_unscored_unavailable"

SUPPORTED_HETATM_ANNOTATION_CATEGORIES: tuple[str, ...] = (
    "polymer_residue",
    "polymer_modified_residue",
    "standalone_ligand",
    "small_heterogen_below_6_heavy_atoms",
    "crystallization_buffer",
    "cryoprotectant",
    "metal_site",
    "unresolved",
)
SUPPORTED_RESIDUE_ANNOTATION_CATEGORIES = SUPPORTED_HETATM_ANNOTATION_CATEGORIES

U11_FIXED_SELECTION_PARAMETERS: dict[str, Any] = {
    "min_ligand_unique_heavy_atoms": MIN_LIGAND_UNIQUE_HEAVY_ATOMS,
    "inner_sphere_cutoff_a": INNER_SPHERE_CUTOFF_A,
    "binding_pocket_cutoff_a": BINDING_POCKET_CUTOFF_A,
    "receptor_frame_cutoff_a": RECEPTOR_FRAME_CUTOFF_A,
    "receptor_kabsch_backbone_atom_names": list(
        RECEPTOR_KABSCH_BACKBONE_ATOM_NAMES
    ),
    "symmetry_expansion_cutoff_a": SYMMETRY_EXPANSION_CUTOFF_A,
    "local_b_shell_cutoff_a": LOCAL_B_SHELL_CUTOFF_A,
    "local_b_shell_exclude_hydrogens": True,
    "local_b_shell_weighting": "occupancy_weighted",
    "required_map_types": list(REQUIRED_MAP_TYPES),
}

U11_UNRESOLVED_CONVENTION_SLOTS: tuple[str, ...] = (
    "ligand_centroid_convention",
    "receptor_residue_distance_mode",
    "distance_boundary_operator",
    "solvent_and_other_hetatm_eligibility_policy",
    "symmetry_mate_inclusion_policy",
    "altloc_conformer_selection_policy",
    "flexible_terminal_tail_policy",
    "catalytic_and_hetatm_classification_authority",
)

SUPPORTED_SELECTION_CONVENTION_POLICIES: dict[str, tuple[str, ...]] = {
    "ligand_centroid_convention": (
        "unweighted_unique_heavy_atoms",
        "occupancy_weighted_heavy_atoms",
    ),
    "receptor_residue_distance_mode": (
        "any_heavy_atom_within_cutoff",
        "any_backbone_n_ca_c_within_cutoff",
        "residue_ca_within_cutoff",
        "residue_heavy_centroid_within_cutoff",
    ),
    "distance_boundary_operator": (
        "<",
        "<=",
        "lt",
        "le",
    ),
    "solvent_and_other_hetatm_eligibility_policy": (
        "exclude_water_and_other_hetatm",
        "include_water_exclude_other_hetatm",
        "include_water_and_other_hetatm",
    ),
    "symmetry_mate_inclusion_policy": (
        "asu_only",
        "include_symexp_within_5.0A",
    ),
    "altloc_conformer_selection_policy": (
        "retain_all_altlocs_with_u07_occ_max_tie_a_projection",
        "u07_occ_max_tie_a_primary_only",
    ),
    "flexible_terminal_tail_policy": (
        "reviewed_explicit_residue_selection",
    ),
    "catalytic_and_hetatm_classification_authority": (
        "reviewed_annotation_evidence_bound",
    ),
}

ANOMALOUS_STATUS_AVAILABLE = "available"
ANOMALOUS_STATUS_UNAVAILABLE = "unavailable"
ANOMALOUS_STATUSES: tuple[str, str] = (
    ANOMALOUS_STATUS_AVAILABLE,
    ANOMALOUS_STATUS_UNAVAILABLE,
)

_FORBIDDEN_SELECTION_OR_METADATA_TRUE_KEYS: tuple[str, ...] = (
    "prefreeze_ready",
    "biological_truth_independently_verified",
    "archive_truth_verified",
    "user_selected_for_future_trials",
    "maps_computed",
    "anomalous_peaks_computed",
    "u11_symmetry_expansion_complete",
    "symmetry_expansion_applied",
    "pose_rmsd_computed",
    "ligand_fit_performed",
    "exact_source_decimal_geometry_predicate",
)

_FORBIDDEN_AUTHORING_DERIVED_GEOMETRY_KEYS: tuple[str, ...] = (
    "local_geometry_contract_sha256",
    "local_geometry_sha256",
    "u07_conformer_projection_sha256",
    "modeled_metal_site_geometries",
    "metal_coordination_spheres",
    "metal_binding_pockets",
    "eligible_modeled_metal_site_count",
    "excluded_nonprimary_metal_site_count",
    "site_geometry_status",
    "anchor_conformer_eligible",
    "ligand_site_geometries",
    "ligand_binding_pockets",
    "ligand_b_factor_shells",
    "ligand_receptor_frames",
    "u07_conformer_projection",
    "occupancy_denominator",
    "occupancy_weighted_b_numerator",
    "coordinate_matrix_rank",
    "frame_usable",
    "all_receptor_frames_usable",
    "ligand_centroid_xyz",
    "binding_pocket_4a",
    "local_b_factor_shell_4a",
    "receptor_kabsch_frame_10a",
)


def _assert_no_forged_selection_or_metadata_node(
    node: Any,
    *,
    context: str,
    depth: int,
    active_ids: set[int],
) -> None:
    if depth > _MAX_GUARD_NESTING_DEPTH:
        raise ValueError(
            f"{context} exceeds maximum supported nesting depth "
            f"({_MAX_GUARD_NESTING_DEPTH})."
        )
    if node is None or isinstance(node, (bool, int, float, str, bytes, bytearray)):
        return
    node_id = id(node)
    if node_id in active_ids:
        raise ValueError(f"{context} contains a cyclic container reference.")

    if isinstance(node, Mapping):
        active_ids.add(node_id)
        try:
            for false_key in _FORBIDDEN_SELECTION_OR_METADATA_TRUE_KEYS:
                if false_key in node:
                    val = node[false_key]
                    if not isinstance(val, bool) or val is not False:
                        raise ValueError(
                            f"{context} cannot assert {false_key}={val!r}; "
                            f"must be False."
                        )
            if "metadata_archive_verification_status" in node:
                m_status = node["metadata_archive_verification_status"]
                if (
                    not isinstance(m_status, str)
                    or m_status != METADATA_ARCHIVE_VERIFICATION_STATUS_UNASSESSED
                ):
                    raise ValueError(
                        f"{context} cannot set metadata_archive_verification_status="
                        f"{m_status!r}; must be "
                        f"{METADATA_ARCHIVE_VERIFICATION_STATUS_UNASSESSED!r}."
                    )
            if "classification_authority_scope" in node:
                c_scope = node["classification_authority_scope"]
                if (
                    not isinstance(c_scope, str)
                    or c_scope != CLASSIFICATION_AUTHORITY_SCOPE_RETAINED_EVIDENCE
                ):
                    raise ValueError(
                        f"{context} cannot set classification_authority_scope="
                        f"{c_scope!r}; must be "
                        f"{CLASSIFICATION_AUTHORITY_SCOPE_RETAINED_EVIDENCE!r}."
                    )
            if "membership_coordinate_scope" in node:
                m_coord_scope = node["membership_coordinate_scope"]
                if (
                    not isinstance(m_coord_scope, str)
                    or m_coord_scope != LOCAL_GEOMETRY_COORDINATE_SCOPE_ASU_ONLY
                ):
                    raise ValueError(
                        f"{context} cannot set membership_coordinate_scope="
                        f"{m_coord_scope!r}; must be "
                        f"{LOCAL_GEOMETRY_COORDINATE_SCOPE_ASU_ONLY!r}."
                    )
            for k, v in node.items():
                child_ctx = (
                    f"{context}.{k}" if isinstance(k, str) else f"{context}[{k!r}]"
                )
                _assert_no_forged_selection_or_metadata_node(
                    v,
                    context=child_ctx,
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
                _assert_no_forged_selection_or_metadata_node(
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
                _assert_no_forged_selection_or_metadata_node(
                    item,
                    context=f"{context}[{idx}]",
                    depth=depth + 1,
                    active_ids=active_ids,
                )
        finally:
            active_ids.remove(node_id)
        return


def _assert_no_forged_selection_or_metadata_claims(
    mapping: Mapping[str, Any],
    *,
    context: str,
) -> None:
    assert_no_forged_status_claims(mapping, context=context)
    _assert_no_forged_selection_or_metadata_node(
        mapping,
        context=context,
        depth=0,
        active_ids=set(),
    )


def _parse_json_document_or_mapping(
    document: Any,
    *,
    field_name: str,
) -> tuple[dict[str, Any], str]:
    """Parse raw UTF-8 JSON bytes or a strict Mapping and return ``(parsed_dict, document_sha256)``."""
    if isinstance(document, bytes):
        raw_sha = sha256_bytes(document, field_name=field_name)
        parsed = parse_strict_json_bytes(document, field_name=field_name)
        _assert_no_forged_selection_or_metadata_claims(
            parsed, context=field_name
        )
        return (parsed, raw_sha)
    if isinstance(document, Mapping):
        _assert_no_forged_selection_or_metadata_claims(
            document, context=field_name
        )
        copied = copy.deepcopy(dict(document))
        doc_sha = canonical_json_sha256(copied)
        return (copied, doc_sha)
    raise ValueError(
        f"{field_name} must be raw UTF-8 JSON bytes or a mapping, got "
        f"{type(document).__name__}."
    )


def validate_residue_identity_selector(
    selector: Any,
    *,
    field_name: str = "residue_selector",
) -> ResidueIdentityKey:
    """Validate an exact 5-tuple residue selector ``(model_num, chain_id, resseq, icode, resname)``."""
    if isinstance(selector, Mapping):
        for req_k in ("model_num", "chain_id", "resseq", "icode", "resname"):
            if req_k not in selector:
                raise ValueError(
                    f"{field_name} mapping is missing required key {req_k!r}; "
                    f"partial/first-match residue selectors are forbidden."
                )
        raw_model = selector.get("model_num")
        raw_chain = selector.get("chain_id")
        raw_resseq = selector.get("resseq")
        raw_icode = selector.get("icode")
        raw_resname = selector.get("resname")
    elif isinstance(selector, (list, tuple)) and len(selector) == 5:
        raw_model, raw_chain, raw_resseq, raw_icode, raw_resname = selector
    else:
        raise ValueError(
            f"{field_name} must be a 5-element [model_num, chain_id, resseq, icode, resname] "
            f"sequence or mapping, got {selector!r}."
        )

    model_num = validate_strict_int(
        raw_model, field_name=f"{field_name}.model_num", min_value=1
    )
    chain_id = normalize_pdb_blank_or_token(
        raw_chain, field_name=f"{field_name}.chain_id", max_length=4
    )
    resseq = validate_strict_int(
        raw_resseq, field_name=f"{field_name}.resseq"
    )
    icode = normalize_pdb_blank_or_token(
        raw_icode, field_name=f"{field_name}.icode", max_length=1
    )
    resname = validate_non_empty_str(
        raw_resname, field_name=f"{field_name}.resname"
    )
    if len(resname) > 3 or _TOKEN_ASCII_RE.fullmatch(resname) is None:
        raise ValueError(
            f"{field_name}.resname must be a 1..3 character ASCII token, got {resname!r}."
        )
    return (model_num, chain_id, resseq, icode, resname)


def validate_atom_identity_selector(
    selector: Any,
    *,
    field_name: str = "atom_selector",
) -> AtomIdentityKey:
    """Validate an exact 7-tuple atom selector ``(model_num, chain_id, resseq, icode, resname, atom_name, altloc)``."""
    if isinstance(selector, Mapping):
        for req_k in (
            "model_num",
            "chain_id",
            "resseq",
            "icode",
            "resname",
            "atom_name",
            "altloc",
        ):
            if req_k not in selector:
                raise ValueError(
                    f"{field_name} mapping is missing required key {req_k!r}; "
                    f"partial/first-match atom selectors are forbidden."
                )
        raw_model = selector.get("model_num")
        raw_chain = selector.get("chain_id")
        raw_resseq = selector.get("resseq")
        raw_icode = selector.get("icode")
        raw_resname = selector.get("resname")
        raw_atom = selector.get("atom_name")
        raw_altloc = selector.get("altloc")
    elif isinstance(selector, (list, tuple)) and len(selector) == 7:
        (
            raw_model,
            raw_chain,
            raw_resseq,
            raw_icode,
            raw_resname,
            raw_atom,
            raw_altloc,
        ) = selector
    else:
        raise ValueError(
            f"{field_name} must be a 7-element [model_num, chain_id, resseq, icode, "
            f"resname, atom_name, altloc] sequence or mapping, got {selector!r}."
        )

    res_key = validate_residue_identity_selector(
        [raw_model, raw_chain, raw_resseq, raw_icode, raw_resname],
        field_name=field_name,
    )
    atom_name = validate_non_empty_str(
        raw_atom, field_name=f"{field_name}.atom_name"
    )
    if len(atom_name) > 4 or _TOKEN_ASCII_RE.fullmatch(atom_name) is None:
        raise ValueError(
            f"{field_name}.atom_name must be a 1..4 character ASCII token, got {atom_name!r}."
        )
    altloc = normalize_pdb_blank_or_token(
        raw_altloc, field_name=f"{field_name}.altloc", max_length=1
    )
    return (
        res_key[0],
        res_key[1],
        res_key[2],
        res_key[3],
        res_key[4],
        atom_name,
        altloc,
    )


def _index_verified_inventory(
    verified_inventory: Mapping[str, Any],
) -> tuple[
    dict[AtomIdentityKey, dict[str, Any]],
    dict[ResidueIdentityKey, list[dict[str, Any]]],
    dict[ResidueIdentityKey, str],
]:
    atoms_by_key: dict[AtomIdentityKey, dict[str, Any]] = {}
    residues_by_key: dict[ResidueIdentityKey, list[dict[str, Any]]] = {}
    residue_record_categories: dict[ResidueIdentityKey, str] = {}

    for atom in verified_inventory["atoms"]:
        a_key: AtomIdentityKey = (
            atom["model_num"],
            atom["chain_id"],
            atom["resseq"],
            atom["icode"],
            atom["resname"],
            atom["atom_name"],
            atom["altloc"],
        )
        r_key: ResidueIdentityKey = a_key[:5]
        atoms_by_key[a_key] = atom
        residues_by_key.setdefault(r_key, []).append(atom)
        residue_record_categories[r_key] = atom["pdb_record_category"]

    for r_key in residues_by_key:
        residues_by_key[r_key].sort(
            key=lambda a: (
                a["model_num"],
                a["chain_id"],
                a["resseq"],
                a["icode"],
                a["resname"],
                a["atom_name"],
                a["altloc"],
            )
        )

    return (atoms_by_key, residues_by_key, residue_record_categories)


def classify_parent_atom_inventory(
    inventory_record: Mapping[str, Any],
    annotation_document: Any,
    *,
    parent_model_bytes: bytes | None = None,
    require_parent_bytes_verified: bool = True,
    expected_annotation_document_sha256: str | None = None,
    expected_classification_contract_sha256: str | None = None,
    expected_target_id: str | None = None,
    expected_parent_model_sha256: str | None = None,
    expected_inventory_sha256: str | None = None,
) -> dict[str, Any]:
    """Validate a reviewed biological/heterogen/metal classification contract against a verified parent inventory."""
    verified_inv = verify_parent_atom_inventory_record(
        inventory_record,
        parent_model_bytes=parent_model_bytes,
        require_parent_bytes_verified=require_parent_bytes_verified,
    )
    ann_doc, ann_doc_sha = _parse_json_document_or_mapping(
        annotation_document,
        field_name="annotation_document",
    )
    for forbidden_own_digest in (
        "annotation_document_sha256",
        "classification_contract_sha256",
    ):
        if forbidden_own_digest in ann_doc:
            raise ValueError(
                f"annotation_document.{forbidden_own_digest} is reserved for returned "
                f"classification receipts and cannot be embedded in an authoring "
                f"annotation_document; supply expected_{forbidden_own_digest} instead."
            )
    for forbidden_geom_key in _FORBIDDEN_AUTHORING_DERIVED_GEOMETRY_KEYS:
        if forbidden_geom_key in ann_doc:
            raise ValueError(
                f"annotation_document.{forbidden_geom_key} is a derived geometry "
                f"field and cannot be supplied as caller-computed authority."
            )
    _verify_required_expected_sha256(
        ann_doc_sha,
        expected_annotation_document_sha256,
        field_name="expected_annotation_document_sha256",
    )

    if (
        validate_non_empty_str(
            ann_doc.get("schema"), field_name="annotation_document.schema"
        )
        != INVENTORY_CLASSIFICATION_ANNOTATION_SCHEMA
    ):
        raise ValueError(
            f"annotation_document.schema must be "
            f"{INVENTORY_CLASSIFICATION_ANNOTATION_SCHEMA!r}, got {ann_doc.get('schema')!r}."
        )
    contract_version = validate_non_empty_str(
        ann_doc.get("contract_version"),
        field_name="annotation_document.contract_version",
    )
    target_id = validate_non_empty_str(
        ann_doc.get("target_id"),
        field_name="annotation_document.target_id",
    )
    if expected_target_id is not None:
        checked_exp_target = validate_non_empty_str(
            expected_target_id, field_name="expected_target_id"
        )
        if target_id != checked_exp_target:
            raise ValueError(
                f"annotation_document.target_id mismatch: expected {checked_exp_target!r}, "
                f"got {target_id!r}."
            )

    doc_parent_sha = validate_sha256(
        ann_doc.get("parent_model_sha256"),
        field_name="annotation_document.parent_model_sha256",
    )
    if doc_parent_sha != verified_inv["parent_model_sha256"]:
        raise ValueError(
            f"annotation_document.parent_model_sha256 ({doc_parent_sha}) does not match "
            f"verified inventory parent_model_sha256 ({verified_inv['parent_model_sha256']})."
        )
    _verify_required_expected_sha256(
        doc_parent_sha,
        expected_parent_model_sha256,
        field_name="expected_parent_model_sha256",
    )

    doc_inv_sha = validate_sha256(
        ann_doc.get("inventory_sha256"),
        field_name="annotation_document.inventory_sha256",
    )
    if doc_inv_sha != verified_inv["inventory_sha256"]:
        raise ValueError(
            f"annotation_document.inventory_sha256 ({doc_inv_sha}) does not match "
            f"verified inventory_sha256 ({verified_inv['inventory_sha256']})."
        )
    _verify_required_expected_sha256(
        doc_inv_sha,
        expected_inventory_sha256,
        field_name="expected_inventory_sha256",
    )

    reviewer_note = validate_non_empty_str(
        ann_doc.get("review_citation"),
        field_name="annotation_document.review_citation",
    )
    synthetic_example_only = validate_strict_bool(
        ann_doc.get("synthetic_example_only", True),
        field_name="annotation_document.synthetic_example_only",
    )

    atoms_by_key, residues_by_key, residue_categories = _index_verified_inventory(
        verified_inv
    )

    raw_attested_poly = ann_doc.get("attested_polymer_residue_keys")
    attested_polymer_set: set[ResidueIdentityKey] = set()
    polymer_attestation_note: str | None = None
    if raw_attested_poly is not None:
        if not isinstance(raw_attested_poly, Sequence) or isinstance(
            raw_attested_poly, (str, bytes, bytearray)
        ):
            raise ValueError(
                "annotation_document.attested_polymer_residue_keys must be a sequence of residue selectors."
            )
        if len(raw_attested_poly) > 0:
            polymer_attestation_note = validate_non_empty_str(
                ann_doc.get("polymer_attestation_citation"),
                field_name="annotation_document.polymer_attestation_citation",
            )
        for idx, raw_pk in enumerate(raw_attested_poly):
            p_ctx = f"annotation_document.attested_polymer_residue_keys[{idx}]"
            p_key = validate_residue_identity_selector(raw_pk, field_name=p_ctx)
            if p_key in attested_polymer_set:
                raise ValueError(
                    f"Duplicate residue selector {p_key} in {p_ctx}."
                )
            if p_key not in residues_by_key:
                raise ValueError(
                    f"{p_ctx} references unknown/stale residue {p_key} not present "
                    f"in the verified parent atom inventory."
                )
            if residue_categories[p_key] == PDB_RECORD_CATEGORY_WATER_HETATM:
                raise ValueError(
                    f"{p_ctx} cannot attest water residue {p_key} as a polymer residue."
                )
            if residue_categories[p_key] != PDB_RECORD_CATEGORY_ATOM:
                raise ValueError(
                    f"{p_ctx} residue {p_key} is not an ATOM-record residue; "
                    f"modified HETATM polymer residues must be annotated in "
                    f"residue_annotations with classification='polymer_modified_residue'."
                )
            attested_polymer_set.add(p_key)

    raw_annotations = ann_doc.get("residue_annotations")
    if not isinstance(raw_annotations, Sequence) or isinstance(
        raw_annotations, (str, bytes, bytearray)
    ):
        raise ValueError(
            "annotation_document.residue_annotations must be a sequence of residue annotation mappings."
        )

    annotations_by_residue: dict[ResidueIdentityKey, dict[str, Any]] = {}
    for idx, entry in enumerate(raw_annotations):
        ctx = f"annotation_document.residue_annotations[{idx}]"
        if not isinstance(entry, Mapping):
            raise ValueError(f"{ctx} must be a mapping.")
        r_key = validate_residue_identity_selector(
            entry.get("residue_key", entry),
            field_name=f"{ctx}.residue_key",
        )
        if r_key in annotations_by_residue:
            raise ValueError(
                f"Duplicate residue annotation for {r_key} in {ctx}."
            )
        if r_key not in residues_by_key:
            raise ValueError(
                f"{ctx} references unknown/stale residue {r_key} not present in "
                f"the verified parent atom inventory."
            )
        if "atom_identity_keys" in entry and entry["atom_identity_keys"] is not None:
            raw_a_keys = entry["atom_identity_keys"]
            if (
                not isinstance(raw_a_keys, Sequence)
                or isinstance(raw_a_keys, (str, bytes, bytearray))
                or len(raw_a_keys) == 0
            ):
                raise ValueError(
                    f"{ctx}.atom_identity_keys must be a non-empty sequence when supplied."
                )
            seen_a_keys: set[AtomIdentityKey] = set()
            for a_idx, raw_a in enumerate(raw_a_keys):
                a_key = validate_atom_identity_selector(
                    raw_a, field_name=f"{ctx}.atom_identity_keys[{a_idx}]"
                )
                if a_key in seen_a_keys:
                    raise ValueError(
                        f"Duplicate atom selector {a_key} in {ctx}.atom_identity_keys."
                    )
                if a_key[:5] != r_key:
                    raise ValueError(
                        f"{ctx}.atom_identity_keys[{a_idx}] {a_key} does not belong "
                        f"to residue {r_key}."
                    )
                if a_key not in atoms_by_key:
                    raise ValueError(
                        f"{ctx}.atom_identity_keys[{a_idx}] references unknown/stale "
                        f"atom {a_key} not present in parent inventory."
                    )
                seen_a_keys.add(a_key)
        annotations_by_residue[r_key] = dict(entry)

    # Disallow annotating water residues as non-water heterogens or polymer residues.
    for r_key, ann_entry in sorted(annotations_by_residue.items()):
        rec_cat = residue_categories[r_key]
        cls_val = validate_non_empty_str(
            ann_entry.get("classification"),
            field_name=f"residue_annotations[{r_key}].classification",
        )
        if rec_cat == PDB_RECORD_CATEGORY_WATER_HETATM:
            raise ValueError(
                f"Water residue {r_key} cannot carry a non-water heterogen annotation "
                f"({cls_val!r}); water is unconditionally excluded from non-water ligands."
            )
        if r_key in attested_polymer_set and cls_val != "polymer_residue":
            raise ValueError(
                f"Contradictory attribution for ATOM residue {r_key}: residue_annotations "
                f"classification {cls_val!r} contradicts attested_polymer_residue_keys."
            )

    raw_atom_record_residue_keys: list[list[Any]] = []
    atom_record_classifications: list[dict[str, Any]] = []
    attested_atom_polymer_residue_keys: list[list[Any]] = []
    nonpolymer_atom_record_residue_keys: list[list[Any]] = []
    unresolved_atom_record_residues: list[dict[str, Any]] = []

    polymer_residue_keys: list[list[Any]] = []
    modified_polymer_hetatm_keys: list[list[Any]] = []
    nonwater_hetatm_classifications: list[dict[str, Any]] = []
    selected_ligand_residues: list[dict[str, Any]] = []
    excluded_nonwater_hetatm_residues: list[dict[str, Any]] = []
    unresolved_hetatm_residues: list[dict[str, Any]] = []

    for r_key in sorted(residues_by_key.keys()):
        rec_cat = residue_categories[r_key]
        if rec_cat == PDB_RECORD_CATEGORY_WATER_HETATM:
            continue

        res_atoms = residues_by_key[r_key]
        heavy_atoms = [a for a in res_atoms if not a["is_hydrogen"]]
        unique_heavy_names = sorted({a["atom_name"] for a in heavy_atoms})
        unique_heavy_count = len(unique_heavy_names)
        metal_atoms = [a for a in res_atoms if a["is_metal"]]
        is_monoatomic_metal = (
            unique_heavy_count == 1
            and len(metal_atoms) == len(heavy_atoms)
            and len(metal_atoms) >= 1
        )
        observed_elements = sorted({a["element"] for a in res_atoms})
        is_atom_record = rec_cat == PDB_RECORD_CATEGORY_ATOM
        if is_atom_record:
            raw_atom_record_residue_keys.append(list(r_key))

        ann_entry = annotations_by_residue.get(r_key)
        if ann_entry is None:
            if is_atom_record:
                if r_key in attested_polymer_set:
                    cls_name = "polymer_residue"
                    ann_entry = {
                        "classification": "polymer_residue",
                        "evidence_note": polymer_attestation_note,
                    }
                else:
                    unresolved_atom_rec = {
                        "residue_identity_key": list(r_key),
                        "pdb_record_category": PDB_RECORD_CATEGORY_ATOM,
                        "unique_heavy_atom_count": unique_heavy_count,
                        "unique_heavy_atom_names": unique_heavy_names,
                        "observed_elements": observed_elements,
                        "classification": "unresolved",
                        "biological_polymer_membership": None,
                        "ligand_selection_status": "unresolved",
                        "unresolved_reason": (
                            f"ATOM-coded residue {list(r_key)} is missing reviewed polymer "
                            f"attestation or residue classification annotation; raw ATOM "
                            f"record marker alone does not establish biological polymer membership."
                        ),
                    }
                    atom_record_classifications.append(unresolved_atom_rec)
                    unresolved_atom_record_residues.append(unresolved_atom_rec)
                    continue
            else:
                if is_monoatomic_metal:
                    cls_name = "metal_site"
                    ann_entry = {
                        "classification": "metal_site",
                        "evidence_note": "Modeled single-heavy-atom metal ion from parent inventory.",
                    }
                else:
                    unresolved_rec = {
                        "residue_identity_key": list(r_key),
                        "pdb_record_category": PDB_RECORD_CATEGORY_NONWATER_HETATM,
                        "unique_heavy_atom_count": unique_heavy_count,
                        "unique_heavy_atom_names": unique_heavy_names,
                        "observed_elements": observed_elements,
                        "classification": "unresolved",
                        "biological_polymer_membership": None,
                        "ligand_selection_status": "unresolved",
                        "unresolved_reason": (
                            f"Non-water HETATM residue {list(r_key)} is missing a reviewed "
                            f"classification annotation."
                        ),
                    }
                    nonwater_hetatm_classifications.append(unresolved_rec)
                    unresolved_hetatm_residues.append(unresolved_rec)
                    continue
        else:
            cls_name = validate_non_empty_str(
                ann_entry.get("classification"),
                field_name=f"residue_annotations[{r_key}].classification",
            )
            if cls_name not in SUPPORTED_HETATM_ANNOTATION_CATEGORIES:
                raise ValueError(
                    f"Unsupported classification {cls_name!r} for residue {r_key}; "
                    f"must be one of {SUPPORTED_HETATM_ANNOTATION_CATEGORIES}."
                )

        if "declared_unique_heavy_atom_count" in ann_entry and (
            ann_entry["declared_unique_heavy_atom_count"] is not None
        ):
            decl_heavy = validate_strict_int(
                ann_entry.get("declared_unique_heavy_atom_count"),
                field_name=f"residue_annotations[{r_key}].declared_unique_heavy_atom_count",
                min_value=0,
            )
            if decl_heavy != unique_heavy_count:
                raise ValueError(
                    f"declared_unique_heavy_atom_count={decl_heavy} for {r_key} "
                    f"disagrees with recomputed unique_heavy_atom_count={unique_heavy_count}."
                )

        if cls_name == "unresolved":
            u_reason = validate_non_empty_str(
                ann_entry.get("unresolved_reason"),
                field_name=f"residue_annotations[{r_key}].unresolved_reason",
            )
            unresolved_rec = {
                "residue_identity_key": list(r_key),
                "pdb_record_category": rec_cat,
                "unique_heavy_atom_count": unique_heavy_count,
                "unique_heavy_atom_names": unique_heavy_names,
                "observed_elements": observed_elements,
                "classification": "unresolved",
                "biological_polymer_membership": None,
                "ligand_selection_status": "unresolved",
                "unresolved_reason": u_reason,
            }
            if is_atom_record:
                atom_record_classifications.append(unresolved_rec)
                unresolved_atom_record_residues.append(unresolved_rec)
            else:
                nonwater_hetatm_classifications.append(unresolved_rec)
                unresolved_hetatm_residues.append(unresolved_rec)
            continue

        if cls_name == "polymer_residue":
            if not is_atom_record:
                raise ValueError(
                    f"Non-water HETATM residue {r_key} cannot use classification='polymer_residue'; "
                    f"use 'polymer_modified_residue' for modified polymer HETATM residues."
                )
            if is_monoatomic_metal:
                raise ValueError(
                    f"Single-atom metal residue {r_key} cannot be classified as 'polymer_residue'."
                )
            fallback_poly_note = (
                polymer_attestation_note
                if r_key in attested_polymer_set
                else None
            )
            ev_note = validate_non_empty_str(
                ann_entry.get(
                    "evidence_note",
                    ann_entry.get("review_citation", fallback_poly_note),
                ),
                field_name=f"residue_annotations[{r_key}].evidence_note",
            )
            polymer_residue_keys.append(list(r_key))
            attested_atom_polymer_residue_keys.append(list(r_key))
            cls_rec = {
                "residue_identity_key": list(r_key),
                "pdb_record_category": PDB_RECORD_CATEGORY_ATOM,
                "unique_heavy_atom_count": unique_heavy_count,
                "unique_heavy_atom_names": unique_heavy_names,
                "observed_elements": observed_elements,
                "classification": "polymer_residue",
                "biological_polymer_membership": True,
                "ligand_selection_status": "excluded_polymer_residue",
                "exclusion_reason": "attested_polymer_residue_not_standalone_ligand",
                "evidence_note": ev_note,
            }
            atom_record_classifications.append(cls_rec)
            continue

        if cls_name == "polymer_modified_residue":
            if is_atom_record:
                raise ValueError(
                    f"ATOM-coded residue {r_key} must use classification='polymer_residue' "
                    f"(or attested_polymer_residue_keys), not 'polymer_modified_residue'."
                )
            if is_monoatomic_metal:
                raise ValueError(
                    f"Single-atom metal residue {r_key} cannot be classified as "
                    f"'polymer_modified_residue'."
                )
            ev_note = validate_non_empty_str(
                ann_entry.get("evidence_note", ann_entry.get("review_citation")),
                field_name=f"residue_annotations[{r_key}].evidence_note",
            )
            polymer_residue_keys.append(list(r_key))
            modified_polymer_hetatm_keys.append(list(r_key))
            cls_rec = {
                "residue_identity_key": list(r_key),
                "pdb_record_category": PDB_RECORD_CATEGORY_NONWATER_HETATM,
                "unique_heavy_atom_count": unique_heavy_count,
                "unique_heavy_atom_names": unique_heavy_names,
                "observed_elements": observed_elements,
                "classification": "polymer_modified_residue",
                "biological_polymer_membership": True,
                "ligand_selection_status": "excluded_modified_polymer_residue",
                "exclusion_reason": "modified_polymer_residue_in_chain_not_standalone_ligand",
                "evidence_note": ev_note,
            }
            nonwater_hetatm_classifications.append(cls_rec)
            excluded_nonwater_hetatm_residues.append(cls_rec)
            continue

        # Any non-polymer classification on an ATOM-coded residue requires explicit evidence_note
        # (or catalytic_evidence_citation when catalytic_override=True).
        atom_nonpoly_ev_note: str | None = None
        if is_atom_record:
            atom_nonpoly_ev_note = validate_non_empty_str(
                ann_entry.get(
                    "evidence_note", ann_entry.get("catalytic_evidence_citation")
                ),
                field_name=f"residue_annotations[{r_key}].evidence_note",
            )
            nonpolymer_atom_record_residue_keys.append(list(r_key))

        if cls_name == "metal_site":
            if not metal_atoms:
                raise ValueError(
                    f"Residue {r_key} is annotated as 'metal_site' but contains no "
                    f"modeled metal atoms in the parent inventory."
                )
            if not is_monoatomic_metal:
                raise ValueError(
                    f"Residue {r_key} has unique_heavy_atom_count={unique_heavy_count} "
                    f"(heavy_atoms={unique_heavy_names}) and is not a monoatomic metal ion; "
                    f"classification='metal_site' is restricted to monoatomic metal residues "
                    f"so multi-atom metal-bearing heterogens are not omitted from U11 ligand evaluation."
                )
            cls_rec = {
                "residue_identity_key": list(r_key),
                "pdb_record_category": rec_cat,
                "unique_heavy_atom_count": unique_heavy_count,
                "unique_heavy_atom_names": unique_heavy_names,
                "observed_elements": observed_elements,
                "classification": "metal_site",
                "biological_polymer_membership": False,
                "ligand_selection_status": "retained_in_modeled_metal_sites",
                "exclusion_reason": None,
            }
            if atom_nonpoly_ev_note is not None:
                cls_rec["evidence_note"] = atom_nonpoly_ev_note
                atom_record_classifications.append(cls_rec)
            else:
                nonwater_hetatm_classifications.append(cls_rec)
            continue

        if cls_name == "small_heterogen_below_6_heavy_atoms":
            if is_monoatomic_metal:
                raise ValueError(
                    f"Monoatomic metal residue {r_key} must be classified as "
                    f"'metal_site' (or 'unresolved'), not 'small_heterogen_below_6_heavy_atoms'."
                )
            if unique_heavy_count >= MIN_LIGAND_UNIQUE_HEAVY_ATOMS:
                raise ValueError(
                    f"Residue {r_key} has unique_heavy_atom_count={unique_heavy_count} >= "
                    f"{MIN_LIGAND_UNIQUE_HEAVY_ATOMS} and cannot be classified as "
                    f"'small_heterogen_below_6_heavy_atoms'."
                )
            cls_rec = {
                "residue_identity_key": list(r_key),
                "pdb_record_category": rec_cat,
                "unique_heavy_atom_count": unique_heavy_count,
                "unique_heavy_atom_names": unique_heavy_names,
                "observed_elements": observed_elements,
                "classification": "small_heterogen_below_6_heavy_atoms",
                "biological_polymer_membership": False,
                "ligand_selection_status": "excluded_below_6_heavy_atoms",
                "exclusion_reason": (
                    f"unique_heavy_atom_count={unique_heavy_count} is below U11 "
                    f"minimum of {MIN_LIGAND_UNIQUE_HEAVY_ATOMS}"
                ),
            }
            if atom_nonpoly_ev_note is not None:
                cls_rec["evidence_note"] = atom_nonpoly_ev_note
                atom_record_classifications.append(cls_rec)
            else:
                nonwater_hetatm_classifications.append(cls_rec)
                excluded_nonwater_hetatm_residues.append(cls_rec)
            continue

        if cls_name == "standalone_ligand":
            if is_monoatomic_metal:
                raise ValueError(
                    f"Monoatomic metal residue {r_key} must be classified as "
                    f"'metal_site', not 'standalone_ligand'."
                )
            if "catalytic_override" in ann_entry and validate_strict_bool(
                ann_entry.get("catalytic_override"),
                field_name=f"residue_annotations[{r_key}].catalytic_override",
            ):
                raise ValueError(
                    f"Residue {r_key} classified as 'standalone_ligand' cannot set "
                    f"catalytic_override=True (catalytic_override applies only to "
                    f"'crystallization_buffer' or 'cryoprotectant')."
                )
            if unique_heavy_count < MIN_LIGAND_UNIQUE_HEAVY_ATOMS:
                if ann_entry.get("expected_included") is True:
                    raise ValueError(
                        f"Residue {r_key} has unique_heavy_atom_count={unique_heavy_count} "
                        f"< {MIN_LIGAND_UNIQUE_HEAVY_ATOMS} and cannot be included as a "
                        f"U11 ligand."
                    )
                cls_rec = {
                    "residue_identity_key": list(r_key),
                    "pdb_record_category": rec_cat,
                    "unique_heavy_atom_count": unique_heavy_count,
                    "unique_heavy_atom_names": unique_heavy_names,
                    "observed_elements": observed_elements,
                    "classification": "small_heterogen_below_6_heavy_atoms",
                    "biological_polymer_membership": False,
                    "ligand_selection_status": "excluded_below_6_heavy_atoms",
                    "exclusion_reason": (
                        f"unique_heavy_atom_count={unique_heavy_count} is below U11 "
                        f"minimum of {MIN_LIGAND_UNIQUE_HEAVY_ATOMS}"
                    ),
                }
                if atom_nonpoly_ev_note is not None:
                    cls_rec["evidence_note"] = atom_nonpoly_ev_note
                    atom_record_classifications.append(cls_rec)
                else:
                    nonwater_hetatm_classifications.append(cls_rec)
                    excluded_nonwater_hetatm_residues.append(cls_rec)
            else:
                if ann_entry.get("expected_included") is False:
                    raise ValueError(
                        f"Residue {r_key} has >= 6 heavy atoms and classification "
                        f"'standalone_ligand', contradicting expected_included=False."
                    )
                cls_rec = {
                    "residue_identity_key": list(r_key),
                    "pdb_record_category": rec_cat,
                    "unique_heavy_atom_count": unique_heavy_count,
                    "unique_heavy_atom_names": unique_heavy_names,
                    "observed_elements": observed_elements,
                    "classification": "standalone_ligand",
                    "biological_polymer_membership": False,
                    "ligand_selection_status": "included_ligand",
                    "exclusion_reason": None,
                }
                if atom_nonpoly_ev_note is not None:
                    cls_rec["evidence_note"] = atom_nonpoly_ev_note
                    atom_record_classifications.append(cls_rec)
                else:
                    nonwater_hetatm_classifications.append(cls_rec)
                selected_ligand_residues.append(cls_rec)
            continue

        # cls_name in ("crystallization_buffer", "cryoprotectant")
        if is_monoatomic_metal:
            raise ValueError(
                f"Monoatomic metal residue {r_key} must be classified as "
                f"'metal_site' (or 'unresolved'), not {cls_name!r}."
            )
        catalytic_override = validate_strict_bool(
            ann_entry.get("catalytic_override", False),
            field_name=f"residue_annotations[{r_key}].catalytic_override",
        )
        if not catalytic_override:
            if (
                ann_entry.get("catalytic_evidence_sha256") is not None
                or ann_entry.get("catalytic_evidence_citation") is not None
            ):
                raise ValueError(
                    f"Residue {r_key} has catalytic_override=False but supplies "
                    f"catalytic_evidence fields (contradictory annotation)."
                )
            cls_rec = {
                "residue_identity_key": list(r_key),
                "pdb_record_category": rec_cat,
                "unique_heavy_atom_count": unique_heavy_count,
                "unique_heavy_atom_names": unique_heavy_names,
                "observed_elements": observed_elements,
                "classification": cls_name,
                "biological_polymer_membership": False,
                "catalytic_override": False,
                "ligand_selection_status": f"excluded_{cls_name}",
                "exclusion_reason": f"{cls_name}_excluded_without_catalytic_override",
            }
            if atom_nonpoly_ev_note is not None:
                cls_rec["evidence_note"] = atom_nonpoly_ev_note
                atom_record_classifications.append(cls_rec)
            else:
                nonwater_hetatm_classifications.append(cls_rec)
                excluded_nonwater_hetatm_residues.append(cls_rec)
        else:
            if unique_heavy_count < MIN_LIGAND_UNIQUE_HEAVY_ATOMS:
                raise ValueError(
                    f"Residue {r_key} ({cls_name} with catalytic_override=True) has "
                    f"unique_heavy_atom_count={unique_heavy_count} < "
                    f"{MIN_LIGAND_UNIQUE_HEAVY_ATOMS} and cannot be included."
                )
            cat_citation = validate_non_empty_str(
                ann_entry.get("catalytic_evidence_citation"),
                field_name=f"residue_annotations[{r_key}].catalytic_evidence_citation",
            )
            cat_sha = validate_sha256(
                ann_entry.get("catalytic_evidence_sha256"),
                field_name=f"residue_annotations[{r_key}].catalytic_evidence_sha256",
            )
            cls_rec = {
                "residue_identity_key": list(r_key),
                "pdb_record_category": rec_cat,
                "unique_heavy_atom_count": unique_heavy_count,
                "unique_heavy_atom_names": unique_heavy_names,
                "observed_elements": observed_elements,
                "classification": cls_name,
                "biological_polymer_membership": False,
                "catalytic_override": True,
                "catalytic_evidence_citation": cat_citation,
                "catalytic_evidence_sha256": cat_sha,
                "catalytic_authority_scope": (
                    CLASSIFICATION_AUTHORITY_SCOPE_RETAINED_EVIDENCE
                ),
                "ligand_selection_status": "included_catalytic_override_ligand",
                "exclusion_reason": None,
            }
            if atom_nonpoly_ev_note is not None:
                cls_rec["evidence_note"] = atom_nonpoly_ev_note
                atom_record_classifications.append(cls_rec)
            else:
                nonwater_hetatm_classifications.append(cls_rec)
            selected_ligand_residues.append(cls_rec)

    raw_atom_record_residue_keys.sort()
    attested_atom_polymer_residue_keys.sort()
    nonpolymer_atom_record_residue_keys.sort()
    polymer_residue_keys.sort()
    modified_polymer_hetatm_keys.sort()
    unresolved_residues = sorted(
        unresolved_atom_record_residues + unresolved_hetatm_residues,
        key=lambda r: tuple(r["residue_identity_key"]),
    )

    # Bind all modeled metal sites from the parent inventory to canonical CheckMyMetal profiles.
    modeled_metal_sites = _derive_modeled_metal_sites(verified_inv)

    all_atom_classified = len(unresolved_atom_record_residues) == 0
    all_hetatm_classified = len(unresolved_hetatm_residues) == 0
    all_nonwater_classified = all_atom_classified and all_hetatm_classified
    cls_status = (
        CLASSIFICATION_STATUS_RESOLVED
        if (all_nonwater_classified and verified_inv["parent_bytes_verified"])
        else CLASSIFICATION_STATUS_UNRESOLVED
    )

    payload_without_digest: dict[str, Any] = {
        "schema": INVENTORY_CLASSIFICATION_RECEIPT_SCHEMA,
        "contract_version": contract_version,
        "target_id": target_id,
        "parent_model_sha256": verified_inv["parent_model_sha256"],
        "inventory_sha256": verified_inv["inventory_sha256"],
        "inventory_completeness_status": verified_inv[
            "inventory_completeness_status"
        ],
        "parent_bytes_verified": verified_inv["parent_bytes_verified"],
        "annotation_document_sha256": ann_doc_sha,
        "review_citation": reviewer_note,
        "synthetic_example_only": synthetic_example_only,
        "classification_authority_scope": (
            CLASSIFICATION_AUTHORITY_SCOPE_RETAINED_EVIDENCE
        ),
        "biological_truth_independently_verified": False,
        "classification_status": cls_status,
        "all_atom_records_classified": all_atom_classified,
        "all_nonwater_hetatm_classified": all_hetatm_classified,
        "all_nonwater_residues_classified": all_nonwater_classified,
        "prefreeze_ready": False,
        "min_ligand_unique_heavy_atoms": MIN_LIGAND_UNIQUE_HEAVY_ATOMS,
        "canonical_metal_elements": list(CANONICAL_METAL_ELEMENTS),
        "raw_atom_record_residue_count": len(raw_atom_record_residue_keys),
        "raw_atom_record_residue_keys": raw_atom_record_residue_keys,
        "atom_record_classifications": atom_record_classifications,
        "attested_atom_polymer_residue_keys": attested_atom_polymer_residue_keys,
        "nonpolymer_atom_record_residue_keys": nonpolymer_atom_record_residue_keys,
        "polymer_residue_count": len(polymer_residue_keys),
        "polymer_residue_keys": polymer_residue_keys,
        "modified_polymer_hetatm_residue_keys": modified_polymer_hetatm_keys,
        "water_hetatm_residue_count": verified_inv["water_hetatm_residue_count"],
        "water_exclusion_reason": "water_solvent_excluded_by_u11",
        "nonwater_hetatm_classifications": nonwater_hetatm_classifications,
        "selected_ligand_count": len(selected_ligand_residues),
        "selected_ligand_residues": selected_ligand_residues,
        "excluded_nonwater_hetatm_count": len(excluded_nonwater_hetatm_residues),
        "excluded_nonwater_hetatm_residues": excluded_nonwater_hetatm_residues,
        "unresolved_atom_record_count": len(unresolved_atom_record_residues),
        "unresolved_atom_record_residues": unresolved_atom_record_residues,
        "unresolved_hetatm_count": len(unresolved_hetatm_residues),
        "unresolved_hetatm_residues": unresolved_hetatm_residues,
        "unresolved_residue_count": len(unresolved_residues),
        "unresolved_residues": unresolved_residues,
        "modeled_metal_site_count": len(modeled_metal_sites),
        "modeled_metal_sites": modeled_metal_sites,
    }
    stamped = stamp_result_free_receipt(payload_without_digest)
    contract_sha = canonical_json_sha256(stamped)
    _verify_required_expected_sha256(
        contract_sha,
        expected_classification_contract_sha256,
        field_name="expected_classification_contract_sha256",
    )
    stamped["classification_contract_sha256"] = contract_sha
    return stamp_result_free_receipt(stamped)


def _derive_modeled_metal_sites(
    verified_inventory: Mapping[str, Any],
) -> list[dict[str, Any]]:
    modeled_metal_sites: list[dict[str, Any]] = []
    for metal_atom in verified_inventory["modeled_metal_atoms"]:
        m_atom_key = list(metal_atom["atom_identity_key"])
        m_res_key = m_atom_key[:5]
        elem = metal_atom["element"]
        if elem in CHECKMYMETAL_CANONICAL:
            supported = True
            prof_status = METAL_PROFILE_STATUS_CANONICAL
            prof_dict: dict[str, Any] | None = copy.deepcopy(
                CHECKMYMETAL_CANONICAL[elem]
            )
        else:
            supported = False
            prof_status = METAL_PROFILE_STATUS_UNSUPPORTED
            prof_dict = None
        modeled_metal_sites.append(
            {
                "atom_identity_key": m_atom_key,
                "residue_identity_key": m_res_key,
                "element": elem,
                "inner_sphere_cutoff_a": INNER_SPHERE_CUTOFF_A,
                "canonical_element_supported": supported,
                "profile_status": prof_status,
                "canonical_profile": prof_dict,
            }
        )
    return modeled_metal_sites


def _verify_classification_record_integrity(
    classification_record: Mapping[str, Any],
    *,
    verified_inventory: Mapping[str, Any],
) -> dict[str, Any]:
    if not isinstance(classification_record, Mapping):
        raise ValueError("classification_record must be a mapping.")
    _assert_no_forged_selection_or_metadata_claims(
        classification_record, context="classification_record"
    )
    if (
        validate_non_empty_str(
            classification_record.get("schema"),
            field_name="classification_record.schema",
        )
        != INVENTORY_CLASSIFICATION_RECEIPT_SCHEMA
    ):
        raise ValueError(
            f"classification_record.schema must be "
            f"{INVENTORY_CLASSIFICATION_RECEIPT_SCHEMA!r}."
        )
    validate_non_empty_str(
        classification_record.get("contract_version"),
        field_name="classification_record.contract_version",
    )
    validate_non_empty_str(
        classification_record.get("target_id"),
        field_name="classification_record.target_id",
    )
    validate_sha256(
        classification_record.get("annotation_document_sha256"),
        field_name="classification_record.annotation_document_sha256",
    )
    claimed_sha = validate_sha256(
        classification_record.get("classification_contract_sha256"),
        field_name="classification_record.classification_contract_sha256",
    )
    without_sha = {
        k: v
        for k, v in classification_record.items()
        if k != "classification_contract_sha256"
    }
    stamped_without_sha = stamp_result_free_receipt(without_sha)
    recomputed_sha = canonical_json_sha256(stamped_without_sha)
    if recomputed_sha != claimed_sha:
        raise ValueError(
            f"classification_record.classification_contract_sha256 mismatch: "
            f"claimed {claimed_sha}, recomputed {recomputed_sha}."
        )
    if (
        classification_record.get("parent_model_sha256")
        != verified_inventory["parent_model_sha256"]
    ):
        raise ValueError(
            "classification_record.parent_model_sha256 does not match verified inventory."
        )
    if (
        classification_record.get("inventory_sha256")
        != verified_inventory["inventory_sha256"]
    ):
        raise ValueError(
            "classification_record.inventory_sha256 does not match verified inventory."
        )
    if (
        classification_record.get("inventory_completeness_status")
        != verified_inventory["inventory_completeness_status"]
    ):
        raise ValueError(
            "classification_record.inventory_completeness_status does not match verified inventory."
        )
    if (
        classification_record.get("parent_bytes_verified")
        != verified_inventory["parent_bytes_verified"]
    ):
        raise ValueError(
            "classification_record.parent_bytes_verified does not match verified inventory."
        )
    if (
        classification_record.get("water_hetatm_residue_count")
        != verified_inventory["water_hetatm_residue_count"]
    ):
        raise ValueError(
            "classification_record.water_hetatm_residue_count does not match verified inventory."
        )

    atoms_by_key, residues_by_key, residue_categories = _index_verified_inventory(
        verified_inventory
    )

    # Verify parent membership and completeness of modeled_metal_sites against verified_inventory.
    raw_metal_sites = classification_record.get("modeled_metal_sites")
    if not isinstance(raw_metal_sites, Sequence) or isinstance(
        raw_metal_sites, (str, bytes, bytearray)
    ):
        raise ValueError(
            "classification_record.modeled_metal_sites must be a sequence."
        )
    for idx, m_site in enumerate(raw_metal_sites):
        if not isinstance(m_site, Mapping):
            raise ValueError(
                f"classification_record.modeled_metal_sites[{idx}] must be a mapping."
            )
        m_atom_key = validate_atom_identity_selector(
            m_site.get("atom_identity_key"),
            field_name=f"classification_record.modeled_metal_sites[{idx}].atom_identity_key",
        )
        if m_atom_key not in atoms_by_key:
            raise ValueError(
                f"classification_record.modeled_metal_sites[{idx}] references "
                f"unknown/stale atom {m_atom_key} not present in parent atom inventory."
            )
        m_res_key = validate_residue_identity_selector(
            m_site.get("residue_identity_key"),
            field_name=f"classification_record.modeled_metal_sites[{idx}].residue_identity_key",
        )
        if m_res_key not in residues_by_key or m_atom_key[:5] != m_res_key:
            raise ValueError(
                f"classification_record.modeled_metal_sites[{idx}] residue_identity_key "
                f"{m_res_key} does not match parent atom {m_atom_key}."
            )
    expected_metal_sites = _derive_modeled_metal_sites(verified_inventory)
    if (
        list(raw_metal_sites) != expected_metal_sites
        or classification_record.get("modeled_metal_site_count")
        != len(expected_metal_sites)
    ):
        raise ValueError(
            "classification_record.modeled_metal_sites disagrees with verified "
            "parent inventory modeled_metal_atoms (metal site omission or alteration)."
        )

    # Verify parent membership of all residue key lists in classification_record.
    def _validate_residue_key_list(
        field_name: str,
        *,
        expected_category: str | None = None,
    ) -> list[list[Any]]:
        raw_seq = classification_record.get(field_name)
        if not isinstance(raw_seq, Sequence) or isinstance(
            raw_seq, (str, bytes, bytearray)
        ):
            raise ValueError(
                f"classification_record.{field_name} must be a sequence."
            )
        checked: list[list[Any]] = []
        for idx, rk in enumerate(raw_seq):
            t_rk = validate_residue_identity_selector(
                rk,
                field_name=f"classification_record.{field_name}[{idx}]",
            )
            if t_rk not in residues_by_key:
                raise ValueError(
                    f"classification_record.{field_name}[{idx}] references "
                    f"unknown/stale residue {t_rk} not present in parent atom inventory."
                )
            if (
                expected_category is not None
                and residue_categories[t_rk] != expected_category
            ):
                raise ValueError(
                    f"classification_record.{field_name}[{idx}] residue {t_rk} "
                    f"does not have expected record category {expected_category!r}."
                )
            checked.append(list(t_rk))
        return checked

    raw_atom_keys = _validate_residue_key_list(
        "raw_atom_record_residue_keys",
        expected_category=PDB_RECORD_CATEGORY_ATOM,
    )
    attested_atom_poly_keys = _validate_residue_key_list(
        "attested_atom_polymer_residue_keys",
        expected_category=PDB_RECORD_CATEGORY_ATOM,
    )
    nonpoly_atom_keys = _validate_residue_key_list(
        "nonpolymer_atom_record_residue_keys",
        expected_category=PDB_RECORD_CATEGORY_ATOM,
    )
    mod_poly_keys = _validate_residue_key_list(
        "modified_polymer_hetatm_residue_keys",
        expected_category=PDB_RECORD_CATEGORY_NONWATER_HETATM,
    )
    poly_keys = _validate_residue_key_list("polymer_residue_keys")

    expected_raw_atom_keys = [
        list(rk)
        for rk in sorted(residues_by_key.keys())
        if residue_categories[rk] == PDB_RECORD_CATEGORY_ATOM
    ]
    if (
        raw_atom_keys != expected_raw_atom_keys
        or classification_record.get("raw_atom_record_residue_count")
        != len(expected_raw_atom_keys)
    ):
        raise ValueError(
            "classification_record.raw_atom_record_residue_keys disagrees with "
            "verified parent inventory ATOM residues."
        )

    # Verify parent membership of all classification entry lists before checking partitions.
    for list_field, req_cat in (
        ("atom_record_classifications", PDB_RECORD_CATEGORY_ATOM),
        ("unresolved_atom_record_residues", PDB_RECORD_CATEGORY_ATOM),
        ("nonwater_hetatm_classifications", PDB_RECORD_CATEGORY_NONWATER_HETATM),
        ("excluded_nonwater_hetatm_residues", PDB_RECORD_CATEGORY_NONWATER_HETATM),
        ("unresolved_hetatm_residues", PDB_RECORD_CATEGORY_NONWATER_HETATM),
        ("selected_ligand_residues", None),
        ("unresolved_residues", None),
    ):
        raw_list = classification_record.get(list_field)
        if not isinstance(raw_list, Sequence) or isinstance(
            raw_list, (str, bytes, bytearray)
        ):
            raise ValueError(
                f"classification_record.{list_field} must be a sequence."
            )
        for idx, item in enumerate(raw_list):
            if not isinstance(item, Mapping):
                raise ValueError(
                    f"classification_record.{list_field}[{idx}] must be a mapping."
                )
            item_rk = validate_residue_identity_selector(
                item.get("residue_identity_key"),
                field_name=f"classification_record.{list_field}[{idx}].residue_identity_key",
            )
            if item_rk not in residues_by_key:
                raise ValueError(
                    f"classification_record.{list_field}[{idx}] references "
                    f"unknown/stale residue {item_rk} not present in parent atom inventory."
                )
            if residue_categories[item_rk] == PDB_RECORD_CATEGORY_WATER_HETATM:
                raise ValueError(
                    f"classification_record.{list_field}[{idx}] cannot contain water residue {item_rk}."
                )
            if req_cat is not None and residue_categories[item_rk] != req_cat:
                raise ValueError(
                    f"classification_record.{list_field}[{idx}] residue {item_rk} "
                    f"does not have expected record category {req_cat!r}."
                )

    expected_atom_rks = [
        rk
        for rk in sorted(residues_by_key.keys())
        if residue_categories[rk] == PDB_RECORD_CATEGORY_ATOM
    ]
    atom_cls_list = list(classification_record["atom_record_classifications"])
    observed_atom_rks = [
        validate_residue_identity_selector(
            c.get("residue_identity_key"),
            field_name="atom_record_classifications.residue_identity_key",
        )
        for c in atom_cls_list
    ]
    if observed_atom_rks != expected_atom_rks:
        raise ValueError(
            f"classification_record.atom_record_classifications keys "
            f"{observed_atom_rks} do not match verified parent inventory "
            f"ATOM residues {expected_atom_rks}."
        )

    expected_nonwater_keys = [
        rk
        for rk in sorted(residues_by_key.keys())
        if residue_categories[rk] == PDB_RECORD_CATEGORY_NONWATER_HETATM
    ]
    nonwater_cls_list = list(
        classification_record["nonwater_hetatm_classifications"]
    )
    observed_nonwater_keys = [
        validate_residue_identity_selector(
            c.get("residue_identity_key"),
            field_name="nonwater_hetatm_classifications.residue_identity_key",
        )
        for c in nonwater_cls_list
    ]
    if observed_nonwater_keys != expected_nonwater_keys:
        raise ValueError(
            f"classification_record.nonwater_hetatm_classifications keys "
            f"{observed_nonwater_keys} do not match verified parent inventory "
            f"non-water HETATM residues {expected_nonwater_keys} (omission or reordering)."
        )

    expected_attested_atom_poly_from_cls: list[list[Any]] = []
    expected_nonpoly_atom_from_cls: list[list[Any]] = []
    expected_unresolved_atom: list[dict[str, Any]] = []
    expected_selected_ligs: list[dict[str, Any]] = []
    expected_excluded_hetatm: list[dict[str, Any]] = []
    expected_unresolved_hetatm: list[dict[str, Any]] = []
    expected_mod_poly_from_cls: list[list[Any]] = []

    def _validate_cls_entry(
        c_entry: Mapping[str, Any],
        *,
        r_key: ResidueIdentityKey,
        rec_cat: str,
        ctx_label: str,
    ) -> None:
        res_atoms = residues_by_key[r_key]
        heavy_atoms = [a for a in res_atoms if not a["is_hydrogen"]]
        unique_heavy_names = sorted({a["atom_name"] for a in heavy_atoms})
        unique_heavy_count = len(unique_heavy_names)
        metal_atoms = [a for a in res_atoms if a["is_metal"]]
        is_monoatomic_metal = (
            unique_heavy_count == 1
            and len(metal_atoms) == len(heavy_atoms)
            and len(metal_atoms) >= 1
        )
        observed_elements = sorted({a["element"] for a in res_atoms})
        is_atom = rec_cat == PDB_RECORD_CATEGORY_ATOM

        if (
            c_entry.get("pdb_record_category") != rec_cat
            or c_entry.get("unique_heavy_atom_count") != unique_heavy_count
            or c_entry.get("unique_heavy_atom_names") != unique_heavy_names
            or c_entry.get("observed_elements") != observed_elements
        ):
            raise ValueError(
                f"{ctx_label} atom counts/elements/record_category disagree with "
                f"verified parent inventory for {r_key}."
            )
        cls_cat = validate_non_empty_str(
            c_entry.get("classification"),
            field_name=f"{ctx_label}.classification",
        )
        if cls_cat not in SUPPORTED_HETATM_ANNOTATION_CATEGORIES:
            raise ValueError(
                f"Unsupported classification {cls_cat!r} in {ctx_label}."
            )
        if is_monoatomic_metal and cls_cat not in ("metal_site", "unresolved"):
            raise ValueError(
                f"Single-metal residue {r_key} must have classification 'metal_site' "
                f"or 'unresolved' in {ctx_label}, got {cls_cat!r}."
            )
        if cls_cat == "unresolved":
            validate_non_empty_str(
                c_entry.get("unresolved_reason"),
                field_name=f"{ctx_label}.unresolved_reason",
            )
            if is_atom:
                expected_unresolved_atom.append(dict(c_entry))
            else:
                expected_unresolved_hetatm.append(dict(c_entry))
            return

        if cls_cat == "polymer_residue":
            if not is_atom:
                raise ValueError(
                    f"HETATM residue {r_key} cannot have classification='polymer_residue' in {ctx_label}."
                )
            validate_non_empty_str(
                c_entry.get("evidence_note"),
                field_name=f"{ctx_label}.evidence_note",
            )
            expected_attested_atom_poly_from_cls.append(list(r_key))
            return

        if cls_cat == "polymer_modified_residue":
            if is_atom:
                raise ValueError(
                    f"ATOM residue {r_key} cannot have classification='polymer_modified_residue' in {ctx_label}."
                )
            validate_non_empty_str(
                c_entry.get("evidence_note"),
                field_name=f"{ctx_label}.evidence_note",
            )
            expected_mod_poly_from_cls.append(list(r_key))
            expected_excluded_hetatm.append(dict(c_entry))
            return

        if is_atom:
            validate_non_empty_str(
                c_entry.get("evidence_note"),
                field_name=f"{ctx_label}.evidence_note",
            )
            expected_nonpoly_atom_from_cls.append(list(r_key))

        if cls_cat == "metal_site":
            if not metal_atoms or not is_monoatomic_metal:
                raise ValueError(
                    f"Residue {r_key} in {ctx_label} has classification='metal_site' "
                    f"but is not a monoatomic metal residue (unique_heavy_atom_count={unique_heavy_count})."
                )
        elif cls_cat == "small_heterogen_below_6_heavy_atoms":
            if unique_heavy_count >= MIN_LIGAND_UNIQUE_HEAVY_ATOMS:
                raise ValueError(
                    f"Residue {r_key} has {unique_heavy_count} >= 6 heavy atoms and "
                    f"cannot be 'small_heterogen_below_6_heavy_atoms'."
                )
            if not is_atom:
                expected_excluded_hetatm.append(dict(c_entry))
        elif cls_cat == "standalone_ligand":
            if unique_heavy_count < MIN_LIGAND_UNIQUE_HEAVY_ATOMS:
                raise ValueError(
                    f"Residue {r_key} has {unique_heavy_count} < 6 heavy atoms and "
                    f"cannot be included as 'standalone_ligand'."
                )
            expected_selected_ligs.append(dict(c_entry))
        else:
            # crystallization_buffer or cryoprotectant
            if c_entry.get("catalytic_override") is True:
                if unique_heavy_count < MIN_LIGAND_UNIQUE_HEAVY_ATOMS:
                    raise ValueError(
                        f"Residue {r_key} with catalytic_override=True has < 6 heavy atoms."
                    )
                validate_non_empty_str(
                    c_entry.get("catalytic_evidence_citation"),
                    field_name=f"{ctx_label}.catalytic_evidence_citation",
                )
                validate_sha256(
                    c_entry.get("catalytic_evidence_sha256"),
                    field_name=f"{ctx_label}.catalytic_evidence_sha256",
                )
                expected_selected_ligs.append(dict(c_entry))
            elif not is_atom:
                expected_excluded_hetatm.append(dict(c_entry))

    for idx, c_entry in enumerate(atom_cls_list):
        _validate_cls_entry(
            c_entry,
            r_key=observed_atom_rks[idx],
            rec_cat=PDB_RECORD_CATEGORY_ATOM,
            ctx_label=f"atom_record_classifications[{idx}]",
        )
    for idx, c_entry in enumerate(nonwater_cls_list):
        _validate_cls_entry(
            c_entry,
            r_key=observed_nonwater_keys[idx],
            rec_cat=PDB_RECORD_CATEGORY_NONWATER_HETATM,
            ctx_label=f"nonwater_hetatm_classifications[{idx}]",
        )

    expected_selected_ligs.sort(key=lambda r: tuple(r["residue_identity_key"]))
    expected_all_poly_keys = sorted(
        expected_attested_atom_poly_from_cls + expected_mod_poly_from_cls
    )
    if sorted(expected_attested_atom_poly_from_cls) != sorted(
        attested_atom_poly_keys
    ):
        raise ValueError(
            "classification_record.attested_atom_polymer_residue_keys disagrees "
            "with atom_record_classifications."
        )
    if sorted(expected_nonpoly_atom_from_cls) != sorted(nonpoly_atom_keys):
        raise ValueError(
            "classification_record.nonpolymer_atom_record_residue_keys disagrees "
            "with atom_record_classifications."
        )
    if sorted(expected_mod_poly_from_cls) != sorted(mod_poly_keys):
        raise ValueError(
            "classification_record.modified_polymer_hetatm_residue_keys disagrees "
            "with nonwater_hetatm_classifications."
        )
    if (
        poly_keys != expected_all_poly_keys
        or classification_record.get("polymer_residue_count")
        != len(expected_all_poly_keys)
    ):
        raise ValueError(
            "classification_record.polymer_residue_keys disagrees with attested "
            "ATOM polymer residues plus modified_polymer_hetatm_residue_keys."
        )
    if (
        list(classification_record["selected_ligand_residues"])
        != expected_selected_ligs
        or classification_record.get("selected_ligand_count")
        != len(expected_selected_ligs)
    ):
        raise ValueError(
            "classification_record.selected_ligand_residues disagrees with "
            "nonwater_hetatm_classifications and atom_record_classifications "
            "(ligand omission or alteration)."
        )
    if (
        list(classification_record["excluded_nonwater_hetatm_residues"])
        != expected_excluded_hetatm
        or classification_record.get("excluded_nonwater_hetatm_count")
        != len(expected_excluded_hetatm)
    ):
        raise ValueError(
            "classification_record.excluded_nonwater_hetatm_residues disagrees "
            "with nonwater_hetatm_classifications."
        )
    if (
        list(classification_record["unresolved_atom_record_residues"])
        != expected_unresolved_atom
        or classification_record.get("unresolved_atom_record_count")
        != len(expected_unresolved_atom)
    ):
        raise ValueError(
            "classification_record.unresolved_atom_record_residues disagrees "
            "with atom_record_classifications."
        )
    if (
        list(classification_record["unresolved_hetatm_residues"])
        != expected_unresolved_hetatm
        or classification_record.get("unresolved_hetatm_count")
        != len(expected_unresolved_hetatm)
    ):
        raise ValueError(
            "classification_record.unresolved_hetatm_residues disagrees with "
            "nonwater_hetatm_classifications."
        )
    expected_unresolved_all = sorted(
        expected_unresolved_atom + expected_unresolved_hetatm,
        key=lambda r: tuple(r["residue_identity_key"]),
    )
    if (
        list(classification_record["unresolved_residues"])
        != expected_unresolved_all
        or classification_record.get("unresolved_residue_count")
        != len(expected_unresolved_all)
    ):
        raise ValueError(
            "classification_record.unresolved_residues disagrees with "
            "unresolved ATOM and non-water HETATM residue lists."
        )

    expected_all_atom_classified = len(expected_unresolved_atom) == 0
    expected_all_hetatm_classified = len(expected_unresolved_hetatm) == 0
    expected_all_nonwater_classified = (
        expected_all_atom_classified and expected_all_hetatm_classified
    )
    expected_cls_status = (
        CLASSIFICATION_STATUS_RESOLVED
        if (
            expected_all_nonwater_classified
            and verified_inventory["parent_bytes_verified"]
        )
        else CLASSIFICATION_STATUS_UNRESOLVED
    )
    if (
        classification_record.get("all_atom_records_classified")
        != expected_all_atom_classified
        or classification_record.get("all_nonwater_hetatm_classified")
        != expected_all_hetatm_classified
        or classification_record.get("all_nonwater_residues_classified")
        != expected_all_nonwater_classified
        or classification_record.get("classification_status")
        != expected_cls_status
    ):
        raise ValueError(
            "classification_record.classification_status or coverage flags disagree "
            "with its unresolved ATOM/HETATM residues and parent_bytes_verified state."
        )

    full_expected = dict(stamped_without_sha)
    full_expected["classification_contract_sha256"] = claimed_sha
    full_expected = stamp_result_free_receipt(full_expected)
    if dict(classification_record) != full_expected:
        raise ValueError(
            "classification_record fields do not match canonical result-free receipt structure."
        )
    return full_expected


def validate_active_site_selection_contract(
    selection_document: Any,
    *,
    inventory_record: Mapping[str, Any],
    classification_record: Mapping[str, Any] | None = None,
    annotation_document: Any | None = None,
    parent_model_bytes: bytes | None = None,
    require_parent_bytes_verified: bool = True,
    require_resolved: bool = False,
    expected_selection_document_sha256: str | None = None,
    expected_selection_contract_sha256: str | None = None,
    expected_classification_contract_sha256: str | None = None,
    expected_annotation_document_sha256: str | None = None,
    expected_target_id: str | None = None,
    expected_parent_model_sha256: str | None = None,
    expected_inventory_sha256: str | None = None,
    expected_parent_dataset_id: str | None = None,
    expected_parent_mtz_sha256: str | None = None,
) -> dict[str, Any]:
    """Validate a versioned reviewed Stage 3 active-site selection contract."""
    verified_inv = verify_parent_atom_inventory_record(
        inventory_record,
        parent_model_bytes=parent_model_bytes,
        require_parent_bytes_verified=require_parent_bytes_verified,
    )
    sel_doc, sel_doc_sha = _parse_json_document_or_mapping(
        selection_document,
        field_name="selection_document",
    )
    for forbidden_own_digest in (
        "selection_document_sha256",
        "selection_contract_sha256",
    ):
        if forbidden_own_digest in sel_doc:
            raise ValueError(
                f"selection_document.{forbidden_own_digest} is reserved for returned "
                f"selection contract receipts and cannot be embedded in an authoring "
                f"selection_document; supply expected_{forbidden_own_digest} instead."
            )
    for forbidden_geom_key in _FORBIDDEN_AUTHORING_DERIVED_GEOMETRY_KEYS:
        if forbidden_geom_key in sel_doc:
            raise ValueError(
                f"selection_document.{forbidden_geom_key} is a derived geometry "
                f"field and cannot be supplied as caller-computed authority."
            )
    _verify_required_expected_sha256(
        sel_doc_sha,
        expected_selection_document_sha256,
        field_name="expected_selection_document_sha256",
    )

    if (
        validate_non_empty_str(
            sel_doc.get("schema"), field_name="selection_document.schema"
        )
        != ACTIVE_SITE_SELECTION_DOCUMENT_SCHEMA
    ):
        raise ValueError(
            f"selection_document.schema must be "
            f"{ACTIVE_SITE_SELECTION_DOCUMENT_SCHEMA!r}, got {sel_doc.get('schema')!r}."
        )
    contract_version = validate_non_empty_str(
        sel_doc.get("contract_version"),
        field_name="selection_document.contract_version",
    )

    annotation_source_replayed = annotation_document is not None
    if annotation_document is not None:
        derived_cls = classify_parent_atom_inventory(
            verified_inv,
            annotation_document,
            parent_model_bytes=parent_model_bytes,
            require_parent_bytes_verified=require_parent_bytes_verified,
            expected_annotation_document_sha256=expected_annotation_document_sha256,
            expected_target_id=expected_target_id,
            expected_parent_model_sha256=expected_parent_model_sha256,
            expected_inventory_sha256=expected_inventory_sha256,
        )
        if classification_record is not None:
            checked_cls = _verify_classification_record_integrity(
                classification_record, verified_inventory=verified_inv
            )
            if checked_cls != derived_cls:
                raise ValueError(
                    "Supplied classification_record disagrees with recomputed "
                    "annotation_document classification."
                )
        cls_rec = derived_cls
    elif classification_record is not None:
        cls_rec = _verify_classification_record_integrity(
            classification_record, verified_inventory=verified_inv
        )
    else:
        raise ValueError(
            "validate_active_site_selection_contract requires either "
            "classification_record or annotation_document."
        )

    _verify_required_expected_sha256(
        cls_rec["classification_contract_sha256"],
        expected_classification_contract_sha256,
        field_name="expected_classification_contract_sha256",
    )
    _verify_required_expected_sha256(
        cls_rec["annotation_document_sha256"],
        expected_annotation_document_sha256,
        field_name="expected_annotation_document_sha256",
    )

    target_id = validate_non_empty_str(
        sel_doc.get("target_id"), field_name="selection_document.target_id"
    )
    if target_id != cls_rec["target_id"]:
        raise ValueError(
            f"selection_document.target_id ({target_id!r}) does not match "
            f"classification_record.target_id ({cls_rec['target_id']!r})."
        )
    if expected_target_id is not None:
        checked_exp_target = validate_non_empty_str(
            expected_target_id, field_name="expected_target_id"
        )
        if target_id != checked_exp_target:
            raise ValueError(
                f"selection_document.target_id mismatch: expected {checked_exp_target!r}, "
                f"got {target_id!r}."
            )

    doc_parent_sha = validate_sha256(
        sel_doc.get("parent_model_sha256"),
        field_name="selection_document.parent_model_sha256",
    )
    if doc_parent_sha != verified_inv["parent_model_sha256"]:
        raise ValueError(
            f"selection_document.parent_model_sha256 ({doc_parent_sha}) does not match "
            f"verified inventory parent_model_sha256 ({verified_inv['parent_model_sha256']})."
        )
    _verify_required_expected_sha256(
        doc_parent_sha,
        expected_parent_model_sha256,
        field_name="expected_parent_model_sha256",
    )

    doc_inv_sha = validate_sha256(
        sel_doc.get("inventory_sha256"),
        field_name="selection_document.inventory_sha256",
    )
    if doc_inv_sha != verified_inv["inventory_sha256"]:
        raise ValueError(
            f"selection_document.inventory_sha256 ({doc_inv_sha}) does not match "
            f"verified inventory_sha256 ({verified_inv['inventory_sha256']})."
        )
    _verify_required_expected_sha256(
        doc_inv_sha,
        expected_inventory_sha256,
        field_name="expected_inventory_sha256",
    )

    doc_cls_sha = validate_sha256(
        sel_doc.get("classification_contract_sha256"),
        field_name="selection_document.classification_contract_sha256",
    )
    if doc_cls_sha != cls_rec["classification_contract_sha256"]:
        raise ValueError(
            f"selection_document.classification_contract_sha256 ({doc_cls_sha}) "
            f"does not match classification_record ({cls_rec['classification_contract_sha256']})."
        )

    doc_ann_sha = validate_sha256(
        sel_doc.get("annotation_document_sha256"),
        field_name="selection_document.annotation_document_sha256",
    )
    if doc_ann_sha != cls_rec["annotation_document_sha256"]:
        raise ValueError(
            f"selection_document.annotation_document_sha256 ({doc_ann_sha}) "
            f"does not match classification_record ({cls_rec['annotation_document_sha256']})."
        )

    parent_dataset_id: str | None = None
    if sel_doc.get("parent_dataset_id") is not None:
        parent_dataset_id = validate_non_empty_str(
            sel_doc.get("parent_dataset_id"),
            field_name="selection_document.parent_dataset_id",
        )
    if expected_parent_dataset_id is not None:
        checked_ds = validate_non_empty_str(
            expected_parent_dataset_id, field_name="expected_parent_dataset_id"
        )
        if parent_dataset_id != checked_ds:
            raise ValueError(
                f"selection_document.parent_dataset_id mismatch: expected {checked_ds!r}, "
                f"got {parent_dataset_id!r}."
            )

    parent_mtz_sha256: str | None = None
    if sel_doc.get("parent_mtz_sha256") is not None:
        parent_mtz_sha256 = validate_sha256(
            sel_doc.get("parent_mtz_sha256"),
            field_name="selection_document.parent_mtz_sha256",
        )
    if expected_parent_mtz_sha256 is not None:
        checked_mtz = validate_sha256(
            expected_parent_mtz_sha256, field_name="expected_parent_mtz_sha256"
        )
        if parent_mtz_sha256 != checked_mtz:
            raise ValueError(
                f"selection_document.parent_mtz_sha256 mismatch: expected {checked_mtz}, "
                f"got {parent_mtz_sha256}."
            )

    synthetic_example_only = validate_strict_bool(
        sel_doc.get("synthetic_example_convention_only"),
        field_name="selection_document.synthetic_example_convention_only",
    )
    user_selected = validate_strict_bool(
        sel_doc.get("user_selected_for_future_trials", False),
        field_name="selection_document.user_selected_for_future_trials",
    )
    if user_selected is not False:
        raise ValueError(
            "selection_document.user_selected_for_future_trials must be False."
        )

    # Validate fixed U11 parameters if supplied in selection_document.
    if "u11_fixed_parameters" in sel_doc and sel_doc["u11_fixed_parameters"] is not None:
        raw_u11 = sel_doc["u11_fixed_parameters"]
        if not isinstance(raw_u11, Mapping):
            raise ValueError(
                "selection_document.u11_fixed_parameters must be a mapping."
            )
        for u_key, expected_u_val in U11_FIXED_SELECTION_PARAMETERS.items():
            if u_key in raw_u11 and raw_u11[u_key] != expected_u_val:
                raise ValueError(
                    f"selection_document.u11_fixed_parameters.{u_key}={raw_u11[u_key]!r} "
                    f"contradicts approved U11 parameter {expected_u_val!r}."
                )

    raw_conventions = sel_doc.get("conventions")
    if not isinstance(raw_conventions, Mapping):
        raise ValueError("selection_document.conventions must be a mapping.")

    unknown_conv_keys = sorted(
        set(raw_conventions.keys()) - set(U11_UNRESOLVED_CONVENTION_SLOTS)
    )
    if unknown_conv_keys:
        raise ValueError(
            f"selection_document.conventions contains unknown convention keys: "
            f"{unknown_conv_keys}."
        )

    raw_unresolved_reasons = sel_doc.get("unresolved_convention_reasons", {})
    if not isinstance(raw_unresolved_reasons, Mapping):
        raise ValueError(
            "selection_document.unresolved_convention_reasons must be a mapping."
        )
    unresolved_reasons_in: dict[str, str] = {}
    for u_k, u_v in raw_unresolved_reasons.items():
        if u_k not in U11_UNRESOLVED_CONVENTION_SLOTS:
            raise ValueError(
                f"unresolved_convention_reasons contains unknown slot {u_k!r}."
            )
        unresolved_reasons_in[u_k] = validate_non_empty_str(
            u_v, field_name=f"unresolved_convention_reasons.{u_k}"
        )

    bound_conventions: dict[str, dict[str, Any]] = {}
    unresolved_conventions: list[str] = []
    unresolved_convention_reasons: dict[str, str] = {}
    any_concrete_convention_bound = False

    for slot in U11_UNRESOLVED_CONVENTION_SLOTS:
        supported_policies = SUPPORTED_SELECTION_CONVENTION_POLICIES[slot]
        if slot not in raw_conventions or raw_conventions[slot] is None:
            reason = unresolved_reasons_in.get(
                slot,
                f"Convention {slot!r} omitted from selection_document.conventions; remains unresolved.",
            )
            bound_conventions[slot] = {
                "status": "unresolved",
                "selected_policy": None,
                "unresolved_reason": reason,
            }
            unresolved_conventions.append(slot)
            unresolved_convention_reasons[slot] = reason
            continue

        raw_slot_val = raw_conventions[slot]
        slot_ctx = f"selection_document.conventions.{slot}"
        if isinstance(raw_slot_val, Mapping):
            slot_status_in = raw_slot_val.get("status")
            if slot_status_in is not None:
                slot_status_in = validate_non_empty_str(
                    slot_status_in, field_name=f"{slot_ctx}.status"
                )
                if slot_status_in not in ("resolved", "unresolved"):
                    raise ValueError(
                        f"{slot_ctx}.status must be 'resolved' or 'unresolved', "
                        f"got {slot_status_in!r}."
                    )
            raw_policy = raw_slot_val.get("policy")
            slot_reason = raw_slot_val.get("unresolved_reason", raw_slot_val.get("reason"))
            if slot_status_in == "unresolved" or raw_policy == "unresolved":
                if raw_policy not in (None, "unresolved"):
                    raise ValueError(
                        f"{slot_ctx} has contradictory status='unresolved' and policy={raw_policy!r}."
                    )
                eff_reason = (
                    validate_non_empty_str(
                        slot_reason, field_name=f"{slot_ctx}.unresolved_reason"
                    )
                    if slot_reason is not None
                    else unresolved_reasons_in.get(slot)
                )
                if eff_reason is None:
                    raise ValueError(
                        f"{slot_ctx} is marked 'unresolved' without an unresolved_reason."
                    )
                bound_conventions[slot] = {
                    "status": "unresolved",
                    "selected_policy": None,
                    "unresolved_reason": eff_reason,
                }
                unresolved_conventions.append(slot)
                unresolved_convention_reasons[slot] = eff_reason
                continue
            policy_str = validate_non_empty_str(
                raw_policy, field_name=f"{slot_ctx}.policy"
            )
            if policy_str in supported_policies:
                if slot_reason is not None or slot in unresolved_reasons_in:
                    raise ValueError(
                        f"{slot_ctx} binds supported policy {policy_str!r} while also "
                        f"supplying an unresolved_reason (contradictory binding)."
                    )
                any_concrete_convention_bound = True
                bound_conventions[slot] = {
                    "status": "resolved",
                    "selected_policy": policy_str,
                    "unresolved_reason": None,
                }
            else:
                if slot_status_in == "resolved":
                    raise ValueError(
                        f"{slot_ctx} claims status='resolved' for unsupported policy {policy_str!r}."
                    )
                eff_reason = (
                    validate_non_empty_str(
                        slot_reason, field_name=f"{slot_ctx}.unresolved_reason"
                    )
                    if slot_reason is not None
                    else unresolved_reasons_in.get(
                        slot,
                        f"Policy {policy_str!r} is unsupported for {slot!r} and remains unresolved.",
                    )
                )
                bound_conventions[slot] = {
                    "status": "unresolved",
                    "selected_policy": None,
                    "requested_unsupported_policy": policy_str,
                    "unresolved_reason": eff_reason,
                }
                unresolved_conventions.append(slot)
                unresolved_convention_reasons[slot] = eff_reason
        else:
            policy_str = validate_non_empty_str(
                raw_slot_val, field_name=slot_ctx
            )
            if policy_str == "unresolved":
                if slot not in unresolved_reasons_in:
                    raise ValueError(
                        f"{slot_ctx}='unresolved' requires a non-empty reason in "
                        f"unresolved_convention_reasons[{slot!r}]."
                    )
                eff_reason = unresolved_reasons_in[slot]
                bound_conventions[slot] = {
                    "status": "unresolved",
                    "selected_policy": None,
                    "unresolved_reason": eff_reason,
                }
                unresolved_conventions.append(slot)
                unresolved_convention_reasons[slot] = eff_reason
            elif policy_str in supported_policies:
                if slot in unresolved_reasons_in:
                    raise ValueError(
                        f"{slot_ctx} binds supported policy {policy_str!r} while also "
                        f"supplying unresolved_convention_reasons[{slot!r}]."
                    )
                any_concrete_convention_bound = True
                bound_conventions[slot] = {
                    "status": "resolved",
                    "selected_policy": policy_str,
                    "unresolved_reason": None,
                }
            else:
                eff_reason = unresolved_reasons_in.get(
                    slot,
                    f"Policy {policy_str!r} is unsupported for {slot!r} and remains unresolved.",
                )
                bound_conventions[slot] = {
                    "status": "unresolved",
                    "selected_policy": None,
                    "requested_unsupported_policy": policy_str,
                    "unresolved_reason": eff_reason,
                }
                unresolved_conventions.append(slot)
                unresolved_convention_reasons[slot] = eff_reason

    if any_concrete_convention_bound and not synthetic_example_only:
        raise ValueError(
            "Concrete bindings for U11-unresolved conventions require "
            "synthetic_example_convention_only=True."
        )

    atoms_by_key, residues_by_key, _ = _index_verified_inventory(verified_inv)
    polymer_res_set = {
        tuple(rk) for rk in cls_rec["polymer_residue_keys"]
    }

    # Validate flexible terminal tail residue selectors.
    tail_policy_resolved = (
        bound_conventions["flexible_terminal_tail_policy"]["status"] == "resolved"
    )
    raw_tail_residues = sel_doc.get("flexible_terminal_tail_residues")
    validated_tail_residues: list[list[Any]] | None = None
    if raw_tail_residues is None:
        if tail_policy_resolved:
            raise ValueError(
                "selection_document.flexible_terminal_tail_residues must be an explicit "
                "sequence (may be []) when flexible_terminal_tail_policy is resolved."
            )
    else:
        if not isinstance(raw_tail_residues, Sequence) or isinstance(
            raw_tail_residues, (str, bytes, bytearray)
        ):
            raise ValueError(
                "selection_document.flexible_terminal_tail_residues must be a sequence."
            )
        seen_tails: set[ResidueIdentityKey] = set()
        validated_tail_residues = []
        for idx, raw_t in enumerate(raw_tail_residues):
            t_key = validate_residue_identity_selector(
                raw_t,
                field_name=f"selection_document.flexible_terminal_tail_residues[{idx}]",
            )
            if t_key in seen_tails:
                raise ValueError(
                    f"Duplicate flexible_terminal_tail_residues entry {t_key}."
                )
            if t_key not in residues_by_key:
                raise ValueError(
                    f"flexible_terminal_tail_residues[{idx}] references unknown/stale "
                    f"residue {t_key} not present in parent atom inventory."
                )
            if t_key not in polymer_res_set:
                raise ValueError(
                    f"flexible_terminal_tail_residues[{idx}] {t_key} is not a classified "
                    f"polymer residue and cannot be marked as a receptor terminal tail."
                )
            seen_tails.add(t_key)
            validated_tail_residues.append(list(t_key))
        validated_tail_residues.sort()

    # Validate optional explicit ligand, metal, residue, and atom selectors against parent inventory.
    expected_ligand_keys = sorted(
        tuple(r["residue_identity_key"])
        for r in cls_rec["selected_ligand_residues"]
    )
    if (
        "selected_ligand_residue_keys" in sel_doc
        and sel_doc["selected_ligand_residue_keys"] is not None
    ):
        raw_lig_keys = sel_doc["selected_ligand_residue_keys"]
        if not isinstance(raw_lig_keys, Sequence) or isinstance(
            raw_lig_keys, (str, bytes, bytearray)
        ):
            raise ValueError(
                "selection_document.selected_ligand_residue_keys must be a sequence."
            )
        seen_ligs: set[ResidueIdentityKey] = set()
        for idx, raw_lk in enumerate(raw_lig_keys):
            l_key = validate_residue_identity_selector(
                raw_lk,
                field_name=f"selection_document.selected_ligand_residue_keys[{idx}]",
            )
            if l_key in seen_ligs:
                raise ValueError(
                    f"Duplicate selected_ligand_residue_keys entry {l_key}."
                )
            if l_key not in residues_by_key:
                raise ValueError(
                    f"selected_ligand_residue_keys[{idx}] references unknown/stale "
                    f"residue {l_key} not present in parent atom inventory."
                )
            seen_ligs.add(l_key)
        if (
            cls_rec["classification_status"] == CLASSIFICATION_STATUS_RESOLVED
            and sorted(seen_ligs) != expected_ligand_keys
        ):
            raise ValueError(
                f"selection_document.selected_ligand_residue_keys {sorted(seen_ligs)} "
                f"disagrees with classified included ligands {expected_ligand_keys}."
            )

    expected_metal_keys = sorted(
        tuple(m["atom_identity_key"]) for m in verified_inv["modeled_metal_atoms"]
    )
    if (
        "selected_metal_atom_keys" in sel_doc
        and sel_doc["selected_metal_atom_keys"] is not None
    ):
        raw_met_keys = sel_doc["selected_metal_atom_keys"]
        if not isinstance(raw_met_keys, Sequence) or isinstance(
            raw_met_keys, (str, bytes, bytearray)
        ):
            raise ValueError(
                "selection_document.selected_metal_atom_keys must be a sequence."
            )
        seen_mets: set[AtomIdentityKey] = set()
        for idx, raw_mk in enumerate(raw_met_keys):
            m_key = validate_atom_identity_selector(
                raw_mk,
                field_name=f"selection_document.selected_metal_atom_keys[{idx}]",
            )
            if m_key in seen_mets:
                raise ValueError(
                    f"Duplicate selected_metal_atom_keys entry {m_key}."
                )
            if m_key not in atoms_by_key:
                raise ValueError(
                    f"selected_metal_atom_keys[{idx}] references unknown/stale "
                    f"atom {m_key} not present in parent atom inventory."
                )
            seen_mets.add(m_key)
        if sorted(seen_mets) != expected_metal_keys:
            raise ValueError(
                f"selection_document.selected_metal_atom_keys {sorted(seen_mets)} "
                f"disagrees with parent inventory modeled_metal_sites {expected_metal_keys}."
            )

    if (
        "explicit_atom_selectors" in sel_doc
        and sel_doc["explicit_atom_selectors"] is not None
    ):
        raw_exp_atoms = sel_doc["explicit_atom_selectors"]
        if not isinstance(raw_exp_atoms, Sequence) or isinstance(
            raw_exp_atoms, (str, bytes, bytearray)
        ):
            raise ValueError(
                "selection_document.explicit_atom_selectors must be a sequence."
            )
        seen_exp_atoms: set[AtomIdentityKey] = set()
        for idx, raw_ea in enumerate(raw_exp_atoms):
            ea_key = validate_atom_identity_selector(
                raw_ea,
                field_name=f"selection_document.explicit_atom_selectors[{idx}]",
            )
            if ea_key in seen_exp_atoms:
                raise ValueError(
                    f"Duplicate explicit_atom_selectors entry {ea_key}."
                )
            if ea_key not in atoms_by_key:
                raise ValueError(
                    f"explicit_atom_selectors[{idx}] references unknown/stale "
                    f"atom {ea_key} not present in parent atom inventory."
                )
            seen_exp_atoms.add(ea_key)

    effective_classification_status = (
        cls_rec["classification_status"]
        if annotation_source_replayed
        else CLASSIFICATION_STATUS_UNRESOLVED
    )

    if not annotation_source_replayed:
        slot = "catalytic_and_hetatm_classification_authority"
        reason = (
            "Receipt-only classification_record supplied without annotation_document "
            "source replay; catalytic_and_hetatm_classification_authority remains unresolved."
        )
        bound_conventions[slot] = {
            "status": "unresolved",
            "selected_policy": None,
            "unresolved_reason": reason,
        }
        if slot not in unresolved_conventions:
            unresolved_conventions.append(slot)
        unresolved_convention_reasons[slot] = reason
    elif (
        cls_rec["classification_status"] != CLASSIFICATION_STATUS_RESOLVED
        and bound_conventions["catalytic_and_hetatm_classification_authority"][
            "status"
        ]
        == "resolved"
    ):
        slot = "catalytic_and_hetatm_classification_authority"
        unres_atom_cnt = int(cls_rec.get("unresolved_atom_record_count", 0))
        unres_het_cnt = int(cls_rec.get("unresolved_hetatm_count", 0))
        if unres_atom_cnt > 0 and unres_het_cnt > 0:
            reason = (
                f"Classification record has unresolved ATOM-record residues "
                f"({unres_atom_cnt}) and unresolved non-water HETATM residues "
                f"({unres_het_cnt}); catalytic_and_hetatm_classification_authority "
                f"remains unresolved."
            )
        elif unres_atom_cnt > 0:
            reason = (
                f"Classification record has unresolved ATOM-record residues "
                f"({unres_atom_cnt}); catalytic_and_hetatm_classification_authority "
                f"remains unresolved."
            )
        elif unres_het_cnt > 0:
            reason = (
                f"Classification record has unresolved non-water HETATM residues "
                f"({unres_het_cnt}); catalytic_and_hetatm_classification_authority "
                f"remains unresolved."
            )
        else:
            reason = (
                "Classification record is unresolved; "
                "catalytic_and_hetatm_classification_authority remains unresolved."
            )
        bound_conventions[slot] = {
            "status": "unresolved",
            "selected_policy": None,
            "unresolved_reason": reason,
        }
        if slot not in unresolved_conventions:
            unresolved_conventions.append(slot)
        unresolved_convention_reasons[slot] = reason

    all_conventions_resolved = len(unresolved_conventions) == 0
    selection_complete = (
        annotation_source_replayed
        and all_conventions_resolved
        and effective_classification_status == CLASSIFICATION_STATUS_RESOLVED
        and verified_inv["parent_bytes_verified"]
        and validated_tail_residues is not None
    )
    selection_status = (
        SELECTION_STATUS_RESOLVED
        if selection_complete
        else SELECTION_STATUS_UNRESOLVED
    )

    if "selection_status" in sel_doc and sel_doc["selection_status"] is not None:
        claimed_sel_status = validate_non_empty_str(
            sel_doc.get("selection_status"),
            field_name="selection_document.selection_status",
        )
        if claimed_sel_status != selection_status:
            raise ValueError(
                f"selection_document.selection_status={claimed_sel_status!r} "
                f"contradicts derived selection_status={selection_status!r}."
            )
    if "selection_complete" in sel_doc and sel_doc["selection_complete"] is not None:
        claimed_sel_complete = validate_strict_bool(
            sel_doc.get("selection_complete"),
            field_name="selection_document.selection_complete",
        )
        if claimed_sel_complete != selection_complete:
            raise ValueError(
                f"selection_document.selection_complete={claimed_sel_complete!r} "
                f"contradicts derived selection_complete={selection_complete!r}."
            )

    if require_resolved and not selection_complete:
        raise ValueError(
            f"Active-site selection contract is unresolved "
            f"(unresolved_conventions={unresolved_conventions}, "
            f"classification_status={effective_classification_status!r}, "
            f"annotation_source_replayed={annotation_source_replayed})."
        )

    payload_without_digest: dict[str, Any] = {
        "schema": ACTIVE_SITE_SELECTION_RECEIPT_SCHEMA,
        "contract_version": contract_version,
        "target_id": target_id,
        "parent_model_sha256": verified_inv["parent_model_sha256"],
        "inventory_sha256": verified_inv["inventory_sha256"],
        "inventory_completeness_status": verified_inv[
            "inventory_completeness_status"
        ],
        "parent_bytes_verified": verified_inv["parent_bytes_verified"],
        "parent_dataset_id": parent_dataset_id,
        "parent_mtz_sha256": parent_mtz_sha256,
        "annotation_document_sha256": cls_rec["annotation_document_sha256"],
        "classification_contract_sha256": cls_rec[
            "classification_contract_sha256"
        ],
        "classification_status": effective_classification_status,
        "classification_authority_scope": (
            CLASSIFICATION_AUTHORITY_SCOPE_RETAINED_EVIDENCE
        ),
        "biological_truth_independently_verified": False,
        "selection_document_sha256": sel_doc_sha,
        "synthetic_example_convention_only": synthetic_example_only,
        "user_selected_for_future_trials": False,
        "selection_status": selection_status,
        "selection_complete": selection_complete,
        "all_conventions_resolved": all_conventions_resolved,
        "prefreeze_ready": False,
        "u11_fixed_parameters": copy.deepcopy(U11_FIXED_SELECTION_PARAMETERS),
        "conventions": bound_conventions,
        "unresolved_conventions": unresolved_conventions,
        "unresolved_convention_reasons": unresolved_convention_reasons,
        "flexible_terminal_tail_residues": validated_tail_residues,
        "selected_ligand_residue_keys": (
            [list(k) for k in expected_ligand_keys]
            if selection_complete
            else None
        ),
        "selected_metal_atom_keys": (
            [list(k) for k in expected_metal_keys]
            if selection_complete
            else None
        ),
    }
    stamped = stamp_result_free_receipt(payload_without_digest)
    contract_sha = canonical_json_sha256(stamped)
    _verify_required_expected_sha256(
        contract_sha,
        expected_selection_contract_sha256,
        field_name="expected_selection_contract_sha256",
    )
    stamped["selection_contract_sha256"] = contract_sha
    return stamp_result_free_receipt(stamped)


def validate_active_site_target_metadata_contract(
    target_metadata_document: Any,
    *,
    inventory_record: Mapping[str, Any] | None = None,
    selection_contract_record: Mapping[str, Any] | None = None,
    expected_target_metadata_sha256: str | None = None,
    expected_target_metadata_contract_sha256: str | None = None,
    expected_target_id: str | None = None,
    expected_parent_model_sha256: str | None = None,
    expected_inventory_sha256: str | None = None,
    expected_parent_dataset_id: str | None = None,
    expected_parent_mtz_sha256: str | None = None,
    expected_d_min: float | int | None = None,
) -> dict[str, Any]:
    """Validate a Stage 3 target/resolution/anomalous metadata contract and derive its U11 map-radius branch."""
    meta_doc, meta_doc_sha = _parse_json_document_or_mapping(
        target_metadata_document,
        field_name="target_metadata_document",
    )
    for forbidden_own_digest in (
        "target_metadata_sha256",
        "target_metadata_contract_sha256",
    ):
        if forbidden_own_digest in meta_doc:
            raise ValueError(
                f"target_metadata_document.{forbidden_own_digest} is reserved for returned "
                f"target metadata receipts and cannot be embedded in an authoring "
                f"target_metadata_document; supply expected_{forbidden_own_digest} instead."
            )
    for forbidden_geom_key in _FORBIDDEN_AUTHORING_DERIVED_GEOMETRY_KEYS:
        if forbidden_geom_key in meta_doc:
            raise ValueError(
                f"target_metadata_document.{forbidden_geom_key} is a derived geometry field "
                f"and cannot be embedded in an authoring target_metadata_document."
            )
    _verify_required_expected_sha256(
        meta_doc_sha,
        expected_target_metadata_sha256,
        field_name="expected_target_metadata_sha256",
    )

    if (
        validate_non_empty_str(
            meta_doc.get("schema"),
            field_name="target_metadata_document.schema",
        )
        != ACTIVE_SITE_TARGET_METADATA_SCHEMA
    ):
        raise ValueError(
            f"target_metadata_document.schema must be "
            f"{ACTIVE_SITE_TARGET_METADATA_SCHEMA!r}, got {meta_doc.get('schema')!r}."
        )
    contract_version = validate_non_empty_str(
        meta_doc.get("contract_version"),
        field_name="target_metadata_document.contract_version",
    )
    target_id = validate_non_empty_str(
        meta_doc.get("target_id"),
        field_name="target_metadata_document.target_id",
    )
    parent_model_sha256 = validate_sha256(
        meta_doc.get("parent_model_sha256"),
        field_name="target_metadata_document.parent_model_sha256",
    )
    inventory_sha256 = validate_sha256(
        meta_doc.get("inventory_sha256"),
        field_name="target_metadata_document.inventory_sha256",
    )
    parent_dataset_id = validate_non_empty_str(
        meta_doc.get("parent_dataset_id"),
        field_name="target_metadata_document.parent_dataset_id",
    )
    parent_mtz_sha256 = validate_sha256(
        meta_doc.get("parent_mtz_sha256"),
        field_name="target_metadata_document.parent_mtz_sha256",
    )

    if inventory_record is not None:
        if not isinstance(inventory_record, Mapping):
            raise ValueError("inventory_record must be a mapping.")
        if parent_model_sha256 != inventory_record.get("parent_model_sha256"):
            raise ValueError(
                f"target_metadata_document.parent_model_sha256 ({parent_model_sha256}) "
                f"does not match inventory_record ({inventory_record.get('parent_model_sha256')})."
            )
        if inventory_sha256 != inventory_record.get("inventory_sha256"):
            raise ValueError(
                f"target_metadata_document.inventory_sha256 ({inventory_sha256}) "
                f"does not match inventory_record ({inventory_record.get('inventory_sha256')})."
            )

    if selection_contract_record is not None:
        if not isinstance(selection_contract_record, Mapping):
            raise ValueError("selection_contract_record must be a mapping.")
        if target_id != selection_contract_record.get("target_id"):
            raise ValueError(
                f"target_metadata_document.target_id ({target_id!r}) does not match "
                f"selection_contract_record.target_id ({selection_contract_record.get('target_id')!r})."
            )
        if parent_model_sha256 != selection_contract_record.get("parent_model_sha256"):
            raise ValueError(
                "target_metadata_document.parent_model_sha256 does not match "
                "selection_contract_record.parent_model_sha256."
            )
        if inventory_sha256 != selection_contract_record.get("inventory_sha256"):
            raise ValueError(
                "target_metadata_document.inventory_sha256 does not match "
                "selection_contract_record.inventory_sha256."
            )
        sel_ds = selection_contract_record.get("parent_dataset_id")
        if sel_ds is not None and parent_dataset_id != sel_ds:
            raise ValueError(
                f"target_metadata_document.parent_dataset_id ({parent_dataset_id!r}) "
                f"does not match selection_contract_record.parent_dataset_id ({sel_ds!r})."
            )
        sel_mtz = selection_contract_record.get("parent_mtz_sha256")
        if sel_mtz is not None and parent_mtz_sha256 != sel_mtz:
            raise ValueError(
                f"target_metadata_document.parent_mtz_sha256 ({parent_mtz_sha256}) "
                f"does not match selection_contract_record.parent_mtz_sha256 ({sel_mtz})."
            )

    if expected_target_id is not None:
        checked_exp_target = validate_non_empty_str(
            expected_target_id, field_name="expected_target_id"
        )
        if target_id != checked_exp_target:
            raise ValueError(
                f"target_metadata_document.target_id ({target_id!r}) does not match "
                f"expected_target_id ({checked_exp_target!r})."
            )
    _verify_required_expected_sha256(
        parent_model_sha256,
        expected_parent_model_sha256,
        field_name="expected_parent_model_sha256",
    )
    _verify_required_expected_sha256(
        inventory_sha256,
        expected_inventory_sha256,
        field_name="expected_inventory_sha256",
    )
    if expected_parent_dataset_id is not None:
        checked_exp_ds = validate_non_empty_str(
            expected_parent_dataset_id, field_name="expected_parent_dataset_id"
        )
        if parent_dataset_id != checked_exp_ds:
            raise ValueError(
                f"target_metadata_document.parent_dataset_id ({parent_dataset_id!r}) "
                f"does not match expected_parent_dataset_id ({checked_exp_ds!r})."
            )
    _verify_required_expected_sha256(
        parent_mtz_sha256,
        expected_parent_mtz_sha256,
        field_name="expected_parent_mtz_sha256",
    )

    d_min = ieee754_binary64(
        validate_finite_number(
            meta_doc.get("d_min"),
            field_name="target_metadata_document.d_min",
            strictly_positive=True,
        ),
        field_name="target_metadata_document.d_min",
    )
    for opt_d_key in ("dataset_d_min", "model_header_d_min"):
        if opt_d_key in meta_doc and meta_doc[opt_d_key] is not None:
            opt_d_val = ieee754_binary64(
                validate_finite_number(
                    meta_doc.get(opt_d_key),
                    field_name=f"target_metadata_document.{opt_d_key}",
                    strictly_positive=True,
                ),
                field_name=f"target_metadata_document.{opt_d_key}",
            )
            if opt_d_val != d_min:
                raise ValueError(
                    f"Contradictory resolution in target_metadata_document: "
                    f"d_min={d_min} vs {opt_d_key}={opt_d_val}."
                )

    if expected_d_min is not None:
        checked_exp_d_min = ieee754_binary64(
            validate_finite_number(
                expected_d_min,
                field_name="expected_d_min",
                strictly_positive=True,
            ),
            field_name="expected_d_min",
        )
        if d_min != checked_exp_d_min:
            raise ValueError(
                f"target_metadata_document.d_min={d_min} contradicts caller/dataset "
                f"expected_d_min={checked_exp_d_min}."
            )

    if d_min < MAP_RADIUS_D_MIN_SWITCH_A:
        map_radius_branch = MAP_RADIUS_BRANCH_BELOW_2A
        atomic_map_limiting_radius_a = ieee754_binary64(
            MAP_RADIUS_FIXED_BELOW_2A,
            field_name="atomic_map_limiting_radius_a",
        )
    else:
        map_radius_branch = MAP_RADIUS_BRANCH_AT_OR_ABOVE_2A
        atomic_map_limiting_radius_a = ieee754_binary64(
            MAP_RADIUS_SCALE_AT_OR_ABOVE_2A * d_min,
            field_name="atomic_map_limiting_radius_a",
        )

    if (
        "atomic_map_limiting_radius_a" in meta_doc
        and meta_doc["atomic_map_limiting_radius_a"] is not None
    ):
        claimed_radius = ieee754_binary64(
            validate_finite_number(
                meta_doc.get("atomic_map_limiting_radius_a"),
                field_name="target_metadata_document.atomic_map_limiting_radius_a",
                strictly_positive=True,
            ),
            field_name="target_metadata_document.atomic_map_limiting_radius_a",
        )
        if claimed_radius != atomic_map_limiting_radius_a:
            raise ValueError(
                f"target_metadata_document.atomic_map_limiting_radius_a={claimed_radius} "
                f"contradicts derived U11 radius {atomic_map_limiting_radius_a} for d_min={d_min}."
            )

    if "map_radius_branch" in meta_doc and meta_doc["map_radius_branch"] is not None:
        claimed_branch = validate_non_empty_str(
            meta_doc.get("map_radius_branch"),
            field_name="target_metadata_document.map_radius_branch",
        )
        if claimed_branch != map_radius_branch:
            raise ValueError(
                f"target_metadata_document.map_radius_branch={claimed_branch!r} "
                f"contradicts derived branch {map_radius_branch!r} for d_min={d_min}."
            )

    if "required_map_types" in meta_doc and meta_doc["required_map_types"] is not None:
        if list(meta_doc["required_map_types"]) != list(REQUIRED_MAP_TYPES):
            raise ValueError(
                f"target_metadata_document.required_map_types must equal "
                f"{list(REQUIRED_MAP_TYPES)}, got {meta_doc['required_map_types']!r}."
            )

    anomalous_status = validate_non_empty_str(
        meta_doc.get("anomalous_status"),
        field_name="target_metadata_document.anomalous_status",
    )
    if anomalous_status not in ANOMALOUS_STATUSES:
        raise ValueError(
            f"target_metadata_document.anomalous_status must be one of "
            f"{ANOMALOUS_STATUSES}, got {anomalous_status!r}."
        )

    raw_wavelength = meta_doc.get("wavelength_a")
    wavelength_a: float | None = None
    if raw_wavelength is not None:
        wavelength_a = ieee754_binary64(
            validate_finite_number(
                raw_wavelength,
                field_name="target_metadata_document.wavelength_a",
                strictly_positive=True,
            ),
            field_name="target_metadata_document.wavelength_a",
        )

    raw_anom_evidence = meta_doc.get("anomalous_array_evidence")
    raw_unavail_reason = meta_doc.get("unavailable_reason")

    validated_anom_evidence: dict[str, Any] | None = None
    validated_unavail_reason: str | None = None

    if anomalous_status == ANOMALOUS_STATUS_AVAILABLE:
        if wavelength_a is None:
            raise ValueError(
                "anomalous_status='available' requires a strictly positive wavelength_a."
            )
        if raw_unavail_reason is not None:
            raise ValueError(
                "anomalous_status='available' cannot also specify unavailable_reason."
            )
        if not isinstance(raw_anom_evidence, Mapping):
            raise ValueError(
                "anomalous_status='available' requires anomalous_array_evidence "
                "pinned to the same target and dataset; wavelength_a alone is insufficient."
            )
        ev_target = validate_non_empty_str(
            raw_anom_evidence.get("target_id"),
            field_name="anomalous_array_evidence.target_id",
        )
        if ev_target != target_id:
            raise ValueError(
                f"anomalous_array_evidence.target_id ({ev_target!r}) does not match "
                f"target_id ({target_id!r})."
            )
        ev_ds = validate_non_empty_str(
            raw_anom_evidence.get("dataset_id"),
            field_name="anomalous_array_evidence.dataset_id",
        )
        if ev_ds != parent_dataset_id:
            raise ValueError(
                f"anomalous_array_evidence.dataset_id ({ev_ds!r}) does not match "
                f"parent_dataset_id ({parent_dataset_id!r})."
            )
        ev_mtz = validate_sha256(
            raw_anom_evidence.get("mtz_sha256"),
            field_name="anomalous_array_evidence.mtz_sha256",
        )
        if ev_mtz != parent_mtz_sha256:
            raise ValueError(
                f"anomalous_array_evidence.mtz_sha256 ({ev_mtz}) does not match "
                f"parent_mtz_sha256 ({parent_mtz_sha256})."
            )
        raw_cols = raw_anom_evidence.get("anomalous_column_labels")
        if (
            not isinstance(raw_cols, Sequence)
            or isinstance(raw_cols, (str, bytes, bytearray))
            or len(raw_cols) < 2
        ):
            raise ValueError(
                "anomalous_array_evidence.anomalous_column_labels must be a sequence "
                "of at least 2 column labels."
            )
        checked_cols: list[str] = []
        for idx, col in enumerate(raw_cols):
            c_str = validate_non_empty_str(
                col,
                field_name=f"anomalous_array_evidence.anomalous_column_labels[{idx}]",
            )
            if c_str in checked_cols:
                raise ValueError(
                    f"Duplicate column label {c_str!r} in anomalous_column_labels."
                )
            checked_cols.append(c_str)
        ev_sha = validate_sha256(
            raw_anom_evidence.get("anomalous_evidence_sha256"),
            field_name="anomalous_array_evidence.anomalous_evidence_sha256",
        )
        validated_anom_evidence = {
            "target_id": ev_target,
            "dataset_id": ev_ds,
            "mtz_sha256": ev_mtz,
            "anomalous_column_labels": checked_cols,
            "anomalous_evidence_sha256": ev_sha,
        }
    else:
        if raw_anom_evidence is not None:
            raise ValueError(
                "anomalous_status='unavailable' cannot supply anomalous_array_evidence."
            )
        validated_unavail_reason = validate_non_empty_str(
            raw_unavail_reason,
            field_name="target_metadata_document.unavailable_reason",
        )

    payload_without_digest: dict[str, Any] = {
        "schema": ACTIVE_SITE_TARGET_METADATA_RECEIPT_SCHEMA,
        "contract_version": contract_version,
        "target_id": target_id,
        "parent_model_sha256": parent_model_sha256,
        "inventory_sha256": inventory_sha256,
        "parent_dataset_id": parent_dataset_id,
        "parent_mtz_sha256": parent_mtz_sha256,
        "target_metadata_sha256": meta_doc_sha,
        "metadata_archive_verification_status": (
            METADATA_ARCHIVE_VERIFICATION_STATUS_UNASSESSED
        ),
        "archive_truth_verified": False,
        "d_min": d_min,
        "map_radius_d_min_switch_a": MAP_RADIUS_D_MIN_SWITCH_A,
        "map_radius_branch": map_radius_branch,
        "atomic_map_limiting_radius_a": atomic_map_limiting_radius_a,
        "map_radius_scope": "per_atom_limiting_radius_not_ligand_centroid_radius",
        "required_map_types": list(REQUIRED_MAP_TYPES),
        "anomalous_status": anomalous_status,
        "wavelength_a": wavelength_a,
        "anomalous_array_evidence": validated_anom_evidence,
        "unavailable_reason": validated_unavail_reason,
        "maps_computed": False,
        "anomalous_peaks_computed": False,
        "prefreeze_ready": False,
    }
    stamped = stamp_result_free_receipt(payload_without_digest)
    contract_sha = canonical_json_sha256(stamped)
    _verify_required_expected_sha256(
        contract_sha,
        expected_target_metadata_contract_sha256,
        field_name="expected_target_metadata_contract_sha256",
    )
    stamped["target_metadata_contract_sha256"] = contract_sha
    return stamp_result_free_receipt(stamped)


# ---------------------------------------------------------------------------
# Task 2003 — Deterministic ASU-only active-site local geometry derivation
# ---------------------------------------------------------------------------


def _atom_key_tuple(atom: Mapping[str, Any]) -> AtomIdentityKey:
    return (
        atom["model_num"],
        atom["chain_id"],
        atom["resseq"],
        atom["icode"],
        atom["resname"],
        atom["atom_name"],
        atom["altloc"],
    )


def _euclidean_distance_a(
    x1: float,
    y1: float,
    z1: float,
    x2: float,
    y2: float,
    z2: float,
) -> float:
    """Compute deterministic IEEE-754 binary64 subtract-square-sum-sqrt Euclidean distance.

    Numerical scope disclosure:
    - Operands ``(x1, y1, z1)`` and ``(x2, y2, z2)`` are normalized IEEE-754 binary64 floats.
    - Component differences ``dx = x1 - x2``, ``dy = y1 - y2``, ``dz = z1 - z2``,
      left-to-right squared sum ``(dx * dx + dy * dy) + dz * dz``, and ``math.sqrt``
      are each evaluated and rounded in IEEE-754 binary64
      (``DISTANCE_MEMBERSHIP_ARITHMETIC_MODEL =
      "ieee754_binary64_subtract_square_sum_sqrt_vs_binary64_cutoff"``).
    - This is a deterministic IEEE-754 binary64 arithmetic predicate, NOT an exact
      source-decimal geometric predicate, and can differ at cutoff boundaries under
      decimal coordinate translations that alter binary64 rounding.
    """
    dx = ieee754_binary64(x1 - x2, field_name="dx")
    dy = ieee754_binary64(y1 - y2, field_name="dy")
    dz = ieee754_binary64(z1 - z2, field_name="dz")
    dist_sq = ieee754_binary64(
        dx * dx + dy * dy + dz * dz, field_name="distance_sq_a2"
    )
    return ieee754_binary64(math.sqrt(dist_sq), field_name="distance_a")


def _normalize_distance_boundary_operator(raw_operator: str) -> str:
    if raw_operator in ("<", "lt"):
        return "<"
    if raw_operator in ("<=", "le"):
        return "<="
    raise ValueError(
        f"Unsupported distance_boundary_operator {raw_operator!r}; "
        f"must be one of ('<', '<=', 'lt', 'le')."
    )


def _evaluate_distance_cutoff(
    distance_a: float,
    cutoff_a: float,
    canonical_operator: str,
) -> tuple[bool, str | None]:
    """Compare rounded IEEE-754 binary64 ``distance_a`` against binary64 ``cutoff_a``."""
    if distance_a < cutoff_a:
        return (True, None)
    if distance_a == cutoff_a:
        if canonical_operator == "<=":
            return (True, None)
        return (False, "excluded_at_exact_cutoff_under_strict_lt_operator")
    return (False, "excluded_outside_cutoff")


def _strict_receipt_values_equal(a: Any, b: Any) -> bool:
    """Compare two JSON-compatible structures with strict Python type equality at every node."""
    if type(a) is not type(b):
        return False
    if isinstance(a, dict):
        if set(a.keys()) != set(b.keys()):
            return False
        return all(_strict_receipt_values_equal(a[k], b[k]) for k in a)
    if isinstance(a, list):
        if len(a) != len(b):
            return False
        return all(_strict_receipt_values_equal(x, y) for x, y in zip(a, b))
    return bool(a == b)


def _verify_selection_contract_record_integrity(
    selection_contract_record: Any,
    *,
    expected_selection_contract: Mapping[str, Any],
) -> dict[str, Any]:
    """Verify a supplied selection_contract_record's digest and strict type-exact equality against expected."""
    if not isinstance(selection_contract_record, Mapping):
        raise ValueError("selection_contract_record must be a mapping.")
    _assert_no_forged_selection_or_metadata_claims(
        selection_contract_record, context="selection_contract_record"
    )
    claimed_sha = validate_sha256(
        selection_contract_record.get("selection_contract_sha256"),
        field_name="selection_contract_record.selection_contract_sha256",
    )
    without_sha = {
        k: v
        for k, v in selection_contract_record.items()
        if k != "selection_contract_sha256"
    }
    recomputed_sha = canonical_json_sha256(
        stamp_result_free_receipt(without_sha)
    )
    if recomputed_sha != claimed_sha:
        raise ValueError(
            f"Supplied selection_contract_record disagrees with recomputed "
            f"selection_document contract receipt at geometry boundary "
            f"(selection_contract_sha256 mismatch: claimed {claimed_sha}, "
            f"recomputed {recomputed_sha})."
        )
    cand_dict = dict(selection_contract_record)
    exp_dict = dict(expected_selection_contract)
    if (
        not _strict_receipt_values_equal(cand_dict, exp_dict)
        or canonical_json_bytes(cand_dict) != canonical_json_bytes(exp_dict)
    ):
        raise ValueError(
            "Supplied selection_contract_record disagrees with recomputed "
            "selection_document contract receipt at geometry boundary."
        )
    return exp_dict


def _evaluate_u07_pos6_group(
    pos6: tuple[int, str, int, str, str, str],
    candidates: Sequence[Mapping[str, Any]],
    *,
    is_hydrogen: bool,
) -> tuple[
    Mapping[str, Any] | None,
    list[Mapping[str, Any]],
    dict[str, Any] | None,
    dict[str, Any] | None,
]:
    """Evaluate a single (model, chain, resseq, icode, resname, atom_name) conformer group under U07.

    U07 permits highest occupancy and 'A' for an exact tie at maximum occupancy.
    It does NOT authorize lexical (e.g. 'B' < 'C') or blank-altloc ('' < 'B') tie-breaking.
    """
    ordered_cands = sorted(candidates, key=_atom_key_tuple)
    if len(ordered_cands) == 1:
        return (ordered_cands[0], [], None, None)

    max_occ = max(c["occupancy"] for c in ordered_cands)
    max_occ_ties = [c for c in ordered_cands if c["occupancy"] == max_occ]
    pop_scope = (
        "excluded_hydrogen_or_deuterium"
        if is_hydrogen
        else "non_hydrogen_heavy_atoms"
    )
    cand_keys = [list(_atom_key_tuple(c)) for c in ordered_cands]
    tied_altlocs = [c["altloc"] for c in max_occ_ties]
    tied_keys = [list(_atom_key_tuple(c)) for c in max_occ_ties]

    winner: Mapping[str, Any] | None = None
    if len(max_occ_ties) == 1:
        winner = max_occ_ties[0]
        sel_reason = "unique_max_occupancy"
    else:
        a_ties = [c for c in max_occ_ties if c["altloc"] == "A"]
        if len(a_ties) == 1:
            winner = a_ties[0]
            sel_reason = "equal_max_occupancy_tie_broken_to_altloc_a"
        else:
            winner = None
            sel_reason = (
                "unresolved_equal_max_occupancy_tie_without_altloc_a"
            )

    if winner is not None:
        winner_key = _atom_key_tuple(winner)
        secondaries = [
            c for c in ordered_cands if _atom_key_tuple(c) != winner_key
        ]
        decision = {
            "atom_identity_without_altloc": list(pos6),
            "residue_identity_key": list(pos6[:5]),
            "is_hydrogen": is_hydrogen,
            "population_scope": pop_scope,
            "resolution_status": "resolved",
            "tie_resolved": True,
            "selected_altloc": winner["altloc"],
            "selected_atom_identity_key": list(winner_key),
            "selected_occupancy": max_occ,
            "tied_max_occupancy_altlocs": tied_altlocs,
            "tied_max_occupancy_atom_keys": tied_keys,
            "candidate_atom_keys": cand_keys,
            "selection_reason": sel_reason,
        }
        return (winner, secondaries, decision, None)

    unresolved_decision = {
        "atom_identity_without_altloc": list(pos6),
        "residue_identity_key": list(pos6[:5]),
        "is_hydrogen": is_hydrogen,
        "population_scope": pop_scope,
        "resolution_status": "unresolved_tie",
        "tie_resolved": False,
        "selected_altloc": None,
        "selected_atom_identity_key": None,
        "selected_occupancy": max_occ,
        "tied_max_occupancy_altlocs": tied_altlocs,
        "tied_max_occupancy_atom_keys": tied_keys,
        "candidate_atom_keys": cand_keys,
        "selection_reason": sel_reason,
    }
    return (None, [], unresolved_decision, unresolved_decision)


def _derive_u07_conformer_projection(
    sorted_atoms: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """Derive explicit non-H U07 occ-max with 'A' tie-break primary conformer projection and excluded-H/D audit."""
    heavy_by_pos6: dict[
        tuple[int, str, int, str, str, str], list[Mapping[str, Any]]
    ] = {}
    hydrogen_by_pos6: dict[
        tuple[int, str, int, str, str, str], list[Mapping[str, Any]]
    ] = {}
    full_inventory_atom_keys: list[list[Any]] = []
    full_inventory_heavy_atom_keys: list[list[Any]] = []
    excluded_hydrogen_atom_keys: list[list[Any]] = []

    for atom in sorted_atoms:
        a_key = _atom_key_tuple(atom)
        a_key_list = list(a_key)
        full_inventory_atom_keys.append(a_key_list)
        if atom["is_hydrogen"]:
            excluded_hydrogen_atom_keys.append(a_key_list)
            hydrogen_by_pos6.setdefault(a_key[:6], []).append(atom)
        else:
            full_inventory_heavy_atom_keys.append(a_key_list)
            heavy_by_pos6.setdefault(a_key[:6], []).append(atom)

    resolved_primary_set: set[AtomIdentityKey] = set()
    resolved_primary_keys: list[list[Any]] = []
    secondary_keys: list[list[Any]] = []
    disordered_decisions: list[dict[str, Any]] = []
    unresolved_tie_groups: list[dict[str, Any]] = []
    unresolved_tie_atom_keys: list[list[Any]] = []
    unresolved_pos6_set: set[tuple[int, str, int, str, str, str]] = set()

    for pos6 in sorted(heavy_by_pos6.keys()):
        winner, secondaries, decision, unresolved = _evaluate_u07_pos6_group(
            pos6, heavy_by_pos6[pos6], is_hydrogen=False
        )
        if winner is not None:
            w_key = _atom_key_tuple(winner)
            resolved_primary_set.add(w_key)
            resolved_primary_keys.append(list(w_key))
            for sec in secondaries:
                secondary_keys.append(list(_atom_key_tuple(sec)))
        if decision is not None:
            disordered_decisions.append(decision)
        if unresolved is not None:
            unresolved_pos6_set.add(pos6)
            unresolved_tie_groups.append(unresolved)
            for c_key_list in unresolved["candidate_atom_keys"]:
                unresolved_tie_atom_keys.append(list(c_key_list))

    excluded_h_disordered_decisions: list[dict[str, Any]] = []
    excluded_h_unresolved_tie_groups: list[dict[str, Any]] = []
    excluded_h_unresolved_tie_atom_keys: list[list[Any]] = []

    for pos6 in sorted(hydrogen_by_pos6.keys()):
        _, _, h_decision, h_unresolved = _evaluate_u07_pos6_group(
            pos6, hydrogen_by_pos6[pos6], is_hydrogen=True
        )
        if h_decision is not None:
            excluded_h_disordered_decisions.append(h_decision)
        if h_unresolved is not None:
            excluded_h_unresolved_tie_groups.append(h_unresolved)
            for c_key_list in h_unresolved["candidate_atom_keys"]:
                excluded_h_unresolved_tie_atom_keys.append(list(c_key_list))

    resolved_primary_keys.sort()
    secondary_keys.sort()
    unresolved_tie_atom_keys.sort()
    excluded_h_unresolved_tie_atom_keys.sort()

    u07_projection_complete = len(unresolved_tie_groups) == 0
    u07_projection_status = (
        "resolved" if u07_projection_complete else "unresolved_tie"
    )
    u07_primary_conformer_atom_keys: list[list[Any]] | None = (
        list(resolved_primary_keys) if u07_projection_complete else None
    )
    u07_primary_conformer_atom_count: int | None = (
        len(resolved_primary_keys) if u07_projection_complete else None
    )

    return {
        "full_inventory_atom_keys": full_inventory_atom_keys,
        "full_inventory_heavy_atom_keys": full_inventory_heavy_atom_keys,
        "excluded_hydrogen_atom_keys": excluded_hydrogen_atom_keys,
        "resolved_primary_set": resolved_primary_set,
        "resolved_primary_keys": resolved_primary_keys,
        "secondary_keys": secondary_keys,
        "disordered_decisions": disordered_decisions,
        "unresolved_tie_groups": unresolved_tie_groups,
        "unresolved_tie_atom_keys": unresolved_tie_atom_keys,
        "unresolved_pos6_set": unresolved_pos6_set,
        "u07_projection_complete": u07_projection_complete,
        "u07_projection_status": u07_projection_status,
        "u07_primary_conformer_atom_keys": u07_primary_conformer_atom_keys,
        "u07_primary_conformer_atom_count": u07_primary_conformer_atom_count,
        "excluded_h_disordered_decisions": excluded_h_disordered_decisions,
        "excluded_h_unresolved_tie_groups": excluded_h_unresolved_tie_groups,
        "excluded_h_unresolved_tie_atom_keys": (
            excluded_h_unresolved_tie_atom_keys
        ),
    }


def _fraction_to_str(val: Fraction) -> str:
    if val.denominator == 1:
        return str(val.numerator)
    return f"{val.numerator}/{val.denominator}"


def _exact_rational_to_binary64_display(
    val: Fraction,
    *,
    field_name: str,
) -> tuple[float | None, str, str | None]:
    """Convert an exact rational diagnostic magnitude to a finite IEEE-754 binary64 display or explicit overflow status."""
    try:
        as_float = float(val)
    except OverflowError:
        return (
            None,
            BINARY64_DISPLAY_STATUS_OVERFLOW,
            BINARY64_DISPLAY_OVERFLOW_REASON,
        )
    if not math.isfinite(as_float):
        return (
            None,
            BINARY64_DISPLAY_STATUS_OVERFLOW,
            BINARY64_DISPLAY_OVERFLOW_REASON,
        )
    return (
        ieee754_binary64(as_float, field_name=field_name),
        BINARY64_DISPLAY_STATUS_AVAILABLE,
        None,
    )


def _compute_exact_point_set_rank_and_diagnostics(
    coords: Sequence[tuple[float, float, float]],
    *,
    atom_keys: Sequence[Sequence[Any]] | None = None,
) -> dict[str, Any]:
    """Compute exact 3D affine point-set rank (0, 1, 2, or 3), all-pairs squared diameter, and basis witnesses.

    Numerical domain and complexity:
    - Each coordinate is normalized via ``ieee754_binary64`` and converted to its exact
      rational value in ``Q`` via ``Fraction.from_float``
      (``RANK_NUMERICAL_DOMAIN_EXACT_BINARY64_RATIONAL =
      "exact_rational_over_ieee754_binary64_coordinates"``).
    - ``max_pairwise_distance_sq_a2`` and ``max_pairwise_distance_sq_exact_rational``
      are computed over ALL point pairs ``0 <= i < j < n_pts`` (fixing ``#1493``).
    - ``coordinate_matrix_rank`` is decided strictly in exact rational arithmetic via
      bounded ``O(n_pts)`` basis construction from ``coords[0]`` without float64
      rounding or cancellation (fixing ``#1495``).
    - Basis witnesses (``rank_1_witness_*``, ``rank_2_witness_*``, ``rank_3_witness_*``)
      are explicitly named as basis witnesses rather than all-subsets maxima and record
      both their defining atom keys and exact rational values alongside binary64 display
      magnitudes (or ``None`` with ``unavailable_binary64_overflow`` status when an exact
      rational magnitude exceeds the finite IEEE-754 binary64 range, fixing ``#1502``).
    """
    n_pts = len(coords)
    if atom_keys is not None and len(atom_keys) != n_pts:
        raise ValueError(
            f"atom_keys length ({len(atom_keys)}) must match coords length ({n_pts})."
        )
    exact_pts: list[tuple[Fraction, Fraction, Fraction]] = [
        (
            Fraction.from_float(ieee754_binary64(x, field_name="rank_coord_x")),
            Fraction.from_float(ieee754_binary64(y, field_name="rank_coord_y")),
            Fraction.from_float(ieee754_binary64(z, field_name="rank_coord_z")),
        )
        for x, y, z in coords
    ]

    max_pair_sq_exact = Fraction(0, 1)
    max_pair_indices: tuple[int, int] | None = None
    for i in range(n_pts):
        xi, yi, zi = exact_pts[i]
        for j in range(i + 1, n_pts):
            xj, yj, zj = exact_pts[j]
            dx_ij = xi - xj
            dy_ij = yi - yj
            dz_ij = zi - zj
            d_sq_ij = dx_ij * dx_ij + dy_ij * dy_ij + dz_ij * dz_ij
            if d_sq_ij > max_pair_sq_exact:
                max_pair_sq_exact = d_sq_ij
                max_pair_indices = (i, j)

    (
        max_pair_sq_f64,
        max_pair_sq_status,
        max_pair_sq_reason,
    ) = _exact_rational_to_binary64_display(
        max_pair_sq_exact, field_name="max_pairwise_distance_sq_a2"
    )
    max_pair_witness_keys: list[list[Any]] | None = (
        [
            list(atom_keys[max_pair_indices[0]]),
            list(atom_keys[max_pair_indices[1]]),
        ]
        if (max_pair_indices is not None and atom_keys is not None)
        else None
    )
    origin_atom_key: list[Any] | None = (
        list(atom_keys[0]) if (n_pts >= 1 and atom_keys is not None) else None
    )

    if n_pts <= 1 or max_pair_sq_exact == 0:
        return {
            "rank_numerical_domain": RANK_NUMERICAL_DOMAIN_EXACT_BINARY64_RATIONAL,
            "coordinate_matrix_rank": 0,
            "max_pairwise_distance_sq_a2": 0.0,
            "max_pairwise_distance_sq_binary64_display_status": (
                BINARY64_DISPLAY_STATUS_AVAILABLE
            ),
            "max_pairwise_distance_sq_binary64_display_unavailable_reason": (
                None
            ),
            "max_pairwise_distance_sq_exact_rational": "0",
            "max_pairwise_distance_witness_atom_keys": None,
            "rank_basis_origin_atom_key": origin_atom_key,
            "rank_1_witness_atom_keys": None,
            "rank_1_witness_displacement_exact_rational_xyz": None,
            "rank_1_witness_vector_norm_sq_exact_rational": "0",
            "rank_1_witness_vector_norm_sq_binary64_display_a2": 0.0,
            "rank_1_witness_vector_norm_sq_binary64_display_status": (
                BINARY64_DISPLAY_STATUS_AVAILABLE
            ),
            "rank_1_witness_vector_norm_sq_binary64_display_unavailable_reason": (
                None
            ),
            "rank_2_witness_atom_keys": None,
            "rank_2_witness_cross_product_exact_rational_xyz": None,
            "rank_2_witness_cross_product_norm_sq_exact_rational": "0",
            "rank_2_witness_cross_product_norm_sq_binary64_display_a4": 0.0,
            "rank_2_witness_cross_product_norm_sq_binary64_display_status": (
                BINARY64_DISPLAY_STATUS_AVAILABLE
            ),
            "rank_2_witness_cross_product_norm_sq_binary64_display_unavailable_reason": (
                None
            ),
            "rank_3_witness_atom_keys": None,
            "rank_3_witness_scalar_triple_product_abs_exact_rational": "0",
            "rank_3_witness_scalar_triple_product_abs_binary64_display_a3": 0.0,
            "rank_3_witness_scalar_triple_product_abs_binary64_display_status": (
                BINARY64_DISPLAY_STATUS_AVAILABLE
            ),
            "rank_3_witness_scalar_triple_product_abs_binary64_display_unavailable_reason": (
                None
            ),
        }

    x0, y0, z0 = exact_pts[0]
    displacements: list[tuple[Fraction, Fraction, Fraction]] = []
    b1_idx: int | None = None
    b1_norm_sq_exact = Fraction(0, 1)
    for idx in range(1, n_pts):
        xi, yi, zi = exact_pts[idx]
        vx = xi - x0
        vy = yi - y0
        vz = zi - z0
        displacements.append((vx, vy, vz))
        v_norm_sq = vx * vx + vy * vy + vz * vz
        if v_norm_sq > b1_norm_sq_exact:
            b1_norm_sq_exact = v_norm_sq
            b1_idx = idx

    assert b1_idx is not None and b1_norm_sq_exact > 0
    b1x, b1y, b1z = displacements[b1_idx - 1]
    (
        b1_norm_sq_f64,
        b1_norm_sq_status,
        b1_norm_sq_reason,
    ) = _exact_rational_to_binary64_display(
        b1_norm_sq_exact,
        field_name="rank_1_witness_vector_norm_sq_binary64_display_a2",
    )
    rank_1_witness_keys: list[list[Any]] | None = (
        [list(atom_keys[0]), list(atom_keys[b1_idx])]
        if atom_keys is not None
        else None
    )
    rank_1_disp_str = [
        _fraction_to_str(b1x),
        _fraction_to_str(b1y),
        _fraction_to_str(b1z),
    ]

    b2_idx: int | None = None
    b2_cross_exact: tuple[Fraction, Fraction, Fraction] = (
        Fraction(0, 1),
        Fraction(0, 1),
        Fraction(0, 1),
    )
    b2_cross_norm_sq_exact = Fraction(0, 1)
    for idx in range(1, n_pts):
        if idx == b1_idx:
            continue
        vx, vy, vz = displacements[idx - 1]
        cx = b1y * vz - b1z * vy
        cy = b1z * vx - b1x * vz
        cz = b1x * vy - b1y * vx
        c_norm_sq = cx * cx + cy * cy + cz * cz
        if c_norm_sq > b2_cross_norm_sq_exact:
            b2_cross_norm_sq_exact = c_norm_sq
            b2_cross_exact = (cx, cy, cz)
            b2_idx = idx

    if b2_idx is None or b2_cross_norm_sq_exact == 0:
        return {
            "rank_numerical_domain": RANK_NUMERICAL_DOMAIN_EXACT_BINARY64_RATIONAL,
            "coordinate_matrix_rank": 1,
            "max_pairwise_distance_sq_a2": max_pair_sq_f64,
            "max_pairwise_distance_sq_binary64_display_status": (
                max_pair_sq_status
            ),
            "max_pairwise_distance_sq_binary64_display_unavailable_reason": (
                max_pair_sq_reason
            ),
            "max_pairwise_distance_sq_exact_rational": _fraction_to_str(
                max_pair_sq_exact
            ),
            "max_pairwise_distance_witness_atom_keys": max_pair_witness_keys,
            "rank_basis_origin_atom_key": origin_atom_key,
            "rank_1_witness_atom_keys": rank_1_witness_keys,
            "rank_1_witness_displacement_exact_rational_xyz": rank_1_disp_str,
            "rank_1_witness_vector_norm_sq_exact_rational": _fraction_to_str(
                b1_norm_sq_exact
            ),
            "rank_1_witness_vector_norm_sq_binary64_display_a2": b1_norm_sq_f64,
            "rank_1_witness_vector_norm_sq_binary64_display_status": (
                b1_norm_sq_status
            ),
            "rank_1_witness_vector_norm_sq_binary64_display_unavailable_reason": (
                b1_norm_sq_reason
            ),
            "rank_2_witness_atom_keys": None,
            "rank_2_witness_cross_product_exact_rational_xyz": None,
            "rank_2_witness_cross_product_norm_sq_exact_rational": "0",
            "rank_2_witness_cross_product_norm_sq_binary64_display_a4": 0.0,
            "rank_2_witness_cross_product_norm_sq_binary64_display_status": (
                BINARY64_DISPLAY_STATUS_AVAILABLE
            ),
            "rank_2_witness_cross_product_norm_sq_binary64_display_unavailable_reason": (
                None
            ),
            "rank_3_witness_atom_keys": None,
            "rank_3_witness_scalar_triple_product_abs_exact_rational": "0",
            "rank_3_witness_scalar_triple_product_abs_binary64_display_a3": 0.0,
            "rank_3_witness_scalar_triple_product_abs_binary64_display_status": (
                BINARY64_DISPLAY_STATUS_AVAILABLE
            ),
            "rank_3_witness_scalar_triple_product_abs_binary64_display_unavailable_reason": (
                None
            ),
        }

    n12x, n12y, n12z = b2_cross_exact
    (
        b2_cross_norm_sq_f64,
        b2_cross_norm_sq_status,
        b2_cross_norm_sq_reason,
    ) = _exact_rational_to_binary64_display(
        b2_cross_norm_sq_exact,
        field_name="rank_2_witness_cross_product_norm_sq_binary64_display_a4",
    )
    rank_2_witness_keys: list[list[Any]] | None = (
        [list(atom_keys[0]), list(atom_keys[b1_idx]), list(atom_keys[b2_idx])]
        if atom_keys is not None
        else None
    )
    rank_2_cross_str = [
        _fraction_to_str(n12x),
        _fraction_to_str(n12y),
        _fraction_to_str(n12z),
    ]

    b3_idx: int | None = None
    b3_triple_abs_exact = Fraction(0, 1)
    for idx in range(1, n_pts):
        if idx in (b1_idx, b2_idx):
            continue
        vx, vy, vz = displacements[idx - 1]
        triple_abs = abs(n12x * vx + n12y * vy + n12z * vz)
        if triple_abs > b3_triple_abs_exact:
            b3_triple_abs_exact = triple_abs
            b3_idx = idx

    if b3_idx is None or b3_triple_abs_exact == 0:
        return {
            "rank_numerical_domain": RANK_NUMERICAL_DOMAIN_EXACT_BINARY64_RATIONAL,
            "coordinate_matrix_rank": 2,
            "max_pairwise_distance_sq_a2": max_pair_sq_f64,
            "max_pairwise_distance_sq_binary64_display_status": (
                max_pair_sq_status
            ),
            "max_pairwise_distance_sq_binary64_display_unavailable_reason": (
                max_pair_sq_reason
            ),
            "max_pairwise_distance_sq_exact_rational": _fraction_to_str(
                max_pair_sq_exact
            ),
            "max_pairwise_distance_witness_atom_keys": max_pair_witness_keys,
            "rank_basis_origin_atom_key": origin_atom_key,
            "rank_1_witness_atom_keys": rank_1_witness_keys,
            "rank_1_witness_displacement_exact_rational_xyz": rank_1_disp_str,
            "rank_1_witness_vector_norm_sq_exact_rational": _fraction_to_str(
                b1_norm_sq_exact
            ),
            "rank_1_witness_vector_norm_sq_binary64_display_a2": b1_norm_sq_f64,
            "rank_1_witness_vector_norm_sq_binary64_display_status": (
                b1_norm_sq_status
            ),
            "rank_1_witness_vector_norm_sq_binary64_display_unavailable_reason": (
                b1_norm_sq_reason
            ),
            "rank_2_witness_atom_keys": rank_2_witness_keys,
            "rank_2_witness_cross_product_exact_rational_xyz": rank_2_cross_str,
            "rank_2_witness_cross_product_norm_sq_exact_rational": _fraction_to_str(
                b2_cross_norm_sq_exact
            ),
            "rank_2_witness_cross_product_norm_sq_binary64_display_a4": (
                b2_cross_norm_sq_f64
            ),
            "rank_2_witness_cross_product_norm_sq_binary64_display_status": (
                b2_cross_norm_sq_status
            ),
            "rank_2_witness_cross_product_norm_sq_binary64_display_unavailable_reason": (
                b2_cross_norm_sq_reason
            ),
            "rank_3_witness_atom_keys": None,
            "rank_3_witness_scalar_triple_product_abs_exact_rational": "0",
            "rank_3_witness_scalar_triple_product_abs_binary64_display_a3": 0.0,
            "rank_3_witness_scalar_triple_product_abs_binary64_display_status": (
                BINARY64_DISPLAY_STATUS_AVAILABLE
            ),
            "rank_3_witness_scalar_triple_product_abs_binary64_display_unavailable_reason": (
                None
            ),
        }

    (
        b3_triple_abs_f64,
        b3_triple_abs_status,
        b3_triple_abs_reason,
    ) = _exact_rational_to_binary64_display(
        b3_triple_abs_exact,
        field_name="rank_3_witness_scalar_triple_product_abs_binary64_display_a3",
    )
    rank_3_witness_keys: list[list[Any]] | None = (
        [
            list(atom_keys[0]),
            list(atom_keys[b1_idx]),
            list(atom_keys[b2_idx]),
            list(atom_keys[b3_idx]),
        ]
        if atom_keys is not None
        else None
    )
    return {
        "rank_numerical_domain": RANK_NUMERICAL_DOMAIN_EXACT_BINARY64_RATIONAL,
        "coordinate_matrix_rank": 3,
        "max_pairwise_distance_sq_a2": max_pair_sq_f64,
        "max_pairwise_distance_sq_binary64_display_status": max_pair_sq_status,
        "max_pairwise_distance_sq_binary64_display_unavailable_reason": (
            max_pair_sq_reason
        ),
        "max_pairwise_distance_sq_exact_rational": _fraction_to_str(
            max_pair_sq_exact
        ),
        "max_pairwise_distance_witness_atom_keys": max_pair_witness_keys,
        "rank_basis_origin_atom_key": origin_atom_key,
        "rank_1_witness_atom_keys": rank_1_witness_keys,
        "rank_1_witness_displacement_exact_rational_xyz": rank_1_disp_str,
        "rank_1_witness_vector_norm_sq_exact_rational": _fraction_to_str(
            b1_norm_sq_exact
        ),
        "rank_1_witness_vector_norm_sq_binary64_display_a2": b1_norm_sq_f64,
        "rank_1_witness_vector_norm_sq_binary64_display_status": (
            b1_norm_sq_status
        ),
        "rank_1_witness_vector_norm_sq_binary64_display_unavailable_reason": (
            b1_norm_sq_reason
        ),
        "rank_2_witness_atom_keys": rank_2_witness_keys,
        "rank_2_witness_cross_product_exact_rational_xyz": rank_2_cross_str,
        "rank_2_witness_cross_product_norm_sq_exact_rational": _fraction_to_str(
            b2_cross_norm_sq_exact
        ),
        "rank_2_witness_cross_product_norm_sq_binary64_display_a4": (
            b2_cross_norm_sq_f64
        ),
        "rank_2_witness_cross_product_norm_sq_binary64_display_status": (
            b2_cross_norm_sq_status
        ),
        "rank_2_witness_cross_product_norm_sq_binary64_display_unavailable_reason": (
            b2_cross_norm_sq_reason
        ),
        "rank_3_witness_atom_keys": rank_3_witness_keys,
        "rank_3_witness_scalar_triple_product_abs_exact_rational": (
            _fraction_to_str(b3_triple_abs_exact)
        ),
        "rank_3_witness_scalar_triple_product_abs_binary64_display_a3": (
            b3_triple_abs_f64
        ),
        "rank_3_witness_scalar_triple_product_abs_binary64_display_status": (
            b3_triple_abs_status
        ),
        "rank_3_witness_scalar_triple_product_abs_binary64_display_unavailable_reason": (
            b3_triple_abs_reason
        ),
    }


def _compute_exact_point_set_rank(
    coords: Sequence[tuple[float, float, float]],
) -> tuple[int, float | None, float | None, float | None]:
    """Compute exact 3D affine point-set rank (0, 1, 2, or 3), all-pairs max squared distance, and basis witnesses."""
    diag = _compute_exact_point_set_rank_and_diagnostics(coords)
    return (
        diag["coordinate_matrix_rank"],
        diag["max_pairwise_distance_sq_a2"],
        diag["rank_2_witness_cross_product_norm_sq_binary64_display_a4"],
        diag["rank_3_witness_scalar_triple_product_abs_binary64_display_a3"],
    )


def derive_active_site_local_geometry(
    parent_model_bytes: bytes,
    *,
    annotation_document: Any,
    selection_document: Any,
    inventory_record: Mapping[str, Any] | None = None,
    classification_record: Mapping[str, Any] | None = None,
    selection_contract_record: Mapping[str, Any] | None = None,
    require_usable_frames: bool = False,
    expected_parent_model_sha256: str | None = None,
    expected_inventory_sha256: str | None = None,
    expected_annotation_document_sha256: str | None = None,
    expected_classification_contract_sha256: str | None = None,
    expected_selection_document_sha256: str | None = None,
    expected_selection_contract_sha256: str | None = None,
    expected_u07_conformer_projection_sha256: str | None = None,
    expected_local_geometry_contract_sha256: str | None = None,
    expected_target_id: str | None = None,
    expected_parent_dataset_id: str | None = None,
    expected_parent_mtz_sha256: str | None = None,
) -> dict[str, Any]:
    """Derive deterministic ASU-only active-site local geometry by replaying parent bytes and source documents."""
    if not isinstance(parent_model_bytes, bytes):
        raise ValueError(
            "derive_active_site_local_geometry requires raw parent_model_bytes (bytes); "
            "receipt-only or source-attested inputs are not accepted at the geometry boundary."
        )
    if annotation_document is None:
        raise ValueError(
            "derive_active_site_local_geometry requires annotation_document source replay; "
            "a classification_record receipt alone is not sufficient."
        )
    if selection_document is None:
        raise ValueError(
            "derive_active_site_local_geometry requires selection_document source replay; "
            "a selection_contract_record receipt alone is not sufficient."
        )

    if inventory_record is not None:
        verified_inv = verify_parent_atom_inventory_record(
            inventory_record,
            parent_model_bytes=parent_model_bytes,
            require_parent_bytes_verified=True,
        )
        _verify_required_expected_sha256(
            verified_inv["parent_model_sha256"],
            expected_parent_model_sha256,
            field_name="expected_parent_model_sha256",
        )
        _verify_required_expected_sha256(
            verified_inv["inventory_sha256"],
            expected_inventory_sha256,
            field_name="expected_inventory_sha256",
        )
    else:
        verified_inv = derive_parent_atom_inventory_from_pdb_bytes(
            parent_model_bytes,
            expected_parent_model_sha256=expected_parent_model_sha256,
        )
        _verify_required_expected_sha256(
            verified_inv["inventory_sha256"],
            expected_inventory_sha256,
            field_name="expected_inventory_sha256",
        )

    derived_cls = classify_parent_atom_inventory(
        verified_inv,
        annotation_document,
        parent_model_bytes=parent_model_bytes,
        require_parent_bytes_verified=True,
        expected_annotation_document_sha256=expected_annotation_document_sha256,
        expected_classification_contract_sha256=expected_classification_contract_sha256,
        expected_target_id=expected_target_id,
        expected_parent_model_sha256=expected_parent_model_sha256,
        expected_inventory_sha256=expected_inventory_sha256,
    )
    if classification_record is not None:
        checked_cls = _verify_classification_record_integrity(
            classification_record, verified_inventory=verified_inv
        )
        if (
            checked_cls != derived_cls
            or not _strict_receipt_values_equal(
                dict(classification_record), derived_cls
            )
            or canonical_json_bytes(classification_record)
            != canonical_json_bytes(derived_cls)
        ):
            raise ValueError(
                "Supplied classification_record disagrees with recomputed "
                "annotation_document classification at geometry boundary."
            )

    derived_sel = validate_active_site_selection_contract(
        selection_document,
        inventory_record=verified_inv,
        classification_record=derived_cls,
        annotation_document=annotation_document,
        parent_model_bytes=parent_model_bytes,
        require_parent_bytes_verified=True,
        require_resolved=True,
        expected_selection_document_sha256=expected_selection_document_sha256,
        expected_selection_contract_sha256=expected_selection_contract_sha256,
        expected_classification_contract_sha256=expected_classification_contract_sha256,
        expected_annotation_document_sha256=expected_annotation_document_sha256,
        expected_target_id=expected_target_id,
        expected_parent_model_sha256=expected_parent_model_sha256,
        expected_inventory_sha256=expected_inventory_sha256,
        expected_parent_dataset_id=expected_parent_dataset_id,
        expected_parent_mtz_sha256=expected_parent_mtz_sha256,
    )
    if selection_contract_record is not None:
        _verify_selection_contract_record_integrity(
            selection_contract_record,
            expected_selection_contract=derived_sel,
        )

    conventions = derived_sel["conventions"]
    centroid_policy = conventions["ligand_centroid_convention"][
        "selected_policy"
    ]
    receptor_dist_mode = conventions["receptor_residue_distance_mode"][
        "selected_policy"
    ]
    declared_op = conventions["distance_boundary_operator"]["selected_policy"]
    canonical_op = _normalize_distance_boundary_operator(declared_op)
    solvent_policy = conventions[
        "solvent_and_other_hetatm_eligibility_policy"
    ]["selected_policy"]
    sym_policy = conventions["symmetry_mate_inclusion_policy"][
        "selected_policy"
    ]
    altloc_policy = conventions["altloc_conformer_selection_policy"][
        "selected_policy"
    ]

    if sym_policy != "asu_only":
        raise ValueError(
            f"derive_active_site_local_geometry evaluates ASU-only coordinates "
            f"(symmetry_mate_inclusion_policy='asu_only'), got {sym_policy!r}; "
            f"symmetry expansion is not applied in this ASU-only geometry contract."
        )

    atoms_by_key, residues_by_key, _ = _index_verified_inventory(verified_inv)
    sorted_atom_keys = sorted(atoms_by_key.keys())
    sorted_atoms = [atoms_by_key[k] for k in sorted_atom_keys]

    u07_state = _derive_u07_conformer_projection(sorted_atoms)
    full_inventory_atom_keys = u07_state["full_inventory_atom_keys"]
    full_inventory_heavy_atom_keys = u07_state["full_inventory_heavy_atom_keys"]
    excluded_hydrogen_atom_keys = u07_state["excluded_hydrogen_atom_keys"]
    u07_primary_set = u07_state["resolved_primary_set"]
    u07_resolved_primary_keys = u07_state["resolved_primary_keys"]
    u07_secondary_keys = u07_state["secondary_keys"]
    u07_disordered_decisions = u07_state["disordered_decisions"]
    u07_unresolved_tie_groups = u07_state["unresolved_tie_groups"]
    u07_unresolved_tie_atom_keys = u07_state["unresolved_tie_atom_keys"]
    u07_unresolved_pos6_set = u07_state["unresolved_pos6_set"]
    u07_projection_complete = u07_state["u07_projection_complete"]
    u07_projection_status = u07_state["u07_projection_status"]
    u07_primary_conformer_atom_keys = u07_state[
        "u07_primary_conformer_atom_keys"
    ]
    u07_primary_conformer_atom_count = u07_state[
        "u07_primary_conformer_atom_count"
    ]
    excluded_h_disordered_decisions = u07_state[
        "excluded_h_disordered_decisions"
    ]
    excluded_h_unresolved_tie_groups = u07_state[
        "excluded_h_unresolved_tie_groups"
    ]
    excluded_h_unresolved_tie_atom_keys = u07_state[
        "excluded_h_unresolved_tie_atom_keys"
    ]

    if altloc_policy == "u07_occ_max_tie_a_primary_only":
        if not u07_projection_complete:
            raise ValueError(
                f"Cannot derive active-site local geometry under "
                f"altloc_conformer_selection_policy='u07_occ_max_tie_a_primary_only': "
                f"U07 non-H primary conformer projection has {len(u07_unresolved_tie_groups)} "
                f"unresolved maximum-occupancy tie group(s) without an 'A' conformer winner "
                f"({u07_unresolved_tie_groups})."
            )
        assert u07_primary_conformer_atom_keys is not None
        active_conformer_atom_keys = list(u07_primary_conformer_atom_keys)
        active_atom_inventory_scope = (
            "u07_occ_max_tie_a_primary_conformer_projection"
        )
    else:
        active_conformer_atom_keys = list(full_inventory_heavy_atom_keys)
        active_atom_inventory_scope = "full_verified_inventory_all_altlocs"

    u07_audit_gaps: list[dict[str, Any]] = []
    for ug in u07_unresolved_tie_groups:
        u07_audit_gaps.append(
            {
                "gap_type": "unresolved_u07_primary_conformer_tie",
                "population_scope": "non_hydrogen_heavy_atoms",
                "atom_identity_without_altloc": copy.deepcopy(
                    ug["atom_identity_without_altloc"]
                ),
                "residue_identity_key": copy.deepcopy(
                    ug["residue_identity_key"]
                ),
                "selected_occupancy": ug["selected_occupancy"],
                "tied_max_occupancy_altlocs": copy.deepcopy(
                    ug["tied_max_occupancy_altlocs"]
                ),
                "tied_max_occupancy_atom_keys": copy.deepcopy(
                    ug["tied_max_occupancy_atom_keys"]
                ),
                "selection_reason": ug["selection_reason"],
                "active_geometry_impact": (
                    "scoped_audit_gap_only_under_retain_all_altlocs_policy"
                ),
            }
        )
    for hug in excluded_h_unresolved_tie_groups:
        u07_audit_gaps.append(
            {
                "gap_type": "unresolved_excluded_hydrogen_conformer_tie",
                "population_scope": "excluded_hydrogen_or_deuterium",
                "atom_identity_without_altloc": copy.deepcopy(
                    hug["atom_identity_without_altloc"]
                ),
                "residue_identity_key": copy.deepcopy(
                    hug["residue_identity_key"]
                ),
                "selected_occupancy": hug["selected_occupancy"],
                "tied_max_occupancy_altlocs": copy.deepcopy(
                    hug["tied_max_occupancy_altlocs"]
                ),
                "tied_max_occupancy_atom_keys": copy.deepcopy(
                    hug["tied_max_occupancy_atom_keys"]
                ),
                "selection_reason": hug["selection_reason"],
                "active_geometry_impact": (
                    "excluded_from_non_hydrogen_u07_and_geometry_populations"
                ),
            }
        )

    polymer_res_set: set[ResidueIdentityKey] = {
        tuple(rk) for rk in derived_cls["polymer_residue_keys"]
    }
    selected_ligand_res_set: set[ResidueIdentityKey] = {
        tuple(r["residue_identity_key"])
        for r in derived_cls["selected_ligand_residues"]
    }
    flexible_tail_set: set[ResidueIdentityKey] = {
        tuple(rk) for rk in derived_sel["flexible_terminal_tail_residues"]
    }

    # 1. Derive 3.20 A metal inner coordination sphere and 4.0 A metal binding pocket for every modeled metal site.
    modeled_metal_site_geometries: list[dict[str, Any]] = []
    eligible_modeled_metal_site_count = 0
    excluded_nonprimary_metal_site_count = 0
    for m_site in derived_cls["modeled_metal_sites"]:
        m_atom_key: AtomIdentityKey = tuple(m_site["atom_identity_key"])
        m_res_key: ResidueIdentityKey = tuple(m_site["residue_identity_key"])
        m_atom = atoms_by_key[m_atom_key]
        mx, my, mz = m_atom["x"], m_atom["y"], m_atom["z"]
        m_model = m_atom["model_num"]

        if m_atom_key[:6] in u07_unresolved_pos6_set:
            u07_primary_member: bool | None = None
        else:
            u07_primary_member = bool(m_atom_key in u07_primary_set)

        anchor_conformer_eligible = not (
            altloc_policy == "u07_occ_max_tie_a_primary_only"
            and u07_primary_member is not True
        )

        if not anchor_conformer_eligible:
            excluded_nonprimary_metal_site_count += 1
            anchor_conformer_status = (
                METAL_ANCHOR_CONFORMER_STATUS_EXCLUDED_SECONDARY_U07
            )
            anchor_exclusion_reason: str | None = (
                "excluded_secondary_altloc_by_u07_occ_max_tie_a"
            )
            site_geometry_status = (
                METAL_SITE_GEOMETRY_STATUS_UNAVAILABLE_SECONDARY_ANCHOR
            )
            metal_binding_pocket_4a: dict[str, Any] = {
                "metal_atom_key": list(m_atom_key),
                "metal_residue_key": list(m_res_key),
                "element": m_site["element"],
                "anchor_atom_key": list(m_atom_key),
                "anchor_atom_keys": [list(m_atom_key)],
                "anchor_coordinates_xyz": [mx, my, mz],
                "u07_primary_conformer_member": u07_primary_member,
                "anchor_conformer_eligible": False,
                "anchor_conformer_status": anchor_conformer_status,
                "anchor_exclusion_reason": anchor_exclusion_reason,
                "pocket_status": site_geometry_status,
                "cutoff_a": BINDING_POCKET_CUTOFF_A,
                "distance_boundary_operator": canonical_op,
                "declared_distance_boundary_operator": declared_op,
                "distance_membership_arithmetic_model": (
                    DISTANCE_MEMBERSHIP_ARITHMETIC_MODEL
                ),
                "exact_source_decimal_geometry_predicate": False,
                "solvent_and_other_hetatm_eligibility_policy": solvent_policy,
                "altloc_conformer_selection_policy": altloc_policy,
                "membership_coordinate_scope": (
                    LOCAL_GEOMETRY_COORDINATE_SCOPE_ASU_ONLY
                ),
                "member_atom_count": None,
                "member_atom_keys": None,
                "member_residue_count": None,
                "member_residue_keys": None,
                "member_atoms": None,
                "excluded_atoms": None,
            }
            modeled_metal_site_geometries.append(
                {
                    "metal_atom_key": list(m_atom_key),
                    "metal_residue_key": list(m_res_key),
                    "element": m_site["element"],
                    "anchor_coordinates_xyz": [mx, my, mz],
                    "u07_primary_conformer_member": u07_primary_member,
                    "anchor_conformer_eligible": False,
                    "anchor_conformer_status": anchor_conformer_status,
                    "anchor_exclusion_reason": anchor_exclusion_reason,
                    "site_geometry_status": site_geometry_status,
                    "inner_sphere_status": site_geometry_status,
                    "binding_pocket_4a_status": site_geometry_status,
                    "canonical_element_supported": m_site[
                        "canonical_element_supported"
                    ],
                    "profile_status": m_site["profile_status"],
                    "canonical_profile": copy.deepcopy(
                        m_site["canonical_profile"]
                    ),
                    "cutoff_a": INNER_SPHERE_CUTOFF_A,
                    "distance_boundary_operator": canonical_op,
                    "declared_distance_boundary_operator": declared_op,
                    "distance_membership_arithmetic_model": (
                        DISTANCE_MEMBERSHIP_ARITHMETIC_MODEL
                    ),
                    "exact_source_decimal_geometry_predicate": False,
                    "solvent_and_other_hetatm_eligibility_policy": (
                        solvent_policy
                    ),
                    "altloc_conformer_selection_policy": altloc_policy,
                    "membership_coordinate_scope": (
                        LOCAL_GEOMETRY_COORDINATE_SCOPE_ASU_ONLY
                    ),
                    "member_atom_count": None,
                    "member_atom_keys": None,
                    "member_residue_count": None,
                    "member_residue_keys": None,
                    "member_atoms": None,
                    "excluded_atoms": None,
                    "binding_pocket_4a": metal_binding_pocket_4a,
                }
            )
            continue

        eligible_modeled_metal_site_count += 1
        anchor_conformer_status = METAL_ANCHOR_CONFORMER_STATUS_ELIGIBLE
        anchor_exclusion_reason = None
        site_geometry_status = METAL_SITE_GEOMETRY_STATUS_DERIVED

        m_member_atoms: list[dict[str, Any]] = []
        m_member_keys: list[list[Any]] = []
        m_member_res_set: set[ResidueIdentityKey] = set()
        m_excluded_atoms: list[dict[str, Any]] = []

        m_pocket_member_atoms: list[dict[str, Any]] = []
        m_pocket_member_keys: list[list[Any]] = []
        m_pocket_member_res_set: set[ResidueIdentityKey] = set()
        m_pocket_excluded_atoms: list[dict[str, Any]] = []

        for cand in sorted_atoms:
            if cand["model_num"] != m_model:
                continue
            c_key = _atom_key_tuple(cand)
            c_res_key: ResidueIdentityKey = c_key[:5]
            dist_a = _euclidean_distance_a(
                mx, my, mz, cand["x"], cand["y"], cand["z"]
            )

            base_excl_reason: str | None = None
            if c_key == m_atom_key:
                base_excl_reason = "excluded_self_anchor_atom"
            elif cand["is_hydrogen"]:
                base_excl_reason = "excluded_hydrogen_or_deuterium"
            elif (
                altloc_policy == "u07_occ_max_tie_a_primary_only"
                and c_key not in u07_primary_set
            ):
                base_excl_reason = "excluded_secondary_altloc_by_u07_occ_max_tie_a"
            elif cand["is_water"]:
                if solvent_policy not in (
                    "include_water_exclude_other_hetatm",
                    "include_water_and_other_hetatm",
                ):
                    base_excl_reason = (
                        "excluded_water_by_solvent_and_other_hetatm_policy"
                    )
            elif (
                c_res_key not in polymer_res_set
                and c_res_key not in selected_ligand_res_set
                and c_res_key != m_res_key
            ):
                if solvent_policy != "include_water_and_other_hetatm":
                    base_excl_reason = "excluded_other_hetatm_by_solvent_and_other_hetatm_policy"

            sphere_excl_reason = base_excl_reason
            if sphere_excl_reason is None:
                inside_sphere, dist_reason = _evaluate_distance_cutoff(
                    dist_a, INNER_SPHERE_CUTOFF_A, canonical_op
                )
                if not inside_sphere:
                    sphere_excl_reason = dist_reason

            if sphere_excl_reason is None:
                m_member_keys.append(list(c_key))
                m_member_res_set.add(c_res_key)
                m_member_atoms.append(
                    {
                        "atom_identity_key": list(c_key),
                        "residue_identity_key": list(c_res_key),
                        "element": cand["element"],
                        "coordinates_xyz": [cand["x"], cand["y"], cand["z"]],
                        "occupancy": cand["occupancy"],
                        "b_iso": cand["b_iso"],
                        "anchor_atom_key": list(m_atom_key),
                        "distance_a": dist_a,
                    }
                )
            else:
                m_excluded_atoms.append(
                    {
                        "atom_identity_key": list(c_key),
                        "residue_identity_key": list(c_res_key),
                        "element": cand["element"],
                        "is_hydrogen": cand["is_hydrogen"],
                        "anchor_atom_key": list(m_atom_key),
                        "distance_a": dist_a,
                        "exclusion_reason": sphere_excl_reason,
                    }
                )

            pocket_excl_reason = base_excl_reason
            if pocket_excl_reason is None:
                inside_pocket, pocket_dist_reason = _evaluate_distance_cutoff(
                    dist_a, BINDING_POCKET_CUTOFF_A, canonical_op
                )
                if not inside_pocket:
                    pocket_excl_reason = pocket_dist_reason

            if pocket_excl_reason is None:
                m_pocket_member_keys.append(list(c_key))
                m_pocket_member_res_set.add(c_res_key)
                m_pocket_member_atoms.append(
                    {
                        "atom_identity_key": list(c_key),
                        "residue_identity_key": list(c_res_key),
                        "element": cand["element"],
                        "coordinates_xyz": [cand["x"], cand["y"], cand["z"]],
                        "occupancy": cand["occupancy"],
                        "b_iso": cand["b_iso"],
                        "anchor_atom_key": list(m_atom_key),
                        "closest_anchor_atom_key": list(m_atom_key),
                        "distance_a": dist_a,
                    }
                )
            else:
                m_pocket_excluded_atoms.append(
                    {
                        "atom_identity_key": list(c_key),
                        "residue_identity_key": list(c_res_key),
                        "element": cand["element"],
                        "is_hydrogen": cand["is_hydrogen"],
                        "anchor_atom_key": list(m_atom_key),
                        "closest_anchor_atom_key": list(m_atom_key),
                        "distance_a": dist_a,
                        "exclusion_reason": pocket_excl_reason,
                    }
                )

        metal_binding_pocket_4a = {
            "metal_atom_key": list(m_atom_key),
            "metal_residue_key": list(m_res_key),
            "element": m_site["element"],
            "anchor_atom_key": list(m_atom_key),
            "anchor_atom_keys": [list(m_atom_key)],
            "anchor_coordinates_xyz": [mx, my, mz],
            "u07_primary_conformer_member": u07_primary_member,
            "anchor_conformer_eligible": True,
            "anchor_conformer_status": anchor_conformer_status,
            "anchor_exclusion_reason": None,
            "pocket_status": site_geometry_status,
            "cutoff_a": BINDING_POCKET_CUTOFF_A,
            "distance_boundary_operator": canonical_op,
            "declared_distance_boundary_operator": declared_op,
            "distance_membership_arithmetic_model": (
                DISTANCE_MEMBERSHIP_ARITHMETIC_MODEL
            ),
            "exact_source_decimal_geometry_predicate": False,
            "solvent_and_other_hetatm_eligibility_policy": solvent_policy,
            "altloc_conformer_selection_policy": altloc_policy,
            "membership_coordinate_scope": (
                LOCAL_GEOMETRY_COORDINATE_SCOPE_ASU_ONLY
            ),
            "member_atom_count": len(m_pocket_member_atoms),
            "member_atom_keys": m_pocket_member_keys,
            "member_residue_count": len(m_pocket_member_res_set),
            "member_residue_keys": [
                list(rk) for rk in sorted(m_pocket_member_res_set)
            ],
            "member_atoms": m_pocket_member_atoms,
            "excluded_atoms": m_pocket_excluded_atoms,
        }

        modeled_metal_site_geometries.append(
            {
                "metal_atom_key": list(m_atom_key),
                "metal_residue_key": list(m_res_key),
                "element": m_site["element"],
                "anchor_coordinates_xyz": [mx, my, mz],
                "u07_primary_conformer_member": u07_primary_member,
                "anchor_conformer_eligible": True,
                "anchor_conformer_status": anchor_conformer_status,
                "anchor_exclusion_reason": None,
                "site_geometry_status": site_geometry_status,
                "inner_sphere_status": site_geometry_status,
                "binding_pocket_4a_status": site_geometry_status,
                "canonical_element_supported": m_site[
                    "canonical_element_supported"
                ],
                "profile_status": m_site["profile_status"],
                "canonical_profile": copy.deepcopy(
                    m_site["canonical_profile"]
                ),
                "cutoff_a": INNER_SPHERE_CUTOFF_A,
                "distance_boundary_operator": canonical_op,
                "declared_distance_boundary_operator": declared_op,
                "distance_membership_arithmetic_model": (
                    DISTANCE_MEMBERSHIP_ARITHMETIC_MODEL
                ),
                "exact_source_decimal_geometry_predicate": False,
                "solvent_and_other_hetatm_eligibility_policy": solvent_policy,
                "altloc_conformer_selection_policy": altloc_policy,
                "membership_coordinate_scope": (
                    LOCAL_GEOMETRY_COORDINATE_SCOPE_ASU_ONLY
                ),
                "member_atom_count": len(m_member_atoms),
                "member_atom_keys": m_member_keys,
                "member_residue_count": len(m_member_res_set),
                "member_residue_keys": [
                    list(rk) for rk in sorted(m_member_res_set)
                ],
                "member_atoms": m_member_atoms,
                "excluded_atoms": m_excluded_atoms,
                "binding_pocket_4a": metal_binding_pocket_4a,
            }
        )

    # 2. Derive 4.0 A binding pocket, 4.0 A B-factor shell, and 10.0 A receptor Kabsch frame per selected ligand.
    ligand_site_geometries: list[dict[str, Any]] = []
    coverage_gaps: list[dict[str, Any]] = []

    for lig_entry in derived_cls["selected_ligand_residues"]:
        lig_res_key: ResidueIdentityKey = tuple(
            lig_entry["residue_identity_key"]
        )
        lig_model = lig_res_key[0]
        lig_res_atoms = residues_by_key[lig_res_key]

        lig_anchor_atoms: list[Mapping[str, Any]] = []
        lig_anchor_keys: list[list[Any]] = []
        for la in lig_res_atoms:
            la_key = _atom_key_tuple(la)
            if la["is_hydrogen"]:
                continue
            if (
                altloc_policy == "u07_occ_max_tie_a_primary_only"
                and la_key not in u07_primary_set
            ):
                continue
            lig_anchor_atoms.append(la)
            lig_anchor_keys.append(list(la_key))

        if not lig_anchor_atoms:
            raise ValueError(
                f"Selected ligand {list(lig_res_key)} has no eligible non-H heavy anchor atoms."
            )

        if centroid_policy == "unweighted_unique_heavy_atoms":
            lig_unresolved_ties = [
                ug
                for ug in u07_unresolved_tie_groups
                if tuple(ug["residue_identity_key"]) == lig_res_key
            ]
            if lig_unresolved_ties:
                raise ValueError(
                    f"Selected ligand {list(lig_res_key)} has unresolved U07 heavy-atom "
                    f"conformer tie(s) without an 'A' winner ({lig_unresolved_ties}); "
                    f"cannot derive primary-dependent unweighted_unique_heavy_atoms centroid."
                )
            centroid_atoms = [
                la
                for la in lig_anchor_atoms
                if _atom_key_tuple(la) in u07_primary_set
            ]
            if len(centroid_atoms) != lig_entry["unique_heavy_atom_count"]:
                raise ValueError(
                    f"Selected ligand {list(lig_res_key)} resolved primary heavy-atom count "
                    f"({len(centroid_atoms)}) does not match declared unique_heavy_atom_count "
                    f"({lig_entry['unique_heavy_atom_count']})."
                )
            n_cent = float(len(centroid_atoms))
            cx = ieee754_binary64(
                math.fsum(a["x"] for a in centroid_atoms) / n_cent,
                field_name="ligand_centroid_x",
            )
            cy = ieee754_binary64(
                math.fsum(a["y"] for a in centroid_atoms) / n_cent,
                field_name="ligand_centroid_y",
            )
            cz = ieee754_binary64(
                math.fsum(a["z"] for a in centroid_atoms) / n_cent,
                field_name="ligand_centroid_z",
            )
        else:
            centroid_atoms = list(lig_anchor_atoms)
            occ_total = ieee754_binary64(
                math.fsum(a["occupancy"] for a in centroid_atoms),
                field_name="ligand_centroid_occ_total",
            )
            if occ_total <= 0.0:
                raise ValueError(
                    f"Selected ligand {list(lig_res_key)} has zero total heavy-atom occupancy "
                    f"under occupancy_weighted_heavy_atoms centroid convention."
                )
            cx = ieee754_binary64(
                math.fsum(a["occupancy"] * a["x"] for a in centroid_atoms)
                / occ_total,
                field_name="ligand_centroid_x",
            )
            cy = ieee754_binary64(
                math.fsum(a["occupancy"] * a["y"] for a in centroid_atoms)
                / occ_total,
                field_name="ligand_centroid_y",
            )
            cz = ieee754_binary64(
                math.fsum(a["occupancy"] * a["z"] for a in centroid_atoms)
                / occ_total,
                field_name="ligand_centroid_z",
            )
        centroid_atom_keys = [list(_atom_key_tuple(a)) for a in centroid_atoms]
        ligand_centroid_xyz = [cx, cy, cz]

        pocket_member_atoms: list[dict[str, Any]] = []
        pocket_member_keys: list[list[Any]] = []
        pocket_member_res_set: set[ResidueIdentityKey] = set()
        pocket_excluded_atoms: list[dict[str, Any]] = []

        b_shell_member_atoms: list[dict[str, Any]] = []
        b_shell_member_keys: list[list[Any]] = []
        b_shell_member_res_set: set[ResidueIdentityKey] = set()
        b_shell_excluded_atoms: list[dict[str, Any]] = []

        for cand in sorted_atoms:
            if cand["model_num"] != lig_model:
                continue
            c_key = _atom_key_tuple(cand)
            c_res_key = c_key[:5]

            min_dist_a: float | None = None
            closest_anchor_key: AtomIdentityKey | None = None
            for anchor in lig_anchor_atoms:
                a_key = _atom_key_tuple(anchor)
                d_val = _euclidean_distance_a(
                    anchor["x"],
                    anchor["y"],
                    anchor["z"],
                    cand["x"],
                    cand["y"],
                    cand["z"],
                )
                if min_dist_a is None or d_val < min_dist_a:
                    min_dist_a = d_val
                    closest_anchor_key = a_key
            assert min_dist_a is not None and closest_anchor_key is not None

            excl_reason = None
            if c_res_key == lig_res_key:
                excl_reason = "excluded_self_anchor_residue"
            elif cand["is_hydrogen"]:
                excl_reason = "excluded_hydrogen_or_deuterium"
            elif (
                altloc_policy == "u07_occ_max_tie_a_primary_only"
                and c_key not in u07_primary_set
            ):
                excl_reason = "excluded_secondary_altloc_by_u07_occ_max_tie_a"
            elif c_res_key in polymer_res_set:
                excl_reason = None
            elif cand["is_water"]:
                if solvent_policy not in (
                    "include_water_exclude_other_hetatm",
                    "include_water_and_other_hetatm",
                ):
                    excl_reason = (
                        "excluded_water_by_solvent_and_other_hetatm_policy"
                    )
            else:
                if solvent_policy != "include_water_and_other_hetatm":
                    excl_reason = "excluded_other_hetatm_by_solvent_and_other_hetatm_policy"

            pocket_reason = excl_reason
            if pocket_reason is None:
                p_inside, p_dist_reason = _evaluate_distance_cutoff(
                    min_dist_a, BINDING_POCKET_CUTOFF_A, canonical_op
                )
                if not p_inside:
                    pocket_reason = p_dist_reason

            if pocket_reason is None:
                pocket_member_keys.append(list(c_key))
                pocket_member_res_set.add(c_res_key)
                pocket_member_atoms.append(
                    {
                        "atom_identity_key": list(c_key),
                        "residue_identity_key": list(c_res_key),
                        "element": cand["element"],
                        "coordinates_xyz": [cand["x"], cand["y"], cand["z"]],
                        "occupancy": cand["occupancy"],
                        "b_iso": cand["b_iso"],
                        "closest_anchor_atom_key": list(closest_anchor_key),
                        "distance_a": min_dist_a,
                    }
                )
            else:
                pocket_excluded_atoms.append(
                    {
                        "atom_identity_key": list(c_key),
                        "residue_identity_key": list(c_res_key),
                        "element": cand["element"],
                        "is_hydrogen": cand["is_hydrogen"],
                        "closest_anchor_atom_key": list(closest_anchor_key),
                        "distance_a": min_dist_a,
                        "exclusion_reason": pocket_reason,
                    }
                )

            b_reason = excl_reason
            if b_reason is None:
                b_inside, b_dist_reason = _evaluate_distance_cutoff(
                    min_dist_a, LOCAL_B_SHELL_CUTOFF_A, canonical_op
                )
                if not b_inside:
                    b_reason = b_dist_reason

            if b_reason is None:
                b_shell_member_keys.append(list(c_key))
                b_shell_member_res_set.add(c_res_key)
                occ_b_term = ieee754_binary64(
                    cand["occupancy"] * cand["b_iso"],
                    field_name="occupancy_weighted_b_term",
                )
                b_shell_member_atoms.append(
                    {
                        "atom_identity_key": list(c_key),
                        "residue_identity_key": list(c_res_key),
                        "element": cand["element"],
                        "coordinates_xyz": [cand["x"], cand["y"], cand["z"]],
                        "occupancy": cand["occupancy"],
                        "b_iso": cand["b_iso"],
                        "occupancy_weighted_b_term": occ_b_term,
                        "closest_anchor_atom_key": list(closest_anchor_key),
                        "distance_a": min_dist_a,
                    }
                )
            else:
                b_shell_excluded_atoms.append(
                    {
                        "atom_identity_key": list(c_key),
                        "residue_identity_key": list(c_res_key),
                        "element": cand["element"],
                        "is_hydrogen": cand["is_hydrogen"],
                        "occupancy": cand["occupancy"],
                        "b_iso": cand["b_iso"],
                        "closest_anchor_atom_key": list(closest_anchor_key),
                        "distance_a": min_dist_a,
                        "exclusion_reason": b_reason,
                    }
                )

        occ_denom = ieee754_binary64(
            math.fsum(a["occupancy"] for a in b_shell_member_atoms),
            field_name="occupancy_denominator",
        )
        occ_b_num = ieee754_binary64(
            math.fsum(
                a["occupancy_weighted_b_term"] for a in b_shell_member_atoms
            ),
            field_name="occupancy_weighted_b_numerator",
        )
        shell_empty = len(b_shell_member_atoms) == 0
        zero_occ_denom = occ_denom == 0.0
        if shell_empty:
            b_shell_status = B_SHELL_STATUS_EMPTY
        elif zero_occ_denom:
            b_shell_status = B_SHELL_STATUS_ZERO_DENOMINATOR
        else:
            b_shell_status = B_SHELL_STATUS_POPULATED

        binding_pocket_4a = {
            "ligand_residue_key": list(lig_res_key),
            "cutoff_a": BINDING_POCKET_CUTOFF_A,
            "distance_boundary_operator": canonical_op,
            "declared_distance_boundary_operator": declared_op,
            "distance_membership_arithmetic_model": (
                DISTANCE_MEMBERSHIP_ARITHMETIC_MODEL
            ),
            "exact_source_decimal_geometry_predicate": False,
            "solvent_and_other_hetatm_eligibility_policy": solvent_policy,
            "altloc_conformer_selection_policy": altloc_policy,
            "membership_coordinate_scope": (
                LOCAL_GEOMETRY_COORDINATE_SCOPE_ASU_ONLY
            ),
            "anchor_atom_keys": lig_anchor_keys,
            "member_atom_count": len(pocket_member_atoms),
            "member_atom_keys": pocket_member_keys,
            "member_residue_count": len(pocket_member_res_set),
            "member_residue_keys": [
                list(rk) for rk in sorted(pocket_member_res_set)
            ],
            "member_atoms": pocket_member_atoms,
            "excluded_atoms": pocket_excluded_atoms,
        }

        local_b_factor_shell_4a = {
            "ligand_residue_key": list(lig_res_key),
            "cutoff_a": LOCAL_B_SHELL_CUTOFF_A,
            "distance_boundary_operator": canonical_op,
            "declared_distance_boundary_operator": declared_op,
            "distance_membership_arithmetic_model": (
                DISTANCE_MEMBERSHIP_ARITHMETIC_MODEL
            ),
            "exact_source_decimal_geometry_predicate": False,
            "solvent_and_other_hetatm_eligibility_policy": solvent_policy,
            "altloc_conformer_selection_policy": altloc_policy,
            "membership_coordinate_scope": (
                LOCAL_GEOMETRY_COORDINATE_SCOPE_ASU_ONLY
            ),
            "anchor_atom_keys": lig_anchor_keys,
            "member_atom_count": len(b_shell_member_atoms),
            "member_atom_keys": b_shell_member_keys,
            "member_residue_count": len(b_shell_member_res_set),
            "member_residue_keys": [
                list(rk) for rk in sorted(b_shell_member_res_set)
            ],
            "member_atoms": b_shell_member_atoms,
            "occupancy_denominator": occ_denom,
            "occupancy_weighted_b_numerator": occ_b_num,
            "shell_empty": shell_empty,
            "zero_occupancy_denominator": zero_occ_denom,
            "shell_status": b_shell_status,
            "excluded_atoms": b_shell_excluded_atoms,
        }

        # Derive 10.0 A receptor residue selection before collecting N/CA/C backbone atoms.
        selected_receptor_residues: list[dict[str, Any]] = []
        selected_receptor_residue_keys: list[list[Any]] = []
        excluded_receptor_residues: list[dict[str, Any]] = []

        for r_key in sorted(residues_by_key.keys()):
            if r_key[0] != lig_model:
                continue
            r_atoms = residues_by_key[r_key]
            r_active_heavy = [
                a
                for a in r_atoms
                if not a["is_hydrogen"]
                and (
                    altloc_policy != "u07_occ_max_tie_a_primary_only"
                    or _atom_key_tuple(a) in u07_primary_set
                )
            ]

            res_excl_reason: str | None = None
            if r_key == lig_res_key:
                res_excl_reason = "excluded_self_ligand_residue"
            elif r_key not in polymer_res_set:
                res_excl_reason = "excluded_non_polymer_residue"
            elif r_key in flexible_tail_set:
                res_excl_reason = "excluded_flexible_terminal_tail_residue"

            res_dist_a: float | None = None
            closest_res_atom_key: list[Any] | None = None
            res_operand_centroid_xyz: list[float] | None = None

            if receptor_dist_mode == "any_heavy_atom_within_cutoff":
                operand_atoms = r_active_heavy
                missing_reason = "excluded_no_eligible_heavy_atoms"
            elif receptor_dist_mode == "any_backbone_n_ca_c_within_cutoff":
                operand_atoms = [
                    a
                    for a in r_active_heavy
                    if a["atom_name"] in RECEPTOR_KABSCH_BACKBONE_ATOM_NAMES
                ]
                missing_reason = "excluded_no_backbone_n_ca_c_atoms"
            elif receptor_dist_mode == "residue_ca_within_cutoff":
                operand_atoms = [
                    a for a in r_active_heavy if a["atom_name"] == "CA"
                ]
                missing_reason = "excluded_missing_ca_atom"
            else:
                operand_atoms = list(r_active_heavy)
                missing_reason = "excluded_no_eligible_heavy_atoms"

            if receptor_dist_mode == "residue_heavy_centroid_within_cutoff":
                if operand_atoms:
                    n_op = float(len(operand_atoms))
                    rcx = ieee754_binary64(
                        math.fsum(a["x"] for a in operand_atoms) / n_op,
                        field_name="res_centroid_x",
                    )
                    rcy = ieee754_binary64(
                        math.fsum(a["y"] for a in operand_atoms) / n_op,
                        field_name="res_centroid_y",
                    )
                    rcz = ieee754_binary64(
                        math.fsum(a["z"] for a in operand_atoms) / n_op,
                        field_name="res_centroid_z",
                    )
                    res_operand_centroid_xyz = [rcx, rcy, rcz]
                    res_dist_a = _euclidean_distance_a(
                        cx, cy, cz, rcx, rcy, rcz
                    )
                elif res_excl_reason is None:
                    res_excl_reason = missing_reason
            else:
                if operand_atoms:
                    for oa in operand_atoms:
                        oa_key = _atom_key_tuple(oa)
                        d_oa = _euclidean_distance_a(
                            cx, cy, cz, oa["x"], oa["y"], oa["z"]
                        )
                        if res_dist_a is None or d_oa < res_dist_a:
                            res_dist_a = d_oa
                            closest_res_atom_key = list(oa_key)
                elif res_excl_reason is None:
                    res_excl_reason = missing_reason

            if res_excl_reason is None:
                assert res_dist_a is not None
                r_inside, r_dist_reason = _evaluate_distance_cutoff(
                    res_dist_a, RECEPTOR_FRAME_CUTOFF_A, canonical_op
                )
                if not r_inside:
                    res_excl_reason = r_dist_reason

            if res_excl_reason is None:
                selected_receptor_residue_keys.append(list(r_key))
                selected_receptor_residues.append(
                    {
                        "residue_identity_key": list(r_key),
                        "distance_a": res_dist_a,
                        "closest_residue_atom_key": closest_res_atom_key,
                        "residue_centroid_xyz": res_operand_centroid_xyz,
                    }
                )
            else:
                excluded_receptor_residues.append(
                    {
                        "residue_identity_key": list(r_key),
                        "distance_a": res_dist_a,
                        "closest_residue_atom_key": closest_res_atom_key,
                        "residue_centroid_xyz": res_operand_centroid_xyz,
                        "exclusion_reason": res_excl_reason,
                    }
                )

        # Collect eligible N/CA/C backbone atoms from selected receptor residues.
        frame_atoms: list[dict[str, Any]] = []
        frame_atom_keys: list[list[Any]] = []
        u07_primary_frame_atom_keys_candidate: list[list[Any]] = []
        frame_has_unresolved_u07_backbone_tie = False
        excluded_selected_residue_atoms: list[dict[str, Any]] = []

        for r_entry in selected_receptor_residues:
            sel_r_key: ResidueIdentityKey = tuple(
                r_entry["residue_identity_key"]
            )
            for atom in residues_by_key[sel_r_key]:
                a_key = _atom_key_tuple(atom)
                dist_to_centroid = _euclidean_distance_a(
                    cx, cy, cz, atom["x"], atom["y"], atom["z"]
                )
                a_excl_reason: str | None = None
                if atom["is_hydrogen"]:
                    a_excl_reason = "excluded_hydrogen_or_deuterium"
                elif (
                    atom["atom_name"]
                    not in RECEPTOR_KABSCH_BACKBONE_ATOM_NAMES
                ):
                    a_excl_reason = "excluded_non_backbone_n_ca_c_atom"
                elif (
                    altloc_policy == "u07_occ_max_tie_a_primary_only"
                    and a_key not in u07_primary_set
                ):
                    a_excl_reason = (
                        "excluded_secondary_altloc_by_u07_occ_max_tie_a"
                    )

                if a_excl_reason is None:
                    frame_atom_keys.append(list(a_key))
                    if a_key[:6] in u07_unresolved_pos6_set:
                        frame_has_unresolved_u07_backbone_tie = True
                    elif a_key in u07_primary_set:
                        u07_primary_frame_atom_keys_candidate.append(
                            list(a_key)
                        )
                    frame_atoms.append(
                        {
                            "atom_identity_key": list(a_key),
                            "residue_identity_key": list(sel_r_key),
                            "atom_name": atom["atom_name"],
                            "element": atom["element"],
                            "coordinates_xyz": [
                                atom["x"],
                                atom["y"],
                                atom["z"],
                            ],
                            "occupancy": atom["occupancy"],
                            "b_iso": atom["b_iso"],
                            "distance_to_ligand_centroid_a": dist_to_centroid,
                        }
                    )
                else:
                    excluded_selected_residue_atoms.append(
                        {
                            "atom_identity_key": list(a_key),
                            "residue_identity_key": list(sel_r_key),
                            "atom_name": atom["atom_name"],
                            "element": atom["element"],
                            "is_hydrogen": atom["is_hydrogen"],
                            "distance_to_ligand_centroid_a": dist_to_centroid,
                            "exclusion_reason": a_excl_reason,
                        }
                    )

        u07_primary_frame_complete = not frame_has_unresolved_u07_backbone_tie
        u07_primary_frame_status = (
            "resolved" if u07_primary_frame_complete else "unresolved_tie"
        )
        u07_primary_frame_atom_keys: list[list[Any]] | None = (
            u07_primary_frame_atom_keys_candidate
            if u07_primary_frame_complete
            else None
        )

        frame_coords = [
            (
                a["coordinates_xyz"][0],
                a["coordinates_xyz"][1],
                a["coordinates_xyz"][2],
            )
            for a in frame_atoms
        ]
        rank_diag = _compute_exact_point_set_rank_and_diagnostics(
            frame_coords,
            atom_keys=frame_atom_keys,
        )
        coord_rank = rank_diag["coordinate_matrix_rank"]

        if len(frame_atoms) < 3:
            frame_usable = False
            frame_status = RECEPTOR_FRAME_STATUS_INSUFFICIENT_COUNT
            gap_reason: str | None = (
                f"Selected receptor Kabsch frame for ligand {list(lig_res_key)} "
                f"has only {len(frame_atoms)} eligible N/CA/C atom(s) (< 3 minimum "
                f"required for a noncollinear alignment frame)."
            )
        elif coord_rank == 0:
            frame_usable = False
            frame_status = RECEPTOR_FRAME_STATUS_COINCIDENT_RANK_0
            gap_reason = (
                f"Selected receptor Kabsch frame for ligand {list(lig_res_key)} "
                f"has coordinate_matrix_rank=0 (all {len(frame_atoms)} points coincide)."
            )
        elif coord_rank == 1:
            frame_usable = False
            frame_status = RECEPTOR_FRAME_STATUS_COLLINEAR_RANK_1
            gap_reason = (
                f"Selected receptor Kabsch frame for ligand {list(lig_res_key)} "
                f"is collinear (coordinate_matrix_rank=1 across {len(frame_atoms)} points) "
                f"and cannot define a usable alignment frame."
            )
        else:
            frame_usable = True
            frame_status = RECEPTOR_FRAME_STATUS_USABLE
            gap_reason = None

        if not frame_usable:
            assert gap_reason is not None
            coverage_gaps.append(
                {
                    "gap_type": "insufficient_receptor_kabsch_frame",
                    "ligand_residue_key": list(lig_res_key),
                    "frame_atom_count": len(frame_atoms),
                    "coordinate_matrix_rank": coord_rank,
                    "frame_status": frame_status,
                    "coverage_gap_reason": gap_reason,
                }
            )

        receptor_kabsch_frame_10a = {
            "ligand_residue_key": list(lig_res_key),
            "cutoff_a": RECEPTOR_FRAME_CUTOFF_A,
            "distance_boundary_operator": canonical_op,
            "declared_distance_boundary_operator": declared_op,
            "distance_membership_arithmetic_model": (
                DISTANCE_MEMBERSHIP_ARITHMETIC_MODEL
            ),
            "exact_source_decimal_geometry_predicate": False,
            "ligand_centroid_convention": centroid_policy,
            "ligand_centroid_atom_keys": centroid_atom_keys,
            "ligand_centroid_xyz": ligand_centroid_xyz,
            "receptor_residue_distance_mode": receptor_dist_mode,
            "altloc_conformer_selection_policy": altloc_policy,
            "flexible_terminal_tail_residues": copy.deepcopy(
                derived_sel["flexible_terminal_tail_residues"]
            ),
            "membership_coordinate_scope": (
                LOCAL_GEOMETRY_COORDINATE_SCOPE_ASU_ONLY
            ),
            "selected_receptor_residue_count": len(
                selected_receptor_residue_keys
            ),
            "selected_receptor_residue_keys": selected_receptor_residue_keys,
            "selected_receptor_residues": selected_receptor_residues,
            "excluded_receptor_residues": excluded_receptor_residues,
            "frame_atom_count": len(frame_atoms),
            "frame_atom_keys": frame_atom_keys,
            "u07_primary_frame_status": u07_primary_frame_status,
            "u07_primary_frame_complete": u07_primary_frame_complete,
            "u07_primary_frame_atom_keys": u07_primary_frame_atom_keys,
            "frame_atoms": frame_atoms,
            "excluded_selected_residue_atoms": excluded_selected_residue_atoms,
            "rank_numerical_domain": rank_diag["rank_numerical_domain"],
            "frame_usability_scope": (
                FRAME_USABILITY_SCOPE_COUNT_AND_EXACT_AFFINE_RANK_ONLY
            ),
            "coordinate_matrix_rank": coord_rank,
            "max_pairwise_distance_sq_a2": rank_diag[
                "max_pairwise_distance_sq_a2"
            ],
            "max_pairwise_distance_sq_binary64_display_status": rank_diag[
                "max_pairwise_distance_sq_binary64_display_status"
            ],
            "max_pairwise_distance_sq_binary64_display_unavailable_reason": (
                rank_diag[
                    "max_pairwise_distance_sq_binary64_display_unavailable_reason"
                ]
            ),
            "max_pairwise_distance_sq_exact_rational": rank_diag[
                "max_pairwise_distance_sq_exact_rational"
            ],
            "max_pairwise_distance_witness_atom_keys": rank_diag[
                "max_pairwise_distance_witness_atom_keys"
            ],
            "rank_basis_origin_atom_key": rank_diag[
                "rank_basis_origin_atom_key"
            ],
            "rank_1_witness_atom_keys": rank_diag["rank_1_witness_atom_keys"],
            "rank_1_witness_displacement_exact_rational_xyz": rank_diag[
                "rank_1_witness_displacement_exact_rational_xyz"
            ],
            "rank_1_witness_vector_norm_sq_exact_rational": rank_diag[
                "rank_1_witness_vector_norm_sq_exact_rational"
            ],
            "rank_1_witness_vector_norm_sq_binary64_display_a2": rank_diag[
                "rank_1_witness_vector_norm_sq_binary64_display_a2"
            ],
            "rank_1_witness_vector_norm_sq_binary64_display_status": rank_diag[
                "rank_1_witness_vector_norm_sq_binary64_display_status"
            ],
            "rank_1_witness_vector_norm_sq_binary64_display_unavailable_reason": (
                rank_diag[
                    "rank_1_witness_vector_norm_sq_binary64_display_unavailable_reason"
                ]
            ),
            "rank_2_witness_atom_keys": rank_diag["rank_2_witness_atom_keys"],
            "rank_2_witness_cross_product_exact_rational_xyz": rank_diag[
                "rank_2_witness_cross_product_exact_rational_xyz"
            ],
            "rank_2_witness_cross_product_norm_sq_exact_rational": rank_diag[
                "rank_2_witness_cross_product_norm_sq_exact_rational"
            ],
            "rank_2_witness_cross_product_norm_sq_binary64_display_a4": rank_diag[
                "rank_2_witness_cross_product_norm_sq_binary64_display_a4"
            ],
            "rank_2_witness_cross_product_norm_sq_binary64_display_status": (
                rank_diag[
                    "rank_2_witness_cross_product_norm_sq_binary64_display_status"
                ]
            ),
            "rank_2_witness_cross_product_norm_sq_binary64_display_unavailable_reason": (
                rank_diag[
                    "rank_2_witness_cross_product_norm_sq_binary64_display_unavailable_reason"
                ]
            ),
            "rank_3_witness_atom_keys": rank_diag["rank_3_witness_atom_keys"],
            "rank_3_witness_scalar_triple_product_abs_exact_rational": rank_diag[
                "rank_3_witness_scalar_triple_product_abs_exact_rational"
            ],
            "rank_3_witness_scalar_triple_product_abs_binary64_display_a3": (
                rank_diag[
                    "rank_3_witness_scalar_triple_product_abs_binary64_display_a3"
                ]
            ),
            "rank_3_witness_scalar_triple_product_abs_binary64_display_status": (
                rank_diag[
                    "rank_3_witness_scalar_triple_product_abs_binary64_display_status"
                ]
            ),
            "rank_3_witness_scalar_triple_product_abs_binary64_display_unavailable_reason": (
                rank_diag[
                    "rank_3_witness_scalar_triple_product_abs_binary64_display_unavailable_reason"
                ]
            ),
            "frame_usable": frame_usable,
            "frame_status": frame_status,
            "coverage_gap_reason": gap_reason,
        }

        ligand_site_geometries.append(
            {
                "ligand_residue_key": list(lig_res_key),
                "unique_heavy_atom_count": lig_entry["unique_heavy_atom_count"],
                "anchor_atom_keys": lig_anchor_keys,
                "ligand_centroid_convention": centroid_policy,
                "ligand_centroid_atom_keys": centroid_atom_keys,
                "ligand_centroid_xyz": ligand_centroid_xyz,
                "membership_coordinate_scope": (
                    LOCAL_GEOMETRY_COORDINATE_SCOPE_ASU_ONLY
                ),
                "binding_pocket_4a": binding_pocket_4a,
                "local_b_factor_shell_4a": local_b_factor_shell_4a,
                "receptor_kabsch_frame_10a": receptor_kabsch_frame_10a,
            }
        )

    if len(ligand_site_geometries) == 0:
        coverage_gaps.append(
            {
                "gap_type": "no_selected_ligand_for_receptor_kabsch_frame",
                "ligand_residue_key": None,
                "frame_atom_count": 0,
                "coordinate_matrix_rank": None,
                "frame_status": RECEPTOR_FRAME_STATUS_NOT_APPLICABLE_NO_LIGAND,
                "coverage_gap_reason": (
                    "No selected ligand residues are present (selected_ligand_count=0); "
                    "U11 10.0 A receptor Kabsch alignment frames are defined around "
                    "selected ligand centroids and are not derived for metal-only sites."
                ),
            }
        )

    all_frames_usable = (
        len(ligand_site_geometries) > 0 and len(coverage_gaps) == 0
    )
    if require_usable_frames and not all_frames_usable:
        raise ValueError(
            f"Active-site receptor Kabsch alignment frame is unusable "
            f"(coverage_gaps={coverage_gaps})."
        )

    local_geometry_status = (
        LOCAL_GEOMETRY_STATUS_DERIVED
        if all_frames_usable
        else LOCAL_GEOMETRY_STATUS_COVERAGE_GAP
    )

    payload_without_digest: dict[str, Any] = {
        "schema": ACTIVE_SITE_LOCAL_GEOMETRY_RECEIPT_SCHEMA,
        "contract_version": derived_sel["contract_version"],
        "target_id": derived_sel["target_id"],
        "parent_model_sha256": verified_inv["parent_model_sha256"],
        "inventory_sha256": verified_inv["inventory_sha256"],
        "inventory_completeness_status": verified_inv[
            "inventory_completeness_status"
        ],
        "parent_bytes_verified": verified_inv["parent_bytes_verified"],
        "parent_dataset_id": derived_sel["parent_dataset_id"],
        "parent_mtz_sha256": derived_sel["parent_mtz_sha256"],
        "annotation_document_sha256": derived_cls[
            "annotation_document_sha256"
        ],
        "classification_contract_sha256": derived_cls[
            "classification_contract_sha256"
        ],
        "selection_document_sha256": derived_sel["selection_document_sha256"],
        "selection_contract_sha256": derived_sel["selection_contract_sha256"],
        "synthetic_example_convention_only": derived_sel[
            "synthetic_example_convention_only"
        ],
        "user_selected_for_future_trials": False,
        "membership_coordinate_scope": (
            LOCAL_GEOMETRY_COORDINATE_SCOPE_ASU_ONLY
        ),
        "distance_membership_arithmetic_model": (
            DISTANCE_MEMBERSHIP_ARITHMETIC_MODEL
        ),
        "exact_source_decimal_geometry_predicate": False,
        "kabsch_frame_rank_numerical_domain": (
            RANK_NUMERICAL_DOMAIN_EXACT_BINARY64_RATIONAL
        ),
        "kabsch_frame_usability_scope": (
            FRAME_USABILITY_SCOPE_COUNT_AND_EXACT_AFFINE_RANK_ONLY
        ),
        "symmetry_expansion_applied": False,
        "u11_symmetry_expansion_complete": False,
        "pose_rmsd_computed": False,
        "ligand_fit_performed": False,
        "maps_computed": False,
        "anomalous_peaks_computed": False,
        "prefreeze_ready": False,
        "local_geometry_status": local_geometry_status,
        "all_receptor_frames_usable": all_frames_usable,
        "coverage_gaps": coverage_gaps,
        "u11_fixed_parameters": copy.deepcopy(U11_FIXED_SELECTION_PARAMETERS),
        "conventions": copy.deepcopy(derived_sel["conventions"]),
        "active_atom_inventory_scope": active_atom_inventory_scope,
        "u07_projection_status": u07_projection_status,
        "u07_projection_complete": u07_projection_complete,
        "u07_audit_gaps": u07_audit_gaps,
        "u07_conformer_projection": {
            "altloc_conformer_selection_policy": altloc_policy,
            "population_scope": "non_hydrogen_heavy_atoms_only",
            "excludes_hydrogen_and_deuterium": True,
            "u07_projection_status": u07_projection_status,
            "u07_projection_complete": u07_projection_complete,
            "full_inventory_atom_count": len(full_inventory_atom_keys),
            "full_inventory_atom_keys": full_inventory_atom_keys,
            "full_inventory_heavy_atom_count": len(
                full_inventory_heavy_atom_keys
            ),
            "full_inventory_heavy_atom_keys": full_inventory_heavy_atom_keys,
            "excluded_hydrogen_or_deuterium_atom_count": len(
                excluded_hydrogen_atom_keys
            ),
            "excluded_hydrogen_or_deuterium_atom_keys": (
                excluded_hydrogen_atom_keys
            ),
            "u07_primary_conformer_atom_count": (
                u07_primary_conformer_atom_count
            ),
            "u07_primary_conformer_atom_keys": u07_primary_conformer_atom_keys,
            "resolved_primary_conformer_atom_count": len(
                u07_resolved_primary_keys
            ),
            "resolved_primary_conformer_atom_keys": u07_resolved_primary_keys,
            "u07_secondary_altloc_atom_count": len(u07_secondary_keys),
            "u07_secondary_altloc_atom_keys": u07_secondary_keys,
            "disordered_group_count": len(u07_disordered_decisions),
            "disordered_group_decisions": u07_disordered_decisions,
            "unresolved_tie_count": len(u07_unresolved_tie_groups),
            "unresolved_tie_groups": u07_unresolved_tie_groups,
            "unresolved_tie_atom_count": len(u07_unresolved_tie_atom_keys),
            "unresolved_tie_atom_keys": u07_unresolved_tie_atom_keys,
            "excluded_hydrogen_disordered_group_count": len(
                excluded_h_disordered_decisions
            ),
            "excluded_hydrogen_disordered_group_decisions": (
                excluded_h_disordered_decisions
            ),
            "excluded_hydrogen_unresolved_tie_count": len(
                excluded_h_unresolved_tie_groups
            ),
            "excluded_hydrogen_unresolved_tie_groups": (
                excluded_h_unresolved_tie_groups
            ),
            "excluded_hydrogen_unresolved_tie_atom_count": len(
                excluded_h_unresolved_tie_atom_keys
            ),
            "excluded_hydrogen_unresolved_tie_atom_keys": (
                excluded_h_unresolved_tie_atom_keys
            ),
            "active_conformer_atom_count": len(active_conformer_atom_keys),
            "active_conformer_atom_keys": active_conformer_atom_keys,
        },
        "u07_conformer_projection_sha256": canonical_json_sha256(
            {
                "population_scope": "non_hydrogen_heavy_atoms_only",
                "excludes_hydrogen_and_deuterium": True,
                "u07_projection_status": u07_projection_status,
                "u07_projection_complete": u07_projection_complete,
                "u07_primary_conformer_atom_keys": (
                    u07_primary_conformer_atom_keys
                ),
                "resolved_primary_conformer_atom_keys": (
                    u07_resolved_primary_keys
                ),
                "u07_secondary_altloc_atom_keys": u07_secondary_keys,
                "disordered_group_decisions": u07_disordered_decisions,
                "unresolved_tie_groups": u07_unresolved_tie_groups,
                "excluded_hydrogen_disordered_group_decisions": (
                    excluded_h_disordered_decisions
                ),
                "excluded_hydrogen_unresolved_tie_groups": (
                    excluded_h_unresolved_tie_groups
                ),
            }
        ),
        "modeled_metal_site_count": len(modeled_metal_site_geometries),
        "eligible_modeled_metal_site_count": eligible_modeled_metal_site_count,
        "excluded_nonprimary_metal_site_count": (
            excluded_nonprimary_metal_site_count
        ),
        "modeled_metal_site_geometries": modeled_metal_site_geometries,
        "selected_ligand_count": len(ligand_site_geometries),
        "ligand_site_geometries": ligand_site_geometries,
    }
    _verify_required_expected_sha256(
        payload_without_digest["u07_conformer_projection_sha256"],
        expected_u07_conformer_projection_sha256,
        field_name="expected_u07_conformer_projection_sha256",
    )
    stamped = stamp_result_free_receipt(payload_without_digest)
    contract_sha = canonical_json_sha256(stamped)
    _verify_required_expected_sha256(
        contract_sha,
        expected_local_geometry_contract_sha256,
        field_name="expected_local_geometry_contract_sha256",
    )
    stamped["local_geometry_contract_sha256"] = contract_sha
    return stamp_result_free_receipt(stamped)


def verify_active_site_local_geometry_record(
    local_geometry_record: Any,
    *,
    parent_model_bytes: bytes,
    annotation_document: Any,
    selection_document: Any,
    inventory_record: Mapping[str, Any] | None = None,
    classification_record: Mapping[str, Any] | None = None,
    selection_contract_record: Mapping[str, Any] | None = None,
    require_usable_frames: bool = False,
    expected_u07_conformer_projection_sha256: str | None = None,
    expected_local_geometry_contract_sha256: str | None = None,
) -> dict[str, Any]:
    """Replay-verify a supplied active-site local geometry receipt against parent bytes and source documents."""
    if not isinstance(parent_model_bytes, bytes):
        raise ValueError(
            "verify_active_site_local_geometry_record requires raw parent_model_bytes (bytes); "
            "receipt-only or source-attested inputs are not accepted at the geometry boundary."
        )
    if annotation_document is None:
        raise ValueError(
            "verify_active_site_local_geometry_record requires annotation_document source replay; "
            "a classification_record receipt alone is not sufficient."
        )
    if selection_document is None:
        raise ValueError(
            "verify_active_site_local_geometry_record requires selection_document source replay; "
            "a selection_contract_record receipt alone is not sufficient."
        )
    loaded_rec, _ = _parse_json_document_or_mapping(
        local_geometry_record,
        field_name="local_geometry_record",
    )
    _assert_no_forged_selection_or_metadata_claims(
        loaded_rec, context="local_geometry_record"
    )
    if (
        validate_non_empty_str(
            loaded_rec.get("schema"),
            field_name="local_geometry_record.schema",
        )
        != ACTIVE_SITE_LOCAL_GEOMETRY_RECEIPT_SCHEMA
    ):
        raise ValueError(
            f"local_geometry_record.schema must be "
            f"{ACTIVE_SITE_LOCAL_GEOMETRY_RECEIPT_SCHEMA!r}."
        )
    claimed_sha = validate_sha256(
        loaded_rec.get("local_geometry_contract_sha256"),
        field_name="local_geometry_record.local_geometry_contract_sha256",
    )
    _verify_required_expected_sha256(
        claimed_sha,
        expected_local_geometry_contract_sha256,
        field_name="expected_local_geometry_contract_sha256",
    )
    claimed_u07_sha = validate_sha256(
        loaded_rec.get("u07_conformer_projection_sha256"),
        field_name="local_geometry_record.u07_conformer_projection_sha256",
    )
    _verify_required_expected_sha256(
        claimed_u07_sha,
        expected_u07_conformer_projection_sha256,
        field_name="expected_u07_conformer_projection_sha256",
    )
    without_sha = {
        k: v
        for k, v in loaded_rec.items()
        if k != "local_geometry_contract_sha256"
    }
    recomputed_payload_sha = canonical_json_sha256(
        stamp_result_free_receipt(without_sha)
    )
    if recomputed_payload_sha != claimed_sha:
        raise ValueError(
            f"local_geometry_record.local_geometry_contract_sha256 mismatch: "
            f"claimed {claimed_sha}, recomputed {recomputed_payload_sha}."
        )

    recomputed = derive_active_site_local_geometry(
        parent_model_bytes,
        annotation_document=annotation_document,
        selection_document=selection_document,
        inventory_record=inventory_record,
        classification_record=classification_record,
        selection_contract_record=selection_contract_record,
        require_usable_frames=require_usable_frames,
        expected_u07_conformer_projection_sha256=expected_u07_conformer_projection_sha256,
        expected_local_geometry_contract_sha256=expected_local_geometry_contract_sha256,
    )
    if (
        dict(loaded_rec) != recomputed
        or not _strict_receipt_values_equal(dict(loaded_rec), recomputed)
        or canonical_json_bytes(loaded_rec) != canonical_json_bytes(recomputed)
    ):
        raise ValueError(
            "Supplied local_geometry_record disagrees with recomputed active-site "
            "local geometry from parent_model_bytes and annotation/selection source replay."
        )
    return recomputed


# ---------------------------------------------------------------------------
# Task 2425 (slice of 2319) — Source-bound crystallographic symmetry context
# ---------------------------------------------------------------------------

ACTIVE_SITE_SYMMETRY_CONTEXT_SCHEMA = (
    "phenix_stage3_active_site_symmetry_context_v1"
)
ACTIVE_SITE_SYMMETRY_CONTEXT_RECEIPT_SCHEMA = (
    "phenix_stage3_active_site_symmetry_context_contract_v1"
)

SYMMETRY_COORDINATE_SETTING_STANDARD = (
    "pdb_standard_orthogonal_cartesian_reference_setting"
)
SUPPORTED_SYMMETRY_COORDINATE_SETTINGS: tuple[str, ...] = (
    SYMMETRY_COORDINATE_SETTING_STANDARD,
)
SYMMETRY_BASIS_CONVENTION_STANDARD = (
    "gemmi_standard_orthogonalization_frac_orth_v1"
)
SYMMETRY_ORIGIN_CONVENTION_STANDARD = "reference_setting_zero_origin_shift"
SYMMETRY_CONTEXT_STATUS_VALIDATED = (
    "validated_source_attested_symmetry_context"
)
SYMMETRY_EXPANSION_COMPLETENESS_STATUS_UNASSESSED = "unassessed_context_only"

GEMMI_VERSION_PIN = str(gemmi.__version__)
GEMMI_OP_DEN = int(gemmi.Op.DEN)
SYMMETRY_CONTEXT_ARITHMETIC_MODEL = (
    f"gemmi_{GEMMI_VERSION_PIN}_unitcell_ieee754_binary64_op_den{GEMMI_OP_DEN}"
)

_FORBIDDEN_SYMMETRY_CONTEXT_TRUE_KEYS: tuple[str, ...] = (
    "prefreeze_ready",
    "biological_truth_independently_verified",
    "archive_truth_verified",
    "user_selected_for_future_trials",
    "maps_computed",
    "anomalous_peaks_computed",
    "u11_symmetry_expansion_complete",
    "symmetry_expansion_applied",
    "pose_rmsd_computed",
    "ligand_fit_performed",
    "exact_source_decimal_geometry_predicate",
    "default_scientific_tolerance_selected",
    "special_position_merging_applied",
)

_ALLOWED_SYMMETRY_CONTEXT_DOCUMENT_KEYS: frozenset[str] = frozenset(
    {
        "schema",
        "contract_version",
        "target_id",
        "model_num",
        "parent_model_sha256",
        "inventory_sha256",
        "annotation_document_sha256",
        "classification_contract_sha256",
        "selection_document_sha256",
        "selection_contract_sha256",
        "target_metadata_sha256",
        "target_metadata_contract_sha256",
        "parent_dataset_id",
        "parent_mtz_sha256",
        "synthetic_example_convention_only",
        "user_selected_for_future_trials",
        "metadata_archive_verification_status",
        "archive_truth_verified",
        "unit_cell",
        "cell_a_b_c_alpha_beta_gamma",
        "space_group_symbol",
        "spacegroup_symbol",
        "space_group_number",
        "spacegroup_number",
        "space_group_hm",
        "space_group_xhm",
        "hall_symbol",
        "crystal_system",
        "point_group_hm",
        "centering_type",
        "lattice_type",
        "space_group_operations",
        "operators_xyz",
        "coordinate_setting",
        "basis_convention",
        "origin_convention",
        "origin_shift_fractional",
        "change_of_hand_or_basis_op",
    }
)


def _strict_symmetry_receipt_values_equal(a: Any, b: Any) -> bool:
    """Compare two JSON-compatible structures with strict type and IEEE-754 signbit equality."""
    if type(a) is not type(b):
        return False
    if isinstance(a, dict):
        if set(a.keys()) != set(b.keys()):
            return False
        return all(_strict_symmetry_receipt_values_equal(a[k], b[k]) for k in a)
    if isinstance(a, list):
        if len(a) != len(b):
            return False
        return all(
            _strict_symmetry_receipt_values_equal(x, y) for x, y in zip(a, b)
        )
    if isinstance(a, float):
        if math.isnan(a) or math.isnan(b):
            return False
        return bool(a == b and math.copysign(1.0, a) == math.copysign(1.0, b))
    return bool(a == b)


def _assert_no_forged_symmetry_context_node(
    node: Any,
    *,
    context: str,
    depth: int,
    active_ids: set[int],
    allow_verified_receipt_fields: bool,
) -> None:
    if depth > _MAX_GUARD_NESTING_DEPTH:
        raise ValueError(
            f"{context} exceeds maximum supported nesting depth "
            f"({_MAX_GUARD_NESTING_DEPTH})."
        )
    if node is None or isinstance(node, (str, bytes, bytearray)):
        return
    if isinstance(node, bool):
        return
    if isinstance(node, int):
        return
    if isinstance(node, float):
        if not math.isfinite(node):
            raise ValueError(f"{context} contains non-finite float {node!r}.")
        return

    node_id = id(node)
    if node_id in active_ids:
        raise ValueError(f"{context} contains a cyclic container reference.")

    if isinstance(node, Mapping):
        active_ids.add(node_id)
        try:
            for false_key in _FORBIDDEN_SYMMETRY_CONTEXT_TRUE_KEYS:
                if false_key in node:
                    val = node[false_key]
                    if not isinstance(val, bool) or val is not False:
                        raise ValueError(
                            f"{context} cannot assert {false_key}={val!r}; "
                            f"must be False."
                        )
            if not allow_verified_receipt_fields:
                for receipt_true_key in (
                    "symmetry_context_verified",
                    "parent_bytes_verified",
                ):
                    if receipt_true_key in node:
                        r_val = node[receipt_true_key]
                        if not isinstance(r_val, bool) or r_val is not False:
                            raise ValueError(
                                f"{context} cannot pre-assert "
                                f"{receipt_true_key}={r_val!r} in an authoring "
                                f"symmetry_context_document."
                            )
            if "metadata_archive_verification_status" in node:
                m_status = node["metadata_archive_verification_status"]
                if (
                    not isinstance(m_status, str)
                    or m_status != METADATA_ARCHIVE_VERIFICATION_STATUS_UNASSESSED
                ):
                    raise ValueError(
                        f"{context} cannot set metadata_archive_verification_status="
                        f"{m_status!r}; must be "
                        f"{METADATA_ARCHIVE_VERIFICATION_STATUS_UNASSESSED!r}."
                    )
            if "classification_authority_scope" in node:
                c_scope = node["classification_authority_scope"]
                if (
                    not isinstance(c_scope, str)
                    or c_scope != CLASSIFICATION_AUTHORITY_SCOPE_RETAINED_EVIDENCE
                ):
                    raise ValueError(
                        f"{context} cannot set classification_authority_scope="
                        f"{c_scope!r}; must be "
                        f"{CLASSIFICATION_AUTHORITY_SCOPE_RETAINED_EVIDENCE!r}."
                    )
            if "symmetry_expansion_completeness_status" in node:
                s_status = node["symmetry_expansion_completeness_status"]
                if (
                    not isinstance(s_status, str)
                    or s_status != SYMMETRY_EXPANSION_COMPLETENESS_STATUS_UNASSESSED
                ):
                    raise ValueError(
                        f"{context} cannot set symmetry_expansion_completeness_status="
                        f"{s_status!r}; must be "
                        f"{SYMMETRY_EXPANSION_COMPLETENESS_STATUS_UNASSESSED!r}."
                    )
            for k, v in node.items():
                child_ctx = (
                    f"{context}.{k}" if isinstance(k, str) else f"{context}[{k!r}]"
                )
                _assert_no_forged_symmetry_context_node(
                    v,
                    context=child_ctx,
                    depth=depth + 1,
                    active_ids=active_ids,
                    allow_verified_receipt_fields=allow_verified_receipt_fields,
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
                _assert_no_forged_symmetry_context_node(
                    item,
                    context=f"{context}[{idx}]",
                    depth=depth + 1,
                    active_ids=active_ids,
                    allow_verified_receipt_fields=allow_verified_receipt_fields,
                )
        finally:
            active_ids.remove(node_id)
        return

    if isinstance(node, (set, frozenset)):
        active_ids.add(node_id)
        try:
            for idx, item in enumerate(node):
                _assert_no_forged_symmetry_context_node(
                    item,
                    context=f"{context}[{idx}]",
                    depth=depth + 1,
                    active_ids=active_ids,
                    allow_verified_receipt_fields=allow_verified_receipt_fields,
                )
        finally:
            active_ids.remove(node_id)
        return


def _assert_no_forged_symmetry_context_claims(
    mapping: Mapping[str, Any],
    *,
    context: str,
    allow_verified_receipt_fields: bool = False,
) -> None:
    assert_no_forged_status_claims(mapping, context=context)
    _assert_no_forged_symmetry_context_node(
        mapping,
        context=context,
        depth=0,
        active_ids=set(),
        allow_verified_receipt_fields=allow_verified_receipt_fields,
    )


def _parse_symmetry_context_document_or_mapping(
    document: Any,
    *,
    field_name: str,
    allow_verified_receipt_fields: bool = False,
) -> tuple[dict[str, Any], str]:
    """Parse raw UTF-8 JSON bytes or a strict Mapping for symmetry context documents/receipts."""
    if isinstance(document, bytes):
        raw_sha = sha256_bytes(document, field_name=field_name)
        parsed = parse_strict_json_bytes(document, field_name=field_name)
        _assert_no_forged_symmetry_context_claims(
            parsed,
            context=field_name,
            allow_verified_receipt_fields=allow_verified_receipt_fields,
        )
        return (parsed, raw_sha)
    if isinstance(document, Mapping):
        _assert_no_forged_symmetry_context_claims(
            document,
            context=field_name,
            allow_verified_receipt_fields=allow_verified_receipt_fields,
        )
        copied = copy.deepcopy(dict(document))
        doc_sha = canonical_json_sha256(copied)
        return (copied, doc_sha)
    raise ValueError(
        f"{field_name} must be raw UTF-8 JSON bytes or a mapping, got "
        f"{type(document).__name__}."
    )


def _verify_inventory_record_integrity(
    inventory_record: Any,
    *,
    parent_model_bytes: bytes,
    expected_inventory: Mapping[str, Any],
) -> dict[str, Any]:
    """Verify a supplied inventory_record's digest and strict type/signbit equality against expected."""
    checked_inv = verify_parent_atom_inventory_record(
        inventory_record,
        parent_model_bytes=parent_model_bytes,
        require_parent_bytes_verified=True,
    )
    cand_dict = dict(inventory_record)
    exp_dict = dict(expected_inventory)
    if (
        checked_inv != exp_dict
        or cand_dict != exp_dict
        or not _strict_symmetry_receipt_values_equal(cand_dict, exp_dict)
        or canonical_json_bytes(cand_dict) != canonical_json_bytes(exp_dict)
    ):
        raise ValueError(
            "Supplied inventory_record disagrees with recomputed "
            "parent_model_bytes inventory receipt at symmetry-context boundary."
        )
    return exp_dict


def _verify_target_metadata_contract_record_integrity(
    target_metadata_contract_record: Any,
    *,
    expected_target_metadata_contract: Mapping[str, Any],
) -> dict[str, Any]:
    """Verify a supplied target_metadata_contract_record's digest and strict equality against expected."""
    if not isinstance(target_metadata_contract_record, Mapping):
        raise ValueError("target_metadata_contract_record must be a mapping.")
    _assert_no_forged_selection_or_metadata_claims(
        target_metadata_contract_record,
        context="target_metadata_contract_record",
    )
    claimed_sha = validate_sha256(
        target_metadata_contract_record.get("target_metadata_contract_sha256"),
        field_name="target_metadata_contract_record.target_metadata_contract_sha256",
    )
    without_sha = {
        k: v
        for k, v in target_metadata_contract_record.items()
        if k != "target_metadata_contract_sha256"
    }
    recomputed_sha = canonical_json_sha256(
        stamp_result_free_receipt(without_sha)
    )
    if recomputed_sha != claimed_sha:
        raise ValueError(
            f"Supplied target_metadata_contract_record disagrees with recomputed "
            f"target_metadata_document contract receipt "
            f"(target_metadata_contract_sha256 mismatch: claimed {claimed_sha}, "
            f"recomputed {recomputed_sha})."
        )
    cand_dict = dict(target_metadata_contract_record)
    exp_dict = dict(expected_target_metadata_contract)
    if (
        not _strict_symmetry_receipt_values_equal(cand_dict, exp_dict)
        or canonical_json_bytes(cand_dict) != canonical_json_bytes(exp_dict)
    ):
        raise ValueError(
            "Supplied target_metadata_contract_record disagrees with recomputed "
            "target_metadata_document contract receipt at symmetry context boundary."
        )
    return exp_dict


def _parse_and_validate_unit_cell_parameters(
    sym_doc: Mapping[str, Any],
    *,
    field_name: str = "symmetry_context_document",
) -> tuple[tuple[float, float, float, float, float, float], dict[str, float], gemmi.UnitCell]:
    """Validate unit-cell lengths and angles with strict finite binary64 checks and positive volume."""
    has_unit_cell_map = (
        "unit_cell" in sym_doc and sym_doc.get("unit_cell") is not None
    )
    has_cell_seq = (
        "cell_a_b_c_alpha_beta_gamma" in sym_doc
        and sym_doc.get("cell_a_b_c_alpha_beta_gamma") is not None
    )
    if not has_unit_cell_map and not has_cell_seq:
        raise ValueError(
            f"{field_name} must provide unit_cell or cell_a_b_c_alpha_beta_gamma."
        )

    map_tuple: tuple[float, float, float, float, float, float] | None = None
    if has_unit_cell_map:
        raw_uc = sym_doc.get("unit_cell")
        if not isinstance(raw_uc, Mapping):
            raise ValueError(f"{field_name}.unit_cell must be a mapping.")
        expected_uc_keys = ("a", "b", "c", "alpha", "beta", "gamma")
        unknown_uc_keys = sorted(set(raw_uc.keys()) - set(expected_uc_keys))
        if unknown_uc_keys:
            raise ValueError(
                f"{field_name}.unit_cell contains unsupported keys: {unknown_uc_keys}."
            )
        for req_k in expected_uc_keys:
            if req_k not in raw_uc:
                raise ValueError(
                    f"{field_name}.unit_cell is missing required parameter {req_k!r}."
                )
        ua = ieee754_binary64(
            validate_finite_number(
                raw_uc.get("a"),
                field_name=f"{field_name}.unit_cell.a",
                strictly_positive=True,
            ),
            field_name=f"{field_name}.unit_cell.a",
        )
        ub = ieee754_binary64(
            validate_finite_number(
                raw_uc.get("b"),
                field_name=f"{field_name}.unit_cell.b",
                strictly_positive=True,
            ),
            field_name=f"{field_name}.unit_cell.b",
        )
        uc = ieee754_binary64(
            validate_finite_number(
                raw_uc.get("c"),
                field_name=f"{field_name}.unit_cell.c",
                strictly_positive=True,
            ),
            field_name=f"{field_name}.unit_cell.c",
        )
        ualpha = ieee754_binary64(
            validate_finite_number(
                raw_uc.get("alpha"),
                field_name=f"{field_name}.unit_cell.alpha",
                strictly_positive=True,
            ),
            field_name=f"{field_name}.unit_cell.alpha",
        )
        ubeta = ieee754_binary64(
            validate_finite_number(
                raw_uc.get("beta"),
                field_name=f"{field_name}.unit_cell.beta",
                strictly_positive=True,
            ),
            field_name=f"{field_name}.unit_cell.beta",
        )
        ugamma = ieee754_binary64(
            validate_finite_number(
                raw_uc.get("gamma"),
                field_name=f"{field_name}.unit_cell.gamma",
                strictly_positive=True,
            ),
            field_name=f"{field_name}.unit_cell.gamma",
        )
        map_tuple = (ua, ub, uc, ualpha, ubeta, ugamma)

    seq_tuple: tuple[float, float, float, float, float, float] | None = None
    if has_cell_seq:
        raw_seq = sym_doc.get("cell_a_b_c_alpha_beta_gamma")
        if (
            isinstance(raw_seq, (str, bytes, bytearray, Mapping))
            or not isinstance(raw_seq, Sequence)
            or len(raw_seq) != 6
        ):
            raise ValueError(
                f"{field_name}.cell_a_b_c_alpha_beta_gamma must be a 6-element sequence."
            )
        vals = [
            ieee754_binary64(
                validate_finite_number(
                    raw_seq[idx],
                    field_name=f"{field_name}.cell_a_b_c_alpha_beta_gamma[{idx}]",
                    strictly_positive=True,
                ),
                field_name=f"{field_name}.cell_a_b_c_alpha_beta_gamma[{idx}]",
            )
            for idx in range(6)
        ]
        seq_tuple = (vals[0], vals[1], vals[2], vals[3], vals[4], vals[5])

    if map_tuple is not None and seq_tuple is not None and map_tuple != seq_tuple:
        raise ValueError(
            f"Contradictory unit cell in {field_name}: unit_cell={map_tuple!r} "
            f"vs cell_a_b_c_alpha_beta_gamma={seq_tuple!r}."
        )
    cell_tuple = map_tuple if map_tuple is not None else seq_tuple
    assert cell_tuple is not None
    a, b, c, alpha, beta, gamma = cell_tuple

    for angle_name, angle_val in (
        ("alpha", alpha),
        ("beta", beta),
        ("gamma", gamma),
    ):
        if not (0.0 < angle_val < 180.0):
            raise ValueError(
                f"{field_name} unit-cell angle {angle_name}={angle_val!r} must be in (0, 180) degrees."
            )

    if (
        alpha + beta + gamma >= 360.0
        or alpha >= beta + gamma
        or beta >= alpha + gamma
        or gamma >= alpha + beta
    ):
        raise ValueError(
            f"{field_name} unit-cell angles {(alpha, beta, gamma)!r} violate "
            f"crystallographic trihedral angle inequalities."
        )

    cos_a = math.cos(math.radians(alpha))
    cos_b = math.cos(math.radians(beta))
    cos_g = math.cos(math.radians(gamma))
    metric_factor = (
        1.0
        - cos_a * cos_a
        - cos_b * cos_b
        - cos_g * cos_g
        + 2.0 * cos_a * cos_b * cos_g
    )
    if not math.isfinite(metric_factor) or metric_factor <= 0.0:
        raise ValueError(
            f"{field_name} unit-cell parameters {cell_tuple!r} produce a "
            f"non-positive metric determinant factor {metric_factor!r}."
        )

    unit_cell = gemmi.UnitCell(a, b, c, alpha, beta, gamma)
    if not math.isfinite(unit_cell.volume) or unit_cell.volume <= 0.0:
        raise ValueError(
            f"{field_name} unit-cell parameters {cell_tuple!r} produce a "
            f"non-positive Gemmi unit-cell volume {unit_cell.volume!r}."
        )

    orth_rows = unit_cell.orth.mat.tolist()
    frac_rows = unit_cell.frac.mat.tolist()
    for mat_name, mat_rows in (("orth", orth_rows), ("frac", frac_rows)):
        for r_idx, row in enumerate(mat_rows):
            for c_idx, elem in enumerate(row):
                if not math.isfinite(elem):
                    raise ValueError(
                        f"{field_name} unit-cell {mat_name}[{r_idx}][{c_idx}] "
                        f"is non-finite ({elem!r})."
                    )

    unit_cell_dict = {
        "a": a,
        "b": b,
        "c": c,
        "alpha": alpha,
        "beta": beta,
        "gamma": gamma,
    }
    return cell_tuple, unit_cell_dict, unit_cell


def _exact_angle_cosine_fraction(angle_deg: float) -> Fraction:
    """Return exact rational cosine for crystallographic special angles (60, 90, 120 deg) or exact binary64 Fraction."""
    if angle_deg == 90.0:
        return Fraction(0, 1)
    if angle_deg == 120.0:
        return Fraction(-1, 2)
    if angle_deg == 60.0:
        return Fraction(1, 2)
    return Fraction(math.cos(math.radians(angle_deg)))


def _validate_exact_unit_cell_spacegroup_compatibility(
    cell_tuple: tuple[float, float, float, float, float, float],
    sg: gemmi.SpaceGroup,
    *,
    field_name: str = "symmetry_context_document",
) -> None:
    """Validate exact zero-tolerance reference-setting crystal-system metric constraints and exact symbolic metric-tensor invariance."""
    a, b, c, alpha, beta, gamma = cell_tuple
    crystal_system = str(sg.crystal_system_str()).lower()

    if crystal_system == "triclinic":
        pass
    elif crystal_system == "monoclinic":
        # Standard reference setting in Gemmi is unique axis b (alpha == 90, gamma == 90).
        if alpha != 90.0 or gamma != 90.0:
            raise ValueError(
                f"{field_name} unit cell {cell_tuple!r} violates exact monoclinic "
                f"reference-setting metric constraints (requires alpha == 90.0 and "
                f"gamma == 90.0 with zero tolerance) for space group {sg.xhm()!r}."
            )
    elif crystal_system == "orthorhombic":
        if alpha != 90.0 or beta != 90.0 or gamma != 90.0:
            raise ValueError(
                f"{field_name} unit cell {cell_tuple!r} violates exact orthorhombic "
                f"metric constraints (requires alpha == 90.0, beta == 90.0, gamma == 90.0 "
                f"with zero tolerance) for space group {sg.xhm()!r}."
            )
    elif crystal_system == "tetragonal":
        if a != b or alpha != 90.0 or beta != 90.0 or gamma != 90.0:
            raise ValueError(
                f"{field_name} unit cell {cell_tuple!r} violates exact tetragonal "
                f"metric constraints (requires a == b and alpha == beta == gamma == 90.0 "
                f"with zero tolerance) for space group {sg.xhm()!r}."
            )
    elif crystal_system in ("trigonal", "hexagonal"):
        # Standard reference setting in Gemmi is hexagonal axes (:H): a == b, alpha == beta == 90, gamma == 120.
        if a != b or alpha != 90.0 or beta != 90.0 or gamma != 120.0:
            raise ValueError(
                f"{field_name} unit cell {cell_tuple!r} violates exact {crystal_system} "
                f"reference-setting metric constraints (requires a == b, alpha == beta == 90.0, "
                f"and gamma == 120.0 with zero tolerance) for space group {sg.xhm()!r}."
            )
    elif crystal_system == "cubic":
        if a != b or b != c or alpha != 90.0 or beta != 90.0 or gamma != 90.0:
            raise ValueError(
                f"{field_name} unit cell {cell_tuple!r} violates exact cubic "
                f"metric constraints (requires a == b == c and alpha == beta == gamma == 90.0 "
                f"with zero tolerance) for space group {sg.xhm()!r}."
            )
    else:
        raise ValueError(
            f"Unsupported crystal system {crystal_system!r} for space group {sg.xhm()!r}."
        )

    fa = Fraction(a)
    fb = Fraction(b)
    fc = Fraction(c)
    g12 = fa * fb * _exact_angle_cosine_fraction(gamma)
    g13 = fa * fc * _exact_angle_cosine_fraction(beta)
    g23 = fb * fc * _exact_angle_cosine_fraction(alpha)
    metric_tensor: tuple[tuple[Fraction, Fraction, Fraction], ...] = (
        (fa * fa, g12, g13),
        (g12, fb * fb, g23),
        (g13, g23, fc * fc),
    )
    den_sq = Fraction(GEMMI_OP_DEN * GEMMI_OP_DEN, 1)
    for op in sg.operations():
        rot = op.rot
        for i in range(3):
            for j in range(3):
                transformed_ij = Fraction(0, 1)
                for p in range(3):
                    r_pi = Fraction(int(rot[p][i]), 1)
                    if r_pi == 0:
                        continue
                    for q in range(3):
                        r_qj = Fraction(int(rot[q][j]), 1)
                        if r_qj == 0:
                            continue
                        transformed_ij += r_pi * metric_tensor[p][q] * r_qj
                if transformed_ij != metric_tensor[i][j] * den_sq:
                    raise ValueError(
                        f"{field_name} unit cell {cell_tuple!r} is metrically incompatible "
                        f"with space group {sg.xhm()!r} (number {sg.number}) operation "
                        f"{op.triplet()!r} under exact reference-setting metric-tensor invariance."
                    )


def _validate_pdb_crystallographic_cards_against_context(
    parent_model_bytes: bytes,
    *,
    cell_tuple: tuple[float, float, float, float, float, float],
    sg: gemmi.SpaceGroup,
) -> tuple[bool, bool | None]:
    """Cross-check raw PDB CRYST1/ORIGXn/SCALEn cards if present in parent_model_bytes."""
    parent_text = parent_model_bytes.decode("utf-8")
    cryst1_lines: list[tuple[int, str]] = []
    scale_lines: list[tuple[int, str]] = []
    origx_lines: list[tuple[int, str]] = []

    for line_no, line in enumerate(parent_text.splitlines(), start=1):
        rec6 = line[:6].upper()
        if rec6 == "CRYST1":
            cryst1_lines.append((line_no, line))
        elif rec6 in ("SCALE1", "SCALE2", "SCALE3"):
            scale_lines.append((line_no, line))
        elif rec6 in ("ORIGX1", "ORIGX2", "ORIGX3"):
            origx_lines.append((line_no, line))

    if origx_lines:
        raise ValueError(
            f"parent_model_bytes contains PDB ORIGXn card(s) at line "
            f"{origx_lines[0][0]}; explicit ORIGXn coordinate transformations are "
            f"unsupported by {SYMMETRY_COORDINATE_SETTING_STANDARD!r}."
        )
    if scale_lines:
        raise ValueError(
            f"parent_model_bytes contains PDB SCALEn card(s) at line "
            f"{scale_lines[0][0]}; explicit SCALEn fractionalization overrides are "
            f"unsupported by {SYMMETRY_COORDINATE_SETTING_STANDARD!r}."
        )

    if not cryst1_lines:
        return (False, None)
    if len(cryst1_lines) > 1:
        raise ValueError(
            f"parent_model_bytes contains multiple CRYST1 cards (lines "
            f"{[ln for ln, _ in cryst1_lines]}); at most one CRYST1 card is permitted."
        )

    cryst_line_no, cryst_line = cryst1_lines[0]
    if len(cryst_line) < 55:
        raise ValueError(
            f"Line {cryst_line_no}: malformed PDB CRYST1 card (length {len(cryst_line)} < 55)."
        )
    try:
        cryst_cell = (
            ieee754_binary64(
                float(cryst_line[6:15].strip()), field_name="CRYST1.a"
            ),
            ieee754_binary64(
                float(cryst_line[15:24].strip()), field_name="CRYST1.b"
            ),
            ieee754_binary64(
                float(cryst_line[24:33].strip()), field_name="CRYST1.c"
            ),
            ieee754_binary64(
                float(cryst_line[33:40].strip()), field_name="CRYST1.alpha"
            ),
            ieee754_binary64(
                float(cryst_line[40:47].strip()), field_name="CRYST1.beta"
            ),
            ieee754_binary64(
                float(cryst_line[47:54].strip()), field_name="CRYST1.gamma"
            ),
        )
    except ValueError as exc:
        raise ValueError(
            f"Line {cryst_line_no}: invalid numeric field in PDB CRYST1 card: {exc}"
        ) from exc

    if cryst_cell != cell_tuple:
        raise ValueError(
            f"Line {cryst_line_no}: PDB CRYST1 unit cell {cryst_cell!r} disagrees "
            f"with symmetry_context_document unit cell {cell_tuple!r} (zero tolerance)."
        )

    cryst_sg_raw = cryst_line[55:66].strip()
    if not cryst_sg_raw:
        raise ValueError(
            f"Line {cryst_line_no}: PDB CRYST1 card is missing a space-group symbol in columns 56-66."
        )
    cryst_sg = gemmi.find_spacegroup_by_name(cryst_sg_raw)
    if (
        cryst_sg is None
        or cryst_sg.number != sg.number
        or cryst_sg.xhm() != sg.xhm()
        or set(cryst_sg.operations()) != set(sg.operations())
    ):
        raise ValueError(
            f"Line {cryst_line_no}: PDB CRYST1 space group {cryst_sg_raw!r} disagrees "
            f"with symmetry_context_document space group {sg.xhm()!r} (number {sg.number})."
        )
    return (True, True)


def build_active_site_symmetry_context_document(
    *,
    target_id: str,
    parent_model_sha256: str,
    inventory_sha256: str,
    annotation_document_sha256: str,
    classification_contract_sha256: str,
    selection_document_sha256: str,
    selection_contract_sha256: str,
    target_metadata_sha256: str,
    target_metadata_contract_sha256: str,
    parent_dataset_id: str,
    parent_mtz_sha256: str,
    unit_cell: Sequence[float | int] | Mapping[str, float | int],
    space_group_symbol: str,
    space_group_operations: Sequence[str] | None = None,
    coordinate_setting: str = SYMMETRY_COORDINATE_SETTING_STANDARD,
    model_num: int = 1,
    contract_version: str = "1.0.0",
    synthetic_example_convention_only: bool = True,
) -> dict[str, Any]:
    """Build a canonical source-bound Stage 3 active-site symmetry context document."""
    checked_target_id = validate_non_empty_str(target_id, field_name="target_id")
    checked_model_num = validate_strict_int(
        model_num, field_name="model_num", min_value=1
    )
    checked_version = validate_non_empty_str(
        contract_version, field_name="contract_version"
    )
    checked_parent_sha = validate_sha256(
        parent_model_sha256, field_name="parent_model_sha256"
    )
    checked_inv_sha = validate_sha256(
        inventory_sha256, field_name="inventory_sha256"
    )
    checked_ann_sha = validate_sha256(
        annotation_document_sha256, field_name="annotation_document_sha256"
    )
    checked_cls_sha = validate_sha256(
        classification_contract_sha256,
        field_name="classification_contract_sha256",
    )
    checked_sel_doc_sha = validate_sha256(
        selection_document_sha256, field_name="selection_document_sha256"
    )
    checked_sel_sha = validate_sha256(
        selection_contract_sha256, field_name="selection_contract_sha256"
    )
    checked_meta_doc_sha = validate_sha256(
        target_metadata_sha256, field_name="target_metadata_sha256"
    )
    checked_meta_sha = validate_sha256(
        target_metadata_contract_sha256,
        field_name="target_metadata_contract_sha256",
    )
    checked_dataset_id = validate_non_empty_str(
        parent_dataset_id, field_name="parent_dataset_id"
    )
    checked_mtz_sha = validate_sha256(
        parent_mtz_sha256, field_name="parent_mtz_sha256"
    )
    checked_synth = validate_strict_bool(
        synthetic_example_convention_only,
        field_name="synthetic_example_convention_only",
    )
    checked_setting = validate_non_empty_str(
        coordinate_setting, field_name="coordinate_setting"
    )
    checked_sg_symbol = validate_non_empty_str(
        space_group_symbol, field_name="space_group_symbol"
    )

    if isinstance(unit_cell, Mapping):
        temp_cell_input: dict[str, Any] = {"unit_cell": dict(unit_cell)}
    elif isinstance(unit_cell, Sequence) and not isinstance(
        unit_cell, (str, bytes, bytearray)
    ):
        temp_cell_input = {"cell_a_b_c_alpha_beta_gamma": list(unit_cell)}
    else:
        raise ValueError(
            "unit_cell must be a 6-element sequence or {a, b, c, alpha, beta, gamma} mapping."
        )
    cell_tuple, unit_cell_dict, _ = _parse_and_validate_unit_cell_parameters(
        temp_cell_input, field_name="build_active_site_symmetry_context_document"
    )

    if space_group_operations is None:
        sg = gemmi.find_spacegroup_by_name(checked_sg_symbol)
        if sg is None:
            raise ValueError(
                f"Unrecognized space_group_symbol {checked_sg_symbol!r}."
            )
        ops_list = [op.triplet() for op in sg.operations()]
    else:
        if isinstance(
            space_group_operations, (str, bytes, bytearray, Mapping)
        ) or not isinstance(space_group_operations, Sequence):
            raise ValueError(
                "space_group_operations must be a sequence of operation strings."
            )
        ops_list = [
            validate_non_empty_str(
                op_str, field_name=f"space_group_operations[{idx}]"
            )
            for idx, op_str in enumerate(space_group_operations)
        ]

    return {
        "schema": ACTIVE_SITE_SYMMETRY_CONTEXT_SCHEMA,
        "contract_version": checked_version,
        "target_id": checked_target_id,
        "model_num": checked_model_num,
        "parent_model_sha256": checked_parent_sha,
        "inventory_sha256": checked_inv_sha,
        "annotation_document_sha256": checked_ann_sha,
        "classification_contract_sha256": checked_cls_sha,
        "selection_document_sha256": checked_sel_doc_sha,
        "selection_contract_sha256": checked_sel_sha,
        "target_metadata_sha256": checked_meta_doc_sha,
        "target_metadata_contract_sha256": checked_meta_sha,
        "parent_dataset_id": checked_dataset_id,
        "parent_mtz_sha256": checked_mtz_sha,
        "synthetic_example_convention_only": checked_synth,
        "user_selected_for_future_trials": False,
        "metadata_archive_verification_status": (
            METADATA_ARCHIVE_VERIFICATION_STATUS_UNASSESSED
        ),
        "archive_truth_verified": False,
        "unit_cell": unit_cell_dict,
        "cell_a_b_c_alpha_beta_gamma": list(cell_tuple),
        "space_group_symbol": checked_sg_symbol,
        "space_group_operations": ops_list,
        "coordinate_setting": checked_setting,
        "basis_convention": SYMMETRY_BASIS_CONVENTION_STANDARD,
        "origin_convention": SYMMETRY_ORIGIN_CONVENTION_STANDARD,
        "origin_shift_fractional": [0, 0, 0],
        "change_of_hand_or_basis_op": "x,y,z",
    }


def validate_active_site_symmetry_context_contract(
    symmetry_context_document: Any,
    *,
    parent_model_bytes: bytes,
    annotation_document: Any,
    selection_document: Any,
    target_metadata_document: Any,
    inventory_record: Mapping[str, Any] | None = None,
    classification_record: Mapping[str, Any] | None = None,
    selection_contract_record: Mapping[str, Any] | None = None,
    target_metadata_contract_record: Mapping[str, Any] | None = None,
    expected_parent_model_sha256: str | None = None,
    expected_inventory_sha256: str | None = None,
    expected_annotation_document_sha256: str | None = None,
    expected_classification_contract_sha256: str | None = None,
    expected_selection_document_sha256: str | None = None,
    expected_selection_contract_sha256: str | None = None,
    expected_target_metadata_sha256: str | None = None,
    expected_target_metadata_contract_sha256: str | None = None,
    expected_symmetry_context_sha256: str | None = None,
    expected_symmetry_context_contract_sha256: str | None = None,
    expected_target_id: str | None = None,
    expected_parent_dataset_id: str | None = None,
    expected_parent_mtz_sha256: str | None = None,
) -> dict[str, Any]:
    """Validate a source-bound Stage 3 active-site crystallographic symmetry context contract."""
    if not isinstance(parent_model_bytes, bytes):
        raise ValueError(
            "validate_active_site_symmetry_context_contract requires raw "
            "parent_model_bytes (bytes); receipt-only or source-attested inputs "
            "are not accepted at the symmetry-context boundary."
        )
    if annotation_document is None:
        raise ValueError(
            "validate_active_site_symmetry_context_contract requires "
            "annotation_document source replay; a classification_record receipt "
            "alone is not sufficient."
        )
    if selection_document is None:
        raise ValueError(
            "validate_active_site_symmetry_context_contract requires "
            "selection_document source replay; a selection_contract_record "
            "receipt alone is not sufficient."
        )
    if target_metadata_document is None:
        raise ValueError(
            "validate_active_site_symmetry_context_contract requires "
            "target_metadata_document source replay; a target_metadata_contract_record "
            "receipt alone is not sufficient."
        )
    if symmetry_context_document is None:
        raise ValueError(
            "validate_active_site_symmetry_context_contract requires "
            "symmetry_context_document."
        )

    sym_doc, sym_doc_sha = _parse_symmetry_context_document_or_mapping(
        symmetry_context_document,
        field_name="symmetry_context_document",
        allow_verified_receipt_fields=False,
    )
    for forbidden_own_digest in (
        "symmetry_context_sha256",
        "symmetry_context_contract_sha256",
    ):
        if forbidden_own_digest in sym_doc:
            raise ValueError(
                f"symmetry_context_document.{forbidden_own_digest} is reserved for "
                f"returned symmetry context receipts and cannot be embedded in an "
                f"authoring symmetry_context_document; supply "
                f"expected_{forbidden_own_digest} instead."
            )
    for forbidden_geom_key in _FORBIDDEN_AUTHORING_DERIVED_GEOMETRY_KEYS:
        if forbidden_geom_key in sym_doc:
            raise ValueError(
                f"symmetry_context_document.{forbidden_geom_key} is a derived geometry "
                f"field and cannot be embedded in an authoring symmetry_context_document."
            )
    unknown_keys = sorted(
        set(sym_doc.keys()) - _ALLOWED_SYMMETRY_CONTEXT_DOCUMENT_KEYS
    )
    if unknown_keys:
        raise ValueError(
            f"symmetry_context_document contains unsupported or unknown keys: "
            f"{unknown_keys}."
        )
    _verify_required_expected_sha256(
        sym_doc_sha,
        expected_symmetry_context_sha256,
        field_name="expected_symmetry_context_sha256",
    )

    if (
        validate_non_empty_str(
            sym_doc.get("schema"),
            field_name="symmetry_context_document.schema",
        )
        != ACTIVE_SITE_SYMMETRY_CONTEXT_SCHEMA
    ):
        raise ValueError(
            f"symmetry_context_document.schema must be "
            f"{ACTIVE_SITE_SYMMETRY_CONTEXT_SCHEMA!r}, got {sym_doc.get('schema')!r}."
        )

    # 1. Rebuild or verify parent atom inventory directly from raw parent_model_bytes.
    verified_inv = derive_parent_atom_inventory_from_pdb_bytes(
        parent_model_bytes,
        expected_parent_model_sha256=expected_parent_model_sha256,
    )
    if inventory_record is not None:
        _verify_inventory_record_integrity(
            inventory_record,
            parent_model_bytes=parent_model_bytes,
            expected_inventory=verified_inv,
        )
    _verify_required_expected_sha256(
        verified_inv["parent_model_sha256"],
        expected_parent_model_sha256,
        field_name="expected_parent_model_sha256",
    )
    _verify_required_expected_sha256(
        verified_inv["inventory_sha256"],
        expected_inventory_sha256,
        field_name="expected_inventory_sha256",
    )

    model_numbers = verified_inv.get("model_numbers", [])
    if not isinstance(model_numbers, list) or len(model_numbers) != 1:
        raise ValueError(
            f"Symmetry context requires a single-model parent PDB inventory, "
            f"got model_numbers={model_numbers!r}."
        )
    active_model_num = validate_strict_int(
        model_numbers[0], field_name="verified_inventory.model_numbers[0]", min_value=1
    )
    if "model_num" in sym_doc and sym_doc.get("model_num") is not None:
        doc_model_num = validate_strict_int(
            sym_doc.get("model_num"),
            field_name="symmetry_context_document.model_num",
            min_value=1,
        )
        if doc_model_num != active_model_num:
            raise ValueError(
                f"symmetry_context_document.model_num ({doc_model_num}) disagrees "
                f"with parent PDB model_num ({active_model_num})."
            )

    # 2. Replay classification from annotation_document + parent_model_bytes.
    derived_cls = classify_parent_atom_inventory(
        verified_inv,
        annotation_document,
        parent_model_bytes=parent_model_bytes,
        require_parent_bytes_verified=True,
        expected_annotation_document_sha256=expected_annotation_document_sha256,
        expected_classification_contract_sha256=expected_classification_contract_sha256,
        expected_target_id=expected_target_id,
        expected_parent_model_sha256=expected_parent_model_sha256,
        expected_inventory_sha256=expected_inventory_sha256,
    )
    if classification_record is not None:
        checked_cls = _verify_classification_record_integrity(
            classification_record, verified_inventory=verified_inv
        )
        if (
            checked_cls != derived_cls
            or not _strict_symmetry_receipt_values_equal(
                dict(classification_record), derived_cls
            )
            or canonical_json_bytes(classification_record)
            != canonical_json_bytes(derived_cls)
        ):
            raise ValueError(
                "Supplied classification_record disagrees with recomputed "
                "annotation_document classification at symmetry-context boundary."
            )

    # 3. Validate target_metadata_document first to obtain required parent_dataset_id and parent_mtz_sha256,
    # then bind selection_document through expected_parent_dataset_id and expected_parent_mtz_sha256.
    prelim_meta = validate_active_site_target_metadata_contract(
        target_metadata_document,
        inventory_record=verified_inv,
        expected_target_metadata_sha256=expected_target_metadata_sha256,
        expected_target_metadata_contract_sha256=expected_target_metadata_contract_sha256,
        expected_target_id=expected_target_id,
        expected_parent_model_sha256=expected_parent_model_sha256,
        expected_inventory_sha256=expected_inventory_sha256,
        expected_parent_dataset_id=expected_parent_dataset_id,
        expected_parent_mtz_sha256=expected_parent_mtz_sha256,
    )
    required_dataset_id = prelim_meta["parent_dataset_id"]
    required_mtz_sha256 = prelim_meta["parent_mtz_sha256"]

    derived_sel = validate_active_site_selection_contract(
        selection_document,
        inventory_record=verified_inv,
        classification_record=derived_cls,
        annotation_document=annotation_document,
        parent_model_bytes=parent_model_bytes,
        require_parent_bytes_verified=True,
        require_resolved=True,
        expected_selection_document_sha256=expected_selection_document_sha256,
        expected_selection_contract_sha256=expected_selection_contract_sha256,
        expected_classification_contract_sha256=expected_classification_contract_sha256,
        expected_annotation_document_sha256=expected_annotation_document_sha256,
        expected_target_id=prelim_meta["target_id"],
        expected_parent_model_sha256=verified_inv["parent_model_sha256"],
        expected_inventory_sha256=verified_inv["inventory_sha256"],
        expected_parent_dataset_id=required_dataset_id,
        expected_parent_mtz_sha256=required_mtz_sha256,
    )
    if selection_contract_record is not None:
        _verify_selection_contract_record_integrity(
            selection_contract_record,
            expected_selection_contract=derived_sel,
        )

    derived_meta = validate_active_site_target_metadata_contract(
        target_metadata_document,
        inventory_record=verified_inv,
        selection_contract_record=derived_sel,
        expected_target_metadata_sha256=expected_target_metadata_sha256,
        expected_target_metadata_contract_sha256=expected_target_metadata_contract_sha256,
        expected_target_id=derived_sel["target_id"],
        expected_parent_model_sha256=verified_inv["parent_model_sha256"],
        expected_inventory_sha256=verified_inv["inventory_sha256"],
        expected_parent_dataset_id=required_dataset_id,
        expected_parent_mtz_sha256=required_mtz_sha256,
    )
    if target_metadata_contract_record is not None:
        _verify_target_metadata_contract_record_integrity(
            target_metadata_contract_record,
            expected_target_metadata_contract=derived_meta,
        )

    # 4. Validate source-binding pins on symmetry_context_document.
    contract_version = validate_non_empty_str(
        sym_doc.get("contract_version"),
        field_name="symmetry_context_document.contract_version",
    )
    if contract_version != derived_sel["contract_version"] or (
        contract_version != derived_meta["contract_version"]
    ):
        raise ValueError(
            f"symmetry_context_document.contract_version ({contract_version!r}) "
            f"disagrees with selection/metadata contract_version "
            f"({derived_sel['contract_version']!r} / {derived_meta['contract_version']!r})."
        )

    target_id = validate_non_empty_str(
        sym_doc.get("target_id"),
        field_name="symmetry_context_document.target_id",
    )
    if target_id != derived_sel["target_id"]:
        raise ValueError(
            f"symmetry_context_document.target_id ({target_id!r}) does not match "
            f"selection/metadata target_id ({derived_sel['target_id']!r})."
        )
    if expected_target_id is not None:
        checked_exp_target = validate_non_empty_str(
            expected_target_id, field_name="expected_target_id"
        )
        if target_id != checked_exp_target:
            raise ValueError(
                f"symmetry_context_document.target_id ({target_id!r}) does not match "
                f"expected_target_id ({checked_exp_target!r})."
            )

    doc_parent_sha = validate_sha256(
        sym_doc.get("parent_model_sha256"),
        field_name="symmetry_context_document.parent_model_sha256",
    )
    if doc_parent_sha != verified_inv["parent_model_sha256"]:
        raise ValueError(
            f"symmetry_context_document.parent_model_sha256 ({doc_parent_sha}) "
            f"does not match verified parent_model_sha256 "
            f"({verified_inv['parent_model_sha256']})."
        )

    doc_inv_sha = validate_sha256(
        sym_doc.get("inventory_sha256"),
        field_name="symmetry_context_document.inventory_sha256",
    )
    if doc_inv_sha != verified_inv["inventory_sha256"]:
        raise ValueError(
            f"symmetry_context_document.inventory_sha256 ({doc_inv_sha}) "
            f"does not match verified inventory_sha256 "
            f"({verified_inv['inventory_sha256']})."
        )

    for opt_sha_key, expected_val in (
        ("annotation_document_sha256", derived_cls["annotation_document_sha256"]),
        (
            "classification_contract_sha256",
            derived_cls["classification_contract_sha256"],
        ),
        ("selection_document_sha256", derived_sel["selection_document_sha256"]),
        ("selection_contract_sha256", derived_sel["selection_contract_sha256"]),
    ):
        if opt_sha_key in sym_doc and sym_doc.get(opt_sha_key) is not None:
            checked_opt_sha = validate_sha256(
                sym_doc.get(opt_sha_key),
                field_name=f"symmetry_context_document.{opt_sha_key}",
            )
            if checked_opt_sha != expected_val:
                raise ValueError(
                    f"symmetry_context_document.{opt_sha_key} ({checked_opt_sha}) "
                    f"does not match replayed {opt_sha_key} ({expected_val})."
                )

    doc_meta_sha = validate_sha256(
        sym_doc.get("target_metadata_sha256"),
        field_name="symmetry_context_document.target_metadata_sha256",
    )
    if doc_meta_sha != derived_meta["target_metadata_sha256"]:
        raise ValueError(
            f"symmetry_context_document.target_metadata_sha256 ({doc_meta_sha}) "
            f"does not match verified target_metadata_sha256 "
            f"({derived_meta['target_metadata_sha256']})."
        )

    doc_meta_contract_sha = validate_sha256(
        sym_doc.get("target_metadata_contract_sha256"),
        field_name="symmetry_context_document.target_metadata_contract_sha256",
    )
    if doc_meta_contract_sha != derived_meta["target_metadata_contract_sha256"]:
        raise ValueError(
            f"symmetry_context_document.target_metadata_contract_sha256 "
            f"({doc_meta_contract_sha}) does not match verified "
            f"target_metadata_contract_sha256 "
            f"({derived_meta['target_metadata_contract_sha256']})."
        )

    doc_dataset_id = validate_non_empty_str(
        sym_doc.get("parent_dataset_id"),
        field_name="symmetry_context_document.parent_dataset_id",
    )
    if doc_dataset_id != required_dataset_id:
        raise ValueError(
            f"symmetry_context_document.parent_dataset_id ({doc_dataset_id!r}) "
            f"does not match verified parent_dataset_id ({required_dataset_id!r})."
        )

    doc_mtz_sha = validate_sha256(
        sym_doc.get("parent_mtz_sha256"),
        field_name="symmetry_context_document.parent_mtz_sha256",
    )
    if doc_mtz_sha != required_mtz_sha256:
        raise ValueError(
            f"symmetry_context_document.parent_mtz_sha256 ({doc_mtz_sha}) "
            f"does not match verified parent_mtz_sha256 ({required_mtz_sha256})."
        )

    if (
        "synthetic_example_convention_only" in sym_doc
        and sym_doc.get("synthetic_example_convention_only") is not None
    ):
        synthetic_example_only = validate_strict_bool(
            sym_doc.get("synthetic_example_convention_only"),
            field_name="symmetry_context_document.synthetic_example_convention_only",
        )
        if synthetic_example_only != derived_sel["synthetic_example_convention_only"]:
            raise ValueError(
                "symmetry_context_document.synthetic_example_convention_only "
                "disagrees with selection_contract_record."
            )
    else:
        synthetic_example_only = bool(
            derived_sel["synthetic_example_convention_only"]
        )

    user_selected = validate_strict_bool(
        sym_doc.get("user_selected_for_future_trials", False),
        field_name="symmetry_context_document.user_selected_for_future_trials",
    )
    if user_selected is not False:
        raise ValueError(
            "symmetry_context_document.user_selected_for_future_trials must be False."
        )

    if (
        "archive_truth_verified" in sym_doc
        and sym_doc.get("archive_truth_verified") is not None
    ):
        arch_ver = validate_strict_bool(
            sym_doc.get("archive_truth_verified"),
            field_name="symmetry_context_document.archive_truth_verified",
        )
        if arch_ver is not False:
            raise ValueError(
                "symmetry_context_document.archive_truth_verified must be False."
            )

    # 5. Validate coordinate setting, basis, and origin conventions.
    coordinate_setting = validate_non_empty_str(
        sym_doc.get("coordinate_setting"),
        field_name="symmetry_context_document.coordinate_setting",
    )
    if coordinate_setting not in SUPPORTED_SYMMETRY_COORDINATE_SETTINGS:
        raise ValueError(
            f"Unsupported symmetry_context_document.coordinate_setting="
            f"{coordinate_setting!r}; supported settings: "
            f"{SUPPORTED_SYMMETRY_COORDINATE_SETTINGS}."
        )

    basis_convention = validate_non_empty_str(
        sym_doc.get("basis_convention", SYMMETRY_BASIS_CONVENTION_STANDARD),
        field_name="symmetry_context_document.basis_convention",
    )
    if basis_convention != SYMMETRY_BASIS_CONVENTION_STANDARD:
        raise ValueError(
            f"Unsupported symmetry_context_document.basis_convention="
            f"{basis_convention!r}; must be {SYMMETRY_BASIS_CONVENTION_STANDARD!r}."
        )

    origin_convention = validate_non_empty_str(
        sym_doc.get("origin_convention", SYMMETRY_ORIGIN_CONVENTION_STANDARD),
        field_name="symmetry_context_document.origin_convention",
    )
    if origin_convention != SYMMETRY_ORIGIN_CONVENTION_STANDARD:
        raise ValueError(
            f"Unsupported symmetry_context_document.origin_convention="
            f"{origin_convention!r}; must be {SYMMETRY_ORIGIN_CONVENTION_STANDARD!r}."
        )

    raw_origin_shift = sym_doc.get("origin_shift_fractional", [0, 0, 0])
    if (
        isinstance(raw_origin_shift, (str, bytes, bytearray, Mapping))
        or not isinstance(raw_origin_shift, Sequence)
        or len(raw_origin_shift) != 3
    ):
        raise ValueError(
            "symmetry_context_document.origin_shift_fractional must be a 3-element integer sequence [0, 0, 0]."
        )
    origin_shift = [
        validate_strict_int(
            raw_origin_shift[idx],
            field_name=f"symmetry_context_document.origin_shift_fractional[{idx}]",
        )
        for idx in range(3)
    ]
    if origin_shift != [0, 0, 0]:
        raise ValueError(
            f"Unsupported non-zero symmetry_context_document.origin_shift_fractional="
            f"{origin_shift!r}; only [0, 0, 0] is supported."
        )

    change_of_basis_op = validate_non_empty_str(
        sym_doc.get("change_of_hand_or_basis_op", "x,y,z"),
        field_name="symmetry_context_document.change_of_hand_or_basis_op",
    )
    if change_of_basis_op != "x,y,z":
        raise ValueError(
            f"Unsupported symmetry_context_document.change_of_hand_or_basis_op="
            f"{change_of_basis_op!r}; only identity 'x,y,z' is supported."
        )

    # 6. Validate unit cell and space-group operation table.
    cell_tuple, unit_cell_dict, unit_cell = _parse_and_validate_unit_cell_parameters(
        sym_doc, field_name="symmetry_context_document"
    )

    has_sg_sym = (
        "space_group_symbol" in sym_doc
        and sym_doc.get("space_group_symbol") is not None
    )
    has_sg_sym_alt = (
        "spacegroup_symbol" in sym_doc
        and sym_doc.get("spacegroup_symbol") is not None
    )
    if not has_sg_sym and not has_sg_sym_alt:
        raise ValueError(
            "symmetry_context_document is missing required space_group_symbol."
        )
    sg_sym_1 = (
        validate_non_empty_str(
            sym_doc.get("space_group_symbol"),
            field_name="symmetry_context_document.space_group_symbol",
        )
        if has_sg_sym
        else None
    )
    sg_sym_2 = (
        validate_non_empty_str(
            sym_doc.get("spacegroup_symbol"),
            field_name="symmetry_context_document.spacegroup_symbol",
        )
        if has_sg_sym_alt
        else None
    )
    if sg_sym_1 is not None and sg_sym_2 is not None and sg_sym_1 != sg_sym_2:
        raise ValueError(
            f"Contradictory space_group_symbol ({sg_sym_1!r}) vs "
            f"spacegroup_symbol ({sg_sym_2!r}) in symmetry_context_document."
        )
    space_group_symbol = sg_sym_1 if sg_sym_1 is not None else sg_sym_2
    assert space_group_symbol is not None

    sg = gemmi.find_spacegroup_by_name(space_group_symbol)
    if sg is None:
        raise ValueError(
            f"Unsupported or unrecognized space_group_symbol {space_group_symbol!r} "
            f"in symmetry_context_document."
        )
    if not sg.is_reference_setting():
        raise ValueError(
            f"Unsupported non-reference space-group setting {space_group_symbol!r} "
            f"(resolved xhm={sg.xhm()!r}, number={sg.number}); only reference "
            f"crystallographic settings (sg.is_reference_setting() == True) are "
            f"supported under {SYMMETRY_COORDINATE_SETTING_STANDARD!r}."
        )

    for sg_num_key in ("space_group_number", "spacegroup_number"):
        if sg_num_key in sym_doc and sym_doc.get(sg_num_key) is not None:
            decl_num = validate_strict_int(
                sym_doc.get(sg_num_key),
                field_name=f"symmetry_context_document.{sg_num_key}",
                min_value=1,
                max_value=230,
            )
            if decl_num != int(sg.number):
                raise ValueError(
                    f"symmetry_context_document.{sg_num_key}={decl_num} conflicts "
                    f"with resolved space group {sg.xhm()!r} (number {sg.number})."
                )

    if "space_group_hm" in sym_doc and sym_doc.get("space_group_hm") is not None:
        decl_hm = validate_non_empty_str(
            sym_doc.get("space_group_hm"),
            field_name="symmetry_context_document.space_group_hm",
        )
        if decl_hm != str(sg.hm):
            raise ValueError(
                f"symmetry_context_document.space_group_hm={decl_hm!r} conflicts "
                f"with resolved space group hm={sg.hm!r}."
            )

    if (
        "space_group_xhm" in sym_doc
        and sym_doc.get("space_group_xhm") is not None
    ):
        decl_xhm = validate_non_empty_str(
            sym_doc.get("space_group_xhm"),
            field_name="symmetry_context_document.space_group_xhm",
        )
        if decl_xhm != str(sg.xhm()):
            raise ValueError(
                f"symmetry_context_document.space_group_xhm={decl_xhm!r} conflicts "
                f"with resolved space group xhm={sg.xhm()!r}."
            )

    if "hall_symbol" in sym_doc and sym_doc.get("hall_symbol") is not None:
        decl_hall = validate_non_empty_str(
            sym_doc.get("hall_symbol"),
            field_name="symmetry_context_document.hall_symbol",
        )
        if decl_hall.strip() != str(sg.hall).strip():
            raise ValueError(
                f"symmetry_context_document.hall_symbol={decl_hall!r} conflicts "
                f"with resolved space group hall={str(sg.hall).strip()!r}."
            )

    if (
        "crystal_system" in sym_doc
        and sym_doc.get("crystal_system") is not None
    ):
        decl_cs = validate_non_empty_str(
            sym_doc.get("crystal_system"),
            field_name="symmetry_context_document.crystal_system",
        )
        if decl_cs.lower() != str(sg.crystal_system_str()).lower():
            raise ValueError(
                f"symmetry_context_document.crystal_system={decl_cs!r} conflicts "
                f"with resolved crystal system {sg.crystal_system_str()!r}."
            )

    if (
        "point_group_hm" in sym_doc
        and sym_doc.get("point_group_hm") is not None
    ):
        decl_pg = validate_non_empty_str(
            sym_doc.get("point_group_hm"),
            field_name="symmetry_context_document.point_group_hm",
        )
        if decl_pg != str(sg.point_group_hm()):
            raise ValueError(
                f"symmetry_context_document.point_group_hm={decl_pg!r} conflicts "
                f"with resolved point group {sg.point_group_hm()!r}."
            )

    for cent_key in ("centering_type", "lattice_type"):
        if cent_key in sym_doc and sym_doc.get(cent_key) is not None:
            decl_cent = validate_non_empty_str(
                sym_doc.get(cent_key),
                field_name=f"symmetry_context_document.{cent_key}",
            )
            if decl_cent != str(sg.centring_type()):
                raise ValueError(
                    f"symmetry_context_document.{cent_key}={decl_cent!r} conflicts "
                    f"with resolved centering type {sg.centring_type()!r}."
                )

    has_ops_primary = (
        "space_group_operations" in sym_doc
        and sym_doc.get("space_group_operations") is not None
    )
    has_ops_alt = (
        "operators_xyz" in sym_doc and sym_doc.get("operators_xyz") is not None
    )
    if not has_ops_primary and not has_ops_alt:
        raise ValueError(
            "symmetry_context_document is missing required space_group_operations."
        )
    if (
        has_ops_primary
        and has_ops_alt
        and list(sym_doc["space_group_operations"])
        != list(sym_doc["operators_xyz"])
    ):
        raise ValueError(
            "Contradictory space_group_operations vs operators_xyz in symmetry_context_document."
        )
    raw_ops = (
        sym_doc.get("space_group_operations")
        if has_ops_primary
        else sym_doc.get("operators_xyz")
    )
    if (
        isinstance(raw_ops, (str, bytes, bytearray, Mapping))
        or not isinstance(raw_ops, Sequence)
        or len(raw_ops) == 0
    ):
        raise ValueError(
            "symmetry_context_document.space_group_operations must be a non-empty sequence of operation strings."
        )

    parsed_ops: list[gemmi.Op] = []
    seen_ops: set[gemmi.Op] = set()
    canonical_triplets: list[str] = []
    for idx, raw_expr in enumerate(raw_ops):
        expr = validate_non_empty_str(
            raw_expr,
            field_name=f"symmetry_context_document.space_group_operations[{idx}]",
        )
        try:
            op = gemmi.Op(expr)
        except (ValueError, RuntimeError) as exc:
            raise ValueError(
                f"Invalid symmetry operation {expr!r} at "
                f"space_group_operations[{idx}]: {exc}"
            ) from exc

        for t_idx, t_comp in enumerate(op.tran):
            if not (0 <= int(t_comp) < GEMMI_OP_DEN):
                raise ValueError(
                    f"Non-canonical translation component in space_group_operations[{idx}] "
                    f"({expr!r}): tran[{t_idx}]={t_comp}/{GEMMI_OP_DEN} is outside [0, 1); "
                    f"integer lattice translations cannot be embedded in space_group_operations."
                )
        if expr != op.triplet():
            raise ValueError(
                f"Non-canonical symmetry operation syntax {expr!r} at "
                f"space_group_operations[{idx}]; must equal canonical Gemmi triplet "
                f"{op.triplet()!r}."
            )
        if op in seen_ops:
            raise ValueError(
                f"Duplicate symmetry operation {op.triplet()!r} in "
                f"symmetry_context_document.space_group_operations."
            )
        seen_ops.add(op)
        parsed_ops.append(op)
        canonical_triplets.append(op.triplet())

    if gemmi.Op("x,y,z") not in seen_ops:
        raise ValueError(
            "symmetry_context_document.space_group_operations is missing the identity operation 'x,y,z'."
        )

    expected_sg_ops = list(sg.operations())
    expected_sg_ops_set = set(expected_sg_ops)
    expected_sg_triplets = [op.triplet() for op in expected_sg_ops]

    extra_ops = [
        op.triplet() for op in parsed_ops if op not in expected_sg_ops_set
    ]
    if extra_ops:
        raise ValueError(
            f"symmetry_context_document.space_group_operations contains operation(s) "
            f"{extra_ops} that do not belong to resolved space group {sg.xhm()!r} "
            f"(expected canonical operations: {expected_sg_triplets})."
        )
    missing_ops = [
        op.triplet() for op in expected_sg_ops if op not in seen_ops
    ]
    if missing_ops or len(parsed_ops) != len(expected_sg_ops):
        raise ValueError(
            f"symmetry_context_document.space_group_operations is incomplete for "
            f"resolved space group {sg.xhm()!r}; missing operation(s): {missing_ops}."
        )
    if canonical_triplets != expected_sg_triplets:
        raise ValueError(
            f"symmetry_context_document.space_group_operations order {canonical_triplets} "
            f"must match the canonical Gemmi space-group operation order "
            f"{expected_sg_triplets} for {sg.xhm()!r}."
        )

    try:
        group_ops = gemmi.GroupOps(parsed_ops)
    except (ValueError, RuntimeError) as exc:
        raise ValueError(
            f"symmetry_context_document.space_group_operations do not form a valid "
            f"crystallographic group: {exc}"
        ) from exc
    sg_from_ops = gemmi.find_spacegroup_by_ops(group_ops)
    if (
        sg_from_ops is None
        or sg_from_ops.number != sg.number
        or sg_from_ops.xhm() != sg.xhm()
    ):
        raise ValueError(
            f"symmetry_context_document.space_group_operations resolve to "
            f"{sg_from_ops.xhm() if sg_from_ops is not None else None!r}, "
            f"which conflicts with space_group_symbol {space_group_symbol!r} "
            f"(resolved {sg.xhm()!r})."
        )

    _validate_exact_unit_cell_spacegroup_compatibility(
        cell_tuple,
        sg,
        field_name="symmetry_context_document",
    )

    pdb_cryst1_present, pdb_cryst1_matches_context = (
        _validate_pdb_crystallographic_cards_against_context(
            parent_model_bytes,
            cell_tuple=cell_tuple,
            sg=sg,
        )
    )

    orth_matrix_rows = [
        [
            ieee754_binary64(
                val, field_name=f"orthogonalization_matrix_rows[{r_i}][{c_i}]"
            )
            for c_i, val in enumerate(row)
        ]
        for r_i, row in enumerate(unit_cell.orth.mat.tolist())
    ]
    frac_matrix_rows = [
        [
            ieee754_binary64(
                val, field_name=f"fractionalization_matrix_rows[{r_i}][{c_i}]"
            )
            for c_i, val in enumerate(row)
        ]
        for r_i, row in enumerate(unit_cell.frac.mat.tolist())
    ]
    unit_cell_volume = ieee754_binary64(
        unit_cell.volume, field_name="unit_cell_volume"
    )

    canonical_operations_detail = [
        {
            "operation_index": idx,
            "triplet": op.triplet(),
            "rot": [[int(x) for x in r] for r in op.rot],
            "tran": [int(t) for t in op.tran],
            "den": GEMMI_OP_DEN,
        }
        for idx, op in enumerate(parsed_ops)
    ]

    payload_without_digest: dict[str, Any] = {
        "schema": ACTIVE_SITE_SYMMETRY_CONTEXT_RECEIPT_SCHEMA,
        "contract_version": contract_version,
        "target_id": target_id,
        "model_num": active_model_num,
        "parent_model_sha256": verified_inv["parent_model_sha256"],
        "inventory_sha256": verified_inv["inventory_sha256"],
        "inventory_completeness_status": verified_inv[
            "inventory_completeness_status"
        ],
        "parent_bytes_verified": verified_inv["parent_bytes_verified"],
        "parent_dataset_id": required_dataset_id,
        "parent_mtz_sha256": required_mtz_sha256,
        "annotation_document_sha256": derived_cls["annotation_document_sha256"],
        "classification_contract_sha256": derived_cls[
            "classification_contract_sha256"
        ],
        "classification_status": derived_cls["classification_status"],
        "classification_authority_scope": (
            CLASSIFICATION_AUTHORITY_SCOPE_RETAINED_EVIDENCE
        ),
        "biological_truth_independently_verified": False,
        "selection_document_sha256": derived_sel["selection_document_sha256"],
        "selection_contract_sha256": derived_sel["selection_contract_sha256"],
        "symmetry_mate_inclusion_policy": derived_sel["conventions"][
            "symmetry_mate_inclusion_policy"
        ]["selected_policy"],
        "target_metadata_sha256": derived_meta["target_metadata_sha256"],
        "target_metadata_contract_sha256": derived_meta[
            "target_metadata_contract_sha256"
        ],
        "metadata_archive_verification_status": (
            METADATA_ARCHIVE_VERIFICATION_STATUS_UNASSESSED
        ),
        "archive_truth_verified": False,
        "symmetry_context_sha256": sym_doc_sha,
        "synthetic_example_convention_only": synthetic_example_only,
        "user_selected_for_future_trials": False,
        "symmetry_context_status": SYMMETRY_CONTEXT_STATUS_VALIDATED,
        "symmetry_context_verified": True,
        "unit_cell": unit_cell_dict,
        "cell_a_b_c_alpha_beta_gamma": list(cell_tuple),
        "unit_cell_volume": unit_cell_volume,
        "orthogonalization_matrix_rows": orth_matrix_rows,
        "fractionalization_matrix_rows": frac_matrix_rows,
        "space_group_symbol": space_group_symbol,
        "space_group_hm": str(sg.hm),
        "space_group_xhm": str(sg.xhm()),
        "space_group_number": int(sg.number),
        "hall_symbol": str(sg.hall).strip(),
        "crystal_system": str(sg.crystal_system_str()),
        "point_group_hm": str(sg.point_group_hm()),
        "centering_type": str(sg.centring_type()),
        "is_reference_setting": True,
        "coordinate_setting": coordinate_setting,
        "basis_convention": basis_convention,
        "origin_convention": origin_convention,
        "origin_shift_fractional": [0, 0, 0],
        "change_of_hand_or_basis_op": "x,y,z",
        "unit_cell_metric_compatibility_tolerance_eps": 0.0,
        "default_scientific_tolerance_selected": False,
        "pdb_cryst1_present": pdb_cryst1_present,
        "pdb_cryst1_matches_context": pdb_cryst1_matches_context,
        "num_space_group_operations": len(canonical_triplets),
        "num_primitive_operations": len(group_ops.sym_ops),
        "space_group_operations": canonical_triplets,
        "canonical_operations_detail": canonical_operations_detail,
        "transform_arithmetic_model": SYMMETRY_CONTEXT_ARITHMETIC_MODEL,
        "transform_dependency_pin": {
            "library": "gemmi",
            "version": GEMMI_VERSION_PIN,
            "op_den": GEMMI_OP_DEN,
        },
        "exact_source_decimal_geometry_predicate": False,
        "symmetry_expansion_applied": False,
        "u11_symmetry_expansion_complete": False,
        "symmetry_expansion_completeness_status": (
            SYMMETRY_EXPANSION_COMPLETENESS_STATUS_UNASSESSED
        ),
        "special_position_merging_applied": False,
        "pose_rmsd_computed": False,
        "ligand_fit_performed": False,
        "maps_computed": False,
        "anomalous_peaks_computed": False,
        "prefreeze_ready": False,
    }
    stamped = stamp_result_free_receipt(payload_without_digest)
    contract_sha = canonical_json_sha256(stamped)
    _verify_required_expected_sha256(
        contract_sha,
        expected_symmetry_context_contract_sha256,
        field_name="expected_symmetry_context_contract_sha256",
    )
    stamped["symmetry_context_contract_sha256"] = contract_sha
    return stamp_result_free_receipt(stamped)


def verify_active_site_symmetry_context_record(
    symmetry_context_record: Any,
    *,
    parent_model_bytes: bytes,
    annotation_document: Any,
    selection_document: Any,
    target_metadata_document: Any,
    symmetry_context_document: Any,
    inventory_record: Mapping[str, Any] | None = None,
    classification_record: Mapping[str, Any] | None = None,
    selection_contract_record: Mapping[str, Any] | None = None,
    target_metadata_contract_record: Mapping[str, Any] | None = None,
    expected_symmetry_context_sha256: str | None = None,
    expected_symmetry_context_contract_sha256: str | None = None,
) -> dict[str, Any]:
    """Replay-verify a supplied active-site symmetry context receipt against parent bytes and all source documents."""
    if not isinstance(parent_model_bytes, bytes):
        raise ValueError(
            "verify_active_site_symmetry_context_record requires raw "
            "parent_model_bytes (bytes); receipt-only or source-attested inputs "
            "are not accepted at the symmetry-context boundary."
        )
    if annotation_document is None:
        raise ValueError(
            "verify_active_site_symmetry_context_record requires "
            "annotation_document source replay."
        )
    if selection_document is None:
        raise ValueError(
            "verify_active_site_symmetry_context_record requires "
            "selection_document source replay."
        )
    if target_metadata_document is None:
        raise ValueError(
            "verify_active_site_symmetry_context_record requires "
            "target_metadata_document source replay."
        )
    if symmetry_context_document is None:
        raise ValueError(
            "verify_active_site_symmetry_context_record requires "
            "symmetry_context_document source replay."
        )

    loaded_rec, _ = _parse_symmetry_context_document_or_mapping(
        symmetry_context_record,
        field_name="symmetry_context_record",
        allow_verified_receipt_fields=True,
    )
    if (
        validate_non_empty_str(
            loaded_rec.get("schema"),
            field_name="symmetry_context_record.schema",
        )
        != ACTIVE_SITE_SYMMETRY_CONTEXT_RECEIPT_SCHEMA
    ):
        raise ValueError(
            f"symmetry_context_record.schema must be "
            f"{ACTIVE_SITE_SYMMETRY_CONTEXT_RECEIPT_SCHEMA!r}."
        )
    claimed_sha = validate_sha256(
        loaded_rec.get("symmetry_context_contract_sha256"),
        field_name="symmetry_context_record.symmetry_context_contract_sha256",
    )
    _verify_required_expected_sha256(
        claimed_sha,
        expected_symmetry_context_contract_sha256,
        field_name="expected_symmetry_context_contract_sha256",
    )
    claimed_doc_sha = validate_sha256(
        loaded_rec.get("symmetry_context_sha256"),
        field_name="symmetry_context_record.symmetry_context_sha256",
    )
    _verify_required_expected_sha256(
        claimed_doc_sha,
        expected_symmetry_context_sha256,
        field_name="expected_symmetry_context_sha256",
    )

    without_sha = {
        k: v
        for k, v in loaded_rec.items()
        if k != "symmetry_context_contract_sha256"
    }
    recomputed_payload_sha = canonical_json_sha256(
        stamp_result_free_receipt(without_sha)
    )
    if recomputed_payload_sha != claimed_sha:
        raise ValueError(
            f"symmetry_context_record.symmetry_context_contract_sha256 mismatch: "
            f"claimed {claimed_sha}, recomputed {recomputed_payload_sha}."
        )

    recomputed = validate_active_site_symmetry_context_contract(
        symmetry_context_document,
        parent_model_bytes=parent_model_bytes,
        annotation_document=annotation_document,
        selection_document=selection_document,
        target_metadata_document=target_metadata_document,
        inventory_record=inventory_record,
        classification_record=classification_record,
        selection_contract_record=selection_contract_record,
        target_metadata_contract_record=target_metadata_contract_record,
        expected_symmetry_context_sha256=expected_symmetry_context_sha256,
        expected_symmetry_context_contract_sha256=expected_symmetry_context_contract_sha256,
    )
    if (
        dict(loaded_rec) != recomputed
        or not _strict_symmetry_receipt_values_equal(
            dict(loaded_rec), recomputed
        )
        or canonical_json_bytes(loaded_rec) != canonical_json_bytes(recomputed)
    ):
        raise ValueError(
            "Supplied symmetry_context_record disagrees with recomputed "
            "symmetry context from parent_model_bytes and source document replay."
        )
    return recomputed


# ---------------------------------------------------------------------------
# Task 2426 (slice of 2319) — Source-bound supplied-image transforms
# ---------------------------------------------------------------------------

ACTIVE_SITE_SUPPLIED_SYMMETRY_IMAGES_SCHEMA = (
    "phenix_stage3_active_site_supplied_symmetry_images_v1"
)
ACTIVE_SITE_SUPPLIED_SYMMETRY_IMAGES_RECEIPT_SCHEMA = (
    "phenix_stage3_active_site_supplied_symmetry_images_contract_v1"
)

SUPPLIED_SYMMETRY_IMAGES_STATUS_VALIDATED = (
    "validated_supplied_image_transforms"
)
SUPPLIED_SYMMETRY_IMAGES_COORDINATE_AUTHORITY = (
    "derived_from_parent_pdb_bytes_and_symmetry_context_only"
)
SUPPLIED_IMAGES_EXPANSION_COMPLETENESS_STATUS_UNASSESSED = (
    "unassessed_supplied_image_requests_only"
)
SYMMETRY_IMAGE_TRANSFORM_SEQUENCE_ID = (
    "gemmi_unitcell_fractionalize_op_apply_lattice_add_orthogonalize_binary64_v1"
)

_FORBIDDEN_SUPPLIED_IMAGES_TRUE_KEYS: tuple[str, ...] = (
    "prefreeze_ready",
    "biological_truth_independently_verified",
    "archive_truth_verified",
    "user_selected_for_future_trials",
    "maps_computed",
    "anomalous_peaks_computed",
    "u11_symmetry_expansion_complete",
    "all_5a_symmetry_images_supplied_verified",
    "symmetry_expansion_completeness_verified",
    "symmetry_expansion_applied",
    "pose_rmsd_computed",
    "ligand_fit_performed",
    "exact_source_decimal_geometry_predicate",
    "default_scientific_tolerance_selected",
    "special_position_merging_applied",
    "appended_to_parent_inventory",
)

_FORBIDDEN_AUTHORING_IMAGE_COORDINATE_AND_PROVENANCE_KEYS: frozenset[str] = (
    frozenset(
        {
            "x",
            "y",
            "z",
            "coordinates",
            "xyz",
            "cartesian_coordinates",
            "derived_coordinates",
            "image_coordinates",
            "parent_cartesian_coordinates",
            "parent_fractional_coordinates",
            "operation_fractional_coordinates",
            "translated_fractional_coordinates",
            "fractional_coordinates",
            "occupancy",
            "b_iso",
            "element",
            "is_hydrogen",
            "is_metal",
            "record_type",
            "is_water",
            "pdb_record_category",
            "residue_classification",
            "biological_polymer_membership",
            "ligand_selection_status",
            "image_identity_key",
            "canonical_image_key",
            "coordinate_authority",
        }
    )
)

_ALLOWED_SUPPLIED_IMAGES_DOCUMENT_KEYS: frozenset[str] = frozenset(
    {
        "schema",
        "contract_version",
        "target_id",
        "model_num",
        "parent_model_sha256",
        "inventory_sha256",
        "annotation_document_sha256",
        "classification_contract_sha256",
        "selection_document_sha256",
        "selection_contract_sha256",
        "target_metadata_sha256",
        "target_metadata_contract_sha256",
        "symmetry_context_sha256",
        "symmetry_context_contract_sha256",
        "parent_dataset_id",
        "parent_mtz_sha256",
        "synthetic_example_convention_only",
        "user_selected_for_future_trials",
        "metadata_archive_verification_status",
        "archive_truth_verified",
        "image_requests",
        "supplied_image_requests",
    }
)

_ALLOWED_SUPPLIED_IMAGE_REQUEST_KEYS: frozenset[str] = frozenset(
    {
        "parent_atom_identity_key",
        "parent_atom_key",
        "symmetry_operation",
        "operation_xyz",
        "operation_index",
        "lattice_translation",
        "lattice_shift",
    }
)


def _assert_no_forged_supplied_images_node(
    node: Any,
    *,
    context: str,
    depth: int,
    active_ids: set[int],
    allow_verified_receipt_fields: bool,
) -> None:
    if depth > _MAX_GUARD_NESTING_DEPTH:
        raise ValueError(
            f"{context} exceeds maximum supported nesting depth "
            f"({_MAX_GUARD_NESTING_DEPTH})."
        )
    if node is None or isinstance(node, (str, bytes, bytearray)):
        return
    if isinstance(node, bool):
        return
    if isinstance(node, int):
        return
    if isinstance(node, float):
        if not math.isfinite(node):
            raise ValueError(f"{context} contains non-finite float {node!r}.")
        return

    node_id = id(node)
    if node_id in active_ids:
        raise ValueError(f"{context} contains a cyclic container reference.")

    if isinstance(node, Mapping):
        active_ids.add(node_id)
        try:
            for false_key in _FORBIDDEN_SUPPLIED_IMAGES_TRUE_KEYS:
                if false_key in node:
                    val = node[false_key]
                    if not isinstance(val, bool) or val is not False:
                        raise ValueError(
                            f"{context} cannot assert {false_key}={val!r}; "
                            f"must be False."
                        )
            if not allow_verified_receipt_fields:
                for receipt_true_key in (
                    "supplied_image_transforms_verified",
                    "parent_inventory_verified",
                    "parent_inventory_unmodified",
                    "symmetry_context_verified",
                    "parent_bytes_verified",
                ):
                    if receipt_true_key in node:
                        r_val = node[receipt_true_key]
                        if not isinstance(r_val, bool) or r_val is not False:
                            raise ValueError(
                                f"{context} cannot pre-assert "
                                f"{receipt_true_key}={r_val!r} in an authoring "
                                f"supplied_images_document."
                            )
                for forbidden_coord_key in (
                    _FORBIDDEN_AUTHORING_IMAGE_COORDINATE_AND_PROVENANCE_KEYS
                ):
                    if forbidden_coord_key in node:
                        raise ValueError(
                            f"{context} cannot supply authoritative coordinate or "
                            f"provenance field {forbidden_coord_key!r}; coordinates "
                            f"and atom provenance are derived solely from "
                            f"parent_model_bytes and symmetry_context_document."
                        )
            if "metadata_archive_verification_status" in node:
                m_status = node["metadata_archive_verification_status"]
                if (
                    not isinstance(m_status, str)
                    or m_status != METADATA_ARCHIVE_VERIFICATION_STATUS_UNASSESSED
                ):
                    raise ValueError(
                        f"{context} cannot set metadata_archive_verification_status="
                        f"{m_status!r}; must be "
                        f"{METADATA_ARCHIVE_VERIFICATION_STATUS_UNASSESSED!r}."
                    )
            if "classification_authority_scope" in node:
                c_scope = node["classification_authority_scope"]
                if (
                    not isinstance(c_scope, str)
                    or c_scope != CLASSIFICATION_AUTHORITY_SCOPE_RETAINED_EVIDENCE
                ):
                    raise ValueError(
                        f"{context} cannot set classification_authority_scope="
                        f"{c_scope!r}; must be "
                        f"{CLASSIFICATION_AUTHORITY_SCOPE_RETAINED_EVIDENCE!r}."
                    )
            for comp_status_key in (
                "symmetry_expansion_completeness_status",
                "expansion_completeness_status",
            ):
                if comp_status_key in node:
                    s_status = node[comp_status_key]
                    if not isinstance(s_status, str) or s_status not in (
                        SYMMETRY_EXPANSION_COMPLETENESS_STATUS_UNASSESSED,
                        SUPPLIED_IMAGES_EXPANSION_COMPLETENESS_STATUS_UNASSESSED,
                    ):
                        raise ValueError(
                            f"{context} cannot set {comp_status_key}="
                            f"{s_status!r}; expansion completeness remains "
                            f"unassessed."
                        )
            for k, v in node.items():
                child_ctx = (
                    f"{context}.{k}" if isinstance(k, str) else f"{context}[{k!r}]"
                )
                _assert_no_forged_supplied_images_node(
                    v,
                    context=child_ctx,
                    depth=depth + 1,
                    active_ids=active_ids,
                    allow_verified_receipt_fields=allow_verified_receipt_fields,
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
                _assert_no_forged_supplied_images_node(
                    item,
                    context=f"{context}[{idx}]",
                    depth=depth + 1,
                    active_ids=active_ids,
                    allow_verified_receipt_fields=allow_verified_receipt_fields,
                )
        finally:
            active_ids.remove(node_id)
        return

    if isinstance(node, (set, frozenset)):
        active_ids.add(node_id)
        try:
            for idx, item in enumerate(node):
                _assert_no_forged_supplied_images_node(
                    item,
                    context=f"{context}[{idx}]",
                    depth=depth + 1,
                    active_ids=active_ids,
                    allow_verified_receipt_fields=allow_verified_receipt_fields,
                )
        finally:
            active_ids.remove(node_id)
        return


def _assert_no_forged_supplied_images_claims(
    mapping: Mapping[str, Any],
    *,
    context: str,
    allow_verified_receipt_fields: bool = False,
) -> None:
    assert_no_forged_status_claims(mapping, context=context)
    _assert_no_forged_supplied_images_node(
        mapping,
        context=context,
        depth=0,
        active_ids=set(),
        allow_verified_receipt_fields=allow_verified_receipt_fields,
    )


def _parse_supplied_images_document_or_mapping(
    document: Any,
    *,
    field_name: str,
    allow_verified_receipt_fields: bool = False,
) -> tuple[dict[str, Any], str]:
    """Parse raw UTF-8 JSON bytes or a strict Mapping for supplied symmetry images documents/receipts."""
    if isinstance(document, bytes):
        raw_sha = sha256_bytes(document, field_name=field_name)
        parsed = parse_strict_json_bytes(document, field_name=field_name)
        _assert_no_forged_supplied_images_claims(
            parsed,
            context=field_name,
            allow_verified_receipt_fields=allow_verified_receipt_fields,
        )
        return (parsed, raw_sha)
    if isinstance(document, Mapping):
        _assert_no_forged_supplied_images_claims(
            document,
            context=field_name,
            allow_verified_receipt_fields=allow_verified_receipt_fields,
        )
        copied = copy.deepcopy(dict(document))
        doc_sha = canonical_json_sha256(copied)
        return (copied, doc_sha)
    raise ValueError(
        f"{field_name} must be raw UTF-8 JSON bytes or a mapping, got "
        f"{type(document).__name__}."
    )


def _validate_strict_lattice_translation(
    raw_translation: Any,
    *,
    field_name: str,
) -> tuple[int, int, int]:
    """Validate a strict 3-element integer lattice translation [t_a, t_b, t_c]."""
    if (
        isinstance(raw_translation, (str, bytes, bytearray, Mapping))
        or not isinstance(raw_translation, Sequence)
        or len(raw_translation) != 3
    ):
        raise ValueError(
            f"{field_name} must be a 3-element integer sequence [t_a, t_b, t_c], "
            f"got {raw_translation!r}."
        )
    t_a = validate_strict_int(
        raw_translation[0], field_name=f"{field_name}[0]"
    )
    t_b = validate_strict_int(
        raw_translation[1], field_name=f"{field_name}[1]"
    )
    t_c = validate_strict_int(
        raw_translation[2], field_name=f"{field_name}[2]"
    )
    return (t_a, t_b, t_c)


def derive_symmetry_image_cartesian_coordinates(
    parent_cartesian_xyz: Sequence[float | int],
    *,
    unit_cell: Sequence[float | int] | Mapping[str, float | int] | gemmi.UnitCell,
    symmetry_operation: str | gemmi.Op,
    lattice_translation: Sequence[int],
) -> dict[str, Any]:
    """Derive symmetry-image coordinates via the Gemmi binary64 sequence:
    fractionalize -> apply operation -> add integer lattice translation -> orthogonalize.

    No implicit modulo wrapping into [0, 1) is performed.
    """
    if (
        isinstance(parent_cartesian_xyz, (str, bytes, bytearray, Mapping))
        or not isinstance(parent_cartesian_xyz, Sequence)
        or len(parent_cartesian_xyz) != 3
    ):
        raise ValueError(
            "parent_cartesian_xyz must be a 3-element numeric sequence [x, y, z]."
        )
    px = ieee754_binary64(
        validate_finite_number(
            parent_cartesian_xyz[0], field_name="parent_cartesian_xyz[0]"
        ),
        field_name="parent_cartesian_xyz[0]",
    )
    py = ieee754_binary64(
        validate_finite_number(
            parent_cartesian_xyz[1], field_name="parent_cartesian_xyz[1]"
        ),
        field_name="parent_cartesian_xyz[1]",
    )
    pz = ieee754_binary64(
        validate_finite_number(
            parent_cartesian_xyz[2], field_name="parent_cartesian_xyz[2]"
        ),
        field_name="parent_cartesian_xyz[2]",
    )

    if isinstance(unit_cell, gemmi.UnitCell):
        gemmi_cell = unit_cell
    elif isinstance(unit_cell, Mapping):
        _, _, gemmi_cell = _parse_and_validate_unit_cell_parameters(
            {"unit_cell": dict(unit_cell)},
            field_name="derive_symmetry_image_cartesian_coordinates",
        )
    elif isinstance(unit_cell, Sequence) and not isinstance(
        unit_cell, (str, bytes, bytearray)
    ):
        _, _, gemmi_cell = _parse_and_validate_unit_cell_parameters(
            {"cell_a_b_c_alpha_beta_gamma": list(unit_cell)},
            field_name="derive_symmetry_image_cartesian_coordinates",
        )
    else:
        raise ValueError(
            "unit_cell must be a gemmi.UnitCell, 6-element sequence, or mapping."
        )

    if isinstance(symmetry_operation, gemmi.Op):
        gemmi_op = symmetry_operation
    else:
        op_str = validate_non_empty_str(
            symmetry_operation, field_name="symmetry_operation"
        )
        try:
            gemmi_op = gemmi.Op(op_str)
        except (ValueError, RuntimeError) as exc:
            raise ValueError(
                f"Invalid symmetry_operation {op_str!r}: {exc}"
            ) from exc

    t_a, t_b, t_c = _validate_strict_lattice_translation(
        lattice_translation, field_name="lattice_translation"
    )

    parent_frac = gemmi_cell.fractionalize(gemmi.Position(px, py, pz))
    parent_frac_xyz = [
        ieee754_binary64(
            parent_frac.x, field_name="parent_fractional_coordinates[0]"
        ),
        ieee754_binary64(
            parent_frac.y, field_name="parent_fractional_coordinates[1]"
        ),
        ieee754_binary64(
            parent_frac.z, field_name="parent_fractional_coordinates[2]"
        ),
    ]

    op_frac_raw = gemmi_op.apply_to_xyz(parent_frac_xyz)
    op_frac_xyz = [
        ieee754_binary64(
            op_frac_raw[0], field_name="operation_fractional_coordinates[0]"
        ),
        ieee754_binary64(
            op_frac_raw[1], field_name="operation_fractional_coordinates[1]"
        ),
        ieee754_binary64(
            op_frac_raw[2], field_name="operation_fractional_coordinates[2]"
        ),
    ]

    translated_frac_xyz = [
        ieee754_binary64(
            op_frac_xyz[0] + float(t_a),
            field_name="translated_fractional_coordinates[0]",
        ),
        ieee754_binary64(
            op_frac_xyz[1] + float(t_b),
            field_name="translated_fractional_coordinates[1]",
        ),
        ieee754_binary64(
            op_frac_xyz[2] + float(t_c),
            field_name="translated_fractional_coordinates[2]",
        ),
    ]

    orth_pos = gemmi_cell.orthogonalize(
        gemmi.Fractional(
            translated_frac_xyz[0],
            translated_frac_xyz[1],
            translated_frac_xyz[2],
        )
    )
    ix = ieee754_binary64(orth_pos.x, field_name="image.x")
    iy = ieee754_binary64(orth_pos.y, field_name="image.y")
    iz = ieee754_binary64(orth_pos.z, field_name="image.z")

    return {
        "parent_cartesian_coordinates": [px, py, pz],
        "parent_fractional_coordinates": parent_frac_xyz,
        "operation_fractional_coordinates": op_frac_xyz,
        "translated_fractional_coordinates": translated_frac_xyz,
        "x": ix,
        "y": iy,
        "z": iz,
        "coordinates": [ix, iy, iz],
    }


def _index_residue_classifications_from_record(
    classification_record: Mapping[str, Any],
    *,
    residue_categories: Mapping[ResidueIdentityKey, str],
) -> dict[ResidueIdentityKey, dict[str, Any]]:
    """Index reviewed residue classifications by 5-tuple ResidueIdentityKey."""
    by_res: dict[ResidueIdentityKey, dict[str, Any]] = {}
    for list_key in (
        "atom_record_classifications",
        "nonwater_hetatm_classifications",
    ):
        entries = classification_record.get(list_key, [])
        if isinstance(entries, Sequence):
            for entry in entries:
                if isinstance(entry, Mapping) and "residue_identity_key" in entry:
                    r_key = validate_residue_identity_selector(
                        entry["residue_identity_key"],
                        field_name=f"{list_key}.residue_identity_key",
                    )
                    by_res[r_key] = dict(entry)
    for r_key, rec_cat in residue_categories.items():
        if (
            rec_cat == PDB_RECORD_CATEGORY_WATER_HETATM
            and r_key not in by_res
        ):
            by_res[r_key] = {
                "residue_identity_key": list(r_key),
                "pdb_record_category": PDB_RECORD_CATEGORY_WATER_HETATM,
                "classification": "water_solvent",
                "biological_polymer_membership": False,
                "ligand_selection_status": "excluded_water_solvent",
            }
    return by_res


def _validate_strict_atom_selector_for_image_request(
    selector: Any,
    *,
    field_name: str,
) -> AtomIdentityKey:
    """Validate an exact 7-tuple atom selector and reject unknown mapping keys."""
    if isinstance(selector, Mapping):
        expected_keys = {
            "model_num",
            "chain_id",
            "resseq",
            "icode",
            "resname",
            "atom_name",
            "altloc",
        }
        unknown_keys = sorted(set(selector.keys()) - expected_keys)
        if unknown_keys:
            raise ValueError(
                f"{field_name} mapping contains unsupported or unknown keys: "
                f"{unknown_keys}."
            )
    return validate_atom_identity_selector(selector, field_name=field_name)


def _validate_and_normalize_supplied_image_request(
    req: Any,
    *,
    req_ctx: str,
) -> dict[str, Any]:
    """Strictly validate a single supplied symmetry-image request mapping, including all aliases."""
    if not isinstance(req, Mapping):
        raise ValueError(f"{req_ctx} must be a mapping.")
    _assert_no_forged_supplied_images_claims(
        req,
        context=req_ctx,
        allow_verified_receipt_fields=False,
    )
    for forbidden_coord_key in (
        _FORBIDDEN_AUTHORING_IMAGE_COORDINATE_AND_PROVENANCE_KEYS
    ):
        if forbidden_coord_key in req:
            raise ValueError(
                f"{req_ctx} contains unsupported caller-supplied coordinate "
                f"or provenance field {forbidden_coord_key!r}; derived "
                f"coordinates and parent provenance are sole authority."
            )
    unknown_req_keys = sorted(
        set(req.keys()) - _ALLOWED_SUPPLIED_IMAGE_REQUEST_KEYS
    )
    if unknown_req_keys:
        raise ValueError(
            f"{req_ctx} contains unsupported or unknown keys: "
            f"{unknown_req_keys}."
        )

    has_pk_1 = "parent_atom_identity_key" in req
    has_pk_2 = "parent_atom_key" in req
    if not has_pk_1 and not has_pk_2:
        raise ValueError(
            f"{req_ctx} is missing required parent_atom_identity_key."
        )
    pk_1 = (
        _validate_strict_atom_selector_for_image_request(
            req["parent_atom_identity_key"],
            field_name=f"{req_ctx}.parent_atom_identity_key",
        )
        if has_pk_1
        else None
    )
    pk_2 = (
        _validate_strict_atom_selector_for_image_request(
            req["parent_atom_key"],
            field_name=f"{req_ctx}.parent_atom_key",
        )
        if has_pk_2
        else None
    )
    if pk_1 is not None and pk_2 is not None:
        if pk_1 != pk_2 or not _strict_symmetry_receipt_values_equal(
            list(pk_1), list(pk_2)
        ):
            raise ValueError(
                f"Contradictory parent_atom_identity_key ({pk_1}) vs "
                f"parent_atom_key ({pk_2}) in {req_ctx}."
            )
    parent_key = pk_1 if pk_1 is not None else pk_2
    assert parent_key is not None

    has_op_1 = "symmetry_operation" in req
    has_op_2 = "operation_xyz" in req
    if not has_op_1 and not has_op_2:
        raise ValueError(
            f"{req_ctx} is missing required symmetry_operation."
        )
    op_str_1 = (
        validate_non_empty_str(
            req["symmetry_operation"],
            field_name=f"{req_ctx}.symmetry_operation",
        )
        if has_op_1
        else None
    )
    op_str_2 = (
        validate_non_empty_str(
            req["operation_xyz"],
            field_name=f"{req_ctx}.operation_xyz",
        )
        if has_op_2
        else None
    )
    if op_str_1 is not None and op_str_2 is not None and op_str_1 != op_str_2:
        raise ValueError(
            f"Contradictory symmetry_operation ({op_str_1!r}) vs "
            f"operation_xyz ({op_str_2!r}) in {req_ctx}."
        )
    op_str = op_str_1 if op_str_1 is not None else op_str_2
    assert op_str is not None

    has_lat_1 = "lattice_translation" in req
    has_lat_2 = "lattice_shift" in req
    if not has_lat_1 and not has_lat_2:
        raise ValueError(
            f"{req_ctx} is missing required lattice_translation."
        )
    lat_1 = (
        _validate_strict_lattice_translation(
            req["lattice_translation"],
            field_name=f"{req_ctx}.lattice_translation",
        )
        if has_lat_1
        else None
    )
    lat_2 = (
        _validate_strict_lattice_translation(
            req["lattice_shift"],
            field_name=f"{req_ctx}.lattice_shift",
        )
        if has_lat_2
        else None
    )
    if lat_1 is not None and lat_2 is not None:
        if lat_1 != lat_2 or not _strict_symmetry_receipt_values_equal(
            list(lat_1), list(lat_2)
        ):
            raise ValueError(
                f"Contradictory lattice_translation ({lat_1}) vs "
                f"lattice_shift ({lat_2}) in {req_ctx}."
            )
    lat_tuple = lat_1 if lat_1 is not None else lat_2
    assert lat_tuple is not None

    norm_req: dict[str, Any] = {
        "parent_atom_identity_key": list(parent_key),
        "symmetry_operation": op_str,
        "lattice_translation": list(lat_tuple),
    }
    if "operation_index" in req:
        norm_req["operation_index"] = validate_strict_int(
            req["operation_index"],
            field_name=f"{req_ctx}.operation_index",
            min_value=0,
        )
    return norm_req


def _validate_request_carrier_sequence(
    carrier: Any,
    *,
    field_name: str,
) -> list[dict[str, Any]]:
    """Validate a supplied request-list carrier as a non-string/mapping sequence and normalize each item."""
    if isinstance(
        carrier, (str, bytes, bytearray, Mapping)
    ) or not isinstance(carrier, Sequence):
        raise ValueError(
            f"{field_name} must be a sequence of image request mappings, "
            f"got {type(carrier).__name__}."
        )
    return [
        _validate_and_normalize_supplied_image_request(
            req, req_ctx=f"{field_name}[{idx}]"
        )
        for idx, req in enumerate(carrier)
    ]


def build_active_site_supplied_symmetry_images_document(
    *,
    target_id: str,
    parent_model_sha256: str,
    inventory_sha256: str,
    annotation_document_sha256: str,
    classification_contract_sha256: str,
    selection_document_sha256: str,
    selection_contract_sha256: str,
    target_metadata_sha256: str,
    target_metadata_contract_sha256: str,
    symmetry_context_sha256: str,
    symmetry_context_contract_sha256: str,
    parent_dataset_id: str,
    parent_mtz_sha256: str,
    image_requests: Sequence[Mapping[str, Any]],
    model_num: int = 1,
    contract_version: str = "1.0.0",
    synthetic_example_convention_only: bool = True,
) -> dict[str, Any]:
    """Build a canonical source-bound Stage 3 active-site supplied symmetry images document."""
    checked_target_id = validate_non_empty_str(target_id, field_name="target_id")
    checked_model_num = validate_strict_int(
        model_num, field_name="model_num", min_value=1
    )
    checked_version = validate_non_empty_str(
        contract_version, field_name="contract_version"
    )
    checked_parent_sha = validate_sha256(
        parent_model_sha256, field_name="parent_model_sha256"
    )
    checked_inv_sha = validate_sha256(
        inventory_sha256, field_name="inventory_sha256"
    )
    checked_ann_sha = validate_sha256(
        annotation_document_sha256, field_name="annotation_document_sha256"
    )
    checked_cls_sha = validate_sha256(
        classification_contract_sha256,
        field_name="classification_contract_sha256",
    )
    checked_sel_doc_sha = validate_sha256(
        selection_document_sha256, field_name="selection_document_sha256"
    )
    checked_sel_sha = validate_sha256(
        selection_contract_sha256, field_name="selection_contract_sha256"
    )
    checked_meta_doc_sha = validate_sha256(
        target_metadata_sha256, field_name="target_metadata_sha256"
    )
    checked_meta_sha = validate_sha256(
        target_metadata_contract_sha256,
        field_name="target_metadata_contract_sha256",
    )
    checked_sym_doc_sha = validate_sha256(
        symmetry_context_sha256, field_name="symmetry_context_sha256"
    )
    checked_sym_sha = validate_sha256(
        symmetry_context_contract_sha256,
        field_name="symmetry_context_contract_sha256",
    )
    checked_dataset_id = validate_non_empty_str(
        parent_dataset_id, field_name="parent_dataset_id"
    )
    checked_mtz_sha = validate_sha256(
        parent_mtz_sha256, field_name="parent_mtz_sha256"
    )
    checked_synth = validate_strict_bool(
        synthetic_example_convention_only,
        field_name="synthetic_example_convention_only",
    )

    normalized_requests = _validate_request_carrier_sequence(
        image_requests, field_name="image_requests"
    )

    return {
        "schema": ACTIVE_SITE_SUPPLIED_SYMMETRY_IMAGES_SCHEMA,
        "contract_version": checked_version,
        "target_id": checked_target_id,
        "model_num": checked_model_num,
        "parent_model_sha256": checked_parent_sha,
        "inventory_sha256": checked_inv_sha,
        "annotation_document_sha256": checked_ann_sha,
        "classification_contract_sha256": checked_cls_sha,
        "selection_document_sha256": checked_sel_doc_sha,
        "selection_contract_sha256": checked_sel_sha,
        "target_metadata_sha256": checked_meta_doc_sha,
        "target_metadata_contract_sha256": checked_meta_sha,
        "symmetry_context_sha256": checked_sym_doc_sha,
        "symmetry_context_contract_sha256": checked_sym_sha,
        "parent_dataset_id": checked_dataset_id,
        "parent_mtz_sha256": checked_mtz_sha,
        "synthetic_example_convention_only": checked_synth,
        "user_selected_for_future_trials": False,
        "metadata_archive_verification_status": (
            METADATA_ARCHIVE_VERIFICATION_STATUS_UNASSESSED
        ),
        "archive_truth_verified": False,
        "image_requests": normalized_requests,
    }


def validate_active_site_supplied_symmetry_images_contract(
    supplied_images_document: Any,
    *,
    parent_model_bytes: bytes,
    annotation_document: Any,
    selection_document: Any,
    target_metadata_document: Any,
    symmetry_context_document: Any,
    inventory_record: Mapping[str, Any] | None = None,
    classification_record: Mapping[str, Any] | None = None,
    selection_contract_record: Mapping[str, Any] | None = None,
    target_metadata_contract_record: Mapping[str, Any] | None = None,
    symmetry_context_record: Mapping[str, Any] | None = None,
    expected_parent_model_sha256: str | None = None,
    expected_inventory_sha256: str | None = None,
    expected_annotation_document_sha256: str | None = None,
    expected_classification_contract_sha256: str | None = None,
    expected_selection_document_sha256: str | None = None,
    expected_selection_contract_sha256: str | None = None,
    expected_target_metadata_sha256: str | None = None,
    expected_target_metadata_contract_sha256: str | None = None,
    expected_symmetry_context_sha256: str | None = None,
    expected_symmetry_context_contract_sha256: str | None = None,
    expected_supplied_images_document_sha256: str | None = None,
    expected_supplied_images_contract_sha256: str | None = None,
    expected_target_id: str | None = None,
    expected_parent_dataset_id: str | None = None,
    expected_parent_mtz_sha256: str | None = None,
) -> dict[str, Any]:
    """Validate supplied symmetry-image requests against the verified context and derive authoritative coordinates."""
    if not isinstance(parent_model_bytes, bytes):
        raise ValueError(
            "validate_active_site_supplied_symmetry_images_contract requires raw "
            "parent_model_bytes (bytes); receipt-only or source-attested inputs "
            "are not accepted at the supplied-images boundary."
        )
    if annotation_document is None:
        raise ValueError(
            "validate_active_site_supplied_symmetry_images_contract requires "
            "annotation_document source replay."
        )
    if selection_document is None:
        raise ValueError(
            "validate_active_site_supplied_symmetry_images_contract requires "
            "selection_document source replay."
        )
    if target_metadata_document is None:
        raise ValueError(
            "validate_active_site_supplied_symmetry_images_contract requires "
            "target_metadata_document source replay."
        )
    if symmetry_context_document is None:
        raise ValueError(
            "validate_active_site_supplied_symmetry_images_contract requires "
            "symmetry_context_document source replay."
        )
    if supplied_images_document is None:
        raise ValueError(
            "validate_active_site_supplied_symmetry_images_contract requires "
            "supplied_images_document."
        )

    sup_doc, sup_doc_sha = _parse_supplied_images_document_or_mapping(
        supplied_images_document,
        field_name="supplied_images_document",
        allow_verified_receipt_fields=False,
    )
    for forbidden_own_digest in (
        "supplied_images_document_sha256",
        "supplied_images_contract_sha256",
    ):
        if forbidden_own_digest in sup_doc:
            raise ValueError(
                f"supplied_images_document.{forbidden_own_digest} is reserved for "
                f"returned supplied-image receipts and cannot be embedded in an "
                f"authoring supplied_images_document; supply "
                f"expected_{forbidden_own_digest} instead."
            )
    for forbidden_geom_key in _FORBIDDEN_AUTHORING_DERIVED_GEOMETRY_KEYS:
        if forbidden_geom_key in sup_doc:
            raise ValueError(
                f"supplied_images_document.{forbidden_geom_key} is a derived geometry "
                f"field and cannot be embedded in an authoring supplied_images_document."
            )
    unknown_top_keys = sorted(
        set(sup_doc.keys()) - _ALLOWED_SUPPLIED_IMAGES_DOCUMENT_KEYS
    )
    if unknown_top_keys:
        raise ValueError(
            f"supplied_images_document contains unsupported or unknown keys: "
            f"{unknown_top_keys}."
        )
    _verify_required_expected_sha256(
        sup_doc_sha,
        expected_supplied_images_document_sha256,
        field_name="expected_supplied_images_document_sha256",
    )

    if (
        validate_non_empty_str(
            sup_doc.get("schema"),
            field_name="supplied_images_document.schema",
        )
        != ACTIVE_SITE_SUPPLIED_SYMMETRY_IMAGES_SCHEMA
    ):
        raise ValueError(
            f"supplied_images_document.schema must be "
            f"{ACTIVE_SITE_SUPPLIED_SYMMETRY_IMAGES_SCHEMA!r}, got "
            f"{sup_doc.get('schema')!r}."
        )

    # 1. Rebuild parent inventory from actual PDB bytes and validate symmetry context.
    verified_inv = derive_parent_atom_inventory_from_pdb_bytes(
        parent_model_bytes,
        expected_parent_model_sha256=expected_parent_model_sha256,
    )
    if inventory_record is not None:
        _verify_inventory_record_integrity(
            inventory_record,
            parent_model_bytes=parent_model_bytes,
            expected_inventory=verified_inv,
        )
    parent_inv_atoms_snapshot = copy.deepcopy(verified_inv["atoms"])
    parent_inv_sha_snapshot = verified_inv["inventory_sha256"]

    verified_sym_ctx = validate_active_site_symmetry_context_contract(
        symmetry_context_document,
        parent_model_bytes=parent_model_bytes,
        annotation_document=annotation_document,
        selection_document=selection_document,
        target_metadata_document=target_metadata_document,
        inventory_record=inventory_record,
        classification_record=classification_record,
        selection_contract_record=selection_contract_record,
        target_metadata_contract_record=target_metadata_contract_record,
        expected_parent_model_sha256=expected_parent_model_sha256,
        expected_inventory_sha256=expected_inventory_sha256,
        expected_annotation_document_sha256=expected_annotation_document_sha256,
        expected_classification_contract_sha256=expected_classification_contract_sha256,
        expected_selection_document_sha256=expected_selection_document_sha256,
        expected_selection_contract_sha256=expected_selection_contract_sha256,
        expected_target_metadata_sha256=expected_target_metadata_sha256,
        expected_target_metadata_contract_sha256=expected_target_metadata_contract_sha256,
        expected_symmetry_context_sha256=expected_symmetry_context_sha256,
        expected_symmetry_context_contract_sha256=expected_symmetry_context_contract_sha256,
        expected_target_id=expected_target_id,
        expected_parent_dataset_id=expected_parent_dataset_id,
        expected_parent_mtz_sha256=expected_parent_mtz_sha256,
    )
    if symmetry_context_record is not None:
        checked_sym_rec = verify_active_site_symmetry_context_record(
            symmetry_context_record,
            parent_model_bytes=parent_model_bytes,
            annotation_document=annotation_document,
            selection_document=selection_document,
            target_metadata_document=target_metadata_document,
            symmetry_context_document=symmetry_context_document,
            inventory_record=inventory_record,
            classification_record=classification_record,
            selection_contract_record=selection_contract_record,
            target_metadata_contract_record=target_metadata_contract_record,
            expected_symmetry_context_sha256=expected_symmetry_context_sha256,
            expected_symmetry_context_contract_sha256=expected_symmetry_context_contract_sha256,
        )
        if (
            checked_sym_rec != verified_sym_ctx
            or not _strict_symmetry_receipt_values_equal(
                dict(symmetry_context_record), verified_sym_ctx
            )
            or canonical_json_bytes(symmetry_context_record)
            != canonical_json_bytes(verified_sym_ctx)
        ):
            raise ValueError(
                "Supplied symmetry_context_record disagrees with recomputed "
                "symmetry context at supplied-images boundary."
            )

    derived_cls = classify_parent_atom_inventory(
        verified_inv,
        annotation_document,
        parent_model_bytes=parent_model_bytes,
        require_parent_bytes_verified=True,
    )

    # 2. Verify all source-binding pins on supplied_images_document.
    contract_version = validate_non_empty_str(
        sup_doc.get("contract_version"),
        field_name="supplied_images_document.contract_version",
    )
    if contract_version != verified_sym_ctx["contract_version"]:
        raise ValueError(
            f"supplied_images_document.contract_version ({contract_version!r}) "
            f"disagrees with symmetry_context_record.contract_version "
            f"({verified_sym_ctx['contract_version']!r})."
        )

    target_id = validate_non_empty_str(
        sup_doc.get("target_id"),
        field_name="supplied_images_document.target_id",
    )
    if target_id != verified_sym_ctx["target_id"]:
        raise ValueError(
            f"supplied_images_document.target_id ({target_id!r}) does not match "
            f"verified target_id ({verified_sym_ctx['target_id']!r})."
        )
    if expected_target_id is not None:
        checked_exp_target = validate_non_empty_str(
            expected_target_id, field_name="expected_target_id"
        )
        if target_id != checked_exp_target:
            raise ValueError(
                f"supplied_images_document.target_id ({target_id!r}) does not match "
                f"expected_target_id ({checked_exp_target!r})."
            )

    active_model_num = int(verified_sym_ctx["model_num"])
    if "model_num" in sup_doc:
        doc_model_num = validate_strict_int(
            sup_doc.get("model_num"),
            field_name="supplied_images_document.model_num",
            min_value=1,
        )
        if doc_model_num != active_model_num:
            raise ValueError(
                f"supplied_images_document.model_num ({doc_model_num}) disagrees "
                f"with parent PDB model_num ({active_model_num})."
            )

    for req_sha_key in (
        "parent_model_sha256",
        "inventory_sha256",
        "target_metadata_sha256",
        "target_metadata_contract_sha256",
        "symmetry_context_sha256",
        "symmetry_context_contract_sha256",
        "parent_mtz_sha256",
    ):
        doc_sha_val = validate_sha256(
            sup_doc.get(req_sha_key),
            field_name=f"supplied_images_document.{req_sha_key}",
        )
        if doc_sha_val != verified_sym_ctx[req_sha_key]:
            raise ValueError(
                f"supplied_images_document.{req_sha_key} ({doc_sha_val}) does not "
                f"match verified {req_sha_key} ({verified_sym_ctx[req_sha_key]})."
            )

    for opt_sha_key in (
        "annotation_document_sha256",
        "classification_contract_sha256",
        "selection_document_sha256",
        "selection_contract_sha256",
    ):
        if opt_sha_key in sup_doc:
            checked_opt_sha = validate_sha256(
                sup_doc.get(opt_sha_key),
                field_name=f"supplied_images_document.{opt_sha_key}",
            )
            if checked_opt_sha != verified_sym_ctx[opt_sha_key]:
                raise ValueError(
                    f"supplied_images_document.{opt_sha_key} ({checked_opt_sha}) "
                    f"does not match verified {opt_sha_key} "
                    f"({verified_sym_ctx[opt_sha_key]})."
                )

    doc_dataset_id = validate_non_empty_str(
        sup_doc.get("parent_dataset_id"),
        field_name="supplied_images_document.parent_dataset_id",
    )
    if doc_dataset_id != verified_sym_ctx["parent_dataset_id"]:
        raise ValueError(
            f"supplied_images_document.parent_dataset_id ({doc_dataset_id!r}) "
            f"does not match verified parent_dataset_id "
            f"({verified_sym_ctx['parent_dataset_id']!r})."
        )

    if "synthetic_example_convention_only" in sup_doc:
        synthetic_example_only = validate_strict_bool(
            sup_doc.get("synthetic_example_convention_only"),
            field_name="supplied_images_document.synthetic_example_convention_only",
        )
        if (
            synthetic_example_only
            != verified_sym_ctx["synthetic_example_convention_only"]
        ):
            raise ValueError(
                "supplied_images_document.synthetic_example_convention_only "
                "disagrees with symmetry_context_record."
            )
    else:
        synthetic_example_only = bool(
            verified_sym_ctx["synthetic_example_convention_only"]
        )

    user_selected = validate_strict_bool(
        sup_doc.get("user_selected_for_future_trials", False),
        field_name="supplied_images_document.user_selected_for_future_trials",
    )
    if user_selected is not False:
        raise ValueError(
            "supplied_images_document.user_selected_for_future_trials must be False."
        )

    if "archive_truth_verified" in sup_doc:
        arch_ver = validate_strict_bool(
            sup_doc.get("archive_truth_verified"),
            field_name="supplied_images_document.archive_truth_verified",
        )
        if arch_ver is not False:
            raise ValueError(
                "supplied_images_document.archive_truth_verified must be False."
            )

    # 3. Independently validate each present request-list carrier before comparing contents.
    has_reqs_primary = "image_requests" in sup_doc
    has_reqs_alt = "supplied_image_requests" in sup_doc
    if not has_reqs_primary and not has_reqs_alt:
        raise ValueError(
            "supplied_images_document is missing required image_requests."
        )
    norm_reqs_primary = (
        _validate_request_carrier_sequence(
            sup_doc["image_requests"],
            field_name="supplied_images_document.image_requests",
        )
        if has_reqs_primary
        else None
    )
    norm_reqs_alt = (
        _validate_request_carrier_sequence(
            sup_doc["supplied_image_requests"],
            field_name="supplied_images_document.supplied_image_requests",
        )
        if has_reqs_alt
        else None
    )
    if norm_reqs_primary is not None and norm_reqs_alt is not None:
        if (
            norm_reqs_primary != norm_reqs_alt
            or not _strict_symmetry_receipt_values_equal(
                norm_reqs_primary, norm_reqs_alt
            )
            or canonical_json_bytes({"requests": norm_reqs_primary})
            != canonical_json_bytes({"requests": norm_reqs_alt})
        ):
            raise ValueError(
                "Contradictory image_requests vs supplied_image_requests in "
                "supplied_images_document."
            )
    normalized_requests = (
        norm_reqs_primary
        if norm_reqs_primary is not None
        else norm_reqs_alt
    )
    assert normalized_requests is not None

    atoms_by_key, _, residue_categories = _index_verified_inventory(
        verified_inv
    )
    residue_cls_by_key = _index_residue_classifications_from_record(
        derived_cls, residue_categories=residue_categories
    )
    admitted_ops_by_triplet: dict[str, dict[str, Any]] = {
        str(op_det["triplet"]): dict(op_det)
        for op_det in verified_sym_ctx["canonical_operations_detail"]
    }
    cell_params = verified_sym_ctx["cell_a_b_c_alpha_beta_gamma"]
    gemmi_unit_cell = gemmi.UnitCell(
        cell_params[0],
        cell_params[1],
        cell_params[2],
        cell_params[3],
        cell_params[4],
        cell_params[5],
    )

    # Pre-scan effective canonical identities (parent_key, reduced_triplet, effective_lattice)
    # so equivalent operation aliases that duplicate another request are detected regardless of order.
    effective_id_counts: dict[
        tuple[AtomIdentityKey, str, tuple[int, int, int]], int
    ] = {}
    parsed_request_items: list[dict[str, Any]] = []

    for idx, norm_req in enumerate(normalized_requests):
        req_ctx = f"supplied_images_document.image_requests[{idx}]"
        parent_key = tuple(norm_req["parent_atom_identity_key"])
        assert len(parent_key) == 7

        if parent_key[0] != active_model_num:
            raise ValueError(
                f"{req_ctx} parent_atom_identity_key {list(parent_key)} has "
                f"wrong model_num={parent_key[0]} (expected active parent "
                f"model_num={active_model_num})."
            )
        if parent_key not in atoms_by_key:
            raise ValueError(
                f"{req_ctx} references unknown/wrong parent atom "
                f"{list(parent_key)} not present in the verified parent PDB "
                f"atom inventory."
            )

        op_str = str(norm_req["symmetry_operation"])
        try:
            parsed_op = gemmi.Op(op_str)
        except (ValueError, RuntimeError) as exc:
            raise ValueError(
                f"Invalid symmetry operation {op_str!r} at "
                f"{req_ctx}.symmetry_operation: {exc}"
            ) from exc

        lat_list = norm_req["lattice_translation"]
        lat_tuple = (int(lat_list[0]), int(lat_list[1]), int(lat_list[2]))
        req_op_idx: int | None = norm_req.get("operation_index")

        embedded_shift = (
            int(parsed_op.tran[0]) // GEMMI_OP_DEN,
            int(parsed_op.tran[1]) // GEMMI_OP_DEN,
            int(parsed_op.tran[2]) // GEMMI_OP_DEN,
        )
        reduced_op = gemmi.Op()
        reduced_op.rot = parsed_op.rot
        reduced_op.tran = [int(t) % GEMMI_OP_DEN for t in parsed_op.tran]
        reduced_triplet = reduced_op.triplet()
        effective_lattice = (
            lat_tuple[0] + embedded_shift[0],
            lat_tuple[1] + embedded_shift[1],
            lat_tuple[2] + embedded_shift[2],
        )
        effective_id = (parent_key, reduced_triplet, effective_lattice)
        effective_id_counts[effective_id] = (
            effective_id_counts.get(effective_id, 0) + 1
        )
        parsed_request_items.append(
            {
                "req_ctx": req_ctx,
                "idx": idx,
                "parent_key": parent_key,
                "op_str": op_str,
                "parsed_op": parsed_op,
                "reduced_op": reduced_op,
                "reduced_triplet": reduced_triplet,
                "embedded_shift": embedded_shift,
                "lat_tuple": lat_tuple,
                "effective_lattice": effective_lattice,
                "effective_id": effective_id,
                "req_op_idx": req_op_idx,
            }
        )

    seen_canonical_ids: set[
        tuple[AtomIdentityKey, str, tuple[int, int, int]]
    ] = set()
    derived_images: list[dict[str, Any]] = []

    for item in parsed_request_items:
        req_ctx = item["req_ctx"]
        idx = item["idx"]
        parent_key = item["parent_key"]
        op_str = item["op_str"]
        parsed_op = item["parsed_op"]
        reduced_triplet = item["reduced_triplet"]
        embedded_shift = item["embedded_shift"]
        lat_tuple = item["lat_tuple"]
        effective_lattice = item["effective_lattice"]
        effective_id = item["effective_id"]
        req_op_idx = item["req_op_idx"]

        is_dup_effective = effective_id_counts[effective_id] > 1

        if embedded_shift != (0, 0, 0):
            if is_dup_effective:
                raise ValueError(
                    f"Duplicate canonical symmetry image identity at {req_ctx} "
                    f"via equivalent operation alias {op_str!r} with embedded "
                    f"lattice shift {list(embedded_shift)} (canonical operation "
                    f"{reduced_triplet!r}, effective lattice_translation "
                    f"{list(effective_lattice)})."
                )
            raise ValueError(
                f"Non-canonical translation component in {req_ctx}.symmetry_operation "
                f"({op_str!r}): embedded lattice shift {list(embedded_shift)} is an "
                f"unsupported operation alias for canonical operation {reduced_triplet!r}; "
                f"supply integer lattice shifts in lattice_translation."
            )

        if op_str != parsed_op.triplet():
            if is_dup_effective:
                raise ValueError(
                    f"Duplicate canonical symmetry image identity at {req_ctx} "
                    f"via equivalent operation alias {op_str!r} (canonical Gemmi "
                    f"triplet {parsed_op.triplet()!r}, lattice_translation "
                    f"{list(lat_tuple)})."
                )
            raise ValueError(
                f"Non-canonical symmetry operation alias {op_str!r} at "
                f"{req_ctx}.symmetry_operation; must equal canonical Gemmi "
                f"triplet {parsed_op.triplet()!r}."
            )

        canonical_triplet = parsed_op.triplet()
        if canonical_triplet not in admitted_ops_by_triplet:
            raise ValueError(
                f"{req_ctx}.symmetry_operation {canonical_triplet!r} does not "
                f"belong to verified space group "
                f"{verified_sym_ctx['space_group_xhm']!r} (admitted canonical "
                f"operations: {verified_sym_ctx['space_group_operations']})."
            )

        op_detail = admitted_ops_by_triplet[canonical_triplet]
        canonical_op_idx = int(op_detail["operation_index"])
        if req_op_idx is not None and req_op_idx != canonical_op_idx:
            raise ValueError(
                f"{req_ctx}.operation_index={req_op_idx} disagrees with "
                f"canonical operation_index={canonical_op_idx} for "
                f"symmetry_operation={canonical_triplet!r}."
            )

        canonical_id = (parent_key, canonical_triplet, lat_tuple)
        if canonical_id in seen_canonical_ids:
            raise ValueError(
                f"Duplicate canonical symmetry image identity at {req_ctx}: "
                f"parent_atom_identity_key={list(parent_key)}, "
                f"symmetry_operation={canonical_triplet!r}, "
                f"lattice_translation={list(lat_tuple)}."
            )
        seen_canonical_ids.add(canonical_id)

        parent_atom = atoms_by_key[parent_key]
        parent_res_key: ResidueIdentityKey = parent_key[:5]
        if parent_res_key not in residue_cls_by_key:
            raise ValueError(
                f"{req_ctx} parent residue {list(parent_res_key)} is missing "
                f"from verified classification_record."
            )
        res_cls_info = residue_cls_by_key[parent_res_key]

        coord_bundle = derive_symmetry_image_cartesian_coordinates(
            parent_atom["coordinates"],
            unit_cell=gemmi_unit_cell,
            symmetry_operation=parsed_op,
            lattice_translation=lat_tuple,
        )

        image_identity_key = {
            "symmetry_context_contract_sha256": verified_sym_ctx[
                "symmetry_context_contract_sha256"
            ],
            "parent_atom_identity_key": list(parent_key),
            "symmetry_operation": canonical_triplet,
            "operation_index": canonical_op_idx,
            "lattice_translation": list(lat_tuple),
        }
        canonical_image_key = [
            verified_sym_ctx["symmetry_context_contract_sha256"],
            list(parent_key),
            canonical_triplet,
            list(lat_tuple),
        ]

        derived_images.append(
            {
                "image_index": idx,
                "image_identity_key": image_identity_key,
                "canonical_image_key": canonical_image_key,
                "parent_atom_identity_key": list(parent_key),
                "parent_residue_identity_key": list(parent_res_key),
                "symmetry_context_sha256": verified_sym_ctx[
                    "symmetry_context_sha256"
                ],
                "symmetry_context_contract_sha256": verified_sym_ctx[
                    "symmetry_context_contract_sha256"
                ],
                "space_group_symbol": verified_sym_ctx["space_group_symbol"],
                "space_group_xhm": verified_sym_ctx["space_group_xhm"],
                "space_group_number": verified_sym_ctx["space_group_number"],
                "symmetry_operation": canonical_triplet,
                "operation_index": canonical_op_idx,
                "operation_rot": [list(r) for r in op_detail["rot"]],
                "operation_tran": list(op_detail["tran"]),
                "operation_den": GEMMI_OP_DEN,
                "lattice_translation": list(lat_tuple),
                "is_identity_operation": bool(canonical_triplet == "x,y,z"),
                "is_zero_lattice_translation": bool(
                    list(lat_tuple) == [0, 0, 0]
                ),
                "is_asu_identity_transform": bool(
                    canonical_triplet == "x,y,z"
                    and list(lat_tuple) == [0, 0, 0]
                ),
                "parent_cartesian_coordinates": coord_bundle[
                    "parent_cartesian_coordinates"
                ],
                "parent_fractional_coordinates": coord_bundle[
                    "parent_fractional_coordinates"
                ],
                "operation_fractional_coordinates": coord_bundle[
                    "operation_fractional_coordinates"
                ],
                "translated_fractional_coordinates": coord_bundle[
                    "translated_fractional_coordinates"
                ],
                "x": coord_bundle["x"],
                "y": coord_bundle["y"],
                "z": coord_bundle["z"],
                "coordinates": coord_bundle["coordinates"],
                "coordinate_authority": (
                    SUPPLIED_SYMMETRY_IMAGES_COORDINATE_AUTHORITY
                ),
                "element": parent_atom["element"],
                "is_hydrogen": parent_atom["is_hydrogen"],
                "is_metal": parent_atom["is_metal"],
                "occupancy": parent_atom["occupancy"],
                "b_iso": parent_atom["b_iso"],
                "record_type": parent_atom["record_type"],
                "is_water": parent_atom["is_water"],
                "pdb_record_category": parent_atom["pdb_record_category"],
                "residue_classification": res_cls_info["classification"],
                "biological_polymer_membership": res_cls_info[
                    "biological_polymer_membership"
                ],
                "ligand_selection_status": res_cls_info[
                    "ligand_selection_status"
                ],
                "classification_contract_sha256": derived_cls[
                    "classification_contract_sha256"
                ],
                "inventory_sha256": verified_inv["inventory_sha256"],
                "parent_model_sha256": verified_inv["parent_model_sha256"],
                "appended_to_parent_inventory": False,
            }
        )

    if (
        verified_inv["atoms"] != parent_inv_atoms_snapshot
        or verified_inv["inventory_sha256"] != parent_inv_sha_snapshot
    ):
        raise ValueError(
            "Internal invariant violation: parent atom inventory was mutated "
            "during supplied symmetry-image derivation."
        )

    distinct_parent_count = len(
        {tuple(img["parent_atom_identity_key"]) for img in derived_images}
    )

    payload_without_digest: dict[str, Any] = {
        "schema": ACTIVE_SITE_SUPPLIED_SYMMETRY_IMAGES_RECEIPT_SCHEMA,
        "contract_version": contract_version,
        "target_id": target_id,
        "model_num": active_model_num,
        "parent_model_sha256": verified_inv["parent_model_sha256"],
        "inventory_sha256": verified_inv["inventory_sha256"],
        "inventory_completeness_status": verified_inv[
            "inventory_completeness_status"
        ],
        "parent_bytes_verified": True,
        "parent_inventory_verified": True,
        "parent_atom_count": int(verified_inv["atom_count"]),
        "parent_inventory_unmodified": True,
        "appended_to_parent_inventory": False,
        "parent_dataset_id": verified_sym_ctx["parent_dataset_id"],
        "parent_mtz_sha256": verified_sym_ctx["parent_mtz_sha256"],
        "annotation_document_sha256": verified_sym_ctx[
            "annotation_document_sha256"
        ],
        "classification_contract_sha256": verified_sym_ctx[
            "classification_contract_sha256"
        ],
        "classification_status": verified_sym_ctx["classification_status"],
        "classification_authority_scope": (
            CLASSIFICATION_AUTHORITY_SCOPE_RETAINED_EVIDENCE
        ),
        "biological_truth_independently_verified": False,
        "selection_document_sha256": verified_sym_ctx[
            "selection_document_sha256"
        ],
        "selection_contract_sha256": verified_sym_ctx[
            "selection_contract_sha256"
        ],
        "symmetry_mate_inclusion_policy": verified_sym_ctx[
            "symmetry_mate_inclusion_policy"
        ],
        "target_metadata_sha256": verified_sym_ctx["target_metadata_sha256"],
        "target_metadata_contract_sha256": verified_sym_ctx[
            "target_metadata_contract_sha256"
        ],
        "metadata_archive_verification_status": (
            METADATA_ARCHIVE_VERIFICATION_STATUS_UNASSESSED
        ),
        "archive_truth_verified": False,
        "symmetry_context_sha256": verified_sym_ctx["symmetry_context_sha256"],
        "symmetry_context_contract_sha256": verified_sym_ctx[
            "symmetry_context_contract_sha256"
        ],
        "symmetry_context_status": verified_sym_ctx["symmetry_context_status"],
        "symmetry_context_verified": True,
        "unit_cell": copy.deepcopy(verified_sym_ctx["unit_cell"]),
        "cell_a_b_c_alpha_beta_gamma": list(
            verified_sym_ctx["cell_a_b_c_alpha_beta_gamma"]
        ),
        "space_group_symbol": verified_sym_ctx["space_group_symbol"],
        "space_group_xhm": verified_sym_ctx["space_group_xhm"],
        "space_group_number": verified_sym_ctx["space_group_number"],
        "space_group_operations": list(
            verified_sym_ctx["space_group_operations"]
        ),
        "coordinate_setting": verified_sym_ctx["coordinate_setting"],
        "basis_convention": verified_sym_ctx["basis_convention"],
        "origin_convention": verified_sym_ctx["origin_convention"],
        "origin_shift_fractional": list(
            verified_sym_ctx["origin_shift_fractional"]
        ),
        "change_of_hand_or_basis_op": verified_sym_ctx[
            "change_of_hand_or_basis_op"
        ],
        "supplied_images_document_sha256": sup_doc_sha,
        "synthetic_example_convention_only": synthetic_example_only,
        "user_selected_for_future_trials": False,
        "supplied_image_transform_status": (
            SUPPLIED_SYMMETRY_IMAGES_STATUS_VALIDATED
        ),
        "supplied_image_transforms_verified": True,
        "coordinate_authority": SUPPLIED_SYMMETRY_IMAGES_COORDINATE_AUTHORITY,
        "transform_sequence_id": SYMMETRY_IMAGE_TRANSFORM_SEQUENCE_ID,
        "transform_arithmetic_model": SYMMETRY_CONTEXT_ARITHMETIC_MODEL,
        "transform_dependency_pin": copy.deepcopy(
            verified_sym_ctx["transform_dependency_pin"]
        ),
        "exact_source_decimal_geometry_predicate": False,
        "default_scientific_tolerance_selected": False,
        "special_position_merging_applied": False,
        "supplied_image_count": len(derived_images),
        "distinct_parent_atom_count": distinct_parent_count,
        "supplied_images": derived_images,
        "expansion_completeness_status": (
            SUPPLIED_IMAGES_EXPANSION_COMPLETENESS_STATUS_UNASSESSED
        ),
        "symmetry_expansion_completeness_status": (
            SUPPLIED_IMAGES_EXPANSION_COMPLETENESS_STATUS_UNASSESSED
        ),
        "symmetry_expansion_completeness_verified": False,
        "all_5a_symmetry_images_supplied_verified": False,
        "u11_symmetry_expansion_complete": False,
        "symmetry_expansion_applied": False,
        "pose_rmsd_computed": False,
        "ligand_fit_performed": False,
        "maps_computed": False,
        "anomalous_peaks_computed": False,
        "prefreeze_ready": False,
    }
    stamped = stamp_result_free_receipt(payload_without_digest)
    contract_sha = canonical_json_sha256(stamped)
    _verify_required_expected_sha256(
        contract_sha,
        expected_supplied_images_contract_sha256,
        field_name="expected_supplied_images_contract_sha256",
    )
    stamped["supplied_images_contract_sha256"] = contract_sha
    return stamp_result_free_receipt(stamped)


def derive_active_site_supplied_symmetry_images(
    supplied_images_document: Any,
    *,
    parent_model_bytes: bytes,
    annotation_document: Any,
    selection_document: Any,
    target_metadata_document: Any,
    symmetry_context_document: Any,
    inventory_record: Mapping[str, Any] | None = None,
    classification_record: Mapping[str, Any] | None = None,
    selection_contract_record: Mapping[str, Any] | None = None,
    target_metadata_contract_record: Mapping[str, Any] | None = None,
    symmetry_context_record: Mapping[str, Any] | None = None,
    expected_parent_model_sha256: str | None = None,
    expected_inventory_sha256: str | None = None,
    expected_annotation_document_sha256: str | None = None,
    expected_classification_contract_sha256: str | None = None,
    expected_selection_document_sha256: str | None = None,
    expected_selection_contract_sha256: str | None = None,
    expected_target_metadata_sha256: str | None = None,
    expected_target_metadata_contract_sha256: str | None = None,
    expected_symmetry_context_sha256: str | None = None,
    expected_symmetry_context_contract_sha256: str | None = None,
    expected_supplied_images_document_sha256: str | None = None,
    expected_supplied_images_contract_sha256: str | None = None,
    expected_target_id: str | None = None,
    expected_parent_dataset_id: str | None = None,
    expected_parent_mtz_sha256: str | None = None,
) -> dict[str, Any]:
    """Derive and validate a source-bound Stage 3 active-site supplied symmetry images receipt."""
    return validate_active_site_supplied_symmetry_images_contract(
        supplied_images_document,
        parent_model_bytes=parent_model_bytes,
        annotation_document=annotation_document,
        selection_document=selection_document,
        target_metadata_document=target_metadata_document,
        symmetry_context_document=symmetry_context_document,
        inventory_record=inventory_record,
        classification_record=classification_record,
        selection_contract_record=selection_contract_record,
        target_metadata_contract_record=target_metadata_contract_record,
        symmetry_context_record=symmetry_context_record,
        expected_parent_model_sha256=expected_parent_model_sha256,
        expected_inventory_sha256=expected_inventory_sha256,
        expected_annotation_document_sha256=expected_annotation_document_sha256,
        expected_classification_contract_sha256=expected_classification_contract_sha256,
        expected_selection_document_sha256=expected_selection_document_sha256,
        expected_selection_contract_sha256=expected_selection_contract_sha256,
        expected_target_metadata_sha256=expected_target_metadata_sha256,
        expected_target_metadata_contract_sha256=expected_target_metadata_contract_sha256,
        expected_symmetry_context_sha256=expected_symmetry_context_sha256,
        expected_symmetry_context_contract_sha256=expected_symmetry_context_contract_sha256,
        expected_supplied_images_document_sha256=expected_supplied_images_document_sha256,
        expected_supplied_images_contract_sha256=expected_supplied_images_contract_sha256,
        expected_target_id=expected_target_id,
        expected_parent_dataset_id=expected_parent_dataset_id,
        expected_parent_mtz_sha256=expected_parent_mtz_sha256,
    )


def verify_active_site_supplied_symmetry_images_record(
    supplied_images_record: Any,
    *,
    parent_model_bytes: bytes,
    annotation_document: Any,
    selection_document: Any,
    target_metadata_document: Any,
    symmetry_context_document: Any,
    supplied_images_document: Any,
    inventory_record: Mapping[str, Any] | None = None,
    classification_record: Mapping[str, Any] | None = None,
    selection_contract_record: Mapping[str, Any] | None = None,
    target_metadata_contract_record: Mapping[str, Any] | None = None,
    symmetry_context_record: Mapping[str, Any] | None = None,
    expected_symmetry_context_sha256: str | None = None,
    expected_symmetry_context_contract_sha256: str | None = None,
    expected_supplied_images_document_sha256: str | None = None,
    expected_supplied_images_contract_sha256: str | None = None,
) -> dict[str, Any]:
    """Replay-verify a supplied active-site symmetry images receipt against parent bytes and all source documents."""
    if not isinstance(parent_model_bytes, bytes):
        raise ValueError(
            "verify_active_site_supplied_symmetry_images_record requires raw "
            "parent_model_bytes (bytes); receipt-only or source-attested inputs "
            "are not accepted at the supplied-images boundary."
        )
    if annotation_document is None:
        raise ValueError(
            "verify_active_site_supplied_symmetry_images_record requires "
            "annotation_document source replay."
        )
    if selection_document is None:
        raise ValueError(
            "verify_active_site_supplied_symmetry_images_record requires "
            "selection_document source replay."
        )
    if target_metadata_document is None:
        raise ValueError(
            "verify_active_site_supplied_symmetry_images_record requires "
            "target_metadata_document source replay."
        )
    if symmetry_context_document is None:
        raise ValueError(
            "verify_active_site_supplied_symmetry_images_record requires "
            "symmetry_context_document source replay."
        )
    if supplied_images_document is None:
        raise ValueError(
            "verify_active_site_supplied_symmetry_images_record requires "
            "supplied_images_document source replay."
        )

    loaded_rec, _ = _parse_supplied_images_document_or_mapping(
        supplied_images_record,
        field_name="supplied_images_record",
        allow_verified_receipt_fields=True,
    )
    if (
        validate_non_empty_str(
            loaded_rec.get("schema"),
            field_name="supplied_images_record.schema",
        )
        != ACTIVE_SITE_SUPPLIED_SYMMETRY_IMAGES_RECEIPT_SCHEMA
    ):
        raise ValueError(
            f"supplied_images_record.schema must be "
            f"{ACTIVE_SITE_SUPPLIED_SYMMETRY_IMAGES_RECEIPT_SCHEMA!r}."
        )
    claimed_sha = validate_sha256(
        loaded_rec.get("supplied_images_contract_sha256"),
        field_name="supplied_images_record.supplied_images_contract_sha256",
    )
    _verify_required_expected_sha256(
        claimed_sha,
        expected_supplied_images_contract_sha256,
        field_name="expected_supplied_images_contract_sha256",
    )
    claimed_doc_sha = validate_sha256(
        loaded_rec.get("supplied_images_document_sha256"),
        field_name="supplied_images_record.supplied_images_document_sha256",
    )
    _verify_required_expected_sha256(
        claimed_doc_sha,
        expected_supplied_images_document_sha256,
        field_name="expected_supplied_images_document_sha256",
    )

    without_sha = {
        k: v
        for k, v in loaded_rec.items()
        if k != "supplied_images_contract_sha256"
    }
    recomputed_payload_sha = canonical_json_sha256(
        stamp_result_free_receipt(without_sha)
    )
    if recomputed_payload_sha != claimed_sha:
        raise ValueError(
            f"supplied_images_record.supplied_images_contract_sha256 mismatch: "
            f"claimed {claimed_sha}, recomputed {recomputed_payload_sha}."
        )

    recomputed = validate_active_site_supplied_symmetry_images_contract(
        supplied_images_document,
        parent_model_bytes=parent_model_bytes,
        annotation_document=annotation_document,
        selection_document=selection_document,
        target_metadata_document=target_metadata_document,
        symmetry_context_document=symmetry_context_document,
        inventory_record=inventory_record,
        classification_record=classification_record,
        selection_contract_record=selection_contract_record,
        target_metadata_contract_record=target_metadata_contract_record,
        symmetry_context_record=symmetry_context_record,
        expected_symmetry_context_sha256=expected_symmetry_context_sha256,
        expected_symmetry_context_contract_sha256=expected_symmetry_context_contract_sha256,
        expected_supplied_images_document_sha256=expected_supplied_images_document_sha256,
        expected_supplied_images_contract_sha256=expected_supplied_images_contract_sha256,
    )
    if (
        dict(loaded_rec) != recomputed
        or not _strict_symmetry_receipt_values_equal(
            dict(loaded_rec), recomputed
        )
        or canonical_json_bytes(loaded_rec) != canonical_json_bytes(recomputed)
    ):
        raise ValueError(
            "Supplied supplied_images_record disagrees with recomputed "
            "supplied symmetry images from parent_model_bytes and source "
            "document replay."
        )
    return recomputed


# ---------------------------------------------------------------------------
# Task 2320: Supplied-image population geometry and result-free registry
# ---------------------------------------------------------------------------

ACTIVE_SITE_SUPPLIED_IMAGE_POPULATION_GEOMETRY_RECEIPT_SCHEMA = (
    "phenix_stage3_active_site_supplied_image_population_geometry_contract_v1"
)
ACTIVE_SITE_RESULT_FREE_REGISTRY_RECEIPT_SCHEMA = (
    "phenix_stage3_active_site_result_free_registry_contract_v1"
)
LOCAL_GEOMETRY_COORDINATE_SCOPE_ASU_PLUS_SUPPLIED_IMAGES = (
    "asu_anchors_with_verified_supplied_symmetry_images_population"
)
POPULATION_COORDINATE_SOURCE_ASU_PARENT = "asu_parent"
POPULATION_COORDINATE_SOURCE_SUPPLIED_IMAGE = "supplied_symmetry_image"
POPULATION_IMAGE_EXCLUSION_OUTSIDE_5A_CUTOFF = (
    "excluded_outside_5a_symmetry_expansion_population"
)
REGISTRY_STATUS_RESULT_FREE_RECORDED = (
    "result_free_active_site_registry_recorded"
)
COVERAGE_GAP_UNVERIFIED_10A_RECEPTOR_FRAME_SYMMETRY = (
    "unverified_10a_receptor_frame_symmetry_expansion_coverage"
)
COVERAGE_GAP_INCOMPLETE_IMAGE_RESIDUE_HEAVY_CENTROID = (
    "incomplete_image_residue_heavy_centroid_operand"
)
COVERAGE_GAP_INCOMPLETE_IMAGE_RECEPTOR_BACKBONE = (
    "incomplete_image_receptor_residue_backbone_atoms"
)
COVERAGE_GAP_INSUFFICIENT_RECEPTOR_KABSCH_FRAME = (
    "insufficient_receptor_kabsch_frame"
)

_FORBIDDEN_POPULATION_AND_REGISTRY_TRUE_KEYS: tuple[str, ...] = (
    "prefreeze_ready",
    "biological_truth_independently_verified",
    "archive_truth_verified",
    "user_selected_for_future_trials",
    "maps_computed",
    "anomalous_peaks_computed",
    "u11_symmetry_expansion_complete",
    "all_5a_symmetry_images_supplied_verified",
    "symmetry_expansion_completeness_verified",
    "symmetry_expansion_applied",
    "pose_rmsd_computed",
    "ligand_fit_performed",
    "exact_source_decimal_geometry_predicate",
    "default_scientific_tolerance_selected",
    "special_position_merging_applied",
    "appended_to_parent_inventory",
)


def _assert_no_forged_population_or_registry_node(
    node: Any,
    *,
    context: str,
    depth: int,
    active_ids: set[int],
    enforce_supplied_images_frame_gap: bool,
) -> None:
    if depth > _MAX_GUARD_NESTING_DEPTH:
        raise ValueError(
            f"{context} exceeds maximum supported nesting depth "
            f"({_MAX_GUARD_NESTING_DEPTH})."
        )
    if node is None or isinstance(node, (str, bytes, bytearray)):
        return
    if isinstance(node, bool):
        return
    if isinstance(node, int):
        return
    if isinstance(node, float):
        if not math.isfinite(node):
            raise ValueError(f"{context} contains non-finite float {node!r}.")
        return

    node_id = id(node)
    if node_id in active_ids:
        raise ValueError(f"{context} contains a cyclic container reference.")

    if isinstance(node, Mapping):
        active_ids.add(node_id)
        try:
            for false_key in _FORBIDDEN_POPULATION_AND_REGISTRY_TRUE_KEYS:
                if false_key in node:
                    val = node[false_key]
                    if not isinstance(val, bool) or val is not False:
                        raise ValueError(
                            f"{context} cannot assert {false_key}={val!r}; "
                            f"must be False."
                        )
            if enforce_supplied_images_frame_gap:
                for gap_false_key in (
                    "receptor_frame_10a_symmetry_coverage_complete",
                    "all_receptor_frames_usable",
                    "frame_usable",
                ):
                    if gap_false_key in node:
                        g_val = node[gap_false_key]
                        if not isinstance(g_val, bool) or g_val is not False:
                            raise ValueError(
                                f"{context} cannot assert {gap_false_key}={g_val!r} "
                                f"under supplied 5.0 A symmetry images; must be False."
                            )
            if "metadata_archive_verification_status" in node:
                m_status = node["metadata_archive_verification_status"]
                if (
                    not isinstance(m_status, str)
                    or m_status != METADATA_ARCHIVE_VERIFICATION_STATUS_UNASSESSED
                ):
                    raise ValueError(
                        f"{context} cannot set metadata_archive_verification_status="
                        f"{m_status!r}; must be "
                        f"{METADATA_ARCHIVE_VERIFICATION_STATUS_UNASSESSED!r}."
                    )
            if "classification_authority_scope" in node:
                c_scope = node["classification_authority_scope"]
                if (
                    not isinstance(c_scope, str)
                    or c_scope != CLASSIFICATION_AUTHORITY_SCOPE_RETAINED_EVIDENCE
                ):
                    raise ValueError(
                        f"{context} cannot set classification_authority_scope="
                        f"{c_scope!r}; must be "
                        f"{CLASSIFICATION_AUTHORITY_SCOPE_RETAINED_EVIDENCE!r}."
                    )
            for comp_status_key in (
                "symmetry_expansion_completeness_status",
                "expansion_completeness_status",
            ):
                if comp_status_key in node:
                    s_status = node[comp_status_key]
                    if not isinstance(s_status, str) or s_status not in (
                        SYMMETRY_EXPANSION_COMPLETENESS_STATUS_UNASSESSED,
                        SUPPLIED_IMAGES_EXPANSION_COMPLETENESS_STATUS_UNASSESSED,
                    ):
                        raise ValueError(
                            f"{context} cannot set {comp_status_key}="
                            f"{s_status!r}; expansion completeness remains "
                            f"unassessed."
                        )
            for k, v in node.items():
                child_ctx = (
                    f"{context}.{k}" if isinstance(k, str) else f"{context}[{k!r}]"
                )
                _assert_no_forged_population_or_registry_node(
                    v,
                    context=child_ctx,
                    depth=depth + 1,
                    active_ids=active_ids,
                    enforce_supplied_images_frame_gap=enforce_supplied_images_frame_gap,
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
                _assert_no_forged_population_or_registry_node(
                    item,
                    context=f"{context}[{idx}]",
                    depth=depth + 1,
                    active_ids=active_ids,
                    enforce_supplied_images_frame_gap=enforce_supplied_images_frame_gap,
                )
        finally:
            active_ids.remove(node_id)
        return

    if isinstance(node, (set, frozenset)):
        active_ids.add(node_id)
        try:
            for idx, item in enumerate(node):
                _assert_no_forged_population_or_registry_node(
                    item,
                    context=f"{context}[{idx}]",
                    depth=depth + 1,
                    active_ids=active_ids,
                    enforce_supplied_images_frame_gap=enforce_supplied_images_frame_gap,
                )
        finally:
            active_ids.remove(node_id)
        return


def _assert_no_forged_population_or_registry_claims(
    mapping: Mapping[str, Any],
    *,
    context: str,
    enforce_supplied_images_frame_gap: bool,
) -> None:
    assert_no_forged_status_claims(mapping, context=context)
    _assert_no_forged_population_or_registry_node(
        mapping,
        context=context,
        depth=0,
        active_ids=set(),
        enforce_supplied_images_frame_gap=enforce_supplied_images_frame_gap,
    )


def _parse_population_or_registry_receipt_or_mapping(
    document: Any,
    *,
    field_name: str,
    enforce_supplied_images_frame_gap: bool,
) -> tuple[dict[str, Any], str]:
    """Parse raw UTF-8 JSON bytes or a strict Mapping for population geometry or registry receipts."""
    if isinstance(document, bytes):
        raw_sha = sha256_bytes(document, field_name=field_name)
        parsed = parse_strict_json_bytes(document, field_name=field_name)
        _assert_no_forged_population_or_registry_claims(
            parsed,
            context=field_name,
            enforce_supplied_images_frame_gap=enforce_supplied_images_frame_gap,
        )
        return (parsed, raw_sha)
    if isinstance(document, Mapping):
        _assert_no_forged_population_or_registry_claims(
            document,
            context=field_name,
            enforce_supplied_images_frame_gap=enforce_supplied_images_frame_gap,
        )
        copied = copy.deepcopy(dict(document))
        doc_sha = canonical_json_sha256(copied)
        return (copied, doc_sha)
    raise ValueError(
        f"{field_name} must be raw UTF-8 JSON bytes or a mapping, got "
        f"{type(document).__name__}."
    )


def _build_fixed_asu_anchor_descriptor(
    anchor_atom_key: AtomIdentityKey,
) -> dict[str, Any]:
    """Return a structured fixed ASU anchor descriptor keeping anchor identity distinct from image members."""
    return {
        "anchor_coordinate_source": POPULATION_COORDINATE_SOURCE_ASU_PARENT,
        "anchor_is_symmetry_image": False,
        "anchor_parent_atom_identity_key": list(anchor_atom_key),
        "anchor_parent_residue_identity_key": list(anchor_atom_key[:5]),
        "anchor_image_identity_key": None,
        "anchor_canonical_image_key": None,
    }


def _summarize_population_member_atoms(
    member_atoms: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """Summarize combined ASU + supplied-image member atoms and transform-qualified residues."""
    member_pop_keys: list[list[Any]] = []
    parent_atom_keys: list[list[Any]] = []
    supplied_image_keys: list[list[Any]] = []
    asu_atom_count = 0
    image_atom_count = 0

    pop_res_tuples: set[tuple[str, ResidueIdentityKey, str, tuple[int, int, int]]] = set()
    parent_res_tuples: set[ResidueIdentityKey] = set()
    asu_res_tuples: set[ResidueIdentityKey] = set()
    image_res_tuples: set[tuple[str, ResidueIdentityKey, str, tuple[int, int, int]]] = set()

    for m in member_atoms:
        member_pop_keys.append(copy.deepcopy(m["population_member_key"]))
        p_ak = list(m["parent_atom_identity_key"])
        parent_atom_keys.append(p_ak)
        p_rk: ResidueIdentityKey = tuple(m["parent_residue_identity_key"])
        parent_res_tuples.add(p_rk)
        pop_rk_list = m["population_residue_key"]
        pop_rk_tuple = (
            str(pop_rk_list[0]),
            tuple(pop_rk_list[1]),
            str(pop_rk_list[2]),
            (
                int(pop_rk_list[3][0]),
                int(pop_rk_list[3][1]),
                int(pop_rk_list[3][2]),
            ),
        )
        pop_res_tuples.add(pop_rk_tuple)
        if m["is_symmetry_image"]:
            image_atom_count += 1
            supplied_image_keys.append(copy.deepcopy(m["canonical_image_key"]))
            image_res_tuples.add(pop_rk_tuple)
        else:
            asu_atom_count += 1
            asu_res_tuples.add(p_rk)

    sorted_pop_res = sorted(pop_res_tuples)
    member_residue_keys = [
        [ctx_sha, list(rk), sym_op, list(lat_t)]
        for ctx_sha, rk, sym_op, lat_t in sorted_pop_res
    ]
    member_residues = [
        {
            "symmetry_context_contract_sha256": ctx_sha,
            "parent_residue_identity_key": list(rk),
            "symmetry_operation": sym_op,
            "lattice_translation": list(lat_t),
            "coordinate_source": (
                POPULATION_COORDINATE_SOURCE_ASU_PARENT
                if (sym_op == "x,y,z" and lat_t == (0, 0, 0))
                else POPULATION_COORDINATE_SOURCE_SUPPLIED_IMAGE
            ),
            "is_symmetry_image": not (sym_op == "x,y,z" and lat_t == (0, 0, 0)),
        }
        for ctx_sha, rk, sym_op, lat_t in sorted_pop_res
    ]
    sorted_parent_res_keys = [list(rk) for rk in sorted(parent_res_tuples)]
    sorted_image_res_keys = [
        [ctx_sha, list(rk), sym_op, list(lat_t)]
        for ctx_sha, rk, sym_op, lat_t in sorted(image_res_tuples)
    ]

    return {
        "member_atom_count": len(member_atoms),
        "asu_member_atom_count": asu_atom_count,
        "supplied_image_member_atom_count": image_atom_count,
        "member_atom_keys": member_pop_keys,
        "parent_member_atom_keys": parent_atom_keys,
        "supplied_image_member_keys": supplied_image_keys,
        "member_residue_count": len(member_residue_keys),
        "asu_member_residue_count": len(asu_res_tuples),
        "supplied_image_member_residue_count": len(sorted_image_res_keys),
        "member_residue_keys": member_residue_keys,
        "supplied_image_member_residue_keys": sorted_image_res_keys,
        "member_residues": member_residues,
        "distinct_parent_residue_count": len(sorted_parent_res_keys),
        "distinct_parent_residue_keys": sorted_parent_res_keys,
    }


def _build_population_b_shell_payload(
    *,
    owner_key_field: str,
    owner_key_value: list[Any],
    anchor_atom_keys: list[list[Any]],
    cutoff_a: float,
    canonical_op: str,
    declared_op: str,
    solvent_policy: str,
    altloc_policy: str,
    member_atoms: list[dict[str, Any]],
    excluded_atoms: list[dict[str, Any]],
) -> dict[str, Any]:
    """Build a 4.0 A or 5.0 A local B-factor shell payload over the combined ASU + supplied-image population."""
    summary = _summarize_population_member_atoms(member_atoms)
    occ_denom = ieee754_binary64(
        math.fsum(a["occupancy"] for a in member_atoms),
        field_name="occupancy_denominator",
    )
    occ_b_num = ieee754_binary64(
        math.fsum(a["occupancy_weighted_b_term"] for a in member_atoms),
        field_name="occupancy_weighted_b_numerator",
    )
    shell_empty = len(member_atoms) == 0
    zero_occ_denom = occ_denom == 0.0
    if shell_empty:
        b_shell_status = B_SHELL_STATUS_EMPTY
        mean_b_iso: float | None = None
    elif zero_occ_denom:
        b_shell_status = B_SHELL_STATUS_ZERO_DENOMINATOR
        mean_b_iso = None
    else:
        b_shell_status = B_SHELL_STATUS_POPULATED
        mean_b_iso = ieee754_binary64(
            occ_b_num / occ_denom,
            field_name="occupancy_weighted_mean_b_iso",
        )

    return {
        owner_key_field: owner_key_value,
        "cutoff_a": cutoff_a,
        "distance_boundary_operator": canonical_op,
        "declared_distance_boundary_operator": declared_op,
        "distance_membership_arithmetic_model": (
            DISTANCE_MEMBERSHIP_ARITHMETIC_MODEL
        ),
        "exact_source_decimal_geometry_predicate": False,
        "solvent_and_other_hetatm_eligibility_policy": solvent_policy,
        "altloc_conformer_selection_policy": altloc_policy,
        "membership_coordinate_scope": (
            LOCAL_GEOMETRY_COORDINATE_SCOPE_ASU_PLUS_SUPPLIED_IMAGES
        ),
        "anchor_atom_keys": copy.deepcopy(anchor_atom_keys),
        **summary,
        "member_atoms": member_atoms,
        "occupancy_denominator": occ_denom,
        "occupancy_weighted_b_numerator": occ_b_num,
        "occupancy_weighted_mean_b_iso": mean_b_iso,
        "shell_empty": shell_empty,
        "zero_occupancy_denominator": zero_occ_denom,
        "shell_status": b_shell_status,
        "excluded_atoms": excluded_atoms,
    }


def derive_active_site_supplied_image_population_geometry(
    *,
    parent_model_bytes: bytes,
    annotation_document: Mapping[str, Any] | bytes,
    selection_document: Mapping[str, Any] | bytes,
    target_metadata_document: Mapping[str, Any] | bytes,
    symmetry_context_document: Mapping[str, Any] | bytes,
    supplied_images_document: Mapping[str, Any] | bytes,
    inventory_record: Mapping[str, Any] | None = None,
    classification_record: Mapping[str, Any] | None = None,
    selection_contract_record: Mapping[str, Any] | None = None,
    target_metadata_contract_record: Mapping[str, Any] | None = None,
    symmetry_context_record: Mapping[str, Any] | None = None,
    supplied_images_record: Mapping[str, Any] | None = None,
    require_usable_frames: bool = False,
    expected_parent_model_sha256: str | None = None,
    expected_inventory_sha256: str | None = None,
    expected_annotation_document_sha256: str | None = None,
    expected_classification_contract_sha256: str | None = None,
    expected_selection_document_sha256: str | None = None,
    expected_selection_contract_sha256: str | None = None,
    expected_target_metadata_sha256: str | None = None,
    expected_target_metadata_contract_sha256: str | None = None,
    expected_symmetry_context_sha256: str | None = None,
    expected_symmetry_context_contract_sha256: str | None = None,
    expected_supplied_images_document_sha256: str | None = None,
    expected_supplied_images_contract_sha256: str | None = None,
    expected_u07_conformer_projection_sha256: str | None = None,
    expected_local_geometry_contract_sha256: str | None = None,
    expected_target_id: str | None = None,
    expected_parent_dataset_id: str | None = None,
    expected_parent_mtz_sha256: str | None = None,
) -> dict[str, Any]:
    """Derive bounded Stage 3 active-site population geometry over fixed ASU anchors and verified supplied symmetry images.

    Enforces full source replay of ``parent_model_bytes``, ``annotation_document``,
    ``selection_document``, ``target_metadata_document``, ``symmetry_context_document``,
    and ``supplied_images_document``. Keeps ASU anchors fixed, preserves parent atom and
    image identities separately, groups image residues by parent residue and transform,
    never mutates or appends to the 7-key parent inventory, and records explicit per-site
    and per-frame coverage gaps because supplied 5.0 A images do not establish complete
    whole-residue centroid or 10.0 A receptor frame symmetry coverage.
    """
    if not isinstance(parent_model_bytes, bytes):
        raise ValueError(
            "derive_active_site_supplied_image_population_geometry requires raw "
            "parent_model_bytes (bytes); receipt-only or source-attested inputs "
            "are not accepted."
        )
    if annotation_document is None:
        raise ValueError(
            "derive_active_site_supplied_image_population_geometry requires "
            "annotation_document source replay."
        )
    if selection_document is None:
        raise ValueError(
            "derive_active_site_supplied_image_population_geometry requires "
            "selection_document source replay."
        )
    if target_metadata_document is None:
        raise ValueError(
            "derive_active_site_supplied_image_population_geometry requires "
            "target_metadata_document source replay."
        )
    if symmetry_context_document is None:
        raise ValueError(
            "derive_active_site_supplied_image_population_geometry requires "
            "symmetry_context_document source replay."
        )
    if supplied_images_document is None:
        raise ValueError(
            "derive_active_site_supplied_image_population_geometry requires "
            "supplied_images_document source replay."
        )
    if not isinstance(require_usable_frames, bool):
        raise ValueError("require_usable_frames must be a boolean.")

    # 1. Replay parent inventory, classification, metadata, selection (with metadata dataset/MTZ binding),
    #    symmetry context, and supplied symmetry images from actual source inputs.
    verified_inv = derive_parent_atom_inventory_from_pdb_bytes(
        parent_model_bytes,
        expected_parent_model_sha256=expected_parent_model_sha256,
    )
    _verify_required_expected_sha256(
        verified_inv["inventory_sha256"],
        expected_inventory_sha256,
        field_name="expected_inventory_sha256",
    )
    if inventory_record is not None:
        _verify_inventory_record_integrity(
            inventory_record,
            parent_model_bytes=parent_model_bytes,
            expected_inventory=verified_inv,
        )
    parent_inv_atoms_snapshot = copy.deepcopy(verified_inv["atoms"])
    parent_inv_sha_snapshot = verified_inv["inventory_sha256"]

    derived_cls = classify_parent_atom_inventory(
        verified_inv,
        annotation_document,
        parent_model_bytes=parent_model_bytes,
        require_parent_bytes_verified=True,
        expected_annotation_document_sha256=expected_annotation_document_sha256,
        expected_classification_contract_sha256=expected_classification_contract_sha256,
        expected_target_id=expected_target_id,
        expected_parent_model_sha256=expected_parent_model_sha256,
        expected_inventory_sha256=expected_inventory_sha256,
    )
    if classification_record is not None:
        checked_cls = _verify_classification_record_integrity(
            classification_record, verified_inventory=verified_inv
        )
        if (
            checked_cls != derived_cls
            or not _strict_receipt_values_equal(
                dict(classification_record), derived_cls
            )
            or canonical_json_bytes(classification_record)
            != canonical_json_bytes(derived_cls)
        ):
            raise ValueError(
                "Supplied classification_record disagrees with recomputed "
                "annotation_document classification at population geometry boundary."
            )

    prelim_meta = validate_active_site_target_metadata_contract(
        target_metadata_document,
        inventory_record=verified_inv,
        expected_target_metadata_sha256=expected_target_metadata_sha256,
        expected_target_metadata_contract_sha256=expected_target_metadata_contract_sha256,
        expected_target_id=expected_target_id,
        expected_parent_model_sha256=expected_parent_model_sha256,
        expected_inventory_sha256=expected_inventory_sha256,
        expected_parent_dataset_id=expected_parent_dataset_id,
        expected_parent_mtz_sha256=expected_parent_mtz_sha256,
    )
    derived_sel = validate_active_site_selection_contract(
        selection_document,
        inventory_record=verified_inv,
        classification_record=derived_cls,
        annotation_document=annotation_document,
        parent_model_bytes=parent_model_bytes,
        require_parent_bytes_verified=True,
        require_resolved=True,
        expected_selection_document_sha256=expected_selection_document_sha256,
        expected_selection_contract_sha256=expected_selection_contract_sha256,
        expected_classification_contract_sha256=expected_classification_contract_sha256,
        expected_annotation_document_sha256=expected_annotation_document_sha256,
        expected_target_id=prelim_meta["target_id"],
        expected_parent_model_sha256=expected_parent_model_sha256,
        expected_inventory_sha256=expected_inventory_sha256,
        expected_parent_dataset_id=prelim_meta["parent_dataset_id"],
        expected_parent_mtz_sha256=prelim_meta["parent_mtz_sha256"],
    )
    if selection_contract_record is not None:
        _verify_selection_contract_record_integrity(
            selection_contract_record,
            expected_selection_contract=derived_sel,
        )

    derived_meta = validate_active_site_target_metadata_contract(
        target_metadata_document,
        inventory_record=verified_inv,
        selection_contract_record=derived_sel,
        expected_target_metadata_sha256=expected_target_metadata_sha256,
        expected_target_metadata_contract_sha256=expected_target_metadata_contract_sha256,
        expected_target_id=derived_sel["target_id"],
        expected_parent_model_sha256=expected_parent_model_sha256,
        expected_inventory_sha256=expected_inventory_sha256,
        expected_parent_dataset_id=derived_sel["parent_dataset_id"],
        expected_parent_mtz_sha256=derived_sel["parent_mtz_sha256"],
    )
    if target_metadata_contract_record is not None:
        _verify_target_metadata_contract_record_integrity(
            target_metadata_contract_record,
            expected_target_metadata_contract=derived_meta,
        )

    conventions = derived_sel["conventions"]
    sym_policy = conventions["symmetry_mate_inclusion_policy"][
        "selected_policy"
    ]
    if sym_policy != "include_symexp_within_5.0A":
        raise ValueError(
            f"derive_active_site_supplied_image_population_geometry requires "
            f"conventions.symmetry_mate_inclusion_policy.selected_policy == "
            f"'include_symexp_within_5.0A', got {sym_policy!r} "
            f"(use derive_active_site_local_geometry for 'asu_only')."
        )

    verified_sym = validate_active_site_symmetry_context_contract(
        symmetry_context_document,
        parent_model_bytes=parent_model_bytes,
        annotation_document=annotation_document,
        selection_document=selection_document,
        target_metadata_document=target_metadata_document,
        inventory_record=inventory_record,
        classification_record=classification_record,
        selection_contract_record=selection_contract_record,
        target_metadata_contract_record=target_metadata_contract_record,
        expected_parent_model_sha256=expected_parent_model_sha256,
        expected_inventory_sha256=expected_inventory_sha256,
        expected_annotation_document_sha256=expected_annotation_document_sha256,
        expected_classification_contract_sha256=expected_classification_contract_sha256,
        expected_selection_document_sha256=expected_selection_document_sha256,
        expected_selection_contract_sha256=expected_selection_contract_sha256,
        expected_target_metadata_sha256=expected_target_metadata_sha256,
        expected_target_metadata_contract_sha256=expected_target_metadata_contract_sha256,
        expected_symmetry_context_sha256=expected_symmetry_context_sha256,
        expected_symmetry_context_contract_sha256=expected_symmetry_context_contract_sha256,
        expected_target_id=derived_sel["target_id"],
        expected_parent_dataset_id=derived_meta["parent_dataset_id"],
        expected_parent_mtz_sha256=derived_meta["parent_mtz_sha256"],
    )
    if symmetry_context_record is not None:
        checked_sym = verify_active_site_symmetry_context_record(
            symmetry_context_record,
            parent_model_bytes=parent_model_bytes,
            annotation_document=annotation_document,
            selection_document=selection_document,
            target_metadata_document=target_metadata_document,
            symmetry_context_document=symmetry_context_document,
            inventory_record=inventory_record,
            classification_record=classification_record,
            selection_contract_record=selection_contract_record,
            target_metadata_contract_record=target_metadata_contract_record,
            expected_symmetry_context_sha256=expected_symmetry_context_sha256,
            expected_symmetry_context_contract_sha256=expected_symmetry_context_contract_sha256,
        )
        if (
            checked_sym != verified_sym
            or not _strict_symmetry_receipt_values_equal(
                dict(symmetry_context_record), verified_sym
            )
            or canonical_json_bytes(symmetry_context_record)
            != canonical_json_bytes(verified_sym)
        ):
            raise ValueError(
                "Supplied symmetry_context_record disagrees with recomputed "
                "symmetry context at population geometry boundary."
            )

    verified_sup = validate_active_site_supplied_symmetry_images_contract(
        supplied_images_document,
        parent_model_bytes=parent_model_bytes,
        annotation_document=annotation_document,
        selection_document=selection_document,
        target_metadata_document=target_metadata_document,
        symmetry_context_document=symmetry_context_document,
        inventory_record=inventory_record,
        classification_record=classification_record,
        selection_contract_record=selection_contract_record,
        target_metadata_contract_record=target_metadata_contract_record,
        symmetry_context_record=symmetry_context_record,
        expected_parent_model_sha256=expected_parent_model_sha256,
        expected_inventory_sha256=expected_inventory_sha256,
        expected_annotation_document_sha256=expected_annotation_document_sha256,
        expected_classification_contract_sha256=expected_classification_contract_sha256,
        expected_selection_document_sha256=expected_selection_document_sha256,
        expected_selection_contract_sha256=expected_selection_contract_sha256,
        expected_target_metadata_sha256=expected_target_metadata_sha256,
        expected_target_metadata_contract_sha256=expected_target_metadata_contract_sha256,
        expected_symmetry_context_sha256=expected_symmetry_context_sha256,
        expected_symmetry_context_contract_sha256=expected_symmetry_context_contract_sha256,
        expected_supplied_images_document_sha256=expected_supplied_images_document_sha256,
        expected_supplied_images_contract_sha256=expected_supplied_images_contract_sha256,
        expected_target_id=derived_sel["target_id"],
        expected_parent_dataset_id=derived_meta["parent_dataset_id"],
        expected_parent_mtz_sha256=derived_meta["parent_mtz_sha256"],
    )
    if supplied_images_record is not None:
        checked_sup = verify_active_site_supplied_symmetry_images_record(
            supplied_images_record,
            parent_model_bytes=parent_model_bytes,
            annotation_document=annotation_document,
            selection_document=selection_document,
            target_metadata_document=target_metadata_document,
            symmetry_context_document=symmetry_context_document,
            supplied_images_document=supplied_images_document,
            inventory_record=inventory_record,
            classification_record=classification_record,
            selection_contract_record=selection_contract_record,
            target_metadata_contract_record=target_metadata_contract_record,
            symmetry_context_record=symmetry_context_record,
            expected_symmetry_context_sha256=expected_symmetry_context_sha256,
            expected_symmetry_context_contract_sha256=expected_symmetry_context_contract_sha256,
            expected_supplied_images_document_sha256=expected_supplied_images_document_sha256,
            expected_supplied_images_contract_sha256=expected_supplied_images_contract_sha256,
        )
        if (
            checked_sup != verified_sup
            or not _strict_symmetry_receipt_values_equal(
                dict(supplied_images_record), verified_sup
            )
            or canonical_json_bytes(supplied_images_record)
            != canonical_json_bytes(verified_sup)
        ):
            raise ValueError(
                "Supplied supplied_images_record disagrees with recomputed "
                "supplied symmetry images at population geometry boundary."
            )

    sym_contract_sha = str(verified_sym["symmetry_context_contract_sha256"])

    # Reject identity-transform supplied images and unsupported same-parent
    # coordinate collisions (an image coinciding with its own ASU parent, or two
    # supplied images of the same parent coinciding at the same physical
    # represented position despite different operation keys) before any 5.0 A
    # population, coordination, ligand geometry, or B-shell work.
    for img_entry in verified_sup["supplied_images"]:
        if bool(img_entry.get("is_asu_identity_transform", False)):
            raise ValueError(
                f"Supplied image {img_entry['canonical_image_key']} uses the ASU "
                f"identity transform ('x,y,z', [0, 0, 0]), which collides with "
                f"the base ASU parent atom {img_entry['parent_atom_identity_key']} "
                f"already present in the active-site population."
            )

    seen_image_by_parent_cart: dict[
        tuple[AtomIdentityKey, tuple[float, float, float]], dict[str, Any]
    ] = {}
    seen_image_by_parent_frac: dict[
        tuple[AtomIdentityKey, tuple[float, float, float]], dict[str, Any]
    ] = {}
    for img_entry in verified_sup["supplied_images"]:
        parent_key_col: AtomIdentityKey = tuple(
            img_entry["parent_atom_identity_key"]
        )
        img_cart = (
            float(img_entry["x"]),
            float(img_entry["y"]),
            float(img_entry["z"]),
        )
        parent_cart_raw = img_entry["parent_cartesian_coordinates"]
        parent_cart = (
            float(parent_cart_raw[0]),
            float(parent_cart_raw[1]),
            float(parent_cart_raw[2]),
        )
        img_frac_raw = img_entry["translated_fractional_coordinates"]
        img_frac = (
            float(img_frac_raw[0]),
            float(img_frac_raw[1]),
            float(img_frac_raw[2]),
        )
        parent_frac_raw = img_entry["parent_fractional_coordinates"]
        parent_frac = (
            float(parent_frac_raw[0]),
            float(parent_frac_raw[1]),
            float(parent_frac_raw[2]),
        )
        if img_cart == parent_cart or img_frac == parent_frac:
            raise ValueError(
                f"Unsupported same-parent coordinate collision at population "
                f"geometry boundary: supplied image "
                f"{img_entry['canonical_image_key']} coincides with its own ASU "
                f"parent atom {img_entry['parent_atom_identity_key']} at "
                f"derived Cartesian coordinates {list(img_cart)} "
                f"(parent_cartesian_coordinates={list(parent_cart)}, "
                f"translated_fractional_coordinates={list(img_frac)}, "
                f"parent_fractional_coordinates={list(parent_frac)}); "
                f"colliding special-position / fixed-point copies cannot be "
                f"admitted as distinct active-site population members "
                f"(special_position_merging_applied=False)."
            )
        prior_img = seen_image_by_parent_cart.get(
            (parent_key_col, img_cart)
        ) or seen_image_by_parent_frac.get((parent_key_col, img_frac))
        if prior_img is not None:
            raise ValueError(
                f"Unsupported same-parent supplied-image coordinate collision "
                f"at population geometry boundary: supplied image "
                f"{img_entry['canonical_image_key']} coincides with supplied "
                f"image {prior_img['canonical_image_key']} of the same ASU "
                f"parent atom {img_entry['parent_atom_identity_key']} at "
                f"derived Cartesian coordinates {list(img_cart)} "
                f"(translated_fractional_coordinates={list(img_frac)}); "
                f"colliding same-parent images cannot be admitted as distinct "
                f"active-site population members "
                f"(special_position_merging_applied=False)."
            )
        seen_image_by_parent_cart[(parent_key_col, img_cart)] = img_entry
        seen_image_by_parent_frac[(parent_key_col, img_frac)] = img_entry

    centroid_policy = conventions["ligand_centroid_convention"][
        "selected_policy"
    ]
    receptor_dist_mode = conventions["receptor_residue_distance_mode"][
        "selected_policy"
    ]
    declared_op = conventions["distance_boundary_operator"]["selected_policy"]
    canonical_op = _normalize_distance_boundary_operator(declared_op)
    solvent_policy = conventions[
        "solvent_and_other_hetatm_eligibility_policy"
    ]["selected_policy"]
    altloc_policy = conventions["altloc_conformer_selection_policy"][
        "selected_policy"
    ]

    atoms_by_key, residues_by_key, _ = _index_verified_inventory(verified_inv)
    sorted_atom_keys = sorted(atoms_by_key.keys())
    sorted_atoms = [atoms_by_key[k] for k in sorted_atom_keys]

    u07_state = _derive_u07_conformer_projection(sorted_atoms)
    full_inventory_atom_keys = u07_state["full_inventory_atom_keys"]
    full_inventory_heavy_atom_keys = u07_state["full_inventory_heavy_atom_keys"]
    excluded_hydrogen_atom_keys = u07_state["excluded_hydrogen_atom_keys"]
    u07_primary_set = u07_state["resolved_primary_set"]
    u07_resolved_primary_keys = u07_state["resolved_primary_keys"]
    u07_secondary_keys = u07_state["secondary_keys"]
    u07_disordered_decisions = u07_state["disordered_decisions"]
    u07_unresolved_tie_groups = u07_state["unresolved_tie_groups"]
    u07_unresolved_tie_atom_keys = u07_state["unresolved_tie_atom_keys"]
    u07_unresolved_pos6_set = u07_state["unresolved_pos6_set"]
    u07_projection_complete = u07_state["u07_projection_complete"]
    u07_projection_status = u07_state["u07_projection_status"]
    u07_primary_conformer_atom_keys = u07_state[
        "u07_primary_conformer_atom_keys"
    ]
    u07_primary_conformer_atom_count = u07_state[
        "u07_primary_conformer_atom_count"
    ]
    excluded_h_disordered_decisions = u07_state[
        "excluded_h_disordered_decisions"
    ]
    excluded_h_unresolved_tie_groups = u07_state[
        "excluded_h_unresolved_tie_groups"
    ]
    excluded_h_unresolved_tie_atom_keys = u07_state[
        "excluded_h_unresolved_tie_atom_keys"
    ]

    if altloc_policy == "u07_occ_max_tie_a_primary_only":
        if not u07_projection_complete:
            raise ValueError(
                f"Cannot derive active-site supplied-image population geometry under "
                f"altloc_conformer_selection_policy='u07_occ_max_tie_a_primary_only': "
                f"U07 non-H primary conformer projection has {len(u07_unresolved_tie_groups)} "
                f"unresolved maximum-occupancy tie group(s) without an 'A' conformer winner "
                f"({u07_unresolved_tie_groups})."
            )
        assert u07_primary_conformer_atom_keys is not None
        active_conformer_atom_keys = list(u07_primary_conformer_atom_keys)
        active_atom_inventory_scope = (
            "u07_occ_max_tie_a_primary_conformer_projection"
        )
    else:
        active_conformer_atom_keys = list(full_inventory_heavy_atom_keys)
        active_atom_inventory_scope = "full_verified_inventory_all_altlocs"

    u07_audit_gaps: list[dict[str, Any]] = []
    for ug in u07_unresolved_tie_groups:
        u07_audit_gaps.append(
            {
                "gap_type": "unresolved_u07_primary_conformer_tie",
                "population_scope": "non_hydrogen_heavy_atoms",
                "atom_identity_without_altloc": copy.deepcopy(
                    ug["atom_identity_without_altloc"]
                ),
                "residue_identity_key": copy.deepcopy(
                    ug["residue_identity_key"]
                ),
                "selected_occupancy": ug["selected_occupancy"],
                "tied_max_occupancy_altlocs": copy.deepcopy(
                    ug["tied_max_occupancy_altlocs"]
                ),
                "tied_max_occupancy_atom_keys": copy.deepcopy(
                    ug["tied_max_occupancy_atom_keys"]
                ),
                "selection_reason": ug["selection_reason"],
                "active_geometry_impact": (
                    "scoped_audit_gap_only_under_retain_all_altlocs_policy"
                ),
            }
        )
    for hug in excluded_h_unresolved_tie_groups:
        u07_audit_gaps.append(
            {
                "gap_type": "unresolved_excluded_hydrogen_conformer_tie",
                "population_scope": "excluded_hydrogen_or_deuterium",
                "atom_identity_without_altloc": copy.deepcopy(
                    hug["atom_identity_without_altloc"]
                ),
                "residue_identity_key": copy.deepcopy(
                    hug["residue_identity_key"]
                ),
                "selected_occupancy": hug["selected_occupancy"],
                "tied_max_occupancy_altlocs": copy.deepcopy(
                    hug["tied_max_occupancy_altlocs"]
                ),
                "tied_max_occupancy_atom_keys": copy.deepcopy(
                    hug["tied_max_occupancy_atom_keys"]
                ),
                "selection_reason": hug["selection_reason"],
                "active_geometry_impact": (
                    "excluded_from_non_hydrogen_u07_and_geometry_populations"
                ),
            }
        )

    polymer_res_set: set[ResidueIdentityKey] = {
        tuple(rk) for rk in derived_cls["polymer_residue_keys"]
    }
    selected_ligand_res_set: set[ResidueIdentityKey] = {
        tuple(r["residue_identity_key"])
        for r in derived_cls["selected_ligand_residues"]
    }
    flexible_tail_set: set[ResidueIdentityKey] = {
        tuple(rk) for rk in derived_sel["flexible_terminal_tail_residues"]
    }

    # Build expected parent heavy-atom and backbone-atom sets per ASU residue under active altloc policy.
    expected_parent_heavy_by_res: dict[
        ResidueIdentityKey, set[AtomIdentityKey]
    ] = {}
    expected_parent_backbone_by_res: dict[
        ResidueIdentityKey, set[AtomIdentityKey]
    ] = {}
    for r_key, r_atoms in residues_by_key.items():
        heavy_set: set[AtomIdentityKey] = set()
        backbone_set: set[AtomIdentityKey] = set()
        for a in r_atoms:
            a_key = _atom_key_tuple(a)
            if a["is_hydrogen"]:
                continue
            if (
                altloc_policy == "u07_occ_max_tie_a_primary_only"
                and a_key not in u07_primary_set
            ):
                continue
            heavy_set.add(a_key)
            if a["atom_name"] in RECEPTOR_KABSCH_BACKBONE_ATOM_NAMES:
                backbone_set.add(a_key)
        expected_parent_heavy_by_res[r_key] = heavy_set
        expected_parent_backbone_by_res[r_key] = backbone_set

    # 2. Collect fixed ASU active-site anchor atoms (modeled metal anchors + selected ligand heavy anchors)
    #    and evaluate explicit 5.0 A (SYMMETRY_EXPANSION_CUTOFF_A) eligibility under the declared
    #    distance boundary operator BEFORE admitting supplied symmetry images to the selected population.
    fixed_asu_site_anchor_keys_set: set[AtomIdentityKey] = set()
    fixed_asu_site_anchor_atoms: list[Mapping[str, Any]] = []
    for m_site in derived_cls["modeled_metal_sites"]:
        m_ak: AtomIdentityKey = tuple(m_site["atom_identity_key"])
        if m_ak[:6] in u07_unresolved_pos6_set:
            m_u07_ok = False
        else:
            m_u07_ok = bool(m_ak in u07_primary_set)
        if (
            altloc_policy == "u07_occ_max_tie_a_primary_only"
            and not m_u07_ok
        ):
            continue
        if m_ak not in fixed_asu_site_anchor_keys_set:
            fixed_asu_site_anchor_keys_set.add(m_ak)
            fixed_asu_site_anchor_atoms.append(atoms_by_key[m_ak])

    for lig_entry in derived_cls["selected_ligand_residues"]:
        lig_rk: ResidueIdentityKey = tuple(
            lig_entry["residue_identity_key"]
        )
        for la in residues_by_key[lig_rk]:
            la_key = _atom_key_tuple(la)
            if la["is_hydrogen"]:
                continue
            if (
                altloc_policy == "u07_occ_max_tie_a_primary_only"
                and la_key not in u07_primary_set
            ):
                continue
            if la_key not in fixed_asu_site_anchor_keys_set:
                fixed_asu_site_anchor_keys_set.add(la_key)
                fixed_asu_site_anchor_atoms.append(la)

    fixed_asu_site_anchor_atoms.sort(key=lambda a: _atom_key_tuple(a))

    population_candidates: list[dict[str, Any]] = []
    for asu_atom in sorted_atoms:
        c_key = _atom_key_tuple(asu_atom)
        c_res_key: ResidueIdentityKey = c_key[:5]
        pop_member_key = [sym_contract_sha, list(c_key), "x,y,z", [0, 0, 0]]
        pop_res_key = [sym_contract_sha, list(c_res_key), "x,y,z", [0, 0, 0]]
        population_candidates.append(
            {
                "coordinate_source": POPULATION_COORDINATE_SOURCE_ASU_PARENT,
                "is_symmetry_image": False,
                "admitted_to_5a_population": True,
                "parent_atom_key": c_key,
                "parent_res_key": c_res_key,
                "symmetry_operation": "x,y,z",
                "operation_index": 0,
                "lattice_translation": (0, 0, 0),
                "image_identity_key": None,
                "canonical_image_key": None,
                "population_member_key": pop_member_key,
                "population_residue_key": pop_res_key,
                "population_residue_tuple": (
                    sym_contract_sha,
                    c_res_key,
                    "x,y,z",
                    (0, 0, 0),
                ),
                "model_num": int(asu_atom["model_num"]),
                "atom_name": str(asu_atom["atom_name"]),
                "element": str(asu_atom["element"]),
                "is_hydrogen": bool(asu_atom["is_hydrogen"]),
                "is_water": bool(asu_atom["is_water"]),
                "is_metal": bool(asu_atom["is_metal"]),
                "x": float(asu_atom["x"]),
                "y": float(asu_atom["y"]),
                "z": float(asu_atom["z"]),
                "occupancy": float(asu_atom["occupancy"]),
                "b_iso": float(asu_atom["b_iso"]),
            }
        )

    sorted_supplied_images = sorted(
        verified_sup["supplied_images"],
        key=lambda item: (
            tuple(item["parent_atom_identity_key"]),
            int(item["operation_index"]),
            tuple(int(v) for v in item["lattice_translation"]),
        ),
    )
    admitted_supplied_images: list[dict[str, Any]] = []
    excluded_5a_image_candidates: list[dict[str, Any]] = []
    excluded_supplied_images_outside_5a: list[dict[str, Any]] = []
    all_supplied_image_residues_by_tuple: dict[
        tuple[str, ResidueIdentityKey, str, tuple[int, int, int]],
        list[dict[str, Any]],
    ] = {}

    for img in sorted_supplied_images:
        p_key: AtomIdentityKey = tuple(img["parent_atom_identity_key"])
        p_res_key: ResidueIdentityKey = tuple(
            img["parent_residue_identity_key"]
        )
        sym_op_str = str(img["symmetry_operation"])
        op_idx = int(img["operation_index"])
        lat_t = (
            int(img["lattice_translation"][0]),
            int(img["lattice_translation"][1]),
            int(img["lattice_translation"][2]),
        )
        pop_member_key = [
            sym_contract_sha,
            list(p_key),
            sym_op_str,
            list(lat_t),
        ]
        pop_res_key = [
            sym_contract_sha,
            list(p_res_key),
            sym_op_str,
            list(lat_t),
        ]
        r_tup_img = (
            sym_contract_sha,
            p_res_key,
            sym_op_str,
            lat_t,
        )

        min_site_dist_a: float | None = None
        closest_site_anchor_key: AtomIdentityKey | None = None
        for site_anchor in fixed_asu_site_anchor_atoms:
            if int(site_anchor["model_num"]) != int(p_key[0]):
                continue
            sa_key = _atom_key_tuple(site_anchor)
            d_sa = _euclidean_distance_a(
                site_anchor["x"],
                site_anchor["y"],
                site_anchor["z"],
                float(img["x"]),
                float(img["y"]),
                float(img["z"]),
            )
            if min_site_dist_a is None or d_sa < min_site_dist_a:
                min_site_dist_a = d_sa
                closest_site_anchor_key = sa_key

        if min_site_dist_a is None or closest_site_anchor_key is None:
            within_5a = False
            dist_5a_reason: str | None = (
                "excluded_no_eligible_asu_site_anchors"
            )
        else:
            within_5a, dist_5a_reason = _evaluate_distance_cutoff(
                min_site_dist_a, SYMMETRY_EXPANSION_CUTOFF_A, canonical_op
            )

        img_cand: dict[str, Any] = {
            "coordinate_source": (
                POPULATION_COORDINATE_SOURCE_SUPPLIED_IMAGE
            ),
            "is_symmetry_image": True,
            "admitted_to_5a_population": within_5a,
            "population_5a_exclusion_reason": (
                None
                if within_5a
                else POPULATION_IMAGE_EXCLUSION_OUTSIDE_5A_CUTOFF
            ),
            "distance_cutoff_exclusion_reason": dist_5a_reason,
            "min_active_site_distance_a": min_site_dist_a,
            "closest_active_site_anchor_atom_key": (
                list(closest_site_anchor_key)
                if closest_site_anchor_key is not None
                else None
            ),
            "parent_atom_key": p_key,
            "parent_res_key": p_res_key,
            "symmetry_operation": sym_op_str,
            "operation_index": op_idx,
            "lattice_translation": lat_t,
            "image_identity_key": copy.deepcopy(img["image_identity_key"]),
            "canonical_image_key": copy.deepcopy(
                img["canonical_image_key"]
            ),
            "population_member_key": pop_member_key,
            "population_residue_key": pop_res_key,
            "population_residue_tuple": r_tup_img,
            "model_num": int(p_key[0]),
            "atom_name": str(p_key[5]),
            "element": str(img["element"]),
            "is_hydrogen": bool(img["is_hydrogen"]),
            "is_water": bool(img["is_water"]),
            "is_metal": bool(img["is_metal"]),
            "x": float(img["x"]),
            "y": float(img["y"]),
            "z": float(img["z"]),
            "occupancy": float(img["occupancy"]),
            "b_iso": float(img["b_iso"]),
        }
        all_supplied_image_residues_by_tuple.setdefault(
            r_tup_img, []
        ).append(img_cand)

        if within_5a:
            admitted_supplied_images.append(img_cand)
            population_candidates.append(img_cand)
        else:
            assert dist_5a_reason is not None
            excluded_5a_image_candidates.append(img_cand)
            excluded_supplied_images_outside_5a.append(
                {
                    "coordinate_source": (
                        POPULATION_COORDINATE_SOURCE_SUPPLIED_IMAGE
                    ),
                    "is_symmetry_image": True,
                    "atom_identity_key": list(p_key),
                    "parent_atom_identity_key": list(p_key),
                    "residue_identity_key": list(p_res_key),
                    "parent_residue_identity_key": list(p_res_key),
                    "symmetry_operation": sym_op_str,
                    "operation_index": op_idx,
                    "lattice_translation": list(lat_t),
                    "image_identity_key": copy.deepcopy(
                        img["image_identity_key"]
                    ),
                    "canonical_image_key": copy.deepcopy(
                        img["canonical_image_key"]
                    ),
                    "population_member_key": pop_member_key,
                    "population_residue_key": pop_res_key,
                    "element": str(img["element"]),
                    "is_hydrogen": bool(img["is_hydrogen"]),
                    "is_water": bool(img["is_water"]),
                    "coordinates_xyz": [
                        float(img["x"]),
                        float(img["y"]),
                        float(img["z"]),
                    ],
                    "occupancy": float(img["occupancy"]),
                    "b_iso": float(img["b_iso"]),
                    "cutoff_a": SYMMETRY_EXPANSION_CUTOFF_A,
                    "distance_boundary_operator": canonical_op,
                    "declared_distance_boundary_operator": declared_op,
                    "min_active_site_distance_a": min_site_dist_a,
                    "closest_active_site_anchor_atom_key": (
                        list(closest_site_anchor_key)
                        if closest_site_anchor_key is not None
                        else None
                    ),
                    "closest_active_site_anchor": (
                        _build_fixed_asu_anchor_descriptor(
                            closest_site_anchor_key
                        )
                        if closest_site_anchor_key is not None
                        else None
                    ),
                    "distance_cutoff_exclusion_reason": dist_5a_reason,
                    "exclusion_reason": (
                        POPULATION_IMAGE_EXCLUSION_OUTSIDE_5A_CUTOFF
                    ),
                }
            )

    all_candidate_atoms_with_excluded_5a = [
        *population_candidates,
        *excluded_5a_image_candidates,
    ]

    # Index 5.0 A-admitted candidate atoms by transform-qualified residue tuple:
    # (symmetry_context_contract_sha256, parent_residue_identity_key, symmetry_operation, lattice_translation)
    pop_residues_by_tuple: dict[
        tuple[str, ResidueIdentityKey, str, tuple[int, int, int]],
        list[dict[str, Any]],
    ] = {}
    for cand in population_candidates:
        r_tup = cand["population_residue_tuple"]
        pop_residues_by_tuple.setdefault(r_tup, []).append(cand)

    # Audit supplied image residue completeness strictly within the 5.0 A-selected population
    # against expected parent ASU heavy & backbone atoms.
    supplied_image_residue_completeness: list[dict[str, Any]] = []
    population_incomplete_image_residue_gaps: list[dict[str, Any]] = []
    whole_residue_centroid_coverage_complete = True

    for r_tup in sorted(all_supplied_image_residues_by_tuple.keys()):
        ctx_sha, p_res_key, sym_op_str, lat_t = r_tup
        all_r_cands = all_supplied_image_residues_by_tuple[r_tup]
        admitted_r_cands = pop_residues_by_tuple.get(r_tup, [])
        excluded_r_cands = [
            c for c in all_r_cands if not c["admitted_to_5a_population"]
        ]
        supplied_active_heavy_keys = {
            c["parent_atom_key"]
            for c in all_r_cands
            if not c["is_hydrogen"]
            and (
                altloc_policy != "u07_occ_max_tie_a_primary_only"
                or c["parent_atom_key"] in u07_primary_set
            )
        }
        admitted_active_heavy_keys = {
            c["parent_atom_key"]
            for c in admitted_r_cands
            if not c["is_hydrogen"]
            and (
                altloc_policy != "u07_occ_max_tie_a_primary_only"
                or c["parent_atom_key"] in u07_primary_set
            )
        }
        supplied_active_backbone_keys = {
            c["parent_atom_key"]
            for c in all_r_cands
            if not c["is_hydrogen"]
            and c["atom_name"] in RECEPTOR_KABSCH_BACKBONE_ATOM_NAMES
            and (
                altloc_policy != "u07_occ_max_tie_a_primary_only"
                or c["parent_atom_key"] in u07_primary_set
            )
        }
        admitted_active_backbone_keys = {
            c["parent_atom_key"]
            for c in admitted_r_cands
            if not c["is_hydrogen"]
            and c["atom_name"] in RECEPTOR_KABSCH_BACKBONE_ATOM_NAMES
            and (
                altloc_policy != "u07_occ_max_tie_a_primary_only"
                or c["parent_atom_key"] in u07_primary_set
            )
        }
        exp_heavy = expected_parent_heavy_by_res.get(p_res_key, set())
        exp_backbone = expected_parent_backbone_by_res.get(p_res_key, set())
        missing_heavy = [
            list(k) for k in sorted(exp_heavy - admitted_active_heavy_keys)
        ]
        missing_backbone = [
            list(k)
            for k in sorted(exp_backbone - admitted_active_backbone_keys)
        ]
        admitted_to_5a_pop = len(admitted_r_cands) > 0
        heavy_complete = (
            admitted_to_5a_pop
            and len(missing_heavy) == 0
            and len(exp_heavy) > 0
        )
        backbone_complete = (
            admitted_to_5a_pop
            and (
                len(missing_backbone) == 0 and len(exp_backbone) > 0
                if p_res_key in polymer_res_set
                else True
            )
        )
        if not admitted_to_5a_pop:
            operand_scope = (
                "excluded_all_atoms_outside_5a_selected_population"
            )
        elif heavy_complete and backbone_complete:
            operand_scope = "complete_residue_within_5a_selected_population"
        else:
            operand_scope = (
                "incomplete_sparse_subset_within_5a_selected_population"
            )

        pop_res_key_list = [ctx_sha, list(p_res_key), sym_op_str, list(lat_t)]
        supplied_image_residue_completeness.append(
            {
                "population_residue_key": pop_res_key_list,
                "parent_residue_identity_key": list(p_res_key),
                "symmetry_operation": sym_op_str,
                "lattice_translation": list(lat_t),
                "is_polymer_residue": bool(p_res_key in polymer_res_set),
                "admitted_to_5a_population": admitted_to_5a_pop,
                "operand_scope": operand_scope,
                "supplied_atom_count": len(all_r_cands),
                "admitted_5a_atom_count": len(admitted_r_cands),
                "excluded_outside_5a_atom_count": len(excluded_r_cands),
                "supplied_active_heavy_atom_count": len(
                    supplied_active_heavy_keys
                ),
                "admitted_5a_active_heavy_atom_count": len(
                    admitted_active_heavy_keys
                ),
                "expected_parent_heavy_atom_count": len(exp_heavy),
                "missing_parent_heavy_atom_keys": missing_heavy,
                "heavy_atoms_complete_for_centroid": heavy_complete,
                "supplied_active_backbone_atom_count": len(
                    supplied_active_backbone_keys
                ),
                "admitted_5a_active_backbone_atom_count": len(
                    admitted_active_backbone_keys
                ),
                "expected_parent_backbone_atom_count": len(exp_backbone),
                "missing_parent_backbone_atom_keys": missing_backbone,
                "backbone_atoms_complete_for_kabsch_frame": backbone_complete,
            }
        )
        if admitted_to_5a_pop and not heavy_complete:
            whole_residue_centroid_coverage_complete = False
            population_incomplete_image_residue_gaps.append(
                {
                    "gap_type": (
                        COVERAGE_GAP_INCOMPLETE_IMAGE_RESIDUE_HEAVY_CENTROID
                    ),
                    "ligand_residue_key": None,
                    "population_residue_key": pop_res_key_list,
                    "parent_residue_identity_key": list(p_res_key),
                    "symmetry_operation": sym_op_str,
                    "lattice_translation": list(lat_t),
                    "supplied_heavy_atom_count": len(
                        admitted_active_heavy_keys
                    ),
                    "expected_parent_heavy_atom_count": len(exp_heavy),
                    "missing_parent_heavy_atom_keys": missing_heavy,
                    "coverage_gap_reason": (
                        f"Supplied symmetry-image residue {pop_res_key_list} "
                        f"has {len(admitted_active_heavy_keys)} of "
                        f"{len(exp_heavy)} expected parent heavy atom(s) "
                        f"admitted within the 5.0 A selected population; "
                        f"complete whole-residue heavy-atom centroid operand is "
                        f"not established."
                    ),
                }
            )

    def _format_population_member_atom(
        cand: Mapping[str, Any],
        *,
        closest_anchor_key: AtomIdentityKey,
        distance_a: float,
        include_anchor_atom_key: bool,
        occupancy_weighted_b_term: float | None = None,
    ) -> dict[str, Any]:
        rec: dict[str, Any] = {
            "coordinate_source": cand["coordinate_source"],
            "is_symmetry_image": cand["is_symmetry_image"],
            "atom_identity_key": list(cand["parent_atom_key"]),
            "parent_atom_identity_key": list(cand["parent_atom_key"]),
            "residue_identity_key": list(cand["parent_res_key"]),
            "parent_residue_identity_key": list(cand["parent_res_key"]),
            "symmetry_operation": cand["symmetry_operation"],
            "operation_index": cand["operation_index"],
            "lattice_translation": list(cand["lattice_translation"]),
            "image_identity_key": copy.deepcopy(cand["image_identity_key"]),
            "canonical_image_key": copy.deepcopy(cand["canonical_image_key"]),
            "population_member_key": copy.deepcopy(
                cand["population_member_key"]
            ),
            "population_residue_key": copy.deepcopy(
                cand["population_residue_key"]
            ),
            "element": cand["element"],
            "is_water": cand["is_water"],
            "coordinates_xyz": [cand["x"], cand["y"], cand["z"]],
            "occupancy": cand["occupancy"],
            "b_iso": cand["b_iso"],
        }
        if occupancy_weighted_b_term is not None:
            rec["occupancy_weighted_b_term"] = occupancy_weighted_b_term
        if include_anchor_atom_key:
            rec["anchor_atom_key"] = list(closest_anchor_key)
        rec["closest_anchor_atom_key"] = list(closest_anchor_key)
        rec["closest_anchor"] = _build_fixed_asu_anchor_descriptor(
            closest_anchor_key
        )
        rec["distance_a"] = distance_a
        return rec

    def _format_population_excluded_atom(
        cand: Mapping[str, Any],
        *,
        closest_anchor_key: AtomIdentityKey,
        distance_a: float,
        exclusion_reason: str,
        include_anchor_atom_key: bool,
        include_occ_and_b: bool = False,
    ) -> dict[str, Any]:
        rec: dict[str, Any] = {
            "coordinate_source": cand["coordinate_source"],
            "is_symmetry_image": cand["is_symmetry_image"],
            "atom_identity_key": list(cand["parent_atom_key"]),
            "parent_atom_identity_key": list(cand["parent_atom_key"]),
            "residue_identity_key": list(cand["parent_res_key"]),
            "parent_residue_identity_key": list(cand["parent_res_key"]),
            "symmetry_operation": cand["symmetry_operation"],
            "operation_index": cand["operation_index"],
            "lattice_translation": list(cand["lattice_translation"]),
            "image_identity_key": copy.deepcopy(cand["image_identity_key"]),
            "canonical_image_key": copy.deepcopy(cand["canonical_image_key"]),
            "population_member_key": copy.deepcopy(
                cand["population_member_key"]
            ),
            "population_residue_key": copy.deepcopy(
                cand["population_residue_key"]
            ),
            "element": cand["element"],
            "is_hydrogen": cand["is_hydrogen"],
            "is_water": cand["is_water"],
        }
        if include_occ_and_b:
            rec["occupancy"] = cand["occupancy"]
            rec["b_iso"] = cand["b_iso"]
        if include_anchor_atom_key:
            rec["anchor_atom_key"] = list(closest_anchor_key)
        rec["closest_anchor_atom_key"] = list(closest_anchor_key)
        rec["closest_anchor"] = _build_fixed_asu_anchor_descriptor(
            closest_anchor_key
        )
        rec["distance_a"] = distance_a
        rec["exclusion_reason"] = exclusion_reason
        return rec

    # 3. Derive 3.20 A metal inner sphere, 4.0 A metal pocket, and 4.0 A / 5.0 A local B-shells
    #    for every fixed ASU modeled metal site.
    modeled_metal_site_geometries: list[dict[str, Any]] = []
    eligible_modeled_metal_site_count = 0
    excluded_nonprimary_metal_site_count = 0

    for m_site in derived_cls["modeled_metal_sites"]:
        m_atom_key: AtomIdentityKey = tuple(m_site["atom_identity_key"])
        m_res_key: ResidueIdentityKey = tuple(m_site["residue_identity_key"])
        m_atom = atoms_by_key[m_atom_key]
        mx, my, mz = m_atom["x"], m_atom["y"], m_atom["z"]
        m_model = m_atom["model_num"]

        if m_atom_key[:6] in u07_unresolved_pos6_set:
            u07_primary_member: bool | None = None
        else:
            u07_primary_member = bool(m_atom_key in u07_primary_set)

        anchor_conformer_eligible = not (
            altloc_policy == "u07_occ_max_tie_a_primary_only"
            and u07_primary_member is not True
        )

        if not anchor_conformer_eligible:
            excluded_nonprimary_metal_site_count += 1
            anchor_conformer_status = (
                METAL_ANCHOR_CONFORMER_STATUS_EXCLUDED_SECONDARY_U07
            )
            anchor_exclusion_reason: str | None = (
                "excluded_secondary_altloc_by_u07_occ_max_tie_a"
            )
            site_geometry_status = (
                METAL_SITE_GEOMETRY_STATUS_UNAVAILABLE_SECONDARY_ANCHOR
            )
            metal_binding_pocket_4a: dict[str, Any] = {
                "metal_atom_key": list(m_atom_key),
                "metal_residue_key": list(m_res_key),
                "element": m_site["element"],
                "anchor_atom_key": list(m_atom_key),
                "anchor_atom_keys": [list(m_atom_key)],
                "anchor_coordinate_source": (
                    POPULATION_COORDINATE_SOURCE_ASU_PARENT
                ),
                "anchor_is_symmetry_image": False,
                "anchor_coordinates_xyz": [mx, my, mz],
                "u07_primary_conformer_member": u07_primary_member,
                "anchor_conformer_eligible": False,
                "anchor_conformer_status": anchor_conformer_status,
                "anchor_exclusion_reason": anchor_exclusion_reason,
                "pocket_status": site_geometry_status,
                "cutoff_a": BINDING_POCKET_CUTOFF_A,
                "distance_boundary_operator": canonical_op,
                "declared_distance_boundary_operator": declared_op,
                "distance_membership_arithmetic_model": (
                    DISTANCE_MEMBERSHIP_ARITHMETIC_MODEL
                ),
                "exact_source_decimal_geometry_predicate": False,
                "solvent_and_other_hetatm_eligibility_policy": solvent_policy,
                "altloc_conformer_selection_policy": altloc_policy,
                "membership_coordinate_scope": (
                    LOCAL_GEOMETRY_COORDINATE_SCOPE_ASU_PLUS_SUPPLIED_IMAGES
                ),
                "member_atom_count": None,
                "asu_member_atom_count": None,
                "supplied_image_member_atom_count": None,
                "member_atom_keys": None,
                "parent_member_atom_keys": None,
                "supplied_image_member_keys": None,
                "member_residue_count": None,
                "member_residue_keys": None,
                "member_residues": None,
                "distinct_parent_residue_count": None,
                "distinct_parent_residue_keys": None,
                "member_atoms": None,
                "excluded_atoms": None,
            }
            modeled_metal_site_geometries.append(
                {
                    "metal_atom_key": list(m_atom_key),
                    "metal_residue_key": list(m_res_key),
                    "element": m_site["element"],
                    "anchor_coordinate_source": (
                        POPULATION_COORDINATE_SOURCE_ASU_PARENT
                    ),
                    "anchor_is_symmetry_image": False,
                    "anchor_coordinates_xyz": [mx, my, mz],
                    "u07_primary_conformer_member": u07_primary_member,
                    "anchor_conformer_eligible": False,
                    "anchor_conformer_status": anchor_conformer_status,
                    "anchor_exclusion_reason": anchor_exclusion_reason,
                    "site_geometry_status": site_geometry_status,
                    "inner_sphere_status": site_geometry_status,
                    "binding_pocket_4a_status": site_geometry_status,
                    "canonical_element_supported": m_site[
                        "canonical_element_supported"
                    ],
                    "profile_status": m_site["profile_status"],
                    "canonical_profile": copy.deepcopy(
                        m_site["canonical_profile"]
                    ),
                    "cutoff_a": INNER_SPHERE_CUTOFF_A,
                    "distance_boundary_operator": canonical_op,
                    "declared_distance_boundary_operator": declared_op,
                    "distance_membership_arithmetic_model": (
                        DISTANCE_MEMBERSHIP_ARITHMETIC_MODEL
                    ),
                    "exact_source_decimal_geometry_predicate": False,
                    "solvent_and_other_hetatm_eligibility_policy": (
                        solvent_policy
                    ),
                    "altloc_conformer_selection_policy": altloc_policy,
                    "membership_coordinate_scope": (
                        LOCAL_GEOMETRY_COORDINATE_SCOPE_ASU_PLUS_SUPPLIED_IMAGES
                    ),
                    "member_atom_count": None,
                    "asu_member_atom_count": None,
                    "supplied_image_member_atom_count": None,
                    "member_atom_keys": None,
                    "parent_member_atom_keys": None,
                    "supplied_image_member_keys": None,
                    "member_residue_count": None,
                    "member_residue_keys": None,
                    "member_residues": None,
                    "distinct_parent_residue_count": None,
                    "distinct_parent_residue_keys": None,
                    "member_atoms": None,
                    "excluded_atoms": None,
                    "binding_pocket_4a": metal_binding_pocket_4a,
                    "local_b_factor_shell_4a": None,
                    "local_b_factor_shell_5a": None,
                }
            )
            continue

        eligible_modeled_metal_site_count += 1
        anchor_conformer_status = METAL_ANCHOR_CONFORMER_STATUS_ELIGIBLE
        anchor_exclusion_reason = None
        site_geometry_status = METAL_SITE_GEOMETRY_STATUS_DERIVED

        m_sphere_members: list[dict[str, Any]] = []
        m_sphere_excluded: list[dict[str, Any]] = []
        m_pocket_members: list[dict[str, Any]] = []
        m_pocket_excluded: list[dict[str, Any]] = []
        m_b4_members: list[dict[str, Any]] = []
        m_b4_excluded: list[dict[str, Any]] = []
        m_b5_members: list[dict[str, Any]] = []
        m_b5_excluded: list[dict[str, Any]] = []

        for cand in all_candidate_atoms_with_excluded_5a:
            if cand["model_num"] != m_model:
                continue
            c_key: AtomIdentityKey = cand["parent_atom_key"]
            c_res_key: ResidueIdentityKey = cand["parent_res_key"]
            is_img: bool = cand["is_symmetry_image"]
            dist_a = _euclidean_distance_a(
                mx, my, mz, cand["x"], cand["y"], cand["z"]
            )

            base_excl_reason: str | None = None
            if not cand["admitted_to_5a_population"]:
                base_excl_reason = str(cand["population_5a_exclusion_reason"])
            elif not is_img and c_key == m_atom_key:
                base_excl_reason = "excluded_self_anchor_atom"
            elif cand["is_hydrogen"]:
                base_excl_reason = "excluded_hydrogen_or_deuterium"
            elif (
                altloc_policy == "u07_occ_max_tie_a_primary_only"
                and c_key not in u07_primary_set
            ):
                base_excl_reason = (
                    "excluded_secondary_altloc_by_u07_occ_max_tie_a"
                )
            elif cand["is_water"]:
                if solvent_policy not in (
                    "include_water_exclude_other_hetatm",
                    "include_water_and_other_hetatm",
                ):
                    base_excl_reason = (
                        "excluded_water_by_solvent_and_other_hetatm_policy"
                    )
            elif (
                c_res_key not in polymer_res_set
                and c_res_key not in selected_ligand_res_set
                and (is_img or c_res_key != m_res_key)
            ):
                if solvent_policy != "include_water_and_other_hetatm":
                    base_excl_reason = (
                        "excluded_other_hetatm_by_solvent_and_other_hetatm_policy"
                    )

            # 3.20 A inner coordination sphere
            sphere_excl = base_excl_reason
            if sphere_excl is None:
                in_sphere, s_dist_reason = _evaluate_distance_cutoff(
                    dist_a, INNER_SPHERE_CUTOFF_A, canonical_op
                )
                if not in_sphere:
                    sphere_excl = s_dist_reason
            if sphere_excl is None:
                m_sphere_members.append(
                    _format_population_member_atom(
                        cand,
                        closest_anchor_key=m_atom_key,
                        distance_a=dist_a,
                        include_anchor_atom_key=True,
                    )
                )
            else:
                m_sphere_excluded.append(
                    _format_population_excluded_atom(
                        cand,
                        closest_anchor_key=m_atom_key,
                        distance_a=dist_a,
                        exclusion_reason=sphere_excl,
                        include_anchor_atom_key=True,
                    )
                )

            # 4.0 A metal binding pocket
            pocket_excl = base_excl_reason
            if pocket_excl is None:
                in_pocket, p_dist_reason = _evaluate_distance_cutoff(
                    dist_a, BINDING_POCKET_CUTOFF_A, canonical_op
                )
                if not in_pocket:
                    pocket_excl = p_dist_reason
            if pocket_excl is None:
                m_pocket_members.append(
                    _format_population_member_atom(
                        cand,
                        closest_anchor_key=m_atom_key,
                        distance_a=dist_a,
                        include_anchor_atom_key=True,
                    )
                )
            else:
                m_pocket_excluded.append(
                    _format_population_excluded_atom(
                        cand,
                        closest_anchor_key=m_atom_key,
                        distance_a=dist_a,
                        exclusion_reason=pocket_excl,
                        include_anchor_atom_key=True,
                    )
                )

            # 4.0 A local B-factor shell
            b4_excl = base_excl_reason
            if b4_excl is None:
                in_b4, b4_dist_reason = _evaluate_distance_cutoff(
                    dist_a, LOCAL_B_SHELL_CUTOFF_A, canonical_op
                )
                if not in_b4:
                    b4_excl = b4_dist_reason
            if b4_excl is None:
                occ_b_term = ieee754_binary64(
                    cand["occupancy"] * cand["b_iso"],
                    field_name="occupancy_weighted_b_term",
                )
                m_b4_members.append(
                    _format_population_member_atom(
                        cand,
                        closest_anchor_key=m_atom_key,
                        distance_a=dist_a,
                        include_anchor_atom_key=True,
                        occupancy_weighted_b_term=occ_b_term,
                    )
                )
            else:
                m_b4_excluded.append(
                    _format_population_excluded_atom(
                        cand,
                        closest_anchor_key=m_atom_key,
                        distance_a=dist_a,
                        exclusion_reason=b4_excl,
                        include_anchor_atom_key=True,
                        include_occ_and_b=True,
                    )
                )

            # 5.0 A symmetry-expansion scope B-factor shell
            b5_excl = base_excl_reason
            if b5_excl is None:
                in_b5, b5_dist_reason = _evaluate_distance_cutoff(
                    dist_a, SYMMETRY_EXPANSION_CUTOFF_A, canonical_op
                )
                if not in_b5:
                    b5_excl = b5_dist_reason
            if b5_excl is None:
                occ_b5_term = ieee754_binary64(
                    cand["occupancy"] * cand["b_iso"],
                    field_name="occupancy_weighted_b_term",
                )
                m_b5_members.append(
                    _format_population_member_atom(
                        cand,
                        closest_anchor_key=m_atom_key,
                        distance_a=dist_a,
                        include_anchor_atom_key=True,
                        occupancy_weighted_b_term=occ_b5_term,
                    )
                )
            else:
                m_b5_excluded.append(
                    _format_population_excluded_atom(
                        cand,
                        closest_anchor_key=m_atom_key,
                        distance_a=dist_a,
                        exclusion_reason=b5_excl,
                        include_anchor_atom_key=True,
                        include_occ_and_b=True,
                    )
                )

        sphere_summary = _summarize_population_member_atoms(m_sphere_members)
        pocket_summary = _summarize_population_member_atoms(m_pocket_members)

        metal_binding_pocket_4a = {
            "metal_atom_key": list(m_atom_key),
            "metal_residue_key": list(m_res_key),
            "element": m_site["element"],
            "anchor_atom_key": list(m_atom_key),
            "anchor_atom_keys": [list(m_atom_key)],
            "anchor_coordinate_source": (
                POPULATION_COORDINATE_SOURCE_ASU_PARENT
            ),
            "anchor_is_symmetry_image": False,
            "anchor_coordinates_xyz": [mx, my, mz],
            "u07_primary_conformer_member": u07_primary_member,
            "anchor_conformer_eligible": True,
            "anchor_conformer_status": anchor_conformer_status,
            "anchor_exclusion_reason": None,
            "pocket_status": site_geometry_status,
            "cutoff_a": BINDING_POCKET_CUTOFF_A,
            "distance_boundary_operator": canonical_op,
            "declared_distance_boundary_operator": declared_op,
            "distance_membership_arithmetic_model": (
                DISTANCE_MEMBERSHIP_ARITHMETIC_MODEL
            ),
            "exact_source_decimal_geometry_predicate": False,
            "solvent_and_other_hetatm_eligibility_policy": solvent_policy,
            "altloc_conformer_selection_policy": altloc_policy,
            "membership_coordinate_scope": (
                LOCAL_GEOMETRY_COORDINATE_SCOPE_ASU_PLUS_SUPPLIED_IMAGES
            ),
            **pocket_summary,
            "member_atoms": m_pocket_members,
            "excluded_atoms": m_pocket_excluded,
        }

        metal_b_shell_4a = _build_population_b_shell_payload(
            owner_key_field="metal_atom_key",
            owner_key_value=list(m_atom_key),
            anchor_atom_keys=[list(m_atom_key)],
            cutoff_a=LOCAL_B_SHELL_CUTOFF_A,
            canonical_op=canonical_op,
            declared_op=declared_op,
            solvent_policy=solvent_policy,
            altloc_policy=altloc_policy,
            member_atoms=m_b4_members,
            excluded_atoms=m_b4_excluded,
        )
        metal_b_shell_5a = _build_population_b_shell_payload(
            owner_key_field="metal_atom_key",
            owner_key_value=list(m_atom_key),
            anchor_atom_keys=[list(m_atom_key)],
            cutoff_a=SYMMETRY_EXPANSION_CUTOFF_A,
            canonical_op=canonical_op,
            declared_op=declared_op,
            solvent_policy=solvent_policy,
            altloc_policy=altloc_policy,
            member_atoms=m_b5_members,
            excluded_atoms=m_b5_excluded,
        )

        modeled_metal_site_geometries.append(
            {
                "metal_atom_key": list(m_atom_key),
                "metal_residue_key": list(m_res_key),
                "element": m_site["element"],
                "anchor_coordinate_source": (
                    POPULATION_COORDINATE_SOURCE_ASU_PARENT
                ),
                "anchor_is_symmetry_image": False,
                "anchor_coordinates_xyz": [mx, my, mz],
                "u07_primary_conformer_member": u07_primary_member,
                "anchor_conformer_eligible": True,
                "anchor_conformer_status": anchor_conformer_status,
                "anchor_exclusion_reason": None,
                "site_geometry_status": site_geometry_status,
                "inner_sphere_status": site_geometry_status,
                "binding_pocket_4a_status": site_geometry_status,
                "canonical_element_supported": m_site[
                    "canonical_element_supported"
                ],
                "profile_status": m_site["profile_status"],
                "canonical_profile": copy.deepcopy(
                    m_site["canonical_profile"]
                ),
                "cutoff_a": INNER_SPHERE_CUTOFF_A,
                "distance_boundary_operator": canonical_op,
                "declared_distance_boundary_operator": declared_op,
                "distance_membership_arithmetic_model": (
                    DISTANCE_MEMBERSHIP_ARITHMETIC_MODEL
                ),
                "exact_source_decimal_geometry_predicate": False,
                "solvent_and_other_hetatm_eligibility_policy": solvent_policy,
                "altloc_conformer_selection_policy": altloc_policy,
                "membership_coordinate_scope": (
                    LOCAL_GEOMETRY_COORDINATE_SCOPE_ASU_PLUS_SUPPLIED_IMAGES
                ),
                **sphere_summary,
                "member_atoms": m_sphere_members,
                "excluded_atoms": m_sphere_excluded,
                "binding_pocket_4a": metal_binding_pocket_4a,
                "local_b_factor_shell_4a": metal_b_shell_4a,
                "local_b_factor_shell_5a": metal_b_shell_5a,
            }
        )

    # 4. Derive 4.0 A binding pocket, 4.0 A / 5.0 A B-factor shells, and 10.0 A receptor Kabsch frame
    #    per fixed ASU selected ligand.
    ligand_site_geometries: list[dict[str, Any]] = []
    coverage_gaps: list[dict[str, Any]] = []
    in_scope_all_frames_count_and_rank_usable = (
        len(derived_cls["selected_ligand_residues"]) > 0
    )

    for lig_entry in derived_cls["selected_ligand_residues"]:
        lig_res_key: ResidueIdentityKey = tuple(
            lig_entry["residue_identity_key"]
        )
        lig_model = lig_res_key[0]
        lig_res_atoms = residues_by_key[lig_res_key]

        lig_anchor_atoms: list[Mapping[str, Any]] = []
        lig_anchor_keys: list[list[Any]] = []
        for la in lig_res_atoms:
            la_key = _atom_key_tuple(la)
            if la["is_hydrogen"]:
                continue
            if (
                altloc_policy == "u07_occ_max_tie_a_primary_only"
                and la_key not in u07_primary_set
            ):
                continue
            lig_anchor_atoms.append(la)
            lig_anchor_keys.append(list(la_key))

        if not lig_anchor_atoms:
            raise ValueError(
                f"Selected ligand {list(lig_res_key)} has no eligible non-H heavy anchor atoms."
            )

        if centroid_policy == "unweighted_unique_heavy_atoms":
            lig_unresolved_ties = [
                ug
                for ug in u07_unresolved_tie_groups
                if tuple(ug["residue_identity_key"]) == lig_res_key
            ]
            if lig_unresolved_ties:
                raise ValueError(
                    f"Selected ligand {list(lig_res_key)} has unresolved U07 heavy-atom "
                    f"conformer tie(s) without an 'A' winner ({lig_unresolved_ties}); "
                    f"cannot derive primary-dependent unweighted_unique_heavy_atoms centroid."
                )
            centroid_atoms = [
                la
                for la in lig_anchor_atoms
                if _atom_key_tuple(la) in u07_primary_set
            ]
            if len(centroid_atoms) != lig_entry["unique_heavy_atom_count"]:
                raise ValueError(
                    f"Selected ligand {list(lig_res_key)} resolved primary heavy-atom count "
                    f"({len(centroid_atoms)}) does not match declared unique_heavy_atom_count "
                    f"({lig_entry['unique_heavy_atom_count']})."
                )
            n_cent = float(len(centroid_atoms))
            cx = ieee754_binary64(
                math.fsum(a["x"] for a in centroid_atoms) / n_cent,
                field_name="ligand_centroid_x",
            )
            cy = ieee754_binary64(
                math.fsum(a["y"] for a in centroid_atoms) / n_cent,
                field_name="ligand_centroid_y",
            )
            cz = ieee754_binary64(
                math.fsum(a["z"] for a in centroid_atoms) / n_cent,
                field_name="ligand_centroid_z",
            )
        else:
            centroid_atoms = list(lig_anchor_atoms)
            occ_total = ieee754_binary64(
                math.fsum(a["occupancy"] for a in centroid_atoms),
                field_name="ligand_centroid_occ_total",
            )
            if occ_total <= 0.0:
                raise ValueError(
                    f"Selected ligand {list(lig_res_key)} has zero total heavy-atom occupancy "
                    f"under occupancy_weighted_heavy_atoms centroid convention."
                )
            cx = ieee754_binary64(
                math.fsum(a["occupancy"] * a["x"] for a in centroid_atoms)
                / occ_total,
                field_name="ligand_centroid_x",
            )
            cy = ieee754_binary64(
                math.fsum(a["occupancy"] * a["y"] for a in centroid_atoms)
                / occ_total,
                field_name="ligand_centroid_y",
            )
            cz = ieee754_binary64(
                math.fsum(a["occupancy"] * a["z"] for a in centroid_atoms)
                / occ_total,
                field_name="ligand_centroid_z",
            )
        centroid_atom_keys = [list(_atom_key_tuple(a)) for a in centroid_atoms]
        ligand_centroid_xyz = [cx, cy, cz]

        pocket_member_atoms: list[dict[str, Any]] = []
        pocket_excluded_atoms: list[dict[str, Any]] = []
        b4_member_atoms: list[dict[str, Any]] = []
        b4_excluded_atoms: list[dict[str, Any]] = []
        b5_member_atoms: list[dict[str, Any]] = []
        b5_excluded_atoms: list[dict[str, Any]] = []

        for cand in all_candidate_atoms_with_excluded_5a:
            if cand["model_num"] != lig_model:
                continue
            c_key = cand["parent_atom_key"]
            c_res_key = cand["parent_res_key"]
            is_img = cand["is_symmetry_image"]

            min_dist_a: float | None = None
            closest_anchor_key: AtomIdentityKey | None = None
            for anchor in lig_anchor_atoms:
                a_key = _atom_key_tuple(anchor)
                d_val = _euclidean_distance_a(
                    anchor["x"],
                    anchor["y"],
                    anchor["z"],
                    cand["x"],
                    cand["y"],
                    cand["z"],
                )
                if min_dist_a is None or d_val < min_dist_a:
                    min_dist_a = d_val
                    closest_anchor_key = a_key
            assert min_dist_a is not None and closest_anchor_key is not None

            excl_reason: str | None = None
            if not cand["admitted_to_5a_population"]:
                excl_reason = str(cand["population_5a_exclusion_reason"])
            elif not is_img and c_res_key == lig_res_key:
                excl_reason = "excluded_self_anchor_residue"
            elif cand["is_hydrogen"]:
                excl_reason = "excluded_hydrogen_or_deuterium"
            elif (
                altloc_policy == "u07_occ_max_tie_a_primary_only"
                and c_key not in u07_primary_set
            ):
                excl_reason = (
                    "excluded_secondary_altloc_by_u07_occ_max_tie_a"
                )
            elif c_res_key in polymer_res_set:
                excl_reason = None
            elif cand["is_water"]:
                if solvent_policy not in (
                    "include_water_exclude_other_hetatm",
                    "include_water_and_other_hetatm",
                ):
                    excl_reason = (
                        "excluded_water_by_solvent_and_other_hetatm_policy"
                    )
            else:
                if solvent_policy != "include_water_and_other_hetatm":
                    excl_reason = (
                        "excluded_other_hetatm_by_solvent_and_other_hetatm_policy"
                    )

            pocket_reason = excl_reason
            if pocket_reason is None:
                p_inside, p_dist_reason = _evaluate_distance_cutoff(
                    min_dist_a, BINDING_POCKET_CUTOFF_A, canonical_op
                )
                if not p_inside:
                    pocket_reason = p_dist_reason
            if pocket_reason is None:
                pocket_member_atoms.append(
                    _format_population_member_atom(
                        cand,
                        closest_anchor_key=closest_anchor_key,
                        distance_a=min_dist_a,
                        include_anchor_atom_key=False,
                    )
                )
            else:
                pocket_excluded_atoms.append(
                    _format_population_excluded_atom(
                        cand,
                        closest_anchor_key=closest_anchor_key,
                        distance_a=min_dist_a,
                        exclusion_reason=pocket_reason,
                        include_anchor_atom_key=False,
                    )
                )

            b4_reason = excl_reason
            if b4_reason is None:
                b4_inside, b4_dist_reason = _evaluate_distance_cutoff(
                    min_dist_a, LOCAL_B_SHELL_CUTOFF_A, canonical_op
                )
                if not b4_inside:
                    b4_reason = b4_dist_reason
            if b4_reason is None:
                occ_b_term = ieee754_binary64(
                    cand["occupancy"] * cand["b_iso"],
                    field_name="occupancy_weighted_b_term",
                )
                b4_member_atoms.append(
                    _format_population_member_atom(
                        cand,
                        closest_anchor_key=closest_anchor_key,
                        distance_a=min_dist_a,
                        include_anchor_atom_key=False,
                        occupancy_weighted_b_term=occ_b_term,
                    )
                )
            else:
                b4_excluded_atoms.append(
                    _format_population_excluded_atom(
                        cand,
                        closest_anchor_key=closest_anchor_key,
                        distance_a=min_dist_a,
                        exclusion_reason=b4_reason,
                        include_anchor_atom_key=False,
                        include_occ_and_b=True,
                    )
                )

            b5_reason = excl_reason
            if b5_reason is None:
                b5_inside, b5_dist_reason = _evaluate_distance_cutoff(
                    min_dist_a, SYMMETRY_EXPANSION_CUTOFF_A, canonical_op
                )
                if not b5_inside:
                    b5_reason = b5_dist_reason
            if b5_reason is None:
                occ_b5_term = ieee754_binary64(
                    cand["occupancy"] * cand["b_iso"],
                    field_name="occupancy_weighted_b_term",
                )
                b5_member_atoms.append(
                    _format_population_member_atom(
                        cand,
                        closest_anchor_key=closest_anchor_key,
                        distance_a=min_dist_a,
                        include_anchor_atom_key=False,
                        occupancy_weighted_b_term=occ_b5_term,
                    )
                )
            else:
                b5_excluded_atoms.append(
                    _format_population_excluded_atom(
                        cand,
                        closest_anchor_key=closest_anchor_key,
                        distance_a=min_dist_a,
                        exclusion_reason=b5_reason,
                        include_anchor_atom_key=False,
                        include_occ_and_b=True,
                    )
                )

        lig_pocket_summary = _summarize_population_member_atoms(
            pocket_member_atoms
        )
        binding_pocket_4a = {
            "ligand_residue_key": list(lig_res_key),
            "cutoff_a": BINDING_POCKET_CUTOFF_A,
            "distance_boundary_operator": canonical_op,
            "declared_distance_boundary_operator": declared_op,
            "distance_membership_arithmetic_model": (
                DISTANCE_MEMBERSHIP_ARITHMETIC_MODEL
            ),
            "exact_source_decimal_geometry_predicate": False,
            "solvent_and_other_hetatm_eligibility_policy": solvent_policy,
            "altloc_conformer_selection_policy": altloc_policy,
            "membership_coordinate_scope": (
                LOCAL_GEOMETRY_COORDINATE_SCOPE_ASU_PLUS_SUPPLIED_IMAGES
            ),
            "anchor_coordinate_source": (
                POPULATION_COORDINATE_SOURCE_ASU_PARENT
            ),
            "anchor_is_symmetry_image": False,
            "anchor_atom_keys": lig_anchor_keys,
            **lig_pocket_summary,
            "member_atoms": pocket_member_atoms,
            "excluded_atoms": pocket_excluded_atoms,
        }

        local_b_factor_shell_4a = _build_population_b_shell_payload(
            owner_key_field="ligand_residue_key",
            owner_key_value=list(lig_res_key),
            anchor_atom_keys=lig_anchor_keys,
            cutoff_a=LOCAL_B_SHELL_CUTOFF_A,
            canonical_op=canonical_op,
            declared_op=declared_op,
            solvent_policy=solvent_policy,
            altloc_policy=altloc_policy,
            member_atoms=b4_member_atoms,
            excluded_atoms=b4_excluded_atoms,
        )
        local_b_factor_shell_5a = _build_population_b_shell_payload(
            owner_key_field="ligand_residue_key",
            owner_key_value=list(lig_res_key),
            anchor_atom_keys=lig_anchor_keys,
            cutoff_a=SYMMETRY_EXPANSION_CUTOFF_A,
            canonical_op=canonical_op,
            declared_op=declared_op,
            solvent_policy=solvent_policy,
            altloc_policy=altloc_policy,
            member_atoms=b5_member_atoms,
            excluded_atoms=b5_excluded_atoms,
        )

        # Derive 10.0 A receptor residue selection across ASU + supplied-image residues,
        # checking operand completeness before computing whole-residue centroids or backbone frames.
        selected_receptor_residues: list[dict[str, Any]] = []
        selected_receptor_residue_keys: list[list[Any]] = []
        excluded_receptor_residues: list[dict[str, Any]] = []

        all_residue_tuples = sorted(
            set(pop_residues_by_tuple.keys())
            | set(all_supplied_image_residues_by_tuple.keys())
        )
        for r_tup in all_residue_tuples:
            ctx_sha, p_res_key, sym_op_str, lat_t = r_tup
            if p_res_key[0] != lig_model:
                continue
            is_img_res = not (sym_op_str == "x,y,z" and lat_t == (0, 0, 0))
            res_coord_source = (
                POPULATION_COORDINATE_SOURCE_SUPPLIED_IMAGE
                if is_img_res
                else POPULATION_COORDINATE_SOURCE_ASU_PARENT
            )
            pop_res_key_list = [
                ctx_sha,
                list(p_res_key),
                sym_op_str,
                list(lat_t),
            ]
            if r_tup not in pop_residues_by_tuple:
                excluded_receptor_residues.append(
                    {
                        "population_residue_key": pop_res_key_list,
                        "residue_identity_key": list(p_res_key),
                        "parent_residue_identity_key": list(p_res_key),
                        "coordinate_source": res_coord_source,
                        "is_symmetry_image": is_img_res,
                        "symmetry_operation": sym_op_str,
                        "lattice_translation": list(lat_t),
                        "operand_scope": (
                            "excluded_all_atoms_outside_5a_selected_population"
                        ),
                        "distance_a": None,
                        "closest_residue_atom_key": None,
                        "closest_population_member_key": None,
                        "residue_centroid_xyz": None,
                        "exclusion_reason": (
                            POPULATION_IMAGE_EXCLUSION_OUTSIDE_5A_CUTOFF
                        ),
                    }
                )
                continue
            r_cands = pop_residues_by_tuple[r_tup]
            r_active_heavy = [
                a
                for a in r_cands
                if not a["is_hydrogen"]
                and (
                    altloc_policy != "u07_occ_max_tie_a_primary_only"
                    or a["parent_atom_key"] in u07_primary_set
                )
            ]
            exp_heavy_set = expected_parent_heavy_by_res.get(p_res_key, set())
            exp_backbone_set = expected_parent_backbone_by_res.get(
                p_res_key, set()
            )
            supplied_heavy_set = {a["parent_atom_key"] for a in r_active_heavy}
            supplied_backbone_set = {
                a["parent_atom_key"]
                for a in r_active_heavy
                if a["atom_name"] in RECEPTOR_KABSCH_BACKBONE_ATOM_NAMES
            }
            missing_heavy_keys = [
                list(k) for k in sorted(exp_heavy_set - supplied_heavy_set)
            ]
            missing_backbone_keys = [
                list(k)
                for k in sorted(exp_backbone_set - supplied_backbone_set)
            ]
            heavy_complete = (
                len(missing_heavy_keys) == 0 and len(exp_heavy_set) > 0
            )
            backbone_complete = (
                len(missing_backbone_keys) == 0 and len(exp_backbone_set) > 0
            )
            if not is_img_res:
                res_operand_scope = "asu_parent_complete_residue"
            elif heavy_complete and backbone_complete:
                res_operand_scope = (
                    "complete_residue_within_5a_selected_population"
                )
            else:
                res_operand_scope = (
                    "incomplete_sparse_subset_within_5a_selected_population"
                )

            res_excl_reason: str | None = None
            if not is_img_res and p_res_key == lig_res_key:
                res_excl_reason = "excluded_self_ligand_residue"
            elif p_res_key not in polymer_res_set:
                res_excl_reason = "excluded_non_polymer_residue"
            elif p_res_key in flexible_tail_set:
                res_excl_reason = "excluded_flexible_terminal_tail_residue"

            res_dist_a: float | None = None
            closest_res_atom_key: list[Any] | None = None
            closest_res_pop_member_key: list[Any] | None = None
            res_operand_centroid_xyz: list[float] | None = None

            if receptor_dist_mode == "any_heavy_atom_within_cutoff":
                operand_atoms = r_active_heavy
                missing_reason = "excluded_no_eligible_heavy_atoms"
            elif receptor_dist_mode == "any_backbone_n_ca_c_within_cutoff":
                operand_atoms = [
                    a
                    for a in r_active_heavy
                    if a["atom_name"] in RECEPTOR_KABSCH_BACKBONE_ATOM_NAMES
                ]
                missing_reason = "excluded_no_backbone_n_ca_c_atoms"
            elif receptor_dist_mode == "residue_ca_within_cutoff":
                operand_atoms = [
                    a for a in r_active_heavy if a["atom_name"] == "CA"
                ]
                missing_reason = "excluded_missing_ca_atom"
            else:
                operand_atoms = list(r_active_heavy)
                missing_reason = "excluded_no_eligible_heavy_atoms"

            if receptor_dist_mode == "residue_heavy_centroid_within_cutoff":
                if is_img_res and not heavy_complete:
                    if res_excl_reason is None:
                        res_excl_reason = (
                            "excluded_incomplete_image_residue_heavy_centroid_operand"
                        )
                        coverage_gaps.append(
                            {
                                "gap_type": (
                                    COVERAGE_GAP_INCOMPLETE_IMAGE_RESIDUE_HEAVY_CENTROID
                                ),
                                "ligand_residue_key": list(lig_res_key),
                                "population_residue_key": pop_res_key_list,
                                "parent_residue_identity_key": list(p_res_key),
                                "symmetry_operation": sym_op_str,
                                "lattice_translation": list(lat_t),
                                "supplied_heavy_atom_count": len(
                                    supplied_heavy_set
                                ),
                                "expected_parent_heavy_atom_count": len(
                                    exp_heavy_set
                                ),
                                "missing_parent_heavy_atom_keys": (
                                    missing_heavy_keys
                                ),
                                "coverage_gap_reason": (
                                    f"Supplied symmetry-image polymer residue "
                                    f"{pop_res_key_list} is missing "
                                    f"{len(missing_heavy_keys)} of "
                                    f"{len(exp_heavy_set)} parent heavy atom(s) "
                                    f"required to compute a complete whole-residue "
                                    f"centroid operand for ligand {list(lig_res_key)}."
                                ),
                            }
                        )
                elif operand_atoms:
                    n_op = float(len(operand_atoms))
                    rcx = ieee754_binary64(
                        math.fsum(a["x"] for a in operand_atoms) / n_op,
                        field_name="res_centroid_x",
                    )
                    rcy = ieee754_binary64(
                        math.fsum(a["y"] for a in operand_atoms) / n_op,
                        field_name="res_centroid_y",
                    )
                    rcz = ieee754_binary64(
                        math.fsum(a["z"] for a in operand_atoms) / n_op,
                        field_name="res_centroid_z",
                    )
                    res_operand_centroid_xyz = [rcx, rcy, rcz]
                    res_dist_a = _euclidean_distance_a(
                        cx, cy, cz, rcx, rcy, rcz
                    )
                elif res_excl_reason is None:
                    res_excl_reason = missing_reason
            else:
                if operand_atoms:
                    for oa in operand_atoms:
                        d_oa = _euclidean_distance_a(
                            cx, cy, cz, oa["x"], oa["y"], oa["z"]
                        )
                        if res_dist_a is None or d_oa < res_dist_a:
                            res_dist_a = d_oa
                            closest_res_atom_key = list(oa["parent_atom_key"])
                            closest_res_pop_member_key = copy.deepcopy(
                                oa["population_member_key"]
                            )
                elif res_excl_reason is None:
                    res_excl_reason = missing_reason

            if res_excl_reason is None:
                assert res_dist_a is not None
                r_inside, r_dist_reason = _evaluate_distance_cutoff(
                    res_dist_a, RECEPTOR_FRAME_CUTOFF_A, canonical_op
                )
                if not r_inside:
                    res_excl_reason = r_dist_reason
                elif is_img_res and not backbone_complete:
                    res_excl_reason = (
                        "excluded_incomplete_image_receptor_residue_backbone_atoms"
                    )
                    coverage_gaps.append(
                        {
                            "gap_type": (
                                COVERAGE_GAP_INCOMPLETE_IMAGE_RECEPTOR_BACKBONE
                            ),
                            "ligand_residue_key": list(lig_res_key),
                            "population_residue_key": pop_res_key_list,
                            "parent_residue_identity_key": list(p_res_key),
                            "symmetry_operation": sym_op_str,
                            "lattice_translation": list(lat_t),
                            "missing_parent_backbone_atom_keys": (
                                missing_backbone_keys
                            ),
                            "coverage_gap_reason": (
                                f"Supplied symmetry-image polymer residue "
                                f"{pop_res_key_list} within 10.0 A of ligand "
                                f"{list(lig_res_key)} is missing parent N/CA/C "
                                f"backbone atom(s) {missing_backbone_keys}."
                            ),
                        }
                    )

            if res_excl_reason is None:
                selected_receptor_residue_keys.append(pop_res_key_list)
                selected_receptor_residues.append(
                    {
                        "population_residue_key": pop_res_key_list,
                        "residue_identity_key": list(p_res_key),
                        "parent_residue_identity_key": list(p_res_key),
                        "coordinate_source": res_coord_source,
                        "is_symmetry_image": is_img_res,
                        "symmetry_operation": sym_op_str,
                        "lattice_translation": list(lat_t),
                        "operand_scope": res_operand_scope,
                        "distance_a": res_dist_a,
                        "closest_residue_atom_key": closest_res_atom_key,
                        "closest_population_member_key": (
                            closest_res_pop_member_key
                        ),
                        "residue_centroid_xyz": res_operand_centroid_xyz,
                    }
                )
            else:
                excluded_receptor_residues.append(
                    {
                        "population_residue_key": pop_res_key_list,
                        "residue_identity_key": list(p_res_key),
                        "parent_residue_identity_key": list(p_res_key),
                        "coordinate_source": res_coord_source,
                        "is_symmetry_image": is_img_res,
                        "symmetry_operation": sym_op_str,
                        "lattice_translation": list(lat_t),
                        "operand_scope": res_operand_scope,
                        "distance_a": res_dist_a,
                        "closest_residue_atom_key": closest_res_atom_key,
                        "closest_population_member_key": (
                            closest_res_pop_member_key
                        ),
                        "residue_centroid_xyz": res_operand_centroid_xyz,
                        "exclusion_reason": res_excl_reason,
                    }
                )

        # Collect eligible N/CA/C backbone atoms from selected receptor residues.
        frame_atoms: list[dict[str, Any]] = []
        frame_atom_keys: list[list[Any]] = []
        frame_population_member_keys: list[list[Any]] = []
        u07_primary_frame_atom_keys_candidate: list[list[Any]] = []
        frame_has_unresolved_u07_backbone_tie = False
        excluded_selected_residue_atoms: list[dict[str, Any]] = []

        for r_entry in selected_receptor_residues:
            pop_rk = r_entry["population_residue_key"]
            r_tup_sel = (
                str(pop_rk[0]),
                tuple(pop_rk[1]),
                str(pop_rk[2]),
                (int(pop_rk[3][0]), int(pop_rk[3][1]), int(pop_rk[3][2])),
            )
            for cand_atom in pop_residues_by_tuple[r_tup_sel]:
                a_key = cand_atom["parent_atom_key"]
                dist_to_centroid = _euclidean_distance_a(
                    cx, cy, cz, cand_atom["x"], cand_atom["y"], cand_atom["z"]
                )
                a_excl_reason: str | None = None
                if cand_atom["is_hydrogen"]:
                    a_excl_reason = "excluded_hydrogen_or_deuterium"
                elif (
                    cand_atom["atom_name"]
                    not in RECEPTOR_KABSCH_BACKBONE_ATOM_NAMES
                ):
                    a_excl_reason = "excluded_non_backbone_n_ca_c_atom"
                elif (
                    altloc_policy == "u07_occ_max_tie_a_primary_only"
                    and a_key not in u07_primary_set
                ):
                    a_excl_reason = (
                        "excluded_secondary_altloc_by_u07_occ_max_tie_a"
                    )

                if a_excl_reason is None:
                    frame_atom_keys.append(list(a_key))
                    frame_population_member_keys.append(
                        copy.deepcopy(cand_atom["population_member_key"])
                    )
                    if a_key[:6] in u07_unresolved_pos6_set:
                        frame_has_unresolved_u07_backbone_tie = True
                    elif a_key in u07_primary_set:
                        u07_primary_frame_atom_keys_candidate.append(
                            copy.deepcopy(cand_atom["population_member_key"])
                        )
                    frame_atoms.append(
                        {
                            "coordinate_source": cand_atom[
                                "coordinate_source"
                            ],
                            "is_symmetry_image": cand_atom[
                                "is_symmetry_image"
                            ],
                            "atom_identity_key": list(a_key),
                            "parent_atom_identity_key": list(a_key),
                            "residue_identity_key": list(
                                cand_atom["parent_res_key"]
                            ),
                            "parent_residue_identity_key": list(
                                cand_atom["parent_res_key"]
                            ),
                            "symmetry_operation": cand_atom[
                                "symmetry_operation"
                            ],
                            "operation_index": cand_atom["operation_index"],
                            "lattice_translation": list(
                                cand_atom["lattice_translation"]
                            ),
                            "image_identity_key": copy.deepcopy(
                                cand_atom["image_identity_key"]
                            ),
                            "canonical_image_key": copy.deepcopy(
                                cand_atom["canonical_image_key"]
                            ),
                            "population_member_key": copy.deepcopy(
                                cand_atom["population_member_key"]
                            ),
                            "population_residue_key": copy.deepcopy(
                                cand_atom["population_residue_key"]
                            ),
                            "atom_name": cand_atom["atom_name"],
                            "element": cand_atom["element"],
                            "coordinates_xyz": [
                                cand_atom["x"],
                                cand_atom["y"],
                                cand_atom["z"],
                            ],
                            "occupancy": cand_atom["occupancy"],
                            "b_iso": cand_atom["b_iso"],
                            "distance_to_ligand_centroid_a": dist_to_centroid,
                        }
                    )
                else:
                    excluded_selected_residue_atoms.append(
                        {
                            "coordinate_source": cand_atom[
                                "coordinate_source"
                            ],
                            "is_symmetry_image": cand_atom[
                                "is_symmetry_image"
                            ],
                            "atom_identity_key": list(a_key),
                            "parent_atom_identity_key": list(a_key),
                            "residue_identity_key": list(
                                cand_atom["parent_res_key"]
                            ),
                            "parent_residue_identity_key": list(
                                cand_atom["parent_res_key"]
                            ),
                            "symmetry_operation": cand_atom[
                                "symmetry_operation"
                            ],
                            "operation_index": cand_atom["operation_index"],
                            "lattice_translation": list(
                                cand_atom["lattice_translation"]
                            ),
                            "image_identity_key": copy.deepcopy(
                                cand_atom["image_identity_key"]
                            ),
                            "canonical_image_key": copy.deepcopy(
                                cand_atom["canonical_image_key"]
                            ),
                            "population_member_key": copy.deepcopy(
                                cand_atom["population_member_key"]
                            ),
                            "population_residue_key": copy.deepcopy(
                                cand_atom["population_residue_key"]
                            ),
                            "atom_name": cand_atom["atom_name"],
                            "element": cand_atom["element"],
                            "is_hydrogen": cand_atom["is_hydrogen"],
                            "distance_to_ligand_centroid_a": dist_to_centroid,
                            "exclusion_reason": a_excl_reason,
                        }
                    )

        u07_primary_frame_complete = not frame_has_unresolved_u07_backbone_tie
        u07_primary_frame_status = (
            "resolved" if u07_primary_frame_complete else "unresolved_tie"
        )
        u07_primary_frame_atom_keys: list[list[Any]] | None = (
            u07_primary_frame_atom_keys_candidate
            if u07_primary_frame_complete
            else None
        )

        frame_coords = [
            (
                a["coordinates_xyz"][0],
                a["coordinates_xyz"][1],
                a["coordinates_xyz"][2],
            )
            for a in frame_atoms
        ]
        rank_diag = _compute_exact_point_set_rank_and_diagnostics(
            frame_coords,
            atom_keys=frame_population_member_keys,
        )
        coord_rank = rank_diag["coordinate_matrix_rank"]

        if len(frame_atoms) < 3:
            in_scope_frame_count_and_rank_usable = False
            in_scope_frame_status = RECEPTOR_FRAME_STATUS_INSUFFICIENT_COUNT
            count_or_rank_gap_reason: str | None = (
                f"Selected receptor Kabsch frame for ligand {list(lig_res_key)} "
                f"has only {len(frame_atoms)} eligible N/CA/C atom(s) (< 3 minimum "
                f"required for a noncollinear alignment frame)."
            )
        elif coord_rank == 0:
            in_scope_frame_count_and_rank_usable = False
            in_scope_frame_status = RECEPTOR_FRAME_STATUS_COINCIDENT_RANK_0
            count_or_rank_gap_reason = (
                f"Selected receptor Kabsch frame for ligand {list(lig_res_key)} "
                f"has coordinate_matrix_rank=0 (all {len(frame_atoms)} points coincide)."
            )
        elif coord_rank == 1:
            in_scope_frame_count_and_rank_usable = False
            in_scope_frame_status = RECEPTOR_FRAME_STATUS_COLLINEAR_RANK_1
            count_or_rank_gap_reason = (
                f"Selected receptor Kabsch frame for ligand {list(lig_res_key)} "
                f"is collinear (coordinate_matrix_rank=1 across {len(frame_atoms)} points) "
                f"and cannot define a usable alignment frame."
            )
        else:
            in_scope_frame_count_and_rank_usable = True
            in_scope_frame_status = RECEPTOR_FRAME_STATUS_USABLE
            count_or_rank_gap_reason = None

        if not in_scope_frame_count_and_rank_usable:
            in_scope_all_frames_count_and_rank_usable = False
            assert count_or_rank_gap_reason is not None
            coverage_gaps.append(
                {
                    "gap_type": COVERAGE_GAP_INSUFFICIENT_RECEPTOR_KABSCH_FRAME,
                    "ligand_residue_key": list(lig_res_key),
                    "frame_atom_count": len(frame_atoms),
                    "coordinate_matrix_rank": coord_rank,
                    "frame_status": in_scope_frame_status,
                    "coverage_gap_reason": count_or_rank_gap_reason,
                }
            )

        # Supplied 5.0 A images never establish complete 10.0 A receptor frame symmetry coverage.
        sym_frame_gap_reason = (
            f"Supplied 5.0 A symmetry images do not establish complete 10.0 A "
            f"receptor Kabsch frame symmetry-mate or whole-residue centroid "
            f"coverage for ligand {list(lig_res_key)} "
            f"(symmetry_expansion_cutoff_a={SYMMETRY_EXPANSION_CUTOFF_A}, "
            f"receptor_frame_cutoff_a={RECEPTOR_FRAME_CUTOFF_A}, "
            f"expansion_completeness_status="
            f"{SUPPLIED_IMAGES_EXPANSION_COMPLETENESS_STATUS_UNASSESSED!r})."
        )
        coverage_gaps.append(
            {
                "gap_type": (
                    COVERAGE_GAP_UNVERIFIED_10A_RECEPTOR_FRAME_SYMMETRY
                ),
                "ligand_residue_key": list(lig_res_key),
                "receptor_frame_cutoff_a": RECEPTOR_FRAME_CUTOFF_A,
                "symmetry_expansion_cutoff_a": SYMMETRY_EXPANSION_CUTOFF_A,
                "expansion_completeness_status": (
                    SUPPLIED_IMAGES_EXPANSION_COMPLETENESS_STATUS_UNASSESSED
                ),
                "in_scope_frame_atom_count": len(frame_atoms),
                "in_scope_coordinate_matrix_rank": coord_rank,
                "in_scope_frame_status": in_scope_frame_status,
                "coverage_gap_reason": sym_frame_gap_reason,
            }
        )

        frame_usable = False
        frame_status = (
            in_scope_frame_status
            if not in_scope_frame_count_and_rank_usable
            else COVERAGE_GAP_UNVERIFIED_10A_RECEPTOR_FRAME_SYMMETRY
        )
        combined_gap_reason = (
            f"{count_or_rank_gap_reason} {sym_frame_gap_reason}"
            if count_or_rank_gap_reason is not None
            else sym_frame_gap_reason
        )

        receptor_kabsch_frame_10a = {
            "ligand_residue_key": list(lig_res_key),
            "cutoff_a": RECEPTOR_FRAME_CUTOFF_A,
            "symmetry_expansion_cutoff_a": SYMMETRY_EXPANSION_CUTOFF_A,
            "distance_boundary_operator": canonical_op,
            "declared_distance_boundary_operator": declared_op,
            "distance_membership_arithmetic_model": (
                DISTANCE_MEMBERSHIP_ARITHMETIC_MODEL
            ),
            "exact_source_decimal_geometry_predicate": False,
            "ligand_centroid_convention": centroid_policy,
            "ligand_centroid_atom_keys": centroid_atom_keys,
            "ligand_centroid_xyz": ligand_centroid_xyz,
            "receptor_residue_distance_mode": receptor_dist_mode,
            "altloc_conformer_selection_policy": altloc_policy,
            "flexible_terminal_tail_residues": copy.deepcopy(
                derived_sel["flexible_terminal_tail_residues"]
            ),
            "membership_coordinate_scope": (
                LOCAL_GEOMETRY_COORDINATE_SCOPE_ASU_PLUS_SUPPLIED_IMAGES
            ),
            "selected_receptor_residue_count": len(
                selected_receptor_residue_keys
            ),
            "selected_receptor_residue_keys": selected_receptor_residue_keys,
            "selected_receptor_residues": selected_receptor_residues,
            "excluded_receptor_residues": excluded_receptor_residues,
            "frame_atom_count": len(frame_atoms),
            "frame_atom_keys": frame_population_member_keys,
            "parent_frame_atom_keys": frame_atom_keys,
            "u07_primary_frame_status": u07_primary_frame_status,
            "u07_primary_frame_complete": u07_primary_frame_complete,
            "u07_primary_frame_atom_keys": u07_primary_frame_atom_keys,
            "frame_atoms": frame_atoms,
            "excluded_selected_residue_atoms": excluded_selected_residue_atoms,
            "rank_numerical_domain": rank_diag["rank_numerical_domain"],
            "frame_usability_scope": (
                FRAME_USABILITY_SCOPE_COUNT_AND_EXACT_AFFINE_RANK_ONLY
            ),
            "coordinate_matrix_rank": coord_rank,
            "max_pairwise_distance_sq_a2": rank_diag[
                "max_pairwise_distance_sq_a2"
            ],
            "max_pairwise_distance_sq_binary64_display_status": rank_diag[
                "max_pairwise_distance_sq_binary64_display_status"
            ],
            "max_pairwise_distance_sq_binary64_display_unavailable_reason": (
                rank_diag[
                    "max_pairwise_distance_sq_binary64_display_unavailable_reason"
                ]
            ),
            "max_pairwise_distance_sq_exact_rational": rank_diag[
                "max_pairwise_distance_sq_exact_rational"
            ],
            "max_pairwise_distance_witness_atom_keys": rank_diag[
                "max_pairwise_distance_witness_atom_keys"
            ],
            "rank_basis_origin_atom_key": rank_diag[
                "rank_basis_origin_atom_key"
            ],
            "rank_1_witness_atom_keys": rank_diag["rank_1_witness_atom_keys"],
            "rank_1_witness_displacement_exact_rational_xyz": rank_diag[
                "rank_1_witness_displacement_exact_rational_xyz"
            ],
            "rank_1_witness_vector_norm_sq_exact_rational": rank_diag[
                "rank_1_witness_vector_norm_sq_exact_rational"
            ],
            "rank_1_witness_vector_norm_sq_binary64_display_a2": rank_diag[
                "rank_1_witness_vector_norm_sq_binary64_display_a2"
            ],
            "rank_1_witness_vector_norm_sq_binary64_display_status": rank_diag[
                "rank_1_witness_vector_norm_sq_binary64_display_status"
            ],
            "rank_1_witness_vector_norm_sq_binary64_display_unavailable_reason": (
                rank_diag[
                    "rank_1_witness_vector_norm_sq_binary64_display_unavailable_reason"
                ]
            ),
            "rank_2_witness_atom_keys": rank_diag["rank_2_witness_atom_keys"],
            "rank_2_witness_cross_product_exact_rational_xyz": rank_diag[
                "rank_2_witness_cross_product_exact_rational_xyz"
            ],
            "rank_2_witness_cross_product_norm_sq_exact_rational": rank_diag[
                "rank_2_witness_cross_product_norm_sq_exact_rational"
            ],
            "rank_2_witness_cross_product_norm_sq_binary64_display_a4": rank_diag[
                "rank_2_witness_cross_product_norm_sq_binary64_display_a4"
            ],
            "rank_2_witness_cross_product_norm_sq_binary64_display_status": (
                rank_diag[
                    "rank_2_witness_cross_product_norm_sq_binary64_display_status"
                ]
            ),
            "rank_2_witness_cross_product_norm_sq_binary64_display_unavailable_reason": (
                rank_diag[
                    "rank_2_witness_cross_product_norm_sq_binary64_display_unavailable_reason"
                ]
            ),
            "rank_3_witness_atom_keys": rank_diag["rank_3_witness_atom_keys"],
            "rank_3_witness_scalar_triple_product_abs_exact_rational": rank_diag[
                "rank_3_witness_scalar_triple_product_abs_exact_rational"
            ],
            "rank_3_witness_scalar_triple_product_abs_binary64_display_a3": (
                rank_diag[
                    "rank_3_witness_scalar_triple_product_abs_binary64_display_a3"
                ]
            ),
            "rank_3_witness_scalar_triple_product_abs_binary64_display_status": (
                rank_diag[
                    "rank_3_witness_scalar_triple_product_abs_binary64_display_status"
                ]
            ),
            "rank_3_witness_scalar_triple_product_abs_binary64_display_unavailable_reason": (
                rank_diag[
                    "rank_3_witness_scalar_triple_product_abs_binary64_display_unavailable_reason"
                ]
            ),
            "receptor_frame_10a_symmetry_coverage_complete": False,
            "in_scope_frame_count_and_rank_usable": (
                in_scope_frame_count_and_rank_usable
            ),
            "in_scope_frame_status": in_scope_frame_status,
            "frame_usable": frame_usable,
            "frame_status": frame_status,
            "coverage_gap_reason": combined_gap_reason,
        }

        ligand_site_geometries.append(
            {
                "ligand_residue_key": list(lig_res_key),
                "unique_heavy_atom_count": lig_entry["unique_heavy_atom_count"],
                "anchor_coordinate_source": (
                    POPULATION_COORDINATE_SOURCE_ASU_PARENT
                ),
                "anchor_is_symmetry_image": False,
                "anchor_atom_keys": lig_anchor_keys,
                "ligand_centroid_convention": centroid_policy,
                "ligand_centroid_atom_keys": centroid_atom_keys,
                "ligand_centroid_xyz": ligand_centroid_xyz,
                "membership_coordinate_scope": (
                    LOCAL_GEOMETRY_COORDINATE_SCOPE_ASU_PLUS_SUPPLIED_IMAGES
                ),
                "binding_pocket_4a": binding_pocket_4a,
                "local_b_factor_shell_4a": local_b_factor_shell_4a,
                "local_b_factor_shell_5a": local_b_factor_shell_5a,
                "receptor_kabsch_frame_10a": receptor_kabsch_frame_10a,
            }
        )

    for pop_gap in population_incomplete_image_residue_gaps:
        coverage_gaps.append(pop_gap)

    if len(ligand_site_geometries) == 0:
        coverage_gaps.append(
            {
                "gap_type": "no_selected_ligand_for_receptor_kabsch_frame",
                "ligand_residue_key": None,
                "frame_atom_count": 0,
                "coordinate_matrix_rank": None,
                "frame_status": RECEPTOR_FRAME_STATUS_NOT_APPLICABLE_NO_LIGAND,
                "coverage_gap_reason": (
                    "No selected ligand residues are present (selected_ligand_count=0); "
                    "U11 10.0 A receptor Kabsch alignment frames are defined around "
                    "selected ligand centroids and are not derived for metal-only sites."
                ),
            }
        )
        coverage_gaps.append(
            {
                "gap_type": (
                    COVERAGE_GAP_UNVERIFIED_10A_RECEPTOR_FRAME_SYMMETRY
                ),
                "ligand_residue_key": None,
                "receptor_frame_cutoff_a": RECEPTOR_FRAME_CUTOFF_A,
                "symmetry_expansion_cutoff_a": SYMMETRY_EXPANSION_CUTOFF_A,
                "expansion_completeness_status": (
                    SUPPLIED_IMAGES_EXPANSION_COMPLETENESS_STATUS_UNASSESSED
                ),
                "in_scope_frame_atom_count": 0,
                "in_scope_coordinate_matrix_rank": None,
                "in_scope_frame_status": (
                    RECEPTOR_FRAME_STATUS_NOT_APPLICABLE_NO_LIGAND
                ),
                "coverage_gap_reason": (
                    "Supplied 5.0 A symmetry images do not establish complete 10.0 A "
                    "receptor Kabsch frame symmetry-mate or whole-residue centroid coverage."
                ),
            }
        )

    all_frames_usable = False
    if require_usable_frames:
        raise ValueError(
            f"Active-site receptor Kabsch alignment frame is unusable under "
            f"supplied 5.0 A symmetry images (coverage_gaps={coverage_gaps})."
        )

    local_geometry_status = LOCAL_GEOMETRY_STATUS_COVERAGE_GAP

    if (
        verified_inv["atoms"] != parent_inv_atoms_snapshot
        or verified_inv["inventory_sha256"] != parent_inv_sha_snapshot
    ):
        raise ValueError(
            "Internal invariant violation: parent 7-key atom inventory was "
            "modified during supplied-image population geometry derivation."
        )

    u07_projection_sha256 = canonical_json_sha256(
        {
            "population_scope": "non_hydrogen_heavy_atoms_only",
            "excludes_hydrogen_and_deuterium": True,
            "u07_projection_status": u07_projection_status,
            "u07_projection_complete": u07_projection_complete,
            "u07_primary_conformer_atom_keys": u07_primary_conformer_atom_keys,
            "resolved_primary_conformer_atom_keys": u07_resolved_primary_keys,
            "u07_secondary_altloc_atom_keys": u07_secondary_keys,
            "disordered_group_decisions": u07_disordered_decisions,
            "unresolved_tie_groups": u07_unresolved_tie_groups,
            "excluded_hydrogen_or_deuterium_atom_keys": (
                excluded_hydrogen_atom_keys
            ),
            "excluded_hydrogen_disordered_group_decisions": (
                excluded_h_disordered_decisions
            ),
            "excluded_hydrogen_unresolved_tie_groups": (
                excluded_h_unresolved_tie_groups
            ),
        }
    )
    _verify_required_expected_sha256(
        u07_projection_sha256,
        expected_u07_conformer_projection_sha256,
        field_name="expected_u07_conformer_projection_sha256",
    )

    payload_without_digest: dict[str, Any] = {
        "schema": ACTIVE_SITE_SUPPLIED_IMAGE_POPULATION_GEOMETRY_RECEIPT_SCHEMA,
        "contract_version": derived_sel["contract_version"],
        "target_id": derived_sel["target_id"],
        "model_num": int(verified_sym["model_num"]),
        "parent_model_sha256": verified_inv["parent_model_sha256"],
        "inventory_sha256": verified_inv["inventory_sha256"],
        "inventory_completeness_status": verified_inv[
            "inventory_completeness_status"
        ],
        "parent_bytes_verified": True,
        "parent_inventory_verified": True,
        "parent_inventory_unmodified": True,
        "appended_to_parent_inventory": False,
        "parent_dataset_id": derived_meta["parent_dataset_id"],
        "parent_mtz_sha256": derived_meta["parent_mtz_sha256"],
        "annotation_document_sha256": derived_cls[
            "annotation_document_sha256"
        ],
        "classification_contract_sha256": derived_cls[
            "classification_contract_sha256"
        ],
        "selection_document_sha256": derived_sel["selection_document_sha256"],
        "selection_contract_sha256": derived_sel["selection_contract_sha256"],
        "target_metadata_sha256": derived_meta["target_metadata_sha256"],
        "target_metadata_contract_sha256": derived_meta[
            "target_metadata_contract_sha256"
        ],
        "symmetry_context_sha256": verified_sym["symmetry_context_sha256"],
        "symmetry_context_contract_sha256": sym_contract_sha,
        "supplied_images_document_sha256": verified_sup[
            "supplied_images_document_sha256"
        ],
        "supplied_images_contract_sha256": verified_sup[
            "supplied_images_contract_sha256"
        ],
        "synthetic_example_convention_only": bool(
            derived_sel["synthetic_example_convention_only"]
        ),
        "user_selected_for_future_trials": False,
        "classification_authority_scope": (
            CLASSIFICATION_AUTHORITY_SCOPE_RETAINED_EVIDENCE
        ),
        "biological_truth_independently_verified": False,
        "metadata_archive_verification_status": (
            METADATA_ARCHIVE_VERIFICATION_STATUS_UNASSESSED
        ),
        "archive_truth_verified": False,
        "membership_coordinate_scope": (
            LOCAL_GEOMETRY_COORDINATE_SCOPE_ASU_PLUS_SUPPLIED_IMAGES
        ),
        "supplied_symmetry_images_evaluated": True,
        "supplied_image_transform_status": verified_sup[
            "supplied_image_transform_status"
        ],
        "supplied_image_transforms_verified": True,
        "supplied_image_count": verified_sup["supplied_image_count"],
        "admitted_supplied_image_count": len(admitted_supplied_images),
        "excluded_supplied_image_count": len(
            excluded_supplied_images_outside_5a
        ),
        "admitted_supplied_image_keys": [
            copy.deepcopy(c["canonical_image_key"])
            for c in admitted_supplied_images
        ],
        "excluded_supplied_image_keys": [
            copy.deepcopy(e["canonical_image_key"])
            for e in excluded_supplied_images_outside_5a
        ],
        "excluded_supplied_images_outside_5a": (
            excluded_supplied_images_outside_5a
        ),
        "distinct_parent_atom_count": verified_sup[
            "distinct_parent_atom_count"
        ],
        "asu_parent_atom_count": len(sorted_atoms),
        "combined_population_atom_count": len(population_candidates),
        "expansion_completeness_status": (
            SUPPLIED_IMAGES_EXPANSION_COMPLETENESS_STATUS_UNASSESSED
        ),
        "symmetry_expansion_completeness_status": (
            SUPPLIED_IMAGES_EXPANSION_COMPLETENESS_STATUS_UNASSESSED
        ),
        "symmetry_expansion_completeness_verified": False,
        "all_5a_symmetry_images_supplied_verified": False,
        "u11_symmetry_expansion_complete": False,
        "symmetry_expansion_applied": False,
        "special_position_merging_applied": False,
        "distance_membership_arithmetic_model": (
            DISTANCE_MEMBERSHIP_ARITHMETIC_MODEL
        ),
        "exact_source_decimal_geometry_predicate": False,
        "kabsch_frame_rank_numerical_domain": (
            RANK_NUMERICAL_DOMAIN_EXACT_BINARY64_RATIONAL
        ),
        "kabsch_frame_usability_scope": (
            FRAME_USABILITY_SCOPE_COUNT_AND_EXACT_AFFINE_RANK_ONLY
        ),
        "pose_rmsd_computed": False,
        "ligand_fit_performed": False,
        "maps_computed": False,
        "anomalous_peaks_computed": False,
        "prefreeze_ready": False,
        "local_geometry_status": local_geometry_status,
        "all_receptor_frames_usable": all_frames_usable,
        "in_scope_receptor_frames_count_and_rank_usable": (
            in_scope_all_frames_count_and_rank_usable
        ),
        "receptor_frame_10a_symmetry_coverage_complete": False,
        "whole_residue_centroid_coverage_complete": (
            whole_residue_centroid_coverage_complete
        ),
        "coverage_gap_count": len(coverage_gaps),
        "coverage_gaps": coverage_gaps,
        "supplied_image_residue_completeness_summary": (
            supplied_image_residue_completeness
        ),
        "u11_fixed_parameters": copy.deepcopy(U11_FIXED_SELECTION_PARAMETERS),
        "conventions": copy.deepcopy(derived_sel["conventions"]),
        "active_atom_inventory_scope": active_atom_inventory_scope,
        "u07_projection_status": u07_projection_status,
        "u07_projection_complete": u07_projection_complete,
        "u07_audit_gaps": u07_audit_gaps,
        "u07_conformer_projection": {
            "altloc_conformer_selection_policy": altloc_policy,
            "population_scope": "non_hydrogen_heavy_atoms_only",
            "excludes_hydrogen_and_deuterium": True,
            "u07_projection_status": u07_projection_status,
            "u07_projection_complete": u07_projection_complete,
            "full_inventory_atom_count": len(full_inventory_atom_keys),
            "full_inventory_atom_keys": full_inventory_atom_keys,
            "full_inventory_heavy_atom_count": len(
                full_inventory_heavy_atom_keys
            ),
            "full_inventory_heavy_atom_keys": full_inventory_heavy_atom_keys,
            "excluded_hydrogen_or_deuterium_atom_count": len(
                excluded_hydrogen_atom_keys
            ),
            "excluded_hydrogen_or_deuterium_atom_keys": (
                excluded_hydrogen_atom_keys
            ),
            "u07_primary_conformer_atom_count": (
                u07_primary_conformer_atom_count
            ),
            "u07_primary_conformer_atom_keys": u07_primary_conformer_atom_keys,
            "resolved_primary_conformer_atom_count": len(
                u07_resolved_primary_keys
            ),
            "resolved_primary_conformer_atom_keys": u07_resolved_primary_keys,
            "u07_secondary_altloc_atom_count": len(u07_secondary_keys),
            "u07_secondary_altloc_atom_keys": u07_secondary_keys,
            "disordered_group_count": len(u07_disordered_decisions),
            "disordered_group_decisions": u07_disordered_decisions,
            "unresolved_tie_count": len(u07_unresolved_tie_groups),
            "unresolved_tie_groups": u07_unresolved_tie_groups,
            "unresolved_tie_atom_count": len(u07_unresolved_tie_atom_keys),
            "unresolved_tie_atom_keys": u07_unresolved_tie_atom_keys,
            "excluded_hydrogen_disordered_group_count": len(
                excluded_h_disordered_decisions
            ),
            "excluded_hydrogen_disordered_group_decisions": (
                excluded_h_disordered_decisions
            ),
            "excluded_hydrogen_unresolved_tie_count": len(
                excluded_h_unresolved_tie_groups
            ),
            "excluded_hydrogen_unresolved_tie_groups": (
                excluded_h_unresolved_tie_groups
            ),
            "excluded_hydrogen_unresolved_tie_atom_count": len(
                excluded_h_unresolved_tie_atom_keys
            ),
            "excluded_hydrogen_unresolved_tie_atom_keys": (
                excluded_h_unresolved_tie_atom_keys
            ),
            "active_conformer_atom_count": len(active_conformer_atom_keys),
            "active_conformer_atom_keys": active_conformer_atom_keys,
        },
        "u07_conformer_projection_sha256": u07_projection_sha256,
        "modeled_metal_site_count": len(modeled_metal_site_geometries),
        "eligible_modeled_metal_site_count": eligible_modeled_metal_site_count,
        "excluded_nonprimary_metal_site_count": (
            excluded_nonprimary_metal_site_count
        ),
        "modeled_metal_site_geometries": modeled_metal_site_geometries,
        "selected_ligand_site_count": len(ligand_site_geometries),
        "ligand_site_geometries": ligand_site_geometries,
    }
    stamped_without_digest = stamp_result_free_receipt(payload_without_digest)
    geometry_contract_sha = canonical_json_sha256(stamped_without_digest)
    _verify_required_expected_sha256(
        geometry_contract_sha,
        expected_local_geometry_contract_sha256,
        field_name="expected_local_geometry_contract_sha256",
    )
    return stamp_result_free_receipt(
        {
            **payload_without_digest,
            "local_geometry_contract_sha256": geometry_contract_sha,
        }
    )


def validate_active_site_supplied_image_population_geometry_contract(
    *,
    parent_model_bytes: bytes,
    annotation_document: Mapping[str, Any] | bytes,
    selection_document: Mapping[str, Any] | bytes,
    target_metadata_document: Mapping[str, Any] | bytes,
    symmetry_context_document: Mapping[str, Any] | bytes,
    supplied_images_document: Mapping[str, Any] | bytes,
    inventory_record: Mapping[str, Any] | None = None,
    classification_record: Mapping[str, Any] | None = None,
    selection_contract_record: Mapping[str, Any] | None = None,
    target_metadata_contract_record: Mapping[str, Any] | None = None,
    symmetry_context_record: Mapping[str, Any] | None = None,
    supplied_images_record: Mapping[str, Any] | None = None,
    require_usable_frames: bool = False,
    expected_parent_model_sha256: str | None = None,
    expected_inventory_sha256: str | None = None,
    expected_annotation_document_sha256: str | None = None,
    expected_classification_contract_sha256: str | None = None,
    expected_selection_document_sha256: str | None = None,
    expected_selection_contract_sha256: str | None = None,
    expected_target_metadata_sha256: str | None = None,
    expected_target_metadata_contract_sha256: str | None = None,
    expected_symmetry_context_sha256: str | None = None,
    expected_symmetry_context_contract_sha256: str | None = None,
    expected_supplied_images_document_sha256: str | None = None,
    expected_supplied_images_contract_sha256: str | None = None,
    expected_u07_conformer_projection_sha256: str | None = None,
    expected_local_geometry_contract_sha256: str | None = None,
    expected_target_id: str | None = None,
    expected_parent_dataset_id: str | None = None,
    expected_parent_mtz_sha256: str | None = None,
) -> dict[str, Any]:
    """Validate and derive the Stage 3 active-site supplied-image population geometry contract."""
    return derive_active_site_supplied_image_population_geometry(
        parent_model_bytes=parent_model_bytes,
        annotation_document=annotation_document,
        selection_document=selection_document,
        target_metadata_document=target_metadata_document,
        symmetry_context_document=symmetry_context_document,
        supplied_images_document=supplied_images_document,
        inventory_record=inventory_record,
        classification_record=classification_record,
        selection_contract_record=selection_contract_record,
        target_metadata_contract_record=target_metadata_contract_record,
        symmetry_context_record=symmetry_context_record,
        supplied_images_record=supplied_images_record,
        require_usable_frames=require_usable_frames,
        expected_parent_model_sha256=expected_parent_model_sha256,
        expected_inventory_sha256=expected_inventory_sha256,
        expected_annotation_document_sha256=expected_annotation_document_sha256,
        expected_classification_contract_sha256=expected_classification_contract_sha256,
        expected_selection_document_sha256=expected_selection_document_sha256,
        expected_selection_contract_sha256=expected_selection_contract_sha256,
        expected_target_metadata_sha256=expected_target_metadata_sha256,
        expected_target_metadata_contract_sha256=expected_target_metadata_contract_sha256,
        expected_symmetry_context_sha256=expected_symmetry_context_sha256,
        expected_symmetry_context_contract_sha256=expected_symmetry_context_contract_sha256,
        expected_supplied_images_document_sha256=expected_supplied_images_document_sha256,
        expected_supplied_images_contract_sha256=expected_supplied_images_contract_sha256,
        expected_u07_conformer_projection_sha256=expected_u07_conformer_projection_sha256,
        expected_local_geometry_contract_sha256=expected_local_geometry_contract_sha256,
        expected_target_id=expected_target_id,
        expected_parent_dataset_id=expected_parent_dataset_id,
        expected_parent_mtz_sha256=expected_parent_mtz_sha256,
    )


def verify_active_site_supplied_image_population_geometry_record(
    population_geometry_record: Mapping[str, Any] | bytes,
    *,
    parent_model_bytes: bytes,
    annotation_document: Mapping[str, Any] | bytes,
    selection_document: Mapping[str, Any] | bytes,
    target_metadata_document: Mapping[str, Any] | bytes,
    symmetry_context_document: Mapping[str, Any] | bytes,
    supplied_images_document: Mapping[str, Any] | bytes,
    inventory_record: Mapping[str, Any] | None = None,
    classification_record: Mapping[str, Any] | None = None,
    selection_contract_record: Mapping[str, Any] | None = None,
    target_metadata_contract_record: Mapping[str, Any] | None = None,
    symmetry_context_record: Mapping[str, Any] | None = None,
    supplied_images_record: Mapping[str, Any] | None = None,
    require_usable_frames: bool = False,
    expected_local_geometry_contract_sha256: str | None = None,
    expected_u07_conformer_projection_sha256: str | None = None,
    expected_symmetry_context_sha256: str | None = None,
    expected_symmetry_context_contract_sha256: str | None = None,
    expected_supplied_images_document_sha256: str | None = None,
    expected_supplied_images_contract_sha256: str | None = None,
) -> dict[str, Any]:
    """Verify a Stage 3 supplied-image population geometry receipt by full source replay."""
    if not isinstance(parent_model_bytes, bytes):
        raise ValueError(
            "verify_active_site_supplied_image_population_geometry_record "
            "requires raw parent_model_bytes (bytes)."
        )
    if annotation_document is None:
        raise ValueError(
            "verify_active_site_supplied_image_population_geometry_record "
            "requires annotation_document source replay."
        )
    if selection_document is None:
        raise ValueError(
            "verify_active_site_supplied_image_population_geometry_record "
            "requires selection_document source replay."
        )
    if target_metadata_document is None:
        raise ValueError(
            "verify_active_site_supplied_image_population_geometry_record "
            "requires target_metadata_document source replay."
        )
    if symmetry_context_document is None:
        raise ValueError(
            "verify_active_site_supplied_image_population_geometry_record "
            "requires symmetry_context_document source replay."
        )
    if supplied_images_document is None:
        raise ValueError(
            "verify_active_site_supplied_image_population_geometry_record "
            "requires supplied_images_document source replay."
        )

    loaded_rec, _ = _parse_population_or_registry_receipt_or_mapping(
        population_geometry_record,
        field_name="population_geometry_record",
        enforce_supplied_images_frame_gap=True,
    )
    raw_schema = validate_non_empty_str(
        loaded_rec.get("schema"),
        field_name="population_geometry_record.schema",
    )
    if raw_schema != ACTIVE_SITE_SUPPLIED_IMAGE_POPULATION_GEOMETRY_RECEIPT_SCHEMA:
        raise ValueError(
            f"population_geometry_record.schema must be "
            f"{ACTIVE_SITE_SUPPLIED_IMAGE_POPULATION_GEOMETRY_RECEIPT_SCHEMA!r}, "
            f"got {raw_schema!r} (ASU-to-expanded relabeling is forbidden)."
        )
    if (
        loaded_rec.get("membership_coordinate_scope")
        != LOCAL_GEOMETRY_COORDINATE_SCOPE_ASU_PLUS_SUPPLIED_IMAGES
        or loaded_rec.get("supplied_symmetry_images_evaluated") is not True
    ):
        raise ValueError(
            "population_geometry_record has invalid membership_coordinate_scope "
            "or supplied_symmetry_images_evaluated flag (ASU-to-expanded "
            "relabeling is forbidden)."
        )

    claimed_sha = validate_sha256(
        loaded_rec.get("local_geometry_contract_sha256"),
        field_name="population_geometry_record.local_geometry_contract_sha256",
    )
    _verify_required_expected_sha256(
        claimed_sha,
        expected_local_geometry_contract_sha256,
        field_name="expected_local_geometry_contract_sha256",
    )

    without_sha = {
        k: v
        for k, v in loaded_rec.items()
        if k != "local_geometry_contract_sha256"
    }
    recomputed_payload_sha = canonical_json_sha256(
        stamp_result_free_receipt(without_sha)
    )
    if recomputed_payload_sha != claimed_sha:
        raise ValueError(
            f"population_geometry_record.local_geometry_contract_sha256 mismatch: "
            f"claimed {claimed_sha}, recomputed {recomputed_payload_sha}."
        )

    recomputed = derive_active_site_supplied_image_population_geometry(
        parent_model_bytes=parent_model_bytes,
        annotation_document=annotation_document,
        selection_document=selection_document,
        target_metadata_document=target_metadata_document,
        symmetry_context_document=symmetry_context_document,
        supplied_images_document=supplied_images_document,
        inventory_record=inventory_record,
        classification_record=classification_record,
        selection_contract_record=selection_contract_record,
        target_metadata_contract_record=target_metadata_contract_record,
        symmetry_context_record=symmetry_context_record,
        supplied_images_record=supplied_images_record,
        require_usable_frames=require_usable_frames,
        expected_u07_conformer_projection_sha256=expected_u07_conformer_projection_sha256,
        expected_symmetry_context_sha256=expected_symmetry_context_sha256,
        expected_symmetry_context_contract_sha256=expected_symmetry_context_contract_sha256,
        expected_supplied_images_document_sha256=expected_supplied_images_document_sha256,
        expected_supplied_images_contract_sha256=expected_supplied_images_contract_sha256,
        expected_local_geometry_contract_sha256=expected_local_geometry_contract_sha256,
    )
    if (
        dict(loaded_rec) != recomputed
        or not _strict_symmetry_receipt_values_equal(
            dict(loaded_rec), recomputed
        )
        or canonical_json_bytes(loaded_rec) != canonical_json_bytes(recomputed)
    ):
        raise ValueError(
            "Supplied population_geometry_record disagrees with recomputed "
            "supplied-image population geometry from parent_model_bytes and "
            "source document replay."
        )
    return recomputed


def _validate_registry_expected_pins(
    *,
    symmetry_context_document: Any,
    supplied_images_document: Any,
    expected_parent_model_sha256: str | None = None,
    expected_inventory_sha256: str | None = None,
    expected_annotation_document_sha256: str | None = None,
    expected_classification_contract_sha256: str | None = None,
    expected_selection_document_sha256: str | None = None,
    expected_selection_contract_sha256: str | None = None,
    expected_target_metadata_sha256: str | None = None,
    expected_target_metadata_contract_sha256: str | None = None,
    expected_symmetry_context_sha256: str | None = None,
    expected_symmetry_context_contract_sha256: str | None = None,
    expected_supplied_images_document_sha256: str | None = None,
    expected_supplied_images_contract_sha256: str | None = None,
    expected_u07_conformer_projection_sha256: str | None = None,
    expected_local_geometry_contract_sha256: str | None = None,
    expected_registry_contract_sha256: str | None = None,
    expected_target_id: str | None = None,
    expected_parent_dataset_id: str | None = None,
    expected_parent_mtz_sha256: str | None = None,
) -> None:
    """Validate format and source-presence applicability of all expected registry pins."""
    for field_name, sha_val in (
        ("expected_parent_model_sha256", expected_parent_model_sha256),
        ("expected_inventory_sha256", expected_inventory_sha256),
        (
            "expected_annotation_document_sha256",
            expected_annotation_document_sha256,
        ),
        (
            "expected_classification_contract_sha256",
            expected_classification_contract_sha256,
        ),
        (
            "expected_selection_document_sha256",
            expected_selection_document_sha256,
        ),
        (
            "expected_selection_contract_sha256",
            expected_selection_contract_sha256,
        ),
        ("expected_target_metadata_sha256", expected_target_metadata_sha256),
        (
            "expected_target_metadata_contract_sha256",
            expected_target_metadata_contract_sha256,
        ),
        (
            "expected_symmetry_context_sha256",
            expected_symmetry_context_sha256,
        ),
        (
            "expected_symmetry_context_contract_sha256",
            expected_symmetry_context_contract_sha256,
        ),
        (
            "expected_supplied_images_document_sha256",
            expected_supplied_images_document_sha256,
        ),
        (
            "expected_supplied_images_contract_sha256",
            expected_supplied_images_contract_sha256,
        ),
        (
            "expected_u07_conformer_projection_sha256",
            expected_u07_conformer_projection_sha256,
        ),
        (
            "expected_local_geometry_contract_sha256",
            expected_local_geometry_contract_sha256,
        ),
        (
            "expected_registry_contract_sha256",
            expected_registry_contract_sha256,
        ),
        ("expected_parent_mtz_sha256", expected_parent_mtz_sha256),
    ):
        if sha_val is not None:
            validate_sha256(sha_val, field_name=field_name)

    if expected_target_id is not None:
        validate_non_empty_str(expected_target_id, field_name="expected_target_id")
    if expected_parent_dataset_id is not None:
        validate_non_empty_str(
            expected_parent_dataset_id,
            field_name="expected_parent_dataset_id",
        )

    if symmetry_context_document is None:
        if expected_symmetry_context_sha256 is not None:
            raise ValueError(
                "expected_symmetry_context_sha256 cannot be specified when "
                "symmetry_context_document is absent."
            )
        if expected_symmetry_context_contract_sha256 is not None:
            raise ValueError(
                "expected_symmetry_context_contract_sha256 cannot be specified "
                "when symmetry_context_document is absent."
            )

    if supplied_images_document is None:
        if expected_supplied_images_document_sha256 is not None:
            raise ValueError(
                "expected_supplied_images_document_sha256 cannot be specified "
                "when supplied_images_document is absent."
            )
        if expected_supplied_images_contract_sha256 is not None:
            raise ValueError(
                "expected_supplied_images_contract_sha256 cannot be specified "
                "when supplied_images_document is absent."
            )


def derive_active_site_result_free_registry(
    *,
    parent_model_bytes: bytes,
    annotation_document: Mapping[str, Any] | bytes,
    selection_document: Mapping[str, Any] | bytes,
    target_metadata_document: Mapping[str, Any] | bytes,
    symmetry_context_document: Mapping[str, Any] | bytes | None = None,
    supplied_images_document: Mapping[str, Any] | bytes | None = None,
    inventory_record: Mapping[str, Any] | None = None,
    classification_record: Mapping[str, Any] | None = None,
    selection_contract_record: Mapping[str, Any] | None = None,
    target_metadata_contract_record: Mapping[str, Any] | None = None,
    symmetry_context_record: Mapping[str, Any] | None = None,
    supplied_images_record: Mapping[str, Any] | None = None,
    local_geometry_record: Mapping[str, Any] | None = None,
    population_geometry_record: Mapping[str, Any] | None = None,
    require_usable_frames: bool = False,
    expected_parent_model_sha256: str | None = None,
    expected_inventory_sha256: str | None = None,
    expected_annotation_document_sha256: str | None = None,
    expected_classification_contract_sha256: str | None = None,
    expected_selection_document_sha256: str | None = None,
    expected_selection_contract_sha256: str | None = None,
    expected_target_metadata_sha256: str | None = None,
    expected_target_metadata_contract_sha256: str | None = None,
    expected_symmetry_context_sha256: str | None = None,
    expected_symmetry_context_contract_sha256: str | None = None,
    expected_supplied_images_document_sha256: str | None = None,
    expected_supplied_images_contract_sha256: str | None = None,
    expected_u07_conformer_projection_sha256: str | None = None,
    expected_local_geometry_contract_sha256: str | None = None,
    expected_registry_contract_sha256: str | None = None,
    expected_target_id: str | None = None,
    expected_parent_dataset_id: str | None = None,
    expected_parent_mtz_sha256: str | None = None,
) -> dict[str, Any]:
    """Assemble and replay the Stage 3 result-free active-site registry from raw source inputs.

    Retains all context/image source and contract SHA-256 pins and separately reports:
      1. parent inventory completeness,
      2. selection resolution,
      3. metadata provenance,
      4. image transform validity,
      5. expansion completeness,
      6. local geometry status, and
      7. receptor frame usability.

    Internal numerical success never becomes expansion-complete, prefrozen, or Stage 4 ready.
    """
    if not isinstance(parent_model_bytes, bytes):
        raise ValueError(
            "derive_active_site_result_free_registry requires raw "
            "parent_model_bytes (bytes)."
        )
    if annotation_document is None:
        raise ValueError(
            "derive_active_site_result_free_registry requires "
            "annotation_document source replay."
        )
    if selection_document is None:
        raise ValueError(
            "derive_active_site_result_free_registry requires "
            "selection_document source replay."
        )
    if target_metadata_document is None:
        raise ValueError(
            "derive_active_site_result_free_registry requires "
            "target_metadata_document source replay."
        )
    if not isinstance(require_usable_frames, bool):
        raise ValueError("require_usable_frames must be a boolean.")

    _validate_registry_expected_pins(
        symmetry_context_document=symmetry_context_document,
        supplied_images_document=supplied_images_document,
        expected_parent_model_sha256=expected_parent_model_sha256,
        expected_inventory_sha256=expected_inventory_sha256,
        expected_annotation_document_sha256=expected_annotation_document_sha256,
        expected_classification_contract_sha256=expected_classification_contract_sha256,
        expected_selection_document_sha256=expected_selection_document_sha256,
        expected_selection_contract_sha256=expected_selection_contract_sha256,
        expected_target_metadata_sha256=expected_target_metadata_sha256,
        expected_target_metadata_contract_sha256=expected_target_metadata_contract_sha256,
        expected_symmetry_context_sha256=expected_symmetry_context_sha256,
        expected_symmetry_context_contract_sha256=expected_symmetry_context_contract_sha256,
        expected_supplied_images_document_sha256=expected_supplied_images_document_sha256,
        expected_supplied_images_contract_sha256=expected_supplied_images_contract_sha256,
        expected_u07_conformer_projection_sha256=expected_u07_conformer_projection_sha256,
        expected_local_geometry_contract_sha256=expected_local_geometry_contract_sha256,
        expected_registry_contract_sha256=expected_registry_contract_sha256,
        expected_target_id=expected_target_id,
        expected_parent_dataset_id=expected_parent_dataset_id,
        expected_parent_mtz_sha256=expected_parent_mtz_sha256,
    )

    verified_inv = derive_parent_atom_inventory_from_pdb_bytes(
        parent_model_bytes,
        expected_parent_model_sha256=expected_parent_model_sha256,
    )
    _verify_required_expected_sha256(
        verified_inv["inventory_sha256"],
        expected_inventory_sha256,
        field_name="expected_inventory_sha256",
    )
    if inventory_record is not None:
        _verify_inventory_record_integrity(
            inventory_record,
            parent_model_bytes=parent_model_bytes,
            expected_inventory=verified_inv,
        )

    model_numbers = verified_inv.get("model_numbers", [])
    if not isinstance(model_numbers, list) or len(model_numbers) != 1:
        raise ValueError(
            f"Active-site result-free registry requires a single-model parent "
            f"PDB inventory, got model_numbers={model_numbers!r}; multi-model "
            f"inventories are ambiguous and cannot silently select or drop a model."
        )
    active_model_num = validate_strict_int(
        model_numbers[0],
        field_name="verified_inventory.model_numbers[0]",
        min_value=1,
    )

    derived_cls = classify_parent_atom_inventory(
        verified_inv,
        annotation_document,
        parent_model_bytes=parent_model_bytes,
        require_parent_bytes_verified=True,
        expected_annotation_document_sha256=expected_annotation_document_sha256,
        expected_classification_contract_sha256=expected_classification_contract_sha256,
        expected_target_id=expected_target_id,
        expected_parent_model_sha256=expected_parent_model_sha256,
        expected_inventory_sha256=expected_inventory_sha256,
    )
    if classification_record is not None:
        checked_cls = _verify_classification_record_integrity(
            classification_record, verified_inventory=verified_inv
        )
        if (
            checked_cls != derived_cls
            or not _strict_receipt_values_equal(
                dict(classification_record), derived_cls
            )
            or canonical_json_bytes(classification_record)
            != canonical_json_bytes(derived_cls)
        ):
            raise ValueError(
                "Supplied classification_record disagrees with recomputed "
                "annotation_document classification at registry boundary."
            )

    prelim_meta = validate_active_site_target_metadata_contract(
        target_metadata_document,
        inventory_record=verified_inv,
        expected_target_metadata_sha256=expected_target_metadata_sha256,
        expected_target_metadata_contract_sha256=expected_target_metadata_contract_sha256,
        expected_target_id=expected_target_id,
        expected_parent_model_sha256=expected_parent_model_sha256,
        expected_inventory_sha256=expected_inventory_sha256,
        expected_parent_dataset_id=expected_parent_dataset_id,
        expected_parent_mtz_sha256=expected_parent_mtz_sha256,
    )
    derived_sel = validate_active_site_selection_contract(
        selection_document,
        inventory_record=verified_inv,
        classification_record=derived_cls,
        annotation_document=annotation_document,
        parent_model_bytes=parent_model_bytes,
        require_parent_bytes_verified=True,
        require_resolved=True,
        expected_selection_document_sha256=expected_selection_document_sha256,
        expected_selection_contract_sha256=expected_selection_contract_sha256,
        expected_classification_contract_sha256=expected_classification_contract_sha256,
        expected_annotation_document_sha256=expected_annotation_document_sha256,
        expected_target_id=prelim_meta["target_id"],
        expected_parent_model_sha256=expected_parent_model_sha256,
        expected_inventory_sha256=expected_inventory_sha256,
        expected_parent_dataset_id=prelim_meta["parent_dataset_id"],
        expected_parent_mtz_sha256=prelim_meta["parent_mtz_sha256"],
    )
    if selection_contract_record is not None:
        _verify_selection_contract_record_integrity(
            selection_contract_record,
            expected_selection_contract=derived_sel,
        )

    derived_meta = validate_active_site_target_metadata_contract(
        target_metadata_document,
        inventory_record=verified_inv,
        selection_contract_record=derived_sel,
        expected_target_metadata_sha256=expected_target_metadata_sha256,
        expected_target_metadata_contract_sha256=expected_target_metadata_contract_sha256,
        expected_target_id=derived_sel["target_id"],
        expected_parent_model_sha256=expected_parent_model_sha256,
        expected_inventory_sha256=expected_inventory_sha256,
        expected_parent_dataset_id=derived_sel["parent_dataset_id"],
        expected_parent_mtz_sha256=derived_sel["parent_mtz_sha256"],
    )
    if target_metadata_contract_record is not None:
        _verify_target_metadata_contract_record_integrity(
            target_metadata_contract_record,
            expected_target_metadata_contract=derived_meta,
        )

    sym_policy = derived_sel["conventions"]["symmetry_mate_inclusion_policy"][
        "selected_policy"
    ]

    if sym_policy == "include_symexp_within_5.0A":
        if symmetry_context_document is None:
            raise ValueError(
                "derive_active_site_result_free_registry requires "
                "symmetry_context_document when "
                "symmetry_mate_inclusion_policy == 'include_symexp_within_5.0A'."
            )
        if supplied_images_document is None:
            raise ValueError(
                "derive_active_site_result_free_registry requires "
                "supplied_images_document when "
                "symmetry_mate_inclusion_policy == 'include_symexp_within_5.0A'."
            )
        verified_sym = validate_active_site_symmetry_context_contract(
            symmetry_context_document,
            parent_model_bytes=parent_model_bytes,
            annotation_document=annotation_document,
            selection_document=selection_document,
            target_metadata_document=target_metadata_document,
            inventory_record=inventory_record,
            classification_record=classification_record,
            selection_contract_record=selection_contract_record,
            target_metadata_contract_record=target_metadata_contract_record,
            expected_parent_model_sha256=expected_parent_model_sha256,
            expected_inventory_sha256=expected_inventory_sha256,
            expected_annotation_document_sha256=expected_annotation_document_sha256,
            expected_classification_contract_sha256=expected_classification_contract_sha256,
            expected_selection_document_sha256=expected_selection_document_sha256,
            expected_selection_contract_sha256=expected_selection_contract_sha256,
            expected_target_metadata_sha256=expected_target_metadata_sha256,
            expected_target_metadata_contract_sha256=expected_target_metadata_contract_sha256,
            expected_symmetry_context_sha256=expected_symmetry_context_sha256,
            expected_symmetry_context_contract_sha256=expected_symmetry_context_contract_sha256,
            expected_target_id=derived_sel["target_id"],
            expected_parent_dataset_id=derived_meta["parent_dataset_id"],
            expected_parent_mtz_sha256=derived_meta["parent_mtz_sha256"],
        )
        verified_sup = validate_active_site_supplied_symmetry_images_contract(
            supplied_images_document,
            parent_model_bytes=parent_model_bytes,
            annotation_document=annotation_document,
            selection_document=selection_document,
            target_metadata_document=target_metadata_document,
            symmetry_context_document=symmetry_context_document,
            inventory_record=inventory_record,
            classification_record=classification_record,
            selection_contract_record=selection_contract_record,
            target_metadata_contract_record=target_metadata_contract_record,
            symmetry_context_record=symmetry_context_record,
            expected_parent_model_sha256=expected_parent_model_sha256,
            expected_inventory_sha256=expected_inventory_sha256,
            expected_annotation_document_sha256=expected_annotation_document_sha256,
            expected_classification_contract_sha256=expected_classification_contract_sha256,
            expected_selection_document_sha256=expected_selection_document_sha256,
            expected_selection_contract_sha256=expected_selection_contract_sha256,
            expected_target_metadata_sha256=expected_target_metadata_sha256,
            expected_target_metadata_contract_sha256=expected_target_metadata_contract_sha256,
            expected_symmetry_context_sha256=expected_symmetry_context_sha256,
            expected_symmetry_context_contract_sha256=expected_symmetry_context_contract_sha256,
            expected_supplied_images_document_sha256=expected_supplied_images_document_sha256,
            expected_supplied_images_contract_sha256=expected_supplied_images_contract_sha256,
            expected_target_id=derived_sel["target_id"],
            expected_parent_dataset_id=derived_meta["parent_dataset_id"],
            expected_parent_mtz_sha256=derived_meta["parent_mtz_sha256"],
        )
        geometry_rec = derive_active_site_supplied_image_population_geometry(
            parent_model_bytes=parent_model_bytes,
            annotation_document=annotation_document,
            selection_document=selection_document,
            target_metadata_document=target_metadata_document,
            symmetry_context_document=symmetry_context_document,
            supplied_images_document=supplied_images_document,
            inventory_record=inventory_record,
            classification_record=classification_record,
            selection_contract_record=selection_contract_record,
            target_metadata_contract_record=target_metadata_contract_record,
            symmetry_context_record=symmetry_context_record,
            supplied_images_record=supplied_images_record,
            require_usable_frames=require_usable_frames,
            expected_parent_model_sha256=expected_parent_model_sha256,
            expected_inventory_sha256=expected_inventory_sha256,
            expected_annotation_document_sha256=expected_annotation_document_sha256,
            expected_classification_contract_sha256=expected_classification_contract_sha256,
            expected_selection_document_sha256=expected_selection_document_sha256,
            expected_selection_contract_sha256=expected_selection_contract_sha256,
            expected_target_metadata_sha256=expected_target_metadata_sha256,
            expected_target_metadata_contract_sha256=expected_target_metadata_contract_sha256,
            expected_symmetry_context_sha256=expected_symmetry_context_sha256,
            expected_symmetry_context_contract_sha256=expected_symmetry_context_contract_sha256,
            expected_supplied_images_document_sha256=expected_supplied_images_document_sha256,
            expected_supplied_images_contract_sha256=expected_supplied_images_contract_sha256,
            expected_u07_conformer_projection_sha256=expected_u07_conformer_projection_sha256,
            expected_local_geometry_contract_sha256=expected_local_geometry_contract_sha256,
            expected_target_id=derived_sel["target_id"],
            expected_parent_dataset_id=derived_meta["parent_dataset_id"],
            expected_parent_mtz_sha256=derived_meta["parent_mtz_sha256"],
        )
        for sup_geom_arg in (local_geometry_record, population_geometry_record):
            if sup_geom_arg is not None:
                checked_pop_geom = (
                    verify_active_site_supplied_image_population_geometry_record(
                        sup_geom_arg,
                        parent_model_bytes=parent_model_bytes,
                        annotation_document=annotation_document,
                        selection_document=selection_document,
                        target_metadata_document=target_metadata_document,
                        symmetry_context_document=symmetry_context_document,
                        supplied_images_document=supplied_images_document,
                        inventory_record=inventory_record,
                        classification_record=classification_record,
                        selection_contract_record=selection_contract_record,
                        target_metadata_contract_record=target_metadata_contract_record,
                        symmetry_context_record=symmetry_context_record,
                        supplied_images_record=supplied_images_record,
                        require_usable_frames=require_usable_frames,
                    )
                )
                if (
                    checked_pop_geom != geometry_rec
                    or not _strict_symmetry_receipt_values_equal(
                        dict(sup_geom_arg), geometry_rec
                    )
                    or canonical_json_bytes(sup_geom_arg)
                    != canonical_json_bytes(geometry_rec)
                ):
                    raise ValueError(
                        "Supplied population/local geometry record disagrees "
                        "with recomputed supplied-image population geometry."
                    )
    else:
        if (
            supplied_images_document is not None
            or supplied_images_record is not None
            or population_geometry_record is not None
            or expected_supplied_images_document_sha256 is not None
            or expected_supplied_images_contract_sha256 is not None
        ):
            raise ValueError(
                "supplied_images_document / population_geometry_record / "
                "expected_supplied_images_*_sha256 cannot be used when "
                "symmetry_mate_inclusion_policy == 'asu_only'."
            )
        verified_sym = None
        if symmetry_context_record is not None and symmetry_context_document is None:
            raise ValueError(
                "derive_active_site_result_free_registry requires "
                "symmetry_context_document source replay when "
                "symmetry_context_record is provided."
            )
        if symmetry_context_document is not None:
            verified_sym = validate_active_site_symmetry_context_contract(
                symmetry_context_document,
                parent_model_bytes=parent_model_bytes,
                annotation_document=annotation_document,
                selection_document=selection_document,
                target_metadata_document=target_metadata_document,
                inventory_record=inventory_record,
                classification_record=classification_record,
                selection_contract_record=selection_contract_record,
                target_metadata_contract_record=target_metadata_contract_record,
                expected_parent_model_sha256=expected_parent_model_sha256,
                expected_inventory_sha256=expected_inventory_sha256,
                expected_annotation_document_sha256=expected_annotation_document_sha256,
                expected_classification_contract_sha256=expected_classification_contract_sha256,
                expected_selection_document_sha256=expected_selection_document_sha256,
                expected_selection_contract_sha256=expected_selection_contract_sha256,
                expected_target_metadata_sha256=expected_target_metadata_sha256,
                expected_target_metadata_contract_sha256=expected_target_metadata_contract_sha256,
                expected_symmetry_context_sha256=expected_symmetry_context_sha256,
                expected_symmetry_context_contract_sha256=expected_symmetry_context_contract_sha256,
                expected_target_id=derived_sel["target_id"],
                expected_parent_dataset_id=derived_meta["parent_dataset_id"],
                expected_parent_mtz_sha256=derived_meta["parent_mtz_sha256"],
            )
            if symmetry_context_record is not None:
                checked_sym_asu = verify_active_site_symmetry_context_record(
                    symmetry_context_record,
                    parent_model_bytes=parent_model_bytes,
                    annotation_document=annotation_document,
                    selection_document=selection_document,
                    target_metadata_document=target_metadata_document,
                    symmetry_context_document=symmetry_context_document,
                    inventory_record=inventory_record,
                    classification_record=classification_record,
                    selection_contract_record=selection_contract_record,
                    target_metadata_contract_record=target_metadata_contract_record,
                    expected_symmetry_context_sha256=expected_symmetry_context_sha256,
                    expected_symmetry_context_contract_sha256=expected_symmetry_context_contract_sha256,
                )
                if (
                    checked_sym_asu != verified_sym
                    or not _strict_symmetry_receipt_values_equal(
                        dict(symmetry_context_record), verified_sym
                    )
                    or canonical_json_bytes(symmetry_context_record)
                    != canonical_json_bytes(verified_sym)
                ):
                    raise ValueError(
                        "Supplied symmetry_context_record disagrees with "
                        "recomputed symmetry context at registry boundary."
                    )
        verified_sup = None
        geometry_rec = derive_active_site_local_geometry(
            parent_model_bytes=parent_model_bytes,
            annotation_document=annotation_document,
            selection_document=selection_document,
            inventory_record=inventory_record,
            classification_record=classification_record,
            selection_contract_record=selection_contract_record,
            require_usable_frames=require_usable_frames,
            expected_parent_model_sha256=expected_parent_model_sha256,
            expected_inventory_sha256=expected_inventory_sha256,
            expected_annotation_document_sha256=expected_annotation_document_sha256,
            expected_classification_contract_sha256=expected_classification_contract_sha256,
            expected_selection_document_sha256=expected_selection_document_sha256,
            expected_selection_contract_sha256=expected_selection_contract_sha256,
            expected_u07_conformer_projection_sha256=expected_u07_conformer_projection_sha256,
            expected_local_geometry_contract_sha256=expected_local_geometry_contract_sha256,
            expected_target_id=derived_sel["target_id"],
            expected_parent_dataset_id=derived_meta["parent_dataset_id"],
            expected_parent_mtz_sha256=derived_meta["parent_mtz_sha256"],
        )
        if local_geometry_record is not None:
            checked_asu_geom = verify_active_site_local_geometry_record(
                local_geometry_record,
                parent_model_bytes=parent_model_bytes,
                annotation_document=annotation_document,
                selection_document=selection_document,
                inventory_record=inventory_record,
                classification_record=classification_record,
                selection_contract_record=selection_contract_record,
                require_usable_frames=require_usable_frames,
            )
            if (
                checked_asu_geom != geometry_rec
                or not _strict_receipt_values_equal(
                    dict(local_geometry_record), geometry_rec
                )
                or canonical_json_bytes(local_geometry_record)
                != canonical_json_bytes(geometry_rec)
            ):
                raise ValueError(
                    "Supplied local_geometry_record disagrees with recomputed "
                    "ASU local geometry."
                )

    is_symexp_mode = sym_policy == "include_symexp_within_5.0A"
    selected_ligand_site_count = validate_strict_int(
        geometry_rec["selected_ligand_site_count"]
        if is_symexp_mode
        else geometry_rec["selected_ligand_count"],
        field_name=(
            "population_geometry_record.selected_ligand_site_count"
            if is_symexp_mode
            else "local_geometry_record.selected_ligand_count"
        ),
        min_value=0,
    )
    sym_ctx_sha = (
        verified_sym["symmetry_context_sha256"]
        if verified_sym is not None
        else None
    )
    sym_ctx_contract_sha = (
        verified_sym["symmetry_context_contract_sha256"]
        if verified_sym is not None
        else None
    )
    sup_img_doc_sha = (
        verified_sup["supplied_images_document_sha256"]
        if verified_sup is not None
        else None
    )
    sup_img_contract_sha = (
        verified_sup["supplied_images_contract_sha256"]
        if verified_sup is not None
        else None
    )
    sup_transform_status = (
        verified_sup["supplied_image_transform_status"]
        if verified_sup is not None
        else "not_applicable_asu_only"
    )
    sup_transforms_verified = bool(verified_sup is not None)
    sup_image_count = (
        int(verified_sup["supplied_image_count"])
        if verified_sup is not None
        else 0
    )
    sup_distinct_parent_count = (
        int(verified_sup["distinct_parent_atom_count"])
        if verified_sup is not None
        else 0
    )
    exp_comp_status = (
        SUPPLIED_IMAGES_EXPANSION_COMPLETENESS_STATUS_UNASSESSED
        if verified_sup is not None
        else SYMMETRY_EXPANSION_COMPLETENESS_STATUS_UNASSESSED
    )
    in_scope_frames_usable = bool(
        geometry_rec.get(
            "in_scope_receptor_frames_count_and_rank_usable",
            geometry_rec["all_receptor_frames_usable"],
        )
    )
    rec_frame_10a_sym_complete = bool(
        geometry_rec.get(
            "receptor_frame_10a_symmetry_coverage_complete",
            False,
        )
    )
    whole_res_centroid_complete = bool(
        geometry_rec.get(
            "whole_residue_centroid_coverage_complete",
            True,
        )
    )
    admitted_sup_image_count = (
        int(geometry_rec["admitted_supplied_image_count"])
        if is_symexp_mode
        else 0
    )
    excluded_sup_image_count = (
        int(geometry_rec["excluded_supplied_image_count"])
        if is_symexp_mode
        else 0
    )
    admitted_sup_image_keys = (
        copy.deepcopy(geometry_rec["admitted_supplied_image_keys"])
        if is_symexp_mode
        else []
    )
    excluded_sup_image_keys = (
        copy.deepcopy(geometry_rec["excluded_supplied_image_keys"])
        if is_symexp_mode
        else []
    )
    excluded_sup_images_outside_5a = (
        copy.deepcopy(geometry_rec["excluded_supplied_images_outside_5a"])
        if is_symexp_mode
        else []
    )

    source_and_contract_pins: dict[str, Any] = {
        "target_id": derived_sel["target_id"],
        "parent_dataset_id": derived_meta["parent_dataset_id"],
        "parent_mtz_sha256": derived_meta["parent_mtz_sha256"],
        "parent_model_sha256": verified_inv["parent_model_sha256"],
        "inventory_sha256": verified_inv["inventory_sha256"],
        "annotation_document_sha256": derived_cls[
            "annotation_document_sha256"
        ],
        "classification_contract_sha256": derived_cls[
            "classification_contract_sha256"
        ],
        "selection_document_sha256": derived_sel["selection_document_sha256"],
        "selection_contract_sha256": derived_sel["selection_contract_sha256"],
        "target_metadata_sha256": derived_meta["target_metadata_sha256"],
        "target_metadata_contract_sha256": derived_meta[
            "target_metadata_contract_sha256"
        ],
        "symmetry_context_sha256": sym_ctx_sha,
        "symmetry_context_contract_sha256": sym_ctx_contract_sha,
        "supplied_images_document_sha256": sup_img_doc_sha,
        "supplied_images_contract_sha256": sup_img_contract_sha,
        "u07_conformer_projection_sha256": geometry_rec[
            "u07_conformer_projection_sha256"
        ],
        "local_geometry_contract_sha256": geometry_rec[
            "local_geometry_contract_sha256"
        ],
    }

    component_status_reports: dict[str, Any] = {
        "parent_inventory_completeness": {
            "inventory_completeness_status": verified_inv[
                "inventory_completeness_status"
            ],
            "inventory_source_mode": verified_inv["inventory_source_mode"],
            "parent_bytes_verified": True,
            "parent_inventory_verified": True,
            "parent_inventory_unmodified": True,
            "appended_to_parent_inventory": False,
            "asu_parent_atom_count": len(verified_inv["atoms"]),
        },
        "selection_resolution": {
            "classification_status": derived_cls["classification_status"],
            "classification_authority_scope": (
                CLASSIFICATION_AUTHORITY_SCOPE_RETAINED_EVIDENCE
            ),
            "biological_truth_independently_verified": False,
            "selection_status": derived_sel["selection_status"],
            "selection_complete": True,
            "all_conventions_resolved": True,
            "unresolved_convention_count": 0,
            "symmetry_mate_inclusion_policy": sym_policy,
        },
        "metadata_provenance": {
            "metadata_archive_verification_status": (
                METADATA_ARCHIVE_VERIFICATION_STATUS_UNASSESSED
            ),
            "archive_truth_verified": False,
            "parent_dataset_id": derived_meta["parent_dataset_id"],
            "parent_mtz_sha256": derived_meta["parent_mtz_sha256"],
            "d_min": derived_meta["d_min"],
            "map_radius_branch": derived_meta["map_radius_branch"],
            "atomic_map_limiting_radius_a": derived_meta[
                "atomic_map_limiting_radius_a"
            ],
            "required_map_types": copy.deepcopy(
                derived_meta["required_map_types"]
            ),
            "anomalous_status": derived_meta["anomalous_status"],
            "wavelength_a": derived_meta["wavelength_a"],
            "anomalous_array_evidence": copy.deepcopy(
                derived_meta["anomalous_array_evidence"]
            ),
            "unavailable_reason": derived_meta["unavailable_reason"],
        },
        "image_transform_validity": {
            "supplied_image_transform_status": sup_transform_status,
            "supplied_image_transforms_verified": sup_transforms_verified,
            "symmetry_context_status": (
                verified_sym["symmetry_context_status"]
                if verified_sym is not None
                else "not_applicable_asu_only"
            ),
            "symmetry_context_verified": bool(verified_sym is not None),
            "supplied_image_count": sup_image_count,
            "distinct_parent_atom_count": sup_distinct_parent_count,
            "coordinate_authority": (
                SUPPLIED_SYMMETRY_IMAGES_COORDINATE_AUTHORITY
                if verified_sup is not None
                else "asu_parent_pdb_bytes"
            ),
        },
        "expansion_completeness": {
            "expansion_completeness_status": exp_comp_status,
            "symmetry_expansion_completeness_status": exp_comp_status,
            "symmetry_expansion_completeness_verified": False,
            "all_5a_symmetry_images_supplied_verified": False,
            "u11_symmetry_expansion_complete": False,
            "special_position_merging_applied": False,
        },
        "local_geometry_status": {
            "local_geometry_status": geometry_rec["local_geometry_status"],
            "membership_coordinate_scope": geometry_rec[
                "membership_coordinate_scope"
            ],
            "supplied_symmetry_images_evaluated": is_symexp_mode,
            "admitted_supplied_image_count": admitted_sup_image_count,
            "excluded_supplied_image_count": excluded_sup_image_count,
            "symmetry_expansion_applied": False,
            "modeled_metal_site_count": geometry_rec[
                "modeled_metal_site_count"
            ],
            "eligible_modeled_metal_site_count": geometry_rec[
                "eligible_modeled_metal_site_count"
            ],
            "selected_ligand_site_count": selected_ligand_site_count,
        },
        "frame_usability": {
            "all_receptor_frames_usable": geometry_rec[
                "all_receptor_frames_usable"
            ],
            "in_scope_receptor_frames_count_and_rank_usable": (
                in_scope_frames_usable
            ),
            "receptor_frame_10a_symmetry_coverage_complete": (
                rec_frame_10a_sym_complete
            ),
            "whole_residue_centroid_coverage_complete": (
                whole_res_centroid_complete
            ),
            "coverage_gap_count": len(geometry_rec["coverage_gaps"]),
            "coverage_gaps": copy.deepcopy(geometry_rec["coverage_gaps"]),
        },
    }

    payload_without_digest: dict[str, Any] = {
        "schema": ACTIVE_SITE_RESULT_FREE_REGISTRY_RECEIPT_SCHEMA,
        "contract_version": derived_sel["contract_version"],
        "registry_status": REGISTRY_STATUS_RESULT_FREE_RECORDED,
        "target_id": derived_sel["target_id"],
        "model_num": int(verified_sym["model_num"])
        if verified_sym is not None
        else active_model_num,
        "parent_dataset_id": derived_meta["parent_dataset_id"],
        "parent_mtz_sha256": derived_meta["parent_mtz_sha256"],
        "parent_model_sha256": verified_inv["parent_model_sha256"],
        "inventory_sha256": verified_inv["inventory_sha256"],
        "annotation_document_sha256": derived_cls[
            "annotation_document_sha256"
        ],
        "classification_contract_sha256": derived_cls[
            "classification_contract_sha256"
        ],
        "selection_document_sha256": derived_sel["selection_document_sha256"],
        "selection_contract_sha256": derived_sel["selection_contract_sha256"],
        "target_metadata_sha256": derived_meta["target_metadata_sha256"],
        "target_metadata_contract_sha256": derived_meta[
            "target_metadata_contract_sha256"
        ],
        "symmetry_context_sha256": sym_ctx_sha,
        "symmetry_context_contract_sha256": sym_ctx_contract_sha,
        "supplied_images_document_sha256": sup_img_doc_sha,
        "supplied_images_contract_sha256": sup_img_contract_sha,
        "u07_conformer_projection_sha256": geometry_rec[
            "u07_conformer_projection_sha256"
        ],
        "local_geometry_contract_sha256": geometry_rec[
            "local_geometry_contract_sha256"
        ],
        "source_and_contract_pins": source_and_contract_pins,
        "synthetic_example_convention_only": bool(
            derived_sel["synthetic_example_convention_only"]
        ),
        "user_selected_for_future_trials": False,
        "inventory_completeness_status": verified_inv[
            "inventory_completeness_status"
        ],
        "parent_bytes_verified": True,
        "parent_inventory_verified": True,
        "parent_inventory_unmodified": True,
        "appended_to_parent_inventory": False,
        "classification_status": derived_cls["classification_status"],
        "classification_authority_scope": (
            CLASSIFICATION_AUTHORITY_SCOPE_RETAINED_EVIDENCE
        ),
        "biological_truth_independently_verified": False,
        "selection_status": derived_sel["selection_status"],
        "selection_complete": True,
        "all_conventions_resolved": True,
        "metadata_archive_verification_status": (
            METADATA_ARCHIVE_VERIFICATION_STATUS_UNASSESSED
        ),
        "archive_truth_verified": False,
        "d_min": derived_meta["d_min"],
        "map_radius_branch": derived_meta["map_radius_branch"],
        "atomic_map_limiting_radius_a": derived_meta[
            "atomic_map_limiting_radius_a"
        ],
        "required_map_types": copy.deepcopy(
            derived_meta["required_map_types"]
        ),
        "anomalous_status": derived_meta["anomalous_status"],
        "wavelength_a": derived_meta["wavelength_a"],
        "anomalous_array_evidence": copy.deepcopy(
            derived_meta["anomalous_array_evidence"]
        ),
        "unavailable_reason": derived_meta["unavailable_reason"],
        "symmetry_context_status": (
            verified_sym["symmetry_context_status"]
            if verified_sym is not None
            else "not_applicable_asu_only"
        ),
        "symmetry_context_verified": bool(verified_sym is not None),
        "supplied_image_transform_status": sup_transform_status,
        "supplied_image_transforms_verified": sup_transforms_verified,
        "supplied_image_count": sup_image_count,
        "admitted_supplied_image_count": admitted_sup_image_count,
        "excluded_supplied_image_count": excluded_sup_image_count,
        "admitted_supplied_image_keys": admitted_sup_image_keys,
        "excluded_supplied_image_keys": excluded_sup_image_keys,
        "excluded_supplied_images_outside_5a": excluded_sup_images_outside_5a,
        "distinct_parent_atom_count": sup_distinct_parent_count,
        "expansion_completeness_status": exp_comp_status,
        "symmetry_expansion_completeness_status": exp_comp_status,
        "symmetry_expansion_completeness_verified": False,
        "all_5a_symmetry_images_supplied_verified": False,
        "u11_symmetry_expansion_complete": False,
        "symmetry_expansion_applied": False,
        "special_position_merging_applied": False,
        "membership_coordinate_scope": geometry_rec[
            "membership_coordinate_scope"
        ],
        "supplied_symmetry_images_evaluated": is_symexp_mode,
        "distance_membership_arithmetic_model": (
            DISTANCE_MEMBERSHIP_ARITHMETIC_MODEL
        ),
        "exact_source_decimal_geometry_predicate": False,
        "kabsch_frame_rank_numerical_domain": (
            RANK_NUMERICAL_DOMAIN_EXACT_BINARY64_RATIONAL
        ),
        "kabsch_frame_usability_scope": (
            FRAME_USABILITY_SCOPE_COUNT_AND_EXACT_AFFINE_RANK_ONLY
        ),
        "local_geometry_status": geometry_rec["local_geometry_status"],
        "all_receptor_frames_usable": geometry_rec[
            "all_receptor_frames_usable"
        ],
        "in_scope_receptor_frames_count_and_rank_usable": (
            in_scope_frames_usable
        ),
        "receptor_frame_10a_symmetry_coverage_complete": (
            rec_frame_10a_sym_complete
        ),
        "whole_residue_centroid_coverage_complete": (
            whole_res_centroid_complete
        ),
        "coverage_gap_count": len(geometry_rec["coverage_gaps"]),
        "coverage_gaps": copy.deepcopy(geometry_rec["coverage_gaps"]),
        "pose_rmsd_computed": False,
        "ligand_fit_performed": False,
        "maps_computed": False,
        "anomalous_peaks_computed": False,
        "prefreeze_ready": False,
        "component_status_reports": component_status_reports,
        "u11_fixed_parameters": copy.deepcopy(U11_FIXED_SELECTION_PARAMETERS),
        "conventions": copy.deepcopy(derived_sel["conventions"]),
        "u07_projection_status": geometry_rec["u07_projection_status"],
        "u07_projection_complete": geometry_rec["u07_projection_complete"],
        "u07_conformer_projection": copy.deepcopy(
            geometry_rec["u07_conformer_projection"]
        ),
        "supplied_image_residue_completeness_summary": copy.deepcopy(
            geometry_rec.get("supplied_image_residue_completeness_summary", [])
        ),
        "modeled_metal_site_count": geometry_rec["modeled_metal_site_count"],
        "eligible_modeled_metal_site_count": geometry_rec[
            "eligible_modeled_metal_site_count"
        ],
        "excluded_nonprimary_metal_site_count": geometry_rec[
            "excluded_nonprimary_metal_site_count"
        ],
        "modeled_metal_site_geometries": copy.deepcopy(
            geometry_rec["modeled_metal_site_geometries"]
        ),
        "selected_ligand_site_count": selected_ligand_site_count,
        "ligand_site_geometries": copy.deepcopy(
            geometry_rec["ligand_site_geometries"]
        ),
    }
    stamped_without_digest = stamp_result_free_receipt(payload_without_digest)
    registry_sha = canonical_json_sha256(stamped_without_digest)
    _verify_required_expected_sha256(
        registry_sha,
        expected_registry_contract_sha256,
        field_name="expected_registry_contract_sha256",
    )
    return stamp_result_free_receipt(
        {
            **payload_without_digest,
            "registry_contract_sha256": registry_sha,
        }
    )


def build_active_site_result_free_registry(
    **kwargs: Any,
) -> dict[str, Any]:
    """Alias for ``derive_active_site_result_free_registry``."""
    return derive_active_site_result_free_registry(**kwargs)


def validate_active_site_result_free_registry_contract(
    **kwargs: Any,
) -> dict[str, Any]:
    """Alias for ``derive_active_site_result_free_registry``."""
    return derive_active_site_result_free_registry(**kwargs)


def verify_active_site_result_free_registry_record(
    registry_record: Mapping[str, Any] | bytes,
    *,
    parent_model_bytes: bytes,
    annotation_document: Mapping[str, Any] | bytes,
    selection_document: Mapping[str, Any] | bytes,
    target_metadata_document: Mapping[str, Any] | bytes,
    symmetry_context_document: Mapping[str, Any] | bytes | None = None,
    supplied_images_document: Mapping[str, Any] | bytes | None = None,
    inventory_record: Mapping[str, Any] | None = None,
    classification_record: Mapping[str, Any] | None = None,
    selection_contract_record: Mapping[str, Any] | None = None,
    target_metadata_contract_record: Mapping[str, Any] | None = None,
    symmetry_context_record: Mapping[str, Any] | None = None,
    supplied_images_record: Mapping[str, Any] | None = None,
    local_geometry_record: Mapping[str, Any] | None = None,
    population_geometry_record: Mapping[str, Any] | None = None,
    require_usable_frames: bool = False,
    expected_parent_model_sha256: str | None = None,
    expected_inventory_sha256: str | None = None,
    expected_annotation_document_sha256: str | None = None,
    expected_classification_contract_sha256: str | None = None,
    expected_selection_document_sha256: str | None = None,
    expected_selection_contract_sha256: str | None = None,
    expected_target_metadata_sha256: str | None = None,
    expected_target_metadata_contract_sha256: str | None = None,
    expected_registry_contract_sha256: str | None = None,
    expected_local_geometry_contract_sha256: str | None = None,
    expected_u07_conformer_projection_sha256: str | None = None,
    expected_symmetry_context_sha256: str | None = None,
    expected_symmetry_context_contract_sha256: str | None = None,
    expected_supplied_images_document_sha256: str | None = None,
    expected_supplied_images_contract_sha256: str | None = None,
    expected_target_id: str | None = None,
    expected_parent_dataset_id: str | None = None,
    expected_parent_mtz_sha256: str | None = None,
) -> dict[str, Any]:
    """Verify a Stage 3 result-free active-site registry receipt by full source replay."""
    if not isinstance(parent_model_bytes, bytes):
        raise ValueError(
            "verify_active_site_result_free_registry_record requires raw "
            "parent_model_bytes (bytes)."
        )
    if annotation_document is None:
        raise ValueError(
            "verify_active_site_result_free_registry_record requires "
            "annotation_document source replay."
        )
    if selection_document is None:
        raise ValueError(
            "verify_active_site_result_free_registry_record requires "
            "selection_document source replay."
        )
    if target_metadata_document is None:
        raise ValueError(
            "verify_active_site_result_free_registry_record requires "
            "target_metadata_document source replay."
        )

    _validate_registry_expected_pins(
        symmetry_context_document=symmetry_context_document,
        supplied_images_document=supplied_images_document,
        expected_parent_model_sha256=expected_parent_model_sha256,
        expected_inventory_sha256=expected_inventory_sha256,
        expected_annotation_document_sha256=expected_annotation_document_sha256,
        expected_classification_contract_sha256=expected_classification_contract_sha256,
        expected_selection_document_sha256=expected_selection_document_sha256,
        expected_selection_contract_sha256=expected_selection_contract_sha256,
        expected_target_metadata_sha256=expected_target_metadata_sha256,
        expected_target_metadata_contract_sha256=expected_target_metadata_contract_sha256,
        expected_symmetry_context_sha256=expected_symmetry_context_sha256,
        expected_symmetry_context_contract_sha256=expected_symmetry_context_contract_sha256,
        expected_supplied_images_document_sha256=expected_supplied_images_document_sha256,
        expected_supplied_images_contract_sha256=expected_supplied_images_contract_sha256,
        expected_u07_conformer_projection_sha256=expected_u07_conformer_projection_sha256,
        expected_local_geometry_contract_sha256=expected_local_geometry_contract_sha256,
        expected_registry_contract_sha256=expected_registry_contract_sha256,
        expected_target_id=expected_target_id,
        expected_parent_dataset_id=expected_parent_dataset_id,
        expected_parent_mtz_sha256=expected_parent_mtz_sha256,
    )

    enforce_sym_frame_gap = supplied_images_document is not None
    loaded_rec, _ = _parse_population_or_registry_receipt_or_mapping(
        registry_record,
        field_name="registry_record",
        enforce_supplied_images_frame_gap=enforce_sym_frame_gap,
    )
    raw_schema = validate_non_empty_str(
        loaded_rec.get("schema"),
        field_name="registry_record.schema",
    )
    if raw_schema != ACTIVE_SITE_RESULT_FREE_REGISTRY_RECEIPT_SCHEMA:
        raise ValueError(
            f"registry_record.schema must be "
            f"{ACTIVE_SITE_RESULT_FREE_REGISTRY_RECEIPT_SCHEMA!r}, got "
            f"{raw_schema!r}."
        )

    claimed_sha = validate_sha256(
        loaded_rec.get("registry_contract_sha256"),
        field_name="registry_record.registry_contract_sha256",
    )
    _verify_required_expected_sha256(
        claimed_sha,
        expected_registry_contract_sha256,
        field_name="expected_registry_contract_sha256",
    )

    without_sha = {
        k: v
        for k, v in loaded_rec.items()
        if k != "registry_contract_sha256"
    }
    recomputed_payload_sha = canonical_json_sha256(
        stamp_result_free_receipt(without_sha)
    )
    if recomputed_payload_sha != claimed_sha:
        raise ValueError(
            f"registry_record.registry_contract_sha256 mismatch: "
            f"claimed {claimed_sha}, recomputed {recomputed_payload_sha}."
        )

    recomputed = derive_active_site_result_free_registry(
        parent_model_bytes=parent_model_bytes,
        annotation_document=annotation_document,
        selection_document=selection_document,
        target_metadata_document=target_metadata_document,
        symmetry_context_document=symmetry_context_document,
        supplied_images_document=supplied_images_document,
        inventory_record=inventory_record,
        classification_record=classification_record,
        selection_contract_record=selection_contract_record,
        target_metadata_contract_record=target_metadata_contract_record,
        symmetry_context_record=symmetry_context_record,
        supplied_images_record=supplied_images_record,
        local_geometry_record=local_geometry_record,
        population_geometry_record=population_geometry_record,
        require_usable_frames=require_usable_frames,
        expected_parent_model_sha256=expected_parent_model_sha256,
        expected_inventory_sha256=expected_inventory_sha256,
        expected_annotation_document_sha256=expected_annotation_document_sha256,
        expected_classification_contract_sha256=expected_classification_contract_sha256,
        expected_selection_document_sha256=expected_selection_document_sha256,
        expected_selection_contract_sha256=expected_selection_contract_sha256,
        expected_target_metadata_sha256=expected_target_metadata_sha256,
        expected_target_metadata_contract_sha256=expected_target_metadata_contract_sha256,
        expected_u07_conformer_projection_sha256=expected_u07_conformer_projection_sha256,
        expected_local_geometry_contract_sha256=expected_local_geometry_contract_sha256,
        expected_registry_contract_sha256=expected_registry_contract_sha256,
        expected_symmetry_context_sha256=expected_symmetry_context_sha256,
        expected_symmetry_context_contract_sha256=expected_symmetry_context_contract_sha256,
        expected_supplied_images_document_sha256=expected_supplied_images_document_sha256,
        expected_supplied_images_contract_sha256=expected_supplied_images_contract_sha256,
        expected_target_id=expected_target_id,
        expected_parent_dataset_id=expected_parent_dataset_id,
        expected_parent_mtz_sha256=expected_parent_mtz_sha256,
    )
    if (
        loaded_rec.get("membership_coordinate_scope")
        != recomputed["membership_coordinate_scope"]
        or loaded_rec.get("supplied_symmetry_images_evaluated")
        != recomputed["supplied_symmetry_images_evaluated"]
    ):
        raise ValueError(
            "ASU-to-expanded relabeling or membership_coordinate_scope mismatch "
            "detected in registry_record against source replay."
        )
    if (
        dict(loaded_rec) != recomputed
        or not _strict_symmetry_receipt_values_equal(
            dict(loaded_rec), recomputed
        )
        or canonical_json_bytes(loaded_rec) != canonical_json_bytes(recomputed)
    ):
        raise ValueError(
            "Supplied registry_record disagrees with recomputed result-free "
            "active-site registry from parent_model_bytes and source document "
            "replay."
        )
    return recomputed



