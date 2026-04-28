# Blockchain Land Registry System

A full-stack decentralised land registry built on Ethereum. Land records
are stored on-chain via a Solidity smart contract, supporting documents
are pinned to IPFS (or stored locally), and users interact through a
modern web UI connected to MetaMask.

---

## Architecture

| Layer | Technology |
|-------|-----------|
| Smart contract | Solidity 0.8.19 (Hardhat) |
| Local blockchain | Hardhat Network |
| Backend API | Python Flask |
| IPFS | Pinata (or local fallback) |
| Frontend | HTML + Tailwind CSS + vanilla JS |
| Wallet | MetaMask (ethers.js v5) |

```
blockchain-land-registry/
├── contracts/
│   └── LandRegistry.sol          # Solidity smart contract
├── test/
│   └── LandRegistry.test.js      # Hardhat/Chai contract tests
├── scripts/
│   └── deploy.js                  # Deployment script
├── backend/
│   ├── app.py                     # Flask application
│   ├── blockchain.py              # Web3 interaction layer
│   ├── ipfs_helper.py             # IPFS upload (Pinata / local)
│   ├── config.py                  # Environment config
│   └── requirements.txt           # Python dependencies
├── frontend/
│   ├── index.html                 # Main SPA page
│   └── static/
│       ├── css/app.css
│       └── js/app.js              # MetaMask + ethers.js logic
├── hardhat.config.js
├── package.json
└── README.md
```

## Features

- **Register Land** — upload a document to IPFS, then register the land
  parcel on-chain with location, area, and the IPFS hash.
- **Transfer Ownership** — the current owner can transfer a parcel to any
  Ethereum address. The change is recorded immutably on-chain.
- **Verify Records** — anyone can look up a land ID and see its
  registration status, owner, location, area, and IPFS document link.
- **Browse All Lands** — a searchable grid showing every registered
  parcel.
- **MetaMask Wallet** — all write operations are signed by the user's
  wallet. No private keys are handled by the server.

---

## Prerequisites

| Tool | Version |
|------|---------|
| Node.js | 18+ |
| npm | 9+ |
| Python | 3.10+ |
| MetaMask | Browser extension |

---

## Quick Start (Local Deployment)

### 1. Clone and install

```bash
cd blockchain-land-registry

# Install Hardhat + Solidity toolchain
npm install

# Install Python backend dependencies
pip install -r backend/requirements.txt
```

### 2. Compile and test the smart contract

```bash
npx hardhat compile
npx hardhat test          # runs 18 tests
```

### 3. Start a local Hardhat node

Open a **new terminal** and run:

```bash
npx hardhat node
```

This starts a local Ethereum node at `http://127.0.0.1:8545` with 20
pre-funded accounts. Keep this terminal open.

### 4. Deploy the contract

In the original terminal:

```bash
npx hardhat run scripts/deploy.js --network localhost
```

This creates `deployment.json` in the project root, which the Flask
backend reads automatically.

### 5. Start the Flask backend

```bash
python -m backend.app
```

The server starts at **http://localhost:5000**.

### 6. Configure MetaMask

1. Open MetaMask and add a custom network:
   - **Network name:** Hardhat Local
   - **RPC URL:** `http://127.0.0.1:8545`
   - **Chain ID:** `31337`
   - **Currency symbol:** ETH
2. Import one of the Hardhat test accounts using its private key
   (printed in the `npx hardhat node` terminal).
3. Navigate to `http://localhost:5000` and click **Connect Wallet**.

### 7. Use the app

- **Register Land** — fill in the form, upload a document, and confirm
  the MetaMask transaction.
- **Transfer Ownership** — enter a land ID and the new owner's address.
- **Verify Records** — look up any land ID to see its on-chain status.
- **Browse Lands** — view all registered parcels.

---

## Environment Variables

Copy `backend/.env.example` to `backend/.env` and customise:

| Variable | Default | Description |
|----------|---------|-------------|
| `BLOCKCHAIN_URL` | `http://127.0.0.1:8545` | JSON-RPC endpoint |
| `PINATA_API_KEY` | *(empty)* | Pinata API key for real IPFS |
| `PINATA_SECRET_KEY` | *(empty)* | Pinata secret key |
| `FLASK_PORT` | `5000` | Backend port |

When Pinata keys are not set, documents are stored locally in
`backend/uploads/` and a SHA-256 based pseudo-IPFS hash is generated.

---

## Smart Contract API

| Function | Access | Description |
|----------|--------|-------------|
| `registerLand(location, area, ipfsHash)` | Anyone | Register a new parcel |
| `transferOwnership(landId, newOwner)` | Owner only | Transfer ownership |
| `updateDocument(landId, newIpfsHash)` | Owner only | Update the IPFS doc |
| `getLandDetails(landId)` | View | Full land record |
| `verifyLand(landId)` | View | Registration status + owner |
| `getLandsByOwner(address)` | View | All land IDs for an owner |
| `landCount()` | View | Total registered parcels |

---

## REST API

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/api/health` | Health check + blockchain status |
| `GET` | `/api/contract` | Contract address + ABI |
| `POST` | `/api/upload` | Upload document to IPFS |
| `GET` | `/api/lands` | List all registered lands |
| `GET` | `/api/lands/<id>` | Single land record |
| `GET` | `/api/lands/verify/<id>` | Verify a land record |
| `GET` | `/api/lands/owner/<address>` | Lands by owner |

---

## Running Tests

```bash
# Solidity contract tests (Hardhat + Chai)
npx hardhat test

# (Optional) Flask backend — start Hardhat node + deploy first
python -m pytest backend/ -v
```

---

## License

MIT
