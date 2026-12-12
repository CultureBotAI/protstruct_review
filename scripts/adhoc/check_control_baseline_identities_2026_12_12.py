#!/usr/bin/env python3
"""Check twelve recovered control baseline identities without scientific parsing.

Default mode checks the committed observation record against pinned historical
sources. --cache-dir additionally reopens the supplied files. --emit-record
requires all twelve supplied files and prints a new record to stdout. No input
file is modified, fetched, parsed as a structure/MTZ, or passed to native tools.
"""

from __future__ import annotations

import argparse
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import stat
import sys


REPO_ROOT = Path(__file__).resolve().parents[2]
RECORD = Path("ref/research/data/control_baseline_identities_2026-12-12.json")
CASES = ("7R2H", "6Q01", "2VXN")
ROLES = {"model": ".pdb", "mtz": ".mtz", "cif": ".cif", "validation_xml": "_validation.xml"}
SOURCES = {
    "round2": {"path": "ref/research/data/negative_control_round2_enrolled.json", "sha256": "02fc974da9d1f8a2d8fb3c496c13196c200b31d182f1b7323cb25dcc59cbe7da"},
    "round4": {"path": "ref/research/data/negative_control_round4_recover.json", "sha256": "dee4b3994c81ec2e5aecfe86569c36b720f8fd0a9c04581dc96585edb275afdf"},
    "round6": {"path": "ref/research/data/negative_control_round6_hygiene.json", "sha256": "603ac6d7891c8013942a1bbf368a6960a85bc94edfddcfee5e373584e1d4264f"},
    "round8": {"path": "ref/research/data/negative_control_round8_closeout.json", "sha256": "dbb2e8b9455d91cf441af3ad99f7310cd952cef6fcf6c3e80507fb1f95578fc4"},
    "round9": {"path": "ref/research/data/negative_control_round9_anis.json", "sha256": "d323cdf1ccbb02d5a131b7f1a0912a31fd607e78c63618adb5c9bafb39ebbb46"},
    "migration_method": {"path": "scripts/bench_round6.py", "sha256": "8a1184e11ae426d0bda938417210471592db20c0fbf3277ef897c609974f3b09"},
    "patch_method": {"path": "scripts/bench_round8.py", "sha256": "cd2dbc74c8d56c754f8cd3927883f6b6712239a4dcbb2bf32c0e7fa0a0b875b0"},
}
# Sizes are the retained supplied-cache observations, not facts inferred from
# historical hashes. Default verification preserves this record; it does not
# claim to re-observe external files that are absent from a clean checkout.
OBSERVED_SIZES = {
    "7r2h.pdb": 363204, "7r2h.mtz": 4479732, "7r2h.cif": 495732,
    "7r2h_validation.xml": 126537,
    "6q01.pdb": 699516, "6q01.mtz": 9032928, "6q01.cif": 822626,
    "6q01_validation.xml": 263578,
    "2vxn.pdb": 449469, "2vxn.mtz": 5362488, "2vxn.cif": 531188,
    "2vxn_validation.xml": 183479,
}
LIMITS = {
    "new_scientific_measurements": False,
    "reflection_membership_independently_verified": False,
    "historical_endpoints_verified": False,
    "round4_mtz_bridge_established": False,
    "scientific_admission": False,
    "native_execution_performed": False,
    "study_qualification_complete": False,
    "reason": "whole-file hash/size identity and retained metadata joins; no coordinate/MTZ parsing, matched estimator audit or independent scientific validation",
}
HISTORICAL_SEARCH = {
    "matrix_commit": "70b30e21f7904510ea9e3721671ce0ad69bc8a3f",
    "matrix_blob": "55ae0817aa46562c4ca23b55f12e9cb68ccdbbf3",
    "matrix_sha256": "1e8bb44f3e6315abbc8a5667cfb3771018c43ddd72f4270e9b615a91da8f64f6",
    "matrix_path": "ref/research/data/retained_case_evaluator_qualification_2026-12-12.json",
    "matrix_url": "https://github.com/CultureBotAI/protstruct_review/blob/70b30e21f7904510ea9e3721671ce0ad69bc8a3f/ref/research/data/retained_case_evaluator_qualification_2026-12-12.json",
    "report_url": "https://github.com/CultureBotAI/protstruct_review/blob/70b30e21f7904510ea9e3721671ce0ad69bc8a3f/ref/research/retained_case_evaluator_qualification_2026-12-12.md",
    "role": "citation to the earlier bounded M5 search; not an imported runtime dependency",
}


@contextmanager
def _regular_stream(path: Path):
    if not stat.S_ISREG(path.lstat().st_mode):
        raise ValueError(f"regular file required: {path}")
    descriptor = os.open(path, os.O_RDONLY | os.O_NONBLOCK | getattr(os, "O_NOFOLLOW", 0))
    try:
        before = os.fstat(descriptor)
        if not stat.S_ISREG(before.st_mode):
            raise ValueError(f"opened regular file required: {path}")
        with os.fdopen(descriptor, "rb") as stream:
            descriptor = -1
            yield stream
            after = os.fstat(stream.fileno())
            fields = ("st_dev", "st_ino", "st_size", "st_mtime_ns", "st_ctime_ns")
            if any(getattr(before, field) != getattr(after, field) for field in fields):
                raise ValueError(f"file changed during identity read: {path}")
    finally:
        if descriptor >= 0:
            os.close(descriptor)


def _read_regular(path: Path) -> bytes:
    with _regular_stream(path) as stream:
        return stream.read()


def _file_identity(path: Path) -> dict:
    digest = hashlib.sha256()
    size = 0
    with _regular_stream(path) as stream:
        while block := stream.read(1024 * 1024):
            digest.update(block)
            size += len(block)
    return {"sha256": digest.hexdigest(), "bytes": size}


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _nonfinite(value):
    raise ValueError(f"nonfinite JSON constant: {value}")


def _json(raw: bytes):
    return json.loads(raw, object_pairs_hook=_object, parse_constant=_nonfinite)


def _same(actual, expected, name: str):
    options = {"sort_keys": True, "allow_nan": False, "separators": (",", ":")}
    if json.dumps(actual, **options) != json.dumps(expected, **options):
        raise ValueError(f"{name} contradicts pinned source/observation")


def _sources(repo_root: Path) -> dict:
    result = {}
    for name, reference in SOURCES.items():
        raw = _read_regular(repo_root / reference["path"])
        if hashlib.sha256(raw).hexdigest() != reference["sha256"]:
            raise ValueError(f"historical source digest mismatch: {name}")
        if name.startswith("round"):
            result[name] = _json(raw)
    return result


def _unique(records: list, case: str, name: str):
    selected = [(index, item) for index, item in enumerate(records) if item["pdb_id"] == case]
    if len(selected) != 1:
        raise ValueError(f"exactly one {name} source row required for {case}")
    return selected[0]


def _expected_record(repo_root: Path) -> dict:
    source = _sources(repo_root)
    entries = []
    for case in CASES:
        enrollment_index, enrollment = _unique(source["round2"]["entries"], case, "enrollment")
        migration_index, migration = _unique(source["round6"]["migration"], case, "migration")
        context_name = "round9" if case == "2VXN" else "round4"
        context_index, context = _unique(source[context_name]["rows"], case, context_name)
        later_chain = None
        if case != "2VXN":
            event_index, event = _unique(source["round8"]["i2_authorized_writes"]["events"], case, "Round 8 write")
            _same(migration["input_hashes"]["mtz"], event["pre_write_hash"], "Round 6/8 chain")
            _same(migration["status"], "migrated", "Round 6 status")
            _same(event["status"], "patched", "Round 8 status")
            if "pre_strip_hash" in migration or "pre_write_hash" in migration:
                raise ValueError("unexpected Round 6 pre-strip identity requires review")
            later_chain = {
                "round6_post_strip_sha256": migration["input_hashes"]["mtz"],
                "round8_pre_write_sha256": event["pre_write_hash"],
                "round8_post_write_sha256": event["input_hashes"]["mtz"],
                "round6_source_pointer": f"/migration/{migration_index}",
                "round8_source_pointer": f"/i2_authorized_writes/events/{event_index}",
                "post_strip_equals_pre_write": True,
                "round6_recorded_obs_identity_preserved": migration["obs_identity_preserved"],
                "round8_recorded_fingerprints_identical": event["fingerprints_identical"],
                "round8_recorded_patched_wavelength": event["patched_wavelength"],
                "round6_pre_strip_sha256": None,
                "copy_or_refetch_for_this_case": "not identified by the retained migration row",
                "proof_scope": "recorded KEEP-column float32 fingerprints and explicit write hashes, not an independently repeated reflection-membership audit",
                "bridge_to_round4": False,
                "gap": "migration allowed an existing store, copy or refetch and lacks the pre-strip whole-file hash; no chain to the historical Round 4 MTZ is established",
            }
        for role, suffix in ROLES.items():
            filename = case.lower() + suffix
            historical = enrollment["input_hashes"][role]
            source_name = "round2"
            pointer = f"/entries/{enrollment_index}/input_hashes/{role}"
            if case == "2VXN" and role in ("model", "mtz"):
                _same(context["input_hashes"][role], historical, "Round 9/enrollment baseline")
                historical = context["input_hashes"][role]
                source_name = "round9"
                pointer = f"/rows/{context_index}/input_hashes/{role}"
            observed = later_chain["round8_post_write_sha256"] if later_chain and role == "mtz" else historical
            entries.append({
                "case_id": case,
                "role": role,
                "filename": filename,
                "observed": {"sha256": observed, "bytes": OBSERVED_SIZES[filename]},
                "historical_reference": {
                    "sha256": historical, "source": source_name, "pointer": pointer,
                    "context_source": context_name, "context_pointer": f"/rows/{context_index}",
                    "identity_scope": (
                        "R2 enrollment declaration used by the R4 matrix; not an authenticated R4 execution-time digest"
                        if context_name == "round4" else
                        "direct R9 model/MTZ declaration" if source_name == "round9" else
                        "R2 enrollment structural-CIF/XML declaration supplementing the R9 context"
                    ),
                },
                "historical_identity_match": observed == historical,
                "disposition": "exact_historical_identity" if observed == historical else "historical_MTZ_mismatch_matches_later_Round8_write",
                "later_chain": later_chain if role == "mtz" else None,
                "role_limit": "structural CIF, not a ligand-restraint dictionary" if role == "cif" else "whole-file identity; contents and scientific membership not independently parsed here",
            })
    return {
        "schema_version": "control_baseline_identities_v1",
        "record_date": "2026-12-12",
        "observation_scope": "retained supplied-cache whole-file SHA-256/size observations; generation does not establish when the original files were created",
        "raw_cache_distributed": False,
        "sources": SOURCES,
        "historical_search_context": HISTORICAL_SEARCH,
        "entries": entries,
        "summary": {"observed_files": 12, "exact_historical_matches": 10, "historical_mismatches": 2},
        "missing_endpoints": {
            "status": "not located in the bounded follow-up search; not a global absence claim",
            "scope": "M1 benchmark cache, project data/ref/agent-work directories and documented temporary work paths; ignored files included",
            "unsearched": "archive contents, Git object stores and unrelated directories",
            "roles": ["Round 4 perturbed/recovered endpoints for 7R2H and 6Q01", "Round 9 regenerated endpoint for 2VXN"],
        },
        "limits": LIMITS,
    }


def verify_cache(cache_dir: Path, entries: list) -> list:
    """Verify selected known filenames; never infer membership from their hashes."""
    observed = []
    for entry in entries:
        filename = entry["filename"]
        if Path(filename).name != filename or filename in ("", ".", ".."):
            raise ValueError("literal cache filename required")
        try:
            identity = _file_identity(cache_dir / filename)
        except OSError as error:
            raise ValueError(f"supplied cache file unavailable: {filename}: {error}") from error
        _same(identity, entry["observed"], f"supplied cache identity: {filename}")
        observed.append({"case_id": entry["case_id"], "role": entry["role"], "filename": filename, **identity})
    return observed


def collect_record(repo_root: Path, cache_dir: Path) -> dict:
    record = _expected_record(repo_root)
    verify_cache(cache_dir, record["entries"])
    return record


def check_record(repo_root: Path, document: dict, cache_dir: Path | None = None, case: str | None = None) -> dict:
    """Check the retained record, optionally re-observing all12 or one4 files."""
    try:
        expected = _expected_record(repo_root)
        _same(document["sources"], SOURCES, "source bindings")
        _same(document["limits"], LIMITS, "claim limits")
        _same(document["summary"], expected["summary"], "match/mismatch summary")
        if len(document["entries"]) != 12:
            raise ValueError("exactly twelve case/role entries required")
        for actual, reference in zip(document["entries"], expected["entries"], strict=True):
            _same({key: actual[key] for key in ("case_id", "role", "filename")}, {key: reference[key] for key in ("case_id", "role", "filename")}, "case/role identity")
            _same(actual["observed"], reference["observed"], "observed identity")
            _same(actual["historical_reference"], reference["historical_reference"], "historical role/hash binding")
            _same(actual["later_chain"], reference["later_chain"], "Round 6/8 chain and gap")
            _same(actual, reference, "per-file historical disposition")
        _same(document, expected, "complete baseline record")
        if case is not None and (case not in CASES or cache_dir is None):
            raise ValueError("--case requires --cache-dir and one of the three declared cases")
        selected = [entry for entry in document["entries"] if case is None or entry["case_id"] == case]
        observed = verify_cache(cache_dir, selected) if cache_dir is not None else []
    except (KeyError, TypeError) as error:
        raise ValueError(f"incomplete baseline record/source: {error}") from error
    return {
        "status": "verified",
        "mode": "source_and_supplied_cache" if cache_dir is not None else "retained_record_source_joins_only",
        "record_entries_checked": 12,
        "cache_files_reobserved": len(observed),
        "cache_scope_complete": len(observed) == 12,
        "partial_cache_case": case,
        "historical_match_count_in_reobserved_subset": sum(entry["historical_identity_match"] for entry in selected) if observed else None,
        "historical_mismatch_count_in_reobserved_subset": sum(not entry["historical_identity_match"] for entry in selected) if observed else None,
        "observed_files": observed,
        "all_endpoints_available": False,
        "reflection_membership_independently_verified": False,
        "scientific_admission": False,
        "native_execution_performed": False,
        "note": "default success does not re-observe unavailable external cache bytes; expected historical mismatches stay explicit",
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", type=Path, default=REPO_ROOT / RECORD)
    parser.add_argument("--cache-dir", type=Path)
    parser.add_argument("--case", choices=CASES)
    parser.add_argument("--emit-record", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.emit_record:
            if args.cache_dir is None or args.case is not None:
                raise ValueError("--emit-record requires --cache-dir and all twelve files; no --case")
            result = collect_record(REPO_ROOT, args.cache_dir)
        else:
            result = check_record(REPO_ROOT, _json(_read_regular(args.record)), args.cache_dir, args.case)
    except (OSError, UnicodeError, ValueError) as error:
        print(json.dumps({"status": "refused", "error": str(error)}, ensure_ascii=False), file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
