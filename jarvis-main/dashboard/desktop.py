"""Optional native desktop window for the Jarvis local dashboard.

Install pywebview from requirements-desktop.txt to use the desktop window.
The same dashboard remains available in Chrome/Edge at http://127.0.0.1:8765.
"""
from __future__ import annotations

import threading
import time
import webbrowser
from http.server import ThreadingHTTPServer
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
PROJECT = ROOT.parent
sys.path.insert(0, str(PROJECT))

from dashboard.server import DashboardHandler, HOST, PORT  # noqa: E402


def main() -> None:
    server = ThreadingHTTPServer((HOST, PORT), DashboardHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    url = f"http://{HOST}:{PORT}"
    time.sleep(0.25)

    try:
        import webview
    except ImportError:
        print("pywebview is not installed; opening the web dashboard in your default browser.")
        webbrowser.open(url)
        print("Press Ctrl+C to stop the dashboard server.")
        try:
            while thread.is_alive():
                thread.join(timeout=1)
        except KeyboardInterrupt:
            pass
    else:
        webview.create_window("J.A.R.V.I.S. — Command Interface", url, width=1440, height=920, min_size=(980, 680))
        try:
            webview.start()
        finally:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    main()
