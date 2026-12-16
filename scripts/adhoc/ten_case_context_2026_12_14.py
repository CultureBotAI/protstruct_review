"""Build the four existing cases' slides and comparison rows for the ten-case deck.

Inputs are retained evaluator records and the published 1SAR panel. Outputs are
slide dictionaries for the offline deck builder. Prepared 2026-12-14.
"""

import hashlib
import json
from pathlib import Path


# Source pins come from published commit 1ff75b652301fb95b4640d76510737ac4c3a0eef.
QUALIFICATION = "ref/research/data/retained_case_evaluator_qualification_2026-12-12.json"
QUALIFICATION_SHA256 = "4490ef88afcf08d37e60c51f02a78e27f00586be85059f166f02f7f9e50393dd"
ARCHIVE = "data/coscientists/openscientist/cdba2c07-daff-4f60-ae96-12452b3a5fbb_artifacts.zip"
ARCHIVE_SHA256 = "9fc5352284b7ffa7763c633a3eb4d3d0db96b8c25a1be9bcea361722d2c53054"
PANEL = "data/coscientists/openscientist/slides_2026-12-12_rehearsal/rendered/figures/fig07.png"
PANEL_SHA256 = "628ea31c61eacdb24ce815fa64dedabc6a834950f986cee35d309d0242411036"


def _pinned_bytes(root: Path, path: str, digest: str) -> bytes:
    raw = (root / path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError(f"Published source SHA-256 mismatch: {path}")
    return raw


def _records(root: Path):
    rows = json.loads(_pinned_bytes(root, QUALIFICATION, QUALIFICATION_SHA256))["rows"]
    return {
        row["row_id"]: (row, {"path": QUALIFICATION, "locator": f"/rows/{index}", "sha256": QUALIFICATION_SHA256})
        for index, row in enumerate(rows)
    }


def _row(label: str, value: str) -> dict:
    return {"label": label, "value": value}


def _geometry(record, source) -> dict:
    data = record["readouts"]
    raw, aligned = data["raw_ca_rmsd"], data["aligned_ca_rmsd"]
    counts = raw["denominator"]
    water = data["water_inventory"]
    return {
        "id": "1SAR-coordinates",
        "title": "How far did the 1SAR backbone move?",
        "subtitle": "Ribonuclease Sa, from the actual starting model to the packaged Round 4 model.",
        "rows": [
            _row("Matched Cα atoms", f"{counts['atom_count']} across chains A and B"),
            _row("Raw Cα RMSD", f"{raw['value']:.4f} Å"),
            _row("After aligning both chains together", f"{aligned['value']:.4f} Å"),
            _row("Water atom records", f"{water['START']['value']} at the start, {water['R4']['value']} in Round 4"),
        ],
        "takeaway": "Aligning the backbones changes the RMSD only slightly.",
        "notes": (
            f"The comparison uses {record['baseline_artifact']['member']} and {record['endpoint_artifact']['member']} "
            f"from the original archive. Chains A and B contribute {counts['by_chain']['A']} and "
            f"{counts['by_chain']['B']} matched Cα atoms, respectively. The first RMSD uses the coordinates "
            "as written. The second applies one global Kabsch alignment. Water counts are "
            "an inventory. Establishing support for each modeled water would require local density evidence."
        ),
        "sources": [source],
    }


def _trajectory(record, source, geometry_source) -> dict:
    stages = record["stages"]
    values = [f"{stage} {stages[stage]['readouts']['r_free']['value']:.4f}" for stage in ("START", "R4", "R5", "R6")]
    return {
        "id": "1SAR-historical-fit",
        "title": "Most of the reported R-free decrease had occurred by Round 4",
        "subtitle": "Historical PHENIX measurements on selected stages of the 1SAR run.",
        "rows": [],
        "image": PANEL,
        "takeaway": "The log and final report describe Round 7. The archive lacks its coordinates.",
        "notes": (
            "The archived phenix.model_vs_data R-free fractions are " + ", ".join(values) + ". "
            "The packaged final model is R4. R5 and R6 are subsequent saved stages. The reports do not "
            "identify every reflection used at each stage or establish equivalent scaling. An independent "
            "trajectory would require rescoring the coordinates with the same data and free-reflection set. "
            "The log and final report describe a Round 7 model whose coordinates are missing from the archive. "
            "The lower band reproduces the measured START-to-R4 coordinate comparison."
        ),
        "sources": [
            source, geometry_source,
            {"path": ARCHIVE, "locator": "claude_iterations.log line 510 and final_report.md lines 82 and 134–137",
             "sha256": ARCHIVE_SHA256},
            {"path": PANEL, "locator": "entire published panel", "sha256": PANEL_SHA256},
        ],
    }


def _retention(record, source) -> dict:
    audit = record["readout"]["audit"]
    input_counts, output_counts = audit["input"], audit["output"]
    lost = len(audit["invalidated_input_hkls"])
    return {
        "id": "1SAR-pilot",
        "title": "Which reflections survived the 1SAR reporting pilot?",
        "subtitle": "A separate one-cycle PHENIX job used the archived starting model.",
        "rows": [
            _row("Eligible input and output reflections",
                 f"{input_counts['eligible_rows']:,} → {output_counts['eligible_rows']:,}"),
            _row("Work reflections", f"{input_counts['work_rows']:,} → {output_counts['work_rows']:,}"),
            _row("Free reflections", f"{input_counts['free_rows']:,} → {output_counts['free_rows']:,}"),
        ],
        "takeaway": f"{lost} work reflections became ineligible even though the free-reflection count stayed constant.",
        "notes": (
            "This is the December reporting pilot, separate from the historical refinement stages. Eligibility "
            "requires a finite amplitude, a positive finite uncertainty and a valid integer free flag. "
            f"The audit compared {', '.join(audit['input_labels'])}. It also found {audit['added_all_nan_rows']} "
            "added rows with missing values in those three columns. A paired fit assessment would need to account "
            "for the change in the original reflection population."
        ),
        "sources": [source],
    }


def _control(record, source) -> dict:
    pdb_id = record["case_id"]
    success = record["historical_recovery_success"]
    before, after = record["states"]["perturbed"], record["states"]["recovered"]
    start, end = before["raw_unmasked_ca_rmsd"], after["raw_unmasked_ca_rmsd"]
    fit = after["fit"]
    counts = [state["denominator"]["atom_count"] for state in (start, end)]
    values = " / ".join(f"{fit[tool]['value']:+.4f}" for tool in ("phenix", "gemmi", "refmac"))
    thresholds = record["historical_applied_fit_thresholds"]
    outcome = "The original recovery rule was met despite a residual fit offset." if success else (
        "The recovered model’s R-free exceeded the deposit’s by more than each method’s degradation threshold."
    )
    return {
        "id": f"{pdb_id}-control",
        "title": f"{pdb_id} met the historical recovery rule" if success else f"{pdb_id} still fit the data worse than the deposit",
        "subtitle": "Round 4 control. Each model is compared with the deposited structure.",
        "rows": [
            _row("Raw unmasked Cα RMSD", f"{start['value']:.4f} Å perturbed → {end['value']:.4f} Å recovered"),
            _row("Matched unmasked Cα pairs", f"{counts[0]} perturbed, {counts[1]} recovered"),
            _row("Recovered ΔR-free", values),
            _row("Scoring methods, in order", "PHENIX / Gemmi / REFMAC ISOT"),
        ],
        "takeaway": outcome,
        "notes": (
            "This Round 4 protocol control follows an intentional perturbation and recovery. The RMSDs use "
            "unmasked shared Cα positions without superposition. Each R-free difference is recovered minus "
            "deposited, in fractions. The scores use PHENIX model_vs_data, Gemmi with bin rescaling and "
            "REFMAC with isotropic displacement parameters. The historical rule required all three differences "
            f"to exceed their respective thresholds of {thresholds['d_phenix']:.4f}, {thresholds['d_gemmi']:.4f} "
            f"and {thresholds['d_refmac']:.4f} to call the fit degraded. The recorded endpoint verdict was "
            f"{after['historical_classification']['verdict']}. Its data diagnostic remained flagged. The summary "
            "does not retain per-evaluator free-reflection counts or membership."
        ),
        "sources": [source],
    }


def _conventions(record, source) -> dict:
    channels = record["channels"]
    rows = []
    for key, label in (("phenix", "PHENIX"), ("gemmi", "Gemmi"), ("refmac_isot", "REFMAC ISOT"),
                       ("refmac_anis", "REFMAC ANIS")):
        channel = channels[key]
        rows.append(_row(label, f"{channel['pre']['value']:.4f} → {channel['post']['value']:.4f}   "
                                f"(Δ {channel['delta']['value']:+.4f})"))
    return {
        "id": "2VXN-conventions",
        "title": "For 2VXN, the REFMAC convention changes the sign of ΔR-free",
        "subtitle": "R-free for the deposited structure and the Round 9 null-refined model.",
        "rows": rows,
        "takeaway": "REFMAC gives a decrease with isotropic displacement parameters and an increase with anisotropic ones.",
        "notes": (
            "Each row compares the deposited and null-refined model within one scoring convention. The two "
            "REFMAC rows use its zero-cycle scoring mode. PHENIX uses model_vs_data. Gemmi applies bin "
            "rescaling. The summaries lack complete free-reflection membership and equivalent scaling across "
            "methods. This case illustrates estimator sensitivity. The historical record supplies no "
            "independent overall refinement verdict for this structure."
        ),
        "sources": [source],
    }


def read_context(root: Path) -> list[dict]:
    """Return slide dictionaries with source references for the four existing examples.

    >>> pages = read_context(Path(__file__).resolve().parents[2])
    >>> [page["id"] for page in pages]
    ['1SAR-coordinates', '1SAR-historical-fit', '1SAR-pilot', '7R2H-control', '6Q01-control', '2VXN-conventions']
    >>> pages[1]["image"] == pages[1]["sources"][-1]["path"]
    True
    """
    records = _records(root)
    _pinned_bytes(root, ARCHIVE, ARCHIVE_SHA256)
    _pinned_bytes(root, PANEL, PANEL_SHA256)
    geometry = records["1SAR-START-R4-coordinates-inventory"]
    return [
        _geometry(*geometry),
        _trajectory(*records["1SAR-historical-fit-trajectory"], geometry[1]),
        _retention(*records["1SAR-pilot-T03-retention"]),
        _control(*records["7R2H-Round4-recovery"]),
        _control(*records["6Q01-Round4-recovery"]),
        _conventions(*records["2VXN-Round9-conventions"]),
    ]


def context_comparison_rows(root: Path) -> list[dict]:
    """Keep each summary tied to the comparison that was actually made for its case.

    >>> rows = context_comparison_rows(Path(__file__).resolve().parents[2])
    >>> [row["label"] for row in rows]
    ['1SAR', '7R2H', '6Q01', '2VXN']
    >>> rows[-1]["value"]
    'REFMAC ΔR-free -0.0122 ISOT, +0.0130 ANIS'
    """
    records = _records(root)
    coordinates = records["1SAR-START-R4-coordinates-inventory"][0]["readouts"]["aligned_ca_rmsd"]
    rows = [_row("1SAR", f"START to R4 aligned Cα RMSD of {coordinates['value']:.4f} Å "
                         f"({coordinates['denominator']['atom_count']} pairs)")]
    for pdb_id in ("7R2H", "6Q01"):
        state = records[f"{pdb_id}-Round4-recovery"][0]
        outcome = "met" if state["historical_recovery_success"] else "missed"
        rows.append(_row(pdb_id, f"Round 4 control {outcome} its recovery criterion"))
    channels = records["2VXN-Round9-conventions"][0]["channels"]
    rows.append(_row("2VXN", f"REFMAC ΔR-free {channels['refmac_isot']['delta']['value']:+.4f} ISOT, "
                             f"{channels['refmac_anis']['delta']['value']:+.4f} ANIS"))
    return rows
