"""Compare imported properties to text printed by four independent programs.

Pass the pinned data checkout and a directory produced by CREST CREGEN using
examples/expl-3 in the locked CREST source. No data are downloaded by the test.
"""
import argparse
import re
from pathlib import Path

import numpy as np
from cclib.parser.utils import convertor

from lqcviw.analysis.thermo import relative_eh
from lqcviw.core import load


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("cclib_data", type=Path)
    parser.add_argument("cregen_output", type=Path)
    paths = parser.parse_args()
    gaussian = paths.cclib_data / "Gaussian/Gaussian16/water.log"
    orca = paths.cclib_data / "ORCA/ORCA4.2/water_mp2.out"
    xtb = paths.cclib_data / "XTB/basicXTB6.7.1/1768_xyz.out"

    for path, attribute, pattern in (
        (gaussian, "scfenergies", r"SCF Done:.*?=\s+(-[\d.]+)"),
        (orca, "mpenergies", r"FINAL SINGLE POINT ENERGY\s+(-[\d.]+)"),
        (xtb, "totalenergy", r"\| TOTAL ENERGY\s+(-[\d.]+) Eh"),
    ):
        expected = float(re.findall(pattern, path.read_text(errors="replace"))[-1])
        calc = load(path)
        prop = calc.properties[attribute]
        value = np.asarray(prop["value"]).flat[-1]
        value = convertor(value, "eV", "hartree") if prop["unit"] == "eV" else value
        np.testing.assert_allclose(value, expected, rtol=0, atol=1e-6)
        print(calc.engine, path.name, len(calc.atom_ids), f"{float(value):.10f} Eh")
    calc = load(gaussian)
    np.testing.assert_allclose(calc.properties["vibfreqs"]["value"],
                               [1668.2293, 3866.1598, 3976.5311], rtol=0, atol=1e-4)

    calc = load(paths.cregen_output / "crest_ensemble.xyz")
    energies = calc.properties["conformerenergies"]["value"]
    expected = np.loadtxt(paths.cregen_output / "crest.energies")
    np.testing.assert_array_equal(expected[:, 0], np.arange(1, len(energies) + 1))
    np.testing.assert_allclose(relative_eh(energies, int(np.argmin(energies))),
                               expected[:, 1], rtol=0, atol=0.00051)
    print("CREST", len(energies), "energias relativas verificadas (kcal/mol)")


if __name__ == "__main__":
    main()
