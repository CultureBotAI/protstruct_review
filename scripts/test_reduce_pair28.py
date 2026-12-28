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
from test_reduce_parity28 import events as singleton_events


def events(cause):
    oxygen, other = b" A   1 EOH O   ".hex(), b" A   2 EOH O   ".hex()
    # Same wire header, descriptor bindings and first dictionary lookup.
    prefix = singleton_events()
    rows = prefix[:prefix.index("gate 1 1 1 1")] + [
        "lookup cached 454f48", "plan dictionary 454f48 6", "gate 2 2 1 2", "eligible 2 2",
        "inventory 0 1", "group 0 0 ", f"group 1 2 {oxygen},{other}", "begin 0 0 ",
        "local 0 singles 0", f"begin 1 2 {oxygen},{other}",
    ]
    returned = -1
    if cause == "init_failed":
        rows.append(f"init_failed {other}")
    else:
        rows.extend(["initialized", "problems 1 0", "problem penalty"])
        if cause == "abandoned":
            rows.extend(["network projected_time_limit", "network_return 1"])
        else:
            returned = {"changed": 1, "zero": 0}[cause]
            rows.extend(["network eliminated", "network_return 0",
                         f"choice 1 {oxygen} low 0 0 0 0",
                         f"choice 1 {other} low {returned} {returned} {returned} {returned}"])
            cause = "completed"
    status = int(returned <= 0)
    return rows + [f"local 1 {cause} {returned}", f"fold 1 {returned} {status}",
                   f"optimizer_return {status} {max(0, returned)}", "output 1 {stdout_bytes} {stdout_sha256}",
                   f"normal_return_site {status}", f"main_after_output {status}"]


class PairTests(unittest.TestCase):
    def setUp(self):
        scratch = pair28.ROOT / ".temp"
        scratch.mkdir(exist_ok=True)
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory(dir=scratch)))
        self.fixture = Fixture(self.root)
        self.enterContext(self.fixture.fixtures_as_images())

    def attempt(self, name, cause="changed", stock=None, observer=None):
        self.enterContext(patch.object(pair28, "DEST", self.root / name))
        common = dict(report_metadata=False, output=pair28.PDB.read(), status=int(cause != "changed"))
        images = (self.fixture.program("stock", **(common | (stock or {}))),
                  self.fixture.program("observer", **(common | dict(events=events(cause)) | (observer or {}))))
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

    def test_changed_clique_qualifies_only_at_paired_zero(self):
        result = self.attempt("changed")
        self.assertTrue(result["qualified"], result["refusals"])
        self.assertEqual((result["outcome"], result["observer_state"]), ("qualified", "completed_changed"))
        self.assertEqual(result["comparison"], dict(native_status_stock_observer=[0, 0], argv_tail_equal=True,
                                                    stdout_equal=True, stderr_equal=True))
        for name, digest in result["artifacts_sha256"].items():
            path = pair28.DEST / name
            self.assertEqual(pair28.native._sha(path.read_bytes()), digest)
            self.assertEqual(path.stat().st_mode & 0o222, 0)
        with self.assertRaisesRegex(ValueError, "already exists"):
            pair28.fresh_destination()

    def test_paired_one_preserves_both_refusals_and_distinct_observer_causes(self):
        for cause, state in (("zero", "completed_zero_change"), ("init_failed", "init_failed"),
                             ("abandoned", "abandoned")):
            with self.subTest(cause=cause):
                result = self.attempt(cause, cause)
                self.assertFalse(result["qualified"])
                self.assertEqual((result["outcome"], result["observer_state"]), ("diagnostic_only", state))
                self.assertEqual(result["comparison"]["native_status_stock_observer"], [1, 1])
                self.assertEqual(result["build_refusals"], dict.fromkeys(("stock", "observer"), pair28.STATUS_ONE))
                for role in ("stock", "observer"):
                    root = pair28.DEST / role
                    call = json.loads((root / "01-build/result.json").read_bytes())
                    summary = json.loads((root / "result.json").read_bytes())
                    for receipt in (call, summary):
                        self.assertIs(receipt["complete"], False)
                        self.assertEqual(receipt["refusal"], pair28.STATUS_ONE)
                    self.assertTrue(call["wait"]["cleanup"]["group_absent_verified"])
                    self.assertEqual(call["wait"]["cleanup"]["signal_attempts"], [])
                self.assertIn("observer/01-build/work/reduce-events.tsv", result["artifacts_sha256"])

    def test_status_one_exception_requires_clean_stock_and_exact_evidence(self):
        for name, options in (("status2", dict(status=2)), ("stderr", dict(stderr=b"dictionary invalid")),
                              ("stdout", dict(output=b"END\n")), ("replaced", dict(replace_stream="stdout.bin"))):
            with self.subTest(name=name):
                result = self.attempt(name, "zero", stock=options)
                self.assertEqual(result["outcome"], "refused")
                self.assertFalse((pair28.DEST / "observer").exists())
                self.assertEqual(result["comparison"]["native_status_stock_observer"], [options.get("status", 1), None])
        write = pair28.native._write
        for name in ("summary", "extra"):
            def corrupt(path, raw):
                if path == pair28.DEST / "stock/result.json":
                    if name == "summary":
                        raw = raw.replace(b'"complete": false', b'"complete": true')
                    else:
                        (path.parent / "01-build/work/unregistered").touch()
                write(path, raw)

            with self.subTest(name=name), patch.object(pair28.native, "_write", side_effect=corrupt):
                result = self.attempt(name, "zero")
                self.assertEqual(result["outcome"], "refused")
                self.assertFalse((pair28.DEST / "observer").exists())

    def test_incomplete_contradictory_or_foreign_trace_remains_unclassified(self):
        rows = events("zero")
        for name, invalid in (("late", rows[:-1]), ("fold", [r.replace("fold 1 0 1", "fold 1 -1 1") for r in rows]),
                              ("member", [r.replace(b" A   2 EOH O   ".hex(), "ff") for r in rows])):
            with self.subTest(name=name):
                result = self.attempt(name, "zero", observer=dict(events=invalid))
                self.assertEqual((result["outcome"], result["observer_state"]), ("refused", None))
                self.assertIn("observer/01-build/work/reduce-events.tsv", result["artifacts_sha256"])

    def test_matching_zero_waits_still_require_a_clique(self):
        rows = events("changed")
        a, b = b" A   1 EOH O   ".hex(), b" A   2 EOH O   ".hex()
        rows[rows.index("inventory 0 1"):rows.index("optimizer_return 0 1")] = [
            "inventory 2 0", f"group 0 2 {a},{b}", f"begin 0 2 {a},{b}",
            f"choice 0 {a} low 0 0 0 0", f"choice 0 {b} low 1 1 1 1", "local 0 singles 1",
        ]
        result = self.attempt("singles", observer=dict(events=rows))
        self.assertEqual(result["outcome"], "refused")
        self.assertIn("expected one two-mover clique", result["refusals"][0])
        self.assertEqual(result["comparison"]["native_status_stock_observer"], [0, 0])

    def test_status_or_descriptor_mismatch_refuses_even_with_closed_trace(self):
        for name, change in (("status", dict(status=0, events=events("changed"))), ("stderr", dict(stderr=b"\n")),
                             ("stdout", dict(output=pair28.PDB.read()[:-1])),
                             ("replaced", dict(replace_stream="stdout.bin"))):
            with self.subTest(name=name):
                result = self.attempt(name, "zero", observer=change)
                self.assertEqual(result["outcome"], "refused")
                if name == "replaced":
                    self.assertTrue(result["comparison"]["stdout_equal"])
                    self.assertIn("observer/01-build/descriptor-stdout.bin", result["artifacts_sha256"])
                elif name == "status":
                    self.assertEqual(result["comparison"]["native_status_stock_observer"], [1, 0])
                else:
                    self.assertFalse(result["comparison"][name + "_equal"])


if __name__ == "__main__":
    unittest.main()
