/* WorkspaceDeck Property Inspector Controller (zero dependencies) */

let ws = null;
let piUUID = null;
let actionUUID = null;
let actionContext = null;

let actionSettings = {};
let globalSettings = {
  auto_switch: true,
  return_on_leave: false,
  debounce_ms: 250,
  require_browser: true,
  decks_off: [],
  installed_decks: [],
};
let connectedDevices = [];

const DEVICE_LABELS = {
  0: "Stream Deck MK.2 / Classic",
  1: "Stream Deck Mini",
  2: "Stream Deck XL",
  7: "Stream Deck +",
  9: "Stream Deck Neo",
};

function send(obj) {
  if (ws && ws.readyState === WebSocket.OPEN) {
    ws.send(JSON.stringify(obj));
  }
}

function saveGlobal() {
  send({
    event: "setGlobalSettings",
    context: piUUID,
    payload: globalSettings,
  });
}

function saveActionSettings() {
  send({
    event: "setSettings",
    context: piUUID,
    payload: actionSettings,
  });
}

function renderGlobalForm() {
  document.getElementById("autoSwitch").checked = globalSettings.auto_switch !== false;
  document.getElementById("returnOnLeave").checked = !!globalSettings.return_on_leave;
  document.getElementById("requireBrowser").checked = globalSettings.require_browser !== false;
  document.getElementById("debounceMs").value = Number(globalSettings.debounce_ms ?? 250);

  const modeBadge = document.getElementById("modeBadge");
  if (globalSettings.auto_switch !== false) {
    modeBadge.textContent = "AUTO ON";
    modeBadge.className = "pill";
  } else {
    modeBadge.textContent = "PAUSED";
    modeBadge.className = "pill paused";
  }
  renderDecks();
}

function renderActionForm() {
  const card = document.getElementById("appJumpCard");
  if (actionUUID === "io.github.prgrow.workspacedeck.app-tab") {
    card.classList.remove("hidden");
    document.getElementById("targetApp").value = actionSettings.target_app || "sheets";
    document.getElementById("pageOffset").value = Number(actionSettings.page_offset || 0);
    document.getElementById("keepStaticIcon").checked = !!actionSettings.keep_static_icon;
  } else {
    card.classList.add("hidden");
  }
}

function renderDecks() {
  const container = document.getElementById("deckList");
  const supported = connectedDevices.filter((d) => DEVICE_LABELS[d.type] !== undefined);
  if (supported.length === 0) {
    container.innerHTML = '<span class="hint">No supported Stream Deck detected yet.</span>';
    return;
  }
  const offSet = new Set(globalSettings.decks_off || []);
  container.innerHTML = "";
  for (const dev of supported) {
    const label = document.createElement("label");
    label.className = "check";
    const cb = document.createElement("input");
    cb.type = "checkbox";
    cb.checked = !offSet.has(dev.id);
    cb.addEventListener("change", () => {
      const next = new Set(globalSettings.decks_off || []);
      if (cb.checked) next.delete(dev.id);
      else next.add(dev.id);
      globalSettings.decks_off = [...next];
      saveGlobal();
    });
    const span = document.createElement("span");
    span.textContent = `${dev.name || DEVICE_LABELS[dev.type]} (${DEVICE_LABELS[dev.type]})`;
    label.appendChild(cb);
    label.appendChild(span);
    container.appendChild(label);
  }
}

function updateLiveStatus(payload) {
  if (!payload) return;
  const badge = document.getElementById("detectedBadge");
  if (payload.detectedApp) {
    badge.textContent = payload.detectedAppName || payload.detectedApp;
    badge.className = "pill";
  } else {
    badge.textContent = "None (Idle)";
    badge.className = "pill idle";
  }

  const winEl = document.getElementById("windowTitle");
  const lw = payload.lastWindow || {};
  const desc = lw.title ? `${lw.process ? lw.process + " — " : ""}${lw.title}` : "Waiting for browser window...";
  winEl.textContent = desc;
  winEl.title = desc;

  if (Array.isArray(payload.devices)) {
    connectedDevices = payload.devices;
    renderDecks();
  }
}

function wireEvents() {
  document.getElementById("autoSwitch").addEventListener("change", (e) => {
    globalSettings.auto_switch = e.target.checked;
    saveGlobal();
    renderGlobalForm();
  });
  document.getElementById("returnOnLeave").addEventListener("change", (e) => {
    globalSettings.return_on_leave = e.target.checked;
    saveGlobal();
  });
  document.getElementById("requireBrowser").addEventListener("change", (e) => {
    globalSettings.require_browser = e.target.checked;
    saveGlobal();
  });
  document.getElementById("debounceMs").addEventListener("change", (e) => {
    const val = Math.max(0, Math.min(2000, parseInt(e.target.value, 10) || 0));
    globalSettings.debounce_ms = val;
    e.target.value = val;
    saveGlobal();
  });

  document.getElementById("targetApp").addEventListener("change", (e) => {
    actionSettings.target_app = e.target.value;
    saveActionSettings();
  });
  document.getElementById("pageOffset").addEventListener("change", (e) => {
    actionSettings.page_offset = Math.max(0, Math.min(3, parseInt(e.target.value, 10) || 0));
    saveActionSettings();
  });
  document.getElementById("keepStaticIcon").addEventListener("change", (e) => {
    actionSettings.keep_static_icon = e.target.checked;
    saveActionSettings();
  });

  document.getElementById("installBtn").addEventListener("click", () => {
    send({
      event: "sendToPlugin",
      action: actionUUID,
      context: piUUID,
      payload: { install_profiles: true },
    });
  });

  document.querySelectorAll(".app-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      send({
        event: "sendToPlugin",
        action: actionUUID,
        context: piUUID,
        payload: { test_switch_app: btn.dataset.app },
      });
    });
  });
}

window.connectElgatoStreamDeckSocket = function (
  inPort,
  inPropertyInspectorUUID,
  inRegisterEvent,
  inInfo,
  inActionInfo
) {
  piUUID = inPropertyInspectorUUID;
  try {
    const info = JSON.parse(inInfo);
    if (Array.isArray(info.devices)) connectedDevices = info.devices;
  } catch {}
  try {
    const act = JSON.parse(inActionInfo);
    actionUUID = act.action;
    actionContext = act.context;
    actionSettings = (act.payload && act.payload.settings) || {};
  } catch {}

  renderActionForm();
  renderGlobalForm();

  ws = new WebSocket(`ws://127.0.0.1:${inPort}`);
  ws.addEventListener("open", () => {
    send({ event: inRegisterEvent, uuid: piUUID });
    send({ event: "getGlobalSettings", context: piUUID });
    send({ event: "getSettings", context: piUUID });
  });
  ws.addEventListener("message", (evt) => {
    let msg;
    try { msg = JSON.parse(evt.data); } catch { return; }
    if (msg.event === "didReceiveGlobalSettings") {
      globalSettings = { ...globalSettings, ...((msg.payload && msg.payload.settings) || {}) };
      renderGlobalForm();
    } else if (msg.event === "didReceiveSettings") {
      actionSettings = (msg.payload && msg.payload.settings) || {};
      renderActionForm();
    } else if (msg.event === "sendToPropertyInspector") {
      updateLiveStatus(msg.payload);
    }
  });
};

document.addEventListener("DOMContentLoaded", wireEvents);
