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

Playwright がゲームを新規ブラウザセッションで起動し、実際の `draw()` と `renderLayer()` を使う。原寸の透過 PNG に各カテゴリの全登録デザインと着脱の組み合わせ（現行 72 通り）を出力し、上下を着た全4組について、元色・明色・暗色と柄6種の組み合わせも出力する（現行72通り）。9枚の一覧は元色・明色・暗色ごとに白・暗色・水色背景を切り替えたもの。PNG と一覧は出力先で確認し、個別ケースは `manifest.json` と照合する。Codex ではローカル画像の表示ツールで一覧と原寸 PNG を開ける。境界の確認には一覧の縮小画像に加え、原寸の該当箇所を用いる。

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

## 初回検証の記録

- `main` の既存 PNG 41 枚を読み込み、作業ツリーと Git のバイト列が一致した。ゲーム登録済みの描画レイヤー18枚、着色マスク8枚、サムネイル7枚が検査を通過した。幅を1px削ったマスクと、原画の透明部分に1px追加したマスクはそれぞれ検出した。
- 1200×2400px の透過 RGBA PNG 144 枚を出力して確認した。元色・白背景、明色・暗色背景、暗色・水色背景の一覧を開き、元色の上下4組を原寸の首、袖、腰の切り出しで比較した。オリジナルトップスの袖口から腕への境界に暗色背景で小さなにじみが見え、プリーツとの組み合わせでは腰飾りが二段に見える。現行素材に対する観察で、衣装の採用判定は別途行う。
- 生成素材 `dev/tests/fixtures/generated-star.png`（1536×1024 RGBA）をコミット `79a17aa` に登録し、GitHub の raw URL から再取得した。生成時の原本・登録ファイル・再取得ファイルの SHA-256 はすべて `5dc9d6f6a8770e4b6e4201db66f7861f0027096ec2713fd5d18d1003b8723fa1`。
- 別ディレクトリへの再クローンと新規 Python 仮想環境で検証版を組み立て、着用ルールと素材・起動検査を再実行した。別 Codex タスクへの同一環境の引き継ぎ、検証用 Pages の公開、実機操作は未確認。

## A2／B5 復旧検証

- 承認記録の [A2 比較ページ](../tests/sailor-neck-candidate.html) を Ver.0.14.0 の PNG で再実行すると補正対象が 0 px だった。透過した肌パッチの実際の境界に合わせ、元の素体色との滑らかなブレンドと局所マスク除外を維持しつつ、行の上限とアルファ閾値を調整した。試作の既存ビルドから承認済み画像をそのまま書き出した結果ではない。
- 元データを再度処理する場合は、元の `dev/assets/layers` を引数に `python dev/tools/bake_sailor_neck.py ORIGINAL_LAYERS NEW_OUTPUT` を実行する。原画とマスクを出力する。補正区間は元マスクで既に除外されていたため、採用候補ではマスクが元ファイルとバイト一致する。原画のアルファ・原点と素体は維持する。
- [B4 比較ページ](../tests/pleated-skirt-b4.html) は端末上の 640×485 の PNG を読み込み、(280,835) で表示する。Git 履歴に収録されているのは比較ページと承認記録。B5 の試作には元のチャットまたは保存先から B4 原画・マスクを取得する。
- B4 の原画・マスクが揃ったら、実素材でプリーツより上の遷移終了行、腰の中心、縮小幅を決め、`python dev/tools/fit_pleated_waist.py B4.png B4_MASK.png NEW_OUTPUT --taper-end ROW --width-scale SCALE --center-x X` で原画・マスクを合わせて試作する。合成前に B4 と画像差分を確認し、遷移終了行以降のプレーンな RGBA とマスク強度が一致していることを確かめる。ツールは合成試験用の人工画像で検証済み。B4 実素材での B5 制作・承認は未完了。
- 検証パッケージの実操作は `python dev/tools/smoke_game.py STAGED_SITE` で実行する。上下の色・柄、保存後のリセット／復元、再読み込み、ダウンロードした透過 PNG を Chromium で検証する。

### 承認時の A2 と現行素材の比較

承認時の比較ページを公開履歴 `b97fdfd` の素材で再実行し、試作の補正対象が 0 px であることを確認した。ページ内の原画と試作、両方のマスクのデータはそれぞれ一致した。実機承認時に表示された画面や、別途書き出された A2 の原画・マスクは取得できていないため、実機で承認された画素との一致は未確認。

現行の補正 PNG は 1,891 px の RGB が変化し、着色マスクがゼロの首元に限定される。ゲームの描画では、スカート2種×元色・青チェックの4条件でそれぞれ 1,846 px が変化した。全身 PNG のアルファは各条件で一致し、素体と元の着色マスクもバイト一致。原寸の首元比較では、肌パッチの色差が小さくなったことを確認した。襟の縁は引き続き実機確認の対象。

`python dev/tools/audit_sailor_neck.py ARCHIVED_RELEASE_DEV NEW_OUTPUT` で比較を再生成できる。検証用ワークフローは配信パッケージの `a2-review/` に、4条件の比較、原寸の全身 PNG、機械検査結果を格納する。

### 承認済み B4 原本の所在

現行の共有フォルダー、ChatGPT Pages、公開リポジトリの参照可能な履歴・ブランチ・リリースを調べた。Git に残る B4 比較ページは閲覧端末上のファイルを参照する構造で、原画も着色マスクもリポジトリには含まれていない。クラウドの ChatGPT ブラウザは未ログインで、過去チャットとアカウントの画像 Library は検索できなかった。

取得先は元の生成チャットまたは Library の元ファイルを優先する。B4 の原画とマスク（両方 640×485 PNG）が揃ったら、元の形式のまま作業チャットへ添付するか、アクセス可能な共有先を指定する。B4 の原本を取得するまでは、B5 の実素材を検証パッケージに登録しない。

### 原本回収と公開状況（2026-12-06）
B4原画 `bottom_02_art_B4.png` (310524 bytes) と着色マスク `bottom_02_art_B4_tintmask.png` (27415 bytes) はユーザーの ChatGPT Library に保存済みで、原本の再取得に成功。Codexへのバイト転送は未確立。検証専用リポジトリ `bouya0312/yumeiro-designer-preview` の Pages デプロイはコミット `7330679` で成功。公開URL https://bouya0312.github.io/yumeiro-designer-preview/ 。B5は未登録。今後は生成直後に候補原本とマスクを開発ブランチに登録し、承認前にハッシュを記録する。正式版は変更しない。
