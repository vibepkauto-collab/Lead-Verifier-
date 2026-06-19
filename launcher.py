"""
One-click launcher for the Lead Address Verification System.

This is the entry point PyInstaller bundles into LeadVerifier.exe.
It starts the Streamlit app on a local port and opens it in the
user's default browser automatically. Closing the console window
(or pressing Ctrl+C) stops the server.
"""

from __future__ import annotations

import os
import socket
import sys
import threading
import time
import webbrowser
from pathlib import Path


def _resource_path(relative: str) -> Path:
    """Resolve a path that works both in dev and inside a PyInstaller bundle."""
    if hasattr(sys, "_MEIPASS"):
        base = Path(sys._MEIPASS)  # type: ignore[attr-defined]
    else:
        base = Path(__file__).parent
    return base / relative


def _find_free_port(start: int = 8501, tries: int = 50) -> int:
    for port in range(start, start + tries):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            if s.connect_ex(("127.0.0.1", port)) != 0:
                return port
    raise RuntimeError("No free port found for the local server.")


def _open_browser_when_ready(url: str, timeout: float = 30.0):
    """Poll the server until it responds, then open the browser."""
    import urllib.request

    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            urllib.request.urlopen(url, timeout=1)
            webbrowser.open(url)
            return
        except Exception:
            time.sleep(0.4)
    # Fall back to opening anyway — server may just be slow to confirm.
    webbrowser.open(url)


def main() -> None:
    # Make sure bundled src/ package is importable both frozen and in dev.
    base_dir = _resource_path(".")
    sys.path.insert(0, str(base_dir))

    app_path = _resource_path("app.py")

    port = _find_free_port()
    url = f"http://localhost:{port}"

    print("=" * 60)
    print("  Lead Address Verification System")
    print("=" * 60)
    print(f"\nStarting local server at {url}")
    print("Your browser will open automatically.")
    print("\nTo stop the program, close this window.\n")

    threading.Thread(target=_open_browser_when_ready, args=(url,), daemon=True).start()

    # Run Streamlit's CLI programmatically, as if invoking:
    #   streamlit run app.py --server.port <port> --server.headless true
    from streamlit.web import cli as stcli

    sys.argv = [
        "streamlit",
        "run",
        str(app_path),
        "--server.port",
        str(port),
        "--server.headless",
        "true",
        "--browser.gatherUsageStats",
        "false",
        "--global.developmentMode",
        "false",
    ]

    sys.exit(stcli.main())


if __name__ == "__main__":
    main()
