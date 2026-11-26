#!/bin/sh
set -eu
base=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
if [ ! -x "$base/.venv-lqcviw/bin/lqcviw" ]; then
    echo 'Execute bash instalar.sh nesta pasta antes de abrir.' >&2
    exit 1
fi
if [ "$#" -eq 0 ]; then set -- "$base/starter/examples/water.xyz"; fi
exec "$base/.venv-lqcviw/bin/lqcviw" "$@"
