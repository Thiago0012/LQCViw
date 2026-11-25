"""Run a local Gaussian formchk conversion in an isolated working directory."""
from pathlib import Path
from tempfile import TemporaryDirectory
import os
import shutil
import subprocess


def convert_checkpoint(executable, source, destination, timeout=300):
    binary = Path(executable).resolve(strict=True)
    source = Path(source).resolve(strict=True)
    destination = Path(destination).absolute()
    if not binary.is_file() or not os.access(binary, os.X_OK):
        raise ValueError("selecione o executável formchk instalado")
    if source.suffix.lower() != ".chk" or destination.suffix.lower() != ".fchk":
        raise ValueError("são necessários um arquivo .chk e um destino .fchk")
    with TemporaryDirectory(dir=destination.parent) as scratch:
        scratch = Path(scratch)
        shutil.copyfile(source, scratch / "input.chk")
        completed = subprocess.run(
            [str(binary), "input.chk", "output.fchk"], cwd=scratch, timeout=timeout,
            stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, errors="replace",
        )
        if completed.returncode:
            raise ValueError(f"formchk falhou ({completed.returncode}): {completed.stderr[-500:]}")
        output = scratch / "output.fchk"
        if not output.is_file() or not output.stat().st_size:
            raise ValueError("formchk terminou sem gerar um arquivo")
        os.link(output, destination)
