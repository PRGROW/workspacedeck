import test from "node:test";
import assert from "node:assert/strict";

import { isBrowserProcess, matchWorkspaceApp, WORKSPACE_APPS } from "../plugin/bin/matcher.mjs";
import { renderAppJumpKey, renderStatusKey } from "../plugin/bin/icons.mjs";

test("isBrowserProcess recognizes Windows and macOS browsers", () => {
  for (const proc of [
    "chrome",
    "chrome.exe",
    "msedge.exe",
    "brave",
    "firefox.exe",
    "vivaldi",
    "opera",
    "arc",
    "zen",
    "chrome_proxy.exe",
    "Google Chrome",
    "Microsoft Edge",
    "Brave Browser",
    "Safari",
  ]) {
    assert.equal(isBrowserProcess(proc), true, `Expected browser: ${proc}`);
  }

  for (const proc of ["notepad", "notepad.exe", "Code", "explorer.exe", "StarCitizen", "StreamDeck", ""]) {
    assert.equal(isBrowserProcess(proc), false, `Expected non-browser: ${proc}`);
  }
});

test("matchWorkspaceApp detects all 7 Google Workspace apps from browser titles", () => {
  const cases = [
    [{ process: "chrome", title: "Q4 Budget 2026 - Google Sheets - Google Chrome" }, "sheets"],
    [{ process: "firefox", title: "Design Doc - Google Docs — Mozilla Firefox" }, "docs"],
    [{ process: "msedge", title: "Quarterly Pitch - Google Slides - Work - Microsoft​ Edge" }, "slides"],
    [{ process: "brave", title: "Inbox (12) - team@example.com - Gmail - Brave" }, "gmail"],
    [{ process: "chrome", title: "Google Calendar - Week of Dec 21, 2026 - Google Chrome" }, "calendar"],
    [{ process: "vivaldi", title: "My Drive - Google Drive - Vivaldi" }, "drive"],
    [{ process: "chrome", title: "Meet - abc-defg-hij - Google Chrome" }, "meet"],
    [{ process: "Google Chrome", title: "Google Meet" }, "meet"],
    [{ process: "chrome_proxy", title: "Budget Tracker - Google Sheets" }, "sheets"],
    [{ process: "Safari", title: "Untitled spreadsheet - Google Sheets" }, "sheets"],
  ];

  for (const [info, expected] of cases) {
    assert.equal(matchWorkspaceApp(info), expected, `Failed for ${JSON.stringify(info)}`);
  }
});

test("matchWorkspaceApp prefers explicit URL when provided (macOS Safari/Chrome)", () => {
  assert.equal(
    matchWorkspaceApp({
      process: "Safari",
      title: "Hoja de cálculo sin título", // Localized title without English app name
      url: "https://docs.google.com/spreadsheets/d/1abc/edit#gid=0",
    }),
    "sheets"
  );
  assert.equal(
    matchWorkspaceApp({
      process: "Google Chrome",
      title: "Standup Call",
      url: "https://meet.google.com/xyz-abcd-efg",
    }),
    "meet"
  );
});

test("matchWorkspaceApp ignores non-Workspace browser tabs and non-browser windows", () => {
  assert.equal(matchWorkspaceApp({ process: "chrome", title: "GitHub - PRGROW/workspacedeck - Google Chrome" }), null);
  assert.equal(matchWorkspaceApp({ process: "chrome", title: "New Tab - Google Chrome" }), null);
  assert.equal(matchWorkspaceApp({ process: "notepad", title: "Google Sheets notes.txt - Notepad" }), null);
  assert.equal(
    matchWorkspaceApp({ process: "notepad", title: "Google Sheets notes.txt - Notepad" }, { requireBrowser: false }),
    "sheets"
  );
});

test("SVG renderers produce valid base64 SVG data URIs", () => {
  for (const appId of Object.keys(WORKSPACE_APPS)) {
    const statusUri = renderStatusKey({ activeApp: appId, autoSwitch: true });
    assert.ok(statusUri.startsWith("data:image/svg+xml;base64,"));
    const svg = Buffer.from(statusUri.split(",")[1], "base64").toString("utf8");
    assert.ok(svg.includes("<svg"));
    assert.ok(svg.includes("AUTO"));
    assert.ok(svg.includes(WORKSPACE_APPS[appId].short));

    const jumpUri = renderAppJumpKey({ targetApp: appId, isActive: true });
    const jumpSvg = Buffer.from(jumpUri.split(",")[1], "base64").toString("utf8");
    assert.ok(jumpSvg.includes("ACTIVE"));
    assert.ok(jumpSvg.includes(WORKSPACE_APPS[appId].short));
  }

  const pausedUri = renderStatusKey({ activeApp: null, autoSwitch: false });
  const pausedSvg = Buffer.from(pausedUri.split(",")[1], "base64").toString("utf8");
  assert.ok(pausedSvg.includes("PAUSED"));
  assert.ok(pausedSvg.includes("IDLE"));
});
