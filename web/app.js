const chainHeightEl = document.getElementById("chain-height");
const pendingCountEl = document.getElementById("pending-count");
const lastHashEl = document.getElementById("last-hash");
const blockPreviewEl = document.getElementById("block-preview");
const logEl = document.getElementById("log");
const balanceOutputEl = document.getElementById("balance-output");

function log(message, isError = false) {
  const item = document.createElement("div");
  item.className = `log-item${isError ? " error" : ""}`;
  const timestamp = new Date().toLocaleTimeString();
  item.textContent = `${timestamp} - ${message}`;
  logEl.prepend(item);
}

async function api(path, method = "GET", body = null) {
  const options = { method, headers: {} };
  if (body) {
    options.headers["Content-Type"] = "application/json";
    options.body = JSON.stringify(body);
  }
  const response = await fetch(path, options);
  const payload = await response.json();
  if (!response.ok) {
    throw new Error(payload.error || "Request failed.");
  }
  return payload;
}

function previewLatestBlock(chainPayload) {
  const chain = chainPayload.chain || [];
  if (chain.length === 0) {
    blockPreviewEl.textContent = "No blocks yet.";
    return;
  }
  const latest = chain[chain.length - 1];
  blockPreviewEl.textContent = JSON.stringify(latest, null, 2);
}

async function refreshDashboard() {
  try {
    const chainData = await api("/chain");
    const pendingData = await api("/pending");
    chainHeightEl.textContent = String(chainData.chain.length);
    pendingCountEl.textContent = String(pendingData.pending_transactions.length);
    const latest = chainData.chain[chainData.chain.length - 1];
    lastHashEl.textContent = latest ? latest.hash : "-";
    previewLatestBlock(chainData);
  } catch (error) {
    log(`Refresh failed: ${error.message}`, true);
  }
}

document.getElementById("tx-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = new FormData(event.target);
  const sender = String(form.get("sender") || "").trim();
  const recipient = String(form.get("recipient") || "").trim();
  const amount = Number(form.get("amount"));
  try {
    await api("/transactions", "POST", { sender, recipient, amount });
    log(`Transaction queued: ${sender} -> ${recipient} (${amount})`);
    event.target.reset();
    await refreshDashboard();
  } catch (error) {
    log(`Transaction failed: ${error.message}`, true);
  }
});

document.getElementById("mine-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = new FormData(event.target);
  const miner = String(form.get("miner") || "").trim();
  try {
    const mined = await api("/mine", "POST", { miner });
    log(`Block #${mined.index} mined by ${miner}`);
    await refreshDashboard();
  } catch (error) {
    log(`Mining failed: ${error.message}`, true);
  }
});

document.getElementById("balance-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = new FormData(event.target);
  const address = String(form.get("address") || "").trim();
  try {
    const result = await api(`/balance/${encodeURIComponent(address)}`);
    balanceOutputEl.textContent = `${result.address}: ${result.balance}`;
    log(`Balance checked for ${address}`);
  } catch (error) {
    log(`Balance check failed: ${error.message}`, true);
  }
});

document.getElementById("save-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = new FormData(event.target);
  const path = String(form.get("path") || "").trim();
  try {
    await api("/save", "POST", { path });
    log(`Saved chain to ${path}`);
  } catch (error) {
    log(`Save failed: ${error.message}`, true);
  }
});

document.getElementById("load-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = new FormData(event.target);
  const path = String(form.get("path") || "").trim();
  try {
    await api("/load", "POST", { path });
    log(`Loaded chain from ${path}`);
    await refreshDashboard();
  } catch (error) {
    log(`Load failed: ${error.message}`, true);
  }
});

document.getElementById("refresh-btn").addEventListener("click", async () => {
  await refreshDashboard();
  log("Dashboard refreshed.");
});

document.getElementById("clear-log-btn").addEventListener("click", () => {
  logEl.innerHTML = "";
});

refreshDashboard().then(() => log("Dashboard ready."));
