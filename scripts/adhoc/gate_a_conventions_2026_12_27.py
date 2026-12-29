"""DQ08/DC6 development candidate for #1048, 2026-12-27.

The multiplicity family and missing-outcome handling are unselected examples
for scientific review. The fixtures exercise arithmetic without calibration.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from math import isfinite

import phenix_stage4_stats as stats
from phenix_stage3_evaluators import CHANNEL_GEMMI_BINWISE_RESCALED, CHANNEL_PHENIX_MODEL_VS_DATA


EVALUATORS = (CHANNEL_PHENIX_MODEL_VS_DATA, CHANNEL_GEMMI_BINWISE_RESCALED)
CONTRASTS = tuple(
    (c["candidate_arm_id"], c["reference_arm_id"]) for c in stats.GATE_A_PRIMARY_CONTRASTS
)
TESTS = {
    "clean_null": ("difference", "ni", "equivalence", "stability"),
    "perturbation_recovery": ("difference", "ni", "equivalence"),
}
SIDES = {
    "difference": "two_sided",
    "ni": "lower_tail",
    "equivalence": "two_one_sided",
    "stability": "lower_tail",
}
# In this example the unit of multiplicity is one physical hypothesis in one unpooled domain.
SLOTS = tuple(
    (evaluator, track, candidate, reference, test)
    for evaluator in EVALUATORS
    for track, tests in TESTS.items()
    for candidate, reference in CONTRASTS
    for test in tests
)


def adjust_family(raw_p):
    """One Holm family on a common .05 scale. None retains an unavailable slot."""
    if set(raw_p) != set(SLOTS):
        raise ValueError("Every prespecified Gate A slot must appear exactly once")
    inputs = {}
    for slot in SLOTS:
        p = raw_p[slot]
        if p is not None and (type(p) not in (float, int) or not 0 <= p <= 1):
            raise ValueError(f"Invalid raw p for {slot}")
        multiplier = 1 if SIDES[slot[-1]] == "two_sided" else 2
        inputs[".".join(slot)] = 1.0 if p is None else min(1.0, multiplier * p)
    holm = stats.holm_bonferroni_adjustment(
        family_id="gate_a_physical_v1",
        declared_member_ids=list(inputs),
        raw_p_values=inputs,
        alpha=stats.U08_ALPHA_TWO_SIDED,
        hypothesis_side=stats.HOLM_HYPOTHESIS_SIDE_TWO_SIDED,
    )
    return {
        slot: {
            "side": SIDES[slot[-1]],
            "raw_p": raw_p[slot],
            "holm_input": inputs[".".join(slot)],
            "adjusted_common_scale": holm["adjusted_p_values_by_member_id"][".".join(slot)],
            "rejected": holm["by_member_id"][".".join(slot)]["reject_null"],
        }
        for slot in SLOTS
    }


def ordinal_ranks(panel):
    return stats.rank_scheduled_arms(
        panel,
        analysis_gate=stats.ANALYSIS_GATE_A_COMPUTATIONAL,
        tie_group_policy=stats.TIE_GROUP_POLICY_COMPLETE_LINKAGE_MAX_SPAN,
    )


def _signed_tails(deltas, boundary):
    """Use only the subset-sum arithmetic on centered physical differences."""
    distribution = stats._compute_zsplit_exact_wilcoxon_dp([d - boundary for d in deltas])
    if not distribution["available"]:
        return {"lower": None, "upper": None, "two_sided": None}
    observed = distribution["observed_positive_doubled_sum_s"]
    counts = distribution["subset_sum_counts"]
    total = distribution["total_sign_count"]
    return {
        "lower": sum(n for s, n in counts.items() if int(s) <= observed) / total,
        "upper": sum(n for s, n in counts.items() if int(s) >= observed) / total,
        "two_sided": distribution["p_value"],
    }


def _paired_spline(resolutions, deltas):
    knots = stats.U08_NATURAL_CUBIC_SPLINE_KNOTS_ANGSTROM
    for lo, hi in zip(knots, knots[1:]):
        count = sum(lo <= x < hi or x == hi == knots[-1] for x in resolutions)
        if count < 2:
            return "insufficient_interval_support", None
    convention = stats.NATURAL_CUBIC_SPLINE_CONVENTION_CARDINAL_6KNOT_V1
    try:
        fit = stats.fit_synthetic_natural_cubic_spline_basis_projection(
            resolutions, deltas, spline_convention=convention,
        )
    except ValueError as exc:
        if "rank-deficient" not in str(exc):
            raise
        # Stage 4 uses the same projection error for rank loss and poor conditioning.
        basis = stats.natural_cubic_spline_basis(resolutions, spline_convention=convention)
        if basis["design_matrix_full_column_rank"]:
            return "ill_conditioned", None
        return "rank_deficient", None
    return "available", fit


def paired_analysis(panel, candidate, reference):
    """Compute one synthetic paired response per scheduled target in a single block."""
    if (candidate, reference) not in CONTRASTS:
        raise ValueError("Expected a primary Gate A arm pair")
    summary = stats.tier_stratified_clustered_bca_bootstrap(
        domain=stats.NUMERICAL_PAIRED_DELTA_R_FREE_DOMAIN,
        panel=panel, analysis_gate=stats.ANALYSIS_GATE_A_COMPUTATIONAL,
        candidate_arm_id=candidate, reference_arm_id=reference, seed=1048,
        missing_outcome_convention=stats.BCA_MISSING_OUTCOME_CONVENTION_REQUIRE_ALL_COMPLETED,
    )
    domain = summary["analysis_domain"]
    track, evaluator = domain["study_track_id"], domain["evaluator_id"]
    if (track not in TESTS or evaluator not in EVALUATORS
            or domain["workflow_track_id"] != "comparative_6arm" or domain["cell_id"] is not None):
        raise ValueError("Outside the prespecified Gate A family")
    block = (evaluator, track, candidate, reference)
    p = dict.fromkeys(TESTS[track])
    spline = ("missing_pairs", None)
    if summary["completed_contrast_pair_count"] == summary["scheduled_contrast_pair_count"]:
        resolutions = {t["target_id"]: t["d_min"] for t in panel["targets"]}
        x, deltas = [], []
        for tier in summary["tiers"]:
            for cluster in tier["clusters"]:
                (delta,) = cluster["raw_values"]
                deltas.append(delta)
                x.append(resolutions[cluster["target_id"]])
        p["difference"] = _signed_tails(deltas, 0)["two_sided"]
        low, high = stats.U03_EQUIVALENCE_BOUNDS
        tails = {m: _signed_tails(deltas, m) for m in {low, high, stats.U03_NON_INFERIORITY_MARGIN}}
        p["ni"] = tails[stats.U03_NON_INFERIORITY_MARGIN]["lower"]
        components = (tails[low]["upper"], tails[high]["lower"])
        if None not in components:
            p["equivalence"] = max(components)
        if track == "clean_null":
            p["stability"] = _signed_tails(deltas, stats.U03_CLEAN_NULL_UPPER_97_5_CI_MAX)["lower"]
        spline = _paired_spline(x, deltas)
    return {
        "block": block, "targets": panel["targets"], "summary": summary, "spline": spline,
        "raw_p": {(*block, test): value for test, value in p.items()},
    }


CHANNELS = (
    "standardized_probe.clashscore", "as_output_probe.clashscore",
    "phenix_cdl.bond_rmsd", "phenix_cdl.angle_rmsd",
    "gemmi_clibd_mon.bond_rmsd", "gemmi_clibd_mon.angle_rmsd",
    "gemmi_clibd_mon.bond_rmsz", "gemmi_clibd_mon.angle_rmsz", "rama_out_percent",
)


@dataclass(frozen=True)
class Reading:
    value: float
    members: tuple[str, ...]


def _valid_members(members):
    return (isinstance(members, tuple) and bool(members)
            and all(isinstance(key, str) and key.strip() for key in members)
            and len(set(members)) == len(members))


def geometry_findings(targets, candidate, reference, expected, readings):
    """Check one synthetic comparison against an independently supplied population plan.

    Keys are (target, channel, population). Readings use the same keys and
    carry separate start, candidate and reference measurements.
    """
    required = {(t, c, "full") for t in targets for c in CHANNELS}
    if not required or not required.issubset(expected):
        raise ValueError("Population plan omits a scheduled target or required channel")
    if any(t not in targets or c not in CHANNELS or not pop for t, c, pop in expected):
        raise ValueError("Invalid target, channel or population in plan")
    if readings.keys() - expected.keys():
        raise ValueError("Observed geometry outside population plan")
    full_members = {(t, c): set(expected[t, c, "full"]) for t, c, _ in required
                    if _valid_members(expected[t, c, "full"])}
    findings = {}
    for key, members in expected.items():
        stages = readings.get(key, {})
        if key[:2] not in full_members or not _valid_members(members):
            findings[key] = "undefined_population"
            continue
        if key[2] != "full" and not full_members[key[:2]].issuperset(members):
            findings[key] = "outside_full_population"
            continue
        if not isinstance(stages, Mapping) or stages.keys() != {"start", candidate, reference}:
            findings[key] = "missing_or_undefined"
            continue
        for row in stages.values():
            if (not isinstance(row, Reading) or not _valid_members(row.members)
                    or set(row.members) != set(members)
                    or type(row.value) not in (float, int) or not isfinite(row.value)
                    or row.value < 0 or (key[1] == "rama_out_percent" and row.value > 100)):
                findings[key] = "incomplete_or_incommensurable"
                break
        else:
            start, a, b = (stages[role].value for role in ("start", candidate, reference))
            if max(a, b) > start or a > b:
                findings[key] = "regression"
    return findings


def superiority_findings(pairs, raw_p, expected, readings):
    """Screen one track and arm contrast across both co-primary evaluators."""
    if len(pairs) != len(EVALUATORS) or {p["block"][0] for p in pairs} != set(EVALUATORS):
        raise ValueError("Both co-primary evaluators are required exactly once")
    first = pairs[0]
    track, candidate, reference = first["block"][1:]
    family = adjust_family(raw_p)
    problems = {}
    for pair in pairs:
        block = pair["block"]
        if pair["targets"] != first["targets"] or block[1:] != (track, candidate, reference):
            raise ValueError("Evaluators must share the scheduled targets, track and contrast")
        if any(raw_p[s] != p for s, p in pair["raw_p"].items()):
            raise ValueError("Holm slots and paired result disagree")
        summary = pair["summary"]
        reasons = []
        if not family[(*block, "difference")]["rejected"]:
            reasons.append("holm_difference")
        if not summary["available"]:
            reasons.append("unavailable_interval")
        elif not summary["ci_low"] < summary["ci_high"]:
            reasons.append("degenerate_interval")
        else:
            if not summary["point_estimate"] <= stats.U03_SUPERIORITY_POINT_ESTIMATE_MAX:
                reasons.append("point_estimate")
            if not summary["upper_97_5_ci_bound"] < stats.U03_SUPERIORITY_UPPER_97_5_CI_EXCLUSIVE_MAX:
                reasons.append("upper_bound")
        if reasons:
            problems[block[0]] = reasons
    targets = tuple(t["target_id"] for t in first["targets"])
    geometry = geometry_findings(targets, candidate, reference, expected, readings)
    return problems, geometry
