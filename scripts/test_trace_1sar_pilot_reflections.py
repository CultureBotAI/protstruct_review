#!/usr/bin/env python3
"""Hermetic MTZ snapshot regressions and exact retained 1SAR row-trace replay."""

from contextlib import redirect_stdout
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

import gemmi
import numpy as np


REPO = Path(__file__).resolve().parent.parent
HELPER = REPO / "scripts/adhoc/trace_1sar_pilot_reflections.py"
SPEC = importlib.util.spec_from_file_location("trace_1sar_pilot_reflections", HELPER)
assert SPEC is not None and SPEC.loader is not None
trace = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(trace)
RETAINED = (REPO / "ref/research/data/phenix_reporting_pilot_2026_12_09"
            / "reflection-row-trace.json")
SELECTED = ("F-obs", "SIGF-obs", "R-free-flags")


def digest(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def write_owned_mtz(path: Path, map_coefficient: float) -> None:
    """Two synthetic rows; only an unselected map coefficient may vary."""
    mtz = gemmi.Mtz(with_base=True)
    mtz.spacegroup = gemmi.find_spacegroup_by_name("P 1")
    mtz.set_cell_for_all(gemmi.UnitCell(10, 20, 30, 90, 90, 90))
    mtz.add_dataset("owned_snapshot_regression")
    for label, kind in zip((*SELECTED, "2FOFCWT"), ("F", "Q", "I", "F"), strict=True):
        mtz.add_column(label, kind)
    mtz.set_data(np.asarray([
        [1, 0, 0, 10, 2, 0, map_coefficient],
        [2, 0, 0, 20, 3, 1, 7.5],
    ], dtype=np.float32))
    mtz.write_to_file(str(path))


class TracePilotReflectionsTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory(prefix="protstruct-trace-snapshot-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.path = self.root / "owned.mtz"
        write_owned_mtz(self.path, 12.5)
        self.original = self.path.read_bytes()
        self.sha256 = digest(self.original)

    def test_verified_real_mtz_preserves_all_reported_columns(self) -> None:
        self.assertEqual(trace.table(self.path, self.sha256), {
            (1, 0, 0): {"F-obs": 10.0, "SIGF-obs": 2.0,
                        "R-free-flags": 0.0, "2FOFCWT": 12.5},
            (2, 0, 0): {"F-obs": 20.0, "SIGF-obs": 3.0,
                        "R-free-flags": 1.0, "2FOFCWT": 7.5},
        })
        self.assertEqual(self.path.read_bytes(), self.original)

    def test_wrong_digest_refuses_before_gemmi_parse(self) -> None:
        with mock.patch.object(trace.gemmi, "read_mtz_file") as parse:
            with self.assertRaisesRegex(ValueError, r"^unexpected retained file: owned\.mtz$"):
                trace.table(self.path, "0" * 64)
        parse.assert_not_called()
        self.assertEqual(self.path.read_bytes(), self.original)

    def test_path_replacement_after_verified_read_cannot_change_reported_cells(self) -> None:
        replacement = self.root / "replacement.mtz"
        write_owned_mtz(replacement, 99.0)
        replacement_bytes = replacement.read_bytes()
        self.assertNotEqual(digest(replacement_bytes), self.sha256)
        read_bytes = Path.read_bytes
        verified_reads = []

        def replace_after_read(path: Path) -> bytes:
            raw = read_bytes(path)
            if path == self.path:
                self.assertEqual(raw, self.original)
                verified_reads.append(raw)
                replacement.replace(self.path)
            return raw

        # Gemmi remains real: the old helper reopens the replaced pathname after
        # validating the bytes returned here. No retained scientific file changes.
        with mock.patch.object(Path, "read_bytes", replace_after_read):
            rows = trace.table(self.path, self.sha256)

        self.assertEqual(verified_reads, [self.original])
        self.assertEqual(self.path.read_bytes(), replacement_bytes)
        self.assertEqual(tuple(rows[(1, 0, 0)][label] for label in SELECTED), (10.0, 2.0, 0.0))
        self.assertEqual(rows[(1, 0, 0)]["2FOFCWT"], 12.5)

    def test_committed_row_trace_replays_byte_for_byte_without_mutation(self) -> None:
        manifest_path = trace.ATTEMPT / "manifest.json"
        paths = (manifest_path, trace.ATTEMPT / "original.mtz",
                 trace.ATTEMPT / "jobs/refine/work/reporting_pilot_001.mtz", RETAINED)
        before = {path: digest(path.read_bytes()) for path in paths}
        expected = RETAINED.read_bytes()
        self.assertEqual(gemmi.__version__, json.loads(expected)["gemmi_version"])
        output = io.StringIO()
        with redirect_stdout(output):
            trace.main()
        self.assertEqual(output.getvalue().encode("utf-8"), expected)
        self.assertEqual({path: digest(path.read_bytes()) for path in paths}, before)
        audit = json.loads(manifest_path.read_bytes())["report"]["reflection_retention"]["audit"]
        self.assertEqual(audit["audit_status"], "not_preserved")


if __name__ == "__main__":
    unittest.main()
