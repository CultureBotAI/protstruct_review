#!/usr/bin/env python3
"""M5 two-EOH control for #876, 2026-12-28. Default to the result-free plan.

The registered fixture, parent commands, evidence layout and decision rule
are in ref/research/reduce_pair28_plan_2026-12-28.md.
"""
from __future__ import annotations

import argparse
from dataclasses import replace
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import stat
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from adhoc import reduce_parity28 as parity
from adhoc.reduce_parity28 import native, require

DEST = ROOT.parent / "observer-evidence/pair28"
NOTE = ROOT / "ref/research/reduce_pair28_plan_2026-12-28.md"
DRIVER = Path(__file__).resolve()
PDB = native.FilePin(ROOT / "ref/research/data/reduce_pair28/canary.pdb",
                     "c8c6d9db2894fec523b9995b5a8ff52b92d0b4fae37b45576dd433e9dc30b641")
STATUS_ONE = "Refusal: native build returned 1"


def requests():
    operand = native.FilePin(DEST / "canary.pdb", PDB.sha256)
    return tuple(replace(r, destination=DEST / r.destination.name, input=operand) for r in parity.requests())


def plan(pair):
    registration = parity.plan(pair)
    registration.update(protocol="reduce-pair28/1", destination=str(DEST), canary=PDB.record())
    for path in (NOTE, DRIVER):
        registration["protocol_files_sha256"][str(path.relative_to(ROOT))] = native._sha(path.read_bytes())
    return registration


def fresh_destination():
    parent = parity._plain_path(DEST).parent.stat()
    require(stat.S_ISDIR(parent.st_mode) and parent.st_uid == os.getuid() and not parent.st_mode & 0o022,
            "expected an owned evidence parent without group or other write access")
    require(not DEST.exists(), "the registered destination already exists")


def preflight(pair, registration):
    PDB.read()
    return parity.preflight(pair, registration["request_sha256"])


def clique_state(witness):
    # observe() already bound the full decoder to the PID, nonce, descriptors and wait.
    db = witness["dictionary"]
    eoh = b"EOH".hex()
    require(db["indexed_residues"] == 39488 and db["parsed_conect_lines"] == {eoh: 9} and
            db["lookups"] == [dict(site=k, residue_hex=eoh) for k in ("parsed", "cached")] and
            db["plans"] == [dict(source="dictionary", residue_hex=eoh, plans=6)] * 2,
            "unexpected EOH dictionary evidence")
    require(witness["candidate_movers"] == witness["eligible_movers"] == 2 and
            witness["singletons"]["members_hex"] == [] and len(witness["cliques"]) == 1,
            "expected one two-mover clique and zero singletons")
    clique, = witness["cliques"]
    require(set(clique["members_hex"]) == {b" A   1 EOH O   ".hex(), b" A   2 EOH O   ".hex()} and
            all(problem["phase"] == "penalty" for problem in clique["problems"]),
            "unexpected EOH clique members or search phase")
    if clique["site"] == "completed":
        return "completed_zero_change" if clique["returned"] == 0 else "completed_changed"
    return clique["site"]  # The decoder distinguishes init_failed and abandoned.


def run_capture(request, pin, sessions):
    role = request.route
    try:
        with native.capture(request, expected_request_sha256=pin) as session:
            sessions[role] = session
            if role == "standalone":
                session.standalone_build()
            else:
                session.observe()
        summary_pin = session._completion_pin
    except native.Refusal as exc:
        if f"{type(exc).__name__}: {exc}" != STATUS_ONE:
            raise
        # A refused capture has no completion pin. Derive its exact refusal
        # receipt from the independent in-memory artifact pins, then reread it.
        require(session._failure == STATUS_ONE and session._completion_pin is None, "expected a refused build")
        session._verify()
        pins = {str(p): digest for p, digest in session._files.items()}
        refused = dict(complete=False, scope="transport only", request_sha256=pin, refusal=STATUS_ONE,
                       expected_artifacts_sha256=pins, artifacts_sha256=pins, missing_artifacts=[],
                       artifact_inspection_errors={})
        summary_pin = native.FilePin(session.root / "result.json", native._sha(native._json(refused)))
        observation = parity.build_observation(session)
        require(observation.get("status") == 1 and {"stdout", "stderr"} <= observation.keys() and
                any(line.startswith((b"ATOM  ", b"HETATM")) for line in observation["stdout"].splitlines()) and
                not native._ERROR_TEXT.search(observation["stderr"].decode("ascii")), "unclean status-1 output")

    files = json.loads(summary_pin.read())["expected_artifacts_sha256"]
    call_name = "01-build/result.json"
    call = json.loads(native.FilePin(session.root / call_name, files[call_name]).read())
    if call["wait"]["returncode"] == 1:
        require(call["complete"] is False and call["refusal"] == STATUS_ONE, "expected status-1 call refusal")
    files["result.json"] = summary_pin.sha256
    return files, clique_state(call["diagnosis"]) if role == "observer" else None


def execute(anchor):
    pair = requests()
    registration = plan(pair)
    encoded = native._json(registration)
    require(native._sha(encoded) == anchor, "parent plan pin mismatch")
    fresh_destination()
    DEST.mkdir(mode=0o700)
    expected, directories, sessions = {}, set(), {}
    host = os.uname()
    result = dict(plan_sha256=anchor, started_utc=datetime.now(timezone.utc).isoformat(),
                  system=host.sysname, kernel=host.release, machine=host.machine, refusals=[])
    state = None

    def retain(name, raw):
        native._write(DEST / name, raw)
        expected[name] = native._sha(raw)

    try:
        retain("plan.json", encoded)
        driver_pin = registration["protocol_files_sha256"][str(DRIVER.relative_to(ROOT))]
        retain("driver.py.source", native.FilePin(DRIVER, driver_pin).read())
        retain("canary.pdb", PDB.read())
        retain("build.json", preflight(pair, registration))
        for request, pin in zip(pair, registration["request_sha256"], strict=True):
            files, state = run_capture(request, pin, sessions)
            role = request.destination.name
            expected.update({f"{role}/{name}": digest for name, digest in files.items()})
            directories.update((role, f"{role}/01-build", f"{role}/01-build/work"))
            if request.route == "standalone":
                require(parity.inventory(DEST) == (expected, directories, []), "stock evidence differs from pins")
    except (Exception, KeyboardInterrupt) as exc:
        result["refusals"].append(f"{type(exc).__name__}: {exc}")

    try:
        comparison = result["comparison"] = parity.compare(sessions)
        statuses = comparison["native_status_stock_observer"]
        if not result["refusals"]:
            require(statuses in ([0, 0], [1, 1]) and
                    all(comparison[k] is True for k in ("argv_tail_equal", "stdout_equal", "stderr_equal")),
                    "native status, argv or descriptor bytes differ")
    except Exception as exc:
        result["refusals"].append(str(exc))
    result["build_refusals"] = {s.root.name: s._failure for s in sessions.values() if s._failure}
    found, dirs, errors = parity.inventory(DEST, seal=True)
    result.update(artifacts_sha256=found, directories=sorted(dirs), inspection_errors=errors)
    # An interrupted role can leave partial evidence outside its verified pins.
    if errors or any(found.get(name) != digest for name, digest in expected.items()) or (
            not result["refusals"] and (found != expected or dirs != directories)):
        result["refusals"].append("final evidence inventory differs from pins")
    outcome = "refused"
    if not result["refusals"]:
        outcome = "qualified" if statuses == [0, 0] else "diagnostic_only"
    result.update(outcome=outcome, qualified=outcome == "qualified",
                  observer_state=state if outcome != "refused" else None)
    raw = native._json(result)
    native._write(DEST / "result.json", raw)
    (DEST / "result.json").chmod(0o400)
    DEST.chmod(0o500)
    return result, native._sha(raw)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--plan", action="store_true")
    mode.add_argument("--preflight", action="store_true")
    mode.add_argument("--execute", metavar="PLAN_SHA256")
    args = parser.parse_args()
    if args.execute is not None:
        result, digest = execute(args.execute)
        print(json.dumps(dict(outcome=result["outcome"], refusals=result["refusals"],
                              receipt=str(DEST / "result.json"), result_sha256=digest)))
        return int(not result["qualified"])
    pair = requests()
    registration = plan(pair)
    anchor = native._sha(native._json(registration))
    if args.preflight:
        fresh_destination()
        preflight(pair, registration)
        print(json.dumps(dict(static_preflight="passed", plan_sha256=anchor)))
    else:
        print(json.dumps(dict(plan_sha256=anchor, plan=registration), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
