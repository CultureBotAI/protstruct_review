"""Recount the retained macOS diagnostics for #2206, #2208 and #2213, 2027-01-01.

Read only the synthetic records. Other workers need not reproduce the drift.
"""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
import unittest

import numpy as np

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS / "adhoc"))
import fit_buffers_2027_01_01 as buffers  # noqa: E402
import fit_repeat_2027_01_01 as repeat  # noqa: E402
import fit_trace_2027_01_01 as trace  # noqa: E402
import fit_vector_2027_01_01 as vector  # noqa: E402

DATA = SCRIPTS.parent / "ref/research/data/fit_trace_2027-01-01"
HOSTS = ("m5", "hosted")
PINS = {
    "hosted/first-layout.json": "578fa91c32b2e5b998766066b347f70e5ab2ba304b89049d2823838f9a74f2df",
    "hosted/layouts.json": "d167a0632819b0b3763c3fd9892b1cc4c60b58493a9c5b5caffce4b06985191a",
    "hosted/one.jsonl": "c2d45f00d989d72c58b912bc15949f35b22539f899b2c413f325ff2b5a862445",
    "hosted/repeat-one.json": "f2fe139339590c03b67360c5d539706ca7f63069f725165bf52fc267b6a7e6ee",
    "hosted/repeat-rest.json": "fd121e4f18187b1697e61be29cf905cda6b87ecdb68f1e1f5ac789e9d139a72c",
    "hosted/rest.jsonl": "1fddcbdd9a639fe3dd67c85d3748ac4543b44a75cf22799e955fa6339837b600",
    "m5/first-layout.json": "e36bb800c0ba2e36dba9397310c09607fcb2d7bdd58e471286c765503aeda43a",
    "m5/layouts.json": "f88d88a8e7ab9b36e5a1b7d8baed7a210d2cbf393a38208738e87fe417e89030",
    "m5/one.jsonl": "4a439d946f5f78e17a886ba8678d6283c1e82a1a254369fdf8d6fc9b0a938a4a",
    "m5/repeat-one.json": "9bad0f1d126aae1e397b4406978720bcc6889325fe06d20ff9e63f618b7a96a6",
    "m5/repeat-rest.json": "0a3ad6362280ec53b0fbbb853106703a0fa1c03fb8d9ea59102728a80ca288f6",
    "m5/rest.jsonl": "a4f3c034f169ccc59188a61a9ab300d666047f3dcd7eaab3ea439293f544fc53",
    "m5/vector.json": "5604629b9585f2bb93691c7b3267be6ed23fd0a12e3035331da8a8e410dd0c81",
}


def read(path):
    return json.loads(path.read_bytes())


class TestRecords(unittest.TestCase):
    def test_files(self):
        for name, pin in PINS.items():
            self.assertEqual(sha256((DATA / name).read_bytes()).hexdigest(), pin, name)
        self.assertEqual(vector.RECORD, PINS["hosted/repeat-rest.json"])

    def test_observations(self):
        for host in HOSTS:
            paths = [DATA / host / f for f in ("one.jsonl", "rest.jsonl")]
            result = trace.summarize(paths)
            self.assertEqual(result["observations"], 20)
            self.assertEqual(result["context"]["arch"], "arm64")
            self.assertEqual(result["context"]["numpy"], "1.26.4")
            self.assertEqual(result["pairs"], {
                "free": {"equal": 400}, "repeat_original": {"equal": 200},
                "repeat_free": {"equal": 200}, "receipt": {"equal": 20},
                "withheld": {"equal": 20}, "unchanged": {"equal": 20},
                "changed_work": {"work": 20},
            })
            passes = {"pass/pass": 20}
            holdout = {"pass/pass": 16, "fail/pass": 4} if host == "hosted" else passes
            self.assertEqual(result["plain_traced"],
                             {"schedule": passes, "receipt": passes, "holdout": holdout})
            for path in paths:
                for line in path.read_text().splitlines():
                    status = json.loads(line)["plain"]["holdout"]
                    self.assertEqual(status["failures"], 0 if status["passed"] else 6)

    def linked_pair(self, host, first, rest):
        start = read(DATA / host / first)
        series = read(DATA / host / rest)
        self.assertEqual(series["canary"], PINS[f"{host}/{first}"])
        self.assertEqual(start["context"], series["context"])
        return start, series

    def test_work_only(self):
        target = read(buffers.TARGET)
        failures = {f"{mode} / {field}" for mode in ("unchanged repeat", "perturbed")
                    for field in ("parameters", "predictions_sha256", "work metrics")}
        for host in HOSTS:
            first, rest = self.linked_pair(host, "repeat-one.json", "repeat-rest.json")
            counts = Counter()
            for record, n in ((first, 1), (rest, 127)):
                self.assertEqual(record["inputs"], target["inputs"])
                counts.update(repeat.summary(record, n)["differences"])
            blocks = first["blocks"] + rest["blocks"]
            self.assertEqual([b["offset"] for b in blocks], list(range(0, 2048, 16)))
            failed = [b["failed"] for b in blocks if b["failed"]]
            self.assertEqual(len(failed), 3 if host == "hosted" else 0)
            for fields in failed:
                self.assertCountEqual(fields, failures)
            expected = {"fit_same": 29, "fit_moved": 32, "prediction_moved": 4}
            self.assertEqual(counts, expected if host == "hosted" else {})
        location = target["first"]["prediction_moved"]
        self.assertEqual(location["block"], 11)
        self.assertEqual(location["max_abs"], 2.0 ** -49)

    def test_whole_vectors(self):
        target = read(buffers.TARGET)
        reference = target["reference"]["prediction_same"]
        self.assertEqual(reference, target["reference"]["prediction_moved"])
        alternatives = [r["different"]["prediction_moved"] for r in target["blocks"]
                        if "prediction_moved" in r["different"]]
        self.assertEqual(len(alternatives), 4)
        self.assertEqual(len(set(alternatives)), 1)
        self.assertNotEqual(reference, alternatives[0])
        variants = read(DATA / "m5/vector.json")
        self.assertEqual(set(variants), {f"{mode}_{op}" for mode in ("one", "python")
                                         for op in ("atomic_exp", "solvent_exp", "magnitude")})
        for key, value in variants.items():
            expected = (dict(changed=17, match="alternative", sha256=alternatives[0])
                        if key == "python_magnitude" else dict(changed=0, match="reference", sha256=reference))
            self.assertEqual(value, expected)

    def test_layouts(self):
        self.assertEqual(list(buffers.GAPS), list(range(0, 641, 8)))
        for host in HOSTS:
            first, rest = self.linked_pair(host, "first-layout.json", "layouts.json")
            self.assertEqual(first["target"], vector.RECORD)
            self.assertEqual(rest["target"], vector.RECORD)
            self.assertEqual(first["layouts"], {"0_before": ["alternative"]})
            expected = {f"{a}_{s}": [[0, 0, "alternative"], [8, 640, "reference"]]
                        for a in (0, 16) for s in ("before", "after")}
            self.assertEqual(buffers.intervals(rest["layouts"]), expected)


class TestDiagnostics(unittest.TestCase):
    def test_one_ulp_at_each_boundary(self):
        base = trace.snapshot([1.])
        other = trace.snapshot([np.nextafter(1., 2.)])
        call = [base] * len(trace.STAGES)
        inputs = [base] * len(trace.INPUTS)
        left = (inputs, [call, call], None)
        for i, name in enumerate(trace.STAGES):
            changed = call.copy()
            changed[i] = other
            right = (inputs, [call, changed], None)
            event = trace.compare(left, right)
            self.assertEqual((event["first"], event["call"]), (name, 1))
            self.assertEqual(event["max_abs"], np.spacing(1.))
        self.assertEqual(trace.compare(left, (inputs, [call], None))["first"], "call_count")
        for i, name in enumerate(trace.INPUTS):
            changed = inputs.copy()
            changed[i] = other
            self.assertEqual(trace.compare(left, (changed, [], None))["first"], name)

    def test_repeat_metadata_and_incomplete_series(self):
        left = ([], [], {"repeat": 1})
        row = dict(repeat=2, repeat_objective_delta=0., repeat_prediction_distance=0.)
        self.assertEqual(trace.compare(left, ([], [], row))["first"], "equal")
        for key in ("repeat_objective_delta", "repeat_prediction_distance"):
            changed = {**row, key: 1e-18}
            self.assertEqual(trace.compare(left, ([], [], changed))["first"], "record")
        with self.assertRaises(ValueError):
            buffers.intervals({"0_before": ["alternative"]})
        with self.assertRaises(ValueError):
            repeat.summary(read(DATA / "m5/repeat-one.json"), 127)


if __name__ == "__main__":
    unittest.main()
