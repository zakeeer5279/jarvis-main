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
from hmac import compare_digest

import psutil
import sys
import threading

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))
from agent.engine import plan_task, execute_action

PENDING_ACTIONS = {}
PENDING_LOCK = threading.Lock()
HOST = "127.0.0.1"
PORT = int(os.getenv("JARVIS_DASHBOARD_PORT", "8765"))
REMOTE_TOKEN = os.getenv("JARVIS_REMOTE_TOKEN", "").strip()
ALLOWED_ORIGINS = {x.strip().rstrip("/") for x in os.getenv("JARVIS_ALLOWED_ORIGINS", "https://jarvis-command-center-mocha-seven.vercel.app").split(",") if x.strip()}
LOCAL_ORIGINS = {"http://127.0.0.1:8765", "http://localhost:8765"}
CONTROL_FILE = ROOT.parent / "data" / "dashboard_control.txt"
HTTP_SERVER = None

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
        self._cors_headers()
        self.end_headers()
        self.wfile.write(body)

    def _cors_headers(self):
        origin = self.headers.get("Origin", "").rstrip("/")
        if origin in ALLOWED_ORIGINS or origin in LOCAL_ORIGINS:
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Vary", "Origin")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Authorization, Content-Type")

    def _authorized(self):
        origin = self.headers.get("Origin", "").rstrip("/")
        if origin in LOCAL_ORIGINS:
            return True
        supplied = self.headers.get("Authorization", "")
        return bool(REMOTE_TOKEN) and compare_digest(supplied, "Bearer " + REMOTE_TOKEN)

    def do_OPTIONS(self):
        self.send_response(204)
        self._cors_headers()
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self):
        path = urlparse(self.path).path
        if path.startswith("/api/") and not self._authorized():
            self._json(401, {"ok": False, "message": "Remote access is not authorized."})
            return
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
        global HTTP_SERVER
        endpoint = urlparse(self.path).path
        if endpoint.startswith("/api/") and not self._authorized():
            self._json(401, {"ok": False, "message": "Remote access is not authorized."})
            return
        if endpoint == "/api/chat":
            try:
                length = int(self.headers.get("Content-Length", "0"))
                data = json.loads(self.rfile.read(length) or b"{}")
                message = str(data.get("message", "")).strip()
            except (ValueError, json.JSONDecodeError):
                self._json(400, {"ok": False, "message": "Invalid request"})
                return
            if not message or len(message) > 2000:
                self._json(400, {"ok": False, "message": "Enter a message up to 2,000 characters."})
                return
            result = plan_task(message)
            if result.get("kind") == "approval_required":
                request_id = str(__import__("uuid").uuid4())
                with PENDING_LOCK:
                    PENDING_ACTIONS[request_id] = result.get("actions", [])
                self._json(200, {"ok": True, "kind": "approval_required", "request_id": request_id, "reply": result.get("reply"), "actions": result.get("actions", [])})
            elif result.get("kind") == "execute":
                outcomes = []
                for action in result.get("actions", []):
                    try:
                        outcomes.append(execute_action(action))
                    except Exception as exc:
                        outcomes.append("Action failed: " + str(exc))
                self._json(200, {"ok": True, "kind": "completed", "reply": " ".join(outcomes) or result.get("reply", "Done.")})
            else:
                self._json(200, {"ok": True, **result})
            return
        if endpoint == "/api/approve":
            try:
                length = int(self.headers.get("Content-Length", "0"))
                data = json.loads(self.rfile.read(length) or b"{}")
                request_id = str(data.get("request_id", ""))
                approved = data.get("approved") is True
            except (ValueError, json.JSONDecodeError):
                self._json(400, {"ok": False, "message": "Invalid approval request"})
                return
            with PENDING_LOCK:
                actions = PENDING_ACTIONS.pop(request_id, None)
            if actions is None:
                self._json(404, {"ok": False, "message": "This approval has expired or was already used."})
                return
            if not approved:
                self._json(200, {"ok": True, "message": "Cancelled. No action was taken."})
                return
            outcomes = []
            for action in actions:
                try:
                    outcomes.append(execute_action(action))
                except Exception as exc:
                    outcomes.append("Action failed: " + str(exc))
            self._json(200, {"ok": True, "message": "Approved task results: " + " ".join(outcomes)})
            return
        if endpoint == "/api/control":
            try:
                length = int(self.headers.get("Content-Length", "0"))
                data = json.loads(self.rfile.read(length) or b"{}")
                command = str(data.get("command", "")).strip().lower()
            except (ValueError, json.JSONDecodeError):
                self._json(400, {"ok": False, "message": "Invalid request"})
                return
            if command not in {"deactivate", "exit"}:
                self._json(403, {"ok": False, "message": "Control command is not allowed"})
                return
            CONTROL_FILE.parent.mkdir(parents=True, exist_ok=True)
            CONTROL_FILE.write_text(command, encoding="utf-8")
            self._json(200, {"ok": True, "message": "Jarvis " + command + " requested. The assistant will stop after its current listening cycle."})
            if command == "exit" and HTTP_SERVER is not None:
                import threading
                threading.Thread(target=HTTP_SERVER.shutdown, daemon=True).start()
            return
        if endpoint != "/api/action":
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
    global HTTP_SERVER
    server = ThreadingHTTPServer((HOST, PORT), DashboardHandler)
    HTTP_SERVER = server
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
