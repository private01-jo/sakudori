#!/usr/bin/env python3
"""公開中のサイトを外から確認する（Cloudflare Pages への移行の確認用。自分のサイトだけに使う）。

使い方:
  python3 tools/check_deploy.py https://ukaru.upapp.jp/
  python3 tools/check_deploy.py https://sakudori.pages.dev/ --expect cloudflare
  python3 tools/check_deploy.py https://ukaru.upapp.jp/ --expect github

確認すること:
  - site/sitemap.xml の全URL（本番のURLを、指定したURLの上に置き換えて開く）が 200 で、
    canonical が本番の https://ukaru.upapp.jp/... のままであること
  - og.png・sitemap.xml・robots.txt・ヒーロー画像が 200
  - 存在しないURLが 404 で、404.html（noindex）が返ること（トップページが 200 で返らないこと）
  - /xxx/index.html は 200 か、/xxx/ へのリダイレクトであること
  - --expect を付けたら、配信元（応答ヘッダー）が Cloudflare か GitHub かを確かめる
最後に「RESULT OK」か「RESULT NG（n件）」を出す。
"""
import os
import re
import sys
import time
import urllib.error
import urllib.request
from urllib.parse import urljoin, urlsplit

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROD = "https://ukaru.upapp.jp/"
UA = "sakudori-check-deploy/1.0"


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


OPENER = urllib.request.build_opener(NoRedirect)


def fetch(url):
    """リダイレクトは追わずに (status, headers, body) を返す"""
    sep = "&" if "?" in url else "?"
    req = urllib.request.Request(url + f"{sep}cb={int(time.time() * 1000)}", headers={"User-Agent": UA})
    try:
        with OPENER.open(req, timeout=20) as r:
            return r.status, r.headers, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.headers, e.read()


def main():
    args = sys.argv[1:]
    if not args:
        sys.exit(__doc__)
    base = args[0].rstrip("/") + "/"
    expect = args[args.index("--expect") + 1] if "--expect" in args else None
    ng = []

    def ok(cond, msg):
        print(("OK  " if cond else "NG  ") + msg)
        if not cond:
            ng.append(msg)

    sitemap = open(os.path.join(ROOT, "site/sitemap.xml"), encoding="utf-8").read()
    paths = [urlsplit(u).path for u in re.findall(r"<loc>(.*?)</loc>", sitemap)]
    servers = set()
    for p in paths:
        st, h, body = fetch(urljoin(base, p.lstrip("/")))
        servers.add((h.get("server") or "").lower())
        m = re.search(rb'<link rel="canonical" href="([^"]+)"', body)
        canon = m.group(1).decode() if m else ""
        ok(st == 200 and canon == urljoin(PROD, p.lstrip("/")), f"{p} {st} canonical={canon or 'なし'}")

    for p in ["og.png", "sitemap.xml", "robots.txt", "img/hero-bg-1280.webp"]:
        st, h, _ = fetch(urljoin(base, p))
        ok(st == 200, f"/{p} {st}")

    st, h, body = fetch(urljoin(base, "no-such-page-check-deploy/"))
    is404 = b"<title>\xe3\x83\x9a\xe3\x83\xbc\xe3\x82\xb8\xe3\x81\x8c\xe8\xa6\x8b\xe3\x81\xa4\xe3\x81\x8b\xe3\x82\x8a\xe3\x81\xbe\xe3\x81\x9b\xe3\x82\x93" in body  # ページが見つかりません
    ok(st == 404 and is404 and b'name="robots" content="noindex"' in body,
       f"存在しないURL → {st}（404.html {'あり' if is404 else 'なし'}）")

    st, h, _ = fetch(urljoin(base, "pr-planner/index.html"))
    loc = h.get("location") or ""
    ok(st == 200 or (300 <= st < 400 and urlsplit(loc).path == "/pr-planner/"),
       f"/pr-planner/index.html → {st}{' ' + loc if loc else ''}")

    if expect:
        hit = any(expect in s for s in servers)
        ok(hit, f"配信元 {expect}（server ヘッダー: {', '.join(sorted(servers)) or 'なし'}）")
    else:
        print(f"--  配信元（server ヘッダー）: {', '.join(sorted(servers)) or 'なし'}")

    print(f"RESULT OK（{base}）" if not ng else f"RESULT NG（{len(ng)}件）")
    sys.exit(1 if ng else 0)


if __name__ == "__main__":
    main()
