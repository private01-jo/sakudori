# サクッとドリル（sakudori）

仕事に効くビジネス資格・デジタル資格の試験対策アプリ集（略称：サクドリ）。ITパスポート、PRプランナーなど、ビジネスパーソンが仕事のために取る資格を扱います。非公式の学習サイトです。

- 公開先: https://ukaru.upapp.jp
- ホスティング: いまは GitHub Pages（`main` への push で `.github/workflows/pages.yml` が `site/` を公開）。Cloudflare Pages へ移す方針（`site/` の中身をそのまま配信し、ドメイン・URLは変えない）

## 構成

```
site/
  index.html          試験カタログ（トップ）。カードは tools/catalog.json から `python3 tools/stamp_site.py` が静的HTMLとして書き込む（手で書かない）
  pr-planner/         PRプランナー資格認定検定試験（1次）対策アプリ
  it-passport/        ITパスポート試験 過去問アプリ（ビルドで生成。直接編集しない）
  about/ privacy/     運営者情報・プライバシーポリシー
  CNAME               独自ドメイン
data/it-passport/     ITパスポートの問題データ（IPA公開問題の書き起こし＋オリジナル解説）と解答例
tools/                it-passport のテンプレートとビルドスクリプト
CLAUDE.md             開発ルール（問題作成の型・著作権・表示ルール）
```

## ITパスポートのビルド

```sh
python3 tools/build_it_passport.py   # データを検証して site/it-passport/index.html を生成
```

正解が IPA の解答例と一致しない、選択肢が4つでない、問番号の抜けや重複がある、などがあれば何も書き出さずに失敗します。
title・description などの問題数と収録年度も、収録データから自動で埋めます。

## 問題数の確認

```sh
python3 tools/check_counts.py   # 手書きの文言（トップ・pr-planner）の問題数・年度が実際の収録数と合っているか
```

## レビュー状況

受験経験者レビュー未実施：PRプランナー、ITパスポート（詳細は CLAUDE.md）

## ローカル確認

```sh
python3 -m http.server -d site 8000
# http://localhost:8000/
```
