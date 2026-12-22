# WorkspaceDeck — Auto-Switching Google Workspace Plugin for Stream Deck

![WorkspaceDeck Banner](assets/workspacedeck-banner.png)

[![Release Build](https://github.com/PRGROW/workspacedeck/actions/workflows/release.yml/badge.svg)](https://github.com/PRGROW/workspacedeck/actions/workflows/release.yml)
[![Latest Release](https://img.shields.io/github/v/release/PRGROW/workspacedeck?label=download&color=22c55e)](https://github.com/PRGROW/workspacedeck/releases/latest)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

**Elgato's built-in Smart Profiles can only switch by `.exe` (`chrome.exe`) — they can't tell when you switch tabs from Google Sheets to Gmail to Google Meet to Google Docs.**

**WorkspaceDeck** fixes that. It is a free, open-source, zero-dependency `.streamDeckPlugin` that watches your active browser tab title locally (**zero browser extensions, zero cloud services, zero API keys**) and automatically flips your Stream Deck to the matching Google Workspace app page the instant you change tabs.

---

## Why WorkspaceDeck?

- **True Tab-Aware Auto-Switching:** Click a Google Sheets tab → your Stream Deck flips to **Sheets**. Switch to Gmail → flips to **Gmail**. Join a Google Meet call → flips to **Meet** (`Mic Mute`, `Camera`, `Raise Hand`, `Captions`, quick live chat snippets).
- **Zero Browser Extensions & 100% Local:**
  - **Windows:** Tiny compiled Win32 `SetWinEventHook` helper (`win-watcher.exe`, ~6.5 KB) — **0% idle CPU**, event-driven, instant detection across Chrome, Edge, Brave, Firefox, Vivaldi, Opera, Arc, Zen, and installed Google Workspace PWAs.
  - **macOS:** Lightweight built-in JXA (`osascript`) active-tab title & URL watcher supporting Chrome, Safari, Edge, Brave, Arc, Vivaldi, Firefox, and Orion.
- **Zero npm Dependencies:** Runs directly on Stream Deck's built-in **Node.js 24** runtime using native `WebSocket`.
- **Smart Page Preservation:** Flipping manually to Page 2 of Sheets (Borders & Tools) stays on Page 2 while you work across Sheets tabs — WorkspaceDeck only switches pages when you move to a *different* Google Workspace app or return after leaving Workspace.
- **All 7 Google Workspace Apps Bundled:** **Google Sheets, Google Docs, Google Slides, Gmail, Google Calendar, Google Drive, and Google Meet** — all unified inside a single OS-matched profile per Stream Deck with 321 crisp dark-glass icons (4× supersampled).
- **All 5 Stream Deck Models Supported:** Stream Deck **XL** (14 pages), **MK.2 / Classic** (21 pages), **+** (28 pages), **Neo** (28 pages), and **Mini** (28 pages) on both **Windows** and **macOS**.

---

## Quick Install (30 Seconds)

1. Download **`WorkspaceDeck.streamDeckPlugin`** from the [**Latest Release**](https://github.com/PRGROW/workspacedeck/releases/latest).
2. Double-click **`WorkspaceDeck.streamDeckPlugin`** to install it into Elgato Stream Deck (v6.5+ / v7 / v8).
3. On first startup, WorkspaceDeck automatically installs the unified profile matched to your connected Stream Deck and OS (for example, `WorkspaceDeck XL (Windows)` or `WorkspaceDeck MK2 (macOS)`).
4. Open any Google Workspace tab in your browser — your Stream Deck flips automatically!

> **Tip for Gmail & Google Calendar hotkeys:** Enable keyboard shortcuts once inside Gmail (*Settings → See all settings → Keyboard shortcuts: ON*) and Google Calendar (*Settings → Keyboard shortcuts → Enable*).

> **macOS note:** On first run, macOS may prompt to allow **Stream Deck** / **System Events** Automation permission so WorkspaceDeck can read the active browser tab title.

---

## Live Plugin Actions & Property Inspector

WorkspaceDeck adds a **WorkspaceDeck** category in the Stream Deck sidebar with two live actions (also pre-wired into every bundled profile):

| Action | What It Does |
| --- | --- |
| **Auto-Switch Status / Toggle** | Dynamic dark-glass key displaying `AUTO` / `PAUSED` and the currently detected Workspace app (`SHEETS`, `DOCS`, `GMAIL`, `MEET`, `IDLE`). Press to pause or resume auto-switching anytime. Pre-placed on the final page of every app. |
| **Workspace App Jump** | 1-tap jump to any Workspace app page (`target_app` + `page_offset`). Powers scoped intra-app pagination (`Tools →` / `← Main`) so paging never spills accidentally into another app. |

Click any WorkspaceDeck action in the Stream Deck desktop app to open the **Property Inspector**:

- **Live Tab Watcher:** Shows the currently detected app and active browser window title in real time.
- **Auto-Switch on tab change:** Master on/off toggle.
- **Return to previous profile when leaving Workspace:** Optional — automatically returns your Stream Deck to your previous profile (e.g. Default or StarDeck) when you leave Google Workspace.
- **Only match browser windows:** Prevents false triggers from text editors or terminal titles mentioning "Google Sheets".
- **Switch delay (ms):** Configurable debounce (default `250 ms`) so rapidly cycling through tabs doesn't flicker your deck.
- **Per-deck enable/disable:** Choose which connected Stream Decks auto-switch when you run multiple decks.
- **Quick Test Switch:** Click any of the 7 app buttons to test switching immediately.

---

## Bundled Multi-Page Profiles

Each connected Stream Deck gets one unified multi-page profile for its OS (`Windows` uses `Ctrl`/`Alt`; `macOS` uses `⌘`/`⌥`):

| Device | Grid | Pages per App | Total Pages | Apps Included |
| --- | :---: | :---: | :---: | --- |
| **Stream Deck XL** | 8×4 (32 keys) | 2 | **14** | Sheets, Docs, Slides, Gmail, Calendar, Drive, Meet |
| **Stream Deck MK.2 / Classic** | 5×3 (15 keys) | 3 | **21** | Sheets, Docs, Slides, Gmail, Calendar, Drive, Meet |
| **Stream Deck +** | 4×2 (8 LCD keys) | 4 | **28** | Sheets, Docs, Slides, Gmail, Calendar, Drive, Meet |
| **Stream Deck Neo** | 4×2 (8 LCD keys) | 4 | **28** | Sheets, Docs, Slides, Gmail, Calendar, Drive, Meet |
| **Stream Deck Mini** | 3×2 (6 keys) | 4 | **28** | Sheets, Docs, Slides, Gmail, Calendar, Drive, Meet |

Want standalone individual `.streamDeckProfile` files without installing a plugin? Check out our companion repo: [**PRGROW/streamdeck-google-workspace**](https://github.com/PRGROW/streamdeck-google-workspace).

---

## Building from Source & Running Tests

Requirements: Python 3.10+, `Pillow`, Node.js 20+ (or Stream Deck's built-in Node.js 24), and on Windows the built-in .NET `csc.exe` compiler (already included with Windows 10/11).

```powershell
pip install -r requirements.txt
python build_plugin.py
```

This generates `dist/WorkspaceDeck.streamDeckPlugin` ready to double-click and install.

Run the test suites:

```powershell
python -m unittest discover -s tests -v
node --test tests/matcher.test.mjs
```

---

## Project Architecture

```text
workspacedeck/
├── build_plugin.py            # Generates icons, 10 v2.0 profiles, win-watcher.exe & .streamDeckPlugin
├── src/
│   └── WinWatcher.cs          # Zero-CPU event-driven Win32 SetWinEventHook foreground/title watcher
├── builder/
│   ├── apps.py                # 7 Google Workspace app catalogs & 5 device layouts
│   ├── icons.py               # 4x supersampled dark-glass PNG icon renderer
│   └── keycodes.py            # Cross-platform Windows & macOS Stream Deck hotkey compiler
├── plugin/
│   ├── manifest.json          # Stream Deck SDK v2 / Node.js 24 plugin manifest
│   ├── bin/
│   │   ├── plugin.mjs         # Zero-dependency Stream Deck WebSocket plugin runtime
│   │   ├── matcher.mjs        # Browser whitelist & Workspace title/URL pattern matcher
│   │   └── icons.mjs          # Dynamic dark-glass SVG live key renderers
│   └── ui/
│       ├── pi.html            # Property Inspector UI
│       └── pi.js              # Property Inspector WebSocket controller
└── tests/
    ├── matcher.test.mjs       # Node.js unit tests for browser/title/URL matching & SVG keys
    └── test_plugin_package.py # End-to-end validator for the built .streamDeckPlugin archive
```

---

## More Local-First Tools from PRGROW

Explore the full [PRGROW Software Suite](https://prgrow.github.io/prgrow-marketplace-docs/) at [github.com/PRGROW](https://github.com/PRGROW) — zero cloud, zero subscriptions:

- **Use Microsoft 365 & Excel too?** Check out **[OfficeDeck Pro](https://prgrow.github.io/prgrow-marketplace-docs/officedeck-pro/)** — auto-switching Stream Deck suite for Excel, Word, PowerPoint, Outlook & OneNote (desktop + web).
- **Free Universal Meeting Controller:** **[CallDeck](https://github.com/PRGROW/calldeck)** — real OS hardware mic mute LED sync, Push-to-Talk & Stream Deck + dials across Teams, Zoom, Meet, Discord, Slack & Webex ([Interactive Demo](https://prgrow.github.io/calldeck/)).
- **Windows 11 Desktop Utilities (7-Day Free Trials on Microsoft Store):** **[ClipVault](https://prgrow.github.io/prgrow-marketplace-docs/clipvault/)** (persistent searchable clipboard & snippets) · **[SnapDesk](https://prgrow.github.io/prgrow-marketplace-docs/snapdesk/)** (multi-monitor window layouts) · **[DeskSwitch](https://prgrow.github.io/prgrow-marketplace-docs/deskswitch/)** · **[MixTray](https://prgrow.github.io/prgrow-marketplace-docs/mixtray/)** · **[VitalsBar](https://prgrow.github.io/prgrow-marketplace-docs/vitalsbar/)** · **[CallGuard](https://prgrow.github.io/prgrow-marketplace-docs/callguard/)**.

---

## License

MIT License — free for personal and commercial use. See [LICENSE](LICENSE).
