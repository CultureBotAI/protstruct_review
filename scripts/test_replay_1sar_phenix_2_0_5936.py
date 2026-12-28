"""Hermetic trim and payload replay against actual archived 1SAR bytes."""
from pathlib import Path
import json
import shutil
import tempfile
import unittest

from adhoc import replay_1sar_phenix_2_0_5936 as replay


class Attempt04Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        scratch = replay.ROOT / ".temp"
        scratch.mkdir(exist_ok=True)
        directory = tempfile.TemporaryDirectory(dir=scratch, prefix="attempt04-replay-")
        cls.addClassCleanup(directory.cleanup)
        cls.copy = Path(directory.name)
        for name in ("original.pdb", "manifest.json", "phenix-stock-request.json", "phenix-observer-request.json"):
            shutil.copyfile(replay.ATTEMPT / name, cls.copy / name)
        for name in ("phenix-stock", "phenix-observer", "versions"):
            shutil.copytree(replay.ATTEMPT / name, cls.copy / name, ignore=shutil.ignore_patterns("trace"))

    def refuse_edit(self, name, changed):
        path = self.copy / name
        original = path.read_bytes()
        self.assertNotEqual(original, changed)
        path.write_bytes(changed)
        try:
            with self.assertRaisesRegex(ValueError, "identity mismatch: " + name):
                replay.replay_attempt04_v1(self.copy)
            self.assertEqual(path.read_bytes(), changed)
        finally:
            path.write_bytes(original)

    def test_archived_trim_and_both_three_role_payloads(self):
        result = replay.replay_attempt04_v1()
        stock = replay.ATTEMPT / "phenix-stock"
        trim = json.loads((stock / "01-trim/result.json").read_bytes())
        self.assertEqual(result["trim_completion"], trim["completion_interpretation"])
        self.assertEqual(result["trim_completion"]["native_return_code"], 255)
        self.assertEqual(result["trim_completion"]["caller_return_code"], 0)
        self.assertIsNone(result["trim_completion"]["observed_dispatcher_exit_status"])
        self.assertTrue(result["trim_completion"]["no_hydrogen_or_deuterium"])
        self.assertEqual(result["trim_completion"]["complete_atom_count"], 1498)
        self.assertEqual(result["build_stdout"], {
            "bytes": 241520, "sha256": "1fa13de8619866b6d4dbff189cd8306d99c8e031003172c683080b4c5bf4fa28",
        })
        self.assertEqual(result["probe_stdin"], {
            "bytes": 241519, "sha256": "4202c445135d8b5e0e92c4412f5f56b8cfbcc4ac5011a6be73ce8d3abf1bf287",
        })
        self.assertEqual(result["stock_and_shared_h_roles_checked"], ["primary", "printable", "count"])
        self.assertEqual((stock / "02-build/stdout").read_bytes(), (stock / "prepared.pdb").read_bytes() + b"\n")

    def test_serialization_requires_one_final_lf_and_preserves_interior_bytes(self):
        raw = (self.copy / "phenix-stock/02-build/stdout").read_bytes()
        self.assertEqual(replay._probe_payload(raw), raw[:-1])
        for bad in (raw[:-1], raw + b"\n", raw[:-1] + b"\r\n", raw.replace(b"\n", b"\r\n", 1)):
            with self.subTest(tail=bad[-4:]), self.assertRaisesRegex(ValueError, "final LF"):
                replay._probe_payload(bad)

    def test_refuses_each_changed_probe_input(self):
        for number, role in enumerate(("primary", "printable", "count"), 3):
            for directory in (f"phenix-stock/{number:02d}-{role}", "phenix-observer/observer-" + role):
                path = directory + "/stdin"
                raw = (self.copy / path).read_bytes()
                for label, bad in (("raw stdout", raw + b"\n"), ("same length", b"X" + raw[1:])):
                    with self.subTest(path=path, edit=label):
                        self.refuse_edit(path, bad)

    def test_refuses_changes_to_original_and_raw_preparation_streams(self):
        for path in ("original.pdb", "phenix-stock/prepared.pdb", "phenix-stock/01-trim/stdin",
                     "phenix-stock/01-trim/stdout", "phenix-stock/01-trim/stderr",
                     "phenix-stock/02-build/stdin", "phenix-stock/02-build/stdout",
                     "phenix-stock/02-build/stderr"):
            with self.subTest(path=path):
                self.refuse_edit(path, (self.copy / path).read_bytes() + b"\n")

    def test_refuses_changed_trim_arguments_and_pinned_identities(self):
        path = "phenix-stock/capture.json"
        raw = (self.copy / path).read_bytes()
        trim = json.loads(raw)["calls"][0]
        witness = trim["completion_interpretation"]
        for name in ("native_executable", "dictionary", "reduce_dispatcher_source", "reduce_main_source"):
            with self.subTest(identity=name):
                self.refuse_edit(path, raw.replace(witness[name]["sha256"].encode(), b"0" * 64))
        self.refuse_edit(path, raw.replace(b'"-ALLALT"', b'"-allalt"', 1))

    def test_refuses_unexpected_status_even_with_archived_output(self):
        for directory, field, status in (
            ("phenix-stock/01-trim", "return_code", 1), ("phenix-stock/02-build", "return_code", 1),
            ("phenix-stock/02-build", "return_code", 255), ("phenix-stock/03-primary", "return_code", 255),
            ("phenix-stock/04-printable", "return_code", -9), ("phenix-stock/05-count", "return_code", 1),
            ("phenix-observer/observer-count", "returncode", 1),
        ):
            path = directory + "/result.json"
            raw = (self.copy / path).read_bytes()
            old = json.loads(raw)[field]
            with self.subTest(directory=directory, status=status):
                self.refuse_edit(path, raw.replace(f'"{field}": {old}'.encode(), f'"{field}": {status}'.encode()))

    def test_refuses_foreign_predecessor_context_and_digest(self):
        path = "phenix-observer-request.json"
        raw = (self.copy / path).read_bytes()
        self.refuse_edit(path, raw.replace(b'attempt04/phenix-stock"', b'attempt03/phenix-stock"'))
        path = "phenix-observer/observer-primary/result.json"
        raw = (self.copy / path).read_bytes()
        for before, after in ((b"phenix-stock/prepared.pdb", b"other-stock/prepared.pdb"),
                              (json.loads(raw)["stdin_sha256"].encode(), b"0" * 64)):
            with self.subTest(field=before):
                self.refuse_edit(path, raw.replace(before, after))

    def test_manifest_cannot_supply_replacement_pins(self):
        path = "manifest.json"
        raw = (self.copy / path).read_bytes()
        digest = json.loads(raw)["artifacts"]["phenix-stock/capture.json"]["sha256"]
        self.refuse_edit(path, raw.replace(digest.encode(), b"0" * 64))


if __name__ == "__main__":
    unittest.main()
