/**
 * Browser window title & process matcher for Google Workspace apps.
 * Zero browser extensions, zero external APIs — 100% local matching.
 */

export const BROWSER_PROCESSES = new Set([
  // Windows executable names (without .exe, lowercased)
  "chrome",
  "msedge",
  "brave",
  "firefox",
  "vivaldi",
  "opera",
  "arc",
  "zen",
  "waterfox",
  "chromium",
  "thorium",
  "floorp",
  "comet",
  "chrome_proxy",
  "msedge_proxy",
  // macOS application names (lowercased)
  "google chrome",
  "microsoft edge",
  "brave browser",
  "safari",
  "safari technology preview",
  "zen browser",
  "orion",
]);

export const WORKSPACE_APPS = {
  sheets:   { id: "sheets",   name: "Google Sheets",   short: "SHEETS",   color: "#22c55e" },
  docs:     { id: "docs",     name: "Google Docs",     short: "DOCS",     color: "#3b82f6" },
  slides:   { id: "slides",   name: "Google Slides",   short: "SLIDES",   color: "#f59e0b" },
  gmail:    { id: "gmail",    name: "Gmail",           short: "GMAIL",    color: "#ef4444" },
  calendar: { id: "calendar", name: "Google Calendar", short: "CALENDAR", color: "#0ea5e9" },
  drive:    { id: "drive",    name: "Google Drive",    short: "DRIVE",    color: "#10b981" },
  meet:     { id: "meet",     name: "Google Meet",     short: "MEET",     color: "#14b8a6" },
};

// Ordered specifically so Google Meet & specific editors match cleanly even when titles mention other words
const TITLE_RULES = [
  {
    app: "meet",
    patterns: [
      /^Meet\s*[-–—]\s*[a-z0-9]{3,4}-[a-z0-9]{4}-[a-z0-9]{3,4}/i,
      /(?:^|[\s\-–—·|])Google Meet(?:$|[\s\-–—·|])/i,
      /meet\.google\.com/i,
    ],
  },
  {
    app: "sheets",
    patterns: [
      /(?:^|[\s\-–—·|])Google Sheets(?:$|[\s\-–—·|])/i,
      /docs\.google\.com\/spreadsheets/i,
    ],
  },
  {
    app: "docs",
    patterns: [
      /(?:^|[\s\-–—·|])Google Docs(?:$|[\s\-–—·|])/i,
      /docs\.google\.com\/document/i,
    ],
  },
  {
    app: "slides",
    patterns: [
      /(?:^|[\s\-–—·|])Google Slides(?:$|[\s\-–—·|])/i,
      /docs\.google\.com\/presentation/i,
    ],
  },
  {
    app: "gmail",
    patterns: [
      /(?:^|[\s\-–—·|])Gmail(?:$|[\s\-–—·|])/i,
      /mail\.google\.com/i,
    ],
  },
  {
    app: "calendar",
    patterns: [
      /(?:^|[\s\-–—·|])Google Calendar(?:$|[\s\-–—·|])/i,
      /calendar\.google\.com/i,
    ],
  },
  {
    app: "drive",
    patterns: [
      /(?:^|[\s\-–—·|])Google Drive(?:$|[\s\-–—·|])/i,
      /drive\.google\.com/i,
    ],
  },
];

export function isBrowserProcess(processName) {
  if (!processName || typeof processName !== "string") return false;
  const clean = processName.trim().toLowerCase().replace(/\.exe$/i, "");
  return BROWSER_PROCESSES.has(clean);
}

/**
 * Given active window { process, title, url? }, return detected Workspace app id
 * ('sheets' | 'docs' | 'slides' | 'gmail' | 'calendar' | 'drive' | 'meet') or null.
 */
export function matchWorkspaceApp(info, { requireBrowser = true } = {}) {
  if (!info) return null;
  const title = typeof info.title === "string" ? info.title.trim() : "";
  const url = typeof info.url === "string" ? info.url.trim() : "";
  if (!title && !url) return null;

  if (requireBrowser && !isBrowserProcess(info.process)) {
    return null;
  }

  // Prefer explicit URL if available (e.g. macOS Safari/Chrome AppleScript URL)
  if (url) {
    for (const rule of TITLE_RULES) {
      if (rule.patterns.some((re) => re.test(url))) {
        return rule.app;
      }
    }
  }

  for (const rule of TITLE_RULES) {
    if (rule.patterns.some((re) => re.test(title))) {
      return rule.app;
    }
  }
  return null;
}
