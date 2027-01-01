"""Check #2194 records or replay from local partner files, 2026-12-31.

Read the public matched-reflection audit and optionally the pinned archive.
Print the evidence table and run synthetic denominator and membership checks.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import unittest

import gemmi

import matched_reflections_2026_12_31 as audit

DATA = audit.RESEARCH / "data/matched_reflections_2026-12-31"


def verify_record(pid, match, record):
    require = audit.require
    require(record["id"] == pid and record["membership_crosscheck"] == "matched", "identity")
    require(record["inputs"] == {pid + s: match["sha256"][pid + s] for s in (".cif", "-sf.cif")},
            "source digest")
    prior = match["reflections"]
    status = record["status_counts"]
    masks = record["by_usability"]
    require(record["rows"] == prior["rows"] == sum(status.values()), "raw count")
    require({s: sum(parts.values()) for s, parts in masks.items()} == status, "status counts")
    for column in record["independent_columns"].values():
        actual = Counter()
        for item in column:
            actual[item["status"]] += item["rows"]
        require(actual == status, "code totals")
    for code, name in audit.PARTITIONS.items():
        part = record["partitions"][name]
        require(status[code] == part["raw_count"], "raw partition")
        require(prior[name] == part["count"] == masks[code]["usable"] ==
                sum(part["amplitude_signs"].values()), "usable partition")
        if status[code] == prior[name]:
            require(part["raw_sha256"] == part["usable_sha256"], "unchanged membership")
    rejected = record["rejected_free"]
    require(len({r["row"] for r in rejected}) == len(rejected), "duplicate rejection")
    why = Counter()
    for row in rejected:
        require(1 <= row["row"] <= record["rows"], "rejected row index")
        reason = audit.reason(audit.number(row["F"]), audit.number(row["sigma"]))
        require(reason != "usable" and row["reason"] == reason, "rejection reason")
        why[reason] += 1
    require(dict(why, usable=prior["free"]) == masks["f"], "omission totals")
    header = match["partner"]["header_free_count"]
    require(record["gap"] == audit.free_gap(header, status["f"], prior["free"]), "free-row gap")
    require(record["gap"]["usable_minus_header"] == prior["delta"], "signed difference")


def verify(cache):
    panel = audit.panel()
    require = audit.require
    require({p.stem for p in DATA.glob("*.json")} == set(panel), "record coverage")
    print("Partner | SF rows | Raw work | Usable work | Raw free | Usable free | Header | Other")
    for pid, match in panel.items():
        path = DATA / (pid + ".json")
        record = json.loads(path.read_bytes())
        verify_record(pid, match, record)
        if cache is not None:
            actual = audit.audit(pid, match, cache)
            encoded = (json.dumps(actual, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()
            require(path.read_bytes() == encoded, f"{pid} replay drift")
        p, q = record["partitions"]["work"], record["partitions"]["free"]
        header = record["gap"]["header"]
        print(pid, record["rows"], p["raw_count"], p["count"], q["raw_count"], q["count"],
              "unknown" if header is None else header, record["rows"] - p["raw_count"] - q["raw_count"],
              sep=" | ")


class Accounting(unittest.TestCase):
    cell = gemmi.UnitCell(12, 12, 12, 90, 90, 90)

    def synthetic(self, extra=""):
        tags = "".join("_refln." + tag + "\n" for tag in audit.LABELS + ["pdbx_r_free_flag"])
        raw = ("data_demo\nloop_\n" + tags +
               "1 0 0 o 0 1 0\n-1 0 0 f -1 1 1\n0 0 0 f 0 0 1\n"
               "2 0 0 f ? . 1\n3 0 0 x 10 1 1\n4 0 0 ? 5 2 ?\n" + extra).encode()
        block = gemmi.cif.read_string(raw).sole_block()
        return raw, audit.split(block, self.cell, 2., 12.)

    def test_signed_and_missing(self):
        raw, (accepted, marked, report) = self.synthetic()
        self.assertEqual(accepted, {"f": [(-1, 0, 0)], "o": [(1, 0, 0)]})
        self.assertEqual((accepted, marked), audit.independent(raw))
        self.assertEqual(report["by_usability"]["f"],
                         {"usable": 1, "nonpositive_sigma": 1, "invalid_F+invalid_sigma": 1})
        self.assertEqual(report["raw_origin_rows"], 1)
        self.assertEqual(report["partitions"]["work"]["amplitude_signs"], {"zero": 1})
        self.assertEqual(report["partitions"]["free"]["amplitude_signs"], {"negative": 1})
        self.assertEqual(report["status_counts"], {"f": 3, "o": 1, "x": 1, "?": 1})
        codes, = report["independent_columns"].values()
        self.assertIn({"status": "x", "code": "1", "rows": 1}, codes)

    def test_duplicate_and_overlap(self):
        for extra in ("-1 0 0 f 3 1 1\n", "-1 0 0 o 3 1 1\n", "0 0 0 f 0 1 1\n"):
            with self.assertRaises(ValueError):
                self.synthetic(extra)
        _, (_, _, report) = self.synthetic("-1 0 0 o 4 ? 0\n")
        self.assertEqual((report["raw_repeat_rows"], report["raw_work_free_overlap"]), (1, 1))

    def test_missing_header_and_gap(self):
        self.assertEqual(audit.free_gap(None, 2, 1),
                         dict(header=None, raw_minus_header=None,
                              usable_minus_raw=-1, usable_minus_header=None))
        self.assertEqual(audit.free_gap(1500, 1391, 1390),
                         dict(header=1500, raw_minus_header=-109,
                              usable_minus_raw=-1, usable_minus_header=-110))

    def test_wrong_signed_gap_cannot_pass(self):
        match = audit.panel()["3KOI"]
        record = json.loads((DATA / "3KOI.json").read_bytes())
        record["gap"].update(usable_minus_raw=-110, raw_minus_header=0)
        with self.assertRaisesRegex(ValueError, "free-row gap"):
            verify_record("3KOI", match, record)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path)
    args = parser.parse_args()
    verify(args.cache)
    unittest.main(argv=["verify_matched_reflections"])
