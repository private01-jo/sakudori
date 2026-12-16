#!/usr/bin/env python3
"""ITパスポート過去問道場（site/it-passport/index.html）を生成する。

入力:
  data/it-passport/R?_*.json      年度・問番号ごとの書き起こしと解説（skip を含む）
  data/it-passport/answer_keys.json  IPA公開の解答例（正解照合用）
  tools/it-passport.template.html  アプリ本体のテンプレート（/*__QS__*/ に問題データを埋め込む）
出力:
  site/it-passport/index.html

使い方: python3 tools/build_it_passport.py   （検証に失敗したら何も書き出さずに終了コード1）
"""
import glob
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data", "it-passport")
TEMPLATE = os.path.join(ROOT, "tools", "it-passport.template.html")
OUT = os.path.join(ROOT, "site", "it-passport", "index.html")

KANA = ["ア", "イ", "ウ", "エ"]
FIELD_OF_M = lambda m: "S" if m <= 7 else ("M" if m <= 12 else "T")
YEARS = ["R8", "R7", "R6"]


def main():
    keys = json.load(open(os.path.join(DATA, "answer_keys.json"), encoding="utf-8"))
    errors, items, skipped = [], {}, []
    for path in sorted(glob.glob(os.path.join(DATA, "R*_*.json"))):
        for el in json.load(open(path, encoding="utf-8")):
            k = (el.get("y"), el.get("n"))
            if k in items or any(s["y"] == k[0] and s["n"] == k[1] for s in skipped):
                errors.append(f"{k}: 重複")
                continue
            if el.get("skip"):
                skipped.append({"y": el["y"], "n": el["n"], "reason": el.get("reason", "")})
                continue
            items[k] = el

    for y in YEARS:
        for n in range(1, 101):
            if (y, n) not in items and not any(s["y"] == y and s["n"] == n for s in skipped):
                errors.append(f"{y} 問{n}: データなし")

    qs = []
    for y in YEARS:
        for n in range(1, 101):
            el = items.get((y, n))
            if not el:
                continue
            tag = f"{y} 問{n}"
            o = el.get("o")
            if not (isinstance(o, list) and len(o) == 4):
                errors.append(f"{tag}: 選択肢が4つでない")
                continue
            if el.get("ohead"):
                if not all(isinstance(x, list) and len(x) == len(el["ohead"]) for x in o):
                    errors.append(f"{tag}: 表形式の選択肢の列数が見出しと合わない")
            elif not all(isinstance(x, str) and x.strip() for x in o):
                errors.append(f"{tag}: 空の選択肢がある")
            if el.get("a") not in KANA:
                errors.append(f"{tag}: 正解がア〜エでない")
                continue
            if el["a"] != keys[y][str(n)]:
                errors.append(f"{tag}: 正解 {el['a']} が IPA解答例 {keys[y][str(n)]} と不一致")
            m = el.get("m")
            if not (isinstance(m, int) and 1 <= m <= 23):
                errors.append(f"{tag}: 中分類が不正 {m}")
                continue
            # 分野は中分類から決める（分野の境目の問番号は回によって1問前後ずれるため、問番号では決めない）
            f = FIELD_OF_M(m)
            if el.get("f") and el["f"] != f:
                errors.append(f"{tag}: 分野 f={el['f']} が中分類 {m} の分野 {f} と合わない")
            if not (el.get("q") or "").strip() or not (el.get("e") or "").strip():
                errors.append(f"{tag}: 問題文か解説が空")
            if "{{TBL}}" in el["q"] and not el.get("tbl"):
                errors.append(f"{tag}: {{{{TBL}}}} があるのに表データがない")
            if "{{PRE}}" in el["q"] and not el.get("pre"):
                errors.append(f"{tag}: {{{{PRE}}}} があるのに pre がない")
            q = {"id": f"{y}-{n}", "y": y, "n": n, "f": f, "m": m, "q": el["q"], "o": o,
                 "a": KANA.index(el["a"]), "e": el["e"]}
            for opt in ("tbl", "pre", "ohead"):
                if el.get(opt):
                    q[opt] = el[opt]
            if el.get("mod"):
                q["mod"] = 1
            qs.append(q)

    if errors:
        print("検証エラー:", *errors, sep="\n  ")
        sys.exit(1)

    payload = json.dumps(qs, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    tpl = open(TEMPLATE, encoding="utf-8").read()
    assert tpl.count("/*__QS__*/[]") == 1
    # title・description・バッジの問題数と収録年度は、収録データから埋める（手で数字を書かない）
    nums = sorted(int(y[1:]) for y in YEARS if any(q["y"] == y for q in qs))
    years = f"令和{nums[0]}〜{nums[-1]}年度" if len(nums) > 1 else f"令和{nums[0]}年度"
    html = tpl.replace("/*__QS__*/[]", payload).replace("{{IP_COUNT}}", str(len(qs))).replace("{{IP_YEARS}}", years)
    assert "{{IP_" not in html
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, "w", encoding="utf-8").write(html)

    names = ["企業活動", "法務", "経営戦略マネジメント", "技術戦略マネジメント", "ビジネスインダストリ", "システム戦略",
             "システム企画", "システム開発技術", "ソフトウェア開発管理技術", "プロジェクトマネジメント", "サービスマネジメント",
             "システム監査", "基礎理論", "アルゴリズムとプログラミング", "コンピュータ構成要素", "システム構成要素", "ソフトウェア",
             "ハードウェア", "情報デザイン", "情報メディア", "データベース", "ネットワーク", "セキュリティ"]
    print(f"収録 {len(qs)}問 / 除外 {len(skipped)}問 → {os.path.relpath(OUT, ROOT)}")
    for y in YEARS:
        print(f"  {y}: {sum(q['y'] == y for q in qs)}問")
    for f, fn in (("S", "ストラテジ系"), ("M", "マネジメント系"), ("T", "テクノロジ系")):
        print(f"  {fn}: {sum(q['f'] == f for q in qs)}問")
        for m in range(1, 24):
            c = sum(q["m"] == m for q in qs)
            if FIELD_OF_M(m) == f and c:
                print(f"    中分類{m} {names[m-1]}: {c}")
    print(f"  一部改変: {sum(1 for q in qs if q.get('mod'))}問")
    print("除外:", *[f"{s['y']} 問{s['n']}：{s['reason']}" for s in skipped], sep="\n  ")


if __name__ == "__main__":
    main()
