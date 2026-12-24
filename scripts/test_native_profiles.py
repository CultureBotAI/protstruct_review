"""Offline tests of the four development profiles and native records (#1047/#1048)."""

from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from adhoc import native_profiles_2026_12_23 as probe
from phenix_stage2_profiles import resolution_tier

REPORT = probe.DATA / "native_profiles_2026-12-23"
PINS = {
    "9TEU-fixed.json": "531c7446b4ce73bef48024ca71480179a186433eebe3f281f021c6f733e35601",
    "6QX0-fixed.json": "18026a3a670869699a77c797fedc9fb22b5f0a94f0b1c90ecce8a2839a4212d5",
    "1SAR-fixed.json": "97450dfb4e550f5d3b9fbf3758726147c87564dd658973c1298ca235273af2a7",
    "6LE5-iso-off.json": "d53d11f8acff94fb484dd5c04bcc2c1757343e71a53305cb606f7553a1e6c14f",
    "6LE5-iso-on.json": "0820fa27292e4ed014e8cee26e71252a79e13bee15415be2a1199ce8ab732fee",
    "6LE5-group-off.json": "5e67eafbf261fa8a9b51111d9ec8174e7b5babc4cb50311dc4bec4c2fd5a29a3",
    "6LE5-group-on.json": "5a2ef454ddfbc552ce50c34292026b0b495512f1a06df1ec094f7912913b82cb"
}
SIZES = {"9TEU": (1341, 1115, 226), "6QX0": (1167, 1022, 142),
         "1SAR": (1498, 1488, 0), "6LE5": (17392, 17392, 0)}


def record(case, variant="fixed"):
    path = REPORT / (case + "-" + variant + ".json")
    return json.loads(probe.checked(path, PINS[path.name]))


def atom(chain, res, name):
    return (chain, res, "", "ALA", name, "", "C")


class TestNativeProfiles(unittest.TestCase):
    def test_rebuild_requests_and_readouts(self):
        files = {f"{case}-{v}.json" for case in SIZES for v in probe.variants(case)}
        self.assertEqual(len(files), 7)
        self.assertEqual(files, set(PINS))
        self.assertEqual(files, {f.name for f in REPORT.glob("*.json")})
        for case, (total, protein, waters) in SIZES.items():
            tier = probe.CASES[case][1]
            chains = {"1SAR": "AB", "6LE5": "ABCDEFGH"}.get(case, "A")
            census = {atom(c, 1, "CA"): "protein" for c in chains}
            for variant in probe.variants(case):
                with self.subTest(case=case, variant=variant):
                    item = record(case, variant)
                    self.assertEqual((item["pdb_id"], item["tier"], item["variant"]), (case, tier, variant))
                    self.assertEqual(resolution_tier(item["d_min_angstrom"]), tier)
                    self.assertEqual(item["phenix"], probe.toolchain.PHENIX_VERSION)
                    self.assertEqual(item["source_record_sha256"], probe.PINS[case])
                    self.assertEqual(len(item["readiness"]), 5)
                    for ready in item["readiness"].values():
                        self.assertIs(ready, False)
                    recipe, ready, expected = probe.profile(case, variant, census)
                    probe.require_equal(item["requested"], expected)
                    self.assertEqual(item["ready_set_parsed_only"],
                                     {"ready_set.actions.hydrogens": True, "ready_set.actions.ligands": True})
                    for name, text in (("refine.eff", recipe), ("ready.eff", ready)):
                        self.assertEqual(item["artifacts"][name]["sha256"], sha256(text.encode()).hexdigest())
                    self.assertEqual(len(item["artifacts"]), 12)
                    for artifact in item["artifacts"].values():
                        self.assertGreater(artifact["bytes"], 0)
                        self.assertRegex(artifact["sha256"], "^[0-9a-f]{64}$")
                    fmt = "pdb" if case in {"1SAR", "9TEU"} else "cif"
                    labels = ["F-obs", "SIGF-obs"] if case == "1SAR" else ["FOBS", "SIGFOBS"]
                    labels.append("R-free-flags")
                    free = 0 if case == "9TEU" else 1
                    self.assertEqual(item["command_arguments"], probe.dry_args(fmt, labels, free))
                    probe.require_equal(item["initial_eff"], expected | probe.guards(fmt, labels, free))
                    self.assertIs(item["initial_eff"]["refinement.dry_run"], True)
                    self.assertIs(item["initial_eff"]["refinement.main.ordered_solvent"], tier != "T4")
                    self.assertEqual(item["initial_eff"]["refinement.main.number_of_macro_cycles"], 5)
                    self.assertEqual(sum(item["input_classes"].values()), total)
                    self.assertEqual(item["input_classes"]["protein"], protein)
                    self.assertEqual(item["selections"]["water"]["atoms"], waters)
                    self.assertEqual(item["selections"]["all"]["atoms"], total)
                    self.assertEqual(item["selections"]["element H or element D"]["atoms"], 0)
                    flags = item["diagnostics"]
                    self.assertEqual(flags["aniso"] + flags["iso"] + flags["active_group_adp_atoms"], total)
                    self.assertEqual(flags["occupancy_atoms"], {"9TEU": 421, "6QX0": 186}.get(case, 0))
                    self.assertIs(flags["occupancies"], tier in {"T1", "T2"})
                    self.assertIs(flags["individual_adp"], not variant.startswith("group"))
                    self.assertIs(flags["tls"], tier in {"T3", "T4"})
                    self.assertIs(flags["group_adp"], variant.startswith("group"))
                    self.assertEqual(flags["aniso"], protein if tier in ("T1", "T2") else 0)
                    self.assertEqual(flags["active_adp_groups"], int(variant.startswith("group")))
                    self.assertEqual(flags["tls_groups"], {"T3": 2, "T4": 8}.get(tier, 0))
                    self.assertEqual(flags["tls_atoms"], protein if tier in ("T3", "T4") else 0)
                    tls = expected.get(probe.profiles.TLS_SELECTION_PHIL_PATH, [])
                    self.assertEqual(sum(item["selections"][q]["atoms"] for q in tls), flags["tls_atoms"])

    def test_source_bindings(self):
        original = record("1SAR")
        model, mtz, _, _, fmt = probe.inputs("1SAR", Path("."))
        self.assertEqual(sha256(model).hexdigest(), original["artifacts"]["model.pdb"]["sha256"])
        self.assertEqual(sha256(mtz).hexdigest(), original["artifacts"]["data.mtz"]["sha256"])
        inventory = probe.atoms(model, fmt)
        queries = original["requested"][probe.profiles.TLS_SELECTION_PHIL_PATH]
        observed = {"all": list(inventory), "water": [], "element H or element D": []}
        for q, c in zip(queries, "AB", strict=True):
            observed[q] = [k for k, kind in inventory.items() if kind == "protein" and k[0] == c]
        result = probe.verify_selections(inventory, observed, original["requested"])
        self.assertEqual(result, original["selections"])
        observed[queries[0]][0] = observed[queries[1]][0]
        with self.assertRaisesRegex(ValueError, "membership"):
            probe.verify_selections(inventory, observed, original["requested"])
        old = json.loads(probe.checked(probe.DATA / "control_crosscheck_2026-12-22.json", probe.PINS["9TEU"]))
        prior, = [c for c in old["controls"] if c["pdb_id"] == "9TEU"]
        self.assertEqual(prior["mtz_identity"], "enrollment_exact")
        for kind in ("model", "mtz"):
            path = "model.pdb" if kind == "model" else "data.mtz"
            self.assertEqual(record("9TEU")["artifacts"][path]["sha256"], prior["input_sha256"][kind])
        for case in ("6QX0", "6LE5"):
            path = probe.DATA / "tier_controls_2026-12-23" / (case + ".json")
            source = json.loads(probe.checked(path, probe.PINS[case]))
            for variant in probe.variants(case):
                files = record(case, variant)["artifacts"]
                self.assertEqual(files["model.cif"]["sha256"], source["pins"][case + ".cif"])
                self.assertEqual(files["data.mtz"]["sha256"], source["projection"]["sha256"])

    def test_native_diagnostics(self):
        evidence = record("6QX0")["diagnostics"]
        self.assertIs(evidence["small_contact_warning"], True)
        contact = evidence["contact_check"]
        self.assertEqual(contact["occupancy"], [0.5, 0.5])
        self.assertAlmostEqual(contact["gemmi_angstrom"], contact["log_angstrom"], delta=0.0005)
        base = record("6LE5", "iso-off")
        for variant in probe.variants("6LE5"):
            result = record("6LE5", variant)
            self.assertEqual(result["selections"], base["selections"])
            self.assertEqual(result["diagnostics"]["geometry_headings"]["NCS torsion angle"], 8924)
            for key in ("optimize_xyz_weight", "optimize_adp_weight", "force_optimize_weights"):
                self.assertIs(result["initial_eff"]["refinement.target_weights." + key], variant.endswith("-on"))

    def test_missing_or_ambiguous_evidence(self):
        log = """Refinement flags and selection counts:
  individual_adp         =  True (iso = 2 aniso = 0)
  group_adp              = False (2 atoms in 1 groups)
  tls                    =  True (2 atoms in 2 groups)
  occupancies            = False (0 atoms)

  Geometry Restraints Library: test
"""
        geo = "Bond | covalent geometry | restraints: 8\n"
        params = ("1SAR", "fixed", {"protein": 2}, b"")
        self.assertEqual(probe.diagnostics(*params, log, geo)["active_adp_groups"], 0)
        for invalid in (log + log, log.replace("iso = 2", "iso = 1"),
                        log.replace("2 atoms in 2", "2 atoms in 1"), log.replace("tls", "other")):
            with self.assertRaises(ValueError):
                probe.diagnostics(*params, invalid, geo)
        for invalid in ("", geo + geo):
            with self.assertRaises(ValueError):
                probe.diagnostics(*params, log, invalid)

    def test_refuse_substitution_before_launch(self):
        for bad in ({"test": True}, {"test": 0}, {"other": 1}):
            with self.assertRaises(ValueError):
                probe.require_equal(bad, {"test": 1})
        with tempfile.TemporaryDirectory() as tmp:
            cache = Path(tmp)
            (cache / "9teu.pdb").write_bytes(b"other")
            with self.assertRaisesRegex(ValueError, "Unexpected source"):
                probe.inputs("9TEU", cache)
            with self.assertRaises(ValueError):
                probe.profile("6LE5", "iso-off", {atom("A", 1, "CA"): "protein"})
            with patch.object(probe.toolchain, "phenix_build_evidence", return_value={"parsed_build": None}):
                with self.assertRaisesRegex(ValueError, "Unverified PHENIX"):
                    probe.check_installation(cache)


if __name__ == "__main__":
    unittest.main()
