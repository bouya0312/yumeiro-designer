# D01 画像生成原本とフィッティング

画像生成で前身頃と背面のシフォン裾を別々に制作した。透過 PNG 2 点は出力時のバイト列を保存。前身頃は首、身頃、袖口、裾のランドマークを基準に既存の合成座標へ合わせる。前後とも従来版のアルファを再使用する。新規マスクでは、青地の領域と色相を併用し、淡色素材、金色、宝石、半透明境界を除外する。前身頃と背面の配置はそれぞれ (200,474) と (178,852)。

再生成には Pillow・NumPy・SciPy が必要。アルファの基準はコミット `106746a` の衣装レイヤーとする。

```sh
baseline=$(mktemp -d)
git archive 106746a dev/assets/layers | tar -x -C "$baseline"
python dev/asset-sources/d01-imagegen/fit.py \
  "$baseline/dev/assets/layers" dev/asset-sources/d01-imagegen /tmp/d01-fitted
```
