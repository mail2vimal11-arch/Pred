/* Rudra operator console — vanilla JS, fetch + EventSource. */
"use strict";

const $ = (sel) => document.querySelector(sel);
const state = { key: "", modules: [] };

async function api(path, body, method) {
  const opt = { method: method || (body ? "POST" : "GET"),
                headers: { "X-Rudra-Key": state.key,
                           "Content-Type": "application/json" } };
  if (body) opt.body = JSON.stringify(body);
  const r = await fetch(path, opt);
  if (r.status === 401) throw new Error("401 — bad operator key");
  if (!r.ok) {
    let msg = r.status;
    try { msg = (await r.json()).detail || msg; } catch (_) {}
    throw new Error(String(msg));
  }
  return r.json();
}

function ts(ms) {
  return new Date(ms).toLocaleTimeString([], { hour12: false });
}
function esc(s) {
  return String(s).replace(/[&<>"]/g,
    (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
}
function setPill(el, text, cls) {
  el.textContent = text;
  el.className = "pill" + (cls ? " " + cls : "");
}

async function checkHealth() {
  try {
    const h = await fetch("/api/health").then((r) => r.json());
    setPill($("#health"), "core ok v" + h.version, "ok");
    return true;
  } catch (_) {
    setPill($("#health"), "core down", "bad");
    return false;
  }
}

/* ------------------------------------------------------------------ */
/* agents                                                             */
/* ------------------------------------------------------------------ */

async function loadAgents() {
  const agents = await api("/api/agents");
  const tbody = $("#agents tbody");
  tbody.innerHTML = "";
  for (const a of agents) {
    const dev = a.device || {};
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td class="id">${esc(a.id)}</td>
      <td>${esc(a.label || "")}</td>
      <td>${esc(a.platform || "")}</td>
      <td class="status ${esc(a.status)}">${esc(a.status)}</td>
      <td>${esc([dev.os, dev.os_version].filter(Boolean).join(" "))}</td>
      <td>${a.last_seen ? ts(a.last_seen) : "—"}</td>
      <td><button class="ghost" data-revoke="${esc(a.id)}"
          data-label="${esc(a.label || a.id)}">revoke</button></td>`;
    tbody.appendChild(tr);
  }
  const sel = $("#d-agent");
  const cur = sel.value;
  sel.innerHTML = agents.map((a) =>
    `<option value="${esc(a.id)}">${esc(a.label || a.id)} (${a.status})</option>`
  ).join("");
  if ([...sel.options].some((o) => o.value === cur)) sel.value = cur;
}

/* ------------------------------------------------------------------ */
/* tasks                                                              */
/* ------------------------------------------------------------------ */

async function loadTasks() {
  const tasks = await api("/api/tasks");
  const tbody = $("#tasks tbody");
  tbody.innerHTML = "";
  for (const t of tasks) {
    const tr = document.createElement("tr");
    let art = "—";
    if (t.artifact_id) {
      art = `<a href="/api/artifacts/${esc(t.artifact_id)}"
               data-key="${esc(state.key)}">download</a>`;
    }
    tr.innerHTML = `
      <td class="id">${esc(t.id)}</td>
      <td class="id">${esc(t.agent_id)}</td>
      <td>${esc(t.module)}</td>
      <td class="status ${esc(t.status)}">${esc(t.status)}</td>
      <td>${esc(t.result_code || "")}</td>
      <td>${ts(t.created_at)}</td>
      <td>${art}</td>`;
    tbody.appendChild(tr);
  }
}

async function loadModules() {
  state.modules = await api("/api/modules");
  $("#d-module").innerHTML = state.modules
    .map((m) => `<option value="${esc(m.name)}">${esc(m.name)}</option>`)
    .join("");
  moduleDesc();
}

function moduleDesc() {
  const m = state.modules.find((x) => x.name === $("#d-module").value);
  $("#d-desc").textContent = m ?
    `${m.description} — risk: ${m.risk}` : "";
  if (m && m.params && Object.keys(m.params).length) {
    $("#d-params").value = JSON.stringify(
      Object.fromEntries(Object.entries(m.params)
        .map(([k, v]) => [k, v.default !== undefined ? v.default : null])),
      null, 2);
  } else {
    $("#d-params").value = "{}";
  }
}

/* ------------------------------------------------------------------ */
/* events (SSE)                                                       */
/* ------------------------------------------------------------------ */

let es = null;
function connectStream() {
  if (es) es.close();
  es = new EventSource("/api/events/stream?key=" +
                       encodeURIComponent(state.key));
  es.onopen = () => setPill($("#stream"), "stream live", "ok");
  es.onerror = () => setPill($("#stream"), "stream down", "bad");
  es.onmessage = (ev) => {
    let row;
    try { row = JSON.parse(ev.data); } catch (_) { return; }
    const li = document.createElement("li");
    li.innerHTML = `<span class="ts">${ts(row.ts)}</span>` +
      `<b>${esc(row.event)}</b> ${esc(row.agent_id || "")} ` +
      `<span class="hint">${esc(row.detail || "")}</span>`;
    const ul = $("#events");
    ul.prepend(li);
    while (ul.children.length > 200) ul.lastChild.remove();
  };
}

/* ------------------------------------------------------------------ */
/* wiring                                                             */
/* ------------------------------------------------------------------ */

function bind() {
  $("#connect").onclick = async () => {
    state.key = $("#key").value.trim();
    localStorage.rudra_key = state.key;
    try {
      await checkHealth();
      await loadModules();
      await loadAgents();
      await loadTasks();
      $("#dash").hidden = false;
      connectStream();
    } catch (e) {
      alert("connect failed: " + e.message);
    }
  };

  $("#refresh-agents").onclick = () =>
    loadAgents().catch((e) => alert(e.message));
  $("#refresh-tasks").onclick = () =>
    loadTasks().catch((e) => alert(e.message));
  $("#d-module").onchange = moduleDesc;

  $("#new-agent").onclick = async () => {
    const label = prompt("agent label", "agent-" +
      Math.random().toString(36).slice(2, 6));
    if (label === null) return;
    const a = await api("/api/agents", { label, platform: "python" })
      .catch((e) => { alert(e.message); return; });
    alert("agent provisioned\n\nid: " + a.agent_id +
          "\nkey: " + a.agent_key);
    loadAgents();
  };

  $("#new-link").onclick = async () => {
    const sel = $("#d-agent");
    if (!sel.value) { alert("no agent selected"); return; }
    const label = prompt("link label", "stager");
    if (label === null) return;
    const link = await api("/api/links",
      { label, agent_id: sel.value }).catch((e) => {
        alert(e.message); return;
      });
    if (!link) return;
    $("#stager-url").value = link.url;
    $("#stager-box").hidden = false;
  };

  $("#copy-link").onclick = async () => {
    await navigator.clipboard.writeText($("#stager-url").value);
  };
  $("#dismiss-link").onclick = () => { $("#stager-box").hidden = true; };

  $("#dispatch").onclick = async () => {
    const params = JSON.parse($("#d-params").value || "{}");
    const t = await api("/api/agents/" + $("#d-agent").value + "/tasks",
      { module: $("#d-module").value, params })
      .catch((e) => { alert(e.message); return; });
    if (!t) return;
    loadTasks();
  };

  document.body.addEventListener("click", async (ev) => {
    const btn = ev.target.closest("[data-revoke]");
    if (btn) {
      if (!confirm(`revoke agent ${btn.dataset.label}?`)) return;
      await api("/api/agents/" + btn.dataset.revoke, null, "DELETE")
        .catch((e) => alert(e.message));
      loadAgents();
    }
    const a = ev.target.closest("a[data-key]");
    if (a && a.href.includes("/api/artifacts/")) {
      ev.preventDefault();
      const r = await fetch(a.href,
        { headers: { "X-Rudra-Key": a.dataset.key } });
      if (!r.ok) { alert("download failed: " + r.status); return; }
      const blob = await r.blob();
      const name = r.headers.get("X-Artifact-Name") || "artifact";
      const url = URL.createObjectURL(blob);
      const dl = document.createElement("a");
      dl.href = url; dl.download = name;
      dl.click();
      URL.revokeObjectURL(url);
    }
  });
}

/* boot */
(async () => {
  bind();
  await checkHealth();
  const saved = localStorage.rudra_key || "";
  $("#key").value = saved;
  if (saved) $("#connect").click();
})();
