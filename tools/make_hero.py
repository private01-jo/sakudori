#!/usr/bin/env python3
"""トップのヒーロー画像 site/img/hero-phone.webp（640×1320、背景透明、150KB以下）を tools/hero/hero.html から作る。

リポジトリ直下を 127.0.0.1 の空いているポートで一時的に配信し、macOS の Google Chrome をヘッドレスで起動して
PNG で撮影したあと、同じ Chrome の canvas で WebP に変換する（品質を下げながら150KB以下になるまで）。
画像の表示サイズ（width=320 height=660 の比）は site/index.html の <img> に書いてある。サイズを変えたらそちらも合わせる。

使い方: python3 tools/make_hero.py
"""
import base64
import functools
import http.server
import os
import re
import socket
import subprocess
import sys
import tempfile
import threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
OUT = os.path.join(ROOT, "site/img/hero-phone.webp")
LIMIT = 150 * 1024


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def chrome(prof, *args):
    return subprocess.run([CHROME, "--headless=new", f"--user-data-dir={prof}", "--hide-scrollbars", *args],
                          check=True, capture_output=True, text=True, timeout=120)


def main():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    with tempfile.TemporaryDirectory() as tmp:
        httpd = http.server.ThreadingHTTPServer(("127.0.0.1", port), functools.partial(Quiet, directory=ROOT))
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        png = os.path.join(ROOT, "tools/hero/_shot.png")
        try:
            prof = os.path.join(tmp, "prof")
            chrome(prof, "--force-device-scale-factor=2", "--window-size=320,660", "--default-background-color=00000000",
                   "--virtual-time-budget=6000", f"--screenshot={png}", f"http://127.0.0.1:{port}/tools/hero/hero.html")
            data = None
            for q in (0.82, 0.75, 0.68, 0.6, 0.5):
                dom = chrome(prof, "--virtual-time-budget=5000", "--dump-dom",
                             f"http://127.0.0.1:{port}/tools/hero/to_webp.html?src=/tools/hero/_shot.png&q={q}").stdout
                m = re.search(r"WEBP:data:image/webp;base64,([A-Za-z0-9+/=]+):END", dom)
                if not m:
                    sys.exit("WebP に変換できなかった")
                data = base64.b64decode(m.group(1))
                if len(data) <= LIMIT:
                    break
            if len(data) > LIMIT:
                sys.exit(f"150KBを超えた: {len(data)} bytes")
        finally:
            httpd.shutdown()
            if os.path.exists(png):
                os.remove(png)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, "wb").write(data)
    print(f"wrote {os.path.relpath(OUT, ROOT)} ({len(data) // 1024}KB, quality {q})")


if __name__ == "__main__":
    sys.exit(main())
