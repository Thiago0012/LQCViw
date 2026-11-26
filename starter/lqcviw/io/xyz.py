"""Streaming reader for Cartesian XYZ and multi-XYZ files."""
from contextlib import nullcontext
from pathlib import Path
from tempfile import TemporaryFile

import numpy as np

import periodictable

from ..model.records import Calculation

ELEMENTS = ["X", *(element.symbol for element in periodictable.elements)]
DISK_BACKED_BYTES = 16 * 1024 * 1024
_SYMBOLS = {symbol: number for number, symbol in enumerate(ELEMENTS) if number}


def read_frame(source, header, *, cancel=None, progress=None, size=1):
    count = int(header.removeprefix(b"\xef\xbb\xbf"))
    comment = source.readline()
    if count <= 0 or not comment:
        raise ValueError("quadro XYZ incompleto")
    numbers, coords = [], []
    for index in range(count):
        if cancel and index % 256 == 0:
            cancel.check()
        line = source.readline()
        values = line.split()
        if len(values) < 4:
            raise ValueError(f"coordenadas ausentes no átomo {index + 1}")
        symbol = values[0].decode("ascii").capitalize()
        if symbol not in _SYMBOLS:
            raise ValueError(f"elemento XYZ desconhecido: {symbol}")
        numbers.append(_SYMBOLS[symbol])
        coords.append([float(v) for v in values[1:4]])
        if progress and index % 4096 == 0:
            progress(min(0.99, source.tell() / size))
    return numbers, coords, comment.decode("utf-8", errors="replace").rstrip("\r\n")


def read_xyz(path, *, cancel=None, progress=None):
    path = Path(path)
    frames, comments = [], []
    atomic = None
    size = path.stat().st_size
    backing = TemporaryFile() if size >= DISK_BACKED_BYTES else nullcontext()
    with path.open("rb") as source, backing as cache:
        for header in source:
            if cancel:
                cancel.check()
            if not header.strip():
                continue
            numbers, coords, comment = read_frame(source, header, cancel=cancel, progress=progress, size=size)
            if atomic is None:
                atomic = numbers
            if numbers != atomic:
                raise ValueError("ordem ou composição atômica mudou entre quadros")
            if cache is None:
                frames.append(coords)
            else:
                array = np.asarray(coords, dtype=np.float64)
                if not np.isfinite(array).all():
                    raise ValueError("coordenadas não finitas")
                array.tofile(cache)
            comments.append(comment)
        if cache is not None and comments:
            cache.flush()
            frames = np.memmap(cache, dtype=np.float64, mode="r", shape=(len(comments), len(atomic), 3))
    if cancel:
        cancel.check()
    return Calculation(
        str(path), "XYZ", atomic or [], frames,
        metadata={"parser": "lqcviw.xyz"}, frame_comments=tuple(comments),
    )
