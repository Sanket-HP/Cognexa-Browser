"""IPFS integration — uses Pinata when keys are configured, otherwise falls
back to local file storage with a SHA-256 based hash."""

import hashlib
import json
import os

import requests

from backend.config import (
    PINATA_API_KEY,
    PINATA_GATEWAY,
    PINATA_SECRET_KEY,
    UPLOAD_DIR,
)

PINATA_PIN_URL = "https://api.pinata.cloud/pinning/pinFileToIPFS"


def _use_pinata() -> bool:
    return bool(PINATA_API_KEY and PINATA_SECRET_KEY)


def upload_to_ipfs(file_bytes: bytes, filename: str) -> dict:
    """Upload a file to IPFS (Pinata) or local storage.

    Returns ``{"ipfs_hash": "<hash>", "url": "<gateway_or_local_url>"}``.
    """
    if _use_pinata():
        return _upload_pinata(file_bytes, filename)
    return _upload_local(file_bytes, filename)


def _upload_pinata(file_bytes: bytes, filename: str) -> dict:
    headers = {
        "pinata_api_key": PINATA_API_KEY,
        "pinata_secret_api_key": PINATA_SECRET_KEY,
    }
    files = {"file": (filename, file_bytes)}
    metadata = json.dumps({"name": filename})
    data = {"pinataMetadata": metadata}

    resp = requests.post(PINATA_PIN_URL, headers=headers, files=files, data=data, timeout=60)
    resp.raise_for_status()

    result = resp.json()
    ipfs_hash = result["IpfsHash"]
    return {
        "ipfs_hash": ipfs_hash,
        "url": f"{PINATA_GATEWAY}{ipfs_hash}",
    }


def _upload_local(file_bytes: bytes, filename: str) -> dict:
    """Store the file locally and return a SHA-256 based pseudo-IPFS hash."""
    os.makedirs(UPLOAD_DIR, exist_ok=True)

    content_hash = hashlib.sha256(file_bytes).hexdigest()
    ipfs_hash = f"Qm{content_hash[:44]}"  # mimic IPFS CIDv0 length

    safe_name = f"{ipfs_hash}_{filename}"
    filepath = os.path.join(UPLOAD_DIR, safe_name)
    with open(filepath, "wb") as f:
        f.write(file_bytes)

    return {
        "ipfs_hash": ipfs_hash,
        "url": f"/uploads/{safe_name}",
    }
