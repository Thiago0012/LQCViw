"""Verify spectral intensities against the corresponding modes in an ORCA Hessian."""

import numpy as np

from .reaction_paths import number


def _spectral_sections(path, order, cancel):
    modes = infrared = None
    with path.open(encoding="ascii", errors="replace") as source:

        def read_fields():
            for raw in source:
                if cancel:
                    cancel.check()
                line = raw.strip()
                if line.startswith("$"):
                    break
                if line and not line.startswith("#"):
                    return line.split()
            raise ValueError("Bloco de espectro ou modos truncado.")

        for index, raw in enumerate(source):
            if cancel and index % 256 == 0:
                cancel.check()
            label = raw.strip().lower()
            if label == "$normal_modes":
                if modes is not None:
                    raise ValueError("Bloco $normal_modes repetido.")
                modes = _columns(read_fields, order)
            elif label == "$ir_spectrum":
                if infrared is not None or read_fields() != [str(order)]:
                    raise ValueError("Dimensão ou repetição do espectro IR inválida.")
                infrared = np.empty((order, 5))
                for i in range(order):
                    fields = read_fields()
                    if len(fields) != 5:
                        raise ValueError("Colunas do espectro IR incompatíveis.")
                    infrared[i] = [number(x) for x in fields]
    return modes, infrared


def _columns(read_fields, order):
    if list(map(int, read_fields())) != [order, order]:
        raise ValueError("Dimensão da tabela de modos incompatível.")
    matrix = np.empty((order, order))
    boundary = 0
    while boundary < order:
        columns = list(map(int, read_fields()))
        width = len(columns)
        if not width or columns != list(range(boundary, boundary + width)) or columns[-1] >= order:
            raise ValueError("Índices das colunas de modos incompatíveis.")
        for row in range(order):
            fields = read_fields()
            if len(fields) != width + 1 or int(fields[0]) != row:
                raise ValueError("Índices das linhas de modos incompatíveis.")
            matrix[row, columns] = list(map(number, fields[1:]))
        boundary += width
    if not np.isfinite(matrix).all():
        raise ValueError("Tabela de modos nativos inválida.")
    return matrix


def hessian_ir(path, printed, frequencies, vectors, cancel=None):
    """Return intensities in calculated mode order when a unique native match exists."""
    try:
        order = int(vectors.shape[1] * 3)
        native, values = _spectral_sections(path, order, cancel)
        if values is None:
            return None, None
        if native is None or printed is None or len(printed) != order:
            return None, "O espectro IR nativo não confirma os vetores e números de onda."
        if not np.isfinite(values).all() or np.any(values[:, 1] < 0):
            raise ValueError("Valores IR inválidos na Hessiana.")
        printed = np.asarray(printed)
        if not np.allclose(values[:, 0], printed, rtol=0, atol=0.0051):
            raise ValueError("Espectro e frequências impressas divergem.")
        norm = np.linalg.norm(native, axis=0)
        mapping = []
        for frequency, vector in zip(frequencies, vectors.reshape(-1, order)):
            eligible = np.flatnonzero((np.abs(printed - frequency) <= 0.2) & (norm > 1e-10))
            overlap = np.abs(vector @ native[:, eligible]) / norm[eligible]
            matches = eligible[overlap >= 0.995]
            if len(matches) != 1:
                raise ValueError("A intensidade IR não tem um único modo correspondente.")
            mapping.append(int(matches[0]))
        if len(set(mapping)) != len(mapping):
            raise ValueError("Mais de um modo corresponde à mesma intensidade IR.")
        return values[mapping, 1].tolist(), None
    except (IndexError, ValueError) as error:
        return None, f"Intensidades IR indisponíveis. {error}"
