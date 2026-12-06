# D01 画像生成原本とフィッティング

画像生成で前身頃と背面のシフォン裾を別々に制作した。透過 PNG 2 点は出力時のバイト列を保存。前身頃は首、身頃、袖口、裾のランドマークを基準に既存の合成座標へ合わせる。前後とも従来版のアルファを再使用する。新規マスクでは、青地の領域と色相を併用し、淡色素材、金色、宝石、半透明境界を除外する。前身頃と背面の配置はそれぞれ (200,474) と (178,852)。

再生成には Pillow・NumPy・SciPy が必要。アルファの基準はコミット `106746a` の衣装レイヤーとする。

```sh
baseline=$(mktemp -d)
git archive 106746a dev/assets/layers | tar -x -C "$baseline"
python dev/asset-sources/d01-imagegen/fit.py \
  "$baseline/dev/assets/layers" dev/asset-sources/d01-imagegen /tmp/d01-fitted
```

## 淡色シフォンと S02 の仕上げ

D01 は前身頃の着色マスクが 0 の淡色部と、背面の淡色シフォンを白寄りに補正する。アルファと青地の着色範囲を保持する。S02 は生成した左右の靴を、足首・クロスストラップ・宝石・靴底の位置で既存の原寸レイヤーへ合わせる。左右のマスクは青い布地を選び、金色、星、宝石、輪郭を除外する。

```sh
baseline=$(mktemp -d)
git archive f057466 dev/assets/layers | tar -x -C "$baseline"
python dev/asset-sources/d01-imagegen/finish.py \
  "$baseline/dev/assets/layers" dev/asset-sources/d01-imagegen/s02-pair-imagegen.png /tmp/d01-s02-finished
```

## 青地のマスクと S02 の甲の修正

`retouch.py` はレースの波形と袖の境界をたどり、色替え対象の濃紺を襟・身頃・前裾の裏側まで拾う。S02 は素体の足の実測幅から甲の左右を調整し、元のストラップ開口部は保持する。元画像は `4b948ab` のレイヤー。Pillow・NumPy・SciPy が必要。

```sh
baseline=$(mktemp -d)
git archive 4b948ab dev/assets/layers | tar -x -C "$baseline"
python dev/asset-sources/d01-imagegen/retouch.py "$baseline/dev/assets/layers" /tmp/d01-s02-retouch
```
