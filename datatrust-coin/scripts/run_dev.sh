#!/usr/bin/env bash
# DataTrust Coin – development launcher
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

cd "$PROJECT_DIR"

# Create virtual environment if missing
if [ ! -d ".venv" ]; then
  echo "Creating virtual environment…"
  python3 -m venv .venv
fi

source .venv/bin/activate
pip install --quiet --upgrade pip
pip install --quiet -r requirements.txt

echo ""
echo "  DataTrust Coin is starting…"
echo "  Dashboard : http://localhost:8001/dtc"
echo "  API docs  : http://localhost:8001/docs"
echo ""

uvicorn backend.main:app --host 0.0.0.0 --port 8001 --reload
