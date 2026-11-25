"""Measure end-to-end PNG export on the same XYZ scene and canvas.

Install LQCViw for the VTK path. The Avogadro path needs the optional avogadro
Python client and an Avogadro 2.1 instance launched with --rpc-name NAME.
"""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

import numpy as np
from PIL import Image


def benchmark(path, capture, iterations):
    times = []
    capture(path)
    for _ in range(iterations):
        start = perf_counter()
        capture(path)
        times.append(1000 * (perf_counter() - start))
    with Image.open(path) as result:
        pixels = np.asarray(result.convert("RGB"))
        if result.size != (640, 480) or np.ptp(pixels, axis=(0, 1)).max() < 10:
            raise ValueError("imagem de benchmark vazia ou de tamanho inesperado")
    return {"png_p50_ms": float(np.median(times)), "png_p95_ms": float(np.percentile(times, 95))}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("backend", choices=["vtk", "avogadro"])
    parser.add_argument("xyz", type=Path)
    parser.add_argument("--rpc-name", default="lqc-benchmark")
    parser.add_argument("--iterations", type=int, default=10)
    args = parser.parse_args()
    with TemporaryDirectory() as scratch:
        output = Path(scratch) / "frame.png"
        if args.backend == "avogadro":
            from avogadro.connect import connect
            with connect(name=args.rpc_name, timeout=60) as client:
                client.open_file(str(args.xyz.resolve()))
                report = benchmark(output, lambda p: client.render_image(640, 480, filename=str(p)), args.iterations)
        else:
            from vtkmodules.vtkRenderingCore import vtkRenderWindow
            from lqcviw.export.images import write_png
            from lqcviw.io.xyz import read_xyz
            from lqcviw.model.connectivity import infer_bonds
            from lqcviw.render.scene import Scene
            calculation = read_xyz(args.xyz)
            coords = calculation.coords_angstrom[0]
            start = perf_counter()
            bonds = infer_bonds(calculation.atomic_numbers, coords)
            elapsed = perf_counter() - start
            window = vtkRenderWindow()
            window.SetOffScreenRendering(True)
            window.SetSize(640, 480)
            scene = Scene(window)
            scene.show(calculation.atomic_numbers, coords, bonds, calculation.atom_ids)
            report = benchmark(output, lambda p: write_png(p, window), args.iterations)
            scene.interaction(True)
            times = []
            for _ in range(args.iterations):
                start = perf_counter()
                scene.renderer.GetActiveCamera().Azimuth(1)
                window.Render()
                window.WaitForCompletion()
                times.append(1000 * (perf_counter() - start))
            report.update(bonds=len(bonds), bond_search_ms=elapsed * 1000,
                          rotation_p95_ms=float(np.percentile(times, 95)))
            scene.interaction(False)
            window.Finalize()
    print(json.dumps(dict(backend=args.backend, xyz=args.xyz.name, samples=args.iterations, **report)))


if __name__ == "__main__":
    main()
