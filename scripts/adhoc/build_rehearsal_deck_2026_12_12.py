#!/usr/bin/env python3
"""Author/export the dated rehearsal from retained sources; no scientific execution.

The released case builder supplies the numerical summaries, and its rendered
panels are copied exactly. The released Canvas and slide renderer supply layout.
Only the baseline-identity matrix is new. Pending-review prose is read from
hash-checked archival copies, never from a movable branch or pending Git object.
"""

from __future__ import annotations

import argparse
import copy
from datetime import datetime, timezone
import importlib.util
import json
from pathlib import Path
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
BUILDER = Path(__file__).resolve().relative_to(ROOT).as_posix()
PACKAGE = "data/coscientists/openscientist/slides_2026-12-12_rehearsal"
HERE = ROOT / PACKAGE
RELEASED = "data/coscientists/openscientist/slides_2026-12-08_case_series"
SOURCE_COMMIT = "cda0316f46b0cd492cd558d9a8eb7d6a84c92f00"
BASELINE = "ref/research/data/control_baseline_identities_2026-12-12.json"
BASELINE_NOTE = "ref/research/control_baseline_identities_2026-12-12.md"
PILOT = "ref/research/data/phenix_reporting_pilot_2026_12_09/installed-actual-report.json"
PILOT_NOTE = "ref/research/phenix_installed_reporting_pilot_2026_12_09_results.md"
QUAL_CURRENT_COMMIT = "519a6a9f09e307dcf54433aee240a18efa7e51fb"
QUAL_CURRENT_SHA256 = {
    "QUAL_CURRENT": "7fac50567883c2b581d7e3987cfdbf7996a4b6221bbab296285bc856dd7551de",
    "QUALDATA_CURRENT": "4490ef88afcf08d37e60c51f02a78e27f00586be85059f166f02f7f9e50393dd",
}
GENERATED = ("deck.json", "claims.json", "sources.json", "figures.json", "outline.md", "slides.md")
FIGURE_IDS = tuple(f"fig{i:02d}" for i in range(1, 11))
ORDER = (1, 5, 6, 7, 23, 24, 25, 17, 18, 19, 20, 21, 22, 14, 15, 16,
         None, None, None, 8, 9, 10, 11, 12, 13, 26, 27, 28, 29, 30, 31, 32,
         None, None, None, None, None, 38)
# These associations follow this edition's content, including rewritten slides.
# Original slide IDs are retained separately in each inherited claim.
CURRENT_CLAIM_SLIDES = {
    "C01": ["S01", "S38"],
    "C04": ["S20", "S21", "S22"],
    "C05": ["S23", "S24", "S25"],
    "C06": ["S14", "S15", "S16"],
    "C07": ["S16"],
    "C11": ["S02", "S03"],
    "C12": ["S27", "S28", "S29"],
    "C13": ["S28", "S29"],
    "C14": ["S30", "S31", "S32"],
    "C15": ["S30", "S32"],
    "C16": ["S29"],
    "CASE_1SAR": ["S02", "S03", "S04"],
    "CASE_7R2H": ["S05", "S06", "S07", "S08", "S09", "S10"],
    "CASE_6Q01": ["S05", "S06", "S07", "S11", "S12", "S13"],
    "CASE_RULE_CONTEXT": ["S05", "S06", "S07", "S08", "S10", "S11", "S13"],
    "NULL_NOT_RECOVERY": ["S16"],
}

spec = importlib.util.spec_from_file_location("released_case_deck", ROOT / RELEASED / "build_deck.py")
assert spec is not None and spec.loader is not None
case = importlib.util.module_from_spec(spec)
spec.loader.exec_module(case)
base = case.base
require, DeckError = base.require, base.DeckError


def citation(identity: str, path: str, locator: str, commit: str = SOURCE_COMMIT) -> dict[str, str]:
    return {"id": identity, "path": path, "locator": locator, "commit": commit}


BASELINE_SOURCES = [
    citation("BASEID", BASELINE, "/entries; /summary; /missing_endpoints; /limits"),
    citation("BASEGAP", BASELINE_NOTE, "Identity result, later MTZ lineage and bounded endpoint-search limits"),
]
PILOT_SOURCES = [
    citation("PILOT", PILOT, "/capture_report/reflection_retention/audit; /capture_report/execution_evidence"),
    citation("PILOTRUN", PILOT_NOTE, "Run and original outcome; Reflection and claim limits; Installed acceptance checkpoint"),
]
QUAL_CURRENT_SOURCES = [
    citation("QUAL_CURRENT", "ref/research/retained_case_evaluator_qualification_2026-12-12.md",
             "Historical 1SAR coordinate and fit groups; 2VXN convention group and separate cohort aggregate; Raw-control availability and remaining qualification",
             QUAL_CURRENT_COMMIT),
    citation("QUALDATA_CURRENT", "ref/research/data/retained_case_evaluator_qualification_2026-12-12.json",
             "/rows; /scope; /new_scientific_measurements", QUAL_CURRENT_COMMIT),
]


class EvidenceStore(base.EvidenceStore):
    """Extend released committed reads with explicitly identified source archives."""

    def __init__(self, original: Any) -> None:
        super().__init__()
        self.blobs.update(original.blobs)
        self.pins.update(original.pins)
        self.archives = json.loads((HERE / "sources/source-index.json").read_text(encoding="utf-8"))
        for row in self.archives["sources"]:
            path = f"{PACKAGE}/sources/{row['filename']}"
            raw = base.repository_path(path).read_bytes()
            require(base.sha256(raw) == row["sha256"] and len(raw) == row["bytes"],
                    f"Archived source identity changed: {path}")
            key = (path, row["origin_commit"])
            self.blobs[key] = raw
            self.pins[key] = {"path": path, "commit": row["origin_commit"],
                              "sha256": row["sha256"], "bytes": len(raw),
                              "source_mode": "archived_exact_source_bytes",
                              "origin_path": row["origin_path"],
                              "origin_commit": row["origin_commit"],
                              "review_status_at_authoring": "pending; snapshot does not merge or approve source"}

    def archive_citations(self) -> list[dict[str, str]]:
        return [citation(row["id"], f"{PACKAGE}/sources/{row['filename']}",
                         "Exact archival copy of " + row["origin_path"] + "; " + row["locator"],
                         row["origin_commit"]) for row in self.archives["sources"]]


def baseline_summary(record: dict[str, Any]) -> dict[str, Any]:
    require(record["schema_version"] == "control_baseline_identities_v1", "Wrong baseline record")
    require(record["summary"] == {"observed_files": 12, "exact_historical_matches": 10,
                                  "historical_mismatches": 2}, "Baseline identity totals changed")
    require(all(record["limits"][key] is False for key in
                ("new_scientific_measurements", "reflection_membership_independently_verified",
                 "historical_endpoints_verified", "round4_mtz_bridge_established",
                 "scientific_admission", "study_qualification_complete")), "Baseline limits changed")
    rows = []
    for subject in ("2VXN", "7R2H", "6Q01"):
        entries = [row for row in record["entries"] if row["case_id"] == subject]
        require(len(entries) == 4, f"{subject}: expected four file roles")
        roles = {row["role"]: row for row in entries}
        require(set(roles) == {"model", "mtz", "cif", "validation_xml"}, "Baseline file roles changed")
        matched = sum(row["historical_identity_match"] for row in entries)
        require(matched == (4 if subject == "2VXN" else 3), f"{subject}: identity count changed")
        for row in entries:
            require(row["historical_identity_match"] is
                    (row["observed"]["sha256"] == row["historical_reference"]["sha256"]),
                    "Recorded identity is inconsistent with retained hashes")
        if subject != "2VXN":
            chain = roles["mtz"]["later_chain"]
            require(chain["round8_post_write_sha256"] == roles["mtz"]["observed"]["sha256"]
                    and chain["round6_pre_strip_sha256"] is None
                    and chain["bridge_to_round4"] is False, "Later MTZ lineage boundary changed")
        rows.append({"case_id": subject, "matched": matched, "observed": 4,
                     "roles": copy.deepcopy(roles)})
    return {"rows": rows, "summary": copy.deepcopy(record["summary"]),
            "missing_endpoints": copy.deepcopy(record["missing_endpoints"]),
            "limits": copy.deepcopy(record["limits"]), "new_quality_grade": False}


def pilot_summary(record: dict[str, Any]) -> dict[str, Any]:
    report = record["capture_report"]
    audit = report["reflection_retention"]["audit"]
    require(report["subject"] == "1SAR" and report["scientific_status"] == "informational_only",
            "Pilot subject or scientific status changed")
    require(audit["audit_status"] == "not_preserved", "Pilot retention outcome changed")
    require([audit[key]["eligible_rows"] for key in ("input", "output")] == [7228, 7217],
            "Pilot eligible-domain counts changed")
    require([audit[key]["work_rows"] for key in ("input", "output")] == [6505, 6494]
            and [audit[key]["free_rows"] for key in ("input", "output")] == [723, 723],
            "Pilot work/free partition changed")
    require(len(audit["invalidated_input_hkls"]) == 11 and audit["added_all_nan_rows"] == 14,
            "Pilot invalidated/added observations changed")
    require(audit["input_labels"] == audit["output_labels"] == ["F-obs", "SIGF-obs", "R-free-flags"],
            "Pilot selected triplet changed")
    return {"subject": "1SAR one-cycle reporting pilot; separate from historical rounds",
            "audit": copy.deepcopy(audit), "scientific_status": report["scientific_status"],
            "native_returncode": report["execution_evidence"]["native_returncode"],
            "new_quality_grade": False}


def new_slide(number: int, kind: str, title: str, subtitle: str, message: str,
              sources: list[dict[str, str]], **body: Any) -> dict[str, Any]:
    return case.slide(number, kind, title, subtitle, message, sources, **body)


def authored_slides(original: dict[str, Any], archive_sources: list[dict[str, str]]) -> list[dict[str, Any]]:
    by_old = {int(row["id"][1:]): row for row in original["slides"]}
    slides = {number: copy.deepcopy(by_old[old]) for number, old in enumerate(ORDER, 1) if old is not None}
    manuscript = [row for row in archive_sources if row["id"] == "MANUSCRIPT"]
    qualification = [row for row in archive_sources if row["id"] in {"QUAL", "QUALDATA"}]
    slides[1].update(title_general="What did refinement change?",
        subtitle_technical="Retained protein cases · rehearsal edition · 12 December 2026",
        message="Learn to separate a changed model from evidence that it improved.",
        bullets=["Follow 1SAR from its actual starting model.",
                 "Compare two recovery outcomes, then one evaluator change.",
                 "See what the newly recovered file identities establish."],
        notes="About 30 minutes for structural-biology and scientific-workflow researchers. Promise: after these cases, listeners can identify the model, comparison and evidence behind a refinement claim. Start with 1SAR immediately. Repeat: a score needs its comparison context. The control outcomes and 2VXN sign change were already in the released edition; the new evidence is the baseline identity record. This is an offline rehearsal report, with no new experiment. Keep room lights up and point with labels already in the figures.")
    convention_source = next(source for row in original["slides"] for source in row["sources"]
                             if source["id"] == "R9")
    slides[1]["sources"] += copy.deepcopy(case.CASE_SOURCES + case.RECOVERY_SOURCES[:2]
                                          + [convention_source] + BASELINE_SOURCES[:1])
    slides[2].update(title_general="Start with the model we actually have.",
        message="1SAR START → R4: Kabsch RMSD 0.4191 Å on 192 matched Cα.")
    slides[3].update(title_general="1SAR changed by a measurable amount.",
        message="192 matched Cα: Kabsch RMSD 0.4191 Å; raw RMSD 0.4229 Å.",
        caption="Selected retained stages. R-free is a fraction. Historical fit reports have separate provenance from coordinate measurements.")
    slides[3]["notes"] = slides[3]["notes"].replace(
        "The figure shows START/R4/R5/R6 only as retained coordinate stages.",
        "The panel shows selected retained stages: START, packaged R4, R5 and R6. Retained R2 and R3 intermediates are not shown. Their archived models are data/1sar_round2.pdb and data/1sar_round3.pdb.")
    slides[4].update(title_general="1SAR change is measurable.",
        message="Its coordinate comparison and historical fit reports have separate provenance.")
    slides[5].update(title_general="Does a small coordinate offset mean recovery?",
        message="Compare 7R2H and 6Q01 using the same Round-4 design.",
        notes="Move straight from 1SAR to the paired control panel. Ask the audience whether close coordinates alone would convince them that refinement succeeded; allow a short pause. Each recovered state is compared with its own deposited baseline, separately within each tool. These are two selected native controls, not an agent treatment or a success-rate sample. The all-shared Cα metric is raw, without superposition; its denominator was not retained. It differs from the 1SAR Kabsch comparison. The retained Gemmi estimator uses sfcalc --scale-to plus work-fitted 20-bin post-rescaling. That does not prove upstream scaling was work-only, and the direct-summation R-work envelope does not grade these R-free values. Do not average the three channels into a consensus score.")
    slides[6].update(title_general="Close coordinates can retain different fit offsets.",
        message="7R2H is a marginal registered success. 6Q01 remains FIT-DEGRADED.",
        notes=slides[6]["notes"].replace(
            "The paired panel contains only the recovered states already shown.",
            "The paired panel shows the recovered 7R2H and 6Q01 states. The following panels unpack each case's perturbation and recovery."))
    slides[7].update(title_general="The historical rule separates these outcomes.",
        subtitle_technical="Round 4 · state minus deposited baseline · REFMAC ISOT",
        message="Fit and coordinate displacement give different evidence about recovery.",
        bullets=["7R2H has raw Cα RMSD 0.0156 Å and a residual fit offset.",
                 "6Q01 has raw Cα RMSD 0.0462 Å and remains FIT-DEGRADED.",
                 "All-shared Cα count was not retained.",
                 "114 / 98 count only the unmasked subsets."],
        notes="The C1 fit-degradation rule required all three offsets above their own historical thresholds. For recovered 7R2H, only PHENIX is below its line; F-data remains true while combined fit_degraded is false. For 6Q01 all three remain above their lines. Preserve recovery_success=true versus false and the historical verdicts. Do not read the selected one-of-two contrast as a cohort rate, or use the unmasked counts as all-shared denominators. The next two panels unpack these already published cases.")
    slides[8]["title_general"] = "7R2H recovers with a remaining fit offset."
    slides[9]["title_general"] = "7R2H retains a small fit offset after recovery."
    slides[10].update(title_general="7R2H passes the historical combined rule.",
        message="Its recovered fit still differs from the deposited baseline.",
        bullets=["PHENIX is below its historical fit limit.",
                 "Gemmi and REFMAC remain above their limits.",
                 "The combined rule does not call this fit-degraded.",
                 "A residual fit warning remains."])
    slides[10]["notes"] += " Recorded fields: recovery_success=true; recovered verdict not-degraded; F-data=true; fit_degraded=false. These historical fields remain unchanged."
    slides[11]["title_general"] = "6Q01 retains fit degradation after recovery."
    slides[12]["title_general"] = "6Q01 leaves a larger fit offset."
    slides[13].update(title_general="6Q01 exceeds all three historical fit limits.",
        message="The coordinates approach deposition while the fit remains offset.",
        bullets=["PHENIX/Gemmi/REFMAC offsets: +0.0341/+0.0351/+0.0239.",
                 "All three remain above their own historical fit limits.",
                 "Coordinate displacement falls to 0.0462 Å.",
                 "Historical outcome: FIT-DEGRADED."])
    slides[13]["notes"] += " Recorded fields: recovery_success=false; recovered verdict FIT-DEGRADED; F-data=true; fit_degraded=true. These historical fields remain unchanged."
    slides[14].update(title_general="Now change the evaluator convention.",
        message="For the same 2VXN case, REFMAC changes the sign of ΔR-free.")
    slides[15].update(title_general="The same case changes sign within REFMAC.",
        message="2VXN: ISOT ΔR-free −0.0122; ANIS ΔR-free +0.0130.")
    slides[16].update(title_general="Each convention needs its own baseline.",
        subtitle_technical="2VXN null endpoint minus deposition · R-free fractions",
        message="The two deltas compare different convention-matched endpoint pairs.",
        bullets=["REFMAC ISOT: 0.1712 → 0.1590; Δ = −0.0122.",
                 "REFMAC ANIS: 0.1371 → 0.1501; Δ = +0.0130.",
                 "ISOT uses isotropic atomic displacement parameters.",
                 "ANIS preserves deposited anisotropy on both sides."],
        notes="Explain ADPs aloud: atomic displacement parameters describe the spread of an atom's position. Isotropic treatment uses a spherical description and collapses deposited ANISOU; anisotropic treatment retains directional information on both sides. This existing result is a same-case, within-REFMAC comparison, with its own baseline and endpoint for each convention. PHENIX is 0.1043→0.1257 (+0.0214); Gemmi is 0.1059→0.1279 (+0.0220), each within its own estimator. The panel covers 21 paired structures; 9YGW is unavailable for REFMAC. Directional agreement 17/21→20/21 is not an agent win rate or independent quality grade. The separate 2VXN recovery leg retains its third-opinion stand-down. The 1SAR clashscore discrepancy remains unresolved.")
    slides[17] = new_slide(17, "intro", "What did the recovered baseline files add?",
        "New evidence · exact whole-file identity for 12 retained files",
        "The hashes identify available baselines; they do not recover an entire trajectory.", BASELINE_SOURCES,
        terms=[("Identity match", "Same whole-file SHA-256 as the historical reference."),
               ("MTZ", "The file holding reflection data and associated columns.")],
        experiment=["Compare four file roles for each of three cases.", "Track later MTZ versions separately."],
        reading=["Each cell is a file-identity result.", "The labelled MTZ cells identify later Round 8 files."],
        notes="This is the actual addition since the released case deck: the December 12 identity record. The four roles are model PDB, MTZ, structural CIF and validation XML; the CIF is not a ligand-restraint dictionary. A whole-file identity match confirms the retained bytes against a historical declaration. It does not parse the scientific contents, verify reflection membership or produce an independent measurement. The next panel is a compact view of all twelve recorded comparisons.")
    slides[18] = new_slide(18, "figure", "Ten files match their historical references.",
        "2VXN 4/4 · 7R2H 3/4 · 6Q01 3/4 · whole-file identity only",
        "The two MTZ mismatches are identified as later Round 8 versions.", BASELINE_SOURCES, figure="fig10",
        caption="File identity does not establish refinement benefit, reflection-domain retention or a complete trajectory.",
        notes="Read the 2VXN row first: its PDB and MTZ match direct Round-9 declarations; structural CIF and XML match enrollment declarations. For 7R2H and 6Q01, the PDB/CIF/XML match enrollment references used by the Round-4 matrix, not authenticated execution-time Round-4 hashes. Each MTZ matches a later Round-8 post-write hash. The Round-6 hash recorded after column stripping matches the Round-8 pre-write hash. The MTZ hash from before stripping is missing, so this chain cannot be linked to Round 4. Historical refined endpoints were not located in the bounded search. All scientific-admission, endpoint and study-qualification flags remain false.")
    slides[19] = new_slide(19, "results", "The recovered files establish baseline identity.",
        "The remaining gaps belong to the historical trajectory",
        "Ten file matches make the baseline evidence more specific.", BASELINE_SOURCES + qualification + QUAL_CURRENT_SOURCES[:1],
        bullets=["2VXN model and MTZ match the Round-9 declarations.",
                 "7R2H / 6Q01 MTZs belong to later Round 8.",
                 "The MTZ hash from before column stripping is missing.",
                 "Historical refined endpoints remain unlocated."],
        notes="The missing endpoints are the Round-4 perturbed/recovered models for 7R2H and 6Q01 and the Round-9 regenerated 2VXN endpoint. Absence is bounded by the recorded cache/project/agent-work/temporary-path search, which included ignored files; archive contents, Git object stores and unrelated directories were unsearched. This is not a global absence claim. The earlier qualification matrix remains an exact snapshot of its pending-review state at authoring; the merged December 12 identity record supplies the later file-availability update. QUAL_CURRENT identifies the corrected method/provenance qualification at a separate landed revision. Those corrections do not change these file matches or endpoint-search limits. Neither hashes nor stored directional agreement closes independent-oracle, population or full-trajectory qualification.")
    slides[20].update(title_general="Where do these controls sit in the population?",
        message="The retained cohort contains 22 extreme-resolution native controls.")
    slides[23].update(title_general="How much drift occurs without deliberate damage?",
        message="The null protocol supplies a comparison distribution for these controls.")
    slides[26].update(title_general="Return to 1SAR: which atoms enter the calculation?",
        message="START contact selections and R4 output inventories are separate observations.")
    slides[27]["subtitle_technical"] = "Retained START-only native T05 contact-population diagnostic"
    slides[27]["notes"] = "The START population diagnostic predates this rehearsal. T05 is the harness geometry-validation task; this panel concerns contact scoring. The same prepared-atom count can conceal different selected atoms. This is one exact START subject, not a START-to-final diagnostic trajectory. Preserve actual producer identities, shared Probe lineage and the explicit lack of independent-oracle admission."
    require(slides[29]["bullets"][2] == "Both records retain independent_oracle=false.",
            "Inherited START independence bullet changed")
    slides[29]["bullets"][2] = (
        "Both routes use Probe, so this comparison is not an independent cross-check.")
    slides[29]["notes"] = "Both records retain independent_oracle=false. " + slides[29]["notes"]
    slides[33] = new_slide(33, "concept", "The pilot lost part of its comparison domain.",
        "1SAR one-cycle reporting pilot · selected reflection-retention audit",
        "An unchanged free-set count did not establish retention.", PILOT_SOURCES,
        bullets=["Eligible input: 7,228. Eligible output: 7,217.",
                 "Free observations: 723 → 723; 11 work HKLs invalidated.",
                 "14 added rows are empty in the selected F / SIGF / flag triplet.",
                 "Retention status: not_preserved."],
        notes="This is the December 9 one-cycle START reporting pilot, distinct from historical R4/R5/R6 and unretained R7. HKL identifies a reflection. The canonical audit's domain includes finite F, including zero or negative values, finite positive SIGF and explicitly encoded flags. The work count changed 6505→6494 while free remained 723. The fourteen added all-NaN rows refer only to selected F-obs, SIGF-obs and R-free-flags, not every column in the combined exported MTZ. Surviving-intersection agreement and an unchanged free count do not establish retention of the input domain. This finding blocks a benefit inference from this pilot.")
    slides[34] = new_slide(34, "concept", "A completed process can still fail the scientific check.",
        "Keep native execution, report collection and reflection retention separate",
        "The reporting path recovered; the scientific limitation stayed visible.", PILOT_SOURCES,
        bullets=["Native run: return 0; original outer collector: return 2.",
                 "Corrected offline replay: return 0, without a native retry.",
                 "The original outcome and corrected replay are both retained.",
                 "Reflection retention remains not_preserved."],
        notes="The original collector reported that the persisted report contradicted replayed evidence. The diagnosed issue was a tuple-versus-JSON representation mismatch in collector-owned report handling. Corrected offline replay reproduced the persisted report without a new native execution. That operational repair did not modify the canonical retention implementation or its scientific result. Installed Python, CLI and read-only MCP acceptance concerns the reporting interface; no PHENIX agent controller ran. Hashes and process receipts do not attest the loaded runtime or establish independent refinement benefit. Do not splice this pilot output into the historical 1SAR fit sequence.")
    slides[35] = new_slide(35, "concept", "A score needs its comparison context.",
        "The named cases expose four different evidence requirements",
        "Keep model, baseline, estimator and selected population attached to the number.",
        manuscript + BASELINE_SOURCES[:1] + PILOT_SOURCES[:1],
        bullets=["1SAR: distinguish measured coordinates from reported fit.",
                 "7R2H / 6Q01: distinguish displacement from fit recovery.",
                 "2VXN: state both convention-matched endpoints.",
                 "The pilot: retain the full input reflection domain."],
        notes="Cycle the recurring phrase here. The source-bound manuscript table provides the editorial claim map for the existing panels; it is archived at its exact pending-review commit without changing its status. The later baseline identity record updates file availability only. These cases teach how to scope a claim rather than supplying a general agent-benefit estimate. Treat PHENIX, the retained Gemmi estimator, REFMAC, contact scoring and coordinate displacement as distinct measurements with their own selections and provenance.")
    slides[36] = new_slide(36, "concept", "The next claim needs specific missing evidence.",
        "Trajectory, independent measurement and population coverage",
        "The evidence gaps are concrete enough to plan the next comparison.", QUAL_CURRENT_SOURCES + BASELINE_SOURCES,
        bullets=["Recover the exact historical endpoints and MTZ lineage.",
                 "Match reflection selections and estimator conventions.",
                 "Obtain applicable independent measurements.",
                 "Keep 1SAR separate from the unresolved 1NAR case."],
        notes="Use QUAL_CURRENT and QUALDATA_CURRENT for current method/provenance qualification. The archived QUAL/QUALDATA preserve the earlier source version. The matrix distinguishes endpoint identity, effective settings, scientific populations, runtime and independent evidence. Matching baselines does not complete those categories. For 7R2H/6Q01 the missing MTZ hash from before column stripping prevents a link to Round 4; for 2VXN the regenerated endpoint is unlocated. For historical 1SAR, original raw fit outputs and effective selections remain incomplete, and R7 coordinates are not retained in the archive. 1NAR is a distinct unresolved case and must not inherit 1SAR evidence. Prospective agent-versus-baseline population work needs its own approved enrollment and comparison design; this rehearsal does not start it or release any hold.")
    slides[37] = new_slide(37, "concept", "Make the next report easy to audit.",
        "Reuse the retained panels, claim map and exact source identities",
        "Another reader should be able to tell what was compared without guessing.", manuscript + QUAL_CURRENT_SOURCES[:1] + PILOT_SOURCES[1:],
        bullets=["Name the actual starting model and each retained endpoint.",
                 "State units, atom or reflection selection, and producer.",
                 "Show unavailable evidence beside the supported claim.",
                 "Keep operational success and scientific benefit separate."],
        notes="This is a reporting recommendation supported by the worked examples, not a new readiness or scientific-admission claim. The deck retains original panel bytes, source dates, numerical summaries and historical verdicts. QUAL_CURRENT records the corrected method and producer provenance; its archived predecessor is retained separately. The deck also provides a slide-by-slide source and claim manifest so that future editorial changes remain reviewable. Ask the audience which missing observation would most change their interpretation of one case. Use the final contributions slide during discussion. Suggested pacing: 1SAR 3 minutes, controls 7, 2VXN 3, baseline identity 3, cohort/null 3, diagnostics 5, pilot and implications 6.")
    slides[38].update(title_general="Contributions.",
        subtitle_technical="An auditable case report for each named comparison",
        message="Each claim points to its model, comparison and remaining evidence gap.",
        bullets=["Named cases connect each number to its model and baseline.",
                 "Original panels, source hashes and claim links are retained.",
                 "Missing endpoints and failed retention remain visible."],
        sources=manuscript + BASELINE_SOURCES[:1] + PILOT_SOURCES[:1],
        notes="Keep this slide visible for questions. Repeat: a score needs its comparison context. The concrete contribution is an auditable case report: another reader can locate the model and baseline, identify the measurement, and see what evidence is still missing. The scientific observations and control panels were retained before this rehearsal; the new evidence is the December 12 file-identity record. No agent superiority, universal evaluator offset, independent fit trajectory or complete population qualification follows. Final words: Each claim in this case report can be traced to the comparison that supports it.")
    for number, item in slides.items():
        item["id"] = f"S{number:02d}"
        item["section"] = ("1. Measured 1SAR change" if number <= 4 else
                           "2. Recovery in two native controls" if number <= 13 else
                           "3. Evaluator convention and baseline identity" if number <= 19 else
                           "4. Population and measurement limits" if number <= 32 else
                           "5. Pilot lesson and next evidence")
    return [slides[number] for number in range(1, 39)]


def validate(deck: dict[str, Any], figures: dict[str, Any], store: Any) -> None:
    require(deck["date"] == "2026-12-12" and deck["source_commit"] == SOURCE_COMMIT,
            "Wrong rehearsal date or source revision")
    require(deck["duration_minutes"] == [30, 30], "Rehearsal pacing target changed")
    require([row["id"] for row in deck["slides"]] == [f"S{i:02d}" for i in range(1, 39)],
            "Rehearsal must contain 38 sequential slides")
    require(set(figures) == set(FIGURE_IDS), "Expected nine retained panels and one identity matrix")
    # Reuse the released schema checks with this edition's declared metadata and
    # tenth figure. The temporary module change is restored before any return.
    prior_ids = base.FIGURE_IDS
    try:
        base.FIGURE_IDS = FIGURE_IDS
        base.validate_deck(dict(deck, source_commit=base.SOURCE_COMMIT,
                               date="2026-12-08", duration_minutes=[30, 40]), store)
    finally:
        base.FIGURE_IDS = prior_ids
    for index, row in enumerate(deck["slides"]):
        if row["kind"] == "figure":
            require(deck["slides"][index - 1]["kind"] == "intro"
                    and deck["slides"][index + 1]["kind"] == "results", "Figure triplet broken")


def prepare() -> tuple[dict[str, Any], dict[str, Any], dict[str, Any], dict[str, Any], Any]:
    original, old_claims, original_figures, original_sources, original_store = case.prepare()
    store = EvidenceStore(original_store)
    for source in QUAL_CURRENT_SOURCES:
        store.read(source["path"], source["commit"], QUAL_CURRENT_SHA256[source["id"]])
    for path in (f"{RELEASED}/build_deck.py", f"{case.BASE_PACKAGE}/build_deck.py"):
        require(store.read(path, SOURCE_COMMIT) == (ROOT / path).read_bytes(), "Released generator changed")
    require(store.json(f"{RELEASED}/deck.json", SOURCE_COMMIT) == original,
            "Released case authoring does not replay its committed deck")
    identity = baseline_summary(store.json(BASELINE, SOURCE_COMMIT))
    pilot = pilot_summary(store.json(PILOT, SOURCE_COMMIT))
    deck = copy.deepcopy(original)
    deck.update(source_commit=SOURCE_COMMIT, date="2026-12-12", duration_minutes=[30, 30],
                title="What did protein refinement change?", audience="Structural-biology and scientific-workflow researchers",
                slides=authored_slides(original, store.archive_citations()))
    figures = copy.deepcopy(original_figures)
    for fid, figure in figures.items():
        path = f"{RELEASED}/rendered/figures/{fid}.png"
        pin = store.pin(path, SOURCE_COMMIT)
        figure["released_panel"] = pin
        figure["original_mode"] = figure["mode"]
        figure["mode"] = "released_panel_exact_copy"
        figure["new_execution"] = False
    figures["fig10"] = {"id": "fig10", "mode": "baseline_identity_matrix",
                         "scientific_source_commit": SOURCE_COMMIT, "summary": identity,
                         "sources": [store.pin(row["path"], row["commit"]) for row in BASELINE_SOURCES],
                         "selectors": ["/entries", "/summary", "/missing_endpoints", "/limits"],
                         "new_execution": False, "new_quality_grade": False}
    validate(deck, figures, store)
    citations = {row["id"]: {key: row[key] for key in ("id", "path", "locator", "commit")}
                 for row in original_sources["citations"]}
    for slide in deck["slides"]:
        for row in slide["sources"]:
            require(row["id"] not in citations or citations[row["id"]] == row, "Citation identity changed")
            citations[row["id"]] = row
    original_claims = {row["id"]: row for row in old_claims["claims"]}
    require(set(CURRENT_CLAIM_SLIDES) <= set(original_claims), "Inherited claim identity changed")
    retained_claims = []
    for claim_id, mapped in CURRENT_CLAIM_SLIDES.items():
        row = original_claims[claim_id]
        retained = {**copy.deepcopy(row), "slide_ids": list(mapped),
                    "origin_claim_package": RELEASED, "origin_claim_id": claim_id,
                    "origin_slide_ids": copy.deepcopy(row["slide_ids"])}
        if claim_id == "C11":
            assessment_source = citations["CASE_NUM"]
            trajectory = store.json(assessment_source["path"], assessment_source["commit"])[
                "case_study_1sar"]["change_relative_to_input"][
                "model_composition_and_experimental_fit_trajectory"][
                "r_factor_trajectory_across_retained_eval_and_logs"]
            omitted = [trajectory[f"round{number}_intermediate_phenix"]["archive_member"]
                       for number in (2, 3)]
            require(omitted == ["data/1sar_round2.pdb", "data/1sar_round3.pdb"],
                    "Unplotted retained 1SAR stage identities changed")
            retained["claim"] = (
                "The panel shows selected retained stages START, packaged R4, R5 and R6. "
                "R2 and R3 are also retained but not shown. R7 coordinates are absent from "
                "the retained archive. The archive experiment uses 2.50 Å data, distinct "
                "from the 1.80 Å deposition reference.")
            retained["values"]["unplotted_retained_members"] = omitted
            retained["source_ids"].append("CASE_NUM")
            retained["evidence_locations"].append(
                assessment_source["path"] + ":/case_study_1sar/change_relative_to_input/"
                "model_composition_and_experimental_fit_trajectory/"
                "r_factor_trajectory_across_retained_eval_and_logs")
        retained_claims.append(retained)
    authored_claims = [{"id": f"TEXT_{row['id']}", "slide_ids": [row["id"]],
                        "claim": row["message"], "source_ids": [s["id"] for s in row["sources"]],
                        "evidence_locations": [s["locator"] for s in row["sources"]],
                        "authored_slide_sha256": base.sha256(json.dumps(row, sort_keys=True, ensure_ascii=False).encode()),
                        "qualification": "Interpret with the complete slide notes and cited source limits; no new scientific grade."}
                       for row in deck["slides"]]
    claims = {"schema": "protstruct_rehearsal_claims_v1", "source_commit": SOURCE_COMMIT,
              "scope": "Retained measurements and later file identities; editorial rehearsal, no new experiment.",
              "claims": retained_claims + authored_claims,
              "new_evidence": {"baseline_identity": identity}, "pilot": pilot}
    sources = {"schema": "protstruct_rehearsal_sources_v1", "source_commit": SOURCE_COMMIT,
               "released_package": RELEASED, "archived_pending_sources": store.archives,
               "citations": [{**citations[key], **{k: v for k, v in store.pin(citations[key]["path"], citations[key]["commit"]).items()
                                                  if k not in {"path", "commit"}}} for key in sorted(citations)],
               "committed_and_archived_inputs": store.all_pins()}
    return deck, claims, figures, sources, store


def validate_claim_slide_coverage(claims: dict[str, Any]) -> None:
    inherited = [row for row in claims["claims"] if "origin_claim_id" in row]
    require(len(inherited) == len(CURRENT_CLAIM_SLIDES)
            and {row["id"] for row in inherited} == set(CURRENT_CLAIM_SLIDES),
            "Inherited claim set changed")
    for row in inherited:
        require(row["slide_ids"] == CURRENT_CLAIM_SLIDES[row["id"]],
                f"Claim slide mapping changed: {row['id']}")


def products(deck: dict[str, Any], claims: dict[str, Any], figures: dict[str, Any], sources: dict[str, Any]) -> dict[str, str]:
    validate_claim_slide_coverage(claims)
    narrative = case.text_sources(deck)
    narrative["outline.md"] = narrative["outline.md"].replace("8 December 2026", "12 December 2026").replace(
        "nine introduction → figure → results sequences. Editorial duration: 30–40 minutes.",
        "ten introduction → figure → results sequences. Editorial duration: about 30 minutes.")
    narrative["slides.md"] = narrative["slides.md"].replace("Generated from build_deck.py", f"Generated from {BUILDER}")
    values = {"deck.json": deck, "claims.json": claims, "sources.json": sources,
              "figures.json": {"schema": "protstruct_rehearsal_figures_v1", "source_commit": SOURCE_COMMIT,
                               "palette": base.PALETTE, "figures": [figures[key] for key in sorted(figures)]}}
    return {**{name: json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
               for name, value in values.items()}, **narrative}


def generated_sources(expected: dict[str, str], *, write: bool) -> None:
    require(set(expected) == set(GENERATED), "Generated source list changed")
    for name, value in expected.items():
        path = HERE / name
        if write:
            path.write_text(value, encoding="utf-8")
        else:
            require(path.is_file() and path.read_text(encoding="utf-8") == value,
                    f"Generated source drift: {name}; run --write-sources")


def verify_rehearsal_panels(figures: dict[str, Any]) -> None:
    """Verify the published copies, separately from the released source pins."""
    for fid in (f"fig{i:02d}" for i in range(1, 10)):
        raw = base.repository_path(f"{PACKAGE}/rendered/figures/{fid}.png").read_bytes()
        require(base.sha256(raw) == figures[fid]["released_panel"]["sha256"],
                f"Rehearsal panel changed: {fid}")


def draw_baseline(summary: dict[str, Any], plt: Any) -> Any:
    c = base.Canvas(plt, base.FIGURE_SIZE)
    c.text("title", "Recovered files and their historical references", (45, 18, 1574, 60), 27, weight="bold")
    columns = (("Case", 45, 240), ("PDB model", 310, 270), ("MTZ data", 605, 320),
               ("Structural CIF", 950, 310), ("Validation XML", 1285, 334))
    for label, x, width in columns:
        c.text("header-" + label, label, (x, 110, width, 62), 23, weight="bold")
    for index, row in enumerate(summary["rows"]):
        y = 205 + 125 * index
        c.rectangle((35, y - 12, 1594, 110), base.PANEL)
        c.text(f"case-{index}", f"{row['case_id']} · {row['matched']}/4", (45, y, 240, 90), 26, weight="bold")
        for role, (_, x, width) in zip(("model", "mtz", "cif", "validation_xml"), columns[1:], strict=True):
            matched = row["roles"][role]["historical_identity_match"]
            c.text(f"cell-{index}-{role}", "Exact match" if matched else "Later Round 8\nMTZ version",
                   (x, y + 6, width, 90), 23, base.INK if matched else base.ACCENT,
                   "normal" if matched else "bold")
    c.text("scope", "Missing: the MTZ hash before column stripping and historical refined endpoints.",
           (45, 590, 1574, 75), 23, base.ACCENT, "bold")
    return c


class RehearsalCanvas(base.Canvas):
    """Keep released slide layout, updating only the visible edition date."""

    def text(self, label: str, text: str, box: Any, fontsize: float = 24,
             color: str = base.INK, weight: str = "normal") -> float:
        if label == "identity":
            text = text.replace("2026-12-08", "2026-12-12")
        return super().text(label, text, box, fontsize, color, weight)


def export(deck: dict[str, Any], figures: dict[str, Any], store: Any,
           output: str, slide_id: str | None) -> dict[str, Any]:
    out = base.repository_path(output, must_exist=False)
    require(output.startswith(PACKAGE + "/") or output.startswith(".temp/"), "Output outside rehearsal package/.temp")
    require(not out.exists(), "Output must be a fresh directory")
    selected = [row for row in deck["slides"] if slide_id is None or row["id"] == slide_id]
    require(bool(selected), f"Unknown slide {slide_id}")
    matplotlib, plt, PdfPages, Image = base.render_dependencies()
    out.mkdir(parents=True, exist_ok=False)
    (out / "figures").mkdir()
    (out / "slides").mkdir()
    paths, figure_receipts = {}, []
    for fid in sorted({row["figure_id"] for row in selected if row["kind"] == "figure"}):
        figure = figures[fid]
        path = out / "figures" / f"{fid}.png"
        if fid == "fig10":
            canvas = draw_baseline(figure["summary"], plt)
            receipt = base.save_canvas(canvas, path, Image)
            plt.close(canvas.fig)
        else:
            pin = figure["released_panel"]
            path.write_bytes(store.read(pin["path"], pin["commit"], pin["sha256"]))
            with Image.open(path) as source:
                rgb = source.convert("RGB")
                receipt = {"sha256": pin["sha256"], "pixel_sha256": base.sha256(rgb.tobytes()),
                           "dimensions_px": list(rgb.size), "layout_bounds": None,
                           "layout_scope": "Exact released panel copy; current slide image bounds measured."}
        paths[fid] = path
        figure_receipts.append({**figure, **receipt, "file": path.relative_to(out).as_posix()})
    slide_receipts, slide_paths = [], []
    fixed = datetime(2026, 12, 12, tzinfo=timezone.utc)
    original_canvas = base.Canvas
    try:
        base.Canvas = RehearsalCanvas
        with PdfPages(out / "presentation.pdf", metadata={"Title": deck["title"], "Author": "protstruct_review",
                      "Creator": BUILDER, "CreationDate": fixed, "ModDate": fixed}) as pdf:
            for row in selected:
                number = int(row["id"][1:])
                canvas = base.render_slide(row, number, len(deck["slides"]), paths, plt, Image)
                path = out / "slides" / f"{number:02d}_{row['id']}.png"
                receipt = base.save_canvas(canvas, path, Image)
                slide_receipts.append({**receipt, "id": row["id"], "number": number,
                                       "kind": row["kind"], "file": path.relative_to(out).as_posix()})
                slide_paths.append(path)
                pdf.attach_note(row["notes"])
                pdf.savefig(canvas.fig, dpi=base.DPI, facecolor=base.BG)
                plt.close(canvas.fig)
    finally:
        base.Canvas = original_canvas
    notes = [f"# {deck['title']} — 12 December 2026", "", "About 30 minutes; sources retain their own measurement dates.", ""]
    for row in selected:
        notes += [f"## {row['id']} — {row['title_general']}", "", row["notes"], ""]
        notes += [f"- {s['id']}: `{s['path']}` · {s['locator']} · origin `{s['commit']}` · SHA-256 `{store.pin(s['path'], s['commit'])['sha256']}`" for s in row["sources"]]
        notes.append("")
    (out / "notes.md").write_text("\n".join(notes), encoding="utf-8")
    base.write_json(out / "figures_manifest.json", {"schema": "protstruct_rehearsal_rendered_figures_v1",
                    "source_commit": SOURCE_COMMIT, "palette": base.PALETTE, "figures": figure_receipts})
    authored = [f"{PACKAGE}/{name}" for name in (*GENERATED, "README.md", "questions.md", "sources/source-index.json")] + [BUILDER]
    manifest = {"schema": "protstruct_rehearsal_render_v1", "source_commit": SOURCE_COMMIT, "date": deck["date"],
                "mode": "canary" if slide_id else "full", "deck_slide_count": 38, "slide_count": len(selected),
                "deck_slide_ids": [row["id"] for row in deck["slides"]], "slide_ids": [row["id"] for row in selected],
                "slides": slide_receipts, "canvas_logical_px": list(base.SLIDE_SIZE), "render_scale": base.SCALE,
                "inputs": {"authoring": [{"path": path, "sha256": base.sha256((ROOT / path).read_bytes())} for path in authored],
                           "committed_and_archived_sources": store.all_pins()},
                "runtime": base.runtime_receipt(matplotlib, Image),
                "pdf": base.file_receipt(out / "presentation.pdf", out),
                "contact_sheet": base.contact_sheet(slide_paths, out / "contact_sheet.png", Image),
                "sidecars": [base.file_receipt(out / name, out) for name in ("notes.md", "figures_manifest.json")],
                "layout_check": "Actual text/image bounds and overlap checked; copied panel internals retain released layout.",
                "human_visual_review_required": True, "human_visual_review_recorded": False,
                "determinism_scope": "Fixed sources and layout; cross-platform rasterizer/font versions can affect new pixels."}
    base.write_json(out / "render_manifest.json", manifest)
    return manifest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write-sources", action="store_true")
    parser.add_argument("--check-only", action="store_true")
    parser.add_argument("--output", default=f"{PACKAGE}/rendered")
    parser.add_argument("--slide", help="One actual revised slide; S18 is the new identity-matrix canary")
    args = parser.parse_args(argv)
    try:
        require(not (args.write_sources and (args.check_only or args.slide)), "Source writing is a separate operation")
        require(not (args.check_only and args.slide), "Check-only does not render")
        deck, claims, figures, sources, store = prepare()
        generated_sources(products(deck, claims, figures, sources), write=args.write_sources)
        if args.check_only:
            verify_rehearsal_panels(figures)
        if args.write_sources or args.check_only:
            print(f"{'Generated' if args.write_sources else 'Verified'} 38 slides, 10 figures, {len(claims['claims'])} claim rows.")
            return 0
        manifest = export(deck, figures, store, args.output, args.slide)
        print(f"Exported {manifest['slide_count']} / 38 slides to {args.output}; final-size visual review required.")
        return 0
    except (DeckError, OSError, KeyError, TypeError, json.JSONDecodeError) as error:
        print(f"Rehearsal deck failed: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
