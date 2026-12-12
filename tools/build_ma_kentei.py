#!/usr/bin/env python3
"""中小M&A検定 対策ドリル（site/ma-kentei/index.html）を生成する。

入力:
  data/ma-kentei/questions.json   オリジナル問題（id・科目・問題文・選択肢・正解・解説・根拠・禁忌肢）
  tools/ma-kentei.template.html   アプリ本体のテンプレート（/*__QS__*/ に問題データを埋め込む）
出力:
  site/ma-kentei/index.html

使い方: python3 tools/build_ma_kentei.py   （検証に失敗したら何も書き出さずに終了コード1）
"""
import json
import os
import re
import sys
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data", "ma-kentei", "questions.json")
TEMPLATE = os.path.join(ROOT, "tools", "ma-kentei.template.html")
OUT = os.path.join(ROOT, "site", "ma-kentei", "index.html")

# 本番の科目別の問題数（受検案内）。模擬試験はこの数を各科目から出すので、収録数が下回ってはいけない
MOCK_MIX = {"J": 23, "Z": 13, "H": 10, "R": 14}
NAMES = {"J": "M&A実務", "Z": "財務・税務", "H": "法務", "R": "倫理・行動規範"}


def main():
    qs = json.load(open(DATA, encoding="utf-8"))
    errors, seen = [], set()
    for q in qs:
        tag = q.get("id", "?")
        if not re.fullmatch(r"MA-[TB]\d\d", tag):
            errors.append(f"{tag}: 問題IDの形式が MA-B01 などでない")
        if tag in seen:
            errors.append(f"{tag}: 重複")
        seen.add(tag)
        if q.get("s") not in NAMES:
            errors.append(f"{tag}: 科目が不正")
        o = q.get("o")
        if not (isinstance(o, list) and len(o) == 4 and all(isinstance(x, str) and x.strip() for x in o)):
            errors.append(f"{tag}: 選択肢が4つでない、または空")
        if q.get("a") not in (0, 1, 2, 3):
            errors.append(f"{tag}: 正解が1〜4でない")
        for f in ("t", "q", "e", "b"):
            if not str(q.get(f, "")).strip():
                errors.append(f"{tag}: {f} が空")
        if "k" in q:
            if q.get("s") != "R":
                errors.append(f"{tag}: 禁忌肢は倫理・行動規範の問題にだけ置く")
            if q["k"] not in (0, 1, 2, 3) or q["k"] == q.get("a"):
                errors.append(f"{tag}: 禁忌肢の番号が不正（正解と同じ、または範囲外）")
            if not str(q.get("kx", "")).strip():
                errors.append(f"{tag}: 禁忌肢の理由が空")
        for f in ("q", "e", "b", "kx"):
            if re.search(r"照合|第\d弾|\.pdf|\.md", str(q.get(f, ""))):
                errors.append(f"{tag}: {f} に作業メモ（照合・第n弾・ファイル名）が残っている")
    cnt = Counter(q.get("s") for q in qs)
    for s, n in MOCK_MIX.items():
        if cnt[s] < n:
            errors.append(f"{NAMES[s]}: 収録{cnt[s]}問が本番の{n}問より少ない（模擬試験が組めない）")
    if errors:
        print("検証エラー:", *errors, sep="\n  ")
        sys.exit(1)

    payload = json.dumps(qs, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    tpl = open(TEMPLATE, encoding="utf-8").read()
    assert tpl.count("/*__QS__*/[]") == 1
    html = tpl.replace("/*__QS__*/[]", payload).replace("{{MA_COUNT}}", str(len(qs)))
    assert "{{MA_" not in html
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, "w", encoding="utf-8").write(html)
    ans = Counter(q["a"] + 1 for q in qs)
    print(f"収録 {len(qs)}問 → {os.path.relpath(OUT, ROOT)}")
    print("  科目:", "、".join(f"{NAMES[s]}{cnt[s]}" for s in MOCK_MIX))
    print("  組合せ形式:", sum(1 for q in qs if q.get("c")), "問 / 禁忌肢あり:", sum(1 for q in qs if "k" in q), "問")
    print("  正解番号:", "、".join(f"{k}:{ans[k]}" for k in (1, 2, 3, 4)))


if __name__ == "__main__":
    main()
