# dsp/

FAUST (`.dsp`) ソースコードを配置します。

- `synths/`: ポリシンセ・リード・ベース・プラック等の音源
  - `trance_supersaw.dsp`: 7ボイス・デチューンのスーパーソウ（freq/gain/gate のMIDIマッピング前提）。Python側 `generators/trance_oneshots.py` の `generate_trance_supersaw` とデチューン／カットオフの既定値を揃えている。コンパイル・オフライン検証は Muse 側 FAUST 2.70.3 で実施、Windows用 `.vst3` ビルドと試聴はローカル環境。
- `effects/`: フィルター・サチュレーション・ディレイ・リバーブ・サイドチェイン等のエフェクト
