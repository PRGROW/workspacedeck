# Privacy Policy — WorkspaceDeck

**Effective Date:** December 2026  
**Publisher:** PRGROW

WorkspaceDeck is a 100% local, open-source Stream Deck plugin licensed under the MIT License.

## Data Collection
WorkspaceDeck **does not collect, store, transmit, sell, or share any personal data, browser history, document contents, window titles, or telemetry**.

- **Local Window Title Matching:** WorkspaceDeck inspects the active browser window title locally in memory using Win32 `SetWinEventHook` on Windows or JXA (`osascript`) on macOS strictly to detect which Google Workspace app tab (Sheets, Docs, Slides, Gmail, Calendar, Drive, or Meet) is currently focused so your Stream Deck can flip to the matching page. Window titles never leave your computer.
- **Zero Browser Extensions & Zero OAuth:** WorkspaceDeck does not install any browser extension and never asks for Google account sign-in or API keys.
- **Network Requests:** WorkspaceDeck makes zero outbound network calls during operation (only the local WebSocket connection to Elgato Stream Deck on `127.0.0.1`).
- **Settings Storage:** User preferences (such as auto-switch toggle, debounce delay, and return-on-leave behavior) are stored locally via Elgato Stream Deck's built-in `setGlobalSettings` API.

## Contact & Support
Questions or security reports: https://github.com/PRGROW/workspacedeck/issues
