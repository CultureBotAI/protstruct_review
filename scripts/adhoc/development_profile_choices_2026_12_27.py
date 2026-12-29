"""Print proposed U04 parameter assignments for retained development inputs. No native execution."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from adhoc import control_crosscheck_2026_12_22 as census  # noqa: E402
from adhoc import development_evidence_2026_12_26 as evidence  # noqa: E402
import phenix_stage2_profiles as stage2  # noqa: E402

profiles = evidence.profiles
PROFILE_STATUS = "unselected_alternatives_for_scientific_review"
HD = "element H or element D"
# Proposed portable packet paths, relative to a copy of the pinned dictionary tree.
CIFS = {
    "9TEU": [],
    "6QX0": [("mon_lib/c/CL.cif", "c7418223024ca0628ed7325ee3d11310a3b984aa9fe83055cace6802861a6c96")],
    "1SAR": [("geostd/s/data_SO4.cif", "6e0fc42391fefeb6a15d201c13635f9876318d4939f83d5610ce583dc1423c2b")],
    "6LE5": [("geostd/m/data_MSE.cif", "8c9eece51d5a60be21264c3b60f93c31c4eb20e61178b58d8ee829fa3161fe5e")],
}


def assignments(phil):
    return [line for line in (phil or "").splitlines() if line and not line.startswith("#")]


def factorial(case):
    name = f"{case}-{profiles.variants(case)[0]}.json"
    pin = evidence.PROFILE_PINS[name]
    row = json.loads(profiles.checked(profiles.DATA / "native_profiles_2026-12-23" / name, pin))
    model = row["artifacts"][row["command_arguments"][0]]["sha256"]
    common = [s for s in row["initial_eff"][stage2.REFINE_STRATEGY_PHIL_PATH]
              if s not in {"individual_adp", "group_adp", "tls"}]
    iso = {"refine_strategy": [*common, "individual_adp"], "adp_isotropic_selection": "all"}
    if case in ("9TEU", "6QX0"):
        selection = "water or element Cl or " + HD
        a, b = iso, dict(iso, adp_isotropic_selection=selection, adp_anisotropic_selection=f"not ({selection})")
    else:
        groups = [s + " and not (water or " + HD + ")" for s in row["initial_eff"][stage2.TLS_SELECTION_PHIL_PATH]]
        tls = dict(iso, refine_strategy=[*common, "individual_adp", "tls"], tls_group_selections=groups)
        if case == "1SAR":
            a, b = iso, tls
        else:
            a, b = tls, {"refine_strategy": [*common, "group_adp", "tls"], "tls_group_selections": groups,
                         "adp_group_selection": "not (" + HD + ")"}
    cells = stage2.factorial_cells(row["d_min_angstrom"])
    levels = {f"{row['tier']}_adp_tls_level_a_unresolved": a, f"{row['tier']}_adp_tls_level_b_unresolved": b}
    bindings = []
    for cell in cells:
        level = cell["factors"]["adp_tls_mode"]
        bindings.append({"adp_tls_level_binding": dict(levels[level], level_id=level),
                         "common_non_adp_strategy": common, "shared_ligand_cifs": CIFS[case],
                         "hd_free_start_model_sha256": model, "hd_audit_receipt": {
                             "subject_model_sha256": model, "receipt_sha256": pin,
                             "hd_atom_count": row["selections"][HD]["atoms"]}})
    rendered = stage2.validate_factorial_bindings_batch(cells, bindings)
    proposals = {}
    for cell_id, bundle in rendered.items():
        # 2.0-5936 runtime.py consumes this DataManager field. The Stage 2
        # compiler's legacy path is preserved in its own prospective contract.
        refine = [line.replace(stage2.REFINE_MONOMER_CIF_PHIL_PATH + " = ", "data_manager.restraint_files = ", 1)
                  if line.startswith(stage2.REFINE_MONOMER_CIF_PHIL_PATH + " = ") else line
                  for line in assignments(bundle.refine_eff)]
        proposals[cell_id] = {"refine": refine, "ready_set": assignments(bundle.ready_set_eff)}
    return {"case": case, "status": PROFILE_STATUS, "model_sha256": model,
            "mtz_sha256": row["artifacts"]["data.mtz"]["sha256"],
            "profile_sha256": pin, "shared_cif_candidates": CIFS[case], "proposed_factorial": proposals}


def water_pair():
    """Derive a water routing declaration from the two pinned heavy-atom censuses of 7TVL."""
    pin = profiles.PINS["9TEU"]  # December 22 cross-check of all 22 T1 controls
    records = json.loads(profiles.checked(profiles.DATA / "control_crosscheck_2026-12-22.json", pin))
    ledger = json.loads(profiles.checked(census.PARENT, census.PIN))
    row, = [r for r in records["controls"] if r["pdb_id"] == "7TVL"]
    counts, = [r for r in ledger["controls"] if r["pdb_id"] == "7TVL"]
    for key in ("model", "mtz"):
        evidence.check_equal(counts[key + "_sha256"], row["input_sha256"][key], "7TVL " + key)
    evidence.check_equal(counts["coordinate_records"]["populations"]["h_d"]["rows"], 0, "7TVL H/D")
    evidence.check_equal(row["atoms"]["nonpolymer_components"], {"GOL": 24, "SO4": 5}, "7TVL nonpolymer")
    entities = {k: v["all"] for k, v in row["atoms"]["entities"].items()}
    waters = entities["water"]["rows"]
    spec = stage2.fixed_profile(row["enrollment_d_min_angstrom"], "Arm 3b-refine-only")
    proposals = {}
    for mode in ("isotropic", "anisotropic"):
        iso = ("water or " if mode == "isotropic" else "") + "resname GOL or resname SO4 or " + HD
        aniso = f"not ({iso})"
        audit = {"refinement_input_model_sha256": counts["model_sha256"], "adp_isotropic_selection": iso,
                 "adp_anisotropic_selection": aniso, "total": waters, "both": 0, "neither": 0,
                 "isotropic": waters if mode == "isotropic" else 0, "anisotropic": waters if mode == "anisotropic" else 0}
        source = {"derived_routing": audit, "entity_memberships": entities, "crosscheck_sha256": pin,
                  "ledger_sha256": census.PIN}
        digest = sha256(json.dumps(source, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        binding = {"adp_isotropic_selection": iso, "adp_anisotropic_selection": aniso, "sub_0p90_water_adp_mode": mode,
                   "sub_0p90_water_selection_audit": dict(audit, audit_receipt_sha256=digest)}
        bundle = stage2.render_eff(spec, binding)
        refine = [*assignments(bundle.refine_eff), f"refinement.ordered_solvent.new_solvent = {mode}"]
        proposals[mode] = {"refine": refine, "ready_set": assignments(bundle.ready_set_eff),
                           "routing_source": source, "routing_source_sha256": digest}
    return {"case": "7TVL", "status": PROFILE_STATUS, "arm_id": spec["arm_id"], "input_sha256": row["input_sha256"],
            "proposed_fixed": proposals}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", required=True, choices=[*profiles.CASES, "7TVL"])
    args = parser.parse_args()
    result = water_pair() if args.case == "7TVL" else factorial(args.case)
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
