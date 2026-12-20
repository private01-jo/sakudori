#!/usr/bin/env python3
"""最終更新日・更新履歴・書籍データを各ページに書き込み、ITパスポートを再ビルドする。

一元管理するデータ:
  tools/site_meta.json  最終更新日（lastModified）と更新履歴（updates、新しい順）
  tools/books.json      公式教材・よく選ばれている参考書（試験ごと）
  tools/catalog.json    トップの試験カタログ（exams）と近日対応予定（upcoming）

書き込む場所（各ページのマーカーの間を毎回作り直す）:
  <!--LASTMOD-->…<!--/LASTMOD-->      最終更新日の表示（トップ・各アプリの上部）
  <!--PAGE_LD-->…<!--/PAGE_LD-->      WebPage の JSON-LD（dateModified）
  <!--UPDATES-->…<!--/UPDATES-->      トップの更新履歴（最新3件＋「すべて見る」）
  /*__BOOKS__*/…/*__/BOOKS__*/          アプリ内の書籍データ（const BOOKS=[...]）
  /*__CONFETTI__*/…/*__/CONFETTI__*/    アプリ共通の正解の紙吹雪（tools/confetti.js）
  <!--HEAD_META-->…<!--/HEAD_META-->  canonical と OGP（title・description から作る。全ページ）
  <!--GA4-->…<!--/GA4-->  Googleアナリティクスのタグ（PAGES の全ページ。404.html には入れない。なければ </head> の直前に置く）
  <!--CATALOG-->…<!--/CATALOG-->      トップの試験カタログ（JavaScriptなしで読める静的HTML。問題数はアプリのビルド後に数えて入れる）
  <!--UPCOMING-->…<!--/UPCOMING-->    トップの近日対応予定
  <!--BOOKS_GUIDE-->…<!--/BOOKS_GUIDE-->  参考書ガイド（site/books/）の本文。books.json から試験ごと（catalog.json の順）に作る
  <!--BOOKS_LD-->…<!--/BOOKS_LD-->        参考書ガイドの JSON-LD（ItemList）
  <!--BOOKS_BANNER-->…<!--/BOOKS_BANNER-->  トップの参考書ガイドへの入口（books.json の本のカードを本棚のように並べたバナー）
  <!--UI_CSS-->…<!--/UI_CSS-->  <!--UI_JS-->…<!--/UI_JS-->
      全ページ共通の部品（tools/site_ui.css・site_ui.js が原本）：画面上部へ戻るボタン、<details> の開閉の動き、
      ページ内リンクのなめらかなスクロール（アプリ以外。アプリは画面切り替えで先頭へ飛ぶため付けない）
あわせて site/sitemap.xml を PAGES から作り直す（lastmod はページごとに、中身が最後に変わったコミットの日付）。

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
# Googleアナリティクス（GA4）。公開する全ページ（PAGES）の <head> の <!--GA4--> に同じタグを書き込む（手で貼らない）。
# 404.html には入れない（PAGES にないページには書かない）。本番のドメインでだけ動くので、localhost や確認用のURLでは何も送らない。
# 広告の機能は使わない：同意モードの初めの状態は ad_storage・ad_user_data・ad_personalization を denied、
# analytics_storage を granted にし、config より前に置く。イベント計測（book_click など）はまだ入れていない。
# 送る内容を変えたら、プライバシーポリシーの「2. アクセス解析（Googleアナリティクス）について」も直す
GA4_ID = "G-ZD928X36EB"
GA4_HOST = "ukaru.upapp.jp"
GA4_CONSENT = ('gtag("consent","default",{ad_storage:"denied",ad_user_data:"denied",'
               'ad_personalization:"denied",analytics_storage:"granted"});')


def ga4_tag():
    return ("<script>\n"
            "/* Googleアナリティクス（GA4）。本番のドメインでだけ読み込む。送る内容はプライバシーポリシーの「2.」のとおり */\n"
            "(function(){\n"
            "if(location.hostname!==\"" + GA4_HOST + "\")return;\n"
            "window.dataLayer=window.dataLayer||[];window.gtag=function(){dataLayer.push(arguments)};\n"
            + GA4_CONSENT + "\n"
            "gtag(\"js\",new Date());\n"
            "gtag(\"config\",\"" + GA4_ID + "\",{page_location:location.origin+location.pathname,"
            "allow_google_signals:false,allow_ad_personalization_signals:false});\n"
            "var s=document.createElement(\"script\");s.async=true;"
            "s.src=\"https://www.googletagmanager.com/gtag/js?id=" + GA4_ID + "\";document.head.appendChild(s);\n"
            "})();\n</script>")


def stamp_ga4(s, rel):
    """<!--GA4--> がなければ </head> の直前に置いてから、タグを書き込む"""
    if "<!--GA4-->" not in s:
        if s.count("</head>") != 1:
            sys.exit(f"{rel}: </head> が1つでないため GA4 のタグを置けない")
        s = s.replace("</head>", "<!--GA4--><!--/GA4-->\n</head>")
    return replace_block(s, "<!--GA4-->", "<!--/GA4-->", ga4_tag(), rel)


def check_ga4():
    """公開する全ページ（ビルド後の site/ 側）に GA4 のタグが1つずつ入っているか（書き漏れ・二重のチェック）"""
    tag = "<!--GA4-->" + ga4_tag() + "<!--/GA4-->"
    for rel in [served_file(url) for _, url, _ in PAGES]:
        s = open(os.path.join(ROOT, rel), encoding="utf-8").read()
        if s.count(tag) != 1 or s.count("googletagmanager.com/gtag/js") != 1:
            sys.exit(f"{rel}: GA4 のタグがない・古い・二重になっている")
        if s.index(tag) > s.index("</head>"):
            sys.exit(f"{rel}: GA4 のタグが <head> の中にない")
        if s.index(GA4_CONSENT) > s.index('gtag("config"'):
            sys.exit(f"{rel}: 同意モードの default が config より後にある")
    # PAGES にないページ（404.html など）には入れない
    listed = {served_file(url) for _, url, _ in PAGES}
    for dp, _, fs in os.walk(os.path.join(ROOT, "site")):
        for fn in fs:
            rel = os.path.relpath(os.path.join(dp, fn), ROOT)
            if fn.endswith(".html") and rel not in listed and "googletagmanager.com" in open(os.path.join(dp, fn), encoding="utf-8").read():
                sys.exit(f"{rel}: 公開ページ（PAGES）以外に GA4 のタグが入っている")
SHOW_LATEST = 3

# ページ: (ファイル, 公開URL, 種類)
#   None=トップ / 試験キー=アプリ（書籍あり） / "article"=解説ページ（最終更新日あり） / "static"=運営者情報など（head だけ）
# ページを増やしたらここに足す（sitemap.xml にも載る）
PAGES = [
    ("site/index.html", SITE_URL, None),
    ("site/pr-planner/index.html", SITE_URL + "pr-planner/", "pr-planner"),
    ("tools/it-passport.template.html", SITE_URL + "it-passport/", "it-passport"),
    # ITパスポート新試験（ベータ）。書籍は現行のITパスポートと同じもの（books.json の exam=it-passport）を出す
    ("tools/it-passport-2027.template.html", SITE_URL + "it-passport-2027/", "it-passport"),
    ("tools/ma-kentei.template.html", SITE_URL + "ma-kentei/", "ma-kentei"),
    ("site/it-strategist/index.html", SITE_URL + "it-strategist/", "article"),
    ("site/books/index.html", SITE_URL + "books/", "books"),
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


def date_range(text):
    """「2027年2月6日（土）〜21日（日）」を「〜」のあとでだけ改行させる（短い範囲だけ。長い文はそのまま）"""
    parts = text.split("〜")
    if len(parts) != 2 or max(len(p) for p in parts) > 13:
        return esc(text)
    return f'<span class="nb">{esc(parts[0])}〜</span><span class="nb">{esc(parts[1])}</span>'


def fact_row(label, value, cls="", fmt=esc):
    if not value:
        return ""
    c = f' class="{cls}"' if cls else ""
    return f"<div><dt>{label}</dt><dd{c}>{fmt(value)}</dd></div>"


def app_counts():
    """ビルド済みのアプリから収録問題数を数える（tools/check_counts.py と同じ数え方）"""
    def read(rel):
        return open(os.path.join(ROOT, rel), encoding="utf-8").read()
    pr_qs = re.search(r"const QS=\[(.*?)\n\];", read("site/pr-planner/index.html"), re.S).group(1)
    return {
        "pr": len(re.findall(r"^\{(?:id:\"PR-\d+-\d+\",)?c:\d+", pr_qs, re.M)),
        "ip": len(json.loads(re.search(r"const QS=(\[.*?\]);\n", read("site/it-passport/index.html"), re.S).group(1))),
        "ip27": len(json.loads(re.search(r"const QS=(\[.*?\]);\n", read("site/it-passport-2027/index.html"), re.S).group(1))),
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
    key = "".join([fact_row("問題数", count), fact_row("次の試験", e.get("nextShort"), "next", date_range), deadline_row(e.get("deadline"))])
    tags = "".join(f'<span class="tag {c}"><span class="tag-t">{esc(e[k])}</span></span>' for k, c in (("category", "cat"), ("questionType", "qtype")) if e.get(k))
    start = f'<a class="btn btn-primary" href="{esc(e["appUrl"])}">学習を始める</a>' if e.get("appUrl") else ""
    # 別の版のアプリへの1行（ITパスポートの新試験ベータなど）。ボタンの位置がそろうよう、ボタンの上に置く
    beta = (f'<p class="beta-link"><a href="{esc(e["betaUrl"])}">{esc(e["betaLabel"])} <span aria-hidden="true">→</span></a></p>'
            if e.get("betaUrl") else "")
    data = (f' data-app="{esc(e["appUrl"])}" data-resume-key="{esc(e["resumeKey"])}" data-name="{esc(e["name"])}"'
            if e.get("resumeKey") and e.get("appUrl") else "")
    # カード本体（.exam-body）と詳細（details）を分け、横に並んだカードは本体の高さだけそろえる（詳細は開いたカードだけ伸びる）
    return f"""
      <article class="exam"{data}>
        <div class="card exam-body">
        <div class="tags">{tags}</div>
        <h3>{esc(e["name"])}</h3>
        <p class="org">{esc(e["org"])}</p>
        <dl class="key">{key}</dl>
        {beta}{start}
        </div>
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


# 参考書ガイドに使わない言葉（根拠を示せないため）。価格・星も出さない
BOOKS_GUIDE_NG = re.compile(r"売れ筋|人気|ランキング|[￥¥]\s?\d|円（税|★|☆")


def book_cover_html(b):
    """本のカード（各アプリの bookCover() と同じ見た目）。cover があれば画像"""
    if b.get("cover"):
        return f'<div class="book-cover" aria-hidden="true"><img src="{esc(b["cover"])}" alt="" width="84" height="128" loading="lazy"></div>'
    return ('<div class="book-cover" aria-hidden="true">'
            f'<div class="bc-ed">{esc(b.get("coverEdition") or b.get("edition") or "")}</div>'
            f'<div class="bc-t">{esc(b.get("coverTitle") or b["title"])}</div>'
            f'<div class="bc-band"><span>{esc(b["publisher"])}</span></div><div class="bc-foot"></div></div>')


# 背表紙の色（紺を基本に、朱・生成り・金を少し混ぜる）と高さ・幅（本棚らしく少しずつ変える）。7冊を超えたら繰り返す
SPINE_STYLES = [("navy", 186, 0), ("shu", 204, 4), ("navy", 178, 2), ("kinari", 210, 0), ("navy2", 194, 3), ("gold", 172, 1), ("navy", 200, 4)]
BANNER_NG = r"人気|おすすめ|オススメ|売れ筋|ランキング"  # トップの参考書バナーで使わない言葉
SPINE_MAX = 11  # 背の1行の文字数の上限（英数字は0.6文字で数える）。超えたら books.json の spineLines で行を分ける


def spine_lines(b):
    """背表紙の書名の行（縦書きの列）。spineLines があればそれ、なければ書名を空白で分ける"""
    lines = b.get("spineLines") or (b.get("coverTitle") or b["title"]).split()
    for ln in lines:
        w = sum(0.6 if ord(c) < 0x2000 else 1 for c in ln)
        if w > SPINE_MAX:
            sys.exit(f"背表紙の1行が長すぎる（{ln}）。books.json の spineLines で行を分ける: {b['title']}")
    return lines


def books_banner(books):
    """トップの参考書ガイドへの入口。本の背表紙を本棚のように並べる（書名は縦書き。表紙画像は使わない）。
    背の高さは最小値で、書名・出版社が長ければ伸びるので、文字は切れない"""
    spines = ""
    for i, b in enumerate(x for x in books if x["kind"] != "note"):
        color, h, w = SPINE_STYLES[i % len(SPINE_STYLES)]
        t = "".join(f'<span>{esc(ln)}</span>' for ln in spine_lines(b))
        spines += (f'<span class="spine sp-{color}" style="--h:{h};--w:{w};--i:{i}">'
                   f'<span class="sp-t">{t}</span><span class="sp-p">{esc(b["publisher"])}</span></span>')
    listed = [x for x in books if x["kind"] != "note"]
    n_exams, n_books = len({x["exam"] for x in listed}), len(listed)
    text = ('<span class="shelf-text"><span class="shelf-t">試験別 参考書ガイド</span>'
            '<span class="shelf-lead"><span class="shelf-nw">どの本から学び始めればいいか、</span><span class="shelf-nw">迷ったときに。</span></span>'
            '<span class="shelf-d">公式テキストの有無や、どんな人に向く本かを、試験ごとにまとめました。</span>'
            f'<span class="shelf-count">{n_exams}試験・{n_books}冊を掲載<span class="shelf-arr" aria-hidden="true"> →</span></span></span>')
    if re.search(BANNER_NG, text):
        sys.exit("参考書ガイドのバナーに根拠を示せない言葉（人気・おすすめ・売れ筋など）がある")
    return ('\n    <a class="shelf-link" href="books/">'
            f'<span class="shelf" aria-hidden="true"><span class="shelf-row">{spines}</span></span>'
            + text + '</a>\n    ')


def guide_book_html(b, tag):
    """参考書ガイドの1冊。紹介文がない公式教材は、根拠（basis）の最初の一文を出す"""
    labels = ""
    if b["kind"] == "official":
        labels += '<span class="book-label official">公式教材</span> '
    if b.get("target"):
        labels += f'<span class="book-label{" new" if "新試験" in b["target"] else ""}">{esc(b["target"])}</span>'
    desc = b.get("blurb") or (b.get("basis", "").split("。")[0] + "。" if b.get("basis") else "")
    errata = (f'<p class="book-l"><a href="{esc(b["errataUrl"])}" target="_blank" rel="noopener">{esc(b.get("errataText") or "正誤表")}</a></p>'
              if b.get("errataUrl") else "")
    name = (b["edition"] + " " if b.get("edition") else "") + b["title"]
    link = f'href="{esc(b["url"])}?tag={tag}" target="_blank" rel="sponsored noopener"'
    # タイルと書名もボタンと同じAmazonリンク。タイルは読み上げ・Tab移動から外す
    return (f'\n      <div class="book"><a class="book-cover-link" {link} tabindex="-1" aria-hidden="true">{book_cover_html(b)}</a><div class="book-b">'
            + (f"<div>{labels}</div>" if labels else "")
            + f'<h3 class="book-t"><a {link}>{esc(name)}</a></h3><p class="book-p">{esc(b["publisher"])}</p>'
            + (f'<p class="book-d">{esc(desc)}</p>' if desc else "")
            + errata
            + f'<p class="book-l"><a href="{esc(b["url"])}?tag={tag}" target="_blank" rel="sponsored noopener">{esc(b["linkText"])}</a></p>'
            + "</div></div>")


def books_guide(books, guides, catalog, tag):
    """参考書ガイドの本文と ItemList。試験の並びは catalog.json の exams の順、各試験は公式教材 → 参考書"""
    toc, secs, items = [], [], []
    for e in catalog["exams"]:
        slug = e["appUrl"].strip("/")
        mine = [b for b in books if b["exam"] == slug and b["kind"] != "note"]
        if not mine:
            continue
        g = guides.get(slug)
        if not g:
            sys.exit(f"books.json の examGuides に {slug} がない")
        mine.sort(key=lambda b: 0 if b["kind"] == "official" else 1)
        title = g.get("heading") or e["name"]  # ガイドだけの見出し（例：PRプランナー（1次・2次））。カタログの名称は変えない
        toc.append(f'<li><a href="#{slug}">{esc(title)}</a></li>')
        src = "／".join(f'<a href="{esc(x["url"])}" target="_blank" rel="noopener">{esc(x["label"])}</a>' for x in g.get("sources", []))
        body = "".join(guide_book_html(b, tag) for b in mine)
        n_off = sum(b["kind"] == "official" for b in mine)
        head = ""
        if n_off:
            head = '\n      <p class="sub">公式教材</p>'
            body = head + "".join(guide_book_html(b, tag) for b in mine if b["kind"] == "official")
            if len(mine) > n_off:
                body += '\n      <p class="sub">参考書</p>' + "".join(guide_book_html(b, tag) for b in mine if b["kind"] != "official")
        else:
            body = '\n      <p class="sub">参考書</p>' + body
        secs.append(f'\n    <section class="exam" id="{slug}">\n      <h2>{esc(title)}</h2>'
                    f'\n      <p class="points">{esc(g["points"])}</p>'
                    + (f'\n      <p class="src">出典：{src}</p>' if src else "")
                    + f'\n      <p class="drill"><a href="../{esc(e["appUrl"])}">この試験のドリルを開く</a></p>'
                    + body + "\n    </section>")
        for b in mine:
            book = {"@type": "Book", "name": b["title"], "isbn": b["isbn13"],
                    "publisher": {"@type": "Organization", "name": b["publisher"]}}
            if b.get("edition"):
                book["bookEdition"] = b["edition"]
            items.append({"@type": "ListItem", "position": len(items) + 1, "item": book})
    out = '\n    <ul class="toc">' + "".join(toc) + "</ul>" + "".join(secs) + "\n"
    if BOOKS_GUIDE_NG.search(re.sub(r"<[^>]+>", "", out)):
        sys.exit("参考書ガイドに使わない言葉（売れ筋・人気・ランキング・価格・星）が入っている")
    ld = {"@context": "https://schema.org", "@type": "ItemList", "name": "試験別 参考書ガイド",
          "url": SITE_URL + "books/", "numberOfItems": len(items), "itemListElement": items}
    return out, '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False) + "</script>"


# サイトマップの lastmod：ページの中身が最後に変わったコミットの日付。
# 最終更新日（<!--LASTMOD-->）と JSON-LD の dateModified はサイトを更新するたびに全ページで書き換わるので、比べるときに除く。
# まだコミットしていない変更でページの中身が変わったときは、今回の更新日（site_meta.json の lastModified）にする。
def _content_only(s):
    s = re.sub(r"<!--LASTMOD-->.*?<!--/LASTMOD-->", "", s, flags=re.S)
    return re.sub(r'"dateModified": "[0-9-]+"', "", s)


def _git(*args):
    r = subprocess.run(["git", "-C", ROOT, *args], capture_output=True)
    return r.stdout.decode("utf-8", "replace") if r.returncode == 0 else None


def page_lastmod(rel, last):
    now = _content_only(open(os.path.join(ROOT, rel), encoding="utf-8").read())
    head = _git("show", f"HEAD:{rel}")
    if head is None or _content_only(head) != now:
        return last
    log = _git("log", "--format=%H %cs", "--", rel) or ""
    for line in log.splitlines():
        h, day = line.split()
        cur = _git("show", f"{h}:{rel}")
        prev = _git("show", f"{h}^:{rel}")
        if cur is not None and (prev is None or _content_only(prev) != _content_only(cur)):
            return day
    return last


def served_file(url):
    """URL で配信されるファイル（テンプレートから作るアプリも site/ 側のファイル）"""
    return "site/" + url[len(SITE_URL):] + "index.html"


def check_pages():
    """PAGES の URL を、ページを書き換える前に確かめる（空の canonical・og:url を書き込まないため）"""
    seen = set()
    for rel, url, _ in PAGES:
        # URL が空・本番のドメインでない・ページの場所と合わない・ページが実在しない・重複している場合は止める
        if not url or not url.startswith(SITE_URL) or url in seen:
            sys.exit(f"PAGES のURLが不正: {rel} → {url!r}")
        served = served_file(url)
        if rel.startswith("site/") and rel != served:
            sys.exit(f"PAGES のURLとページの場所が合わない: {rel} → {url}（{served} のはず）")
        for p in {rel, served}:
            if not os.path.isfile(os.path.join(ROOT, p)):
                sys.exit(f"PAGES のページが存在しない: {p}")
        seen.add(url)


def sitemap(last):
    check_pages()
    urls = []
    for rel, url, _ in PAGES:
        day = page_lastmod(served_file(url), last)
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", day):
            sys.exit(f"lastmod の形式が不正: {rel} → {day!r}")
        urls.append(f"  <url><loc>{esc(url)}</loc><lastmod>{day}</lastmod></url>\n")
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "".join(urls) + "</urlset>\n")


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

    ui_css = open(os.path.join(ROOT, "tools/site_ui.css"), encoding="utf-8").read().strip()
    ui_js = open(os.path.join(ROOT, "tools/site_ui.js"), encoding="utf-8").read().strip()
    # ページ内リンク（#）はなめらかにスクロール。動きを減らす設定ならすぐ移動。アプリには付けない
    smooth_css = "\n@media (prefers-reduced-motion: no-preference) { html { scroll-behavior: smooth; } }"
    to_top = ('<button type="button" class="to-top" aria-label="ページの先頭へ戻る">'
              '<svg viewBox="0 0 20 20" aria-hidden="true" focusable="false"><path d="M10 4.5 4 10.5M10 4.5l6 6M10 4.8V16" '
              'fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></svg></button>')
    confetti_js = open(os.path.join(ROOT, "tools/confetti.js"), encoding="utf-8").read().strip() + "\n"
    check_pages()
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
        s = stamp_ga4(s, rel)
        for pat in (r'<link rel="canonical" href="([^"]*)"', r'<meta property="og:url" content="([^"]*)"'):
            found = re.findall(pat, s)
            if found != [url]:
                sys.exit(f"{rel}: canonical・og:url が自分のURLと違う・空・複数 {found}")
        ld = {"@context": "https://schema.org", "@type": "WebPage", "name": title, "url": url, "dateModified": last,
              "isPartOf": {"@type": "WebSite", "name": "サクッとドリル", "url": SITE_URL}}
        s = replace_block(s, "<!--PAGE_LD-->", "<!--/PAGE_LD-->",
                          '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False) + "</script>", rel,
                          required=not static)
        is_app = exam not in (None, "article", "static", "books")
        s = replace_block(s, "<!--UI_CSS-->", "<!--/UI_CSS-->",
                          "<style>\n" + ui_css + ("" if is_app else smooth_css) + "\n</style>", rel)
        s = replace_block(s, "<!--UI_JS-->", "<!--/UI_JS-->", to_top + "\n<script>\n" + ui_js + "\n</script>", rel)
        if exam is None:
            s = replace_block(s, "<!--BOOKS_BANNER-->", "<!--/BOOKS_BANNER-->", books_banner(books), rel)
            s = replace_block(s, "<!--UPDATES-->", "<!--/UPDATES-->", updates_html(updates), rel)
            s = replace_block(s, "<!--UPCOMING-->", "<!--/UPCOMING-->",
                              "".join(upcoming_card(u) for u in catalog["upcoming"]) + "\n    ", rel)
        elif exam == "books":
            guide, ld_list = books_guide(books, books_json.get("examGuides", {}), catalog, tag)
            s = replace_block(s, "<!--BOOKS_GUIDE-->", "<!--/BOOKS_GUIDE-->", guide + "    ", rel)
            s = replace_block(s, "<!--BOOKS_LD-->", "<!--/BOOKS_LD-->", ld_list, rel)
        elif exam in ("article", "static"):
            pass  # 解説ページ・運営者情報など：書籍なし
        else:
            # Amazonリンクには、書き込むときにアソシエイトのトラッキングIDを付ける（books.json の url には付けない）
            mine = [{k: (f"{v}?tag={tag}" if k == "url" and v else v) for k, v in b.items() if k != "exam"}
                    for b in books if b["exam"] == exam and b.get("inApp", True)]  # inApp=false は参考書ガイドだけ
            payload = json.dumps(mine, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
            s = replace_block(s, "/*__BOOKS__*/", "/*__/BOOKS__*/", f"const BOOKS={payload};", rel)
            # 正解の紙吹雪（3アプリ共通。tools/confetti.js が原本）
            s = replace_block(s, "/*__CONFETTI__*/", "/*__/CONFETTI__*/", confetti_js, rel)
        open(path, "w", encoding="utf-8").write(s)
        print("stamped", rel)

    subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools/build_it_passport.py")], check=True)
    subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools/build_it_passport_2027.py")], check=True)
    subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools/build_ma_kentei.py")], check=True)

    # 試験カタログは問題数をビルド済みのアプリから数えるため、ビルドのあとに書き込む
    top = os.path.join(ROOT, "site/index.html")
    counts = app_counts()
    s = open(top, encoding="utf-8").read()
    s = replace_block(s, "<!--CATALOG-->", "<!--/CATALOG-->",
                      "".join(exam_card(e, counts) for e in catalog["exams"]) + "\n    ", "site/index.html")
    open(top, "w", encoding="utf-8").write(s)
    print("stamped catalog", counts)

    check_ga4()

    # サイトマップはページをすべて書き終えてから作る（lastmod をページの中身から決めるため）
    open(os.path.join(ROOT, "site/sitemap.xml"), "w", encoding="utf-8").write(sitemap(last))
    print("wrote site/sitemap.xml")


if __name__ == "__main__":
    main()
