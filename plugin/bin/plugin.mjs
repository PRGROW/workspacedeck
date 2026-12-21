/**
 * WorkspaceDeck — Auto-Switching Google Workspace Stream Deck Plugin (Node.js 24, zero deps).
 *
 * Watches the active browser window title locally (Win32 SetWinEventHook helper on Windows,
 * lightweight JXA/osascript watcher on macOS) and automatically flips every connected
 * Stream Deck (XL, MK.2, +, Neo, Mini) to the matching Google Workspace app page.
 */

import { spawn } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

import { renderAppJumpKey, renderStatusKey } from "./icons.mjs";
import { WORKSPACE_APPS, matchWorkspaceApp } from "./matcher.mjs";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const IS_MAC = process.platform === "darwin";
const OS_TAG = IS_MAC ? "macOS" : "Windows";

// Stream Deck deviceType integer -> logical device key & bundled profile name
const DEVICE_TYPE_MAP = {
  0: { id: "mk2",  profile: `profiles/WorkspaceDeck MK2 (${OS_TAG})` },
  1: { id: "mini", profile: `profiles/WorkspaceDeck Mini (${OS_TAG})` },
  2: { id: "xl",   profile: `profiles/WorkspaceDeck XL (${OS_TAG})` },
  7: { id: "plus", profile: `profiles/WorkspaceDeck Plus (${OS_TAG})` },
  9: { id: "neo",  profile: `profiles/WorkspaceDeck Neo (${OS_TAG})` },
};

// Zero-based landing page index per app inside each unified device profile
// Loaded from bundled page-map.json generated alongside the profiles
const PAGE_MAP = JSON.parse(
  fs.readFileSync(path.join(__dirname, "page-map.json"), "utf8")
);

const DEFAULT_GLOBAL_SETTINGS = {
  auto_switch: true,
  return_on_leave: false,
  debounce_ms: 250,
  require_browser: true,
  decks_off: [],
  installed_decks: [],
};

// Parse Stream Deck launch args: -port N -pluginUUID U -registerEvent E -info JSON
function parseArgs(argv) {
  const args = {};
  for (let i = 2; i < argv.length - 1; i += 2) {
    args[argv[i].replace(/^-+/, "")] = argv[i + 1];
  }
  return args;
}

const cli = parseArgs(process.argv);
const PORT = cli.port;
const PLUGIN_UUID = cli.pluginUUID;
const REGISTER_EVENT = cli.registerEvent;
const INFO = cli.info ? JSON.parse(cli.info) : {};

let ws = null;
let globalSettings = { ...DEFAULT_GLOBAL_SETTINGS };
let globalSettingsLoaded = false;

// Connected Stream Deck devices: deviceId -> { id, name, type }
const devices = new Map();
if (Array.isArray(INFO.devices)) {
  for (const d of INFO.devices) {
    if (d && d.id) devices.set(d.id, d);
  }
}

// Active key instances for live visual updates
// context -> { action, device, settings }
const activeKeys = new Map();
let activePiContext = null;

// Watcher & auto-switch state
let watcherProc = null;
let debounceTimer = null;
let lastWindowInfo = { process: "", title: "", url: "" };
let detectedApp = null;         // Currently detected Workspace app (or null)
let switchedApp = null;         // Last app we actually switched the decks to
let isInWorkspaceProfile = false;

function log(msg) {
  const ts = new Date().toISOString();
  console.log(`[WorkspaceDeck ${ts}] ${msg}`);
}

function send(obj) {
  if (ws && ws.readyState === WebSocket.OPEN) {
    ws.send(JSON.stringify(obj));
  }
}

function saveGlobalSettings() {
  send({
    event: "setGlobalSettings",
    context: PLUGIN_UUID,
    payload: globalSettings,
  });
}

function pushPiStatus() {
  if (!activePiContext) return;
  const ctxMeta = activeKeys.get(activePiContext);
  send({
    event: "sendToPropertyInspector",
    action: ctxMeta ? ctxMeta.action : "io.github.prgrow.workspacedeck.auto-switch",
    context: activePiContext,
    payload: {
      detectedApp,
      detectedAppName: detectedApp ? WORKSPACE_APPS[detectedApp].name : "None (Idle)",
      lastWindow: lastWindowInfo,
      autoSwitch: globalSettings.auto_switch,
      devices: [...devices.values()],
      osTag: OS_TAG,
    },
  });
}

function refreshAllKeys() {
  for (const [context, meta] of activeKeys.entries()) {
    if (meta.action === "io.github.prgrow.workspacedeck.auto-switch") {
      const img = renderStatusKey({
        activeApp: detectedApp,
        autoSwitch: globalSettings.auto_switch,
      });
      send({ event: "setImage", context, payload: { image: img, target: 0 } });
    } else if (meta.action === "io.github.prgrow.workspacedeck.app-tab") {
      if (meta.settings && meta.settings.keep_static_icon) continue;
      const targetApp = (meta.settings && meta.settings.target_app) || "sheets";
      const img = renderAppJumpKey({
        targetApp,
        isActive: detectedApp === targetApp,
      });
      send({ event: "setImage", context, payload: { image: img, target: 0 } });
    }
  }
  pushPiStatus();
}

function switchDeviceToApp(deviceId, appId, pageOffset = 0) {
  const dev = devices.get(deviceId);
  if (!dev) return;
  const spec = DEVICE_TYPE_MAP[dev.type];
  if (!spec) return;

  const pageMapForDev = PAGE_MAP[spec.id];
  if (!pageMapForDev || pageMapForDev[appId] === undefined) return;
  const pageIdx = pageMapForDev[appId] + pageOffset;

  send({
    event: "switchToProfile",
    context: PLUGIN_UUID,
    device: deviceId,
    payload: {
      profile: spec.profile,
      page: pageIdx,
    },
  });
}

function popDeviceProfile(deviceId) {
  send({
    event: "switchToProfile",
    context: PLUGIN_UUID,
    device: deviceId,
    payload: {},
  });
}

function installProfilesForAllDevices() {
  const installed = new Set(globalSettings.installed_decks || []);
  for (const [deviceId, dev] of devices.entries()) {
    const spec = DEVICE_TYPE_MAP[dev.type];
    if (!spec) continue;
    log(`Requesting profile install '${spec.profile}' for device ${deviceId} (${spec.id})`);
    switchDeviceToApp(deviceId, "sheets", 0);
    installed.add(deviceId);
  }
  globalSettings.installed_decks = [...installed];
  saveGlobalSettings();
}

function applyDetectedApp(nextApp) {
  detectedApp = nextApp;
  refreshAllKeys();

  if (!globalSettings.auto_switch) return;

  const decksOff = new Set(globalSettings.decks_off || []);

  if (nextApp) {
    // Only switch when transitioning to a DIFFERENT Workspace app (or returning to Workspace after leaving),
    // so manually flipping to Page 2 of Sheets never gets overwritten while still on a Sheets tab!
    if (nextApp !== switchedApp || !isInWorkspaceProfile) {
      switchedApp = nextApp;
      isInWorkspaceProfile = true;
      for (const [deviceId, dev] of devices.entries()) {
        if (decksOff.has(deviceId)) continue;
        if (!DEVICE_TYPE_MAP[dev.type]) continue;
        switchDeviceToApp(deviceId, nextApp, 0);
      }
      log(`Auto-switched to ${nextApp} (title="${lastWindowInfo.title}")`);
    }
  } else {
    // Ignore focusing the Stream Deck app itself so users can inspect/edit WorkspaceDeck without losing state
    const procLower = (lastWindowInfo.process || "").toLowerCase().replace(/\.exe$/, "");
    if (procLower === "streamdeck" || procLower === "elgato stream deck") return;

    // Clear switchedApp on leaving Workspace so returning to the same app later re-activates WorkspaceDeck
    switchedApp = null;
    if (globalSettings.return_on_leave && isInWorkspaceProfile) {
      isInWorkspaceProfile = false;
      for (const [deviceId, dev] of devices.entries()) {
        if (decksOff.has(deviceId)) continue;
        if (!DEVICE_TYPE_MAP[dev.type]) continue;
        popDeviceProfile(deviceId);
      }
      log(`Returned to previous profile (left Google Workspace)`);
    }
  }
}

function onForegroundWindow(info) {
  lastWindowInfo = {
    process: info.process || "",
    title: info.title || "",
    url: info.url || "",
  };
  const nextApp = matchWorkspaceApp(lastWindowInfo, {
    requireBrowser: globalSettings.require_browser !== false,
  });

  if (debounceTimer) clearTimeout(debounceTimer);
  const delay = Math.max(0, Number(globalSettings.debounce_ms ?? 250));
  debounceTimer = setTimeout(() => applyDetectedApp(nextApp), delay);
}

function startWindowsWatcher() {
  const exePath = path.join(__dirname, "win-watcher.exe");
  if (!fs.existsSync(exePath)) {
    log(`ERROR: Missing ${exePath}`);
    return;
  }
  watcherProc = spawn(exePath, [], { windowsHide: true, stdio: ["ignore", "pipe", "pipe"] });
  let buffer = "";
  watcherProc.stdout.setEncoding("utf8");
  watcherProc.stdout.on("data", (chunk) => {
    buffer += chunk;
    let idx;
    while ((idx = buffer.indexOf("\n")) !== -1) {
      const line = buffer.slice(0, idx).trim();
      buffer = buffer.slice(idx + 1);
      if (!line) continue;
      try {
        onForegroundWindow(JSON.parse(line));
      } catch {
        // Ignore partial or malformed lines
      }
    }
  });
  watcherProc.stderr.on("data", (d) => log(`watcher stderr: ${d.toString().trim()}`));
  watcherProc.on("exit", (code) => {
    log(`win-watcher exited (code=${code}); restarting in 3s`);
    watcherProc = null;
    setTimeout(startWatcher, 3000);
  });
}

function startMacWatcher() {
  // Lightweight JXA loop querying frontmost app + window title + active Chromium/Safari tab URL
  const jxa = `
    const se = Application("System Events");
    const front = se.applicationProcesses.whose({ frontmost: true })[0];
    const name = front ? front.name() : "";
    let title = "";
    let url = "";
    try {
      const win = front.windows[0];
      if (win) title = win.name() || "";
    } catch (e) {}
    try {
      if (["Google Chrome", "Microsoft Edge", "Brave Browser", "Arc", "Vivaldi"].includes(name)) {
        const app = Application(name);
        const w = app.windows[0];
        if (w) {
          const t = w.activeTab();
          if (t) { title = t.title() || title; url = t.url() || ""; }
        }
      } else if (name === "Safari") {
        const app = Application("Safari");
        const w = app.windows[0];
        if (w && w.currentTab) {
          title = w.currentTab.name() || title;
          url = w.currentTab.url() || "";
        }
      }
    } catch (e) {}
    JSON.stringify({ process: name, title: title, url: url });
  `;

  const poll = () => {
    const p = spawn("osascript", ["-l", "JavaScript", "-e", jxa], { stdio: ["ignore", "pipe", "ignore"] });
    let out = "";
    p.stdout.on("data", (c) => { out += c.toString("utf8"); });
    p.on("close", () => {
      const trimmed = out.trim();
      if (trimmed) {
        try {
          const parsed = JSON.parse(trimmed);
          if (
            parsed.process !== lastWindowInfo.process ||
            parsed.title !== lastWindowInfo.title ||
            parsed.url !== lastWindowInfo.url
          ) {
            onForegroundWindow(parsed);
          }
        } catch {}
      }
      setTimeout(poll, 450);
    });
  };
  poll();
}

function startWatcher() {
  if (watcherProc) return;
  if (IS_MAC) {
    startMacWatcher();
  } else {
    startWindowsWatcher();
  }
}

function handleMessage(msg) {
  switch (msg.event) {
    case "didReceiveGlobalSettings": {
      const incoming = (msg.payload && msg.payload.settings) || {};
      globalSettings = { ...DEFAULT_GLOBAL_SETTINGS, ...incoming };
      const firstLoad = !globalSettingsLoaded;
      globalSettingsLoaded = true;
      refreshAllKeys();
      if (firstLoad) {
        // Auto-install profile for any newly connected supported deck on first startup
        const installed = new Set(globalSettings.installed_decks || []);
        const missing = [...devices.keys()].filter(
          (id) => !installed.has(id) && DEVICE_TYPE_MAP[devices.get(id).type]
        );
        if (missing.length > 0) {
          for (const id of missing) {
            switchDeviceToApp(id, "sheets", 0);
            installed.add(id);
          }
          globalSettings.installed_decks = [...installed];
          saveGlobalSettings();
        }
      }
      break;
    }

    case "deviceDidConnect": {
      if (msg.device && msg.deviceInfo) {
        devices.set(msg.device, { id: msg.device, ...msg.deviceInfo });
        if (globalSettingsLoaded) {
          const installed = new Set(globalSettings.installed_decks || []);
          if (!installed.has(msg.device) && DEVICE_TYPE_MAP[msg.deviceInfo.type]) {
            switchDeviceToApp(msg.device, detectedApp || "sheets", 0);
            installed.add(msg.device);
            globalSettings.installed_decks = [...installed];
            saveGlobalSettings();
          }
        }
        pushPiStatus();
      }
      break;
    }

    case "deviceDidDisconnect": {
      if (msg.device) {
        devices.delete(msg.device);
        pushPiStatus();
      }
      break;
    }

    case "willAppear": {
      activeKeys.set(msg.context, {
        action: msg.action,
        device: msg.device,
        settings: (msg.payload && msg.payload.settings) || {},
      });
      refreshAllKeys();
      break;
    }

    case "willDisappear": {
      activeKeys.delete(msg.context);
      break;
    }

    case "didReceiveSettings": {
      const existing = activeKeys.get(msg.context);
      if (existing) {
        existing.settings = (msg.payload && msg.payload.settings) || {};
        refreshAllKeys();
      }
      break;
    }

    case "keyDown": {
      if (msg.action === "io.github.prgrow.workspacedeck.auto-switch") {
        globalSettings.auto_switch = !globalSettings.auto_switch;
        saveGlobalSettings();
        refreshAllKeys();
        if (globalSettings.auto_switch && detectedApp) {
          switchedApp = null; // Force immediate re-sync
          applyDetectedApp(detectedApp);
        }
      } else if (msg.action === "io.github.prgrow.workspacedeck.app-tab") {
        const s = (msg.payload && msg.payload.settings) || {};
        const targetApp = s.target_app || "sheets";
        const pageOffset = Number(s.page_offset || 0);
        switchedApp = targetApp;
        isInWorkspaceProfile = true;
        switchDeviceToApp(msg.device, targetApp, pageOffset);
      }
      break;
    }

    case "propertyInspectorDidAppear": {
      activePiContext = msg.context;
      pushPiStatus();
      break;
    }

    case "propertyInspectorDidDisappear": {
      if (activePiContext === msg.context) activePiContext = null;
      break;
    }

    case "sendToPlugin": {
      const p = msg.payload || {};
      if (p.install_profiles) {
        installProfilesForAllDevices();
      } else if (p.test_switch_app) {
        for (const deviceId of devices.keys()) {
          switchDeviceToApp(deviceId, p.test_switch_app, 0);
        }
      }
      break;
    }

    default:
      break;
  }
}

function connect() {
  if (!PORT || !PLUGIN_UUID || !REGISTER_EVENT) {
    console.error("WorkspaceDeck must be launched by Elgato Stream Deck.");
    process.exit(1);
  }
  ws = new WebSocket(`ws://127.0.0.1:${PORT}`);

  ws.addEventListener("open", () => {
    log(`Connected to Stream Deck on port ${PORT} (${OS_TAG})`);
    send({ event: REGISTER_EVENT, uuid: PLUGIN_UUID });
    send({ event: "getGlobalSettings", context: PLUGIN_UUID });
    startWatcher();
  });

  ws.addEventListener("message", (evt) => {
    try {
      handleMessage(JSON.parse(evt.data));
    } catch (err) {
      log(`Message parse error: ${err.message}`);
    }
  });

  ws.addEventListener("close", () => {
    log("Disconnected from Stream Deck; shutting down.");
    if (watcherProc) {
      try { watcherProc.kill(); } catch {}
    }
    process.exit(0);
  });

  ws.addEventListener("error", (err) => {
    log(`WebSocket error: ${err.message || err}`);
  });
}

connect();
