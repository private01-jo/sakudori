#!/usr/bin/env python3
"""最終更新日・更新履歴・書籍データを各ページに書き込み、ITパスポートを再ビルドする。

一元管理するデータ:
  tools/site_meta.json  最終更新日（lastModified）と更新履歴（updates、新しい順）
  tools/books.json      公式教材・よく選ばれている参考書（試験ごと）

書き込む場所（各ページのマーカーの間を毎回作り直す）:
  <!--LASTMOD-->…<!--/LASTMOD-->      最終更新日の表示（トップ・各アプリの上部）
  <!--PAGE_LD-->…<!--/PAGE_LD-->      WebPage の JSON-LD（dateModified）
  <!--UPDATES-->…<!--/UPDATES-->      トップの更新履歴（最新5件＋「すべて見る」）
  /*__BOOKS__*/…/*__/BOOKS__*/          アプリ内の書籍データ（const BOOKS=[...]）

使い方: python3 tools/stamp_site.py
"""
import html
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE_URL = "https://ukaru.upapp.jp/"
SHOW_LATEST = 5

# ページ: (ファイル, 公開URL, 書籍の試験キー)
PAGES = [
    ("site/index.html", SITE_URL, None),
    ("site/pr-planner/index.html", SITE_URL + "pr-planner/", "pr-planner"),
    ("tools/it-passport.template.html", SITE_URL + "it-passport/", "it-passport"),
    ("site/it-strategist/index.html", SITE_URL + "it-strategist/", "article"),
]


def ja_date(iso):
    y, m, d = (int(x) for x in iso.split("-"))
    return f"{y}年{m}月{d}日"


def time_tag(iso):
    return f'<time datetime="{iso}">{ja_date(iso)}</time>'


def replace_block(s, start, end, body, path, required=True):
    pat = re.compile(re.escape(start) + r".*?" + re.escape(end), re.S)
    if not pat.search(s):
        if required:
            sys.exit(f"{path}: マーカー {start} が見つからない")
        return s
    return pat.sub(lambda _: start + body + end, s)


def updates_html(updates):
    li = lambda u: f"        <li>{time_tag(u['date'])}{html.escape(u['text'])}</li>"
    head, rest = updates[:SHOW_LATEST], updates[SHOW_LATEST:]
    out = "\n      <ul class=\"update-list\">\n" + "\n".join(li(u) for u in head) + "\n      </ul>\n"
    if rest:
        out += ("      <details class=\"update-more\">\n        <summary>すべて見る（ほか" + str(len(rest)) + "件）</summary>\n"
                "        <ul class=\"update-list\">\n" + "\n".join("  " + li(u) for u in rest) + "\n        </ul>\n      </details>\n")
    return out + "      "


def main():
    meta = json.load(open(os.path.join(ROOT, "tools/site_meta.json"), encoding="utf-8"))
    books = json.load(open(os.path.join(ROOT, "tools/books.json"), encoding="utf-8"))["books"]
    last = meta["lastModified"]
    updates = sorted(meta["updates"], key=lambda u: u["date"], reverse=True)
    if updates and updates[0]["date"] != last:
        sys.exit(f"lastModified {last} が更新履歴の最新日 {updates[0]['date']} と合わない")
    for b in books:
        if b["kind"] == "note":
            continue
        if not re.fullmatch(r"https://www\.amazon\.co\.jp/dp/[0-9X]{10}", b["url"]) or not b["url"].endswith(b["isbn10"]):
            sys.exit(f"Amazonリンクが /dp/ISBN-10 になっていない: {b['title']}")

    for rel, url, exam in PAGES:
        path = os.path.join(ROOT, rel)
        s = open(path, encoding="utf-8").read()
        s = replace_block(s, "<!--LASTMOD-->", "<!--/LASTMOD-->", time_tag(last), rel)
        # it-passport のテンプレートの {{IP_COUNT}} などは build_it_passport.py が埋める
        title = re.search(r"<title>(.*?)</title>", s).group(1)
        ld = {"@context": "https://schema.org", "@type": "WebPage", "name": title, "url": url, "dateModified": last,
              "isPartOf": {"@type": "WebSite", "name": "サクッとドリル", "url": SITE_URL}}
        s = replace_block(s, "<!--PAGE_LD-->", "<!--/PAGE_LD-->",
                          '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False) + "</script>", rel)
        if exam is None:
            s = replace_block(s, "<!--UPDATES-->", "<!--/UPDATES-->", updates_html(updates), rel)
        elif exam == "article":
            pass  # 解説ページ：最終更新日と dateModified だけ
        else:
            mine = [{k: v for k, v in b.items() if k != "exam"} for b in books if b["exam"] == exam]
            payload = json.dumps(mine, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
            s = replace_block(s, "/*__BOOKS__*/", "/*__/BOOKS__*/", f"const BOOKS={payload};", rel)
        open(path, "w", encoding="utf-8").write(s)
        print("stamped", rel)

    subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools/build_it_passport.py")], check=True)


if __name__ == "__main__":
    main()
