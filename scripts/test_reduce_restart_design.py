"""Synthetic #876 trace replays. All inputs live in memory."""

from dataclasses import replace
from hashlib import sha256
import unittest

from reduce_restart_design import BuildTrace, CliqueExit, Finding, NativeWait, Pins, explain_quiet_build


def digest(raw):
    return sha256(raw).hexdigest()


class CompletionTests(unittest.TestCase):
    def setUp(self):
        self.pins = Pins(digest(b"attempt A"), digest(b"executable"), digest(b"reviewed build map"),
                         digest(b"dictionary"))
        self.first = CliqueExit(1, "completed", 2, False, (True, False, True))
        self.last = CliqueExit(2, "completed", 1, False, (False, True))
        self.zero = CliqueExit(1, "completed", 0, False, (False, False, False))
        stdout = (b"USER  MOD synthetic output\n"
                  b"ATOM      1  H   GLY A   1       1.000   2.000   3.000  1.00 10.00           H\n"
                  b"END\n")
        self.wait = NativeWait(self.pins.request_sha256, self.pins.executable_sha256,
                               0, False, stdout, b"")
        self.trace = BuildTrace(
            request_sha256=self.pins.request_sha256, build_map_sha256=self.pins.build_map_sha256,
            dictionary_site="parse_complete", consumed_dictionary_sha256=self.pins.dictionary_sha256,
            active_dictionary_sha256=self.pins.dictionary_sha256, clique_sizes=(3, 2),
            exits=(self.first, self.last), optimizer_status=0, emitted_stdout_sha256=digest(stdout),
            terminal_site="return_optimizer_status", main_return=0,
        )

    def test_counts_are_local_and_native_zero_is_only_a_diagnostic_finding(self):
        self.assertIs(explain_quiet_build(self.pins, self.trace, self.wait),
                      Finding.CONSISTENT_NATIVE_ZERO)
        for status in (1, 2, 3):
            with self.subTest(status=status), self.assertRaises(ValueError):
                explain_quiet_build(self.pins, replace(self.trace, optimizer_status=status,
                                                       main_return=status),
                                    replace(self.wait, returncode=status))

    def test_status_one_has_distinct_explanations_with_identical_output(self):
        for event, expected in (
            (self.zero, Finding.STOP_ZERO_CHANGE),
            (CliqueExit(1, "initialization_failed", -1, None, None), Finding.STOP_CLIQUE_FAILURE),
            (CliqueExit(1, "search_abandoned", -1, True, None), Finding.STOP_CLIQUE_FAILURE),
        ):
            trace = replace(self.trace, exits=(event, self.last), optimizer_status=1, main_return=1)
            with self.subTest(event=event):
                self.assertIs(explain_quiet_build(self.pins, trace, replace(self.wait, returncode=1)),
                              expected)
                with self.assertRaises(ValueError):
                    explain_quiet_build(self.pins, trace, self.wait)
                with self.assertRaises(ValueError):
                    explain_quiet_build(self.pins, replace(trace, main_return=0, optimizer_status=0),
                                        self.wait)

    def test_zero_change_does_not_hide_another_abandoned_clique(self):
        failed = CliqueExit(2, "search_abandoned", -1, True, None)
        trace = replace(self.trace, exits=(self.zero, failed), optimizer_status=1, main_return=1)
        self.assertIs(explain_quiet_build(self.pins, trace, replace(self.wait, returncode=1)),
                      Finding.STOP_CLIQUE_FAILURE)

    def test_zero_change_in_the_second_clique_stops_the_build(self):
        last = replace(self.last, returned=0, nondefault=(False, False))
        trace = replace(self.trace, exits=(self.first, last), optimizer_status=1, main_return=1)
        self.assertIs(explain_quiet_build(self.pins, trace, replace(self.wait, returncode=1)),
                      Finding.STOP_ZERO_CHANGE)

    def test_singleton_cannot_explain_a_zero_change_clique(self):
        pair = replace(self.zero, nondefault=(False, False))
        trace = replace(self.trace, clique_sizes=(2,), exits=(pair,), optimizer_status=1, main_return=1)
        wait = replace(self.wait, returncode=1)
        self.assertIs(explain_quiet_build(self.pins, trace, wait), Finding.STOP_ZERO_CHANGE)

        singleton = replace(pair, nondefault=(False,))
        with self.assertRaises(ValueError):
            explain_quiet_build(self.pins, replace(trace, clique_sizes=(1,), exits=(singleton,)), wait)

    def test_missing_duplicated_foreign_or_out_of_order_cliques(self):
        for sizes, events in (
            (None, ()), ((), ()), ((3, 2), (self.first,)), ((3,), (self.first, self.last)),
            ((3, 2), (self.first, self.first)), ((3, 2), (self.last, self.first)),
            ((3, 2), (self.first, replace(self.last, ordinal=3))),
            ((3, 2), (replace(self.first, ordinal=True), self.last)),
            ((3, True), (self.first, self.last)), ((3, 0), (self.first, self.last)),
        ):
            with self.subTest(sizes=sizes, events=events), self.assertRaises(ValueError):
                explain_quiet_build(self.pins, replace(self.trace, clique_sizes=sizes, exits=events),
                                    self.wait)

    def test_exit_site_return_and_final_assignments_must_agree(self):
        for event in (
            replace(self.first, site="unmapped"), replace(self.first, site="still_searching"),
            replace(self.first, returned=-1), replace(self.first, returned=1),
            replace(self.first, nondefault=None),
            replace(self.first, nondefault=(True, True)),
            replace(self.first, nondefault=(1, 0, 1)),
            replace(self.first, abandoned=None), replace(self.first, abandoned=True),
            replace(self.first, abandoned=0),
        ):
            with self.subTest(event=event), self.assertRaises(ValueError):
                explain_quiet_build(self.pins, replace(self.trace, exits=(event, self.last)), self.wait)

    def test_boolean_return_with_one_nondefault_choice_is_refused(self):
        event = replace(self.last, returned=True)
        with self.assertRaises(ValueError):
            explain_quiet_build(self.pins, replace(self.trace, exits=(self.first, event)), self.wait)

    def test_status_one_cannot_authenticate_a_contradictory_failure_site(self):
        for event in (
            CliqueExit(1, "initialization_failed", 0, None, None),
            CliqueExit(1, "initialization_failed", -1, True, None),
            CliqueExit(1, "search_abandoned", -1, False, None),
            CliqueExit(1, "search_abandoned", -1, True, (False, False, False)),
            replace(self.zero, abandoned=True),
        ):
            trace = replace(self.trace, exits=(event, self.last), optimizer_status=1, main_return=1)
            with self.subTest(event=event), self.assertRaises(ValueError):
                explain_quiet_build(self.pins, trace, replace(self.wait, returncode=1))

    def test_dictionary_identity_or_open_without_parse_is_insufficient(self):
        for patch in (
            {"dictionary_site": None}, {"dictionary_site": "opened"},
            {"dictionary_site": "parse_failed"}, {"consumed_dictionary_sha256": digest(b"fallback")},
            {"active_dictionary_sha256": None}, {"active_dictionary_sha256": digest(b"fallback")},
        ):
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                explain_quiet_build(self.pins, replace(self.trace, **patch), self.wait)

    def test_unbound_evidence_cannot_explain_an_exit(self):
        foreign = digest(b"other")
        for pins, trace, wait in (
            (replace(self.pins, request_sha256=""), replace(self.trace, request_sha256=""),
             replace(self.wait, request_sha256="")),
            (self.pins, replace(self.trace, request_sha256=foreign), self.wait),
            (self.pins, self.trace, replace(self.wait, request_sha256=foreign)),
            (self.pins, replace(self.trace, request_sha256=foreign),
             replace(self.wait, request_sha256=foreign)),
            (self.pins, self.trace, replace(self.wait, executable_sha256=foreign)),
            (self.pins, replace(self.trace, build_map_sha256=foreign), self.wait),
            (self.pins, replace(self.trace, emitted_stdout_sha256=foreign), self.wait),
        ):
            with self.subTest(trace=trace, wait=wait), self.assertRaises(ValueError):
                explain_quiet_build(pins, trace, wait)

    def test_output_survives_terminal_failure_but_never_overrides_it(self):
        for site in ("fatal_after_output", "unknown", None):
            for status in (0, 1, 2):
                with self.subTest(site=site, status=status), self.assertRaises(ValueError):
                    explain_quiet_build(self.pins, replace(self.trace, terminal_site=site,
                                                           main_return=status),
                                        replace(self.wait, returncode=status))
        for field in ("main_return", "optimizer_status"):
            for value in (None, False, 1):
                with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                    explain_quiet_build(self.pins, replace(self.trace, **{field: value}), self.wait)

    def test_quiet_output_alone_and_unresolved_native_wait_are_refused(self):
        for patch in (
            {"returncode": 1}, {"returncode": None}, {"returncode": False}, {"returncode": -9},
            {"timed_out": True}, {"timed_out": None}, {"stderr": None},
            {"stderr": b"ERROR CTab(dict): could not open\n"}, {"stderr": b"unmapped diagnostic"},
        ):
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                explain_quiet_build(self.pins, self.trace, replace(self.wait, **patch))

    def test_fatal_terminal_site_with_coherent_status_one_is_refused(self):
        trace = replace(self.trace, exits=(self.zero, self.last), optimizer_status=1, main_return=1)
        wait = replace(self.wait, returncode=1)
        self.assertIs(explain_quiet_build(self.pins, trace, wait), Finding.STOP_ZERO_CHANGE)
        with self.assertRaises(ValueError):
            explain_quiet_build(self.pins, replace(trace, terminal_site="fatal_after_output"), wait)

    def test_matching_main_and_wait_must_agree_with_optimizer(self):
        trace = replace(self.trace, main_return=1)
        with self.assertRaises(ValueError):
            explain_quiet_build(self.pins, trace, replace(self.wait, returncode=1))

    def test_empty_stdout_with_matching_digest_is_refused(self):
        wait = replace(self.wait, stdout=b"")
        trace = replace(self.trace, emitted_stdout_sha256=digest(wait.stdout))
        with self.assertRaises(ValueError):
            explain_quiet_build(self.pins, trace, wait)


if __name__ == "__main__":
    unittest.main()
