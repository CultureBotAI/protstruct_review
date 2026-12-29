"""Hermetic wire fixtures for the #876 decoder. Run directly with the locked Python."""
import json
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import reduce_native_observer as observer


NONCE = "a" * 64
DICT = observer.sha256(b"synthetic dictionary")
PATH = "6462"
INPUT = observer.sha256(b"in")
OUTPUT = observer.sha256(b"out")


def common():
    return [
        f"header reduce-native-v1 {observer.REVISION} {observer.observer_map_sha256()} 42",
        f"route 1 explicit {PATH}", f"input 2 {INPUT}", "models 1",
        "plan standard 414c41 5",
        f"db_open {PATH} 7 17 20", f"db_index 20 {DICT} 2 2",
        "db_parse 484554 3 3", "lookup parsed 484554", "plan dictionary 484554 1",
        "lookup cached 484554", "lookup missing 494f4e", "plan missing 494f4e 0",
    ]


def process_end(status, adjusted=0):
    return [f"optimizer_return {status} {adjusted}", f"output 1 3 {OUTPUT}",
            f"normal_return_site {status}", f"main_after_output {status}"]


def fixture(*causes):
    """Build synthetic single-model events with one singleton and ordered two-mover cliques."""
    count = len(causes) * 2 + 1
    keys = [(f"{i:02x}", f"{i + 1:02x}") for i in range(2, count + 1, 2)]
    rows = [*common(), f"gate 3 3 1 {count}", f"eligible {count} {count}",
            f"inventory 1 {len(causes)}", "group 0 1 01"]
    for group, (a, b) in enumerate(keys, 1):
        rows.append(f"group {group} 2 {a},{b}")
    rows.extend(["begin 0 1 01", "choice 0 01 high 0 0 0 0", "local 0 singles 0"])
    aggregate = 0
    for group, (cause, (a, b)) in enumerate(zip(causes, keys, strict=True), 1):
        rows.append(f"begin {group} 2 {a},{b}")
        if cause == "init_failed":
            rows.append(f"init_failed {b}")
            returned = -1
        elif cause == "abandoned":
            rows.extend(["initialized", "problems 2 1", "problem penalty", "network eliminated",
                         "network_return 0", "problem penalty", "network projected_time_limit",
                         "network_return 1"])
            returned = -1
        else:
            returned = {"changed": 2, "default": 0}[cause]
            bit = int(returned > 0)
            cause = "completed"
            rows.extend(["initialized", "problems 2 1", "problem penalty", "network disabled",
                         "problem penalty", "network enumerated", "network_return 0",
                         "problem flip", "network eliminated", "network_return 0",
                         f"choice {group} {a} low {bit} {bit} {bit} {bit}",
                         f"choice {group} {b} high 0 {bit} {bit} {bit}"])
        aggregate = int(bool(aggregate) or returned <= 0)
        rows.extend([f"local {group} {cause} {returned}", f"fold {group} {returned} {aggregate}"])
    return rows + process_end(aggregate, 2 * causes.count("changed"))


def wire(rows, nonce=NONCE):
    return "".join(f"{nonce}\t{i}\t" + row.replace(" ", "\t") + "\n"
                   for i, row in enumerate(rows, 1)).encode("ascii")


def decode(raw, status=0, nonce=NONCE, digest=DICT):
    return observer.decode_trace(raw, nonce=nonce, returncode=status, dictionary_sha256=digest)


class NativeEvidenceTests(unittest.TestCase):
    def test_complete_evidence_is_json_safe(self):
        evidence = decode(wire(fixture("changed")))
        self.assertEqual(json.loads(json.dumps(evidence)), evidence)
        self.assertEqual((evidence["finding"], evidence["pid"], evidence["main_return"]),
                         ("native_zero", 42, 0))
        self.assertEqual((evidence["input_sha256"], evidence["stdout_sha256"]), (INPUT, OUTPUT))
        db = evidence["dictionary"]
        self.assertEqual((db["sha256"], db["bytes"], db["parsed_conect_lines"]),
                         (DICT, 20, {"484554": 3}))
        self.assertFalse(db["fallback_selected"])
        self.assertEqual([p["source"] for p in db["plans"]], ["standard", "dictionary", "missing"])
        self.assertEqual(evidence["singletons"]["assignments"][0]["selected_orientation"], 0)
        self.assertEqual([x["nondefault"] for x in evidence["cliques"][0]["assignments"]], [True, True])

    def test_identical_wait_and_output_distinct_native_causes(self):
        for cause, finding, returned in (
            ("default", "completed_zero_change_clique", 0),
            ("init_failed", "clique_failure", -1),
            ("abandoned", "clique_failure", -1),
        ):
            with self.subTest(cause=cause):
                result = decode(wire(fixture("changed", cause)), 1)
                self.assertEqual(result["stdout_sha256"], OUTPUT)
                self.assertEqual(result["finding"], finding)
                last = result["cliques"][-1]
                self.assertEqual(last["returned"], returned)
                if cause == "abandoned":
                    self.assertEqual(last["problems"][-1]["termination"], "projected_time_limit")
                    self.assertIsNone(last["nondefault_count"])
                if cause == "init_failed":
                    self.assertEqual(last["failed_member_hex"], "05")
                    self.assertIsNone(last["assignments"])

    def test_mixed_cliques_preserve_latched_return(self):
        result = decode(wire(fixture("default", "abandoned", "changed")), 1)
        self.assertEqual([c["returned"] for c in result["cliques"]], [0, -1, 2])
        self.assertEqual(result["finding"], "clique_failure")

    def test_singleton_only_and_explicit_empty_inventory(self):
        rows = fixture()
        rows[rows.index("choice 0 01 high 0 0 0 0")] = "choice 0 01 high 1 2 2 1"
        rows[rows.index("local 0 singles 0")] = "local 0 singles 1"
        rows[rows.index("optimizer_return 0 0")] = "optimizer_return 0 1"
        singleton = decode(wire(rows))
        self.assertEqual(singleton["cliques"], [])
        self.assertEqual((singleton["adjusted"], singleton["optimizer_return"]), (1, 0))
        rows = common() + ["gate 3 3 1 4", "eligible 4 0", "inventory 0 0",
                           "group 0 0 ", "begin 0 0 ", "local 0 singles 0"] + process_end(0)
        result = decode(wire(rows))
        self.assertEqual(result["finding"], "empty_inventory")
        self.assertEqual(result["singletons"]["assignments"], [])

    def test_index_with_only_lookup_misses(self):
        rows = fixture()
        rows[rows.index("db_parse 484554 3 3"):rows.index("gate 3 3 1 1") + 1] = [
            "lookup missing 494f4e", "plan missing 494f4e 0", "gate 1 2 1 1",
        ]
        db = decode(wire(rows))["dictionary"]
        self.assertEqual(db["parsed_conect_lines"], {})
        self.assertEqual(db["component_hydrogen_coverage"], "unassessed")

    def test_binding_and_framing(self):
        raw = wire(fixture("changed"))
        for invalid in (b"", raw[:-1], raw + b"\n", raw.replace(b"\n", b"\r\n"),
                        raw.replace(NONCE.encode(), b"b" * 64, 1), raw.replace(b"\t2\t", b"\t1\t", 1),
                        raw.replace(observer.REVISION.encode(), b"f" * 40),
                        raw.replace(observer.observer_map_sha256().encode(), b"f" * 64)):
            with self.subTest(prefix=invalid[:85]), self.assertRaises(ValueError):
                decode(invalid)
        for kwargs in (dict(nonce="A" * 64), dict(nonce="a" * 63), dict(digest="b" * 64),
                       dict(status=False), dict(status=None), dict(status=-9), dict(status=1)):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                decode(raw, **kwargs)

    def test_required_events_cannot_be_omitted_even_if_renumbered(self):
        rows = fixture("changed", "default")
        for i, row in enumerate(rows):
            with self.subTest(i=i, row=row), self.assertRaises(ValueError):
                decode(wire(rows[:i] + rows[i + 1:]), 1)

    def test_disabled_penalty_after_solved_penalty_is_refused(self):
        rows = fixture("changed")
        first = rows.index("problem penalty")
        second = rows.index("problem penalty", first + 1)
        flip = rows.index("problem flip")
        rows[first:flip] = rows[second:flip] + rows[first:second]
        with self.assertRaisesRegex(ValueError, "disabled penalty after solved penalty"):
            decode(wire(rows))

    def test_disabled_flip_after_solved_penalty_and_flip(self):
        rows = fixture("changed")
        rows[rows.index("problems 2 1")] = "problems 2 2"
        after_flip = rows.index("network_return 0", rows.index("problem flip")) + 1
        rows[after_flip:after_flip] = ["problem flip", "network disabled"]
        problems = decode(wire(rows))["cliques"][0]["problems"]
        self.assertEqual([(p["phase"], p["termination"]) for p in problems],
                         [("penalty", "disabled"), ("penalty", "enumerated"),
                          ("flip", "eliminated"), ("flip", "disabled")])

    def test_dictionary_and_inventory_contradictions(self):
        rows = fixture("changed")
        replacements = {
            "route 1 explicit 6462": ["route 1 cwd 6462", "route 0 explicit 6462"],
            "models 1": ["models 2"],
            "db_open 6462 7 17 20": ["db_open 6463 7 17 20", "db_open 6462 7 17 21"],
            f"db_index 20 {DICT} 2 2": [f"db_index 20 {DICT} 2 1", "fault db_read"],
            "db_parse 484554 3 3": ["db_parse 484554 3 2", "db_parse 484555 3 3"],
            "lookup cached 484554": ["lookup cached 494f4e", "lookup missing 484554"],
            "plan missing 494f4e 0": ["plan dictionary 494f4e 0", "plan missing 494f4e 1"],
            "gate 3 3 1 3": ["gate 3 3 0 3", "gate 2 3 1 3", "gate 3 2 1 3"],
            "eligible 3 3": ["eligible 3 2", "eligible 4 3"],
            "group 1 2 02,03": ["group 1 2 02,01", "group 1 2 04,03"],
            "begin 1 2 02,03": ["begin 1 2 03,02"],
            "choice 1 02 low 1 1 1 1": ["choice 1 03 low 1 1 1 1", "choice 1 02 low 1 1 0 1",
                                        "choice 1 02 low 1 1 1 0"],
            "local 1 completed 2": ["local 1 completed 0", "local 1 abandoned -1"],
            "fold 1 2 0": ["fold 1 2 1", "fold 1 0 0"],
            "optimizer_return 0 2": ["optimizer_return 2 2", "optimizer_return 0 0"],
        }
        for before, alternatives in replacements.items():
            i = rows.index(before)
            for after in alternatives:
                with self.subTest(after=after), self.assertRaises(ValueError):
                    decode(wire(rows[:i] + [after] + rows[i + 1:]))

    def test_search_cause_and_late_failure(self):
        rows = fixture("abandoned")
        for before, after in (
            ("network projected_time_limit", "network elapsed_timeout"),
            ("network_return 1", "network_return 0"), ("local 1 abandoned -1", "local 1 completed 0"),
            (f"output 1 3 {OUTPUT}", f"output 0 3 {OUTPUT}"),
            ("normal_return_site 1", "fatal_after_output 1"),
            ("main_after_output 1", "fatal_during_teardown 1"),
            ("main_after_output 1", "main_after_output 0"),
        ):
            with self.subTest(after=after), self.assertRaises(ValueError):
                decode(wire([after if row == before else row for row in rows]), 1)
        with self.assertRaises(ValueError):
            decode(wire(rows + ["fault after_main"]), 1)
        rows = fixture("changed")
        i = rows.index("problem flip") + 1
        rows[i:i + 2] = ["network projected_time_limit", "network_return 1"]
        with self.assertRaises(ValueError):
            decode(wire(rows))

    def test_fatal_partial_prefixes_and_skipped_optimizer(self):
        rows = fixture("default")
        for end in range(len(rows)):
            with self.subTest(end=end), self.assertRaises(ValueError):
                decode(wire(rows[:end]), 1)
        for site in ("db_open", "residue_scan", "orphan_conect", "db_read", "db_close",
                     "conect_scan", "conect_degree"):
            with self.subTest(fault=site), self.assertRaises(ValueError):
                decode(wire(rows[:8] + [f"fault {site}"] + rows[8:]), 1)
        with self.assertRaises(ValueError):
            decode(wire(common() + ["gate 3 3 1 0", "skip no_clique_search"] + process_end(0)))

    def test_foreign_tree_rejected_before_extraction(self):
        with patch.object(observer.subprocess, "run") as git:
            git.return_value.stdout = b"foreign tree listing"
            with self.assertRaisesRegex(ValueError, "source tree"):
                observer.prepare(observer.ROOT, None)
            git.assert_called_once()

    def test_corrupt_blob_refused_before_instrumentation(self):
        listing = b"100644 blob " + b"0" * 40 + b"\tCMakeLists.txt\0"
        with (
            patch.object(observer, "TREE_LIST_SHA256", observer.sha256(listing)),
            patch.object(observer.subprocess, "run", side_effect=[
                SimpleNamespace(stdout=listing), SimpleNamespace(stdout=b"corrupted blob"),
            ]),
        ):
            with self.assertRaisesRegex(ValueError, "source blob identity mismatch"):
                observer.prepare(observer.ROOT, None)


if __name__ == "__main__":
    unittest.main()
