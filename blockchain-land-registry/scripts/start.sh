#!/usr/bin/env bash
# Start the full Blockchain Land Registry stack locally.
# Usage: bash scripts/start.sh

set -euo pipefail
cd "$(dirname "$0")/.."

echo "==> Installing Node dependencies..."
npm install --silent

echo "==> Compiling smart contracts..."
npx hardhat compile

echo "==> Starting Hardhat local node (background)..."
npx hardhat node &
HARDHAT_PID=$!
sleep 3

echo "==> Deploying contract to localhost..."
npx hardhat run scripts/deploy.js --network localhost

echo "==> Installing Python dependencies..."
pip install -q -r backend/requirements.txt

echo "==> Starting Flask backend..."
echo ""
echo "  Frontend: http://localhost:5000"
echo "  API docs: http://localhost:5000/api/health"
echo ""
python -m backend.app

# Clean up Hardhat node on exit
trap "kill $HARDHAT_PID 2>/dev/null" EXIT
