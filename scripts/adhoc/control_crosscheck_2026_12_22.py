"""Cross-check control inputs for #1047 and #1048, 2026-12-22.

Read pinned PDB, structural mmCIF and MTZ bytes plus the December 20 ledger.
Write per-model conformer and resolution evidence without choosing a profile,
assigning flags or evaluating any refinement outcome.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
import math
from pathlib import Path
import sys
import tempfile

import numpy as np

SCRIPTS = Path(__file__).resolve().parents[1]
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from adhoc import control_population_ledger_2026_12_20 as ledger  # noqa: E402
from audit_1sar_retained_evidence import _mtz_headers  # noqa: E402
from phenix_stage2_profiles import WATER_SUB_0P90_CUTOFF, resolution_tier  # noqa: E402

PARENT = ledger.prior.DATA / "control_population_ledger_2026-12-20.json"
PIN = "68cb6df36d7339ed875512468c97c98f20413a3241d074e8eee1698f8a07e81b"


def membership(keys):
    ordered = sorted(keys)
    raw = json.dumps(ordered, separators=(",", ":")).encode("ascii")
    return {"rows": len(ordered), "sha256": sha256(raw).hexdigest()}


def cif_atoms(data, accession):
    """Independent author keys from the structural CIF, including every heavy altloc."""
    import gemmi

    block = gemmi.cif.read_string(data).sole_block()
    if block.name.upper() != accession:
        raise ValueError("Wrong structural CIF")
    entities = {}
    for row in block.find("_entity.", ["id", "type"]):
        if row.str(0) in entities:
            raise ValueError("Duplicate entity")
        entities[row.str(0)] = row.str(1)
    columns = ("pdbx_PDB_model_num auth_asym_id auth_seq_id pdbx_PDB_ins_code "
               "auth_comp_id auth_atom_id label_alt_id type_symbol occupancy "
               "label_entity_id").split()
    atoms = {}
    for row in block.find("_atom_site.", columns):
        if row.str(7).upper() in {"H", "D"}:
            continue
        key = (int(row[0]), row.str(1), int(row[2]), row.str(3),
               row.str(4), row.str(5), row.str(6))
        occ = float(row[8])
        if key[0] != 1 or key in atoms or not math.isfinite(occ):
            raise ValueError(f"Invalid single-model CIF atom {key}")
        atoms[key] = (occ, entities[row.str(9)], row.str(7).upper())
    if not atoms:
        raise ValueError("Missing heavy atoms")
    return atoms


def select(atoms):
    """Choose directly from CIF occupancies before seeing the PDB projection."""
    groups = defaultdict(list)
    for key in atoms:
        groups[key[:-1]].append(key)
    selected, unresolved = set(), set()
    tied = 0
    for keys in groups.values():
        top = max(atoms[k][0] for k in keys)
        best = [k for k in keys if atoms[k][0] == top]
        if len(best) == 1:
            selected.add(best[0])
        elif best[0][:-1] + ("A",) in best:
            selected.add(best[0][:-1] + ("A",))
            tied += 1
        else:
            unresolved.update(keys)
    return selected, unresolved, tied


def pdb_atoms(data, cif):
    """Retain native PDB occupancy precision and compare all heavy identities."""
    records = {}
    for line in data.decode("ascii").splitlines():
        if line[:6] == "MODEL " and int(line[6:]) != 1:
            raise ValueError("Only single-model controls are supported")
        if line[:6] not in {"ATOM  ", "HETATM"}:
            continue
        element = line[76:78].strip().upper()
        if element in {"H", "D"}:
            continue
        key = (1, line[21].strip(), int(line[22:26]), line[26].strip(),
               line[17:20].strip(), line[12:16].strip(), line[16].strip())
        occ = float(line[54:60])
        if key in records or key not in cif or element != cif[key][2] or not math.isfinite(occ):
            raise ValueError(f"PDB/CIF identity mismatch {key}")
        records[key] = (occ, cif[key][1], element)
    if records.keys() != cif.keys():
        raise ValueError("Missing PDB identity")
    return records


def atom_evidence(model, cif, parent):
    from phenix_stage3_evaluators import (
        HEAVY_ATOM_POPULATION_SCOPE_ALL_HEAVY, build_heavy_atom_population_projection,
    )

    deposited = cif_atoms(cif, parent["pdb_id"])
    cif_chosen, cif_blocked, cif_tied = select(deposited)
    atoms = pdb_atoms(model, deposited)
    changed = [k for k in atoms if atoms[k][0] != deposited[k][0]]
    chosen, blocked, tied = select(atoms)
    secondary = atoms.keys() - chosen - blocked
    refusal = None
    try:
        evidence = build_heavy_atom_population_projection(
            model_bytes=model, expected_model_sha256=parent["model_sha256"],
            population_scope=HEAVY_ATOM_POPULATION_SCOPE_ALL_HEAVY,
            require_resolved_u07=False,
        )
    except ValueError as exc:
        # Geometrically uninterpreted comparisons of deposited keys remain
        # possible when the Stage 3 reader rejects a repeated chain segment.
        if "Discontinuous duplicate chain_id=" not in str(exc):
            raise
        refusal = str(exc)
    else:
        primary = evidence["compared_heavy_atoms"]
        winners = {tuple(a["selected_inventory_key_7"]) for a in primary}
        discarded = set(map(tuple, evidence["discarded_secondary_heavy_atom_keys_7"]))
        unresolved = set(map(tuple, evidence["unresolved_tie_atom_keys_7"]))
        if (winners != chosen or len(primary) != len(chosen) or unresolved != blocked
                or discarded != secondary):
            raise ValueError("Independent PDB and Stage 3 selections disagree")
        for atom in primary:
            key = tuple(atom["selected_inventory_key_7"])
            occupancy, entity, element = atoms[key]
            if (atom["selected_occupancy"] != occupancy or atom["element"].upper() != element
                    or atom["is_water"] != (entity == "water")):
                raise ValueError(f"Primary atom mismatch {key}")
    classes = {name: {k for k, v in atoms.items() if v[1] == name}
               for name in ("polymer", "water", "non-polymer")}
    if set().union(*classes.values()) != atoms.keys():
        raise ValueError("Unexpected entity class")
    earlier = parent["coordinate_records"]["populations"]
    if (len(atoms) != sum(earlier[c]["rows"] for c in earlier if c != "h_d")
            or len(classes["water"]) != earlier["water_heavy"]["rows"]):
        raise ValueError("Coordinate ledger disagreement")
    return {
        "stage3_projection": "refused" if refusal else "matched",
        "stage3_refusal": refusal,
        "all_heavy": membership(atoms),
        "primary": membership(chosen),
        "secondary": membership(secondary),
        "unresolved": membership(blocked),
        "unresolved_keys": sorted(blocked),
        "alternate_choices": [
            {"key": key, "pdb_occupancy": atoms[key][0], "cif_occupancy": deposited[key][0]}
            for key in sorted(chosen ^ cif_chosen)
        ],
        "tie_a_groups": tied,
        "cif_primary": membership(cif_chosen),
        "cif_unresolved": membership(cif_blocked),
        "cif_tie_a_groups": cif_tied,
        "different_occupancies": membership(changed),
        "max_occupancy_difference": max(abs(atoms[k][0] - deposited[k][0]) for k in atoms),
        "pdb_only_primary": sorted(chosen - cif_chosen),
        "cif_only_primary": sorted(cif_chosen - chosen),
        "entities": {k: {"all": membership(v), "primary": membership(v & chosen)}
                     for k, v in classes.items()},
        "nonpolymer_components": dict(sorted(Counter(k[4] for k in classes["non-polymer"]).items())),
    }


def raw_table(data):
    """Read the original little-endian float table without Gemmi's MTZ reader."""
    offset, headers = _mtz_headers(data)
    fields = [s.split() for s in headers]
    (dimensions,) = [r for r in fields if r[0] == "NCOL"]
    (cell,) = [r for r in fields if r[0] == "CELL"]
    ncol, nrows, nbatches = map(int, dimensions[1:])
    columns = [r for r in fields if r[0] == "COLUMN"]
    if (nbatches or nrows <= 0 or len(columns) != ncol or offset != 80 + 4 * ncol * nrows
            or [(c[1], c[2]) for c in columns[:3]] != [(k, "H") for k in "HKL"]):
        raise ValueError("Unexpected MTZ layout")
    labels = [c[1] for c in columns]
    if len(set(labels)) != ncol:
        raise ValueError("Ambiguous column labels")
    indices = [labels.index(n) for n in ("FOBS", "SIGFOBS", "R-free-flags")]
    if ([columns[i][2] for i in indices] != ["F", "Q", "I"]
            or len({columns[i][-1] for i in indices}) != 1):
        raise ValueError("Incompatible observation columns")
    table = np.frombuffer(data, dtype="<f4", offset=80, count=ncol * nrows).reshape(nrows, ncol)
    return table[:, :3], table[:, indices].T, list(map(float, cell[1:]))


def spacings(hkl, cell):
    a, b, c, alpha, beta, gamma = cell
    ca, cb, cg = np.cos(np.radians([alpha, beta, gamma]))
    metric = [[a*a, a*b*cg, a*c*cb], [a*b*cg, b*b, b*c*ca], [a*c*cb, b*c*ca, c*c]]
    inv_d2 = np.einsum("ij,jk,ik->i", hkl, np.linalg.inv(metric), hkl)
    if not np.isfinite(inv_d2).all() or (inv_d2 <= 0).any():
        raise ValueError("Invalid reciprocal spacing")
    return 1 / np.sqrt(inv_d2)


def count_compatible(free, total):
    """U01 count checks under one hypothetical encoding. No role inference."""
    import phenix_stage3_intake as intake

    return (free >= intake.MIN_FREE_REFLECTIONS and total - free >= intake.MIN_WORK_REFLECTIONS
            and intake.FREE_FRACTION_MIN_NUMERATOR * total <= intake.FREE_FRACTION_DENOMINATOR * free
            <= intake.FREE_FRACTION_MAX_NUMERATOR * total)


def range_evidence(data, parent):
    import gemmi

    hkl, (f, sigma, flag), cell = raw_table(data)
    if (not np.isfinite(hkl).all() or not np.equal(hkl, hkl.astype("<i4")).all()
            or not np.isin(flag, [0, 1]).all()):
        raise ValueError("Invalid reflection identity or code")
    mask = np.isfinite(f) & np.isfinite(sigma) & (sigma > 0)
    eligible = hkl[mask].astype("<i4")
    if not len(eligible) or len(np.unique(eligible, axis=0)) != len(eligible):
        raise ValueError("Empty or repeated input reflection")
    by_code = []
    for part in parent["reflections"]:
        code, buckets = part["raw_code"], part["buckets"]
        # These pinned inputs have no eligible zero or negative amplitudes.
        # Refuse a different domain instead of silently dropping those rows.
        if buckets["zero_f"]["rows"] or buckets["negative_f"]["rows"]:
            raise ValueError("Input needs an expanded membership comparison")
        subset = eligible[flag[mask] == code]
        ordered = np.sort(subset.view([("h", "<i4"), ("k", "<i4"), ("l", "<i4")]).ravel())
        if {"rows": len(ordered), "sha256": sha256(ordered.tobytes()).hexdigest()} != buckets["positive_f"]:
            raise ValueError("Input reflection membership differs from the ledger")
        by_code.append({"raw_code": code, "rows": len(subset),
                        "compatible_with_u01_counts_if_free": count_compatible(len(subset), len(eligible)),
                        "source_order_sha256": sha256(subset.tobytes()).hexdigest()})
    distances = spacings(eligible, cell)
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "control.mtz"
        path.write_bytes(data)
        table = gemmi.read_mtz_file(str(path))
        if not np.array_equal(table.array[:, :3], hkl):
            raise ValueError("Source HKL order mismatch")
        reference = table.make_d_array()[mask]
    if not np.allclose(distances, reference, atol=0, rtol=1e-6):
        raise ValueError("Unit-cell calculation disagrees with Gemmi")
    minimum = float(distances.min())
    return {"rows": len(eligible), "source_order_sha256": sha256(eligible.tobytes()).hexdigest(),
            "by_code": by_code, "minimum_spacing_angstrom": minimum,
            "limiting_hkl": eligible[distances.argmin()].tolist(),
            "tier_at_minimum": str(resolution_tier(minimum)),
            "below_0_90_at_minimum": minimum < WATER_SUB_0P90_CUTOFF,
            "max_relative_d_error": float(np.max(np.abs(reference / distances - 1)))}

def inputs(case):
    parents = json.loads(ledger.prior.checked(PARENT, PIN))["controls"]
    for base, inventory in ledger.inputs(case):
        parent = ledger.prior.unique(parents, base["pdb_id"])[1]
        yield parent, {r["role"]: r for r in inventory["files"]}


def audit(parent, files, cache):
    snapshots = {role: ledger.prior.checked(cache / Path(r["path"]).name, r["observed_sha256"])
                 for role, r in files.items() if role in {"model", "cif", "mtz"}}
    pins = {k: sha256(v).hexdigest() for k, v in snapshots.items()}
    if pins["model"] != parent["model_sha256"] or pins["mtz"] != parent["mtz_sha256"]:
        raise ValueError("Mismatched December 20 ledger")
    return {"pdb_id": parent["pdb_id"], "input_sha256": pins,
            "enrollment_d_min_angstrom": parent["enrollment_d_min_angstrom"],
            "mtz_identity": parent["mtz_identity"],
            "atoms": atom_evidence(snapshots["model"], snapshots["cif"], parent),
            "reflections": range_evidence(snapshots["mtz"], parent),
            "profile_selected": False, "flag_roles_assigned": False, "execution_ready": False}


def summarize(controls):
    result = defaultdict(list)
    total = Counter()
    for c in controls:
        name, atoms, obs = c["pdb_id"], c["atoms"], c["reflections"]
        for key in ("all_heavy", "primary", "secondary", "unresolved", "different_occupancies"):
            total[key] += atoms[key]["rows"]
        for key, group in atoms["entities"].items():
            total[key] += group["all"]["rows"]
            total[key + "_primary"] += group["primary"]["rows"]
        total["input_hkls"] += obs["rows"]
        result[obs["tier_at_minimum"]].append(name)
        if atoms["stage3_refusal"]:
            result["stage3_refused"].append(name)
        elif not atoms["unresolved"]["rows"]:
            result["stage3_complete_primary"].append(name)
        if atoms["unresolved"]["rows"]:
            result["unresolved"].append(name)
        if atoms["different_occupancies"]["rows"]:
            result["occupancies_differ"].append(name)
        if atoms["alternate_choices"]:
            result["primary_differs"].append(name)
        if not any(p["compatible_with_u01_counts_if_free"] for p in obs["by_code"]):
            result["neither_code_meets_u01_counts"].append(name)
        if (c["enrollment_d_min_angstrom"] < WATER_SUB_0P90_CUTOFF) != obs["below_0_90_at_minimum"]:
            result["water_boundary_discrepancy"].append(name)
    return {"totals": dict(total), "groups": dict(result)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--case")
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--output", type=Path)
    action.add_argument("--plan", action="store_true")
    args = parser.parse_args()
    controls = []
    for parent, files in inputs(args.case):
        print(parent["pdb_id"], flush=True)
        if args.plan:
            for key in ("model", "cif", "mtz"):
                if (args.cache / Path(files[key]["path"]).name).stat().st_size <= 0:
                    raise ValueError("Empty input")
            continue
        controls.append(audit(parent, files, args.cache))
    if args.plan:
        return
    import gemmi

    with args.output.open("x") as out:
        json.dump({"ledger_sha256": PIN, "gemmi_version": gemmi.__version__,
                   "summary": summarize(controls), "controls": controls}, out, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main()
