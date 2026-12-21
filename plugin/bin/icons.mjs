/**
 * Dynamic dark-glass SVG key renderers for live WorkspaceDeck plugin actions.
 * Stream Deck natively renders SVG data URIs (`data:image/svg+xml,...`) crisp at 144x144.
 */

import { WORKSPACE_APPS } from "./matcher.mjs";

function escXml(str) {
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function toDataUri(svg) {
  return "data:image/svg+xml;base64," + Buffer.from(svg, "utf8").toString("base64");
}

export function renderStatusKey({ activeApp, autoSwitch }) {
  const appMeta = activeApp ? WORKSPACE_APPS[activeApp] : null;
  const accent = !autoSwitch ? "#f59e0b" : (appMeta ? appMeta.color : "#64748b");
  const modeLabel = autoSwitch ? "AUTO" : "PAUSED";
  const mainLabel = appMeta ? appMeta.short : "IDLE";
  const pillFill = !autoSwitch ? "#33240d" : (appMeta ? "#10241d" : "#18212c");
  const subLabel = autoSwitch ? (appMeta ? "Workspace" : "Waiting") : "Tap Resume";

  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="144" height="144" viewBox="0 0 144 144">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#161c22"/>
      <stop offset="100%" stop-color="#0c1015"/>
    </linearGradient>
  </defs>
  <rect width="144" height="144" fill="url(#bg)"/>
  <rect x="5" y="5" width="134" height="134" rx="16" fill="none" stroke="${accent}" stroke-opacity="0.45" stroke-width="2.5"/>
  <rect x="44" y="11" width="56" height="5" rx="2.5" fill="${accent}"/>
  <rect x="34" y="25" width="76" height="22" rx="11" fill="${pillFill}" stroke="${accent}" stroke-width="1.8"/>
  <text x="72" y="40" text-anchor="middle" font-family="Segoe UI, Arial, sans-serif" font-size="12" font-weight="800" letter-spacing="1.2" fill="${accent}">${escXml(modeLabel)}</text>
  <text x="72" y="83" text-anchor="middle" font-family="Segoe UI, Arial, sans-serif" font-size="${mainLabel.length > 6 ? 19 : 23}" font-weight="800" fill="#f4f8fc">${escXml(mainLabel)}</text>
  <text x="72" y="118" text-anchor="middle" font-family="Segoe UI, Arial, sans-serif" font-size="14" font-weight="700" fill="#94a3b8">${escXml(subLabel)}</text>
</svg>`;
  return toDataUri(svg);
}

export function renderAppJumpKey({ targetApp, isActive }) {
  const meta = WORKSPACE_APPS[targetApp] || WORKSPACE_APPS.sheets;
  const accent = meta.color;
  const stroke = isActive ? accent : "#2c3844";
  const strokeW = isActive ? "3.5" : "2";
  const badgeOpacity = isActive ? "0.26" : "0.10";
  const statusText = isActive ? "ACTIVE" : "JUMP";

  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="144" height="144" viewBox="0 0 144 144">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#161c22"/>
      <stop offset="100%" stop-color="#0c1015"/>
    </linearGradient>
  </defs>
  <rect width="144" height="144" fill="url(#bg)"/>
  <rect x="5" y="5" width="134" height="134" rx="16" fill="none" stroke="${stroke}" stroke-width="${strokeW}"/>
  <rect x="44" y="11" width="56" height="5" rx="2.5" fill="${accent}"/>
  <rect x="22" y="34" width="100" height="44" rx="11" fill="${accent}" fill-opacity="${badgeOpacity}" stroke="${accent}" stroke-width="2.5"/>
  <text x="72" y="63" text-anchor="middle" font-family="Segoe UI, Arial, sans-serif" font-size="${meta.short.length > 6 ? 16 : 20}" font-weight="800" fill="#f8fafc">${escXml(meta.short)}</text>
  <text x="72" y="116" text-anchor="middle" font-family="Segoe UI, Arial, sans-serif" font-size="14" font-weight="700" fill="${isActive ? accent : "#cbd5e1"}">${escXml(statusText)}</text>
</svg>`;
  return toDataUri(svg);
}
