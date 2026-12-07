#!/usr/bin/env python3
"""Owned-byte tests; no native process, vendor import or installation is used."""

from __future__ import annotations

import copy
import hashlib
import json
import struct
import unittest

import onesar_t05_native_population as native
import onesar_t05_population as v1


def atom_line(serial, chain, resid, xyz, *, water=False, occupancy=1.0, sulfur=False):
    record, residue = ("HETATM", "HOH") if water else ("ATOM", "CYS" if sulfur else "ALA")
    name, element = (" SG ", "S") if sulfur else (" O  ", "O")
    return (f"{record:<6}{serial:5d} {name} {residue:>3} {chain}{resid:4d}    "
            f"{xyz[0]:8.3f}{xyz[1]:8.3f}{xyz[2]:8.3f}{occupancy:6.2f}{20.0:6.2f}"
            f"          {element:>2}  ")


def f32(value):
    return struct.unpack("!f", struct.pack("!f", value))[0]


def make_node(identifier, line, flags):
    return {
        "id": identifier, "parent_id": 0, "flags": flags,
        "properties": native.WATER_PROP if line[17:20] == "HOH" else 0,
        "atom_type": native.ATOM_O if line[76:78].strip() == "O" else 13,
        "model": 0, "file_number": 1, "residue_number": int(line[22:26]),
        "chain_hex": line[20:22].encode("ascii").hex(),
        "segid_hex": line[72:76].encode("ascii").hex(),
        "hy36_residue_hex": line[22:26].encode("ascii").hex(),
        "resname_hex": line[17:20].encode("ascii").hex(),
        "atomname_hex": line[12:16].encode("ascii").hex(),
        "icode_hex": line[26].encode("ascii").hex(),
        "altloc_hex": line[16].encode("ascii").hex(),
        "coordinates": [f32(float(line[i:i + 8])) for i in (30, 38, 46)],
        "occupancy": f32(float(line[54:60])), "b_factor": f32(float(line[60:66])),
        "generated": False,
    }


def node_line(node):
    fields = [
        "N", str(node["id"]), str(node["parent_id"]), str(node["flags"]),
        str(node["properties"]), str(node["atom_type"]), str(node["model"]),
        str(node["file_number"]), str(node["residue_number"]),
        *(node[field] for field in native.RAW_IDENTITY_FIELDS),
        *(float(value).hex() for value in node["coordinates"]),
        float(node["occupancy"]).hex(), float(node["b_factor"]).hex(),
        str(int(node["generated"])),
    ]
    return "\t".join(fields)


def trace_bytes(original, generated=(), *, count=False):
    effective = [*original, *generated]
    lines = ["PROTSTRUCT_PROBE_OBSERVER\t1", "B\toriginal"]
    lines += [node_line(node) for node in original]
    lines.append(f"E\toriginal\t{len(original)}")
    lines += [f"G\t{node['id']}\t{node['parent_id']}" for node in generated]
    lines.append("B\teffective")
    lines += [node_line(node) for node in effective]
    lines.append(f"E\teffective\t{len(effective)}")
    total = len(original) + len(effective)
    if count:
        lines.append("B\tcount")
        lines += [node_line(node) for node in effective]
        lines.append(f"E\tcount\t{len(effective)}")
        cardinality = sum(bool(node["flags"] & native.SET1) for node in effective)
        lines.append(f"C\t1\t{cardinality}\t{len(effective)}")
        total += len(effective)
    lines.append(f"Z\t{len(original)}\t{len(generated)}\t{total}\t{int(count)}")
    return ("\n".join(lines) + "\n").encode("ascii")


def pin(label):
    payload = label.encode("ascii")
    return {"path": f"/owned/{label}", "sha256": hashlib.sha256(payload).hexdigest(),
            "bytes": len(payload)}


def raw_contact(source, target, kind="hb", gap="-0.1"):
    written_gap = f"{float(gap):.3f}"
    fields = ["", "1->2", kind, source, target, written_gap, written_gap,
              "0.000", "0.000", "0.000", "0.000", "0.0000",
              "O", "H", "0.000", "0.000", "0.000", "20.00", "20.00"]
    return (":".join(fields) + "\n").encode("ascii")


def fixture(producer=v1.LEGACY, *, phantom=True, low_occupancy=True):
    lines = [atom_line(1, "A", 1, (3, 0, 0)), atom_line(2, "B", 1, (0, 3, 0)),
             atom_line(3, "W", 1, (0, 0, 0), water=True)]
    if low_occupancy:
        lines.append(atom_line(4, "B", 72, (10, 0, 0), occupancy=0.30, sulfur=True))
    pdb = ("\n".join(lines) + "\n").encode("ascii")
    originals = []
    for index, line in enumerate(reversed(lines), 1):
        if line[17:20] == "HOH":
            flags = native.SET2
        elif producer == v1.LEGACY and float(line[54:60]) <= 0.33:
            flags = 0
        else:
            flags = native.SET1 | native.SET2
        originals.append(make_node(index, line, flags))
    parent = next(node for node in originals if node["properties"] & native.WATER_PROP)
    generated = []
    if phantom:
        for offset, xyz in enumerate(((1.0, 0.0, 0.0), (0.0, 1.0, 0.0)), 1):
            node = copy.deepcopy(parent)
            node.update(id=len(originals) + offset, parent_id=parent["id"],
                        atom_type=native.ATOM_HOD, atomname_hex=b" H? ".hex(),
                        coordinates=list(xyz), generated=True)
            generated.append(node)
    count_nodes = copy.deepcopy(originals)
    for node in count_nodes:
        node["flags"] = native.SET1 if node["flags"] & native.SET1 else 0
    atoms = v1._atoms(pdb)
    raw = raw_contact(atoms[0]["probe_label"], atoms[1]["probe_label"], "bo", "-0.5")
    if phantom:
        generated_label = native._native_label(generated[0])
        raw += raw_contact(atoms[0]["probe_label"], generated_label)
    count_raw = f"atoms selected: {sum(bool(n['flags'] & native.SET1) for n in count_nodes)}\n".encode("ascii")
    percent = 33 if producer == v1.LEGACY else 1
    input_arg = "prepared.pdb" if producer == v1.LEGACY else "-"
    contact_tail = ["-u", "-q", "-mc", "-het", "-once"]
    if producer == v1.PHENIX:
        contact_tail.append("-NOVDWOUT")
    contact_tail += [f"ogt{percent} not water", f"ogt{percent}", input_arg]
    count_tail = ["-q", "-mc", "-het", "-dumpatominfo", f"ogt{percent} not water", input_arg]

    def invocation(tail, output, trace):
        calls = {}
        for role in ("stock", "observer"):
            calls[role] = {"argv": [f"/owned/{role}-probe", *tail], "input_bytes": pdb,
                           "stdout": output, "stderr": b"", "returncode": 0,
                           "executable": pin(f"{role}-probe")}
        calls["observer"]["trace"] = trace
        return calls

    material = {
        "original_pdb": pdb, "prepared_pdb": pdb, "producer": producer, "synthetic": True,
        "contact": invocation(contact_tail, raw, trace_bytes(originals, generated)),
        "count": invocation(count_tail, count_raw, trace_bytes(count_nodes, count=True)),
        "identities": {"preparation_argv": [["/owned/reduce", "-DB", "/owned/dictionary", "prepared.pdb"]],
                       "artifacts": {role: pin(role) for role in native.REQUIRED_ARTIFACT_ROLES}},
    }
    return material, originals, generated, count_nodes


def hydrogen_fixture(order=("H", "D"), *, changed_coordinate=False):
    material, *_ = fixture(phantom=False, low_occupancy=False)
    lines = material["prepared_pdb"].decode("ascii").splitlines()
    hydrogen = atom_line(4, "A", 1, (1, 0, 0))
    hydrogen = hydrogen[:12] + " H1 " + hydrogen[16:76] + " H" + hydrogen[78:]
    deuterium = atom_line(5, "B", 1, (0, 1.25 if changed_coordinate else 1, 0))
    deuterium = deuterium[:12] + " D1 " + deuterium[16:76] + " D" + deuterium[78:]
    by_element = {"H": hydrogen, "D": deuterium}
    lines += [by_element[element] for element in order]
    prepared = ("\n".join(lines) + "\n").encode("ascii")
    originals = []
    for index, line in enumerate(reversed(lines), 1):
        flags = native.SET2 if line[17:20] == "HOH" else native.SET1 | native.SET2
        node = make_node(index, line, flags)
        if line[76:78].strip() in {"H", "D"}:
            node["atom_type"] = 1
        originals.append(node)
    counts = copy.deepcopy(originals)
    for node in counts:
        node["flags"] = native.SET1 if node["flags"] & native.SET1 else 0
    material["prepared_pdb"] = prepared
    for invocation in (material["contact"], material["count"]):
        for role in ("stock", "observer"):
            invocation[role]["input_bytes"] = prepared
    material["contact"]["observer"]["trace"] = trace_bytes(originals)
    material["count"]["observer"]["trace"] = trace_bytes(counts, count=True)
    for role in ("stock", "observer"):
        material["count"][role]["stdout"] = b"atoms selected: 4\n"
    return material


class NativePopulationTests(unittest.TestCase):
    def test_complete_native_populations_include_noncontacts_and_duplicate_phantoms(self):
        for producer in (v1.LEGACY, v1.PHENIX):
            with self.subTest(producer=producer):
                material, _, _, _ = fixture(producer)
                result = native.build_native_population_record(**material)
                self.assertTrue(result["native_membership_available"])
                self.assertEqual(len(result["prepared_atoms"]), 4)
                self.assertEqual(len(result["generated_target_nodes"]), 2)
                self.assertEqual(result["prepared_hydrogen_keys"], [])
                target = result["raw_contact_rows"][1]["target_binding"]
                self.assertEqual(target["observer_ids"], [5, 6])
                self.assertFalse(target["unique_row_to_node_association_available"])
                self.assertFalse(result["installed_binary_internals_attested"])
                self.assertFalse(result["scientific_comparison_admitted"])
                self.assertFalse(result["study_execution_authorized"])
                json.dumps(result, allow_nan=False)

    def test_legacy_unfiltered_denominator_and_selector_contrast_are_separate(self):
        legacy, *_ = fixture(v1.LEGACY)
        phenix, *_ = fixture(v1.PHENIX)
        result = native.build_native_population_record(**legacy)
        self.assertEqual(len(result["prepared_source_keys"]), 2)
        self.assertEqual(result["denominator_count"], 3)
        self.assertAlmostEqual(result["clashscore"], 1000.0 / 3)
        self.assertEqual(result["count_role"], "supplemental_membership_check")
        other = native.build_native_population_record(**phenix)
        self.assertEqual(len(other["prepared_source_keys"]), 3)
        comparison = native.compare_native_population_materials(legacy, phenix)
        self.assertFalse(comparison["equal_dimensions"]["prepared_source_keys"])
        self.assertTrue(comparison["equal_dimensions"]["denominator_keys"])
        self.assertTrue(comparison["hydrogen_coordinates_equal"])
        self.assertFalse(comparison["causal_decomposition_established"])

    def test_missing_and_truncated_trace_do_not_create_membership(self):
        material, *_ = fixture()
        material["count"] = None
        self.assertEqual(native.build_native_population_record(**material)["status"],
                         "native_membership_unavailable")
        material, *_ = fixture()
        material["contact"]["observer"]["trace"] = None
        self.assertFalse(native.build_native_population_record(**material)["native_membership_available"])
        material, *_ = fixture()
        raw = material["contact"]["observer"]["trace"]
        material["contact"]["observer"]["trace"] = raw.rsplit(b"Z\t", 1)[0]
        with self.assertRaises(ValueError):
            native.build_native_population_record(**material)

    def test_stock_observer_outputs_exit_input_and_argv_are_bound(self):
        mutations = [
            lambda m: m["contact"]["observer"].update(stdout=b""),
            lambda m: m["count"]["stock"].update(returncode=1),
            lambda m: m["contact"]["stock"].update(returncode=True),
            lambda m: m["contact"]["stock"].update(stderr=b"dictionary error"),
            lambda m: m["contact"]["observer"].update(input_bytes=b"changed"),
            lambda m: m["contact"]["observer"]["argv"].__setitem__(-2, "ogt1"),
            lambda m: m["count"]["stock"]["executable"].update(sha256="0" * 64),
        ]
        for mutation in mutations:
            with self.subTest(mutation=mutation):
                material, *_ = fixture()
                mutation(material)
                with self.assertRaises(ValueError):
                    native.build_native_population_record(**material)

    def test_generated_sources_clashes_unknown_labels_and_false_parents_are_refused(self):
        for case in ("source", "clash", "unknown", "flags", "water", "parent", "element"):
            with self.subTest(case=case):
                material, originals, generated, _ = fixture()
                atoms = v1._atoms(material["prepared_pdb"])
                label = native._native_label(generated[0])
                if case == "source":
                    raw = raw_contact(label, atoms[0]["probe_label"])
                elif case == "clash":
                    raw = raw_contact(atoms[0]["probe_label"], label, "bo", "-0.5")
                elif case == "unknown":
                    raw = raw_contact(atoms[0]["probe_label"], label.replace(" H? ", " HX "))
                else:
                    if case == "flags":
                        generated[0]["flags"] = 3
                    elif case == "water":
                        next(n for n in originals if n["id"] == generated[0]["parent_id"])["properties"] = 0
                    elif case == "parent":
                        generated[0]["chain_hex"] = b" X".hex()
                    else:
                        generated[0]["atom_type"] = native.ATOM_O
                    material["contact"]["observer"]["trace"] = trace_bytes(originals, generated)
                    raw = material["contact"]["stock"]["stdout"]
                for role in ("stock", "observer"):
                    material["contact"][role]["stdout"] = raw
                with self.assertRaises(ValueError):
                    native.build_native_population_record(**material)

    def test_complete_original_identity_and_binary32_values_are_required(self):
        for field, value in (("coordinates", [1.23456789, 0.0, 0.0]), ("occupancy", 0.30),
                             ("file_number", 2), ("model", 1), ("segid_hex", b"BAD ".hex())):
            with self.subTest(field=field):
                material, original, generated, _ = fixture()
                original[0][field] = value
                material["contact"]["observer"]["trace"] = trace_bytes(original, generated)
                with self.assertRaises(ValueError):
                    native.build_native_population_record(**material)
        material, original, _, _ = fixture(phantom=False)
        for index, node in enumerate(original[1:], 1):
            node["id"] = index
        material["contact"]["observer"]["trace"] = trace_bytes(original[1:])
        with self.assertRaisesRegex(ValueError, "omits prepared atoms"):
            native.build_native_population_record(**material)

    def test_count_population_and_cardinality_are_independent_checks(self):
        for case in ("cardinality", "membership", "target", "generated"):
            with self.subTest(case=case):
                material, _, generated, nodes = fixture()
                if case == "cardinality":
                    for role in ("stock", "observer"):
                        material["count"][role]["stdout"] = b"atoms selected: 3\n"
                elif case == "membership":
                    selected = next(n for n in nodes if n["flags"] & native.SET1)
                    excluded = next(n for n in nodes if not n["flags"] and n["properties"] == 0)
                    selected["flags"], excluded["flags"] = 0, native.SET1
                    material["count"]["observer"]["trace"] = trace_bytes(nodes, count=True)
                elif case == "target":
                    nodes[0]["flags"] |= native.SET2
                    material["count"]["observer"]["trace"] = trace_bytes(nodes, count=True)
                else:
                    material["count"]["observer"]["trace"] = trace_bytes(nodes, generated, count=True)
                with self.assertRaises(ValueError):
                    native.build_native_population_record(**material)

    def test_target_only_occupancy_contradiction_is_refused_without_contact_endpoint(self):
        material, originals, generated, _ = fixture(v1.LEGACY)
        low = next(node for node in originals if node["residue_number"] == 72)
        self.assertEqual(low["flags"], 0)
        low["flags"] = native.SET2
        material["contact"]["observer"]["trace"] = trace_bytes(originals, generated)
        with self.assertRaisesRegex(ValueError, "target.*occupancy"):
            native.build_native_population_record(**material)

    def test_raw_atom_type_blanks_and_self_contacts_are_refused(self):
        for case in ("source_type_empty", "source_type_spaces", "target_type_empty",
                     "target_type_spaces", "self_contact"):
            with self.subTest(case=case):
                material, *_ = fixture()
                fields = material["contact"]["stock"]["stdout"].splitlines()[0].decode("ascii").split(":")
                if case == "self_contact":
                    fields[4] = fields[3]
                else:
                    index = 12 if case.startswith("source") else 13
                    fields[index] = "" if case.endswith("empty") else "   "
                payload = (":".join(fields) + "\n").encode("ascii")
                for role in ("stock", "observer"):
                    material["contact"][role]["stdout"] = payload
                with self.assertRaises(ValueError):
                    native.build_native_population_record(**material)

    def test_raw_bytes_and_v1_generated_key_refusal_are_preserved(self):
        material, *_ = fixture()
        for payload in (b"\xff", material["contact"]["stock"]["stdout"].replace(b"-0.5", b"nan", 1)):
            mutated = copy.deepcopy(material)
            for role in ("stock", "observer"):
                mutated["contact"][role]["stdout"] = payload
            with self.assertRaises(ValueError):
                native.build_native_population_record(**mutated)
        with self.assertRaises(ValueError):
            v1._contact_rows(material["contact"]["stock"]["stdout"], v1._atoms(material["prepared_pdb"]))

    def test_unselected_noncontact_native_nodes_are_not_silently_dropped(self):
        material, *_ = fixture(v1.LEGACY)
        result = native.build_native_population_record(**material)
        low = next(a for a in result["prepared_atoms"] if a["key"][2] == 72)
        self.assertNotIn(low["key"], result["prepared_source_keys"])
        self.assertIn(low["key"], result["denominator_keys"])
        self.assertEqual(len(result["contact_phase_inventories"]["original"]), 4)

    def test_declared_identity_content_is_checked(self):
        material, *_ = fixture()
        material["identities"]["artifacts"]["observer_source"]["content"] = b"changed"
        with self.assertRaises(ValueError):
            native.build_native_population_record(**material)

    def test_binary32_boundary_membership_is_observed_not_decimal_recomputed(self):
        material, original, generated, counts = fixture()
        pdb = material["prepared_pdb"].replace(b"  0.30", b"  0.33")
        material["original_pdb"] = material["prepared_pdb"] = pdb
        for invocation in (material["contact"], material["count"]):
            for role in ("stock", "observer"):
                invocation[role]["input_bytes"] = pdb
        low = next(node for node in original if node["residue_number"] == 72)
        low["occupancy"], low["flags"] = f32(0.33), native.SET1 | native.SET2
        count_low = next(node for node in counts if node["residue_number"] == 72)
        count_low["occupancy"], count_low["flags"] = f32(0.33), native.SET1
        material["contact"]["observer"]["trace"] = trace_bytes(original, generated)
        material["count"]["observer"]["trace"] = trace_bytes(counts, count=True)
        for role in ("stock", "observer"):
            material["count"][role]["stdout"] = b"atoms selected: 3\n"
        result = native.build_native_population_record(**material)
        self.assertEqual(len(result["prepared_source_keys"]), 3)
        self.assertGreater(low["occupancy"], 0.33)

    def test_complete_zero_contact_population_remains_supported(self):
        material, *_ = fixture(phantom=False)
        for role in ("stock", "observer"):
            material["contact"][role]["stdout"] = b""
        result = native.build_native_population_record(**material)
        self.assertEqual(result["clashscore"], 0.0)
        self.assertEqual(result["raw_contact_rows"], [])
        self.assertEqual(result["generated_target_nodes"], [])

    def test_explicit_model_is_not_conflated_with_implicit_native_zero(self):
        material, original, generated, counts = fixture()
        pdb = b"MODEL        1\n" + material["prepared_pdb"] + b"ENDMDL\n"
        material["original_pdb"] = material["prepared_pdb"] = pdb
        for invocation in (material["contact"], material["count"]):
            for role in ("stock", "observer"):
                invocation[role]["input_bytes"] = pdb
        for node in (*original, *generated, *counts):
            node["model"] = 1
        material["contact"]["observer"]["trace"] = trace_bytes(original, generated)
        material["count"]["observer"]["trace"] = trace_bytes(counts, count=True)
        result = native.build_native_population_record(**material)
        self.assertEqual(result["model_binding"], "explicit sole MODEL")

    def test_synthetic_designation_requires_a_boolean(self):
        material, *_ = fixture()
        material["synthetic"] = 1
        with self.assertRaises(ValueError):
            native.build_native_population_record(**material)

    def test_owned_unprepared_control_has_no_fabricated_reduce_identity(self):
        material, *_ = fixture(low_occupancy=False)
        identities = material["identities"]
        identities["preparation_mode"] = "owned_unprepared_control"
        identities["preparation_argv"] = []
        for role in ("preparation_executable", "preparation_dictionary"):
            del identities["artifacts"][role]
        result = native.build_native_population_record(**material)
        provenance = result["provenance"]
        self.assertEqual(provenance["preparation_mode"], "owned_unprepared_control")
        self.assertEqual(provenance["preparation_argv"], [])
        self.assertEqual(provenance["not_applicable_artifact_roles"],
                         ["preparation_dictionary", "preparation_executable"])
        self.assertFalse(result["scientific_comparison_admitted"])
        for case in ("real", "changed_input", "argv", "fabricated_identity"):
            with self.subTest(case=case):
                changed = copy.deepcopy(material)
                if case == "real":
                    changed["synthetic"] = False
                elif case == "changed_input":
                    changed["original_pdb"] += b"END\n"
                elif case == "argv":
                    changed["identities"]["preparation_argv"] = [["reduce", "prepared.pdb"]]
                else:
                    changed["identities"]["artifacts"]["preparation_executable"] = pin("fake-reduce")
                with self.assertRaises(ValueError):
                    native.build_native_population_record(**changed)

    def test_native_preparation_cannot_omit_actual_argv_or_required_pins(self):
        for case in ("argv", "pin", "unknown_mode"):
            with self.subTest(case=case):
                material, *_ = fixture()
                if case == "argv":
                    material["identities"]["preparation_argv"] = []
                elif case == "pin":
                    del material["identities"]["artifacts"]["preparation_dictionary"]
                else:
                    material["identities"]["preparation_mode"] = "silent-no-preparation"
                with self.assertRaises(ValueError):
                    native.build_native_population_record(**material)

    def test_hydrogen_coordinate_comparison_uses_keys_not_prepared_order(self):
        left = hydrogen_fixture(("H", "D"))
        reordered = hydrogen_fixture(("D", "H"))
        comparison = native.compare_native_population_materials(left, reordered)
        self.assertFalse(comparison["equal_dimensions"]["prepared_input"])
        self.assertTrue(comparison["equal_dimensions"]["prepared_hydrogen_keys"])
        self.assertTrue(comparison["hydrogen_coordinates_equal"])
        self.assertFalse(comparison["causal_decomposition_established"])

    def test_hydrogen_coordinate_change_remains_distinct_after_coherent_reordering(self):
        left = hydrogen_fixture(("H", "D"))
        changed = hydrogen_fixture(("D", "H"), changed_coordinate=True)
        comparison = native.compare_native_population_materials(left, changed)
        self.assertTrue(comparison["equal_dimensions"]["prepared_hydrogen_keys"])
        self.assertFalse(comparison["hydrogen_coordinates_equal"])

    def test_each_literal_executable_argv_is_bound_to_its_declared_pin_path(self):
        for role in ("stock", "observer"):
            with self.subTest(role=role):
                material, *_ = fixture()
                for invocation in (material["contact"], material["count"]):
                    invocation[role]["executable"]["path"] = f"/owned/foreign-{role}-probe"
                with self.assertRaises(ValueError):
                    native.build_native_population_record(**material)

    def test_extra_native_precision_cannot_change_threshold_classification(self):
        for producer, index in ((v1.LEGACY, 5), (v1.PHENIX, 6)):
            with self.subTest(producer=producer):
                material, *_ = fixture(producer, phantom=False)
                fields = material["contact"]["stock"]["stdout"].decode("ascii").strip("\n").split(":")
                fields[index] = "-0.400"
                baseline = (":".join(fields) + "\n").encode("ascii")
                for role in ("stock", "observer"):
                    material["contact"][role]["stdout"] = baseline
                self.assertEqual(native.build_native_population_record(**material)["clash_pair_count"], 1)
                fields[index] = "-0.3999"
                malformed = (":".join(fields) + "\n").encode("ascii")
                for role in ("stock", "observer"):
                    material["contact"][role]["stdout"] = malformed
                with self.assertRaises(ValueError):
                    native.build_native_population_record(**material)

    def test_all_numeric_fields_require_exact_native_fixed_decimal_grammar(self):
        precision = {**dict.fromkeys(range(5, 11), 3), 11: 4,
                     **dict.fromkeys(range(14, 17), 3), 17: 2, 18: 2}
        for index, places in precision.items():
            ordinary = "0." + "0" * places
            invalid_values = ("+" + ordinary, "0e0", "0_" + ordinary,
                              " " + ordinary, ordinary + " ", ordinary + "1", "0", "-." + "0" * places)
            for invalid in invalid_values:
                with self.subTest(index=index, invalid=invalid):
                    material, *_ = fixture(phantom=False)
                    fields = material["contact"]["stock"]["stdout"].decode("ascii").strip("\n").split(":")
                    fields[index] = invalid
                    raw = (":".join(fields) + "\n").encode("ascii")
                    for role in ("stock", "observer"):
                        material["contact"][role]["stdout"] = raw
                    with self.assertRaises(ValueError):
                        native.build_native_population_record(**material)

    def test_native_signed_negative_zero_is_supported_at_all_precisions(self):
        material, *_ = fixture(phantom=False)
        fields = material["contact"]["stock"]["stdout"].decode("ascii").strip("\n").split(":")
        precision = {**dict.fromkeys(range(5, 11), 3), 11: 4,
                     **dict.fromkeys(range(14, 17), 3), 17: 2, 18: 2}
        for index, places in precision.items():
            fields[index] = "-0." + "0" * places
        raw = (":".join(fields) + "\n").encode("ascii")
        for role in ("stock", "observer"):
            material["contact"][role]["stdout"] = raw
        self.assertEqual(native.build_native_population_record(**material)["clash_pair_count"], 0)


if __name__ == "__main__":
    unittest.main()
