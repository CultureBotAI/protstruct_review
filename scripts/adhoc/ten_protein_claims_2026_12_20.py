"""Build publication claims from retained case evidence, 2026-12-20.

Recheck the December 14 source selection. Supply slide data and one CSV row
per claim, including the exact archived references and interpretation limits.
"""
import csv
from io import StringIO

from build_ten_case_deck_2026_12_14 import ROOT, build_slides, load_case
from ten_case_context_2026_12_14 import _records

EDITION = ROOT / "data/coscientists/openscientist/slides_2026-12-20_ten_proteins"
METHODS = ["PHENIX", "Gemmi", "REFMAC ISOT"]
FIT_LIMIT = ("The methods share inputs. An independent comparison requires matching free HKLs "
             "and a documented scale for each scoring method.")
MOVE_LIMIT = ("Raw unmasked Cα RMSD to the deposit. Counts can differ between comparisons. "
              "A direct trajectory requires the archived perturbed coordinates.")


def material(pilot=False):
    pages = build_slides(pilot)
    agent = pages if pilot else pages[7:-1]
    examples = [load_case(ROOT, p["id"]) for p in agent]
    context = {} if pilot else _records(ROOT)
    records = []

    def add(slide, key, pdb, claim, comparison, population, boundary, sources):
        records.append(dict(
            claim_id=key, slide=slide, protein=pdb, claim=claim,
            comparison=comparison, population=population, interpretation_limit=boundary,
            sources=" | ".join(s["path"] + " " + s["locator"] for s in sources),
            sha256_in_source_order=" | ".join(s["sha256"] for s in sources),
        ))

    if not pilot:
        geo, src = context["1SAR-START-R4-coordinates-inventory"]
        values = geo["readouts"]
        n = values["raw_ca_rmsd"]["denominator"]["atom_count"]
        for suffix, field, label in (("raw", "raw_ca_rmsd", "As written"),
                                      ("fit", "aligned_ca_rmsd", "Global Kabsch fit")):
            add(2, "1SAR-" + suffix, "1SAR", f"{label}, Cα RMSD {values[field]['value']:.4f} Å",
                "START to packaged R4", f"{n} paired Cα atoms across A and B",
                "Displacement alone does not measure accuracy.", [src])
        water = values["water_inventory"]
        add(2, "1SAR-water", "1SAR", f"Water records increased from {water['START']['value']} "
            f"to {water['R4']['value']}.", "START to R4", "Water atom records",
            "Site assignment requires local density evidence.", [src])
        history, src = context["1SAR-historical-fit-trajectory"]
        for stage in ("START", "R4", "R5", "R6"):
            number = history["stages"][stage]["readouts"]["r_free"]["value"]
            add(3, "1SAR-" + stage, "1SAR", f"{stage} reported R-free {number:.4f}.",
                "Historical PHENIX model_vs_data", "Stage-specific free HKLs incompletely documented",
                "Use as reported values only. R4 is packaged. R7 coordinates remain unavailable.", [src])
        add(3, "1SAR-archive", "1SAR", "The archive packages R4 and lacks R7 coordinates.",
            "Stage identity and file availability", "Archived reports and retained models",
            "The reported seventh round cannot be measured from these coordinates.", [src])
        pilot_data, src = context["1SAR-pilot-T03-retention"]
        audit = pilot_data["readout"]["audit"]
        add(4, "1SAR-reflections-raw", "1SAR", f"Raw rows went from {audit['input']['raw_rows']} "
            f"to {audit['output']['raw_rows']}.", "Separate one-cycle reporting job",
            "All input and output rows including missing measurements",
            "Additional rows can have no usable amplitudes or flags.", [src])
        for key in ("eligible", "work", "free"):
            a, b = [audit[k][key + "_rows"] for k in ("input", "output")]
            add(4, "1SAR-" + key, "1SAR", f"{key.capitalize()} rows went from {a} to {b}.",
                "Separate one-cycle reporting job", "Finite F, positive finite uncertainty, valid flag",
                "Reflection retention is an operational check. Reconcile HKLs before comparing fit.", [src])
        for case in ("7R2H", "6Q01"):
            control, src = context[case + "-Round4-recovery"]
            for stage in ("perturbed", "recovered"):
                ca = control["states"][stage]["raw_unmasked_ca_rmsd"]
                add(5, case + "-" + stage, case, f"Raw Cα RMSD {ca['value']:.4f} Å",
                    stage.capitalize() + " vs deposit", f"{ca['denominator']['atom_count']} unmasked pairs",
                    "Applies only to these Round 4 protocol controls.", [src])
            for method, score in zip(METHODS, ("phenix", "gemmi", "refmac"), strict=True):
                value = control["states"]["recovered"]["fit"][score]["value"]
                add(5, case + "-" + score, case, f"{method} ΔR-free {value:+.4f}",
                    "Recovered minus deposited", "Free HKLs incompletely documented", FIT_LIMIT, [src])
            outcome = "met" if control["historical_recovery_success"] else "missed"
            add(5, case + "-rule", case, f"The control {outcome} the historical recovery rule.",
                "Round 4 recovery", "Three method-specific thresholds and the recorded classification",
                "Historical protocol outcome only. The data diagnostic remained flagged.", [src])
        example, src = context["2VXN-Round9-conventions"]
        for method, key in zip(METHODS + ["REFMAC ANIS"],
                               ("phenix", "gemmi", "refmac_isot", "refmac_anis"), strict=True):
            channel = example["channels"][key]
            add(6, "2VXN-" + key, "2VXN", f"{method} R-free {channel['pre']['value']:.4f} to "
                f"{channel['post']['value']:.4f} (Δ {channel['delta']['value']:+.4f})",
                "Deposit to Round 9 null refinement", "Free HKLs incompletely documented", FIT_LIMIT, [src])

    for index, record in enumerate(examples):
        case = record["pdb_id"]
        slide = 1 if pilot else index + 8
        start, end, model = record["sources"]
        add(slide, case + "-resolution", case,
            f"Enrollment resolution {record['d_min']:.2f} Å",
            "Round 4 and 5 resolution entries", "One historical target",
            "The usable data range for an individual scoring run may differ.", [start, end])
        if case == "5XS6":
            page = next(p for p in pages if p["id"] == case)
            add(slide, "5XS6-input", case, "The final PDB reports 0.90 Å and the run lost the cached input MTZ.",
                "REMARK 3 and the decision log", "One archived agent run",
                "Later steps used carried-forward observations.", [model, page["sources"][-1]])
        for stage, label, sources in [("start", "Round 4 perturbed", [start]),
                                       ("end", "Round 5 agent final", [end, model])]:
            add(slide, case + "-" + stage, case, f"Raw Cα RMSD {record[stage + '_rmsd']:.4f} Å",
                label + " vs deposit", f"{record['n_' + stage]} unmasked Cα pairs",
                MOVE_LIMIT, sources)
        for method in ("PHENIX", "Gemmi", "REFMAC"):
            value = record["score_deltas"][method]
            name = "REFMAC ISOT" if method == "REFMAC" else method
            add(slide, case + "-" + method, case, f"{name} ΔR-free {value:+.4f}",
                "Agent final minus deposit", "Historical score, no harmonized free-set denominator",
                FIT_LIMIT, [end, model])
    if not pilot:
        signs = [list(row["score_deltas"].values()) for row in examples]
        lower = sum(max(v) < 0 for v in signs)
        higher = sum(min(v) > 0 for v in signs)
        closer = sum(r["start_rmsd"] > r["end_rmsd"] for r in examples)
        if (len(examples), lower, higher, closer) != (6, 4, 1, 6):
            raise ValueError("Revisit the six-case synopsis")
        sources = [src for record in examples for src in record["sources"][:2]]
        add(7, "six-distance", "Six selected controls", "All six final distances were smaller.",
            "Separate raw RMSDs to the deposit", "Six of 22 development controls", MOVE_LIMIT, sources)
        add(7, "six-fit", "Six selected controls",
            "All three scores were lower for four, higher for one and mixed for one.",
            "Agent final minus deposit", "Six selected examples, three methods each",
            "Illustrative selection. A population rate requires prospective sampling.", sources)
    if len({r["claim_id"] for r in records}) != len(records):
        raise ValueError("Duplicate claim ID")
    return pages, context, examples, records


def as_csv(rows):
    out = StringIO()
    writer = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return out.getvalue()


if __name__ == "__main__":
    _, _, examples, claims = material()
    print(len(claims), "claims")
    for example in examples:
        print(example["pdb_id"], example["n_start"], example["n_end"],
              example["start_rmsd"], example["end_rmsd"], example["score_deltas"])
