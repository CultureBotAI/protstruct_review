"""Audit retained development inputs for #1047 DQ01 and #1048 DQ05, 2026-12-19.

Read only pinned inventory, enrollment and migration records plus external cache
bytes. Write fresh JSON describing file identity and unassigned raw HKL groups.
No fitting, free-value inference, model selection or native refinement.
"""

from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import tempfile

if __package__:
    from .development_input_inventory_2026_12_08 import observe_file
else:
    from development_input_inventory_2026_12_08 import observe_file

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "ref/research/data"
OUT = DATA / "development_control_readouts_2026-12-19"
PINS = {
    "inventory": (OUT / "inventory.json", "873ef20548d41396e7ccfb53c7c1419adba73baf4f41e5922f37ea4b9bfecad6"),
    "enrollment": (DATA / "negative_control_round2_enrolled.json",
                   "02fc974da9d1f8a2d8fb3c496c13196c200b31d182f1b7323cb25dcc59cbe7da"),
    "migration": (DATA / "negative_control_round6_hygiene.json",
                  "603ac6d7891c8013942a1bbf368a6960a85bc94edfddcfee5e373584e1d4264f"),
    "remediation": (DATA / "negative_control_round7_attribution.json",
                    "a20011dad62934728ee034b249ea9783ce7cb425c6cebe96291f41b2a6d18b64"),
    "patch": (DATA / "negative_control_round8_closeout.json",
              "dbb2e8b9455d91cf441af3ad99f7310cd952cef6fcf6c3e80507fb1f95578fc4"),
}


def checked(path, digest):
    info, data = observe_file(path, digest)
    if info["status"] != "byte_match":
        raise ValueError(f"Unverified input {path.name}")
    return data


def sources():
    return {key: json.loads(checked(path, digest)) for key, (path, digest) in PINS.items()}


def unique(rows, case, optional=False):
    matches = [(i, row) for i, row in enumerate(rows) if row["pdb_id"] == case]
    if not matches and optional:
        return None, None
    if len(matches) != 1:
        raise ValueError(f"Ambiguous or missing record for {case}")
    return matches[0]


def identify(row, source):
    case = row["pdb_id"]
    ei, entry = unique(source["enrollment"]["entries"], case)
    mi, migration = unique(source["migration"]["migration"], case)
    pi, event = unique(source["patch"]["i2_authorized_writes"]["events"], case, optional=True)
    by_role = {f["role"]: f for f in row["files"]}
    if (len(by_role) != 4 or len(row["files"]) != 4
            or {k: f["expected_sha256"] for k, f in by_role.items()} != entry["input_hashes"]
            or row["recorded_array_selection"] != entry["array_selection"]
            or row["source_pointer"] != f"/entries/{ei}"):
        raise ValueError("Enrollment binding differs")
    for role, item in by_role.items():
        if role != "mtz" and item["observed_sha256"] != item["expected_sha256"]:
            raise ValueError("Unexpected non-MTZ identity")
    observed = by_role["mtz"]["observed_sha256"]
    stripped = migration["input_hashes"]["mtz"]
    if migration["status"] != "migrated" or migration["obs_identity_preserved"] is not True:
        raise ValueError("Unverified migration")
    pointer = None
    if case == "8R5K":
        correction = source["remediation"]["h4_8r5k_authorized_write"]
        _, staged = unique(source["remediation"]["h4_remediation"], case)
        if (event is not None or correction["pre_write_store_hash"] != stripped
                or correction["post_write_store_hash"] != observed
                or staged["staged_sha256"] != observed or staged["fingerprints_match"] is not True):
            raise ValueError("Inconsistent Round 7 write")
        latest = "round7_post_write"
        pointer = "/h4_8r5k_authorized_write"
    elif event is not None:
        pointer = f"/i2_authorized_writes/events/{pi}"
        if (event["pre_write_hash"] != stripped or event["status"] != "patched"
                or event["fingerprints_identical"] is not True or event["input_hashes"]["mtz"] != observed):
            raise ValueError("Inconsistent Round 8 write")
        latest = "round8_post_write"
    elif observed == stripped:
        latest = "round6_post_migration"
    else:
        raise ValueError("Unattributed cache MTZ")
    return {
        "pdb_id": case, "enrollment_pointer": row["source_pointer"],
        "enrollment_d_min_angstrom": entry["d_min"], "model_sha256": by_role["model"]["observed_sha256"],
        "enrollment_mtz_sha256": entry["input_hashes"]["mtz"], "observed_mtz_sha256": observed,
        "matches_enrollment": observed == entry["input_hashes"]["mtz"],
        "latest_matching_record": latest, "migration_pointer": f"/migration/{mi}",
        "patch_pointer": pointer,
        "pre_migration_link_proven": False, "shared_restraint_binding": None, "free_value": None,
        "work_free_sleep_partition": None, "evaluator_results": [], "execution_ready": False,
    }


def populations(table, selection):
    """Count raw input rows and fingerprint each sorted signed HKL multiset."""
    import numpy as np

    cols = list(table.columns)
    if [(c.label, c.type) for c in cols[:3]] != [("H", "H"), ("K", "H"), ("L", "H")]:
        raise ValueError("Unexpected Miller-index columns")
    chosen = []
    labels = [*selection["obs"], selection["free_flag"]]
    for label, kind in zip(labels, "FQI", strict=True):
        hits = [i for i, c in enumerate(cols) if c.label == label]
        if len(hits) != 1 or cols[hits[0]].type != kind:
            raise ValueError(f"Missing, ambiguous or mistyped column {label}")
        chosen.append(hits[0])
    hkl = table.array[:, :3]
    if not len(hkl) or not np.isfinite(hkl).all() or not np.array_equal(hkl, hkl.astype("<i4")):
        raise ValueError("Invalid raw HKLs")
    f, sig, flags = table.array[:, chosen].T
    finite = np.isfinite(flags)
    codes = flags[finite]
    if np.isinf(flags).any() or not np.array_equal(codes, codes.astype("<i4")):
        raise ValueError("Invalid raw flag code")
    groups = []
    for code in [*map(int, np.unique(codes)), None]:
        mask = ~finite if code is None else flags == code
        if not mask.any():
            continue
        rows = hkl[mask].astype("<i4")
        rows = rows[np.lexsort(rows.T[::-1])]
        groups.append({
            "raw_code": code, "rows": len(rows),
            "hkl_multiset_sha256": hashlib.sha256(rows.tobytes()).hexdigest(),
            "finite_f_and_sigma": int((mask & np.isfinite(f) & np.isfinite(sig)).sum()),
            "zero_f": int((mask & (f == 0)).sum()),
        })
    return {
        "selected_columns": [{"index_zero_based": i, "label": cols[i].label,
                              "type": cols[i].type, "dataset_id": cols[i].dataset_id} for i in chosen],
        "raw_rows": len(hkl), "unique_hkls": len(np.unique(hkl, axis=0)), "raw_groups": groups,
    }


def build(cache, case=None):
    import gemmi

    src = sources()
    controls = src["inventory"]["controls"]
    if case is not None:
        controls = [unique(controls, case)[1]]
    output = []
    for row in controls:
        record = identify(row, src)
        for item in row["files"]:
            path = cache / Path(item["path"]).name
            data = checked(path, item["observed_sha256"])
            if item["role"] == "mtz":
                # Gemmi opens a path. Give it exactly the bytes just checked.
                with tempfile.TemporaryDirectory() as tmp:
                    snapshot = Path(tmp) / "snapshot.mtz"
                    snapshot.write_bytes(data)
                    table = gemmi.read_mtz_file(str(snapshot))
                record.update(populations(table, row["recorded_array_selection"]))
        output.append(record)
    return {
        "scope": "Raw development input groups only. No qualification or partition assignment.",
        "gemmi_version": gemmi.__version__,
        "sources": {key: {"path": path.relative_to(ROOT).as_posix(), "sha256": digest}
                    for key, (path, digest) in PINS.items()},
        "readiness": src["inventory"]["readiness"],
        "counts": dict(Counter("enrollment_exact" if record["matches_enrollment"]
                               else record["latest_matching_record"] for record in output)),
        "controls": output,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache-root", required=True, type=Path)
    parser.add_argument("--case")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    report = build(args.cache_root.absolute(), args.case)
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, allow_nan=False, indent=2)
        stream.write("\n")
    print(json.dumps(report["counts"]))
