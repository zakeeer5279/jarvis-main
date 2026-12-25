# Jarvis Holographic Dashboard

This is the first dashboard layer for the existing Python voice assistant.

## Start on Windows

From the \`jarvis-main\` project folder, double-click \`Start-Jarvis-Dashboard.bat\`, or run:

\`\`\`powershell
python dashboard/server.py
\`\`\`

Open http://127.0.0.1:8765 in Chrome or Edge.

## Included in this first phase

- Holographic animated interface built with HTML/CSS.
- Live CPU, memory, battery and Python runtime status.
- Browser voice input in supported browsers.
- Allowlisted app and website launch actions.
- Naukri profile shortcut opens the signed-in profile page.

## Safety boundary

The bridge binds only to 127.0.0.1. It does not accept arbitrary shell commands. The current Naukri shortcut only opens the profile page; it does not scrape, edit, message recruiters, or apply to jobs. Profile inspection and any write action will be added as a separate permission-controlled feature.

## Current architecture

The Python voice assistant remains in \`jarvis.py\`. The dashboard bridge is a separate local process in \`dashboard/server.py\`. The next integration phase will connect voice commands and dashboard state through a shared command service.
