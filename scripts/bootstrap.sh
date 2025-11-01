#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
ROOT_DIR=$(cd "$SCRIPT_DIR/.." && pwd)

python3 -m venv "$ROOT_DIR/venv"
source "$ROOT_DIR/venv/bin/activate"

pip install --upgrade pip
pip install poetry==1.7.1

cd "$ROOT_DIR/backend"
poetry install

cd "$ROOT_DIR/frontend"
npm install

echo "Bootstrap completed. Activate venv via 'source venv/bin/activate'."
