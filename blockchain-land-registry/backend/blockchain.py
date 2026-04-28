"""Blockchain interaction layer — reads the deployment artifact and provides
helpers to build unsigned transactions for the frontend to sign via MetaMask."""

import json
import os

from web3 import Web3

from backend.config import BLOCKCHAIN_URL

DEPLOYMENT_FILE = os.path.join(os.path.dirname(__file__), "..", "deployment.json")

_w3: Web3 | None = None
_contract = None


def _get_web3() -> Web3:
    global _w3
    if _w3 is None:
        _w3 = Web3(Web3.HTTPProvider(BLOCKCHAIN_URL))
    return _w3


def _load_deployment() -> dict:
    if not os.path.exists(DEPLOYMENT_FILE):
        raise FileNotFoundError(
            "deployment.json not found. Run 'npm run deploy' first."
        )
    with open(DEPLOYMENT_FILE) as f:
        return json.load(f)


def get_contract():
    global _contract
    if _contract is None:
        deployment = _load_deployment()
        w3 = _get_web3()
        _contract = w3.eth.contract(
            address=Web3.to_checksum_address(deployment["address"]),
            abi=deployment["abi"],
        )
    return _contract


def get_contract_address() -> str:
    deployment = _load_deployment()
    return deployment["address"]


def get_contract_abi() -> list:
    deployment = _load_deployment()
    return deployment["abi"]


def is_connected() -> bool:
    try:
        w3 = _get_web3()
        return w3.is_connected()
    except Exception:
        return False


def get_land_details(land_id: int) -> dict | None:
    """Read land details directly from the blockchain (no wallet needed)."""
    try:
        contract = get_contract()
        result = contract.functions.getLandDetails(land_id).call()
        return {
            "id": result[0],
            "owner": result[1],
            "location": result[2],
            "area": result[3],
            "ipfsHash": result[4],
            "isRegistered": result[5],
            "timestamp": result[6],
        }
    except Exception:
        return None


def verify_land(land_id: int) -> dict:
    """Verify a land record on-chain."""
    try:
        contract = get_contract()
        result = contract.functions.verifyLand(land_id).call()
        return {
            "isRegistered": result[0],
            "owner": result[1],
            "location": result[2],
        }
    except Exception:
        return {"isRegistered": False, "owner": "", "location": ""}


def get_land_count() -> int:
    try:
        contract = get_contract()
        return contract.functions.landCount().call()
    except Exception:
        return 0


def get_lands_by_owner(owner_address: str) -> list[int]:
    try:
        contract = get_contract()
        return contract.functions.getLandsByOwner(
            Web3.to_checksum_address(owner_address)
        ).call()
    except Exception:
        return []
