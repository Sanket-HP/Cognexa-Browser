/* ================================================================
   Blockchain Land Registry — Frontend Logic
   ================================================================ */

const API_BASE = "";  // same origin (Flask serves both API and frontend)

// Global state
let provider = null;
let signer   = null;
let contract = null;
let userAddress = null;

// ------------------------------------------------------------------
// Wallet connection
// ------------------------------------------------------------------

async function connectWallet() {
  if (typeof window.ethereum === "undefined") {
    showToast("MetaMask is not installed. Please install MetaMask to continue.", "error");
    return;
  }

  try {
    const accounts = await window.ethereum.request({ method: "eth_requestAccounts" });
    provider = new ethers.providers.Web3Provider(window.ethereum);
    signer   = provider.getSigner();
    userAddress = accounts[0];

    document.getElementById("connectBtn").textContent =
      userAddress.slice(0, 6) + "..." + userAddress.slice(-4);
    document.getElementById("connectBtn").classList.add("bg-indigo-100", "text-indigo-800");
    document.getElementById("connectBtn").classList.remove("bg-white");

    // Show network badge
    const network = await provider.getNetwork();
    const badge = document.getElementById("networkBadge");
    badge.textContent = getNetworkName(network.chainId);
    badge.classList.remove("hidden");

    await loadContract();
    showStatus("Wallet connected: " + userAddress);
    showToast("Wallet connected successfully!", "success");

    // Auto-load lands on browse tab
    loadAllLands();
  } catch (err) {
    showToast("Failed to connect wallet: " + err.message, "error");
  }
}

function getNetworkName(chainId) {
  const names = {
    1: "Mainnet", 5: "Goerli", 11155111: "Sepolia",
    31337: "Hardhat", 1337: "Ganache",
  };
  return names[chainId] || `Chain ${chainId}`;
}

async function loadContract() {
  try {
    const resp = await fetch(`${API_BASE}/api/contract`);
    if (!resp.ok) throw new Error("Contract not deployed");
    const data = await resp.json();
    contract = new ethers.Contract(data.address, data.abi, signer);
  } catch (err) {
    showToast("Could not load contract: " + err.message, "error");
  }
}

// Listen for account & chain changes
if (window.ethereum) {
  window.ethereum.on("accountsChanged", () => location.reload());
  window.ethereum.on("chainChanged",   () => location.reload());
}

// ------------------------------------------------------------------
// Tab switching
// ------------------------------------------------------------------

function switchTab(name) {
  document.querySelectorAll(".tab-content").forEach(el => el.classList.add("hidden"));
  document.querySelectorAll(".tab-btn").forEach(el => el.classList.remove("active"));

  document.getElementById("tab-" + name).classList.remove("hidden");
  document.querySelector(`[data-tab="${name}"]`).classList.add("active");

  if (name === "browse") loadAllLands();
}

// ------------------------------------------------------------------
// Register Land
// ------------------------------------------------------------------

async function registerLand(e) {
  e.preventDefault();
  if (!ensureConnected()) return;

  const location = document.getElementById("regLocation").value.trim();
  const area     = parseInt(document.getElementById("regArea").value, 10);
  const fileInput = document.getElementById("regDocument");
  const btn = document.getElementById("regSubmitBtn");

  if (!fileInput.files.length) {
    showToast("Please select a document to upload.", "error");
    return;
  }

  btn.disabled = true;
  btn.innerHTML = '<span class="spinner"></span> Uploading document…';

  try {
    // 1. Upload document to IPFS via backend
    const formData = new FormData();
    formData.append("file", fileInput.files[0]);

    const uploadResp = await fetch(`${API_BASE}/api/upload`, {
      method: "POST",
      body: formData,
    });
    if (!uploadResp.ok) throw new Error("Document upload failed");
    const uploadData = await uploadResp.json();

    const ipfsDiv = document.getElementById("regIpfsResult");
    ipfsDiv.classList.remove("hidden");
    ipfsDiv.innerHTML = `<strong>IPFS Hash:</strong> ${uploadData.ipfs_hash}<br>
                          <strong>URL:</strong> <a href="${uploadData.url}" target="_blank" class="text-indigo-600 underline">${uploadData.url}</a>`;

    // 2. Register on blockchain via MetaMask
    btn.innerHTML = '<span class="spinner"></span> Confirm in MetaMask…';
    const tx = await contract.registerLand(location, area, uploadData.ipfs_hash);

    btn.innerHTML = '<span class="spinner"></span> Mining transaction…';
    const receipt = await tx.wait();

    // Parse the event to get the land ID
    const event = receipt.events?.find(e => e.event === "LandRegistered");
    const landId = event ? event.args.id.toString() : "?";

    showToast(`Land #${landId} registered successfully!`, "success");
    document.getElementById("registerForm").reset();
    ipfsDiv.classList.add("hidden");
  } catch (err) {
    showToast("Registration failed: " + (err.reason || err.message), "error");
  } finally {
    btn.disabled = false;
    btn.textContent = "Register Land on Blockchain";
  }
}

// ------------------------------------------------------------------
// Transfer Ownership
// ------------------------------------------------------------------

async function transferOwnership(e) {
  e.preventDefault();
  if (!ensureConnected()) return;

  const landId   = parseInt(document.getElementById("txLandId").value, 10);
  const newOwner = document.getElementById("txNewOwner").value.trim();
  const btn      = document.getElementById("txSubmitBtn");
  const resultDiv = document.getElementById("txResult");

  if (!ethers.utils.isAddress(newOwner)) {
    showToast("Invalid Ethereum address.", "error");
    return;
  }

  btn.disabled = true;
  btn.innerHTML = '<span class="spinner"></span> Confirm in MetaMask…';

  try {
    const tx = await contract.transferOwnership(landId, newOwner);
    btn.innerHTML = '<span class="spinner"></span> Mining…';
    await tx.wait();

    resultDiv.className = "mt-4 p-4 rounded-lg text-sm bg-green-50 border border-green-200 text-green-800";
    resultDiv.innerHTML = `Ownership of Land #${landId} transferred to <strong>${newOwner}</strong>.`;
    resultDiv.classList.remove("hidden");

    showToast("Ownership transferred successfully!", "success");
    document.getElementById("transferForm").reset();
  } catch (err) {
    resultDiv.className = "mt-4 p-4 rounded-lg text-sm bg-red-50 border border-red-200 text-red-800";
    resultDiv.innerHTML = "Transfer failed: " + (err.reason || err.message);
    resultDiv.classList.remove("hidden");
    showToast("Transfer failed.", "error");
  } finally {
    btn.disabled = false;
    btn.textContent = "Transfer Ownership";
  }
}

// ------------------------------------------------------------------
// Verify Land
// ------------------------------------------------------------------

async function verifyLand(e) {
  e.preventDefault();

  const landId = parseInt(document.getElementById("verifyLandId").value, 10);
  const resultDiv = document.getElementById("verifyResult");

  try {
    const resp = await fetch(`${API_BASE}/api/lands/verify/${landId}`);
    const data = await resp.json();

    if (data.isRegistered) {
      // Fetch full details for a richer view
      const detailResp = await fetch(`${API_BASE}/api/lands/${landId}`);
      const detail = await detailResp.json();

      resultDiv.innerHTML = `
        <div class="bg-green-50 border border-green-200 rounded-lg p-6">
          <div class="flex items-center gap-2 mb-4">
            <svg class="w-6 h-6 text-green-600" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
            <span class="text-lg font-bold text-green-700">Verified — Land #${landId}</span>
          </div>
          <dl class="grid grid-cols-1 sm:grid-cols-2 gap-x-6 gap-y-3 text-sm">
            <div><dt class="font-medium text-gray-500">Owner</dt><dd class="font-mono break-all">${detail.owner}</dd></div>
            <div><dt class="font-medium text-gray-500">Location</dt><dd>${detail.location}</dd></div>
            <div><dt class="font-medium text-gray-500">Area</dt><dd>${detail.area} sq m</dd></div>
            <div><dt class="font-medium text-gray-500">IPFS Hash</dt><dd class="font-mono break-all">${detail.ipfsHash}</dd></div>
            <div><dt class="font-medium text-gray-500">Registered</dt><dd>${new Date(detail.timestamp * 1000).toLocaleString()}</dd></div>
          </dl>
        </div>`;
    } else {
      resultDiv.innerHTML = `
        <div class="bg-red-50 border border-red-200 rounded-lg p-6">
          <div class="flex items-center gap-2">
            <svg class="w-6 h-6 text-red-500" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" d="M10 14l2-2m0 0l2-2m-2 2l-2-2m2 2l2 2m7-2a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
            <span class="text-lg font-bold text-red-700">Land #${landId} is not registered</span>
          </div>
        </div>`;
    }
    resultDiv.classList.remove("hidden");
  } catch (err) {
    showToast("Verification failed: " + err.message, "error");
  }
}

// ------------------------------------------------------------------
// Browse Lands
// ------------------------------------------------------------------

async function loadAllLands() {
  const grid = document.getElementById("landsGrid");
  grid.innerHTML = '<p class="text-gray-400 col-span-full text-center py-4">Loading…</p>';

  try {
    const resp = await fetch(`${API_BASE}/api/lands`);
    const lands = await resp.json();

    if (!lands.length) {
      grid.innerHTML = '<p class="text-gray-500 col-span-full text-center py-8">No lands registered yet.</p>';
      return;
    }

    grid.innerHTML = lands.map(land => `
      <div class="land-card">
        <div class="flex items-center justify-between mb-3">
          <span class="bg-indigo-100 text-indigo-700 text-xs font-bold px-2 py-1 rounded-full">Land #${land.id}</span>
          <span class="text-xs text-gray-400">${new Date(land.timestamp * 1000).toLocaleDateString()}</span>
        </div>
        <h3 class="font-semibold text-gray-800 mb-2">${land.location}</h3>
        <div class="space-y-1 text-sm text-gray-600">
          <p><span class="font-medium">Area:</span> ${land.area} sq m</p>
          <p><span class="font-medium">Owner:</span>
            <span class="font-mono text-xs break-all">${land.owner}</span>
          </p>
          <p><span class="font-medium">IPFS:</span>
            <span class="font-mono text-xs break-all">${land.ipfsHash}</span>
          </p>
        </div>
      </div>
    `).join("");
  } catch (err) {
    grid.innerHTML = `<p class="text-red-500 col-span-full text-center py-8">Failed to load lands: ${err.message}</p>`;
  }
}

// ------------------------------------------------------------------
// Helpers
// ------------------------------------------------------------------

function ensureConnected() {
  if (!signer || !contract) {
    showToast("Please connect your MetaMask wallet first.", "error");
    return false;
  }
  return true;
}

function showStatus(msg) {
  const bar = document.getElementById("statusBar");
  bar.textContent = msg;
  bar.classList.remove("hidden");
}

function showToast(message, type = "info") {
  const container = document.getElementById("toast");
  const colors = {
    success: "bg-green-500",
    error:   "bg-red-500",
    info:    "bg-indigo-500",
  };
  container.innerHTML = `
    <div class="toast-enter ${colors[type] || colors.info} text-white px-5 py-3 rounded-lg shadow-lg">
      ${message}
    </div>`;
  container.classList.remove("hidden");

  setTimeout(() => {
    const inner = container.firstElementChild;
    if (inner) inner.classList.replace("toast-enter", "toast-exit");
    setTimeout(() => container.classList.add("hidden"), 300);
  }, 4000);
}
