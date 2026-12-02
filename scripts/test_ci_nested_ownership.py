#!/usr/bin/env python3
"""Owned synthetic gate trees exercise inherited process-group custody."""

from __future__ import annotations

import copy
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import tempfile
import textwrap
import time
import unittest

ADHOC = Path(__file__).resolve().parent / "adhoc"
if str(ADHOC) not in sys.path:
    sys.path.insert(0, str(ADHOC))
import ci_scheduling as scheduling  # noqa: E402


@unittest.skipUnless(os.name == "posix", "owned POSIX custody controls")
class NestedCustodyTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="ci-nested-owned-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()

    @staticmethod
    def stop_fixture_process(process):
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=3)

    def fixture(self, case, workers=1):
        root = self.root / case
        helper = root / "scripts/adhoc/ci_scheduling.py"
        helper.parent.mkdir(parents=True)
        shutil.copy2(ADHOC / "ci_scheduling.py", helper)
        for relative in scheduling.SOURCE_PATHS:
            path = root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("# owned source pin\n", encoding="utf-8")
        (root / "scripts/validate.sh").write_text(
            '#!/usr/bin/env bash\nset -euo pipefail\n'
            '[[ "$#" == 1 && "$1" == "--ci-stage3-delegate" ]] || exit 29\n'
            'exec "$OWNED_NESTED_PYTHON" "$OWNED_NESTED_ROOT/inner.py"\n',
            encoding="utf-8",
        )
        (root / "worker.py").write_text(textwrap.dedent("""
            import os, signal, subprocess, sys, time
            from pathlib import Path
            root, case, number = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
            ordinary = case in {'normal', 'partial_registration'}
            if not ordinary:
                signal.signal(signal.SIGTERM, signal.SIG_IGN)
            (root / ('worker-' + number + '.json')).write_text(
                __import__('json').dumps({'pid': os.getpid(), 'pgid': os.getpgrp()}))
            if ordinary:
                print('owned ordinary output ' + number, flush=True)
                raise SystemExit(0)
            if case == 'log_writer':
                code = (
                    'import os, signal, time\\nfrom pathlib import Path\\n'
                    'signal.signal(signal.SIGTERM, signal.SIG_IGN)\\n'
                    + 'Path(' + repr(str(root / 'writer-ready')) + ').write_text(str(os.getpid()))\\n'
                    + 'for _ in range(10000):\\n'
                    + '    os.write(1, b"owned-writer" * 128)\\n    time.sleep(0.001)\\n'
                )
                subprocess.Popen([sys.executable, '-c', code])
                deadline = time.monotonic() + 3
                while not (root / 'writer-ready').exists() and time.monotonic() < deadline:
                    time.sleep(0.005)
                if not (root / 'writer-ready').exists(): raise RuntimeError('owned writer did not start')
                raise SystemExit(0)
            deadline = time.monotonic() + 30
            while time.monotonic() < deadline: time.sleep(0.02)
        """), encoding="utf-8")
        (root / "inner.py").write_text(textwrap.dedent("""
            import json, os, signal, sys, time, uuid
            from pathlib import Path
            root = Path(os.environ['OWNED_NESTED_ROOT'])
            sys.path.insert(0, str(root / 'scripts/adhoc'))
            import ci_scheduling as scheduling
            metadata = json.loads((root / 'metadata.json').read_text())
            case = os.environ['OWNED_NESTED_CASE']
            if case != 'cancel': scheduling._TERM_GRACE_SECONDS = 0.2
            if case == 'wrong_context':
                context = json.loads(os.environ[scheduling._CUSTODY_ENV])
                context['nonce'] = str(uuid.uuid4())
                os.environ[scheduling._CUSTODY_ENV] = json.dumps(context)
            publication_control = case in {
                'partial_registration', 'incomplete_registration', 'malformed_registration',
            }
            if publication_control:
                deadline = time.monotonic() + 3
                while not (root / 'registration-prefix-written').exists() and time.monotonic() < deadline:
                    time.sleep(0.005)
                if not (root / 'registration-prefix-written').exists():
                    raise RuntimeError('owned registration prefix was not published')
                owner_startup = Path(json.loads(os.environ[scheduling._CUSTODY_ENV])['owner_directory']) / 'process-started.json'
                original_read = Path.read_text
                def observed_registration_read(path, *args, **kwargs):
                    contents = original_read(path, *args, **kwargs)
                    marker = root / 'registration-reader-started'
                    if path == owner_startup and not marker.exists():
                        # Signal only after the partial bytes have actually
                        # been read, so scheduling cannot hide the regression.
                        marker.write_text(contents)
                    return contents
                Path.read_text = observed_registration_read
            try:
                proof = scheduling._live_custody()
            except BaseException as error:
                if publication_control:
                    (root / 'registration-reader-rejected').write_text(type(error).__name__ + ': ' + str(error))
                raise
            finally:
                if publication_control:
                    Path.read_text = original_read
            if proof is None: raise RuntimeError('nested application lost custody')
            (root / 'inner-group.json').write_text(json.dumps({
                'pid': os.getpid(), 'pgid': os.getpgrp(), 'custody': proof.binding,
            }))
            output = root / 'receipts/gate'
            output.mkdir()
            jobs = []
            for number in range(int(os.environ['OWNED_NESTED_WORKERS'])):
                directory = output / ('job-' + str(number))
                directory.mkdir()
                command = [sys.executable, str(root / 'worker.py'), str(root), case, str(number)]
                identity = {
                    'run_id': str(uuid.uuid4()), 'suite': 'owned-nested', 'attempt_role': 'primary',
                    'command_sha256': scheduling._digest(command),
                    'helper_sha256': metadata['helper_sha256'], 'environment_overrides': {},
                }
                scheduling._bind_custody_identity(identity, proof)
                scheduling._write_new(directory / 'started.json', {'identity': identity, 'metadata': metadata})
                jobs.append((directory, command, identity))
            if case == 'premature':
                original = scheduling.subprocess.Popen
                def premature_exit(*args, **kwargs):
                    process = original(*args, **kwargs)
                    deadline = time.monotonic() + 3
                    while not (root / 'worker-0.json').exists() and time.monotonic() < deadline:
                        time.sleep(0.005)
                    os._exit(23)
                scheduling.subprocess.Popen = premature_exit
            records = scheduling._run_commands(jobs, len(jobs))
            for directory, command, identity in jobs:
                try:
                    scheduling._check_process(directory, identity, command, startup_metadata=metadata)
                except ValueError:
                    pass
                else:
                    raise RuntimeError('inherited process accepted without explicit custody')
                scheduling._check_process(directory, identity, command,
                                          startup_metadata=metadata, custody_proof=proof)
            (root / 'inner-result.json').write_text(json.dumps(records))
        """), encoding="utf-8")
        controller = root / "controller.py"
        controller.write_text(textwrap.dedent("""
            import json, os, platform, signal, sys, time
            from pathlib import Path
            root = Path(os.environ['OWNED_NESTED_ROOT'])
            sys.path.insert(0, str(root / 'scripts/adhoc'))
            import ci_scheduling as scheduling
            if os.environ['OWNED_NESTED_CASE'] != 'cancel':
                scheduling._TERM_GRACE_SECONDS = 0.2
            metadata = {
                'checkout_sha': 'a' * 40, 'reported_pr_head_sha': None,
                'python_executable': sys.executable, 'python_version': sys.version,
                'platform': platform.platform(), 'actual_os': platform.system(),
                'helper_path': str(Path(scheduling.__file__).resolve()),
                'helper_sha256': scheduling._source_digest(Path(scheduling.__file__)),
                'repository_root': str(root), 'source_pins': scheduling._source_pins(),
                'reported_ci': {'workflow': 'owned', 'run_id': '11', 'run_attempt': '1',
                                'job': 'remainder', 'event': 'workflow_dispatch'},
                'synthetic': True,
            }
            (root / 'metadata.json').write_text(json.dumps(metadata))
            case = os.environ['OWNED_NESTED_CASE']
            if case in {'partial_registration', 'incomplete_registration', 'malformed_registration'}:
                original_write = scheduling._write_new
                def publish_registration_in_parts(path, value):
                    if path.name != 'process-started.json':
                        return original_write(path, value)
                    payload = json.dumps(value, indent=2, sort_keys=True) + '\\n'
                    prefix = 'not-json\\n' if case == 'malformed_registration' else '{'
                    with path.open('x', encoding='utf-8') as handle:
                        handle.write(prefix)
                        handle.flush()
                        (root / 'registration-prefix-written').write_text(prefix)
                        deadline = time.monotonic() + 3
                        while not (root / 'registration-reader-started').exists() and time.monotonic() < deadline:
                            time.sleep(0.005)
                        if not (root / 'registration-reader-started').exists():
                            raise RuntimeError('owned registration reader did not start')
                        if case == 'partial_registration':
                            # Complete well inside the existing one-second read
                            # deadline, only after the child has begun reading.
                            time.sleep(0.15)
                        else:
                            # These records remain incomplete/malformed for the
                            # reader's entire bounded attempt. Restore a regular
                            # registration only after rejection, for fixture
                            # ownership checks and fallback cleanup.
                            deadline = time.monotonic() + 3
                            while not (root / 'registration-reader-rejected').exists() and time.monotonic() < deadline:
                                time.sleep(0.005)
                            if not (root / 'registration-reader-rejected').exists():
                                raise RuntimeError('owned malformed registration reader did not fail within its bound')
                        handle.seek(0)
                        handle.truncate()
                        handle.write(payload)
                        handle.flush()
                    (root / 'registration-publication-complete.json').write_text(json.dumps({
                        'rejected_before_completion': (root / 'registration-reader-rejected').exists(),
                    }))
                scheduling._write_new = publish_registration_in_parts
            if os.environ['OWNED_NESTED_CASE'] == 'registration':
                original = scheduling.subprocess.Popen
                def cancel_before_registration(*args, **kwargs):
                    process = original(*args, **kwargs)
                    os.kill(os.getpid(), signal.SIGTERM)
                    return process
                scheduling.subprocess.Popen = cancel_before_registration
            report = scheduling._suite(
                root / 'receipts/remainder/gate-command', 'ci-remainder',
                ['bash', str(root / 'scripts/validate.sh'), '--ci-stage3-delegate'],
                metadata, 'primary', environment=scheduling._remainder_environment(root / 'receipts'),
            )
            (root / 'result.json').write_text(json.dumps(report))
            raise SystemExit(0 if report['success'] else 1)
        """), encoding="utf-8")
        # This fixture deliberately starts a separate, owned synthetic invocation.
        # Its application descendants retain custody; only this boundary removes
        # an enclosing test runner's context. The driver owns bounded cleanup.
        environment = dict(os.environ)
        environment.pop(scheduling._CUSTODY_ENV, None)
        environment.update({
            "OWNED_NESTED_ROOT": str(root), "OWNED_NESTED_PYTHON": sys.executable,
            "OWNED_NESTED_CASE": case, "OWNED_NESTED_WORKERS": str(workers),
        })
        startup = root / "receipts/remainder/gate-command/process-started.json"
        started = time.monotonic()
        sentinel = None
        controller_process = None
        verified_absent = False
        try:
            sentinel = subprocess.Popen(
                [sys.executable, "-c", "import time; time.sleep(30)"], start_new_session=True,
            )
            self.addCleanup(self.stop_fixture_process, sentinel)
            controller_process = subprocess.Popen(
                [sys.executable, str(controller)], env=environment, start_new_session=True,
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
            )
            self.addCleanup(self.stop_fixture_process, controller_process)
            if case.startswith("cancel"):
                deadline = time.monotonic() + 5
                while (not all((root / f"worker-{number}.json").exists() for number in range(workers))
                       and controller_process.poll() is None and time.monotonic() < deadline):
                    time.sleep(0.01)
                self.assertTrue(all((root / f"worker-{number}.json").exists() for number in range(workers)))
                started = time.monotonic()
                controller_process.terminate()
            stdout, stderr = controller_process.communicate(timeout=10)
            elapsed = time.monotonic() - started
            self.assertIsNone(sentinel.poll(), "unrelated sentinel was signalled")
            self.assertTrue((root / "result.json").is_file(), stdout + stderr)
            report = json.loads((root / "result.json").read_text())
            owner = json.loads(startup.read_text())
            self.assertEqual(owner["cleanup_scope"], "owned_group")
            pgid = owner["process_group"]
            self.assertFalse(scheduling._group_exists(pgid), report)
            verified_absent = True
            if (root / "inner-group.json").exists():
                inner = json.loads((root / "inner-group.json").read_text())
                self.assertEqual(inner["pgid"], pgid)
                self.assertEqual(inner["custody"], owner["custody"])
            for number in range(workers):
                path = root / f"worker-{number}.json"
                if path.exists():
                    self.assertEqual(json.loads(path.read_text())["pgid"], pgid)
            return root, report, elapsed
        finally:
            cleanup_error = None
            if controller_process is not None and controller_process.poll() is None:
                controller_process.terminate()
                try:
                    controller_process.communicate(timeout=3)
                except subprocess.TimeoutExpired:
                    controller_process.kill()
                    controller_process.communicate(timeout=3)
            # Only this fixture's registered fresh group is eligible. No name or
            # recursive process search, and no registration from another root.
            if not verified_absent and controller_process is not None and startup.is_file():
                owner = json.loads(startup.read_text())
                binding = owner.get("custody", {})
                pgid = owner.get("process_group")
                if (type(pgid) is int and pgid == owner.get("pid")
                        and binding.get("owner_directory") == str(startup.parent)
                        and binding.get("owner_pid") == controller_process.pid
                        and binding.get("process_group") == pgid
                        and scheduling._group_exists(pgid)):
                    try:
                        os.killpg(pgid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                    deadline = time.monotonic() + 2
                    while scheduling._group_exists(pgid) and time.monotonic() < deadline:
                        time.sleep(0.01)
                    if scheduling._group_exists(pgid):
                        cleanup_error = {"owned_process_group": pgid, "group_absent_verified": False,
                                         "error": "owned fixture group remains after fallback SIGKILL"}
                        (root / "cleanup-failure.json").write_text(json.dumps(cleanup_error))
                        # The enclosing gate retains this diagnostic even when
                        # unittest removes the disposable fixture directory.
                        print(json.dumps(cleanup_error), file=sys.stderr)
            if sentinel is not None:
                if sentinel.poll() is None:
                    sentinel.terminate()
                sentinel.wait(timeout=3)
            self.assertIsNone(cleanup_error, cleanup_error)

    def test_nested_cancellation_two_workers_and_premature_exit_keep_one_group(self):
        for case, workers in (("cancel_one", 1), ("cancel", 2), ("premature", 1), ("registration", 1),
                              ("wrong_context", 1), ("log_writer", 1)):
            with self.subTest(case=case):
                root, report, elapsed = self.fixture(case, workers)
                self.assertLess(elapsed, 8)
                if case != "log_writer":
                    self.assertFalse(report["success"])
                if case == "premature":
                    self.assertEqual(report["returncode"], 23)
                    self.assertFalse((root / "receipts/gate/job-0/process.json").exists())
                if case == "registration":
                    process = json.loads((root / "receipts/remainder/gate-command/process.json").read_text())
                    self.assertEqual(process["cancellation_signal"], signal.SIGTERM)
                if case == "wrong_context":
                    self.assertFalse((root / "worker-0.json").exists())

    def test_partial_registration_publication_waits_for_complete_owner_record(self):
        root, report, _ = self.fixture("partial_registration")
        self.assertEqual((root / "registration-prefix-written").read_text(), "{")
        self.assertEqual((root / "registration-reader-started").read_text(), "{")
        publication = json.loads((root / "registration-publication-complete.json").read_text())
        log = (root / "receipts/remainder/gate-command/output.log").read_text()
        self.assertTrue(report["success"], repr(report) + "\n" + log)
        self.assertFalse(publication["rejected_before_completion"])
        self.assertTrue((root / "worker-0.json").is_file())
        self.assertTrue((root / "inner-result.json").is_file())

    def test_permanently_incomplete_or_malformed_registration_is_rejected(self):
        for case in ("incomplete_registration", "malformed_registration"):
            with self.subTest(case=case):
                root, report, elapsed = self.fixture(case)
                self.assertFalse(report["success"])
                self.assertLess(elapsed, 8)
                self.assertTrue((root / "registration-reader-rejected").is_file())
                publication = json.loads((root / "registration-publication-complete.json").read_text())
                self.assertTrue(publication["rejected_before_completion"])
                self.assertFalse((root / "worker-0.json").exists())

    def test_normal_and_relocated_receipts_require_the_exact_completed_owner(self):
        root, report, _ = self.fixture("normal", 2)
        self.assertTrue(report["success"], report["error"])
        metadata = json.loads((root / "metadata.json").read_text())
        original = root / "receipts"
        relocated = root / "downloaded"
        shutil.copytree(original, relocated)
        original.rename(root / "producer-paths-unavailable")
        owner_original = original / "remainder/gate-command"
        proof = scheduling._verified_gate_custody(relocated / "remainder/gate-command", metadata, owner_original)
        self.assertTrue(proof.final)
        for number in range(2):
            directory = relocated / f"gate/job-{number}"
            process = json.loads((directory / "process.json").read_text())
            self.assertEqual(process["cleanup_scope"], "inherited_group")
            self.assertEqual(process["cleanup"]["status"], "direct_child_reaped")
            self.assertIs(process["cleanup"]["group_absent_verified"], False)
            arguments = {"startup_metadata": metadata,
                         "producer_directory": original / f"gate/job-{number}"}
            with self.assertRaises(ValueError):
                scheduling._check_process(directory, process["identity"], process["command"], **arguments)
            scheduling._check_process(directory, process["identity"], process["command"],
                                      custody_proof=proof, **arguments)
            for key, value in (("nonce", "00000000-0000-0000-0000-000000000000"),
                               ("process_group", proof.binding["process_group"] + 1),
                               ("owner_directory", str(root / "wrong-owner"))):
                binding = copy.deepcopy(proof.binding)
                binding[key] = value
                with self.subTest(binding=key), self.assertRaises(ValueError):
                    scheduling._check_process(
                        directory, process["identity"], process["command"],
                        custody_proof=scheduling._CustodyProof(binding, final=True), **arguments,
                    )
            live = scheduling._CustodyProof(proof.binding, final=False)
            with self.assertRaises(ValueError):
                scheduling._check_process(directory, process["identity"], process["command"],
                                          custody_proof=live, **arguments)
            # Final custody also rechecks a provisional nested log after all
            # ancestor-group writers have stopped.
            log = directory / "output.log"
            before = log.read_bytes()
            log.write_bytes(before + b"late inherited writer\n")
            with self.assertRaises(ValueError):
                scheduling._check_process(directory, process["identity"], process["command"],
                                          custody_proof=proof, **arguments)
            log.write_bytes(before)
        for name in ("missing", "pending", "failed", "cancelled"):
            with self.subTest(owner=name):
                changed = root / ("owner-" + name)
                shutil.copytree(relocated / "remainder/gate-command", changed)
                if name == "missing":
                    (changed / "process.json").unlink()
                elif name == "pending":
                    (changed / "summary.json").unlink()
                else:
                    for filename in ("process.json", "summary.json"):
                        value = json.loads((changed / filename).read_text())
                        value["returncode" if name == "failed" else "cancellation_signal"] = 7
                        (changed / filename).write_text(json.dumps(value))
                with self.assertRaises((OSError, ValueError)):
                    scheduling._verified_gate_custody(changed, metadata, owner_original)
        # Artifact-verification entry points cannot turn live custody or a
        # completed gate proof into permission for an independent lane.
        for kwargs in ({"group": "A", "custody_proof": proof},
                       {"delegated": True, "custody_proof": scheduling._CustodyProof(proof.binding, final=False)}):
            with self.assertRaises(ValueError):
                scheduling._verify_stage3(root / "unused", metadata, **kwargs)
        with self.assertRaises(ValueError):
            scheduling._verify_stage4(root / "unused", metadata, "plots", absence_probe=True,
                                       custody_proof=proof)


if __name__ == "__main__":
    unittest.main()
