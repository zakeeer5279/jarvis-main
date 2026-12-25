"""Local-only bridge for the Jarvis holographic dashboard.

The server binds to 127.0.0.1 and exposes a small allowlist of safe actions.
It does not expose arbitrary shell execution or remote access.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import webbrowser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

import psutil

ROOT = Path(__file__).resolve().parent
HOST = "127.0.0.1"
PORT = int(os.getenv("JARVIS_DASHBOARD_PORT", "8765"))

SITES = {
    "google": "https://www.google.com",
    "youtube": "https://www.youtube.com",
    "github": "https://github.com",
    "linkedin": "https://www.linkedin.com",
    "naukri": "https://www.naukri.com/mnjuser/profile",
}
APPS = {
    "notepad": ["notepad.exe"],
    "calculator": ["calc.exe"],
    "file explorer": ["explorer.exe"],
}


class DashboardHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def log_message(self, fmt, *args):
        print("[Jarvis dashboard] " + fmt % args)

    def _json(self, status: int, payload: dict):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/api/status":
            battery = psutil.sensors_battery()
            self._json(200, {
                "ok": True,
                "cpu": psutil.cpu_percent(interval=0.15),
                "memory": psutil.virtual_memory().percent,
                "battery": battery.percent if battery else None,
                "python": os.sys.version.split()[0],
                "assistant": "dashboard bridge online",
            })
            return
        if path == "/":
            self.path = "/index.html"
        return super().do_GET()

    def do_POST(self):
        if urlparse(self.path).path != "/api/action":
            self._json(404, {"ok": False, "message": "Unknown endpoint"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length > 4096:
                self._json(413, {"ok": False, "message": "Request too large"})
                return
            data = json.loads(self.rfile.read(length) or b"{}")
            action = str(data.get("action", "")).strip().lower()
        except (ValueError, json.JSONDecodeError):
            self._json(400, {"ok": False, "message": "Invalid request"})
            return

        if action.startswith("open:"):
            target = action.split(":", 1)[1].strip()
            if target in SITES:
                webbrowser.open(SITES[target])
                self._json(200, {"ok": True, "message": f"Opening {target}"})
                return
            if target in APPS:
                try:
                    subprocess.Popen(APPS[target], shell=False)
                    self._json(200, {"ok": True, "message": f"Opening {target}"})
                except OSError as exc:
                    self._json(500, {"ok": False, "message": str(exc)})
                return
            if target in {"chrome", "vs code", "vscode"}:
                executable = shutil.which("chrome") if target == "chrome" else shutil.which("code")
                if executable:
                    subprocess.Popen([executable], shell=False)
                    self._json(200, {"ok": True, "message": f"Opening {target}"})
                else:
                    webbrowser.open("https://www.google.com") if target == "chrome" else None
                    self._json(200, {"ok": target == "chrome", "message": "Opened default browser" if target == "chrome" else "VS Code CLI was not found"})
                return

        self._json(403, {"ok": False, "message": "Action is not on the Jarvis allowlist"})


def main():
    server = ThreadingHTTPServer((HOST, PORT), DashboardHandler)
    print(f"Jarvis dashboard running at http://{HOST}:{PORT}")
    print("Local access only. Press Ctrl+C to stop.")
    try:
        webbrowser.open(f"http://{HOST}:{PORT}")
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nDashboard stopped.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
