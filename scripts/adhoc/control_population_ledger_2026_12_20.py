"""Build the input population ledger for #1047 and #1048, 2026-12-20.

Read the pinned December 19 readouts and matching cache snapshots. Write
only input facts, leaving evaluator roles and scientific selections unset.
"""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import tempfile

import numpy as np

if __package__:
    from . import development_control_readouts_2026_12_19 as prior
else:
    import development_control_readouts_2026_12_19 as prior

SOURCE = prior.OUT / "readouts.json"
PIN = "d9a0c2924c4e01d754a478e2bed0dd9d58ff108371f4d8e44e9295bf546abd15"
WATER = {"HOH", "DOD", "WAT"}


def hkl_group(hkl, chosen):
    rows = hkl[chosen].astype("<i4")
    ordered = rows[np.lexsort(rows.T[::-1])]
    return {"rows": len(rows), "sha256": sha256(ordered.tobytes()).hexdigest()}


def groups(hkl, f, sigma, flag):
    if not np.isin(flag, [0, 1]).all() or set(np.unique(flag)) != {0, 1}:
        raise ValueError("Unexpected raw flag domain")
    finite = np.isfinite(f) & np.isfinite(sigma)
    positive_sigma = finite & (sigma > 0)
    categories = {
        "nonfinite_pair": ~finite,
        "finite_nonpositive_sigma": finite & (sigma <= 0),
        "negative_f": positive_sigma & (f < 0),
        "zero_f": positive_sigma & (f == 0),
        "positive_f": positive_sigma & (f > 0),
    }
    return [{"raw_code": code,
             "buckets": {key: hkl_group(hkl, (flag == code) & mask)
                         for key, mask in categories.items()}}
            for code in (0, 1)]


def atoms(data):
    """Count PDB records without selecting a conformer or inferring chemistry."""
    rows = {}
    tensors = set()
    for line in data.splitlines():
        if line[:6] not in (b"ATOM  ", b"HETATM", b"ANISOU"):
            continue
        key = line[6:27]
        if line[:6] == b"ANISOU":
            if key in tensors:
                raise ValueError("Duplicate ANISOU identity")
            tensors.add(key)
            continue
        element = line[76:78].strip().upper()
        if not element or key in rows:
            raise ValueError("Missing element or ambiguous PDB record")
        rows[key] = (line[:6], line[17:20].strip().decode("ascii"), element,
                     line[16:17] != b" ")
    if not rows or tensors.difference(rows):
        raise ValueError("Empty model or unpaired ANISOU")
    populations = {k: [] for k in ("atom_heavy", "water_heavy", "het_other_heavy", "h_d")}
    other = Counter()
    for key, (kind, residue, element, alt) in rows.items():
        if element in {b"H", b"D"}:
            category = "h_d"
        elif residue in WATER:
            category = "water_heavy"
        elif kind == b"ATOM  ":
            category = "atom_heavy"
        else:
            category = "het_other_heavy"
            other[residue] += 1
        populations[category].append(key)
    census = {}
    for name, keys in populations.items():
        census[name] = {
            "rows": len(keys), "anisou": sum(k in tensors for k in keys),
            "altloc": sum(rows[k][-1] for k in keys),
            "key_sha256": sha256(b"".join(sorted(keys))).hexdigest(),
        }
    return {"records": len(rows), "populations": census, "other_heavy_by_resname": dict(sorted(other.items()))}


def recheck(base, inventory, snapshots):
    import gemmi

    if (sha256(snapshots["model"]).hexdigest() != base["model_sha256"]
            or sha256(snapshots["mtz"]).hexdigest() != base["observed_mtz_sha256"]):
        raise ValueError("Control input substitution")
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "input.mtz"
        path.write_bytes(snapshots["mtz"])
        table = gemmi.read_mtz_file(str(path))
    raw = prior.populations(table, inventory["recorded_array_selection"])
    if (any(raw[key] != base[key] for key in raw) or raw["unique_hkls"] != raw["raw_rows"]):
        raise ValueError("Raw population changed")
    f, sigma, flag = table.array[:, [c["index_zero_based"] for c in raw["selected_columns"]]].T
    return {
        "pdb_id": base["pdb_id"], "model_sha256": base["model_sha256"],
        "mtz_sha256": base["observed_mtz_sha256"],
        "mtz_identity": "enrollment_exact" if base["matches_enrollment"] else base["latest_matching_record"],
        "enrollment_d_min_angstrom": base["enrollment_d_min_angstrom"],
        "water_policy_review": "below_0.90" if base["enrollment_d_min_angstrom"] < 0.90 else "at_or_above_0.90",
        "coordinate_records": atoms(snapshots["model"]),
        "reflections": groups(table.array[:, :3], f, sigma, flag),
        "free_value": None, "assigned_partition": None, "restraint_binding": None,
        "profile_selection": None, "execution_ready": False,
    }


def summarize(records):
    totals = Counter()
    for row in records:
        totals[row["mtz_identity"]] += 1
        totals[row["water_policy_review"]] += 1
        for group in row["reflections"]:
            totals.update({key: value["rows"] for key, value in group["buckets"].items()})
        census = row["coordinate_records"]["populations"]
        for category, counts in census.items():
            totals[category] += counts["rows"]
            totals[category + "_anisou"] += counts["anisou"]
        totals["models_with_altloc"] += int(any(r["altloc"] for r in census.values()))
    return dict(sorted(totals.items()))


def inputs(case=None):
    source = json.loads(prior.checked(SOURCE, PIN))
    refs = prior.sources()
    controls = source["controls"]
    if len(controls) != 22 or len({c["pdb_id"] for c in controls}) != 22:
        raise ValueError("Unexpected development set")
    if case:
        controls = [prior.unique(controls, case)[1]]
    for base in controls:
        row = prior.unique(refs["inventory"]["controls"], base["pdb_id"])[1]
        if any(base[key] != value for key, value in prior.identify(row, refs).items()):
            raise ValueError("Inconsistent development record")
        yield base, row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--case")
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--output", type=Path)
    action.add_argument("--plan", action="store_true")
    args = parser.parse_args()
    records = []
    for base, row in inputs(args.case):
        files = [(i, args.cache / Path(i["path"]).name) for i in row["files"]]
        if args.plan:
            print(base["pdb_id"], [path.stat().st_size for _, path in files])
            continue
        snapshots = {i["role"]: prior.checked(path, i["observed_sha256"]) for i, path in files}
        records.append(recheck(base, row, snapshots))
    if args.plan:
        return
    import gemmi

    result = {"source_sha256": PIN, "gemmi_version": gemmi.__version__,
              "totals": summarize(records), "controls": records}
    with args.output.open("x") as stream:
        json.dump(result, stream, indent=2, allow_nan=False)
        stream.write("\n")
    print(result["totals"])


if __name__ == "__main__":
    main()
