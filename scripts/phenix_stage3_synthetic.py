#!/usr/bin/env python3
"""Deterministic, neutral synthetic Stage 3 48-target source pool and raw byte constructors.

Scope and epistemic boundary:
- Registration status remains ``selected_decisions_recorded`` (never ``frozen_result_free``).
- Every JSON-compatible receipt or source-pool summary produced by this module stamps:
  ``synthetic_fixture: True``,
  ``held_out_enrolled: False``,
  ``frozen_result_free: False``,
  ``execution_authorized: False``,
  ``outcomes_included: False``,
  ``selected_identifier: None``.
- JSON-compatible target/pool summary receipts are strictly separated from the in-memory
  raw-byte source carriers so :func:`stamp_result_free_receipt` and
  :func:`canonical_json_sha256` operate only on strict JSON values while raw ``bytes``
  (``model_bytes``, ``mtz_bytes``, ``metadata_bytes``, ``ligand_cifs[*]["bytes"]``, and
  ``allowed_restraint_bytes_by_id``) are attached outside JSON stamping without stringifying
  bytes as fake byte evidence.
- All 48 synthetic targets (``T001``..``T048``, 12 per resolution tier ``T1``..``T4``,
  with 5 holo/metalloprotein targets per tier = 20 total, satisfying ``>= 4`` per tier
  and ``>= 16`` total) are constructed from inception with neutral raw coordinate,
  ligand-restraint CIF, and complete-metadata Gemmi MTZ bytes:
  * Symmetry-allowed unique reciprocal-ASU HKL reflections are enumerated via locked
    ``gemmi.SpaceGroup`` / ``gemmi.ReciprocalAsu`` across a complete resolution shell with
    tie-free resolution boundaries and scaled coherently per tier so every serialized MTZ
    achieves ``>= 90.0%`` physical reciprocal-ASU completeness in its actual observed
    resolution interval ``[d_min, d_max]``.
  * The synthetic MTZ constructor and serialized resolution/completeness extractor
    explicitly restrict their supported crystallographic domain to standard orthorhombic
    ``P 21 21 21`` (space group ``#19``, point group ``222``, primitive ``P`` lattice,
    standard ``SYMM`` operator set, and ``alpha == beta == gamma == 90.0`` unit cells
    compatible with ``P 21 21 21``), failing closed with ``ValueError`` on ``P 1``,
    non-standard settings (such as ``P 1 1 21``), higher-symmetry metric mismatches
    (such as ``P 4`` with unequal axes), or non-orthorhombic cells (#1613, #1614, #1615).
  * Authoritative ``d_min``, ``d_max``, ``expected_unique_asu_count``,
    ``observed_unique_asu_count``, ``missing_unique_asu_count``, and
    ``overall_completeness_percent`` are derived directly from the resulting serialized
    MTZ bytes and bound into ``metadata_bytes`` and outer JSON summary receipts.
  * Allowed restraint descriptors emit the exact 4-key custody contract
    ``{"restraint_id", "relpath", "sha256", "byte_length"}`` verified against
    ``allowed_restraint_bytes_by_id``.
  * Every polymer chain in every target is built with at least 26 standard amino-acid
    residues (``>= 25`` MMseqs2 sequence-screen floor) and exact 1-to-1 coordinate and
    ``residue_position_map`` correspondence.
- Importing this module performs zero file I/O and imports nothing from ``test_*.py``.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
import copy
from decimal import Decimal
from functools import lru_cache
import math
from pathlib import Path
import re
import struct
import sys
from typing import Any

import gemmi
import numpy as np

_SCRIPTS_DIR = Path(__file__).resolve().parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from audit_1sar_retained_evidence import (  # noqa: E402
    mtz_crystallographic_context,
    mtz_observations,
)
from phenix_stage2_profiles import resolution_tier  # noqa: E402
from phenix_stage3_contracts import (  # noqa: E402
    COMMITTED_DEV_EXCLUSIONS_MANIFEST_SHA256,
    REGISTRATION_STATUS,
    canonical_json_bytes,
    canonical_json_sha256,
    sha256_bytes,
    stamp_result_free_receipt,
    validate_non_empty_str,
    validate_pdb_accession,
    validate_portable_relpath,
    validate_strict_bool,
    validate_strict_int,
)
from phenix_stage3_intake import (  # noqa: E402
    COHORT_MIN_HOLO_PER_TIER,
    COHORT_MIN_HOLO_TOTAL,
    COHORT_REQUIRED_PER_TIER,
    COHORT_REQUIRED_TOTAL,
    MAX_COMPLETENESS_PERCENT,
    MIN_COMPLETENESS_PERCENT,
    TIER_IDS,
    load_development_exclusions,
)
from phenix_stage3_rsleep import (  # noqa: E402
    _normalize_and_validate_allowed_restraints,
    _retained_resolution_metrics,
)

SYNTHETIC_SOURCE_POOL_SCHEMA = "phenix_stage3_synthetic_source_pool_v1"
SYNTHETIC_TARGET_SOURCE_TUPLE_SCHEMA = (
    "phenix_stage3_synthetic_target_source_tuple_v1"
)

SYNTHETIC_POOL_TARGET_COUNT = COHORT_REQUIRED_TOTAL
SYNTHETIC_POOL_TARGETS_PER_TIER = COHORT_REQUIRED_PER_TIER
SYNTHETIC_POOL_HOLO_TARGETS_PER_TIER = 5
SYNTHETIC_POOL_TOTAL_HOLO_TARGETS = SYNTHETIC_POOL_HOLO_TARGETS_PER_TIER * len(
    TIER_IDS
)
SYNTHETIC_MIN_POLYMER_CHAIN_RESIDUES = 26

DEFAULT_MTZ_SELECTORS: dict[str, Any] = {
    "f_label": "FOBS",
    "sigf_label": "SIGFOBS",
    "free_flag_label": "R-free-flags",
    "valid_flag_set": [0, 1],
    "test_flag_value": 0,
}

REPRESENTATIVE_ANCILLARY_MTZ_TARGET_IDS: tuple[str, ...] = (
    "T001",
    "T013",
    "T025",
    "T037",
)

REPRESENTATIVE_MULTI_CHAIN_T16_TARGET_IDS: tuple[str, ...] = (
    "T001",
    "T002",
    "T006",
    "T013",
    "T014",
    "T025",
    "T026",
    "T037",
    "T038",
)

REPRESENTATIVE_ACTIVE_SITE_TARGET_IDS: tuple[str, ...] = (
    "T001",
    "T002",
    "T004",
    "T006",
    "T013",
    "T025",
    "T037",
)

_STANDARD_AA_RING: tuple[tuple[str, str], ...] = (
    ("ALA", "A"),
    ("ARG", "R"),
    ("ASN", "N"),
    ("ASP", "D"),
    ("CYS", "C"),
    ("GLN", "Q"),
    ("GLU", "E"),
    ("GLY", "G"),
    ("HIS", "H"),
    ("ILE", "I"),
    ("LEU", "L"),
    ("LYS", "K"),
    ("MET", "M"),
    ("PHE", "F"),
    ("PRO", "P"),
    ("SER", "S"),
    ("THR", "T"),
    ("TRP", "W"),
    ("TYR", "Y"),
    ("VAL", "V"),
)

_CATALYTIC_MOTIF_BY_OFFSET: dict[int, tuple[str, str]] = {
    1: ("HIS", "H"),
    2: ("ASP", "D"),
    3: ("CYS", "C"),
    4: ("SER", "S"),
}

_SYMM_PART_RE = re.compile(r"[+-]?[XYZ](?:[+-](?:\d+/[1-9]\d*|\d+))?\Z")


def synthetic_target_id(target_index: int) -> str:
    """Return canonical ``T001``..``T048`` target identifier for 1-based ``target_index``."""
    checked = validate_strict_int(
        target_index,
        field_name="target_index",
        min_value=1,
    )
    if checked > SYNTHETIC_POOL_TARGET_COUNT:
        raise ValueError(
            f"target_index must be in 1..{SYNTHETIC_POOL_TARGET_COUNT}, got {checked}."
        )
    return f"T{checked:03d}"


def synthetic_private_accession(target_index: int) -> str:
    """Return deterministic synthetic 4-character PDB accession ``9S01``..``9S48``.

    Held only in private intake/custody mappings and never embedded in raw coordinate,
    restraint CIF, or MTZ bytes.
    """
    checked = validate_strict_int(
        target_index,
        field_name="target_index",
        min_value=1,
    )
    if checked > SYNTHETIC_POOL_TARGET_COUNT:
        raise ValueError(
            f"target_index must be in 1..{SYNTHETIC_POOL_TARGET_COUNT}, got {checked}."
        )
    return validate_pdb_accession(
        f"9S{checked:02d}",
        field_name="synthetic_private_accession",
    )


def synthetic_tier_and_nominal_design_d_min(
    target_index: int,
) -> tuple[str, int, float]:
    """Return ``(tier_id, within_tier_index, nominal_design_d_min)`` for ``target_index`` in 1..48.

    Nominal design values are used only to scale the synthetic unit cell for HKL generation;
    authoritative target ``d_min``, completeness, and tier membership are always derived from
    the resulting serialized MTZ bytes via :func:`extract_serialized_mtz_resolution_summary`.
    """
    checked = validate_strict_int(
        target_index,
        field_name="target_index",
        min_value=1,
    )
    if checked > SYNTHETIC_POOL_TARGET_COUNT:
        raise ValueError(
            f"target_index must be in 1..{SYNTHETIC_POOL_TARGET_COUNT}, got {checked}."
        )
    tier_idx = (checked - 1) // SYNTHETIC_POOL_TARGETS_PER_TIER
    within_idx = (checked - 1) % SYNTHETIC_POOL_TARGETS_PER_TIER
    expected_tier = TIER_IDS[tier_idx]
    if expected_tier == "T1":
        nominal_d_min = round(0.84 + 0.02 * within_idx, 4)
    elif expected_tier == "T2":
        nominal_d_min = round(1.12 + 0.03 * within_idx, 4)
    elif expected_tier == "T3":
        nominal_d_min = round(1.55 + 0.10 * within_idx, 4)
    else:
        nominal_d_min = round(2.85 + 0.05 * within_idx, 4)
    derived_tier = str(resolution_tier(nominal_d_min))
    if derived_tier != expected_tier:
        raise ValueError(
            f"Derived resolution_tier({nominal_d_min})={derived_tier!r} disagrees with "
            f"expected tier {expected_tier!r} for target_index={checked}."
        )
    return expected_tier, within_idx, nominal_d_min


def synthetic_holo_metal_spec(target_index: int) -> dict[str, Any]:
    """Return deterministic holo/metalloprotein classification spec for ``target_index``.

    First 5 targets in every 12-target tier are holo/metalloprotein targets (20 total):
    - ``within_idx == 0``: ``holo_metalloprotein`` with ``["LG1", "ZN"]``
    - ``within_idx in (1, 2)``: ``holo`` with ``["LG1"]``
    - ``within_idx in (3, 4)``: ``metalloprotein`` with ``["ZN"]``
    - ``within_idx >= 5``: ``apo`` with ``[]``
    """
    _, within_idx, _ = synthetic_tier_and_nominal_design_d_min(target_index)
    if within_idx == 0:
        return {
            "is_holo_or_metalloprotein": True,
            "category": "holo_metalloprotein",
            "bound_component_ids": ["LG1", "ZN"],
            "has_organic_ligand": True,
            "has_metal_site": True,
            "evidence_summary": (
                "Synthetic active-site organic ligand LG1 (6 heavy atoms) and catalytic "
                "Zn2+ ion modeled in parent coordinates."
            ),
        }
    if within_idx in (1, 2):
        return {
            "is_holo_or_metalloprotein": True,
            "category": "holo",
            "bound_component_ids": ["LG1"],
            "has_organic_ligand": True,
            "has_metal_site": False,
            "evidence_summary": (
                "Synthetic active-site organic ligand LG1 (6 heavy atoms) modeled in "
                "parent coordinates."
            ),
        }
    if within_idx in (3, 4):
        return {
            "is_holo_or_metalloprotein": True,
            "category": "metalloprotein",
            "bound_component_ids": ["ZN"],
            "has_organic_ligand": False,
            "has_metal_site": True,
            "evidence_summary": (
                "Synthetic mononuclear Zn2+ metal site modeled in parent coordinates."
            ),
        }
    return {
        "is_holo_or_metalloprotein": False,
        "category": "apo",
        "bound_component_ids": [],
        "has_organic_ligand": False,
        "has_metal_site": False,
        "evidence_summary": (
            "Synthetic apo protein structure with no bound non-water ligand or metal ion."
        ),
    }


def pdb_atom_card(
    *,
    record_type: str = "ATOM",
    serial: int = 1,
    atom_name: str = "CA",
    altloc: str = " ",
    resname: str = "ALA",
    chain_id: str = "A",
    resseq: int = 1,
    icode: str = " ",
    x: float = 10.0,
    y: float = 11.0,
    z: float = 12.0,
    occ: float = 1.00,
    b_iso: float = 20.00,
    element: str = "C",
) -> str:
    """Format a strict 78-column PDB ``ATOM  `` or ``HETATM`` coordinate card."""
    rec = f"{record_type:<6s}"[:6]
    if len(atom_name) < 4 and not atom_name[:1].isdigit():
        atom_col = f" {atom_name:<3s}"
    else:
        atom_col = f"{atom_name:<4s}"[:4]
    alt_c = (altloc or " ")[0]
    res_c = f"{resname:>3s}"[:3]
    ch_c = (chain_id or " ")[0]
    ic_c = (icode or " ")[0]
    el_c = f"{element.strip():>2s}"[:2]
    return (
        f"{rec}{serial:5d} {atom_col}{alt_c}{res_c} {ch_c}{resseq:4d}{ic_c}   "
        f"{x:8.3f}{y:8.3f}{z:8.3f}{occ:6.2f}{b_iso:6.2f}          {el_c}"
    )


def pdb_ter_card(
    *,
    serial: int,
    resname: str,
    chain_id: str,
    resseq: int,
    icode: str = " ",
) -> str:
    """Format a standard PDB ``TER`` card terminating a polymer chain."""
    res_c = f"{resname:>3s}"[:3]
    ch_c = (chain_id or " ")[0]
    ic_c = (icode or " ")[0]
    return f"TER   {serial:5d}      {res_c} {ch_c}{resseq:4d}{ic_c}"


def build_neutral_ligand_cif_bytes(
    comp_id: str = "LG1",
    *,
    variant: int = 1,
) -> bytes:
    """Build a deterministic, Gemmi-valid single-component ligand-restraint CIF dictionary."""
    checked_comp = validate_non_empty_str(comp_id, field_name="comp_id").upper()
    checked_variant = validate_strict_int(
        variant,
        field_name="variant",
        min_value=0,
    )
    dx = round(0.003 * (checked_variant + 1), 3)
    b1 = round(1.510 + 0.001 * (checked_variant % 9), 3)
    b2 = round(1.390 + 0.001 * ((checked_variant // 3) % 7), 3)
    cif_lines = [
        f"data_comp_{checked_comp}",
        f"_chem_comp.id {checked_comp}",
        "_chem_comp.name 'SYNTHETIC NEUTRAL LIGAND COMPONENT'",
        "_chem_comp.type NON-POLYMER",
        "loop_",
        "_chem_comp_atom.comp_id",
        "_chem_comp_atom.atom_id",
        "_chem_comp_atom.type_symbol",
        "_chem_comp_atom.charge",
        "_chem_comp_atom.x",
        "_chem_comp_atom.y",
        "_chem_comp_atom.z",
        f"{checked_comp} C1 C 0 {1.000 + dx:.3f} 0.000 0.000",
        f"{checked_comp} C2 C 0 {2.420 + dx:.3f} 0.000 0.000",
        f"{checked_comp} C3 C 0 {3.120 + dx:.3f} 1.210 0.000",
        f"{checked_comp} C4 C 0 {2.420 + dx:.3f} 2.420 0.000",
        f"{checked_comp} O1 O 0 {1.000 + dx:.3f} 2.420 0.000",
        f"{checked_comp} N1 N 0 {0.300 + dx:.3f} 1.210 0.000",
        "loop_",
        "_chem_comp_bond.comp_id",
        "_chem_comp_bond.atom_id_1",
        "_chem_comp_bond.atom_id_2",
        "_chem_comp_bond.value_order",
        "_chem_comp_bond.value_dist",
        "_chem_comp_bond.value_dist_esd",
        f"{checked_comp} C1 C2 SING {b1:.3f} 0.020",
        f"{checked_comp} C2 C3 DOUB {b2:.3f} 0.020",
        f"{checked_comp} C3 C4 SING {b1:.3f} 0.020",
        f"{checked_comp} C4 O1 SING 1.430 0.020",
        f"{checked_comp} C1 N1 SING 1.460 0.020",
        "",
    ]
    return "\n".join(cif_lines).encode("utf-8")


def _build_chain_sequence_and_residues(
    *,
    target_index: int,
    chain_id: str,
    residue_count: int,
    impose_catalytic_motif: bool,
) -> list[tuple[int, str, str]]:
    """Build deterministic ``(resseq, resname_3, resname_1)`` sequence of length ``>= 25``."""
    if residue_count < 25:
        raise ValueError(
            f"Stage 3 polymer chains require >= 25 standard residues, got {residue_count}."
        )
    chain_salt = 0 if chain_id == "A" else 11
    step = ((target_index * 3 + chain_salt) % 19) + 1
    start = (target_index * 7 + chain_salt * 5) % len(_STANDARD_AA_RING)
    residues: list[tuple[int, str, str]] = []
    for pos_idx in range(residue_count):
        resseq = pos_idx + 1
        if impose_catalytic_motif and resseq in _CATALYTIC_MOTIF_BY_OFFSET:
            res3, res1 = _CATALYTIC_MOTIF_BY_OFFSET[resseq]
        else:
            ring_idx = (start + pos_idx * step + (pos_idx // 5) * target_index) % len(
                _STANDARD_AA_RING
            )
            res3, res1 = _STANDARD_AA_RING[ring_idx]
        residues.append((resseq, res3, res1))
    return residues


def build_neutral_target_pdb_bytes(
    target_index: int,
    *,
    chain_a_length: int | None = None,
    include_chain_b: bool | None = None,
    chain_b_length: int | None = None,
    include_water: bool = True,
) -> dict[str, Any]:
    """Build neutral PDB coordinate bytes and source-bound polymer/active-site metadata."""
    tid = synthetic_target_id(target_index)
    holo_spec = synthetic_holo_metal_spec(target_index)
    if chain_a_length is None:
        chain_a_length = SYNTHETIC_MIN_POLYMER_CHAIN_RESIDUES + (target_index % 5)
    if include_chain_b is None:
        include_chain_b = tid in REPRESENTATIVE_MULTI_CHAIN_T16_TARGET_IDS
    if chain_b_length is None:
        chain_b_length = SYNTHETIC_MIN_POLYMER_CHAIN_RESIDUES + (
            (target_index + 2) % 4
        )

    chain_a_residues = _build_chain_sequence_and_residues(
        target_index=target_index,
        chain_id="A",
        residue_count=chain_a_length,
        impose_catalytic_motif=True,
    )

    lines: list[str] = []
    serial = 1
    x_shift = round(0.037 * target_index, 3)
    y_shift = round(0.029 * target_index, 3)
    z_shift = round(0.019 * target_index, 3)

    chain_a_lines: list[str] = []
    chain_a_pos_map: list[dict[str, Any]] = []
    for seq_pos, (resseq, res3, _) in enumerate(chain_a_residues, start=1):
        if resseq == 1:
            base_x, base_y, base_z = 10.0 + x_shift, 10.0 + y_shift, 10.0 + z_shift
        elif resseq == 2:
            base_x, base_y, base_z = 12.2 + x_shift, 10.2 + y_shift, 10.1 + z_shift
        elif resseq == 3:
            base_x, base_y, base_z = 10.2 + x_shift, 12.4 + y_shift, 10.2 + z_shift
        elif resseq == 4:
            base_x, base_y, base_z = 12.4 + x_shift, 12.4 + y_shift, 10.3 + z_shift
        else:
            step_idx = resseq - 4
            base_x = round(10.0 + x_shift + 3.8 * step_idx, 3)
            base_y = round(15.5 + y_shift + 1.5 * ((step_idx % 3) - 1), 3)
            base_z = round(10.0 + z_shift + 1.2 * (step_idx % 2), 3)

        occ_val = 0.85 if resseq == 1 else 1.00
        b_base = round(18.30 + 0.15 * (resseq % 11) + 0.05 * (target_index % 7), 2)
        atom_defs: list[tuple[str, str, float, float, float]] = [
            ("N", "N", base_x - 0.85, base_y - 0.55, base_z - 0.35),
            ("CA", "C", base_x, base_y, base_z),
            ("C", "C", base_x + 0.95, base_y + 0.45, base_z + 0.30),
            ("O", "O", base_x + 1.25, base_y + 1.55, base_z + 0.50),
        ]
        if res3 != "GLY":
            atom_defs.append(
                ("CB", "C", base_x + 0.25, base_y - 0.45, base_z + 1.15)
            )
        for atom_name, elem, ax, ay, az in atom_defs:
            card = pdb_atom_card(
                record_type="ATOM",
                serial=serial,
                atom_name=atom_name,
                altloc=" ",
                resname=res3,
                chain_id="A",
                resseq=resseq,
                icode=" ",
                x=ax,
                y=ay,
                z=az,
                occ=occ_val,
                b_iso=b_base,
                element=elem,
            )
            lines.append(card)
            chain_a_lines.append(card)
            serial += 1

        chain_a_pos_map.append(
            {
                "seq_position": seq_pos,
                "auth_seq_id": resseq,
                "insertion_code": "",
                "residue_id": f"{resseq}:",
            }
        )

    last_a_resseq, last_a_res3, _ = chain_a_residues[-1]
    ter_a = pdb_ter_card(
        serial=serial,
        resname=last_a_res3,
        chain_id="A",
        resseq=last_a_resseq,
    )
    lines.append(ter_a)
    chain_a_lines.append(ter_a)
    serial += 1

    ligand_residue_keys: list[list[Any]] = []
    metal_atom_keys: list[list[Any]] = []
    water_residue_keys: list[list[Any]] = []

    if holo_spec["has_organic_ligand"]:
        lig_resseq = 201
        lig_atoms: tuple[tuple[str, str, float, float, float], ...] = (
            ("C1", "C", 11.10 + x_shift, 11.10 + y_shift, 11.80 + z_shift),
            ("C2", "C", 11.85 + x_shift, 11.10 + y_shift, 11.80 + z_shift),
            ("C3", "C", 12.20 + x_shift, 11.85 + y_shift, 11.80 + z_shift),
            ("C4", "C", 11.85 + x_shift, 12.55 + y_shift, 11.80 + z_shift),
            ("O1", "O", 11.10 + x_shift, 12.55 + y_shift, 11.80 + z_shift),
            ("N1", "N", 10.75 + x_shift, 11.85 + y_shift, 11.80 + z_shift),
        )
        for atom_name, elem, lx, ly, lz in lig_atoms:
            lines.append(
                pdb_atom_card(
                    record_type="HETATM",
                    serial=serial,
                    atom_name=atom_name,
                    altloc=" ",
                    resname="LG1",
                    chain_id="A",
                    resseq=lig_resseq,
                    icode=" ",
                    x=lx,
                    y=ly,
                    z=lz,
                    occ=0.85,
                    b_iso=21.30,
                    element=elem,
                )
            )
            serial += 1
        ligand_residue_keys.append([1, "A", lig_resseq, "", "LG1"])

    if holo_spec["has_metal_site"]:
        zn_resseq = 301
        lines.append(
            pdb_atom_card(
                record_type="HETATM",
                serial=serial,
                atom_name="ZN",
                altloc=" ",
                resname="ZN",
                chain_id="A",
                resseq=zn_resseq,
                icode=" ",
                x=11.10 + x_shift,
                y=10.10 + y_shift,
                z=10.65 + z_shift,
                occ=1.00,
                b_iso=16.40,
                element="Zn",
            )
        )
        serial += 1
        metal_atom_keys.append([1, "A", zn_resseq, "", "ZN", "ZN", ""])

    if include_water:
        wat_resseq = 401
        lines.append(
            pdb_atom_card(
                record_type="HETATM",
                serial=serial,
                atom_name="O",
                altloc=" ",
                resname="HOH",
                chain_id="A",
                resseq=wat_resseq,
                icode=" ",
                x=11.10 + x_shift,
                y=11.10 + y_shift,
                z=13.50 + z_shift,
                occ=1.00,
                b_iso=24.10,
                element="O",
            )
        )
        serial += 1
        water_residue_keys.append([1, "A", wat_resseq, "", "HOH"])

    chain_a_seq = "".join(r[2] for r in chain_a_residues)
    chain_a_coord_bytes = ("\n".join(chain_a_lines) + "\n").encode("ascii")
    polymer_chains: list[dict[str, Any]] = [
        {
            "chain_id": "A",
            "structural_chain_id": f"{tid}:A",
            "sequence": chain_a_seq,
            "sequence_length": len(chain_a_seq),
            "sequence_sha256": sha256_bytes(
                chain_a_seq.encode("ascii"),
                field_name=f"{tid}.chain_A.sequence",
            ),
            "residue_position_map": chain_a_pos_map,
            "chain_coord_sha256": sha256_bytes(
                chain_a_coord_bytes,
                field_name=f"{tid}.chain_A.coord_bytes",
            ),
            "mmseqs2_sequence_screen_eligible": len(chain_a_seq) >= 25,
        }
    ]

    if include_chain_b:
        chain_b_residues = _build_chain_sequence_and_residues(
            target_index=target_index,
            chain_id="B",
            residue_count=chain_b_length,
            impose_catalytic_motif=False,
        )
        chain_b_lines: list[str] = []
        chain_b_pos_map: list[dict[str, Any]] = []
        for seq_pos, (resseq, res3, _) in enumerate(chain_b_residues, start=1):
            if resseq <= 4:
                step_idx = resseq
                base_x = round(10.0 + x_shift + 3.8 * step_idx, 3)
                base_y = round(19.1 + y_shift + 0.4 * (resseq % 2), 3)
                base_z = round(10.2 + z_shift + 0.3 * (resseq % 2), 3)
            else:
                step_idx = resseq - 4
                base_x = round(10.0 + x_shift + 3.8 * step_idx, 3)
                base_y = round(23.0 + y_shift + 1.4 * ((step_idx % 3) - 1), 3)
                base_z = round(13.5 + z_shift + 1.1 * (step_idx % 2), 3)

            b_base = round(
                19.40 + 0.15 * (resseq % 9) + 0.05 * (target_index % 5), 2
            )
            atom_defs_b: list[tuple[str, str, float, float, float]] = [
                ("N", "N", base_x - 0.85, base_y - 0.55, base_z - 0.35),
                ("CA", "C", base_x, base_y, base_z),
                ("C", "C", base_x + 0.95, base_y + 0.45, base_z + 0.30),
                ("O", "O", base_x + 1.25, base_y + 1.55, base_z + 0.50),
            ]
            if res3 != "GLY":
                atom_defs_b.append(
                    ("CB", "C", base_x + 0.25, base_y - 0.45, base_z + 1.15)
                )
            for atom_name, elem, ax, ay, az in atom_defs_b:
                card = pdb_atom_card(
                    record_type="ATOM",
                    serial=serial,
                    atom_name=atom_name,
                    altloc=" ",
                    resname=res3,
                    chain_id="B",
                    resseq=resseq,
                    icode=" ",
                    x=ax,
                    y=ay,
                    z=az,
                    occ=1.00,
                    b_iso=b_base,
                    element=elem,
                )
                lines.append(card)
                chain_b_lines.append(card)
                serial += 1

            chain_b_pos_map.append(
                {
                    "seq_position": seq_pos,
                    "auth_seq_id": resseq,
                    "insertion_code": "",
                    "residue_id": f"{resseq}:",
                }
            )

        last_b_resseq, last_b_res3, _ = chain_b_residues[-1]
        ter_b = pdb_ter_card(
            serial=serial,
            resname=last_b_res3,
            chain_id="B",
            resseq=last_b_resseq,
        )
        lines.append(ter_b)
        chain_b_lines.append(ter_b)
        serial += 1

        chain_b_seq = "".join(r[2] for r in chain_b_residues)
        chain_b_coord_bytes = ("\n".join(chain_b_lines) + "\n").encode("ascii")
        polymer_chains.append(
            {
                "chain_id": "B",
                "structural_chain_id": f"{tid}:B",
                "sequence": chain_b_seq,
                "sequence_length": len(chain_b_seq),
                "sequence_sha256": sha256_bytes(
                    chain_b_seq.encode("ascii"),
                    field_name=f"{tid}.chain_B.sequence",
                ),
                "residue_position_map": chain_b_pos_map,
                "chain_coord_sha256": sha256_bytes(
                    chain_b_coord_bytes,
                    field_name=f"{tid}.chain_B.coord_bytes",
                ),
                "mmseqs2_sequence_screen_eligible": len(chain_b_seq) >= 25,
            }
        )

    lines.append("END")
    model_bytes = ("\n".join(lines) + "\n").encode("ascii")
    model_sha256 = sha256_bytes(model_bytes, field_name=f"{tid}.model_bytes")

    return {
        "model_bytes": model_bytes,
        "model_sha256": model_sha256,
        "polymer_chain_ids": [ch["chain_id"] for ch in polymer_chains],
        "polymer_chains": polymer_chains,
        "catalytic_residue_keys": [
            [1, "A", 1, "", "HIS"],
            [1, "A", 2, "", "ASP"],
            [1, "A", 3, "", "CYS"],
            [1, "A", 4, "", "SER"],
        ],
        "ligand_residue_keys": ligand_residue_keys,
        "metal_atom_keys": metal_atom_keys,
        "water_residue_keys": water_residue_keys,
    }


def _pad80(card: str) -> bytes:
    encoded = card.encode("ascii")
    if len(encoded) > 80:
        raise ValueError(f"MTZ header card exceeds 80 bytes: {card!r}")
    return encoded.ljust(80, b" ")


def _format_op_for_mtz_symm(op: gemmi.Op) -> str:
    """Format a ``gemmi.Op`` via ``op.triplet()`` after verifying exact ``Op.DEN`` rotation scaling."""
    den = int(gemmi.Op.DEN)
    for row in op.rot:
        nonzero = [coeff for coeff in row if coeff != 0]
        if len(nonzero) != 1 or nonzero[0] not in (-den, den):
            raise ValueError(
                f"Unsupported rotation row {row!r} (expected single +/-{den} entry) "
                f"in {op.triplet()!r}"
            )
    formatted = "".join(op.triplet().split()).upper()
    components = formatted.split(",")
    if len(components) != 3 or any(
        _SYMM_PART_RE.fullmatch(part) is None for part in components
    ):
        raise ValueError(
            f"Unsupported SYMM triplet shape {formatted!r} from {op.triplet()!r}"
        )
    return formatted


SUPPORTED_SYNTHETIC_SPACEGROUP_HM = "P 21 21 21"
SUPPORTED_SYNTHETIC_SPACEGROUP_NUMBER = 19
SUPPORTED_SYNTHETIC_SPACEGROUP_SYMBOL = "P212121"
SUPPORTED_SYNTHETIC_LATTICE = "P"
SUPPORTED_SYNTHETIC_POINT_GROUP_HM = "222"
SUPPORTED_SYNTHETIC_UNIT_CELL_COMPATIBILITY_EPS = 0.001
_CANONICAL_P212121_SG = gemmi.find_spacegroup_by_name(
    SUPPORTED_SYNTHETIC_SPACEGROUP_HM
)
if _CANONICAL_P212121_SG is None:
    raise RuntimeError(
        f"Gemmi failed to resolve canonical space group {SUPPORTED_SYNTHETIC_SPACEGROUP_HM!r}."
    )
SUPPORTED_SYNTHETIC_SYMM_OPERATORS_XYZ: tuple[str, ...] = tuple(
    sorted(
        _format_op_for_mtz_symm(op)
        for op in _CANONICAL_P212121_SG.operations()
    )
)


def _validate_supported_synthetic_spacegroup(
    spacegroup_or_name: Any,
    *,
    context: str,
) -> gemmi.SpaceGroup:
    """Enforce the supported standard ``P 21 21 21`` (#19) space-group domain (#1613, #1614, #1615).

    Rejects ``P 1``, non-standard settings (such as ``P 1 1 21``, ``P 2 21 21``, or
    ``P 21 2 21``), higher-symmetry groups (such as ``P 4``), and any space group whose
    number, symbol, centring lattice, point group, or ``SYMM`` operator set differs from
    standard ``P 21 21 21``.
    """
    if isinstance(spacegroup_or_name, str):
        raw_name = validate_non_empty_str(
            spacegroup_or_name,
            field_name=f"{context}.spacegroup_hm",
        )
        compact_symbol = "".join(raw_name.upper().split())
        sg = gemmi.find_spacegroup_by_name(raw_name)
        if sg is None or compact_symbol != SUPPORTED_SYNTHETIC_SPACEGROUP_SYMBOL:
            raise ValueError(
                f"{context}: unsupported synthetic fixture spacegroup_hm={spacegroup_or_name!r}; "
                f"this fixture module supports only standard orthorhombic "
                f"{SUPPORTED_SYNTHETIC_SPACEGROUP_HM!r} (#19, PG222)."
            )
    elif isinstance(spacegroup_or_name, gemmi.SpaceGroup):
        sg = spacegroup_or_name
    else:
        raise ValueError(
            f"{context}: spacegroup must be a str or gemmi.SpaceGroup, "
            f"got {type(spacegroup_or_name).__name__}."
        )

    ops = sg.operations()
    ops_xyz = tuple(sorted(_format_op_for_mtz_symm(op) for op in ops))
    if (
        int(sg.number) != SUPPORTED_SYNTHETIC_SPACEGROUP_NUMBER
        or str(sg.hm) != SUPPORTED_SYNTHETIC_SPACEGROUP_HM
        or str(sg.xhm()) != SUPPORTED_SYNTHETIC_SPACEGROUP_HM
        or str(sg.centring_type()) != SUPPORTED_SYNTHETIC_LATTICE
        or str(sg.point_group_hm()) != SUPPORTED_SYNTHETIC_POINT_GROUP_HM
        or len(ops) != 4
        or len(ops.sym_ops) != 4
        or ops_xyz != SUPPORTED_SYNTHETIC_SYMM_OPERATORS_XYZ
    ):
        raise ValueError(
            f"{context}: unsupported synthetic fixture space group or setting "
            f"(number={sg.number}, hm={sg.hm!r}, xhm={sg.xhm()!r}, "
            f"lattice={sg.centring_type()!r}, point_group={sg.point_group_hm()!r}, "
            f"operators={list(ops_xyz)!r}); only standard orthorhombic "
            f"{SUPPORTED_SYNTHETIC_SPACEGROUP_HM!r} (#19, PG222, "
            f"operators={list(SUPPORTED_SYNTHETIC_SYMM_OPERATORS_XYZ)!r}) is supported."
        )
    return sg


def _validate_supported_orthorhombic_unit_cell(
    cell_or_params: Any,
    *,
    sg: gemmi.SpaceGroup,
    context: str,
) -> tuple[gemmi.UnitCell, tuple[float, float, float, float, float, float]]:
    """Enforce positive orthorhombic ``alpha=beta=gamma=90.0`` unit-cell geometry compatible with ``P 21 21 21`` (#1613, #1615)."""
    checked_sg = _validate_supported_synthetic_spacegroup(sg, context=context)
    if isinstance(cell_or_params, gemmi.UnitCell):
        raw_tuple = (
            float(cell_or_params.a),
            float(cell_or_params.b),
            float(cell_or_params.c),
            float(cell_or_params.alpha),
            float(cell_or_params.beta),
            float(cell_or_params.gamma),
        )
    elif isinstance(cell_or_params, Sequence) and not isinstance(
        cell_or_params, (str, bytes, bytearray)
    ):
        if len(cell_or_params) != 6:
            raise ValueError(
                f"{context}: cell_params must be a 6-element sequence "
                f"(a, b, c, alpha, beta, gamma), got length {len(cell_or_params)}."
            )
        parsed_vals: list[float] = []
        for idx, val in enumerate(cell_or_params):
            if isinstance(val, bool) or not isinstance(val, (int, float)):
                raise ValueError(
                    f"{context}: cell_params[{idx}] must be a finite number, "
                    f"got {val!r} ({type(val).__name__})."
                )
            parsed_vals.append(float(val))
        raw_tuple = (
            parsed_vals[0],
            parsed_vals[1],
            parsed_vals[2],
            parsed_vals[3],
            parsed_vals[4],
            parsed_vals[5],
        )
    else:
        raise ValueError(
            f"{context}: expected gemmi.UnitCell or 6-element cell_params sequence, "
            f"got {type(cell_or_params).__name__}."
        )

    a, b, c, alpha, beta, gamma = raw_tuple
    if not all(math.isfinite(v) for v in raw_tuple) or a <= 0.0 or b <= 0.0 or c <= 0.0:
        raise ValueError(
            f"{context}: unit cell lengths must be finite and strictly positive, "
            f"got {raw_tuple!r}."
        )
    if alpha != 90.0 or beta != 90.0 or gamma != 90.0:
        raise ValueError(
            f"{context}: unsupported non-orthorhombic unit cell angles "
            f"({alpha}, {beta}, {gamma}); synthetic fixture supports only "
            f"orthorhombic cells with alpha=beta=gamma=90.0 in "
            f"{SUPPORTED_SYNTHETIC_SPACEGROUP_HM!r}."
        )
    unit_cell = gemmi.UnitCell(a, b, c, alpha, beta, gamma)
    if not unit_cell.is_compatible_with_spacegroup(
        checked_sg,
        eps=SUPPORTED_SYNTHETIC_UNIT_CELL_COMPATIBILITY_EPS,
    ):
        raise ValueError(
            f"{context}: unit cell {raw_tuple!r} is incompatible with space group "
            f"{checked_sg.xhm()!r} (eps={SUPPORTED_SYNTHETIC_UNIT_CELL_COMPATIBILITY_EPS})."
        )
    return unit_cell, raw_tuple


def _enumerate_allowed_asu_hkls_up_to_inv_d2(
    *,
    unit_cell: gemmi.UnitCell,
    sg: gemmi.SpaceGroup,
    max_inv_d2_bound: float,
) -> list[tuple[float, float, Decimal, tuple[int, int, int]]]:
    """Enumerate all symmetry-allowed unique reciprocal-ASU HKLs with ``1/d^2 <= max_inv_d2_bound``.

    Supported domain: standard orthorhombic ``P 21 21 21`` (#19, ``PG222``) with
    ``alpha == beta == gamma == 90.0`` unit cells only; fails closed with ``ValueError``
    on any other space group, setting, or non-orthorhombic cell (#1613, #1614, #1615).
    Returns entries sorted by ``(inv_d2, h, k, l)`` where each entry is
    ``(inv_d2, d_spacing, reso_12dec, (h, k, l))``.
    """
    checked_sg = _validate_supported_synthetic_spacegroup(
        sg,
        context="_enumerate_allowed_asu_hkls_up_to_inv_d2",
    )
    checked_cell, _ = _validate_supported_orthorhombic_unit_cell(
        unit_cell,
        sg=checked_sg,
        context="_enumerate_allowed_asu_hkls_up_to_inv_d2",
    )
    if max_inv_d2_bound <= 0.0 or not math.isfinite(max_inv_d2_bound):
        raise ValueError(
            f"max_inv_d2_bound must be finite and positive, got {max_inv_d2_bound!r}."
        )
    group_ops = checked_sg.operations()
    reciprocal_asu = gemmi.ReciprocalAsu(checked_sg)
    sqrt_bound = math.sqrt(max_inv_d2_bound)

    h_limit = int(math.floor(checked_cell.a * sqrt_bound)) + 2
    k_limit = int(math.floor(checked_cell.b * sqrt_bound)) + 2
    l_limit = int(math.floor(checked_cell.c * sqrt_bound)) + 2
    h_range = range(0, h_limit + 1)
    k_range = range(0, k_limit + 1)
    l_range = range(0, l_limit + 1)

    inv_a2 = 1.0 / (checked_cell.a * checked_cell.a)
    inv_b2 = 1.0 / (checked_cell.b * checked_cell.b)
    inv_c2 = 1.0 / (checked_cell.c * checked_cell.c)
    fast_bound = max_inv_d2_bound * 1.000001

    seen_asu: set[tuple[int, int, int]] = set()
    entries: list[tuple[float, float, Decimal, tuple[int, int, int]]] = []
    for h in h_range:
        h_term = (h * h) * inv_a2
        if h_term > fast_bound:
            continue
        for k in k_range:
            hk_term = h_term + (k * k) * inv_b2
            if hk_term > fast_bound:
                continue
            for l_idx in l_range:
                if h == 0 and k == 0 and l_idx == 0:
                    continue
                if (hk_term + (l_idx * l_idx) * inv_c2) > fast_bound:
                    continue
                hkl_list = [h, k, l_idx]
                if not reciprocal_asu.is_in(hkl_list):
                    continue
                if group_ops.is_systematically_absent(hkl_list):
                    continue
                asu_raw, _ = reciprocal_asu.to_asu(hkl_list, group_ops)
                asu_key = (int(asu_raw[0]), int(asu_raw[1]), int(asu_raw[2]))
                if asu_key in seen_asu:
                    continue
                inv_d2, d_val = _retained_resolution_metrics(
                    checked_cell,
                    hkl_list,
                )
                if inv_d2 > max_inv_d2_bound:
                    continue
                seen_asu.add(asu_key)
                reso_dec = Decimal(f"{inv_d2:.12f}")
                entries.append((inv_d2, d_val, reso_dec, (h, k, l_idx)))

    entries.sort(key=lambda item: (item[0], item[3][0], item[3][1], item[3][2]))
    return entries


def _select_complete_shell_hkls_and_cell(
    *,
    sg: gemmi.SpaceGroup,
    total_rows: int,
    n_free: int,
    nominal_design_d_min: float,
    target_index: int,
    cell_params: tuple[float, float, float, float, float, float] | None,
) -> tuple[
    tuple[float, float, float, float, float, float],
    list[tuple[int, int, int]],
    set[tuple[int, int, int]],
]:
    """Construct a coherent ``P 21 21 21`` orthorhombic unit cell and allowed reciprocal-ASU HKL set with >= 90% completeness.

    Returns ``(cell_params, sorted_hkls, free_hkl_set)`` where:
    - ``len(sorted_hkls) == total_rows`` and ``len(free_hkl_set) == n_free``,
    - Both the global lowest-resolution allowed reflection and the tie-free highest-resolution
      reflection of the selected shell are retained in ``sorted_hkls`` and ``free_hkl_set``, and
    - Actual completeness over all symmetry-allowed unique reciprocal-ASU reflections in the
      closed resolution interval ``[min_inv_d2, max_inv_d2]`` is in ``[95.0%, 99.0%]``
      (strictly ``>= 90.0%``).
    """
    checked_sg = _validate_supported_synthetic_spacegroup(
        sg,
        context="_select_complete_shell_hkls_and_cell",
    )
    if total_rows < 2 or n_free < 2 or n_free >= total_rows:
        raise ValueError(
            f"Invalid reflection counts total_rows={total_rows}, n_free={n_free}."
        )
    desired_omitted = 24 + (target_index % 25)
    desired_expected_count = total_rows + desired_omitted

    a_ratio = 1.0000 + 0.0031 * (target_index % 11)
    b_ratio = 1.1370 + 0.0043 * (target_index % 13)
    c_ratio = 1.2890 + 0.0057 * (target_index % 17)

    # Radius estimate in unscaled reciprocal lattice units to enclose desired_expected_count + margin.
    r_est = ((float(desired_expected_count + 120) * 6.0) / math.pi) ** (
        1.0 / 3.0
    ) + 2.5

    if cell_params is None:
        ref_cell = gemmi.UnitCell(a_ratio, b_ratio, c_ratio, 90.0, 90.0, 90.0)
        ref_entries = _enumerate_allowed_asu_hkls_up_to_inv_d2(
            unit_cell=ref_cell,
            sg=checked_sg,
            max_inv_d2_bound=r_est * r_est,
        )
        if len(ref_entries) <= desired_expected_count + 8:
            raise ValueError(
                f"Reference reciprocal-ASU sphere produced only {len(ref_entries)} "
                f"allowed reflections for desired_expected_count={desired_expected_count}."
            )
        ref_cutoff_inv_d2 = ref_entries[desired_expected_count - 1][0]
        scale = nominal_design_d_min * math.sqrt(ref_cutoff_inv_d2)
        cell_params = (
            round(scale * a_ratio, 4),
            round(scale * b_ratio, 4),
            round(scale * c_ratio, 4),
            90.0,
            90.0,
            90.0,
        )

    unit_cell, cell_params = _validate_supported_orthorhombic_unit_cell(
        cell_params,
        sg=checked_sg,
        context="_select_complete_shell_hkls_and_cell",
    )
    min_axis = min(unit_cell.a, unit_cell.b, unit_cell.c)
    bound_inv_d2 = ((r_est * 1.35) / min_axis) ** 2
    ordered = _enumerate_allowed_asu_hkls_up_to_inv_d2(
        unit_cell=unit_cell,
        sg=checked_sg,
        max_inv_d2_bound=bound_inv_d2,
    )
    if len(ordered) <= desired_expected_count + 8:
        raise ValueError(
            f"Scaled reciprocal-ASU sphere produced only {len(ordered)} allowed "
            f"reflections for desired_expected_count={desired_expected_count}."
        )

    # Advance end_idx past any boundary tie in inv_d2, d_spacing, or 12-decimal RESO value.
    end_idx = desired_expected_count - 1
    while end_idx + 1 < len(ordered) and (
        ordered[end_idx + 1][0] == ordered[end_idx][0]
        or ordered[end_idx + 1][1] == ordered[end_idx][1]
        or ordered[end_idx + 1][2] == ordered[end_idx][2]
    ):
        end_idx += 1

    # Also ensure the lower boundary ordered[0] has no tie with ordered[1] if ordered[0] were ever excluded,
    # and retain ordered[0] and ordered[end_idx] unconditionally in the observed reflection set.
    interval_entries = ordered[: end_idx + 1]
    expected_asu_count = len(interval_entries)
    n_omit = expected_asu_count - total_rows
    if n_omit < 0 or n_omit > expected_asu_count - 2:
        raise ValueError(
            f"Invalid omission count n_omit={n_omit} for expected_asu_count={expected_asu_count}, "
            f"total_rows={total_rows}."
        )
    completeness_pct = (100.0 * float(total_rows)) / float(expected_asu_count)
    if (
        completeness_pct < MIN_COMPLETENESS_PERCENT
        or completeness_pct > MAX_COMPLETENESS_PERCENT
    ):
        raise ValueError(
            f"Constructed shell completeness {completeness_pct:.4f}% is outside "
            f"[{MIN_COMPLETENESS_PERCENT}, {MAX_COMPLETENESS_PERCENT}]."
        )

    # Deterministically omit n_omit interior reflections (indices 1 .. expected_asu_count - 2),
    # always keeping index 0 (lowest resolution) and index expected_asu_count - 1 (highest resolution).
    interior_count = expected_asu_count - 2
    omitted_indices: set[int] = set()
    if n_omit > 0:
        for i in range(n_omit):
            candidate_pos = 1 + ((i * interior_count) // n_omit)
            while candidate_pos in omitted_indices and candidate_pos < expected_asu_count - 1:
                candidate_pos += 1
            if candidate_pos >= expected_asu_count - 1:
                candidate_pos = 1
                while candidate_pos in omitted_indices:
                    candidate_pos += 1
            omitted_indices.add(candidate_pos)

    selected_hkls = [
        entry[3]
        for idx_e, entry in enumerate(interval_entries)
        if idx_e not in omitted_indices
    ]
    if len(selected_hkls) != total_rows:
        raise ValueError(
            f"Selected HKL count ({len(selected_hkls)}) != requested total_rows ({total_rows})."
        )

    min_hkl = interval_entries[0][3]
    max_hkl = interval_entries[-1][3]
    sorted_hkls = sorted(selected_hkls)

    free_hkl_set: set[tuple[int, int, int]] = {min_hkl, max_hkl}
    for hkl in sorted_hkls:
        if len(free_hkl_set) >= n_free:
            break
        free_hkl_set.add(hkl)
    if len(free_hkl_set) != n_free:
        raise ValueError(
            f"Constructed free_hkl_set size ({len(free_hkl_set)}) != n_free ({n_free})."
        )

    return cell_params, sorted_hkls, free_hkl_set


def extract_serialized_mtz_resolution_summary(
    mtz_bytes: bytes,
    *,
    f_label: str = "FOBS",
    sigf_label: str = "SIGFOBS",
) -> dict[str, Any]:
    """Derive actual ``d_min``, ``d_max``, tier, and ASU completeness from serialized MTZ bytes.

    Supported domain (#1613, #1614, #1615):
    - Standard orthorhombic ``P 21 21 21`` (space group ``#19``, symbol ``P212121``,
      primitive ``P`` lattice, point group ``222``, and the 4 standard ``P 21 21 21``
      ``SYMM`` operators) with positive orthorhombic unit-cell dimensions and exact
      ``alpha == beta == gamma == 90.0`` angles. Fails closed with ``ValueError`` on
      any other space group, non-standard setting, or non-orthorhombic cell before
      enumerating reflections or computing completeness.

    Verifies coherence across:
    - ``CELL`` / ``DCELL`` and ``SYMINF`` / ``SYMM`` header records parsed by
      :func:`mtz_crystallographic_context`,
    - ``RESO`` 12-decimal inverse-square resolution limits in the MTZ header,
    - Stored HKL reflection rows evaluated under the retained orthogonal binary64 FMA
      resolution convention v1 via :func:`_retained_resolution_metrics`, and
    - Exhaustive enumeration of all symmetry-allowed unique reciprocal-ASU reflections
      of the serialized unit cell and space group inside the observed resolution interval
      ``[min_inv_d2, max_inv_d2]`` (and ``[d_min, d_max]``).
    """
    mtz_sha256 = sha256_bytes(mtz_bytes, field_name="mtz_bytes")
    cryst_ctx = mtz_crystallographic_context(mtz_bytes)
    sym_ctx = cryst_ctx["symmetry"]
    sg_num = int(sym_ctx["space_group_number"])
    sg_symbol = str(sym_ctx["space_group_symbol"])
    lattice = str(sym_ctx["lattice"])
    point_group = str(sym_ctx["point_group"])
    op_count = int(sym_ctx["operator_count"])
    prim_op_count = int(sym_ctx["primitive_operator_count"])
    ops_xyz = tuple(str(op) for op in sym_ctx["operators_xyz"])
    if (
        sg_num != SUPPORTED_SYNTHETIC_SPACEGROUP_NUMBER
        or sg_symbol != SUPPORTED_SYNTHETIC_SPACEGROUP_SYMBOL
        or lattice != SUPPORTED_SYNTHETIC_LATTICE
        or point_group != SUPPORTED_SYNTHETIC_POINT_GROUP_HM
        or op_count != 4
        or prim_op_count != 4
        or ops_xyz != SUPPORTED_SYNTHETIC_SYMM_OPERATORS_XYZ
    ):
        raise ValueError(
            "extract_serialized_mtz_resolution_summary: unsupported serialized MTZ "
            f"symmetry or setting (number={sg_num}, symbol={sg_symbol!r}, "
            f"lattice={lattice!r}, point_group={point_group!r}, "
            f"operator_count={op_count}, primitive_operator_count={prim_op_count}, "
            f"operators_xyz={list(ops_xyz)!r}); this synthetic fixture helper "
            f"supports only standard orthorhombic {SUPPORTED_SYNTHETIC_SPACEGROUP_HM!r} "
            f"(#19, PG222, operators={list(SUPPORTED_SYNTHETIC_SYMM_OPERATORS_XYZ)!r})."
        )

    cell_decs = [
        Decimal(val) for val in cryst_ctx["cell_a_b_c_alpha_beta_gamma"]
    ]
    if (
        len(cell_decs) != 6
        or any(d <= 0 for d in cell_decs[:3])
        or (cell_decs[3], cell_decs[4], cell_decs[5])
        != (Decimal(90), Decimal(90), Decimal(90))
    ):
        raise ValueError(
            "extract_serialized_mtz_resolution_summary: unsupported serialized MTZ "
            f"unit cell {cryst_ctx['cell_a_b_c_alpha_beta_gamma']!r}; this synthetic "
            f"fixture helper requires positive orthorhombic cell dimensions with "
            f"exact 90-degree angles compatible with {SUPPORTED_SYNTHETIC_SPACEGROUP_HM!r}."
        )

    sg = _validate_supported_synthetic_spacegroup(
        SUPPORTED_SYNTHETIC_SPACEGROUP_HM,
        context="extract_serialized_mtz_resolution_summary",
    )
    unit_cell, _ = _validate_supported_orthorhombic_unit_cell(
        tuple(float(d) for d in cell_decs),
        sg=sg,
        context="extract_serialized_mtz_resolution_summary",
    )
    group_ops = sg.operations()
    reciprocal_asu = gemmi.ReciprocalAsu(sg)

    obs = mtz_observations(mtz_bytes, (f_label, sigf_label))
    if not obs:
        raise ValueError("Serialized MTZ contains zero reflection rows.")

    inv_d2_vals: list[float] = []
    d_vals: list[float] = []
    observed_asu_set: set[tuple[int, int, int]] = set()
    for hkl, (f_word, sigf_word) in obs.items():
        h, k, l_idx = int(hkl[0]), int(hkl[1]), int(hkl[2])
        if (h, k, l_idx) == (0, 0, 0):
            raise ValueError("Serialized MTZ contains forbidden origin reflection (0, 0, 0).")
        hkl_list = [h, k, l_idx]
        if group_ops.is_systematically_absent(hkl_list):
            raise ValueError(
                f"Serialized MTZ contains systematically absent reflection {(h, k, l_idx)} "
                f"under space group {sg.hm!r}."
            )
        f_val = float(struct.unpack("<f", f_word)[0])
        sigf_val = float(struct.unpack("<f", sigf_word)[0])
        if not math.isfinite(f_val):
            raise ValueError(
                f"Serialized MTZ contains non-finite selected {f_label} observation "
                f"({f_val!r}) at reflection {(h, k, l_idx)}."
            )
        if not math.isfinite(sigf_val) or sigf_val <= 0.0:
            raise ValueError(
                f"Serialized MTZ contains non-finite or non-positive selected {sigf_label} "
                f"observation ({sigf_val!r}) at reflection {(h, k, l_idx)}."
            )
        asu_raw, _ = reciprocal_asu.to_asu(hkl_list, group_ops)
        asu_key = (int(asu_raw[0]), int(asu_raw[1]), int(asu_raw[2]))
        if asu_key in observed_asu_set:
            raise ValueError(
                f"Serialized MTZ contains duplicate reciprocal-ASU reflection {asu_key}."
            )
        observed_asu_set.add(asu_key)
        inv_d2, d_val = _retained_resolution_metrics(unit_cell, hkl_list)
        inv_d2_vals.append(inv_d2)
        d_vals.append(d_val)

    min_inv_d2 = min(inv_d2_vals)
    max_inv_d2 = max(inv_d2_vals)
    reso_min_dec, reso_max_dec = (
        Decimal(cryst_ctx["resolution_limits_inverse_a2"][0]),
        Decimal(cryst_ctx["resolution_limits_inverse_a2"][1]),
    )
    expected_min_dec = Decimal(f"{min_inv_d2:.12f}")
    expected_max_dec = Decimal(f"{max_inv_d2:.12f}")
    if reso_min_dec != expected_min_dec or reso_max_dec != expected_max_dec:
        raise ValueError(
            f"Serialized MTZ RESO card ({reso_min_dec}, {reso_max_dec}) disagrees with "
            f"stored HKL 1/d^2 extrema ({expected_min_dec}, {expected_max_dec})."
        )

    actual_d_min = float(min(d_vals))
    actual_d_max = float(max(d_vals))
    d_min_from_reso_card = 1.0 / math.sqrt(float(reso_max_dec))
    d_max_from_reso_card = 1.0 / math.sqrt(float(reso_min_dec))
    if abs(actual_d_min - d_min_from_reso_card) > 1e-7:
        raise ValueError(
            f"Serialized MTZ d_min from stored HKLs ({actual_d_min}) disagrees with "
            f"RESO card d_min ({d_min_from_reso_card})."
        )
    derived_tier = str(resolution_tier(actual_d_min))
    if str(resolution_tier(d_min_from_reso_card)) != derived_tier:
        raise ValueError(
            f"Resolution tier boundary ambiguity between HKL d_min ({actual_d_min}) "
            f"and RESO card d_min ({d_min_from_reso_card})."
        )

    # Enumerate all allowed unique reciprocal-ASU reflections up to a padded upper bound
    # and verify exact interval equivalence across float 1/d^2, 12-decimal RESO, and d_spacing.
    all_up_to_padded = _enumerate_allowed_asu_hkls_up_to_inv_d2(
        unit_cell=unit_cell,
        sg=sg,
        max_inv_d2_bound=max_inv_d2 * 1.02,
    )
    expected_float_interval_set = {
        item[3]
        for item in all_up_to_padded
        if min_inv_d2 <= item[0] <= max_inv_d2
    }
    expected_reso_dec_interval_set = {
        item[3]
        for item in all_up_to_padded
        if reso_min_dec <= item[2] <= reso_max_dec
    }
    expected_d_interval_set = {
        item[3]
        for item in all_up_to_padded
        if actual_d_min <= item[1] <= actual_d_max
    }
    expected_sphere_up_to_d_min_set = {
        item[3] for item in all_up_to_padded if item[0] <= max_inv_d2
    }
    if (
        expected_float_interval_set != expected_reso_dec_interval_set
        or expected_float_interval_set != expected_d_interval_set
        or expected_float_interval_set != expected_sphere_up_to_d_min_set
    ):
        raise ValueError(
            "Resolution interval boundary tie or low-resolution cut ambiguity detected "
            f"in serialized MTZ: float_interval={len(expected_float_interval_set)}, "
            f"reso_dec_interval={len(expected_reso_dec_interval_set)}, "
            f"d_interval={len(expected_d_interval_set)}, "
            f"sphere_up_to_d_min={len(expected_sphere_up_to_d_min_set)}."
        )
    if not observed_asu_set.issubset(expected_float_interval_set):
        raise ValueError(
            "Observed MTZ reciprocal-ASU reflections are not a subset of the enumerated "
            "allowed reciprocal-ASU population."
        )

    expected_unique_asu_count = len(expected_float_interval_set)
    observed_unique_asu_count = len(observed_asu_set)
    missing_unique_asu_count = expected_unique_asu_count - observed_unique_asu_count
    overall_completeness_percent = (
        100.0 * float(observed_unique_asu_count)
    ) / float(expected_unique_asu_count)
    if (
        overall_completeness_percent < MIN_COMPLETENESS_PERCENT
        or overall_completeness_percent > MAX_COMPLETENESS_PERCENT
    ):
        raise ValueError(
            f"Serialized MTZ physical reciprocal-ASU completeness "
            f"{overall_completeness_percent:.6f}% ({observed_unique_asu_count}/"
            f"{expected_unique_asu_count}) is outside required bounds "
            f"[{MIN_COMPLETENESS_PERCENT}, {MAX_COMPLETENESS_PERCENT}]."
        )

    return {
        "mtz_sha256": mtz_sha256,
        "mtz_byte_length": len(mtz_bytes),
        "space_group_number": sg_num,
        "space_group_hm": str(sg.hm),
        "point_group_hm": str(sg.point_group_hm()),
        "d_min": actual_d_min,
        "d_max": actual_d_max,
        "d_min_from_reso_card": d_min_from_reso_card,
        "d_max_from_reso_card": d_max_from_reso_card,
        "min_inv_d2": min_inv_d2,
        "max_inv_d2": max_inv_d2,
        "reso_limits_inverse_a2_decimals": list(
            cryst_ctx["resolution_limits_inverse_a2"]
        ),
        "cell_a_b_c_alpha_beta_gamma_decimals": list(
            cryst_ctx["cell_a_b_c_alpha_beta_gamma"]
        ),
        "resolution_tier": derived_tier,
        "raw_row_count": len(obs),
        "expected_unique_asu_count": expected_unique_asu_count,
        "observed_unique_asu_count": observed_unique_asu_count,
        "missing_unique_asu_count": missing_unique_asu_count,
        "overall_completeness_percent": overall_completeness_percent,
    }


def build_complete_neutral_mtz_bytes(
    *,
    target_index: int = 1,
    n_work: int = 1040,
    n_free: int = 60,
    f_label: str = "FOBS",
    sigf_label: str = "SIGFOBS",
    free_label: str = "R-free-flags",
    work_flag_val: int = 1,
    free_flag_val: int = 0,
    spacegroup_hm: str = SUPPORTED_SYNTHETIC_SPACEGROUP_HM,
    cell_params: tuple[float, float, float, float, float, float] | None = None,
    nominal_design_d_min: float | None = None,
    include_ancillary_columns: bool = False,
    wavelength_str: str = "0.97950",
    title_card: str = "TITLE synthetic_neutral_diffraction_dataset",
    project_name: str = "synthetic_proj",
    crystal_name: str = "synthetic_xtal",
    dataset_name: str = "synthetic_ds",
    sort_card: str = "SORT 1 2 3 0 0",
) -> bytes:
    """Build a deterministic, complete-metadata Gemmi MTZ byte stream with >= 90% ASU completeness.

    Supported domain (#1613, #1614, #1615):
    - Supports only standard orthorhombic ``P 21 21 21`` (``spacegroup_hm="P 21 21 21"``,
      ``#19``, ``PG222``) and positive orthorhombic ``cell_params`` with
      ``alpha == beta == gamma == 90.0``. Rejects ``P 1``, non-standard settings
      (such as ``P 1 1 21``), higher-symmetry metric mismatches (such as ``P 4``), and
      non-orthorhombic cells with ``ValueError`` before constructing or enumerating HKLs.
    - Uses locked ``gemmi.SpaceGroup.point_group_hm()`` and ``centring_type()`` for ``SYMINF``.
    - Enumerates symmetry-allowed unique reciprocal-ASU HKL reflections across a complete
      resolution shell and scales ``cell_params`` coherently so the serialized MTZ has
      ``>= 90.0%`` physical reciprocal-ASU completeness and actual ``d_min`` in the target's
      assigned resolution tier.
    - Sorts reflection rows by ascending ``(H, K, L)`` so ``SORT 1 2 3 0 0`` is substantiated
      across parent, derivative, and hygienic control MTZs.
    """
    checked_index = validate_strict_int(
        target_index,
        field_name="target_index",
        min_value=1,
    )
    sg = _validate_supported_synthetic_spacegroup(
        spacegroup_hm,
        context="build_complete_neutral_mtz_bytes",
    )
    if cell_params is not None:
        _, cell_params = _validate_supported_orthorhombic_unit_cell(
            cell_params,
            sg=sg,
            context="build_complete_neutral_mtz_bytes",
        )

    _, _, default_nominal_d_min = synthetic_tier_and_nominal_design_d_min(
        checked_index
    )
    design_d_min = (
        float(default_nominal_d_min)
        if nominal_design_d_min is None
        else float(nominal_design_d_min)
    )
    total_rows = n_work + n_free
    cell_params, sorted_hkls, free_hkl_set = _select_complete_shell_hkls_and_cell(
        sg=sg,
        total_rows=total_rows,
        n_free=n_free,
        nominal_design_d_min=design_d_min,
        target_index=checked_index,
        cell_params=cell_params,
    )
    unit_cell = gemmi.UnitCell(*cell_params)

    if include_ancillary_columns:
        columns_spec: tuple[tuple[str, str, int], ...] = (
            ("H", "H", 0),
            ("K", "H", 0),
            ("L", "H", 0),
            ("HLA", "A", 1),
            ("HLB", "A", 1),
            (f_label, "F", 1),
            (sigf_label, "Q", 1),
            ("F_ALT", "F", 1),
            ("SIGF_ALT", "Q", 1),
            (free_label, "I", 1),
            ("PHIC", "P", 1),
            ("FOM", "W", 1),
        )
    else:
        columns_spec = (
            ("H", "H", 0),
            ("K", "H", 0),
            ("L", "H", 0),
            (f_label, "F", 1),
            (sigf_label, "Q", 1),
            (free_label, "I", 1),
        )

    datasets_spec: tuple[tuple[int, str, str, str, str], ...] = (
        (0, "HKLIN", "HKLIN", "HKLIN", "0.00000"),
        (1, project_name, crystal_name, dataset_name, wavelength_str),
    )

    mtz = gemmi.Mtz(with_base=False)
    mtz.spacegroup = sg
    mtz.set_cell_for_all(unit_cell)
    for ds_id, proj_str, xtal_str, ds_str, dwavel_str in datasets_spec:
        ds = mtz.add_dataset(ds_str)
        ds.id = int(ds_id)
        ds.project_name = proj_str
        ds.crystal_name = xtal_str
        ds.dataset_name = ds_str
        ds.cell = unit_cell
        ds.wavelength = float(Decimal(dwavel_str))

    for col_label, col_type, col_ds_id in columns_spec:
        mtz.add_column(col_label, col_type, dataset_id=int(col_ds_id))

    seed_offset = checked_index * 13
    full_rows: list[list[float]] = []
    for row_idx, hkl_tuple in enumerate(sorted_hkls):
        h_i, k_i, l_i = hkl_tuple
        is_free = hkl_tuple in free_hkl_set
        flag_val = float(free_flag_val if is_free else work_flag_val)
        f_val = float(100.0 + ((row_idx + seed_offset) % 137) * 1.25)
        sigf_val = float(2.0 + ((row_idx + seed_offset) % 19) * 0.15)
        row_vals: list[float] = []
        for col_pos, (c_lbl, c_type, _) in enumerate(columns_spec):
            if c_lbl == "H":
                row_vals.append(float(h_i))
            elif c_lbl == "K":
                row_vals.append(float(k_i))
            elif c_lbl == "L":
                row_vals.append(float(l_i))
            elif c_lbl == f_label:
                row_vals.append(f_val)
            elif c_lbl == sigf_label:
                row_vals.append(sigf_val)
            elif c_lbl == free_label:
                row_vals.append(flag_val)
            elif c_type == "A":
                row_vals.append(0.1 * float((row_idx + col_pos) % 7))
            elif c_type in {"F", "Q"}:
                row_vals.append(10.0 + float((row_idx + col_pos) % 13))
            elif c_type == "P":
                row_vals.append(float((row_idx * 15) % 360))
            elif c_type == "W":
                row_vals.append(0.85)
            else:
                row_vals.append(1.0)
        full_rows.append(row_vals)

    ncols = len(columns_spec)
    nrows = len(full_rows)
    arr = np.asarray(full_rows, dtype=np.float32)
    mtz.set_data(arr)
    mtz.update_reso()
    raw_bytes = bytes(mtz.write_to_bytes())

    header_offset = (struct.unpack("<i", raw_bytes[4:8])[0] - 1) * 4
    table_bytearray = bytearray(raw_bytes[80:header_offset])
    raw_cards = [
        raw_bytes[pos : pos + 80].decode("ascii").strip()
        for pos in range(header_offset, len(raw_bytes), 80)
    ]
    cell_card = next((c for c in raw_cards if c.startswith("CELL ")), None)
    if cell_card is None:
        raise ValueError("Gemmi MTZ bytes lacked CELL record.")
    cell_tokens = " ".join(cell_card.split()[1:])

    group_ops = sg.operations()
    nsym = len(group_ops)
    nsymp = len(group_ops.sym_ops)
    latt = sg.centring_type()
    sg_num = sg.number
    sg_hm = sg.hm
    pg_hm = sg.point_group_hm()
    syminf_card = f"SYMINF {nsym} {nsymp} {latt} {sg_num} '{sg_hm}' PG{pg_hm}"
    symm_cards = [f"SYMM {_format_op_for_mtz_symm(op)}" for op in group_ops]

    gemmi_reso_card = next((c for c in raw_cards if c.startswith("RESO ")), None)
    if gemmi_reso_card is None:
        raise ValueError("Gemmi MTZ bytes lacked RESO record.")

    column_cards: list[str] = []
    for col_idx, (c_lbl, c_type, c_ds_id) in enumerate(columns_spec):
        finite_vals: list[float] = []
        for r_idx in range(nrows):
            word_offset = (r_idx * ncols + col_idx) * 4
            word_bytes = bytes(table_bytearray[word_offset : word_offset + 4])
            u32_val = struct.unpack("<I", word_bytes)[0]
            if (u32_val & 0x7F800000) != 0x7F800000:
                finite_vals.append(float(struct.unpack("<f", word_bytes)[0]))
        if finite_vals:
            cmin_str = f"{min(finite_vals):.4f}"
            cmax_str = f"{max(finite_vals):.4f}"
        else:
            cmin_str = "0.0"
            cmax_str = "0.0"
        column_cards.append(
            f"COLUMN {c_lbl} {c_type} {cmin_str} {cmax_str} {int(c_ds_id)}"
        )

    header_cards: list[str] = [
        "VERS MTZ:V1.1",
        title_card,
        f"NCOL {ncols} {nrows} 0",
        f"CELL {cell_tokens}",
        sort_card,
        syminf_card,
        *symm_cards,
        gemmi_reso_card,
        "VALM NAN",
        *column_cards,
        f"NDIF {len(datasets_spec)}",
    ]
    for ds_id, proj_str, xtal_str, ds_str, dwavel_str in datasets_spec:
        header_cards.extend(
            [
                f"PROJECT {int(ds_id)} {proj_str}",
                f"CRYSTAL {int(ds_id)} {xtal_str}",
                f"DATASET {int(ds_id)} {ds_str}",
                f"DCELL {int(ds_id)} {cell_tokens}",
                f"DWAVEL {int(ds_id)} {dwavel_str}",
            ]
        )
    header_cards.append("END")

    preamble = bytearray(raw_bytes[:80])
    preamble[:4] = b"MTZ "
    preamble[4:8] = struct.pack("<i", (80 + len(table_bytearray)) // 4 + 1)
    preamble[8:12] = bytes.fromhex("44410000")
    return (
        bytes(preamble)
        + bytes(table_bytearray)
        + b"".join(_pad80(c) for c in header_cards)
    )


def build_candidate_intake_metadata_dict(
    *,
    target_id: str,
    accession: str,
    d_min: float,
    polymer_chain_ids: Sequence[str],
    is_holo_or_metalloprotein: bool,
    holo_category: str,
    bound_component_ids: Sequence[str],
    evidence_summary: str,
    overall_completeness_percent: float = 98.5,
    deposited_r_free: float | None = 0.225,
    refmac_r_free: float | None = 0.220,
    archive_source: str = "wwPDB/RCSB",
    synthetic_fixture: bool = True,
) -> dict[str, Any]:
    """Build a canonical candidate intake metadata dictionary for :func:`audit_candidate`."""
    checked_tid = validate_non_empty_str(target_id, field_name="target_id")
    checked_acc = validate_pdb_accession(accession, field_name="accession")
    checked_syn = validate_strict_bool(
        synthetic_fixture,
        field_name="synthetic_fixture",
    )
    return {
        "accession": checked_acc,
        "target_id": checked_tid,
        "archive_source": archive_source,
        "experimental_method": "X-RAY DIFFRACTION",
        "diffraction_dataset_count": 1,
        "overall_completeness_percent": float(overall_completeness_percent),
        "d_min": float(d_min),
        "polymer_evidence": {
            "classification_status": "resolved",
            "has_standard_polymer_chains": True,
            "ca_only": False,
            "unk_only": False,
            "polymer_chain_ids": list(polymer_chain_ids),
        },
        "holo_metal_classification": {
            "is_holo_or_metalloprotein": bool(is_holo_or_metalloprotein),
            "category": str(holo_category),
            "bound_component_ids": list(bound_component_ids),
            "evidence_summary": str(evidence_summary),
        },
        "deposited_r_free": deposited_r_free,
        "refmac_r_free": refmac_r_free,
        "synthetic_fixture": checked_syn,
    }


def build_candidate_intake_metadata_bytes(**kwargs: Any) -> bytes:
    """Serialize a candidate intake metadata dictionary to canonical UTF-8 JSON bytes."""
    return canonical_json_bytes(build_candidate_intake_metadata_dict(**kwargs))


@lru_cache(maxsize=64)
def _cached_synthetic_target_source_tuple(target_index: int) -> dict[str, Any]:
    tid = synthetic_target_id(target_index)
    accession = synthetic_private_accession(target_index)
    expected_tier_id, within_tier_idx, nominal_design_d_min = (
        synthetic_tier_and_nominal_design_d_min(target_index)
    )
    holo_spec = synthetic_holo_metal_spec(target_index)

    pdb_bundle = build_neutral_target_pdb_bytes(target_index)
    model_bytes: bytes = pdb_bundle["model_bytes"]
    model_sha256: str = pdb_bundle["model_sha256"]

    include_ancillary = tid in REPRESENTATIVE_ANCILLARY_MTZ_TARGET_IDS
    n_work = 1040 + (target_index % 12) * 10
    n_free = 60 + (target_index % 6) * 2
    mtz_bytes = build_complete_neutral_mtz_bytes(
        target_index=target_index,
        n_work=n_work,
        n_free=n_free,
        nominal_design_d_min=nominal_design_d_min,
        include_ancillary_columns=include_ancillary,
    )
    mtz_sha256 = sha256_bytes(mtz_bytes, field_name=f"{tid}.mtz_bytes")
    mtz_reso_summary = extract_serialized_mtz_resolution_summary(mtz_bytes)
    actual_d_min = float(mtz_reso_summary["d_min"])
    actual_d_max = float(mtz_reso_summary["d_max"])
    completeness = float(mtz_reso_summary["overall_completeness_percent"])
    expected_unique_asu_count = int(mtz_reso_summary["expected_unique_asu_count"])
    observed_unique_asu_count = int(mtz_reso_summary["observed_unique_asu_count"])
    missing_unique_asu_count = int(mtz_reso_summary["missing_unique_asu_count"])
    tier_id = str(mtz_reso_summary["resolution_tier"])
    if tier_id != expected_tier_id:
        raise ValueError(
            f"{tid} serialized MTZ resolution_tier ({tier_id!r} at d_min={actual_d_min}) "
            f"disagrees with assigned tier {expected_tier_id!r}."
        )

    ligand_cifs: list[dict[str, Any]] = []
    ligand_cif_descriptors: list[dict[str, Any]] = []
    raw_allowed_restraints: list[dict[str, Any]] = []
    allowed_restraint_bytes_by_id: dict[str, bytes] = {}
    if holo_spec["has_organic_ligand"]:
        cif_relpath = validate_portable_relpath(
            "restraints/lg1.cif",
            field_name=f"{tid}.ligand_cifs[0].path",
            required_suffix=".cif",
        )
        cif_bytes = build_neutral_ligand_cif_bytes("LG1", variant=target_index)
        cif_sha256 = sha256_bytes(
            cif_bytes,
            field_name=f"{tid}.ligand_cifs[0].bytes",
        )
        ligand_cifs.append(
            {
                "path": cif_relpath,
                "bytes": cif_bytes,
                "expected_sha256": cif_sha256,
                "comp_id": "LG1",
            }
        )
        ligand_cif_descriptors.append(
            {
                "path": cif_relpath,
                "sha256": cif_sha256,
                "byte_length": len(cif_bytes),
                "comp_id": "LG1",
            }
        )
        restraint_id = "restraint_lg1"
        raw_allowed_restraints.append(
            {
                "restraint_id": restraint_id,
                "relpath": cif_relpath,
                "sha256": cif_sha256,
                "byte_length": len(cif_bytes),
            }
        )
        allowed_restraint_bytes_by_id[restraint_id] = cif_bytes

    normalized_allowed_restraints, allowed_restraints_digest_sha256 = (
        _normalize_and_validate_allowed_restraints(
            raw_allowed_restraints,
            allowed_restraint_bytes_by_id=allowed_restraint_bytes_by_id,
            context=tid,
        )
    )

    deposited_r_free = round(0.195 + 0.0015 * target_index, 4)
    refmac_r_free = round(0.190 + 0.0015 * target_index, 4)
    metadata_dict = build_candidate_intake_metadata_dict(
        target_id=tid,
        accession=accession,
        d_min=actual_d_min,
        polymer_chain_ids=pdb_bundle["polymer_chain_ids"],
        is_holo_or_metalloprotein=holo_spec["is_holo_or_metalloprotein"],
        holo_category=holo_spec["category"],
        bound_component_ids=holo_spec["bound_component_ids"],
        evidence_summary=holo_spec["evidence_summary"],
        overall_completeness_percent=completeness,
        deposited_r_free=deposited_r_free,
        refmac_r_free=refmac_r_free,
        synthetic_fixture=True,
    )
    metadata_bytes = canonical_json_bytes(metadata_dict)
    metadata_sha256 = sha256_bytes(
        metadata_bytes,
        field_name=f"{tid}.metadata_bytes",
    )

    starting_model_relpath = validate_portable_relpath(
        "inputs/starting_model.pdb",
        field_name=f"{tid}.starting_model_relpath",
    )
    parent_mtz_relpath = validate_portable_relpath(
        "inputs/parent_reflections.mtz",
        field_name=f"{tid}.parent_mtz_relpath",
    )
    common_derivative_relpath = validate_portable_relpath(
        "inputs/common_analysis_derivative.mtz",
        field_name=f"{tid}.common_analysis_derivative_relpath",
    )

    # Strictly JSON-compatible target summary receipt (no raw bytes).
    json_summary_payload: dict[str, Any] = {
        "schema": SYNTHETIC_TARGET_SOURCE_TUPLE_SCHEMA,
        "synthetic_fixture": True,
        "target_index": target_index,
        "target_id": tid,
        "private_accession": accession,
        "tier_id": tier_id,
        "difficulty_tier": int(tier_id[1:]),
        "within_tier_index": within_tier_idx,
        "nominal_design_d_min": nominal_design_d_min,
        "d_min": actual_d_min,
        "d_max": actual_d_max,
        "expected_unique_asu_count": expected_unique_asu_count,
        "observed_unique_asu_count": observed_unique_asu_count,
        "missing_unique_asu_count": missing_unique_asu_count,
        "overall_completeness_percent": completeness,
        "mtz_resolution_summary": mtz_reso_summary,
        "starting_model_relpath": starting_model_relpath,
        "parent_mtz_relpath": parent_mtz_relpath,
        "common_analysis_derivative_relpath": common_derivative_relpath,
        "parent_model_sha256": model_sha256,
        "parent_model_byte_length": len(model_bytes),
        "parent_mtz_sha256": mtz_sha256,
        "parent_mtz_byte_length": len(mtz_bytes),
        "include_ancillary_mtz_columns": include_ancillary,
        "mtz_selectors": copy.deepcopy(DEFAULT_MTZ_SELECTORS),
        "ligand_cif_descriptors": ligand_cif_descriptors,
        "allowed_restraints": normalized_allowed_restraints,
        "allowed_restraints_digest_sha256": allowed_restraints_digest_sha256,
        "metadata_dict": metadata_dict,
        "metadata_sha256": metadata_sha256,
        "metadata_byte_length": len(metadata_bytes),
        "holo_metal_spec": holo_spec,
        "polymer_chain_ids": pdb_bundle["polymer_chain_ids"],
        "polymer_chains": pdb_bundle["polymer_chains"],
        "is_multi_chain_t16_representative": tid
        in REPRESENTATIVE_MULTI_CHAIN_T16_TARGET_IDS,
        "is_active_site_representative": tid
        in REPRESENTATIVE_ACTIVE_SITE_TARGET_IDS,
        "catalytic_residue_keys": pdb_bundle["catalytic_residue_keys"],
        "ligand_residue_keys": pdb_bundle["ligand_residue_keys"],
        "metal_atom_keys": pdb_bundle["metal_atom_keys"],
        "water_residue_keys": pdb_bundle["water_residue_keys"],
    }
    stamped_summary = stamp_result_free_receipt(json_summary_payload)
    target_summary_sha256 = canonical_json_sha256(stamped_summary)
    target_summary_receipt = stamp_result_free_receipt(
        {
            **stamped_summary,
            "target_source_summary_sha256": target_summary_sha256,
        }
    )

    # Attach raw bytes outside JSON stamping/hashing.
    carrier: dict[str, Any] = copy.deepcopy(target_summary_receipt)
    carrier["target_summary_receipt"] = target_summary_receipt
    carrier["model_bytes"] = model_bytes
    carrier["mtz_bytes"] = mtz_bytes
    carrier["metadata_bytes"] = metadata_bytes
    carrier["ligand_cifs"] = ligand_cifs
    carrier["allowed_restraint_bytes_by_id"] = allowed_restraint_bytes_by_id
    return carrier


def build_synthetic_stage3_target_source_tuple(
    target_index: int,
) -> dict[str, Any]:
    """Return a deep copy of the deterministic synthetic source tuple for 1-based ``target_index``."""
    return copy.deepcopy(_cached_synthetic_target_source_tuple(target_index))


@lru_cache(maxsize=2)
def _cached_synthetic_stage3_source_pool() -> dict[str, Any]:
    bound_exclusions = load_development_exclusions()
    excluded_accessions = set(bound_exclusions["excluded_accessions"])
    excluded_hash_index = bound_exclusions["artifact_hash_index"]

    targets: list[dict[str, Any]] = []
    private_accession_by_target_id: dict[str, str] = {}
    target_id_by_private_accession: dict[str, str] = {}
    tier_counts: dict[str, int] = {tier: 0 for tier in TIER_IDS}
    tier_holo_counts: dict[str, int] = {tier: 0 for tier in TIER_IDS}

    seen_model_shas: set[str] = set()
    seen_mtz_shas: set[str] = set()
    seen_meta_shas: set[str] = set()

    for idx in range(1, SYNTHETIC_POOL_TARGET_COUNT + 1):
        tup = _cached_synthetic_target_source_tuple(idx)
        tid = tup["target_id"]
        acc = tup["private_accession"]
        tier = tup["tier_id"]
        if acc in excluded_accessions:
            raise ValueError(
                f"Synthetic accession {acc!r} collides with Stage 2 dev_exclusions."
            )
        for sha_field in (
            "parent_model_sha256",
            "parent_mtz_sha256",
            "metadata_sha256",
        ):
            if tup[sha_field] in excluded_hash_index:
                raise ValueError(
                    f"Synthetic {tid}.{sha_field} collides with Stage 2 dev_exclusions."
                )
        if tup["parent_model_sha256"] in seen_model_shas:
            raise ValueError(f"Duplicate parent_model_sha256 at {tid}.")
        if tup["parent_mtz_sha256"] in seen_mtz_shas:
            raise ValueError(f"Duplicate parent_mtz_sha256 at {tid}.")
        if tup["metadata_sha256"] in seen_meta_shas:
            raise ValueError(f"Duplicate metadata_sha256 at {tid}.")
        seen_model_shas.add(tup["parent_model_sha256"])
        seen_mtz_shas.add(tup["parent_mtz_sha256"])
        seen_meta_shas.add(tup["metadata_sha256"])

        private_accession_by_target_id[tid] = acc
        target_id_by_private_accession[acc] = tid
        tier_counts[tier] += 1
        if tup["holo_metal_spec"]["is_holo_or_metalloprotein"]:
            tier_holo_counts[tier] += 1
        targets.append(tup)

    for tier in TIER_IDS:
        if tier_counts[tier] != SYNTHETIC_POOL_TARGETS_PER_TIER:
            raise ValueError(
                f"Expected {SYNTHETIC_POOL_TARGETS_PER_TIER} targets in {tier}, "
                f"got {tier_counts[tier]}."
            )
        if tier_holo_counts[tier] < COHORT_MIN_HOLO_PER_TIER:
            raise ValueError(
                f"Expected >= {COHORT_MIN_HOLO_PER_TIER} holo/metalloprotein targets "
                f"in {tier}, got {tier_holo_counts[tier]}."
            )
    if sum(tier_holo_counts.values()) < COHORT_MIN_HOLO_TOTAL:
        raise ValueError(
            f"Expected >= {COHORT_MIN_HOLO_TOTAL} total holo/metalloprotein targets, "
            f"got {sum(tier_holo_counts.values())}."
        )

    summary_manifest = {
        "schema": SYNTHETIC_SOURCE_POOL_SCHEMA,
        "registration_status": REGISTRATION_STATUS,
        "synthetic_fixture": True,
        "dev_exclusions_manifest_sha256": COMMITTED_DEV_EXCLUSIONS_MANIFEST_SHA256,
        "target_count": len(targets),
        "tier_counts": tier_counts,
        "tier_holo_or_metalloprotein_counts": tier_holo_counts,
        "total_holo_or_metalloprotein_count": sum(tier_holo_counts.values()),
        "min_polymer_chain_residues": min(
            ch["sequence_length"]
            for t in targets
            for ch in t["polymer_chains"]
        ),
        "min_overall_completeness_percent": min(
            t["overall_completeness_percent"] for t in targets
        ),
        "max_overall_completeness_percent": max(
            t["overall_completeness_percent"] for t in targets
        ),
        "representative_ancillary_mtz_target_ids": list(
            REPRESENTATIVE_ANCILLARY_MTZ_TARGET_IDS
        ),
        "representative_multi_chain_t16_target_ids": list(
            REPRESENTATIVE_MULTI_CHAIN_T16_TARGET_IDS
        ),
        "representative_active_site_target_ids": list(
            REPRESENTATIVE_ACTIVE_SITE_TARGET_IDS
        ),
        "target_digests": [
            {
                "target_id": t["target_id"],
                "tier_id": t["tier_id"],
                "d_min": t["d_min"],
                "d_max": t["d_max"],
                "expected_unique_asu_count": t["expected_unique_asu_count"],
                "observed_unique_asu_count": t["observed_unique_asu_count"],
                "missing_unique_asu_count": t["missing_unique_asu_count"],
                "overall_completeness_percent": t[
                    "overall_completeness_percent"
                ],
                "is_holo_or_metalloprotein": t["holo_metal_spec"][
                    "is_holo_or_metalloprotein"
                ],
                "holo_category": t["holo_metal_spec"]["category"],
                "parent_model_sha256": t["parent_model_sha256"],
                "parent_mtz_sha256": t["parent_mtz_sha256"],
                "metadata_sha256": t["metadata_sha256"],
                "allowed_restraints_digest_sha256": t[
                    "allowed_restraints_digest_sha256"
                ],
                "target_source_summary_sha256": t[
                    "target_source_summary_sha256"
                ],
                "polymer_chain_ids": t["polymer_chain_ids"],
                "polymer_chain_lengths": {
                    ch["chain_id"]: ch["sequence_length"]
                    for ch in t["polymer_chains"]
                },
            }
            for t in targets
        ],
    }
    stamped_summary = stamp_result_free_receipt(summary_manifest)
    pool_manifest_sha256 = canonical_json_sha256(stamped_summary)
    summary_receipt = stamp_result_free_receipt(
        {
            **stamped_summary,
            "source_pool_manifest_sha256": pool_manifest_sha256,
            "private_accession_by_target_id": private_accession_by_target_id,
            "target_id_by_private_accession": target_id_by_private_accession,
        }
    )

    # Attach raw-byte-bearing target carriers outside strict JSON stamping/hashing.
    pool_carrier: dict[str, Any] = copy.deepcopy(summary_receipt)
    pool_carrier["summary_receipt"] = summary_receipt
    pool_carrier["targets"] = copy.deepcopy(targets)
    pool_carrier["targets_by_id"] = {
        t["target_id"]: copy.deepcopy(t) for t in targets
    }
    return pool_carrier


def build_synthetic_stage3_source_pool() -> dict[str, Any]:
    """Return a deterministic 48-target synthetic Stage 3 source pool."""
    return copy.deepcopy(_cached_synthetic_stage3_source_pool())


def extract_intake_cohort_candidates(
    source_pool: Mapping[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Project raw candidate intake dictionaries for :func:`validate_cohort_quotas`."""
    pool = (
        _cached_synthetic_stage3_source_pool()
        if source_pool is None
        else source_pool
    )
    raw_targets = pool["targets"]
    candidates: list[dict[str, Any]] = []
    for tup in raw_targets:
        candidates.append(
            {
                "target_id": tup["target_id"],
                "accession": tup["private_accession"],
                "model_bytes": tup["model_bytes"],
                "mtz_bytes": tup["mtz_bytes"],
                "metadata_bytes": tup["metadata_bytes"],
                "ligand_cifs": copy.deepcopy(tup["ligand_cifs"]),
                "mtz_selectors": copy.deepcopy(tup["mtz_selectors"]),
                "expected_model_sha256": tup["parent_model_sha256"],
                "expected_mtz_sha256": tup["parent_mtz_sha256"],
                "expected_metadata_sha256": tup["metadata_sha256"],
            }
        )
    return candidates
