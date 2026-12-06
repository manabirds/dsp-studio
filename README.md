# dsp-studio

AI Studio（Gemini API / マルチモーダル生成）を活用し、**VST3 プラグイン（FAUST / C++）**、**ワンショットサンプリング（44.1kHz / 24bit `.wav`）**、**VST UI 素材・ジャケット画像** を開発・生成するための工房リポジトリです。

生成した `.wav` やビルド済み `.vst3` は [dj-workspace](https://github.com/manabirds/dj-workspace) の `flp-builder/scripts/scan_assets.py` と連携し、FL Studio プロジェクト（`.flp`）構築に利用します。

---

## ディレクトリ構成

```text
dsp-studio/
├── dsp/            # FAUST (.dsp) ソースコード（synths/, effects/）
├── generators/     # Python DSP ワンショット合成モジュール
├── recipes/        # 音色・サンプリング生成レシピ JSON
├── ui/             # VST UI 用軽量画像（PNG/SVG/WebP）・ジャケット素材
├── scripts/        # ビルド・バッチ生成・アセット連携スクリプト
├── docs/           # 設計ドキュメント・Gemini 用プロンプト
├── build/          # [Git管理外] CMake / FAUST 中間ビルドファイル
└── dist/           # [Git管理外] ローカル生成 .wav / 仮出力先
```

---

## Git 管理ルール

- **Git に置くもの**: `.dsp`、Python / C++ ソース、UI 用軽量画像（PNG / SVG / WebP）、レシピ JSON、ドキュメント
- **Git に置かないもの（`.gitignore` 除外）**:
  - 生成した `.wav` 等の音声本体（ローカルの FL Studio Packs / Dropbox / Google Drive 等へ出力）
  - ビルド済み `.vst3` / `.dll` / `build/` / `dist/` / `.venv/`

---

## セットアップ

### 1. Python 合成環境（44.1kHz / 24bit `.wav` 生成）

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e .
```

ワンショット生成のテスト:

```powershell
python scripts/generate_oneshot.py --preset trance_kick --out-dir dist/samples
```

FL Studio のサンプルフォルダ（例: `C:\Users\manab\Documents\Image-Line\FL Studio\Audio\Packs\dsp-studio`）へ直接出力すれば、`dj-workspace` 側の `scan_assets.py` でそのまま検出できます。

### 2. FAUST → VST3 ビルド環境

Windows 64-bit 用 `.vst3` の標準配置先:

```text
C:\Program Files\Common Files\VST3
```

---

## `dj-workspace` (`flp-builder`) との連携

1. **ワンショット `.wav`**: 出力先を FL Studio の Audio フォルダ配下（または任意のサンプルルート）に設定し、`dj-workspace` 側で `scan_assets.py` を実行して `samples_manifest.json` に取り込む。
2. **VST3 プラグイン**: `C:\Program Files\Common Files\VST3` へビルド・配置し、`scan_assets.py` で `plugins_manifest.json` に取り込む（音色切替は `.fst` 経由）。
