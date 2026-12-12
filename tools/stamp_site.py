#!/usr/bin/env python3
"""最終更新日・更新履歴・書籍データを各ページに書き込み、ITパスポートを再ビルドする。

一元管理するデータ:
  tools/site_meta.json  最終更新日（lastModified）と更新履歴（updates、新しい順）
  tools/books.json      公式教材・よく選ばれている参考書（試験ごと）
  tools/catalog.json    トップの試験カタログ（exams）と近日対応予定（upcoming）

書き込む場所（各ページのマーカーの間を毎回作り直す）:
  <!--LASTMOD-->…<!--/LASTMOD-->      最終更新日の表示（トップ・各アプリの上部）
  <!--PAGE_LD-->…<!--/PAGE_LD-->      WebPage の JSON-LD（dateModified）
  <!--UPDATES-->…<!--/UPDATES-->      トップの更新履歴（最新5件＋「すべて見る」）
  /*__BOOKS__*/…/*__/BOOKS__*/          アプリ内の書籍データ（const BOOKS=[...]）
  <!--HEAD_META-->…<!--/HEAD_META-->  canonical と OGP（title・description から作る。全ページ）
  <!--CATALOG-->…<!--/CATALOG-->      トップの試験カタログ（JavaScriptなしで読める静的HTML。問題数はアプリのビルド後に数えて入れる）
  <!--UPCOMING-->…<!--/UPCOMING-->    トップの近日対応予定
あわせて site/sitemap.xml を PAGES から作り直す。

使い方: python3 tools/stamp_site.py
"""
import datetime
import html
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE_URL = "https://ukaru.upapp.jp/"
SHOW_LATEST = 5

# ページ: (ファイル, 公開URL, 種類)
#   None=トップ / 試験キー=アプリ（書籍あり） / "article"=解説ページ（最終更新日あり） / "static"=運営者情報など（head だけ）
# ページを増やしたらここに足す（sitemap.xml にも載る）
PAGES = [
    ("site/index.html", SITE_URL, None),
    ("site/pr-planner/index.html", SITE_URL + "pr-planner/", "pr-planner"),
    ("tools/it-passport.template.html", SITE_URL + "it-passport/", "it-passport"),
    ("tools/ma-kentei.template.html", SITE_URL + "ma-kentei/", "ma-kentei"),
    ("site/it-strategist/index.html", SITE_URL + "it-strategist/", "article"),
    ("site/editorial-policy/index.html", SITE_URL + "editorial-policy/", "static"),
    ("site/about/index.html", SITE_URL + "about/", "static"),
    ("site/privacy/index.html", SITE_URL + "privacy/", "static"),
]
SITE_NAME = "サクッとドリル"
# Amazonアソシエイト・プログラムの規約で求められる表示。全ページのフッターに入れる（stamp_site.py が確認する）
ASSOCIATE_NOTE = "Amazonのアソシエイトとして、サクッとドリルは適格販売により収入を得ています。"
# シェア画像 site/og.png は python3 tools/make_og.py で作る（tools/og/og.html が原稿）
OG_ALT = "サクッとドリル：PRプランナー1次試験対策アプリの問題画面"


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


def esc(v):
    return html.escape(str(v), quote=True)


def head_meta(title, desc, url, is_top):
    tags = [
        f'<link rel="canonical" href="{esc(url)}">',
        f'<meta property="og:type" content="{"website" if is_top else "article"}">',
        f'<meta property="og:site_name" content="{SITE_NAME}">',
        f'<meta property="og:title" content="{esc(title)}">',
        f'<meta property="og:description" content="{esc(desc)}">',
        f'<meta property="og:url" content="{esc(url)}">',
        '<meta property="og:locale" content="ja_JP">',
        f'<meta property="og:image" content="{SITE_URL}og.png">',
        '<meta property="og:image:width" content="1200">',
        '<meta property="og:image:height" content="630">',
        f'<meta property="og:image:alt" content="{OG_ALT}">',
        '<meta name="twitter:card" content="summary_large_image">',
    ]
    return "\n" + "\n".join(tags) + "\n"


def fact_row(label, value, cls=""):
    if not value:
        return ""
    c = f' class="{cls}"' if cls else ""
    return f"<div><dt>{label}</dt><dd{c}>{esc(value)}</dd></div>"


def app_counts():
    """ビルド済みのアプリから収録問題数を数える（tools/check_counts.py と同じ数え方）"""
    def read(rel):
        return open(os.path.join(ROOT, rel), encoding="utf-8").read()
    pr_qs = re.search(r"const QS=\[(.*?)\n\];", read("site/pr-planner/index.html"), re.S).group(1)
    return {
        "pr": len(re.findall(r"^\{(?:id:\"PR-\d+-\d+\",)?c:\d+", pr_qs, re.M)),
        "ip": len(json.loads(re.search(r"const QS=(\[.*?\]);\n", read("site/it-passport/index.html"), re.S).group(1))),
        "ma": len(json.loads(re.search(r"const QS=(\[.*?\]);\n", read("site/ma-kentei/index.html"), re.S).group(1))),
    }


def deadline_row(iso):
    """申込締切の行。日本時間で締切日を過ぎていたら出さない（公開後に過ぎた分はトップのJavaScriptが隠す）"""
    if not iso:
        return ""
    d = datetime.date.fromisoformat(iso)
    today_jst = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).date()
    if today_jst > d:
        return ""
    label = f"{d.year}年{d.month}月{d.day}日（{'月火水木金土日'[d.weekday()]}）"
    return f'<div class="deadline" data-deadline="{iso}"><dt>申込締切</dt><dd>{label}</dd></div>'


def exam_card(e, counts):
    if e["status"] == "soon":
        return f'\n      <article class="card soon">{esc(e.get("label") or "準備中")}</article>'
    spec = "／".join(x for x in (e.get("format"), e.get("questions"), e.get("duration")) if x)
    rows = "".join([fact_row("次回試験", e.get("nextExam")), fact_row("申込期間", e.get("application")),
                    fact_row("方式・問題", spec), fact_row("合格基準", e.get("passLine")), fact_row("受験料", e.get("fee"))])
    checked = f'<p class="checked">※ 情報確認日：{esc(e["checkedAt"])}時点</p>' if e.get("checkedAt") else ""
    official = (f'<a class="btn btn-ghost" href="{esc(e["officialUrl"])}" target="_blank" rel="noopener noreferrer">公式サイト</a>'
                if e.get("officialUrl") else "")
    count = f'{counts[e["countKey"]]}問' if e.get("countKey") else ""
    key = "".join([fact_row("問題数", count), fact_row("次の試験", e.get("nextShort"), "next"), deadline_row(e.get("deadline"))])
    tags = "".join(f'<span class="tag {c}"><span class="tag-t">{esc(e[k])}</span></span>' for k, c in (("category", "cat"), ("questionType", "qtype")) if e.get(k))
    start = f'<a class="btn btn-primary" href="{esc(e["appUrl"])}">学習を始める</a>' if e.get("appUrl") else ""
    data = (f' data-app="{esc(e["appUrl"])}" data-resume-key="{esc(e["resumeKey"])}" data-name="{esc(e["name"])}"'
            if e.get("resumeKey") and e.get("appUrl") else "")
    return f"""
      <article class="card exam"{data}>
        <div class="tags">{tags}</div>
        <h3>{esc(e["name"])}</h3>
        <p class="org">{esc(e["org"])}</p>
        <dl class="key">{key}</dl>
        {start}
        <details class="more"><summary>試験の詳細・公式サイト</summary><dl class="facts">{rows}</dl>{checked}<div class="actions">{official}</div></details>
      </article>"""


def upcoming_card(u):
    link = (f'<div class="actions"><a class="btn btn-ghost" href="{esc(u["pageUrl"])}">{esc(u["pageLabel"])}</a></div>'
            if u.get("pageUrl") else "")
    return f"""
      <article class="card upcoming">
        <span class="badge">{esc(u["badge"])}</span>
        <h3>{esc(u["name"])}</h3>
        <p class="org">{esc(u["org"])}</p>
        <p class="desc">{esc(u["desc"])}</p>
        <dl class="facts">{fact_row("開始時期", u.get("start"), "next")}</dl>
        {link}
        <p class="checked upcoming-checked">※ 情報確認日：{esc(u["checkedAt"])}</p>
      </article>"""


def sitemap(last):
    urls = "".join(f"  <url><loc>{esc(url)}</loc><lastmod>{last}</lastmod></url>\n" for _, url, _ in PAGES)
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + urls + "</urlset>\n")


def main():
    meta = json.load(open(os.path.join(ROOT, "tools/site_meta.json"), encoding="utf-8"))
    books_json = json.load(open(os.path.join(ROOT, "tools/books.json"), encoding="utf-8"))
    books, tag = books_json["books"], books_json["associateTag"]
    if not re.fullmatch(r"[a-z0-9]+-22", tag):
        sys.exit(f"associateTag の形式が正しくない: {tag}")
    catalog = json.load(open(os.path.join(ROOT, "tools/catalog.json"), encoding="utf-8"))
    last = meta["lastModified"]
    updates = sorted(meta["updates"], key=lambda u: u["date"], reverse=True)
    if updates and updates[0]["date"] != last:
        sys.exit(f"lastModified {last} が更新履歴の最新日 {updates[0]['date']} と合わない")
    for b in books:
        if b["kind"] == "note":
            continue
        if not re.fullmatch(r"https://www\.amazon\.co\.jp/dp/[0-9X]{10}", b["url"]) or not b["url"].endswith(b["isbn10"]):
            sys.exit(f"Amazonリンクが /dp/ISBN-10 になっていない: {b['title']}")
        if b.get("cover", "") and not b["cover"].startswith("https://"):
            sys.exit(f"cover は https の画像URLか空にする: {b['title']}")
        if b.get("errataUrl") and not b["errataUrl"].startswith("https://"):
            sys.exit(f"正誤表のURLが https でない: {b['title']}")

    for rel, url, exam in PAGES:
        path = os.path.join(ROOT, rel)
        s = open(path, encoding="utf-8").read()
        static = exam == "static"
        s = replace_block(s, "<!--LASTMOD-->", "<!--/LASTMOD-->", time_tag(last), rel, required=not static)
        # it-passport・ma-kentei のテンプレートの {{IP_COUNT}} {{MA_COUNT}} などは build_*.py が埋める（OGP内も同じく置換される）
        title = html.unescape(re.search(r"<title>(.*?)</title>", s).group(1))
        desc = html.unescape(re.search(r'<meta name="description" content="(.*?)">', s).group(1))
        if ASSOCIATE_NOTE not in s:
            sys.exit(f"{rel}: フッターにAmazonアソシエイトの表示がない")
        if not re.search(r'<html lang="ja">', s):
            sys.exit(f"{rel}: <html lang=\"ja\"> がない")
        s = replace_block(s, "<!--HEAD_META-->", "<!--/HEAD_META-->", head_meta(title, desc, url, exam is None), rel)
        ld = {"@context": "https://schema.org", "@type": "WebPage", "name": title, "url": url, "dateModified": last,
              "isPartOf": {"@type": "WebSite", "name": "サクッとドリル", "url": SITE_URL}}
        s = replace_block(s, "<!--PAGE_LD-->", "<!--/PAGE_LD-->",
                          '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False) + "</script>", rel,
                          required=not static)
        if exam is None:
            s = replace_block(s, "<!--UPDATES-->", "<!--/UPDATES-->", updates_html(updates), rel)
            s = replace_block(s, "<!--UPCOMING-->", "<!--/UPCOMING-->",
                              "".join(upcoming_card(u) for u in catalog["upcoming"]) + "\n    ", rel)
        elif exam in ("article", "static"):
            pass  # 解説ページ・運営者情報など：書籍なし
        else:
            # Amazonリンクには、書き込むときにアソシエイトのトラッキングIDを付ける（books.json の url には付けない）
            mine = [{k: (f"{v}?tag={tag}" if k == "url" and v else v) for k, v in b.items() if k != "exam"}
                    for b in books if b["exam"] == exam]
            payload = json.dumps(mine, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
            s = replace_block(s, "/*__BOOKS__*/", "/*__/BOOKS__*/", f"const BOOKS={payload};", rel)
        open(path, "w", encoding="utf-8").write(s)
        print("stamped", rel)

    open(os.path.join(ROOT, "site/sitemap.xml"), "w", encoding="utf-8").write(sitemap(last))
    print("wrote site/sitemap.xml")

    subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools/build_it_passport.py")], check=True)
    subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools/build_ma_kentei.py")], check=True)

    # 試験カタログは問題数をビルド済みのアプリから数えるため、ビルドのあとに書き込む
    top = os.path.join(ROOT, "site/index.html")
    counts = app_counts()
    s = open(top, encoding="utf-8").read()
    s = replace_block(s, "<!--CATALOG-->", "<!--/CATALOG-->",
                      "".join(exam_card(e, counts) for e in catalog["exams"]) + "\n    ", "site/index.html")
    open(top, "w", encoding="utf-8").write(s)
    print("stamped catalog", counts)


if __name__ == "__main__":
    main()
