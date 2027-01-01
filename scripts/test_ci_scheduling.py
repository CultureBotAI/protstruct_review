#!/usr/bin/env python3
"""Small owned fixtures exercise the real scheduler, children, and collector."""

from __future__ import annotations

import contextlib
import copy
import hashlib
import io
import json
import os
from pathlib import Path
import platform
import py_compile
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import textwrap
import time
import unittest
from unittest import mock
import venv

_ADHOC = Path(__file__).resolve().parent / "adhoc"
if str(_ADHOC) not in sys.path:
    sys.path.insert(0, str(_ADHOC))
import ci_scheduling as scheduling  # noqa: E402


class TestCIScheduling(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="ci-scheduling-control-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        # These fixtures may run inside the real gate's owned group. Admission
        # remains explicit; the production collector never reads ambient custody.
        self.custody_proof = scheduling._live_custody()
        self.metadata = {
            "checkout_sha": "synthetic-control", "reported_pr_head_sha": None,
            "python_executable": sys.executable, "platform": platform.platform(),
            "helper_sha256": scheduling._source_digest(Path(scheduling.__file__).resolve()),
            "synthetic": True,
        }

    def collect_fixture(self, directory, request):
        return scheduling._collect(directory, request, custody_proof=self.custody_proof)

    def check_fixture_process(self, *args, **kwargs):
        return scheduling._check_process(*args, custody_proof=self.custody_proof, **kwargs)

    def run_fixture(self, source, *, name="fixture", groups=None,
                    canary_class=None, allow_method_skips=False,
                    selected_group=None, delegate=False):
        directory = self.root / name
        directory.mkdir()
        path = directory / "owned_ci_fixture.py"
        path.write_text(textwrap.dedent(source), encoding="utf-8")
        output = directory / "receipts"
        report = scheduling._schedule(
            path, "owned_ci_fixture", groups or {"A": ["TestOwned"]},
            output, self.metadata, workers=2, canary_class=canary_class,
            allow_method_skips=allow_method_skips,
            selected_group=selected_group, delegate=delegate,
        )
        return report, output

    def test_hosted_balance_preserves_discovery_order_and_local_class_ownership(self):
        module, groups = scheduling.MODULE, scheduling.GROUPS
        moves = scheduling.HOSTED_METHOD_GROUPS
        ids = [f"{module}.{name}.test_new" for names in groups.values() for name in names]
        ids = sorted([*ids, *moves])
        local = scheduling._partitions(ids, module, groups)
        hosted = scheduling._partitions(ids, module, groups, method_groups=moves)
        self.assertEqual(len(moves), 2)
        self.assertTrue(set(moves) <= set(local["B"]))
        self.assertEqual(hosted["A"], sorted([*local["A"], *moves]))
        self.assertEqual(hosted["B"], [item for item in local["B"] if item not in moves])
        self.assertCountEqual([item for group in hosted.values() for item in group], ids)
        self.assertNotEqual(scheduling._partition_digest(groups, None, {}),
                            scheduling._partition_digest(groups, None, moves))
        for wrong in ({"absent": "A"}, {ids[0]: "missing"}, {item: "A" for item in local["B"]}):
            with self.assertRaises(ValueError):
                scheduling._partitions(ids, module, groups, method_groups=wrong)

    def test_four_group_selection_and_delegation_keep_partial_coverage(self):
        groups = scheduling.GROUPS
        classes = [name for names in groups.values() for name in names]
        source = "import unittest\n" + "\n".join(
            f"class {name}(unittest.TestCase):\n"
            "    def test_owned(self): pass\n"
            "    def test_added(self): pass\n"
            for name in classes
        )
        executed = []
        discovered = None
        for group in groups:
            with self.subTest(group=group):
                report, output = self.run_fixture(
                    source, name="selected_" + group, groups=groups,
                    selected_group=group,
                )
                self.assertTrue(report["success"], report["error"])
                self.assertFalse(report["full_coverage"])
                self.assertEqual(report["identity"]["coverage_mode"], "group")
                self.assertEqual(report["identity"]["selected_group"], group)
                self.assertEqual(set(report["partitions"]), {group})
                expected = [identifier for identifier in report["discovered_ids"]
                            if identifier.split(".")[1] in groups[group]]
                self.assertEqual(report["assigned_ids"], expected)
                self.assertEqual(report["partitions"][group]["started_ids"], expected)
                self.assertEqual(len(expected), 2 * len(groups[group]))
                self.assertEqual({path.name for path in output.iterdir() if path.is_dir()},
                                 {"discovery", group})
                if discovered is not None:
                    self.assertEqual(report["discovered_ids"], discovered)
                discovered = report["discovered_ids"]
                executed.extend(expected)
        self.assertEqual(len(executed), len(set(executed)))
        self.assertEqual(set(executed), set(discovered))
        delegated, output = self.run_fixture(
            source, name="delegated", groups=groups, delegate=True,
        )
        self.assertTrue(delegated["success"], delegated["error"])
        self.assertFalse(delegated["full_coverage"])
        self.assertEqual(delegated["identity"]["coverage_mode"], "delegated")
        self.assertEqual(delegated["discovered_ids"], discovered)
        self.assertEqual(delegated["assigned_ids"], [])
        self.assertEqual(delegated["partitions"], {})
        self.assertEqual({path.name for path in output.iterdir() if path.is_dir()}, {"discovery"})
        for index, options in enumerate((
            {"selected_group": "unknown"},
            {"selected_group": "A", "delegate": True},
            {"selected_group": "A", "canary_class": scheduling.HELPER_CLASS},
            {"delegate": True, "canary_class": scheduling.HELPER_CLASS},
        )):
            with self.subTest(options=options), self.assertRaises(ValueError):
                self.run_fixture(source, name="invalid_mode_" + str(index), groups=groups, **options)

    def test_stage4_full_runs_one_cold_child_in_normal_loader_order(self):
        directory = self.root / "stage4_full"
        directory.mkdir()
        (directory / "matplotlib").mkdir()
        (directory / "matplotlib/__init__.py").write_text("OWNED = True\n")
        (directory / "owned_stage4_product.py").write_text("EVENTS = []\n")
        (directory / "owned_stage4_builder.py").write_text(
            "import sys\n"
            "if 'owned_stage4_product' in sys.modules:\n"
            "    raise RuntimeError('product warmed before builder')\n"
            "import owned_stage4_product\n"
            "owned_stage4_product.EVENTS.append('builder')\n"
        )
        source = directory / "owned_ci_stage4.py"
        source.write_text(textwrap.dedent("""
            import owned_stage4_builder
            import owned_stage4_product as product
            import os
            import unittest
            class TestB(unittest.TestCase):
                def test_added(self):
                    self.assertEqual(product.EVENTS, ['builder', 'first', 'second'])
                    product.EVENTS.append('added')
            class TestA(unittest.TestCase):
                def test_z_second(self):
                    self.assertEqual(product.EVENTS, ['builder', 'first'])
                    product.EVENTS.append('second')
                def test_a_first(self):
                    self.assertEqual(os.environ.get('PROTSTRUCT_STAGE4_RENDER_REQUIRED'), '1')
                    self.assertEqual(product.EVENTS, ['builder'])
                    product.EVENTS.append('first')
        """))
        output = directory / "receipts"
        with mock.patch.dict(os.environ, {"PROTSTRUCT_STAGE4_RENDER_REQUIRED": "1"}):
            report = scheduling._stage4(
                source, "owned_ci_stage4", output, self.metadata,
                render_ids=["owned_ci_stage4.TestA.test_a_first"], render_required=True,
            )
        self.assertTrue(report["success"], report["error"])
        self.assertTrue(report["full_coverage"])
        self.assertTrue(report["method_inventory_complete"])
        self.assertEqual(report["render_coverage"], "required-complete")
        expected = ["owned_ci_stage4.TestA.test_a_first", "owned_ci_stage4.TestA.test_z_second",
                    "owned_ci_stage4.TestB.test_added"]
        self.assertEqual(report["discovered_ids"], expected)
        self.assertEqual(report["assigned_ids"], expected)
        self.assertEqual(report["skipped_ids"], [])
        self.assertEqual({path.name for path in output.iterdir() if path.is_dir()}, {"suite"})
        self.assertNotIn("owned_stage4_builder", sys.modules)
        for terminal in report["receipt"]["terminals"]:
            self.assertGreaterEqual(terminal["lifecycle_seconds"], 0)
            self.assertEqual([event["kind"] for event in terminal["events"]], ["success"])
        for key in ("import_seconds", "loader_seconds", "suite_seconds",
                    "fixture_and_framework_residual_seconds"):
            self.assertGreaterEqual(report["receipt"][key], 0)

    def test_stage4_absence_probe_uses_real_isolated_interpreter(self):
        directory = self.root / "stage4_absence"
        directory.mkdir()
        environment = directory / "environment"
        venv.EnvBuilder(with_pip=False, symlinks=os.name == "posix").create(environment)
        python = environment / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        self.assertIn(
            "include-system-site-packages = false",
            (environment / "pyvenv.cfg").read_text(encoding="utf-8"),
        )
        if os.name == "posix":
            self.assertTrue(python.is_symlink())
        controller = directory / "controller.py"
        controller.write_text(textwrap.dedent("""
            import json, platform, sys
            from pathlib import Path
            sys.path.insert(0, HELPER_DIRECTORY)
            import ci_scheduling as scheduling
            root, suite, name, mode = Path(sys.argv[1]), *sys.argv[2:]
            metadata = {
                'checkout_sha': 'synthetic-control', 'reported_pr_head_sha': None,
                'python_executable': sys.executable, 'platform': platform.platform(),
                'helper_sha256': scheduling._source_digest(Path(scheduling.__file__)),
                'synthetic': True,
            }
            module = scheduling.STAGE4_MODULES[suite]
            report = scheduling._stage4(
                root / (module + '.py'), module, root / name, metadata,
                render_ids=scheduling.STAGE4_RENDER_IDS[suite],
                absence_probe=mode == 'probe', render_required=mode == 'required',
            )
            (root / (name + '.json')).write_text(json.dumps(report))
            raise SystemExit(0 if report['success'] else 1)
        """).replace("HELPER_DIRECTORY", repr(str(_ADHOC))))
        for suite, module in scheduling.STAGE4_MODULES.items():
            render_ids = scheduling.STAGE4_RENDER_IDS[suite]
            class_name = render_ids[0].split(".")[1]
            source = (
                "import os, unittest\n"
                f"class {class_name}(unittest.TestCase):\n"
                "    @classmethod\n"
                "    def setUpClass(cls):\n"
                "        if os.environ.get('CI7823_FIXTURE_SKIP') == '1':\n"
                "            raise unittest.SkipTest('owned fixture skip')\n"
                "    def test_00_ordinary(self):\n"
                "        self.assertNotEqual(os.environ.get('CI7823_EXPECT_PROBE'), '1')\n"
                "    def _render(self):\n"
                "        if os.environ.get('CI7823_FORCE_PASS') == '1': return\n"
                "        if os.environ.get('CI7823_FORCE_SKIP') == '1':\n"
                "            self.skipTest('owned unpermitted render skip')\n"
                "        try:\n"
                "            import matplotlib\n"
                "        except ModuleNotFoundError as error:\n"
                "            if error.name != 'matplotlib': raise\n"
                "            if os.environ.get('PROTSTRUCT_STAGE4_RENDER_REQUIRED') == '1':\n"
                "                self.fail('owned required rendering dependency absent')\n"
                "            self.skipTest('owned optional Matplotlib is absent')\n"
                "        self.assertIs(matplotlib.OWNED, True)\n"
            )
            for identifier in render_ids:
                source += f"    def {identifier.split('.')[-1]}(self): self._render()\n"
            (directory / (module + ".py")).write_text(source)

        def invoke(suite, name, mode, *, force_pass=False, fixture_skip=False,
                   inherited_required=False, force_skip=False):
            env = os.environ.copy()
            env.pop("PROTSTRUCT_STAGE4_RENDER_REQUIRED", None)
            env.pop("PYTHONPATH", None)
            env.pop("PYTHONHOME", None)
            env["PYTHONDONTWRITEBYTECODE"] = "1"
            env["CI7823_EXPECT_PROBE"] = "1" if mode == "probe" else "0"
            env["CI7823_FORCE_PASS"] = "1" if force_pass else "0"
            env["CI7823_FORCE_SKIP"] = "1" if force_skip else "0"
            env["CI7823_FIXTURE_SKIP"] = "1" if fixture_skip else "0"
            if mode == "required" or inherited_required:
                env["PROTSTRUCT_STAGE4_RENDER_REQUIRED"] = "1"
            result = subprocess.run(
                [str(python), str(controller), str(directory), suite, name, mode],
                env=env, text=True, capture_output=True, timeout=30,
            )
            report_path = directory / (name + ".json")
            self.assertTrue(
                report_path.is_file(),
                f"isolated controller did not write {report_path.name}; returncode={result.returncode}\n"
                f"stdout:\n{result.stdout}\nstderr:\n{result.stderr}",
            )
            report = json.loads(report_path.read_text())
            self.assertEqual(result.returncode, 0 if report["success"] else 1,
                             result.stdout + result.stderr)
            return report

        for suite in scheduling.STAGE4_MODULES:
            with self.subTest(suite=suite):
                report = invoke(suite, "absent_" + suite, "probe")
                self.assertTrue(report["success"], report["error"])
                self.assertFalse(report["full_coverage"])
                self.assertFalse(report["method_inventory_complete"])
                self.assertEqual(report["render_coverage"], "absence-observed")
                self.assertEqual(report["assigned_ids"], scheduling.STAGE4_RENDER_IDS[suite])
                self.assertEqual(report["skipped_ids"], report["assigned_ids"])
                self.assertEqual(len(report["discovered_ids"]), len(report["assigned_ids"]) + 1)
                self.assertEqual(report["receipt"]["matplotlib_absence"], {
                    "find_spec_none": True, "distribution_absent": True,
                    "root_missing_name": "matplotlib", "genuine_absence": True,
                })
        self.assertFalse(invoke("plots", "unexpected_probe_pass", "probe", force_pass=True)["success"])
        self.assertFalse(invoke("plots", "probe_fixture_skip", "probe", fixture_skip=True)["success"])
        self.assertFalse(invoke("plots", "probe_required_flag", "probe", inherited_required=True)["success"])
        required_missing = invoke("plots", "required_absent", "required")
        self.assertFalse(required_missing["success"])
        package = directory / "matplotlib"
        package.mkdir()
        (package / "__init__.py").write_text("OWNED = True\n")
        present_probe = invoke("plots", "present_probe", "probe")
        self.assertFalse(present_probe["success"])
        present_required = invoke("plots", "present_required", "required")
        self.assertTrue(present_required["success"], present_required["error"])
        self.assertTrue(present_required["full_coverage"])
        self.assertEqual(len(present_required["assigned_ids"]), 4)
        self.assertFalse(invoke("plots", "required_method_skip", "required", force_skip=True)["success"])
        (package / "__init__.py").write_text("raise ImportError('owned broken Matplotlib installation')\n")
        broken_probe = invoke("bundle", "broken_probe", "probe")
        self.assertFalse(broken_probe["success"])
        broken_required = invoke("bundle", "broken_required", "required")
        self.assertFalse(broken_required["success"])
        receipt = json.loads((directory / "broken_required/suite/receipt.json").read_text())
        self.assertTrue(any(event["kind"] == "error"
                            for row in receipt["terminals"] for event in row["events"]))
        self.assertFalse(any(event["kind"] == "skip"
                             for row in receipt["terminals"] for event in row["events"]))

    def test_ci_aggregate_requires_complete_bound_artifacts_and_latest_attempt(self):
        directory = self.root / "aggregate"
        directory.mkdir()
        environment = directory / "environment"
        venv.EnvBuilder(with_pip=False, symlinks=os.name == "posix").create(environment)
        python = environment / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        self.assertIn(
            "include-system-site-packages = false",
            (environment / "pyvenv.cfg").read_text(encoding="utf-8"),
        )
        if os.name == "posix":
            self.assertTrue(python.is_symlink())
        root = directory / "repository"
        scripts = root / "scripts"
        adhoc = scripts / "adhoc"
        adhoc.mkdir(parents=True)
        (root / ".venv").symlink_to(environment, target_is_directory=True)
        shutil.copy2(_ADHOC / "ci_scheduling.py", adhoc / "ci_scheduling.py")
        stage3_source = "import unittest\n"
        for names in scheduling.GROUPS.values():
            for name in names:
                stage3_source += f"class {name}(unittest.TestCase):\n"
                methods = ("test_one", "test_two", "test_three") if name == scheduling.HELPER_CLASS else ("test_owned",)
                for method in methods:
                    stage3_source += f"    def {method}(self): pass\n"
        for identifier in scheduling.HOSTED_METHOD_GROUPS:
            _, name, method = identifier.split(".")
            stage3_source += f"{name}.{method} = lambda self: None\n"
        # A newly discovered method must join its real class's group.
        stage3_source += (
            f"{scheduling.GROUPS['A'][0]}.test_newly_discovered = lambda self: None\n"
        )
        (scripts / (scheduling.MODULE + ".py")).write_text(stage3_source)
        (scripts / "owned_builder.py").write_text(
            "import sys\n"
            "if 'owned_product' in sys.modules: raise RuntimeError('builder must import first')\n"
            "import owned_product\n"
        )
        (scripts / "owned_product.py").write_text("OWNED = True\n")
        for suite, module in scheduling.STAGE4_MODULES.items():
            identifiers = scheduling.STAGE4_RENDER_IDS[suite]
            source = (
                "import owned_builder\n"
                "import os, unittest\n"
                f"class {identifiers[0].split('.')[1]}(unittest.TestCase):\n"
                "    def test_00_ordinary(self): pass\n"
                "    def _render(self):\n"
                "        try:\n"
                "            import matplotlib\n"
                "        except ModuleNotFoundError as error:\n"
                "            if error.name != 'matplotlib': raise\n"
                "            if os.environ.get('PROTSTRUCT_STAGE4_RENDER_REQUIRED') == '1':\n"
                "                self.fail('owned required dependency absent')\n"
                "            self.skipTest('owned absent optional Matplotlib')\n"
                "        self.assertIs(matplotlib.OWNED, True)\n"
            )
            for identifier in identifiers:
                source += f"    def {identifier.split('.')[-1]}(self): self._render()\n"
            (scripts / (module + ".py")).write_text(source)
        (scripts / "test_slides_2026_11_06.py").write_text("print('owned legacy slides check')\n")
        gate_controller = root / "gate_controller.py"
        gate_controller.write_text(textwrap.dedent("""
            import json, os, sys
            from pathlib import Path
            root = Path(__file__).resolve().parent
            sys.path.insert(0, str(root / 'scripts/adhoc'))
            import ci_scheduling as scheduling
            metadata = json.loads((root / 'remainder-metadata.json').read_text())
            output = Path(os.environ['PROTSTRUCT_CI_TIMINGS_DIR'])
            output.mkdir()
            if os.environ.get('PROTSTRUCT_STAGE4_RENDER_REQUIRED') != '1':
                raise RuntimeError('owned gate requires rendering')
            reports = [scheduling._schedule(
                root / 'scripts' / (scheduling.MODULE + '.py'),
                scheduling.MODULE, scheduling.GROUPS,
                output / ('primary-' + scheduling.MODULE), metadata, delegate=True,
            )]
            for suite, module in scheduling.STAGE4_MODULES.items():
                reports.append(scheduling._stage4(
                    root / 'scripts' / (module + '.py'), module,
                    output / ('primary-' + module), metadata,
                    render_ids=scheduling.STAGE4_RENDER_IDS[suite], render_required=True,
                ))
            raise SystemExit(0 if all(report['success'] for report in reports) else 1)
        """))
        # Quoted environment values carry the owned paths into the tiny gate.
        (scripts / "validate.sh").write_text(
            "#!/usr/bin/env bash\nset -euo pipefail\n"
            '[[ "$#" == 1 && "$1" == "--ci-stage3-delegate" ]] || exit 29\n'
            'exec "$OWNED_CI_PYTHON" "$OWNED_CI_ROOT/gate_controller.py"\n'
        )
        controller = root / "aggregate_controller.py"
        controller.write_text(textwrap.dedent(r"""
            import copy, importlib.util, json, os, platform, shutil, sys
            from pathlib import Path
            root = Path(__file__).resolve().parent
            sys.path.insert(0, str(root / 'scripts/adhoc'))
            import ci_scheduling as scheduling

            def metadata(job, attempt=1):
                return {
                    'checkout_sha': 'a' * 40, 'reported_pr_head_sha': None,
                    'python_executable': sys.executable, 'python_version': sys.version,
                    'platform': platform.platform(), 'actual_os': platform.system(),
                    'helper_path': str(Path(scheduling.__file__).resolve()),
                    'helper_sha256': scheduling._source_digest(Path(scheduling.__file__).resolve()),
                    'repository_root': str(root), 'source_pins': scheduling._source_pins(),
                    'reported_ci': {
                        'workflow': 'owned', 'run_id': '11', 'run_attempt': str(attempt),
                        'job': job, 'event': 'workflow_dispatch',
                    },
                    'synthetic': True,
                }

            label = {'Linux': 'ubuntu-latest', 'Darwin': 'macos-latest'}[platform.system()]
            produced = root / 'produced'
            produced.mkdir()
            reports = []
            for group in scheduling.GROUPS:
                report = scheduling._schedule(
                    root / 'scripts' / (scheduling.MODULE + '.py'), scheduling.MODULE,
                    scheduling.GROUPS, produced / ('stage3-' + group),
                    metadata('stage3'), selected_group=group,
                )
                reports.append(report)
            reports.append(scheduling._schedule(
                root / 'scripts' / (scheduling.MODULE + '.py'), scheduling.MODULE,
                scheduling.GROUPS, produced / 'stage3-A-attempt2',
                metadata('stage3', 2), selected_group='A',
            ))
            remainder_root = produced / 'remainder-lane'
            remainder_root.mkdir()
            for suite, module in scheduling.STAGE4_MODULES.items():
                reports.append(scheduling._stage4(
                    root / 'scripts' / (module + '.py'), module,
                    remainder_root / ('probe-' + suite), metadata('remainder'),
                    render_ids=scheduling.STAGE4_RENDER_IDS[suite], absence_probe=True,
                ))
            package = root / 'scripts/matplotlib'
            package.mkdir()
            (package / '__init__.py').write_text('OWNED = True\n')
            (root / 'remainder-metadata.json').write_text(json.dumps(metadata('remainder')))
            reports.append(scheduling._remainder(remainder_root / 'remainder', metadata('remainder')))
            reports.append(scheduling._suite(
                remainder_root / 'oldslides', 'test_slides_2026_11_06',
                [str(root / '.venv/bin/python'), str(root / 'scripts/test_slides_2026_11_06.py')],
                metadata('remainder'), 'primary',
            ))
            assert reports[-1]['metadata']['python_executable'] == sys.executable
            assert reports[-1]['metadata']['python_executable'] != reports[-1]['command'][0]
            if not all(report['success'] for report in reports):
                (root / 'results.json').write_text(json.dumps({'production_failures': reports}))
                raise SystemExit(3)
            gate_command = json.loads((remainder_root / 'remainder/gate-command/summary.json').read_text())
            diagnostics_binding = {
                'expected': str(remainder_root / 'gate-slides-diagnostics'),
                'recorded': gate_command['identity']['environment_overrides'].get('SLIDES_DIAGNOSTICS_DIR'),
            }

            baseline = root / 'baseline-artifacts'
            baseline.mkdir()
            def artifact(lane, attempt=1):
                return 'ci1851-' + label + '-11-' + str(attempt) + '-' + lane
            for group in scheduling.GROUPS:
                shutil.copytree(produced / ('stage3-' + group), baseline / artifact('stage3-' + group))
            shutil.copytree(remainder_root, baseline / artifact('remainder'))
            retry = root / 'retry-artifact'
            shutil.copytree(produced / 'stage3-A-attempt2', retry)
            # Aggregation must use downloaded evidence, not dereference producer paths.
            produced.rename(root / 'producer-paths-now-unavailable')
            aggregate_results = {}
            result_root = root / 'aggregate-results'
            result_root.mkdir()
            current = metadata('validate', 2)
            os.environ['PROTSTRUCT_CI_REMAINDER_RESULT'] = 'success'
            os.environ['PROTSTRUCT_CI_STAGE3_RESULT'] = 'success'

            def trial(name, mutate=None, *, needs=None, current_metadata=None):
                downloaded = root / ('downloaded-' + name)
                shutil.copytree(baseline, downloaded)
                if mutate is not None:
                    mutate(downloaded)
                previous = {}
                for key, value in (needs or {}).items():
                    previous[key] = os.environ.get(key)
                    if value is None:
                        os.environ.pop(key, None)
                    else:
                        os.environ[key] = value
                try:
                    report = scheduling._aggregate(
                        downloaded, result_root / name,
                        copy.deepcopy(current if current_metadata is None else current_metadata), label,
                    )
                finally:
                    for key, value in previous.items():
                        if value is None:
                            os.environ.pop(key, None)
                        else:
                            os.environ[key] = value
                aggregate_results[name] = report

            def change_json(path, change):
                value = json.loads(path.read_text())
                change(value)
                path.write_text(json.dumps(value))

            def change_report(directory, change):
                # Keep startup and completion metadata mutually consistent so
                # cross-producer validation, rather than a stale pair, rejects it.
                for filename in ('started.json', 'summary.json'):
                    change_json(directory / filename, change)

            a = artifact('stage3-A')
            remainder = artifact('remainder')
            trial('relocated_carried_attempt1')
            for field, value in (
                ('checkout_sha', 'b' * 40), ('helper_sha256', 'c' * 64),
                ('actual_os', 'foreign-os'), ('reported_pr_head_sha', 'd' * 40),
            ):
                trial('metadata_' + field, lambda d, field=field, value=value:
                      change_report(d / a,
                                  lambda row: row['metadata'].__setitem__(field, value)))
            for field, value in (
                ('workflow', 'foreign'), ('run_id', '12'), ('job', 'remainder'),
                ('event', 'push'), ('run_attempt', '2'),
            ):
                trial('ci_' + field, lambda d, field=field, value=value:
                      change_report(d / a,
                                  lambda row: row['metadata']['reported_ci'].__setitem__(field, value)))
            trial('source_pins', lambda d: change_report(
                d / a,
                lambda row: row['metadata']['source_pins'].__setitem__('scripts/validate.sh', '0' * 64)))
            trial('source_identity', lambda d: change_report(
                d / a, lambda row: row['identity'].__setitem__('source_sha256', '0' * 64)))
            trial('canary_promotion', lambda d: change_report(
                d / a,
                lambda row: (row['identity'].__setitem__('coverage_mode', 'helper-canary'),
                             row.__setitem__('full_coverage', True))))
            trial('missing_lane', lambda d: shutil.rmtree(d / artifact('stage3-D')))
            trial('unexpected_artifact_entry', lambda d: (d / 'unrecognized.txt').write_text('owned\n'))
            def overlap(d):
                shutil.rmtree(d / artifact('stage3-B'))
                shutil.copytree(d / a, d / artifact('stage3-B'))
            trial('overlapping_group', overlap)
            for relative in (
                'summary.json', 'started.json', 'discovery/receipt.json',
                'A/request.json', 'A/receipt.json', 'A/process.json',
                'A/started.json', 'A/process-started.json', 'A/output.log',
            ):
                trial('missing_' + relative.replace('/', '_').replace('.', '_'),
                      lambda d, relative=relative: (d / a / relative).unlink())
            trial('malformed_receipt', lambda d: (d / a / 'A/receipt.json').write_text('{broken'))
            for kind in ('skip', 'error'):
                trial('method_' + kind, lambda d, kind=kind: change_json(
                    d / a / 'A/receipt.json', lambda row: row['terminals'][0].__setitem__(
                        'events', [{'kind': kind, 'detail': 'owned invalid outcome'}])))
            trial('failed_process', lambda d: change_json(
                d / a / 'A/process.json', lambda row: row.__setitem__('returncode', 7)))
            trial('missing_terminal', lambda d: change_json(
                d / a / 'A/receipt.json', lambda row: row['terminals'].pop()))
            trial('failed_remainder', lambda d: change_json(
                d / remainder / 'remainder/summary.json', lambda row: row.__setitem__('success', False)))
            trial('failed_remainder_process', lambda d: change_json(
                d / remainder / 'remainder/gate-command/process.json',
                lambda row: row.__setitem__('returncode', 7)))
            def change_diagnostics_binding(d, value):
                directory = d / remainder / 'remainder/gate-command'
                def change(row):
                    environment = row['identity']['environment_overrides']
                    if value is None:
                        environment.pop('SLIDES_DIAGNOSTICS_DIR')
                    else:
                        environment['SLIDES_DIAGNOSTICS_DIR'] = value
                # Keep all copies mutually consistent; the fixed expected
                # environment must reject the missing or redirected binding.
                for filename in ('started.json', 'summary.json', 'process-started.json', 'process.json'):
                    change_json(directory / filename, change)
            trial('missing_diagnostics_binding', lambda d: change_diagnostics_binding(d, None))
            trial('changed_diagnostics_binding', lambda d: change_diagnostics_binding(
                d, str(remainder_root / 'other-slides-diagnostics')))
            trial('missing_oldslides', lambda d:
                  (d / remainder / 'oldslides/process.json').unlink())
            def wrong_oldslides_interpreter(d):
                command = [sys.executable, str(root / 'scripts/test_slides_2026_11_06.py')]
                def rewrite(row):
                    row['identity']['command_sha256'] = scheduling._digest(command)
                    if 'command' in row:
                        row['command'] = command
                for filename in ('started.json', 'summary.json', 'process-started.json', 'process.json'):
                    change_json(d / remainder / 'oldslides' / filename, rewrite)
            trial('wrong_oldslides_interpreter', wrong_oldslides_interpreter)
            if 'thin command receipt has the wrong command' not in aggregate_results['wrong_oldslides_interpreter']['error']:
                raise RuntimeError('owned wrong interpreter did not reach exact-command guard')
            trial('missing_gate_delegation', lambda d:
                  (d / remainder / 'gate/primary-test_phenix_stage3_bundle/discovery/receipt.json').unlink())
            plot_full = Path('gate/primary-test_phenix_stage4_plots')
            trial('missing_required_render', lambda d:
                  (d / remainder / plot_full / 'suite/receipt.json').unlink())
            trial('stage4_phase_promotion', lambda d: change_json(
                d / remainder / plot_full / 'suite/request.json',
                lambda row: row.__setitem__('phase', 'run')))
            def promote_probe(d):
                shutil.rmtree(d / remainder / plot_full)
                shutil.copytree(d / remainder / 'probe-plots', d / remainder / plot_full)
            trial('probe_as_required', promote_probe)
            trial('required_render_skip', lambda d: change_json(
                d / remainder / plot_full / 'suite/receipt.json',
                lambda row: row['terminals'][0].__setitem__(
                    'events', [{'kind': 'skip', 'detail': 'owned improper required skip'}])))
            for key in ('PROTSTRUCT_CI_REMAINDER_RESULT', 'PROTSTRUCT_CI_STAGE3_RESULT'):
                for value in ('failure', 'cancelled', None):
                    trial('needs_' + key + '_' + str(value), needs={key: value})
            def with_retry(d):
                shutil.copytree(retry, d / artifact('stage3-A', 2))
            trial('highest_attempt2', with_retry)
            def corrupt_older(d):
                with_retry(d)
                (d / a / 'summary.json').write_text('{obsolete broken')
            trial('valid_newer_ignores_older', corrupt_older)
            def failed_newer(d):
                with_retry(d)
                change_json(d / artifact('stage3-A', 2) / 'A/process.json',
                            lambda row: row.__setitem__('returncode', 7))
            trial('no_fallback_failed_newer', failed_newer)
            def incomplete_newer(d):
                with_retry(d)
                (d / artifact('stage3-A', 2) / 'summary.json').unlink()
            trial('no_fallback_incomplete_newer', incomplete_newer)
            trial('future_artifact', lambda d:
                  shutil.copytree(retry, d / artifact('stage3-A', 3)))
            startup_checks = []
            startup_positives = []
            roots = (
                ('stage3', baseline / a),
                ('stage4_probe', baseline / remainder / 'probe-plots'),
                ('stage4_required', baseline / remainder / plot_full),
                ('remainder', baseline / remainder / 'remainder'),
                ('aggregate', result_root / 'relocated_carried_attempt1'),
            )
            for mode, directory in roots:
                scheduling._read_success(directory)
                startup_positives.append(mode)
                path = directory / 'started.json'
                original_bytes = path.read_bytes()
                original = json.loads(original_bytes)
                mutations = {
                    'missing_success': lambda row: row.pop('success'),
                    'success_true': lambda row: row.update(success=True),
                    'success_integer_false': lambda row: row.update(success=0),
                    'full_coverage_true': lambda row: row.update(full_coverage=True),
                    'full_coverage_integer_false': lambda row: row.update(full_coverage=0),
                    'missing_error': lambda row: row.pop('error'),
                    'reported_error': lambda row: row.update(error='owned startup error'),
                    'nonempty_partitions': lambda row: row.update(partitions={'owned': {}}),
                    'unexpected_complete': lambda row: row.update(complete=False),
                }
                if mode == 'stage3':
                    mutations['wrong_partitions_type'] = lambda row: row.update(partitions=[])
                elif mode.startswith('stage4'):
                    mutations.update({
                        'method_inventory_complete': lambda row: row.update(method_inventory_complete=True),
                        'completed_render_coverage': lambda row: row.update(render_coverage='required-complete'),
                        'numeric_absence_probe': lambda row: row.update(absence_probe=0),
                        'numeric_render_required': lambda row: row.update(render_required=1),
                    })
                elif mode == 'remainder':
                    mutations.update({
                        'gate_completed': lambda row: row.update(gate_completed=True),
                        'numeric_gate_completed': lambda row: row.update(gate_completed=0),
                        'not_delegated': lambda row: row.update(stage3_delegated=False),
                        'numeric_delegated': lambda row: row.update(stage3_delegated=1),
                    })
                elif mode == 'aggregate':
                    mutations['selected_artifacts'] = lambda row: row.update(selected_artifacts={'stage3-A': {}})
                for name, mutate in mutations.items():
                    changed = copy.deepcopy(original)
                    mutate(changed)
                    try:
                        path.write_text(json.dumps(changed))
                        try:
                            scheduling._read_success(directory)
                        except ValueError:
                            rejected = True
                        else:
                            rejected = False
                    finally:
                        path.write_bytes(original_bytes)
                    startup_checks.append({'mode': mode, 'mutation': name, 'rejected': rejected})
                scheduling._read_success(directory)
            # Thin startup has its own legitimate two-key shape.
            scheduling._read_success(baseline / remainder / 'oldslides')
            startup_positives.append('thin')
            # Pin a genuinely failing gate before any metadata or probe exists.
            # A marker written by the command proves that execution, rather
            # than stale-source admission, caused the observed failure.
            failure_root = root / 'failure-repository'
            failure_helper = failure_root / 'scripts/adhoc/ci_scheduling.py'
            failure_helper.parent.mkdir(parents=True)
            shutil.copy2(Path(scheduling.__file__), failure_helper)
            for relative in scheduling.SOURCE_PATHS:
                destination = failure_root / relative
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(root / relative, destination)
            for filename in ('owned_builder.py', 'owned_product.py'):
                shutil.copy2(root / 'scripts' / filename, failure_root / 'scripts' / filename)
            (failure_root / 'scripts/validate.sh').write_text(
                '#!/usr/bin/env bash\nset -euo pipefail\n'
                '[[ "$#" == 1 && "$1" == "--ci-stage3-delegate" ]] || exit 29\n'
                'exec "$OWNED_CI_PYTHON" "$OWNED_FAILURE_CI_ROOT/gate_failure_controller.py"\n'
            )
            (failure_root / 'gate_failure_controller.py').write_text(
                'import os\nfrom pathlib import Path\n'
                "diagnostics = Path(os.environ['SLIDES_DIAGNOSTICS_DIR'])\n"
                'diagnostics.mkdir(parents=True)\n'
                "(diagnostics / 'owned-gate-failure.txt').write_text('owned gate ran before exit 7\\n')\n"
                "print('owned gate failure diagnostics retained')\n"
                'raise SystemExit(7)\n'
            )
            spec = importlib.util.spec_from_file_location('owned_failure_ci_scheduling', failure_helper)
            failure_scheduling = importlib.util.module_from_spec(spec)
            sys.modules[spec.name] = failure_scheduling
            spec.loader.exec_module(failure_scheduling)
            failure_metadata = metadata('remainder')
            failure_metadata.update({
                'repository_root': str(failure_root),
                'helper_path': str(failure_helper),
                'helper_sha256': failure_scheduling._source_digest(failure_helper),
                'source_pins': failure_scheduling._source_pins(),
            })
            pinned_failure_gate = failure_metadata['source_pins']['scripts/validate.sh']
            failure_output = failure_root / 'receipts'
            failure_output.mkdir()
            failure_probes = []
            for suite, module in failure_scheduling.STAGE4_MODULES.items():
                failure_probes.append(failure_scheduling._stage4(
                    failure_root / 'scripts' / (module + '.py'), module,
                    failure_output / ('probe-' + suite), failure_metadata,
                    render_ids=failure_scheduling.STAGE4_RENDER_IDS[suite], absence_probe=True,
                ))
            package = failure_root / 'scripts/matplotlib'
            package.mkdir()
            (package / '__init__.py').write_text('OWNED = True\n')
            previous_failure_root = os.environ.get('OWNED_FAILURE_CI_ROOT')
            os.environ['OWNED_FAILURE_CI_ROOT'] = str(failure_root)
            try:
                failed_remainder = failure_scheduling._remainder(
                    failure_output / 'remainder', failure_metadata,
                )
            finally:
                if previous_failure_root is None:
                    os.environ.pop('OWNED_FAILURE_CI_ROOT', None)
                else:
                    os.environ['OWNED_FAILURE_CI_ROOT'] = previous_failure_root
            failed_command = json.loads(
                (failure_output / 'remainder/gate-command/summary.json').read_text())
            diagnostic_marker = failure_output / 'gate-slides-diagnostics/owned-gate-failure.txt'
            try:
                failure_scheduling._verify_remainder(
                    failure_output, failure_metadata, require_oldslides=False,
                )
            except ValueError:
                failed_promotion_rejected = True
            else:
                failed_promotion_rejected = False
            failure_evidence = {
                'probes_passed': all(report['success'] for report in failure_probes),
                'pinned_gate_sha256': pinned_failure_gate,
                'current_gate_sha256': failure_scheduling._source_digest(failure_root / 'scripts/validate.sh'),
                'remainder': failed_remainder,
                'command_returncode': failed_command['returncode'],
                'command_success': failed_command['success'],
                'command_error': failed_command['error'],
                'diagnostic_marker': diagnostic_marker.read_text() if diagnostic_marker.is_file() else None,
                'recorded_diagnostics': failed_command['identity']['environment_overrides'].get('SLIDES_DIAGNOSTICS_DIR'),
                'expected_diagnostics': str(failure_output / 'gate-slides-diagnostics'),
                'oldslides_exists': (failure_output / 'oldslides').exists(),
                'promotion_rejected': failed_promotion_rejected,
            }
            (root / 'results.json').write_text(json.dumps({
                'production_success': True, 'results': aggregate_results,
                'expected_discovered': reports[0]['discovered_ids'],
                'producer_paths_absent': not produced.exists(),
                'startup_checks': startup_checks, 'startup_positives': startup_positives,
                'diagnostics_binding': diagnostics_binding, 'gate_failure': failure_evidence,
            }))
        """))
        env = os.environ.copy()
        # This owned synthetic multi-lane workflow is a standalone invocation:
        # its shards/probes must independently own groups, while its real tiny
        # remainder gate must pass custody to its application children.
        for key in ("PYTHONPATH", "PYTHONHOME", "PROTSTRUCT_STAGE4_RENDER_REQUIRED",
                    scheduling._CUSTODY_ENV):
            env.pop(key, None)
        env.update({
            "GITHUB_ACTIONS": "true", "PYTHONDONTWRITEBYTECODE": "1",
            "OWNED_CI_PYTHON": str(python), "OWNED_CI_ROOT": str(root),
        })
        result = subprocess.run(
            [str(python), str(controller)], env=env, text=True, capture_output=True, timeout=120,
        )
        evidence = json.loads((root / "results.json").read_text()) if (root / "results.json").exists() else {}
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr + repr(evidence))
        self.assertTrue(evidence["production_success"])
        self.assertTrue(evidence["producer_paths_absent"])
        self.assertEqual(evidence["diagnostics_binding"]["recorded"],
                         evidence["diagnostics_binding"]["expected"])
        failure = evidence["gate_failure"]
        self.assertTrue(failure["probes_passed"])
        self.assertEqual(failure["pinned_gate_sha256"], failure["current_gate_sha256"])
        self.assertFalse(failure["remainder"]["success"])
        self.assertFalse(failure["remainder"]["full_coverage"])
        self.assertFalse(failure["remainder"]["gate_completed"])
        self.assertTrue(failure["remainder"]["stage3_delegated"])
        self.assertIsNotNone(failure["remainder"]["error"])
        self.assertEqual(failure["command_returncode"], 7)
        self.assertFalse(failure["command_success"])
        self.assertIsNone(failure["command_error"])
        self.assertEqual(failure["diagnostic_marker"], "owned gate ran before exit 7\n")
        self.assertEqual(failure["recorded_diagnostics"], failure["expected_diagnostics"])
        self.assertFalse(failure["oldslides_exists"])
        self.assertTrue(failure["promotion_rejected"])
        self.assertEqual(set(evidence["startup_positives"]), {
            "stage3", "stage4_probe", "stage4_required", "remainder", "aggregate", "thin",
        })
        self.assertTrue(evidence["startup_checks"])
        for control in evidence["startup_checks"]:
            with self.subTest(startup_control=control):
                self.assertTrue(control["rejected"])
        passing = {"relocated_carried_attempt1", "highest_attempt2", "valid_newer_ignores_older"}
        for name, report in evidence["results"].items():
            with self.subTest(control=name):
                self.assertEqual(report["success"], name in passing, report.get("error"))
                self.assertEqual(report["full_coverage"], name in passing)
                if name in passing:
                    self.assertEqual(report["discovered_ids"], evidence["expected_discovered"])
                    self.assertEqual(len(report["assigned_ids"]), len(set(report["assigned_ids"])))
                    self.assertEqual(set(report["assigned_ids"]), set(report["discovered_ids"]))
        for name in ("highest_attempt2", "valid_newer_ignores_older"):
            self.assertEqual(evidence["results"][name]["selected_artifacts"]["stage3-A"]["producer_attempt"], 2)
            self.assertEqual(evidence["results"][name]["selected_artifacts"]["stage3-B"]["producer_attempt"], 1)

    def test_assignment_rejects_missing_duplicate_unknown_and_empty(self):
        ids = ["owned_ci_fixture.TestA.test_one", "owned_ci_fixture.TestB.test_two"]
        for groups in (
            {"A": ["TestA"]}, {"A": ["TestA", "TestB"], "B": ["TestB"]},
            {"A": ["TestA", "TestB", "Unknown"]}, {"A": [], "B": ["TestA", "TestB"]},
        ):
            with self.subTest(groups=groups), self.assertRaises(ValueError):
                scheduling._partitions(ids, "owned_ci_fixture", groups)
        for invalid in ([], ids + ids, ["other.TestA.test_one"]):
            with self.subTest(ids=invalid), self.assertRaises(ValueError):
                scheduling._partitions(invalid, "owned_ci_fixture", {"A": ["TestA"]})

    def test_verified_source_executes_despite_timestamp_valid_stale_bytecode(self):
        directory = self.root / "stale_bytecode"
        directory.mkdir()
        source = directory / "owned_ci_fixture.py"
        passing = "import unittest\nclass TestOwned(unittest.TestCase):\n    def test_one(self): self.assertTrue(True )\n"
        failing = passing.replace("True ", "False")
        self.assertEqual(len(passing), len(failing))
        source.write_text(passing, encoding="utf-8")
        stat = source.stat()
        cache = Path(py_compile.compile(
            str(source), doraise=True,
            invalidation_mode=py_compile.PycInvalidationMode.TIMESTAMP,
        ))
        old_cache = cache.read_bytes()
        source.write_text(failing, encoding="utf-8")
        os.utime(source, ns=(stat.st_atime_ns, stat.st_mtime_ns))
        report = scheduling._schedule(
            source, "owned_ci_fixture", {"A": ["TestOwned"]},
            directory / "receipts", self.metadata,
        )
        self.assertFalse(report["success"])
        self.assertEqual(report["identity"]["source_sha256"], scheduling._source_digest(source))
        receipt = json.loads((directory / "receipts" / "A" / "receipt.json").read_text())
        self.assertEqual(receipt["terminals"][0]["events"][0]["kind"], "failure")
        self.assertEqual(cache.read_bytes(), old_cache)
        fresh, _ = self.run_fixture("""
            import importlib
            import sys
            import unittest
            class TestOwned(unittest.TestCase):
                def test_one(self):
                    current = importlib.import_module(__name__)
                    self.assertIs(current, sys.modules[__name__])
                    self.assertIs(current.__dict__, globals())
                    self.assertEqual(__spec__.name, 'owned_ci_fixture')
                    self.assertIs(__loader__, __spec__.loader)
                    self.assertEqual(__package__, '')
                    self.assertTrue(__file__.endswith('owned_ci_fixture.py'))
        """, name="fresh_source")
        self.assertTrue(fresh["success"], fresh["error"])

    def test_source_controls_annotation_semantics(self):
        eager, _ = self.run_fixture("""
            import unittest
            def annotated(value: int) -> int:
                return value
            class TestOwned(unittest.TestCase):
                def test_one(self):
                    self.assertIs(annotated.__annotations__['value'], int)
                    self.assertIs(annotated.__annotations__['return'], int)
        """, name="eager_annotations")
        self.assertTrue(eager["success"], eager["error"])

        undefined, output = self.run_fixture("""
            import unittest
            def annotated(value: UndefinedAnnotation):
                return value
            class TestOwned(unittest.TestCase):
                def test_one(self): pass
        """, name="undefined_eager_annotation")
        self.assertFalse(undefined["success"])
        receipt = json.loads((output / "discovery" / "receipt.json").read_text())
        self.assertIn("NameError", receipt["error"])
        self.assertIn("UndefinedAnnotation", receipt["error"])

        delayed, _ = self.run_fixture("""
            from __future__ import annotations
            import unittest
            def annotated(value: UndefinedAnnotation) -> int:
                return value
            class TestOwned(unittest.TestCase):
                def test_one(self):
                    self.assertEqual(annotated.__annotations__['value'], 'UndefinedAnnotation')
                    self.assertEqual(annotated.__annotations__['return'], 'int')
        """, name="explicit_delayed_annotations")
        self.assertTrue(delayed["success"], delayed["error"])

    def test_fresh_globals_and_same_leaf_in_separate_owned_roots(self):
        reports = []
        for name in ("first", "second"):
            source = """
                import unittest
                from pathlib import Path
                STATE = 0
                class TestA(unittest.TestCase):
                    def test_one(self):
                        global STATE
                        self.assertEqual(STATE, 0)
                        STATE += 1
                        self.assertEqual(Path(__file__).parent.name, ROOT_NAME)
                class TestB(unittest.TestCase):
                    def test_two(self):
                        global STATE
                        self.assertEqual(STATE, 0)
                        STATE += 1
                        self.assertEqual(Path(__file__).parent.name, ROOT_NAME)
            """.replace("ROOT_NAME", repr(name))
            report, output = self.run_fixture(
                source, name=name, groups={"A": ["TestA"], "B": ["TestB"]}
            )
            self.assertTrue(report["success"], report["error"])
            self.assertTrue(report["full_coverage"])
            self.assertNotIn("owned_ci_fixture", sys.modules)
            reports.append(report)
            for label in ("A", "B"):
                receipt = report["partitions"][label]
                self.assertEqual(len(receipt["started_ids"]), 1)
                self.assertEqual(len(receipt["terminals"]), 1)
                for key in ("import_seconds", "loader_seconds", "suite_seconds",
                            "fixture_and_framework_residual_seconds"):
                    self.assertGreaterEqual(receipt[key], 0)
                self.assertTrue((output / label / "output.log").is_file())
        self.assertNotEqual(reports[0]["identity"]["run_id"], reports[1]["identity"]["run_id"])
        self.assertNotEqual(reports[0]["identity"]["source_sha256"], reports[1]["identity"]["source_sha256"])

    def test_failure_controls_use_actual_child_path(self):
        controls = {
            "failure": "def test_one(self): self.fail('owned failure')",
            "error": "def test_one(self): raise RuntimeError('owned error')",
            "subtest_failure": """def test_one(self):
    with self.subTest(case='owned'): self.fail('subtest failure')""",
            "subtest_error": """def test_one(self):
    with self.subTest(case='owned'): raise RuntimeError('subtest error')""",
            "setup": "def setUp(self): raise RuntimeError('setup')\ndef test_one(self): pass",
            "teardown": "def tearDown(self): raise RuntimeError('teardown')\ndef test_one(self): pass",
            "double_error": "def tearDown(self): raise RuntimeError('teardown')\ndef test_one(self): raise RuntimeError('body')",
            "class_setup": "@classmethod\ndef setUpClass(cls): raise RuntimeError('class setup')\ndef test_one(self): pass",
            "class_cleanup": """@classmethod
def setUpClass(cls):
    def broken(): raise RuntimeError('class cleanup')
    cls.addClassCleanup(broken)
def test_one(self): pass""",
            "expected_failure": "@unittest.expectedFailure\ndef test_one(self): self.fail('expected')",
            "unexpected_success": "@unittest.expectedFailure\ndef test_one(self): pass",
        }
        for name, body in controls.items():
            source = "import unittest\nclass TestOwned(unittest.TestCase):\n" + textwrap.indent(body, "    ") + "\n"
            with self.subTest(control=name):
                report, output = self.run_fixture(source, name=name)
                self.assertFalse(report["success"])
                self.assertFalse(report["full_coverage"])
                receipt = json.loads((output / "A" / "receipt.json").read_text())
                self.assertIsNotNone(receipt["error"])
                if name == "class_setup":
                    self.assertEqual(receipt["started_ids"], [])
                    self.assertEqual(receipt["terminals"], [])
                    self.assertEqual(receipt["fixture_events"][0]["kind"], "error")
                elif name == "class_cleanup":
                    self.assertEqual(len(receipt["terminals"]), 1)
                    self.assertEqual(receipt["fixture_events"][0]["kind"], "error")
                else:
                    self.assertEqual(len(receipt["terminals"]), 1)
                    events = receipt["terminals"][0]["events"]
                    if name == "double_error":
                        self.assertEqual([event["kind"] for event in events], ["error", "error"])
                    if name in {"subtest_failure", "subtest_error", "expected_failure", "unexpected_success"}:
                        self.assertIn(name, [event["kind"] for event in events])

    def test_import_loader_and_module_fixture_failures(self):
        base = "import unittest\nclass TestOwned(unittest.TestCase):\n    def test_one(self): pass\n"
        for name, source, partition in (
            ("import", "raise RuntimeError('owned import failure')\n", "discovery"),
            ("loader", base + "def load_tests(loader, tests, pattern): raise RuntimeError('owned loader failure')\n", "discovery"),
            ("module_setup", base + "def setUpModule(): raise RuntimeError('owned module fixture')\n", "A"),
        ):
            with self.subTest(control=name):
                report, output = self.run_fixture(source, name=name)
                self.assertFalse(report["success"])
                receipt = json.loads((output / partition / "receipt.json").read_text())
                self.assertIsNotNone(receipt["error"])
                self.assertTrue((output / partition / "started.json").is_file())
                self.assertTrue((output / partition / "output.log").is_file())

    def test_subtest_success_and_abrupt_child_exit(self):
        report, _ = self.run_fixture("""
            import unittest
            class TestOwned(unittest.TestCase):
                def test_one(self):
                    with self.subTest(case='owned'):
                        self.assertTrue(True)
        """, name="passing_subtest")
        self.assertTrue(report["success"], report["error"])
        events = report["partitions"]["A"]["terminals"][0]["events"]
        self.assertEqual([event["kind"] for event in events], ["subtest_success", "success"])
        report, output = self.run_fixture("""
            import os
            import unittest
            class TestOwned(unittest.TestCase):
                def test_one(self): os._exit(7)
        """, name="abrupt_exit")
        self.assertFalse(report["success"])
        self.assertTrue((output / "A" / "started.json").is_file())
        self.assertFalse((output / "A" / "receipt.json").exists())
        process = json.loads((output / "A" / "process.json").read_text())
        self.assertEqual(process["returncode"], 7)

    def test_method_skip_policy_never_permits_fixture_skips(self):
        method = "import unittest\nclass TestOwned(unittest.TestCase):\n    def test_one(self): self.skipTest('owned method skip')\n"
        for allowed in (False, True):
            report, _ = self.run_fixture(method, name="method_" + str(allowed), allow_method_skips=allowed)
            self.assertEqual(report["success"], allowed)
        for name, source in (
            ("fixture_skip", "import unittest\nclass TestOwned(unittest.TestCase):\n    @classmethod\n    def setUpClass(cls): raise unittest.SkipTest('owned fixture skip')\n    def test_one(self): pass\n"),
            ("class_skip", "import unittest\n@unittest.skip('owned class skip')\nclass TestOwned(unittest.TestCase):\n    def test_one(self): pass\n"),
            ("module_skip", "import unittest\ndef setUpModule(): raise unittest.SkipTest('owned module skip')\nclass TestOwned(unittest.TestCase):\n    def test_one(self): pass\n"),
        ):
            with self.subTest(control=name):
                report, _ = self.run_fixture(source, name=name, allow_method_skips=True)
                self.assertFalse(report["success"])

    def test_receipt_corruption_and_nonzero_exit_fail_closed(self):
        report, output = self.run_fixture("""
            import unittest
            class TestOwned(unittest.TestCase):
                def test_one(self): pass
        """)
        self.assertTrue(report["success"], report["error"])
        original = output / "A"
        request = json.loads((original / "request.json").read_text())
        receipt = json.loads((original / "receipt.json").read_text())
        process = json.loads((original / "process.json").read_text())
        self.collect_fixture(original, request)
        log = original / "output.log"
        original_log = log.read_bytes()
        self.assertGreater(len(original_log), 0)
        self.assertEqual(process["output_log_bytes"], len(original_log))
        self.assertEqual(process["output_log_sha256"], hashlib.sha256(original_log).hexdigest())
        self.assertIsNone(process["output_log_error"])
        for name, replacement in (
            ("truncated", original_log[:-1]),
            ("same_length_replacement", b"X" * len(original_log)),
            ("missing", None),
        ):
            with self.subTest(log_corruption=name):
                try:
                    if replacement is None:
                        log.unlink()
                    else:
                        self.assertNotEqual(replacement, original_log)
                        log.write_bytes(replacement)
                    with self.assertRaises((OSError, ValueError)):
                        self.collect_fixture(original, request)
                finally:
                    log.write_bytes(original_log)
        self.collect_fixture(original, request)
        startup_path = original / "started.json"
        startup = json.loads(startup_path.read_text())
        self.assertEqual(startup, {"identity": request["identity"], "complete": False})
        for name, mutate in (
            ("missing_complete", lambda row: row.pop("complete")),
            ("completed", lambda row: row.update(complete=True)),
            ("integer_false", lambda row: row.update(complete=0)),
            ("string_false", lambda row: row.update(complete="false")),
            ("null_complete", lambda row: row.update(complete=None)),
            ("unexpected_key", lambda row: row.update(success=False)),
        ):
            with self.subTest(child_startup_corruption=name):
                changed = copy.deepcopy(startup)
                mutate(changed)
                try:
                    startup_path.write_text(json.dumps(changed))
                    with self.assertRaises(ValueError):
                        self.collect_fixture(original, request)
                finally:
                    startup_path.write_text(json.dumps(startup))
        self.collect_fixture(original, request)
        mutations = {
            "stale_run": lambda value: value["identity"].update(run_id="stale"),
            "stale_source": lambda value: value["identity"].update(source_sha256="stale"),
            "stale_platform": lambda value: value["identity"].update(platform="stale"),
            "stale_partition": lambda value: value["identity"].update(partition="other"),
            "stale_helper": lambda value: value["identity"].update(helper_sha256="stale"),
            "missing_completion": lambda value: value.pop("complete"),
            "missing_import_timing": lambda value: value.pop("import_seconds"),
            "malformed_timing": lambda value: value.update(suite_seconds="unknown"),
            "missing_error_status": lambda value: value.pop("error"),
            "missing_start": lambda value: value.update(started_ids=[]),
            "duplicate_start": lambda value: value["started_ids"].extend(value["started_ids"][:]),
            "unknown_start": lambda value: value.update(started_ids=["owned_ci_fixture.Unknown.test_one"]),
            "missing_terminal": lambda value: value.update(terminals=[]),
            "duplicate_terminal": lambda value: value["terminals"].extend(copy.deepcopy(value["terminals"])),
            "unknown_terminal": lambda value: value["terminals"][0].update(id="owned_ci_fixture.Unknown.test_one"),
            "missing_outcome": lambda value: value["terminals"][0].update(events=[]),
            "duplicate_discovery": lambda value: value["discovered_ids"].extend(value["discovered_ids"][:]),
        }
        for name, mutate in mutations.items():
            with self.subTest(corruption=name):
                value = copy.deepcopy(receipt)
                mutate(value)
                try:
                    (original / "receipt.json").write_text(json.dumps(value))
                    with self.assertRaises((ValueError, TypeError, AttributeError)):
                        self.collect_fixture(original, request)
                finally:
                    (original / "receipt.json").write_text(json.dumps(receipt))
        for name in ("missing", "malformed", "exit"):
            with self.subTest(corruption=name):
                try:
                    if name == "missing":
                        (original / "receipt.json").unlink()
                    elif name == "malformed":
                        (original / "receipt.json").write_text("{broken")
                    else:
                        failed = {**process, "returncode": 7}
                        (original / "process.json").write_text(json.dumps(failed))
                    with self.assertRaises((OSError, ValueError)):
                        self.collect_fixture(original, request)
                finally:
                    (original / "receipt.json").write_text(json.dumps(receipt))
                    (original / "process.json").write_text(json.dumps(process))
        process_mutations = {
            "foreign_run": lambda value: value["identity"].update(run_id="foreign"),
            "wrong_partition": lambda value: value["identity"].update(partition="other"),
            "wrong_command": lambda value: value.update(command=[sys.executable, "-c", "pass"]),
            "negative_wall": lambda value: value.update(wall_seconds=-1),
            "infinite_wall": lambda value: value.update(wall_seconds=float("inf")),
            "nan_wall": lambda value: value.update(wall_seconds=float("nan")),
            "string_wall": lambda value: value.update(wall_seconds="0"),
            "bool_wall": lambda value: value.update(wall_seconds=False),
            "bool_exit": lambda value: value.update(returncode=False),
            "string_exit": lambda value: value.update(returncode="0"),
            "false_complete": lambda value: value.update(complete=False),
            "integer_complete": lambda value: value.update(complete=1),
            "bad_pid": lambda value: value.update(pid=True),
            "cancelled": lambda value: value.update(cancellation_signal=15),
            "unresolved_cleanup": lambda value: value["cleanup"].update(status="unresolved", group_absent_verified=False),
            "cleanup_shape": lambda value: value.update(cleanup=[]),
            "wrong_log_digest": lambda value: value.update(output_log_sha256="0" * 64),
            "malformed_log_digest": lambda value: value.update(output_log_sha256="A" * 64),
            "bool_log_size": lambda value: value.update(output_log_bytes=False),
            "float_log_size": lambda value: value.update(output_log_bytes=float(len(original_log))),
            "negative_log_size": lambda value: value.update(output_log_bytes=-1),
            "log_observation_error": lambda value: value.update(output_log_error="owned log read failed"),
        }
        for field in process:
            process_mutations["missing_" + field] = lambda value, field=field: value.pop(field)
        for name, mutate in process_mutations.items():
            with self.subTest(process_corruption=name):
                value = copy.deepcopy(process)
                mutate(value)
                try:
                    (original / "process.json").write_text(json.dumps(value))
                    with self.assertRaises((ValueError, TypeError, AttributeError)):
                        self.collect_fixture(original, request)
                finally:
                    (original / "process.json").write_text(json.dumps(process))
        for malformed in ({"returncode": 0}, [], None, "{broken"):
            with self.subTest(process_shape=malformed):
                try:
                    (original / "process.json").write_text(
                        malformed if isinstance(malformed, str) else json.dumps(malformed)
                    )
                    with self.assertRaises((ValueError, TypeError, AttributeError)):
                        self.collect_fixture(original, request)
                finally:
                    (original / "process.json").write_text(json.dumps(process))
        self.collect_fixture(original, request)

    def test_canary_is_partial_and_cannot_satisfy_full_request(self):
        source = """
            import unittest
            class TestHelper(unittest.TestCase):
                def test_one(self): pass
                def test_three(self): pass
                def test_two(self): pass
            class TestOther(unittest.TestCase):
                def test_other(self): raise RuntimeError('must not run in canary')
        """
        report, output = self.run_fixture(
            source, groups={"A": ["TestHelper"], "B": ["TestOther"]},
            canary_class="TestHelper",
        )
        self.assertTrue(report["success"], report["error"])
        self.assertFalse(report["full_coverage"])
        self.assertEqual(report["identity"]["coverage_mode"], "helper-canary")
        self.assertEqual(len(report["assigned_ids"]), 3)
        self.assertEqual(len(report["discovered_ids"]), 4)
        directory = output / "helper-canary"
        request = json.loads((directory / "request.json").read_text())
        request["identity"]["coverage_mode"] = "full"
        request["expected_ids"] = report["discovered_ids"]
        with self.assertRaises(ValueError):
            self.collect_fixture(directory, request)

    def test_existing_destination_is_rejected(self):
        source = self.root / "owned_ci_fixture.py"
        source.write_text("raise RuntimeError('must not import')\n")
        with self.assertRaises(FileExistsError):
            scheduling._schedule(source, "owned_ci_fixture", {"A": ["TestOwned"]}, self.root, self.metadata)
        for name, target in (("existing_alias", self.root), ("dangling_alias", self.root / "absent")):
            alias = self.root / name
            alias.symlink_to(target, target_is_directory=True)
            with self.subTest(alias=name), self.assertRaises(FileExistsError):
                scheduling._schedule(source, "owned_ci_fixture", {"A": ["TestOwned"]}, alias, self.metadata)

    @unittest.skipUnless(os.name == "posix", "POSIX launcher cancellation")
    def test_external_signal_allows_launcher_to_reap_resistant_child(self):
        launcher = self.root / "launcher"
        launcher.mkdir()
        output = self.root / "suite"
        ready = self.root / "ready"
        worker = self.root / "worker.py"
        worker.write_text(
            "import os, signal, time\nfrom pathlib import Path\n"
            "signal.signal(signal.SIGTERM, signal.SIG_IGN)\n"
            f"Path({str(ready)!r}).write_text(str(os.getpid()))\n"
            "time.sleep(25)\n"
        )
        command = [
            sys.executable, str(_ADHOC / "ci_scheduling.py"), "suite",
            "--name", "test_signal", "--output-dir", str(output), "--", sys.executable, str(worker),
        ]
        write = scheduling._write_new

        def cancel(path, record):
            write(path, record)
            if path == launcher / "process-started.json":
                deadline = time.monotonic() + 8
                while not ready.exists() and time.monotonic() < deadline:
                    time.sleep(0.01)
                self.assertTrue(ready.exists())
                self.assertTrue(callable(signal.getsignal(signal.SIGTERM)))
                signal.raise_signal(signal.SIGTERM)

        with mock.patch.object(scheduling, "_write_new", cancel):
            with self.assertRaisesRegex(InterruptedError, "SIGTERM"):
                scheduling._run_commands([(launcher, command, {"suite": "test_signal"})],
                                         2, suite_launchers=True)
        parent = json.loads((launcher / "process.json").read_text())
        self.assertEqual(parent["cancellation_signal"], signal.SIGTERM)
        self.assertNotIn("stopped_after_failure", parent)
        child = json.loads((output / "process.json").read_text())
        self.assertEqual(child["pid"], int(ready.read_text()))
        self.assertTrue(child["cleanup"]["leader_reaped"])
        self.assertEqual(child["returncode"], -signal.SIGKILL)

    @unittest.skipUnless(os.name == "posix", "POSIX process group signalling")
    def test_group_signal_distinguishes_missing_group_and_exited_leader(self):
        for missing in (True, False):
            with self.subTest(missing=missing):
                process = mock.Mock(pid=123)
                process.poll.return_value = None if missing else 19
                error = ProcessLookupError() if missing else None
                with mock.patch.object(scheduling, "_group_exists", side_effect=[True] + [False] * 6), \
                        mock.patch.object(os, "killpg", side_effect=error):
                    record = scheduling._stop_owned(process, term_grace=0.1)
                self.assertEqual(record["signals"], [] if missing else ["SIGTERM"])
                self.assertFalse(record.get("leader_running_at_signal"))

    def test_fail_fast_preserves_peer_exit_during_first_receipt(self):
        # Release the peer after polling, while the first failure is being recorded.
        for status in (0, 19):
            with self.subTest(status=status):
                first = self.root / f"failure-{status}"
                peer = self.root / f"peer-{status}"
                first.mkdir()
                peer.mkdir()
                ready = peer / "release"
                worker = peer / "worker.py"
                worker.write_text(
                    "import time\nfrom pathlib import Path\n"
                    "deadline = time.monotonic() + 5\n"
                    f"while not Path({str(ready)!r}).exists():\n"
                    "    if time.monotonic() > deadline: raise RuntimeError('peer never released')\n"
                    "    time.sleep(0.01)\n"
                    f"raise SystemExit({status})\n"
                )
                jobs = [
                    (first, [sys.executable, "-c", "raise SystemExit(13)"], {"suite": "first"}),
                    (peer, [sys.executable, str(worker)], {"suite": "peer"}),
                ]
                write = scheduling._write_new
                popen = subprocess.Popen
                children = []

                def launch(*args, **kwargs):
                    children.append(popen(*args, **kwargs))
                    return children[-1]

                def release(path, record):
                    write(path, record)
                    if path == first / "process.json":
                        ready.touch()
                        children[1].wait(timeout=5)

                with mock.patch.object(subprocess, "Popen", launch), \
                        mock.patch.object(scheduling, "_write_new", release):
                    records = scheduling._run_commands(jobs, 2, suite_launchers=True)
                self.assertEqual([row["returncode"] for row in records], [13, status])
                self.assertEqual(records[1]["cleanup"]["signals"], [])
                self.assertNotIn("stopped_after_failure", records[1])

    def test_fit_suites_set_thread_limits_only_in_scheduled_children(self):
        keys = ["OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "MKL_NUM_THREADS"]
        command = [sys.executable, "-c",
                   "import json, os, sys\nprint(json.dumps({k: os.environ[k] for k in sys.argv[1:]}))", *keys]
        inherited = dict.fromkeys(keys, "3")
        limits = dict.fromkeys(keys, "1")
        with mock.patch.dict(os.environ, inherited):
            for name in ("test_fixed_population", "test_fixed_validation", "test_solver_stability", "other"):
                out = self.root / name
                with contextlib.redirect_stdout(io.StringIO()):
                    report = scheduling._suite(out, name, command, self.metadata, "primary")
                self.assertTrue(report["success"], report["error"])
                self.assertEqual(report["identity"]["environment_overrides"], {} if name == "other" else limits)
                self.assertEqual(json.loads((out / "output.log").read_bytes()),
                                 inherited if name == "other" else limits)
                self.assertEqual({k: os.environ[k] for k in keys}, inherited)

    def test_thin_suite_records_exact_command_exit_and_diagnostic_role(self):
        command = [sys.executable, "-c", "print('owned suite output'); raise SystemExit(7)"]
        captured = io.StringIO()
        with contextlib.redirect_stdout(captured):
            report = scheduling._suite(self.root / "suite", "owned", command, self.metadata, "diagnostic")
        self.assertEqual(report["command"], command)
        self.assertEqual(report["returncode"], 7)
        self.assertFalse(report["success"])
        self.assertFalse(report["coverage_verified"])
        self.assertEqual(report["identity"]["attempt_role"], "diagnostic")
        self.assertIn("owned suite output", captured.getvalue())
        empty_command = [sys.executable, "-c", "pass"]
        empty_output = self.root / "empty-suite"
        with contextlib.redirect_stdout(io.StringIO()):
            empty = scheduling._suite(
                empty_output, "owned-empty", empty_command, self.metadata, "primary",
            )
        self.assertTrue(empty["success"], empty["error"])
        self.assertEqual((empty_output / "output.log").read_bytes(), b"")
        self.assertEqual(empty["output_log_bytes"], 0)
        self.assertEqual(empty["output_log_sha256"], hashlib.sha256(b"").hexdigest())
        self.assertIsNone(empty["output_log_error"])
        self.assertEqual(json.loads((empty_output / "started.json").read_text()), {
            "identity": empty["identity"], "metadata": self.metadata,
        })
        self.check_fixture_process(
            empty_output, empty["identity"], empty_command, startup_metadata=self.metadata,
        )
        empty_log = empty_output / "output.log"
        try:
            empty_log.write_bytes(b"owned replacement")
            with self.assertRaises(ValueError):
                self.check_fixture_process(
                    empty_output, empty["identity"], empty_command, startup_metadata=self.metadata,
                )
        finally:
            empty_log.write_bytes(b"")
        thin_startup_path = empty_output / "started.json"
        thin_startup = thin_startup_path.read_bytes()
        for name, mutate in (
            ("missing_metadata", lambda row: row.pop("metadata")),
            ("unexpected_complete", lambda row: row.update(complete=False)),
            ("promoted_success", lambda row: row.update(success=True)),
        ):
            with self.subTest(thin_startup_corruption=name):
                changed = json.loads(thin_startup)
                mutate(changed)
                try:
                    thin_startup_path.write_text(json.dumps(changed))
                    with self.assertRaises(ValueError):
                        self.check_fixture_process(
                            empty_output, empty["identity"], empty_command,
                            startup_metadata=self.metadata,
                        )
                finally:
                    thin_startup_path.write_bytes(thin_startup)
        self.check_fixture_process(
            empty_output, empty["identity"], empty_command, startup_metadata=self.metadata,
        )

    def test_replaced_output_path_cannot_replace_the_owned_output_stream(self):
        output = self.root / "replaced-output"
        worker = self.root / "replace_output_path.py"
        worker.write_text(
            "from pathlib import Path\n"
            "import sys\n"
            "output = Path(sys.argv[1])\n"
            "output.rename(output.with_name('original-output-retained.log'))\n"
            "output.write_text('replacement-path-only\\n', encoding='utf-8')\n"
            "print('original-stream-marker', flush=True)\n",
            encoding="utf-8",
        )
        command = [sys.executable, str(worker), str(output / "output.log")]
        with contextlib.redirect_stdout(io.StringIO()):
            report = scheduling._suite(output, "owned-replaced-output", command, self.metadata, "primary")
        self.assertFalse(report["success"])
        self.assertFalse(report["coverage_verified"])
        self.assertIn("original output handle", report["error"])
        process = json.loads((output / "process.json").read_text())
        self.assertEqual(process["returncode"], 0)
        self.assertIs(process["complete"], False)
        self.assertIsNone(process["output_log_sha256"])
        self.assertIsNone(process["output_log_bytes"])
        self.assertIn("identity differs", process["output_log_error"])
        self.assertTrue(process["cleanup"]["leader_reaped"])
        self.assertEqual((output / "output.log").read_text(), "replacement-path-only\n")
        self.assertEqual((output / "original-output-retained.log").read_text(), "original-stream-marker\n")
        with self.assertRaises(ValueError):
            self.check_fixture_process(output, report["identity"], command, startup_metadata=self.metadata)
        with self.assertRaises(ValueError):
            scheduling._read_success(output)

    @unittest.skipUnless(os.name == "posix", "POSIX FIFO and symlink output controls")
    def test_failed_output_aliases_are_not_opened_for_console_forwarding(self):
        metadata_path = self.root / "forwarding-metadata.json"
        metadata_path.write_text(json.dumps(self.metadata), encoding="utf-8")
        sentinel = self.root / "harmless-owned-sentinel.txt"
        sentinel_text = "OWNED_SENTINEL_MUST_NOT_BE_FORWARDED\n"
        sentinel.write_text(sentinel_text, encoding="utf-8")
        worker = self.root / "replace_output_alias.py"
        worker.write_text(
            "import os\n"
            "from pathlib import Path\n"
            "import sys\n"
            "output = Path(sys.argv[1])\n"
            "output.rename(output.with_name('original-output-retained.log'))\n"
            "if sys.argv[2] == 'fifo':\n"
            "    os.mkfifo(output)\n"
            "else:\n"
            "    output.symlink_to(Path(sys.argv[3]))\n"
            "print('retained-original-stream-' + sys.argv[2], flush=True)\n",
            encoding="utf-8",
        )
        controller = self.root / "owned_forwarding_controller.py"
        controller.write_text(
            "import json\n"
            "from pathlib import Path\n"
            "import sys\n"
            "sys.path.insert(0, sys.argv[1])\n"
            "import ci_scheduling as scheduling\n"
            "metadata = json.loads(Path(sys.argv[2]).read_text())\n"
            "output = Path(sys.argv[3])\n"
            "command = [sys.executable, sys.argv[4], str(output / 'output.log'), sys.argv[5], sys.argv[6]]\n"
            "report = scheduling._suite(output, 'owned-output-alias', command, metadata, 'primary')\n"
            "Path(sys.argv[7]).write_text(json.dumps(report), encoding='utf-8')\n",
            encoding="utf-8",
        )
        for kind in ("fifo", "symlink"):
            with self.subTest(alias=kind):
                output = self.root / ("forwarding-" + kind)
                result_path = self.root / ("forwarding-result-" + kind + ".json")
                completed = subprocess.run(
                    [sys.executable, str(controller), str(_ADHOC), str(metadata_path),
                     str(output), str(worker), kind, str(sentinel), str(result_path)],
                    text=True, capture_output=True, timeout=10,
                )
                self.assertEqual(completed.returncode, 0, completed.stderr)
                self.assertNotIn(sentinel_text.strip(), completed.stdout + completed.stderr)
                report = json.loads(result_path.read_text())
                retained = json.loads((output / "summary.json").read_text())
                self.assertEqual(report, retained)
                self.assertIs(report["success"], False)
                self.assertFalse(report["coverage_verified"])
                self.assertIsNotNone(report["error"])
                process = json.loads((output / "process.json").read_text())
                self.assertEqual(process["returncode"], 0)
                self.assertIs(process["complete"], False)
                self.assertIsNone(process["output_log_sha256"])
                self.assertIsNone(process["output_log_bytes"])
                self.assertIsNotNone(process["output_log_error"])
                self.assertEqual(
                    (output / "original-output-retained.log").read_text(),
                    "retained-original-stream-" + kind + "\n",
                )
                if kind == "fifo":
                    self.assertTrue(stat.S_ISFIFO((output / "output.log").lstat().st_mode))
                else:
                    self.assertTrue((output / "output.log").is_symlink())
                    self.assertEqual((output / "output.log").readlink(), sentinel)
                self.assertEqual(sentinel.read_text(), sentinel_text)
                with self.assertRaises(ValueError):
                    scheduling._read_success(output)

    @unittest.skipUnless(os.name == "posix", "POSIX process-group ownership control")
    def test_owned_signal_cleanup_and_registration(self):
        for case in ("normal_exit", "term", "descendant", "registration"):
            with self.subTest(case=case):
                directory = self.root / case
                directory.mkdir()
                job = directory / "job"
                job.mkdir()
                ready = directory / "ready"
                descendant_ready = directory / "descendant_ready"
                worker = directory / "worker.py"
                descendant_code = (
                    "import os, signal, time\nfrom pathlib import Path\n"
                    "signal.signal(signal.SIGTERM, signal.SIG_IGN)\n"
                    f"Path({str(descendant_ready)!r}).write_text(str(os.getpid()))\n"
                    "while True: time.sleep(0.05)\n"
                )
                worker_code = "import subprocess, sys, time\nfrom pathlib import Path\n"
                if case == "descendant":
                    worker_code += (
                        f"subprocess.Popen([sys.executable, '-c', {descendant_code!r}])\n"
                        f"while not Path({str(descendant_ready)!r}).exists(): time.sleep(0.01)\n"
                    )
                worker_code += f"Path({str(ready)!r}).write_text('ready')\n"
                if case != "normal_exit":
                    worker_code += "while True: time.sleep(0.05)\n"
                worker.write_text(worker_code, encoding="utf-8")
                identity = {"run_id": "owned-" + case, "partition": "worker"}
                result_path = directory / "control-result.json"
                controller = directory / "controller.py"
                controller.write_text(textwrap.dedent("""
                    import json, os, signal, sys
                    from pathlib import Path
                    sys.path.insert(0, HELPER_DIRECTORY)
                    import ci_scheduling as scheduling
                    # An explicit owned standalone signal-control boundary.
                    # Its private shortened waits and the driver's registered-
                    # group fallback keep this synthetic invocation bounded.
                    os.environ.pop(scheduling._CUSTODY_ENV, None)
                    scheduling._TERM_GRACE_SECONDS = 0.2
                    scheduling._GROUP_VERIFY_SECONDS = 0.5
                    previous = {sig: signal.getsignal(sig) for sig in (signal.SIGTERM, signal.SIGINT)}
                    if INJECT_REGISTRATION:
                        original_popen = scheduling.subprocess.Popen
                        def signal_before_registration(*args, **kwargs):
                            process = original_popen(*args, **kwargs)
                            os.kill(os.getpid(), signal.SIGTERM)
                            return process
                        scheduling.subprocess.Popen = signal_before_registration
                    result = {"success": False}
                    try:
                        scheduling._run_commands(
                            [(Path(JOB_PATH), [sys.executable, WORKER_PATH], IDENTITY)], 1
                        )
                        result["success"] = True
                    except BaseException as error:
                        result["error"] = repr(error)
                    result["handlers_restored"] = all(
                        signal.getsignal(sig) == handler for sig, handler in previous.items()
                    )
                    Path(RESULT_PATH).write_text(json.dumps(result))
                    raise SystemExit(0 if result["success"] else 1)
                """).replace("HELPER_DIRECTORY", repr(str(_ADHOC)))
                    .replace("INJECT_REGISTRATION", repr(case == "registration"))
                    .replace("JOB_PATH", repr(str(job)))
                    .replace("WORKER_PATH", repr(str(worker)))
                    .replace("IDENTITY", repr(identity))
                    .replace("RESULT_PATH", repr(str(result_path))), encoding="utf-8")
                coordinator = subprocess.Popen(
                    [sys.executable, str(controller)],
                    stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                )
                try:
                    if case in {"term", "descendant"}:
                        deadline = time.monotonic() + 5
                        while not ready.exists() and coordinator.poll() is None and time.monotonic() < deadline:
                            time.sleep(0.02)
                        self.assertTrue(ready.exists(), "owned worker did not become ready")
                        self.assertEqual(os.getpgid(coordinator.pid), os.getpgrp())
                        os.kill(coordinator.pid, signal.SIGTERM)
                    stdout, stderr = coordinator.communicate(timeout=10)
                    result = json.loads(result_path.read_text())
                    self.assertTrue(result["handlers_restored"], (stdout, stderr, result))
                    self.assertEqual(result["success"], case == "normal_exit", result)
                    self.assertEqual(coordinator.returncode, 0 if case == "normal_exit" else 1)
                    process = json.loads((job / "process.json").read_text())
                    self.assertEqual(process["identity"], identity)
                    cleanup = process["cleanup"]
                    if cleanup["group_absent_verified"]:
                        self.assertFalse(scheduling._group_exists(process["pid"]))
                    else:
                        self.assertFalse(process["complete"])
                        self.assertEqual(cleanup["status"], "unresolved")
                        self.assertIn("remains present or unqueryable", cleanup["error"])
                    if case != "normal_exit":
                        self.assertEqual(process["cancellation_signal"], signal.SIGTERM)
                    if case == "descendant":
                        self.assertIn("SIGKILL", cleanup["signals"])
                finally:
                    # Only the coordinator and the freshly recorded owned group
                    # are candidates for fallback cleanup; never search by name.
                    if coordinator.poll() is None:
                        coordinator.terminate()
                        try:
                            coordinator.communicate(timeout=3)
                        except subprocess.TimeoutExpired:
                            coordinator.kill()
                            coordinator.communicate(timeout=3)
                    startup = job / "process-started.json"
                    completion = job / "process.json"
                    verified_absent = False
                    if completion.exists():
                        verified_absent = json.loads(completion.read_text()).get("cleanup", {}).get("group_absent_verified", False)
                    if startup.exists() and not verified_absent:
                        owned = json.loads(startup.read_text())
                        pgid = owned.get("process_group")
                        if owned.get("identity") == identity and type(pgid) is int and pgid == owned.get("pid"):
                            try:
                                os.killpg(pgid, signal.SIGKILL)
                            except ProcessLookupError:
                                pass
                            deadline = time.monotonic() + 1
                            while scheduling._group_exists(pgid) and time.monotonic() < deadline:
                                time.sleep(0.02)


if __name__ == "__main__":
    unittest.main()
