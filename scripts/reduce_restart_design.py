"""Pure diagnostic model for a quiet, single-model Reduce build with multi-mover cliques.

Singleton processing is outside this model. Inputs are normalized synthetic
witnesses. A native decoder, a verified build map and an owned launcher would
be needed to produce them for a real process.
No finding admits an H build.
"""

from dataclasses import dataclass
from enum import Enum
from hashlib import sha256
import re


@dataclass(frozen=True)
class Pins:
    request_sha256: str  # Unique attempt, exact input, effective argv and settings
    executable_sha256: str
    build_map_sha256: str  # Reviewed executable-to-source and event-site mapping
    dictionary_sha256: str


@dataclass(frozen=True)
class CliqueExit:
    ordinal: int
    site: str
    returned: int
    abandoned: bool | None  # Unavailable when initialization failed before search
    nondefault: tuple[bool, ...] | None  # Final choice per enumerated mover


@dataclass(frozen=True)
class BuildTrace:
    request_sha256: str
    build_map_sha256: str
    dictionary_site: str
    consumed_dictionary_sha256: str
    active_dictionary_sha256: str  # Source bytes for the table selected by the reader
    clique_sizes: tuple[int, ...]  # Ordered enumeration before optimization
    exits: tuple[CliqueExit, ...]
    optimizer_status: int
    emitted_stdout_sha256: str
    terminal_site: str
    main_return: int


@dataclass(frozen=True)
class NativeWait:
    request_sha256: str
    executable_sha256: str
    returncode: int | None
    timed_out: bool
    stdout: bytes
    stderr: bytes


class Finding(Enum):
    CONSISTENT_NATIVE_ZERO = "positive clique counts and native status zero"
    STOP_ZERO_CHANGE = "completed zero-change clique and native status one"
    STOP_CLIQUE_FAILURE = "failed initialization or abandoned search and native status one"


def explain_quiet_build(pins: Pins, trace: BuildTrace, wait: NativeWait) -> Finding:
    """Explain the modeled exit path. Raise ValueError for incomplete or conflicting evidence."""
    for digest in (pins.request_sha256, pins.executable_sha256, pins.build_map_sha256,
                   pins.dictionary_sha256):
        if type(digest) is not str or not re.fullmatch(r"[0-9a-f]{64}", digest):
            raise ValueError("missing or invalid reference digest")
    if not (pins.request_sha256 == trace.request_sha256 == wait.request_sha256
            and pins.executable_sha256 == wait.executable_sha256
            and pins.build_map_sha256 == trace.build_map_sha256):
        raise ValueError("request, executable or reviewed build map mismatch")
    if (trace.dictionary_site != "parse_complete"
            or trace.consumed_dictionary_sha256 != pins.dictionary_sha256
            or trace.active_dictionary_sha256 != pins.dictionary_sha256):
        raise ValueError("missing load of the pinned dictionary")
    if wait.timed_out is not False or type(wait.returncode) is not int:
        raise ValueError("native wait incomplete or timed out")
    if (type(wait.stdout) is not bytes or not wait.stdout
            or sha256(wait.stdout).hexdigest() != trace.emitted_stdout_sha256
            or type(wait.stderr) is not bytes or wait.stderr != b""):
        raise ValueError("output binding failed or quiet diagnostics need review")
    if trace.terminal_site != "return_optimizer_status":
        raise ValueError("missing normal main return after output")

    if (type(trace.clique_sizes) is not tuple or not trace.clique_sizes
            or type(trace.exits) is not tuple or len(trace.exits) != len(trace.clique_sizes)):
        raise ValueError("incomplete or unsupported clique enumeration")
    failed = False
    zero_change = False
    for ordinal, (size, exit_event) in enumerate(zip(trace.clique_sizes, trace.exits), 1):
        if (type(size) is not int or size < 2 or type(exit_event) is not CliqueExit
                or type(exit_event.ordinal) is not int or exit_event.ordinal != ordinal
                or type(exit_event.returned) is not int):
            raise ValueError("invalid enumerated clique or exit")
        if exit_event.site == "completed":
            choices = exit_event.nondefault
            if (exit_event.abandoned is not False or type(choices) is not tuple or len(choices) != size
                    or any(type(choice) is not bool for choice in choices)
                    or sum(choices) != exit_event.returned):
                raise ValueError("completed clique disagrees with search or final orientations")
            zero_change = zero_change or exit_event.returned == 0
        elif exit_event.site in ("initialization_failed", "search_abandoned"):
            expected_abandonment = True if exit_event.site == "search_abandoned" else None
            if (exit_event.abandoned is not expected_abandonment or exit_event.returned != -1
                    or exit_event.nondefault is not None):
                raise ValueError("failed clique has contradictory completion evidence")
            failed = True
        else:
            raise ValueError("unmapped clique exit")

    expected_status = int(failed or zero_change)
    if (type(trace.optimizer_status) is not int or type(trace.main_return) is not int
            or trace.optimizer_status != expected_status or trace.main_return != trace.optimizer_status
            or wait.returncode != trace.main_return):
        raise ValueError("optimizer, terminal return and native wait disagree")
    if failed:
        return Finding.STOP_CLIQUE_FAILURE
    if zero_change:
        return Finding.STOP_ZERO_CHANGE
    return Finding.CONSISTENT_NATIVE_ZERO
