# 開発環境と衣装の検証

## セットアップ

リポジトリのルートで実行する。Python 3.12、Node.js 24、Chromium を使用する。

```sh
python3 -m venv /tmp/yumeiro-venv
. /tmp/yumeiro-venv/bin/activate
python -m pip install -r dev/tools/requirements.txt
python -m playwright install chromium
node --test dev/tests/wear-rules.test.cjs
python dev/tools/review.py
```

動作するシステム版 Chromium がある場合は、Playwright のブラウザの代わりに `CHROMIUM_PATH=/usr/bin/chromium` を環境変数に指定できる。Linux にブラウザの共有ライブラリがない場合は、その環境で Playwright の依存ライブラリを用意する。GitHub Actions は検証版の組み立て、衣装素材検査、ゲーム起動と着用ルールをテストする。

## 原寸合成と目視

```sh
python dev/tools/review.py --output /tmp/yumeiro-review
```

Playwright がゲームを新規ブラウザセッションで起動し、実際の `draw()` と `renderLayer()` を使う。原寸の透過 PNG に各カテゴリの全登録デザインと着脱の組み合わせ（現行 72 通り）を出力し、上下を着た全4組について、元色・明色・暗色と柄6種の組み合わせも出力する（現行72通り）。9枚の一覧は元色・明色・暗色ごとに白・暗色・水色背景を切り替えたもの。PNG と一覧は出力先で確認し、個別ケースは `manifest.json` と照合する。Codex ではローカル画像の表示ツールで一覧と原寸 PNG を開ける。境界の確認には撮影画像や一覧の縮小画像に加え、原寸の該当箇所を用いる。

素材検査は PNG の整合性、素体のハッシュと座標、キャンバスの寸法、全レイヤーの配置範囲とアルファ、マスクの寸法と適用範囲、サムネイルの読み込みを検査する。マスクはゲームの仕様で原画の原点を共有する。原画の不透明な範囲内だけで生じたマスクの位置ずれや、首や腰の意図した形状、サムネイルの見た目の一致は目視で判定する。

## ChatGPT 生成画像の取り込み

Codex の画像生成ツールが利用可能なタスクでは、ツールの応答にある実ファイルのパスを取得し、同じ環境で次のコマンドを実行する。検証では `/workspace/generated_images/` に出力された透過 PNG を直接使用した。

```sh
python dev/tools/intake_png.py /path/to/generated.png dev/tests/fixtures/example.png
sha256sum /path/to/generated.png dev/tests/fixtures/example.png
```

スクリプトは PNG を検査し、既存ファイルの上書きを拒否し、元のバイト列をそのまま保存する。既存の別チャットにしか表示されない画像は、共有ファイルまたはツールから取得できる実体が必要。この手順は現タスクから生成した画像の取り込みを対象とする。GitHub 往復を照合する場合は専用ブランチに登録し、コミット SHA 固定の raw URL から取得して `cmp` と `sha256sum` で比較する。

## GitHub Pages の検証サイト

正式版 Pages の公開元は `bouya0312/yumeiro-designer` の `main:/`。検証サイト用に別の GitHub リポジトリを用意し、Pages を独立して有効にする。公開に適した素材だけを検証サイトに含める。

1. Actions の `yumeiro-development-pages` アーティファクトを取得するか、対象の開発ブランチから `python dev/tools/stage_pages.py /tmp/yumeiro-pages` で新規ディレクトリに組み立てる。
2. 検証専用リポジトリの `main` のルートに、組み立て済みの `index.html`、`assets/`、`css/`、`js/`、`.nojekyll` をコミットして push する。HTML のヘッダーは開発検証版と表示される。相対 URL のため GitHub Pages のプロジェクトパスでも読み込める。
3. 検証専用リポジトリの **Settings → Pages** で **Deploy from a branch → main → /(root)** を選択する。初回配信後はトップページ、全素材の読込、着脱と PNG 出力を確認する。

GitHub Pages が同一オリジン（例 `bouya0312.github.io`）の場合、パスが異なっても localStorage が共有される。検証パッケージは専用キー `mira-dev-v120` を使用する。

## 別の Codex タスク

GitHub から開発ブランチをチェックアウトし、上記のセットアップを実行すれば依存関係を再構築できる。今回の Default 環境のインストール状態や生成画像の一時パスは別タスクへの引き継ぎを前提にしない。クラウド環境そのものを再利用するには Codex Cloud の環境設定で対象リポジトリを登録し、再利用可能な環境を公開する。ブラウザ、パッケージ取得、生成ツールは選択環境で個別に利用可否を確認する。
