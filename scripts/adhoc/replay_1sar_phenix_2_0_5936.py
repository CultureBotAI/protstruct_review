"""Replay the trim status and Probe stdin of the archived 1SAR attempt04."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from onesar_t05_diagnostic import _read_artifact
from onesar_t05_phenix_capture import EXPECTED_ROLES, interpret_trim_completion

ATTEMPT = ROOT / "data/coscientists/openscientist/retained_1sar_t05_population_2026_12_06_attempt04"
POLICY = "1sar-attempt04-phenix-2.0-5936-trim-payload/v1"
# The reviewed manifest pins the original, vendor capture, call receipts and
# separate streams of both the stock and shared-H observer calls.
MANIFEST = {
    "path": "manifest.json", "bytes": 33709,
    "sha256": "ef54a865cc9671ca21c64189111a9b4e05ed2a4e6814c2210e40ea37c8251979",
}


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _probe_payload(build_stdout):
    _require(b"\r" not in build_stdout and build_stdout.endswith(b"\n")
             and not build_stdout.endswith(b"\n\n"), "expected one final LF in build stdout")
    return build_stdout[:-1]


def replay_attempt04_v1(root=ATTEMPT):
    """Read one pinned archive. All paths opened below are archive-relative."""
    manifest = json.loads(_read_artifact(root, MANIFEST))
    artifacts = manifest["artifacts"]

    def read(name):
        return _read_artifact(root, artifacts[name])

    def record(name):
        return json.loads(read(name))

    def call_streams(directory, aggregate, status_key, expected_status):
        call = record(directory + "/result.json")
        _require(call == aggregate and call["complete"] is True, f"{directory} result mismatch")
        _require(type(call[status_key]) is int and call[status_key] == expected_status,
                 f"{directory} unexpected native status")
        # The manifest also binds the separate pre-launch request.
        read(directory + "/request.json")
        streams = {}
        for name in ("stdin", "stdout", "stderr"):
            path = f"{directory}/{name}"
            streams[name] = read(path)
            _require(call[name]["sha256"] == artifacts[path]["sha256"], f"{path} receipt mismatch")
        return streams

    stock = "phenix-stock"
    capture = record(stock + "/capture.json")
    request = record(stock + "/request.json")
    _require(request == record("phenix-stock-request.json") and capture["complete"] is True
             and request["input_sha256"] == capture["input"]["sha256"]
             and capture["sources_before"] == capture["sources_after"], "stock preparation mismatch")
    _require(record("versions/versions.json")["phenix"]["parsed_build"] == "2.0-5936",
             "unexpected PHENIX version")
    calls = capture["calls"]
    _require(tuple(call["role"] for call in calls) == EXPECTED_ROLES, "unexpected stock call order")
    streams = {}
    for index, call in enumerate(calls, 1):
        role = call["role"]
        _require(type(call["caller_return_code"]) is int and call["caller_return_code"] == 0,
                 f"{role} caller completion failed")
        streams[role] = call_streams(f"{stock}/{index:02d}-{role}", call,
                                     "return_code", 255 if role == "trim" else 0)

    trim = calls[0]
    identities = capture["native_identities"]
    _require(all(call["executable"] == identities["reduce"] and call["dictionary"] == identities["dictionary"]
                 for call in calls[:2]), "Reduce image or dictionary differs between preparation receipts")
    interpretation = interpret_trim_completion(
        role=trim["role"], argv=trim["argv"], native_return_code=trim["return_code"],
        **streams["trim"], original_pdb=read("original.pdb"), executable=trim["executable"],
        dictionary=trim["dictionary"], sources=capture["sources_before"],
    )
    _require(interpretation == trim["completion_interpretation"], "trim interpretation mismatch")
    _require(streams["build"]["stdin"] == streams["trim"]["stdout"], "trim-to-build bytes differ")
    raw = streams["build"]["stdout"]
    payload = _probe_payload(raw)
    prepared = capture["prepared_pdb"]
    prepared_path = request["output_root"] + "/prepared.pdb"
    digest = hashlib.sha256(payload).hexdigest()
    _require(read(stock + "/prepared.pdb") == payload and prepared == {
        "path": prepared_path, "resolved_path": prepared_path, "size_bytes": len(payload), "sha256": digest,
    }, "prepared PDB or its receipt differs from serialized build")

    # These calls reused the completed stock preparation without a second build.
    shared_request = record("phenix-observer-request.json")
    _require(shared_request["capture_root"] == request["output_root"], "shared-H predecessor differs")
    shared = record("phenix-observer/worker-result.json")
    predecessor_input = {"path": prepared_path, "resolved_path": prepared_path,
                         "bytes": len(payload), "sha256": digest}
    for call in calls[2:]:
        role = call["role"]
        _require(streams[role]["stdin"] == payload, f"{role} stock Probe stdin differs")
        pair = shared[role]
        observer = pair["observer"]
        _require(pair["stock"] == call and observer["input"] == predecessor_input
                 and observer["stdin_sha256"] == digest
                 and observer["executable"] == shared_request["observer"]
                 and observer["argv"] == [shared_request["observer"]["path"], *call["argv"][1:]],
                 f"{role} shared-H predecessor or call differs")
        observed = call_streams(f"phenix-observer/observer-{role}", observer, "returncode", 0)
        _require(observed["stdin"] == payload, f"{role} shared-H Probe stdin differs")

    return {
        "policy": POLICY, "manifest_sha256": MANIFEST["sha256"],
        "trim_completion": interpretation,
        "build_stdout": {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()},
        "probe_stdin": {"bytes": len(payload), "sha256": digest},
        "stock_and_shared_h_roles_checked": [call["role"] for call in calls[2:]],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--policy", choices=[POLICY], required=True)
    parser.parse_args()
    print(json.dumps(replay_attempt04_v1(), indent=2))
