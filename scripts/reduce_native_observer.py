"""Build a private instrumented Reduce or decode its single-model diagnostic trace.

The CLI only prepares or compiles verified source. The launcher owns the run,
native wait, stream capture and independent request and binary identity checks.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]
SUPPORT = ROOT / "scripts/adhoc/reduce_native_observer.hpp"
REVISION = "d723303c0ae7a9991a4f723b74f9bfa268d33e87"
TREE_LIST_SHA256 = "1fbe4a891270613004d6ee225761be6d2e6366594776cddb09feebdc6a71720f"
TRACE_NAME = "reduce-events.tsv"


def sha256(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


# A long-lived launcher can retain this decoder across a checkout update.
# Use the same byte snapshots for the private build, header and decoder.
_RECIPE_BYTES = Path(__file__).read_bytes()
_SUPPORT_BYTES = SUPPORT.read_bytes()
_MAP_SHA256 = sha256(_RECIPE_BYTES + b"\0" + _SUPPORT_BYTES)


def observer_map_sha256() -> str:
    """Bind native sites, writer, decoder and tree pin to the exact recipe bytes."""
    return _MAP_SHA256


# Insert immediately before these one-based lines of the verified upstream blobs.
# The original control flow and return expressions remain at their source sites.
INSERT = {
    "main.cpp": {
        379: 'obs::trace().dictionary_source = "cwd";',
        384: 'obs::trace().dictionary_source = "environment";',
        497: 'obs::trace().dictionary_source = "old";',
        625: 'obs::trace().dictionary_source = "explicit";',
        684: "obs::start();",
        687: '''bool route = argc == 6 && std::string(argv[1]) == "-quiet" &&
            std::string(argv[2]) == "-build" && std::string(argv[3]) == "-DB" &&
            pdbFile && !StringInput && argv[5] == pdbFile && !Verbose && DBfilename == argv[4];
            obs::event("route", int(route), obs::trace().dictionary_source, obs::hex(DBfilename));''',
        706: "obs::input(s);",
        716: 'obs::event("models", models.size());',
        784: 'if (StopBeforeOptimizing) obs::event("skip", "optimizer_disabled");',
        822: '''auto initial_state = cout.rdstate();
            obs::Output observed(cout.rdbuf());
            auto original = cout.rdbuf(&observed);
            cout.clear(initial_state);''',
        823: '''cout.flush();
            bool written = cout.good() && fflush(stdout) == 0 && !ferror(stdout);
            auto output_state = cout.rdstate();
            cout.rdbuf(original);
            cout.clear(output_state);
            obs::event("output", int(written), observed.digest.bytes, observed.digest.finish());''',
        830: 'obs::event("normal_return_site", ret); obs::trace().normal_site = true;',
    },
    "CTab.cpp": {
        328: 'obs::event("fault", "db_open");',
        331: '''obs::dictionary_open(fp, dbFileName);
            obs::Digest consumed;
            size_t indexed = 0;''',
        342: "consumed.add(buf, strlen(buf));",
        353: 'obs::event("fault", "residue_scan");',
        359: "++indexed;",
        374: 'obs::event("fault", "orphan_conect");',
        387: '''if (!feof(fp) || ferror(fp) || ftell(fp) < 0 ||
                static_cast<size_t>(ftell(fp)) != consumed.bytes) obs::event("fault", "db_read");''',
        388: 'obs::event("db_index", consumed.bytes, consumed.finish(), indexed, m_reslines.size());',
        402: 'obs::event("fault", "conect_scan");',
        406: 'if (n < 0 || n > 9) obs::event("fault", "conect_degree");',
        413: 'obs::event("db_parse", obs::hex(resName), res.size(), m);',
        418: "++obs::trace().lookups;",
        429: 'obs::event("lookup", "cached", obs::hex(resname));',
        439: 'obs::event("lookup", ret ? "parsed" : "missing", obs::hex(resname));',
    },
    "reduce.cpp": {
        221: '''obs::event("gate", obs::trace().lookups, obs::trace().plan_sites,
                          int(OKtoAdjust), xyz.numChanges());''',
        224: "obs::inventory(clst);",
        237: "++obs::trace().group;",
        242: 'obs::event("fold", obs::trace().group, nscnt, ret);',
        255: 'else { obs::event("skip", "no_clique_search"); }',
        261: 'obs::event("optimizer_return", ret, Tally._num_adj);',
        916: '++obs::trace().plan_sites;',
        920: 'obs::event("plan", "standard", obs::hex(resname), temp.size());',
        935: 'obs::event("plan", "dictionary", obs::hex(resname), temp.size());',
        945: 'obs::event("plan", "missing", obs::hex(resname), 0);',
    },
    "AtomPositions.cpp": {
        515: 'obs::event("eligible", mdsz, numMemos);',
        636: 'obs::members("begin", obs::trace().group, singles);',
        726: 'obs::choice(m, "high", Mover::HIGH_RES, bestHires);',
        731: 'obs::choice(m, "low", Mover::LOW_RES, best);',
        843: 'obs::members("begin", obs::trace().group, clique);',
        876: 'obs::event("initialized");',
        916: 'obs::event("problems", numPenaltyValues, numFlipableNodes);',
        927: 'obs::event("problem", "penalty");',
        947: 'obs::event("network", "disabled");',
        1064: 'obs::event("problem", "flip");',
        1082: 'obs::event("network", "disabled");',
        1215: 'obs::choice(item[cursor], "high", Mover::HIGH_RES, bestHires);',
        1228: 'obs::choice(item[cursor], "low", Mover::LOW_RES, best);',
        1255: 'obs::event("init_failed", obs::hex(item[ii]->descr()));',
    },
    "MoveableNode.cpp": {
        2269: 'obs::event("network", "projected_time_limit");',
        2399: 'obs::event("network", "eliminated");',
        2406: 'obs::event("network", "enumerated");',
    },
}

# Replace only the indicated expression on that verified line. Each local
# wrapper returns its argument unchanged. Record fclose failure independently.
REPLACE = {
    "main.cpp": {682: ("int main(", "static int reduce_main(")},
    "CTab.cpp": {387: ("::fclose(fp);", 'if (::fclose(fp)) obs::event("fault", "db_close");')},
    "AtomPositions.cpp": {
        761: ("return numInNonDefaultOrientations;",
              'return obs::local("singles", numInNonDefaultOrientations);'),
        875: ("return -1;", 'return obs::local("init_failed", -1);'),
        969: ("return -1;", 'return obs::local("abandoned", -1);'),
        958: ("theNaEManager->computeOptimalNetworkConfiguration()",
              "obs::network_return(theNaEManager->computeOptimalNetworkConfiguration())"),
        1088: ("theNaEManager->computeOptimalNetworkConfiguration()",
               "obs::network_return(theNaEManager->computeOptimalNetworkConfiguration())"),
        1238: ("return numInNonDefaultOrientations;",
               'return obs::local("completed", numInNonDefaultOrientations);'),
    },
}


def _instrument(name: str, raw: bytes) -> bytes:
    lines = raw.decode("ascii").splitlines(keepends=True)
    for number, (old, new) in REPLACE.get(name, {}).items():
        if lines[number - 1].count(old) != 1:
            raise ValueError(f"source anchor mismatch at {name}:{number}")
        lines[number - 1] = lines[number - 1].replace(old, new)
    for number, code in sorted(INSERT[name].items(), reverse=True):
        lines.insert(number - 1, code + "\n")
    if name == "main.cpp":
        # This second event also requires local destructors in the original main to finish.
        lines.append("""
int main(int argc, char** argv) {
    const int result = reduce_main(argc, argv);
    obs::terminal(result);
    return result;
}
""")
    return b'#include "reduce_native_observer.hpp"\n' + "".join(lines).encode("ascii")


def _sources(checkout: Path) -> tuple[dict[str, bytes], dict[str, str]]:
    def git(*args: str) -> bytes:
        return subprocess.run(
            ["git", "--no-replace-objects", "-C", checkout, *args],
            env={"PATH": os.defpath, "GIT_ALLOW_PROTOCOL": "", "GIT_NO_LAZY_FETCH": "1"},
            capture_output=True, check=True,
        ).stdout

    listing = git("ls-tree", "-rz", REVISION)
    if sha256(listing) != TREE_LIST_SHA256:
        raise ValueError("upstream source tree differs from reviewed revision")
    sources = {}
    blobs = {}
    for entry in listing.rstrip(b"\0").split(b"\0"):
        meta, name = entry.decode("ascii").split("\t")
        path = Path(name)
        if path.name not in ("LICENSE.txt", "CMakeLists.txt") and path.suffix not in (
            ".c", ".cpp", ".h", ".i",
        ):
            continue
        mode, kind, oid = meta.split()
        if (mode, kind) != ("100644", "blob"):
            raise ValueError(f"unexpected source entry {name}")
        raw = git("cat-file", "blob", oid)
        if hashlib.sha1(b"blob %d\0" % len(raw) + raw).hexdigest() != oid:
            raise ValueError(f"source blob identity mismatch for {name}")
        blobs[name] = oid
        sources[name] = _instrument(path.name, raw) if path.name in INSERT else raw
    sources["reduce_src/reduce_native_observer.hpp"] = _SUPPORT_BYTES
    sources["reduce_src/reduce_observer_identity.h"] = (
        f'#define OBS_MAP_SHA256 "{observer_map_sha256()}"\n#define OBS_REVISION "{REVISION}"\n'
    ).encode()
    sources["reduce_src/CMakeLists.txt"] += (
        b"\nif(NOT APPLE)\n  find_package(OpenSSL REQUIRED COMPONENTS Crypto)\n"
        b"  target_link_libraries(reducelib PUBLIC OpenSSL::Crypto)\nendif()\n"
    )
    return sources, blobs


def prepare(checkout: Path, build_name: str | None) -> dict:
    """Verify and patch in memory. A build name opts into an exclusive private build."""
    sources, blobs = _sources(checkout)
    receipt = {
        "revision": REVISION, "tree_list_sha256": TREE_LIST_SHA256,
        "observer_map_sha256": observer_map_sha256(), "upstream_blobs": blobs,
        "source_sha256": {name: sha256(raw) for name, raw in sources.items()},
    }
    if build_name is None:
        return receipt
    temp = ROOT / ".temp"
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._-]*", build_name) or temp.is_symlink():
        raise ValueError("expected a fresh build name directly under .temp")
    temp.mkdir(mode=0o700, exist_ok=True)
    work = temp / build_name
    work.mkdir(mode=0o700)
    (work / "recipe.py.source").write_bytes(_RECIPE_BYTES)
    source = work / "source"
    for name, raw in sources.items():
        path = source / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
    cmake, clang, clangxx = (shutil.which(exe) for exe in ("cmake", "clang", "clang++"))
    if not all((cmake, clang, clangxx)):
        raise ValueError("private build requires cmake, clang and clang++")
    commands = [
        [cmake, "-S", "source", "-B", "build", "-G", "Unix Makefiles",
         "-DCMAKE_BUILD_TYPE=Release", "-DCMAKE_EXPORT_COMPILE_COMMANDS=ON",
         "-DCMAKE_DISABLE_FIND_PACKAGE_PythonInterp=ON",
         f"-DCMAKE_C_COMPILER={clang}", f"-DCMAKE_CXX_COMPILER={clangxx}"],
        [cmake, "--build", "build", "--target", "reduce", "--parallel", "4", "--verbose"],
    ]
    receipt.update(commands=commands, tools={exe: sha256(Path(exe).read_bytes())
                                            for exe in (cmake, clang, clangxx)})
    env = {"PATH": os.defpath, "LC_ALL": "C",
           "TMPDIR": str(work / "scratch")}
    (work / "scratch").mkdir()
    for label, argv in zip(("configure", "compile"), commands, strict=True):
        with (work / f"{label}.log").open("xb") as log:
            subprocess.run(argv, cwd=work, stdout=log, stderr=subprocess.STDOUT, env=env, check=True)
    executable = Path("build/reduce_src/reduce")
    binary = work / executable
    if binary.is_symlink() or not binary.is_file() or not os.access(binary, os.X_OK) or not binary.stat().st_size:
        raise ValueError("private observer executable missing")
    if any((source / name).read_bytes() != raw for name, raw in sources.items()):
        raise ValueError("private source changed during compilation")
    receipt.update(executable=str(executable), executable_sha256=sha256(binary.read_bytes()))
    (work / "build.json").write_text(json.dumps(receipt, indent=2) + "\n")
    return receipt


def _require(ok: bool, message: str) -> None:
    if not ok:
        raise ValueError(message)


def _uint(field: str) -> int:
    _require(bool(re.fullmatch(r"(?:0|[1-9][0-9]{0,19})", field)), "invalid unsigned decimal")
    return int(field)


def _digest(value: str) -> str:
    _require(type(value) is str and bool(re.fullmatch("[0-9a-f]{64}", value)), "invalid digest or nonce")
    return value


def _key(field: str) -> str:
    _require(bool(re.fullmatch(r"(?:[0-9a-f]{2})+", field)), "invalid hex byte string")
    return field


class _Events:
    def __init__(self, raw: bytes, nonce: str):
        _require(type(raw) is bytes and raw.endswith(b"\n"), "missing or truncated trace")
        self.lines = iter(raw[:-1].decode("ascii").split("\n"))
        self.nonce = nonce
        self.ordinal = 0
        self._advance()

    def _advance(self) -> None:
        line = next(self.lines, None)
        self.site, self.fields = None, []
        if line is not None:
            self.ordinal += 1
            fields = line.split("\t")
            _require(len(fields) >= 3 and fields[:2] == [self.nonce, str(self.ordinal)],
                     "run nonce or sequence mismatch")
            self.site, self.fields = fields[2], fields[3:]

    def take(self, site: str, count: int) -> list[str]:
        _require(self.site == site and len(self.fields) == count,
                 f"expected {site} at event {self.ordinal}, got {self.site}")
        fields = self.fields
        self._advance()
        return fields

    def expect(self, site: str, *fields: str) -> None:
        _require(self.take(site, len(fields)) == list(fields), f"{site} evidence mismatch")


def _dictionary(events: _Events, path: str, digest: str) -> dict:
    opened = None
    parsed, missing = {}, set()
    lookups, plans = [], []
    previous_lookup = None
    while events.site in ("db_open", "db_parse", "lookup", "plan"):
        if events.site == "db_open":
            filename, device, inode, size = events.take("db_open", 4)
            _require(opened is None and filename == path, "substituted dictionary reader")
            count, consumed, indexed, unique = events.take("db_index", 4)
            _require(_uint(count) == _uint(size) > 0 and consumed == digest and
                     _uint(indexed) == _uint(unique) > 0, "partial or conflicting dictionary index")
            opened = dict(bytes=_uint(count), sha256=consumed, indexed_residues=_uint(unique),
                          device=_uint(device), inode=_uint(inode))
            _require(events.site in ("db_parse", "lookup"), "unbound lazy dictionary read")
        elif events.site == "plan":
            kind, key, count = events.take("plan", 3)
            _key(key)
            _require(kind in ("standard", "dictionary", "missing"), "unknown plan source")
            if kind != "standard":
                _require(previous_lookup is not None and previous_lookup["residue_hex"] == key and
                         (previous_lookup["site"] == "missing") == (kind == "missing"),
                         "component plan disagrees with dictionary lookup")
            _require(kind != "missing" or count == "0", "plans from missing residue")
            plans.append(dict(source=kind, residue_hex=key, plans=_uint(count)))
            previous_lookup = None
        else:
            _require(opened is not None, "lookup before dictionary index")
            if events.site == "db_parse":
                key, lines, atoms = events.take("db_parse", 3)
                _require(key not in parsed and key not in missing and _uint(lines) == _uint(atoms),
                         "contradictory residue parse")
                events.expect("lookup", "parsed", key)
                parsed[_key(key)] = _uint(lines)
                _require(len(parsed) <= opened["indexed_residues"], "parse exceeds index")
                kind = "parsed"
            else:
                kind, key = events.take("lookup", 2)
                _require((kind == "cached" and key in parsed) or
                         (kind == "missing" and key not in parsed), "unbound dictionary lookup")
                if kind == "missing":
                    missing.add(_key(key))
            previous_lookup = dict(site=kind, residue_hex=key)
            lookups.append(previous_lookup)
    _require(opened is not None and bool(lookups), "missing native dictionary load or lookup")
    return dict(source="explicit", fallback_selected=False, path_hex=path, **opened,
                parsed_conect_lines=parsed, lookups=lookups, plans=plans,
                component_hydrogen_coverage="unassessed")


def _members(events: _Events, site: str, group: int) -> list[str]:
    ordinal, count, names = events.take(site, 3)
    members = [_key(key) for key in names.split(",")] if names else []
    _require(_uint(ordinal) == group and len(members) == _uint(count), "group membership mismatch")
    return members


def _search(events: _Events, members: list[str]) -> tuple[str, list, str | None]:
    if events.site == "init_failed":
        failed, = events.take("init_failed", 1)
        _require(failed in members, "unidentified initialization failure")
        return "init_failed", [], failed
    events.expect("initialized")
    penalties, flips = map(_uint, events.take("problems", 2))
    _require(penalties > 0 and flips <= len(members), "invalid optimization problem inventory")
    problems = []
    solved_penalty = False
    for phase, count in (("penalty", penalties), ("flip", flips)):
        for _ in range(count):
            events.expect("problem", phase)
            result, = events.take("network", 1)
            problems.append(dict(phase=phase, termination=result))
            if result == "disabled":
                # Lower penalty thresholds only enable more states. Each flip resets them.
                _require(phase == "flip" or not solved_penalty, "disabled penalty after solved penalty")
                continue
            events.expect("network_return", str(int(result == "projected_time_limit")))
            if result == "projected_time_limit":
                _require(phase == "penalty", "unhandled abandoned flip check")
                return "abandoned", problems, None
            _require(result in ("eliminated", "enumerated"), "unknown network exit")
            solved_penalty |= phase == "penalty"
        _require(solved_penalty, "no completed primary optimization")
    return "completed", problems, None


def _group_result(events: _Events, group: int, members: list[str]) -> dict:
    _require(_members(events, "begin", group) == members, "search differs from pre-search inventory")
    site, problems, failed = _search(events, members) if group else ("singles", [], None)
    choices = None
    returned = -1
    if site in ("completed", "singles"):
        choices = []
        for member in members:
            ordinal, key, scale, low, best, actual, changed = events.take("choice", 7)
            _require(_uint(ordinal) == group and key == member, "assignment member mismatch")
            _require(scale in ("low", "high") and _uint(best) == _uint(actual) and
                     (scale == "high" or low == actual) and changed in ("0", "1"),
                     "contradictory orientation")
            choices.append(dict(member_hex=key, low_orientation=_uint(low), scale=scale,
                                selected_orientation=_uint(best), nondefault=changed == "1"))
        returned = sum(choice["nondefault"] for choice in choices)
    events.expect("local", str(group), site, str(returned))
    return dict(ordinal=group, members_hex=members, site=site, failed_member_hex=failed,
                problems=problems, assignments=choices, returned=returned,
                nondefault_count=returned if choices is not None else None)


def decode_trace(raw: bytes, *, nonce: str, returncode: int, dictionary_sha256: str) -> dict:
    """Decode diagnostic evidence for one explicit-dictionary quiet build.

    Requires the launcher's independent wait, nonce and dictionary digest.
    Native failures with complete evidence retain their signed returns.
    """
    events = _Events(raw, _digest(nonce))
    _digest(dictionary_sha256)
    _require(type(returncode) is int and returncode in (0, 1), "unsupported native wait")
    version, revision, identity, pid = events.take("header", 4)
    _require((version, revision, identity) == ("reduce-native-v1", REVISION, observer_map_sha256())
             and _uint(pid) > 0, "source, observer or process identity mismatch")
    route, source, path = events.take("route", 3)
    _require(route == "1" and source == "explicit", "unsupported argv or fallback dictionary")
    _key(path)
    _require(b"\0" not in bytes.fromhex(path), "invalid dictionary path")
    input_size, input_hash = events.take("input", 2)
    _require(_uint(input_size) > 0, "empty native input")
    events.expect("models", "1")
    dictionary = _dictionary(events, path, dictionary_sha256)
    calls, plan_sites, adjust, candidates = events.take("gate", 4)
    _require(_uint(calls) == len(dictionary["lookups"]) and _uint(plan_sites) == len(dictionary["plans"]),
             "incomplete dictionary lookups or component plan routes")
    _require(adjust == "1" and _uint(candidates) > 0, "optimizer bypassed clique search")
    motions, eligible = map(_uint, events.take("eligible", 2))
    _require(motions == _uint(candidates) and motions >= eligible, "invalid eligible mover count")
    singles, cliques = map(_uint, events.take("inventory", 2))
    _require(singles + 2 * cliques <= eligible, "clique inventory exceeds eligible population")
    inventory = [_members(events, "group", i) for i in range(cliques + 1)]
    keys = [key for members in inventory for key in members]
    _require(len(inventory[0]) == singles and all(len(m) >= 2 for m in inventory[1:]) and
             len(keys) == len(set(keys)) == eligible, "duplicate or missing eligible mover")

    singleton_result = _group_result(events, 0, inventory[0])
    aggregate = 0
    results = []
    for i, members in enumerate(inventory[1:], 1):
        clique = _group_result(events, i, members)
        if clique["returned"] <= 0:
            aggregate = 1
        events.expect("fold", str(i), str(clique["returned"]), str(aggregate))
        results.append(clique)
    adjusted = singleton_result["returned"] + sum(max(c["returned"], 0) for c in results)
    events.expect("optimizer_return", str(aggregate), str(adjusted))
    written, size, out_hash = events.take("output", 3)
    _require(written == "1" and _uint(size) > 0, "incomplete native output")
    events.expect("normal_return_site", str(aggregate))
    events.expect("main_after_output", str(aggregate))
    _require(events.site is None and returncode == aggregate, "trailing events or conflicting wait")

    if any(c["returned"] < 0 for c in results):
        finding = "clique_failure"
    elif aggregate:
        finding = "completed_zero_change_clique"
    elif not eligible:
        finding = "empty_inventory"
    else:
        finding = "native_zero"
    return dict(finding=finding, nonce=nonce, pid=_uint(pid), source_revision=revision,
                observer_map_sha256=identity, input_bytes=_uint(input_size),
                input_sha256=_digest(input_hash), dictionary=dictionary, candidate_movers=motions,
                eligible_movers=eligible, singletons=singleton_result, cliques=results, adjusted=adjusted,
                optimizer_return=aggregate, main_return=aggregate, returncode=returncode,
                stdout_bytes=_uint(size), stdout_sha256=_digest(out_hash))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True, help="existing local Reduce Git checkout")
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--dry-run", action="store_true", help="verify blobs and apply hooks in memory")
    action.add_argument("--build", metavar="NAME", help="compile under a fresh .temp/NAME")
    args = parser.parse_args()
    result = prepare(args.source, args.build)
    print(json.dumps({k: v for k, v in result.items() if k not in
                      ("upstream_blobs", "source_sha256", "tools", "commands")}, indent=2))
