"""Two-EOH decision controls using the pinned transport, real decoder and inert Python children."""
from contextlib import redirect_stdout
from dataclasses import replace
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from adhoc import reduce_pair28 as pair28
from test_reduce_native_capture import Fixture


def events(a2_choice="high 0 0 0 1", a1_choice="high 0 1 1 1", returned=2):
    a1, a2 = b" A   1 EOH O   ".hex(), b" A   2 EOH O   ".hex()
    observer = pair28.parity.observer
    status = int(returned == 0)
    return [
        f"header reduce-native-v1 {observer.REVISION} {observer.observer_map_sha256()} {{pid}}",
        "route 1 explicit {dictionary[path_hex]}", "input {input_bytes} {input_sha256}", "models 1",
        "db_open {dictionary[path_hex]} {dictionary[device]} {dictionary[inode]} {dictionary[bytes]}",
        "db_index {dictionary[bytes]} {dictionary[sha256]} 39488 39488", "db_parse 454f48 9 9",
        "lookup parsed 454f48", "plan dictionary 454f48 6", "lookup cached 454f48", "plan dictionary 454f48 6",
        "gate 2 2 1 2", "eligible 2 2", "inventory 0 1", "group 0 0 ", f"group 1 2 {a2},{a1}",
        "begin 0 0 ", "local 0 singles 0", f"begin 1 2 {a2},{a1}", "initialized", "problems 1 0",
        "problem penalty", "network eliminated", "network_return 0",
        f"choice 1 {a2} {a2_choice}", f"choice 1 {a1} {a1_choice}",
        f"local 1 completed {returned}", f"fold 1 {returned} {status}", f"optimizer_return {status} {returned}",
        "output 1 {stdout_bytes} {stdout_sha256}", f"normal_return_site {status}", f"main_after_output {status}",
    ]


class PairTests(unittest.TestCase):
    def setUp(self):
        scratch = pair28.ROOT / ".temp"
        scratch.mkdir(exist_ok=True)
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory(dir=scratch)))
        self.fixture = Fixture(self.root)
        self.enterContext(self.fixture.fixtures_as_images())

    def attempt(self, name, *, stock=None, observer=None):
        self.enterContext(patch.object(pair28, "DEST", self.root / name))
        common = dict(report_metadata=False, output=pair28.PDB.read())
        images = (self.fixture.program("stock", **(common | (stock or {}))),
                  self.fixture.program("observer", **(common | dict(events=events()) | (observer or {}))))
        pair = tuple(replace(r, dictionary=self.fixture.dictionary, reduce=image)
                     for r, image in zip(pair28.requests(), images, strict=True))
        plan = pair28.plan(pair)
        anchor = pair28.native._sha(pair28.native._json(plan))
        with patch.object(pair28, "requests", return_value=pair), \
                patch.object(pair28.parity, "preflight", return_value=b"fixture receipt") as check:
            result, digest = pair28.execute(anchor)
        check.assert_called_once_with(pair, [r.sha256() for r in pair])
        raw = (pair28.DEST / "result.json").read_bytes()
        self.assertEqual(digest, pair28.native._sha(raw))
        self.assertEqual(result, json.loads(raw))
        return result

    def test_plan_binds_one_fabricated_pair_and_two_builds(self):
        with patch.object(sys, "argv", ["driver", "--plan"]), redirect_stdout(io.StringIO()) as out, \
                patch("subprocess.Popen", side_effect=AssertionError("plan launched a child")):
            self.assertEqual(pair28.main(), 0)
        plan = json.loads(out.getvalue())["plan"]
        self.assertEqual(plan["protocol"], "reduce-pair28/2")
        self.assertEqual(pair28.DEST, pair28.ROOT.parent / "observer-evidence/pair28")
        self.assertEqual(plan["canary"], pair28.PDB.record())
        self.assertEqual([r["pins"]["reduce"]["sha256"] for r in plan["requests"]],
                         [r.reduce.sha256 for r in pair28.parity.requests()])
        stock, observed = plan["requests"]
        self.assertEqual(stock["pins"]["dictionary"], observed["pins"]["dictionary"])
        self.assertEqual(stock["pins"]["input"], observed["pins"]["input"])
        for request in plan["requests"]:
            call, = request["calls"]
            self.assertEqual(call["argv"][1:], ["-quiet", "-build", "-DB", stock["pins"]["dictionary"]["path"],
                                                str(pair28.DEST / "canary.pdb")])
            self.assertEqual(call["expected_native_status"], 0)
            self.assertEqual((request["timeout_seconds"], request["term_grace_seconds"]), (30, 1))
        lines = pair28.PDB.read().splitlines()
        self.assertEqual(lines[-1], b"END")
        self.assertEqual([(r[:6], r[12:16].strip(), r[17:26]) for r in lines[:-1]],
                         [(b"HETATM", atom, b"EOH A   " + number)
                          for number in (b"1", b"2") for atom in (b"C1", b"C2", b"O")])
        with self.assertRaisesRegex(ValueError, "parent plan pin"):
            pair28.execute("0" * 64)

    def test_two_high_resolution_nondefault_assignments_qualify_at_paired_zero(self):
        result = self.attempt("donors")
        self.assertTrue(result["qualified"], result["refusals"])
        self.assertEqual((result["outcome"], result["observer_state"]), ("qualified", "completed"))
        self.assertEqual(result["comparison"], dict(native_status_stock_observer=[0, 0], argv_tail_equal=True,
                                                    stdout_equal=True, stderr_equal=True))
        for name, digest in result["artifacts_sha256"].items():
            path = pair28.DEST / name
            self.assertEqual(pair28.native._sha(path.read_bytes()), digest)
            self.assertEqual(path.stat().st_mode & 0o222, 0)
        with self.assertRaisesRegex(ValueError, "already exists"):
            pair28.fresh_destination()

    def test_failed_stock_capture_ends_attempt(self):
        for name, options in (("status1", dict(status=1)), ("status2", dict(status=2)),
                              ("stderr", dict(stderr=b"dictionary invalid")),
                              ("stdout", dict(output=b"END\n")), ("replaced", dict(replace_stream="stdout.bin"))):
            with self.subTest(name=name):
                result = self.attempt(name, stock=options)
                self.assertEqual((result["outcome"], result["observer_state"]), ("refused", None))
                self.assertFalse((pair28.DEST / "observer").exists())
                self.assertEqual(result["comparison"], dict(native_status_stock_observer=[options.get("status", 0), None],
                                                            argv_tail_equal=None, stdout_equal=None, stderr_equal=None))
                for path in ("stock/01-build/result.json", "stock/result.json"):
                    self.assertIn(path, result["artifacts_sha256"])
                    self.assertFalse(json.loads((pair28.DEST / path).read_bytes())["complete"])

    def test_stock_inventory_fault_stops_before_observer(self):
        write = pair28.native._write
        for name in ("summary", "extra"):
            def corrupt(path, raw):
                if path == pair28.DEST / "stock/result.json":
                    if name == "summary":
                        raw = raw.replace(b'"complete": true', b'"complete": false')
                    else:
                        (path.parent / "01-build/work/unregistered").touch()
                write(path, raw)

            with self.subTest(name=name), patch.object(pair28.native, "_write", side_effect=corrupt):
                result = self.attempt(name)
                self.assertEqual(result["outcome"], "refused")
                self.assertFalse((pair28.DEST / "observer").exists())

    def test_unreachable_assignments_refused_even_at_paired_zero(self):
        for name, invalid in (
            ("former-positive", events("low 0 0 0 0", "low 1 1 1 1", 1)),
            ("low-only", events(a2_choice="low 0 0 0 1")),
            ("default-only", events(a1_choice="high 0 1 1 0", returned=1)),
            ("high-index", events(a2_choice="high 0 20 20 1")),
        ):
            with self.subTest(name=name):
                result = self.attempt(name, observer=dict(events=invalid))
                self.assertEqual((result["outcome"], result["observer_state"]), ("refused", None))
                self.assertIn("two high-resolution nondefault donor assignments", result["refusals"][0])
                self.assertEqual(result["comparison"]["native_status_stock_observer"], [0, 0])

    def test_incomplete_contradictory_or_foreign_trace_remains_unclassified(self):
        rows = events()
        for name, invalid in (("late", rows[:-1]), ("fold", [r.replace("fold 1 2 0", "fold 1 1 0") for r in rows]),
                              ("member", [r.replace(b" A   2 EOH O   ".hex(), "ff") for r in rows]),
                              ("index", [r.replace("39488", "39487") for r in rows]),
                              ("plans", [r.replace("454f48 6", "454f48 5") for r in rows]),
                              ("enumerated", [r.replace("network eliminated", "network enumerated") for r in rows])):
            with self.subTest(name=name):
                result = self.attempt(name, observer=dict(events=invalid))
                self.assertEqual((result["outcome"], result["observer_state"]), ("refused", None))
                self.assertIn("observer/01-build/work/reduce-events.tsv", result["artifacts_sha256"])

    def test_matching_zero_waits_still_require_a_clique(self):
        rows = events()
        a, b = b" A   1 EOH O   ".hex(), b" A   2 EOH O   ".hex()
        rows[rows.index("inventory 0 1"):rows.index("optimizer_return 0 2")] = [
            "inventory 2 0", f"group 0 2 {a},{b}", f"begin 0 2 {a},{b}",
            f"choice 0 {a} high 0 0 0 1", f"choice 0 {b} high 0 1 1 1", "local 0 singles 2",
        ]
        result = self.attempt("singles", observer=dict(events=rows))
        self.assertEqual(result["outcome"], "refused")
        self.assertIn("expected one two-mover clique", result["refusals"][0])
        self.assertEqual(result["comparison"]["native_status_stock_observer"], [0, 0])

    def test_status_or_descriptor_mismatch_refuses_even_with_closed_trace(self):
        for name, change in (("status", dict(status=1, events=events("high 0 0 0 0", "high 0 1 1 0", 0))),
                             ("stderr", dict(stderr=b"\n")),
                             ("stdout", dict(output=pair28.PDB.read()[:-1])),
                             ("replaced", dict(replace_stream="stdout.bin"))):
            with self.subTest(name=name):
                result = self.attempt(name, observer=change)
                self.assertEqual((result["outcome"], result["observer_state"]), ("refused", None))
                if name == "replaced":
                    self.assertTrue(result["comparison"]["stdout_equal"])
                    self.assertIn("observer/01-build/descriptor-stdout.bin", result["artifacts_sha256"])
                elif name == "status":
                    self.assertEqual(result["comparison"]["native_status_stock_observer"], [0, 1])
                    self.assertIn("observer/01-build/work/reduce-events.tsv", result["artifacts_sha256"])
                else:
                    self.assertFalse(result["comparison"][name + "_equal"])


if __name__ == "__main__":
    unittest.main()
