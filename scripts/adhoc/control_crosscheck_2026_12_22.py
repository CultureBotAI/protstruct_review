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
from audit_1sar_retained_evidence import _mtz_headers, mtz_crystallographic_context  # noqa: E402
from phenix_stage2_profiles import WATER_SUB_0P90_CUTOFF, resolution_tier  # noqa: E402
from t03_reflection_retention import _require_supported_mtz  # noqa: E402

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
        if not row.str(7).strip():
            raise ValueError("Missing CIF element")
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
    """Choose maximum occupancy, breaking ties only when A is a maximum."""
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
    began = ended = unwrapped = False
    for line in data.decode("ascii").splitlines():
        if line[:6] == "MODEL ":
            if began or unwrapped or int(line[6:]) != 1:
                raise ValueError("Only single-model controls are supported")
            began = True
            continue
        if line[:6] == "ENDMDL":
            if not began or ended:
                raise ValueError("Unexpected ENDMDL")
            ended = True
            continue
        if line[:6] not in {"ATOM  ", "HETATM"}:
            continue
        if not began:
            unwrapped = True
        if ended or len(line) < 78 or not line[76:78].strip():
            raise ValueError("Missing element or out-of-model PDB record")
        element = line[76:78].strip().upper()
        if element in {"H", "D"}:
            continue
        key = (1, line[21].strip(), int(line[22:26]), line[26].strip(),
               line[17:20].strip(), line[12:16].strip(), line[16].strip())
        occ = float(line[54:60])
        if key in records or key not in cif or element != cif[key][2] or not math.isfinite(occ):
            raise ValueError(f"PDB/CIF identity mismatch {key}")
        records[key] = (occ, cif[key][1], element, line[:6])
    if began != ended:
        raise ValueError("Unclosed MODEL")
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
    if {k for k in atoms if k[4] in ledger.WATER} != {k for k in atoms if atoms[k][1] == "water"}:
        raise ValueError("Water identity mismatch")
    if ledger.atoms(model) != parent["coordinate_records"]:
        raise ValueError("Record identities differ from coordinate ledger")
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
            occupancy, entity, element, _ = atoms[key]
            if (atom["selected_occupancy"] != occupancy or atom["element"].upper() != element
                    or atom["is_water"] != (entity == "water")):
                raise ValueError(f"Primary atom mismatch {key}")
    classes = {name: {k for k, v in atoms.items() if v[1] == name}
               for name in ("polymer", "water", "non-polymer")}
    if set().union(*classes.values()) != atoms.keys():
        raise ValueError("Unexpected entity class")
    earlier = parent["coordinate_records"]["populations"]
    dry = atoms.keys() - classes["water"]
    het = {k for k in dry if atoms[k][3] == "HETATM"}
    if (len(dry - het) != earlier["atom_heavy"]["rows"]
            or len(het) != earlier["het_other_heavy"]["rows"]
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
        "polymer_hetatm_components": dict(sorted(Counter(k[4] for k in het & classes["polymer"]).items())),
        "nonpolymer_components": dict(sorted(Counter(k[4] for k in classes["non-polymer"]).items())),
    }


def raw_table(data, selected):
    """Read the original little-endian float table without Gemmi's MTZ reader."""
    _require_supported_mtz(data)
    context = mtz_crystallographic_context(data)
    offset, headers = _mtz_headers(data)
    fields = [s.split() for s in headers if s.strip()]
    (dimensions,) = [r for r in fields if r[0] == "NCOL"]
    cell = list(map(float, context["cell_a_b_c_alpha_beta_gamma"]))
    ncol, nrows, nbatches = map(int, dimensions[1:])
    columns = [r for r in fields if r[0] == "COLUMN"]
    if (nbatches or nrows <= 0 or len(columns) != ncol or offset != 80 + 4 * ncol * nrows
            or [(c[1], c[2]) for c in columns[:3]] != [(k, "H") for k in "HKL"]):
        raise ValueError("Unexpected MTZ layout")
    labels = [c[1] for c in columns]
    if len(set(labels)) != ncol:
        raise ValueError("Ambiguous column labels")
    indices = [labels.index(c["label"]) for c in selected]
    actual = [{"index_zero_based": i, "label": columns[i][1], "type": columns[i][2],
               "dataset_id": int(columns[i][5])} for i in indices]
    if actual != selected:
        raise ValueError("Selected columns differ from recorded array metadata")
    if ([columns[i][2] for i in indices] != ["F", "Q", "I"]
            or len({columns[i][-1] for i in indices}) != 1):
        raise ValueError("Incompatible observation columns")
    table = np.frombuffer(data, dtype="<f4", offset=80, count=ncol * nrows).reshape(nrows, ncol)
    return table[:, :3], table[:, indices].T, cell


def spacings(hkl, cell):
    a, b, c, alpha, beta, gamma = cell
    if (not np.isfinite(cell).all() or min(a, b, c) <= 0
            or any(not 0 < x < 180 for x in (alpha, beta, gamma))
            or alpha + beta + gamma >= 360 or 2 * max(alpha, beta, gamma) >= alpha + beta + gamma):
        raise ValueError("Invalid cell lengths or angles")
    ca, cb, cg = np.cos(np.radians([alpha, beta, gamma]))
    metric = [[a*a, a*b*cg, a*c*cb], [a*b*cg, b*b, b*c*ca], [a*c*cb, b*c*ca, c*c]]
    if not np.linalg.det(metric) > 0:
        raise ValueError("Invalid unit-cell metric")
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

    selected = parent["selected_columns"]
    hkl, (f, sigma, flag), cell = raw_table(data, selected)
    if (not np.isfinite(hkl).all() or not np.equal(hkl, hkl.astype("<i4")).all()
            or not np.array_equal(np.unique(flag), [0, 1])
            or len(np.unique(hkl, axis=0)) != len(hkl)):
        raise ValueError("Invalid reflection identity or code")
    mask = np.isfinite(f) & np.isfinite(sigma) & (sigma > 0)
    eligible = hkl[mask].astype("<i4")
    if not len(eligible) or [p["raw_code"] for p in parent["reflections"]] != [0, 1]:
        raise ValueError("Empty observations or incomplete code coverage")
    if (f[mask] <= 0).any():
        raise ValueError("Input needs an expanded membership comparison")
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
    if sum(p["rows"] for p in by_code) != len(eligible):
        raise ValueError("Incomplete eligible population")
    distances = spacings(eligible, cell)
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "control.mtz"
        path.write_bytes(data)
        table = gemmi.read_mtz_file(str(path))
        ids = [c["index_zero_based"] for c in selected]
        if (not np.array_equal(table.array[:, :3], hkl)
                or not np.array_equal(table.array[:, ids].T, [f, sigma, flag], equal_nan=True)):
            raise ValueError("Source HKL order or measurement mismatch")
        reference = table.make_d_array()[mask]
    if not np.allclose(distances, reference, atol=0, rtol=1e-6):
        raise ValueError("Unit-cell calculation disagrees with Gemmi")
    minimum = float(distances.min())
    limiting = eligible[np.isclose(distances, minimum, rtol=1e-12, atol=0)].tolist()
    return {"rows": len(eligible), "source_order_sha256": sha256(eligible.tobytes()).hexdigest(),
            "by_code": by_code, "minimum_spacing_angstrom": minimum,
            "cell_a_b_c_alpha_beta_gamma": cell, "selected_columns": selected,
            "limiting_hkl": min(limiting), "limiting_hkl_count": len(limiting),
            "tier_at_minimum": str(resolution_tier(minimum)),
            "below_0_90_at_minimum": minimum < WATER_SUB_0P90_CUTOFF,
            "max_relative_d_error": float(np.max(np.abs(reference / distances - 1)))}


def inputs(case):
    parents = json.loads(ledger.prior.checked(PARENT, PIN))["controls"]
    if len(parents) != 22 or len({p["pdb_id"] for p in parents}) != 22:
        raise ValueError("Unexpected parent set")
    for base, inventory in ledger.inputs(case):
        parent = ledger.prior.unique(parents, base["pdb_id"])[1]
        expected = "enrollment_exact" if base["matches_enrollment"] else base["latest_matching_record"]
        selection = inventory["recorded_array_selection"]
        columns = base["selected_columns"]
        if (parent["enrollment_d_min_angstrom"] != base["enrollment_d_min_angstrom"]
                or parent["mtz_identity"] != expected or parent["mtz_sha256"] != base["observed_mtz_sha256"]
                or parent["model_sha256"] != base["model_sha256"]
                or [c["label"] for c in columns] != [*selection["obs"], selection["free_flag"]]):
            raise ValueError("Control ledger and source metadata disagree")
        yield parent | {"selected_columns": columns}, {r["role"]: r for r in inventory["files"]}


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


def compare(actual, expected, path=()):
    """Require exact agreement except for two recomputed floating quantities."""
    if type(actual) is not type(expected):
        raise ValueError(f"Type mismatch at {path}")
    if isinstance(actual, dict):
        if actual.keys() != expected.keys():
            raise ValueError(f"Keys differ at {path}")
        for key in actual:
            compare(actual[key], expected[key], (*path, key))
    elif isinstance(actual, list):
        for i, (a, b) in enumerate(zip(actual, expected, strict=True)):
            compare(a, b, (*path, i))
    elif path[-2:] == ("reflections", "minimum_spacing_angstrom"):
        if not math.isclose(actual, expected, rel_tol=1e-12):
            raise ValueError(f"Spacing differs at {path}")
    elif path[-2:] == ("reflections", "max_relative_d_error"):
        if not 0 <= actual <= 1e-6 or not math.isclose(actual, expected, rel_tol=0, abs_tol=1e-12):
            raise ValueError(f"Spacing error differs at {path}")
    elif actual != expected:
        raise ValueError(f"Value mismatch at {path}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--case")
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--output", type=Path)
    parser.add_argument("--compare", type=Path, help="Compare a new output file against this record")
    action.add_argument("--plan", action="store_true")
    args = parser.parse_args()
    if args.compare and not args.output:
        parser.error("--compare requires --output")
    if args.output and args.output.exists():
        raise FileExistsError(args.output)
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
    if args.compare:
        compare(json.loads(args.output.read_bytes()), json.loads(args.compare.read_bytes()))
        print("Verified replay against", args.compare)


if __name__ == "__main__":
    main()
