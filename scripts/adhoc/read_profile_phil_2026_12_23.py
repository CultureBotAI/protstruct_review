"""Native PHIL and atom selection probe for #1047/#1048, 2026-12-23.

Run under the configured PHENIX Python in a fresh job directory. Read the
local request and model, or the initial effective file. Write private JSON.
"""
import json
from pathlib import Path
import sys

import iotbx.pdb
import iotbx.phil
from elbow.command_line.ready_set import master_phil as ready_master
from phenix.programs import phenix_refine


def master_phil():
    # The convenience export at expert level 3 omits three torsion-NCS
    # fields written by the driver. Retain the full native parser scope.
    parser = phenix_refine.PhenixRefineParser(program_class=phenix_refine.Program)
    master = parser.master_phil
    master.adopt_scope(parser.data_manager.export_phil_scope())
    return master


def read_values(master, path, keys):
    source = iotbx.phil.parse(file_name=str(path), process_includes=False)
    working, unused = master.fetch(source=source, track_unused_definitions=True)
    if unused:
        raise ValueError("Unused PHIL assignments: " + str([str(u) for u in unused]))
    params = working.extract()
    values = {}
    for key in keys:
        value = params
        for component in key.split("."):
            value = getattr(value, component)
        values[key] = value
    if path != "refine.eff" and path != "ready.eff":
        dm = params.data_manager
        array, = dm.miller_array
        values["input"] = {"model": dm.default_model, "mtz": array.file,
                           "labels": [label.name for label in array.labels],
                           "user_selected_labels": array.user_selected_labels}
    return values


def selections(model, queries):
    hierarchy = iotbx.pdb.input(file_name=model).construct_hierarchy()
    hierarchy.only_model()
    cache = hierarchy.atom_selection_cache()
    keys = []
    for atom in hierarchy.atoms_with_labels():
        keys.append([atom.chain_id.strip(), int(atom.resseq), atom.icode.strip(),
                     atom.resname.strip(), atom.name.strip(), atom.altloc.strip(),
                     atom.element.strip().upper()])
    return {query: [keys[i] for i in cache.iselection(query)] for query in queries}


def main():
    request = json.loads(Path("request.json").read_bytes())
    if sys.argv[1] == "initial":
        result = {"parameters": read_values(master_phil(), "refine.eff", request["parameters"]),
                  "ready_set": read_values(ready_master, "ready.eff", request["ready_set"]),
                  "atoms": selections(request["model"], request["queries"])}
    else:
        effective, = Path(".").glob("profile*.eff")
        result = {"parameters": read_values(master_phil(), effective, request["parameters"] + [
            "refinement.dry_run", "data_manager.fmodel.xray_data.r_free_flags.generate",
            "data_manager.fmodel.xray_data.r_free_flags.test_flag_value",
            "data_manager.fmodel.xray_data.r_free_flags.ignore_r_free_flags",
        ])}
    with open(sys.argv[1] + ".json", "x") as stream:
        json.dump(result, stream, allow_nan=False)


if __name__ == "__main__":
    main()
