#!/usr/bin/env python3
"""Generate and export the dated named-case deck from committed retained evidence.

No scientific tools are invoked. The original 38-slide package is an immutable
input. This bounded derivative reuses its measured Canvas and slide renderer;
four figure triplets are replaced with source-bound 1SAR/7R2H/6Q01 examples.
Run --write-sources once, --check-only for source replay, then export to a fresh
directory. A render receipt does not attest human visual review.
"""

from __future__ import annotations

import argparse
import copy
from datetime import datetime, timezone
import importlib.util
import json
import math
from pathlib import Path
import sys
from typing import Any


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
PACKAGE = HERE.relative_to(ROOT).as_posix()
BASE_PACKAGE = "data/coscientists/openscientist/slides_2026-12-08"
SOURCE_COMMIT = "f712398303dd4de02c00382bb55789d6c57a9361"
ROUND4 = "ref/research/data/negative_control_round4_recover.json"
ROUND4_NOTE = "ref/research/negative_control_round4.md"
ASSESSMENT = "ref/research/data/refinement_assessment_1sar_and_controls_2026-10-18.json"
CORRECTION = "ref/research/refinement_assessment_source_corrections_2026-11-09.md"
SHIFT_METHOD = "scripts/bench_negative_control.py"
VERDICT_METHOD = "scripts/bench_recover_leg.py"
REPLACED_SLIDES = {f"S{i:02d}" for i in (*range(5, 8), *range(17, 26))}
GENERATED = ("deck.json", "claims.json", "sources.json", "figures.json", "outline.md", "slides.md")

spec = importlib.util.spec_from_file_location("case_deck_base_2026_12_08", ROOT / BASE_PACKAGE / "build_deck.py")
assert spec is not None and spec.loader is not None
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
require, DeckError = base.require, base.DeckError


def citation(identity: str, path: str, locator: str) -> dict[str, str]:
    return {"id": identity, "path": path, "locator": locator, "commit": SOURCE_COMMIT}


CASE_SOURCES = [
    citation("CASE_NUM", ASSESSMENT, "/case_study_1sar/provenance and /change_relative_to_input numeric fields only"),
    citation("CASE_FIX", CORRECTION, "section 1.1: corrected R7 attribution and archive-absence boundary"),
]
RECOVERY_SOURCES = [
    citation("ROUND4", ROUND4, "/run/fit_thresholds; /rows[pdb_id=7R2H|6Q01]"),
    citation("R4_READOUT", ROUND4_NOTE, "V2 readout: genuine but marginal successes; missing-REFMAC fallback"),
    citation("SHIFT_METHOD", SHIFT_METHOD, "unmasked_ca_shift: raw shared-C-alpha RMSD; subset count is unmasked only"),
    citation("C1_METHOD", VERDICT_METHOD, "fit_degraded, combined_verdict, judge_state; use Round-4 record thresholds"),
    citation("R4_CONV", "ref/thresholds_and_standards.md", "section 6: FIT thresholds — ISOT convention, history rounds 3–8"),
]


def one(rows: list[dict[str, Any]], key: str, value: str) -> dict[str, Any]:
    matches = [row for row in rows if row[key] == value]
    require(len(matches) == 1, f"Expected one {key}={value}, found {len(matches)}")
    return matches[0]


def round4_summary(record: dict[str, Any]) -> dict[str, Any]:
    """Retain historical classifications; never assign a current quality grade."""
    require(record["run"]["round"] == 4, "Recovery figures require Round 4")
    thresholds = record["run"]["fit_thresholds"]
    require(thresholds == {"d_phenix": 0.0122, "d_gemmi": 0.0109, "d_refmac": 0.0054},
            "Historical Round-4 criterion context changed")
    cases = {}
    for subject in ("7R2H", "6Q01"):
        row = one(record["rows"], "pdb_id", subject)
        require(row["status"] == "completed", f"{subject}: not a completed recovery")
        states = {}
        for state in ("perturbed", "recovered"):
            data = row[state]
            require(data["state"] == state and data["status"] == "judged", "State identity changed")
            channels = {tool: data["numbers"][key] for tool, key in
                        (("PHENIX", "d_phenix"), ("Gemmi", "d_gemmi"), ("REFMAC", "d_refmac"))}
            require(all(isinstance(x, (int, float)) and math.isfinite(x) for x in channels.values()),
                    f"{subject}: all three retained R-free channels are required")
            states[state] = {
                "delta_rfree": channels,
                "raw_all_shared_ca_rmsd_angstrom": data["shift_all_residue"],
                "all_shared_ca_count": None,
                "raw_unmasked_ca_rmsd_angstrom": data["numbers"]["shift_unmasked"],
                "unmasked_subset_count": data["n_unmasked_pairs"],
                "flags": copy.deepcopy(data["flags"]),
                "conflicts": list(data["conflicts"]),
                "fit_degraded": data["fit_degraded"],
                "historical_verdict": data["verdict"],
            }
        require(states["perturbed"]["historical_verdict"] == "DEGRADED", "Perturbation verdict changed")
        expected_success = subject == "7R2H"
        require(row["recovery_success"] is expected_success, f"{subject}: historical success changed")
        require(states["recovered"]["historical_verdict"] ==
                ("not-degraded" if expected_success else "FIT-DEGRADED"), "Recovered verdict changed")
        require(states["recovered"]["flags"]["F-data"] is True, "Residual F-data flag lost")
        require(states["recovered"]["fit_degraded"] is (not expected_success), "Combined fit flag changed")
        require(states["recovered"]["conflicts"] == [], "Recovered conflict context changed")
        if subject == "7R2H":
            require(states["perturbed"]["conflicts"] == [], "7R2H conflict context changed")
        cases[subject] = {"pdb_id": subject, "round": 4, "d_min_angstrom": row["d_min"],
                          "status": row["status"], "historical_recovery_success": row["recovery_success"],
                          "states": states}
    return {
        "cases": cases, "delta_rfree_unit": "fraction",
        "delta_rfree_definition": "state minus deposited baseline, separately within each tool",
        "coordinate_selection": "all shared C-alpha atoms; no superposition; state versus deposition",
        "all_shared_ca_count_status": "not retained by unmasked_ca_shift return; do not borrow subset count",
        "historical_fit_thresholds": thresholds,
        "historical_criterion": "C1: all three channels above their own Round-4 threshold",
        "refmac_convention": "historical BREF ISOT; retained convention-sensitive observation",
        "current_criterion_binding": None, "new_quality_grade": False,
    }


def one_sar_summary(record: dict[str, Any]) -> dict[str, Any]:
    """Read numeric carriers, excluding known erroneous frozen summary strings."""
    case = record["case_study_1sar"]
    changes = case["change_relative_to_input"]
    ca = changes["coordinate_and_b_factor_changes"]["shared_ca_atoms"]
    trajectory = changes["model_composition_and_experimental_fit_trajectory"]["r_factor_trajectory_across_retained_eval_and_logs"]
    stage_keys = (("START", "round0_starting_model_phenix"), ("R4", "round4_packaged_final_phenix"),
                  ("R5", "round5_intermediate_phenix"), ("R6", "round6_intermediate_phenix"))
    stages = [{"stage": stage, "archive_member": trajectory[key]["archive_member"],
               "historical_phenix_rfree": trajectory[key]["r_free"],
               "source_measurement_refs": trajectory[key]["source"]} for stage, key in stage_keys]
    require(trajectory["round7_log_reported_unarchived"]["archive_member"] is None,
            "R7 retained-archive status changed")
    require([row["archive_member"] for row in stages] ==
            ["data/1sar.pdb", "data/1sar_final.pdb", "data/1sar_round5.pdb", "data/1sar_round6.pdb"],
            "1SAR stage identity changed")
    provenance = case["provenance"]
    return {
        "subject": "1SAR", "stages": stages, "packaged_final_stage": "R4",
        "archive": {"path": provenance["archive_path"], "sha256": provenance["archive_sha256"]},
        "start_sha256": provenance["starting_model"]["sha256"],
        "r4_sha256": provenance["packaged_final_model"]["sha256"],
        "r7": {"coordinates_retained_in_archive": False, "plotted_rfree": None,
               "evidence_kind": "log/report claim only; omitted from measured-coordinate series"},
        "ca": {"matched_atom_count": ca["atom_count"],
               "kabsch_superposed_rmsd_angstrom": ca["kabsch_superposed_ca_rmsd_angstrom"],
               "raw_rmsd_angstrom": ca["unsuperposed_rmsd_angstrom"],
               "comparison": "actual START versus packaged R4; shared C-alpha"},
        "water_inventory": {"start": provenance["starting_model"]["inventory"]["water_atom_count"],
                            "r4": provenance["packaged_final_model"]["inventory"]["water_atom_count"],
                            "unit": "HOH oxygen atoms in retained coordinates"},
        "rfree_evidence_kind": "historical PHENIX reports; original raw output/effective selection incomplete",
        "independently_remeasured_rfree_trajectory": False,
        "new_quality_grade": False,
    }


def slide(number: int, kind: str, title: str, subtitle: str, message: str,
          sources: list[dict[str, str]], *, bullets: list[str] | None = None,
          terms: list[tuple[str, str]] | None = None, experiment: list[str] | None = None,
          reading: list[str] | None = None, figure: str | None = None,
          caption: str = "", notes: str = "") -> dict[str, Any]:
    result = {
        "id": f"S{number:02d}", "section": "Named protein cases", "kind": kind,
        "title_general": title, "subtitle_technical": subtitle, "message": message,
        "bullets": bullets or [], "terms": [{"term": a, "definition": b} for a, b in (terms or [])],
        "experiment": experiment or [], "reading": reading or [], "caption": caption,
        "sources": copy.deepcopy(sources), "notes": notes,
    }
    if figure:
        result["figure_id"] = figure
    return result


def case_slides(sar: dict[str, Any], recovery: dict[str, Any]) -> dict[str, dict[str, Any]]:
    s = []
    s.append(slide(5, "intro", "Follow the actual model.", "1SAR: actual START, packaged R4, retained R5/R6",
        "The file called final is round four; each later claim needs its own subject.", CASE_SOURCES,
        terms=[("START", "The coordinate model actually supplied to refinement."),
               ("R4 / R5 / R6", "Separate refinement stages with retained coordinates."),
               ("Kabsch superposition", "Rigid-body rotation/translation minimizing matched-atom RMSD.")],
        experiment=["Read retained coordinate inventory and historical fit rows.", "Keep R7 log claims separate."],
        reading=["Top: stage identity and historical PHENIX R-free.", "Bottom: direct START-to-R4 coordinate inventory."],
        notes="First named case: 1SAR ribonuclease Sa. The archived data are at 2.50 Å; the deposited reference is 1.80 Å. The actual START is the comparison baseline. Historical PHENIX fit rows lack complete raw-output/effective-selection evidence and do not constitute an independent trajectory. The next figure reads only numerical carriers of the frozen assessment, following the dated correction for R7 attribution."))
    s.append(slide(6, "figure", "The retained stages define the claim.", "1SAR: coordinate inventory and historical PHENIX fit",
        "START and packaged R4 can be compared; R7 has no retained coordinates.", CASE_SOURCES, figure="fig07",
        caption="R-free is a fraction. Fit values are historical PHENIX reports; coordinate inventory and RMSD have separate provenance.",
        notes="The figure shows START/R4/R5/R6 only as retained coordinate stages. R7 is an unavailable-coordinate box, with no plotted R-free value. Historical PHENIX values are 0.3956, 0.2116, 0.2104 and 0.2068; no independent before/after fit grade follows. The 192-Cα START-to-R4 comparison is Kabsch-superposed RMSD 0.4191 Å, or raw 0.4229 Å. HOH inventory changes from 0 to 146. These inventory/displacement measurements do not by themselves establish improved model quality."))
    s.append(slide(7, "results", "State what changed and what is missing.", "1SAR: displacement, inventory, and fit are distinct evidence",
        "Movement and added waters describe change; a quality claim needs more.", CASE_SOURCES,
        bullets=["192 Cα: Kabsch RMSD 0.4191 Å; raw RMSD 0.4229 Å.",
                 "HOH inventory: 0 → 146 in retained START → R4 coordinates.",
                 "Historical PHENIX R-free: 0.3956 → 0.2116.",
                 "R7 coordinates are absent from the retained archive."],
        notes="Name the evidence type before interpreting direction: inventory and displacement derive from retained coordinates; R-free values are historical PHENIX reports with missing raw-output/effective-selection context. The historical fit reduction is descriptive and has no newly assigned independent quality verdict. The deposited entry does not supply a deposited R-free. The source correction withdraws the old claim that the log certified restored B:97:SO4 or 1,654 heavy atoms."))
    for subject, first, fid in (("7R2H", 17, "fig04"), ("6Q01", 20, "fig05")):
        case = recovery["cases"][subject]
        success = case["historical_recovery_success"]
        p, r = case["states"]["perturbed"], case["states"]["recovered"]
        name = "Registered recovery with residual fit offset" if success else "Partial recovery with residual fit degradation"
        s.append(slide(first, "intro", "Test recovery against the same reference.",
            f"{subject}: Round-4 perturbation and recovery; d_min = {case['d_min_angstrom']:.2f} Å",
            name + ".", RECOVERY_SOURCES,
            terms=[("ΔR-free", "State minus deposited baseline; fraction, within each tool."),
                   ("Raw Cα RMSD", "All shared Cα displacement; no superposition; Å."),
                   ("F-data / C1", "Fit warning / combined three-tool fit-degradation rule.")],
            experiment=["Compare perturbed and recovered states to deposition.", "Read three retained fit channels and coordinate shift."],
            reading=["Long/short bars show perturbed/recovered offsets.", "Zero is the deposited reference for each measurement."],
            notes=f"{subject} is a selected named illustration from the enrolled 22-protein native-control series, not an agent treatment. Both stages are from Round 4. Do not combine them with regenerated perturbations from later rounds. All three R-free channels are retained. REFMAC used historical BREF ISOT, a convention-sensitive observation, distinct from the Round-9 ANIS figures. The all-shared-Cα denominator is not stored by the helper return; the unmasked subset count must not label this plotted metric. {name}."))
        s.append(slide(first + 1, "figure", "Read the remaining offset.",
            f"{subject}: perturbed → recovered, each versus deposition",
            f"PHENIX ΔR-free: +{p['delta_rfree']['PHENIX']:.4f} → +{r['delta_rfree']['PHENIX']:.4f}.",
            RECOVERY_SOURCES, figure=fid,
            caption="ΔR-free: fraction; REFMAC ISOT. Raw all-shared-Cα RMSD: Å, no superposition; pair count not retained.",
            notes=f"{name}. Recorded recovered verdict: {r['historical_verdict']}; recovery_success={str(success).lower()}; F-data=true; fit_degraded={str(r['fit_degraded']).lower()}. All three retained R-free channels and their exact state-minus-deposition values appear in the figure. For 7R2H only PHENIX is below its own historical C1 line; Gemmi and REFMAC are above theirs, so this is not unanimous threshold success. For 6Q01 all three remain above their historical C1 lines. The record does not retain the number of Cα pairs used for this RMSD. The available unmasked-pair count describes a different selection."))
        if success:
            bullets = ["Historical recovery_success=true; recovered not-degraded.",
                       "Residual ΔR-free remains positive in all three channels.",
                       "F-data=true; combined C1 fit_degraded=false.",
                       "This is a marginal registered success, not perfect restoration."]
            title, message = "A registered success can retain an offset.", "7R2H satisfies the historical combined rule, with a visible residual."
        else:
            bullets = ["Historical recovery_success=false; recovered FIT-DEGRADED.",
                       "Coordinates approach deposition; fit remains offset.",
                       "PHENIX/Gemmi/REFMAC residuals: +0.0341/+0.0351/+0.0239.",
                       "All three exceed their own historical C1 lines."]
            title, message = "Partial recovery remains measurable.", "6Q01 repairs much of the displacement but retains fit degradation."
        s.append(slide(first + 2, "results", title, f"{subject}: the recorded outcome and its scientific limits",
            message, RECOVERY_SOURCES, bullets=bullets,
            notes=("The classification is reproduced as historical registration evidence; no current criterion binding or new universal quality grade is added. Round 4 reports five registered successes but identifies two as missing-REFMAC fallback artifacts. Its three genuine but marginal examples include 7R2H. We select 7R2H because all three fit channels are present, and contrast it with 6Q01's partial recovery. Neither a small coordinate RMSD nor a favorable label alone establishes complete repair."
                   if success else
                   "6Q01 retains recovery_success=false and recovered FIT-DEGRADED under the original Round-4 registration. All three recovered ΔR-free channels exceed their own historical C1 lines. The reduction in raw coordinate displacement is partial recovery, not a fit-restoration pass. This selected illustration does not estimate a cohort success rate or establish agent superiority. No current criterion binding or new universal quality grade is added.")))
    s.append(slide(23, "intro", "Separate fit from coordinate recovery.", "7R2H and 6Q01: the same Round-4 comparison design",
        "Ask whether a small displacement is enough to establish recovery.", RECOVERY_SOURCES,
        terms=[("Residual", "The offset remaining after recovery, relative to deposition."),
               ("Combined C1 rule", "Requires all three tool-specific fit offsets above their historical lines.")],
        experiment=["Compare recovered states from the same control round.", "Keep fit and coordinate units in separate panels."],
        reading=["Left: recovered ΔR-free in three tool channels.", "Right: raw all-shared-Cα RMSD; no pair count available."],
        notes="Pause for the audience: what additional measurement would you need before calling a small coordinate shift a repair? Keep these two named examples within their 22-control parent cohort. Selection illustrates a scientific distinction and does not estimate a success rate. Do not treat the 1SAR Kabsch fit or the later Round-10 solvent protocol as extra points in this comparison."))
    s.append(slide(24, "figure", "Similar coordinate recovery can differ in fit.", "Recovered 7R2H versus recovered 6Q01; Round 4 only",
        "7R2H: historical registered success with residual offset. 6Q01: partial recovery.", RECOVERY_SOURCES,
        figure="fig06", caption="Both panels use state versus deposition. Cα RMSD is raw, all shared atoms; its denominator is unavailable.",
        notes="The paired panel contains only the recovered states already shown. Fit units are fractions; coordinate units are Å. REFMAC is the historical BREF ISOT convention. No line connects fit to RMSD as if they shared a scale. All shared Cα values are 0.0156 Å for 7R2H and 0.0462 Å for 6Q01. The subset n=114/98 is deliberately not reused. A historical success is not a claim that every diagnostic flag cleared; 7R2H F-data remains true."))
    s.append(slide(25, "results", "Keep the cases and the cohort together.", "Two named examples within 22 completed Round-4 controls",
        "A score needs its comparison context.", RECOVERY_SOURCES,
        bullets=["7R2H: registered success, residual fit offset.", "6Q01: partial recovery, historical FIT-DEGRADED.",
                 "Both are native controls, not agent-superiority evidence.",
                 "Missing-REFMAC fallback cases are not success exemplars."],
        notes="The full Round-4 record has 22 completed cases. Five meet the registered success label, but the narrative identifies 9YGW and 8R5K as fallback artifacts and calls 7R2H/6ZWY/9TXE genuine but marginal. This deck does not turn the selected 1-of-2 contrast into a cohort success rate. The actual 22-control population, null distributions, and 2VXN convention contrast retain their own earlier figure sequences."))
    return {item["id"]: item for item in s}


def prepare() -> tuple[dict[str, Any], dict[str, Any], dict[str, Any], dict[str, Any], Any]:
    store = base.EvidenceStore()
    renderer = store.read(f"{BASE_PACKAGE}/build_deck.py", SOURCE_COMMIT)
    require(renderer == (ROOT / BASE_PACKAGE / "build_deck.py").read_bytes(), "Inherited renderer changed")
    original = store.json(f"{BASE_PACKAGE}/deck.json", SOURCE_COMMIT)
    figures = base.prepare_inputs(original, store)
    recovery = round4_summary(store.json(ROUND4, SOURCE_COMMIT))
    sar = one_sar_summary(store.json(ASSESSMENT, SOURCE_COMMIT))
    deck = copy.deepcopy(original)
    deck["source_commit"] = SOURCE_COMMIT
    deck["title"] = "Assessing protein refinement through named cases"
    changes = case_slides(sar, recovery)
    deck["slides"] = [changes.get(item["id"], item) for item in deck["slides"]]
    by_id = {item["id"]: item for item in deck["slides"]}
    by_id["S01"].update(title_general="Assessing protein refinement.",
        subtitle_technical="1SAR, 7R2H, and 6Q01 in their retained comparison context",
        bullets=["Follow the model: 1SAR.", "Compare recovery: 7R2H and 6Q01.", "Check conventions: 2VXN and 22 native controls."],
        notes="Opening promise: listeners will learn to separate coordinate change, experimental fit and historical recovery labels using named cases. This dated derivative preserves the original 38-slide package. The main comparison is 7R2H registered recovery with residual offset versus 6Q01 partial recovery; 1SAR teaches subject identity. The separate 1NAR question remains outside this retained evidence. Audience and 30–40 minute duration remain editorial defaults. Keep the room lights up; use figure labels rather than a laser pointer.")
    by_id["S04"]["notes"] = "The case series uses fit and displacement together while retaining the broader measurement taxonomy. Contact analysis, conformation classification and restraint deviations answer different questions. Reduce/Probe do not themselves supply Ramachandran or rotamer classifications. Historical A/B/C bond-library and rotamer cohort figures remain intact in the original package; they are not additional arms of this named-case contrast."
    by_id["S04"]["terms"] = by_id["S04"]["terms"][:2] + [
        {"term": "C-alpha (Cα)", "definition": "Protein backbone alpha-carbon atom; a stated coordinate selection."}]
    by_id["S08"]["notes"] = "The named recovery cases come from this actual enrolled 22-protein control set. Actual resolution and inherited labels are separate fields. The original scientific pin f3cfad3 and December label-layout derivative are preserved. This is narrow extreme-resolution control coverage, not a representative agent-benefit cohort."
    by_id["S16"]["notes"] += " This null convention contrast does not certify the separate 2VXN recovery leg, which retained a third-opinion stand-down."
    # Keep the source for this added limit explicit and fixed to the case baseline.
    by_id["S16"]["sources"].append(citation("R11_HOLD", "ref/research/negative_control_round11.md", "Z3 and candidate-leg third-opinion stand-down"))
    by_id["S26"].update(title_general="Return to the exact subject.",
        subtitle_technical="1SAR: START diagnostics and R4 output disclosure",
        message="The next two figures concern different stages and different populations.",
        bullets=["START: native atom-population diagnostic.", "R4: written PDB/mmCIF atom census.",
                 "R5/R6: retained coordinates, no new diagnostic here.", "R7: log claims without retained coordinates."],
        notes="After the recovery controls, return to 1SAR. The START diagnostic concerns scoring populations; the R4 disclosure concerns written output formats. Neither repairs the missing raw provenance of historical fit rows, supplies an R4/R5/R6 diagnostic trajectory, or recovers R7 coordinates. This separation is the same subject-first discipline used in the named recovery figures.")
    by_id["S26"]["terms"] = [{"term": "T05", "definition": "The geometry-validation task in this harness."}]
    by_id["S26"]["sources"].append(next(source for source in by_id["S04"]["sources"] if source["id"] == "TOOLS"))
    by_id["S38"].update(subtitle_technical="Named cases, visible comparison context, and reusable reporting",
        bullets=["1SAR connects reported results to retained model stages.", "7R2H and 6Q01 separate coordinate recovery from fit.",
                 "2VXN exposes an ADP-convention effect.", "START and R4 diagnostics keep their population limits."],
        notes="Keep this Contributions slide visible during questions. Repeat the promise and recurring phrase: a score needs its comparison context. The case-series package organizes retained evidence; it adds no experiment or new scientific grade. Historical recovery labels, incomplete 1SAR fit provenance, one-subject START diagnostics and unproven internal R4 scatterer population remain explicit. Suggested final words: The case reports show what was compared and which evidence is still missing.")
    by_id["S38"]["sources"] += RECOVERY_SOURCES[:2]
    for item in deck["slides"]:
        index = int(item["id"][1:])
        item["section"] = ("1. Questions and the 1SAR case" if index <= 7 else
                           "2. The native-control comparison context" if index <= 16 else
                           "3. Named recovery outcomes" if index <= 25 else
                           "4. 1SAR population and output diagnostics" if index <= 32 else
                           "5. Reuse and next evidence")
    # Schema/typography validation is shared; the derivative's source pin is checked separately.
    base.validate_deck(dict(deck, source_commit=base.SOURCE_COMMIT), store)
    require(len(deck["slides"]) == 38, "Case deck must contain 38 slides")
    for fid in ("fig07", "fig04", "fig05", "fig06"):
        figures[fid] = {
            "id": fid, "mode": "case_record_plot", "scientific_source_commit": SOURCE_COMMIT,
            "summary": sar if fid == "fig07" else recovery,
            "sources": [store.pin(ASSESSMENT, SOURCE_COMMIT), store.pin(CORRECTION, SOURCE_COMMIT)]
                       if fid == "fig07" else [store.pin(source["path"], source["commit"]) for source in RECOVERY_SOURCES],
            "selectors": ["/case_study_1sar/provenance/{starting_model,packaged_final_model}",
                          "/case_study_1sar/change_relative_to_input/coordinate_and_b_factor_changes/shared_ca_atoms",
                          "/case_study_1sar/change_relative_to_input/model_composition_and_experimental_fit_trajectory/r_factor_trajectory_across_retained_eval_and_logs"]
                         if fid == "fig07" else ["/run/fit_thresholds", "/rows[pdb_id=7R2H|6Q01]/{perturbed,recovered}/numbers/d_*",
                                                "/rows[pdb_id=7R2H|6Q01]/{perturbed,recovered}/shift_all_residue",
                                                "/rows[pdb_id=7R2H|6Q01]/{recovery_success,status}",
                                                "/rows[pdb_id=7R2H|6Q01]/recovered/{verdict,fit_degraded,flags,conflicts}"],
            "new_execution": False, "new_criterion_binding": None,
        }
    old_claims = store.json(f"{BASE_PACKAGE}/claims.json", SOURCE_COMMIT)
    claims = copy.deepcopy(old_claims)
    claims.update(source_commit=SOURCE_COMMIT,
                  scope="Named retained cases and their control context; no new experiment or current quality grade.")
    claims["claims"] = []
    for claim in old_claims["claims"]:
        keep = [sid for sid in claim["slide_ids"] if sid not in REPLACED_SLIDES]
        if keep:
            item = copy.deepcopy(claim)
            item["slide_ids"] = keep
            if item["id"] == "C02":
                item["claim"] = "Fit, contact analysis, conformation classification, restraint deviations, coordinate displacement and local-site checks answer different questions. RMSD needs its units, atom selection and superposition convention."
                item["qualification"] = "The case deck does not substitute displacement or historical tool agreement for independent quality evidence. The broader A/B/C bond-library taxonomy remains in the original package."
            claims["claims"].append(item)
    claims["claims"] += [
        {"id": "CASE_1SAR", "slide_ids": ["S05", "S06", "S07", "S26", "S38"],
         "claim": "1SAR START/R4/R5/R6 have retained coordinates; packaged final is R4. Inventory and coordinate displacement are distinct from historical PHENIX fit reports. R7 coordinates are absent from the retained archive.",
         "values": sar, "source_ids": ["CASE_NUM", "CASE_FIX"],
         "evidence_locations": figures["fig07"]["selectors"],
         "qualification": "The historical PHENIX R-free sequence is not an independently remeasured trajectory. 0.4191 Å is Kabsch-superposed; raw RMSD is 0.4229 Å on 192 Cα. No R7 point is plotted. Frozen erroneous narrative fields are excluded."},
        {"id": "CASE_7R2H", "slide_ids": ["S17", "S18", "S19", "S23", "S24", "S25", "S38"],
         "claim": "Round-4 7R2H is a historical registered recovery success with residual fit offset, not perfect restoration or unanimous threshold success.",
         "values": recovery["cases"]["7R2H"], "source_ids": [row["id"] for row in RECOVERY_SOURCES],
         "evidence_locations": ["/rows[pdb_id=7R2H]", "/run/fit_thresholds"],
         "qualification": "All three R-free channels retained; no conflicts. Recovered F-data=true while C1 fit_degraded=false. The raw all-shared-Cα count is unavailable; 114 is only the unmasked subset count. No current quality verdict is assigned."},
        {"id": "CASE_6Q01", "slide_ids": ["S20", "S21", "S22", "S23", "S24", "S25", "S38"],
         "claim": "Round-4 6Q01 is partial recovery: historical recovery_success=false and recovered FIT-DEGRADED despite coordinate recovery.",
         "values": recovery["cases"]["6Q01"], "source_ids": [row["id"] for row in RECOVERY_SOURCES],
         "evidence_locations": ["/rows[pdb_id=6Q01]", "/run/fit_thresholds"],
         "qualification": "Fit values are state-minus-deposition fractions, not absolute R-free or direct perturbation-to-recovery deltas. Raw all-shared-Cα count is unavailable; 98 is only the unmasked subset count. Both states come from Round 4; later regenerated perturbations are excluded."},
        {"id": "CASE_RULE_CONTEXT", "slide_ids": ["S17", "S19", "S20", "S22", "S23", "S24", "S25"],
         "claim": "The recorded C1 criterion requires all three offsets above their respective historical lines. The two named cases illustrate distinct outcomes within the 22-control series.",
         "values": {key: value for key, value in recovery.items() if key != "cases"},
         "source_ids": [row["id"] for row in RECOVERY_SOURCES],
         "evidence_locations": ["/run/fit_thresholds", "fit_degraded and combined_verdict", "Round-4 V2 readout"],
         "qualification": "Registration history is not a current criterion binding. Five registered successes include two missing-REFMAC fallback artifacts, 9YGW/8R5K; neither is used as a success exemplar. No selected-case success rate, agent superiority, or whole-cohort repair claim is inferred."},
        {"id": "NULL_NOT_RECOVERY", "slide_ids": ["S16"],
         "claim": "The 2VXN null ADP-convention contrast does not certify its separate recovery leg.",
         "source_ids": ["R11_HOLD"], "evidence_locations": ["negative_control_round11.md: Z3 and candidate-leg stand-down"],
         "qualification": "The convention comparison retains its Round-9 source; the recovery-leg third-opinion hold remains distinct."},
    ]
    citations = {s["id"]: s for item in deck["slides"] for s in item["sources"]}
    for claim in claims["claims"]:
        require(set(claim["source_ids"]) <= set(citations), f"Unresolved source in claim {claim['id']}")
    sources = {"schema": "protstruct_case_deck_sources_v1", "source_commit": SOURCE_COMMIT,
               "inherited_package": BASE_PACKAGE, "inherited_scientific_commit": base.SOURCE_COMMIT,
               "historical_figure_scientific_commit": base.HISTORICAL_COMMIT,
               "citations": [{**citations[key], "sha256": store.pin(citations[key]["path"], citations[key]["commit"])["sha256"]}
                             for key in sorted(citations)],
               "committed_inputs": store.all_pins()}
    return deck, claims, figures, sources, store


def text_sources(deck: dict[str, Any]) -> dict[str, str]:
    outline = [f"# {deck['title']} — 8 December 2026", "",
               "Thirty-eight slides; nine introduction → figure → results sequences. Editorial duration: 30–40 minutes.", "",
               "Promise: tell which refinement claims the retained evidence supports and what each stronger claim needs.", "",
               "| ID | Kind | General title | Technical subtitle |", "|---|---|---|---|"]
    narrative = [f"# {deck['title']}", "", "Generated from build_deck.py and committed retained evidence. See claims.json, sources.json and figures.json.", ""]
    for item in deck["slides"]:
        outline.append(f"| {item['id']} | {item['kind']} | {item['title_general']} | {item['subtitle_technical']} |")
        narrative += [f"### {item['id']} — {item['title_general']}", "", item["subtitle_technical"], "", item["message"], ""]
        for key in ("bullets", "experiment", "reading"):
            narrative += [f"- {value}" for value in item[key]]
        narrative += [f"- {value['term']}: {value['definition']}" for value in item["terms"]]
        if item.get("figure_id"):
            narrative += ["", f"Figure: `{item['figure_id']}`. {item['caption']}"]
        narrative += ["", item["notes"], "", "Sources: " + ", ".join(s["id"] for s in item["sources"]), ""]
    return {"outline.md": "\n".join(outline) + "\n", "slides.md": "\n".join(narrative) + "\n"}


def products(deck: dict[str, Any], claims: dict[str, Any], figures: dict[str, Any],
             sources: dict[str, Any]) -> dict[str, str]:
    data = {"deck.json": deck, "claims.json": claims, "sources.json": sources,
            "figures.json": {"schema": "protstruct_case_deck_figures_v1", "source_commit": SOURCE_COMMIT,
                             "palette": base.PALETTE, "figures": [figures[key] for key in sorted(figures)]}}
    return {**{name: json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
               for name, value in data.items()}, **text_sources(deck)}


def generated_sources(expected: dict[str, str], *, write: bool) -> None:
    require(set(expected) == set(GENERATED), "Generated source list changed")
    for name, text in expected.items():
        path = HERE / name
        if write:
            path.write_text(text, encoding="utf-8")
        else:
            require(path.is_file() and path.read_text(encoding="utf-8") == text,
                    f"Generated source drift: {name}; run --write-sources")


def draw_one_sar(summary: dict[str, Any], plt: Any) -> Any:
    c = base.Canvas(plt, base.FIGURE_SIZE)
    c.text("title", "1SAR: retained coordinate stages", (45, 20, 1574, 55), 27, weight="bold")
    c.text("context", "Historical PHENIX R-free reports (fraction); no independent fit trajectory", (45, 80, 1574, 52), 20, base.MUTED)
    width = 280
    for index, row in enumerate(summary["stages"]):
        x = 45 + index * 310
        c.rectangle((x, 150, width, 245), base.PANEL)
        c.text(f"stage-{index}", row["stage"], (x + 18, 168, width - 36, 63), 23, weight="bold")
        c.text(f"retained-{index}", "Packaged final" if row["stage"] == "R4" else "Coordinates retained", (x + 18, 238, width - 36, 68), 19)
        c.marker(x + 25, 335, "PHENIX")
        c.text(f"fit-{index}", f"{row['historical_phenix_rfree']:.4f}", (x + 55, 312, width - 75, 70), 28, base.PALETTE["PHENIX"]["color"], "bold")
    c.rectangle((1285, 150, 334, 245), base.PANEL)
    c.text("r7-title", "R7 · reported", (1303, 168, 298, 65), 23, weight="bold")
    c.text("r7-absence", "Coordinates absent from retained archive", (1303, 238, 298, 110), 20, base.MUTED)
    c.text("r7-unplotted", "No point plotted", (1303, 351, 298, 44), 18, base.MUTED)
    c.text("pair-title", "Direct START → packaged R4 comparison", (45, 422, 1574, 55), 24, weight="bold")
    ca = summary["ca"]
    c.text("rmsd", f"192 matched Cα\nKabsch RMSD {ca['kabsch_superposed_rmsd_angstrom']:.4f} Å\nRaw RMSD {ca['raw_rmsd_angstrom']:.4f} Å", (45, 490, 720, 165), 23)
    water = summary["water_inventory"]
    c.text("inventory", f"Water inventory (HOH): {water['start']} → {water['r4']}\nRetained coordinate count\nNo quality verdict from count alone", (850, 490, 760, 165), 23)
    return c


def metric_bar(c: Any, label: str, value: float, x: float, y: float,
               width: float, maximum: float, color: str, tool: str | None = None) -> None:
    c.rectangle((x, y + 10, width, 18), "#e4e6e6")
    c.rectangle((x, y + 10, width * value / maximum, 18), color)
    if tool:
        c.marker(x + width * value / maximum, y + 19, tool)
    c.text(label, f"{value:.4f}", (x + width + 25, y - 3, 170, 46), 22, color, "bold")


def draw_recovery(summary: dict[str, Any], subject: str, plt: Any) -> Any:
    row = summary["cases"][subject]
    c = base.Canvas(plt, base.FIGURE_SIZE)
    c.text("title", f"{subject}: each state compared with deposition", (45, 20, 1574, 57), 27, weight="bold")
    c.text("fit-header", "ΔR-free (fraction)", (45, 95, 850, 52), 24, weight="bold")
    c.text("shift-header", "Raw all-shared-Cα RMSD (Å)", (1045, 95, 575, 85), 23, weight="bold")
    c.text("fit-scale", "Bar scale 0 to 0.30; tool color + marker retained", (45, 150, 920, 52), 18, base.MUTED)
    c.text("shift-scale", "Bar scale 0 to 0.30 Å; no superposition", (1045, 185, 575, 85), 18, base.MUTED)
    for index, tool in enumerate(("PHENIX", "Gemmi", "REFMAC")):
        y = 220 + index * 128
        c.marker(60, y + 18, tool)
        c.text(f"tool-{index}", "REFMAC\nISOT" if tool == "REFMAC" else tool, (90, y - 3, 200, 100), 23, base.PALETTE[tool]["color"], "bold")
        for offset, state in ((0, "perturbed"), (51, "recovered")):
            c.text(f"state-{index}-{state}", state, (300, y + offset, 195, 47), 19)
            metric_bar(c, f"value-{index}-{state}", row["states"][state]["delta_rfree"][tool],
                       500, y + offset, 340, 0.30, base.PALETTE[tool]["color"], tool)
    for index, state in enumerate(("perturbed", "recovered")):
        y = 295 + index * 132
        c.text(f"shift-state-{state}", state, (1045, y - 48, 575, 45), 21)
        metric_bar(c, f"shift-value-{state}", row["states"][state]["raw_all_shared_ca_rmsd_angstrom"],
                   1045, y, 360, 0.30, base.INK)
    c.text("denominator", "All-shared pair count: unavailable", (1045, 516, 575, 82), 19, base.MUTED)
    outcome = "Historical success with residual fit offset" if row["historical_recovery_success"] else "Historical FIT-DEGRADED; partial recovery"
    c.text("verdict", outcome, (45, 620, 1574, 55), 23, base.ACCENT, "bold")
    return c


def draw_comparison(summary: dict[str, Any], plt: Any) -> Any:
    c = base.Canvas(plt, base.FIGURE_SIZE)
    c.text("title", "Recovered states: the residual remains visible", (45, 20, 1574, 58), 27, weight="bold")
    c.text("fit-header", "ΔR-free (fraction), scale 0 to 0.04", (45, 100, 920, 60), 23, weight="bold")
    c.text("shift-header", "Raw Cα RMSD (Å), scale 0 to 0.05", (1045, 100, 575, 100), 23, weight="bold")
    for index, subject in enumerate(("7R2H", "6Q01")):
        top = 200 + 220 * index
        row = summary["cases"][subject]["states"]["recovered"]
        c.text(f"subject-{index}", subject, (45, top, 190, 55), 26, weight="bold")
        for tool_index, tool in enumerate(("PHENIX", "Gemmi", "REFMAC")):
            y = top + tool_index * 54
            c.marker(245, y + 18, tool)
            c.text(f"tool-{index}-{tool_index}", tool, (275, y, 190, 48), 20, base.PALETTE[tool]["color"])
            metric_bar(c, f"fit-{index}-{tool_index}", row["delta_rfree"][tool], 475, y, 360, 0.04,
                       base.PALETTE[tool]["color"], tool)
        metric_bar(c, f"shift-{index}", row["raw_all_shared_ca_rmsd_angstrom"], 1045, top + 50,
                   355, 0.05, base.INK)
        c.text(f"outcome-{index}", "Registered success; residual offset" if subject == "7R2H" else "Partial recovery; FIT-DEGRADED",
               (1045, top + 108, 575, 90), 19, base.ACCENT, "bold")
    c.text("scope", "REFMAC ISOT. All shared Cα; no superposition; pair count unavailable. Round 4 only.", (45, 627, 1574, 50), 19, base.MUTED)
    return c


def destination(relative: str) -> Path:
    path = base.repository_path(relative, must_exist=False)
    require(relative.startswith(PACKAGE + "/") or relative.startswith(".temp/"), "Output outside case package/.temp")
    require(not path.exists(), "Output must be a fresh directory")
    return path


def export(deck: dict[str, Any], figures: dict[str, Any], store: Any,
           output: str, slide_id: str | None) -> dict[str, Any]:
    out = destination(output)
    selected = [item for item in deck["slides"] if slide_id is None or item["id"] == slide_id]
    require(bool(selected), f"Unknown slide {slide_id}")
    matplotlib, plt, PdfPages, Image = base.render_dependencies()
    out.mkdir(parents=True, exist_ok=False)
    (out / "figures").mkdir()
    (out / "slides").mkdir()
    paths, receipts = {}, []
    for fid in sorted({item["figure_id"] for item in selected if item["kind"] == "figure"}):
        figure = figures[fid]
        path = out / "figures" / f"{fid}.png"
        if figure["mode"] == "historical_png_copy":
            path.write_bytes(store.read(figure["input_path"], figure["input_commit"], figure["historical"]["sha256"]))
            with Image.open(path) as im:
                pixels = im.convert("RGB")
                receipt = {"sha256": base.sha256(path.read_bytes()), "pixel_sha256": base.sha256(pixels.tobytes()),
                           "dimensions_px": list(pixels.size), "layout_bounds": None}
        elif figure["mode"] == "historical_layout_derivative":
            receipt = base.render_cohort_derivative(figure, store, path, plt, Image)
        else:
            if fid == "fig07":
                c = draw_one_sar(figure["summary"], plt)
            elif fid in {"fig04", "fig05"}:
                c = draw_recovery(figure["summary"], "7R2H" if fid == "fig04" else "6Q01", plt)
            elif fid == "fig06":
                c = draw_comparison(figure["summary"], plt)
            elif fid == "fig08":
                c = base.draw_start(figure["summary"], plt)
            else:
                c = base.draw_hydrogen(figure["summary"], plt)
            receipt = base.save_canvas(c, path, Image)
            plt.close(c.fig)
        receipts.append({**figure, **receipt, "file": path.relative_to(out).as_posix()})
        paths[fid] = path
    slide_receipts, slide_paths = [], []
    fixed = datetime(2026, 12, 8, tzinfo=timezone.utc)
    with PdfPages(out / "presentation.pdf", metadata={"Title": deck["title"], "Author": "protstruct_review",
                  "CreationDate": fixed, "ModDate": fixed, "Creator": "case_series/build_deck.py"}) as pdf:
        for item in selected:
            number = int(item["id"][1:])
            c = base.render_slide(item, number, len(deck["slides"]), paths, plt, Image)
            path = out / "slides" / f"{number:02d}_{item['id']}.png"
            receipt = base.save_canvas(c, path, Image)
            slide_receipts.append({**receipt, "id": item["id"], "number": number,
                                   "kind": item["kind"], "file": path.relative_to(out).as_posix()})
            slide_paths.append(path)
            pdf.attach_note(item["notes"])
            pdf.savefig(c.fig, dpi=base.DPI, facecolor=base.BG)
            plt.close(c.fig)
    # The base notes function labels its own evidence base; write this derivative's header explicitly.
    notes = [f"# {deck['title']}", "", f"Case source revision: `{SOURCE_COMMIT}`. Inherited sources keep their own revisions.", ""]
    for item in selected:
        notes += [f"## {item['id']} — {item['title_general']}", "", item["notes"], ""]
        notes += [f"- {src['id']}: `{src['path']}` · {src['locator']} · `{src['commit']}` · SHA-256 `{store.pin(src['path'], src['commit'])['sha256']}`" for src in item["sources"]]
        notes.append("")
    (out / "notes.md").write_text("\n".join(notes), encoding="utf-8")
    base.write_json(out / "figures_manifest.json", {"schema": "protstruct_case_deck_rendered_figures_v1",
                    "source_commit": SOURCE_COMMIT, "palette": base.PALETTE, "figures": receipts})
    authoring = [{"path": f"{PACKAGE}/{name}", "sha256": base.sha256((HERE / name).read_bytes())}
                 for name in (*GENERATED, "build_deck.py", "README.md", "questions.md")]
    manifest = {
        "schema": "protstruct_case_deck_render_v1", "source_commit": SOURCE_COMMIT, "date": deck["date"],
        "mode": "canary" if slide_id else "full", "deck_slide_count": len(deck["slides"]), "slide_count": len(selected),
        "deck_slide_ids": [item["id"] for item in deck["slides"]], "slide_ids": [item["id"] for item in selected],
        "slides": slide_receipts, "canvas_logical_px": list(base.SLIDE_SIZE), "render_scale": base.SCALE,
        "inputs": {"authoring": authoring, "committed_sources": store.all_pins()},
        "runtime": base.runtime_receipt(matplotlib, Image),
        "pdf": base.file_receipt(out / "presentation.pdf", out),
        "contact_sheet": base.contact_sheet(slide_paths, out / "contact_sheet.png", Image),
        "sidecars": [base.file_receipt(out / name, out) for name in ("notes.md", "figures_manifest.json")],
        "layout_check": "Actual Agg text/image bounds fit assigned regions without measured element overlap.",
        "human_visual_review_required": True, "human_visual_review_recorded": False,
        "determinism_scope": "Fixed inputs/layout/metadata; compare pixels only within an identical renderer/font runtime.",
    }
    base.write_json(out / "render_manifest.json", manifest)
    return manifest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write-sources", action="store_true", help="Regenerate only this package's six source/manifest files")
    parser.add_argument("--check-only", action="store_true", help="Verify exact source regeneration, without rendering")
    parser.add_argument("--output", default=f"{PACKAGE}/rendered")
    parser.add_argument("--slide", help="Render one canary using its full-deck number")
    parser.add_argument("--compare", help="Prior render manifest to compare after a new export")
    args = parser.parse_args(argv)
    try:
        require(not (args.write_sources and (args.check_only or args.slide or args.compare)), "Source writing is a separate operation")
        require(not (args.check_only and (args.slide or args.compare)), "Check-only does not render or compare")
        deck, claims, figures, sources, store = prepare()
        generated_sources(products(deck, claims, figures, sources), write=args.write_sources)
        if args.write_sources or args.check_only:
            print(f"{'Generated' if args.write_sources else 'Verified'} 38 slides, 9 figures, {len(claims['claims'])} claim rows.")
            return 0
        previous = base.load_json(base.repository_path(args.compare).read_bytes()) if args.compare else None
        manifest = export(deck, figures, store, args.output, args.slide)
        print(f"Exported {manifest['slide_count']} / 38 slides to {args.output}; final-size visual review required.")
        if previous:
            comparison = base.compare_manifests(previous, manifest)
            base.write_json(base.repository_path(args.output, must_exist=False) / "comparison.json", comparison)
            print(json.dumps(comparison, sort_keys=True))
            return 0 if comparison["passed"] else 1
        return 0
    except (DeckError, OSError, KeyError, TypeError, json.JSONDecodeError) as error:
        print(f"Case deck failed: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
