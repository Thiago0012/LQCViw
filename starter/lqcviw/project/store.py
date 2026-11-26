"""Save a portable reference to a local calculation and its selected frame."""
import json
import math
import os
from pathlib import Path
from tempfile import NamedTemporaryFile


def _validate_masses(masses):
    if (not isinstance(masses, list) or len(masses) > 500
            or any(type(x) not in (int, float) or not math.isfinite(x) or x <= 0 for x in masses)):
        raise ValueError("massas inválidas no projeto")


def save_project(path, source, frame, *, source_job=None, hessian_masses=None, neb_images=None):
    path = Path(path)
    reference = os.path.relpath(Path(source).resolve(), path.resolve().parent)
    data = {"schema": 1, "source": reference, "frame": frame}
    if neb_images is not None:
        if type(neb_images) is not int or neb_images < 3 or source_job is not None or hessian_masses is not None:
            raise ValueError("leitor NEB incompatível no projeto")
        data["neb_images"] = neb_images
    if source_job is not None:
        if type(source_job) is not int or source_job < 1:
            raise ValueError("índice de execução inválido")
        data["source_job"] = source_job
    if hessian_masses is not None:
        _validate_masses(hessian_masses)
        if source_job is not None:
            raise ValueError("leitores de arquivo incompatíveis")
        data["hessian_masses"] = hessian_masses
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as stream:
        temporary = Path(stream.name)
        try:
            json.dump(data, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
            stream.close()
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)


def read_project(path, *, include_job=False, include_reader=False):
    path = Path(path)
    if path.stat().st_size > 64 * 1024:
        raise ValueError("arquivo de projeto excede 64 KiB")
    data = json.loads(path.read_text(encoding="utf-8"))
    if (not isinstance(data, dict) or data.get("schema") != 1
            or not isinstance(data.get("source"), str) or not data["source"]
            or type(data.get("frame")) is not int or data["frame"] < 0):
        raise ValueError("arquivo de projeto inválido")
    source = (path.resolve().parent / data["source"]).resolve()
    if not source.is_file():
        raise ValueError(f"arquivo do cálculo indisponível: {source}")
    job = data.get("source_job")
    if job is not None and (type(job) is not int or job < 1):
        raise ValueError("índice de execução inválido no projeto")
    masses = data.get("hessian_masses")
    if masses is not None:
        _validate_masses(masses)
        if job is not None:
            raise ValueError("leitores de arquivo incompatíveis")
    neb = data.get("neb_images")
    if neb is not None and (type(neb) is not int or neb < 3 or job is not None or masses is not None):
        raise ValueError("leitor NEB inválido no projeto")
    if include_reader:
        return source, data["frame"], {"source_job": job, "hessian_masses": masses, **({"neb_images": neb} if neb is not None else {})}
    return (source, data["frame"], job) if include_job else (source, data["frame"])
