# Elgato Marketplace Submission Kit — WorkspaceDeck

Upload `dist/WorkspaceDeck.streamDeckPlugin` and the pre-sized graphics from `marketplace/` inside the **Elgato Maker Console** (https://maker.elgato.com/).

## 1. Product Identity
- **Plugin UUID:** `io.github.prgrow.workspacedeck`
- **Version:** `1.0.1.0`
- **Name:** `WorkspaceDeck`
- **Price:** `Free`
- **Category:** `Productivity`
- **Supported OS:** `Windows 10+` and `macOS 12+`
- **Supported Devices:** `Stream Deck XL`, `Stream Deck MK.2 / Classic`, `Stream Deck +`, `Stream Deck Neo`, `Stream Deck Mini`

## 2. Tagline (Short Description)
> Zero-extension auto-switching Google Workspace plugin — flips automatically between Sheets, Docs, Slides, Gmail, Calendar, Drive & Meet as you switch browser tabs.

## 3. Full Marketplace Description
```text
Built-in Smart Profiles can only switch by executable (chrome.exe) — they can't tell when you click from a Google Sheets tab to Gmail to Google Meet to Google Docs.

WorkspaceDeck solves that with zero browser extensions, zero cloud services, and zero API keys. It watches your active browser window title locally and automatically flips your Stream Deck to the matching Google Workspace app page in ~250 ms.

KEY FEATURES
• True Tab-Aware Auto-Switching: Switch from Sheets → Docs → Slides → Gmail → Calendar → Drive → Meet in Chrome, Edge, Brave, Firefox, Safari, Arc, Vivaldi, or PWAs and watch your deck follow automatically.
• 0% Idle CPU & 100% Local: Uses an event-driven native Win32 SetWinEventHook watcher on Windows (6.6 KB) and lightweight JXA tab detection on macOS.
• Smart Page Preservation: Manually flip to Page 2 of Sheets and WorkspaceDeck stays on Page 2 while you work across Sheets tabs.
• All 7 Google Workspace Apps & 321 Dark-Glass Icons: Unified multi-page profiles pre-built for Stream Deck XL (14 pages), MK.2 (21 pages), + (28 pages), Neo (28 pages), and Mini (28 pages) on Windows & macOS.
• Live Actions & Property Inspector: Includes a dynamic Auto-Switch Toggle status key, Workspace App Jump buttons, optional Return-to-Previous-Profile on leave, configurable debounce, per-deck toggles, and 1-click Quick Test Switch buttons.
```

## 4. Links & Legal
- **Homepage:** `https://github.com/PRGROW/workspacedeck`
- **Support URL:** `https://github.com/PRGROW/workspacedeck/issues`
- **Privacy Policy URL:** `https://github.com/PRGROW/workspacedeck/blob/main/PRIVACY.md`
- **Source Code (MIT):** `https://github.com/PRGROW/workspacedeck`

## 5. Tags / Keywords
`google workspace`, `google sheets`, `google docs`, `google slides`, `gmail`, `google calendar`, `google drive`, `google meet`, `auto switch`, `productivity`, `browser`

## 6. Pre-Sized Store Graphics Ready in `marketplace/`
- `app-icon-288x288.png` (`288 × 288 px`) — **App Icon**
- `thumbnail-1920x960.png` (`1920 × 960 px`) — **Thumbnail**
- `gallery-1-auto-switch-flow-1920x960.png` (`1920 × 960 px`) — **Gallery Image 1**
- `gallery-2-xl-sheets-deck-1920x960.png` (`1920 × 960 px`) — **Gallery Image 2**
- `gallery-3-seven-apps-five-decks-1920x960.png` (`1920 × 960 px`) — **Gallery Image 3**

## 7. Notes for Elgato QA Reviewers
- **Windows:** Uses Stream Deck's built-in Node.js 24 runtime + a 6.6 KB .NET Framework Win32 `SetWinEventHook` helper (`bin/win-watcher.exe`, compiled from open-source `src/WinWatcher.cs`) with zero network calls.
- **macOS:** Uses Node.js 24 + built-in `osascript` JXA tab title/URL polling.
- **Quick QA Test:**
  1. Install `WorkspaceDeck.streamDeckPlugin`; verify the OS-matched profile (e.g., `WorkspaceDeck XL (Windows)`) installs automatically for your connected deck.
  2. Open Google Sheets and Gmail in separate tabs in Chrome/Edge/Safari and click between them — verify the deck automatically flips between Sheets (Page 0) and Gmail (Page 6 on XL).
  3. Open the Property Inspector on any WorkspaceDeck action to verify the Live Tab Watcher readout and Quick Test Switch buttons.
