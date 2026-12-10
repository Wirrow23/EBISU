# 精度の比べ方（開発用）

別のソフトで変換した JWW を「正解」として、エビスの変換結果と重ね合わせ、精度を数字で比べるための道具です。エビスを改良したときに、本当に良くなったかを確かめるのに使います。

## 必要なもの

- Python 3（numpy、scipy、playwright）と Chromium
- g++（JWW を読む道具を作るため）
- LibreCAD の jwwlib（`libraries/jwwlib/src`）

## 手順

```bash
# 1. JWW を文字にする道具を作る（初回だけ）
g++ -O1 -w -I<jwwlibのsrc> jwwdump.cpp <jwwlibのsrc>/jwwdoc.cpp -o jwwdump

# 2. 正解の JWW を文字にする
./jwwdump 正解.jww > ref.txt

# 3. エビスで同じ画像を変換し、文字にする
python3 run_ebisu.py 図面.tif ebisu.jww
./jwwdump ebisu.jww > ebisu.txt

# 4. 比べる
python3 compare.py ref.txt ebisu.txt
```

`run_ebisu.py` の3つ目の引数に、画面の設定を変える JavaScript を渡せます（例：`'$("joint").checked=false'`）。

## 出てくる数字

| 項目 | 意味 | 良い方向 |
|---|---|---|
| 取りこぼし | 正解の線のうち、エビスの線から許容距離（0.5mm・1mm）より遠い部分の割合 | 小さい |
| 余計な線 | エビスの線のうち、正解の線から遠い部分の割合 | 小さい |
| 位置のずれ | 対応がとれた部分の平均距離（A1 の図寸 mm） | 小さい |
| 線分・円・円弧の数 | 少ないほど Jw_cad で扱いやすい（取りこぼしが増えない範囲で） | — |
| 端の未接続 | 0.8mm 以内に別の線があるのに届いていない端の数（文字の画のような短い線は除く） | 小さい |

位置合わせは、拡大縮小・回転・平行移動を自動で求めます（ICP）。用紙や縮尺が違う JWW どうしでも比べられます。

試験に使う図面は、このリポジトリには入れないでください。
