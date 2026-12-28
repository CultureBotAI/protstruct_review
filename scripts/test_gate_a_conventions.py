"""Owned synthetic boundary fixtures for the DQ08/DC6 development candidate."""

from copy import deepcopy
from math import inf, nextafter
from statistics import median
import unittest

import numpy as np
from scipy.interpolate import CubicSpline

import phenix_stage4_stats as stats
from adhoc import gate_a_conventions_2026_12_27 as gate


A, B = gate.CONTRASTS[0]
X = (0.8, 0.9, 1.09, 1.1, 1.25, 1.49, 1.5, 1.6,
     1.7, 2.4, 2.8, 2.9, 3.0, 3.2, 3.5, 3.7)


def synthetic_inputs(resolutions=X, track="perturbation_recovery", evaluator=gate.EVALUATORS[0]):
    targets = []
    for i, x in enumerate(resolutions):
        target = {"target_id": f"T{i + 1:03}", "d_min": x, "tier_id": stats.resolution_tier(x).tier_id}
        targets.append({**target, "source_sha256": stats.canonical_json_sha256(target)})
    cells = stats.build_owned_synthetic_scheduled_cells(
        targets, study_track_id=track, evaluator_id=evaluator, include_human_arm2=False,
    )
    schedule = {
        "schema": stats.STAGE4_SCHEDULE_SCHEMA, "synthetic": True,
        "synthetic_origin": stats.OWNED_SYNTHETIC_ORIGIN, "schedule_id": "dq08_toy",
        "source_pins": {"toy": stats.canonical_json_sha256({"fixture": "dq08"})},
        "targets": targets, "scheduled_cells": cells,
    }
    observations = []
    for cell in cells:
        x = cell["d_min"]
        baseline = 0.002 * x
        value = baseline + (0.001 * x - 0.008 if cell["arm_id"] == A else 0)
        observations.append({**cell, "delta_r_free": value, "status_code": stats.COMPLETED_STATUS_CODE})
    return schedule, observations


def admit(schedule, rows):
    return stats.validate_scheduled_panel(schedule, [
        {**row, "observation_sha256": stats.canonical_json_sha256(row)} for row in rows
    ])


def geometry_fixture(targets):
    expected = {(t, c, "full"): (f"{t}.{c}.1", f"{t}.{c}.2")
                for t in targets for c in gate.CHANNELS}
    target, channel = targets[-1], "as_output_probe.clashscore"
    expected[target, channel, "site"] = expected[target, channel, "full"][:1]
    readings = {
        key: {role: gate.Reading(1.0, members[::-1]) for role in ("start", A, B)}
        for key, members in expected.items()
    }
    return expected, readings


class TestGateAConventions(unittest.TestCase):
    def test_fixed_holm_family_and_unavailable_slots(self):
        self.assertEqual(len(set(gate.SLOTS)), 56)
        self.assertEqual({s[:2] for s in gate.SLOTS},
                         {(e, t) for e in gate.EVALUATORS for t in gate.TESTS})
        self.assertEqual({s[2:4] for s in gate.SLOTS}, {
            (a, b) for a in ("1a", "1b") for b in ("3b-plus-readyset", "3b-refine-only")
        })
        slot = gate.SLOTS[0]
        raw = dict.fromkeys(reversed(gate.SLOTS))
        raw[slot] = 0.001
        family = gate.adjust_family(raw)
        self.assertEqual(list(family), list(gate.SLOTS))
        self.assertAlmostEqual(family[slot]["adjusted_common_scale"], 0.056)
        self.assertFalse(family[slot]["rejected"])
        self.assertEqual(family[gate.SLOTS[-1]]["holm_input"], 1)
        self.assertIsNone(family[gate.SLOTS[-1]]["raw_p"])
        for malformed in ({slot: 0.001}, {**raw, "extra": 0}, {**raw, slot: float("nan")}):
            with self.assertRaises(ValueError):
                gate.adjust_family(malformed)

    def test_holm_sidedness_and_inclusive_boundary(self):
        for test, side, boundary in (("difference", "two_sided", .05),
                                     ("ni", "lower_tail", .025),
                                     ("stability", "lower_tail", .025),
                                     ("equivalence", "two_one_sided", .025)):
            slot = next(s for s in gate.SLOTS if s[-1] == test)
            for p, rejected in ((boundary, True), (nextafter(boundary, inf), False)):
                with self.subTest(test=test, p=p):
                    raw = dict.fromkeys(gate.SLOTS, 0.0)
                    raw[slot] = p
                    last = gate.adjust_family(raw)[slot]
                    self.assertEqual((last["side"], last["rejected"]), (side, rejected))

    def test_physical_signed_tails_against_eight_sign_assignments(self):
        # Doubled nonzero weights 5,5,8 give subset sums 0,5,5,8,10,13,13,18.
        values = [0.375, 0.5, 0.625, 0.25]
        self.assertEqual(gate._signed_tails(values, 0.5),
                         {"lower": 3/8, "upper": 7/8, "two_sided": 6/8})
        self.assertTrue(all(p is None for p in gate._signed_tails([0.5] * 4, 0.5).values()))

    def test_five_arm_span_boundary_chains_and_failures(self):
        schedule, rows = synthetic_inputs((1.5,))
        arms = list(stats.GATE_A_RANK_ARM_IDS)
        for step, expected in ((1e-6, [1.5, 1.5, 3]), (nextafter(1e-6, inf), [1, 2.5, 2.5])):
            values = dict(zip(arms[:3], (0, step, step + 0.75e-6), strict=True))
            for row in rows:
                value = values.get(row["arm_id"])
                row.update(delta_r_free=value, status_code=(stats.COMPLETED_STATUS_CODE
                           if value is not None else "FAIL_PROCESS_CRASH_OR_NONZERO_EXIT"))
            for ordering in (rows, rows[::-1]):
                ranks = gate.ordinal_ranks(admit(schedule, ordering))
                block = ranks["blocks"][0]
                self.assertEqual([block["ranks_by_arm"][a] for a in arms], [*expected, 4.5, 4.5])
                self.assertIsNone(block["numerical_delta_r_free_by_arm"][arms[-1]])
                ledger = ranks["analysis_gate_subset_ledger"]
                self.assertEqual(ledger["overall"]["scheduled_count"], 5)
                self.assertEqual(ledger["by_tier_and_arm"]["T3"][arms[-1]]["failed_count"], 1)
                self.assertEqual(set(ledger["overall"]["status_code_counts"]), set(stats.U08_STATUS_CODES))
        for row in rows:
            row.update(status_code="FAIL_PROCESS_CRASH_OR_NONZERO_EXIT", delta_r_free=None)
        panel = admit(schedule, rows)
        ranks = gate.ordinal_ranks(panel)
        self.assertEqual(list(ranks["blocks"][0]["ranks_by_arm"].values()), [3] * 5)
        friedman = stats.friedman_full_denominator(
            ranks, panel=panel, method_convention=stats.FRIEDMAN_METHOD_TIE_CORRECTED_CHI2)
        self.assertFalse(friedman["available"])

    def test_incomplete_pair_never_enters_numerical_inference(self):
        schedule, rows = synthetic_inputs()
        row = next(r for r in rows if r["arm_id"] == B)
        row.update(status_code="INCOMMENSURABLE_REFLECTION_DROP_OR_DOMAIN_CHANGE", delta_r_free=None)
        panel = admit(schedule, rows)
        ranks = gate.ordinal_ranks(panel)
        ordinal = stats.wilcoxon_signed_rank_full_denominator(
            ranks, panel=panel, candidate_arm_id=A, reference_arm_id=B,
            method_convention=stats.WILCOXON_METHOD_ZSPLIT_EXACT_DP)
        self.assertEqual(ordinal["sample_size_n"], len(X))
        pair = gate.paired_analysis(panel, A, B)
        bca = pair["summary"]
        self.assertEqual(bca["completed_contrast_pair_count"], len(X) - 1)
        self.assertEqual(bca["scheduled_contrast_pair_count"], len(X))
        self.assertIsNone(bca["point_estimate"])
        self.assertIsNone(bca["upper_97_5_ci_bound"])
        self.assertTrue(all(p is None for p in pair["raw_p"].values()))
        self.assertEqual(pair["spline"], ("missing_pairs", None))
        with self.assertRaises(ValueError):
            gate.paired_analysis(ranks, A, B)
        with self.assertRaises(ValueError):
            admit(schedule, rows[1:])

    def test_complete_paired_response_and_basis(self):
        schedule, rows = synthetic_inputs(track="clean_null")
        next(r for r in rows if r["arm_id"] == "3a").update(
            status_code=stats.ARM3A_AUTODETECT_MISMATCH_STATUS_CODE, delta_r_free=None)
        pair = gate.paired_analysis(admit(schedule, rows[::-1]), A, B)
        bca = pair["summary"]
        self.assertTrue(bca["available"])
        self.assertEqual(bca["completed_contrast_pair_count"], len(X))
        y = [0.001 * x - 0.008 for x in X]
        walsh = [(a + b) / 2 for i, a in enumerate(y) for b in y[i:]]
        self.assertAlmostEqual(bca["point_estimate"], median(walsh), places=14)
        self.assertEqual(pair["raw_p"][(*pair["block"], "difference")], 2 / 2**len(X))
        self.assertEqual(pair["raw_p"][(*pair["block"], "ni")], 1 / 2**len(X))
        self.assertEqual(pair["raw_p"][(*pair["block"], "equivalence")], 1.0)
        self.assertEqual(pair["raw_p"][(*pair["block"], "stability")], 1 / 2**len(X))
        status, fit = pair["spline"]
        self.assertEqual(status, "available")
        knots = [0.9, 1.5, 1.7, 2.8, 3.0, 3.5]
        self.assertEqual(fit["knots_angstrom"], knots)
        for k, v in zip(knots, fit["fitted_basis_coefficients"], strict=True):
            self.assertAlmostEqual(v, 0.001 * k - 0.008, places=13)
        basis = stats.natural_cubic_spline_basis(
            [0.8, *knots, 3.7], spline_convention=stats.NATURAL_CUBIC_SPLINE_CONVENTION_CARDINAL_6KNOT_V1)
        for i in range(6):
            self.assertEqual(basis["basis_matrix"][i + 1], [float(i == j) for j in range(6)])
        for i in (0, 1, 6, 7):
            self.assertEqual(basis["second_derivative_matrix"][i], [0] * 6)
        self.assertLess(basis["max_abs_partition_of_unity_error"], 1e-12)

    def test_curved_response_and_tangent_tails(self):
        knots = (0.9, 1.5, 1.7, 2.8, 3.0, 3.5)
        heights = (0.001, -0.003, 0.002, -0.001, 0.004, 0.001)
        curve = CubicSpline(knots, heights, bc_type="natural", extrapolate=False)
        def response(x):
            boundary = min(max(x, knots[0]), knots[-1])
            return float(curve(boundary) + (x - boundary) * curve(boundary, 1))
        status, fit = gate._paired_spline(X, [response(x) for x in X])
        self.assertEqual(status, "available")
        for actual, expected in zip(fit["fitted_basis_coefficients"], heights, strict=True):
            self.assertAlmostEqual(actual, expected, places=13)

    def test_sparse_spline_refusal(self):
        x = [0.9, 1.2, 1.5, 1.51, 1.7, 2.4, 2.8, 2.9, 3.5, 3.6]
        self.assertEqual(gate._paired_spline(x, [0] * len(x)), ("insufficient_interval_support", None))

    def test_spline_refusal_distinguishes_rank_loss_from_poor_conditioning(self):
        knots = (0.9, 1.5, 1.7, 2.8, 3.0, 3.5)
        cardinal = CubicSpline(knots, np.eye(len(knots)), bc_type="natural")
        repeated = [0.9, 1.5, 1.7, 2.8, 3.5] * 2
        for x, rank, reason in (
            (repeated, 5, "rank_deficient"),
            ([*repeated[:-1], 3.5 - 1e-12], 6, "ill_conditioned"),
        ):
            with self.subTest(reason=reason):
                design = cardinal(x)
                self.assertEqual(np.linalg.matrix_rank(design), rank)
                singular_values = np.linalg.svd(design, compute_uv=False)
                self.assertLessEqual(singular_values[-1], 1e-11 * singular_values[0])
                self.assertEqual(gate._paired_spline(x, [0] * len(x)), (reason, None))

    def test_agreeing_site_readings_must_belong_to_matching_full_population(self):
        targets = ("T001", "T002")
        plan, readings = geometry_fixture(targets)
        channel = "as_output_probe.clashscore"
        site = ("T002", channel, "site")
        for foreign in (("T001", channel, "full"), ("T002", "standardized_probe.clashscore", "full")):
            with self.subTest(foreign=foreign):
                members = plan[foreign][:1]
                stages = {role: gate.Reading(1.0, members) for role in ("start", A, B)}
                findings = gate.geometry_findings(targets, A, B, plan | {site: members}, readings | {site: stages})
                self.assertEqual(findings, {site: "outside_full_population"})

    def test_zero_width_bca_retains_point_and_withholds_superiority(self):
        resolutions = (1.0,) * 4 + (1.25,) * 4 + (2.0,) * 4 + (3.0, 3.5)
        units = [-12] * 4 + [-8] * 4 + [-8] * 4 + [-7, -6]
        raw = dict.fromkeys(gate.SLOTS)
        pairs = []
        for evaluator in gate.EVALUATORS:
            schedule, rows = synthetic_inputs(resolutions, evaluator=evaluator)
            deltas = {t["target_id"]: u / 1024 for t, u in zip(schedule["targets"], units, strict=True)}
            for row in rows:
                row["delta_r_free"] = deltas[row["target_id"]] if row["arm_id"] == A else 0.0
            pair = gate.paired_analysis(admit(schedule, rows), A, B)
            pairs.append(pair)
            raw.update(pair["raw_p"])
            summary = pair["summary"]
            self.assertTrue(summary["available"])
            self.assertEqual(set(summary["delete_one_estimates_by_tier"]["T4"]), {-9.5 / 1024, -9 / 1024})
            self.assertIsNotNone(summary["acceleration_a"])
            self.assertEqual(summary["standard_error"], 0.0)
            self.assertEqual(summary["point_estimate"], -8 / 1024)
            self.assertEqual((summary["ci_low"], summary["ci_high"]), (-8 / 1024, -8 / 1024))

        family = gate.adjust_family(raw)
        for pair in pairs:
            self.assertTrue(family[(*pair["block"], "difference")]["rejected"])
        targets = [t["target_id"] for t in pairs[0]["targets"]]
        plan, readings = geometry_fixture(targets)
        self.assertEqual(gate.superiority_findings(pairs, raw, plan, readings),
                         ({e: ["degenerate_interval"] for e in gate.EVALUATORS}, {}))

    def test_superiority_requires_every_inequality_and_every_population(self):
        pairs = [gate.paired_analysis(admit(*synthetic_inputs(evaluator=e)), A, B)
                 for e in gate.EVALUATORS]
        pair, other = pairs
        targets = [t["target_id"] for t in pair["targets"]]
        expected, readings = geometry_fixture(targets)
        raw = dict.fromkeys(gate.SLOTS) | pair["raw_p"] | other["raw_p"]
        check = gate.superiority_findings
        self.assertEqual(check(pairs, raw, expected, readings), ({}, {}))
        with self.assertRaisesRegex(ValueError, "Both co-primary"):
            check([pair], raw, expected, readings)
        foreign = gate.paired_analysis(admit(*synthetic_inputs(track="clean_null",
                                        evaluator=gate.EVALUATORS[1])), A, B)
        with self.assertRaisesRegex(ValueError, "share the scheduled targets, track and contrast"):
            check([pair, foreign], raw, expected, readings)
        slot = (*pair["block"], "difference")
        for estimate, upper, problem in (
            (-.002, -1e-9, []), (nextafter(-.002, inf), -1e-9, ["point_estimate"]),
            (-.002, 0, ["upper_bound"]),
        ):
            fixture = deepcopy(pair)
            fixture["summary"].update(point_estimate=estimate, ci_high=upper, upper_97_5_ci_bound=upper)
            reasons = {slot[0]: problem} if problem else {}
            self.assertEqual(check([fixture, other], raw, expected, readings), (reasons, {}))
        denied = deepcopy(pair)
        denied["raw_p"][slot] = 0.01
        self.assertEqual(check([denied, other], raw | denied["raw_p"], expected, readings),
                         ({slot[0]: ["holm_difference"]}, {}))
        with self.assertRaisesRegex(ValueError, "Holm slots"):
            check([denied, other], raw, expected, readings)
        schedule, rows = synthetic_inputs(evaluator=gate.EVALUATORS[1])
        next(r for r in rows if r["arm_id"] == A).update(
            status_code="FAIL_UNPARSABLE_OR_MISSING_ARTIFACT", delta_r_free=None)
        incomplete = gate.paired_analysis(admit(schedule, rows), A, B)
        self.assertEqual(check([pair, incomplete], raw | incomplete["raw_p"], expected, readings),
                         ({gate.EVALUATORS[1]: ["holm_difference", "unavailable_interval"]}, {}))

        # Omit each core channel on just the last target. Other targets remain perfect.
        for channel in gate.CHANNELS:
            key = (targets[-1], channel, "full")
            subset = readings.copy()
            del subset[key]
            self.assertEqual(check(pairs, raw, expected, subset)[1], {key: "missing_or_undefined"})
            plan = expected.copy()
            del plan[key]
            with self.assertRaisesRegex(ValueError, "omits"):
                check(pairs, raw, plan, subset)
        key = (targets[-1], "as_output_probe.clashscore", "site")
        omitted = readings.copy()
        del omitted[key]
        self.assertEqual(check(pairs, raw, expected, omitted)[1], {key: "missing_or_undefined"})
        self.assertEqual(check(pairs, raw, expected | {key: ()}, readings)[1], {key: "undefined_population"})
        truncated = {role: gate.Reading(1, ("substitute",)) for role in ("start", A, B)}
        self.assertEqual(check(pairs, raw, expected, readings | {key: truncated})[1],
                         {key: "incomplete_or_incommensurable"})
        for role in ("start", A, B):
            for row in (gate.Reading(1, ("substituted",)), gate.Reading(1, ()),
                        gate.Reading(1, expected[key] * 2), gate.Reading(float("nan"), expected[key])):
                changed = readings | {key: readings[key] | {role: row}}
                self.assertEqual(check(pairs, raw, expected, changed)[1],
                                 {key: "incomplete_or_incommensurable"})
        for role, value in ((A, nextafter(1, inf)), (B, nextafter(1, inf)), (B, 0.99)):
            changed = readings | {key: readings[key] | {role: gate.Reading(value, expected[key])}}
            self.assertEqual(check(pairs, raw, expected, changed)[1], {key: "regression"})


if __name__ == "__main__":
    unittest.main()
