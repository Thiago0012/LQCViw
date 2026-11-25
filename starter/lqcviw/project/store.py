"""Save a portable reference to a local calculation and its selected frame."""
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile


def save_project(path, source, frame, *, source_job=None):
    path = Path(path)
    reference = os.path.relpath(Path(source).resolve(), path.resolve().parent)
    data = {"schema": 1, "source": reference, "frame": frame}
    if source_job is not None:
        if type(source_job) is not int or source_job < 1:
            raise ValueError("índice de execução inválido")
        data["source_job"] = source_job
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as stream:
        temporary = Path(stream.name)
        try:
            json.dump(data, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
            stream.close()
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)


def read_project(path, *, include_job=False):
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
    return (source, data["frame"], job) if include_job else (source, data["frame"])
