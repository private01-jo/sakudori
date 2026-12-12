#!/usr/bin/env python3
"""シェア画像 site/og.png（1200×630）を tools/og/og.html から作る。

リポジトリ直下を 127.0.0.1 の空いているポートで一時的に配信し、
macOS の Google Chrome をヘッドレスで起動して撮影する。

使い方: python3 tools/make_og.py
"""
import functools
import http.server
import os
import socket
import subprocess
import sys
import tempfile
import threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
OUT = os.path.join(ROOT, "site/og.png")


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def main():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", port), functools.partial(Quiet, directory=ROOT))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    try:
        with tempfile.TemporaryDirectory() as prof:
            subprocess.run([CHROME, "--headless=new", f"--user-data-dir={prof}", "--hide-scrollbars",
                            "--force-device-scale-factor=1", "--window-size=1200,630",
                            "--virtual-time-budget=6000", f"--screenshot={OUT}",
                            f"http://127.0.0.1:{port}/tools/og/og.html"],
                           check=True, capture_output=True, timeout=120)
    finally:
        httpd.shutdown()
    print("wrote", os.path.relpath(OUT, ROOT))


if __name__ == "__main__":
    sys.exit(main())
