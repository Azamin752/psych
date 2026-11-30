# Psych Kyokasho v1 (experimental)

Klee Oneを元に、独立したWebフォントセットを生成する試作。
400/600は元の輪郭を保持し、700/800はSemiboldの輪郭をFontForgeで加工する。
700は0.026em、800は0.044emのステム拡張（暫定値）。
既存資料への適用は、実際の書体の描画と可読性を確認してから行う。

- 元のフォント: https://github.com/fontworks-fonts/Klee/tree/8b0532731b63ad8a445ca341d8d7d941079b83ab
- Copyright 2020 The Klee Project Authors
- SIL Open Font License 1.1。配布時は同梱のLICENSE.txtを維持する。
- 変更: 派生名、WOFF2化、太字輪郭、ウェイトメタデータ。字送りと文字範囲は検証する。
- 実験的な機械加工であり、すべての漢字の形状が適切かは目視検証が必要。
- Ubuntu: python3-fontforge, python3-fonttools, python3-brotli
- 実行: /usr/bin/python3 build.py
- このフォルダは既存の実験・発表に干渉しない。
