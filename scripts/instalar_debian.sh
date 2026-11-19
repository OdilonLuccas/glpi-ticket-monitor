#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

if ! command -v python3 >/dev/null 2>&1 || ! command -v apt-get >/dev/null 2>&1; then
  echo "Este instalador requer Debian com python3 e apt-get."
  exit 1
fi

if [[ "${EUID}" -eq 0 ]]; then
  echo "Execute este instalador com sua conta normal, não como root."
  echo "Ele usará sudo apenas para os pacotes do sistema; o ambiente Python deve pertencer à sua conta."
  exit 1
fi

if ! command -v sudo >/dev/null 2>&1; then
  echo "Este instalador requer sudo para instalar pacotes do sistema e dependências do Chromium."
  echo "Peça ao administrador para instalar os requisitos indicados em docs/DEBIAN.md."
  exit 1
fi

sudo apt-get update
sudo apt-get install -y python3-venv python3-tk

if ! python3 -c 'import tkinter' >/dev/null 2>&1; then
  echo "Tkinter não está disponível para o Python3 padrão do sistema."
  echo "Confira se o pacote python3-tk corresponde à versão instalada de Python."
  exit 1
fi

python3 -m venv "$ROOT_DIR/.venv"
VENV_PYTHON="$ROOT_DIR/.venv/bin/python"
"$VENV_PYTHON" -m pip install --upgrade pip
"$VENV_PYTHON" -m pip install -r "$ROOT_DIR/requirements.txt"

# Instala as bibliotecas nativas necessárias ao Chromium usando os repositórios Debian.
sudo "$VENV_PYTHON" -m playwright install-deps chromium
"$VENV_PYTHON" -m playwright install chromium

echo
echo "Instalação concluída. Configure config.json e execute ./scripts/iniciar_debian.sh"
