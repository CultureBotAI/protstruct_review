"""Hermetic qualification controls using inert Python children and the actual trace decoder."""
from contextlib import redirect_stdout
from dataclasses import replace
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from adhoc import reduce_parity28 as parity
from test_reduce_native_capture import Fixture


def events():
    oxygen = b" A   1 EOH O   ".hex()
    return [
        f"header reduce-native-v1 {parity.observer.REVISION} {parity.observer.observer_map_sha256()} {{pid}}",
        "route 1 explicit {dictionary[path_hex]}", "input {input_bytes} {input_sha256}", "models 1",
        "db_open {dictionary[path_hex]} {dictionary[device]} {dictionary[inode]} {dictionary[bytes]}",
        "db_index {dictionary[bytes]} {dictionary[sha256]} 39488 39488", "db_parse 454f48 9 9",
        "lookup parsed 454f48", "plan dictionary 454f48 6", "gate 1 1 1 1", "eligible 1 1",
        "inventory 1 0", f"group 0 1 {oxygen}", f"begin 0 1 {oxygen}",
        f"choice 0 {oxygen} low 0 0 0 0", "local 0 singles 0",
        "optimizer_return 0 0", "output 1 {stdout_bytes} {stdout_sha256}", "normal_return_site 0",
        "main_after_output 0",
    ]


class ParityTests(unittest.TestCase):
    def setUp(self):
        scratch = parity.ROOT / ".temp"
        scratch.mkdir(exist_ok=True)
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory(dir=scratch)))
        self.enterContext(patch.object(parity, "DEST", self.root / "parity28"))
        self.fixture = Fixture(self.root)
        self.enterContext(self.fixture.fixtures_as_images())

    def pair(self, stock=None, observed=None):
        options = {"report_metadata": False, "output": parity.PDB.read()}
        images = (self.fixture.program("stock", **(options | (stock or {}))),
                  self.fixture.program("observer", **(options | {"events": events()} | (observed or {}))))
        return tuple(replace(r, reduce=image, dictionary=self.fixture.dictionary)
                     for r, image in zip(parity.requests(), images, strict=True))

    def run_pair(self, pair):
        registration = parity.plan(pair)
        anchor = parity.observer.sha256(parity.native._json(registration))
        with patch.object(parity, "preflight", return_value=b'{"test_only":true}\n'):
            result, digest = parity.execute(pair, registration, anchor)
        raw = (parity.DEST / "result.json").read_bytes()
        self.assertEqual(digest, parity.observer.sha256(raw))
        self.assertEqual(result, json.loads(raw))
        return result

    def test_free_default_plan_and_parent_pin(self):
        out = io.StringIO()
        with patch.object(sys, "argv", ["driver"]), redirect_stdout(out), \
                patch("subprocess.Popen", side_effect=AssertionError("plan launched a child")):
            self.assertEqual(parity.main(), 0)
        plan = json.loads(out.getvalue())["plan"]
        stock, observed = plan["requests"]
        a, b = [r["calls"][0]["argv"] for r in (stock, observed)]
        self.assertNotEqual(a[0], b[0])
        self.assertEqual(a[1:], ["-quiet", "-build", "-DB", stock["pins"]["dictionary"]["path"],
                                 str(parity.DEST / "canary.pdb")])
        self.assertEqual(a[1:], b[1:])
        self.assertEqual(sum(len(r["calls"]) for r in (stock, observed)), 2)
        with self.assertRaisesRegex(ValueError, "parent plan pin"):
            parity.execute(parity.requests(), plan, "0" * 64)
        self.assertFalse(parity.DEST.exists())

    def test_pair_and_independently_pinned_raw_evidence(self):
        pair = self.pair()
        result = self.run_pair(pair)
        self.assertTrue(result["qualified"], result["refusals"])
        self.assertEqual(result["comparison"], {"native_status_stock_observer": [0, 0], "argv_tail_equal": True,
                                                 "stdout_equal": True, "stderr_equal": True})
        for name, digest in result["artifacts_sha256"].items():
            path = parity.DEST / name
            self.assertEqual(parity.observer.sha256(path.read_bytes()), digest)
            self.assertEqual(path.stat().st_mode & 0o222, 0)
        for r in pair:
            directory = r.destination / "01-build"
            receipt = json.loads((directory / "result.json").read_bytes())
            self.assertEqual(receipt["effective_argv"][1:], pair[0].record()["calls"][0]["argv"][1:])
            self.assertEqual(receipt["wait"]["cleanup"]["signal_attempts"], [])
            self.assertEqual((directory / "stdin.bin").read_bytes(), b"")
        self.assertIn("observer/01-build/work/reduce-events.tsv", result["artifacts_sha256"])
        with self.assertRaisesRegex(ValueError, "already exists"):
            self.run_pair(pair)

    def test_static_pin_failure_precedes_both_children(self):
        # Production preflight against a fabricated stock tree with a substituted image.
        image = self.root / parity.IMAGE
        image.parent.mkdir(parents=True)
        image.write_bytes(b"substituted")
        with patch.object(parity.toolchain, "REDUCE", image), \
                patch.object(parity.toolchain, "REDUCE_HET_DICT", self.root / "reduce_wwPDB_het_dict.txt"), \
                patch("os.uname") as host, patch("subprocess.Popen", side_effect=AssertionError("child started")):
            host.return_value.sysname, host.return_value.machine, host.return_value.release = "Darwin", "arm64", "fixture"
            pair = parity.requests()
            registration = parity.plan(pair)
            result, _ = parity.execute(pair, registration, parity.observer.sha256(parity.native._json(registration)))
        self.assertIn("file identity mismatch", result["refusals"][0])
        self.assertFalse(result["qualified"])
        self.assertFalse(pair[0].destination.exists())
        self.assertFalse(pair[1].destination.exists())

    def test_nonzero_stock_with_coordinates_stops_before_observer(self):
        result = self.run_pair(self.pair(stock={"status": 1}))
        self.assertFalse(result["qualified"])
        self.assertEqual(result["comparison"]["native_status_stock_observer"], [1, None])
        self.assertIsNone(result["comparison"]["stdout_equal"])
        self.assertEqual((parity.DEST / "stock/01-build/stdout.bin").read_bytes(), parity.PDB.read())
        self.assertFalse((parity.DEST / "observer").exists())

    def test_timeout_retains_wait_and_stops(self):
        stock, observed = self.pair(stock={"hang": True})
        result = self.run_pair((replace(stock, timeout=0.3, terminate_grace=0.15), observed))
        wait = json.loads((stock.destination / "01-build/result.json").read_bytes())["wait"]
        self.assertTrue(wait["timed_out"])
        self.assertTrue(wait["cleanup"]["group_absent_verified"])
        self.assertFalse(result["qualified"])
        self.assertFalse(observed.destination.exists())

    def test_stderr_and_stdout_compare_exact_unmodified_bytes(self):
        for label, change in (("stderr", {"stderr": b"one final LF\n"}), ("stdout", {"output": parity.PDB.read()[:-1]})):
            with self.subTest(label=label), patch.object(parity, "DEST", self.root / label):
                result = self.run_pair(self.pair(observed=change))
                self.assertFalse(result["qualified"])
                self.assertEqual(result["comparison"]["native_status_stock_observer"], [0, 0])
                self.assertFalse(result["comparison"][label + "_equal"])

    def test_trace_counts_closure_and_wait(self):
        counts = [row.replace("454f48 6", "454f48 5") for row in events()]
        foreign = [row.replace(b" A   1 EOH O   ".hex(), "01") for row in events()]
        for label, options in (("count", {"events": counts}), ("member", {"events": foreign}),
                               ("closure", {"events": events()[:-1]}), ("status", {"status": 1})):
            with self.subTest(label=label), patch.object(parity, "DEST", self.root / label):
                result = self.run_pair(self.pair(observed=options))
                self.assertFalse(result["qualified"])
                self.assertEqual(result["comparison"]["native_status_stock_observer"], [0, options.get("status", 0)])
                self.assertTrue(result["comparison"]["stdout_equal"])
                self.assertTrue(result["comparison"]["stderr_equal"])
                self.assertIn("observer/01-build/work/reduce-events.tsv", result["artifacts_sha256"])
                transport = json.loads((parity.DEST / "observer/result.json").read_bytes())
                self.assertEqual(transport["complete"], label in ("count", "member"))

    def test_stock_evidence_changed_during_observer_capture(self):
        original_check = parity.check_canary

        def change_stock(witness):
            original_check(witness)
            (parity.DEST / "stock/request.json").write_bytes(b"{}\n")

        with patch.object(parity, "check_canary", side_effect=change_stock):
            result = self.run_pair(self.pair())
        self.assertFalse(result["qualified"])
        self.assertIn("final evidence inventory", result["refusals"][0])


if __name__ == "__main__":
    unittest.main()
