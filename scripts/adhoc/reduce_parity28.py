#!/usr/bin/env python3
"""Plan, statically check or execute the preregistered M5 single-EOH control."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import stat
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import reduce_native_capture as native
import reduce_native_observer as observer
import toolchain
from onesar_probe_observer import _plain_path

DATA = ROOT / "ref/research/data/reduce_parity28"
NOTE = ROOT / "ref/research/reduce_parity28_preregistration_2026-12-27.md"
DEST = ROOT.parent / "observer-evidence/parity28"
BUILD = ROOT / ".temp/reduce-native-2156-smoke"
CLT = Path("/Library/Developer/CommandLineTools")
IMAGE = "build/reduce_src/reduce"
PDB = native.FilePin(DATA / "canary.pdb", "2e410dccfe4555f7be5a2d0b4e740c974569a74a01e93a5ad47d1cd331b43280")
MANIFEST = native.FilePin(DATA / "m5.sha256", "d87a24777f5ae403dab1f0633c0671c4e6f45cf80b322bc4891576fac1062fbb")


def require(ok, message):
    if not ok:
        raise ValueError(message)


class CanaryRequest(native.Request):
    def record(self):
        # The stock transport normally uses a per-capture copy as the operand.
        # Both sides here open the same retained file. Capture still verifies
        # its own input.bin copy, the common input pin and its native streams.
        record = super().record()
        call, = record["calls"]
        require(call["argv"] == [str(self.reduce.path), "-quiet", "-build", "-DB",
                                str(self.dictionary.path), str(self.destination / "input.bin")],
                "unexpected standalone build argv")
        call["argv"][-1] = str(self.input.path)
        call["input_binding"] = "shared pinned canary.pdb operand, empty stdin"
        return record


def pins():
    rows = MANIFEST.read().decode("ascii").splitlines()
    return {name: digest for digest, name in map(str.split, rows)}


def requests():
    hashes = pins()
    dictionary = native.FilePin(toolchain.REDUCE_HET_DICT, hashes["stock/reduce_wwPDB_het_dict.txt"])
    stock = native.FilePin(toolchain.REDUCE, hashes["stock/" + IMAGE])
    observed = native.FilePin(BUILD / IMAGE, hashes["observer/" + IMAGE])
    common = dict(dictionary=dictionary, input=native.FilePin(DEST / "canary.pdb", PDB.sha256),
                  timeout=30, terminate_grace=1)
    return (CanaryRequest(DEST / "stock", "standalone", reduce=stock, **common),
            CanaryRequest(DEST / "observer", "observer", reduce=observed, **common))


def plan(pair):
    scripts = ("reduce_native_capture.py", "entry_sandbox.py", "onesar_probe_observer.py",
               "onesar_t05_phenix_capture.py", "toolchain.py", "reduce_native_observer.py",
               "adhoc/reduce_native_observer.hpp")
    files = [Path(__file__).resolve(), NOTE, *(ROOT / "scripts" / name for name in scripts)]
    return {"protocol": "reduce-parity28/1", "destination": str(DEST), "canary": PDB.record(),
            "m5_artifacts": pins(), "manifest": MANIFEST.record(),
            "protocol_files_sha256": {str(p.relative_to(ROOT)): observer.sha256(p.read_bytes()) for p in files},
            "requests": [r.record() for r in pair], "request_sha256": [r.sha256() for r in pair]}


def fresh_destination():
    parent = _plain_path(DEST).parent.stat()
    require(stat.S_ISDIR(parent.st_mode) and parent.st_uid == os.getuid() and not parent.st_mode & 0o022,
            "expected an owned evidence parent without group or other write access")
    require(not DEST.exists(), "the registered destination already exists")


def preflight(pair):
    stock, observed = pair
    source = stock.dictionary.path.parent
    require((os.uname().sysname, os.uname().machine) == ("Darwin", "arm64"), "requires macOS arm64")
    require(stock.reduce.path == source / IMAGE and observed.reduce.path == BUILD / IMAGE
            and stock.dictionary.path == source / "reduce_wwPDB_het_dict.txt", "unregistered tool layout")
    PDB.read()
    roots = {"stock": source, "observer": BUILD, "clt": CLT}
    hashes = pins()
    for name, digest in hashes.items():
        key, relative = name.split("/", 1)
        path = roots[key] / relative
        # The selected system SDK and CMake legitimately use symlinks.
        native.FilePin(path.resolve(strict=True) if key == "clt" else path, digest).read()
    receipt = native.FilePin(BUILD / "build.json", hashes["observer/build.json"]).read()
    build = json.loads(receipt)
    reproduced = observer.prepare(source, None)  # local Git blobs and in-memory patch only
    require(all(build[k] == v for k, v in reproduced.items()), "observer source or map mismatch")
    require(build["executable"] == IMAGE and build["executable_sha256"] == observed.reduce.sha256,
            "observer receipt names a different image")
    for name, oid in build["upstream_blobs"].items():
        raw = native._read(source / name)
        require(hashlib.sha1(b"blob %d\0" % len(raw) + raw).hexdigest() == oid,
                f"stock source differs from reviewed Git blob at {name}")
    for name, digest in build["source_sha256"].items():
        native.FilePin(BUILD / "source" / name, digest).read()
    for name, digest in build["tools"].items():
        native.FilePin(Path(name).resolve(strict=True), digest).read()
    stock.reduce.read(executable=True)
    binary = observed.reduce.read(executable=True)
    require(all(build[k].encode("ascii") in binary for k in ("revision", "observer_map_sha256")),
            "observer image lacks reviewed source identity")
    return receipt


def check_canary(witness):
    # decode_trace already checks ordered events, member choices, return folds,
    # flushed bytes, terminal closure and the independently collected wait.
    db = witness["dictionary"]
    eoh = b"EOH".hex()
    require(db["indexed_residues"] == 39488 and db["parsed_conect_lines"] == {eoh: 9} and
            db["lookups"] == [{"site": "parsed", "residue_hex": eoh}] and
            db["plans"] == [{"source": "dictionary", "residue_hex": eoh, "plans": 6}],
            "unexpected EOH dictionary counts")
    # insertRot packs the two-column chain, residue number, insertion code,
    # residue name, rotating atom and alternate location into this descriptor.
    oxygen = b" A   1 EOH O   ".hex()
    require(witness["finding"] == "native_zero" and witness["candidate_movers"] == witness["eligible_movers"] == 1
            and witness["singletons"]["members_hex"] == [oxygen] and witness["cliques"] == [],
            "unexpected singleton inventory")


def compare():
    # Include both actual waits and raw-stream comparisons even if the second
    # capture refused its trace or native status. Missing sides are unknown.
    dirs = [DEST / label / "01-build" for label in ("stock", "observer")]
    statuses = []
    tails = []
    for directory in dirs:
        receipt = directory / "result.json"
        call = json.loads(native._read(receipt)) if receipt.exists() else {}
        statuses.append(call.get("wait", {}).get("returncode"))
        tails.append(call["effective_argv"][1:] if "effective_argv" in call else None)
    out = {"native_status_stock_observer": statuses, "argv_tail_equal": tails[0] == tails[1] if all(tails) else None}
    for stream in ("stdout", "stderr"):
        paths = [directory / (stream + ".bin") for directory in dirs]
        out[stream + "_equal"] = (native._read(paths[0]) == native._read(paths[1])
                                   if all(path.exists() for path in paths) else None)
    return out


def inventory(root, *, seal=False):
    hashes, directories, errors = {}, set(), []
    for base, dirs, files in os.walk(root, topdown=False, onerror=lambda exc: errors.append(str(exc))):
        for name in dirs + files:
            path = Path(base) / name
            relative = str(path.relative_to(root))
            try:
                info = path.lstat()
                if stat.S_ISDIR(info.st_mode):
                    directories.add(relative)
                    mode = 0o500
                else:
                    require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1, f"unexpected evidence file {path}")
                    hashes[relative] = observer.sha256(native._read(path))
                    mode = 0o400
                if seal:
                    path.chmod(mode)
            except (ValueError, OSError) as exc:
                errors.append(f"{relative}: {exc}")
    return hashes, directories, errors


def execute(pair, registration, anchor):
    encoded = native._json(registration)
    require(observer.sha256(encoded) == anchor, "parent plan pin mismatch")
    require([r.sha256() for r in pair] == registration["request_sha256"], "request pair differs from plan")
    fresh_destination()
    DEST.mkdir(mode=0o700)
    expected, expected_dirs = {}, set()
    host = os.uname()
    result = {"plan_sha256": anchor, "started_utc": datetime.now(timezone.utc).isoformat(),
              "system": host.sysname, "kernel": host.release, "machine": host.machine,
              "qualified": False, "refusals": []}

    def retain(name, raw):
        native._write(DEST / name, raw)
        expected[name] = observer.sha256(raw)

    try:
        retain("plan.json", encoded)
        driver = Path(__file__).resolve()
        driver_digest = registration["protocol_files_sha256"][str(driver.relative_to(ROOT))]
        retain("driver.py.source", native.FilePin(driver, driver_digest).read())
        retain("canary.pdb", PDB.read())
        retain("build.json", preflight(pair))
        for request, pin in zip(pair, registration["request_sha256"], strict=True):
            diagnosis = None
            with native.capture(request, expected_request_sha256=pin) as session:
                if request.route == "standalone":
                    session.standalone_build()
                else:
                    diagnosis = session.observe()
            directory = request.destination
            summary = session._completion_pin.read()
            files = json.loads(summary)["expected_artifacts_sha256"]
            files["result.json"] = observer.sha256(summary)
            found, dirs, errors = inventory(directory)
            require(not errors and found == files and dirs == {"01-build", "01-build/work"},
                    "capture inventory differs from its recorded pins")
            expected.update({f"{directory.name}/{name}": digest for name, digest in files.items()})
            expected_dirs.add(directory.name)
            expected_dirs.update(f"{directory.name}/{d}" for d in dirs)
            if request.route == "observer":
                check_canary(diagnosis)
    except (Exception, KeyboardInterrupt) as exc:
        result["refusals"].append(f"{type(exc).__name__}: {exc}")
    try:
        result["comparison"] = compare()
        if not result["refusals"]:
            require(result["comparison"] == {"native_status_stock_observer": [0, 0], "argv_tail_equal": True,
                                             "stdout_equal": True, "stderr_equal": True},
                    "stock and observer differ")
    except Exception as exc:
        result["refusals"].append(str(exc))
    found, dirs, errors = inventory(DEST, seal=True)
    result.update(artifacts_sha256=found, directories=sorted(dirs), inspection_errors=errors)
    if errors or any(found.get(name) != digest for name, digest in expected.items()):
        result["refusals"].append("final evidence inventory differs from pins")
    if not result["refusals"] and (found != expected or dirs != expected_dirs):
        result["refusals"].append("unexpected final evidence inventory")
    result["qualified"] = not result["refusals"]
    raw = native._json(result)
    native._write(DEST / "result.json", raw)
    (DEST / "result.json").chmod(0o400)
    DEST.chmod(0o500)
    return result, observer.sha256(raw)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--plan", action="store_true", help="show the frozen requests without accessing M5 tools")
    mode.add_argument("--preflight", action="store_true", help="check local artifacts without launching Reduce")
    mode.add_argument("--execute", metavar="PLAN_SHA256", help="claim the fresh destination and run the pair once")
    args = parser.parse_args()
    pair = requests()
    registration = plan(pair)
    anchor = observer.sha256(native._json(registration))
    if args.execute is not None:
        result, digest = execute(pair, registration, args.execute)
        print(json.dumps({"qualified": result["qualified"], "refusals": result["refusals"],
                          "receipt": str(DEST / "result.json"), "result_sha256": digest}))
        return int(not result["qualified"])
    if args.preflight:
        fresh_destination()
        preflight(pair)
        print(json.dumps({"static_preflight": "passed", "plan_sha256": anchor}))
    else:
        print(json.dumps({"plan_sha256": anchor, "plan": registration}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
