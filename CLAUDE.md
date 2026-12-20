# サクッとドリル（sakudori）
仕事に効くビジネス資格・デジタル資格の試験対策アプリ集。ITパスポート、PRプランナー、中小M&A検定など、ビジネスパーソンが仕事のために取る資格を扱う。略称サクドリ。公開先 https://ukaru.upapp.jp

## 構成ルール
- 公開物はすべて site/ 配下。トップは試験カタログ（site/index.html）。カードのデータは tools/catalog.json の exams / upcoming 配列で管理し、`python3 tools/stamp_site.py` でJavaScriptなしで読める静的HTMLとして書き込む（index.html のカードを手で書かない）
- ページを増やしたら tools/stamp_site.py の PAGES に足す。canonical・OGP（<!--HEAD_META-->）と site/sitemap.xml はそこから作られる（sitemap の lastmod はページごとに、中身が最後に変わったコミットの日付。最終更新日と dateModified の書き換えだけの変更は数えない。PAGES のURLが空・ページの場所と合わない・ページが実在しないときは、ページを書き換える前にビルドが止まる。check_deploy.py は canonical・og:url が空や自分のURLと違うページをNGにする）。各ページに <html lang="ja"> とフッターの「編集方針」リンクを入れる
- シェア画像 site/og.png（1200×630）は実際のアプリ画面をスマホ枠に入れたもの。原稿は tools/og/og.html、`python3 tools/make_og.py` で撮り直す。アプリの見た目を大きく変えたら撮り直す。人物の写真・イラストは使わない。IPA過去問の画面を写す場合は、出典（令和○年度 ITパスポート試験 問○）が画像内で読める大きさで写ること（読めないならPRプランナーのオリジナル問題の画面にする）
- トップのヒーロー画像 site/img/hero-phone.webp（PCだけ表示。WebP・150KB以下・背景透明）も実際のアプリ画面をスマホ枠に入れたもの。原稿は tools/hero/hero.html、`python3 tools/make_hero.py` で作り直す。og.png と同じく人物の写真・イラストは使わないが、顔が分からない後ろ姿の小さな人物はOK（ヒーローの背景写真など）。IPA過去問を写す場合は出典が読めること
- 資格カードは catalog.json の category（区分）・questionType（問題の種類）・nextShort（次の試験日）・countKey・resumeKey から作る。問題数は stamp_site.py がビルド済みのアプリから数える（手で書かない）。deadline（申込締切日 YYYY-MM-DD）があれば「申込締切」を強調色で出し、日本時間で締切日を過ぎるとビルド時にもページ上のJavaScriptでも消える（曜日は自動）。resumeKey はアプリの中断データのキーで、トップの「前回の続きから」が読む。アプリ側は URL の #resume で中断データから再開する
- site/robots.txt：検索・回答用クローラー（OAI-SearchBot、Claude-SearchBot など）は許可、AI学習用（GPTBot、ClaudeBot、Google-Extended など）は不許可
- 編集方針（site/editorial-policy/）に書いた内容（AIで作成し人が確認、誤り報告と訂正の方針）と運用をそろえる。正解・解説を変える訂正は更新履歴に載せる
- 試験ごとに site/<slug>/index.html の自己完結1ファイル（外部依存なし）
- 下層ページはすべてヘッダー左上からトップへ戻れる（アプリは「← サクッとドリル」、ほかはロゴ。どちらもリンクの高さ44px以上）。アプリは pagehide で途中保存するので、試験の途中で押しても続きから再開できる
- 正解の紙吹雪は tools/confetti.js が原本で、stamp_site.py が3アプリの /*__CONFETTI__*/ に書き込む（アプリ側は直接編集しない）。練習モードの正解だけ（模擬試験・不正解では出さない）、約1秒、解説欄の「○ 正解！」（.verdict）の中央から左右均等に弾ける。「○ 正解！」が画面に全部見えてから弾け（IntersectionObserver）、canvas はページ上の位置に置くのでスクロール中も文字と一緒に動く。発射点は .verdict の箱ではなく文字の範囲（Range）の中央。左右の広がりはスマホもPCも同じで、スマホでは左側の一部が画面の外へ出る（canvas は画面の幅の中に置いて切り取るので横スクロールは出ない）。小さな canvas だけ、音なし、prefers-reduced-motion なら出さない
- 各試験はトップページの「資格を知る」に紹介を置く（小さなカード：資格名・向いている人を1文・「詳しく読む →」。押すとカードの下で説明が開く。PCは3列で、説明は3枚の下に横いっぱい）。開くのは1つだけ：別の資格を押すと開いている説明を閉じてから開き（SiteUI.slide の done で順につなぐ。閉じる間は押したカードの画面上の位置を保つ）、同じカードをもう一度押すと閉じる。#〇〇-intro のリンク・ページ内検索で開いたときも他は閉じる。開いているカードは枠が朱・矢印が下向き。開いたあと説明の見出しが画面外なら必要な分だけなめらかにスクロール。FAQ（details）は複数同時に開いてよい。説明文（どんな資格？/向いている人/価値/FAQ3問）は検索のため削らず、閉じた状態は hidden="until-found"（ページ内検索や #〇〇-intro のリンクで開く）。JavaScriptが動かなければ最初から表示。FAQは質問だけ並べ、押すと答えが開く（<details>）。FAQのJSON-LDは head にそのまま残す。文章はやわらかい紹介調で、根拠のない断定はしない
- トップの見出し（.section-title）は大きさ・余白を全体でそろえる（見出しの上はスマホ32px・PC48px。--section-gap）。更新履歴は最新3件（stamp_site.py の SHOW_LATEST）＋「すべて見る」
- トップの試験カタログは1100px以上で3列（ページの幅も1040pxに広げる）、それより狭いPCは2列、スマホは1列。試験名・日付は文節で改行（word-break: auto-phrase）、次の試験の日付の範囲は「〜」のあとでだけ改行
- トップの資格カードは本体（.exam-body）と「試験の詳細・公式サイト」（details）に分け、subgrid で横に並んだ本体の高さだけそろえる（ボタンの位置がそろう）。詳細を開いても隣のカードは伸びない
- 全ページ共通の部品は tools/site_ui.css・tools/site_ui.js が原本で、stamp_site.py が各ページの <!--UI_CSS-->・<!--UI_JS--> に書き込む（ページ側は直接編集しない）：<details> の開閉の動き（約0.28秒、▸ が回る。JavaScriptなしでも標準の開閉はできる）、画面上部へ戻るボタン（1画面分スクロールで右下に出る。48px・セーフエリア考慮・ラベル「ページの先頭へ戻る」。アプリの問題画面では回答ボタンと重ねないよう出さない）、ページ内リンクのなめらかなスクロール（アプリ以外。アプリは画面切り替えで先頭へ飛ぶため付けない）。prefers-reduced-motion なら動きなし。固定ヘッダーはないので scroll-margin-top は16px
- トップの参考書ガイドへの入口（<!--BOOKS_BANNER-->）は books.json の本の背表紙を本棚のように並べたバナーで、stamp_site.py が作る（表紙画像は使わない）。書名は縦書きで、英字も立てる。背の行は書名を空白で分けたもの、または books.json の spineLines。1行が長すぎると stamp_site.py がエラーにする（SPINE_MAX）。背の高さは最小値で、文字が長ければ伸びるので書名は切れない。色・高さ・幅は SPINE_STYLES（紺を基本に朱・生成り・金）。収まらない本は2段目に回して隠す（いまは375pxでも7冊すべて見える）。バナーの文は見出し・1行目・2行目・「〇試験・〇冊を掲載 →」で、試験数と冊数は books.json から数える。「人気」「おすすめ」「売れ筋」などは使わない（stamp_site.py の BANNER_NG で検出したらエラー）
- 試験のイメージ画像（生成AIで作成。編集方針に1行あり）は site/img/exam/<key>-1200.webp・<key>-800.webp（ma・pr・it・fp。各100KB以下）。元画像のPNGはリポジトリに入れず、`python3 tools/make_exam_images.py <元画像のフォルダ>` で作り直す。置き場所はトップの「資格を知る」の各カードの上部（loading="lazy"）と、各アプリのヘッダーの見出しの横（スマホは見出しの上で、横長に切り取る。高さと切り取り位置はアプリごと：PR・M&Aは16:9の6割、ITはノートPCの画面とノートが切れないよう約7割。ホーム画面だけ表示し、問題・結果の画面では body.in-quiz で隠す）。試験カタログのカードには置かない。fp はFPのアプリを作るときに使う（いまは未配置）。alt には写っている物を短く書く
- トップのヒーローの背景写真（生成AI。窓の外のビル街。奥に人の後ろ姿が小さく写る。顔が分からない後ろ姿の小さな人物なのでOK）は site/img/hero-bg-1914.webp・-1280.webp（PC用、200KB以下）と -800.webp（スマホ用）。元画像 hero.png から make_exam_images.py が作る。明るいヒーロー：写真に紺は重ねず、左側だけ生成り〜白でやわらかく抜き（PCは左端90%から画面幅の60%をかけて smoothstep で透明へ、13段階。スマホは全体に左90%〜右62%）、見出し・説明文は紺の文字（影なし、朱の「.」はそのまま）。写真が読めなくても読めるよう地は明るい色（#eef3f8）。コントラストはAA以上（2026-12-13確認：最小8.1:1）。最初の画面なので遅延読み込みにしない（fetchpriority=high）。PCのスマホ画面（hero-phone.webp）は見出しより目立たないよう 192px（1100px以上は200px）・-4°傾け・やわらかい紺の影。写真の右側（画面幅の約78%より右）は机の小物と人なので、右端を画面幅の76%までに寄せる（.hero-shot の --shot-right）。ヒーローの高さはPC 352px（1100px以上）／スマホ106px。PCのマウスだけ奥行きの演出あり（index.html の「ヒーローの奥行き演出」）：マウス位置でスマホ画面が左右±10px・上下±6px・傾き -4°±2°、背景写真は逆向きに±4px・±3px（端が見えないよう最初から1.03倍）。少し遅れて追従（係数0.08）、外に出るとゆっくり戻る（0.04）。transform だけを requestAnimationFrame で書き換え、止まったらループも止める。hover: none・pointer が粗い端末・prefers-reduced-motion・760px未満では動かさない
- 共有ボタン（tools/site_ui.css・site_ui.js の .share > .share-btn。全ページ共通）：トップは「試験カタログ」の見出しの右に「サイトを共有」、各アプリはホーム画面のモード一覧の下に「この試験のドリルを共有」、模擬試験の結果画面の点数のカードの直下に「結果を共有」（文は「サクッとドリルの〇〇模擬試験で、正答率〇%（〇問中〇問正解）でした」。押したときだけ共有画面・メニューに入る）。問題を解いている画面には置かない。タッチ端末で navigator.share があればOSの共有画面、それ以外（主にPC）は「リンクをコピー」「LINEで送る」（https://social-plugins.line.me/lineit/share?url=&text= 。LINE公式の共有ボタンのページの例）「Xでポスト」（https://x.com/intent/tweet?text=&url= 。X公式の Web Intent）のメニュー。SNSの公式ボタン・スクリプトは読み込まない。共有URLは data-share-url がなければ canonical（OGP画像は og.png）
- ITパスポート新試験ベータ（site/it-passport-2027/）：tools/it-passport-2027.template.html を `tools/build_it_passport_2027.py` がビルド（stamp_site.py から呼ばれる）。中身は data/it-passport-2027/originals.json（オリジナル問題。id は IPN-07-01 形式）と reuse.json（現行の過去問のうちシラバス案でもそのまま使える問題と、付け替えた中分類）。分野はシラバス案の3分野（ビジネス／テクノロジ／セキュリティ・倫理）と中分類の通し番号。学習記録のキーは ipn2027_v1・ipn2027_resume_v1（現行版と別）。ホームの先頭に「シラバス案（Ver.0.1）にもとづくベータ版」の表示（check_counts.py が確認）。模擬試験は100問・120分（予定）で、分野ごとの出題数が未公表のため収録問題の分野の割合で選び、合格の目安は出さない（正答率だけ）。開始時期・出題数は「予定」、分野は「案」と書く。書籍は現行のITパスポートと同じ。トップのカタログ・参考書ガイドは現行版のままで、ITパスポートのカードに catalog.json の betaUrl・betaLabel で1行のリンク。模擬試験の結果の分野別・中分類別の正答率は、スマホでは名前を1行目に全部出し、バーと問題数・正答率を2行目に置く。中分類は正答率の低い順（同じ率なら番号順）。確定版のシラバス・試験要綱が出たら見直す
- Googleアナリティクス（GA4、測定ID G-ZD928X36EB。2026-12-20 導入）：tools/stamp_site.py が PAGES の全ページの `<head>` の <!--GA4--> に同じタグを書き込む（手で貼らない。書き漏れ・二重・PAGES 以外のページへの混入はビルドが止まり、check_deploy.py もNGにする）。404.html には入れない。本番のドメイン（ukaru.upapp.jp）でだけ読み込み、localhost や確認用のURLでは送らない。広告の機能は使わない：同意モードの default（ad_storage・ad_user_data・ad_personalization は denied、analytics_storage は granted）を config より前に置き、Googleシグナルと広告のパーソナライズも無効。page_location は「?」以降を除く。イベントは tools/site_ui.js の SiteUI.track だけから送る：drill_start（exam・mode）、drill_complete（模擬試験の完了。exam・mode・score_band＝10%刻みの帯）、book_click（exam・isbn＝ISBN-10）、share（method・content_type）、report_problem（exam・question_id）。学習記録の中身・入力された文字・正確な点数は送らない（docs/ROADMAP.md の案から、ユーザーの指定で drill_resume・question_answer・練習の完了を外し、report_problem を足した）。送る内容を変えたら、プライバシーポリシーの「2. アクセス解析（Googleアナリティクス）について」（外部送信規律の公表事項）も同時に直し、改定日と更新履歴に載せる
- 存在しないURLは site/404.html（noindex。どのURLでも出るのでリンクはすべて / から始める。stamp_site.py の PAGES には入れない）。公開中のサイトの確認は `python3 tools/check_deploy.py <URL> [--expect cloudflare|github]`（サイトマップの全URL・canonical・404・配信元。Cloudflare Pages への移行の確認用）
- mainへのpushで自動公開される。壊れた状態でpushしない。push前にJSの構文確認を行う

## 問題作成の型（全試験共通・必須工程）
1. 実施団体の公式サイトから出題範囲・試験形式・合格基準を取得（推測禁止）
2. 公式の参考問題・公表問題・サンプルの形式と難易度を分析（設問形式の比率、選択肢の作り、問われる知識の粒度）
3. 本番仕様のオリジナル問題を作成。誤答選択肢は「正しい記述の一部だけを変える」紛らわしい作りにする。見え見えの誤答は禁止
4. 基礎と応用の2層構成。応用は人名・年号・定義の細部・概念同士の混同を突く粒度
5. リリース前に受験経験者レビューと公式サンプルとの難易度比較を行う

## レビュー状況
- 受験経験者レビュー未実施：PRプランナー、ITパスポート、中小M&A検定（実施したらここを更新する）

## 著作権・表示ルール
- 過去問・公式テキストの転載は禁止。公式教材へはリンクで誘導する
- 検定名は登録商標が多い。アプリ名への使用に注意し、各ページに非公式である旨を明記
- 合格保証・根拠のない合格実績の表示は禁止
- 例外として、IPAのように実施団体が許諾不要と明示している公開問題は、指定の形式で出典を明記したうえで収録してよい。改変した場合は（一部改変）を付ける
- トップページの試験情報（日程・受験料等）は必ず公式サイトで確認し、情報確認日を明記する。確認できない項目は載せない

- 勤務先・副業・個人の事情に関わる内容は、公開されるファイル（site/、CLAUDE.md、README.md、コミットメッセージ）に書かない。docs/ にだけ記載する

## 更新時の確認項目
- 問題数・収録年度は文言にも出てくる。問題を増減したら次をそろえ、`python3 tools/check_counts.py` で確認してから push する
  - ITパスポート：title・description・バッジ・注意書きの収録数と年度は `tools/build_it_passport.py` が収録データから自動で埋める（手で数字を書かない）
  - 中小M&A検定：問題は data/ma-kentei/questions.json（id は MA-B01 形式。根拠 b は必須、禁忌肢 k は倫理・行動規範だけ）。アプリは tools/ma-kentei.template.html を `tools/build_ma_kentei.py` がビルドし（stamp_site.py から呼ばれる）、title・description・バッジの問題数も自動で埋める。合格基準・足切り・禁忌肢は受検案内どおり「目安」と書き、禁忌肢の「何個まで大丈夫」は書かない（公表されていない）。法令は令和8年3月末日時点
  - 手書きの箇所：トップの description（各試験の問題数）、トップのITパスポートFAQ（収録年度）、トップの更新情報、pr-planner の title・description（問題数）
- ユーザーが確認した問題（章）をあとから直したときは、push の前に、変更した問題の「修正前→修正後」だけを ~/Downloads/sakudori-design/ に1つのファイルにまとめて見せ、確認を待つ（公開済みの問題も同じ）
- サイトを更新したら更新日と更新履歴を必ず更新する（tools/site_meta.json の updates 先頭に利用者向けの言葉で1件足し、lastModified を合わせて `python3 tools/stamp_site.py`。トップ・各アプリ上部の最終更新日、JSON-LD の dateModified、更新履歴がまとめて書き換わる）
- トップの資格カードの並び順は tools/catalog.json の exams の順。いまは申込締切（2026年12月25日）が一番近い中小M&A検定を先頭にしている。**中小M&A検定の試験（2027年1月28〜30日）が終わったら、元の順（PRプランナー → ITパスポート → 中小M&A検定）に戻す**（更新履歴にも1件足す）
- 書籍は tools/books.json で一元管理し、`python3 tools/stamp_site.py` で各アプリに反映する。Amazonリンクは /dp/ISBN-10 の直リンクで、url にはタグを書かない（stamp_site.py が ?tag= を付ける）。リンクは rel="sponsored noopener"・target="_blank"。全ページのフッターにアソシエイトの表示（stamp_site.py の ASSOCIATE_NOTE、ないとエラー）。価格・ランキング・レビューの星は表示しない
- 公式教材は毎年版が変わる。PRプランナーのテキストは例年3〜4月頃、参考問題集は例年6〜7月頃に新版を確認する
- 中小M&A検定の参考書（books.json の exam=ma-kentei）は2026年12月12日に掲載。「公式テキスト未刊行」の1行は試験の公式FAQ（https://www.ginken.biz/ma/question.html）が根拠なので、公式テキストが出たら差し替える。正誤表は errataUrl（出版社のPDF。ファイル名に日付が入るので、改訂されたらURLを更新する）
- 表紙画像は使わない（Amazonの商品画像の保存は規約違反。版元ドットコム・openBD・出版社の利用許諾は2026年12月12日時点で確認できず、Creators API は適格販売の実績が要件）。代わりに各アプリの「本のカード」（紺地に朱の帯、書名・出版社・版を文字で組む。HTML/CSSのみ。84×128px で全冊そろえる。出版社名は10px・2行まで、書名は4行まで）。books.json の coverTitle（カード用の短い書名。副題を除くなど。空なら title）、coverEdition（カード上部の版。空なら edition）、cover（利用が認められた書影のURL。入れると画像に差し替わる。いまは空。https 以外は stamp_site.py がエラー）
- 試験別 参考書ガイド（site/books/）は books.json から stamp_site.py が静的HTMLと JSON-LD（ItemList）を作る（<!--BOOKS_GUIDE-->・<!--BOOKS_LD-->。手で書かない）。試験の並びは catalog.json の順、各試験は公式教材 → 参考書。見出し下の「教材選びのポイント」は books.json の examGuides（事実と出典だけ。推測は書かない）。このページでは「売れ筋」「人気」「ランキング」・価格・星を使わない（stamp_site.py が検出したらエラー）。入口はトップのフッター／試験カタログ下の導線／各アプリ参考書カードの「ほかの試験の参考書も見る」
- books.json の inApp: false の本は参考書ガイドとトップの本棚だけに載せ、アプリには入れない。PRプランナー2次の公式テキスト『広報・ＰＲ実践』（2026-2027年度版。書名・版は協会の参考図書ページの表記どおり、ＰＲは全角）は、1次のアプリに出さないためこの指定で、ガイドでは「2次試験の公式テキスト」のラベル付き（2026-12-13）。ガイドの見出し・目次は examGuides の heading があればそれを使う（PRプランナーは「PRプランナー（1次・2次）」。試験カタログの名称は catalog.json のまま）
- 本のカード（タイル）と書名もAmazonへのリンク（ボタンと同じURL・tag・rel・target）。タイルのリンクは aria-hidden と tabindex="-1" で読み上げ・Tab移動から外す。PCではマウスを乗せるとタイルが浮き、書名に下線
- 人気書籍は根拠（ランキング確認日）を明記し、紹介文はオリジナル。価格・順位・レビューは表示しない。年2回見直す

## 作業メモ（2026-12-13 時点。次のセッションへの引き継ぎ）
- 方針・計画の正本は docs/（STRATEGY.md・ROADMAP.md・TECH.md。事業方針改訂 Ver.2.0 をまとめたもの）。**docs/ はコミットしない（Mac の中だけ）**。リポジトリを非公開にしたあとでコミットするかを決める
- 公開環境は Cloudflare Pages に移す（決定済み）。手順書は ~/Downloads/sakudori-design/cloudflare_runbook.md（同じ内容が docs/TECH.md の 2-3）
  - 手順1（site/404.html と tools/check_deploy.py）は済み（7b83ee0）。次は手順2以降で、ユーザーの作業（確認用の学習記録づくり → Cloudflare アカウント作成 → GitHub 連携 → ビルド設定）から始まる。ユーザーから「手順○が終わった」と連絡が来たら、Claude の手順（7：pages.dev の確認、10：本番の確認、12：GitHub Pages の停止、14：非公開リポジトリからのビルド確認、15：プライバシーポリシー）を進める
  - 確認は `python3 tools/check_deploy.py <URL> --expect cloudflare|github`。DNS はムームードメイン（ukaru は CNAME）。Cloudflare 側でカスタムドメインを追加してから CNAME を変える（逆は522）
- 公開リポジトリの点検は 2026-12-13 に実施済み（結果と判断は docs/ に記録）。このリポジトリのコミットの名前は `sakudori`（このリポジトリだけの git 設定。メールは GitHub の noreply）
- 次にやること（この順番。2026-12-20 決定。PRプランナー1次・中小M&A検定・ITパスポートの見直しは一区切り）
  1. 2027-01-16：GA4 の28日間の計測を振り返る
  2. PRプランナー2次：公式テキスト『広報・ＰＲ実践』が届いたら科目A〜Cを再開
  3. 2027年1月：FP3級に着手し、2月末までに公開
  4. Cloudflare Pages への移行と、リポジトリの非公開化
- 残りの作業
  - Phase 0（計測）：プライバシーポリシーの改定と GA4（基本の計測とイベント）は 2026-12-20 に公開 → 本番のリアルタイムで確認済み（2026-12-20、スマホからのアクセスを記録） → 2026-12-20 から28日間の計測を開始、1月16日に振り返り（DebugView で drill_start の二重記録がないかも見る） → Search Console
  - PRプランナー1次の学習記録は問題ID（PR-01-01 など）で保存する（prdojo_v3。2026-12-19 公開）。旧形式（prdojo_v2・番号）はアプリの LEGACY_V2（当時の並び順。書き換えない）で読み込み時に一度だけ移し、v2 は残す。中身が別の問題に変わったIDは RESET_IDS に足すと記録を一度だけ消す（いまは PR-03-05・PR-08-07・PR-12-03・PR-12-07）
  - PRプランナー1次の作り直し：章ごとの修正後の全文は ~/Downloads/sakudori-design/pr1_fixed_parts/chNN_fixed.md。ユーザーが確認した章から、IDで1問ずつ置き換える（第1章〜第14章を反映済み。2026-12-20 に全章そろった。PR-13-03・PR-13-07・PR-14-08 の作り直し案は ~/Downloads/sakudori-design/pr1_changes_13-03_13-07_14-08.md にあり、ユーザーの確認待ちで未反映）。push は何章かまとまってから
  - 問題の精査（2026-12-14 完了。誤りが明らかな6問 PR-01-08・PR-05-01・PR-11-06・MA-B10・MA-B15・MA-B30 は反映済み）：PRプランナー1次112問は ~/Downloads/sakudori-design/pr1_audit.md（要修正89・要確認1）で、残りは上の「PRプランナー1次の作り直し」で章ごとに反映している（正解の位置の偏りも章ごとに 2/2/2/2 にそろえる）。中小M&A検定60問は ma_audit.md（要修正15・要確認1。MA-B30 の解説の計算の誤りほか）で、要修正15問と要確認1問は 2026-12-20 までにすべて片付いた（MA-B02・B20・B24・B25・B31・B35・B36・B37・B40・B41・B44・B48 を見直し、MA-B10 を組み直し、MA-B51 は変更なし）。章ごとの元ファイルは pr1_audit_parts/・ma_audit_parts/。正解・解説を変える訂正は更新履歴に載せる
  - ITパスポート新制度版（2027年度春頃開始予定。IPAのシラバスは案 Ver.0.1）：ベータ版は /it-passport-2027/ に 2026-12-19 公開（ユーザーが見た目を確認済み。オリジナル60問＋そのまま使える過去問179問。作り・学習記録のキーは上の「ITパスポート新試験ベータ」の項）。下調べは ~/Downloads/sakudori-design/ip_newsystem_report.md、現行292問の新シラバス案への対応は ip_newsyllabus_map.csv。オリジナル問題は20問ずつ作って止まり報告（第1回〜第3回＝ipn_batch01〜03.md、全60問の最新版は ipn_all.md、データは ipn_questions_draft.json、検証は ipn_review_01〜03.md）。各問にシラバス案の項目を記録してあるので、確定版が出たら照合し直す。根拠の扱い（2026-12-17 ユーザー判断）：データドリブン経営・教師あり／教師なし学習・強化学習・データマート・ETL は教科書的な通説として扱ってよく、根拠には同じ用語を扱ったIPAの過去問を出典つきで添える（例：令和4年度 ITパスポート試験 問24）。データドリブン経営は定義を問わず、事例から適切な行動を選ぶ形にする。IPAの過去問PDFは画像なので、検索は macOS の文字認識（Vision）で文字にしてから行う。作り方のルール（2026-12-18 追加）：マインド・スタンスの問題は誤答の少なくとも1つを「前向きだが考え方からずれている」ものにする。組合せ問題の誤りの記述は一見もっともらしく、資料に照らすと誤りになるものにし、「aはいつも正しい・誤りはたいていc」の癖を作らない（正しい記述が1つだけ・3つとも正しい問題も混ぜる）。次は第4回
  - PRプランナー2次（data/pr-planner-2nd/questions.json、未コミット・未公開）：科目A〜Cは公式テキスト『広報・ＰＲ実践』が届くまで止める。科目D（時事）は続けてよいが、文化・芸能・国際を優先し、経済はしばらく足さない。20問ごとに止めて報告。全文の確認用は ~/Downloads/sakudori-design/pr2_review_01-20.md
- 正解・不正解の印（.opt .mark）：スマホ（639px以下）では選択肢の文の下の行の右端に出す（4アプリ共通。中小M&A検定はPCでも下の行）
- アプリの回答の流れ：pick(i) が解説欄 #exp に `<span class="verdict">○ 正解！</span>` を入れ、exp.scrollIntoView({behavior:'smooth',block:'nearest'}) のあと、練習モードの正解なら Confetti.burst(exp.querySelector('.verdict'))。render()・home() で Confetti.stop()
- 確認のしかた：ヘッドレスChromeをCDPで動かすNodeスクリプト＋ `python3 -m http.server`（空いているポート）で site/ を配信し、375px・1280px で見る（Emulation.setDeviceMetricsOverride を使う。--window-size だけだと375pxにならない）。スクリーンショットは ~/Downloads/sakudori-design/
- テストでの注意：アプリ以外のページはなめらかスクロールなので、テストのスクロールは behavior:'instant'。startAll() は中断データがあると confirm を出すので、ダイアログは自動で承認する。.verdict は横幅いっぱいのブロックなので、文字の位置は Range（selectNodeContents）で測る
- push 前の確認：`python3 tools/stamp_site.py` → `python3 tools/check_counts.py`（NG がないこと）→ 各ページの `<script>` を取り出して `node --check`。更新したら site_meta.json の updates と lastModified も。push 後は check_deploy.py で本番を確認

## マネタイズ方針
- 無料公開＋Amazonアソシエイト（トラッキングID upapp0a-22。tools/books.json の associateTag）＋将来、履歴管理等の月300円課金
- 広告はPhase 3で条件つきで試験導入を検討（詳細は docs/ の事業方針）
