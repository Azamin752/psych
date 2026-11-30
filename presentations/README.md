# 発表資料の管理

このフォルダは発表資料専用。既存の実験・デモ、ルートの style.css、lib/、image/ には触れない。

## 構造

```text
presentations/
  index.html
  index.js
  catalog.json
  README.md
  tools/
    register.py
    fonts-v1.css   # 旧版（既存資料との互換性用）
    fonts-v2.css   # 新規資料用
  YYYY-MM-DD-short-name/
    index.html
    manifest.json
    assets/
      slide-01.png
      media1.mp4
      fonts.css       # 必要に応じてプリセットのコピー
```

発表ごとに独立。実行時に他の発表や tools/ に依存しない。フォルダ単位でコピー・移動しても動くように、相対パスで記述する。

## 変換方針

- 元のPPTXは公開用フォルダに入れない。変換済みHTML・画像・動画のみ。
- 背景や図形：PNG（16:9のスライドなら1920×1080を目安）。写真だけならJPEG/WebP可。
- 動画：MP4（H.264 / AAC、または音声なし）、faststart推奨。動画は再生するスライドに限って読み込む。錯視の色・形・時間変化を損なう圧縮は避ける。
- 単一ファイル25MB未満を目安とする。100MB以上はGitに入れない。
- フォント：新規資料は `tools/fonts-v2.css` を各発表のassetsにコピーするかインライン化し、文字の `font-family` に `var(--slide-font)` を指定する。インライン化する場合は `@import` をCSSの最初に置く。UDデジタル教科書体 NK（NPも候補）→游教科書体 横用→Klee One（Google Fonts、OFL 1.1、400/600）→BIZ UDPゴシック等。フォントの読み込み後に文字幅と下線を再計算する。太字は元の指定（700）を維持し、SVG描画では明示的な太字の文字だけ同色の輪郭線（幅0.022em、paint-order: stroke fill、stroke-linejoin: round）で補強する。通常文字・字送り・下線は変更しない。Klee Oneの未キャッシュ時は通信が必要。商用フォント本体は再配布しない。将来的な同一サイト内配信はバイナリ転送手段を確立後に検討する。旧版は互換性のため変更しない。
- Web埋め込み：HTTPSを使用。iframeを禁止するサイトには別タブで開くリンクを用意する。
- 画面操作：左右キー・Space・全画面。動画やiframe内での操作とスライド送りが競合しないこと。スクロール表示も同じスライドデータから生成し、対応資料のmanifestに `views: ["slides", "scroll"]` を記載する。一覧から各表示モードを選択できる。
- 公開リポジトリであるため、氏名・写真・第三者の著作物・未公開研究・個人情報を含む資料は公開の可否を事前に確認する。

## 追加ツール

Python 3.9+（標準ライブラリのみ）。変換済みのHTML資料のフォルダまたはZIPを取り込み、ファイル構成・サイズ・参照先を検査し、manifestと一覧を更新する。PPTXからHTMLへの変換やGitHubへの送信は別工程。

リポジトリのローカルコピーで実行する：

```sh
python presentations/tools/register.py --source path/to/deck.zip --date YYYY-MM-DD --slug short-name --title "発表題目" --description "ゼミ発表"
```

既存の発表フォルダは上書きしない。catalog.jsonとmanifest.jsonは本体と同じコミットで追加する。ホームのindex.htmlは新しい発表の追加ごとに編集する必要はない。

公開前に、全スライドのレイアウト、実フォント、下線、全動画の再生、Web埋め込み、キーボード操作、スマホでの表示を確認。GitHub PagesのActionsでデプロイ結果を確認する。

2026-11-30資料は個別フォルダをアップロードすれば一覧から開ける。manifest.jsonが配置されるまでは準備中と表示する。
