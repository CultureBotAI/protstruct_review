"""Hermetic receipt, warning-scope and source substitution checks for #1047/#1048."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from adhoc import development_evidence_2026_12_26 as dossier

PINS = {
    "9TEU": "89e9c76746c7bb34a46110454cf61137b495a19cec83131a9610fa6cda93ac91",
    "6QX0": "da39db18baa8c93ff99c75e8c39e754f19259c32cdd7167dc1d6b51a03007823",
    "1SAR": "e254b8f25d62ee5b94ebac4743263ab94fd89a1cb1774379750f3e19ce1416d8",
    "6LE5": "d91830a07251458eaa1c2c53e22380467fe8dbd25aeeb5519eecfaec1b5b2bbc",
}
PEPTIDE = '''    Chain: "A"
      Conformer: "B"
          Classifications: {'peptide': 131}
          Unresolved non-hydrogen bonds: 5
          Unresolved non-hydrogen angles: 6
'''


def saved(case):
    return json.loads(dossier.profiles.checked(dossier.DEST / f"{case}.json", PINS[case]))


def observed(case):
    return json.loads(dossier.profiles.checked(
        dossier.DATA / "observed_reflections_2026-12-24" / f"{case}.json",
        dossier.candidate.PINS[case]))


class TestDevelopmentEvidence(unittest.TestCase):
    def test_saved_control_and_partition_joins(self):
        self.assertEqual(set(PINS), {p.stem for p in dossier.DEST.iterdir()})
        for case in PINS:
            with self.subTest(case=case):
                receipt, obs = saved(case), observed(case)
                dossier.check_input_source(case, obs)
                self.assertEqual(receipt["case"], case)
                model = obs["phenix_args"][0]
                self.assertEqual(receipt["model_sha256"], obs["artifacts"][model]["sha256"])
                self.assertEqual(receipt["mtz_sha256"], obs["artifacts"]["data.mtz"]["sha256"])
                evaluation = receipt["evaluation"]
                self.assertEqual(evaluation["observed_sha256"], dossier.candidate.PINS[case])
                self.assertEqual(evaluation["native_log_sha256"], obs["artifacts"]["native.log"]["sha256"])
                self.assertEqual(evaluation["candidate_sha256"], dossier.CANDIDATE_PINS[case])
                for part, entry in evaluation["eligible_partitions"].items():
                    pop = obs["populations"]
                    self.assertEqual(entry, {k: pop["input"][part][k] for k in ("count", "hkl_sha256")})
                    self.assertEqual(evaluation["native_losses"][part], entry["count"] - pop["returned"][part]["count"])
                self.assertIs(evaluation["candidate_registered"], False)
                self.assertIs(evaluation["native_preserves_input_partitions"], False)
                self.assertEqual(receipt["stage4_refusal_sha256"], dossier.REFUSAL)
                for field in ("sleep_custody_evidenced", "held_out_enrolled", "frozen_result_free", "execution_authorized"):
                    self.assertIs(receipt[field], False)

    def test_warning_lines_and_distinct_contexts(self):
        for case, unique, occurrences in (("9TEU", 12, 12), ("6QX0", 0, 0), ("1SAR", 0, 0), ("6LE5", 40, 160)):
            receipt = saved(case)
            self.assertEqual(receipt["distinct_chain_conformer_categories"], unique)
            self.assertEqual(sum(row["warning_lines"] for row in receipt["profiles"].values()), occurrences)
            self.assertEqual(set(receipt["profiles"]), set(dossier.profiles.variants(case)))
            for variant, row in receipt["profiles"].items():
                name = f"{case}-{variant}.json"
                profile = json.loads(dossier.profiles.checked(dossier.DATA / "native_profiles_2026-12-23" / name,
                                                             row["profile_sha256"]))
                self.assertEqual(row["refine_log_sha256"], profile["artifacts"]["refine.log"]["sha256"])
                self.assertEqual(row["warning_lines"], profile["diagnostics"]["unresolved_non_hydrogen_messages"])
        tier4 = saved("6LE5")
        contexts = tier4["peptide_warning_contexts"]
        self.assertEqual([b["chain"] for b in contexts], list("ABCDEFGH"))
        self.assertEqual({b["conformer"] for b in contexts}, {""})
        self.assertEqual(tier4["coordinates"]["annotated_residues_by_chain"],
                         {b["chain"]: b["truncation_to_alanine"] for b in contexts})
        self.assertEqual(tier4["coordinates"]["annotated_atom_names"], 938)
        self.assertEqual(saved("9TEU")["coordinates"]["remark_470"], ["A", 25, "LYS", ["CE", "NZ"]])

    def test_warning_parser_rejects_lost_context_or_ambiguous_repeat(self):
        block, = dossier.warning_contexts(PEPTIDE, 2)
        self.assertEqual((block["chain"], block["conformer"], block["reported_counts"]),
                         ("A", "B", {"bonds": 5, "angles": 6}))
        for changed in (PEPTIDE.replace("angles", "bonds"), PEPTIDE.replace("angles", "other"),
                        PEPTIDE.replace("peptide", "water"), PEPTIDE.replace('      Conformer: "B"', ""),
                        PEPTIDE.replace("          Unresolved", '    Chain: "A"\n          Unresolved', 1),
                        PEPTIDE.replace("          Unresolved", "  Time building chain proxies: 0.1\n          Unresolved", 1)):
            with self.subTest(log=changed), self.assertRaises(ValueError):
                dossier.warning_contexts(changed, 2)
        with self.assertRaisesRegex(ValueError, "Number"):
            dossier.warning_contexts(PEPTIDE, 11)  # 11 is the sum of the two reported values.

    def test_repeated_peptide_scope_with_disjoint_categories(self):
        scope = '    Chain: "A"\n      Conformer: "B"\n'
        first = (scope + "          Classifications: {'peptide': 131}\n"
                 "          Incomplete info: {'truncation_to_alanine': 5}\n"
                 "          Unresolved non-hydrogen bonds: 5\n")
        second = (scope + "          Classifications: {'peptide': 10}\n"
                  "          Incomplete info: {'truncation_to_alanine': 1}\n")
        angle = "          Unresolved non-hydrogen angles: 6\n"
        for warnings, count in (("", 1), (angle, 2)):
            with self.subTest(warnings=warnings), self.assertRaisesRegex(ValueError, "Repeated peptide"):
                dossier.warning_contexts(first + second + warnings, count)
        water = scope + "          Classifications: {'water': 10}\n"
        block, = dossier.warning_contexts(first + angle + water, 2)
        self.assertEqual(block, {"chain": "A", "conformer": "B", "peptide_residues": 131,
                                 "truncation_to_alanine": 5, "reported_counts": {"bonds": 5, "angles": 6}})

    def test_equal_length_substitution_and_rewritten_local_manifest(self):
        # Only filesystem reads are virtual. The real checker reads and hashes every byte.
        root = dossier.DATA
        published = root / "source.json"
        local = root / "run/receipt.json"
        log = root / "run/refine.log"
        original = PEPTIDE.encode()
        altered = original.replace(b"angles: 6", b"angles: 7")

        def record(raw):
            return json.dumps({"artifacts": {"refine.log": {"bytes": len(raw),
                              "sha256": sha256(raw).hexdigest()}}}).encode()

        pin = sha256(record(original)).hexdigest()
        files = {published: record(original), local: record(original), log: original}
        with patch.object(Path, "read_bytes", autospec=True, side_effect=files.__getitem__):
            args = (root, "run", local.name, published, pin, [log.name])
            self.assertEqual(dossier.checked_run(*args)[1][log.name], original)
            files[log] = altered
            with self.assertRaisesRegex(ValueError, "refine.log"):
                dossier.checked_run(*args)
            files[local] = record(altered)
            with self.assertRaisesRegex(ValueError, "receipt.json"):
                dossier.checked_run(*args)
            files[published] = files[local]
            with self.assertRaisesRegex(ValueError, "source.json"):
                dossier.checked_run(*args)

    def test_input_and_coordinate_substitutions(self):
        source = observed("6LE5")
        for key in ("model.cif", "data.mtz"):
            wrong = deepcopy(source)
            wrong["artifacts"][key] = observed("6QX0")["artifacts"][key]
            with self.assertRaisesRegex(ValueError, "input identities"):
                dossier.check_input_source("6LE5", wrong)
        remark = b"REMARK 470     LYS A  25    CE   NZ  \n"
        atoms = {("A", n, "", "LYS", "CA", "", "C"): "protein" for n in (25, 112)}
        self.assertEqual(dossier.coordinate_context("9TEU", remark, atoms)["remark_470"],
                         ["A", 25, "LYS", ["CE", "NZ"]])
        atoms["A", 25, "", "LYS", "CE", "B", "C"] = "protein"
        with self.assertRaisesRegex(ValueError, "REMARK 470 disagrees"):
            dossier.coordinate_context("9TEU", remark, atoms)

    def test_variant_change_at_fixed_warning_line_count(self):
        retained = saved("6LE5")

        def variant_evidence(case, variant, root, obs):
            blocks = deepcopy(retained["peptide_warning_contexts"])
            if variant == "group-on":
                blocks[0]["reported_counts"]["angles"] += 1
            return retained["profiles"][variant], blocks, retained["coordinates"]
        with patch.object(dossier, "evaluator_evidence", return_value=(observed("6LE5"), retained["evaluation"])), \
             patch.object(dossier, "profile_evidence", side_effect=variant_evidence), \
             self.assertRaisesRegex(ValueError, "Warning contexts across variants"):
            dossier.replay("6LE5", dossier.DATA, dossier.DATA)

    def test_cif_author_ids_and_annotation_identity(self):
        columns = ("PDB_model_num polymer_flag occupancy_flag auth_asym_id auth_seq_id "
                   "PDB_ins_code auth_comp_id auth_atom_id label_alt_id label_seq_id").split()
        header = "data_test\nloop_\n" + "".join(f"_pdbx_unobs_or_zero_occ_atoms.{k}\n" for k in columns)
        row = "1 Y 1 A 126 ? LYS CG ? 30\n"
        atoms = {("A", 126, "", "LYS", "CB", "", "C"): "protein"}

        def read(rows):
            return dossier.coordinate_context("6LE5", (header + rows).encode(), atoms)

        self.assertEqual(read(row)["annotated_residues_by_chain"], {"A": 1})
        for rows in (row * 2, row.replace("CG", "CB"), row.replace("126", "30"),
                     row.replace("CG ?", "CG B"), row.replace("126 ?", "126 A")):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                read(rows)


if __name__ == "__main__":
    unittest.main()
