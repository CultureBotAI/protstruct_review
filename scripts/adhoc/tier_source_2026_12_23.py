"""Stage development control candidates for #1047/#1048, 2026-12-23.

Input: one fixed public RCSB accession. Output: original coordinate and reflection
mmCIF files plus private acquisition metadata. No refinement or held-out data.
"""
import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
from urllib.request import urlopen

import gemmi

CONTROLS = {"6QX0": "T2", "3G7M": "T4", "6TPW": "T4", "6LE5": "T4"}


def retrieve(accession, directory):
    for kind in ("", "-sf"):
        name = accession + kind + ".cif"
        url = "https://files.rcsb.org/download/" + name
        dest = directory / name
        meta = directory / (name + ".provenance.json")
        if dest.exists() or meta.exists():
            raise FileExistsError(name)
        with urlopen(url, timeout=90) as response:
            data = response.read(32 * 1024 * 1024)
            if response.read(1) or response.status != 200:
                raise ValueError("Unexpected size or HTTP response")
        when = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        block = gemmi.cif.read_string(data).sole_block()
        key = "_refln.index_h" if kind else "_atom_site.id"
        if (block.name.upper().split("_")[0] not in {accession, "R" + accession + "SF"}
                or not len(block.find_values(key))):
            raise ValueError(f"Unexpected block {block.name!r} for {name}")
        with dest.open("xb") as out:
            out.write(data)
        with meta.open("x") as out:
            json.dump({"provider": "RCSB PDB", "dataset": "Protein Data Bank",
                       "dataset_version": "", "retrieved_at": when, "source_modified_at": None,
                       "request": {"method": "GET", "parameters": {"accession": accession,
                                   "format": "mmCIF"}, "body_sha256": None,
                                   "summary": "Public PDB archive file " + name}}, out, indent=2)
            out.write("\n")
        if dest.read_bytes() != data:
            raise ValueError("Write verification failed")
        print(name, sha256(data).hexdigest(), len(data), len(block.find_values(key)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", choices=CONTROLS, required=True)
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--fetch", action="store_true")
    args = parser.parse_args()
    if not args.cache.is_dir():
        raise ValueError("Provide an existing private cache directory")
    if args.fetch:
        retrieve(args.case, args.cache)
    else:
        print("Plan only", args.case, CONTROLS[args.case], args.cache)


if __name__ == "__main__":
    main()
