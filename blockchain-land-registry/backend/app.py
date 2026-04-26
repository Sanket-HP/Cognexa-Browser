"""Flask backend for the Blockchain Land Registry System.

Endpoints
---------
- GET  /api/health              — liveness check + blockchain status
- GET  /api/contract            — contract address & ABI for the frontend
- POST /api/upload              — upload a land document to IPFS
- GET  /api/lands               — list all registered lands
- GET  /api/lands/<id>          — single land record
- GET  /api/lands/verify/<id>   — verify a land record on-chain
- GET  /api/lands/owner/<addr>  — lands owned by an address
"""

import os

from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS

from backend import blockchain, config
from backend.ipfs_helper import upload_to_ipfs

app = Flask(
    __name__,
    static_folder=os.path.join(os.path.dirname(__file__), "..", "frontend"),
    static_url_path="",
)
CORS(app)


# ------------------------------------------------------------------
# Serve frontend
# ------------------------------------------------------------------

@app.route("/")
def index():
    return send_from_directory(app.static_folder, "index.html")


@app.route("/uploads/<path:filename>")
def uploaded_file(filename):
    return send_from_directory(config.UPLOAD_DIR, filename)


# ------------------------------------------------------------------
# API routes
# ------------------------------------------------------------------

@app.route("/api/health")
def health():
    return jsonify({
        "status": "ok",
        "blockchain_connected": blockchain.is_connected(),
    })


@app.route("/api/contract")
def contract_info():
    """Return the deployed contract address + ABI so the frontend can
    interact with it via ethers.js + MetaMask."""
    try:
        return jsonify({
            "address": blockchain.get_contract_address(),
            "abi": blockchain.get_contract_abi(),
        })
    except FileNotFoundError as exc:
        return jsonify({"error": str(exc)}), 503


@app.route("/api/upload", methods=["POST"])
def upload_document():
    """Upload a land document. Returns the IPFS hash and URL."""
    if "file" not in request.files:
        return jsonify({"error": "No file provided"}), 400

    file = request.files["file"]
    if file.filename == "":
        return jsonify({"error": "Empty filename"}), 400

    file_bytes = file.read()
    result = upload_to_ipfs(file_bytes, file.filename)
    return jsonify(result), 201


@app.route("/api/lands")
def list_lands():
    """Return all registered lands by reading the chain."""
    count = blockchain.get_land_count()
    lands = []
    for i in range(1, count + 1):
        land = blockchain.get_land_details(i)
        if land and land["isRegistered"]:
            lands.append(land)
    return jsonify(lands)


@app.route("/api/lands/<int:land_id>")
def get_land(land_id):
    land = blockchain.get_land_details(land_id)
    if land is None:
        return jsonify({"error": "Land not found"}), 404
    return jsonify(land)


@app.route("/api/lands/verify/<int:land_id>")
def verify_land(land_id):
    result = blockchain.verify_land(land_id)
    return jsonify(result)


@app.route("/api/lands/owner/<address>")
def lands_by_owner(address):
    ids = blockchain.get_lands_by_owner(address)
    lands = []
    for lid in ids:
        land = blockchain.get_land_details(lid)
        if land:
            lands.append(land)
    return jsonify(lands)


# ------------------------------------------------------------------
# Main
# ------------------------------------------------------------------

if __name__ == "__main__":
    app.run(
        host=config.FLASK_HOST,
        port=config.FLASK_PORT,
        debug=config.FLASK_DEBUG,
    )
