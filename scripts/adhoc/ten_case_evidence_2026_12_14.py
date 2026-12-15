"""Read archival Round 4/5 rows and final PDBs for the ten-case slide deck (2026-12-14).

load_case returns historical measurements and their source locations. It does
not run an evaluator. The archive hashes are from the published SOURCE_COMMIT.
"""

import hashlib
import json
import math
from pathlib import Path
import re


SOURCE_COMMIT = "1ff75b652301fb95b4640d76510737ac4c3a0eef"
ROUND4 = "ref/research/data/negative_control_round4_recover.json"
ROUND5 = "ref/research/data/negative_control_round5_recover.json"
ARCHIVE_SHA256 = {
    ROUND4: "dee4b3994c81ec2e5aecfe86569c36b720f8fd0a9c04581dc96585edb275afdf",
    ROUND5: "f97b36c3daf6bf5f4a62b97995a7e0089a056b9982b593a274fde431d9d484dd",
}


def _archive_row(root: Path, path: str, pdb_id: str, subject: str | None = None):
    raw = (root / path).read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != ARCHIVE_SHA256[path]:
        raise ValueError(f"Archive SHA-256 differs from {SOURCE_COMMIT}: {path}")
    rows = json.loads(raw)["rows"]
    matches = [(i, row) for i, row in enumerate(rows) if row["pdb_id"] == pdb_id
               and (subject is None or row["subject"] == subject)]
    if len(matches) != 1:
        raise ValueError(f"{path}: expected one {pdb_id} row for {subject or 'Round 4'}, found {len(matches)}")
    index, row = matches[0]
    if row["status"] != "completed":
        raise ValueError(f"{pdb_id} {path}: archived row status is {row['status']}")
    return row, {"path": path, "locator": f"/rows/{index}", "sha256": digest}


def _number(value, field: str) -> float:
    if type(value) not in (int, float) or not math.isfinite(value):
        raise ValueError(f"Expected a finite number for {field}: {value!r}")
    return value


def _endpoint(row: dict, key: str, state: str) -> tuple[float, int]:
    endpoint = row[key]
    if endpoint["state"] != state or endpoint["status"] != "judged":
        raise ValueError(f"{row['pdb_id']}: expected a judged {state} endpoint")
    count = endpoint["n_unmasked_pairs"]
    if type(count) is not int or count <= 0:
        raise ValueError(f"{row['pdb_id']} {state}: invalid unmasked pair count {count!r}")
    rmsd = _number(endpoint["numbers"]["shift_unmasked"], "unmasked Cα RMSD")
    if rmsd < 0:
        raise ValueError(f"{row['pdb_id']} {state}: negative Cα RMSD")
    return rmsd, count


def load_case(root: Path, pdb_id: str) -> dict:
    """Return two RMSDs against the deposit and each final-minus-deposit R-free delta."""
    pdb_id = pdb_id.upper()
    if not re.fullmatch(r"[0-9][A-Z0-9]{3}", pdb_id):
        raise ValueError(f"Invalid archived PDB identifier: {pdb_id!r}")
    round4, start_source = _archive_row(root, ROUND4, pdb_id)
    round5, end_source = _archive_row(root, ROUND5, pdb_id, "agent")
    d_min = _number(round4["d_min"], "resolution")
    if d_min <= 0 or d_min != _number(round5["d_min"], "resolution"):
        raise ValueError(f"{pdb_id}: inconsistent archived resolutions")
    start_rmsd, n_start = _endpoint(round4, "perturbed", "perturbed")
    end_rmsd, n_end = _endpoint(round5, "recovered", "agent")
    final = round5["recovered"]
    numbers = final["numbers"]
    refmac = numbers["d_refmac"]
    if final["two_path_only"] is not (refmac is None):
        raise ValueError(f"{pdb_id}: REFMAC availability contradicts the recorded scoring paths")
    score_deltas = {
        "PHENIX": _number(numbers["d_phenix"], "PHENIX ΔR-free"),
        "Gemmi": _number(numbers["d_gemmi"], "Gemmi ΔR-free"),
        "REFMAC": None if refmac is None else _number(refmac, "REFMAC ΔR-free"),
    }
    final_path = f"data/agents/round5/{pdb_id}/final.pdb"
    final_sha256 = hashlib.sha256((root / final_path).read_bytes()).hexdigest()
    if final_sha256 != round5["artifact_hashes"]["final"]:
        raise ValueError(f"{pdb_id}: final PDB SHA-256 differs from the Round 5 agent record")
    return {
        "pdb_id": pdb_id,
        "d_min": d_min,
        "start_rmsd": start_rmsd,
        "end_rmsd": end_rmsd,
        "n_start": n_start,
        "n_end": n_end,
        "score_deltas": score_deltas,
        "final_sha256": final_sha256,
        "sources": [start_source, end_source,
                    {"path": final_path, "locator": "whole PDB file", "sha256": final_sha256}],
    }
