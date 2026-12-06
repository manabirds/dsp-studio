# セットアップガイド（Windows 64-bit）

## 1. Python DSP ワンショット合成環境（セットアップ済み）

- 必要ツール: Python 3.12+
- 依存ライブラリ: `numpy`, `scipy`, `soundfile`

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
```

### 動作確認（44.1kHz / 24-bit `.wav` 生成）

```powershell
# ローカル一時出力（Git 対象外）
.\.venv\Scripts\python.exe scripts/generate_oneshot.py --preset all --out-dir dist/samples

# FL Studio Packs へ直接出力する場合の例（dj-workspace の scan_assets.py 連携用）
.\.venv\Scripts\python.exe scripts/generate_oneshot.py --preset all --out-dir "C:\Users\manab\Documents\Image-Line\FL Studio\Audio\Packs\dsp-studio"
```

---

## 2. FAUST → VST3 ビルド環境（要手動インストール）

現在この PC には `CMake` と `MinGW64 (g++ / ninja)` はありますが、**FAUST コンパイラ (`faust.exe`)** および **Visual Studio C++ ツールチェーン (`cl.exe` / `msbuild`)** は未インストールです（FAUST は `winget` 未対応のため公式インストーラが必要です）。

### 導入手順

1. **FAUST 公式インストーラの導入**
   - https://faust.grame.fr/downloads/ から Windows 用インストーラ（`.exe`）をダウンロードしてインストール（標準パス: `C:\Program Files\Faust\`）。
2. **Visual Studio Build Tools（C++ によるデスクトップ開発）の導入**
   - VST3 SDK / JUCE / `faust2vst` の Windows 64-bit ビルドに使用します。
   - `winget install Microsoft.VisualStudio.2022.BuildTools` 等で導入し、「C++ によるデスクトップ開発」ワークロードを選択します。
3. **ビルド先フォルダ**
   - `C:\Program Files\Common Files\VST3`（作成済み・確認済み）

> [!TIP]
> ローカルコンパイル環境を整える前のプロトタイピングには、**Faust IDE (Web)** で `.dsp` をテスト・VST3 エクスポートするか、**FaustVst** を `C:\Program Files\Common Files\VST3` に配置して FL Studio 上で `.dsp` を直接ライブコンパイルする方法もあります（要 `C:\Program Files\Faust\bin\faust.exe`）。
