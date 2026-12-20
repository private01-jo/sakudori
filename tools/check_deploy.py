#!/usr/bin/env python3
"""公開中のサイトを外から確認する（Cloudflare Pages への移行の確認用。自分のサイトだけに使う）。

使い方:
  python3 tools/check_deploy.py https://ukaru.upapp.jp/
  python3 tools/check_deploy.py https://sakudori.pages.dev/ --expect cloudflare
  python3 tools/check_deploy.py https://ukaru.upapp.jp/ --expect github

確認すること:
  - site/sitemap.xml の全URL（本番のURLを、指定したURLの上に置き換えて開く）が 200 で、
    canonical と og:url がどちらも1つだけで、空でなく、そのページの本番のURL（https://ukaru.upapp.jp/...）であること
  - サイトマップ（手元の site/sitemap.xml と本番の sitemap.xml の両方）が XML として読め、
    各 <url> に空でない <loc>（本番のドメイン）が1つずつあり、lastmod が YYYY-MM-DD で、
    手元に実在するページ（site/…/index.html）を指していること。空の項目・重複もNG
  - 公開ページに GA4 のタグ（測定ID G-ZD928X36EB）が1つずつと、同意モードの default（広告は denied）が入っていること。404 には入っていないこと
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
import xml.etree.ElementTree as ET
from urllib.parse import urljoin, urlsplit

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROD = "https://ukaru.upapp.jp/"
UA = "sakudori-check-deploy/1.0"
GA4_ID = b"G-ZD928X36EB"  # tools/stamp_site.py の GA4_ID と同じ
GA4_CONSENT = (b'gtag("consent","default",{ad_storage:"denied",ad_user_data:"denied",'
               b'ad_personalization:"denied",analytics_storage:"granted"});')  # stamp_site.py の GA4_CONSENT と同じ


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


OPENER = urllib.request.build_opener(NoRedirect)
NS = "{http://www.sitemaps.org/schemas/sitemap/0.9}"


def show(vals):
    """canonical・og:url の表示用（タグがない＝なし、値が空＝（空））"""
    return "／".join(v or "（空）" for v in vals) if vals else "なし"


def sitemap_problems(xml_bytes):
    """サイトマップの形を確かめ、(問題のリスト, loc のリスト) を返す"""
    try:
        root = ET.fromstring(xml_bytes)
    except ET.ParseError as e:
        return [f"XMLとして読めない（{e}）"], []
    if root.tag != NS + "urlset":
        return [f"ルート要素が urlset でない（{root.tag}）"], []
    probs, locs = [], []
    for i, u in enumerate(root, 1):
        if u.tag != NS + "url":
            probs.append(f"{i}番目が <url> でない（{u.tag}）")
            continue
        loc_el = u.findall(NS + "loc")
        loc = (loc_el[0].text or "").strip() if len(loc_el) == 1 else ""
        if not loc:
            probs.append(f"{i}番目の <url> に <loc> がない・空・複数")
            continue
        if not loc.startswith(PROD):
            probs.append(f"{i}番目の loc が本番のドメインでない: {loc}")
        if loc in locs:
            probs.append(f"{i}番目の loc が重複: {loc}")
        path = urlsplit(loc).path
        if not os.path.isfile(os.path.join(ROOT, "site", path.lstrip("/"), "index.html")):
            probs.append(f"{i}番目の loc のページが site/ にない: {loc}")
        lm = u.find(NS + "lastmod")
        if lm is None or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", (lm.text or "").strip()):
            probs.append(f"{i}番目の lastmod がない・形式が違う: {loc}")
        locs.append(loc)
    if not locs:
        probs.append("<url> が1つもない")
    return probs, locs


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

    local_probs, local_locs = sitemap_problems(open(os.path.join(ROOT, "site/sitemap.xml"), "rb").read())
    ok(not local_probs, "手元の sitemap.xml の形" + ("" if not local_probs else "：" + "／".join(local_probs)))
    st, _, live_xml = fetch(urljoin(base, "sitemap.xml"))
    live_probs, live_locs = sitemap_problems(live_xml) if st == 200 else ([f"取得できない（{st}）"], [])
    ok(not live_probs, "公開中の sitemap.xml の形" + ("" if not live_probs else "：" + "／".join(live_probs)))
    # 手元と公開中の両方に載っているURLを開く（どちらかにしかないURLは、未公開の変更か消し忘れ）
    paths = list(dict.fromkeys(urlsplit(u).path for u in local_locs + live_locs))
    servers = set()
    for p in paths:
        st, h, body = fetch(urljoin(base, p.lstrip("/")))
        servers.add((h.get("server") or "").lower())
        own = urljoin(PROD, p.lstrip("/"))
        canon = [c.decode() for c in re.findall(rb'<link rel="canonical" href="([^"]*)"', body)]
        ogurl = [c.decode() for c in re.findall(rb'<meta property="og:url" content="([^"]*)"', body)]
        # どちらも1つだけで、空でなく、自分の本番URLと同じであること
        n_ga = body.count(b"googletagmanager.com/gtag/js?id=" + GA4_ID)
        ok(n_ga == 1 and body.count(b"googletagmanager.com/gtag/js") == 1 and GA4_CONSENT in body,
           f"{p} GA4 のタグ {n_ga}個・同意モードの default {'あり' if GA4_CONSENT in body else 'なし'}")
        ok(st == 200 and canon == [own] and ogurl == [own],
           f"{p} {st} canonical={show(canon)} og:url={show(ogurl)}"
           + ("" if canon == [own] and ogurl == [own] else f"（{own} のはず）"))

    for p in ["og.png", "sitemap.xml", "robots.txt", "img/hero-bg-1280.webp"]:
        st, h, _ = fetch(urljoin(base, p))
        ok(st == 200, f"/{p} {st}")

    st, h, body = fetch(urljoin(base, "no-such-page-check-deploy/"))
    is404 = b"<title>\xe3\x83\x9a\xe3\x83\xbc\xe3\x82\xb8\xe3\x81\x8c\xe8\xa6\x8b\xe3\x81\xa4\xe3\x81\x8b\xe3\x82\x8a\xe3\x81\xbe\xe3\x81\x9b\xe3\x82\x93" in body  # ページが見つかりません
    ok(b"googletagmanager.com" not in body, "404.html に GA4 のタグがない")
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
