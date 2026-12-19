#!/usr/bin/env python3
"""ITパスポート 新試験ドリル（ベータ。site/it-passport-2027/index.html）を生成する。

2027年度からの新しい試験制度（IPAのシラバス案 Ver.0.1）に合わせた版。中身は次の2つ。
  - オリジナル問題：data/it-passport-2027/originals.json（新しく入る分野。id は IPN-07-01 形式）
  - IPAの過去問のうち、シラバス案でもそのまま使える問題：data/it-passport-2027/reuse.json の一覧
    （本文・正解・解説は data/it-passport/R?_*.json を使い、中分類だけシラバス案の番号に付け替える）
分野はシラバス案の3分野（ビジネス／テクノロジ／セキュリティ・倫理）。中分類の番号はシラバス案の通し番号。

使い方: python3 tools/build_it_passport_2027.py   （検証に失敗したら何も書き出さずに終了コード1）
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OLD = os.path.join(ROOT, "data", "it-passport")
DATA = os.path.join(ROOT, "data", "it-passport-2027")
TEMPLATE = os.path.join(ROOT, "tools", "it-passport-2027.template.html")
OUT = os.path.join(ROOT, "site", "it-passport-2027", "index.html")

KANA = ["ア", "イ", "ウ", "エ"]
# シラバス案 Ver.0.1 の中分類（20〜22・26 はITパスポートの範囲外）
NAMES = {1: "ビジネス変革の方法論", 2: "経営戦略・デジタル戦略", 3: "ビジネスモデル・ビジネスプロセス", 4: "サービスマネジメント",
         5: "プロジェクトマネジメント", 6: "デザインのアプローチ", 7: "マインド・スタンス", 8: "データマネジメント",
         9: "データ分析・データ利活用", 10: "AI利活用", 11: "経営・組織論", 12: "ガバナンス・監査",
         13: "デジタルサービス・デジタルツール", 14: "システムの種類・構成", 15: "クラウド", 16: "ネットワーク",
         17: "データベース", 18: "AI技術", 19: "情報デザイン・情報メディア", 23: "情報セキュリティの脅威",
         24: "情報セキュリティマネジメント", 25: "情報セキュリティ対策", 27: "情報倫理・AI倫理", 28: "ビジネス関連法規",
         29: "プライバシー関連法規", 30: "セキュリティ関連法規"}
FIELD_OF_M = lambda m: "B" if m <= 12 else ("T" if m <= 19 else "S")
EXTREME = re.compile(r"必ず|のみ|全て|すべて|常に|決して|だけ|一切|絶対")


def main():
    errors, warnings = [], []
    keys = json.load(open(os.path.join(OLD, "answer_keys.json"), encoding="utf-8"))
    old = {}
    for path in sorted(glob.glob(os.path.join(OLD, "R*_*.json"))):
        for el in json.load(open(path, encoding="utf-8")):
            old[(el.get("y"), el.get("n"))] = el

    qs = []
    # オリジナル問題
    for el in json.load(open(os.path.join(DATA, "originals.json"), encoding="utf-8")):
        tag = el.get("id", "?")
        if not re.fullmatch(r"IPN-\d\d-\d\d", tag):
            errors.append(f"{tag}: id の形式が IPN-07-01 でない")
        m = el.get("m")
        if m not in NAMES:
            errors.append(f"{tag}: 中分類 {m} がシラバス案の範囲にない")
            continue
        if int(tag[4:6]) != m:
            errors.append(f"{tag}: id の番号と中分類 {m} が合わない")
        o = el.get("o")
        if not (isinstance(o, list) and len(o) == 4 and all(isinstance(x, str) and x.strip() for x in o)):
            errors.append(f"{tag}: 選択肢が4つでない")
            continue
        if el.get("a") not in range(4):
            errors.append(f"{tag}: 正解が 0〜3 でない")
            continue
        if not (el.get("q") or "").strip() or not (el.get("e") or "").strip() or not (el.get("syl") or "").strip():
            errors.append(f"{tag}: 問題文・解説・シラバス案の項目のどれかが空")
        if el.get("type") != "組合せ":
            lens = [len(x) for x in o]
            if lens[el["a"]] == max(lens) and lens.count(max(lens)) == 1:
                errors.append(f"{tag}: 正解の選択肢だけがいちばん長い")
            # 極端な語は注意として出すだけ（「できるだけ」「必要なデータだけを切り出す」のように、誤りの目印でない使い方もある）
            for i, x in enumerate(o):
                hit = EXTREME.search(x.replace("できるだけ", ""))
                if i != el["a"] and hit:
                    warnings.append(f"{tag}: 誤答 {KANA[i]} に「{hit.group()}」（誤りの目印になっていないか確認）")
        qs.append({"id": tag, "src": "o", "f": FIELD_OF_M(m), "m": m, "q": el["q"], "o": o, "a": el["a"], "e": el["e"],
                   "syl": re.sub(r"^中分類\d+ 小分類\d+ ", "", el["syl"])})

    # IPAの過去問（そのまま使えるもの）
    reuse = json.load(open(os.path.join(DATA, "reuse.json"), encoding="utf-8"))["items"]
    seen = set()
    for r in reuse:
        k = (r["y"], r["n"])
        tag = f"{k[0]} 問{k[1]}"
        if k in seen:
            errors.append(f"{tag}: 重複")
            continue
        seen.add(k)
        el = old.get(k)
        if not el or el.get("skip"):
            errors.append(f"{tag}: 現行の収録データにない")
            continue
        if r["m"] not in NAMES:
            errors.append(f"{tag}: 中分類 {r['m']} がシラバス案の範囲にない")
            continue
        if el.get("a") not in KANA or el["a"] != keys[k[0]][str(k[1])]:
            errors.append(f"{tag}: 正解が IPA解答例と合わない")
            continue
        q = {"id": f"{k[0]}-{k[1]}", "src": "ipa", "y": k[0], "n": k[1], "f": FIELD_OF_M(r["m"]), "m": r["m"],
             "q": el["q"], "o": el["o"], "a": KANA.index(el["a"]), "e": el["e"]}
        for opt in ("tbl", "pre", "ohead"):
            if el.get(opt):
                q[opt] = el[opt]
        if el.get("mod"):
            q["mod"] = 1
        qs.append(q)

    ids = [q["id"] for q in qs]
    if len(ids) != len(set(ids)):
        errors.append("問題IDが重複している")
    if warnings:
        print("注意:", *warnings, sep="\n  ")
    if errors:
        print("検証エラー:", *errors, sep="\n  ")
        sys.exit(1)

    # 並び：分野（ビジネス→テクノロジ→セキュリティ・倫理）→中分類→オリジナル→過去問
    qs.sort(key=lambda q: ("BTS".index(q["f"]), q["m"], q["src"] != "o", q.get("y", ""), q.get("n", 0), q["id"]))
    n_orig = sum(q["src"] == "o" for q in qs)
    payload = json.dumps(qs, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    tpl = open(TEMPLATE, encoding="utf-8").read()
    assert tpl.count("/*__QS__*/[]") == 1 and tpl.count("/*__NAMES__*/{}") == 1
    html = (tpl.replace("/*__QS__*/[]", payload)
            .replace("/*__NAMES__*/{}", json.dumps({str(k): v for k, v in NAMES.items()}, ensure_ascii=False))
            .replace("{{IPN_COUNT}}", str(len(qs))).replace("{{IPN_ORIG}}", str(n_orig))
            .replace("{{IPN_IPA}}", str(len(qs) - n_orig)))
    assert "{{IPN_" not in html
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, "w", encoding="utf-8").write(html)

    print(f"収録 {len(qs)}問（オリジナル {n_orig}・IPA過去問 {len(qs) - n_orig}）→ {os.path.relpath(OUT, ROOT)}")
    for f, fn in (("B", "ビジネス"), ("T", "テクノロジ"), ("S", "セキュリティ・倫理")):
        print(f"  {fn}: {sum(q['f'] == f for q in qs)}問")
        for m, name in NAMES.items():
            c = [q for q in qs if q["m"] == m]
            if FIELD_OF_M(m) == f and c:
                print(f"    中分類{m} {name}: {len(c)}（オリジナル {sum(q['src'] == 'o' for q in c)}）")


if __name__ == "__main__":
    main()
