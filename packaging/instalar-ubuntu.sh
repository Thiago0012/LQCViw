#!/bin/sh
# Instala a distribuição de desenvolvimento em um novo ambiente virtual.
set -eu
if [ "$#" -ne 1 ] || [ -e "$1" ]; then
    echo 'Uso: instalar-ubuntu.sh DIRETORIO_NOVO' >&2
    exit 2
fi
pkgdir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
python3 -c 'import platform, sys; sys.exit(0 if sys.version_info[:2] == (3, 12) and platform.machine() == "x86_64" else "Requer Python 3.12 x86_64")'
(cd "$pkgdir/wheels" && sha256sum -c SHA256SUMS)
python3 -m venv "$1"
"$1/bin/python" -m pip install --require-hashes --only-binary=:all: -r "$pkgdir/requirements-linux-cp312-x86_64.txt"
"$1/bin/python" -m pip install --no-deps "$pkgdir"/wheels/lqcviw-*.whl
"$1/bin/python" -m pip check
printf 'Aplicativo instalado em %s/bin/lqcviw\n' "$1"
