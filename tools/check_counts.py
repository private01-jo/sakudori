#!/usr/bin/env python3
"""手書きの文言に書いた問題数・収録年度が、実際の収録数とずれていないか確かめる。

ITパスポートの title・description・バッジは build_it_passport.py が収録データから自動で埋める。
中小M&A検定の title・description は build_ma_kentei.py が埋める。
ここでは、手で書いている箇所（トップの description・更新情報・FAQ、pr-planner の title・description）を確認する。
使い方: python3 tools/check_counts.py   （ずれがあれば一覧を出して終了コード1）
"""
import html
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read(rel):
    return open(os.path.join(ROOT, rel), encoding="utf-8").read()


def main():
    pr_html = read("site/pr-planner/index.html")
    pr_qs = re.search(r"const QS=\[(.*?)\n\];", pr_html, re.S).group(1)
    pr_count = len(re.findall(r"^\{(?:id:\"PR-\d+-\d+\",)?c:\d+", pr_qs, re.M))

    ip_html = read("site/it-passport/index.html")
    ip_qs = json.loads(re.search(r"const QS=(\[.*?\]);\n", ip_html, re.S).group(1))
    ip_count = len(ip_qs)
    nums = sorted({int(q["y"][1:]) for q in ip_qs})
    ip_years = f"令和{nums[0]}〜{nums[-1]}年度" if len(nums) > 1 else f"令和{nums[0]}年度"

    ipn_html = read("site/it-passport-2027/index.html")
    ipn_count = len(json.loads(re.search(r"const QS=(\[.*?\]);\n", ipn_html, re.S).group(1)))

    ma_html = read("site/ma-kentei/index.html")
    ma_count = len(json.loads(re.search(r"const QS=(\[.*?\]);\n", ma_html, re.S).group(1)))

    top = read("site/index.html")
    top_desc = html.unescape(re.search(r'<meta name="description" content="([^"]*)"', top).group(1))
    pr_title = re.search(r"<title>(.*?)</title>", pr_html).group(1)
    pr_desc = re.search(r'<meta name="description" content="([^"]*)"', pr_html).group(1)

    checks = [
        ("トップ description に ITパスポートの問題数", f"過去問{ip_count}問" in top_desc),
        ("トップ description に PRプランナーの問題数", f"PRプランナー{pr_count}問" in top_desc),
        ("トップ description に 中小M&A検定の問題数", f"中小M&A検定{ma_count}問" in top_desc),
        ("ma-kentei に未置換のプレースホルダがない", "{{MA_" not in ma_html),
        ("トップ FAQ（ITパスポート）に収録年度", f"{ip_years}分" in top),
        ("pr-planner title に問題数", f"{pr_count}問" in pr_title),
        ("pr-planner description に問題数", f"{pr_count}問" in pr_desc),
        ("it-passport に未置換のプレースホルダがない", "{{IP_" not in ip_html),
        ("it-passport-2027 に未置換のプレースホルダがない", "{{IPN_" not in ipn_html and "/*__NAMES__*/{}" not in ipn_html),
        ("it-passport-2027 の title に問題数", f"{ipn_count}問" in re.search(r"<title>(.*?)</title>", ipn_html).group(1)),
        ("it-passport-2027 にベータ版の表示", "シラバス案（Ver.0.1）にもとづくベータ版です。確定版の公表後に見直します" in ipn_html),
    ]
    print(f"PRプランナー {pr_count}問 / ITパスポート {ip_count}問（{ip_years}） / ITパスポート新試験ベータ {ipn_count}問 / 中小M&A検定 {ma_count}問")
    bad = [name for name, ok in checks if not ok]
    for name, ok in checks:
        print(("OK  " if ok else "NG  ") + name)
    if bad:
        sys.exit(1)


if __name__ == "__main__":
    main()
