#!/usr/bin/env python3
"""Full-gate scheduling ownership and owned tiny shell-integration controls.

The real Stage 3 suite is never executed here. These tests run the exact gate
function block with a small recording scheduler; PRIMARY separately verifies the
real scheduling canary and the complete gate.
"""

from __future__ import annotations

from collections import Counter
import json
import os
from pathlib import Path
import re
import shlex
import signal
import subprocess
import sys
import tempfile
import unittest

from adhoc import ci_scheduling as scheduling


ROOT = Path(__file__).resolve().parents[1]
GATE = ROOT / "scripts/validate.sh"
BEGIN = "# BEGIN CI TEST SCHEDULING FUNCTIONS"
END = "# END CI TEST SCHEDULING FUNCTIONS"
DIAGNOSTIC_SUITES = {
    "test_summary_coverage.py",
    "test_selection_deltas.py",
    "test_driver_thresholds.py",
}


def function_block(source: str) -> str:
    if source.count(BEGIN) != 1 or source.count(END) != 1:
        raise ValueError("exactly one bounded scheduling function block is required")
    before, after = source.split(BEGIN, 1)
    del before
    block, tail = after.split(END, 1)
    del tail
    return block


def ownership_errors(source: str, suite_names: set[str]) -> list[str]:
    """Check the gate's explicit owners against its live discovered inventory."""
    errors = []
    explicit = re.findall(
        r'^if ! run_test "\$\{REPO_ROOT\}/scripts/(test_[A-Za-z0-9_]+\.py)"',
        source,
        flags=re.MULTILINE,
    )
    if len(explicit) != len(set(explicit)):
        errors.append("duplicate explicit primary owner")
    loop_marker = 'for _suite in "${REPO_ROOT}"/scripts/test_*.py; do'
    if source.count(loop_marker) != 1:
        return errors + ["one complete discovery loop is required"]
    loop = source.split(loop_marker, 1)[1].split("\ndone", 1)[0]
    if "  esac" not in loop:
        return errors + ["discovery ownership case is absent"]
    excluded = re.findall(r"\btest_[A-Za-z0-9_]+\.py\b", loop.split("  esac", 1)[0])
    if Counter(excluded) != Counter(explicit):
        errors.append("discovery exclusions must equal explicit primary owners once each")
    if not set(explicit) <= suite_names:
        errors.append("explicit owner names an absent suite")
    owned = Counter(explicit)
    owned.update(suite_names - set(excluded))
    if owned != Counter({name: 1 for name in suite_names}):
        errors.append("every discovered suite must have exactly one primary owner")
    if 'if ! run_test "${_suite}"; then' not in loop:
        errors.append("discovered suites must use the timing wrapper")
    if '[[ -f "${_suite}" ]] || fail' not in loop:
        errors.append("unreadable or unmatched discovery must fail")
    if '[[ "${_discovered_test_count}" -gt 0 ]] || fail' not in source:
        errors.append("empty discovery must fail")
    if re.search(
        r'^\s*(?:if ! )?"\$\{PYTHON\}" "\$\{REPO_ROOT\}/scripts/test_[^\n]+',
        source,
        flags=re.MULTILINE,
    ) or 'if ! "${PYTHON}" "${_suite}"' in source:
        errors.append("a primary or diagnostic suite bypasses the scheduler")
    diagnostics = re.findall(
        r'^\s+run_test "\$\{REPO_ROOT\}/scripts/(test_[A-Za-z0-9_]+\.py)" diagnostic',
        source,
        flags=re.MULTILINE,
    )
    if Counter(diagnostics) != Counter({name: 1 for name in DIAGNOSTIC_SUITES}):
        errors.append("diagnostic attempts must remain separately identified")
    block = function_block(source)
    if "--canary" in block:
        errors.append("a partial canary cannot replace full Stage 3 gate coverage")
    if '"${TEST_TIMING_HELPER}" stage3' not in block or "--workers 2" not in block:
        errors.append("the full Stage 3 schedule must use its bounded launcher")
    if '"${TEST_TIMING_HELPER}" stage4' not in block or '--suite "${stage4_suite}"' not in block:
        errors.append("full Stage 4 suites require their fixed receipt launcher")
    if "--absence-probe" in block:
        errors.append("dependency-absence probes cannot replace full gate suites")
    if "admit_ci_stage3_delegation" not in block or "PARTIAL CI REMAINDER" not in source:
        errors.append("CI Stage 3 delegation must be admitted and explicitly partial")
    if '"${TEST_TIMING_HELPER}" suite' not in block:
        errors.append("ordinary suites require the exact-argv timing launcher")
    return errors


class GateOwnershipTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = GATE.read_text()
        cls.suites = {path.name for path in (ROOT / "scripts").glob("test_*.py") if path.is_file()}

    def test_live_dynamic_inventory_has_one_primary_owner(self):
        self.assertIn(Path(__file__).name, self.suites)
        self.assertEqual(ownership_errors(self.source, self.suites), [])
        self.assertEqual(ownership_errors(self.source, self.suites | {"test_future_suite.py"}), [])

    def test_missing_duplicate_and_unowned_exclusions_fail(self):
        call = 'if ! run_test "${REPO_ROOT}/scripts/test_qds_emit.py"; then'
        mutations = (
            self.source.replace(call, "# removed primary", 1),
            self.source + "\n" + call + "\n",
            self.source.replace(
                "test_selection_deltas.py|test_driver_thresholds.py) continue ;;",
                "test_selection_deltas.py|test_driver_thresholds.py|test_future_suite.py) continue ;;",
                1,
            ),
            self.source.replace("test_selection_deltas.py|test_driver_thresholds.py) continue ;;", ") continue ;;", 1),
        )
        for source in mutations:
            with self.subTest(mutation=source[-100:]):
                self.assertNotEqual(source, self.source)
                self.assertTrue(ownership_errors(source, self.suites | {"test_future_suite.py"}))

    def test_bypass_partial_run_and_diagnostic_erasure_fail(self):
        mutations = (
            self.source.replace('if ! run_test "${_suite}";', 'if ! "${PYTHON}" "${_suite}";', 1),
            self.source.replace("--workers 2", "--workers 2 --canary", 1),
            self.source.replace('--suite "${stage4_suite}"', '--suite "${stage4_suite}" --absence-probe', 1),
            self.source.replace("PARTIAL CI REMAINDER", "COMPLETE", 1),
            self.source.replace('test_summary_coverage.py" diagnostic', 'test_summary_coverage.py"', 1),
            self.source.replace('[[ "${_discovered_test_count}" -gt 0 ]] || fail', "false || fail", 1),
        )
        for source in mutations:
            with self.subTest(mutation=source[-100:]):
                self.assertNotEqual(source, self.source)
                self.assertTrue(ownership_errors(source, self.suites))

    def test_non_test_tail_guards_remain_after_discovery(self):
        end = self.source.index("# 5. Published-view drift.")
        for token in (
            "check_summary_coverage.py",
            "check_selection_deltas.py",
            "check_driver_thresholds.py",
            "check_threshold_evidence_status.py",
            '"${PYTHON}" -m ruff check "${REPO_ROOT}"',
        ):
            with self.subTest(guard=token):
                self.assertIn(token, self.source[end:])


RECORDING_SCHEDULER = '''import json
import os
from pathlib import Path
import sys

args = sys.argv[1:]
destination = Path(args[args.index("--output-dir") + 1])
destination.mkdir()
(destination / "argv.json").write_text(json.dumps(args))
print("owned scheduler fixture: " + args[0])
raise SystemExit(int(os.environ.get("SCHEDULING_STUB_EXIT", "0")))
'''


class GateFunctionIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="protstruct-ci-gate-owned-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()
        (self.root / "scripts/adhoc").mkdir(parents=True)
        (self.root / "scripts/adhoc/ci_scheduling.py").write_text(RECORDING_SCHEDULER)
        for name in (
            "test_alpha.py", "test_phenix_stage3_bundle.py",
            "test_phenix_stage4_plots.py", "test_phenix_stage4_bundle.py",
        ):
            (self.root / "scripts" / name).write_text("raise RuntimeError('must not execute fixture suite')\n")
        self.block = function_block(GATE.read_text())
        self.script = self.root / "owned-gate-functions.sh"

    def invoke(self, commands="true", *, environment=None):
        self.script.write_text(
            "set -euo pipefail\n"
            + "REPO_ROOT=" + shlex.quote(str(self.root)) + "\n"
            + "PYTHON=" + shlex.quote(sys.executable) + "\n"
            + 'fail() { echo "FAIL: $1" >&2; exit 1; }\n'
            + self.block
            + '\ninitialize_test_timing_dir\n'
            + 'printf "%s\\n" "${TEST_TIMINGS_DIR}" > "${REPO_ROOT}/timing-root.txt"\n'
            + commands + "\n"
        )
        env = os.environ.copy()
        for key in (
            "PROTSTRUCT_CI_TIMINGS_DIR", "PROTSTRUCT_CI_PR_HEAD_SHA", "SCHEDULING_STUB_EXIT",
            "CI_STAGE3_DELEGATE", "GITHUB_ACTIONS", "GITHUB_JOB", "GITHUB_RUN_ID",
            "GITHUB_RUN_ATTEMPT", "GITHUB_WORKFLOW", "GITHUB_EVENT_NAME",
        ):
            env.pop(key, None)
        env.update(environment or {})
        return subprocess.run(
            ["bash", str(self.script)], cwd=self.root, env=env,
            text=True, capture_output=True, timeout=20,
        )

    def timing_root(self):
        return Path((self.root / "timing-root.txt").read_text().strip())

    def test_empty_parallel_inventory_has_a_diagnostic(self):
        for path in (self.root / "scripts").glob("test_phenix_*.py"):
            path.rename(path.with_suffix(".disabled"))
        gate = GATE.read_text()
        loop = gate[gate.index("_discovered_test_count=0"):gate.index("# 5. Published-view drift.")]
        # Use the system Bash, including Bash 3.2 on macOS.
        result = self.invoke(loop, environment={"PROTSTRUCT_SUITE_WORKERS": "2", "PATH": "/bin:/usr/bin"})
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("parallel discovery found no designated suites", result.stderr)

    def test_slow_suite_inventory_and_cleanup_with_real_launchers(self):
        # Exercise the exact discovery loop and wrappers in a disposable, tiny checkout.
        scripts = self.root / "scripts"
        (scripts / "adhoc/ci_scheduling.py").write_bytes((ROOT / "scripts/adhoc/ci_scheduling.py").read_bytes())
        (scripts / "validate.sh").write_bytes(GATE.read_bytes())
        for name in (*scheduling.OVERLAP_MODULES, "test_slides_2026_11_06", "test_alpha"):
            (scripts / (name + ".py")).write_text("print('ordinary suite')\n")
        source = "import unittest\n"
        for names in scheduling.GROUPS.values():
            for name in names:
                source += f"class {name}(unittest.TestCase):\n    def test_owned(self): pass\n"
        for identifier in scheduling.HOSTED_METHOD_GROUPS:
            _, name, method = identifier.split(".")
            source += f"{name}.{method} = lambda self: None\n"
        (scripts / (scheduling.MODULE + ".py")).write_text(source)
        (scripts / "matplotlib.py").write_text("# owned optional dependency\n")
        for suite, module in scheduling.STAGE4_MODULES.items():
            ids = scheduling.STAGE4_RENDER_IDS[suite]
            source = f"import unittest\nclass {ids[0].split('.')[1]}(unittest.TestCase):\n"
            for item in ids:
                source += f"    def {item.split('.')[-1]}(self): pass\n"
            (scripts / (module + ".py")).write_text(source)

        gate = GATE.read_text()
        loop = gate[gate.index("_discovered_test_count=0"):gate.index("# 5. Published-view drift.")]
        # The fixture uses the real checkout's read-only rev-parse, never a fake commit.
        pr_head = "a" * 40
        environment = {
            "PROTSTRUCT_CI_PR_HEAD_SHA": pr_head,
            "GIT_DIR": subprocess.check_output(
                ["git", "rev-parse", "--absolute-git-dir"], cwd=ROOT, text=True,
            ).strip(),
            "PROTSTRUCT_STAGE4_RENDER_REQUIRED": "1",
            "PROTSTRUCT_SUITE_WORKERS": "2",
        }
        result = self.invoke(loop, environment=environment)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        root = self.timing_root()
        timing = json.loads((root / "overlap/timing.json").read_text())
        self.assertTrue(timing["success"])
        self.assertEqual(timing["workers"], 2)
        self.assertCountEqual(timing["suite_seconds"], scheduling.OVERLAP_MODULES)
        self.assertEqual({p.name for p in root.glob("primary-*")},
                         {"primary-" + path.stem for path in scripts.glob("test_*.py")})
        for name in scheduling.OVERLAP_MODULES:
            report = scheduling._read_success(root / ("primary-" + name))
            self.assertEqual(report["metadata"]["reported_pr_head_sha"], pr_head)
            if name == scheduling.MODULE:
                self.assertTrue(report["full_coverage"])
            elif name in scheduling.STAGE4_MODULES.values():
                self.assertEqual(report["render_coverage"], "required-complete")
            else:
                self.assertEqual(report["returncode"], 0)
            process = json.loads((root / "overlap" / name / "process.json").read_text())
            self.assertTrue(process["complete"])
            self.assertEqual(process["returncode"], 0)

        # Both slots must launch before the first completion. Counting launchers
        # or reading the configured limit alone also passes with a serial pool.
        events = [line for line in result.stdout.splitlines()
                  if line.startswith(("Starting test_phenix_", "Finished test_phenix_"))]
        self.assertEqual(events[:2], ["Starting " + name for name in scheduling.OVERLAP_MODULES[:2]])
        self.assertEqual(result.stdout.count("Starting test_phenix_"), len(scheduling.OVERLAP_MODULES))
        self.assertEqual(result.stdout.count("Finished test_phenix_"), len(scheduling.OVERLAP_MODULES))

        serial = self.invoke(loop, environment=dict(environment, PROTSTRUCT_SUITE_WORKERS="1"))
        self.assertEqual(serial.returncode, 0, serial.stdout + serial.stderr)
        serial_root = self.timing_root()
        self.assertFalse((serial_root / "overlap").exists())
        self.assertEqual({p.name for p in serial_root.glob("primary-*")},
                         {p.name for p in root.glob("primary-*")})

        for name in scheduling.OVERLAP_MODULES:
            report = scheduling._read_success(serial_root / ("primary-" + name))
            self.assertEqual(report["metadata"]["reported_pr_head_sha"], pr_head)

        # A worker failure must fail the whole gate, including in delegated CI.
        broken = "test_phenix_stage3_dedup"
        (scripts / (broken + ".py")).write_text("raise SystemExit(13)\n")
        environment.update(GITHUB_ACTIONS="true", GITHUB_JOB="remainder", GITHUB_RUN_ID="15",
                           GITHUB_RUN_ATTEMPT="1", GITHUB_WORKFLOW="owned", GITHUB_EVENT_NAME="pull_request")
        result = self.invoke("CI_STAGE3_DELEGATE=1\n" + loop, environment=environment)
        self.assertNotEqual(result.returncode, 0)
        root = self.timing_root()
        timing = json.loads((root / "overlap/timing.json").read_text())
        self.assertFalse(timing["success"])
        self.assertEqual(timing["failed"], [broken])
        self.assertIn(broken, result.stderr)
        report = scheduling._read_success(root / ("primary-" + scheduling.MODULE))
        self.assertEqual(report["metadata"]["reported_pr_head_sha"], pr_head)
        self.assertFalse(report["full_coverage"])
        self.assertEqual(report["identity"]["coverage_mode"], "delegated")

        # Let the second slot fail while the first is still discovering its fixture.
        bundle = scripts / (scheduling.MODULE + ".py")
        bundle.write_text(
            "import os, signal, time\nfrom pathlib import Path\n"
            "signal.signal(signal.SIGTERM, signal.SIG_IGN)\n"
            "Path(__file__).with_name('ready').write_text(str(os.getpid()))\n"
            "time.sleep(25)\n" + bundle.read_text()
        )
        early = scheduling.OVERLAP_MODULES[1]
        (scripts / (early + ".py")).write_text(
            "import time\nfrom pathlib import Path\n"
            "deadline = time.monotonic() + 8\n"
            "while not Path(__file__).with_name('ready').exists():\n"
            "    if time.monotonic() > deadline: raise RuntimeError('discovery never started')\n"
            "    time.sleep(0.01)\n"
            "raise SystemExit(17)\n"
        )
        result = self.invoke("CI_STAGE3_DELEGATE=1\n" + loop, environment=environment)
        self.assertNotEqual(result.returncode, 0)
        root = self.timing_root()
        self.assertFalse((root / ("primary-" + broken)).exists(), "queued work ran after a failure")
        interrupted = json.loads((root / "overlap" / scheduling.MODULE / "process.json").read_text())
        self.assertTrue(interrupted["cleanup"]["leader_reaped"])
        discovery = root / ("primary-" + scheduling.MODULE) / "discovery"
        child = json.loads((discovery / "process.json").read_text())
        self.assertEqual(child["pid"], int((scripts / "ready").read_text()))
        self.assertEqual(child["cleanup_scope"], "inherited_group")
        self.assertTrue(child["cleanup"]["leader_reaped"])
        self.assertIn("kill", child["cleanup"]["signals"])
        self.assertEqual(child["returncode"], -signal.SIGKILL)
        self.assertTrue(interrupted["stopped_after_failure"])
        timing = json.loads((root / "overlap/timing.json").read_text())
        self.assertFalse(timing["success"])
        self.assertEqual(timing["failed"], [early])
        self.assertEqual(timing["interrupted"], [scheduling.MODULE])
        self.assertEqual(timing["unstarted"], list(scheduling.OVERLAP_MODULES[2:]))

    def test_overlap_rejects_omissions_and_duplicates_before_launch(self):
        paths = [str(ROOT / "scripts" / (name + ".py")) for name in scheduling.OVERLAP_MODULES]
        for items in (paths[:-1], paths + [paths[0]], [*paths[:-1], paths[0]]):
            with self.assertRaisesRegex(ValueError, "exactly once"):
                scheduling._overlap(self.root / "unused", items, {})
        self.assertFalse((self.root / "unused").exists())

    def test_full_stage3_and_thin_exact_argv_roles(self):
        result = self.invoke(
            'run_test "${REPO_ROOT}/scripts/test_alpha.py"\n'
            'run_test "${REPO_ROOT}/scripts/test_alpha.py" diagnostic\n'
            'run_test "${REPO_ROOT}/scripts/test_phenix_stage3_bundle.py"\n'
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        root = self.timing_root()
        self.assertEqual(root.parent, self.root / ".temp")
        for role in ("primary", "diagnostic"):
            args = json.loads((root / f"{role}-test_alpha/argv.json").read_text())
            self.assertEqual(args[0], "suite")
            self.assertEqual(args[args.index("--name") + 1], "test_alpha")
            self.assertEqual(args[args.index("--attempt-role") + 1], role)
            self.assertEqual(args[args.index("--") + 1:], [sys.executable, str(self.root / "scripts/test_alpha.py")])
        args = json.loads((root / "primary-test_phenix_stage3_bundle/argv.json").read_text())
        self.assertEqual(args[0], "stage3")
        self.assertEqual(args[-2:], ["--workers", "2"])
        self.assertNotIn("--canary", args)
        self.assertEqual(len(list(root.iterdir())), 3)

    def test_stage4_primary_runs_full_fixed_suites_and_diagnostics_stay_thin(self):
        result = self.invoke(
            'run_test "${REPO_ROOT}/scripts/test_phenix_stage4_plots.py"\n'
            'run_test "${REPO_ROOT}/scripts/test_phenix_stage4_bundle.py"\n'
            'run_test "${REPO_ROOT}/scripts/test_phenix_stage4_plots.py" diagnostic\n'
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        for kind in ("plots", "bundle"):
            args = json.loads((self.timing_root() / f"primary-test_phenix_stage4_{kind}/argv.json").read_text())
            self.assertEqual(args[0], "stage4")
            self.assertEqual(args[args.index("--suite") + 1], kind)
            self.assertNotIn("--absence-probe", args)
            self.assertNotIn("--", args)
        args = json.loads((self.timing_root() / "diagnostic-test_phenix_stage4_plots/argv.json").read_text())
        self.assertEqual(args[0], "suite")
        self.assertEqual(args[args.index("--attempt-role") + 1], "diagnostic")
        self.assertEqual(args[args.index("--") + 1:], [sys.executable, str(self.root / "scripts/test_phenix_stage4_plots.py")])

    def test_stage3_delegation_requires_the_identified_ci_remainder(self):
        identity = {
            "GITHUB_ACTIONS": "true", "GITHUB_JOB": "remainder", "GITHUB_RUN_ID": "123",
            "GITHUB_RUN_ATTEMPT": "2", "GITHUB_WORKFLOW": "Hermetic validation (Ubuntu)",
            "GITHUB_EVENT_NAME": "pull_request",
        }
        commands = 'CI_STAGE3_DELEGATE=1\nrun_test "${REPO_ROOT}/scripts/test_phenix_stage3_bundle.py"'
        result = self.invoke(commands, environment=identity)
        self.assertEqual(result.returncode, 0, result.stderr)
        args = json.loads((self.timing_root() / "primary-test_phenix_stage3_bundle/argv.json").read_text())
        self.assertEqual(args[0], "stage3")
        self.assertIn("--delegate", args)
        self.assertNotIn("--workers", args)
        for key in identity:
            with self.subTest(missing=key):
                changed = dict(identity)
                changed.pop(key)
                result = self.invoke(commands, environment=changed)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(list(self.timing_root().iterdir()), [])
        for key, value in (
            ("GITHUB_ACTIONS", "false"), ("GITHUB_JOB", "validate"),
            ("GITHUB_RUN_ID", "0"), ("GITHUB_RUN_ID", "123x"),
            ("GITHUB_RUN_ATTEMPT", "0"), ("GITHUB_RUN_ATTEMPT", "-1"),
            ("GITHUB_EVENT_NAME", "workflow_call"),
        ):
            with self.subTest(key=key, value=value):
                result = self.invoke(commands, environment={**identity, key: value})
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(list(self.timing_root().iterdir()), [])

    def test_pr_head_is_separate_optional_argument(self):
        head = "a" * 40
        result = self.invoke(
            'run_test "${REPO_ROOT}/scripts/test_alpha.py"\n'
            'run_test "${REPO_ROOT}/scripts/test_phenix_stage3_bundle.py"',
            environment={"PROTSTRUCT_CI_PR_HEAD_SHA": head},
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        for name in ("test_alpha", "test_phenix_stage3_bundle"):
            args = json.loads((self.timing_root() / f"primary-{name}/argv.json").read_text())
            self.assertEqual(args[args.index("--pr-head-sha") + 1], head)
            self.assertNotIn("--checkout-sha", args)
        result = self.invoke(
            'run_test "${REPO_ROOT}/scripts/test_alpha.py"',
            environment={"PROTSTRUCT_CI_PR_HEAD_SHA": ""},
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        args = json.loads((self.timing_root() / "primary-test_alpha/argv.json").read_text())
        self.assertNotIn("--pr-head-sha", args)

    def test_child_failure_and_duplicate_invocation_are_not_success(self):
        result = self.invoke(
            'run_test "${REPO_ROOT}/scripts/test_alpha.py"\n'
            'touch "${REPO_ROOT}/must-not-exist"',
            environment={"SCHEDULING_STUB_EXIT": "7"},
        )
        self.assertEqual(result.returncode, 7)
        self.assertFalse((self.root / "must-not-exist").exists())
        self.assertTrue((self.timing_root() / "primary-test_alpha/argv.json").is_file())
        result = self.invoke(
            'run_test "${REPO_ROOT}/scripts/test_alpha.py"\n'
            'run_test "${REPO_ROOT}/scripts/test_alpha.py"'
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(len(list(self.timing_root().iterdir())), 1)

    def test_checkout_alias_uses_physical_root_without_accepting_output_aliases(self):
        source = GATE.read_text()
        assignments = re.findall(r"^REPO_ROOT=.*$", source, flags=re.MULTILINE)
        self.assertEqual(len(assignments), 1)
        physical_assignment = assignments[0]
        logical_assignment = physical_assignment.replace("&& pwd -P)", "&& pwd)", 1)
        self.assertNotEqual(logical_assignment, physical_assignment)

        def retained_contents(target):
            return {
                str(path.relative_to(target)): (
                    ("symlink", str(path.readlink())) if path.is_symlink() else
                    ("directory", None) if path.is_dir() else ("file", path.read_bytes())
                )
                for path in target.rglob("*")
            }

        for case in ("ordinary", "historical", "temp-alias", "override-alias", "override-checkout-alias"):
            with self.subTest(case=case):
                checkout = self.root / (case + "-checkout")
                (checkout / "scripts/adhoc").mkdir(parents=True)
                (checkout / "scripts/adhoc/ci_scheduling.py").write_text(RECORDING_SCHEDULER)
                alias = self.root / (case + "-checkout-alias")
                alias.symlink_to(checkout, target_is_directory=True)
                target = checkout if case in {"ordinary", "historical", "override-checkout-alias"} else self.root / (case + "-target")
                target.mkdir(exist_ok=True)
                sentinel = target / "sentinel"
                sentinel.write_text("unchanged")
                if case in {"ordinary", "historical"}:
                    (checkout / ".temp").mkdir()
                elif case == "temp-alias":
                    (checkout / ".temp").symlink_to(target, target_is_directory=True)
                environment = os.environ.copy()
                for key in (
                    "PROTSTRUCT_CI_TIMINGS_DIR", "PROTSTRUCT_CI_PR_HEAD_SHA", "SCHEDULING_STUB_EXIT",
                    "CI_STAGE3_DELEGATE", "GITHUB_ACTIONS", "GITHUB_JOB", "GITHUB_RUN_ID",
                    "GITHUB_RUN_ATTEMPT", "GITHUB_WORKFLOW", "GITHUB_EVENT_NAME",
                ):
                    environment.pop(key, None)
                if case == "override-alias":
                    output_alias = self.root / "explicit-output-parent-alias"
                    output_alias.symlink_to(target, target_is_directory=True)
                    environment["PROTSTRUCT_CI_TIMINGS_DIR"] = str(output_alias / "new-run")
                elif case == "override-checkout-alias":
                    environment["PROTSTRUCT_CI_TIMINGS_DIR"] = str(alias / "new-run")
                assignment = logical_assignment if case == "historical" else physical_assignment
                script = checkout / "scripts/owned-alias-entry.sh"
                script.write_text(
                    "set -euo pipefail\n" + assignment + "\n"
                    + "PYTHON=" + shlex.quote(sys.executable) + "\n"
                    + 'fail() { echo "FAIL: $1" >&2; exit 1; }\n'
                    + function_block(source) + "\ninitialize_test_timing_dir\n"
                    + 'printf "%s\\n%s\\n" "${REPO_ROOT}" "${TEST_TIMINGS_DIR}" '
                    + '> "${REPO_ROOT}/observed-root.txt"\n'
                )
                before = retained_contents(target)
                result = subprocess.run(
                    ["bash", str(alias / "scripts/owned-alias-entry.sh")],
                    cwd=self.root, env=environment, text=True, capture_output=True, timeout=20,
                )
                self.assertEqual(sentinel.read_text(), "unchanged")
                self.assertTrue(alias.is_symlink())
                if case == "ordinary":
                    self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                    observed_root, timing_root = (checkout / "observed-root.txt").read_text().splitlines()
                    self.assertEqual(observed_root, str(checkout))
                    self.assertEqual(Path(timing_root).parent, checkout / ".temp")
                    self.assertTrue(Path(timing_root).is_dir())
                    self.assertFalse((checkout / ".temp").is_symlink())
                else:
                    self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
                    self.assertEqual(retained_contents(target), before)
                    self.assertFalse((checkout / "observed-root.txt").exists())

    def test_default_roots_are_fresh_and_explicit_collision_preserves_content(self):
        self.assertEqual(self.invoke().returncode, 0)
        first = self.timing_root()
        self.assertEqual(self.invoke().returncode, 0)
        self.assertNotEqual(first, self.timing_root())
        explicit = self.root / "explicit-run"
        result = self.invoke(environment={"PROTSTRUCT_CI_TIMINGS_DIR": str(explicit)})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.timing_root(), explicit)
        sentinel = explicit / "retained.txt"
        sentinel.write_text("retain exactly")
        result = self.invoke(environment={"PROTSTRUCT_CI_TIMINGS_DIR": str(explicit)})
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(sentinel.read_text(), "retain exactly")

    def test_invalid_override_and_symlink_parents_fail_without_writes(self):
        target = self.root / "owned-target"
        target.mkdir()
        (target / "sentinel").write_text("unchanged")
        link = self.root / "alias"
        link.symlink_to(target, target_is_directory=True)
        for value in ("", "relative-run", str(link / "new-run"), str(self.root / "missing" / "new-run"), str(target / ".." / "new-run")):
            with self.subTest(path=value):
                result = self.invoke(environment={"PROTSTRUCT_CI_TIMINGS_DIR": value})
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(sorted(path.name for path in target.iterdir()), ["sentinel"])
                self.assertEqual((target / "sentinel").read_text(), "unchanged")
        (self.root / ".temp").symlink_to(target, target_is_directory=True)
        self.assertNotEqual(self.invoke().returncode, 0)
        self.assertEqual(sorted(path.name for path in target.iterdir()), ["sentinel"])

    def test_unknown_role_and_non_direct_suite_fail(self):
        for command in (
            'run_test "${REPO_ROOT}/scripts/test_alpha.py" unknown',
            'run_test "${REPO_ROOT}/scripts/../scripts/test_alpha.py"',
            'run_test "${REPO_ROOT}/scripts/not_a_suite.py"',
        ):
            with self.subTest(command=command):
                result = self.invoke(command)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(list(self.timing_root().iterdir()), [])


class GateArgumentsTests(unittest.TestCase):
    def test_only_standalone_modes_and_explicit_ci_delegation_are_admitted(self):
        source = GATE.read_text()
        arguments = source.split("QUIET=0", 1)[1].split("\nfail()", 1)[0]
        script = "QUIET=0" + arguments + '\nprintf "%s:%s" "$QUIET" "$CI_STAGE3_DELEGATE"\n'
        with tempfile.TemporaryDirectory(prefix="protstruct-ci-arguments-owned-") as directory:
            path = Path(directory) / "owned-argument-fixture.sh"
            path.write_text(script)
            for args, code, quiet in (
                ([], 0, "0:0"), (["--quiet"], 0, "1:0"),
                (["--ci-stage3-delegate"], 0, "0:1"),
                (["--canary"], 2, ""), (["--quiet", "extra"], 2, ""),
                (["--quiet", "--ci-stage3-delegate"], 2, ""),
            ):
                with self.subTest(args=args):
                    result = subprocess.run(["bash", str(path), *args], text=True, capture_output=True, timeout=10)
                    self.assertEqual(result.returncode, code, result.stderr)
                    self.assertEqual(result.stdout, quiet)


if __name__ == "__main__":
    unittest.main()
