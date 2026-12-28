"""Hermetic DQ06 checks using an owned prefix and the existing Stage 2 contracts."""

from contextlib import redirect_stderr
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from adhoc import controller_preflight_2026_12_27 as check


class ControllerPreflightTests(unittest.TestCase):
    def setUp(self):
        work = check.manifest.REPO_ROOT / ".temp"
        work.mkdir(exist_ok=True)
        temp = tempfile.TemporaryDirectory(prefix="controller-preflight-", dir=work)
        self.addCleanup(temp.cleanup)
        self.repo = Path(temp.name) / "repo"
        self.prefix = Path(temp.name) / "prefix"
        self.native = self.prefix / check.NATIVE
        files = {
            check.FACTORY: "raise AssertionError('vendor import')\n",
            check.PLANNER: ('command = f"phenix.refine {model_file} {data_file} xray_data.r_free_flags.generate=True"\n'
                            'fixed_command = fix_command_syntax(command, error, llm)\n'),
            "validation/mtz_utils.py": 'command += " xray_data.r_free_flags.generate=True"\n',
            "knowledge/prompts.py": ('def get_strategic_planning_prompt():\n    template = "plan"\n'
                                     'def get_command_writer_prompt():\n    template = "write"\n'),
            check.VALIDATOR: (
                'def fix_command_syntax(command, error, rag_chain):\n'
                '    program_name = command.split()[0]\n'
                '    docs_result = rag_chain.invoke(f"{program_name} command line syntax parameters")\n'
                '    template = "repair"\n'
                '    fix_prompt = template.format(command=command)\n'
                '    try:\n'
                '        from libtbx.langchain.model_setup import get_model\n'
                '        llm = get_model(expensive=False)\n'
                '        response = llm.invoke(fix_prompt)\n'
                '        return response.content\n'
                '    except Exception:\n'
                '        return command\n'
            ),
            "agent/memory.py": 'async def learn_from_history():\n    template = "extract"\n    template = "merge"\n',
        }
        rows = []
        for name, source in files.items():
            path = self.native / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(source.encode())
            rows.append({"path": str(Path("PHENIX_PREFIX") / check.NATIVE / name),
                         "sha256": sha256(source.encode()).hexdigest()})
        self.setup_file = self.prefix / "phenix_env.sh"
        self.setup_file.write_text("exit 99\nexport PHENIX_VERSION=2.0-5936\n")
        policy = Path(check.manifest.APPROVED_SELECTIONS_PATH)
        (self.repo / policy).parent.mkdir(parents=True)
        (self.repo / policy).write_bytes((check.manifest.REPO_ROOT / policy).read_bytes())
        witness = {"files": rows, "product_version_label": "PHENIX 2.0-5936",
                   "shared_dated_snapshot": {"selected_identifier": None}}
        self.witness = self.repo / check.manifest.STATIC_LANGCHAIN_WITNESS_PATH
        self.witness.parent.mkdir(exist_ok=True)
        self.witness.write_text(json.dumps(witness))
        self.enterContext(patch.object(check.manifest, "STATIC_LANGCHAIN_WITNESS_SHA256",
                                       sha256(self.witness.read_bytes()).hexdigest()))
        self.enterContext(patch.object(check.manifest, "STATIC_LANGCHAIN_WITNESS_FILE_COUNT", len(rows)))

    def inspect(self):
        return check.inspect(self.prefix, repo_root=self.repo)

    def test_six_proposals_bound_to_role_specific_source_bytes(self):
        report = self.inspect()
        self.assertEqual(report, self.inspect())
        self.assertIsNone(report["selected_identifier"])
        self.assertEqual(report["owner_preparation_choice"], "isolated_ollama")
        self.assertFalse(report["execution_authorized"])
        self.assertIn("snapshot_id", report["snapshot_binding_refusal"])
        expected = {"llm": ["plan"], "cheap_llm": ["extract", "merge"], "command_llm": ["write"]}
        roles = []
        for row in report["proposed_roles"]:
            settings = row["proposed_settings"]
            arm, role = settings["arm"], settings["role"]
            roles.append((arm, role))
            self.assertEqual((settings["provider"], settings["endpoint"], settings["snapshot_id"], settings["temperature"]),
                             ("ollama", "http://localhost:11434", None, 0.0))
            self.assertEqual(row["proposed_settings_sha256"], check.digest(settings))
            self.assertNotEqual(row["proposed_settings_sha256"], check.digest(settings | {"seed": 43}))
            self.assertTrue(all(value is None for value in row["effective_role_binding"].values()))
            items = row["prompt_source_inventory"]
            self.assertEqual(settings["prompt_source_inventory_sha256"], check.digest({"sources": items}))
            if (arm, role) == ("1b", "llm"):
                plan, lookup = items
                self.assertEqual(lookup["purpose"], "documentation_lookup")
                self.assertEqual(lookup["planner_call"]["statement"],
                                 "fixed_command = fix_command_syntax(command, error, llm)")
                self.assertEqual(lookup["lookup_call"]["statement"],
                                 'docs_result = rag_chain.invoke(f"{program_name} command line syntax parameters")')
                items = [plan]
            texts = expected[role] if arm == "1b" else [check.EXTERNAL_PROPOSALS[role]]
            self.assertEqual([item["template_utf8_sha256"] for item in items],
                             [sha256(t.encode()).hexdigest() for t in texts])
        self.assertEqual(tuple(roles), check.snapshot.CANONICAL_ARM_ROLE_SLOTS)
        repair = report["arm_1b_conditional_syntax_repair"]
        self.assertEqual(repair["template"]["template_utf8_sha256"], sha256(b"repair").hexdigest())
        self.assertIsNone(repair["injected_role"])
        self.assertEqual(repair["binding_status"], "factory_module_absent_from_witness")
        self.assertEqual(repair["factory_import"]["statement"], "from libtbx.langchain.model_setup import get_model")
        self.assertEqual(repair["factory_call"]["statement"], "llm = get_model(expensive=False)")
        self.assertEqual(repair["repair_call"]["statement"], "response = llm.invoke(fix_prompt)")
        self.assertEqual(repair["on_exception"], "return_original_command")
        for receipt in report["launch_boundary"]["first_move_controls"].values():
            self.assertEqual(set(receipt["layer_states"].values()), {"unavailable"})
            self.assertFalse(receipt["guard_ok"])
        self.assertEqual([r["fixture_layer"] for r in report["launch_boundary"]["source_derived_negative_controls"]],
                         ["mechanical_backup", "actual_command"])

    def test_installation_drift_missing_extra_and_escaped_source(self):
        path = self.native / check.FACTORY
        path.write_text("changed\n")
        with self.assertRaisesRegex(ValueError, "SHA-256 mismatch.*core/llm.py"):
            self.inspect()
        path.unlink()
        with self.assertRaisesRegex(ValueError, "Missing.*core/llm.py"):
            self.inspect()
        path.symlink_to(self.witness)
        with self.assertRaisesRegex(ValueError, "escapes"):
            self.inspect()
        path.unlink()
        (self.native / ".extra.py").touch()
        with self.assertRaisesRegex(ValueError, "Extra.*.extra.py"):
            self.inspect()

    def test_linked_directory_cannot_hide_an_extra_native_module(self):
        extra = self.prefix / "more_sources"
        extra.mkdir()
        (extra / "additional.py").touch()
        (self.native / "linked").symlink_to(extra, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, "linked source directory"):
            self.inspect()

    def test_retained_witness_and_setup_version_drift(self):
        self.setup_file.write_text("export PHENIX_VERSION=2.1-6000\n")
        with self.assertRaisesRegex(ValueError, "version differs"):
            self.inspect()
        self.witness.write_bytes(self.witness.read_bytes() + b" ")
        with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
            self.inspect()

    def test_package_metadata_changes_without_runtime_availability(self):
        before = self.inspect()
        site = self.prefix / check.manifest.SITE_PACKAGES_REL_PATH
        dist = site / ".hidden/langchain_ollama-1.dist-info"
        dist.mkdir(parents=True)
        meta = dist / "METADATA"
        meta.write_bytes(b"Name: langchain-ollama\nVersion: 1\n\n")
        (site / "langchain_ollama.py").write_text("raise AssertionError('provider import')\n")
        after = self.inspect()
        inventory = after["provider_metadata"]
        entry, = inventory["matched_distributions"]
        self.assertEqual((entry["name"], entry["version"], entry["sha256"]),
                         ("langchain-ollama", "1", sha256(meta.read_bytes()).hexdigest()))
        adapter = inventory["native_adapter_modules"]["langchain_ollama"]
        self.assertTrue(adapter["present"])
        self.assertFalse(adapter["importability_proven"])
        self.assertNotEqual(check.digest(before), check.digest(after))
        self.assertEqual(after["availability"], "not_assessed")
        self.assertEqual(after["runtime_binding"], "not_assessed")
        self.assertFalse(after["execution_authorized"])

    def test_cli_refuses_execution_and_stale_report_pin(self):
        report = self.inspect()
        stale_pin = check.digest(report | {"execution_authorized": True})
        with patch.object(check, "inspect", return_value=report) as inspect:
            for args, status, error in ((["--execute"], 2, "unrecognized arguments"),
                                        (["--expect-sha256", stale_pin], 1, "report differs")):
                with self.subTest(args=args), patch("sys.argv", ["preflight", *args]):
                    output = StringIO()
                    with redirect_stderr(output), self.assertRaises(SystemExit) as refusal:
                        check.main()
                    self.assertEqual(refusal.exception.code, status)
                    self.assertIn(error, output.getvalue())
            inspect.assert_called_once()

    def test_bound_command_parameters_flags_and_first_move_budget(self):
        usage = {"planned_macro_cycles": 5, "configured_cpu_threads": 8, "requested_tokens": 150000,
                 "requested_elapsed_seconds": 7200}
        sources = {k: {"source_id": k, "state": "supplied", "argv": ["phenix.refine"]}
                   for k in check.flags.COMMAND_SOURCE_LAYERS}
        sources["actual_command"]["argv"].append("move.eff")
        sources["effective_eff"] = {"source_id": "effective_eff", "state": "supplied",
                                    "phil_text": "xray_data.r_free_flags.generate=False\nmain.nproc=8"}
        params = {"move.eff": "main.number_of_macro_cycles=5\n"}
        receipt = check.first_move_check("1b", usage, sources, params)
        self.assertTrue(receipt["guard_ok"])
        self.assertIn(sha256(params["move.eff"].encode()).hexdigest(), receipt["source_digests"].values())
        with self.assertRaisesRegex(ValueError, "does not match.*planned_macro_cycles"):
            check.first_move_check("1b", usage, sources, {"move.eff": "main.number_of_macro_cycles=4"})
        with self.assertRaisesRegex(ValueError, "exceeds U12 cap"):
            check.first_move_check("1b", usage | {"requested_tokens": 150001}, sources, params)
        with self.assertRaisesRegex(ValueError, "explicit.*False"):
            check.first_move_check("1b", usage, sources | {
                "effective_eff": dict(sources["effective_eff"], phil_text="main.nproc=8")}, params)
        sources["mechanical_backup"]["argv"].append("r_free_flags.generate=True")
        with self.assertRaisesRegex(ValueError, "Forbidden.*mechanical_backup"):
            check.first_move_check("1b", usage, sources, params)


if __name__ == "__main__":
    unittest.main()
