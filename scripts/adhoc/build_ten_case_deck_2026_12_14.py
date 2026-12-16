"""Build and check the archived ten-protein presentation (2026-12-14).

Inputs are the edition's case list and the pinned structural assessment records.
The same entry point exports the single-case pilot and the complete PDF package.
"""

import argparse
import hashlib
import json
from pathlib import Path

from render_ten_case_deck_2026_12_14 import render_deck, validate_slides, verify_export
from ten_case_evidence_2026_12_14 import load_case


ROOT = Path(__file__).resolve().parents[2]
EDITION = ROOT / "data/coscientists/openscientist/slides_2026-12-14_ten_cases"
COMPARATORS = (
    "Each distance is a raw, unsuperposed RMSD of paired unmasked Cα atoms against the deposited "
    "model in its original coordinate frame. The two pair counts describe separate comparisons. "
    "The perturbed value comes from the historical Round 4 record and the agent endpoint from "
    "Round 5. Each R-free offset is final minus deposited within the named scoring method, in "
    "fractional units. Negative values favor the final model on that score. The methods share "
    "inputs. Gemmi uses bin rescaling. The zero-cycle REFMAC score uses isotropic displacement "
    "parameters (ISOT). The final PDB matches its archived SHA-256. The original "
    "perturbed coordinate file remains unlocated in the searched caches, so these values describe "
    "the archived run."
)


def delta(value):
    return "Unavailable" if value is None else f"{value:+.4f}".replace("-", "−")


def row(label, value):
    return {"label": label, "value": value}


def pinned_source(path, locator, digest):
    if hashlib.sha256((ROOT / path).read_bytes()).hexdigest() != digest:
        raise ValueError(f"Archived source changed: {path}")
    return {"path": path, "locator": locator, "sha256": digest}


def case_slide(entry, record):
    rows = []
    for label, stage in (("Perturbed vs deposited", "start"), ("Agent final vs deposited", "end")):
        rows.append(row(label, f"{record[stage + '_rmsd']:.4f} Å RMSD · {record['n_' + stage]} unmasked Cα pairs"))
    for method, value in record["score_deltas"].items():
        label = "REFMAC ISOT" if method == "REFMAC" else method
        rows.append(row(f"{label} ΔR-free", delta(value)))
    sources = record["sources"].copy()
    sources.append(pinned_source("ref/research/data/negative_control_round2_enrolled.json",
                                 "/entries",
                                 "02fc974da9d1f8a2d8fb3c496c13196c200b31d182f1b7323cb25dcc59cbe7da"))
    sources.append(pinned_source("ref/research/negative_control_round3_preregistration.md", "B2, REFMAC5 NCYC 0",
                                 "f49d3c224d2a501929f7bd0c94fcea8c9f1eefb4574c64ced6d47293c864c20b"))
    sources.append(pinned_source("ref/research/negative_control_round9.md", "J3, rounds 3–8 ISOT default",
                                 "0a4778bc67c24593c787d4cde7db673de25348f79d89a0c69494382fbf35573b"))
    if "decision_log_sha256" in entry:
        path = f"data/agents/round5/{entry['pdb_id']}/decisions.md"
        sources.append(pinned_source(path, "Line 52 and Step 6", entry["decision_log_sha256"]))
    return {
        "id": entry["pdb_id"],
        "title": entry["name"],
        "subtitle": f"{entry['pdb_id']} · Enrollment resolution {record['d_min']:.2f} Å · ΔR-free = agent final minus deposited",
        "rows": rows,
        "takeaway": entry["takeaway"],
        "notes": COMPARATORS + " " + entry.get("detail", "The three fit offsets cannot locate or validate individual solvent sites."),
        "sources": sources,
    }


def build_slides(pilot=False):
    config = json.loads((EDITION / "cases.json").read_bytes())
    entries = config["cases"]
    if pilot:
        entries = [entry for entry in entries if entry["pdb_id"] == "5KXV"]
    ids = [entry["pdb_id"] for entry in entries]
    if not ids or len(set(ids)) != len(ids):
        raise ValueError("The edition requires distinct case IDs.")
    records = [load_case(ROOT, case) for case in ids]
    pages = [case_slide(entry, record) for entry, record in zip(entries, records, strict=True)]
    if not pilot:
        from ten_case_context_2026_12_14 import context_comparison_rows, read_context

        context = read_context(ROOT)
        comparison = context_comparison_rows(ROOT)
        if len(set(ids) | {item["label"] for item in comparison}) != 10:
            raise ValueError("The full edition requires ten distinct proteins.")
        for record in records:
            comparison.append(row(record["pdb_id"], f"{record['start_rmsd']:.4f} → {record['end_rmsd']:.4f} Å vs deposit"
                                  f"   ·   PHENIX ΔR-free {delta(record['score_deltas']['PHENIX'])}"))
        sources = {tuple(sorted(ref.items())): ref for page in context + pages for ref in page["sources"]}
        opening = {
            "id": "opening", "title": "What changed during protein model refinement?",
            "subtitle": "A close look at 1SAR and nine crystallographic comparisons",
            "rows": [], "takeaway": "Backbone movement, agreement with diffraction data, and recovery of a known structure answer different questions.",
            "notes": "Begin with the paired 1SAR coordinates. Then compare two historical recovery controls, a scoring-convention example, and six archived agent recoveries. These selected examples do not estimate a population success rate.",
            "sources": [],
        }
        summary = {
            "id": "comparison", "title": "Ten proteins, with their comparison stated",
            "subtitle": "Six of 22 controls (0.79–1.00 Å) illustrate different outcomes. Their RMSDs are to the deposit. PHENIX ΔR-free is final minus deposited.",
            "rows": comparison,
            "takeaway": "All six Cα RMSDs fell. R-free favored the deposit for aquaporin. The three methods disagreed for lysozyme.",
            "notes": "Read the six arrows as two distances against a common reference. The case pages give both atom counts, the available scoring methods, and their limits. 1SAR uses a START-to-R4 superposition. The historical Round 4 controls and the 2VXN scoring-convention case serve separate purposes.",
            "sources": list(sources.values()),
        }
        pages = [opening, *context, *pages, summary]
    validate_slides(pages)
    return pages


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--check-only", action="store_true")
    action.add_argument("--export", type=Path)
    action.add_argument("--verify", type=Path)
    parser.add_argument("--pilot", action="store_true", help="Use only the 5KXV case on the same export path.")
    args = parser.parse_args()
    slides = build_slides(args.pilot)
    if args.export:
        render_deck(slides, args.export)
        verify_export(slides, args.export)
    elif args.verify:
        verify_export(slides, args.verify)
    print(f"Verified {len(slides)} slide records.")


if __name__ == "__main__":
    main()
