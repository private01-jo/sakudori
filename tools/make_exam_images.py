"""イメージ画像（生成AIで作成）を WebP に変換する。試験の画像は site/img/exam/、トップのヒーローの背景は site/img/hero-bg-<幅>.webp。

  python3 tools/make_exam_images.py [元画像のフォルダ]   （省略時 ~/Downloads/sakudori-design/images）

元画像 <key>.png（ma・pr・it・fp。1672×941 前後の16:9）から、幅1200px と 幅800px（スマホ用）の2枚を作る（各100KB以下）。
hero.png（1914×822）からは、幅1914px・1280px（PC用、200KB以下）と 幅800px（スマホ用、100KB以下）を作る。
上限を超えるときは品質を下げる。変換はヘッドレスChromeの canvas（tools/hero/to_webp.html）で行う。
元画像はリポジトリに入れない（1枚約2MB）。作り直すときは元画像のフォルダを指定する。
"""
import base64, functools, http.server, os, re, shutil, socket, subprocess, sys, tempfile, threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
# key: (出力先のファイル名の型, [(幅, 上限バイト), ...])
IMAGES = {k: ("site/img/exam/{k}-{w}.webp", [(1200, 100 * 1024), (800, 100 * 1024)]) for k in ("ma", "pr", "it", "fp")}
IMAGES["hero"] = ("site/img/hero-bg-{w}.webp", [(1914, 200 * 1024), (1280, 200 * 1024), (800, 100 * 1024)])


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/Downloads/sakudori-design/images")
    with tempfile.TemporaryDirectory() as tmp:
        for k in IMAGES:
            shutil.copy(os.path.join(src, f"{k}.png"), os.path.join(tmp, f"{k}.png"))
        shutil.copy(os.path.join(ROOT, "tools/hero/to_webp.html"), os.path.join(tmp, "to_webp.html"))
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        httpd = http.server.ThreadingHTTPServer(("127.0.0.1", port), functools.partial(Quiet, directory=tmp))
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        try:
            for k, (pattern, sizes) in IMAGES.items():
                for w, limit in sizes:
                    data = None
                    for q in (0.8, 0.74, 0.68, 0.62, 0.55, 0.5):
                        dom = subprocess.run([CHROME, "--headless=new", f"--user-data-dir={tmp}/prof", "--virtual-time-budget=8000", "--dump-dom",
                                              f"http://127.0.0.1:{port}/to_webp.html?src=/{k}.png&w={w}&q={q}"],
                                             check=True, capture_output=True, text=True, timeout=120).stdout
                        m = re.search(r"WEBP:data:image/webp;base64,([A-Za-z0-9+/=]+):END", dom)
                        if not m:
                            sys.exit(f"{k} を WebP に変換できなかった")
                        data = base64.b64decode(m.group(1))
                        if len(data) <= limit:
                            break
                    if len(data) > limit:
                        sys.exit(f"{k}-{w}: {limit // 1024}KBを超えた ({len(data)} bytes)")
                    out = os.path.join(ROOT, pattern.format(k=k, w=w))
                    os.makedirs(os.path.dirname(out), exist_ok=True)
                    open(out, "wb").write(data)
                    print(f"wrote {os.path.relpath(out, ROOT)} ({len(data) // 1024}KB, quality {q})")
        finally:
            httpd.shutdown()


if __name__ == "__main__":
    main()
