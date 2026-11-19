#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
VENV_PYTHON="$ROOT_DIR/.venv/bin/python"

if [[ ! -x "$VENV_PYTHON" ]]; then
  echo "Ambiente Python não encontrado. Execute ./scripts/instalar_debian.sh primeiro."
  exit 1
fi

exec "$VENV_PYTHON" "$ROOT_DIR/app.py"
