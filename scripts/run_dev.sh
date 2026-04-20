#!/usr/bin/env bash
# Convenience script: install deps and run the FastAPI dev server.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

if [ ! -d ".venv" ]; then
  python3 -m venv .venv
fi
# shellcheck disable=SC1091
source .venv/bin/activate

pip install --upgrade pip
pip install -r requirements.txt

if [ "${SKIP_PLAYWRIGHT_INSTALL:-0}" != "1" ]; then
  python -m playwright install chromium || true
fi

exec uvicorn backend.main:app --reload --host 0.0.0.0 --port "${PORT:-8000}"
