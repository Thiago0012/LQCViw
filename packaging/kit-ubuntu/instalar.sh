#!/bin/sh
set -eu
base=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
exec sh "$base/packaging/instalar-ubuntu.sh" "$base/.venv-lqcviw"
