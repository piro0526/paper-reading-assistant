# Paper Reading Assistant

arXiv論文から要旨と音声を自動生成するツール

## 概要

arXivのリンクを入力すると、以下を自動生成します:

1. 論文全体のMarkdownファイル（画像をダウンロードし、ローカルパスに置換）
2. 論文全体の要旨プレーンテキスト（Gemini APIで生成）
3. 要旨の音声ファイル（Gemini TTSで生成）

## 必要要件

- Python 3.10以上
- [uv](https://github.com/astral-sh/uv) (Pythonパッケージマネージャー)
- Gemini API Key

## インストール

```bash
# uvのインストール (未インストールの場合)
curl -LsSf https://astral.sh/uv/install.sh | sh

# 依存関係のインストール
uv sync
```

## 使い方

### 環境変数の設定

```bash
export GEMINI_API_KEY="your-api-key-here"
```

### 基本的な使い方

```bash
# main.pyから実行
uv run python main.py "https://arxiv.org/abs/2301.12345"

# またはパッケージ名で実行
uv run paper-reading-assistant "https://arxiv.org/abs/2301.12345"
```

### オプション

```bash
# 出力ディレクトリを指定
uv run python main.py "https://arxiv.org/abs/2301.12345" --output-dir ./my-papers

# APIキーをコマンドラインで指定
uv run python main.py "https://arxiv.org/abs/2301.12345" --api-key "your-key"

# ヘルプを表示
uv run python main.py --help
```

## 出力

実行すると、以下のファイルが `output/{paper_id}/` に生成されます:

- `paper.md` - 論文全体のMarkdown（画像URLはローカルパスに置換済み）
- `summary.txt` - 要旨テキスト
- `summary.wav` - 要旨の音声ファイル
- `images/` - ダウンロードした画像ファイル（`{paper_id}_img_{index}.{ext}` 形式）
- `run.log` - 実行ログ

## プロジェクト構造

```
paper-reading-assistant/
├── src/
│   └── paper_reading_assistant/
│       ├── __init__.py
│       ├── cli.py          # CLI実行制御
│       ├── pipeline.py     # パイプラインオーケストレーション
│       ├── arxiv.py        # arXiv関連機能
│       ├── convert.py      # HTML→Markdown変換
│       ├── normalize.py    # Markdown整形
│       ├── images.py       # 画像ダウンロード・URL置換
│       ├── summary.py      # Gemini要旨生成
│       ├── tts.py          # Gemini TTS
│       ├── io.py           # 入出力管理
│       └── logging.py      # ログ設定
├── output/                 # 生成物の保存先
├── plans/                  # 実装プラン
└── main.py                 # CLIエントリーポイント
```

## 開発

### 開発環境のセットアップ

```bash
# リポジトリをクローン
git clone <repository-url>
cd paper-reading-assistant

# 開発用の依存関係を含めてインストール
uv sync --extra dev
```

### テストの実行

```bash
# すべてのテストを実行
uv run pytest

# カバレッジレポート付きで実行
uv run pytest --cov

# 詳細な出力
uv run pytest -v

# 特定のテストファイルを実行
uv run pytest tests/test_arxiv.py
```

**テストカバレッジ**: 60%（主要なロジックモジュールは100%カバー）

### コード品質チェック

```bash
# Ruffでリント
uv run ruff check src/

# 型チェック (mypyを使用する場合)
uv run mypy src/
```

## 制約事項

- arXivでHTML形式が提供されている論文のみ対象
- 入力URLは `https://arxiv.org/abs/...` 形式のみ
- 要旨は約3分程度で読める長さ（800〜1200文字）を目標

## ライセンス

MIT
