"""Account for free rows in the ten pinned matched-panel datasets (#2194, 2026-12-31).

Read the merged panel, coordinates and SF mmCIF files offline. Emit a new
per-entry JSON with counts and signed HKL fingerprints. No reflagging or fits.
"""
import argparse
from collections import Counter, defaultdict
import csv
from hashlib import sha256
import io
import json
import math
from pathlib import Path
import re

from Bio.PDB.MMCIF2Dict import MMCIF2Dict
import gemmi

from matched_panel_2026_12_29 import field, number, reflections
from matched_sources_2026_12_29 import RESEARCH, digest, save

PANEL = RESEARCH / "data/matched_2026-12-30"
TABLE = "cff0f59f26578c27b45eb303adeadfe4ec4da9ea0e37043cb2f33acf0c9ee317"
LEDGER = "19fdaf324aaa671f9383750f4aac39d0cc2afcbe7dee5e3a26ccd33421f2e6c4"
LABELS = ["index_h", "index_k", "index_l", "status", "F_meas_au", "F_meas_sigma_au"]
PARTITIONS = {"o": "work", "f": "free"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def pinned(path, sha):
    data = path.read_bytes()
    require(digest(data) == sha, f"input changed: {path.name}")
    return data


def panel():
    public = pinned(PANEL / "matched_panel.tsv", TABLE)
    records = pinned(PANEL / "matched_evidence.jsonl", LEDGER)
    winners = [r for r in map(json.loads, records.splitlines())
               if r["kind"] == "attempt" and r["status"] == "selected"]
    result = {}
    for line in csv.DictReader(io.StringIO(public.decode()), delimiter="\t"):
        pid = line["partner"]
        match, = [r for r in winners if r["ref"] == line["reference"] and r["id"] == pid]
        expected = match["reflections"]
        require(pid not in result and re.fullmatch("[0-9][A-Z0-9]{3}", pid), "bad partner")
        require(expected["column"] == line["observation"] == "F_meas_au", "observation")
        for key in ("work", "free"):
            require(expected[key] == int(line[key]), "panel mismatch")
        result[pid] = match
    require(len(result) == 10, "panel size")
    return result


def fingerprint(keys):
    """Keep multiplicity and signs. Sort numerically, then hash ASCII h,k,l LF."""
    return sha256("".join(f"{h},{k},{l}\n" for h, k, l in sorted(keys)).encode()).hexdigest()


def independent(raw):
    """Use a different CIF parser and numeric conversion for the two memberships."""
    parsed = MMCIF2Dict(io.StringIO(raw.decode()))
    fields = {tag.lower(): values for tag, values in parsed.items()}
    rows = zip(*(fields["_refln." + s] for s in (
        "index_h", "index_k", "index_l", "status", "f_meas_au", "f_meas_sigma_au")), strict=True)
    accepted = {"o": [], "f": []}
    marked = defaultdict(list)
    for h, k, l, status, amplitude, sigma in rows:
        marked[status].append((int(h), int(k), int(l)))
        if status not in accepted:
            continue
        try:
            f, sd = float(amplitude), float(sigma)
        except ValueError:
            continue
        if math.isfinite(f) and math.isfinite(sd) and sd > 0:
            accepted[status].append((int(h), int(k), int(l)))
    return accepted, marked


def reason(f, sd):
    causes = []
    if f is None:
        causes.append("invalid_F")
    if sd is None:
        causes.append("invalid_sigma")
    elif sd <= 0:
        causes.append("nonpositive_sigma")
    return "+".join(causes) or "usable"


def span(keys, cell, high, low):
    d = [cell.calculate_d(h) for h in keys]
    require(d and all(math.isfinite(x) and x > 0 for x in d), "invalid spacings")
    return {"min_A": round(min(d), 6), "max_A": round(max(d), 6),
            "below_high_A": None if high is None else sum(x < high for x in d),
            "above_low_A": None if low is None else sum(x > low for x in d)}


def split(block, cell, high, low):
    rows = block.find("_refln.", LABELS)
    require(len(rows) > 0, "missing reflection columns")
    flags = {tag: Counter() for tag in rows.loop.tags
             if tag.lower().startswith("_refln.") and
             ("free" in tag.lower() or "flag" in tag.lower())}
    extra = {tag: block.find_values(tag) for tag in flags}
    counts = Counter()
    masks = defaultdict(Counter)
    raw = defaultdict(list)
    usable = {"o": [], "f": []}
    signs = defaultdict(Counter)
    rejected_free = []
    for index, row in enumerate(rows):
        key = tuple(int(row.str(i)) for i in range(3))
        status = row.str(3) or row[3]
        counts[status] += 1
        raw[status].append(key)
        for tag, values in extra.items():
            flags[tag][status, values[index]] += 1
        f, sd = number(row[4]), number(row[5])
        why = reason(f, sd)
        masks[status][why] += 1
        if status == "f" and why != "usable":
            rejected_free.append(dict(row=index + 1, hkl=list(key), F=row[4], sigma=row[5], reason=why))
        if status in PARTITIONS and why == "usable":
            usable[status].append(key)
            signs[status]["zero" if f == 0 else "negative" if f < 0 else "positive"] += 1
    all_keys = [key for group in raw.values() for key in group]
    stats = {}
    for status, name in PARTITIONS.items():
        keys = usable[status]
        require(len(set(keys)) == len(keys) and (0, 0, 0) not in keys, "invalid usable indices")
        require(len(keys) == masks[status]["usable"] == sum(signs[status].values()), "partition")
        stats[name] = dict(count=len(keys), raw_count=len(raw[status]),
                           raw_sha256=fingerprint(raw[status]), usable_sha256=fingerprint(keys),
                           amplitude_signs=dict(signs[status]), d=span(keys, cell, high, low))
    require(not set(usable["o"]).intersection(usable["f"]), "usable overlap")
    require(len(raw["f"]) - len(usable["f"]) == len(rejected_free), "free omission")
    require(len(rows) == sum(counts.values()) == sum(sum(m.values()) for m in masks.values()),
            "unaccounted status")
    for codes in flags.values():
        grouped = Counter()
        for (status, _), n in codes.items():
            grouped[status] += n
        require(grouped == counts, "flag column row count")
    return usable, raw, dict(
        rejected_free=rejected_free,
        rows=len(rows), status_counts=dict(counts), by_usability=dict(masks), partitions=stats,
        raw_repeat_rows=len(all_keys) - len(set(all_keys)),
        raw_origin_rows=all_keys.count((0, 0, 0)),
        raw_work_free_overlap=len(set(raw["o"]) & set(raw["f"])),
        independent_columns={tag: [dict(status=s, code=v, rows=c)
                                   for (s, v), c in sorted(totals.items())]
                             for tag, totals in flags.items()})


def free_gap(header, raw, usable):
    require(0 <= usable <= raw, "inconsistent counts")
    return {"header": header, "raw_minus_header": None if header is None else raw - header,
            "usable_minus_raw": usable - raw,
            "usable_minus_header": None if header is None else usable - header}


def counts(block):
    result = {}
    for category in block.get_mmcif_category_names():
        if not category.startswith(("_refine", "_refln")):
            continue
        for tag in block.find_mmcif_category(category).tags:
            name = tag.lower().split(".")[-1]
            if ("number" in name or "count" in name) and "free" in name:
                result[tag] = list(block.find_values(tag))
    return result


def audit(pid, match, cache):
    files = [pid + suffix for suffix in (".cif", "-sf.cif")]
    model, raw = (pinned(cache / name, match["sha256"][name]) for name in files)
    coord = gemmi.cif.read_string(model).sole_block()
    sf = gemmi.cif.read_string(raw).sole_block()
    require(field(coord, "_entry.id").upper() == pid, "model identity")
    require(field(sf, "_entry.id").upper() in ("", pid, "R" + pid + "SF"), "SF entry identity")
    header = number(field(coord, "_refine.ls_number_reflns_R_free"))
    require(header == match["partner"]["header_free_count"], "free count")
    if header is not None:
        require(header.is_integer() and header >= 0, "invalid header count")
        header = int(header)
    st = gemmi.make_structure_from_block(coord)
    prior = reflections(raw, st, match["partner"])
    require(prior == match["reflections"], "panel drift")
    cell = gemmi.UnitCell(*(number(field(sf, "_cell." + key)) for key in
                            ("length_a", "length_b", "length_c", "angle_alpha",
                             "angle_beta", "angle_gamma")))
    high, low = [number(field(coord, "_refine.ls_d_res_" + bound)) for bound in ("high", "low")]
    usable, marked, result = split(sf, cell, high, low)
    other, second = independent(raw)
    require({s: Counter(keys) for s, keys in marked.items()} ==
            {s: Counter(keys) for s, keys in second.items()}, "raw status disagreement")
    for status, name in PARTITIONS.items():
        require(sorted(usable[status]) == sorted(other[status]), "membership disagreement")
        require(len(usable[status]) == prior[name], "count drift")
    free = result["partitions"]["free"]
    gap = free_gap(header, free["raw_count"], free["count"])
    require(result["rows"] == prior["rows"] and gap["usable_minus_header"] == prior["delta"],
            "denominator mismatch")
    result.update(id=pid, inputs={name: match["sha256"][name] for name in files},
                  model_high_A=high, model_low_A=low, gap=gap,
                  model_refine_observed=number(field(coord, "_refine.ls_number_reflns_obs")),
                  model_free_percent=field(coord, "_refine.ls_percent_reflns_R_free") or None,
                  shell_free_rows=[[r.str(0), r.str(1), r.str(2)] for r in coord.find(
                      "_refine_ls_shell.", ["d_res_high", "d_res_low", "number_reflns_R_free"])],
                  model_free_fields=counts(coord), sf_free_fields=counts(sf),
                  selection=field(coord, "_refine.pdbx_R_Free_selection_details") or None,
                  membership_crosscheck="matched", observation=prior["column"])
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--case", action="append", help="default is the ten frozen partners")
    parser.add_argument("--plan", action="store_true")
    args = parser.parse_args()
    entries = panel()
    ids = args.case or list(entries)
    require(len(set(ids)) == len(ids) and set(ids) <= set(entries), "unexpected partner")
    require(args.cache.is_dir() and args.out.is_dir(), "supply existing directories")
    if args.plan:
        print("Proposed entries", *ids)
        return
    for pid in ids:
        result = audit(pid, entries[pid], args.cache)
        path = args.out / (pid + ".json")
        save(path, (json.dumps(result, sort_keys=True, indent=2, allow_nan=False) + "\n").encode())
        print(pid, result["rows"], result["gap"], flush=True)


if __name__ == "__main__":
    main()
