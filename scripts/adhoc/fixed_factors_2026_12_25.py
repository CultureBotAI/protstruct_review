"""Model-only factors for the development candidate in #2112, 2026-12-25.

Read one local coordinate file and an ordered HKL list under phenix.python.
Write the complex atomic and mask factors. No data MTZ or flags are needed.
"""
import json
from pathlib import Path
import sys

from cctbx import miller
from cctbx.array_family import flex
import iotbx.pdb
from mmtbx import masks, model


def main():
    source = iotbx.pdb.input(file_name=sys.argv[1])
    structure = model.manager(model_input=source)
    indices = json.loads(Path("indices.json").read_bytes())
    ms = miller.set(crystal_symmetry=source.crystal_symmetry(),
                    indices=flex.miller_index([tuple(h) for h in indices]), anomalous_flag=False)
    structure.setup_scattering_dictionaries(scattering_table="wk1995", d_min=ms.d_min())
    atoms = structure.get_xray_structure()
    fc = ms.structure_factors_from_scatterers(xray_structure=atoms, algorithm="fft").f_calc()
    settings = masks.mask_master_params.extract()
    settings.solvent_radius = 1.1
    settings.shrink_truncation_radius = 0.9
    settings.Fmask_res_high = 3.0
    fm, = masks.manager(miller_array=fc, xray_structure=atoms, mask_params=settings).shell_f_masks()
    for array in (fc, fm):
        if [list(h) for h in array.indices()] != indices or len(array.data()) != len(indices):
            raise ValueError("Calculated array is not aligned with the request")
    result = {
        "cell": list(ms.unit_cell().parameters()),
        "operations": [op.as_xyz() for op in ms.space_group()],
        "atoms": atoms.scatterers().size(),
        "table": structure.scattering_dict_info.scattering_table,
        "mask": [settings.solvent_radius, settings.shrink_truncation_radius, settings.Fmask_res_high],
        "factors": [h + [c.real, c.imag, m.real, m.imag]
                    for h, c, m in zip(indices, fc.data(), fm.data())],
    }
    with open("factors.json", "x") as stream:
        json.dump(result, stream, allow_nan=False, separators=(",", ":"))


if __name__ == "__main__":
    main()
