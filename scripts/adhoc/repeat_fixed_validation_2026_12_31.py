"""Diagnose #2188 with the synthetic test module, 2026-12-31.

Run the existing suite repeatedly in-process. Write a fresh JSONL stream with
the fixture digest and diagnostics for failures before temporary files expire.
Never read the real study data or change the driver's numerical contract.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import test_fixed_validation as suite  # noqa: E402
from adhoc.fixed_fixture_diagnostics_2026_12_31 import checkpoint, redact  # noqa: E402


class Diagnostics(unittest.TestResult):
    def __init__(self):
        super().__init__()
        self.events = []

    def record(self, test, error, label=None):
        root = getattr(test, "root", None)

        event = {"test": label or test.id(), "error": error[0].__name__,
                 "message": str(error[1]), "outputs": {}}
        if isinstance(test, suite.TestBundle) and root is not None:
            event["expected"] = getattr(test, "receipt", {}).get("fit_k_b_ks_bs")
            paths = {p.parent for name in ("report.json", "diagnostics.json")
                     for p in root.glob("*/" + name)}
            for path in sorted(paths):
                _, summary = checkpoint(path)
                event["outputs"][path.name] = summary
        self.events.append(redact(event, str(root)) if root else event)

    def addSubTest(self, test, subtest, err):
        if err is not None:
            self.record(test, err, subtest.id())
        super().addSubTest(test, subtest, err)

    def addFailure(self, test, err):
        self.record(test, err)
        super().addFailure(test, err)

    def addError(self, test, err):
        self.record(test, err)
        super().addError(test, err)


def historical_guard():
    """Read the pinned test module on stdin and exercise the new assertion."""
    source = sys.stdin.buffer.read()
    if sha256(source).hexdigest() != "ff0a68a5a999371757bdee4e27efeee2c69d82f936e0ce5f35e511da18c1b1b3":
        raise ValueError("supply the unmodified #2188 baseline")
    ns = {"__name__": "historical", "__file__": suite.__file__}
    exec(compile(source, "historical_fixture", "exec"), ns)
    result = Diagnostics()
    with patch.object(suite.TestBundle, "bundle_fixture", ns["TestBundle"].bundle_fixture):
        suite.TestBundle("test_default_only_preflights_and_fresh_outputs_are_deterministic").run(result)
    if result.errors or len(result.failures) != 1:
        raise AssertionError("expected exactly one assertion failure")
    message = result.failures[0][1]
    if "assert_array_equal(amplitude, expected.astype" not in message or "Arrays are not equal" not in message:
        raise AssertionError(message)
    if result.events[0]["outputs"]["first"]["status"] != "complete":
        raise AssertionError("failure before the comparison")
    print("Old fixture rejected at the forward-amplitude assertion after successful original fit")


def early_exit_guard():
    """The driver's own rejection must retain both snapshots (#2215)."""
    real = suite.check.candidate.fit
    calls = 0

    def mismatch(*args):
        nonlocal calls
        params = real(*args)
        calls += 1
        if calls == 2:
            params[0] += 1.
        return params

    result = Diagnostics()
    with patch.object(suite.check.candidate, "fit", new=mismatch):
        suite.TestBundle("test_default_only_preflights_and_fresh_outputs_are_deterministic").run(result)
    if calls != 2 or result.errors or len(result.failures) != 1 or len(result.events) != 1:
        raise AssertionError("expected exactly one original-fit rejection")
    event, = result.events
    report = event["outputs"]["first"]
    target, actual = event["expected"], report["original"]
    if (report["stage"] != "original" or not target or not actual
            or len(target) != 4 or len(actual) != 4 or target == actual
            or not all(s in event["message"] for s in (
                "stage=original", f"target={target} original={actual}", "same_fit_inputs=True",
                f"NumPy {suite.np.__version__}", f"SciPy {suite.check.scipy.__version__}",
                "strides, address modulo 64) [[", "], [("))):
        raise AssertionError("lost fit context on early exit")
    print("An early rejection kept the input comparison and fit context")


def diagnostic_guard():
    """Deliberate failures must survive cleanup with their context and no local path."""
    for root in ("o'brien", "tail\\", 'café"\\probe', "o'brien\\café"):
        source = json.dumps({"p": root})
        target = json.dumps({"p": "<fixture>"})
        error = str(FileNotFoundError(2, "missing", root + "/x"))
        for render in (repr, json.dumps, lambda v: repr(json.dumps(v))):
            if "<fixture>/x" not in redact(render(error), root):
                raise AssertionError("nested file error leaked a quoted path")
        if (redact(repr(source), root) != repr(target)
                or redact(repr(root), root) != repr(root)[0] + "<fixture>" + repr(root)[-1]):
            raise AssertionError("quoted path survived redaction")

    class Probe(suite.TestBundle):
        def runTest(self):
            # Exercise both Unicode and characters that JSON must escape (#2207).
            self.root = self.root / 'café"\\probe'
            self.root.mkdir()
            out = self.root / "probe"
            out.mkdir()
            self.receipt = {"fit_k_b_ks_bs": [2., 4., .32, 24.]}
            original = {"fit_k_b_ks_bs": [1., 4., .32, 24.], "reproduces_candidate": False}
            (out / "report.json").write_text(json.dumps({
                "status": "failed", "stage": "original", "fits": {"original": original}}))
            (out / "diagnostics.json").write_text(json.dumps({"failure": str(self.root)}))
            with self.subTest(case="success"):
                pass
            with self.subTest(case="identity"):
                self.fail("bad input " + str(self.root))
            (out / "diagnostics.json").write_text("{")
            other = self.root / "partial"
            other.mkdir()
            (other / "diagnostics.json").write_text(json.dumps({"failure": "saved"}))
            self.fail("repeat mismatch " + repr(str(self.root)))

    case = Probe()
    result = Diagnostics()
    case.run(result)
    if case.root.exists() or len(result.failures) != 2 or len(result.events) != 2:
        raise AssertionError("missing failure or cleanup")
    sub, ordinary = json.loads(json.dumps(result.events, allow_nan=False))

    # Search decoded strings so JSON escapes cannot conceal a leaked path.
    def strings(value):
        if isinstance(value, dict):
            yield from value.keys()
            yield from strings(list(value.values()))
        elif isinstance(value, list):
            for item in value:
                yield from strings(item)
        elif isinstance(value, str):
            yield value

    if (any(str(case.root) in s for s in strings([sub, ordinary])) or "identity" not in sub["test"]
            or sub["message"] != "bad input <fixture>"
            or sub["outputs"]["probe"]["failure"] != "<fixture>"
            or ordinary["message"] != "repeat mismatch " + repr("<fixture>")
            or ordinary["outputs"]["probe"]["stage"] != "original"
            or ordinary["outputs"]["probe"]["unreadable"] != {"diagnostics.json": "JSONDecodeError"}
            or ordinary["outputs"]["partial"]["failure"] != "saved"
            or ordinary["outputs"]["partial"]["unreadable"] != {"report.json": "FileNotFoundError"}):
        raise AssertionError("incomplete failure context or path leak")
    for entry in (sub, ordinary):
        probe = entry["outputs"]["probe"]
        if (entry["expected"] != [2., 4., .32, 24.] or probe["original"] != [1., 4., .32, 24.]
                or probe["reproduces"] is not False):
            raise AssertionError("incorrect solver evidence")
    print("Both negative controls preserved redacted evidence across cleanup")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--count", type=int, default=1)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--check-guard", action="store_true")
    parser.add_argument("--plan", action="store_true")
    args = parser.parse_args()
    if args.check_guard:
        if args.output or args.plan:
            parser.error("use --check-guard alone")
        diagnostic_guard()
        early_exit_guard()
        historical_guard()
        return 0
    if not args.output or not 1 <= args.count <= 200 or args.output.exists() or not args.output.parent.is_dir():
        parser.error("use 1–200 repetitions and a new output in an existing directory")
    source = sha256(Path(suite.__file__).read_bytes()).hexdigest()
    print(source, args.count, args.output.name)
    if args.plan:
        return 0
    failed = 0
    with args.output.open("x") as out:
        for i in range(args.count):
            result = Diagnostics()
            unittest.defaultTestLoader.loadTestsFromModule(suite).run(result)
            if not result.testsRun or result.skipped:
                raise RuntimeError("incomplete test suite")
            row = dict(iteration=i + 1, tests=result.testsRun, failures=result.events,
                       passed=result.wasSuccessful(), fixture_sha256=source)
            print(json.dumps(row, sort_keys=True, allow_nan=False), file=out, flush=True)
            failed += int(not row["passed"])
    records = [json.loads(line) for line in args.output.read_text().splitlines()]
    if len(records) != args.count or sum(not r["passed"] for r in records) != failed:
        raise ValueError("incomplete result stream")
    print(len(records), "iterations,", failed, "failed")
    return int(failed > 0)


if __name__ == "__main__":
    raise SystemExit(main())
