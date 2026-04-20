// Cognexa Browser dashboard client.
//
// Wires the chat-style command input to POST /api/commands, renders
// results, and manages the user profile form + execution log panel.

const API = {
  health: "/api/health",
  commands: "/api/commands",
  logs: "/api/logs",
  profiles: "/api/profiles",
};

const chatEl = document.getElementById("chat");
const formEl = document.getElementById("commandForm");
const inputEl = document.getElementById("commandInput");
const runBtn = document.getElementById("runBtn");
const logsEl = document.getElementById("logs");
const healthBadge = document.getElementById("healthBadge");
const profileForm = document.getElementById("profileForm");
const profileStatus = document.getElementById("profileStatus");

const state = {
  profileId: null,
};

function escapeHtml(value) {
  if (value == null) return "";
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function addChatBubble(role, html) {
  const wrapper = document.createElement("div");
  wrapper.className = "flex";
  const bubble = document.createElement("div");
  bubble.className =
    "chat-bubble " +
    (role === "user" ? "chat-bubble-user" : "chat-bubble-assistant");
  bubble.innerHTML = html;
  wrapper.appendChild(bubble);
  chatEl.appendChild(wrapper);
  chatEl.scrollTop = chatEl.scrollHeight;
  return bubble;
}

function renderItems(site, items) {
  if (!items || items.length === 0) {
    return '<p class="text-xs text-slate-400 mt-1">No structured results returned.</p>';
  }
  const rows = items
    .map((it) => {
      if (site === "amazon") {
        const price =
          it.price != null ? `₹${Number(it.price).toLocaleString()}` : "—";
        return `<tr>
          <td><a href="${escapeHtml(it.url)}" target="_blank" rel="noopener">${escapeHtml(it.title)}</a></td>
          <td class="whitespace-nowrap">${price}</td>
        </tr>`;
      }
      if (site === "linkedin") {
        return `<tr>
          <td><a href="${escapeHtml(it.url)}" target="_blank" rel="noopener">${escapeHtml(it.title)}</a></td>
          <td>${escapeHtml(it.company || "")}</td>
          <td>${escapeHtml(it.location || "")}</td>
        </tr>`;
      }
      return `<tr>
        <td><a href="${escapeHtml(it.url)}" target="_blank" rel="noopener">${escapeHtml(it.title)}</a></td>
        <td class="text-slate-400">${escapeHtml(it.snippet || "")}</td>
      </tr>`;
    })
    .join("");

  const headers =
    site === "amazon"
      ? "<th>Product</th><th>Price</th>"
      : site === "linkedin"
      ? "<th>Role</th><th>Company</th><th>Location</th>"
      : "<th>Title</th><th>Snippet</th>";

  return `<table class="result-table"><thead><tr>${headers}</tr></thead><tbody>${rows}</tbody></table>`;
}

function renderAssistant(resp) {
  const { parsed, result } = resp;
  const statusCls = `status-${result.status}`;
  const siteLabel = parsed.site
    ? parsed.site.charAt(0).toUpperCase() + parsed.site.slice(1)
    : "—";
  const dryRun = result.dry_run
    ? ' <span class="status-pill status-skipped">dry-run</span>'
    : "";
  const urlLine = result.url
    ? `<div class="text-xs text-slate-400 mt-1">→ <a class="text-indigo-300 underline" target="_blank" rel="noopener" href="${escapeHtml(result.url)}">${escapeHtml(result.url)}</a></div>`
    : "";

  const header = `
    <div class="flex items-center gap-2 flex-wrap">
      <span class="status-pill ${statusCls}">${escapeHtml(result.status)}</span>
      ${dryRun}
      <span class="text-xs text-slate-400">${escapeHtml(parsed.action)} · ${escapeHtml(siteLabel)} · ${result.duration_ms} ms</span>
    </div>
    <p class="mt-2 text-sm">${escapeHtml(result.message)}</p>
    ${urlLine}
  `;

  const items = renderItems(parsed.site, result.items);
  return header + items;
}

async function runCommand(command) {
  const userBubble = addChatBubble("user", escapeHtml(command));
  userBubble.dataset.raw = command;

  const pending = addChatBubble(
    "assistant",
    '<span class="spinner"></span> <span class="text-sm text-slate-300">Cognexa is driving the browser…</span>'
  );

  runBtn.disabled = true;
  try {
    const res = await fetch(API.commands, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        command,
        user_id: state.profileId,
      }),
    });
    if (!res.ok) {
      const err = await res.text();
      pending.innerHTML = `<span class="status-pill status-error">error</span><p class="mt-2 text-sm">${escapeHtml(err)}</p>`;
      return;
    }
    const data = await res.json();
    pending.innerHTML = renderAssistant(data);
    await loadLogs();
  } catch (err) {
    pending.innerHTML = `<span class="status-pill status-error">error</span><p class="mt-2 text-sm">${escapeHtml(err.message || String(err))}</p>`;
  } finally {
    runBtn.disabled = false;
  }
}

function renderLog(log) {
  const statusCls = `status-${log.status}`;
  const when = new Date(log.created_at).toLocaleString();
  const screenshot = log.screenshot_path
    ? `<a href="${escapeHtml(log.screenshot_path)}" target="_blank" rel="noopener" class="text-indigo-300 underline text-xs">screenshot</a>`
    : "";
  return `
    <div class="log-item">
      <div class="flex items-center justify-between gap-2">
        <span class="status-pill ${statusCls}">${escapeHtml(log.status)}</span>
        <span class="text-[11px] text-slate-500">${escapeHtml(when)}</span>
      </div>
      <p class="mt-1 text-sm">${escapeHtml(log.command)}</p>
      <div class="mt-1 text-xs text-slate-400">
        ${escapeHtml(log.action)} · ${escapeHtml(log.site || "—")} ${screenshot ? "· " + screenshot : ""}
      </div>
    </div>
  `;
}

async function loadLogs() {
  try {
    const res = await fetch(API.logs + "?limit=20");
    if (!res.ok) return;
    const data = await res.json();
    if (data.length === 0) {
      logsEl.innerHTML =
        '<p class="text-xs text-slate-500">No commands have been run yet.</p>';
      return;
    }
    logsEl.innerHTML = data.map(renderLog).join("");
  } catch (err) {
    logsEl.innerHTML = `<p class="text-xs text-red-400">Failed to load logs: ${escapeHtml(err.message)}</p>`;
  }
}

async function loadHealth() {
  try {
    const res = await fetch(API.health);
    if (res.ok) {
      healthBadge.innerHTML =
        '<span class="w-1.5 h-1.5 rounded-full bg-emerald-400"></span> backend online';
    } else {
      throw new Error("bad status");
    }
  } catch (_err) {
    healthBadge.innerHTML =
      '<span class="w-1.5 h-1.5 rounded-full bg-rose-500"></span> backend offline';
  }
}

async function loadLatestProfile() {
  try {
    const res = await fetch(API.profiles);
    if (!res.ok) return;
    const data = await res.json();
    if (data.length > 0) {
      const p = data[0];
      state.profileId = p.id;
      document.getElementById("profileName").value = p.name;
      document.getElementById("profileEmail").value = p.email;
      document.getElementById("profilePhone").value = p.phone || "";
      profileStatus.textContent = `Loaded profile #${p.id}.`;
    }
  } catch (_err) {
    /* ignore */
  }
}

profileForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  profileStatus.textContent = "Saving…";
  const payload = {
    name: document.getElementById("profileName").value.trim(),
    email: document.getElementById("profileEmail").value.trim(),
    phone: document.getElementById("profilePhone").value.trim() || null,
  };
  try {
    const res = await fetch(API.profiles, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (res.status === 409) {
      profileStatus.textContent =
        "A profile with this email already exists. Using the existing one.";
      await loadLatestProfile();
      return;
    }
    if (!res.ok) {
      profileStatus.textContent = "Failed to save: " + (await res.text());
      return;
    }
    const profile = await res.json();
    state.profileId = profile.id;
    profileStatus.textContent = `Saved profile #${profile.id}.`;

    const fileInput = document.getElementById("profileResume");
    if (fileInput.files && fileInput.files[0]) {
      const fd = new FormData();
      fd.append("file", fileInput.files[0]);
      const upload = await fetch(`${API.profiles}/${profile.id}/resume`, {
        method: "POST",
        body: fd,
      });
      if (upload.ok) {
        profileStatus.textContent += " Resume uploaded.";
      } else {
        profileStatus.textContent += " Resume upload failed.";
      }
    }
  } catch (err) {
    profileStatus.textContent = "Error: " + err.message;
  }
});

formEl.addEventListener("submit", (e) => {
  e.preventDefault();
  const value = inputEl.value.trim();
  if (!value) return;
  inputEl.value = "";
  runCommand(value);
});

inputEl.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    formEl.requestSubmit();
  }
});

document.querySelectorAll(".example-chip").forEach((btn) => {
  btn.addEventListener("click", () => {
    inputEl.value = btn.dataset.example;
    inputEl.focus();
  });
});

document.getElementById("refreshLogs").addEventListener("click", loadLogs);

(async function init() {
  addChatBubble(
    "assistant",
    'Hi! I\'m Cognexa. Try <span class="text-indigo-300">"find cheapest laptop under 50000"</span> or <span class="text-indigo-300">"search data science internships on LinkedIn"</span>.'
  );
  await Promise.all([loadHealth(), loadLogs(), loadLatestProfile()]);
})();
